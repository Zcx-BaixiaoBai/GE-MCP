# 123物联网平台 - 前端表单完整逆向

> 本文档记录123物联网云平台(sd123iot)的完整架构和数据结构。
> 该平台是只读监控系统，无写操作。

---

## 平台架构

### HTTP API（仅2个端点）

| 端点 | 方法 | 说明 |
|------|------|------|
| /user/login | POST | 登录，MD5加密密码 |
| /dev/getDevs | POST | 获取设备列表（分页） |

### MQTT 协议

| 参数 | 值 |
|------|-----|
| 服务器 | wss://comm.sd123iot.com:443/mqtt |
| 用户名 | 登录账号名 |
| 密码 | t:{token} |
| 订阅Topic | /app/data/{设备ID}/u |

---

## 设备数据结构

### 设备列表字段（20字段）

| 序号 | 字段名 | 类型 | 说明 |
|------|--------|------|------|
| 1 | devid | str | 设备ID |
| 2 | name | str | 设备名称 |
| 3 | sn | str | SN码 |
| 4 | imei | str | IMEI号 |
| 5 | mac | str | MAC地址 |
| 6 | templateName | str | 设备类型模板 |
| 7 | onlineStatus | int | 在线状态(1=在线) |
| 8 | groupName | str | 设备分组 |
| 9 | address | str | 地址 |
| 10 | verifyCode | str | 验证码 |
| 11 | account | str | 设备账号 |
| 12 | protocol | str | 协议 |
| 13 | position | str | 坐标(经度,纬度) |
| 14 | createTime | int | 创建时间戳 |
| 15 | tags | list | 标签列表 |
| 16 | deviceStatus | dict | 设备状态详情 |
| 17 | forbidden | bool | 是否禁用 |
| 18 | datapointAlarm | bool | 数据报警 |
| 19 | monitorAlarm | bool | 监控报警 |
| 20 | update | bool | 是否升级中 |

### deviceStatus 子字段

```json
{
  "forbidden": false,
  "datapointAlarm": false,
  "monitorAlarm": false,
  "update": false,
  "onlineTime": 1717901400,
  "version": "1.0.0"
}
```

### tags 子字段

```json
[
  {
    "tagName": "标签名",
    "tagValue": "标签值"
  }
]
```

---

## MQTT 推送数据结构

### 消息格式

```json
{
  "deviceId": "设备ID",
  "dataPoints": [
    {
      "variableName": "温度",
      "value": 25.3,
      "time": 1717901400,
      "dataPointId": "dp001",
      "slaveIndex": 1
    }
  ]
}
```

### 数据点字段

| 字段 | 类型 | 说明 |
|------|------|------|
| variableName | str | 变量名称 |
| value | float | 变量值 |
| time | int | 时间戳(秒) |
| dataPointId | str | 数据点ID |
| slaveIndex | int | 从机索引 |

---

## 账号信息

### 配置文件字段

| 字段 | 类型 | 说明 |
|------|------|------|
| project | str | 项目名称 |
| account | str | 登录账号 |
| password | str | 登录密码(MD5加密) |

### 已配置项目（23个）

| 项目名 | 设备数 | 在线数 |
|--------|--------|--------|
| 芜湖国际 | 48 | 43 |
| 芜湖商城 | 35 | 34 |
| 苏州 | 23 | 15 |
| 盐城金鹰天地 | 54 | 40 |
| 盐城奥莱 | 17 | 6 |
| 仙林 | 60 | 51 |
| 丹阳 | 38 | 20 |
| 扬州文昌 | 21 | 13 |
| 扬州新城市 | 49 | 48 |
| 南通中心 | 14 | 9 |
| 马鞍山 | 60 | 52 |
| 珠江壹号 | 43 | 39 |
| 金鹰中心 | 43 | 34 |
| 昆明 | 19 | 18 |
| 昆山 | 90 | 43 |
| 淮安 | 9 | 6 |
| 汉中 | 27 | 16 |
| 淮北 | 17 | 17 |
| 宿迁 | 33 | 29 |
| 泰州 | 25 | 25 |
| 江宁 | 48 | 46 |
| 扬州京华 | 4 | 4 |
| 南通人民路 | 6 | 5 |

**总计**: 783台设备，613台在线(78.3%)

---

## 通用规则

### 查询交互铁律

1. 所有查询操作必须先询问用户查询条件
2. 不得直接使用默认参数查询
3. 必须列出所有可选的筛选条件供用户选择

### 数据格式规则

1. 设备ID格式: 数字字符串
2. 时间戳: 秒级(非毫秒)
3. API字段: 全小写(devid/name/verifyCode)
4. Token过期后MQTT连接不断但停止推送，需要重新登录刷新Token
