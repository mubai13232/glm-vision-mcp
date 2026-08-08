"""不经 MCP、直接调用 glm-4.6v-flash 的命令行工具（fallback 路径）。

用法：
    python direct_glm_vision.py --image C:\\path\\photo.png --question "图里有什么"
    python direct_glm_vision.py --video https://example.com/a.mp4 --thinking
    python direct_glm_vision.py --file C:\\path\\scan.pdf --detail detailed --text

API Key 从环境变量 ZHIPU_API_KEY 读取，或 --api-key 显式传入。
"""

from __future__ import annotations

import argparse
import json
import os

from glm_client import GlmError, analyze


def main() -> None:
    parser = argparse.ArgumentParser(description="直接调用 GLM-4.6V-Flash 视觉理解")
    media = parser.add_mutually_exclusive_group(required=True)
    media.add_argument("--image", help="图片本地路径或 URL")
    media.add_argument("--video", help="视频本地路径或 URL")
    media.add_argument("--file", help="文件本地路径或 URL")
    parser.add_argument("--question", default="", help="具体问题或指令")
    parser.add_argument(
        "--detail", default="standard",
        choices=["brief", "standard", "detailed"],
        help="详细程度，默认 standard",
    )
    parser.add_argument("--thinking", action="store_true", help="开启深度思考")
    parser.add_argument(
        "--language", default="auto", choices=["auto", "zh", "en"],
        help="回答语言，默认 auto",
    )
    parser.add_argument("--api-key", help="智谱 API Key（默认读 ZHIPU_API_KEY）")
    parser.add_argument("--text", action="store_true", help="只输出文本，不输出 JSON")
    args = parser.parse_args()

    if args.image:
        kind, source = "image", args.image
    elif args.video:
        kind, source = "video", args.video
    else:
        kind, source = "file", args.file

    try:
        result = analyze(
            source, kind, question=args.question, detail=args.detail,
            thinking=args.thinking, language=args.language,
            api_key=args.api_key,
        )
    except GlmError as exc:
        print(f"错误: {exc}", file=os.sys.stderr)
        raise SystemExit(1)

    if args.text:
        if result.get("reasoning"):
            print(f"[思考] {result['reasoning']}\n")
        print(result["text"])
    else:
        print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
