# 瑞信电表 MCP Server

> 通过 Model Context Protocol (MCP) 封装瑞信智慧预付费管控系统，提供 81 个工具接口，支持房间、建筑、用户、电价方案、身份标签、设备管理等全部功能。

---

## ⚠️ 重要规则（必读）

### 🚨 查询交互铁律

**绝不允许直接调用查询工具！必须先询问用户查询条件。**

```
Step 1: 根据用户需求，列出该工具支持的筛选条件
Step 2: 询问用户要按什么条件查询（时间范围？哪个建筑？哪个房间？）
Step 3: 用户明确条件后，组装 filters 参数调用工具
```

**交互示例：**
- 用户说"查充值记录" → 必须先问：哪个房间？时间范围？每页条数？
- 用户说"查设备列表" → 必须先问：哪个网关？设备类型？在线状态？
- 用户说"查预警记录" → 必须先问：时间范围？预警类型？哪个建筑？

**绝对禁止：**
- ❌ 用户说"查xxx"就直接调用工具用默认参数
- ❌ 不问条件就传空 filters `"{}"`
- ❌ 返回大量数据后才说"下次可以加筛选条件"

### 🔒 CRUD 操作铁律

```
Step 1: 拉取全量数据 → 列出所有选项给用户
Step 2: 用户明确选择后 → 执行写入
```

**绝对禁止：**
- ❌ 跳过查询直接写
- ❌ 猜测 ID、名称、编码
- ❌ `electricprice` 直接写数字（必须 `[{"price":0.72}]` 格式）

---

## 📋 目录

