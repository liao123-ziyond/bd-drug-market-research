# BD 药品市场调研能力包

面向医药 BD（商务拓展）团队的药品市场调研自动化工具包：把成熟的药品市场调研方法论封装成可复用的 **Skill（技能）** 和 **MCP 服务**，让 AI 助手生成结构统一、口径一致的药品市场调研报告（含真实管线表格和销售趋势图）。

## 核心能力

- **五段式调研报告**：管线信息 / 市场销售 / 线上销售 / 竞品对比 / 总结建议
- **真实管线表格**：批准文号、企业、剂型、规格、价格、首次获批/到期时间等字段
- **销售趋势图**：基于摩熵数据用 matplotlib 生成 PNG 趋势图（销售额折线 + 渠道占比 + 企业份额）
- **数据自动落盘**：外源数据（药智、JustOneAPI）调用后自动沉淀到本地，供复用
- **跨平台**：支持 WorkBuddy、千问办公、Codex、Claude 等任意支持 MCP / Skill 的平台

## 目录结构

```
├── skills/                        # 两个 Skill
│   ├── bd-drug-market-research/   #   核心调研模板（五段式方法论）
│   └── bd-drug-research-install/  #   自动安装
├── mcp/                           # MCP 服务（源码版，需 Python）
│   ├── server.py                  #   主服务（查询 + 报告生成）
│   ├── scripts/sink_yaozh_data.py #   药智数据自动沉淀脚本
│   ├── data/drug_pipeline.csv     #   示例数据
│   └── prompts/report_prompt.md   #   报告生成提示词
├── mcp-exe/                       # MCP 服务（exe 免安装版，免装 Python）
│   ├── bd-drug-data.exe
│   └── data/
├── docs/                          # 文档
│   ├── 数据导入教程.md
│   └── 多平台部署指南.md
├── install.bat                    # 一键安装脚本
└── LICENSE                        # MIT
```

## 快速开始

### 方式一：免装 Python（非技术用户）

1. 下载 `mcp-exe/bd-drug-data.exe`
2. 在 AI 平台里添加 MCP：command 填 exe 路径，args 留空
3. 上传摩熵销售数据 Excel，说「对 XX 药做市场调研」

### 方式二：源码版（技术用户）

```bash
pip install "mcp>=2"
python mcp/server.py
```

配置 MCP：

```json
{
  "mcpServers": {
    "bd-drug-data": {
      "type": "stdio",
      "command": "python",
      "args": ["/path/to/mcp/server.py"],
      "env": { "DATA_DIR": "/path/to/mcp/data" }
    }
  }
}
```

## 数据来源

| 数据 | 来源 | 说明 |
|------|------|------|
| 管线信息 | 药智 MCP / 摩熵下载 | 优先读用户上传的明细文件 |
| 销售数据 | 摩熵 | 用户下载 Excel 后上传 |
| 线上在售 / 社媒 | JustOneAPI | 需 token（充值后获取） |

> 本工具包的数据是**本地文件**，不上云、不联网。第三方数据源（药智、JustOneAPI）需用户自行授权/token。

## 详细文档

- 数据准备（摩熵下载、JustOneAPI token）：见 `docs/数据导入教程.md`
- 各平台接入方法：见 `docs/多平台部署指南.md`

## License

[MIT](LICENSE)
