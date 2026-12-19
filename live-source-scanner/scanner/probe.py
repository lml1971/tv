# -*- coding: utf-8 -*-
"""验活：只有清单里真的有可下载分片，才算「活」。"""

import re
import socket
import urllib.error
import urllib.request
from urllib.parse import urljoin

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
)

_SEG = re.compile(r"\.(ts|m4s|mp4|aac|flv)(\?|&|$)", re.IGNORECASE)


class ProbeResult(object):
    __slots__ = ("alive", "segments", "seg_bytes", "detail")

    def __init__(self, alive=False, segments=0, seg_bytes=0, detail=""):
        self.alive = alive
        self.segments = segments
        self.seg_bytes = seg_bytes
        self.detail = detail

    def __repr__(self):
        return "ProbeResult(%s, seg=%s, bytes=%s, %s)" % (
            self.alive, self.segments, self.seg_bytes, self.detail)


def _fetch(url, timeout, headers, limit=131072):
    req = urllib.request.Request(url, headers=headers, method="GET")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        body = resp.read(limit)
        return body, resp.headers.get("Content-Length")


def _error_text(exc):
    if isinstance(exc, urllib.error.HTTPError):
        return "HTTP %s" % exc.code
    if isinstance(exc, socket.timeout):
        return "超时"
    if isinstance(exc, urllib.error.URLError):
        reason = getattr(exc, "reason", exc)
        if isinstance(reason, socket.timeout):
            return "超时"
        return "连接失败"
    return "请求异常"


def check_live(url, timeout=8.0, deep=True, headers=None, _depth=0):
    """deep=True 时额外下载最后一个分片，避免「空清单/占位清单」误判为活。"""
    hdrs = {"User-Agent": USER_AGENT, "Accept": "*/*"}
    if headers:
        hdrs.update(headers)
    try:
        body, _ = _fetch(url, timeout, hdrs)
    except Exception as exc:  # noqa: BLE001 - 网络异常统一转为结果
        return ProbeResult(False, 0, 0, _error_text(exc))

    text = body.decode("utf-8", "ignore")
    if "#EXTM3U" not in text:
        return ProbeResult(False, 0, 0, "响应不是 m3u8")

    lines = [line.strip() for line in text.splitlines() if line.strip()]

    # 主清单：跟一层子清单
    if any(line.startswith("#EXT-X-STREAM-INF") for line in lines):
        if _depth >= 1:
            return ProbeResult(False, 0, 0, "主清单层级过深")
        idx = next(i for i, line in enumerate(lines)
                   if line.startswith("#EXT-X-STREAM-INF"))
        variant = next((line for line in lines[idx + 1:] if not line.startswith("#")), None)
        if not variant:
            return ProbeResult(False, 0, 0, "主清单无子流")
        return check_live(urljoin(url, variant), timeout, deep, headers, _depth + 1)

    segments = [line for line in lines if not line.startswith("#")]
    seg_lines = [line for line in segments if _SEG.search(line)]
    if not seg_lines:
        return ProbeResult(False, len(segments), 0, "空清单（无分片）")

    if not deep:
        return ProbeResult(True, len(seg_lines), 0, "OK")

    seg_url = urljoin(url, seg_lines[-1])
    try:
        seg_body, seg_len = _fetch(seg_url, timeout, hdrs, limit=65536)
    except Exception as exc:  # noqa: BLE001
        return ProbeResult(False, len(seg_lines), 0, "分片%s" % _error_text(exc))

    size = len(seg_body)
    if seg_len and str(seg_len).isdigit():
        size = max(size, int(seg_len))
    if size < 1024:
        return ProbeResult(False, len(seg_lines), size, "分片过小")
    return ProbeResult(True, len(seg_lines), size, "OK")