- [重要规则](#-重要规则必读)
- [快速开始](#快速开始)
- [配置说明](#配置说明)
- [工具列表](#工具列表)
  - [连接与配置](#连接与配置)
  - [房间管理](#房间管理)
  - [建筑管理](#建筑管理)
  - [用户管理](#用户管理)
  - [电价方案管理](#电价方案管理)
  - [身份标签管理](#身份标签管理)
  - [设备管理](#设备管理)
  - [预付费管理](#预付费管理)
  - [设备信号](#设备信号)
  - [能源分析](#能源分析)
  - [大屏展示](#大屏展示)
- [CRUD 铁律](#crud-铁律)
- [常见问题](#常见问题)

## 🚀 快速开始

### 1. 安装依赖

```bash
pip install fastmcp httpx pycryptodome playwright
playwright install chromium
```

### 2. 配置账号

创建 `config.json`：

```json
{
  "base_url": "http://netge.czrxdzonline.cn",
  "username": "张宸熙",
  "password": "zcx@123456"
}
```

### 3. 启动服务

```bash
cd ruixin_mcp
python server.py
```

### 4. 在 Claude Desktop 中配置

编辑 `claude_desktop_config.json`：

```json
{
  "mcpServers": {
    "ruixin": {
      "command": "python",
      "args": ["C:/path/to/ruixin_mcp/server.py"]
    }
  }
}
```

## ⚙️ 配置说明

### 环境变量（优先级高于 config.json）

| 变量名 | 说明 | 示例 |
|--------|------|------|
| `RX_BASE_URL` | 服务器地址 | `http://netge.czrxdzonline.cn` |
| `RX_USERNAME` | 登录账号 | `张宸熙` |
| `RX_PASSWORD` | 登录密码 | `zcx@123456` |

### Token 缓存

- Token 自动缓存到 `token_{md5}.json`
- 有效期约 8 小时，过期前 10 分钟自动刷新
- 登录方式：RSA 加密密码 → API 直登 → 失败则 Playwright 无头浏览器兜底

## 📚 工具列表

### 连接与配置

---

#### `configure()`

**配置瑞信电表 MCP 连接参数。**

**参数：**

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
|--------|------|------|------|--------|
| `username` | string | 否 | 登录用户名 | 空 |
| `password` | string | 否 | 登录密码 | 空 |
| `token` | string | 否 | 手动设置 token | 空 |
| `base_url` | string | 否 | 服务器地址 | `http://netge.czrxdzonline.cn` |

**返回值：** `str` - 配置结果

**使用示例：**

```python
# 设置账号密码（凭据请勿写入代码/文档，运行时输入）
configure(username="你的账号", password="你的密码")

# 手动设置 token（跳过登录）
configure(token="eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...")

# 修改服务器地址
configure(base_url="http://192.168.1.100:8080")
```

**注意：**
- 修改账号密码会自动重新登录
- 手动设置 token 会跳过自动登录流程
- 配置会自动保存到 `config.json`

---

#### `get_status()`

**获取瑞信电表 MCP 当前连接状态。**

**参数：** 无

**返回值：** `str` - JSON 格式的状态信息，包含：
- `connected`: 是否已连接
- `username`: 当前用户名
- `token_expire`: token 过期时间
- `base_url`: 服务器地址

**使用示例：**

```python
get_status()
# 返回: '{"connected": true, "username": "张宸熙", ...}'
```

---

#### `list_api_modules()`

**列出所有可用的 API 模块。**

**参数：** 无

**返回值：** `str` - 模块列表（共 10 个模块）

**使用示例：**

```python
list_api_modules()
# 返回: "基础数据管理(17个API)\n预付费管理(25个API)\n..."
```

---

#### `api_call()`

**通用 API 调用，可调用任意瑞信 API 端点。**

**参数：**

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| `method` | string | 是 | HTTP 方法：GET / POST / PUT / DELETE |
| `path` | string | 是 | API 路径，如 `/api/basic/rooms/query` |
| `params` | string | 否 | URL 参数，JSON 格式 |
| `json_body` | string | 否 | 请求体，JSON 格式 |

**返回值：** `str` - API 响应结果

**使用示例：**

```python
# GET 请求
api_call("GET", "/api/basic/rooms/query", params='{"name": "101"}')

# POST 请求
api_call("POST", "/api/basic/rooms", json_body='{"name": "101室", "buildingid": 2356}')

# PUT 请求（更新）
api_call("PUT", "/api/basic/rooms/123", json_body='{"name": "102室"}')

# DELETE 请求
api_call("DELETE", "/api/basic/rooms/123")
```

**注意：**
- 所有 CRUD 工具内部都调用此方法
- 可直接使用此工具调用未封装的 API

---

### 房间管理

---

#### `basic_rooms_query()`

**查询房间列表。**

**参数：**

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
|--------|------|------|------|--------|
| `filters` | string | 否 | 查询条件，JSON 格式 | `"{}"` |

**返回值：** `str` - 房间列表

**使用示例：**

```python
# 查询全部房间
basic_rooms_query()

# 按名称查询
basic_rooms_query('{"name": "101"}')

# 按建筑 ID 查询
basic_rooms_query('{"buildingid": 2356}')

# 分页查询
basic_rooms_query('{"page": 1, "size": 20}')
```

**注意：**
- 默认返回全部房间（不分页）
- 支持模糊查询：`{"name": "101"}` 会匹配 "101室"、"A101" 等

---

#### `crud_rooms_create()`

**创建新房间（7 个必填字段 + 13 个可选字段）。**

**参数：**

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| `data_json` | string | 是 | 房间数据，JSON 格式 |

**必填字段（7 个）：**

| 字段名 | 类型 | 说明 |
|--------|------|------|
| `name` | string | 房间名称，如 "101室" |
| `num` | string | 房间编号，唯一 |
| `buildingid` | int | 所属建筑 ID |
| `identityid` | int | 身份策略 ID（68 个选项） |
| `priceschemeid` | int | 定价方案 ID（97 个选项） |
| `ownername` | string | 业主姓名 |
| `peoplenumber` | int | 房间人数 |

**可选字段（13 个）：**

| 字段名 | 类型 | 说明 |
|--------|------|------|
| `area` | float | 房间面积（㎡） |
| `sortnum` | int | 排序序号 |
| `phonenum` | string | 联系电话（11 位） |
| `payenable` | int | 移动充值开关（1=允许, 0=禁止） |
| `meterids` | list | 关联仪表 ID 数组 |
| `warningenable` | int | 启用告警（1=启用, 0=禁用） |
| `warningthreshold` | float | 告警阈值 |
| `blackoutamount` | float | 断电金额 |
| `propertywalletexpiretime` | string | 物业费到期时间 |
| `propertywalletexpireaction` | string | 到期动作 |
| `isseparatecashwallet` | int | 账户分开 |
| `capacityprice` | float | 容量费 |
| `contractnum` | string | 合同号 |

**返回值：** `str` - 创建结果

**使用示例：**

```python
# 最小必填
crud_rooms_create('{
  "name": "101室",
  "num": "R101",
  "buildingid": 2356,
  "identityid": 1,
  "priceschemeid": 1,
  "ownername": "张三",
  "peoplenumber": 2
}')

# 完整字段
crud_rooms_create('{
  "name": "101室",
  "num": "R101",
  "buildingid": 2356,
  "identityid": 1,
  "priceschemeid": 1,
  "ownername": "张三",
  "peoplenumber": 2,
  "area": 85.5,
  "sortnum": 101,
  "phonenum": "13800138000",
  "payenable": 1,
  "meterids": [],
  "warningenable": 1,
  "warningthreshold": 100.0
}')
```

**CRUD 铁律：**
1. 先调用 `basic_buildings_query` 查询建筑列表
2. 先调用 `basic_identities_query` 查询身份标签列表
3. 先调用 `basic_prices_query` 查询电价方案列表
4. 将选项列给用户确认
5. 用户确认后执行创建

---

#### `crud_rooms_update()`

**更新房间信息。**

**参数：**

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| `id` | string | 是 | 房间 ID |
| `data_json` | string | 是 | 要更新的字段，JSON 格式 |

**返回值：** `str` - 更新结果

**使用示例：**

```python
# 修改房间名称
crud_rooms_update("10726", '{"name": "102室"}')

# 修改业主信息
crud_rooms_update("10726", '{
  "ownername": "李四",
  "phonenum": "13900139000",
  "peoplenumber": 3
}')

# 修改电价方案
crud_rooms_update("10726", '{"priceschemeid": 13})
```

---

#### `crud_rooms_delete()`

**删除房间。**

**参数：**

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| `id` | string | 是 | 房间 ID |

**返回值：** `str` - 删除结果

**使用示例：**

```python
crud_rooms_delete("10726")
```

**注意：**
- 删除前必须先调用 `basic_rooms_query` 查询房间信息
- 删除操作不可逆，需用户确认

---

#### `crud_rooms_batch_update()`

**批量更新房间。**

**参数：**

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| `ids_json` | string | 是 | 房间 ID 数组，JSON 格式 |
| `data_json` | string | 是 | 要更新的字段，JSON 格式 |

**返回值：** `str` - 批量更新结果

**使用示例：**

```python
# 批量修改电价方案
crud_rooms_batch_update(
  '["10726", "10727", "10728"]',
  '{"priceschemeid": 13}'
)

# 批量禁用移动充值
crud_rooms_batch_update(
  '["10726", "10727"]',
  '{"payenable": 0}'
)
```

---

#### `crud_rooms_process_abnormal()`

**处理房间异常（如欠费断电）。**

**参数：**

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| `roomid` | string | 是 | 房间 ID |
| `action` | string | 是 | 处理动作：`clear_balance`（清零）/ `reset_meter`（重置仪表） |

**返回值：** `str` - 处理结果

**使用示例：**

```python
# 清零余额
crud_rooms_process_abnormal("10726", "clear_balance")

# 重置仪表
crud_rooms_process_abnormal("10726", "reset_meter")
```

---

### 建筑管理

---

#### `basic_buildings_query()`

**查询建筑树（树形结构）。**

**参数：**

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
|--------|------|------|------|--------|
| `filters` | string | 否 | 查询条件，JSON 格式 | `"{}"` |

**返回值：** `str` - 建筑树（嵌套结构）

**使用示例：**

```python
# 查询完整建筑树
basic_buildings_query()

# 按 ID 查询子树
basic_buildings_query('{"id": 2356}')

# 按名称查询
basic_buildings_query('{"name": "水表测试"}')
```

**注意：**
- 建筑是树形结构，返回嵌套的 `children` 数组
- 使用 `?id=0` 获取完整树
- 根节点：金鹰集团(id=1)、水表测试(id=2356)

---

#### `crud_buildings_create()`

**创建新建筑（3 个必填字段 + 4 个可选字段）。**

**参数：**

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| `data_json` | string | 是 | 建筑数据，JSON 格式 |

**必填字段（3 个）：**

| 字段名 | 类型 | 说明 |
|--------|------|------|
| `name` | string | 建筑名称 |
| `num` | string | 建筑编号，唯一 |
| `parentid` | int | 上级建筑 ID（0=顶层） |

**可选字段（4 个）：**

| 字段名 | 类型 | 说明 |
|--------|------|------|
| `area` | float | 建筑面积（㎡） |
| `sortnum` | int | 排序序号 |
| `description` | string | 描述 |
| `status` | int | 状态（1=启用, 0=禁用） |

**返回值：** `str` - 创建结果

**使用示例：**

```python
# 创建顶层建筑
crud_buildings_create('{
  "name": "新建筑",
  "num": "B001",
  "parentid": 0
}')

# 创建子建筑
crud_buildings_create('{
  "name": "1号楼",
  "num": "B001-1",
  "parentid": 2356,
  "area": 5000.0,
  "sortnum": 1,
  "description": "办公楼"
}')
```

**CRUD 铁律：**
1. 先调用 `basic_buildings_query` 查询建筑树
2. 列出可选的上级建筑给用户
3. 用户确认后执行创建

---

#### `crud_buildings_update()`

**更新建筑信息。**

**参数：**

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| `id` | string | 是 | 建筑 ID |
| `data_json` | string | 是 | 要更新的字段，JSON 格式 |

**返回值：** `str` - 更新结果

**使用示例：**

```python
# 修改建筑名称
crud_buildings_update("2356", '{"name": "水表测试（新）"}')

# 修改面积
crud_buildings_update("2356", '{"area": 6000.0}')
```

---

#### `crud_buildings_delete()`

**删除建筑。**

**参数：**

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| `id` | string | 是 | 建筑 ID |

**返回值：** `str` - 删除结果

**使用示例：**

```python
crud_buildings_delete("2356")
```

**注意：**
- 删除前必须确认该建筑下没有房间
- 删除操作不可逆

---

### 用户管理

---

#### `basic_users_query()`

**查询用户列表。**

**参数：**

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
|--------|------|------|------|--------|
| `filters` | string | 否 | 查询条件，JSON 格式 | `"{}"` |

**返回值：** `str` - 用户列表

**使用示例：**

```python
# 查询全部用户
basic_users_query()

# 按名称查询
basic_users_query('{"name": "张"}')

# 按角色查询
basic_users_query('{"roleid": 2}')
```

---

#### `crud_users_create()`

**创建新用户（2 个必填字段 + 11 个可选字段）。**

**参数：**

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| `data_json` | string | 是 | 用户数据，JSON 格式 |

**必填字段（2 个）：**

| 字段名 | 类型 | 说明 |
|--------|------|------|
| `name` | string | 用户名（登录账号） |
| `roleid` | int | 角色 ID（88 个可选角色） |

**可选字段（11 个）：**

| 字段名 | 类型 | 说明 |
|--------|------|------|
| `nickname` | string | 昵称 |
| `phonenum` | string | 手机号（11 位） |
| `email` | string | 邮箱 |
| `sex` | int | 性别（0=男, 1=女） |
| `avataricon` | string | 头像图标 |
| `status` | int | 状态（1=启用, 0=禁用） |
| `modules` | string | 模块权限 |
| `aduitlevel` | int | 审核级别 |
| `chargeauth` | int | 充值权限 |
| `mailtypes` | string | 邮件类型 |
| `password` | string | 初始密码 |

**返回值：** `str` - 创建结果

**使用示例：**

```python
# 最小必填
crud_users_create('{
  "name": "zhangsan",
  "roleid": 2
}')

# 完整字段
crud_users_create('{
  "name": "zhangsan",
  "roleid": 2,
  "nickname": "张三",
  "phonenum": "13800138000",
  "email": "zhangsan@example.com",
  "sex": 0,
  "status": 1,
  "password": "123456"
}')
```

**CRUD 铁律：**
1. 先调用 `basic_roles_query` 查询角色列表
2. 列出可选角色给用户
3. 用户确认后执行创建

---

#### `crud_users_update()`

**更新用户信息。**

**参数：**

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| `id` | string | 是 | 用户 ID |
| `data_json` | string | 是 | 要更新的字段，JSON 格式 |

**返回值：** `str` - 更新结果

**使用示例：**

```python
# 修改昵称
crud_users_update("184", '{"nickname": "张宸熙（新）"}')

# 修改角色
crud_users_update("184", '{"roleid": 3}')

# 禁用用户
crud_users_update("184", '{"status": 0}')
```

---

#### `crud_users_delete()`

**删除用户。**

**参数：**

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| `id` | string | 是 | 用户 ID |

**返回值：** `str` - 删除结果

**使用示例：**

```python
crud_users_delete("184")
```

---

### 电价方案管理

---

#### `basic_prices_query()`

**查询电价/定价方案列表。**

**参数：**

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
|--------|------|------|------|--------|
| `filters` | string | 否 | 查询条件，JSON 格式 | `"{}"` |

**返回值：** `str` - 电价方案列表

**使用示例：**

```python
# 查询全部方案（必须加 NeedPaging=0）
basic_prices_query('{"NeedPaging": 0}')

# 按名称查询
basic_prices_query('{"name": "南京", "NeedPaging": 0}')
```

**注意：**
- 默认分页 15 条，查全量必须传 `{"NeedPaging": 0}`
- 系统共有 97 个定价方案
- `electricprice` 字段格式为 `[{"price": 数值}]` 数组

---

#### `price_scheme_analyze()`

**分析电价方案详情（人类可读格式）。**

**参数：**

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
|--------|------|------|------|--------|
| `scheme_name` | string | 否 | 方案名称（模糊匹配） | 空（列出全部） |

**返回值：** `str` - 方案详情（格式化文本）

**使用示例：**

```python
# 列出全部方案
price_scheme_analyze()

# 按名称查询
price_scheme_analyze("南京")
price_scheme_analyze("昆山")
```

**支持的计费模式：**

| electricmode | 模式 | 价格字段 |
|-------------|------|----------|
| 1 | 普通单价计费 | `electricprice: {price: N}` |
| 3 | 分回路计费 | `channelPrice: {channelCount, detail: [{name, price}]}` |
| 4 | 复费率计费 | `multiRatePrice: [{name:"尖/峰/平/谷", price}]` |
| 5 | 计划生效计费 | `timePrice: {timeCount, detail: [{name, startDate, endDate, price}]}` |

---

#### `crud_prices_create()`

**创建新电价方案。**

**参数：**

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| `data_json` | string | 是 | 方案数据，JSON 格式 |

**必填字段：**

| 字段名 | 类型 | 说明 |
|--------|------|------|
| `name` | string | 方案名称 |
| `electricmode` | int | 用电计费模式（1/3/4/5） |

**按模式额外字段：**

**模式 1（普通单价）：**
```json
{
  "name": "测试方案",
  "electricmode": 1,
  "electricprice": {"price": 0.6582}
}
```

**模式 3（分回路）：**
```json
{
  "name": "分回路方案",
  "electricmode": 3,
  "channelPrice": {
    "channelCount": 2,
    "detail": [
      {"name": "第1路", "price": 0.6},
      {"name": "第2路", "price": 0.7}
    ]
  }
}
```

**模式 4（复费率）：**
```json
{
  "name": "复费率方案",
  "electricmode": 4,
  "multiRatePrice": [
    {"name": "尖", "price": 1.2},
    {"name": "峰", "price": 0.9},
    {"name": "平", "price": 0.6},
    {"name": "谷", "price": 0.3}
  ]
}
```

**模式 5（计划生效）：**
```json
{
  "name": "计划方案",
  "electricmode": 5,
  "timePrice": {
    "timeCount": 1,
    "detail": [
      {
        "name": "时段1",
        "startDate": "2026-01-01",
        "endDate": "2026-12-31",
        "price": 0.7
      }
    ]
  }
}
```

**可选字段（所有模式通用）：**

| 字段名 | 类型 | 说明 |
|--------|------|------|
| `coldwatermode` | int | 冷水计费模式 |
| `coldwaterprice` | object | 冷水价 `{"price": N}` |
| `hotwatermode` | int | 热水计费模式 |
| `hotwaterprice` | object | 热水价 `{"price": N}` |
| `heatingmode` | int | 热量计费模式 |
| `heatingprice` | object | 热量价 `{"price": N}` |
| `gasmode` | int | 燃气计费模式 |
| `gasprice` | object | 燃气价 `{"price": N}` |
| `subsidyprice` | float | 补助金额 |
| `propertyprice` | float | 物业费 |
| `serviceprice` | float | 服务费 |

**返回值：** `str` - 创建结果

**使用示例：**

```python
# 创建普通单价方案
crud_prices_create('{
  "name": "测试方案",
  "electricmode": 1,
  "electricprice": {"price": 0.72},
  "coldwaterprice": {"price": 3.5},
  "hotwaterprice": {"price": 25.0}
}')

# 创建复费率方案
crud_prices_create('{
  "name": "峰谷电价",
  "electricmode": 4,
  "multiRatePrice": [
    {"name": "尖", "price": 1.5},
    {"name": "峰", "price": 1.2},
    {"name": "平", "price": 0.8},
    {"name": "谷", "price": 0.4}
  ]
}')
```

**注意：**
- 所有价格字段必须用 `{"price": 数值}` 对象格式
- 水/热/气目前只有 mode=1（普通单价）

---

#### `crud_prices_update()`

**更新电价方案。**

**参数：**

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| `id` | string | 是 | 方案 ID |
| `data_json` | string | 是 | 要更新的字段，JSON 格式 |

**返回值：** `str` - 更新结果

**使用示例：**

```python
# 只改电价
crud_prices_update("1", '{"electricprice": {"price": 0.72}}')

# 切换计费模式
crud_prices_update("1", '{
  "electricmode": 4,
  "multiRatePrice": [
    {"name": "尖", "price": 1.2},
    {"name": "峰", "price": 0.9},
    {"name": "平", "price": 0.6},
    {"name": "谷", "price": 0.3}
  ]
}')
```

**CRUD 铁律：**
1. 先调用 `price_scheme_analyze` 查看方案现有结构
2. 确认要修改的字段
3. 用户确认后执行更新

---

#### `crud_prices_delete()`

**删除电价方案。**

**参数：**

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| `id` | string | 是 | 方案 ID |

**返回值：** `str` - 删除结果

**使用示例：**

```python
crud_prices_delete("1")
```

**注意：**
- 删除前必须确认方案名下没有房间引用
- 删除操作不可逆

---

### 身份标签管理

---

#### `basic_identities_query()`

**查询身份标签列表。**

**参数：**

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
|--------|------|------|------|--------|
| `filters` | string | 否 | 查询条件，JSON 格式 | `"{}"` |

**返回值：** `str` - 身份标签列表

**使用示例：**

```python
# 查询全部（必须加 NeedPaging=0）
basic_identities_query('{"NeedPaging": 0}')

# 按名称查询
basic_identities_query('{"name": "不断电", "NeedPaging": 0}')
```

**注意：**
- 系统共有 68 个身份标签
- 查全量必须传 `{"NeedPaging": 0}`

---

#### `crud_identities_create()`

**创建新身份标签。**

**参数：**

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| `data_json` | string | 是 | 身份标签数据，JSON 格式 |

**必填字段：**

| 字段名 | 类型 | 说明 |
|--------|------|------|
| `name` | string | 身份名称 |

**可选字段：**

| 字段名 | 类型 | 说明 |
|--------|------|------|
| `remark` | string | 备注 |
| `module` | string | 模块 |

**返回值：** `str` - 创建结果

**使用示例：**

```python
crud_identities_create('{
  "name": "【测试】水表",
  "remark": "测试用身份标签"
}')
```

---

#### `crud_identities_update()`

**更新身份标签。**

**参数：**

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| `id` | string | 是 | 身份标签 ID |
| `data_json` | string | 是 | 要更新的字段，JSON 格式 |

**返回值：** `str` - 更新结果

**使用示例：**

```python
crud_identities_update("137", '{"name": "【测试】水表（新）"}')
```

---

#### `crud_identities_delete()`

**删除身份标签。**

**参数：**

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| `id` | string | 是 | 身份标签 ID |

**返回值：** `str` - 删除结果

**使用示例：**

```python
crud_identities_delete("137")
```

---

### 设备管理

---

#### `basic_devices_query()`

**查询设备列表。**

**参数：**

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
|--------|------|------|------|--------|
| `filters` | string | 否 | 查询条件，JSON 格式 | `"{}"` |

**返回值：** `str` - 设备列表

**使用示例：**

```python
# 查询全部
basic_devices_query()

# 按房间查询
basic_devices_query('{"roomid": "10726"}')

# 按网关查询
basic_devices_query('{"gatewaynum": 254}')
```

**注意：**
- 系统共有 13103 条设备记录
- 设备有 47 个字段

---

#### `crud_devices_create()`

**创建设备。**

**参数：**

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| `data_json` | string | 是 | 设备数据，JSON 格式 |

**常用字段：**

| 字段名 | 类型 | 说明 |
|--------|------|------|
| `name` | string | 设备名称 |
| `gatewaynum` | int | 网关号（246 个可选） |
| `channelnum` | int | 通道号 |
| `productid` | int | 产品 ID |
| `address` | string | 通信地址 |
| `meterid` | string | 仪表编号 |
| `code` | string | 设备编码 |
| `location` | string | 安装位置 |

**返回值：** `str` - 创建结果

**使用示例：**

```python
crud_devices_create('{
  "name": "电表01",
  "gatewaynum": 254,
  "channelnum": 1,
  "productid": 1,
  "address": "001",
  "meterid": "M001",
  "code": "D001",
  "location": "1号楼101室"
}')
```

**CRUD 铁律：**
1. 先调用 `signal_gateway_list` 查询网关列表
2. 列出可选网关给用户
3. 用户确认后执行创建

---

#### `crud_devices_update()`

**更新设备信息。**

**参数：**

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| `id` | string | 是 | 设备 ID |
| `data_json` | string | 是 | 要更新的字段，JSON 格式 |

**返回值：** `str` - 更新结果

**使用示例：**

```python
crud_devices_update("12345", '{"name": "电表01（新）"}')
```

---

#### `crud_devices_delete()`

**删除设备。**

**参数：**

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| `id` | string | 是 | 设备 ID |

**返回值：** `str` - 删除结果

**使用示例：**

```python
crud_devices_delete("12345")
```

---

### 预付费管理

---

#### `prepay_workbench()`

**预付费工作台（7896 条电表数据）。**

**参数：**

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
|--------|------|------|------|--------|
| `nopaging` | bool | 否 | 是否不分页（返回全部） | `false` |
| `page` | int | 否 | 页码 | `1` |
| `size` | int | 否 | 每页条数 | `20` |

**返回值：** `str` - 电表列表（含余额、状态等）

**使用示例：**

```python
# 查询全部电表
prepay_workbench(nopaging=true)

# 分页查询
prepay_workbench(page=1, size=50)
```

**注意：**
- 系统共有 7896 条电表记录
- 包含字段：房间名、仪表名、余额、开关状态、在线状态等

---

#### `prepay_charge_query()`

**查询充值记录。**

**参数：**

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
|--------|------|------|------|--------|
| `filters` | string | 否 | 查询条件，JSON 格式 | `"{}"` |

**返回值：** `str` - 充值记录列表

**使用示例：**

```python
# 查询全部
prepay_charge_query()

# 按房间查询
prepay_charge_query('{"roomid": "10726"}')

# 按时间范围查询
prepay_charge_query('{
  "begin": "2026-06-01",
  "end": "2026-06-09"
}')
```

---

#### `prepay_charge_add()`

**手动充值购电。**

**参数：**

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| `roomid` | string | 是 | 房间 ID |
| `amount` | float | 是 | 充值金额（元） |
| `remark` | string | 否 | 备注 |

**返回值：** `str` - 充值结果

**使用示例：**

```python
prepay_charge_add("10726", 100.0, "测试充值")
```

**注意：**
- 充值前必须先调用 `prepay_workbench` 查询房间信息
- 充值操作不可逆，需用户确认

---

#### `prepay_used_query()`

**查询用能明细。**

**参数：**

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
|--------|------|------|------|--------|
| `filters` | string | 否 | 查询条件，JSON 格式 | `"{}"` |

**返回值：** `str` - 用能明细列表

**使用示例：**

```python
# 按房间查询
prepay_used_query('{"room": "10726"}')

# 按时间范围查询
prepay_used_query('{
  "room": "10726",
  "begin": "2026-06-01",
  "end": "2026-06-09"
}')
```

---

#### `prepay_clear_query()`

**查询清零记录。**

**参数：**

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
|--------|------|------|------|--------|
| `filters` | string | 否 | 查询条件，JSON 格式 | `"{}"` |

**返回值：** `str` - 清零记录列表

**使用示例：**

```python
prepay_clear_query('{"roomid": "10726"}')
```

---

#### `prepay_blackout_query()`

**查询断电记录。**

**参数：**

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
|--------|------|------|------|--------|
| `filters` | string | 否 | 查询条件，JSON 格式 | `"{}"` |

**返回值：** `str` - 断电记录列表

**使用示例：**

```python
prepay_blackout_query('{"roomid": "10726"}')
```

---

#### `prepay_warning_query()`

**查询预警记录。**

**参数：**

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
|--------|------|------|------|--------|
| `filters` | string | 否 | 查询条件，JSON 格式 | `"{}"` |

**返回值：** `str` - 预警记录列表

**使用示例：**

```python
prepay_warning_query()
```

---

#### `prepay_log_query()`

**查询操作日志。**

**参数：**

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
|--------|------|------|------|--------|
| `filters` | string | 否 | 查询条件，JSON 格式 | `"{}"` |

**返回值：** `str` - 操作日志列表

**使用示例：**

```python
prepay_log_query()
```

---

#### `prepay_resettle_query()`

**查询结算记录。**

**参数：**

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
|--------|------|------|------|--------|
| `filters` | string | 否 | 查询条件，JSON 格式 | `"{}"` |

**返回值：** `str` - 结算记录列表

**使用示例：**

```python
prepay_resettle_query()
```

---

#### `prepay_subsidy_query()`

**查询补助记录。**

**参数：**

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
|--------|------|------|------|--------|
| `filters` | string | 否 | 查询条件，JSON 格式 | `"{}"` |

**返回值：** `str` - 补助记录列表

**使用示例：**

```python
prepay_subsidy_query()
```

---

#### `prepay_apportion_query()`

**查询分摊记录。**

**参数：**

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
|--------|------|------|------|--------|
| `filters` | string | 否 | 查询条件，JSON 格式 | `"{}"` |

**返回值：** `str` - 分摊记录列表

**使用示例：**

```python
prepay_apportion_query()
```

---

### 设备信号

---

#### `signal_device_list()`

**查询设备列表（信号模块）。**

**参数：**

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
|--------|------|------|------|--------|
| `filters` | string | 否 | 查询条件，JSON 格式 | `"{}"` |

**返回值：** `str` - 设备列表

**使用示例：**

```python
signal_device_list()
```

---

#### `signal_gateway_list()`

**查询网关列表。**

**参数：**

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
|--------|------|------|------|--------|
| `filters` | string | 否 | 查询条件，JSON 格式 | `"{}"` |

**返回值：** `str` - 网关列表

**使用示例：**

```python
# 查询全部（必须加 NeedPaging=0）
signal_gateway_list('{"NeedPaging": 0}')
```

**注意：**
- 系统共有 246 个网关
- 查全量必须传 `{"NeedPaging": 0}`

---

#### `signal_gateway_ping()`

**网关 Ping 测试。**

**参数：**

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| `gatewayid` | string | 是 | 网关 ID |

**返回值：** `str` - Ping 结果

**使用示例：**

```python
signal_gateway_ping("254")
```

---

#### `signal_policy_list()`

**查询策略列表。**

**参数：**

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
|--------|------|------|------|--------|
| `filters` | string | 否 | 查询条件，JSON 格式 | `"{}"` |

**返回值：** `str` - 策略列表

**使用示例：**

```python
signal_policy_list()
```

---

#### `signal_temperature_query()`

**查询温度信号。**

**参数：**

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
|--------|------|------|------|--------|
| `filters` | string | 否 | 查询条件，JSON 格式 | `"{}"` |

**返回值：** `str` - 温度数据

**使用示例：**

```python
signal_temperature_query()
```

---

### 电表控制

---

#### `meter_control_list_commands()`

**列出所有可用的电表控制命令。**

**参数：** 无

**返回值：** `str` - 命令列表

**使用示例：**

```python
meter_control_list_commands()
```

**支持的命令：**

| 命令 | cmdNo | tunnel | control | action | 说明 |
|------|-------|--------|---------|--------|------|
| 通电 | C21 | 1 | 1 | 0 | 手动开电 |
| 断电 | C21 | 1 | 0 | 0 | 手动关电 |
| 解除手动 | C22 | 0 | 0 | 0 | 恢复自动 |
| 欠费告警投入 | C23 | 0 | 0 | 1 | 投入告警 |
| 欠费告警解除 | C23 | 0 | 0 | 0 | 解除告警 |
| 取消红外保电 | C24 | 0 | 0 | 0 | - |
| 取消应急送电 | C25 | 0 | 0 | 0 | - |
| 人工干预 | C26 | 1 | 0 | 0 | - |

**注意：**
- 多回路仪表传 `tunnel=2/3/4` 分别控制第 2/3/4 路
- 控制操作不可逆，需用户确认

---

#### `meter_control_execute()`

**执行电表控制命令（⚠️ 高风险操作）。**

**参数：**

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| `device_ids_json` | string | 是 | 设备 ID 数组，JSON 格式 |
| `command` | string | 是 | 命令名称 |
| `tunnel` | string | 否 | 回路号（1-4，默认 1） |

**返回值：** `str` - 执行结果

**使用示例：**

```python
# 单个设备通电
meter_control_execute(
  '["deviceid1"]',
  "通电",
  "1"
)

# 多个设备断电
meter_control_execute(
  '["deviceid1", "deviceid2", "deviceid3"]',
  "断电",
  "1"
)

# 控制第 2 路
meter_control_execute(
  '["deviceid1"]',
  "通电",
  "2"
)
```

**CRUD 铁律：**
1. 先调用 `prepay_workbench` 获取电表列表和 deviceid
2. 列出目标电表给用户确认
3. 用户确认后调用 `meter_control_execute`

**注意：**
- 控制操作不可逆，执行前必须用户确认
- 支持批量控制多个设备

---

#### `meter_control_task_status()`

**查询控制任务执行状态。**

**参数：**

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| `task_ids_json` | string | 是 | 任务 ID 数组，JSON 格式 |

**返回值：** `str` - 任务状态

**使用示例：**

```python
meter_control_task_status('["taskid1", "taskid2"]')
```

---

### 能源分析

---

#### `energy_analog_info()`

**查询模拟量信息。**

**参数：**

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
|--------|------|------|------|--------|
| `filters` | string | 否 | 查询条件，JSON 格式 | `"{}"` |

**返回值：** `str` - 模拟量信息

**使用示例：**

```python
energy_analog_info()
```

---

#### `energy_analog_history()`

**查询模拟量历史数据。**

**参数：**

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
|--------|------|------|------|--------|
| `filters` | string | 否 | 查询条件，JSON 格式 | `"{}"` |

**返回值：** `str` - 历史数据

**使用示例：**

```python
energy_analog_history('{
  "deviceid": "12345",
  "begin": "2026-06-01",
  "end": "2026-06-09"
}')
```

---

#### `energy_atom_tree()`

**查询能源原子树。**

**参数：** 无

**返回值：** `str` - 能源树结构

**使用示例：**

```python
energy_atom_tree()
```

---

### 大屏展示

---

#### `bigscreen_hardware()`

**大屏硬件状态。**

**参数：** 无

**返回值：** `str` - 硬件状态

**使用示例：**

```python
bigscreen_hardware()
```

---

#### `bigscreen_day_used()`

**大屏日用能统计。**

**参数：** 无

**返回值：** `str` - 日用能数据

**使用示例：**

```python
bigscreen_day_used()
```

---

#### `bigscreen_hour_used()`

**大屏小时用能统计。**

**参数：** 无

**返回值：** `str` - 小时用能数据

**使用示例：**

```python
bigscreen_hour_used()
```

---

#### `bigscreen_top_used()`

**大屏用能 Top 排名。**

**参数：** 无

**返回值：** `str` - Top 排名数据

**使用示例：**

```python
bigscreen_top_used()
```

---

#### `bigscreen_warning()`

**大屏告警统计。**

**参数：** 无

**返回值：** `str` - 告警数据

**使用示例：**

```python
bigscreen_warning()
```

---

#### `bigscreen_forewarning()`

**大屏预警统计。**

**参数：** 无

**返回值：** `str` - 预警数据

**使用示例：**

```python
bigscreen_forewarning()
```

---

#### `bigscreen_chain_used()`

**大屏用能趋势图。**

**参数：** 无

**返回值：** `str` - 趋势数据

**使用示例：**

```python
bigscreen_chain_used()
```

---

#### `bigscreen_energy_item_used()`

**大屏能源分项统计。**

**参数：** 无

**返回值：** `str` - 分项数据

**使用示例：**

```python
bigscreen_energy_item_used()
```

---

#### `license_info()`

**查询系统授权信息。**

**参数：** 无

**返回值：** `str` - 授权信息

**使用示例：**

```python
license_info()
```

---

## ⚠️ CRUD 铁律

所有写操作（创建/更新/删除）必须遵循三步法：

```
Step 1: 拉取全量数据 → 列出所有选项
Step 2: 把选项交给用户 → 等待明确选择
Step 3: 用户确认后 → 执行写入
```

### 各实体前置查询

| 操作 | 必须先查 | 为什么 |
|------|---------|--------|
| 新建/移动房间 | `basic_buildings_query` | 需要 buildingid（整数） |
| 新建/移动房间 | `basic_identities_query` | 需要 identityid（整数，如 137） |
| 新建/移动房间 | `basic_prices_query` | 需要 priceschemeid（整数，如 13） |
| 新建用户 | `basic_roles_query` | 需要 roleid |
| 新建设备 | `signal_gateway_list` | 需要 gatewaynum |
| 修改电价方案 | `price_scheme_analyze` | 了解现有结构 |
| 删除任何东西 | 对应的 query 先查 | 删除不可逆 |

### 绝对禁止

- ❌ 跳过查询直接写
- ❌ 猜测 ID、名称、编码
- ❌ 不列出完整选项
- ❌ 用字符串替代整数 ID（`identityid="137"` → 必须 `identityid=137`）

---

## 🔧 常见问题

### Q: Token 过期怎么办？

A: Token 自动刷新，无需手动操作。如果失败，调用 `configure(username, password)` 重新登录。

### Q: 为什么查不到数据？

A: 检查是否需要传 `{"NeedPaging": 0}` 参数，某些接口默认分页只返回 15 条。

### Q: 电价方案的 electricprice 字段格式是什么？

A: 必须是数组格式 `[{"price": 数值}]`，不能直接写数字。

### Q: 如何批量操作？

A: 使用对应的 batch 工具，如 `crud_rooms_batch_update`、`meter_control_execute`（支持多个设备 ID）。

### Q: 电表控制失败怎么办？

A: 检查：
1. 设备是否在线
2. 网关是否连通（用 `signal_gateway_ping` 测试）
3. 命令是否正确（用 `meter_control_list_commands` 查看）

---

## 📊 系统统计

| 模块 | 数量 | 说明 |
|------|------|------|
| 房间 | 7508 | - |
| 建筑 | 树形结构 | 根节点 2 个 |
| 用户 | 105 | - |
| 电价方案 | 97 | 4 种计费模式 |
| 身份标签 | 68 | - |
| 设备 | 13103 | 47 个字段 |
| 网关 | 246 | - |
| 电表 | 7896 | 预付费工作台 |

---

## 📄 许可证

本项目仅供学习和内部使用。
