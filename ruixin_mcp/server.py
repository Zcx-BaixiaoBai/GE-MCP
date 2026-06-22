"""
瑞信电表系统 MCP Server
========================
智慧预付费管控系统 (瑞信) 的 MCP 服务封装。
通过 fastmcp 暴露全部 API 操作给 AI Agent。

特性:
  - RSA 加密密码自动登录
  - Bearer Token 缓存复用
  - Token 过期时无头浏览器自动登录 (Playwright 兜底)
  - 每员工独立配置, 互不干扰
  - 模块化工具: 基础数据 / 预付费 / 设备信号 / 能源 / 大屏

启动: python server.py

配置:
  config.json > 环境变量 > 内置默认值
"""
import json
import os
import sys
import time
import hashlib
import base64
from pathlib import Path
from typing import Optional

import httpx
from Crypto.PublicKey import RSA
from Crypto.Cipher import PKCS1_v1_5
from fastmcp import FastMCP

# ── 配置加载 ─────────────────────────────────────────
CONFIG_DIR = Path(__file__).parent
CONFIG_FILE = CONFIG_DIR / "config.json"

PUB_KEY_B64 = (
    "MIGfMA0GCSqGSIb3DQEBAQUAA4GNADCBiQKBgQDBX6ofbahoCvHPv7GNORBfghGbyGExw"
    "qJaHHc6BzbDj5vUz94DNKHRggqiBnpW43ks/47kZP1i0Yk1ar1lSZUZTr4POgoHM3s8"
    "UfxnQ/0190lmonMeULAHjH+tV3ry+rVMJTKpQdiSMpMvK070rP6iD3z7QWcNMYOpZtLVUE5c1QIDAQAB"
)


def _load_config() -> dict:
    """加载配置: config.json > 环境变量 > 默认值"""
    cfg = {
        "base_url": "http://netge.czrxdzonline.cn",
        "username": "",
        "password": "",
    }
    for key in ("base_url", "username", "password"):
        env_key = f"RX_{key.upper()}"
        if os.environ.get(env_key):
            cfg[key] = os.environ[env_key]
    if CONFIG_FILE.exists():
        try:
            cfg.update(json.loads(CONFIG_FILE.read_text(encoding="utf-8")))
        except Exception:
            pass
    return cfg


_CONFIG = _load_config()
BASE_URL = _CONFIG["base_url"].rstrip("/")
USERNAME = _CONFIG["username"]
PASSWORD = _CONFIG["password"]

_token_suffix = hashlib.md5(f"{USERNAME}@{BASE_URL}".encode()).hexdigest()[:8]
TOKEN_FILE = CONFIG_DIR / f"token_{_token_suffix}.json"

# ── MCP Server ──────────────────────────────────────
mcp = FastMCP("瑞信电表预付费系统")

_token_cache: Optional[dict] = None


# ── RSA 加密 ────────────────────────────────────────
def _rsa_encrypt(text: str) -> str:
    """用系统公钥 RSA 加密文本"""
    rsa_key = RSA.import_key(
        "-----BEGIN PUBLIC KEY-----\n" + PUB_KEY_B64 + "\n-----END PUBLIC KEY-----"
    )
    cipher = PKCS1_v1_5.new(rsa_key)
    return base64.b64encode(cipher.encrypt(text.encode())).decode()


# ── Token 管理 ──────────────────────────────────────
def _load_token() -> dict:
    """从缓存加载 token, 过期则重新登录"""
    global _token_cache

    # 内存缓存 (提前10分钟刷新)
    if _token_cache:
        expire_str = _token_cache.get("expire", "")
        if expire_str:
            try:
                expire_ts = time.mktime(time.strptime(expire_str, "%Y-%m-%d %H:%M:%S"))
                if expire_ts > time.time() + 600:
                    return _token_cache
            except ValueError:
                pass

    # 文件缓存
    if TOKEN_FILE.exists():
        try:
            cached = json.loads(TOKEN_FILE.read_text(encoding="utf-8"))
            expire_str = cached.get("expire", "")
            try:
                expire_ts = time.mktime(time.strptime(expire_str, "%Y-%m-%d %H:%M:%S"))
                if expire_ts > time.time() + 600:
                    _token_cache = cached
                    return cached
            except ValueError:
                pass
        except Exception:
            pass

    # 重新登录
    return _do_login()


def _do_login() -> dict:
    """RSA加密密码登录: API直登 > 无头浏览器兜底"""
    global _token_cache

    if not USERNAME or not PASSWORD:
        raise RuntimeError(
            "未配置账号密码。请:\n"
            '  1. 创建 config.json: {"username":"你的账号","password":"你的密码"}\n'
            "  2. 或设置环境变量: RX_USERNAME / RX_PASSWORD\n"
        )

    # 方式1: API 直登 (RSA加密)
    try:
        encrypted_pass = _rsa_encrypt(PASSWORD)
        resp = httpx.post(
            f"{BASE_URL}/api/basic/users/login",
            json={"name": USERNAME, "pass": encrypted_pass},
            timeout=15,
        )
        data = resp.json()
        if data.get("status") == 1:
            return _handle_login_success(data)
    except Exception:
        pass

    # 方式2: 无头浏览器自动登录 (兜底)
    print(f"[MCP:瑞信] API直登失败, 启动无头浏览器自动登录...", file=sys.stderr)
    return _browser_login()


def _handle_login_success(data: dict) -> dict:
    """处理登录成功响应: {status:1, data:{token, exprtime}}"""
    global _token_cache
    token_data = data["data"]
    result = {
        "token": token_data["token"],
        "expire": token_data.get("exprtime", ""),
    }
    _token_cache = result
    try:
        TOKEN_FILE.write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")
    except Exception:
        pass
    print(f"[MCP:瑞信] 登录成功, Token 缓存至 {TOKEN_FILE}", file=sys.stderr)
    return result


def _browser_login() -> dict:
    """Playwright 无头浏览器登录, 从 localStorage 提取 Token"""
    global _token_cache

    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        raise RuntimeError(
            "自动登录需要 playwright: pip install playwright && playwright install chromium\n"
            "临时方案: 浏览器手动登录后使用 configure(token='xxx') 设置"
        )

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        try:
            page.goto(f"{BASE_URL}", wait_until="networkidle", timeout=30000)

            # Vue.js: 需要触发 value setter, 使用 JS 赋值
            page.evaluate(f"""
                const inputs = document.querySelectorAll('input');
                if (inputs.length >= 2) {{
                    const nativeInputValueSetter = Object.getOwnPropertyDescriptor(
                        window.HTMLInputElement.prototype, 'value'
                    ).set;
                    nativeInputValueSetter.call(inputs[0], '{USERNAME}');
                    inputs[0].dispatchEvent(new Event('input', {{ bubbles: true }}));
                    nativeInputValueSetter.call(inputs[1], '{PASSWORD}');
                    inputs[1].dispatchEvent(new Event('input', {{ bubbles: true }}));
                }}
            """)

            # 点击登录按钮
            page.click('button:has-text("登录"), button:has-text("登 录"), form button[type="submit"]')

            # 等待登录完成
            page.wait_for_timeout(3000)

            # 尝试从 cookie 中获取 token
            cookies = page.context.cookies()
            token_from_cookie = None
            for c in cookies:
                if "token" in c.get("name", "").lower():
                    token_from_cookie = c.get("value", "")
                    break

            # 尝试从 localStorage 获取
            token_from_storage = page.evaluate("""
                () => {
                    for (let i = 0; i < localStorage.length; i++) {
                        const key = localStorage.key(i);
                        const val = localStorage.getItem(key);
                        if (key && (key.includes('token') || key.includes('Token'))) {
                            try {
                                const obj = JSON.parse(val);
                                return obj.token || obj.access_token || val;
                            } catch(e) { return val; }
                        }
                    }
                    return null;
                }
            """)

            browser.close()

            token = token_from_storage or token_from_cookie
            if not token:
                raise RuntimeError("登录后未获取到 Token")

            result = {"token": token, "expire": ""}
            _token_cache = result
            try:
                TOKEN_FILE.write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")
            except Exception:
                pass
            print(f"[MCP:瑞信] 无头浏览器登录成功", file=sys.stderr)
            return result

        except Exception as e:
            browser.close()
            raise RuntimeError(f"浏览器自动登录失败: {e}")


