---
name: bd-drug-research-install
description: 当用户需要安装 BD 药品调研能力（包括 bd-drug-market-research 调研 Skill 和 bd-drug-data MCP 服务）时使用。典型说法包括「安装 BD 药品调研」「装一下 BD 调研 MCP」「帮我配好药品市场调研工具」。本技能自动完成：定位/获取文件 → 生成 MCP 配置 → 引导启用。
agent_created: true
---

# BD 药品调研能力安装

自动安装「BD 药品市场调研」完整能力：调研 Skill + 数据 MCP 服务 + 第三方 MCP 配置。

## 安装内容清单

| 组件 | 类型 | 作用 |
|------|------|------|
| bd-drug-market-research | Skill | 调研方法论/模板 |
| bd-drug-data | MCP 服务 | 本地数据查询 |
| 药智 MCP / JustOneAPI | 第三方 MCP | 管线/线上数据（需授权） |

## 自动安装步骤

### 第一步：获取文件

确认用户手上有以下任一形态的交付物（优先顺序）：

1. **已解压的文件夹**（含 `bd-drug-data.exe` 或 `server.py`）
2. **zip 包**（`bd-drug-data-mcp.zip`）→ 先解压
3. 都没有 → 询问用户文件在哪，或提供共享盘路径

### 第二步：定位并生成 MCP 配置

根据检测到的形态，生成 MCP 配置：

**有 exe（免 Python）**：
```json
{
  "mcpServers": {
    "bd-drug-data": {
      "type": "stdio",
      "command": "<exe绝对路径>",
      "args": []
    }
  }
}
```

**有源码（需 Python）**：
```json
{
  "mcpServers": {
    "bd-drug-data": {
      "type": "stdio",
      "command": "python",
      "args": ["<server.py绝对路径>"],
      "env": { "DATA_DIR": "<data绝对路径>" }
    }
  }
}
```

### 第三步：写入配置到当前平台

根据当前平台，把配置写入对应位置：

- **WorkBuddy**：写入 `~/.workbuddy/mcp.json`（合并，不覆盖其他 server）
- **千问办公**：提示用户在「扩展 → 连接器 → + 添加」粘贴配置（千问是 UI 配置，Agent 需引导用户粘贴）
- **Codex**：执行 `codex mcp add bd-drug-data -- <命令> <参数>` 或写 `~/.codex/config.toml`

### 第四步：安装调研 Skill

把 `bd-drug-market-research` Skill 放到平台的 skills 目录：

- WorkBuddy：`~/.workbuddy/skills/bd-drug-market-research/`
- 千问办公：`~/.qwenworkcn/skills/bd-drug-market-research/`

### 第五步：提示启用与验证

1. 提示用户：连接器需「启用」，并**新建对话**生效
2. 第三方 MCP（药智/JustOneAPI）需另行授权/token
3. 验证：让用户问一句「查一下 XX 药的管线信息」测试

## 注意事项

- **数据留本地**：MCP 是本地 stdio 服务，数据在用户本机，不上云
- **非技术同事**：优先引导用 exe 版（免装 Python）
- **写入配置文件前**：先读现有配置，合并而非覆盖
- **无法自动写配置时**：生成可复制的配置片段 + 分步截图式指引
