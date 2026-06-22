"""
金鹰物业安全管理系统 MCP Server v3
====================================
通过 fastmcp 封装金鹰安全管理系统(Snowy 1.8)的全部操作。
28个工具, 覆盖安全管控14子模块 + 系统应用 + 设备监测。
支持多用户: 每个员工配置自己的账号密码，token独立缓存。

CRUD铁律: 先 list 拉全量 → 列给用户 → 确认后执行

配置方式(优先级从高到低):
  1. 工作目录下的 config.json
  2. 环境变量 JY_USERNAME / JY_PASSWORD / JY_BASE_URL
  3. 内置默认值

启动: python server.py
"""
import json
import os
import time
import hashlib
from pathlib import Path
from typing import Optional

import httpx
from fastmcp import FastMCP

# ── 配置加载 ─────────────────────────────────────────
CONFIG_DIR = Path(__file__).parent
CONFIG_FILE = CONFIG_DIR / "config.json"


def _load_config() -> dict:
    """加载配置: config.json > 环境变量 > 默认值"""
    cfg = {
        "base_url": "http://safety.jinying.com:18181",
        "username": "",
        "password": "",
    }

    # 1. 环境变量
    for key in ("base_url", "username", "password"):
        env_key = f"JY_{key.upper()}"
        if os.environ.get(env_key):
            cfg[key] = os.environ[env_key]

    # 2. config.json 覆盖
    if CONFIG_FILE.exists():
        try:
            file_cfg = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
            cfg.update(file_cfg)
        except Exception:
            pass

    return cfg


_CONFIG = _load_config()

BASE_URL = _CONFIG["base_url"].rstrip("/")
USERNAME = _CONFIG["username"]
PASSWORD = _CONFIG["password"]

# Token缓存路径: 用账号+URL的hash区分不同用户
_token_suffix = hashlib.md5(f"{USERNAME}@{BASE_URL}".encode()).hexdigest()[:8]
TOKEN_FILE = CONFIG_DIR / f"token_{_token_suffix}.json"

# ── MCP Server ──────────────────────────────────────
mcp = FastMCP("金鹰安全管理系统")

_token_cache: Optional[dict] = None
_client: Optional[httpx.Client] = None


# ── Token 管理 ──────────────────────────────────────
def _load_token() -> dict:
    """从缓存加载token，过期则重新登录"""
    global _token_cache

    # 检查内存缓存
    if _token_cache and _token_cache.get("expire", 0) > int(time.time() * 1000) + 600000:
        return _token_cache

    # 检查文件缓存
    if TOKEN_FILE.exists():
        try:
            cached = json.loads(TOKEN_FILE.read_text(encoding="utf-8"))
            if cached.get("expire", 0) > int(time.time() * 1000) + 600000:
                _token_cache = cached
                return cached
        except Exception:
            pass

    # 重新登录
    return _do_login()


def _do_login() -> dict:
    """登录获取token: 先API直登, 失败则无头浏览器自动登录"""
    global _token_cache

    if not USERNAME or not PASSWORD:
        raise RuntimeError(
            "未配置账号密码。请:\n"
            "  1. 创建 config.json: {\"username\":\"你的账号\",\"password\":\"你的密码\"}\n"
            "  2. 或设置环境变量: JY_USERNAME / JY_PASSWORD\n"
        )

    # 方式1: API直登
    with httpx.Client(base_url=BASE_URL, timeout=30) as c:
        for path, body in [
            ("/api/login", {"account": USERNAME, "password": PASSWORD}),
            ("/api/auth/login", {"account": USERNAME, "password": PASSWORD, "grant_type": "password"}),
        ]:
            try:
                resp = c.post(path, json=body)
                data = resp.json()
                if data.get("success"):
                    return _handle_login_success(data)
            except Exception:
                continue

    # 方式2: 无头浏览器自动登录 (兜底方案, 无需人工干预)
    print(f"[MCP] API直登失败, 启动无头浏览器自动登录...")
    return _browser_login()