def _get_client() -> httpx.Client:
    """获取带认证的 HTTP 客户端"""
    token_data = _load_token()
    headers = {
        "Authorization": f"Bearer {token_data['token']}",
        "Content-Type": "application/json",
    }
    return httpx.Client(base_url=BASE_URL, headers=headers, timeout=30)


def _call_api(method: str, path: str, params: dict = None, json_body: dict = None) -> dict:
    """通用 API 调用, 处理返回 {status:1, data:{...}}"""
    import httpx as _httpx
    client = _get_client()

    try:
        if method == "GET":
            resp = client.get(path, params=params)
        elif method == "POST":
            resp = client.post(path, params=params, json=json_body)
        elif method == "PUT":
            resp = client.put(path, params=params, json=json_body)
        elif method == "DELETE":
            resp = client.delete(path, params=params)
        else:
            return {"error": True, "message": f"不支持的方法: {method}"}

        if resp.status_code != 200:
            return {
                "error": True,
                "status_code": resp.status_code,
                "message": resp.text[:500],
            }

        data = resp.json()
        # 响应格式: {status: 1, data: {...}}
        if isinstance(data, dict):
            if data.get("status") == 1:
                return data.get("data", data)
            return {"error": True, "status": data.get("status"), "message": str(data)[:500]}

        return data
    except _httpx.ReadTimeout:
        return {"error": True, "message": "请求超时, 该查询数据量大, 请尝试添加分页参数或缩小范围"}
    except _httpx.ConnectError:
        return {"error": True, "message": f"连接失败: {path}, 请检查服务器是否可达"}
    except Exception as e:
        return {"error": True, "message": str(e)[:500]}


# ═══════════════════════════════════════════════════════
#  配置工具
# ═══════════════════════════════════════════════════════

@mcp.tool()
def configure(
    username: str = "",
    password: str = "",
    token: str = "",
    base_url: str = "",
) -> str:
    """
    配置瑞信电表 MCP 连接参数。

    Args:
        username: 登录用户名 (如 "张宸熙")
        password: 登录密码 (如 "zcx@123456")
        token: 手动设置的 token (临时跳过登录)
        base_url: 服务器地址 (默认 http://netge.czrxdzonline.cn)
    """
    global _CONFIG, BASE_URL, USERNAME, PASSWORD, _token_cache, _token_suffix, TOKEN_FILE

    cfg = dict(_CONFIG)
    if base_url:
        cfg["base_url"] = base_url.rstrip("/")
    if username:
        cfg["username"] = username
    if password:
        cfg["password"] = password

    _CONFIG = cfg
    BASE_URL = cfg["base_url"]
    USERNAME = cfg["username"]
    PASSWORD = cfg["password"]

    try:
        CONFIG_FILE.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception:
        pass

    if token:
        result = {"token": token, "expire": ""}
        _token_cache = result
        _token_suffix = hashlib.md5(f"{USERNAME}@{BASE_URL}".encode()).hexdigest()[:8]
        TOKEN_FILE = CONFIG_DIR / f"token_{_token_suffix}.json"
        TOKEN_FILE.write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")
        return f"已配置 Token (手动设置)。用户名: {USERNAME}, 服务器: {BASE_URL}"

    if USERNAME and PASSWORD:
        try:
            t = _do_login()
            return f"已配置并登录成功。用户: {USERNAME}, Token 有效期: {t.get('expire', '未知')}"
        except Exception as e:
            return f"配置已保存但登录失败: {e}。请检查账号密码。"

    return f"配置已更新。用户名: {USERNAME}, 服务器: {BASE_URL}"


@mcp.tool()
def login() -> str:
    """
    手动触发登录 (通常自动处理)。返回 Token 信息。
    """
    try:
        global _token_cache
        _token_cache = None
        if TOKEN_FILE.exists():
            TOKEN_FILE.unlink()
        t = _do_login()
        return f"登录成功! 用户: {USERNAME}, Token 有效期至: {t.get('expire', '未知')}"
    except Exception as e:
        return f"登录失败: {e}"


@mcp.tool()
def get_status() -> str:
    """获取当前连接状态、Token 有效期和账号信息。"""
    try:
        t = _load_token()
        return json.dumps({
            "server": BASE_URL,
            "username": USERNAME,
            "token_expire": t.get("expire", "未知"),
            "token_file": str(TOKEN_FILE),
            "token_valid": "有效" if t.get("expire") else "无法判断",
        }, ensure_ascii=False, indent=2)
    except Exception as e:
        return f"连接不可用: {e}"


@mcp.tool()
def list_api_modules() -> str:
    """列出所有可用的 API 功能模块及其工具对应关系。"""
    return """
## 瑞信电表系统 API 模块

### 1. 基础数据查询 (basic_*/price_*)
  - basic_buildings_query, basic_rooms_query, basic_users_query
  - basic_roles_query, basic_menus_query, basic_prices_query
  - basic_dictionary, basic_configs, basic_identities
  - price_scheme_analyze           - 定价方案详情分析(人类可读)

### 2. 基础数据 CRUD (crud_*)
  - crud_rooms_create/update/delete      - 房间增删改
  - crud_buildings_create/update/delete  - 建筑增删改
  - crud_users_create/update/delete      - 用户增删改
  - crud_roles_create/update/delete      - 角色增删改
  - crud_prices_create/update/delete     - 电价方案增删改（支持普通单价/分回路/复费率/计划生效四种模式）
  - crud_identities_create/update/delete - 身份标签增删改
  - crud_devices_create/update/delete    - 设备增删改

### 3. 预付费核心 (prepay_*)
  - prepay_workbench      - 工作台总览 (7896条数据)
  - prepay_charge_*       - 充值购电、充值记录、统计
  - prepay_used_*         - 用能明细、用能统计
  - prepay_clear_*        - 清零管理
  - prepay_blackout_*     - 断电管理
  - prepay_warning_*      - 预警管理
  - prepay_log_*          - 日志查询
  - prepay_resettle_*     - 结算管理
  - prepay_subsidy_*      - 补助管理
  - prepay_apportion_*    - 分摊管理
  - prepay_devicetree     - 设备树级联用能
  - prepay_financial_*    - 财务报表

### 4. 设备信号 (signal_*)
  - signal_device_*       - 设备管理、通信状态
  - signal_gateway_*      - 网关管理、Ping、策略、升级
  - signal_policy_*       - 策略配置
  - signal_temperature_*  - 温度信号
  - signal_wavelength_*   - 波长信号

### 5. 电表控制 (meter_control_*) ⚠️ 高风险
  - meter_control_list_commands  - 列出可用命令
  - meter_control_execute        - 执行控制 (通电/断电/解除手动/告警等)
  - meter_control_task_status    - 查询任务状态
  - 命令: 通电/断电/解除手动/欠费告警投入/解除/取消红外保电/取消应急送电/人工干预

### 6. 能源与大屏 (energy_*, bigscreen_*)
  - energy_analog_*       - 模拟量数据
  - bigscreen_*           - 大屏展示

### 7. 通用调用 (api_call)
  - 直接调用任意瑞信 API 端点
"""


# ═══════════════════════════════════════════════════════
#  CRUD 辅助函数
# ═══════════════════════════════════════════════════════

def _crud(action: str, entity: str, entity_path: str, data_json: str = "{}", entity_id: str = "") -> str:
    """通用 CRUD:
    action: create/post, update/put, delete
    entity: 实体名 (用于错误提示)
    entity_path: API 路径 (如 /api/basic/rooms)
    data_json: JSON 字符串的字段数据
    entity_id: 实体 ID (update/delete 时需要)
    """
    try:
        data = json.loads(data_json) if data_json and data_json != "{}" else {}
    except json.JSONDecodeError as e:
        return json.dumps({"error": True, "message": f"JSON 解析失败: {e}"}, ensure_ascii=False)

    if action == "create":
        method, path = "POST", entity_path
        body = data
    elif action == "update":
        if not entity_id and "id" not in data:
            return json.dumps({"error": True, "message": "更新操作需要 id 字段"}, ensure_ascii=False)
        method, path = "PUT", entity_path
        body = data
        if entity_id:
            body["id"] = entity_id
    elif action == "delete":
        if not entity_id and "id" not in data:
            return json.dumps({"error": True, "message": "删除操作需要 id 字段"}, ensure_ascii=False)
        method, path = "DELETE", entity_path
        body = {"id": entity_id or data.get("id")}
    else:
        return json.dumps({"error": True, "message": f"不支持的操作: {action}"}, ensure_ascii=False)

    result = _call_api(method, path, json_body=body)
    return json.dumps(result, ensure_ascii=False, indent=2, default=str)


