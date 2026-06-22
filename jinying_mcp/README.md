# 金鹰物业安全管理系统 MCP Server

> 基于 Snowy 1.8 框架的物业安全管理系统，提供 28 个 MCP 工具，覆盖安全管控 14 子模块 + 系统应用 + 设备监测。

---

## ⚠️ 重要规则（必读）

### 🚨 查询交互铁律

**绝不允许直接调用查询工具！必须先询问用户查询条件。**

```
Step 1: 根据用户需求，列出该工具支持的筛选条件
Step 2: 询问用户要按什么条件查询（时间范围？哪个部门？哪个责任人？）
Step 3: 用户明确条件后，组装 filters 参数调用工具
```

**交互示例：**
- 用户说"查隐患整改" → 必须先问：哪个部门？隐患状态？时间范围？责任人？
- 用户说"查值班查岗" → 必须先问：哪天？哪个项目？每页条数？
- 用户说"查维保任务" → 必须先问：哪个维保模式？任务状态？哪个组织？
- 用户说"查设备点位" → 必须先问：哪个建筑？设备类型？在线状态？

**绝对禁止：**
- ❌ 用户说"查xxx"就直接调用工具用默认参数
- ❌ 不问条件就传空 filters `"{}"`
- ❌ 返回大量数据后才说"下次可以加筛选条件"

### 🔒 CRUD 操作铁律

```
Step 1: 拉取全量数据 → 列出所有选项
Step 2: 用户确认后 → 执行写入
```

**绝对禁止：**
- ❌ 跳过查询直接写
- ❌ 猜测 ID
- ❌ 不列出完整选项
- ❌ 删除未经用户确认

---

## 📋 目录

