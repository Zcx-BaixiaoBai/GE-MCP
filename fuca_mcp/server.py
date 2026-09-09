"""
eFlex能碳管理平台 MCP Server
金鹰集团 AIoT 能源管理系统
"""
import asyncio
import json
import os
import time
import sys
from typing import Optional
from datetime import datetime, timedelta

import httpx
from fastmcp import FastMCP

# ─── 配置 ───────────────────────────────────────────────────────────────────
CONFIG_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_FILE = os.path.join(CONFIG_DIR, "config.json")
TOKEN_FILE = os.path.join(CONFIG_DIR, "token_cache.json")

DEFAULT_CONFIG = {
    "base_url": "https://aiot-fuca.com",
    "username": "",   # 凭据放本地 config.json（已 gitignore），不入库
    "password": "",
    "tenant_id": "1033",
    "tenant_name": "南京金鹰世界",
    "token_ttl_hours": 8,
}

def load_config():
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return DEFAULT_CONFIG.copy()

def save_config(cfg):
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)

# ─── Token 管理 ─────────────────────────────────────────────────────────────
def load_token_cache():
    if os.path.exists(TOKEN_FILE):
        with open(TOKEN_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            if data.get("expires_at", 0) > time.time():
                return data
    return None

def save_token_cache(token, expires_at, username, tenant_id):
    data = {
        "token": token,
        "expires_at": expires_at,
        "username": username,
        "tenant_id": tenant_id,
    }
    with open(TOKEN_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f)

# ─── 登录 ───────────────────────────────────────────────────────────────────
async def login_via_playwright(config: dict) -> str:
    """通过 Playwright 无头浏览器登录（绕过 SM2 密码加密）"""
    import subprocess
    result = subprocess.run(
        [sys.executable, os.path.join(CONFIG_DIR, "refresh_token.py")],
        capture_output=True, text=True, timeout=60
    )
    if result.returncode != 0:
        raise Exception(f"Playwright login failed: {result.stderr}")
    cached = load_token_cache()
    if cached:
        return cached["token"]
    raise Exception("Playwright login succeeded but no token found")

async def login(client: httpx.AsyncClient, config: dict) -> str:
    """登录获取 token：优先 Playwright（密码需 SM2 加密）"""
    # 由于 eFlex 系统密码使用 SM2 国密加密，HTTP 直接登录会失败
    # 使用 Playwright 无头浏览器作为登录方案
    return await login_via_playwright(config)

async def get_token(client: httpx.AsyncClient, config: dict) -> str:
    """获取有效 token，优先使用缓存"""
    cached = load_token_cache()
    if cached:
        return cached["token"]
    return await login(client, config)

# ─── API 调用封装 ────────────────────────────────────────────────────────────
async def api_get(client: httpx.AsyncClient, token: str, path: str, params: dict = None) -> dict:
    config = load_config()
    url = f"{config['base_url']}{path}"
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    resp = await client.get(url, headers=headers, params=params)
    return resp.json()

async def api_post(client: httpx.AsyncClient, token: str, path: str, body: dict = None) -> dict:
    config = load_config()
    url = f"{config['base_url']}{path}"
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    resp = await client.post(url, headers=headers, json=body or {})
    return resp.json()

async def api_call(method: str, path: str, body: dict = None, params: dict = None) -> dict:
    """统一 API 调用，自动处理 token"""
    config = load_config()
    async with httpx.AsyncClient(verify=False, timeout=30) as client:
        token = await get_token(client, config)
        if method.upper() == "GET":
            result = await api_get(client, token, path, params)
        else:
            result = await api_post(client, token, path, body)
        # 如果 401，重新登录
        if result.get("code") == 401:
            token = await login(client, config)
            if method.upper() == "GET":
                result = await api_get(client, token, path, params)
            else:
                result = await api_post(client, token, path, body)
        return result

# ─── MCP Server ──────────────────────────────────────────────────────────────
mcp = FastMCP("eFlex能碳管理平台")

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# 首页/驾驶舱
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@mcp.tool()
async def cockpit_indicator_card() -> str:
    """获取首页指标卡片：累计运行天数、累计用能(MWh)、累计制冷量(kWh)、累计减排(kgCO₂e)、本月报警数"""
    result = await api_call("GET", "/integrateMonitor/cockpit/indicatorCard")
    return json.dumps(result, ensure_ascii=False, indent=2)

@mcp.tool()
async def cockpit_room_list() -> str:
    """获取所有冷水机房列表（设备名称、编码、类型、ID）"""
    result = await api_call("GET", "/integrateMonitor/cockpit/roomList")
    return json.dumps(result, ensure_ascii=False, indent=2)

@mcp.tool()
async def cockpit_energy_usage() -> str:
    """获取用能情况：今日用电量(kWh)、环比昨日、本月用电量(MWh)、环比上月、本月/上月每日用电趋势"""
    result = await api_call("GET", "/analysisWeb/energyAnalysis/cockpit/energyUsage")
    return json.dumps(result, ensure_ascii=False, indent=2)

@mcp.tool()
async def cockpit_device_energy_rank_top5() -> str:
    """获取本月设备能耗排名 Top5（设备名称 → 电能值 Wh）"""
    result = await api_call("GET", "/integrateMonitor/energyMonitor/v1/deviceEnergyRankTop5Month")
    return json.dumps(result, ensure_ascii=False, indent=2)

@mcp.tool()
async def cockpit_alarm_info() -> str:
    """获取首页报警信息：实时报警数、今日报警数、今日已处理/未处理数、最近报警列表"""
    result = await api_call("GET", "/intelligentAlarm/alarm/cockpit/info")
    return json.dumps(result, ensure_ascii=False, indent=2)

@mcp.tool()
async def cockpit_room_energy(device_id: int, device_code: str) -> str:
    """获取指定机房的能耗详情：机房瞬时COP、累计COP、机组瞬时COP、累计COP、设备电能占比
    
    Args:
        device_id: 机房设备ID（从 cockpit_room_list 获取）
        device_code: 机房设备编码（如 KTXT-CWER-0001）
    """
    result = await api_call("GET", "/integrateMonitor/cockpit/roomEnergy", params={
        "deviceId": device_id, "deviceCode": device_code
    })
    return json.dumps(result, ensure_ascii=False, indent=2)

@mcp.tool()
async def cockpit_efficiency_calendar(date: str, cwer_id: int) -> str:
    """获取能效日历：指定月份每天的制冷量、用电量、COP
    
    Args:
        date: 月份，格式 YYYY-MM（如 2026-06）
        cwer_id: 机房设备ID（如 753 = 裙楼冷水机房）
    """
    result = await api_call("GET", "/analysisWeb/EfficiencyCalendar/queryCalendar", params={
        "date": date, "cwerId": cwer_id
    })
    return json.dumps(result, ensure_ascii=False, indent=2)

@mcp.tool()
async def cockpit_env_params(device_code: str) -> str:
    """获取环境参数：室外温度、室外湿度、湿球温度、焓值
    
    Args:
        device_code: 机房设备编码（如 KTXT-CWER-0001 = 裙楼冷水机房）
    """
    result = await api_call("POST", "/integrateMonitor/chillerRoom/getValueByPointGroupNames", body={
        "pointGroupNames": ["室外温度", "室外湿度", "室外湿球温度", "室外焓值"],
        "currentDeviceCode": device_code
    })
    return json.dumps(result, ensure_ascii=False, indent=2)

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# 设备运行（温度、运行状态 — 用户重点关注）
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@mcp.tool()
async def device_tree(device_code: str = "CWER") -> str:
    """获取设备树：按类型层级展示所有设备（冷水机组、冷水泵、冷却水泵、冷却塔等）
    
    Args:
        device_code: 设备类型编码
            CWER = 冷水机房（默认）
            LDWP = 冷水泵
            CDWP = 冷却水泵
            CTWR = 冷却塔
    """
    result = await api_call("POST", "/integrateMonitor/device/running/getDeviceTreeV2", body={
        "code": device_code, "name": ""
    })
    return json.dumps(result, ensure_ascii=False, indent=2)

@mcp.tool()
async def device_running_info(device_id: int) -> str:
    """获取设备实时运行信息：温度、运行状态、电流、功率等关键参数
    
    Args:
        device_id: 设备ID（从 device_tree 获取，如 906 = 裙楼冷水机房-冷水机组#1）
    """
    result = await api_call("POST", "/integrateMonitor/device/running/getDeviceRunningInfo", body={
        "deviceId": device_id
    })
    return json.dumps(result, ensure_ascii=False, indent=2)

@mcp.tool()
async def device_extension_info(device_id: int, device_code: str, info_type: str = "ZTCS") -> str:
    """获取设备扩展信息列表（状态参数、运行参数等）
    
    Args:
        device_id: 设备ID
        device_code: 设备编码（如 KTXT-CWER-CWEG-0001）
        info_type: 信息类型，默认 ZTCS（状态参数）
    """
    result = await api_call("POST", "/integrateMonitor/device/running/getDeviceExtensionInfoList", body={
        "type": info_type, "deviceId": device_id, "deviceCode": device_code
    })
    return json.dumps(result, ensure_ascii=False, indent=2)

@mcp.tool()
async def device_energy_trend(device_id: int, device_code: str, time_type: str = "day", point_group: str = "电能") -> str:
    """获取设备能耗趋势（按小时/天/月）
    
    Args:
        device_id: 设备ID
        device_code: 设备编码
        time_type: 时间粒度 - day(今日按20分钟) / week(本周按天) / month(本月按天)
        point_group: 数据类型 - 电能 / 制冷量 / 制热量
    """
    result = await api_call("POST", "/integrateMonitor/device/running/getEnergyTrend", body={
        "deviceCode": device_code, "deviceId": device_id,
        "timeType": time_type, "pointGroupNames": [point_group]
    })
    return json.dumps(result, ensure_ascii=False, indent=2)

@mcp.tool()
async def device_alarm_info(device_id: int, device_code: str) -> str:
    """获取设备运行报警信息
    
    Args:
        device_id: 设备ID
        device_code: 设备编码
    """
    result = await api_call("POST", "/integrateMonitor/device/running/getDevicePicRunAlarm", body={
        "deviceId": device_id, "deviceCode": device_code
    })
    return json.dumps(result, ensure_ascii=False, indent=2)

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# 能源监控
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@mcp.tool()
async def energy_factory_overview() -> str:
    """获取全厂能源概览：今日总用电量(kWh)、同比/环比、本月总用电量、今日/昨日逐时用电曲线"""
    result = await api_call("POST", "/integrateMonitor/energyMonitor/v1/holeFactoryEnergyInfo")
    return json.dumps(result, ensure_ascii=False, indent=2)

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# 用能分析
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@mcp.tool()
async def analysis_asset_topology() -> str:
    """获取资产拓扑树：项目 → 机房层级结构（含 nodeId，用于其他分析接口）"""
    result = await api_call("POST", "/analysisWeb/assetTopo/queryAssetTopology")
    return json.dumps(result, ensure_ascii=False, indent=2)

@mcp.tool()
async def analysis_energy_params() -> str:
    """获取能耗参数列表：COP、SCOP 等能效指标的点位信息（pointId、pointName、unit）"""
    result = await api_call("POST", "/analysisWeb/assetTopo/queryEnergyParams", body={
        "pointTypeList": ["AVG_SCOP", "INSTANT_SCOP", "AVG_COP", "INSTANT_COP", "INSTANT_COOLING", "INSTANT_ENERGY"]
    })
    return json.dumps(result, ensure_ascii=False, indent=2)

@mcp.tool()
async def analysis_energy_consumption(node_id: str, node_name: str, device_type: str,
                                       classification_code: str, dimension: str,
                                       start_time: str, end_time: str) -> str:
    """查询用能数据（支持按小时/天/月维度）
    
    Args:
        node_id: 节点ID（从 analysis_asset_topology 获取，如 HXJY000001=河西金鹰）
        node_name: 节点名称（如 河西金鹰）
        device_type: 设备类型（如 HXJY）
        classification_code: 分类编码 - 010000=电, 020000=水, 030000=气
        dimension: 时间维度 - hour / day / month
        start_time: 开始时间（如 2026-06-01）
        end_time: 结束时间（如 2026-06-12）
    """
    result = await api_call("POST", "/analysisWeb/energyAnalysis/v1/ECInfo", body={
        "nodeId": node_id, "nodeName": node_name, "deviceType": device_type,
        "classificationCode": classification_code, "dimension": dimension,
        "startTime": start_time, "endTime": end_time
    })
    return json.dumps(result, ensure_ascii=False, indent=2)

@mcp.tool()
async def analysis_energy_ranking(ranking_type: str, classification_code: str,
                                   dimension: str, start_time: str, end_time: str,
                                   node_id: str) -> str:
    """用能排名：按设备/区域/分类排名
    
    Args:
        ranking_type: 排名类型 - device(设备) / area(区域)
        classification_code: 分类编码 - 010000=电, 020000=水, 030000=气
        dimension: 时间维度 - day / week / month
        start_time: 开始时间
        end_time: 结束时间
        node_id: 节点ID（如 HXJY000001）
    """
    result = await api_call("POST", "/analysisWeb/energyRank/v1/ECRanking", body={
        "rankingType": ranking_type, "classificationCode": classification_code,
        "dimension": dimension, "startTime": start_time, "endTime": end_time,
        "nodeId": node_id
    })
    return json.dumps(result, ensure_ascii=False, indent=2)

@mcp.tool()
async def analysis_peak_valley(node_id: str, node_name: str, device_type: str,
                                dimension: str, start_time: str, end_time: str) -> str:
    """尖峰平谷分析：按尖峰/高峰/平段/低谷统计用电量
    
    Args:
        node_id: 节点ID
        node_name: 节点名称
        device_type: 设备类型
        dimension: 时间维度 - day / week / month
        start_time: 开始时间
        end_time: 结束时间
    """
    result = await api_call("POST", "/analysisWeb/pingguAnalysis/v1/pgInfo", body={
        "nodeId": node_id, "nodeName": node_name, "deviceType": device_type,
        "dimension": dimension, "startTime": start_time, "endTime": end_time
    })
    return json.dumps(result, ensure_ascii=False, indent=2)

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# 报警管理
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@mcp.tool()
async def alarm_realtime(start_time: str, end_time: str, page_num: int = 1, page_size: int = 10) -> str:
    """查询实时报警列表
    
    Args:
        start_time: 开始时间（如 2026-06-05 00:00:00）
        end_time: 结束时间（如 2026-06-12 23:59:59）
        page_num: 页码，默认1
        page_size: 每页条数，默认10
    """
    result = await api_call("POST", "/intelligentAlarm/alarm/listRealAlarms", body={
        "startTime": start_time, "endTime": end_time,
        "pageNum": page_num, "pageSize": page_size
    })
    return json.dumps(result, ensure_ascii=False, indent=2)

@mcp.tool()
async def alarm_history(start_time: str, end_time: str, page_num: int = 1, page_size: int = 10) -> str:
    """查询历史报警列表
    
    Args:
        start_time: 开始时间
        end_time: 结束时间
        page_num: 页码
        page_size: 每页条数
    """
    result = await api_call("POST", "/intelligentAlarm/alarm/listHisAlarms", body={
        "startTime": start_time, "endTime": end_time,
        "pageNum": page_num, "pageSize": page_size
    })
    return json.dumps(result, ensure_ascii=False, indent=2)

@mcp.tool()
async def alarm_by_device(device_id: int, page_num: int = 1, page_size: int = 10) -> str:
    """查询指定设备的报警记录
    
    Args:
        device_id: 设备ID
        page_num: 页码
        page_size: 每页条数
    """
    result = await api_call("POST", "/intelligentAlarm/alarm/pageZtDeviceRealAlarms", body={
        "deviceId": device_id, "pageNum": page_num, "pageSize": page_size
    })
    return json.dumps(result, ensure_ascii=False, indent=2)

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# 智慧运维
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@mcp.tool()
async def operation_work_orders(type_code: int = 1, start_time: str = None, end_time: str = None,
                                 page: int = 1, size: int = 10) -> str:
    """查询工单列表
    
    Args:
        type_code: 工单类型 - 1=巡检工单, 2=维修工单
        start_time: 创建开始时间（可选）
        end_time: 创建结束时间（可选）
        page: 页码
        size: 每页条数
    """
    body = {"current": page, "size": size, "typeCode": type_code}
    if start_time:
        body["createdTimeStart"] = start_time
    if end_time:
        body["createdTimeEnd"] = end_time
    result = await api_call("POST", "/intelligentAlarm/workOrder/page", body=body)
    return json.dumps(result, ensure_ascii=False, indent=2)

@mcp.tool()
async def operation_tasks(type_code: int = 1, start_time: str = None, page: int = 1, size: int = 10) -> str:
    """查询任务列表（巡检任务/保养任务）
    
    Args:
        type_code: 任务类型 - 1=巡检, 2=保养
        start_time: 创建开始时间（可选）
        page: 页码
        size: 每页条数
    """
    body = {"current": page, "size": size, "typeCode": type_code}
    if start_time:
        body["createdTimeStart"] = start_time
    result = await api_call("POST", "/intelligentAlarm/task/page", body=body)
    return json.dumps(result, ensure_ascii=False, indent=2)

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# 报表
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@mcp.tool()
async def report_list(start_time: str, end_time: str, report_type: str = "energy") -> str:
    """查询报表列表
    
    Args:
        start_time: 开始时间
        end_time: 结束时间
        report_type: 报表类型 - energy(能源) / operation(运营)
    """
    result = await api_call("POST", "/empReport/report/listReports", body={
        "startTime": start_time, "endTime": end_time, "reportType": report_type
    })
    return json.dumps(result, ensure_ascii=False, indent=2)

@mcp.tool()
async def report_custom_configs() -> str:
    """获取自定义报表配置列表"""
    result = await api_call("GET", "/empReport/customReport/config/listAll")
    return json.dumps(result, ensure_ascii=False, indent=2)

@mcp.tool()
async def report_point_data(start_time: str, end_time: str, page_num: int = 1, page_size: int = 10) -> str:
    """查询报表点位数据
    
    Args:
        start_time: 开始时间（如 2026-06-12 00:00）
        end_time: 结束时间（如 2026-06-12 23:59）
        page_num: 页码
        page_size: 每页条数
    """
    result = await api_call("POST", "/empReport/customReport/config/queryPointData", body={
        "startTime": start_time, "endTime": end_time,
        "pageNum": page_num, "pageSize": page_size
    })
    return json.dumps(result, ensure_ascii=False, indent=2)

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# 系统管理
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@mcp.tool()
async def system_user_info() -> str:
    """获取当前登录用户信息"""
    result = await api_call("GET", "/emp-admin/auth/account/info")
    return json.dumps(result, ensure_ascii=False, indent=2)

@mcp.tool()
async def system_users(page: int = 1, size: int = 500) -> str:
    """获取系统用户列表
    
    Args:
        page: 页码
        size: 每页条数
    """
    result = await api_call("GET", "/emp-admin/system/user", params={"page": page, "size": size})
    return json.dumps(result, ensure_ascii=False, indent=2)

@mcp.tool()
async def system_login_logs(page: int = 1, size: int = 10) -> str:
    """查询登录日志"""
    result = await api_call("GET", "/emp-admin/monitor/log/login", params={
        "page": page, "size": size, "sort": "createTime,desc"
    })
    return json.dumps(result, ensure_ascii=False, indent=2)

@mcp.tool()
async def system_operation_logs(page: int = 1, size: int = 10) -> str:
    """查询操作日志"""
    result = await api_call("GET", "/emp-admin/monitor/log/operation", params={
        "page": page, "size": size, "sort": "createTime,desc"
    })
    return json.dumps(result, ensure_ascii=False, indent=2)

@mcp.tool()
async def system_online_users(page: int = 1, size: int = 10) -> str:
    """查询在线用户"""
    result = await api_call("GET", "/emp-admin/monitor/online/user", params={
        "page": page, "size": size, "sort": "createTime,desc"
    })
    return json.dumps(result, ensure_ascii=False, indent=2)

@mcp.tool()
async def system_routes() -> str:
    """获取系统路由/菜单结构"""
    result = await api_call("GET", "/emp-admin/auth/route")
    return json.dumps(result, ensure_ascii=False, indent=2)

@mcp.tool()
async def cockpit_files() -> str:
    """获取驾驶舱文件/图片列表（现场画面等）"""
    result = await api_call("GET", "/emp-admin/common/file/list", params={"type": "cockpit"})
    return json.dumps(result, ensure_ascii=False, indent=2)

@mcp.tool()
async def system_area_info() -> str:
    """获取区域信息列表（用于报警筛选）"""
    result = await api_call("POST", "/intelligentAlarm/area/listAreaInfos")
    return json.dumps(result, ensure_ascii=False, indent=2)

@mcp.tool()
async def analysis_dict() -> str:
    """获取分析系统字典（数据分类、设备类型等）"""
    result = await api_call("GET", "/analysisWeb/subDict/queryAll")
    return json.dumps(result, ensure_ascii=False, indent=2)

@mcp.tool()
async def device_topology_v2(code: str) -> str:
    """获取设备拓扑 V2（按节点编码查询子设备）
    
    Args:
        code: 节点编码（如 HXJY000001=河西金鹰, HXJY000002=裙楼冷水机房）
    
    注：V2 接口在 group_admin 权限下返回 500（平台 bug），建议改用 device_topology_v1
    """
    # V2 接口在 group_admin 权限下不稳定，回退到 V1
    result = await api_call("POST", "/analysisWeb/assetTopo/queryDeviceTopology", body={"code": code})
    return json.dumps(result, ensure_ascii=False, indent=2)

@mcp.tool()
async def energy_efficiency_query(node_id: str, device_type: str, classification_code: str,
                                   dimension: str, start_time: str, end_time: str) -> str:
    """能效查询：查询指定节点的能效数据（COP、SCOP等）
    
    Args:
        node_id: 节点编码（如 HXJY000001）
        device_type: 设备类型（如 HXJY）
        classification_code: 分类编码（如 010000=电）
        dimension: 时间维度 - hour / day / month
        start_time: 开始时间（如 2026-06-12 00:00:00）
        end_time: 结束时间（如 2026-06-13 00:00:00）
    """
    result = await api_call("POST", "/analysisWeb/efficiencyQuery/v1/queryPointEnergyEfficiency", body={
        "nodeId": node_id, "deviceType": device_type,
        "classificationCode": classification_code, "dimension": dimension,
        "startTime": start_time, "endTime": end_time
    })
    return json.dumps(result, ensure_ascii=False, indent=2)

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# 补全：驾驶舱屏幕 / 设备健康 / 测点 / 设备信息 / 字典 / 拓扑
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@mcp.tool()
async def cockpit_module_menu_key() -> str:
    """获取驾驶舱模块菜单Key（用于自定义驾驶舱模块显示）"""
    result = await api_call("GET", "/integrateMonitor/cockpit/moduleShowMenuKey")
    return json.dumps(result, ensure_ascii=False, indent=2)

@mcp.tool()
async def cockpit_screen_electric() -> str:
    """【驾驶舱屏幕】获取用电数据（峰平谷、24h曲线、累计用能）"""
    result = await api_call("GET", "/analysisWeb/energyAnalysis/fucaOverviewScreen/electric")
    return json.dumps(result, ensure_ascii=False, indent=2)

@mcp.tool()
async def cockpit_screen_carbon() -> str:
    """【驾驶舱屏幕】获取碳排放数据（碳排放量、碳减排量）"""
    result = await api_call("GET", "/integrateMonitor/fucaOverviewScreen/carbonInfo")
    return json.dumps(result, ensure_ascii=False, indent=2)

@mcp.tool()
async def cockpit_screen_project_info() -> str:
    """【驾驶舱屏幕】获取项目信息（建筑概况、合同信息、面积等）"""
    result = await api_call("GET", "/integrateMonitor/fucaOverviewScreen/projectInfo")
    return json.dumps(result, ensure_ascii=False, indent=2)

@mcp.tool()
async def cockpit_screen_photovoltaic() -> str:
    """【驾驶舱屏幕】获取光伏数据列表（光伏板状态、发电功率、累计发电量）"""
    result = await api_call("GET", "/integrateMonitor/fucaOverviewScreen/photovoltaicList")
    return json.dumps(result, ensure_ascii=False, indent=2)

@mcp.tool()
async def cockpit_screen_photovoltaic_total() -> str:
    """【驾驶舱屏幕】获取光伏累计发电量"""
    result = await api_call("GET", "/integrateMonitor/fucaOverviewScreen/photovoltaicTotalElectricity")
    return json.dumps(result, ensure_ascii=False, indent=2)

@mcp.tool()
async def cockpit_screen_energy_storage() -> str:
    """【驾驶舱屏幕】获取储能数据列表（电池状态、SOC、充放电功率）"""
    result = await api_call("GET", "/integrateMonitor/fucaOverviewScreen/energyStorageList")
    return json.dumps(result, ensure_ascii=False, indent=2)

@mcp.tool()
async def cockpit_screen_charge_pile() -> str:
    """【驾驶舱屏幕】获取充电桩数据列表（充电桩状态、实时功率、当日充电量）"""
    result = await api_call("GET", "/integrateMonitor/fucaOverviewScreen/chargePileInfo")
    return json.dumps(result, ensure_ascii=False, indent=2)

@mcp.tool()
async def cockpit_screen_tenant_total_ec() -> str:
    """【驾驶舱屏幕】获取租户总能耗（按租户分类汇总）"""
    result = await api_call("POST", "/integrateMonitor/fucaOverviewScreen/tenantTotalEC")
    return json.dumps(result, ensure_ascii=False, indent=2)

@mcp.tool()
async def analysis_energy_usage_detail(node_id: str, device_type: str, classification_code: str,
                                         dimension: str, start_time: str, end_time: str) -> str:
    """用能查询（详细）：指定节点+设备类型+分类+时间维度的用能数据（电/水/气/冷/热）
    
    Args:
        node_id: 节点编码（如 HXJY000001）
        device_type: 设备类型（如 HXJY=建筑）
        classification_code: 分类编码 - 010000=电, 020000=水, 030000=气, 040000=冷, 050000=热
        dimension: 时间维度 - hour / day / month
        start_time: 开始时间（如 2026-06-12 00:00:00）
        end_time: 结束时间（如 2026-06-13 00:00:00）
    """
    result = await api_call("POST", "/analysisWeb/energyAnalysis/v1/ECInfo", body={
        "nodeId": node_id, "deviceType": device_type,
        "classificationCode": classification_code, "dimension": dimension,
        "startTime": start_time, "endTime": end_time
    })
    return json.dumps(result, ensure_ascii=False, indent=2)

@mcp.tool()
async def device_health_threshold(device_id: int = None, device_type: str = None,
                                   page_num: int = 1, page_size: int = 10) -> str:
    """【核心】设备健康度阈值分页查询（温度/压力/流量等关键参数的健康阈值）
    
    Args:
        device_id: 设备ID（可选）
        device_type: 设备类型（可选，如 CWEG=冷水机组）
        page_num: 页码
        page_size: 每页条数
    """
    body = {"pageNum": page_num, "pageSize": page_size}
    if device_id is not None: body["deviceId"] = device_id
    if device_type: body["deviceType"] = device_type
    result = await api_call("POST", "/integrateMonitor/health/diagnose/getDeviceHealthThresholdPage", body=body)
    return json.dumps(result, ensure_ascii=False, indent=2)

@mcp.tool()
async def device_tree_config(code: str = "CWER", name: str = "") -> str:
    """设备树配置（自定义设备树显示层级和顺序）"""
    result = await api_call("POST", "/integrateMonitor/device/running/treeConfig/list", body={
        "code": code, "name": name
    })
    return json.dumps(result, ensure_ascii=False, indent=2)

@mcp.tool()
async def device_info(device_id: int = None, page: int = 1, size: int = 10) -> str:
    """设备信息查询（设备台账：型号、厂家、安装位置、投运日期等）
    
    Args:
        device_id: 设备ID（可选，过滤用）
        page: 页码
        size: 每页条数
    """
    params = {"page": page, "size": size, "sort": "createTime,desc"}
    if device_id: params["deviceId"] = device_id
    result = await api_call("GET", "/emp-admin/system/device/info", params=params)
    return json.dumps(result, ensure_ascii=False, indent=2)

@mcp.tool()
async def device_info_by_id(device_id: int) -> str:
    """设备信息（按ID查询单台设备详情）"""
    result = await api_call("GET", "/emp-admin/system/device/info", params={"id": device_id})
    return json.dumps(result, ensure_ascii=False, indent=2)

@mcp.tool()
async def device_type_tree() -> str:
    """设备类型树（冷水机组/水泵/冷却塔等类型分类）"""
    result = await api_call("GET", "/emp-admin/system/device/type/tree")
    return json.dumps(result, ensure_ascii=False, indent=2)

@mcp.tool()
async def device_topology_v1(code: str) -> str:
    """设备拓扑 V1（按节点编码查询子设备结构）"""
    result = await api_call("POST", "/analysisWeb/assetTopo/queryDeviceTopology", body={"code": code})
    return json.dumps(result, ensure_ascii=False, indent=2)

@mcp.tool()
async def point_list(device_id: int = None, page_num: int = 1, page_size: int = 20) -> str:
    """测点列表（温度/压力/流量等监测点位信息，是温度数据源）
    
    Args:
        device_id: 设备ID（可选，不传则查所有）
        page_num: 页码
        page_size: 每页条数
    """
    params = {"pageNum": page_num, "pageSize": page_size}
    if device_id: params["deviceId"] = device_id
    result = await api_call("GET", "/emp-admin/system/point/list", params=params)
    return json.dumps(result, ensure_ascii=False, indent=2)

@mcp.tool()
async def point_list_to_bind(device_id: int) -> str:
    """可绑定的测点列表（用于配置设备的测点关联）"""
    result = await api_call("GET", "/emp-admin/system/point/list2bind", params={"deviceId": device_id})
    return json.dumps(result, ensure_ascii=False, indent=2)

@mcp.tool()
async def dict_list(dict_type: str = None) -> str:
    """字典列表（系统字典项，如设备状态、运行模式、告警等级等）
    
    Args:
        dict_type: 字典类型（可选，不传则查所有）
    """
    params = {}
    if dict_type: params["dictType"] = dict_type
    result = await api_call("GET", "/emp-admin/system/dict/list", params=params)
    return json.dumps(result, ensure_ascii=False, indent=2)

@mcp.tool()
async def system_options() -> str:
    """系统选项（系统配置项）— 实际需 site_title 等具体 code，请用 common_option"""
    # 后端 /emp-admin/system/option 直接 GET 返回 400
    # 真实接口是 /emp-admin/common/option?code=site_title
    result = await api_call("GET", "/emp-admin/common/option",
        params={"code": "site_title,site_copyright,site_favicon,site_logo"})
    return json.dumps(result, ensure_ascii=False, indent=2)

@mcp.tool()
async def system_role(page: int = 1, size: int = 100) -> str:
    """系统角色列表"""
    result = await api_call("GET", "/emp-admin/system/role", params={"page": page, "size": size})
    return json.dumps(result, ensure_ascii=False, indent=2)

@mcp.tool()
async def system_dept_tree() -> str:
    """部门树"""
    result = await api_call("GET", "/emp-admin/system/dept/tree")
    return json.dumps(result, ensure_ascii=False, indent=2)

@mcp.tool()
async def system_area_tree() -> str:
    """区域树"""
    result = await api_call("GET", "/emp-admin/system/area/tree")
    return json.dumps(result, ensure_ascii=False, indent=2)

@mcp.tool()
async def system_menu_tree() -> str:
    """菜单树"""
    result = await api_call("GET", "/emp-admin/system/menu/tree")
    return json.dumps(result, ensure_ascii=False, indent=2)

@mcp.tool()
async def topology_all() -> str:
    """系统全量拓扑（所有设备-测点-关系的总图）"""
    result = await api_call("GET", "/emp-admin/topology/v1/queryAll")
    return json.dumps(result, ensure_ascii=False, indent=2)

@mcp.tool()
async def point_type_page(key_words: str = None, point_type: str = None,
                           page_num: int = 1, page_size: int = 10) -> str:
    """测点类型分页查询（TIME_INTERVAL=时间间隔类型、ENERGY=能耗类型等）
    
    Args:
        key_words: 搜索关键词（可选）
        point_type: 测点类型分类（可选）
        page_num: 页码
        page_size: 每页条数
    """
    body = {"pageNum": page_num, "pageSize": page_size}
    if key_words: body["keyWords"] = key_words
    if point_type: body["pointType"] = point_type
    result = await api_call("POST", "/emp-admin/delivery/pointtype/page", body=body)
    return json.dumps(result, ensure_ascii=False, indent=2)

@mcp.tool()
async def common_option(codes: str = "site_title,site_copyright,site_favicon,site_logo") -> str:
    """公共选项（系统级下拉选项配置）
    
    Args:
        codes: 选项编码，逗号分隔，默认 site_title,site_copyright,site_favicon,site_logo
    """
    result = await api_call("GET", "/emp-admin/common/option", params={"code": codes.split(",")})
    return json.dumps(result, ensure_ascii=False, indent=2)

@mcp.tool()
async def common_dict(dict_type: str) -> str:
    """公共字典（按类型查字典项）
    
    Args:
        dict_type: 字典类型，如 data_scope_enum / dis_enable_status_enum / success_failure_status_enum
    """
    result = await api_call("GET", f"/emp-admin/common/dict/{dict_type}")
    return json.dumps(result, ensure_ascii=False, indent=2)

@mcp.tool()
async def common_dept_tree() -> str:
    """公共部门树（轻量级，供选择部门使用）"""
    result = await api_call("GET", "/emp-admin/common/tree/dept")
    return json.dumps(result, ensure_ascii=False, indent=2)

# ─── 启动 ────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    mcp.run()