# ═══════════════════════════════════════════════════════
#  房间 CRUD
# ═══════════════════════════════════════════════════════

@mcp.tool()
def crud_rooms_create(data_json: str) -> str:
    """
    创建新房间。

    必填字段 (7个):
      name: 房间名称 (如 "101室")
      num: 房间编号, 唯一 (如 "R101")
      buildingid: 所属建筑ID (整数, 先调 basic_buildings_query({"id":0}) 查)
      identityid: 身份策略ID (整数, 先调 basic_identities_query({"NeedPaging":0}) 查)
      priceschemeid: 定价方案ID (整数, 先调 basic_prices_query({"NeedPaging":0}) 查)
      ownername: 业主姓名 (字符串)
      peoplenumber: 房间人数 (整数)

    可选字段:
      area: 房间面积 (数字)
      sortnum: 排序序号 (整数)
      phonenum: 联系电话 (字符串, max 11位)
      payenable: 移动充值开关 (1=允许, 0=禁止)
      meterids: 关联仪表ID数组 (空数组 [])
      blackoutamount: 断电金额 (数字)
      warningenable: 启用告警 (1=启用, 0=禁用)
      warningthreshold: 告警阈值
      propertywalletexpiretime: 物业费到期时间 (YYYY-MM-DD)
      propertywalletexpireaction: 到期动作
      isseparatecashwallet: 各类账户分开 (0=不分开, 1=分开)
      capacityprice: 容量费 (数字)
      contractnum: 合同号 (字符串)
      radarenabeled: 雷达使能 (整数)
      radardelay: 雷达延迟 (整数)
      counterpayenable: 柜台支付 (0=禁止, 1=允许)
      groupid: 公司类型 (字符串)
      status: 状态 (1=启用, 0=禁用)
      latitude: 纬度 (数字)
      longitude: 经度 (数字)
      remark: 备注 (字符串)
      businessformat: 业态 (字符串)

    CRUD铁律: 先查建筑/身份/定价全量列表 → 列给用户 → 确认后执行!

    例: '{"name":"101室","num":"R101","buildingid":2356,"identityid":1,"priceschemeid":1,"ownername":"张三","peoplenumber":1}'
    """
    return _crud("create", "房间", "/api/basic/rooms", data_json)


@mcp.tool()
def crud_rooms_update(entity_id: str, data_json: str) -> str:
    """
    修改房间字段。

    entity_id: 房间ID
    data_json: 要修改的字段(只传需要改的字段), 
      例: '{"name":"102室","status":0,"pricescheme":"新方案"}'
    """
    return _crud("update", "房间", "/api/basic/rooms", data_json, entity_id)


@mcp.tool()
def crud_rooms_delete(entity_id: str) -> str:
    """删除房间。entity_id: 房间ID"""
    return _crud("delete", "房间", "/api/basic/rooms", entity_id=entity_id)


# ═══════════════════════════════════════════════════════
#  建筑 CRUD
# ═══════════════════════════════════════════════════════

@mcp.tool()
def crud_buildings_create(data_json: str) -> str:
    """
    创建新建筑。

    必填字段 (API已验证):
      name: 建筑名称 (如 "1号楼")
      num: 建筑编号, 唯一 (如 "B001")
      parentid: 上级建筑ID (整数, 0=顶层, 先调 basic_buildings_query({"id":0}) 查)

    可选字段:
      area: 建筑面积 (数字)
      sortnum: 排序序号 (整数)
      description: 描述

    CRUD铁律: 先查建筑树 → 列出可选上级 → 确认后执行!
    
    例: '{"name":"1号楼","num":"B001","parentid":1,"area":5000,"sortnum":1,"description":"A座"}'
    """
    return _crud("create", "建筑", "/api/basic/buildings", data_json)


@mcp.tool()
def crud_buildings_update(entity_id: str, data_json: str) -> str:
    """修改建筑。entity_id: 建筑ID, data_json: 要修改的字段"""
    return _crud("update", "建筑", "/api/basic/buildings", data_json, entity_id)


@mcp.tool()
def crud_buildings_delete(entity_id: str) -> str:
    """删除建筑。entity_id: 建筑ID"""
    return _crud("delete", "建筑", "/api/basic/buildings", entity_id=entity_id)


# ═══════════════════════════════════════════════════════
#  用户 CRUD
# ═══════════════════════════════════════════════════════

@mcp.tool()
def crud_users_create(data_json: str) -> str:
    """
    创建新用户 (13个字段, API已验证)。

    必填:
      name: 用户名 (如 "张三")
      roleid: 角色ID (整数, 先调 basic_roles_query({"NeedPaging":0}) 查, 共88个角色)

    常用可选:
      nickname: 昵称
      phonenum: 手机号 (11位)
      status: 状态 (1=启用, 0=禁用)
      sex: 性别 (0=男, 1=女)
      email: 邮箱
      aduitlevel: 审核级别
      chargeauth: 充值权限
    
    完整字段: name, roleid, nickname, avataricon, phonenum, status, sex, email, modules, aduitlevel, chargeauth, mailtypes

    CRUD铁律: 先查角色列表 → 列出给用户选 → 确认后执行!
    
    例: '{"name":"张三","nickname":"小张","phonenum":"13800138000","roleid":2}'
    """
    return _crud("create", "用户", "/api/basic/users", data_json)


@mcp.tool()
def crud_users_update(entity_id: str, data_json: str) -> str:
    """修改用户。entity_id: 用户ID, data_json: 要修改的字段"""
    return _crud("update", "用户", "/api/basic/users", data_json, entity_id)


@mcp.tool()
def crud_users_delete(entity_id: str) -> str:
    """删除用户。entity_id: 用户ID"""
    return _crud("delete", "用户", "/api/basic/users", entity_id=entity_id)


# ═══════════════════════════════════════════════════════
#  角色 CRUD
# ═══════════════════════════════════════════════════════

@mcp.tool()
def crud_roles_create(data_json: str) -> str:
    """
    创建新角色。

    data_json: JSON, 常用字段:
      name(必填,角色名), remark(备注),
      buildingids(建筑权限列表), identityids(身份标签列表),
      menuids(菜单ID列表), priceschemeids(定价方案ID列表),
      meterfunctionids(电表功能ID列表), permissions(权限码列表)
    
    例: '{"name":"管理员","remark":"系统管理员角色"}'
    """
    return _crud("create", "角色", "/api/basic/roles", data_json)


@mcp.tool()
def crud_roles_update(entity_id: str, data_json: str) -> str:
    """修改角色。entity_id: 角色ID, data_json: 要修改的字段"""
    return _crud("update", "角色", "/api/basic/roles", data_json, entity_id)


@mcp.tool()
def crud_roles_delete(entity_id: str) -> str:
    """删除角色。entity_id: 角色ID"""
    return _crud("delete", "角色", "/api/basic/roles", entity_id=entity_id)


# ═══════════════════════════════════════════════════════
#  电价方案 CRUD
# ═══════════════════════════════════════════════════════