def _browser_login() -> dict:
    """Playwright无头浏览器自动登录, 提取token"""
    global _token_cache

    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        raise RuntimeError(
            "自动登录需要 playwright。安装: pip install playwright && playwright install chromium\n"
            "临时方案: 浏览器手动登录后使用 configure(token='eyJ...') 设置token"
        )

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()

        try:
            # 访问登录页
            page.goto(f"{BASE_URL}/user/login", wait_until="networkidle", timeout=30000)

            # 填表 (Snowy登录页)
            page.fill('input[placeholder*="账号"], input[type="text"]:first-of-type', USERNAME)
            page.fill('input[type="password"]', PASSWORD)

            # 点击登录按钮 (注意空格 "确 定")
            page.click('button:has-text("确 定"), button[type="submit"]')

            # 等待跳转到主页面 (workplace或welcome都行)
            page.wait_for_url("**/workplace**", timeout=15000)

            # 提取token
            token_str = page.evaluate("localStorage.getItem('pro__Access-Token')")
            browser.close()

            if not token_str:
                raise RuntimeError("登录后未获取到Token (localStorage为空)")

            token_data = json.loads(token_str)
            result = {
                "value": token_data["value"],
                "expire": token_data.get("expire", int(time.time() * 1000) + 86400000),
                "user": {"name": USERNAME},
            }

            _token_cache = result
            try:
                TOKEN_FILE.write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")
            except Exception:
                pass

            print(f"[MCP] 无头浏览器登录成功: {USERNAME}")
            return result

        except Exception as e:
            browser.close()
            raise RuntimeError(f"浏览器自动登录失败: {e}\n"
                               f"请检查账号密码, 或手动登录后使用 configure(token='eyJ...') 设置token")


def _handle_login_success(data: dict) -> dict:
    """处理登录成功响应"""
    global _token_cache
    token_data = data["data"]
    token_value = token_data.get("token", token_data.get("access_token", ""))
    expire = token_data.get("expire", int(time.time() * 1000) + 86400000)
    user_info = token_data.get("user", {})

    result = {
        "value": token_value,
        "expire": expire,
        "user": user_info,
    }

    _token_cache = result
    try:
        TOKEN_FILE.write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")
    except Exception:
        pass

    return result


def _get_client() -> httpx.Client:
    """获取带认证的HTTP客户端"""
    global _client
    token = _load_token()
    headers = {
        "Authorization": f"Bearer {token['value']}",
        "Content-Type": "application/json",
    }
    _client = httpx.Client(base_url=BASE_URL, headers=headers, timeout=30)
    return _client


def _api(method: str, path: str, params: dict = None, json_body: dict = None) -> dict:
    """通用API调用"""
    c = _get_client()
    if method == "GET":
        resp = c.get(path, params=params)
    elif method == "POST":
        resp = c.post(path, params=params, json=json_body)
    else:
        raise ValueError(f"Unsupported method: {method}")

    data = resp.json()
    if not data.get("success"):
        return {"error": True, "code": data.get("code"), "message": data.get("message", "请求失败")}
    return data.get("data", data)


# ── 配置工具 ────────────────────────────────────────
@mcp.tool()
def configure(
    username: str = "",
    password: str = "",
    token: str = "",
    base_url: str = "",
) -> str:
    """
    配置MCP连接参数。首次使用或切换账号时调用。

    三种使用方式:
      1. 提供账号密码, 自动登录: configure(username="zhangsan", password="xxx")
      2. 手动提供已获取的token: configure(token="eyJhbG...")
      3. 修改服务器地址: configure(base_url="http://192.168.1.100:18181")

    Args:
        username: 登录账号
        password: 登录密码
        token: 手动提供的Bearer Token(从浏览器localStorage获取)
        base_url: 服务器地址,默认 http://safety.jinying.com:18181

    Returns:
        配置结果
    """
    global USERNAME, PASSWORD, BASE_URL, _token_cache, _client, TOKEN_FILE, _token_suffix

    changed = []

    if base_url:
        BASE_URL = base_url.rstrip("/")
        changed.append(f"服务器地址 -> {BASE_URL}")

    if token:
        _token_cache = {
            "value": token,
            "expire": int(time.time() * 1000) + 86400000,
            "user": {"name": "manual"},
        }
        _client = None
        # 保存token
        TOKEN_FILE.write_text(json.dumps(_token_cache, ensure_ascii=False), encoding="utf-8")
        return json.dumps({"success": True, "message": "Token已手动设置", "expire_hint": "约24小时"}, ensure_ascii=False)

    if username:
        USERNAME = username
        changed.append(f"账号 -> {username}")
    if password:
        PASSWORD = password
        changed.append("密码已更新")

    # 更新token文件路径
    _token_suffix = hashlib.md5(f"{USERNAME}@{BASE_URL}".encode()).hexdigest()[:8]
    TOKEN_FILE = CONFIG_DIR / f"token_{_token_suffix}.json"
    _token_cache = None
    _client = None

    # 保存配置
    cfg = {"base_url": BASE_URL, "username": USERNAME, "password": PASSWORD}
    try:
        CONFIG_FILE.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")
        changed.append("配置已保存到 config.json")
    except Exception as e:
        changed.append(f"配置保存失败: {e}")

    # 尝试登录
    if USERNAME and PASSWORD:
        try:
            token_data = _load_token()
            user_name = token_data.get("user", {}).get("name", USERNAME)
            changed.append(f"登录成功! 当前用户: {user_name}")
        except Exception as e:
            changed.append(f"登录失败: {e}")

    return json.dumps({"success": True, "changes": changed}, ensure_ascii=False)


