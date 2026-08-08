"""GLM-4.6V-Flash 视觉理解 MCP 服务器。

启动（stdio，Codex/Claude 等默认方式）：
    python glm_vision_mcp.py

启动（HTTP，供远程客户端调用）：
    python glm_vision_mcp.py --transport streamable-http --port 8899

API Key 通过环境变量 ZHIPU_API_KEY 提供，或启动时 --api-key 传入。
"""

from __future__ import annotations

import argparse
import json
import os
import sys

from mcp.server.fastmcp import FastMCP

from glm_client import GlmError, analyze


def _result(data: dict) -> str:
    return json.dumps(data, ensure_ascii=False, indent=2)


def _fail(exc: Exception) -> str:
    return _result({"ok": False, "error": str(exc)})


def build_server(
    host: str = "127.0.0.1",
    port: int = 8899,
    log_level: str = "INFO",
) -> FastMCP:
    server = FastMCP(
        "glm-vision",
        instructions=(
            "通过智谱 GLM-4.6V-Flash 免费视觉模型理解图片、视频与文件。"
            "所有工具接受本地绝对路径或 http(s) URL。"
        ),
        host=host,
        port=port,
        log_level=log_level,
    )

    @server.tool()
    def analyze_image(
        image: str,
        question: str = "",
        detail: str = "standard",
        thinking: bool = False,
        language: str = "auto",
    ) -> str:
        """分析本地图片路径或 http(s) 图片 URL（≤10MB），返回视觉理解文本。

        Args:
            image: 本地绝对路径（如 C:\\path\\photo.jpg）或图片 URL。
            question: 具体问题或指令，例如“提取图中所有文字”。
            detail: 详细程度 brief / standard / detailed，默认 standard。
            thinking: 是否开启深度思考，默认 False。
            language: 回答语言 auto / zh / en，默认 auto。
        """
        try:
            return _result(
                {"ok": True, "kind": "image", **analyze(
                    image, "image", question=question, detail=detail,
                    thinking=thinking, language=language,
                )}
            )
        except GlmError as exc:
            return _fail(exc)

    @server.tool()
    def analyze_video(
        video: str,
        question: str = "",
        thinking: bool = False,
        language: str = "auto",
    ) -> str:
        """分析本地视频路径或 http(s) 视频 URL，返回视频理解文本。

        Args:
            video: 本地绝对路径或视频 URL（mp4/mov/avi/mkv/webm）。
            question: 具体问题或指令。
            thinking: 是否开启深度思考，默认 False。
            language: 回答语言 auto / zh / en，默认 auto。
        """
        try:
            return _result(
                {"ok": True, "kind": "video", **analyze(
                    video, "video", question=question,
                    thinking=thinking, language=language,
                )}
            )
        except GlmError as exc:
            return _fail(exc)

    @server.tool()
    def analyze_file(
        file: str,
        question: str = "",
        thinking: bool = False,
        language: str = "auto",
    ) -> str:
        """分析本地文件路径或 http(s) 文件 URL（PDF/文本/Office 文档等），返回理解文本。

        Args:
            file: 本地绝对路径或文件 URL。
            question: 具体问题或指令。
            thinking: 是否开启深度思考，默认 False。
            language: 回答语言 auto / zh / en，默认 auto。
        """
        try:
            return _result(
                {"ok": True, "kind": "file", **analyze(
                    file, "file", question=question,
                    thinking=thinking, language=language,
                )}
            )
        except GlmError as exc:
            return _fail(exc)

    return server


def main() -> None:
    parser = argparse.ArgumentParser(description="GLM-4.6V-Flash 视觉理解 MCP 服务器")
    parser.add_argument("--api-key", help="智谱 API Key（默认读 ZHIPU_API_KEY 环境变量）")
    parser.add_argument(
        "--transport", default="stdio",
        choices=["stdio", "sse", "streamable-http"],
        help="MCP 传输方式，默认 stdio",
    )
    parser.add_argument("--host", default="127.0.0.1", help="HTTP 传输监听地址")
    parser.add_argument("--port", type=int, default=8899, help="HTTP 传输监听端口")
    parser.add_argument("--debug", action="store_true", help="输出调试日志")
    args = parser.parse_args()

    if args.api_key:
        os.environ["ZHIPU_API_KEY"] = args.api_key

    server = build_server(
        host=args.host,
        port=args.port,
        log_level="DEBUG" if args.debug else "INFO",
    )
    try:
        server.run(transport=args.transport)
    except KeyboardInterrupt:
        sys.exit(0)


if __name__ == "__main__":
    main()