- [快速开始](#快速开始)
- [配置说明](#配置说明)
- [工具列表](#工具列表)
  - [连接与配置](#连接与配置)
  - [通用查询](#通用查询)
  - [隐患整改](#隐患整改)
  - [隐患名称](#隐患名称)
  - [设备点位](#设备点位)
  - [维保任务](#维保任务)
  - [作业区域](#作业区域)
  - [作业票](#作业票)
  - [文档发布](#文档发布)
  - [值班查岗](#值班查岗)
  - [用户管理](#用户管理)
  - [岗位管理](#岗位管理)
- [CRUD 铁律](#crud-铁律)
- [API 端点参考](#api-端点参考)
- [常见问题](#常见问题)

## 🚀 快速开始

### 1. 安装依赖

```bash
pip install fastmcp httpx playwright
playwright install chromium
```

### 2. 配置账号

创建 `config.json`：

```json
{
  "base_url": "http://safety.jinying.com:18181",
  "username": "your_username",
  "password": "your_password"
}
```

### 3. 启动服务

```bash
cd jinying_mcp
python server.py
```

### 4. 在 Claude Desktop 中配置

编辑 `claude_desktop_config.json`：

```json
{
  "mcpServers": {
    "jinying": {
      "command": "python",
      "args": ["C:/path/to/jinying_mcp/server.py"]
    }
  }
}
```

## ⚙️ 配置说明

### 环境变量（优先级高于 config.json）

| 变量名 | 说明 | 示例 |
|--------|------|------|
| `JY_BASE_URL` | 服务器地址 | `http://safety.jinying.com:18181` |
| `JY_USERNAME` | 登录账号 | `zhangsan` |
| `JY_PASSWORD` | 登录密码 | `password123` |

### Token 缓存

- Token 自动缓存到 `token_{md5}.json`
- 有效期约 24 小时，过期前 10 分钟自动刷新
- 登录方式：API 直登 → 失败则 Playwright 无头浏览器兜底
- Snowy 框架登录密码需 RSA 加密，系统自动处理

## 📚 工具列表

### 连接与配置

---

#### `configure()`

**配置 MCP 连接参数。首次使用或切换账号时调用。**

**参数：**

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
|--------|------|------|------|--------|
| `username` | string | 否 | 登录账号 | 空 |
| `password` | string | 否 | 登录密码 | 空 |
| `token` | string | 否 | 手动设置 token | 空 |
| `base_url` | string | 否 | 服务器地址 | `http://safety.jinying.com:18181` |

**返回值：** `str` - 配置结果

**使用示例：**

```python
# 设置账号密码
configure(username="zhangsan", password="password123")

# 手动设置 token（跳过登录）
configure(token="eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...")

# 修改服务器地址
configure(base_url="http://192.168.1.100:18181")
```

**注意：**
- 修改账号密码会自动重新登录
- 手动设置 token 会跳过自动登录流程
- 配置会自动保存到 `config.json`

---

#### `get_status()`

**获取 MCP 当前连接状态。**

**参数：** 无

**返回值：** `str` - JSON 格式的状态信息，包含：
- `connected`: 是否已连接
- `username`: 当前用户名
- `token_expire`: token 过期时间
- `base_url`: 服务器地址

**使用示例：**

```python
get_status()
# 返回: '{"connected": true, "username": "zhangsan", ...}'
```

---

### 通用查询

---

#### `list_data()`

**通用分页列表查询，支持 32 个模块。**

**参数：**

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
|--------|------|------|------|--------|
| `module` | string | 是 | 模块名称（见下表） | - |
| `page` | int | 否 | 页码 | `1` |
| `page_size` | int | 否 | 每页条数 | `20` |
| `filters` | string | 否 | 筛选条件，格式 `key=value&key2=value2` | 空 |

**返回值：** `str` - JSON 格式的分页数据

**支持的模块：**

| 模块 | 说明 | API 端点 |
|------|------|----------|
| `allRisk` | 隐患查询 | `/api/allRisk/page` |
| `fix` | 隐患整改 | `/api/fix/page` |
| `audit` | 隐患审核 | `/api/audit/page` |
| `planOwn` | 我的计划 | `/api/planOwn/page` |
| `yyqx` | 应急演练 | `/api/plan/yyqx/page` |
| `publish` | 文档发布 | `/api/safetyLedgerPublish/page` |
| `ledgerAudit` | 文档审核 | `/api/safetyLedgerAudit/page` |
| `fireFile` | 消防档案 | `/api/safetyFireFile/page` |
| `quality` | 质量检查 | `/api/quality/task/page` |
| `accident` | 安全事故 | `/api/safety/accident/page` |
| `accidentCase` | 事故案例 | `/api/safety/accident/case/page` |
| `weather` | 天气预警 | `/api/safety/weather/page` |
| `assessment` | 安全评估 | `/api/assessment/page` |
| `guard` | 值班查岗 | `/api/guard/page` |
| `courseware` | 培训课件 | `/api/v2/safety/train/courseware/page` |
| `maintainTask` | 维保任务 | `/api/maintainTask/page` |
| `maintainModel` | 维保模式 | `/api/maintainModel/page` |
| `workArea` | 作业区域 | `/api/safety/work/area/page` |
| `workTicket` | 作业票 | `/api/safety/work/ticket/page` |
| `deviceThreshold` | 设备阈值 | `/api/device/data/water/getDetailList` |
| `devicePoint` | 设备点位 | `/api/device/point/fire/page` |
| `fireData` | 消防数据 | `/api/device/data/fire/page` |
| `waterData` | 水系统数据 | `/api/device/data/water/page` |
| `fireAlarm` | 消防告警 | `/api/alarm/warning/fire/pressure/page` |
| `waterAlarm` | 水系统告警 | `/api/alarm/warning/water/pressure/page` |
| `org` | 组织机构 | `/api/sysOrg/page` |
| `user` | 用户管理 | `/api/sysUser/page` |
| `position` | 岗位管理 | `/api/sysPos/page` |
| `riskName` | 隐患名称 | `/api/safety/risk/name/page` |
| `notice` | 通知公告 | `/api/sysNotice/received` |

**使用示例：**

```python
# 查询隐患整改列表（第 1 页）
list_data("fix", page=1, page_size=20)

# 查询设备点位（带筛选）
list_data("devicePoint", page=1, page_size=50, filters="status=1&type=fire")

# 查询维保任务
list_data("maintainTask", page=1, page_size=20)

# 查询用户列表
list_data("user", page=1, page_size=20)
```

---

#### `get_statistics()`

**获取统计数据。**

**参数：**

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| `category` | string | 是 | 统计类别（见下表） |

**返回值：** `str` - JSON 格式的统计数据

**支持的类别：**

| 类别 | 说明 |
|------|------|
| `workplace` | 工作台统计（今日任务、待办等） |
| `hidden_danger` | 隐患统计（总数、待整改、已完成） |
| `device` | 设备统计（在线、离线、告警） |
| `maintain` | 维保统计（任务数、完成率） |
| `weather` | 天气统计（预警数量） |

**使用示例：**

```python
# 获取工作台统计
get_statistics("workplace")

# 获取隐患统计
get_statistics("hidden_danger")

# 获取设备统计
get_statistics("device")
```

---

#### `get_org_tree()`

**获取组织架构树。**

**参数：** 无

**返回值：** `str` - JSON 格式的组织架构树

**使用示例：**

```python
get_org_tree()
```

---

#### `get_detail()`

**获取记录详情。**

**参数：**

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| `module` | string | 是 | 模块名称 |
| `id` | string | 是 | 记录 ID |

**返回值：** `str` - JSON 格式的记录详情

**支持的模块：**

- `fix` - 隐患整改详情
- `audit` - 隐患审核详情
- `planOwn` - 计划详情
- `fireFile` - 消防档案详情
- `quality` - 质量检查详情
- `accident` - 安全事故详情
- `accidentCase` - 事故案例详情
- `weather` - 天气预警详情
- `assessment` - 安全评估详情
- `guard` - 值班查岗详情
- `courseware` - 培训课件详情
- `maintainTask` - 维保任务详情
- `maintainModel` - 维保模式详情
- `workArea` - 作业区域详情
- `workTicket` - 作业票详情
- `deviceThreshold` - 设备阈值详情
- `devicePoint` - 设备点位详情
- `riskName` - 隐患名称详情
- `notice` - 通知公告详情

**使用示例：**

```python
# 获取隐患整改详情
get_detail("fix", "12345")

# 获取维保任务详情
get_detail("maintainTask", "67890")

# 获取设备点位详情
get_detail("devicePoint", "ABC123")
```

---

#### `search_plans()`

**搜索计划。**

**参数：**

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| `keyword` | string | 是 | 搜索关键词 |

**返回值：** `str` - JSON 格式的搜索结果

**使用示例：**

```python
search_plans("消防演练")
```

---

#### `do_action()`

**执行操作（如审批、提交等）。**

**参数：**

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| `module` | string | 是 | 模块名称 |
| `action` | string | 是 | 操作类型 |
| `data_json` | string | 是 | 操作数据，JSON 格式 |

**返回值：** `str` - 操作结果

**支持的操作：**

| 模块 | 操作 | 说明 |
|------|------|------|
| `fix` | `submit` | 提交整改 |
| `audit` | `approve` / `reject` | 审批通过/拒绝 |
| `ledgerAudit` | `approve` / `reject` | 文档审批 |
| `assessment` | `submit` | 提交评估 |

**使用示例：**

```python
# 提交隐患整改
do_action("fix", "submit", '{"id": "12345", "rectification": "已更换设备"}')

# 审批通过
do_action("audit", "approve", '{"id": "12345", "comment": "同意"}')

# 审批拒绝
do_action("audit", "reject", '{"id": "12345", "comment": "不符合要求"}')
```

---

#### `get_alarms()`

**获取告警数据。**

**参数：**

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
|--------|------|------|------|--------|
| `alarm_type` | string | 否 | 告警类型：`fire`（消防）/ `water`（水系统） | `fire` |
| `page` | int | 否 | 页码 | `1` |
| `page_size` | int | 否 | 每页条数 | `20` |

**返回值：** `str` - JSON 格式的告警数据

**使用示例：**

```python
# 获取消防告警
get_alarms("fire", page=1, page_size=20)

# 获取水系统告警
get_alarms("water", page=1, page_size=20)
```

---

#### `api_call()`

**通用 API 调用，可调用任意金鹰 API 端点。**

**参数：**

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| `method` | string | 是 | HTTP 方法：GET / POST / PUT / DELETE |
| `path` | string | 是 | API 路径，如 `/api/fix/page` |
| `params` | string | 否 | URL 参数，JSON 格式 |
| `json_body` | string | 否 | 请求体，JSON 格式 |

**返回值：** `str` - API 响应结果

**使用示例：**

```python
# GET 请求
api_call("GET", "/api/fix/page", params='{"pageNo": 1, "pageSize": 20}')

# POST 请求
api_call("POST", "/api/fix/add", json_body='{"name": "新隐患", "level": "一般"}')

# PUT 请求
api_call("PUT", "/api/fix/edit", json_body='{"id": "12345", "status": "已完成"}')

# DELETE 请求
api_call("DELETE", "/api/fix/delete", json_body='{"id": "12345"}')
```

**注意：**
- 所有 CRUD 工具内部都调用此方法
- 可直接使用此工具调用未封装的 API

---

### 隐患整改

---

#### `risk_fix_list()`

**查询隐患整改列表（8 条，35 字段）。**

**参数：**

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
|--------|------|------|------|--------|
| `filters` | string | 否 | 筛选条件，JSON 格式 | `"{}"` |

**返回值：** `str` - 隐患整改列表

**字段说明（35 个字段）：**

| 字段 | 类型 | 说明 |
|------|------|------|
| `id` | string | 记录 ID |
| `name` | string | 隐患名称 |
| `level` | string | 隐患等级 |
| `location` | string | 隐患位置 |
| `description` | string | 隐患描述 |
| `discoverer` | string | 发现人 |
| `discoverTime` | string | 发现时间 |
| `responsiblePerson` | string | 责任人 |
| `responsibleDept` | string | 责任部门 |
| `rectification` | string | 整改措施 |
| `rectificationTime` | string | 整改时间 |
| `status` | string | 状态（待整改/已整改/已验收） |
| `images` | array | 现场照片 |
| `rectificationImages` | array | 整改照片 |
| ... | ... | ... |

**使用示例：**

```python
# 查询全部
risk_fix_list()

# 按状态筛选
risk_fix_list('{"status": "待整改"}')

# 按责任人筛选
risk_fix_list('{"responsiblePerson": "张三"}')
```

**CRUD 铁律：**
1. 先调用此工具查询列表
2. 列出待整改项给用户
3. 用户确认后执行整改操作

---

#### `risk_fix_submit()`

**提交隐患整改。**

**参数：**

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| `record_id` | string | 是 | 整改记录 ID |
| `data_json` | string | 是 | 整改数据，JSON 格式 |

**返回值：** `str` - 提交结果

**使用示例：**

```python
# 提交整改
risk_fix_submit("12345", '{
  "rectification": "已更换灭火器",
  "rectificationTime": "2026-01-15 10:30:00",
  "rectificationImages": ["http://xxx/image1.jpg"]
}')
```

**CRUD 铁律：**
1. 先调用 `risk_fix_list` 查询待整改项
2. 列出整改项给用户确认
3. 用户确认后执行提交

---

### 隐患名称

---

#### `risk_name_list()`

**查询隐患名称列表（17 条，6 字段）。**

**参数：** 无

**返回值：** `str` - 隐患名称列表

**字段说明：**

| 字段 | 类型 | 说明 |
|------|------|------|
| `id` | string | 记录 ID |
| `name` | string | 隐患名称 |
| `category` | string | 隐患类别 |
| `level` | string | 默认等级 |
| `description` | string | 描述 |
| `createTime` | string | 创建时间 |

**使用示例：**

```python
risk_name_list()
```

---

#### `risk_name_add()`

**新增隐患名称。**

**参数：**

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| `data_json` | string | 是 | 隐患名称数据，JSON 格式 |

**返回值：** `str` - 创建结果

**必填字段：**

| 字段名 | 类型 | 说明 |
|--------|------|------|
| `name` | string | 隐患名称 |

**可选字段：**

| 字段名 | 类型 | 说明 |
|--------|------|------|
| `category` | string | 隐患类别 |
| `level` | string | 默认等级 |
| `description` | string | 描述 |

**使用示例：**

```python
risk_name_add('{
  "name": "消防通道堵塞",
  "category": "消防",
  "level": "一般",
  "description": "消防通道被物品堵塞"
}')
```

---

#### `risk_name_edit()`

**编辑隐患名称。**

**参数：**

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| `id` | string | 是 | 记录 ID |
| `data_json` | string | 是 | 要更新的字段，JSON 格式 |

**返回值：** `str` - 更新结果

**使用示例：**

```python
risk_name_edit("12345", '{
  "name": "消防通道堵塞（严重）",
  "level": "较大"
}')
```

---

### 设备点位

---

#### `device_point_list()`

**查询设备点位列表（20315 条，13 字段）。**

**参数：**

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
|--------|------|------|------|--------|
| `filters` | string | 否 | 筛选条件，JSON 格式 | `"{}"` |

**返回值：** `str` - 设备点位列表

**字段说明（13 个字段）：**

| 字段 | 类型 | 说明 |
|------|------|------|
| `id` | string | 点位 ID |
| `name` | string | 点位名称 |
| `type` | string | 点位类型 |
| `location` | string | 安装位置 |
| `building` | string | 所属建筑 |
| `floor` | string | 楼层 |
| `deviceNo` | string | 设备编号 |
| `status` | string | 状态（在线/离线） |
| `lastOnlineTime` | string | 最后在线时间 |
| `alarmStatus` | string | 告警状态 |
| `createTime` | string | 创建时间 |
| `updateTime` | string | 更新时间 |
| `remark` | string | 备注 |

**使用示例：**

```python
# 查询全部
device_point_list()

# 按类型筛选
device_point_list('{"type": "消防"}')

# 按状态筛选
device_point_list('{"status": "在线"}')

# 按建筑筛选
device_point_list('{"building": "A栋"}')
```

---

### 维保任务

---

#### `maintain_task_list()`

**查询维保任务列表（30 条，24 字段）。**

**参数：**

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
|--------|------|------|------|--------|
| `filters` | string | 否 | 筛选条件，JSON 格式 | `"{}"` |

**返回值：** `str` - 维保任务列表

**字段说明（24 个字段）：**

| 字段 | 类型 | 说明 |
|------|------|------|
| `id` | string | 任务 ID |
| `name` | string | 任务名称 |
| `type` | string | 任务类型 |
| `deviceType` | string | 设备类型 |
| `cycle` | string | 周期（日/周/月/年） |
| `lastExecuteTime` | string | 上次执行时间 |
| `nextExecuteTime` | string | 下次执行时间 |
| `responsiblePerson` | string | 责任人 |
| `responsibleDept` | string | 责任部门 |
| `status` | string | 状态（待执行/执行中/已完成） |
| `completionRate` | number | 完成率 |
| `createTime` | string | 创建时间 |
| `updateTime` | string | 更新时间 |
| `remark` | string | 备注 |
| ... | ... | ... |

**使用示例：**

```python
# 查询全部
maintain_task_list()

# 按状态筛选
maintain_task_list('{"status": "待执行"}')

# 按责任人筛选
maintain_task_list('{"responsiblePerson": "李四"}')
```

---

#### `maintain_task_add()`

**新增维保任务。**

**参数：**

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| `data_json` | string | 是 | 任务数据，JSON 格式 |

**返回值：** `str` - 创建结果

**必填字段：**

| 字段名 | 类型 | 说明 |
|--------|------|------|
| `name` | string | 任务名称 |
| `type` | string | 任务类型 |
| `deviceType` | string | 设备类型 |
| `cycle` | string | 周期 |
| `responsiblePerson` | string | 责任人 |

**可选字段：**

| 字段名 | 类型 | 说明 |
|--------|------|------|
| `responsibleDept` | string | 责任部门 |
| `nextExecuteTime` | string | 下次执行时间 |
| `remark` | string | 备注 |

**使用示例：**

```python
maintain_task_add('{
  "name": "消防设备月度检查",
  "type": "例行检查",
  "deviceType": "消防",
  "cycle": "月",
  "responsiblePerson": "李四",
  "responsibleDept": "安保部",
  "nextExecuteTime": "2026-02-01 09:00:00",
  "remark": "每月1日执行"
}')
```

---

### 作业区域

---

#### `work_area_list()`

**查询作业区域列表（10 字段）。**

**参数：** 无

**返回值：** `str` - 作业区域列表

**字段说明：**

| 字段 | 类型 | 说明 |
|------|------|------|
| `id` | string | 区域 ID |
| `name` | string | 区域名称 |
| `location` | string | 位置 |
| `manager` | string | 负责人 |
| `phone` | string | 联系电话 |
| `status` | string | 状态 |
| `createTime` | string | 创建时间 |
| `updateTime` | string | 更新时间 |
| `remark` | string | 备注 |
| `area` | number | 面积（㎡） |

**使用示例：**

```python
work_area_list()
```

---

#### `work_area_add()`

**新增作业区域。**

**参数：**

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| `data_json` | string | 是 | 区域数据，JSON 格式 |

**返回值：** `str` - 创建结果

**必填字段：**

| 字段名 | 类型 | 说明 |
|--------|------|------|
| `name` | string | 区域名称 |
| `location` | string | 位置 |
| `manager` | string | 负责人 |

**可选字段：**

| 字段名 | 类型 | 说明 |
|--------|------|------|
| `phone` | string | 联系电话 |
| `status` | string | 状态 |
| `remark` | string | 备注 |
| `area` | number | 面积（㎡） |

**使用示例：**

```python
work_area_add('{
  "name": "高空作业区A",
  "location": "B栋楼顶",
  "manager": "王五",
  "phone": "13800138000",
  "area": 500,
  "remark": "限高作业"
}')
```

---

#### `work_area_edit()`

**编辑作业区域。**

**参数：**

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| `id` | string | 是 | 区域 ID |
| `data_json` | string | 是 | 要更新的字段，JSON 格式 |

**返回值：** `str` - 更新结果

**使用示例：**

```python
work_area_edit("12345", '{
  "manager": "赵六",
  "phone": "13900139000"
}')
```

---

#### `work_area_delete()`

**删除作业区域。**

**参数：**

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| `id` | string | 是 | 区域 ID |

**返回值：** `str` - 删除结果

**使用示例：**

```python
work_area_delete("12345")
```

**注意：**
- 删除前必须先调用 `work_area_list` 查询区域信息
- 删除操作不可逆，需用户确认

---

### 作业票

---

#### `work_ticket_list()`

**查询作业票列表（14 字段）。**

**参数：**

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
|--------|------|------|------|--------|
| `filters` | string | 否 | 筛选条件，JSON 格式 | `"{}"` |

**返回值：** `str` - 作业票列表

**字段说明（14 个字段）：**

| 字段 | 类型 | 说明 |
|------|------|------|
| `id` | string | 作业票 ID |
| `ticketNo` | string | 票号 |
| `type` | string | 作业类型 |
| `location` | string | 作业地点 |
| `startTime` | string | 开始时间 |
| `endTime` | string | 结束时间 |
| `applicant` | string | 申请人 |
| `approver` | string | 审批人 |
| `status` | string | 状态（待审批/已通过/已拒绝/已完成） |
| `safetyMeasures` | string | 安全措施 |
| `workers` | string | 作业人员 |
| `createTime` | string | 创建时间 |
| `updateTime` | string | 更新时间 |
| `remark` | string | 备注 |

**使用示例：**

```python
# 查询全部
work_ticket_list()

# 按状态筛选
work_ticket_list('{"status": "待审批"}')

# 按类型筛选
work_ticket_list('{"type": "高空作业"}')
```

---

### 文档发布

---

#### `document_publish_list()`

**查询文档发布列表。**

**参数：**

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
|--------|------|------|------|--------|
| `filters` | string | 否 | 筛选条件，JSON 格式 | `"{}"` |

**返回值：** `str` - 文档发布列表

**使用示例：**

```python
document_publish_list()
```

---

### 值班查岗

---

#### `guard_list()`

**查询值班查岗记录（2267 条，18 字段）。**

**参数：**

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
|--------|------|------|------|--------|
| `filters` | string | 否 | 筛选条件，JSON 格式 | `"{}"` |

**返回值：** `str` - 值班查岗记录

**字段说明（18 个字段）：**

| 字段 | 类型 | 说明 |
|------|------|------|
| `id` | string | 记录 ID |
| `date` | string | 日期 |
| `shift` | string | 班次 |
| `guardPerson` | string | 值班人 |
| `checkPerson` | string | 查岗人 |
| `checkTime` | string | 查岗时间 |
| `status` | string | 状态（在岗/脱岗） |
| `location` | string | 值班地点 |
| `phone` | string | 联系电话 |
| `checkResult` | string | 查岗结果 |
| `images` | array | 现场照片 |
| `createTime` | string | 创建时间 |
| `updateTime` | string | 更新时间 |
| `remark` | string | 备注 |
| ... | ... | ... |

**使用示例：**

```python
# 查询全部
guard_list()

# 按日期筛选
guard_list('{"date": "2026-01-15"}')

# 按值班人筛选
guard_list('{"guardPerson": "张三"}')
```

---

### 用户管理

---

#### `user_list()`

**查询用户列表（105 条，13 字段）。**

**参数：**

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
|--------|------|------|------|--------|
| `filters` | string | 否 | 筛选条件，JSON 格式 | `"{}"` |

**返回值：** `str` - 用户列表

**字段说明（13 个字段）：**

| 字段 | 类型 | 说明 |
|------|------|------|
| `id` | string | 用户 ID |
| `username` | string | 用户名 |
| `realname` | string | 真实姓名 |
| `phone` | string | 手机号 |
| `email` | string | 邮箱 |
| `department` | string | 部门 |
| `position` | string | 岗位 |
| `role` | string | 角色 |
| `status` | string | 状态（启用/禁用） |
| `lastLoginTime` | string | 最后登录时间 |
| `createTime` | string | 创建时间 |
| `updateTime` | string | 更新时间 |
| `remark` | string | 备注 |

**使用示例：**

```python
# 查询全部
user_list()

# 按部门筛选
user_list('{"department": "安保部"}')

# 按角色筛选
user_list('{"role": "管理员"}')
```

---

### 岗位管理

---

#### `position_list()`

**查询岗位列表（35 条，10 字段）。**

**参数：**

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
|--------|------|------|------|--------|
| `filters` | string | 否 | 筛选条件，JSON 格式 | `"{}"` |

**返回值：** `str` - 岗位列表

**字段说明（10 个字段）：**

| 字段 | 类型 | 说明 |
|------|------|------|
| `id` | string | 岗位 ID |
| `name` | string | 岗位名称 |
| `code` | string | 岗位编码 |
| `department` | string | 所属部门 |
| `level` | string | 岗位级别 |
| `description` | string | 岗位描述 |
| `status` | string | 状态 |
| `createTime` | string | 创建时间 |
| `updateTime` | string | 更新时间 |
| `remark` | string | 备注 |

**使用示例：**

```python
# 查询全部
position_list()

# 按部门筛选
position_list('{"department": "安保部"}')
```

---

### 模块索引

---

#### `list_crud_modules()`

**列出所有可用的模块化 CRUD 工具。**

**参数：** 无

**返回值：** `str` - 模块列表

**使用示例：**

```python
list_crud_modules()
```

---

## ⚠️ CRUD 铁律

所有写操作（创建/更新/删除）必须遵循三步法：

```
Step 1: 拉取全量数据 → 列出所有选项
Step 2: 把选项交给用户 → 等待明确选择
Step 3: 用户确认后 → 执行写入
```

### 各操作前置查询

| 操作 | 必须先查 | 为什么 |
|------|---------|--------|
| 提交隐患整改 | `risk_fix_list` | 确认待整改项 |
| 新增隐患名称 | `risk_name_list` | 避免重复 |
| 新增维保任务 | `user_list` | 需要责任人信息 |
| 新增作业区域 | `work_area_list` | 避免重复 |
| 编辑作业区域 | `work_area_list` | 确认区域存在 |
| 删除作业区域 | `work_area_list` | 删除不可逆 |

### 绝对禁止

- ❌ 跳过查询直接写
- ❌ 猜测 ID、名称
- ❌ 不列出完整选项
- ❌ 删除操作未经用户确认

---

## 📖 API 端点参考

### 安全管控（14 模块）

| 模块 | API 端点 | 说明 |
|------|----------|------|
| 工作台 | `/api/workplace/*` | 工作台统计 |
| 隐患整改 | `/api/fix/*` | 隐患整改 CRUD |
| 隐患审核 | `/api/audit/*` | 隐患审核 CRUD |
| 我的计划 | `/api/planOwn/*` | 个人计划管理 |
| 应急演练 | `/api/plan/yyqx/*` | 演练计划 |
| 文档发布 | `/api/safetyLedgerPublish/*` | 文档发布 CRUD |
| 文档审核 | `/api/safetyLedgerAudit/*` | 文档审核 |
| 消防档案 | `/api/safetyFireFile/*` | 消防档案管理 |
| 质量检查 | `/api/quality/task/*` | 质量检查任务 |
| 安全事故 | `/api/safety/accident/*` | 事故记录 |
| 事故案例 | `/api/safety/accident/case/*` | 案例库 |
| 天气预警 | `/api/safety/weather/*` | 天气预警 |
| 安全评估 | `/api/assessment/*` | 安全评估 |
| 值班查岗 | `/api/guard/*` | 值班管理 |

### 系统应用

| 模块 | API 端点 | 说明 |
|------|----------|------|
| 组织机构 | `/api/sysOrg/*` | 组织架构树 |
| 用户管理 | `/api/sysUser/*` | 用户 CRUD |
| 岗位管理 | `/api/sysPos/*` | 岗位 CRUD |

### 设备监测

| 模块 | API 端点 | 说明 |
|------|----------|------|
| 设备阈值 | `/api/device/data/water/getDetailList` | 设备阈值配置 |
| 设备点位 | `/api/device/point/fire/*` | 设备点位管理 |
| 消防数据 | `/api/device/data/fire/*` | 消防设备数据 |
| 水系统数据 | `/api/device/data/water/*` | 水系统设备数据 |
| 消防告警 | `/api/alarm/warning/fire/pressure/*` | 消防压力告警 |
| 水系统告警 | `/api/alarm/warning/water/pressure/*` | 水系统压力告警 |

---

## 🔧 常见问题

### Q: Token 过期怎么办？

A: Token 自动刷新，无需手动操作。如果失败，调用 `configure(username, password)` 重新登录。

### Q: 为什么 API 直登失败？

A: Snowy 框架登录密码需 RSA 加密，系统会自动处理。如果仍然失败，会自动启动 Playwright 无头浏览器兜底登录。

### Q: 如何查询大量数据？

A: 使用 `list_data` 工具，调整 `page_size` 参数（建议不超过 100）。

### Q: 如何执行审批操作？

A: 使用 `do_action` 工具，指定模块和操作类型（`approve` / `reject`）。

---

## 📊 系统统计

| 模块 | 数量 | 说明 |
|------|------|------|
| 隐患整改 | 8 | 待整改项 |
| 隐患名称 | 17 | 预定义名称 |
| 设备点位 | 20315 | 消防设备 |
| 维保任务 | 30 | 待执行任务 |
| 值班查岗 | 2267 | 历史记录 |
| 用户 | 105 | 系统用户 |
| 岗位 | 35 | 岗位定义 |

---

## 📄 许可证

本项目仅供学习和内部使用。
