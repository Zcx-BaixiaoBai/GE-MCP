# 123 物联网平台 MCP Server

> 基于 sd123iot 物联网平台的设备监控系统，提供 9 个 MCP 工具，支持 HTTP 查询 + MQTT 实时推送架构。

---

## ⚠️ 重要规则（必读）

### 🚨 查询交互铁律

**绝不允许直接调用查询工具！必须先询问用户查询条件。**

```
Step 1: 根据用户需求，列出该工具支持的筛选条件
Step 2: 询问用户要按什么条件查询（哪个项目？哪个设备？在线状态？）
Step 3: 用户明确条件后，组装参数调用工具
```

**交互示例：**
- 用户说"查设备列表" → 必须先问：哪个项目？是否只看在线？
- 用户说"查设备详情" → 必须先问：哪个设备？（如不知道ID，先查设备列表）
- 用户说"查实时数据" → 必须先问：哪个设备的实时数据？
- 用户说"查告警" → 必须先问：查全部离线设备？还是某个设备的告警？

**绝对禁止：**
- ❌ 用户说"查设备"就直接调用 `device_list()` 不加筛选
- ❌ 不问条件就传空参数
- ❌ 返回783台设备后才说"下次可以按项目筛选"

### 🔒 只读系统说明

123 平台是只读监控系统，**无写操作**，不需要 CRUD 确认流程。
所有工具都是查询类，但仍需遵循查询交互铁律。

---

## 📋 目录