@mcp.tool()
def get_status() -> str:
    """
    查看当前连接状态: 登录用户、权限、token有效期。

    Returns:
        状态信息
    """
    try:
        token = _load_token()
        expire_ts = token.get("expire", 0)
        expire_str = time.strftime("%Y-%m-%d %H:%M", time.localtime(expire_ts / 1000))
        remain_hours = max(0, (expire_ts / 1000 - time.time()) / 3600)

        # 获取用户信息
        user_name = token.get("user", {}).get("name", "未知")
        user_id = token.get("user", {}).get("id", "")

        return json.dumps({
            "logged_in": True,
            "username": user_name,
            "user_id": user_id,
            "base_url": BASE_URL,
            "token_expire": expire_str,
            "remain_hours": round(remain_hours, 1),
        }, ensure_ascii=False)
    except Exception as e:
        return json.dumps({
            "logged_in": False,
            "error": str(e),
            "hint": "请使用 configure 工具设置账号密码或token",
        }, ensure_ascii=False)


# ── 通用查询工具 ────────────────────────────────────
@mcp.tool()
def api_call(
    method: str,
    path: str,
    params: str = "",
    body: str = "",
) -> str:
    """
    直接调用金鹰安全管理系统的任意API。

    Args:
        method: HTTP方法 (GET/POST)
        path: API路径, 如 /api/allRisk/page
        params: URL查询参数, 格式: key1=val1&key2=val2
        body: JSON请求体(POST时使用)

    Returns:
        API响应的JSON字符串
    """
    param_dict = {}
    if params:
        for pair in params.split("&"):
            if "=" in pair:
                k, v = pair.split("=", 1)
                param_dict[k.strip()] = v.strip()

    body_dict = None
    if body:
        try:
            body_dict = json.loads(body)
        except json.JSONDecodeError:
            body_dict = {"raw": body}

    result = _api(method, path, params=param_dict, json_body=body_dict)
    return json.dumps(result, ensure_ascii=False, indent=2)


