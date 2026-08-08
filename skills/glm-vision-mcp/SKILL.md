---
name: glm-vision-mcp
description: 通过智谱免费视觉模型 glm-4.6v-flash 实现图片/视频/文件理解（OCR、识图、图表问答、视频理解）。当需要分析本地图片路径、图片 URL、截图、发票证件、视频或文档（PDF/Office/文本），或当前模型无法直接看图时使用。提供 MCP 工具（analyze_image / analyze_video / analyze_file）与无 MCP 时的命令行 fallback。
---

# GLM 视觉理解 MCP

## 概述

本 skill 将本地图片/视频/文件或 URL 交给智谱 GLM-4.6V-Flash（免费，128K 上下文），返回视觉理解文本。典型场景：图片 OCR、证件发票录入、截图内容分析、图表问答、视频摘要、文档理解。

API Key 通过环境变量 `ZHIPU_API_KEY` 提供（bigmodel.cn 控制台创建）。

## 快速开始

### MCP 已注册（首选）

若工具列表中已有 `mcp__glm-vision__analyze_image` 等工具，直接调用：

```
analyze_image(image="C:\\path\\photo.png", question="提取图中所有文字", detail="detailed", language="zh")
analyze_video(video="https://example.com/clip.mp4", question="概括视频内容")
analyze_file(file="C:\\path\\scan.pdf", question="总结这份文档")
```

工具返回 JSON 字符串：`ok` 标记是否成功，`text` 为模型回答，`reasoning` 为思考内容，`usage` 为 token 用量。失败时返回 `ok: false` 与 `error` 说明。

### MCP 未注册（fallback）

直接运行脚本（无需 MCP 配置，只依赖 Python + requests）：

```powershell
python C:\Users\<你的用户名>\.codex\skills\glm-vision-mcp\scripts\direct_glm_vision.py `
  --image C:\path\photo.png --question "提取图中所有文字" --detail detailed --language zh
```

`--image` / `--video` / `--file` 三选一；加 `--thinking` 开启深度思考；加 `--text` 只输出纯文本。API Key 从 `ZHIPU_API_KEY` 读取，或加 `--api-key`。

## 工具参数

所有工具接受本地绝对路径或 http(s) URL，并共用以下参数：

| 参数 | 必填 | 说明 |
|---|---|---|
| image / video / file | 是 | 本地绝对路径或 URL |
| question | 否 | 具体问题或指令，如“提取图中所有文字” |
| detail | 否 | brief / standard / detailed，默认 standard（仅图片） |
| thinking | 否 | 是否开启深度思考，默认 False |
| language | 否 | auto / zh / en，默认 auto |

图片限 10MB；本地视频/文件转 data URI 限 20MB，超限改用公网 URL。

## 配置与注册

将 `ZHIPU_API_KEY` 设为环境变量，然后按需注册 MCP：

```powershell
$env:ZHIPU_API_KEY = "<你的 Key>"
```

注册到 Codex 的 `config.toml`（`C:\Users\<你的用户名>\.codex\config.toml`）：

```toml
[mcp_servers.glm-vision]
command = "python"
args = ["C:\\Users\\<你的用户名>\\.codex\\skills\\glm-vision-mcp\\scripts\\glm_vision_mcp.py"]
startup_timeout_sec = 120

[mcp_servers.glm-vision.env]
ZHIPU_API_KEY = "REPLACE_WITH_YOUR_REAL_KEY"
```

修改后完全退出并重新打开 Codex，再新建会话。插件 `.mcp.json` 写法、故障排查与 API 细节见 [references/api.md](references/api.md)。

## 脚本

所有脚本位于 `scripts/`，可直接执行无需读取源码：

- `glm_vision_mcp.py`：MCP 服务器（stdio / streamable-http，`--transport` 与 `--port` 可选）
- `direct_glm_vision.py`：无 MCP 时的命令行 fallback
- `verify.py`：离线验证；`--full` 联网真实调用（需要 Key）

依赖：Python 3.10+、`mcp`、`requests`。若 `mcp` 未安装：

```powershell
uv pip install mcp requests
```
