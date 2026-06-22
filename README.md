# 金鹰集团 GE-MCP 服务器集合

金鹰集团旗下多个内部系统的 **MCP (Model Context Protocol)** 接口封装，让 AI Agent 直接调用内部系统，无需浏览器爬虫。

## 包含的系统

| 系统 | 目录 | 工具数 | 说明 |
|------|------|--------|------|
| 金鹰物业安全管理系统 | `jinying_mcp/` | 28 | Snowy 1.8 架构，SM2 加密 |
| 瑞信电表系统 | `ruixin_mcp/` | 81 | 智慧预付费管控系统，RSA 加密 |
| 123物联网平台 | `sd123_mcp/` | 9 | MQTT 实时数据推送 |
| eFlex能碳管理平台 | `fuca_mcp/` | 67 | 温度/运行状态/能耗/报警全覆盖 |

**共计 185 个 MCP 工具**

## 快速开始

### 环境要求

```bash
pip install fastmcp httpx playwright
```

### 配置

每个系统独立配置 `config.json`：

```json
{
  "base_url": "https://系统地址",
  "username": "你的账号",
  "password": "你的密码"
}
```

### 启动

```bash
# 启动某个系统
cd fuca_mcp && python server.py

# 或通过 fastmcp CLI
fastmcp run fuca_mcp/server.py
```

## 项目结构

```
GE-MCP/
├── jinying_mcp/         # 金鹰安全管理系统
│   ├── server.py        # MCP 服务器 (28 工具)
│   ├── config.json      # 系统配置
│   ├── SKILL.md         # 使用文档
│   ├── README.md        # 项目说明
│   └── frontend_forms.md # 前端表单字段文档
├── ruixin_mcp/          # 瑞信电表系统
│   ├── server.py        # MCP 服务器 (81 工具)
│   ├── config.json
│   ├── SKILL.md
│   ├── README.md
│   └── frontend_forms.md
├── sd123_mcp/           # 123物联网平台
│   ├── server.py        # MCP 服务器 (9 工具)
│   ├── config.json
│   ├── SKILL.md
│   ├── README.md
│   └── frontend_forms.md
├── fuca_mcp/            # eFlex能碳管理平台
│   ├── server.py        # MCP 服务器 (67 工具)
│   ├── config.json
│   ├── refresh_token.py # Playwright 自动登录
│   ├── SKILL.md
│   └── README.md
├── requirements.txt     # 全局依赖
├── .gitignore
└── README.md            # 本文件
```

## 技术栈

- **FastMCP** (v3.x) — MCP Server 框架
- **httpx** — 异步 HTTP 客户端
- **Playwright** — 无头浏览器（用于 SM2/RSA 加密密码登录兜底）
- **Python 3.10+**

## 设计原则

1. **查询铁律**：所有查询操作前必须先询问用户查询条件
2. **CRUD 铁律**：写入操作前必须先查询关联数据，列举选项让用户确认
3. **Token 无感管理**：缓存 + 自动续期 + Playwright 登录兜底
4. **低内存**：适配 9 代 i3/i5、4-8GB RAM 机器

## eFlex 能碳管理平台详情

覆盖 67 个 API 端点，端到端验证 55/67 工具返回真实数据（82%）：

- 🏠 **驾驶舱**：指标卡片、机房列表、用能、报警、环境参数
- 🌡️ **温度/运行状态**：蒸发器/冷凝器进/出水温度、运行状态、功率、负载
- ⚡ **能源监控**：全厂用电、设备能耗排名
- 📊 **用能分析**：查询/排名、尖峰平谷、COP/SCOP、能效日历
- 🔔 **报警管理**：实时/历史/设备报警
- 🔧 **设备管理**：设备台账、类型树、拓扑、测点
- 🔋 **驾驶舱大屏**：光伏、储能、充电桩、碳排放
- 👥 **系统管理**：用户/角色/部门/菜单/日志

## License

MIT