# ── 列表类工具: 分页查询 ─────────────────────────────
@mcp.tool()
def list_data(module: str, page: int = 1, page_size: int = 10, filters: str = "") -> str:
    """
    查询各模块的分页列表数据。

    Args:
        module: 模块标识
        page: 页码, 默认1
        page_size: 每页条数, 默认10
        filters: 额外筛选参数, 格式: key1=val1&key2=val2

    模块标识:
        安全管控: allRisk fix audit planOwn yyqx publish ledgerAudit fireFile
                 quality accident accidentCase weather assessment guard courseware
                 maintainTask maintainModel workArea workTicket riskName notice
        设备监测: deviceThreshold devicePoint fireData waterData fireAlarm waterAlarm
        系统应用: org user position

    Returns:
        JSON格式的分页数据
    """
    api_map = {
        "allRisk": ("GET", "/api/allRisk/page"),
        "fix": ("GET", "/api/fix/page"),
        "audit": ("GET", "/api/audit/page"),
        "planOwn": ("GET", "/api/planOwn/page"),
        "yyqx": ("GET", "/api/plan/yyqx/page"),
        "publish": ("GET", "/api/safetyLedgerPublish/page"),
        "ledgerAudit": ("GET", "/api/safetyLedgerAudit/page"),
        "fireFile": ("GET", "/api/safetyFireFile/page"),
        "quality": ("GET", "/api/quality/task/page"),
        "accident": ("GET", "/api/safety/accident/page"),
        "accidentCase": ("GET", "/api/safety/accident/case/page"),
        "weather": ("GET", "/api/safety/weather/page"),
        "assessment": ("GET", "/api/assessment/page"),
        "guard": ("GET", "/api/guard/page"),
        "courseware": ("GET", "/api/v2/safety/train/courseware/page"),
        "maintainTask": ("GET", "/api/maintainTask/page"),
        "maintainModel": ("GET", "/api/maintainModel/page"),
        "workArea": ("GET", "/api/safety/work/area/page"),
        "workTicket": ("GET", "/api/safety/work/ticket/page"),
        "deviceThreshold": ("GET", "/api/device/data/water/getDetailList"),
        "devicePoint": ("GET", "/api/device/point/fire/page"),
        "fireData": ("GET", "/api/device/data/fire/page"),
        "waterData": ("GET", "/api/device/data/water/page"),
        "fireAlarm": ("GET", "/api/alarm/warning/fire/pressure/page"),
        "waterAlarm": ("GET", "/api/alarm/warning/water/pressure/page"),
        "org": ("GET", "/api/sysOrg/page"),
        "user": ("GET", "/api/sysUser/page"),
        "position": ("GET", "/api/sysPos/page"),
        "riskName": ("GET", "/api/safety/risk/name/page"),
        "notice": ("GET", "/api/sysNotice/received"),
    }

    if module not in api_map:
        return json.dumps({"error": True, "message": f"未知模块: {module}", "available": list(api_map.keys())}, ensure_ascii=False)

    method, path = api_map[module]
    params = {"pageNo": page, "pageSize": page_size}
    # 解析额外筛选参数
    if filters:
        for pair in filters.split("&"):
            if "=" in pair:
                k, v = pair.split("=", 1)
                params[k.strip()] = v.strip()
    result = _api(method, path, params=params)
    return json.dumps(result, ensure_ascii=False, indent=2)


# ── 统计类工具 ───────────────────────────────────────
@mcp.tool()
def get_statistics(category: str) -> str:
    """获取统计数据。类别: workplace/hidden_danger/device/maintain/weather"""
    results = {}
    c = _get_client()

    if category == "workplace":
        try:
            results["plans"] = c.get("/api/planOwn/planData", params={"searchStatus": "1"}).json().get("data", {})
        except Exception: pass
        try:
            results["risks"] = c.post("/api/allRisk/index/statistics", json={}).json().get("data", {})
        except Exception: pass
        try:
            results["devices"] = c.get("/api/device/statistics/total").json().get("data", {})
        except Exception: pass
    elif category == "hidden_danger":
        results = c.get("/api/allRisk/statistics", params={"searchStatus": "1"}).json().get("data", {})
    elif category == "device":
        results = c.get("/api/device/statistics/total").json().get("data", {})
    elif category == "maintain":
        results = c.get("/api/maintainTask/maintainTaskData").json().get("data", {})
    elif category == "weather":
        results = c.get("/api/safety/weather/now").json().get("data", {})
    else:
        return json.dumps({"error": True, "message": f"未知类别: {category}", "available": ["workplace","hidden_danger","device","maintain","weather"]}, ensure_ascii=False)

    return json.dumps(results, ensure_ascii=False, indent=2)


# ── 组织架构 ────────────────────────────────────────
@mcp.tool()
def get_org_tree(all_org: bool = False) -> str:
    """获取组织架构树。all_org: 是否含全部组织"""
    result = _api("GET", "/api/sysOrg/tree", params={"allOrgData": str(all_org).lower()})
    return json.dumps(result, ensure_ascii=False, indent=2)


# ── 详情查询 ────────────────────────────────────────
@mcp.tool()
def get_detail(module: str, record_id: str) -> str:
    """获取记录详情。模块: fix/audit/planOwn/fireFile/accident/workTicket/devicePoint/maintainTask/weather"""
    api_map = {
        "fix": ("GET", "/api/fix/detail"),
        "audit": ("GET", "/api/audit/detail"),
        "planOwn": ("GET", "/api/planOwn/detail"),
        "fireFile": ("GET", "/api/safetyFireFile/detail"),
        "accident": ("GET", "/api/safety/accident/detail"),
        "workTicket": ("GET", "/api/safety/work/ticket/detail"),
        "devicePoint": ("GET", "/api/device/point/fire/detail"),
        "maintainTask": ("GET", "/api/maintainTask/taskDetail"),
        "weather": ("GET", "/api/safety/weather/detail"),
    }
    if module not in api_map:
        return json.dumps({"error": True, "available": list(api_map.keys())}, ensure_ascii=False)
    method, path = api_map[module]
    result = _api(method, path, params={"id": record_id})
    return json.dumps(result, ensure_ascii=False, indent=2)