@mcp.tool()
def price_scheme_analyze(scheme_name: str = "") -> str:
    """
    查询并分析定价方案详情（只读）。
    等价于 basic_prices_query，但输出人类可读的完整结构，
    包括当前计费模式和所有价格字段。

    用法: 先用此工具了解方案全貌，再决定改哪个字段。
    
    Args:
        scheme_name: 方案名称（模糊匹配），留空则列出全部
    """
    params = None
    if scheme_name:
        params = {"name": scheme_name}
    result = _call_api("GET", "/api/basic/prices/query", params=params)
    if result.get("status") != 1 or not result.get("data", {}).get("list"):
        return json.dumps(result, ensure_ascii=False, indent=2, default=str)

    schemes = result["data"]["list"]
    lines = []
    mode_labels = {1: "普通单价计费", 3: "分回路计费", 4: "复费率计费", 5: "计划生效计费"}

    for s in schemes:
        sid = s.get("id", "?")
        name = s.get("name", "?")
        emode = s.get("electricmode", 1)
        lines.append(f"━━━ 方案 #{sid}: {name} ━━━")
        lines.append(f"  用电计费模式: {mode_labels.get(emode, f'未知({emode})')}")

        if emode == 1:
            ep = s.get("electricprice", 0)
            if isinstance(ep, dict): ep = ep.get("price", ep)
            lines.append(f"  电价: {ep} 元/kWh")
        elif emode == 4:
            mr = s.get("multiRatePrice", [])
            if mr:
                for r in mr:
                    lines.append(f"  {r.get('name','?')}: {r.get('price','?')} 元/kWh")
        elif emode == 3:
            cp = s.get("channelPrice", {})
            lines.append(f"  回路数量: {cp.get('channelCount', '?')}")
            for d in cp.get("detail", []):
                lines.append(f"  {d.get('name','?')}: {d.get('price','?')} 元/kWh")
        elif emode == 5:
            tp = s.get("timePrice", {})
            lines.append(f"  时段数量: {tp.get('timeCount', '?')}")
            for d in tp.get("detail", []):
                lines.append(f"  {d.get('name','?')}: {d.get('price','?')} ({d.get('startDate','?')}~{d.get('endDate','?')})")

        for label, key, unit in [
            ("冷水计费模式", "coldwatermode", ""),
            ("冷水价", "coldwaterprice", "元/t"),
            ("热水计费模式", "hotwatermode", ""),
            ("热水价", "hotwaterprice", "元/t"),
            ("热量计费模式", "heatingmode", ""),
            ("热量价", "heatingprice", "元/kWh"),
            ("燃气计费模式", "gasmode", ""),
            ("燃气价", "gasprice", "元/m³"),
        ]:
            val = s.get(key)
            if val is None:
                continue
            if isinstance(val, dict):
                val = val.get("price", val)
            if key.endswith("mode"):
                lines.append(f"  {label}: {mode_labels.get(val, str(val))}")
            else:
                lines.append(f"  {label}: {val} {unit}".strip())

        lines.append(f"  补助金额: {s.get('subsidyprice', 0)} 元")
        lines.append(f"  物业费: {s.get('propertyprice', 0)} 元/㎡")
        lines.append(f"  服务费: {s.get('serviceprice', 0)} 元/kWh")
        lines.append("")

    lines.append(f"共 {len(schemes)} 个方案")
    return "\n".join(lines)


@mcp.tool()
def crud_prices_create(data_json: str) -> str:
    """
    创建新定价方案。

    基础字段 (所有模式共用, API验证22字段):
      name: 方案名称 (必填)
      electricmode: 用电计费模式 (1=普通单价, 3=分回路, 4=复费率, 5=计划生效)
      electricprice: 电价 (格式依模式不同，见下方)
      coldwatermode/coldwaterprice: 冷水计费模式/单价 [{price:N}]
      hotwatermode/hotwaterprice: 热水计费模式/单价 [{price:N}]
      drinkingwatermode/drinkingwaterprice: 直饮水计费模式/单价 [{price:0}]
      heatingmode/heatingprice: 热量计费模式/单价 [{price:N}]
      gasmode/gasprice: 燃气计费模式/单价 [{price:N}]
      subsidyprice: 补助金额 (float)
      serviceprice: 服务费 (float)
      propertyprice: 物业费 (float)
      demandprice: 需量费 (float)
      electricincreaseprice: 电费加价 (float)
      coldwatersecondsupplyprice: 冷水二次供水 (float)
      acequivalentprice: 空调当量 (float)
      steamprice: 蒸汽价 (float)

    按模式额外字段:
      模式1(普通单价): electricprice={price:N}
        例: '{"name":"测试","electricmode":1,"electricprice":{"price":0.6582}}'
      模式3(分回路): channelPrice={channelCount:2,detail:[{name:"第1路",price:1},{name:"第2路",price:1}]}
      模式4(复费率): multiRatePrice=[{name:"尖",price:1},{name:"峰",price:1},{name:"平",price:1},{name:"谷",price:1}]
      模式5(计划生效): timePrice={timeCount:1,detail:[{name:"时段1",startDate:"2026-01-01",endDate:"2026-12-31",price:1}]}

    注意⚠️: 价格字段必须用对象格式 {"price": 数值}，不能直接写数字。
    """
    return _crud("create", "电价方案", "/api/basic/prices", data_json)


@mcp.tool()
def crud_prices_update(entity_id: str, data_json: str) -> str:
    """
    修改定价方案。先调用 price_scheme_analyze 查询方案现有结构！

    entity_id: 方案ID (从 price_scheme_analyze 获取)
    data_json: 要修改的字段。注意:
      - 价格字段格式 {"price": 数值}
      - 切换计费模式时需同时传新模式的结构字段
    
    例: 只改电价 '{"electricprice":{"price":0.72}}'
    例: 切换为复费率 '{"electricmode":4,"multiRatePrice":[{"name":"尖","price":1.2},{"name":"峰","price":0.9},{"name":"平","price":0.6},{"name":"谷","price":0.3}]}'
    """
    return _crud("update", "电价方案", "/api/basic/prices", data_json, entity_id)


@mcp.tool()
def crud_prices_delete(entity_id: str) -> str:
    """删除定价方案。entity_id: 方案ID (必须先确认方案名下没有房间引用)"""
    return _crud("delete", "电价方案", "/api/basic/prices", entity_id=entity_id)


# ═══════════════════════════════════════════════════════
#  身份标签 CRUD
# ═══════════════════════════════════════════════════════

@mcp.tool()
def crud_identities_create(data_json: str) -> str:
    """
    创建新身份标签。

    data_json: JSON, 常用字段:
      name(必填,标签名), module(模块), remark(备注)
    
    例: '{"name":"商业用电","module":"prepay","remark":"商业用户标签"}'
    """
    return _crud("create", "身份标签", "/api/basic/identities", data_json)


@mcp.tool()
def crud_identities_update(entity_id: str, data_json: str) -> str:
    """修改身份标签。entity_id: 标签ID, data_json: 要修改的字段"""
    return _crud("update", "身份标签", "/api/basic/identities", data_json, entity_id)


@mcp.tool()
def crud_identities_delete(entity_id: str) -> str:
    """删除身份标签。entity_id: 标签ID"""
    return _crud("delete", "身份标签", "/api/basic/identities", entity_id=entity_id)


# ═══════════════════════════════════════════════════════
#  设备 CRUD
# ═══════════════════════════════════════════════════════

@mcp.tool()
def crud_devices_create(data_json: str) -> str:
    """
    创建设备 (API: /api/signal/device, 系统共13103条, 47个字段)。

    必填/常用:
      name: 设备名称
      gatewaynum: 网关号 (整数, 先调 signal_gateway_list({"NeedPaging":0}) 查, 246个)
      channelnum: 通道号 (整数)
      productid: 产品ID
      address: 通信地址
      meterid: 仪表编号
      code: 设备编码
      location: 安装位置
      branchid: 支路ID
      deptid: 部门ID
      areaname: 区域名
      virtualdevice: 是否虚拟设备

    其他: virtauldevice, pricecalctype, calcfromzero, pt, ct, commmode,
          parentid, level, modules, installtime, combinecmdenabled, version,
          calctotalquantity, devicenum, cabinetnum, etc. (共47字段)

    CRUD铁律: 先查网关列表 → 列出给用户选 → 确认后执行!
    
    例: '{"name":"电表01","gatewaynum":254,"channelnum":1,"productid":1,"address":"001","meterid":"M001","code":"D001"}'
    """
    return _crud("create", "设备", "/api/signal/device", data_json)


@mcp.tool()
def crud_devices_update(entity_id: str, data_json: str) -> str:
    """修改设备。entity_id: 设备ID(deivceid), data_json: 要修改的字段"""
    return _crud("update", "设备", "/api/signal/device", data_json, entity_id)


@mcp.tool()
def crud_devices_delete(entity_id: str) -> str:
    """删除设备。entity_id: 设备ID"""
    return _crud("delete", "设备", "/api/signal/device", entity_id=entity_id)


# ═══════════════════════════════════════════════════════
#  通用 API 调用工具
# ═══════════════════════════════════════════════════════