- [快速开始](#快速开始)
- [配置说明](#配置说明)
- [架构说明](#架构说明)
- [工具列表](#工具列表)
  - [连接与配置](#连接与配置)
  - [设备查询](#设备查询)
  - [实时数据](#实时数据)
  - [告警查询](#告警查询)
  - [项目统计](#项目统计)
  - [通用 API 调用](#通用-api-调用)
- [MQTT 协议详解](#mqtt-协议详解)
- [常见问题](#常见问题)

## 🚀 快速开始

### 1. 安装依赖

```bash
pip install fastmcp httpx paho-mqtt
```

### 2. 配置账号

创建 `config.json`：

```json
{
  "base_url": "https://cloud.sd123iot.com:8443/usrCloud",
  "mqtt_server": "comm.sd123iot.com",
  "mqtt_port": 443,
  "accounts": [
    {
      "project": "项目1",
      "account": "account1",
      "password": "password1"
    },
    {
      "project": "项目2",
      "account": "account2",
      "password": "password2"
    }
  ]
}
```

### 3. 启动服务

```bash
cd sd123_mcp
python server.py
```

### 4. 在 Claude Desktop 中配置

编辑 `claude_desktop_config.json`：

```json
{
  "mcpServers": {
    "sd123": {
      "command": "python",
      "args": ["C:/path/to/sd123_mcp/server.py"]
    }
  }
}
```

## ⚙️ 配置说明

### 环境变量（单账号模式）

| 变量名 | 说明 | 示例 |
|--------|------|------|
| `SD123_BASE_URL` | HTTP API 地址 | `https://cloud.sd123iot.com:8443/usrCloud` |
| `SD123_MQTT_SERVER` | MQTT 服务器 | `comm.sd123iot.com` |
| `SD123_MQTT_PORT` | MQTT 端口 | `443` |
| `SD123_PROJECT` | 项目名称 | `项目1` |
| `SD123_ACCOUNT` | 登录账号 | `account1` |
| `SD123_PASSWORD` | 登录密码 | `password1` |

### 多账号配置

`config.json` 中的 `accounts` 数组支持配置多个项目账号：

```json
{
  "accounts": [
    {"project": "项目A", "account": "user_a", "password": "pass_a"},
    {"project": "项目B", "account": "user_b", "password": "pass_b"},
    {"project": "项目C", "account": "user_c", "password": "pass_c"}
  ]
}
```

**注意：**
- 密码使用 MD5 加密存储
- 每个账号独立登录，独立订阅 MQTT
- 启动时会自动登录所有账号并建立 MQTT 连接

### Token 缓存

- Token 自动缓存到内存，无需持久化
- HTTP API 无 Token 过期机制（MQTT 连接保持活跃即可）

## 🏗️ 架构说明

### HTTP + MQTT 混合架构

123 物联网平台采用极简 HTTP API + MQTT 实时推送的混合架构：

```
┌─────────────────┐         ┌──────────────────┐
│   HTTP API      │         │   MQTT Broker    │
│  (仅 2 个端点)   │         │  (实时数据推送)    │
└────────┬────────┘         └────────┬─────────┘
         │                           │
         │ GET /dev/getDevs          │ /app/data/{devid}/u
         │                           │
         ▼                           ▼
┌─────────────────────────────────────────────────┐
│              MCP Server                         │
│  ┌──────────────┐      ┌──────────────────┐    │
│  │ HTTP 查询     │      │ MQTT 订阅线程     │    │
│  │ (设备列表)    │      │ (实时数据缓存)    │    │
│  └──────────────┘      └──────────────────┘    │
│           │                     │               │
│           ▼                     ▼               │
│  ┌────────────────────────────────────────┐    │
│  │         内存缓存 (_device_info)         │    │
│  │  - 设备基础信息 (name, type, ...)      │    │
│  │  - 实时数据 (温度, 湿度, 电压, ...)    │    │
│  └────────────────────────────────────────┘    │
└─────────────────────────────────────────────────┘
```

### 数据流向

1. **启动时**：登录所有账号 → 获取设备列表 → 建立 MQTT 连接 → 订阅所有设备
2. **运行时**：MQTT 推送实时数据 → 更新内存缓存 → MCP 工具查询缓存
3. **查询时**：MCP 工具直接读取内存缓存，无需实时 HTTP 请求

### 性能特点

- **低延迟**：实时数据延迟 < 1 秒（MQTT 推送）
- **低负载**：内存缓存，无需频繁 HTTP 请求
- **高并发**：支持 23 个项目、783 台设备同时监控

## 📚 工具列表

### 连接与配置

---

#### `configure()`

**配置 MCP 连接参数。**

**参数：**

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
|--------|------|------|------|--------|
| `base_url` | string | 否 | HTTP API 地址 | `https://cloud.sd123iot.com:8443/usrCloud` |
| `mqtt_server` | string | 否 | MQTT 服务器 | `comm.sd123iot.com` |
| `mqtt_port` | int | 否 | MQTT 端口 | `443` |
| `accounts_json` | string | 否 | 账号配置，JSON 格式 | 空 |

**返回值：** `str` - 配置结果

**使用示例：**

```python
# 配置基础参数
configure(
    base_url="https://cloud.sd123iot.com:8443/usrCloud",
    mqtt_server="comm.sd123iot.com",
    mqtt_port=443
)

# 配置账号
configure(accounts_json='[{"project": "项目1", "account": "user1", "password": "pass1"}]')
```

**注意：**
- 修改配置后需要重启 MCP Server
- 账号密码使用 MD5 加密

---

#### `get_status()`

**获取 MCP 当前状态。**

**参数：** 无

**返回值：** `str` - JSON 格式的状态信息，包含：
- `mqtt_connected`: MQTT 是否连接
- `mqtt_subscriptions`: MQTT 订阅数量
- `devices_total`: 设备总数
- `devices_with_data`: 有实时数据的设备数
- `accounts_count`: 账号数量

**使用示例：**

```python
get_status()
# 返回: '{"mqtt_connected": true, "devices_total": 783, ...}'
```

---

### 设备查询

---

#### `device_list()`

**列出所有设备。**

**参数：**

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
|--------|------|------|------|--------|
| `project` | string | 否 | 按项目筛选 | 空（所有项目） |
| `online_only` | bool | 否 | 仅显示在线设备 | `false` |

**返回值：** `str` - JSON 格式的设备列表

**字段说明：**

| 字段 | 类型 | 说明 |
|------|------|------|
| `devid` | string | 设备 ID |
| `name` | string | 设备名称 |
| `type` | string | 设备类型 |
| `project` | string | 所属项目 |
| `location` | string | 安装位置 |
| `online` | bool | 是否在线 |
| `lastOnlineTime` | string | 最后在线时间 |

**使用示例：**

```python
# 查询所有设备
device_list()

# 按项目筛选
device_list(project="项目1")

# 仅显示在线设备
device_list(online_only=true)

# 组合筛选
device_list(project="项目1", online_only=true)
```

---

#### `device_detail()`

**获取设备详情（含实时数据）。**

**参数：**

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| `devid` | string | 是 | 设备 ID |

**返回值：** `str` - JSON 格式的设备详情

**字段说明：**

| 字段 | 类型 | 说明 |
|------|------|------|
| `devid` | string | 设备 ID |
| `name` | string | 设备名称 |
| `type` | string | 设备类型 |
| `project` | string | 所属项目 |
| `location` | string | 安装位置 |
| `online` | bool | 是否在线 |
| `lastOnlineTime` | string | 最后在线时间 |
| `realtime` | object | 实时数据（见下表） |

**实时数据字段（示例）：**

| 字段 | 类型 | 说明 |
|------|------|------|
| `temperature` | number | 温度（℃） |
| `humidity` | number | 湿度（%） |
| `voltage` | number | 电压（V） |
| `current` | number | 电流（A） |
| `power` | number | 功率（W） |
| `energy` | number | 电量（kWh） |
| `waterLevel` | number | 水位（m） |
| `pressure` | number | 压力（MPa） |
| `lastUpdateTime` | string | 数据更新时间 |

**使用示例：**

```python
device_detail("DEV001")
# 返回:
# {
#   "devid": "DEV001",
#   "name": "温湿度传感器",
#   "type": "sensor",
#   "project": "项目1",
#   "location": "A栋3楼",
#   "online": true,
#   "realtime": {
#     "temperature": 25.5,
#     "humidity": 60.2,
#     "lastUpdateTime": "2026-01-15 10:30:00"
#   }
# }
```

---

### 实时数据

---

#### `realtime_data()`

**获取设备实时数据。**

**参数：**

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| `devid` | string | 是 | 设备 ID |

**返回值：** `str` - JSON 格式的实时数据

**字段说明：**

| 字段 | 类型 | 说明 |
|------|------|------|
| `devid` | string | 设备 ID |
| `data` | object | 实时数据 |
| `lastUpdateTime` | string | 数据更新时间 |

**使用示例：**

```python
realtime_data("DEV001")
# 返回:
# {
#   "devid": "DEV001",
#   "data": {
#     "temperature": 25.5,
#     "humidity": 60.2,
#     "voltage": 220.5,
#     "current": 0.5
#   },
#   "lastUpdateTime": "2026-01-15 10:30:00"
# }
```

---

#### `realtime_all()`

**获取所有设备的实时数据。**

**参数：**

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
|--------|------|------|------|--------|
| `project` | string | 否 | 按项目筛选 | 空（所有项目） |
| `online_only` | bool | 否 | 仅显示在线设备 | `false` |

**返回值：** `str` - JSON 格式的实时数据列表

**使用示例：**

```python
# 获取所有设备的实时数据
realtime_all()

# 按项目筛选
realtime_all(project="项目1")

# 仅显示在线设备
realtime_all(online_only=true)

# 组合筛选
realtime_all(project="项目1", online_only=true)
```

**注意：**
- 返回数据量可能很大（783 台设备）
- 建议使用筛选条件缩小范围

---

### 告警查询

---

#### `device_alarms()`

**查询设备告警。**

**参数：**

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
|--------|------|------|------|--------|
| `devid` | string | 否 | 设备 ID（留空查询所有设备） | 空 |
| `alarm_type` | string | 否 | 告警类型：`offline`（离线）/ `threshold`（阈值） | 空（所有类型） |

**返回值：** `str` - JSON 格式的告警列表

**字段说明：**

| 字段 | 类型 | 说明 |
|------|------|------|
| `devid` | string | 设备 ID |
| `name` | string | 设备名称 |
| `project` | string | 所属项目 |
| `alarmType` | string | 告警类型 |
| `alarmTime` | string | 告警时间 |
| `alarmValue` | string | 告警值 |
| `threshold` | string | 阈值 |
| `status` | string | 告警状态（未处理/已处理） |

**使用示例：**

```python
# 查询所有告警
device_alarms()

# 查询指定设备的告警
device_alarms(devid="DEV001")

# 查询离线告警
device_alarms(alarm_type="offline")

# 查询阈值告警
device_alarms(alarm_type="threshold")

# 组合查询
device_alarms(devid="DEV001", alarm_type="threshold")
```

---

### 项目统计

---

#### `project_summary()`

**项目统计摘要。**

**参数：** 无

**返回值：** `str` - JSON 格式的统计信息

**字段说明：**

| 字段 | 类型 | 说明 |
|------|------|------|
| `total_projects` | number | 项目总数 |
| `total_devices` | number | 设备总数 |
| `online_devices` | number | 在线设备数 |
| `offline_devices` | number | 离线设备数 |
| `online_rate` | number | 在线率（%） |
| `projects` | array | 各项目详情 |

**使用示例：**

```python
project_summary()
# 返回:
# {
#   "total_projects": 23,
#   "total_devices": 783,
#   "online_devices": 613,
#   "offline_devices": 170,
#   "online_rate": 78.3,
#   "projects": [
#     {
#       "name": "项目1",
#       "devices": 48,
#       "online": 43,
#       "offline": 5,
#       "online_rate": 89.6
#     },
#     ...
#   ]
# }
```

---

### 通用 API 调用

---

#### `api_call()`

**通用 HTTP API 调用。**

**参数：**

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| `method` | string | 是 | HTTP 方法：GET / POST |
| `path` | string | 是 | API 路径，如 `/user/login` |
| `params` | string | 否 | URL 参数，JSON 格式 |
| `json_body` | string | 否 | 请求体，JSON 格式 |
| `account` | string | 否 | 使用指定账号（留空使用第一个账号） |

**返回值：** `str` - API 响应结果

**使用示例：**

```python
# 登录
api_call(
    method="POST",
    path="/user/login",
    json_body='{"account": "user1", "password": "md5_password"}'
)

# 获取设备列表
api_call(
    method="GET",
    path="/dev/getDevs",
    params='{"pageNo": 1, "pageSize": 20}'
)

# 使用指定账号
api_call(
    method="GET",
    path="/dev/getDevs",
    account="项目1"
)
```

**注意：**
- 密码需要 MD5 加密后传递
- 仅支持 2 个 HTTP 端点：`/user/login` 和 `/dev/getDevs`
- 其他数据通过 MQTT 实时推送获取

---

## 📡 MQTT 协议详解

### 连接参数

| 参数 | 值 | 说明 |
|------|-----|------|
| Server | `comm.sd123iot.com` | MQTT 服务器 |
| Port | `443` | MQTT 端口（WebSocket） |
| Username | `{account}` | 登录账号 |
| Password | `t:{token}` | Token（`t:` 前缀） |
| Client ID | `mcp_{account}_{timestamp}` | 客户端 ID（自动生成） |

### Topic 格式

| Topic | 方向 | 说明 |
|-------|------|------|
| `/app/data/{devid}/u` | 订阅 | 设备实时数据推送 |
| `/app/cmd/{devid}/d` | 发布 | 设备控制命令（未实现） |

### 消息格式

**实时数据推送（`/app/data/{devid}/u`）：**

```json
{
  "devid": "DEV001",
  "timestamp": 1705312200,
  "data": [
    {
      "name": "temperature",
      "value": 25.5,
      "unit": "℃"
    },
    {
      "name": "humidity",
      "value": 60.2,
      "unit": "%"
    }
  ]
}
```

### 数据更新机制

1. **MQTT 推送**：设备每 5-30 秒推送一次实时数据
2. **内存缓存**：MCP Server 接收 MQTT 消息后更新内存缓存
3. **工具查询**：MCP 工具直接读取内存缓存，无需实时请求

### 延迟说明

- **实时数据延迟**：< 1 秒（MQTT 推送到 MCP 工具查询）
- **设备列表延迟**：启动时一次性获取，之后不更新
- **告警延迟**：< 1 秒（基于实时数据判断）

---

## 🔧 常见问题

### Q: MQTT 连接失败怎么办？

A: 检查：
1. 账号密码是否正确
2. 网络是否可以访问 `comm.sd123iot.com:443`
3. 防火墙是否阻止 WebSocket 连接

可以使用 `get_status()` 查看 MQTT 连接状态。

### Q: 为什么某些设备没有实时数据？

A: 可能原因：
1. 设备离线（检查 `device_detail` 中的 `online` 字段）
2. 设备未上报数据（某些设备只在特定条件下上报）
3. MQTT 订阅失败（重启 MCP Server）

### Q: 实时数据更新慢怎么办？

A: 实时数据延迟取决于设备上报频率：
- 温度/湿度传感器：5-10 秒
- 电表/水表：10-30 秒
- 告警设备：立即上报

如果延迟超过 30 秒，可能是设备故障或网络问题。

### Q: 如何控制设备？

A: 当前版本仅支持数据查询，不支持设备控制。设备控制需要发布 MQTT 命令到 `/app/cmd/{devid}/d`，但 123 物联网平台未提供控制协议文档。

### Q: 为什么 HTTP API 只有 2 个端点？

A: 123 物联网平台的设计理念是"实时优先"：
- HTTP API 仅用于登录和获取设备列表
- 所有实时数据通过 MQTT 推送
- 这种架构降低了服务器负载，提高了实时性

### Q: 如何添加新账号？

A: 编辑 `config.json`，在 `accounts` 数组中添加新账号，然后重启 MCP Server：

```json
{
  "accounts": [
    {"project": "现有项目", "account": "user1", "password": "pass1"},
    {"project": "新项目", "account": "user2", "password": "pass2"}
  ]
}
```

### Q: 内存占用过高怎么办？

A: 当前系统监控 783 台设备，内存占用约 50-100 MB。如果内存占用过高：
1. 减少 `accounts` 中的账号数量
2. 使用 `project` 参数筛选特定项目
3. 定期重启 MCP Server 清理缓存

---

## 📊 系统统计

| 指标 | 数值 | 说明 |
|------|------|------|
| 项目总数 | 23 | 配置的账号数量 |
| 设备总数 | 783 | 所有项目的设备数 |
| 在线设备 | 613 | 当前在线的设备 |
| 离线设备 | 170 | 当前离线的设备 |
| 在线率 | 78.3% | 设备在线率 |
| MQTT 订阅 | 783 | 订阅的 Topic 数量 |
| 内存占用 | 50-100 MB | 缓存实时数据 |

---

## 📖 API 端点参考

### HTTP API（仅 2 个端点）

| 端点 | 方法 | 说明 |
|------|------|------|
| `/user/login` | POST | 用户登录，返回 Token |
| `/dev/getDevs` | GET | 获取设备列表 |

**登录请求：**

```json
POST /user/login
{
  "account": "user1",
  "password": "md5_password"
}
```

**登录响应：**

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
    "expiresIn": 86400
  }
}
```

**设备列表请求：**

```json
GET /dev/getDevs?pageNo=1&pageSize=20
Authorization: Bearer {token}
```

**设备列表响应：**

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "total": 783,
    "list": [
      {
        "devid": "DEV001",
        "name": "温湿度传感器",
        "type": "sensor",
        "location": "A栋3楼",
        "online": true,
        "lastOnlineTime": "2026-01-15 10:30:00"
      }
    ]
  }
}
```

---

## 📄 许可证

本项目仅供学习和内部使用。