# ── 搜索 ────────────────────────────────────────────
@mcp.tool()
def search_plans(keyword: str = "", status: str = "") -> str:
    """搜索安全履职计划"""
    params = {}
    if keyword: params["searchText"] = keyword
    if status: params["searchStatus"] = status
    result = _api("GET", "/api/planOwn/search", params=params)
    return json.dumps(result, ensure_ascii=False, indent=2)


# ── 操作类 ──────────────────────────────────────────
@mcp.tool()
def do_action(module: str, action: str, record_id: str = "", data: str = "{}") -> str:
    """执行操作。格式: module:action。如: publish:add, fix:fix, audit:audit"""
    action_map = {
        ("publish", "add"): "POST /api/safetyLedgerPublish/add",
        ("publish", "edit"): "POST /api/safetyLedgerPublish/edit",
        ("publish", "delete"): "POST /api/safetyLedgerPublish/delete",
        ("ledgerAudit", "audit"): "POST /api/safetyLedgerAudit/audit",
        ("fireFile", "delete"): "POST /api/safetyFireFile/delete",
        ("fix", "add"): "POST /api/fix/add",
        ("fix", "fix"): "POST /api/fix/fix",
        ("audit", "audit"): "POST /api/audit/audit",
        ("riskName", "add"): "POST /api/safety/risk/name/add",
        ("riskName", "edit"): "POST /api/safety/risk/name/edit",
        ("workArea", "add"): "POST /api/safety/work/area/add",
        ("workArea", "edit"): "POST /api/safety/work/area/edit",
        ("workArea", "delete"): "POST /api/safety/work/area/delete",
        ("devicePoint", "edit"): "POST /api/device/point/fire/edit",
        ("devicePoint", "delete"): "POST /api/device/point/fire/delete",
        ("assessment", "save"): "POST /api/assessment/save",
        ("assessment", "submit"): "POST /api/assessment/submit",
        ("guard", "review"): "POST /api/guard/reportReview",
        ("maintainTask", "add"): "POST /api/maintainTask/addTask",
        ("user", "updatePwd"): "POST /api/sysUser/updatePwd",
    }
    key = (module, action)
    if key not in action_map:
        return json.dumps({"error": True, "available": [f"{m}:{a}" for m, a in action_map]}, ensure_ascii=False)
    method_path = action_map[key]
    method, path = method_path.split(" ", 1)
    try:
        body = json.loads(data)
    except json.JSONDecodeError:
        body = {}
    if record_id:
        body["id"] = record_id
    result = _api(method, path, json_body=body)
    return json.dumps(result, ensure_ascii=False, indent=2)


# ── 设备告警 ────────────────────────────────────────
@mcp.tool()
def get_alarms(alarm_type: str = "fire", page: int = 1, page_size: int = 10) -> str:
    """获取设备告警。alarm_type: fire/water"""
    paths = {"fire": "/api/alarm/warning/fire/pressure/page", "water": "/api/alarm/warning/water/pressure/page"}
    result = _api("GET", paths.get(alarm_type, paths["fire"]), params={"pageNo": page, "pageSize": page_size})
    return json.dumps(result, ensure_ascii=False, indent=2)


# ═══════════════════════════════════════════════════════
#  模块化 CRUD 工具 (每模块: list+action)
#  铁律: 先 list 拉全量 → 列出给用户 → 确认后 action
# ═══════════════════════════════════════════════════════

