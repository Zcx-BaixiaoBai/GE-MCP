"""
123物联网平台 MCP Server
========================
通过 fastmcp 封装 sd123iot 平台的全部操作。
HTTP API 极简（仅 login + getDevs），实时数据走 MQTT 推送。

架构:
  - HTTP: 登录 + 设备列表
  - MQTT: 后台线程持久订阅，缓存最新数据到内存
  - MCP 工具查询内存缓存获取实时值

启动: python server.py
配置: config.json > 环境变量
"""
import json
import os
import time
import hashlib
import threading
from pathlib import Path
from typing import Optional
from datetime import datetime

import httpx
from fastmcp import FastMCP

# ── 配置加载 ─────────────────────────────────────────
CONFIG_DIR = Path(__file__).parent
CONFIG_FILE = CONFIG_DIR / "config.json"


def _load_config() -> dict:
    """加载配置: config.json > 环境变量 > 默认值"""
    cfg = {
        "base_url": "https://cloud.sd123iot.com:8443/usrCloud",
        "mqtt_server": "comm.sd123iot.com",
        "mqtt_port": 443,
        "accounts": [],  # [{"project":"项目名","account":"账号","password":"密码"}]
    }

    # 环境变量 (单账号模式)
    if os.environ.get("SD123_ACCOUNT"):
        cfg["accounts"] = [{
            "project": os.environ.get("SD123_PROJECT", "default"),
            "account": os.environ["SD123_ACCOUNT"],
            "password": os.environ.get("SD123_PASSWORD", ""),
        }]

    # config.json 覆盖
    if CONFIG_FILE.exists():
        try:
            file_cfg = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
            cfg.update(file_cfg)
        except Exception:
            pass

    return cfg


_CONFIG = _load_config()

# ── MCP Server ──────────────────────────────────────
mcp = FastMCP("123物联网平台")

# ── 全局状态 ─────────────────────────────────────────
_tokens: dict = {}        # {account: token}
_device_info: dict = {}   # {devid: {name, template, project, groupName, ...}}
_device_data: dict = {}   # {devid: {字段1: 值, 字段2: 值, ..., _updateTime: str}}
_mqtt_clients: list = []  # paho.mqtt.client 实例
_mqtt_running = False
_data_lock = threading.Lock()
_message_count = 0


def _md5(text: str) -> str:
    return hashlib.md5(text.encode("utf-8")).hexdigest()


def _login(account: str, password: str) -> Optional[str]:
    """登录获取 token"""
    base_url = _CONFIG["base_url"]
    try:
        resp = httpx.post(
            f"{base_url}/user/login",
            json={"account": account, "password": _md5(password)},
            verify=False,
            timeout=15,
        )
        data = resp.json()
        if data.get("status") == 0:
            return data["data"]["token"]
    except Exception:
        pass
    return None


def _get_devices(token: str) -> list:
    """获取设备列表"""
    base_url = _CONFIG["base_url"]
    headers = {"Content-Type": "application/json", "token": token}
    all_devs = []
    page = 1
    while True:
        try:
            resp = httpx.post(
                f"{base_url}/dev/getDevs",
                json={"pageNo": page, "pageSize": 500},
                headers=headers,
                verify=False,
                timeout=30,
            )
            data = resp.json()
            if data.get("status") != 0:
                break
            devs = data["data"].get("dev", [])
            all_devs.extend(devs)
            total = data["data"].get("total", 0)
            if len(all_devs) >= total or not devs:
                break
            page += 1
        except Exception:
            break
    return all_devs