@mcp.tool()
def api_call(method: str, path: str, params: str = "{}", json_body: str = "{}") -> str:
    """
    直接调用瑞信系统任意 API (高级用法)。

    Args:
        method: HTTP 方法 (GET/POST/PUT/DELETE)
        path: API 路径 (如 /api/prepay/workbench/query, /api/basic/rooms/query)
        params: URL 查询参数, JSON 字符串 (如 '{"NeedPaging":"0"}')
        json_body: 请求体, JSON 字符串 (如 '{"name":"test"}')

    所有已知端点见 list_api_modules()
    """
    try:
        p = json.loads(params) if params and params != "{}" else None
        j = json.loads(json_body) if json_body and json_body != "{}" else None
    except json.JSONDecodeError as e:
        return f"JSON 解析失败: {e}"

    result = _call_api(method, path, params=p, json_body=j)
    return json.dumps(result, ensure_ascii=False, indent=2, default=str)


# ═══════════════════════════════════════════════════════
#  基础数据工具
# ═══════════════════════════════════════════════════════

@mcp.tool()
def basic_buildings_query(filters: str = "{}") -> str:
    """查询建筑列表。filters: JSON 参数, 如 '{"page":1,"size":20}'"""
    params = json.loads(filters) if filters != "{}" else None
    return json.dumps(_call_api("GET", "/api/basic/buildings/query", params=params),
                      ensure_ascii=False, indent=2, default=str)


@mcp.tool()
def basic_rooms_query(filters: str = "{}") -> str:
    """查询房间列表。filters: JSON 参数如 '{"building":"xxx","page":1,"size":20}'"""
    params = json.loads(filters) if filters != "{}" else None
    return json.dumps(_call_api("GET", "/api/basic/rooms/query", params=params),
                      ensure_ascii=False, indent=2, default=str)


@mcp.tool()
def basic_rooms_queryextend(filters: str = "{}") -> str:
    """查询房间扩展信息。"""
    params = json.loads(filters) if filters != "{}" else None
    return json.dumps(_call_api("GET", "/api/basic/rooms/queryextend", params=params),
                      ensure_ascii=False, indent=2, default=str)


@mcp.tool()
def basic_rooms_identity(action: str = "query", data: str = "{}") -> str:
    """
    房间身份/标签管理。
    action: query(查询身份) / update(更新身份)
    data: JSON 参数
    """
    params = json.loads(data)
    if action == "query":
        return json.dumps(_call_api("GET", "/api/basic/rooms/queryidentity", params=params),
                          ensure_ascii=False, indent=2, default=str)
    elif action == "update":
        return json.dumps(_call_api("PUT", "/api/basic/rooms/updateidentity", json_body=params),
                          ensure_ascii=False, indent=2, default=str)
    else:
        return "action 必须是 query 或 update"


@mcp.tool()
def basic_users_query(filters: str = "{}") -> str:
    """查询用户列表。"""
    params = json.loads(filters) if filters != "{}" else None
    return json.dumps(_call_api("GET", "/api/basic/users/query", params=params),
                      ensure_ascii=False, indent=2, default=str)


@mcp.tool()
def basic_users_detail() -> str:
    """获取当前登录用户详情。"""
    return json.dumps(_call_api("GET", "/api/basic/users/detail"),
                      ensure_ascii=False, indent=2, default=str)


@mcp.tool()
def basic_users_center() -> str:
    """获取个人中心信息。"""
    return json.dumps(_call_api("GET", "/api/basic/users/center"),
                      ensure_ascii=False, indent=2, default=str)


@mcp.tool()
def basic_roles_query(filters: str = "{}") -> str:
    """查询角色列表。"""
    params = json.loads(filters) if filters != "{}" else None
    return json.dumps(_call_api("GET", "/api/basic/roles/query", params=params),
                      ensure_ascii=False, indent=2, default=str)


@mcp.tool()
def basic_menus_query(filters: str = "{}") -> str:
    """查询菜单列表。"""
    params = json.loads(filters) if filters != "{}" else None
    return json.dumps(_call_api("GET", "/api/basic/menus/query", params=params),
                      ensure_ascii=False, indent=2, default=str)


@mcp.tool()
def basic_prices_query(filters: str = "{}") -> str:
    """
    查询定价方案列表。
    ⚠️ 默认分页15条，查全量必须传 '{"NeedPaging":0}'
    ⚠️ electricprice 格式为 [{"price":数值}] 数组，非简单数字
    
    filters: JSON, 如 '{"NeedPaging":0}' 查全量,
             '{"name":"南京"}' 按名称模糊查
    """
    params = json.loads(filters) if filters != "{}" else None
    return json.dumps(_call_api("GET", "/api/basic/prices/query", params=params),
                      ensure_ascii=False, indent=2, default=str)


@mcp.tool()
def basic_dictionary(dictype: str = "") -> str:
    """查询数据字典。dictype: 字典类型 (为空则查所有)"""
    if dictype:
        return json.dumps(_call_api("GET", "/api/basic/dictionary", params={"type": dictype}),
                          ensure_ascii=False, indent=2, default=str)
    return json.dumps(_call_api("GET", "/api/basic/dictionary/dictype"),
                      ensure_ascii=False, indent=2, default=str)


@mcp.tool()
def basic_meters_switch_status(filters: str = "{}") -> str:
    """
    查询电表开关状态。
    必须传 roomid 参数 (房间ID)，否则会超时。
    先用 basic_rooms_query 查房间列表获取ID。
    filters 示例: '{"roomid":"3015"}'
    """
    params = json.loads(filters) if filters != "{}" else {}
    if "roomid" not in params:
        return json.dumps({"error": True, "message": "必须传 roomid 参数 (房间ID)。先用 basic_rooms_query 查房间列表获取ID。"}, ensure_ascii=False)
    return json.dumps(_call_api("GET", "/api/basic/meters/query/switchStatus", params=params),
                      ensure_ascii=False, indent=2, default=str)


# ═══════════════════════════════════════════════════════
#  预付费核心工具
# ═══════════════════════════════════════════════════════

@mcp.tool()
def prepay_workbench(orderby: str = "sortnum asc", nopaging: bool = True) -> str:
    """
    工作台总览 - 获取所有房间/电表的核心数据。
    返回: 电表号、余额、总用电量、费率、在线状态等 (7896条)。

    Args:
        orderby: 排序方式 (默认 sortnum asc)
        nopaging: 是否不分页获取全部数据
    """
    params = {"orderby": orderby}
    if nopaging:
        params["NeedPaging"] = "0"
    return json.dumps(_call_api("GET", "/api/prepay/workbench/query", params=params),
                      ensure_ascii=False, indent=2, default=str)


@mcp.tool()
def prepay_charge_query(filters: str = "{}") -> str:
    """
    查询充值/购电记录。默认分页 pageIndex=1, pageSize=20。
    filters 示例: '{"room":"xxx","pageIndex":1,"pageSize":20}'
    """
    params = json.loads(filters) if filters != "{}" else {}
    if "pageIndex" not in params:
        params["pageIndex"] = 1
    if "pageSize" not in params:
        params["pageSize"] = 20
    return json.dumps(_call_api("GET", "/api/prepay/charge/query", params=params),
                      ensure_ascii=False, indent=2, default=str)


@mcp.tool()
def prepay_charge_total(filters: str = "{}") -> str:
    """
    充值统计汇总。默认分页 pageIndex=1, pageSize=20。
    """
    params = json.loads(filters) if filters != "{}" else {}
    if "pageIndex" not in params:
        params["pageIndex"] = 1
    if "pageSize" not in params:
        params["pageSize"] = 20
    return json.dumps(_call_api("GET", "/api/prepay/charge/query/total", params=params),
                      ensure_ascii=False, indent=2, default=str)


@mcp.tool()
def prepay_charge_bill(filters: str = "{}") -> str:
    """
    充值账单查询 (某个房间的购电记录)。
    
    必填参数 (JS逆向确认): id (房间ID, 整数)
    
    filters 示例: '{"id": 3015}'
    """
    params = json.loads(filters) if filters != "{}" else {}
    
    if "id" not in params:
        return json.dumps({"error": True, "message": "必须传 id 参数 (房间ID)。先用 basic_rooms_query 查房间列表获取ID。"}, ensure_ascii=False)
    
    return json.dumps(_call_api("GET", "/api/prepay/charge/query/bill", params=params),
                      ensure_ascii=False, indent=2, default=str)