# ── 隐患整改 (risk/fix) ──────────────────────────────
@mcp.tool()
def risk_fix_list(filters: str = "{}") -> str:
    """
    查询隐患整改列表 (8条, 35字段)。
    每执行任何整改操作前必须先调此工具。

    filters: JSON参数, 如 '{"riskStatus":"2"}' 筛选已整改
    默认分页: pageNo=1, pageSize=20

    完整字段(35个):
      id, orgId, orgName, riskName(隐患名称), riskNameId, inspectType(检查类型),
      riskLevel(隐患等级), responsibleUser(责任人ID), responsibleUserName,
      rectificationTime(整改时间), riskDescript(隐患描述), riskPhoto(隐患照片ID),
      riskPhotoPath, recordId, rectificationMeasure(整改措施),
      rectificationPhoto(整改照片ID), rectificationPhotoPath,
      checkStatus(核查状态), checkDescript(核查描述), completionTime(完成时间),
      riskStatus(隐患状态: 1=待整改, 2=已整改), delayDay, delayStatus,
      delayRemark, createUserName, createTime, createUser, updateUser,
      recordCreateTime, delayFlag, remainingDays, sort
    """
    params = json.loads(filters) if filters != "{}" else {}
    if "pageNo" not in params:
        params["pageNo"] = 1
    if "pageSize" not in params:
        params["pageSize"] = 20
    return json.dumps(_api("GET", "/api/fix/page", params=params),
                      ensure_ascii=False, indent=2, default=str)


@mcp.tool()
def risk_fix_submit(record_id: str, data_json: str) -> str:
    """
    提交隐患整改 (修改整改信息+提交)。

    必填: record_id (整改记录ID, 从 risk_fix_list 获取)
    data_json: JSON, 常用字段:
      rectificationMeasure: 整改措施
      rectificationPhotoPath: 整改照片路径
      checkDescript: 核查描述
      提交后 checkStatus 会变更

    例: '{"rectificationMeasure":"已更换灭火器","checkDescript":"确认完成"}'
    """
    data = json.loads(data_json)
    data["id"] = record_id
    return json.dumps(_api("POST", "/api/fix/fix", json_body=data),
                      ensure_ascii=False, indent=2)


# ── 隐患名称 (safety/risk/name) ─────────────────────
@mcp.tool()
def risk_name_list() -> str:
    """
    查询全部隐患名称 (17条, 6字段)。
    字段: id, riskName(隐患名称), createTime, createUser, updateTime, updateUser
    """
    return json.dumps(_api("GET", "/api/safety/risk/name/list"),
                      ensure_ascii=False, indent=2)


@mcp.tool()
def risk_name_add(risk_name: str) -> str:
    """新增隐患名称。risk_name: 名称字符串"""
    return json.dumps(_api("POST", "/api/safety/risk/name/add", json_body={"riskName": risk_name}),
                      ensure_ascii=False, indent=2)


@mcp.tool()
def risk_name_edit(name_id: str, risk_name: str) -> str:
    """修改隐患名称。name_id: ID, risk_name: 新名称"""
    return json.dumps(_api("POST", "/api/safety/risk/name/edit", json_body={"id": name_id, "riskName": risk_name}),
                      ensure_ascii=False, indent=2)


# ── 设备点位 (device/point/fire) ────────────────────
@mcp.tool()
def device_point_list(filters: str = "{}") -> str:
    """
    查询消防设备点位 (20315条, 13字段)。
    
    字段: id, deviceId, fireSystemType, fireSystemName, fireComponentType,
          fireComponentName, deviceNo, loopNo, pointNo, componentAddress,
          position, orgName, deviceName
    筛选: '{"orgName":"南京"}' 按组织模糊匹配
    """
    params = json.loads(filters) if filters != "{}" else None
    if params is None: params = {"pageSize": 50}
    return json.dumps(_api("GET", "/api/device/point/fire/page", params=params),
                      ensure_ascii=False, indent=2, default=str)


# ── 维保任务 (maintainTask) ──────────────────────────
@mcp.tool()
def maintain_task_list(filters: str = "{}") -> str:
    """
    查询维保任务列表 (30条, 24字段)。

    完整字段(24个):
      id, type(任务类型), taskYear(任务年份), orgId(组织ID),
      startDate(开始日期), endDate(结束日期), status(状态),
      taskName(任务名称), fileId(文件ID), taskSuggestion(任务建议),
      checkResult(检查结果), checkSuggestion(检查建议),
      reportReason(上报原因), taskHours(任务时长),
      userNames(用户名列表), orgName(组织名称), points(点位列表),
      fileName(文件名), lastStatus(最后状态), reportingList(上报列表),
      createTime, createUser, updateTime, updateUser
    """
    params = json.loads(filters) if filters != "{}" else {}
    if "pageNo" not in params:
        params["pageNo"] = 1
    if "pageSize" not in params:
        params["pageSize"] = 20
    return json.dumps(_api("GET", "/api/maintainTask/page", params=params),
                      ensure_ascii=False, indent=2, default=str)


