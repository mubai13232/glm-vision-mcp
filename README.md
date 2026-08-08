# GLM 视觉理解 MCP Skill

一个 Codex skill：通过智谱免费视觉模型 `glm-4.6v-flash` 让 Codex 理解图片、视频与文件（OCR、识图、图表问答、视频理解、文档理解）。

## 安装

在 Codex 对话中输入：

```
$skill-installer https://github.com/mubai13232/glm-vision-mcp/tree/main/skills/glm-vision-mcp
```

或命令行安装：

```powershell
python C:\Users\<自己的用户名>\.codex\skills\.system\skill-installer\scripts\install-skill-from-github.py `
  --repo mubai13232/glm-vision-mcp --path skills/glm-vision-mcp
```

安装后重启 Codex，或按 `Ctrl+K` → **Force Reload Skills**，下个会话即可使用。

## 使用

安装后 Codex 提供三个 MCP 工具：`analyze_image`（图片理解/OCR）、`analyze_video`（视频理解）、`analyze_file`（PDF/Office/文本理解）。未注册 MCP 时也可用命令行 fallback：

```powershell
python C:\Users\<自己的用户名>\.codex\skills\glm-vision-mcp\scripts\direct_glm_vision.py `
  --image C:\path\photo.png --question "提取图中所有文字" --detail detailed --language zh
```

## 配置 API Key

1. 在 [bigmodel.cn](https://bigmodel.cn) 注册并创建 API Key（免费模型 `glm-4.6v-flash`）。
2. 设置环境变量 `ZHIPU_API_KEY`。
3. 需要 MCP 工具时，把 `skills/glm-vision-mcp/references/api.md` 中的 `config.toml` 片段写入自己的 `C:\Users\<自己的用户名>\.codex\config.toml`（替换路径中的用户名）。

## 验证

```powershell
python C:\Users\<自己的用户名>\.codex\skills\glm-vision-mcp\scripts\verify.py
```

## 目录结构

```
skills/glm-vision-mcp/
├── SKILL.md              # skill 定义与使用说明
├── agents/openai.yaml    # UI 元数据
├── scripts/
│   ├── glm_vision_mcp.py # MCP 服务器
│   ├── direct_glm_vision.py
│   ├── verify.py
│   └── glm_client.py
└── references/api.md     # API 细节与故障排查
```

## 许可证

MIT