@mcp.tool()
def prepay_used_query(filters: str = "{}") -> str:
    """
    用能明细查询。
    JS逆向确认前端默认: StartTime(30天前), EndTime(今天), BuildingIds=[], RoomIds=[]
    filters 示例: '{"StartTime":"2026-05-10","EndTime":"2026-06-09","BuildingIds":[],"RoomIds":[]}'
    """
    import datetime
    params = json.loads(filters) if filters != "{}" else {}
    if "StartTime" not in params:
        params["StartTime"] = (datetime.datetime.now() - datetime.timedelta(days=30)).strftime("%Y-%m-%d")
    if "EndTime" not in params:
        params["EndTime"] = datetime.datetime.now().strftime("%Y-%m-%d")
    if "BuildingIds" not in params:
        params["BuildingIds"] = []
    if "RoomIds" not in params:
        params["RoomIds"] = []
    return json.dumps(_call_api("GET", "/api/prepay/used/query", params=params),
                      ensure_ascii=False, indent=2, default=str)


@mcp.tool()
def prepay_used_total(filters: str = "{}") -> str:
    """
    用能总量统计 (消费明细报表)。
    
    必填参数 (JS源码确认): StartTime, EndTime, BuildingIds, RoomIds
    不传日期范围会查询全部数据导致超时 (783台设备)。
    
    filters 示例: '{"StartTime":"2026-05-10","EndTime":"2026-06-09","BuildingIds":[],"RoomIds":[]}'
    """
    import datetime
    params = json.loads(filters) if filters != "{}" else {}
    
    # 默认查最近30天
    if "StartTime" not in params:
        params["StartTime"] = (datetime.datetime.now() - datetime.timedelta(days=30)).strftime("%Y-%m-%d")
    if "EndTime" not in params:
        params["EndTime"] = datetime.datetime.now().strftime("%Y-%m-%d")
    if "BuildingIds" not in params:
        params["BuildingIds"] = []
    if "RoomIds" not in params:
        params["RoomIds"] = []
    
    return json.dumps(_call_api("GET", "/api/prepay/used/query/total", params=params),
                      ensure_ascii=False, indent=2, default=str)


@mcp.tool()
def prepay_clear_query(filters: str = "{}") -> str:
    """清零记录查询。默认分页 pageIndex=1, pageSize=20。"""
    params = json.loads(filters) if filters != "{}" else {}
    if "pageIndex" not in params:
        params["pageIndex"] = 1
    if "pageSize" not in params:
        params["pageSize"] = 20
    return json.dumps(_call_api("GET", "/api/prepay/clear/query", params=params),
                      ensure_ascii=False, indent=2, default=str)


@mcp.tool()
def prepay_blackout_query(filters: str = "{}") -> str:
    """
    断电记录查询。
    JS逆向确认前端默认参数: StartTime(30天前), EndTime(今天)
    filters 示例: '{"StartTime":"2026-05-10","EndTime":"2026-06-09"}'
    """
    import datetime
    params = json.loads(filters) if filters != "{}" else {}
    if "StartTime" not in params:
        params["StartTime"] = (datetime.datetime.now() - datetime.timedelta(days=30)).strftime("%Y-%m-%d")
    if "EndTime" not in params:
        params["EndTime"] = datetime.datetime.now().strftime("%Y-%m-%d")
    if "pageIndex" not in params:
        params["pageIndex"] = 1
    if "pageSize" not in params:
        params["pageSize"] = 20
    return json.dumps(_call_api("GET", "/api/prepay/blackout/query", params=params),
                      ensure_ascii=False, indent=2, default=str)


@mcp.tool()
def prepay_warning_query(filters: str = "{}") -> str:
    """预警记录查询。默认返回最近30天、每页20条。filters 可覆盖默认参数。"""
    import datetime
    params = json.loads(filters) if filters != "{}" else {}
    if "StartTime" not in params:
        params["StartTime"] = (datetime.datetime.now() - datetime.timedelta(days=30)).strftime("%Y-%m-%d")
    if "EndTime" not in params:
        params["EndTime"] = datetime.datetime.now().strftime("%Y-%m-%d")
    if "pageIndex" not in params:
        params["pageIndex"] = 1
    if "pageSize" not in params:
        params["pageSize"] = 20
    return json.dumps(_call_api("GET", "/api/prepay/warning/query", params=params),
                      ensure_ascii=False, indent=2, default=str)


@mcp.tool()
def prepay_warning_realtime(filters: str = "{}") -> str:
    """
    实时预警查询。
    注意: 此端点数据量极大(1100万+记录)，可能超时。
    建议改用 prepay_warning_query 查询预警记录。
    """
    params = json.loads(filters) if filters != "{}" else {"pageIndex": 1, "pageSize": 20}
    if "pageIndex" not in params:
        params["pageIndex"] = 1
    if "pageSize" not in params:
        params["pageSize"] = 20
    return json.dumps(_call_api("GET", "/api/prepay/warning/query/realtime", params=params),
                      ensure_ascii=False, indent=2, default=str)


@mcp.tool()
def prepay_log_query(filters: str = "{}") -> str:
    """
    操作日志查询。
    JS逆向确认前端默认参数: StartTime(30天前), EndTime(今天), orderby=["OperateTime desc"]
    filters 示例: '{"StartTime":"2026-05-10","EndTime":"2026-06-09"}'
    """
    import datetime
    params = json.loads(filters) if filters != "{}" else {}
    if "StartTime" not in params:
        params["StartTime"] = (datetime.datetime.now() - datetime.timedelta(days=30)).strftime("%Y-%m-%d")
    if "EndTime" not in params:
        params["EndTime"] = datetime.datetime.now().strftime("%Y-%m-%d")
    if "pageIndex" not in params:
        params["pageIndex"] = 1
    if "pageSize" not in params:
        params["pageSize"] = 20
    return json.dumps(_call_api("GET", "/api/prepay/log/query", params=params),
                      ensure_ascii=False, indent=2, default=str)


@mcp.tool()
def prepay_resettle_detail(filters: str = "{}") -> str:
    """
    结算明细查询。
    必填参数: roomid (房间ID)。先用 basic_rooms_query 查房间列表获取ID。
    filters 示例: '{"roomid": "3015"}'
    """
    params = json.loads(filters) if filters != "{}" else {}
    if "roomid" not in params:
        return json.dumps({"error": True, "message": "必须传 roomid 参数。先用 basic_rooms_query 查房间列表获取ID。"}, ensure_ascii=False)
    return json.dumps(_call_api("GET", "/api/prepay/resettle/detail", params=params),
                      ensure_ascii=False, indent=2, default=str)


@mcp.tool()
def prepay_resettle_progress() -> str:
    """结算进度查询。"""
    return json.dumps(_call_api("GET", "/api/prepay/resettle/progress"),
                      ensure_ascii=False, indent=2, default=str)


@mcp.tool()
def prepay_subsidy_query(filters: str = "{}") -> str:
    """
    补助记录查询。
    JS逆向确认前端默认参数: StartTime(30天前), EndTime(今天)
    filters 示例: '{"StartTime":"2026-05-10","EndTime":"2026-06-09"}'
    """
    import datetime
    params = json.loads(filters) if filters != "{}" else {}
    if "StartTime" not in params:
        params["StartTime"] = (datetime.datetime.now() - datetime.timedelta(days=30)).strftime("%Y-%m-%d")
    if "EndTime" not in params:
        params["EndTime"] = datetime.datetime.now().strftime("%Y-%m-%d")
    if "pageIndex" not in params:
        params["pageIndex"] = 1
    if "pageSize" not in params:
        params["pageSize"] = 20
    return json.dumps(_call_api("GET", "/api/prepay/subsidy/query", params=params),
                      ensure_ascii=False, indent=2, default=str)


@mcp.tool()
def prepay_apportion_queryconfig(filters: str = "{}") -> str:
    """分摊配置查询。默认分页 pageIndex=1, pageSize=20。"""
    params = json.loads(filters) if filters != "{}" else {}
    if "pageIndex" not in params:
        params["pageIndex"] = 1
    if "pageSize" not in params:
        params["pageSize"] = 20
    return json.dumps(_call_api("GET", "/api/prepay/apportion/queryconfig", params=params),
                      ensure_ascii=False, indent=2, default=str)


@mcp.tool()
def prepay_apportion_queryused(filters: str = "{}") -> str:
    """
    分摊用能查询。
    JS逆向确认前端默认: StartTime(30天前), EndTime(今天), PublicRoomIds=null
    filters 示例: '{"StartTime":"2026-05-10","EndTime":"2026-06-09"}'
    """
    import datetime
    params = json.loads(filters) if filters != "{}" else {}
    if "StartTime" not in params:
        params["StartTime"] = (datetime.datetime.now() - datetime.timedelta(days=30)).strftime("%Y-%m-%d")
    if "EndTime" not in params:
        params["EndTime"] = datetime.datetime.now().strftime("%Y-%m-%d")
    if "pageIndex" not in params:
        params["pageIndex"] = 1
    if "pageSize" not in params:
        params["pageSize"] = 20
    return json.dumps(_call_api("GET", "/api/prepay/apportion/queryused", params=params),
                      ensure_ascii=False, indent=2, default=str)