@mcp.tool()
def maintain_task_add(data_json: str) -> str:
    """
    新增维保任务。

    必填: taskName(任务名称), taskYear(年份), orgId(组织ID, 先调 get_org_tree),
          type(任务类型), startDate(开始日期), endDate(结束日期)
    
    例: '{"taskName":"季度消防检查","taskYear":"2026","orgId":"123","type":"1","startDate":"2026-06-01","endDate":"2026-06-30"}'
    """
    return json.dumps(_api("POST", "/api/maintainTask/addTask", json_body=json.loads(data_json)),
                      ensure_ascii=False, indent=2)


# ── 作业区域 (safety/work/area) ─────────────────────
@mcp.tool()
def work_area_list() -> str:
    """查询作业区域 (10字段: id,orgId,orgName,workArea,managerUserId,managerUserName,projectUserId,projectUserName,orgUserId,orgUserName)"""
    return json.dumps(_api("GET", "/api/safety/work/area/page"),
                      ensure_ascii=False, indent=2)


@mcp.tool()
def work_area_add(data_json: str) -> str:
    """
    新增作业区域。

    必填: orgId(组织ID), workArea(区域名称), managerUserId(负责人ID)
    例: '{"orgId":"123","workArea":"A区天台","managerUserId":"456"}'
    """
    return json.dumps(_api("POST", "/api/safety/work/area/add", json_body=json.loads(data_json)),
                      ensure_ascii=False, indent=2)


@mcp.tool()
def work_area_edit(area_id: str, data_json: str) -> str:
    """修改作业区域。area_id: ID, data_json: 字段"""
    data = json.loads(data_json); data["id"] = area_id
    return json.dumps(_api("POST", "/api/safety/work/area/edit", json_body=data),
                      ensure_ascii=False, indent=2)


@mcp.tool()
def work_area_delete(area_id: str) -> str:
    """删除作业区域。area_id: ID"""
    return json.dumps(_api("POST", "/api/safety/work/area/delete", json_body={"id": area_id}),
                      ensure_ascii=False, indent=2)


# ── 作业票 (safety/work/ticket) ─────────────────────
@mcp.tool()
def work_ticket_list(filters: str = "{}") -> str:
    """
    查询作业票列表 (15条, 14字段)。

    完整字段(14个):
      id, orgName(组织名称), ticketType(票类型), ticketFireType(动火类型),
      ticketHighType(高处类型), workBeginTime(开始时间), workEndTime(结束时间),
      applyUserId(申请人ID), applyUserName(申请人姓名), applyUserPhone(申请人电话),
      workCompany(作业单位), custodyUserName(监护人), ticketStatus(票状态), remark(备注)
    """
    params = json.loads(filters) if filters != "{}" else {}
    if "pageNo" not in params:
        params["pageNo"] = 1
    if "pageSize" not in params:
        params["pageSize"] = 20
    return json.dumps(_api("GET", "/api/safety/work/ticket/page", params=params),
                      ensure_ascii=False, indent=2, default=str)


# ── 文档发布 (safetyLedgerPublish) ──────────────────
@mcp.tool()
def document_publish_list(filters: str = "{}") -> str:
    """查询文档发布列表"""
    params = json.loads(filters) if filters != "{}" else {}
    if "pageNo" not in params:
        params["pageNo"] = 1
    if "pageSize" not in params:
        params["pageSize"] = 20
    return json.dumps(_api("GET", "/api/safetyLedgerPublish/page", params=params),
                      ensure_ascii=False, indent=2, default=str)


# ── 值班查岗 (guard) ─────────────────────────────────
@mcp.tool()
def guard_list(filters: str = "{}") -> str:
    """
    查询值班查岗记录 (2267条, 18字段)。

    完整字段(18个):
      id, orgId(组织ID), userId(用户ID), respondTime(响应时间),
      respondResult(响应结果), orgName(组织名称), userName(用户名),
      mobile(手机号), reportingStatus(上报状态), reportingContent(上报内容),
      reportingDate(上报日期), fileIds(文件ID), reviewContent(审核内容),
      unqualifiedContent(不合格内容), createTime, createUser, updateTime, updateUser
    """
    params = json.loads(filters) if filters != "{}" else {}
    if "pageNo" not in params:
        params["pageNo"] = 1
    if "pageSize" not in params:
        params["pageSize"] = 50
    return json.dumps(_api("GET", "/api/guard/page", params=params),
                      ensure_ascii=False, indent=2, default=str)


