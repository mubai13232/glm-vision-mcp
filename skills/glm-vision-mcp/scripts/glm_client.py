"""GLM-4.6V-Flash 多模态客户端：图片/视频/文件理解，OpenAI 兼容接口。"""

from __future__ import annotations

import base64
import json
import os
import time
from typing import Any

import requests

API_URL = "https://open.bigmodel.cn/api/paas/v4/chat/completions"
MODEL = "glm-4.6v-flash"

MAX_IMAGE_BYTES = 10 * 1024 * 1024      # 图片官方建议 ≤10MB
MAX_LOCAL_MEDIA_BYTES = 20 * 1024 * 1024  # 本地视频/文件转 data URI 的上限
MAX_RETRIES = 3
REQUEST_TIMEOUT = 120

IMAGE_MIME = {
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".webp": "image/webp",
    ".gif": "image/gif",
    ".bmp": "image/bmp",
}
VIDEO_MIME = {
    ".mp4": "video/mp4",
    ".mov": "video/quicktime",
    ".avi": "video/x-msvideo",
    ".mkv": "video/x-matroska",
    ".webm": "video/webm",
}
FILE_MIME = {
    ".pdf": "application/pdf",
    ".txt": "text/plain",
    ".md": "text/markdown",
    ".csv": "text/csv",
    ".json": "application/json",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    ".pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
}

DETAIL_PROMPTS = {
    "brief": "请用一两句话简要概括内容，直接给出结论，不要展开。",
    "standard": "请详细描述内容：识别关键信息、主体、文字与上下文，并回答具体问题。",
    "detailed": (
        "请尽可能详细地分析内容：完整提取可见文字（OCR），描述布局结构、"
        "元素位置与相互关系、风格与细节，然后回答具体问题。"
    ),
}
LANGUAGE_PROMPTS = {
    "zh": "请使用简体中文回答。",
    "en": "Answer in English.",
}


class GlmError(Exception):
    """带用户可读信息的调用错误。"""


def get_api_key(explicit: str | None = None) -> str:
    key = explicit or os.environ.get("ZHIPU_API_KEY", "").strip()
    if not key:
        raise GlmError(
            "未配置 ZHIPU_API_KEY。请设置环境变量 ZHIPU_API_KEY，"
            "或启动时传入 --api-key；Key 可在 bigmodel.cn 控制台创建。"
        )
    return key


def is_url(value: str) -> bool:
    return value.lower().startswith(("http://", "https://"))


def to_data_uri(source: str, kind: str) -> str:
    """本地文件转 data URI；source 已是 URL 时原样返回。"""
    if is_url(source):
        return source
    path = os.path.abspath(os.path.expanduser(source))
    if not os.path.isfile(path):
        raise GlmError(f"文件不存在: {path}")
    ext = os.path.splitext(path)[1].lower()
    if kind == "image":
        if ext not in IMAGE_MIME:
            raise GlmError(
                f"不支持的图片格式 {ext}，仅支持: {', '.join(sorted(IMAGE_MIME))}"
            )
        mime = IMAGE_MIME[ext]
        limit = MAX_IMAGE_BYTES
    elif kind == "video":
        mime = VIDEO_MIME.get(ext)
        if not mime:
            raise GlmError(
                f"不支持的视频格式 {ext}，仅支持: {', '.join(sorted(VIDEO_MIME))}"
            )
        limit = MAX_LOCAL_MEDIA_BYTES
    elif kind == "file":
        mime = FILE_MIME.get(ext)
        if not mime:
            raise GlmError(
                f"不支持的文件格式 {ext}，仅支持: {', '.join(sorted(FILE_MIME))}"
            )
        limit = MAX_LOCAL_MEDIA_BYTES
    else:
        raise GlmError(f"未知媒体类型: {kind}")

    size = os.path.getsize(path)
    if size > limit:
        raise GlmError(
            f"本地文件过大（{size / 1024 / 1024:.1f}MB > {limit // 1024 // 1024}MB）。"
            "请改用可公网访问的 URL，或压缩后重试。"
        )
    with open(path, "rb") as fh:
        encoded = base64.b64encode(fh.read()).decode("ascii")
    return f"data:{mime};base64,{encoded}"


def build_prompt(question: str, detail: str, language: str) -> str:
    parts = [DETAIL_PROMPTS.get(detail, DETAIL_PROMPTS["standard"])]
    if language in LANGUAGE_PROMPTS:
        parts.append(LANGUAGE_PROMPTS[language])
    if question and question.strip():
        parts.append(f"问题：{question.strip()}")
    return "\n".join(parts)


def build_content(
    source: str, kind: str, question: str = "", detail: str = "standard",
    language: str = "auto",
) -> list[dict[str, Any]]:
    uri = to_data_uri(source, kind)
    type_key = {
        "image": "image_url",
        "video": "video_url",
        "file": "file_url",
    }[kind]
    return [
        {"type": type_key, type_key: {"url": uri}},
        {"type": "text", "text": build_prompt(question, detail, language)},
    ]


def call_glm(
    messages: list[dict[str, Any]],
    api_key: str,
    thinking: bool = False,
) -> dict[str, Any]:
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    payload: dict[str, Any] = {
        "model": MODEL,
        "messages": messages,
        "stream": False,
    }
    if thinking:
        payload["thinking"] = {"type": "enabled"}

    last_error: str | None = None
    for attempt in range(MAX_RETRIES):
        try:
            resp = requests.post(
                API_URL, headers=headers, json=payload, timeout=REQUEST_TIMEOUT
            )
        except requests.RequestException as exc:
            last_error = f"网络请求失败: {exc}"
            if attempt < MAX_RETRIES - 1:
                time.sleep(2 ** attempt)
                continue
            raise GlmError(last_error) from exc

        if resp.status_code == 200:
            return resp.json()
        if resp.status_code == 429 and attempt < MAX_RETRIES - 1:
            time.sleep(2 ** attempt * 2)
            continue
        try:
            body = resp.json()
            message = body.get("error", {}).get("message", resp.text)
        except ValueError:
            message = resp.text
        last_error = f"HTTP {resp.status_code}: {message}"
        break
    raise GlmError(last_error or "请求失败")


def extract_text(data: dict[str, Any]) -> dict[str, Any]:
    try:
        message = data["choices"][0]["message"]
    except (KeyError, IndexError) as exc:
        raise GlmError(
            f"响应格式异常: {json.dumps(data, ensure_ascii=False)[:500]}"
        ) from exc
    content = (message.get("content") or "").strip()
    reasoning = (message.get("reasoning_content") or "").strip()
    usage = data.get("usage", {})
    return {
        "text": content,
        "reasoning": reasoning,
        "model": data.get("model", MODEL),
        "usage": {
            "prompt_tokens": usage.get("prompt_tokens"),
            "completion_tokens": usage.get("completion_tokens"),
            "total_tokens": usage.get("total_tokens"),
        },
    }


def analyze(
    source: str,
    kind: str,
    question: str = "",
    detail: str = "standard",
    thinking: bool = False,
    language: str = "auto",
    api_key: str | None = None,
) -> dict[str, Any]:
    """统一入口：source 为本地路径或 URL，kind 为 image/video/file。"""
    key = get_api_key(api_key)
    messages = [{"role": "user", "content": build_content(source, kind, question, detail, language)}]
    data = call_glm(messages, key, thinking=thinking)
    return extract_text(data)