def _start_mqtt():
    """启动所有账号的 MQTT 订阅"""
    global _mqtt_running

    if _mqtt_running:
        return

    try:
        import paho.mqtt.client as mqtt
    except ImportError:
        print("[123 MCP] paho-mqtt 未安装，跳过 MQTT 订阅")
        return

    _mqtt_running = True

    for acc_info in _CONFIG["accounts"]:
        account = acc_info["account"]
        password = acc_info["password"]
        project = acc_info.get("project", account)

        token = _login(account, password)
        if not token:
            print(f"[123 MCP] 登录失败: {project}")
            continue

        _tokens[account] = token

        # 获取设备列表
        devs = _get_devices(token)
        with _data_lock:
            for dev in devs:
                did = dev.get("devid", "")
                if did:
                    _device_info[did] = {
                        "name": dev.get("name", ""),
                        "template": dev.get("templateName", ""),
                        "project": project,
                        "groupName": dev.get("groupName", ""),
                        "onlineStatus": "在线" if dev.get("onlineStatus") == 1 else "离线",
                        "sn": dev.get("sn", ""),
                        "imei": dev.get("imei", ""),
                        "mac": dev.get("mac", ""),
                        "address": dev.get("address", ""),
                        "verifyCode": dev.get("verifyCode", ""),
                    }

        device_ids = list(_device_info.keys())

        # 创建 MQTT 客户端
        client = mqtt.Client(
            client_id=f"mcp_{account}_{int(time.time())}",
            transport="websockets",
        )
        client.username_pw_set(account, f"t:{token}")
        client.user_data_set({"account": account, "device_ids": device_ids})

        def on_connect(client, userdata, flags, rc, properties=None):
            if rc == 0:
                for did in userdata.get("device_ids", []):
                    client.subscribe(f"/app/data/{did}/u")
                print(f"[123 MQTT] {userdata['account']} 已订阅 {len(userdata['device_ids'])} 台设备")

        def on_message(client, userdata, msg):
            global _message_count
            try:
                payload = json.loads(msg.payload.decode("utf-8"))
                topic = msg.topic
                devid = ""
                if "/app/data/" in topic:
                    parts = topic.split("/")
                    if len(parts) >= 4:
                        devid = parts[3]

                if devid:
                    with _data_lock:
                        if devid not in _device_data:
                            _device_data[devid] = {}
                        for dp in payload.get("dataPoints", []):
                            name = dp.get("variableName", dp.get("name", ""))
                            if name:
                                _device_data[devid][name] = dp.get("value")
                                _device_data[devid][f"{name}_time"] = dp.get("time", "")
                        _device_data[devid]["_updateTime"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    _message_count += 1
            except Exception:
                pass

        client.on_connect = on_connect
        client.on_message = on_message

        try:
            client.connect_async(
                _CONFIG["mqtt_server"],
                _CONFIG["mqtt_port"],
                keepalive=60,
            )
            client.loop_start()
            _mqtt_clients.append(client)
        except Exception as e:
            print(f"[123 MQTT] 连接失败: {e}")

    print(f"[123 MCP] MQTT 订阅已启动，{_len_device_info()} 台设备")


def _len_device_info() -> int:
    return len(_device_info)


# ── 配置工具 ─────────────────────────────────────────
@mcp.tool()
def configure(
    accounts_json: str = "",
    base_url: str = "",
    mqtt_server: str = "",
) -> str:
    """
    配置 123 物联网平台连接参数。

    Args:
        accounts_json: 账号列表 JSON, 如 '[{"project":"项目A","account":"user1","password":"pass1"}]'
        base_url: HTTP API 地址
        mqtt_server: MQTT 服务器地址
    """
    global _CONFIG, _mqtt_running

    if base_url:
        _CONFIG["base_url"] = base_url.rstrip("/")
    if mqtt_server:
        _CONFIG["mqtt_server"] = mqtt_server
    if accounts_json:
        try:
            _CONFIG["accounts"] = json.loads(accounts_json)
        except json.JSONDecodeError:
            return json.dumps({"error": True, "message": "accounts_json 格式错误"}, ensure_ascii=False)

    # 重置 MQTT
    _mqtt_running = False
    for c in _mqtt_clients:
        try:
            c.loop_stop()
            c.disconnect()
        except Exception:
            pass
    _mqtt_clients.clear()

    # 保存配置
    try:
        CONFIG_FILE.write_text(
            json.dumps(_CONFIG, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    except Exception:
        pass

    # 启动 MQTT
    threading.Thread(target=_start_mqtt, daemon=True).start()

    return json.dumps({
        "success": True,
        "accounts": len(_CONFIG["accounts"]),
        "base_url": _CONFIG["base_url"],
        "mqtt_server": _CONFIG["mqtt_server"],
    }, ensure_ascii=False)


# ── 状态工具 ─────────────────────────────────────────
@mcp.tool()
def get_status() -> str:
    """获取 123 物联网平台当前状态。"""
    with _data_lock:
        device_count = len(_device_info)
        data_count = len(_device_data)
        online = sum(1 for d in _device_info.values() if d.get("onlineStatus") == "在线")

    return json.dumps({
        "mqtt_running": _mqtt_running,
        "mqtt_clients": len(_mqtt_clients),
        "devices_total": device_count,
        "devices_online": online,
        "devices_with_data": data_count,
        "messages_received": _message_count,
        "accounts": [a.get("project", a["account"]) for a in _CONFIG["accounts"]],
    }, ensure_ascii=False)


# ── 设备查询 ─────────────────────────────────────────
@mcp.tool()
def device_list(project: str = "") -> str:
    """
    列出所有设备。

    Args:
        project: 按项目名筛选（留空返回全部）
    """
    if not _mqtt_running:
        threading.Thread(target=_start_mqtt, daemon=True).start()
        time.sleep(2)

    with _data_lock:
        devs = []
        for did, info in _device_info.items():
            if project and info.get("project") != project:
                continue
            devs.append({
                "devid": did,
                "name": info.get("name", ""),
                "project": info.get("project", ""),
                "groupName": info.get("groupName", ""),
                "template": info.get("template", ""),
                "onlineStatus": info.get("onlineStatus", ""),
                "address": info.get("address", ""),
            })

    return json.dumps({
        "total": len(devs),
        "devices": devs,
    }, ensure_ascii=False, indent=2)


@mcp.tool()
def device_detail(devid: str) -> str:
    """
    获取设备详细信息（含最新实时数据）。

    Args:
        devid: 设备 ID
    """
    if not _mqtt_running:
        threading.Thread(target=_start_mqtt, daemon=True).start()
        time.sleep(2)

    with _data_lock:
        info = _device_info.get(devid, {})
        data = _device_data.get(devid, {})

    if not info:
        return json.dumps({"error": True, "message": f"设备 {devid} 不存在"}, ensure_ascii=False)

    result = {**info, "devid": devid}
    if data:
        result["realtime"] = data

    return json.dumps(result, ensure_ascii=False, indent=2)


# ── 实时数据 ─────────────────────────────────────────
@mcp.tool()
def realtime_data(devid: str) -> str:
    """
    获取设备最新实时数据（MQTT 推送值）。

    Args:
        devid: 设备 ID
    """
    with _data_lock:
        data = _device_data.get(devid, {})
        info = _device_info.get(devid, {})

    if not data:
        return json.dumps({
            "error": True,
            "message": f"设备 {devid} 暂无实时数据",
            "hint": "MQTT 可能未连接或设备未上报"
        }, ensure_ascii=False)

    return json.dumps({
        "devid": devid,
        "name": info.get("name", ""),
        "data": data,
    }, ensure_ascii=False, indent=2)


@mcp.tool()
def realtime_all(project: str = "") -> str:
    """
    获取所有设备的最新实时数据。

    Args:
        project: 按项目名筛选（留空返回全部）
    """
    with _data_lock:
        results = []
        for did, data in _device_data.items():
            info = _device_info.get(did, {})
            if project and info.get("project") != project:
                continue
            results.append({
                "devid": did,
                "name": info.get("name", ""),
                "project": info.get("project", ""),
                "data": data,
            })

    return json.dumps({
        "total": len(results),
        "devices": results,
    }, ensure_ascii=False, indent=2)


# ── 告警查询 ─────────────────────────────────────────
@mcp.tool()
def device_alarms(devid: str = "") -> str:
    """
    查询设备告警状态（从设备信息中提取）。

    Args:
        devid: 设备 ID（留空查全部有告警的设备）
    """
    with _data_lock:
        if devid:
            info = _device_info.get(devid, {})
            # 从设备状态提取告警
            alarms = []
            # 检查实时数据中是否有告警相关字段
            data = _device_data.get(devid, {})
            for key, val in data.items():
                if "alarm" in key.lower() or "报警" in key:
                    alarms.append({"field": key, "value": val})
            return json.dumps({
                "devid": devid,
                "name": info.get("name", ""),
                "onlineStatus": info.get("onlineStatus", ""),
                "alarms": alarms,
            }, ensure_ascii=False, indent=2)
        else:
            # 查全部离线设备
            offline = []
            for did, info in _device_info.items():
                if info.get("onlineStatus") != "在线":
                    offline.append({
                        "devid": did,
                        "name": info.get("name", ""),
                        "project": info.get("project", ""),
                    })
            return json.dumps({
                "offline_devices": len(offline),
                "devices": offline,
            }, ensure_ascii=False, indent=2)


# ── 通用 API 调用 ────────────────────────────────────
@mcp.tool()
def api_call(method: str, path: str, params: str = "{}", json_body: str = "{}") -> str:
    """
    直接调用任意 123 HTTP API 端点。

    Args:
        method: HTTP 方法 (GET/POST)
        path: API 路径 (如 /dev/getDevs)
        params: URL 参数 JSON
        json_body: 请求体 JSON
    """
    if not _CONFIG["accounts"]:
        return json.dumps({"error": True, "message": "未配置账号"}, ensure_ascii=False)

    # 用第一个账号的 token
    acc = _CONFIG["accounts"][0]
    token = _tokens.get(acc["account"])
    if not token:
        token = _login(acc["account"], acc["password"])
        if not token:
            return json.dumps({"error": True, "message": "登录失败"}, ensure_ascii=False)
        _tokens[acc["account"]] = token

    base_url = _CONFIG["base_url"]
    headers = {"Content-Type": "application/json", "token": token}

    try:
        p = json.loads(params) if params != "{}" else None
        j = json.loads(json_body) if json_body != "{}" else None
    except json.JSONDecodeError as e:
        return json.dumps({"error": True, "message": f"JSON 解析失败: {e}"}, ensure_ascii=False)

    try:
        if method.upper() == "GET":
            resp = httpx.get(f"{base_url}{path}", params=p, headers=headers, verify=False, timeout=30)
        else:
            resp = httpx.post(f"{base_url}{path}", params=p, json=j, headers=headers, verify=False, timeout=30)
        return json.dumps(resp.json(), ensure_ascii=False, indent=2, default=str)
    except Exception as e:
        return json.dumps({"error": True, "message": str(e)}, ensure_ascii=False)


# ── 项目统计 ─────────────────────────────────────────
@mcp.tool()
def project_summary() -> str:
    """按项目统计设备数量和在线状态。"""
    with _data_lock:
        projects: dict = {}
        for did, info in _device_info.items():
            proj = info.get("project", "unknown")
            if proj not in projects:
                projects[proj] = {"total": 0, "online": 0, "offline": 0}
            projects[proj]["total"] += 1
            if info.get("onlineStatus") == "在线":
                projects[proj]["online"] += 1
            else:
                projects[proj]["offline"] += 1

    return json.dumps({
        "projects": projects,
        "total_devices": len(_device_info),
    }, ensure_ascii=False, indent=2)


# ── 启动入口 ─────────────────────────────────────────
if __name__ == "__main__":
    print("=" * 55)
    print("  123 物联网平台 MCP Server")
    print("=" * 55)

    if _CONFIG["accounts"]:
        print(f"  [INFO] 配置了 {len(_CONFIG['accounts'])} 个账号")
        for a in _CONFIG["accounts"]:
            print(f"    - {a.get('project', a['account'])}")
        print(f"  [INFO] 正在启动 MQTT 订阅...")
        threading.Thread(target=_start_mqtt, daemon=True).start()
    else:
        print("  [INFO] 未配置账号")
        print("  使用 configure() 设置: configure(accounts_json='[...]')")

    print("=" * 55)
    mcp.run(transport="stdio")
