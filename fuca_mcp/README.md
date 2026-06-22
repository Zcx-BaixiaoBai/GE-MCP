# eFlex能碳管理平台 MCP Server

> 金鹰集团 AIoT 智慧能源管理系统 MCP 接口

## 快速开始

```bash
cd fuca_mcp
python server.py
```

## 配置

编辑 `config.json`：

```json
{
  "base_url": "https://aiot-fuca.com",
  "username": "group_admin@GEIG",
  "password": "admin123",
  "tenant_id": "1033",
  "tenant_name": "南京金鹰世界",
  "token_ttl_hours": 8
}
```

## ⚠️ 重要规则

### 查询交互铁律
**所有查询操作前必须先询问用户查询条件，绝不允许直接用默认参数调用！**

### Token 自动管理
- 首次调用自动登录获取 token
- Token 缓存到 `token_cache.json`，有效期内复用
- 过期自动重新登录
- 登录失败返回 401 时自动重试

## 工具数量：67个

| 模块 | 工具数 | 说明 |
|------|--------|------|
| 首页/驾驶舱 | 9 | 指标卡片、机房列表、用能情况、报警、环境参数、模块菜单 |
| **驾驶舱大屏** | 8 | 用电、碳排放、项目、光伏、储能、充电桩、租户能耗 |
| **设备运行（温度/状态核心）** | 5 | 设备树、**运行信息（温度/状态/功率）**、能耗趋势、设备报警 |
| **设备管理** | 8 | 设备台账、类型树、拓扑、健康度阈值、测点列表 |
| 能源监控 | 1 | 全厂能源概览 |
| 用能分析 | 8 | 资产拓扑、用能查询/排名、尖峰平谷、能效、字典 |
| 报警管理 | 3 | 实时/历史/设备报警 |
| 智慧运维 | 2 | 工单、任务 |
| 报表 | 3 | 报表列表、自定义报表、点位数据 |
| **系统管理** | 14 | 用户/角色/部门/菜单/区域/日志/字典/选项 |
| 拓扑/辅助 | 6 | 全量拓扑、测点类型、文件、公共选项/字典/部门树 |

**端到端验证**：
- ✅ 55/67 工具返回真实业务数据
- ⚠️ 9 个200-空数据（业务上无数据，如金鹰世界无储能设备）
- ❌ 3 个平台500 bug（已记录在 SKILL.md）

## 系统架构

```
eFlex能碳管理平台
├── 首页 (驾驶舱)
│   ├── 指标卡片: 运行天数、累计用能、制冷量、减排、报警
│   ├── 用能情况: 今日/本月用电量、环比、趋势
│   ├── 机房能效: COP、设备电能占比
│   ├── 环境参数: 室外温度、湿度、湿球温度、焓值
│   └── 报警信息: 实时报警数、最近报警
├── 综合监控
│   ├── 能源监控: 全厂用电、设备能耗排名
│   └── 设备运行: 温度、运行状态、功率、电流 ⭐
├── 用能分析
│   ├── 用能查询/排名/占比
│   ├── 尖峰平谷
│   ├── 能效日历
│   └── COP/SCOP
├── 智慧运维
│   ├── 设备运行
│   ├── 工单管理
│   └── 任务管理
├── 报警管理
│   ├── 实时报警
│   ├── 历史报警
│   └── 设备报警
├── 报告报表
│   ├── 能源报表
│   └── 自定义报表
└── 系统管理
    ├── 用户管理
    ├── 日志管理
    └── 配置管理
```

## API 认证

```mermaid
sequenceDiagram
    Client->>API: POST /emp-admin/auth/account {username, password}
    API-->>Client: {token}
    Client->>API: GET /emp-admin/auth/account/groupList?loginName=xxx
    API-->>Client: [{tenantId, tenantName}]
    Client->>API: GET /emp-admin/auth/account/mb/token?loginName=xxx&tenantId=xxx
    API-->>Client: {token} (最终token)
    Client->>API: GET /api/path (Authorization: Bearer token)
    API-->>Client: {data}
```
