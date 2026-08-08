"""验证 GLM 视觉 MCP skill：

离线（默认）：检查客户端模块 + 通过 stdio 启动 MCP 服务器并确认工具注册、
              无 API Key 时错误信息清晰。
联网：      python verify.py --full  （需要 ZHIPU_API_KEY，真实调用官方示例图）
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS_DIR))

from glm_client import (  # noqa: E402
    DETAIL_PROMPTS,
    GlmError,
    LANGUAGE_PROMPTS,
    build_prompt,
    to_data_uri,
)


def check_client_module() -> None:
    assert set(DETAIL_PROMPTS) == {"brief", "standard", "detailed"}
    assert set(LANGUAGE_PROMPTS) == {"zh", "en"}
    assert "详细" in build_prompt("提取所有文字", "standard", "zh")
    assert "English" in build_prompt("", "brief", "en")
    # 本地文件转 data URI 的错误分支
    try:
        to_data_uri("Z:/definitely/not/exists.png", "image")
        raise AssertionError("应抛出文件不存在错误")
    except GlmError as exc:
        assert "不存在" in str(exc)
    print("[OK] glm_client 模块基础检查通过")


async def check_mcp_server() -> None:
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    params = StdioServerParameters(
        command=sys.executable,
        args=[str(SCRIPTS_DIR / "glm_vision_mcp.py")],
        cwd=str(SCRIPTS_DIR),
        env={**os.environ, "ZHIPU_API_KEY": os.environ.get("ZHIPU_API_KEY", "")},
    )
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = (await session.list_tools()).tools
            names = {t.name for t in tools}
            assert {"analyze_image", "analyze_video", "analyze_file"} <= names, names
            print(f"[OK] MCP 服务器启动成功，工具: {sorted(names)}")

            # 无 API Key 时应返回结构化错误而非崩溃
            result = await session.call_tool(
                "analyze_image", {"image": "https://example.com/test.png"}
            )
            payload = "".join(
                item.text for item in result.content if hasattr(item, "text")
            )
            data = json.loads(payload)
            assert data["ok"] is False and "ZHIPU_API_KEY" in data["error"]
            print("[OK] 无 Key 时错误信息清晰")


def check_live() -> None:
    from glm_client import analyze

    url = "https://cdn.bigmodel.cn/static/logo/register.png"
    print(f"调用 {url} ...")
    result = analyze(
        url, "image", question="这张图片是什么？用一句话回答。",
        detail="brief", language="zh",
    )
    assert result["text"], "返回文本为空"
    print(f"[OK] 真实调用成功: {result['text'][:120]}")


def main() -> None:
    parser = argparse.ArgumentParser(description="验证 glm-vision-mcp skill")
    parser.add_argument("--full", action="store_true", help="联网真实调用（需要 Key）")
    args = parser.parse_args()

    check_client_module()
    asyncio.run(check_mcp_server())
    if args.full:
        check_live()
    print("全部验证通过")


if __name__ == "__main__":
    main()
