@echo off
chcp 65001 >nul
setlocal enabledelayedexpansion

echo ============================================
echo   BD 药品数据 MCP 一键安装
echo ============================================
echo.

REM 获取当前目录（exe 所在目录）
set "CUR_DIR=%~dp0"
set "EXE_PATH=%CUR_DIR%bd-drug-data.exe"
set "DATA_DIR=%CUR_DIR%data"

REM 检查 exe 是否存在
if not exist "%EXE_PATH%" (
    echo [错误] 未找到 bd-drug-data.exe
    echo 请确保本脚本和 bd-drug-data.exe 在同一目录下
    pause
    exit /b 1
)

echo [1/3] 检测环境...
echo    exe 路径: %EXE_PATH%
echo    data 目录: %DATA_DIR%
echo.

REM 生成 MCP 配置 JSON
echo [2/3] 生成 MCP 配置...
(
echo {
echo   "mcpServers": {
echo     "bd-drug-data": {
echo       "type": "stdio",
echo       "command": "%EXE_PATH:\=\\%",
echo       "args": [],
echo       "env": { "DATA_DIR": "%DATA_DIR:\=\\%" }
echo     }
echo   }
echo }
) > "%CUR_DIR%mcp-config.json"

echo    ✓ 已生成 mcp-config.json
echo.

REM 生成安装说明
echo [3/3] 生成安装说明...
(
echo # BD 药品数据 MCP — 安装说明
echo.
echo 你的 MCP 配置已自动生成，见同目录下的 `mcp-config.json`。
echo.
echo ## 在千问办公接入
echo 1. 打开千问办公 → 扩展 → 连接器 → + 添加 → 手动填写配置
echo 2. 服务器类型选 STDIO
echo 3. 命令填: %EXE_PATH%
echo 4. 参数留空
echo 5. 环境变量: DATA_DIR=%DATA_DIR%
echo 6. 保存后启用，新建对话生效
echo.
echo ## 在 WorkBuddy 接入
echo 打开连接器管理 → 自定义 MCP → 粘贴 mcp-config.json 的内容
echo.
echo ## 在 Codex 接入
echo codex mcp add bd-drug-data -- "%EXE_PATH%"
echo.
echo ## 测试
echo 接入后问 AI：查一下「XX药」的管线信息
) > "%CUR_DIR%安装说明.md"

echo    ✓ 已生成 安装说明.md
echo.
echo ============================================
echo   安装准备完成！
echo.
echo   接下来：
echo   1. 打开「安装说明.md」按你的平台操作
echo   2. 或直接复制 mcp-config.json 内容到平台
echo ============================================
echo.
pause