@mcp.tool()
def prepay_financial_room_month_balance(filters: str = "{}") -> str:
    """
    财务: 月收支报表。
    JS逆向确认必填: StartTime, EndTime, ReportType
    注意: 此端点可能对日期范围敏感，建议不超过30天。
    如超时，改用 prepay_financial_room_quarter_balance (季度收支)。
    filters 示例: '{"StartTime":"2026-05-10","EndTime":"2026-06-09","ReportType":"3"}'
    """
    import datetime
    params = json.loads(filters) if filters != "{}" else {}
    if "StartTime" not in params:
        params["StartTime"] = (datetime.datetime.now() - datetime.timedelta(days=30)).strftime("%Y-%m-%d")
    if "EndTime" not in params:
        params["EndTime"] = datetime.datetime.now().strftime("%Y-%m-%d")
    if "ReportType" not in params:
        params["ReportType"] = "3"
    if "BuildingIds" not in params:
        params["BuildingIds"] = ""
    if "RoomIds" not in params:
        params["RoomIds"] = ""
    return json.dumps(
        _call_api("GET", "/api/prepay/financial/roommonthbalance", params=params),
        ensure_ascii=False, indent=2, default=str,
    )


@mcp.tool()
def prepay_financial_room_quarter_balance(filters: str = "{}") -> str:
    """
    财务: 季度收支报表。
    JS逆向确认必填: StartTime, EndTime, ReportType
    filters 示例: '{"StartTime":"2026-01-01","EndTime":"2026-06-09","ReportType":"3"}'
    """
    import datetime
    params = json.loads(filters) if filters != "{}" else {}
    if "StartTime" not in params:
        params["StartTime"] = (datetime.datetime.now() - datetime.timedelta(days=90)).strftime("%Y-%m-%d")
    if "EndTime" not in params:
        params["EndTime"] = datetime.datetime.now().strftime("%Y-%m-%d")
    if "ReportType" not in params:
        params["ReportType"] = "3"
    if "BuildingIds" not in params:
        params["BuildingIds"] = ""
    if "RoomIds" not in params:
        params["RoomIds"] = ""
    return json.dumps(
        _call_api("GET", "/api/prepay/financial/roomquarterbalance", params=params),
        ensure_ascii=False, indent=2, default=str,
    )


@mcp.tool()
def prepay_devicetree_cascade_used(filters: str = "{}") -> str:
    """
    设备树级联用能数据 (区域/建筑/楼层层级用能汇总)。
    JS逆向确认前端默认: StartTime(30天前), EndTime(今天), NeedPaging=0, TotalBy=1, OrderBy="recordtime asc"
    filters 示例: '{"StartTime":"2026-05-10","EndTime":"2026-06-09"}'
    """
    import datetime
    params = json.loads(filters) if filters != "{}" else {}
    if "StartTime" not in params:
        params["StartTime"] = (datetime.datetime.now() - datetime.timedelta(days=30)).strftime("%Y-%m-%d")
    if "EndTime" not in params:
        params["EndTime"] = datetime.datetime.now().strftime("%Y-%m-%d")
    if "NeedPaging" not in params:
        params["NeedPaging"] = "0"
    if "TotalBy" not in params:
        params["TotalBy"] = "1"
    if "OrderBy" not in params:
        params["OrderBy"] = "recordtime asc"
    return json.dumps(_call_api("GET", "/api/prepay/devicetree/cascadetotalused", params=params),
                      ensure_ascii=False, indent=2, default=str)


# ═══════════════════════════════════════════════════════
#  设备信号工具
# ═══════════════════════════════════════════════════════

@mcp.tool()
def signal_device_list(filters: str = "{}") -> str:
    """
    设备列表 (13000+条)。默认分页 pageIndex=1, pageSize=20。
    filters 示例: '{"pageIndex":1,"pageSize":20,"gatewaynum":"254"}'
    """
    params = json.loads(filters) if filters != "{}" else {}
    if "pageIndex" not in params:
        params["pageIndex"] = 1
    if "pageSize" not in params:
        params["pageSize"] = 20
    return json.dumps(_call_api("GET", "/api/signal/device/list", params=params),
                      ensure_ascii=False, indent=2, default=str)


@mcp.tool()
def signal_device_comm_status(filters: str = "{}") -> str:
    """设备通信状态列表。默认分页 pageIndex=1, pageSize=20。"""
    params = json.loads(filters) if filters != "{}" else {}
    if "pageIndex" not in params:
        params["pageIndex"] = 1
    if "pageSize" not in params:
        params["pageSize"] = 20
    return json.dumps(_call_api("GET", "/api/signal/device/commstatuslist", params=params),
                      ensure_ascii=False, indent=2, default=str)


@mcp.tool()
def signal_gateway_list(filters: str = "{}") -> str:
    """网关列表 (246条)。默认分页 pageIndex=1, pageSize=20。"""
    params = json.loads(filters) if filters != "{}" else {}
    if "pageIndex" not in params:
        params["pageIndex"] = 1
    if "pageSize" not in params:
        params["pageSize"] = 20
    return json.dumps(_call_api("GET", "/api/signal/gateway/list", params=params),
                      ensure_ascii=False, indent=2, default=str)


@mcp.tool()
def signal_gateway_ping(device_id: str) -> str:
    """Ping 网关测试连通性。"""
    return json.dumps(_call_api("GET", "/api/signal/gateway/ping", params={"id": device_id}),
                      ensure_ascii=False, indent=2, default=str)


@mcp.tool()
def signal_gateway_policy() -> str:
    """网关策略查询。"""
    return json.dumps(_call_api("GET", "/api/signal/gateway/policy"),
                      ensure_ascii=False, indent=2, default=str)


@mcp.tool()
def signal_policy_list(filters: str = "{}") -> str:
    """策略列表 (已验证404, 可能需不同路径)。默认分页 pageIndex=1, pageSize=20。"""
    params = json.loads(filters) if filters != "{}" else {}
    if "pageIndex" not in params:
        params["pageIndex"] = 1
    if "pageSize" not in params:
        params["pageSize"] = 20
    return json.dumps(_call_api("GET", "/api/signal/policy/list", params=params),
                      ensure_ascii=False, indent=2, default=str)


@mcp.tool()
def signal_temperature_query(filters: str = "{}") -> str:
    """温度信号查询。默认分页 pageIndex=1, pageSize=20。"""
    params = json.loads(filters) if filters != "{}" else {}
    if "pageIndex" not in params:
        params["pageIndex"] = 1
    if "pageSize" not in params:
        params["pageSize"] = 20
    return json.dumps(_call_api("GET", "/api/signal/temperature/query", params=params),
                      ensure_ascii=False, indent=2, default=str)


@mcp.tool()
def signal_wavelength_query(filters: str = "{}") -> str:
    """波长信号查询。默认分页 pageIndex=1, pageSize=20。"""
    params = json.loads(filters) if filters != "{}" else {}
    if "pageIndex" not in params:
        params["pageIndex"] = 1
    if "pageSize" not in params:
        params["pageSize"] = 20
    return json.dumps(_call_api("GET", "/api/signal/wavelength/query", params=params),
                      ensure_ascii=False, indent=2, default=str)


# ═══════════════════════════════════════════════════════
#  能源与大屏工具
# ═══════════════════════════════════════════════════════

@mcp.tool()
def energy_analog_info(filters: str = "{}") -> str:
    """
    能源模拟量/告警设置 (CRUD 端点, POST 方法)。
    JS逆向确认: url="energy/analoginfo", method="post"
    注意: 此端点在部分服务器上可能未部署 (返回404)。
    """
    params = json.loads(filters) if filters != "{}" else None
    return json.dumps(_call_api("POST", "/api/energy/analoginfo", json_body=params),
                      ensure_ascii=False, indent=2, default=str)


