# 瑞信电表系统 - 前端表单完整逆向

> 本文档记录所有表单的完整字段定义、校验规则、下拉选项来源、联动逻辑和操作约束。
> 数据来源：浏览器UI探索 + API返回值分析

---

## 目录

1. [房间管理](#1-房间管理)
2. [建筑管理](#2-建筑管理)
3. [用户管理](#3-用户管理)
4. [角色管理](#4-角色管理)
5. [电价方案管理](#5-电价方案管理)
6. [身份标签管理](#6-身份标签管理)
7. [网关管理](#7-网关管理)
8. [设备管理](#8-设备管理)
9. [缴费柜台](#9-缴费柜台)
10. [补助发放](#10-补助发放)

---

## 1. 房间管理

### 1.1 新增房间表单

**路径**: `/system/addr` → 选择建筑 → 点击右侧"新增"按钮

#### 完整字段清单（31字段，API验证）

| 序号 | 字段名(中文) | 字段名(英文) | 类型 | 必填 | 默认值 | 校验规则 | 说明 |
|------|-------------|-------------|------|------|--------|----------|------|
| 1 | 所属建筑 | buildingid | 树形选择 | ✅ | - | - | 父级建筑 |
| 2 | 房间名称 | name | 文本 | ✅ | - | 最大长度40 | 房间名称 |
| 3 | 房间人数 | peoplenumber | 数字 | ❌ | "1" | 整数,≥0 | 房间人数 |
| 4 | 房间面积 | area | 数字 | ❌ | "1" | 数字,≥0 | 房间面积(㎡) |
| 5 | 房间编号 | num | 文本 | ✅ | - | 最大长度20,唯一 | 一卡通对接编号 |
| 6 | 排序序号 | sortnum | 数字 | ❌ | "999" | 整数,≥0 | 排序用 |
| 7 | 业主姓名 | ownername | 文本 | ❌ | - | 最大长度40 | 业主姓名 |
| 8 | 联系电话 | phonenum | 文本 | ❌ | - | 手机号格式 | 联系电话 |
| 9 | 身份策略 | identityid | 下拉选择 | ✅ | - | - | 身份标签 |
| 10 | 定价方案 | priceschemeid | 下拉选择 | ✅ | - | - | 电价方案 |
| 11 | 启用告警 | warningenable | 单选 | ✅ | 1(启用) | - | 0=禁用,1=启用 |
| 12 | 告警阈值 | warningthreshold | 数字 | ✅ | - | 数字,≥0 | 阈值(元) |
| 13 | 移动充值 | payenable | 单选 | ✅ | 1(允许) | - | 0=禁止,1=允许 |
| 14 | 断电金额 | blackoutamount | 数字 | ❌ | "0" | 数字,≥0 | 断电阈值(元) |
| 15 | 物业费到期时间 | propertywalletexpiretime | 日期 | ❌ | "2099-01-01" | 日期格式 | 物业费到期时间 |
| 16 | 物业费到期动作 | propertywalletexpireaction | 下拉选择 | ❌ | "无" | - | 到期后的处理方式 |
| 17 | 各类账户分开 | isseparatecashwallet | 下拉选择 | ❌ | "不分开" | - | 账户分离设置 |
| 18 | 容量费 | capacityprice | 数字 | ❌ | - | 数字,≥0 | 容量费(元) |
| 19 | 公司类型 | groupid | 下拉选择 | ❌ | - | - | 公司分类 |
| 20 | 合同号 | contractnum | 文本 | ❌ | - | 最大长度50 | 合同编号 |

#### API完整字段（31字段）

```json
{
  "id": "int - 房间ID",
  "name": "str - 房间名称",
  "num": "str - 房间编号",
  "peoplenumber": "int - 房间人数",
  "area": "float - 房间面积",
  "sortnum": "int - 排序序号",
  "buildingid": "int - 所属建筑ID",
  "identityid": "int - 身份标签ID",
  "priceschemeid": "int - 定价方案ID",
  "ownername": "str - 业主姓名",
  "phonenum": "str - 联系电话",
  "warningenable": "int - 启用告警(0/1)",
  "warningthreshold": "float - 告警阈值",
  "payenable": "int - 移动充值(0/1)",
  "blackoutamount": "float - 断电金额",
  "propertywalletexpiretime": "str - 物业费到期时间",
  "propertywalletexpireaction": "str - 到期动作",
  "isseparatecashwallet": "int - 各类账户分开(0/1)",
  "capacityprice": "float - 容量费",
  "groupid": "str - 公司类型",
  "contractnum": "str - 合同号",
  "radarenabeled": "int - 雷达使能",
  "radardelay": "int - 雷达延迟",
  "modules": "str - 模块",
  "counterpayenable": "int - 柜台支付(0/1)",
  "code": "str - 房间编码(同num)",
  "status": "int - 状态(1=启用)",
  "parentid": "int - 父级ID",
  "latitude": "float - 纬度",
  "longitude": "float - 经度",
  "remark": "str - 备注",
  "buildingtype": "int - 建筑类型",
  "isbuilding": "int - 是否建筑",
  "isstandardbuilding": "int - 是否标准建筑",
  "isrank": "int - 是否排名",
  "property": "int - 物业",
  "propertyfee": "float - 物业费",
  "businessformat": "str/null - 业态"
}
```

---

## 2. 建筑管理

### 2.1 新增建筑表单

**路径**: `/system/addr` → 点击左侧"新增"按钮

#### 完整字段清单（22字段，API验证）

| 序号 | 字段名(中文) | 字段名(英文) | 类型 | 必填 | 默认值 | 校验规则 | 说明 |
|------|-------------|-------------|------|------|--------|----------|------|
| 1 | 建筑名称 | name | 文本 | ✅ | - | 最大长度40 | 建筑名称 |
| 2 | 建筑编号 | num | 文本 | ✅ | "0" | 最大长度20 | 建筑编号 |
| 3 | 建筑面积 | area | 数字 | ✅ | "0" | 数字,≥0 | 建筑面积(㎡) |
| 4 | 排序序号 | sortnum | 数字 | ❌ | "999" | 整数,≥0 | 排序用 |
| 5 | 描述 | remark | 文本 | ❌ | - | 最大长度200 | 备注描述 |
| 6 | 上级类目 | parentid | 树形选择 | ✅ | 0(顶级建筑) | - | 父级建筑 |
| 7 | 公司类型 | groupid | 下拉选择 | ❌ | "0"(无) | - | 公司分类 |

#### 下拉选项

**上级类目 (parentid)**
- 组件: `vue-treeselect` (树形选择器)
- 数据源: API `/api/basic/buildings/query?id=0` 动态加载
- 默认值: `{id: 0, label: "顶级建筑"}`
- 可选值: 所有已存在的建筑(动态加载)

**公司类型 (groupid)**
- 组件: `el-select` (标准下拉框)
- 选项列表:
  - `{label: "无", value: "0"}`
  - `{label: "物业", value: "1"}`
  - `{label: "商贸", value: "2"}`
  - `{label: "公区", value: "3"}`
  - `{label: "酒店", value: "4"}`

#### API完整字段（22字段）

```json
{
  "id": "int - 建筑ID",
  "name": "str - 建筑名称",
  "num": "str - 建筑编号",
  "area": "float - 建筑面积",
  "sortnum": "int - 排序序号",
  "remark": "str - 描述",
  "parentid": "int - 上级建筑ID",
  "groupid": "str - 公司类型",
  "modules": "str - 模块",
  "code": "str/null - 编码",
  "isrank": "int - 是否排名",
  "wechatvisible": "int - 微信可见(0/1)",
  "peoplenumber": "int - 人数",
  "basewallet": "float - 基本钱包",
  "subsidywallet": "float - 补助钱包",
  "latitude": "float - 纬度",
  "longitude": "float - 经度",
  "plancoordinates": "str - 平面坐标",
  "isleaf": "int - 是否叶子节点",
  "key": "str - 树节点key",
  "type": "int - 类型"
}
```

---

## 3. 用户管理

### 3.1 新增用户表单

**路径**: `/system/user` → 点击"新增"按钮

#### 完整字段清单（13字段，API验证）

| 序号 | 字段名(中文) | 字段名(英文) | 类型 | 必填 | 默认值 | 校验规则 | 说明 |
|------|-------------|-------------|------|------|--------|----------|------|
| 1 | 用户名 | name | 文本 | ✅ | - | 最大长度20,唯一 | 登录用户名 |
| 2 | 昵称 | nickname | 文本 | ✅ | - | 最大长度40 | 显示昵称 |
| 3 | 密码 | password | 密码 | ✅ | - | 6-20位 | 登录密码 |
| 4 | 确认密码 | confirmPassword | 密码 | ✅ | - | 与密码一致 | 确认密码 |
| 5 | 手机号 | phonenum | 文本 | ❌ | - | 手机号格式 | 手机号 |
| 6 | 邮箱 | email | 文本 | ❌ | - | 邮箱格式 | 邮箱 |
| 7 | 角色 | roleid | 下拉选择 | ✅ | - | - | 用户角色 |
| 8 | 性别 | sex | 单选 | ❌ | 1(男) | - | 0=女,1=男 |
| 9 | 状态 | status | 开关 | ❌ | 1(启用) | - | 用户状态 |
| 10 | 模块 | modules | 文本 | ❌ | "01" | - | 模块标识 |
| 11 | 审核级别 | aduitlevel | 数字 | ❌ | "0" | 整数 | 审核级别 |
| 12 | 充值权限 | chargeauth | 文本 | ❌ | "0,1" | - | 充值权限 |

#### API完整字段（13字段）

```json
{
  "id": "int - 用户ID",
  "name": "str - 用户名",
  "roleid": "int - 角色ID",
  "nickname": "str - 昵称",
  "avataricon": "str/null - 头像",
  "phonenum": "str/null - 手机号",
  "status": "int - 状态(1=启用)",
  "sex": "int - 性别(0=女,1=男)",
  "email": "str/null - 邮箱",
  "modules": "str - 模块",
  "aduitlevel": "int - 审核级别",
  "chargeauth": "str - 充值权限",
  "mailtypes": "str - 邮件类型"
}
```

---

## 4. 角色管理

### 4.1 新增角色表单

**路径**: `/system/role` → 点击"新增"按钮

#### 完整字段清单（10字段，API验证）

| 序号 | 字段名(中文) | 字段名(英文) | 类型 | 必填 | 默认值 | 校验规则 | 说明 |
|------|-------------|-------------|------|------|--------|----------|------|
| 1 | 名称 | name | 文本 | ✅ | - | 最大长度40 | 角色名称 |
| 2 | 描述 | remark | 文本 | ❌ | - | 最大长度200 | 角色描述 |
| 3 | 菜单权限 | menuids | 多选 | ❌ | - | - | 菜单ID列表(逗号分隔) |
| 4 | 建筑权限 | buildingids | 多选 | ❌ | - | - | 建筑ID列表(逗号分隔) |
| 5 | 身份权限 | identityids | 多选 | ❌ | - | - | 身份标签ID列表 |
| 6 | 定价方案权限 | priceschemeids | 多选 | ❌ | - | - | 定价方案ID列表 |
| 7 | 电表功能 | meterfunctionids | 多选 | ❌ | - | - | 电表功能ID列表 |
| 8 | 权限标识 | permissions | 文本 | ❌ | - | - | 权限标识 |

#### API完整字段（10字段）

```json
{
  "id": "int - 角色ID",
  "name": "str - 角色名称",
  "remark": "str - 描述",
  "menuids": "str - 菜单权限(ID逗号分隔)",
  "buildingids": "str - 建筑权限(ID逗号分隔)",
  "modules": "str - 模块",
  "permissions": "str - 权限标识",
  "identityids": "str - 身份权限(ID逗号分隔)",
  "priceschemeids": "str - 定价方案权限(ID逗号分隔)",
  "meterfunctionids": "str - 电表功能权限(ID逗号分隔)"
}
```

---

## 5. 电价方案管理

### 5.1 新增/修改电价方案表单

**路径**: `/system/pricescheme` → 点击"新增"或"修改"按钮

#### 完整字段清单（22字段，API验证）

| 序号 | 字段名(中文) | 字段名(英文) | 类型 | 必填 | 默认值 | 校验规则 | 说明 |
|------|-------------|-------------|------|------|--------|----------|------|
| 1 | 方案名称 | name | 文本 | ✅ | - | 最大长度40 | 方案名称 |
| 2 | 用电计费模式 | electricmode | 下拉选择 | ✅ | 1 | - | 1/3/4/5 |
| 3 | 电价 | electricprice | 复杂对象 | ✅ | [{"price":1}] | JSON数组 | 格式依模式不同 |
| 4 | 冷水计费模式 | coldwatermode | 下拉选择 | ❌ | 1 | - | 1=普通单价 |
| 5 | 冷水价 | coldwaterprice | 对象 | ❌ | [{"price":1}] | JSON数组 | {"price":N} |
| 6 | 热水计费模式 | hotwatermode | 下拉选择 | ❌ | 1 | - | 1=普通单价 |
| 7 | 热水价 | hotwaterprice | 对象 | ❌ | [{"price":1}] | JSON数组 | {"price":N} |
| 8 | 直饮水计费模式 | drinkingwatermode | 下拉选择 | ❌ | 1 | - | 1=普通单价 |
| 9 | 直饮水价 | drinkingwaterprice | 对象 | ❌ | [{"price":0}] | JSON数组 | {"price":N} |
| 10 | 热量计费模式 | heatingmode | 下拉选择 | ❌ | 1 | - | 1=普通单价 |
| 11 | 热量价 | heatingprice | 对象 | ❌ | [{"price":1}] | JSON数组 | {"price":N} |
| 12 | 燃气计费模式 | gasmode | 下拉选择 | ❌ | 1 | - | 1=普通单价 |
| 13 | 燃气价 | gasprice | 对象 | ❌ | [{"price":1}] | JSON数组 | {"price":N} |
| 14 | 补助金额 | subsidyprice | 数字 | ❌ | 0 | 数字,≥0 | 元 |
| 15 | 服务费 | serviceprice | 数字 | ❌ | 0 | 数字,≥0 | 元/kWh |
| 16 | 物业费 | propertyprice | 数字 | ❌ | 0 | 数字,≥0 | 元/㎡ |
| 17 | 需量费 | demandprice | 数字 | ❌ | 0 | 数字,≥0 | 元 |
| 18 | 电费加价 | electricincreaseprice | 数字 | ❌ | 0 | 数字,≥0 | 元 |
| 19 | 冷水二次供水 | coldwatersecondsupplyprice | 数字 | ❌ | 0 | 数字,≥0 | 元/t |
| 20 | 空调当量 | acequivalentprice | 数字 | ❌ | 0 | 数字,≥0 | 元 |
| 21 | 蒸汽价 | steamprice | 数字 | ❌ | 0 | 数字,≥0 | 元 |

#### 用电计费模式选项

| electricmode | 模式名称 | electricprice格式 |
|---|---|---|
| 1 | 普通单价计费 | `[{"price": 0.6582}]` |
| 3 | 分回路计费 | `{"channelCount": 2, "detail": [{"name": "第1路", "price": 0.6}, ...]}` |
| 4 | 复费率计费 | `[{"name": "尖", "price": 1.2}, {"name": "峰", "price": 0.9}, ...]` |
| 5 | 计划生效计费 | `{"timeCount": 1, "detail": [{"name": "时段1", "startDate": "2026-01-01", "endDate": "2026-12-31", "price": 0.7}]}` |

---

## 6. 身份标签管理

### 6.1 新增身份标签表单

**路径**: `/system/identity` → 点击"新增"按钮

#### 完整字段清单（4字段，API验证）

| 序号 | 字段名(中文) | 字段名(英文) | 类型 | 必填 | 默认值 | 校验规则 | 说明 |
|------|-------------|-------------|------|------|--------|----------|------|
| 1 | 身份名称 | name | 文本 | ✅ | - | 最大长度40 | 身份标签名称 |
| 2 | 描述 | remark | 文本 | ❌ | - | 最大长度200 | 备注描述 |
| 3 | 模块 | module | 文本 | ❌ | "1" | 最大长度100 | 模块标识 |

---

## 7. 网关管理

### 7.1 新增网关表单

**路径**: `/system/gateway` → 点击"新增"按钮

#### 完整字段清单（13字段，API验证）

| 序号 | 字段名(中文) | 字段名(英文) | 类型 | 必填 | 默认值 | 校验规则 | 说明 |
|------|-------------|-------------|------|------|--------|----------|------|
| 1 | 网关名称 | name | 文本 | ✅ | - | 最大长度40 | 网关名称 |
| 2 | 网关类型 | gatewaytype | 下拉选择 | ✅ | 12 | - | 网关类型 |
| 3 | 网关号 | num | 文本 | ✅ | - | 最大长度20 | 网关编号 |
| 4 | 网关IP | ipaddress | 文本 | ✅ | - | IP格式 | 网关IP地址 |
| 5 | 安装位置 | location | 文本 | ❌ | - | 最大长度100 | 安装位置 |
| 6 | 网关类型名 | type | 文本 | ❌ | "WG315" | - | 类型名称 |

#### API完整字段（13字段）

```json
{
  "id": "int - 网关ID",
  "num": "str - 网关号",
  "name": "str - 网关名称",
  "gatewaytype": "int - 网关类型",
  "type": "str - 类型名称",
  "ipaddress": "str - 网关IP",
  "location": "str - 安装位置",
  "commstatus": "int - 通信状态",
  "status": "str - 状态(在线/离线)",
  "commtime": "int - 通信时间戳",
  "time": "str - 通信时间",
  "modules": "str - 模块",
  "forwardtype": "int - 转发类型"
}
```

---

## 8. 设备管理

### 8.1 完整字段清单（47字段，API验证）

| 序号 | 字段名(英文) | 类型 | 说明 |
|------|-------------|------|------|
| 1 | id | int | 设备ID |
| 2 | address | str | 通信地址 |
| 3 | productid | int | 产品ID |
| 4 | virtualdevice | int | 虚拟设备 |
| 5 | pricecalctype | int | 计价计算类型 |
| 6 | gatewaynum | str | 网关号 |
| 7 | channelnum | int | 通道号 |
| 8 | calcfromzero | int | 从零计算 |
| 9 | location | str | 安装位置 |
| 10 | meterid | int | 仪表ID |
| 11 | commstatus | int | 通信状态 |
| 12 | pt | int | PT变比 |
| 13 | ct | int | CT变比 |
| 14 | commmode | int | 通信模式 |
| 15 | parentid | int | 父级ID |
| 16 | level | int | 级别 |
| 17 | modules | str | 模块 |
| 18 | installtime | int | 安装时间 |
| 19 | branchid | int | 支路ID |
| 20 | deptid | int | 部门ID |
| 21 | lampzoneid | int | 灯区ID |
| 22 | airroomid | int | 空调房ID |
| 23 | boilerroomid | int | 锅炉房ID |
| 24 | lampxy | null | 灯坐标 |
| 25 | code | str | 设备编码 |
| 26 | combinecmdenabled | int | 组合命令使能 |
| 27 | version | str | 版本 |
| 28 | calctotalquantity | int | 计算总量 |
| 29 | devicenum | str | 设备编号 |
| 30 | cabinetnum | str | 柜号 |
| 31 | bldgusedstats | int | 建筑用能统计 |
| 32 | timepriceschemeid | int | 时段价格方案ID |
| 33 | areaname | str | 区域名称 |
| 34 | name | str | 设备名称 |
| 35 | energylocation | str | 能源位置 |
| 36 | switchnum | str | 开关号 |
| 37 | distsubstationid | int | 配电站ID |
| 38 | parentdistsubstationid | int | 父配电站ID |
| 39 | transsubstation | str | 变电站 |
| 40 | manufacture | str | 制造商 |
| 41 | productdate | int | 生产日期 |
| 42 | iotdtupushed | int | IoT DTU推送 |
| 43 | lockstatus | int | 锁定状态 |
| 44 | actionstatus | int | 动作状态 |
| 45 | acmodel | str | 空调型号 |
| 46 | unloadcurrent | float | 卸载电流 |
| 47 | areaid | int | 区域ID |

---

## 9. 缴费柜台

### 9.1 缴费操作

**路径**: `/finan/buy` → 选择房间 → 点击"立即缴费"

#### 字段定义

| 序号 | 字段名(中文) | 字段名(英文) | 类型 | 必填 | 默认值 | 说明 |
|------|-------------|-------------|------|------|--------|------|
| 1 | 缴费房间 | roomid | 选择 | ✅ | - | 选择房间 |
| 2 | 缴费金额 | amount | 数字 | ✅ | "0" | 缴费金额(元) |
| 3 | 缴费方式 | paytype | 下拉选择 | ✅ | "追加" | 追加/反冲 |
| 4 | 联系方式 | phonenum | 文本 | ❌ | - | 联系电话 |
| 5 | 缴费人员 | operator | 文本 | ❌ | - | 操作人员 |
| 6 | 费用类别 | feetype | 下拉选择 | ✅ | "普通电费" | 费用类型 |
| 7 | 是否调整 | adjust | 单选 | ❌ | "否" | 0=否,1=是 |

#### 费用类别选项

- 普通电费
- 冷水费
- 热水费
- 热量费
- 燃气费
- 流量费

---

## 10. 补助发放

### 10.1 补助发放列表

**路径**: `/finan/subsidy`

#### 查询条件

| 字段 | 类型 | 说明 |
|------|------|------|
| 选择房间 | 选择 | 选择房间 |
| 请选择身份 | 下拉 | 身份标签 |
| 账户类型 | 文本 | 账户类型 |
| 时间范围 | 日期范围 | 查询时间段 |

#### 列表字段

| 字段 | 说明 |
|------|------|
| 房间名称 | 房间名称 |
| 身份名称 | 身份标签 |
| 基础账户(元) | 基础账户余额 |
| 补助账户(元) | 补助账户余额 |

---

## 查询条件对照表

每个列表页面的查询条件如下：

| 页面 | 查询条件 | 说明 |
|------|---------|------|
| 房间列表 | 房间名称 | 模糊查询 |
| 建筑列表 | 建筑名称 | 模糊查询 |
| 用户列表 | 用户名 | 模糊查询 |
| 角色列表 | 名称 | 模糊查询 |
| 定价方案 | 方案名称 | 模糊查询 |
| 网关管理 | 网关名称/网关号/网关IP | 多条件 |
| 操作中心 | 所在网关/仪表类型/开关状态/余额状态 | 多条件下拉 |
| 缴费柜台 | 选择房间 | 房间选择 |
| 补助发放 | 选择房间/身份/账户类型/时间范围 | 多条件 |

---

## 通用规则

### 查询交互铁律

1. 所有查询操作必须先询问用户查询条件
2. 不得直接使用默认参数查询
3. 必须列出所有可选的筛选条件供用户选择

### 写操作铁律

1. 所有写操作(新增/修改/删除)必须先查询相关数据
2. 必须列出所有可选值供用户确认
3. 用户确认后才能执行写操作
4. 删除操作必须二次确认

### 数据格式规则

1. 所有ID字段必须是整数,不能是字符串
2. 电价字段格式必须与计费模式匹配
3. 日期字段格式: YYYY-MM-DD
4. 时间字段格式: YYYY-MM-DD HH:mm:ss
5. 价格字段格式: `{"price": 数值}` 或 `[{"price": 数值}]`
