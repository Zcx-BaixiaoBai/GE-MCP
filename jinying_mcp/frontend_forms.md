# 金鹰安全系统 - 前端表单完整逆向

> 本文档记录金鹰安全管理系统(Snowy 1.8)所有表单的完整字段定义。
> 数据来源：API返回值分析 + 模块文档推断

---

## 目录

1. [隐患整改](#1-隐患整改)
2. [隐患名称](#2-隐患名称)
3. [设备点位](#3-设备点位)
4. [维保任务](#4-维保任务)
5. [作业区域](#5-作业区域)
6. [作业票](#6-作业票)
7. [值班查岗](#7-值班查岗)
8. [通知公告](#8-通知公告)
9. [消防档案](#9-消防档案)
10. [用户管理](#10-用户管理)
11. [岗位管理](#11-岗位管理)
12. [组织架构](#12-组织架构)

---

## 1. 隐患整改

### 1.1 完整字段清单（35字段，API验证）

| 序号 | 字段名 | 类型 | 说明 |
|------|--------|------|------|
| 1 | id | str | 记录ID |
| 2 | orgId | str | 组织ID |
| 3 | orgName | str | 组织名称 |
| 4 | riskName | str | 隐患名称 |
| 5 | riskNameId | str | 隐患名称ID |
| 6 | inspectType | int | 检查类型 |
| 7 | riskLevel | int | 隐患等级 |
| 8 | responsibleUser | str | 责任人ID |
| 9 | responsibleUserName | str | 责任人姓名 |
| 10 | responsibleUserAccount | str/null | 责任人账号 |
| 11 | rectificationTime | str | 整改时间 |
| 12 | riskDescript | str | 隐患描述 |
| 13 | riskPhoto | str | 隐患照片ID |
| 14 | riskPhotoPath | str/null | 隐患照片路径 |
| 15 | recordId | str | 记录ID |
| 16 | rectificationMeasure | str | 整改措施 |
| 17 | rectificationPhoto | str | 整改照片ID |
| 18 | rectificationPhotoPath | str | 整改照片路径 |
| 19 | checkStatus | int | 核查状态 |
| 20 | checkDescript | str/null | 核查描述 |
| 21 | completionTime | str | 完成时间 |
| 22 | riskStatus | int | 隐患状态(1=待整改,2=已整改) |
| 23 | delayDay | int/null | 延期天数 |
| 24 | delayStatus | int/null | 延期状态 |
| 25 | delayRemark | str/null | 延期备注 |
| 26 | createUserName | str | 创建人 |
| 27 | createTime | str | 创建时间 |
| 28 | createUser | str | 创建人ID |
| 29 | createUserAccount | str/null | 创建人账号 |
| 30 | updateTime | str/null | 更新时间 |
| 31 | updateUser | str/null | 更新人 |
| 32 | recordCreateTime | str | 记录创建时间 |
| 33 | delayFlag | int/null | 延期标记 |
| 34 | remainingDays | int/null | 剩余天数 |
| 35 | sort | int/null | 排序 |

### 1.2 API端点

| 操作 | 方法 | 路径 |
|------|------|------|
| 列表 | GET | /api/fix/page |
| 详情 | GET | /api/fix/detail |
| 提交整改 | POST | /api/fix/fix |

---

## 2. 隐患名称

### 2.1 完整字段清单（6字段，API验证）

| 序号 | 字段名 | 类型 | 说明 |
|------|--------|------|------|
| 1 | id | str | 记录ID |
| 2 | riskName | str | 隐患名称 |
| 3 | createTime | str | 创建时间 |
| 4 | createUser | str | 创建人 |
| 5 | updateTime | str | 更新时间 |
| 6 | updateUser | str | 更新人 |

### 2.2 API端点

| 操作 | 方法 | 路径 |
|------|------|------|
| 列表 | GET | /api/safety/risk/name/page |
| 全部 | GET | /api/safety/risk/name/list |
| 新增 | POST | /api/safety/risk/name/add |
| 修改 | POST | /api/safety/risk/name/edit |

---

## 3. 设备点位

### 3.1 完整字段清单（13字段，API验证）

| 序号 | 字段名 | 类型 | 说明 |
|------|--------|------|------|
| 1 | id | str | 点位ID |
| 2 | deviceId | str/null | 设备ID |
| 3 | fireSystemType | int | 消防系统类型 |
| 4 | fireSystemName | str/null | 消防系统名称 |
| 5 | fireComponentType | int | 消防组件类型 |
| 6 | fireComponentName | str/null | 消防组件名称 |
| 7 | deviceNo | int | 设备编号 |
| 8 | loopNo | int | 回路号 |
| 9 | pointNo | int | 点位号 |
| 10 | componentAddress | str | 组件地址 |
| 11 | position | str | 位置 |
| 12 | orgName | str | 组织名称 |
| 13 | deviceName | str | 设备名称 |

### 3.2 API端点

| 操作 | 方法 | 路径 |
|------|------|------|
| 列表 | GET | /api/device/point/fire/page |
| 详情 | GET | /api/device/point/fire/detail |

---

## 4. 维保任务

### 4.1 完整字段清单（24字段，API验证）

| 序号 | 字段名 | 类型 | 说明 |
|------|--------|------|------|
| 1 | id | str | 任务ID |
| 2 | type | int | 任务类型 |
| 3 | taskYear | int | 任务年份 |
| 4 | orgId | str | 组织ID |
| 5 | startDate | str | 开始日期 |
| 6 | endDate | str | 结束日期 |
| 7 | status | int | 状态 |
| 8 | taskName | str | 任务名称 |
| 9 | fileId | str/null | 文件ID |
| 10 | taskSuggestion | str/null | 任务建议 |
| 11 | checkResult | str/null | 检查结果 |
| 12 | checkSuggestion | str/null | 检查建议 |
| 13 | reportReason | str/null | 上报原因 |
| 14 | taskHours | int/null | 任务时长 |
| 15 | userNames | str | 用户名列表 |
| 16 | orgName | str | 组织名称 |
| 17 | points | list/null | 点位列表 |
| 18 | fileName | str/null | 文件名 |
| 19 | lastStatus | int/null | 最后状态 |
| 20 | reportingList | list/null | 上报列表 |
| 21 | createTime | str | 创建时间 |
| 22 | createUser | str | 创建人 |
| 23 | updateTime | str | 更新时间 |
| 24 | updateUser | str | 更新人 |

### 4.2 API端点

| 操作 | 方法 | 路径 |
|------|------|------|
| 列表 | GET | /api/maintainTask/page |
| 详情 | GET | /api/maintainTask/taskDetail |
| 新增 | POST | /api/maintainTask/addTask |

---

## 5. 作业区域

### 5.1 完整字段清单（10字段，API验证）

| 序号 | 字段名 | 类型 | 说明 |
|------|--------|------|------|
| 1 | id | str | 区域ID |
| 2 | orgId | str | 组织ID |
| 3 | orgName | str | 组织名称 |
| 4 | workArea | str | 作业区域 |
| 5 | managerUserId | str | 负责人ID |
| 6 | managerUserName | str | 负责人姓名 |
| 7 | projectUserId | str | 项目负责人ID |
| 8 | projectUserName | str | 项目负责人姓名 |
| 9 | orgUserId | str | 组织负责人ID |
| 10 | orgUserName | str | 组织负责人姓名 |

### 5.2 API端点

| 操作 | 方法 | 路径 |
|------|------|------|
| 列表 | GET | /api/safety/work/area/page |
| 新增 | POST | /api/safety/work/area/add |
| 修改 | POST | /api/safety/work/area/edit |
| 删除 | POST | /api/safety/work/area/delete |

---

## 6. 作业票

### 6.1 完整字段清单（14字段，API验证）

| 序号 | 字段名 | 类型 | 说明 |
|------|--------|------|------|
| 1 | id | str | 作业票ID |
| 2 | orgName | str | 组织名称 |
| 3 | ticketType | int | 票类型 |
| 4 | ticketFireType | int/null | 动火类型 |
| 5 | ticketHighType | int/null | 高处类型 |
| 6 | workBeginTime | str | 开始时间 |
| 7 | workEndTime | str | 结束时间 |
| 8 | applyUserId | str | 申请人ID |
| 9 | applyUserName | str | 申请人姓名 |
| 10 | applyUserPhone | str | 申请人电话 |
| 11 | workCompany | str | 作业单位 |
| 12 | custodyUserName | str | 监护人姓名 |
| 13 | ticketStatus | int | 票状态 |
| 14 | remark | str | 备注 |

### 6.2 API端点

| 操作 | 方法 | 路径 |
|------|------|------|
| 列表 | GET | /api/safety/work/ticket/page |
| 详情 | GET | /api/safety/work/ticket/detail |

---

## 7. 值班查岗

### 7.1 完整字段清单（18字段，API验证）

| 序号 | 字段名 | 类型 | 说明 |
|------|--------|------|------|
| 1 | id | str | 记录ID |
| 2 | orgId | str | 组织ID |
| 3 | userId | str | 用户ID |
| 4 | respondTime | str/null | 响应时间 |
| 5 | respondResult | int | 响应结果 |
| 6 | orgName | str | 组织名称 |
| 7 | userName | str | 用户名 |
| 8 | mobile | str | 手机号 |
| 9 | reportingStatus | int | 上报状态 |
| 10 | reportingContent | str/null | 上报内容 |
| 11 | reportingDate | str/null | 上报日期 |
| 12 | fileIds | str/null | 文件ID |
| 13 | reviewContent | str/null | 审核内容 |
| 14 | unqualifiedContent | str/null | 不合格内容 |
| 15 | createTime | str | 创建时间 |
| 16 | createUser | str | 创建人 |
| 17 | updateTime | str | 更新时间 |
| 18 | updateUser | str | 更新人 |

### 7.2 API端点

| 操作 | 方法 | 路径 |
|------|------|------|
| 列表 | GET | /api/guard/page |

---

## 8. 通知公告

### 8.1 完整字段清单（15字段，API验证）

| 序号 | 字段名 | 类型 | 说明 |
|------|--------|------|------|
| 1 | id | str | 公告ID |
| 2 | title | str | 标题 |
| 3 | content | str | 内容 |
| 4 | type | int | 类型 |
| 5 | publicUserId | str | 发布人ID |
| 6 | publicUserName | str | 发布人姓名 |
| 7 | publicOrgId | str | 发布组织ID |
| 8 | publicOrgName | str | 发布组织名称 |
| 9 | publicTime | str | 发布时间 |
| 10 | cancelTime | str/null | 取消时间 |
| 11 | status | int | 状态 |
| 12 | createTime | str | 创建时间 |
| 13 | createUser | str | 创建人 |
| 14 | updateTime | str/null | 更新时间 |
| 15 | updateUser | str/null | 更新人 |

### 8.2 API端点

| 操作 | 方法 | 路径 |
|------|------|------|
| 列表 | GET | /api/sysNotice/received |

---

## 9. 消防档案

### 9.1 完整字段清单（11字段，API验证）

| 序号 | 字段名 | 类型 | 说明 |
|------|--------|------|------|
| 1 | id | str | 档案ID |
| 2 | billId | str | 单据ID |
| 3 | billName | str | 单据名称 |
| 4 | fileId | str | 文件ID |
| 5 | fileName | str | 文件名 |
| 6 | fireFileListVOS | list | 文件列表 |
| 7 | orgId | str | 组织ID |
| 8 | orgName | str | 组织名称 |
| 9 | userName | str | 用户名 |
| 10 | userId | str | 用户ID |
| 11 | fileStatus | int | 文件状态 |

### 9.2 API端点

| 操作 | 方法 | 路径 |
|------|------|------|
| 树形 | GET | /api/safetyFireFile/tree |
| 列表 | GET | /api/safetyFireFile/page |
| 详情 | GET | /api/safetyFireFile/detail |
| 删除 | POST | /api/safetyFireFile/delete |

---

## 10. 用户管理

### 10.1 完整字段清单（13字段，API验证）

| 序号 | 字段名 | 类型 | 说明 |
|------|--------|------|------|
| 1 | id | str | 用户ID |
| 2 | account | str | 登录账号 |
| 3 | nickName | str/null | 昵称 |
| 4 | name | str | 姓名 |
| 5 | avatar | str/null | 头像 |
| 6 | birthday | str/null | 生日 |
| 7 | sex | int | 性别 |
| 8 | email | str/null | 邮箱 |
| 9 | phone | str | 手机号 |
| 10 | tel | str/null | 电话 |
| 11 | sysEmpInfo | dict | 员工信息 |
| 12 | status | int | 状态 |
| 13 | employeeId | str | 员工编号 |

### 10.2 sysEmpInfo 子字段

```json
{
  "jobNum": "工号",
  "orgId": "组织ID",
  "orgName": "组织名称"
}
```

### 10.3 API端点

| 操作 | 方法 | 路径 |
|------|------|------|
| 列表 | GET | /api/sysUser/page |

---

## 11. 岗位管理

### 11.1 完整字段清单（10字段，API验证）

| 序号 | 字段名 | 类型 | 说明 |
|------|--------|------|------|
| 1 | id | str | 岗位ID |
| 2 | name | str | 岗位名称 |
| 3 | code | str | 岗位编码 |
| 4 | sort | int | 排序 |
| 5 | remark | str/null | 备注 |
| 6 | status | int | 状态 |
| 7 | createTime | str | 创建时间 |
| 8 | createUser | str | 创建人 |
| 9 | updateTime | str/null | 更新时间 |
| 10 | updateUser | str/null | 更新人 |

### 11.2 API端点

| 操作 | 方法 | 路径 |
|------|------|------|
| 列表 | GET | /api/sysPos/page |

---

## 12. 组织架构

### 12.1 完整字段清单（6字段，API验证）

| 序号 | 字段名 | 类型 | 说明 |
|------|--------|------|------|
| 1 | id | str | 组织ID |
| 2 | parentId | str | 父级ID |
| 3 | title | str | 组织名称 |
| 4 | value | str | 值 |
| 5 | weight | int/null | 权重 |
| 6 | pid | str | 父ID |

### 12.2 API端点

| 操作 | 方法 | 路径 |
|------|------|------|
| 树形 | GET | /api/sysOrg/tree |

---

## 查询条件对照表

| 页面 | 查询条件 | 说明 |
|------|---------|------|
| 隐患整改 | 隐患状态/责任部门/责任人/时间范围 | 多条件 |
| 隐患名称 | 名称 | 模糊查询 |
| 设备点位 | 建筑/设备类型/在线状态 | 多条件下拉 |
| 维保任务 | 维保模式/任务状态/组织 | 多条件 |
| 作业区域 | 组织 | 选择 |
| 作业票 | 票类型/状态/时间范围 | 多条件 |
| 值班查岗 | 日期/项目/用户 | 多条件 |
| 通知公告 | 标题/类型 | 模糊查询 |
| 消防档案 | 名称/组织 | 模糊查询 |
| 用户管理 | 部门/角色 | 下拉选择 |
| 岗位管理 | 名称 | 模糊查询 |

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

1. 所有ID字段都是字符串(长整型)
2. 日期格式: YYYY-MM-DD 或 YYYY-MM-DD HH:mm:ss
3. 状态字段: 整数枚举
4. 列表接口返回: `{success: true, data: {rows: [...], totalRows: N}}`