@mcp.tool()
def energy_analog_history(filters: str = "{}") -> str:
    """
    模拟量历史记录。
    JS逆向确认: url="energy/analogrecord/history", method="get", 带查询参数。
    注意: 此端点在部分服务器上可能未部署 (返回404或HTML)。
    """
    params = json.loads(filters) if filters != "{}" else None
    return json.dumps(_call_api("GET", "/api/energy/analogrecord/history", params=params),
                      ensure_ascii=False, indent=2, default=str)


@mcp.tool()
def energy_atom_tree() -> str:
    """
    能源原子树 (能源层级结构)。
    JS逆向确认: url="energy/atom/tree", method="get"。
    注意: 此端点在部分服务器上可能未部署 (返回404或HTML)。
    """
    return json.dumps(_call_api("GET", "/api/energy/atom/tree"),
                      ensure_ascii=False, indent=2, default=str)


@mcp.tool()
def bigscreen_hardware() -> str:
    """大屏: 硬件组成。"""
    return json.dumps(_call_api("GET", "/api/common/bigscreen/hardware"),
                      ensure_ascii=False, indent=2, default=str)


@mcp.tool()
def bigscreen_day_used() -> str:
    """大屏: 当日用能。"""
    return json.dumps(_call_api("GET", "/api/common/bigscreen/used/dayused"),
                      ensure_ascii=False, indent=2, default=str)


@mcp.tool()
def bigscreen_hour_used() -> str:
    """大屏: 逐时用能趋势。"""
    return json.dumps(_call_api("GET", "/api/common/bigscreen/used/hourused"),
                      ensure_ascii=False, indent=2, default=str)


@mcp.tool()
def bigscreen_top_used() -> str:
    """大屏: TOP 用能排名。"""
    return json.dumps(_call_api("GET", "/api/common/bigscreen/used/topused"),
                      ensure_ascii=False, indent=2, default=str)


@mcp.tool()
def bigscreen_warning() -> str:
    """大屏: 预警信息。"""
    return json.dumps(_call_api("GET", "/api/common/bigscreen/warning"),
                      ensure_ascii=False, indent=2, default=str)


@mcp.tool()
def bigscreen_forewarning() -> str:
    """大屏: 预警告警。"""
    return json.dumps(_call_api("GET", "/api/common/bigscreen/warning/forewarning"),
                      ensure_ascii=False, indent=2, default=str)


@mcp.tool()
def bigscreen_chain_used() -> str:
    """大屏: 链式用能 (区域级联)。"""
    return json.dumps(_call_api("GET", "/api/common/bigscreen/used/chainused"),
                      ensure_ascii=False, indent=2, default=str)


@mcp.tool()
def bigscreen_energy_item_used() -> str:
    """大屏: 分项用能 (空调/照明/动力等)。"""
    return json.dumps(_call_api("GET", "/api/common/bigscreen/used/energyitemused"),
                      ensure_ascii=False, indent=2, default=str)


@mcp.tool()
def license_info() -> str:
    """系统授权信息。"""
    return json.dumps(_call_api("GET", "/api/common/license"),
                      ensure_ascii=False, indent=2, default=str)


# ═══════════════════════════════════════════════════════
#  电表控制 (批量操作)
# ═══════════════════════════════════════════════════════

# 命令码常量
CMD_MAP = {
    "通电":    {"cmdNo": "C21", "tunnel": 1, "control": 1, "action": 0},
    "断电":    {"cmdNo": "C21", "tunnel": 1, "control": 0, "action": 0},
    "手动开电":  {"cmdNo": "C21", "tunnel": 1, "control": 1, "action": 0},
    "手动关电":  {"cmdNo": "C21", "tunnel": 1, "control": 0, "action": 0},
    "解除手动":  {"cmdNo": "C22", "tunnel": 0, "control": 0, "action": 0},
    "欠费告警投入": {"cmdNo": "C23", "tunnel": 0, "control": 0, "action": 1},
    "欠费告警解除": {"cmdNo": "C23", "tunnel": 0, "control": 0, "action": 0},
    "取消红外保电": {"cmdNo": "C24", "tunnel": 0, "control": 0, "action": 0},
    "取消应急送电": {"cmdNo": "C25", "tunnel": 0, "control": 0, "action": 0},
    "人工干预":  {"cmdNo": "C26", "tunnel": 1, "control": 0, "action": 0},
}


@mcp.tool()
def meter_control_list_commands() -> str:
    """列出所有可用的电表控制命令及其参数。"""
    lines = ["## 电表控制命令 (POST /api/signal/policy/batch)", ""]
    for name, cmd in CMD_MAP.items():
        lines.append(f"  {name}: cmdNo={cmd['cmdNo']}, tunnel={cmd['tunnel']}, control={cmd['control']}, action={cmd['action']}")
    lines.append("")
    lines.append("多回路仪表: 传 tunnel=2/3/4 分别控制第2/3/4路")
    lines.append("")
    lines.append("使用流程:")
    lines.append("  1. prepay_workbench → 获取电表列表和 deviceid")
    lines.append("  2. 列出目标电表给用户确认")
    lines.append("  3. 用户确认后调用 meter_control_execute")
    return "\n".join(lines)


@mcp.tool()
def meter_control_execute(device_ids_json: str, command: str, tunnel: str = "1") -> str:
    """
    执行电表控制命令 (⚠️ 高风险操作，不可逆！)。

    Args:
        device_ids_json: 设备ID的JSON数组, 如 '["deviceid1","deviceid2"]'
        command: 命令名称, 从 meter_control_list_commands 列表中选择
        tunnel: 回路号 (1-4, 默认1)

    命令对照:
      通电/手动开电 → C21 control=1
      断电/手动关电 → C21 control=0
      解除手动 → C22
      欠费告警投入/解除 → C23
      取消红外保电 → C24
      取消应急送电 → C25
      人工干预 → C26

    铁律: 必须先列出电表给用户确认，绝不可跳过！
    """
    try:
        device_ids = json.loads(device_ids_json)
    except json.JSONDecodeError:
        return json.dumps({"error": True, "message": "device_ids_json 格式错误, 应为JSON数组"}, ensure_ascii=False)

    cmd = CMD_MAP.get(command)
    if not cmd:
        keys = list(CMD_MAP.keys())
        return json.dumps({"error": True, "message": f"未知命令 '{command}', 可选: {keys}"}, ensure_ascii=False)

    policy = {
        "cmdNo": cmd["cmdNo"],
        "tunnel": int(tunnel) if cmd["tunnel"] > 0 else 0,
        "control": cmd["control"],
        "action": cmd["action"]
    }

    payload = {
        "direction": 2,
        "deviceIds": device_ids,
        "policies": [policy]
    }

    result = _call_api("POST", "/api/signal/policy/batch", json_body=payload)
    return json.dumps(result, ensure_ascii=False, indent=2, default=str)


@mcp.tool()
def meter_control_task_status(task_ids_json: str) -> str:
    """
    查询控制任务执行状态。

    Args:
        task_ids_json: 任务ID的JSON数组, 如 '["taskId1","taskId2"]'
    """
    try:
        task_ids = json.loads(task_ids_json)
    except json.JSONDecodeError:
        return json.dumps({"error": True, "message": "格式错误"}, ensure_ascii=False)

    params = {
        "Ids": ",".join(str(t) for t in task_ids),
        "OrderBy": "time desc",
        "NeedPaging": 0
    }
    result = _call_api("GET", "/api/signal/task", params=params)
    return json.dumps(result, ensure_ascii=False, indent=2, default=str)


# ═══════════════════════════════════════════════════════
#  启动入口
# ═══════════════════════════════════════════════════════

if __name__ == "__main__":
    print(f"瑞信电表 MCP Server (fastmcp)", file=sys.stderr)
    print(f"  服务器: {BASE_URL}", file=sys.stderr)
    print(f"  用户: {USERNAME or '(未配置, 首次使用请调用 configure())'}", file=sys.stderr)
    print(f"  Token 缓存: {TOKEN_FILE}", file=sys.stderr)
    print(file=sys.stderr)

    if USERNAME and PASSWORD:
        try:
            t = _load_token()
            print(f"  认证就绪, Token 有效期至: {t.get('expire', '未知')}", file=sys.stderr)
        except Exception as e:
            print(f"  警告: 预登录失败 ({e}), 将在首次调用时重试", file=sys.stderr)
    else:
        print(f"  提示: 使用 configure() 设置账号密码", file=sys.stderr)

    print(file=sys.stderr)
    mcp.run(transport="stdio")