# -*- coding: utf-8 -*-
"""验活与地址探测：跟着 302 找到真实源址，只有清单里真有分片才算「活」。"""

import http.cookiejar
import re
import socket
import ssl
import urllib.error
import urllib.request
from urllib.parse import urljoin, urlsplit

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
)

_SEG = re.compile(r"\.(ts|m4s|mp4|aac|flv)(\?|&|$)", re.IGNORECASE)

# 共用 Cookie，某些 CDN 会先种 Cookie 再 302 到真实地址
_COOKIE_JAR = http.cookiejar.CookieJar()
_OPENER = urllib.request.build_opener(
    urllib.request.HTTPCookieProcessor(_COOKIE_JAR))
_INSECURE_CTX = ssl.create_default_context()
_INSECURE_CTX.check_hostname = False
_INSECURE_CTX.verify_mode = ssl.CERT_NONE
_INSECURE_OPENER = urllib.request.build_opener(
    urllib.request.HTTPCookieProcessor(_COOKIE_JAR),
    urllib.request.HTTPSHandler(context=_INSECURE_CTX))


class ProbeResult(object):
    __slots__ = ("alive", "segments", "seg_bytes", "detail", "final_url")

    def __init__(self, alive=False, segments=0, seg_bytes=0, detail="",
                 final_url=""):
        self.alive = alive
        self.segments = segments
        self.seg_bytes = seg_bytes
        self.detail = detail
        self.final_url = final_url

    def __repr__(self):
        return "ProbeResult(%s, seg=%s, bytes=%s, %s, %s)" % (
            self.alive, self.segments, self.seg_bytes, self.detail,
            self.final_url)


def _headers(headers=None):
    hdrs = {
        "User-Agent": USER_AGENT,
        "Accept": "*/*",
        "Accept-Encoding": "identity",
    }
    if headers:
        hdrs.update(headers)
    return hdrs


def _fetch(url, timeout, headers, limit=131072):
    req = urllib.request.Request(url, headers=headers, method="GET")
    try:
        return _open(req, _OPENER, timeout, limit)
    except urllib.error.URLError as exc:
        reason = getattr(exc, "reason", None)
        if isinstance(reason, ssl.SSLError):
            # 部分自建源证书过期 / 自签名，兜底再试一次
            return _open(req, _INSECURE_OPENER, timeout, limit)
        raise


def _open(req, opener, timeout, limit):
    with opener.open(req, timeout=timeout) as resp:
        body = resp.read(limit)
        return body, resp.headers.get("Content-Length"), resp.geturl()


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


def _is_hls_path(url):
    path = urlsplit(url).path.lower()
    return path.endswith((".m3u8", ".m3u"))


def resolve_final_url(url, timeout=8.0, headers=None, limit=8192):
    """请求种子链接，返回 (真实地址, 是否发生重定向, 错误说明)。

    只有响应确认是 HLS 清单时才采用重定向后的地址，避免把登录页 /
    错误页当成模板。
    """
    hdrs = _headers(headers)
    try:
        body, _length, final = _fetch(url, timeout, hdrs, limit=limit)
    except Exception as exc:  # noqa: BLE001 - 网络异常统一转为结果
        return url, False, _error_text(exc)

    final = final or url
    if b"#EXTM3U" not in body and not _is_hls_path(final):
        return url, False, "响应不是 m3u8"
    return final, final != url, ""


def check_live(url, timeout=8.0, deep=True, headers=None, _depth=0):
    """deep=True 时额外下载最后一个分片，避免「空清单/占位清单」误判为活。"""
    hdrs = _headers(headers)
    try:
        body, _length, final = _fetch(url, timeout, hdrs)
    except Exception as exc:  # noqa: BLE001 - 网络异常统一转为结果
        return ProbeResult(False, 0, 0, _error_text(exc), url)
    final = final or url

    text = body.decode("utf-8", "ignore")
    if "#EXTM3U" not in text:
        return ProbeResult(False, 0, 0, "响应不是 m3u8", final)

    lines = [line.strip() for line in text.splitlines() if line.strip()]

    # 主清单：依次尝试前几个子流，避免第一路 4K 被限速导致误判
    if any(line.startswith("#EXT-X-STREAM-INF") for line in lines):
        if _depth >= 1:
            return ProbeResult(False, 0, 0, "主清单层级过深", final)
        variants = []
        for index, line in enumerate(lines):
            if not line.startswith("#EXT-X-STREAM-INF"):
                continue
            variant = next((item for item in lines[index + 1:]
                            if not item.startswith("#")), None)
            if variant and variant not in variants:
                variants.append(variant)
        if not variants:
            return ProbeResult(False, 0, 0, "主清单无子流", final)
        last = None
        for variant in variants[:3]:
            result = check_live(urljoin(final, variant), timeout, deep, headers,
                                _depth + 1)
            result.final_url = final
            if result.alive:
                return result
            last = result
        return last

    segments = [line for line in lines if not line.startswith("#")]
    seg_lines = [line for line in segments if _SEG.search(line)]
    if not seg_lines:
        return ProbeResult(False, len(segments), 0, "空清单（无分片）", final)

    if not deep:
        return ProbeResult(True, len(seg_lines), 0, "OK", final)

    seg_url = urljoin(final, seg_lines[-1])
    try:
        seg_body, seg_len, _seg_final = _fetch(seg_url, timeout, hdrs, limit=65536)
    except Exception as exc:  # noqa: BLE001
        return ProbeResult(False, len(seg_lines), 0, "分片%s" % _error_text(exc),
                           final)

    size = len(seg_body)
    if seg_len and str(seg_len).isdigit():
        size = max(size, int(seg_len))
    if size < 1024:
        return ProbeResult(False, len(seg_lines), size, "分片过小", final)
    return ProbeResult(True, len(seg_lines), size, "OK", final)
