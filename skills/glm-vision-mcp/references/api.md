# GLM-4.6V-Flash API 与 MCP 注册参考

## 目录

1. [API 事实](#api-事实)
2. [MCP 注册（config.toml）](#mcp-注册configtoml)
3. [MCP 注册（插件 .mcp.json）](#mcp-注册插件-mcpjson)
4. [故障排查](#故障排查)
5. [验证](#验证)

## API 事实

- 模型 ID：`glm-4.6v-flash`（智谱开放平台免费模型，128K 上下文）
- 接口：`POST https://open.bigmodel.cn/api/paas/v4/chat/completions`
- 鉴权：`Authorization: Bearer <ZHIPU_API_KEY>`
- 输入：图片 / 视频 / 文件 / 文本（同一请求不支持图片与视频、文件混用）
- 输出：文本；`thinking: {"type": "enabled"}` 可开启深度思考
- 图片：本地建议 ≤10MB；支持 jpg/jpeg/png/webp/gif/bmp
- Key 获取：bigmodel.cn 注册 → 实名认证 → API Keys → 创建

请求体示例（图片理解）：

```json
{
  "model": "glm-4.6v-flash",
  "messages": [{
    "role": "user",
    "content": [
      {"type": "image_url", "image_url": {"url": "<URL 或 data:image/jpeg;base64,...>"}},
      {"type": "text", "text": "提取图中所有文字"}
    ]
  }],
  "thinking": {"type": "enabled"}
}
```

视频用 `video_url`，文件用 `file_url`，结构与 `image_url` 一致。

## MCP 注册（config.toml）

编辑 `C:\Users\mu'bai\.codex\config.toml`（不存在则创建），追加：

```toml
[mcp_servers.glm-vision]
command = "python"
args = ["C:\\Users\\<你的用户名>\\.codex\\skills\\glm-vision-mcp\\scripts\\glm_vision_mcp.py"]
startup_timeout_sec = 120

[mcp_servers.glm-vision.env]
ZHIPU_API_KEY = "REPLACE_WITH_YOUR_REAL_KEY"
```

修改后必须完全退出并重新打开 Codex（仅关闭窗口可能不生效），再新建会话。

## MCP 注册（插件 .mcp.json）

若将该 MCP 随 Codex 插件分发，在插件根目录放 `.mcp.json`：

```json
{
  "mcpServers": {
    "glm-vision": {
      "command": "python",
      "args": ["C:/Users/<你的用户名>/.codex/skills/glm-vision-mcp/scripts/glm_vision_mcp.py"],
      "env": {
        "ZHIPU_API_KEY": "REPLACE_WITH_YOUR_REAL_KEY"
      }
    }
  }
}
```

路径含空格或中文时改用数组形式并逐项写路径，避免引号转义问题。

## 故障排查

| 现象 | 原因与处理 |
|---|---|
| 401 鉴权失败 | `ZHIPU_API_KEY` 复制不完整或有空格，重新获取 |
| 429 请求频繁 | 免费模型限流，服务器已内置指数退避重试，稍后重试 |
| MCP 工具不出现 | 未彻底重启 Codex；检查 config.toml 路径与 python 命令是否可执行 |
| 图片过大/格式不支持 | GLM 要求图片 ≤10MB，支持 jpg/jpeg/png/webp/gif/bmp |
| 本地视频/文件报错 | 本地转 data URI 上限 20MB，超限请传公网 URL |
| 模型说不支持图片 | 当前会话模型无视觉能力属正常，应通过 MCP 工具或 fallback 脚本调用 |

## 验证

```powershell
# 离线：模块检查 + MCP 启动 + 工具注册 + 错误分支
python C:\Users\<你的用户名>\.codex\skills\glm-vision-mcp\scripts\verify.py

# 联网：真实调用官方示例图（需要 ZHIPU_API_KEY）
$env:ZHIPU_API_KEY = "<Key>"
python C:\Users\<你的用户名>\.codex\skills\glm-vision-mcp\scripts\verify.py --full
```

> 其他用户复制本 skill 后，把 `<你的用户名>` 替换为各自的 Windows 用户名。
