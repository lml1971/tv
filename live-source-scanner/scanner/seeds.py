# -*- coding: utf-8 -*-
"""节目源导入：从粘贴文本、txt / m3u 播放列表里提取种子链接。"""

import re
from urllib.parse import urlsplit

_URL_RE = re.compile(r"(?:https?|rtsp|rtmp)://[^\s,\"'<>$，]+", re.IGNORECASE)
_BARE_RE = re.compile(
    r"[A-Za-z0-9][A-Za-z0-9.\-]*(?::\d+)?/[^\s,\"'<>$，]+"
    r"\.(?:m3u8|m3u|txt)(?:\?[^\s,\"'<>$，]*)?",
    re.IGNORECASE,
)


def clean_url(url):
    text = (url or "").strip().strip('"').strip("'")
    # TVBox 常用 url$线路备注 的写法，备注不属于地址
    text = text.split("$", 1)[0]
    return text.rstrip(",;，；。)")


def extract_urls(text):
    """按出现顺序提取链接，自动去重；支持带协议和省略 http:// 的写法。"""
    found = []
    seen = set()
    for line in (text or "").splitlines():
        raw = line.strip().lstrip("\ufeff")
        if not raw or raw.startswith("#"):
            continue
        matches = _URL_RE.findall(raw)
        if not matches:
            for bare in _BARE_RE.findall(raw):
                matches.append("http://" + bare.lstrip("/"))
        for url in matches:
            url = clean_url(url)
            if not url or url in seen:
                continue
            if not urlsplit(url).netloc:
                continue
            seen.add(url)
            found.append(url)
    return found


def read_text_file(path):
    with open(path, "rb") as fp:
        data = fp.read()
    for encoding in ("utf-8-sig", "gb18030", "utf-16"):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", "ignore")