# ── 用户管理 (sysUser) ──────────────────────────────
@mcp.tool()
def user_list(filters: str = "{}") -> str:
    """
    查询用户列表 (105条, 13字段)。

    完整字段(13个):
      id, account(登录账号), nickName(昵称), name(姓名),
      avatar(头像), birthday(生日), sex(性别), email(邮箱),
      phone(手机号), tel(电话), sysEmpInfo(员工信息:{jobNum,orgId,orgName}),
      status(状态), employeeId(员工编号)
    """
    params = json.loads(filters) if filters != "{}" else {}
    if "pageNo" not in params:
        params["pageNo"] = 1
    if "pageSize" not in params:
        params["pageSize"] = 20
    return json.dumps(_api("GET", "/api/sysUser/page", params=params),
                      ensure_ascii=False, indent=2, default=str)


# ── 岗位管理 (sysPos) ───────────────────────────────
@mcp.tool()
def position_list(filters: str = "{}") -> str:
    """
    查询岗位列表 (35条, 10字段)。

    完整字段(10个):
      id, name(岗位名称), code(岗位编码), sort(排序),
      remark(备注), status(状态), createTime, createUser, updateTime, updateUser
    """
    params = json.loads(filters) if filters != "{}" else {}
    if "pageNo" not in params:
        params["pageNo"] = 1
    if "pageSize" not in params:
        params["pageSize"] = 20
    return json.dumps(_api("GET", "/api/sysPos/page", params=params),
                      ensure_ascii=False, indent=2, default=str)


# ── 模块索引 (list_api_modules 补充) ──────────────────
@mcp.tool()
def list_crud_modules() -> str:
    """
    列出所有可用的模块化 CRUD 工具。

    每个模块遵循铁律: 先 list 拉全量 → 列给用户 → 确认后 action
    """
    return """
## 金鹰安全 MCP 模块化工具

### 隐患整改 (risk_fix_*)
  risk_fix_list           - 列表 (8条)
  risk_fix_submit         - 提交整改

### 隐患名称 (risk_name_*)
  risk_name_list          - 列表 (17条)
  risk_name_add           - 新增
  risk_name_edit          - 修改

### 设备点位 (device_point_*)
  device_point_list       - 列表 (20315条, 分页)

### 维保任务 (maintain_task_*)
  maintain_task_list      - 列表 (30条)
  maintain_task_add       - 新增

### 作业区域 (work_area_*)
  work_area_list          - 列表
  work_area_add           - 新增
  work_area_edit          - 修改
  work_area_delete        - 删除

### 作业票 (work_ticket_*)
  work_ticket_list        - 列表

### 文档发布 (document_publish_*)
  document_publish_list   - 列表

### 值班查岗 (guard_*)
  guard_list              - 列表 (2267条)

### 用户/岗位 (user_*/position_*)
  user_list               - 用户列表 (105条)
  position_list           - 岗位列表 (35条)

### 通用工具
  api_call                - 直接调用任意API
  get_detail              - 获取详情 (fix/audit/fireFile/accident/workTicket等)
  get_statistics          - 统计 (workplace/hidden_danger/device/maintain/weather)
  get_org_tree            - 组织架构树
  get_alarms              - 告警查询
  search_plans            - 计划搜索
"""


# ── 运行 ────────────────────────────────────────────
if __name__ == "__main__":
    print("=" * 55)
    print("  金鹰物业安全管理系统 MCP Server v3")
    print(f"  {BASE_URL}")
    print("=" * 55)

    if USERNAME and PASSWORD:
        try:
            token = _load_token()
            user = token.get("user", {}).get("name", USERNAME)
            expire = time.strftime("%m-%d %H:%M", time.localtime(token["expire"] / 1000))
            print(f"  [OK] 已登录: {user}  Token有效期至: {expire}")
        except Exception as e:
            print(f"  [WARN] 自动登录失败: {e}")
            print(f"  请用 configure 工具设置账号密码或token")
    else:
        print(f"  [INFO] 未配置账号密码")
        print(f"  使用 configure 工具设置: configure(username='xxx', password='xxx')")
        print(f"  或从浏览器获取token后: configure(token='eyJhbG...')")

    print("=" * 55)
    mcp.run()