# -*- coding: utf-8 -*-
"""从一条链接推断「同类节目」的命名模板。

支持三类常见源：
    · 频道名写法：/live/G_CCTV-1-HQ.m3u8
    · 数字 ID 写法：/tsfile/live/1005_1.m3u8、/play/98347.m3u8
    · 通用文件名 + 数字目录：/hls/1/index.m3u8、/newlive/live/hls/1/live.m3u8
"""

import re
from urllib.parse import urlsplit, urlunsplit

_EXT = re.compile(r"\.(m3u8|m3u|txt)$", re.IGNORECASE)
_QUALITY_SUFFIX = re.compile(
    r"[._\-](HQ|HD|SD|FHD|UHD|4K|8K|IPV6|IPV4|1080P|1080I|720P|576P|M3U8)$",
    re.IGNORECASE,
)
_UNDERSCORE_PREFIX = re.compile(r"^([A-Za-z]{1,5}_)")
_KNOWN_CORE_RE = re.compile(r"(CCTV[._\-]?\d{1,2}\+?)", re.IGNORECASE)
_DIGITS_RE = re.compile(r"\d+")

GENERIC_STEMS = {
    "index", "live", "main", "playlist", "play", "stream", "tv", "hls",
    "chunklist", "mono", "media", "video", "source", "default", "out",
    "output", "now", "current", "manifest", "master", "prog_index", "time",
    "timeshift", "channels", "channel", "list", "vod", "m3u8",
}
GENERIC_RE = re.compile(
    r"^(index|live|main|playlist|play|stream|mono|chunklist|hls|media|video)"
    r"[._\-]?\d*$", re.IGNORECASE)


class Template(object):
    """pattern 里用 {name} 占位；kind=name 按频道名猜，kind=number 按数字 ID 猜。"""

    def __init__(self, pattern, seed_key, prefix, core, suffix, host,
                 kind="name"):
        self.pattern = pattern
        self.seed_key = seed_key
        self.prefix = prefix
        self.core = core
        self.suffix = suffix
        self.host = host
        self.kind = kind

    def url_of(self, key):
        return self.pattern.replace("{name}", key)

    @property
    def server(self):
        """同一台服务器（协议 + 主机 + 目录）视为一组，便于合并候选。"""
        parts = urlsplit(self.pattern)
        folder = parts.path.rsplit("/", 1)[0] if "/" in parts.path else ""
        folder = folder.replace("{name}", "")
        # 不区分 http/https，同一台机器的同一目录算一组
        return "//%s%s" % (parts.netloc, folder)

    def numeric_core(self, key):
        """从拼出的数字 key 反推频道数字（用于命名）。"""
        start = len(self.prefix)
        end = len(key) - len(self.suffix) if self.suffix else len(key)
        return key[start:end] or self.core

    def __repr__(self):
        return ("Template(pattern=%r, seed=%r, pre=%r, core=%r, suf=%r, kind=%r)"
                % (self.pattern, self.seed_key, self.prefix, self.core,
                   self.suffix, self.kind))


def infer(url, known_cores):
    """把单条链接拆成模板 + 前缀/频道核心/后缀。"""
    raw = (url or "").strip().strip('"').strip("'")
    if not raw:
        raise ValueError("链接为空")
    if "://" not in raw:
        raw = "http://" + raw
    parts = urlsplit(raw)
    if parts.scheme not in ("http", "https"):
        raise ValueError("只支持 http/https 直播链接")
    path = parts.path
    lowered = path.lower()
    if "/rtp/" in lowered or "/udp/" in lowered or "/rtsp/" in lowered:
        raise ValueError("组播 / 单播代理源不支持盲猜，请换 m3u8 链接")
    if not path or path.endswith("/"):
        raise ValueError("链接里没有频道文件名")

    filename = path.rsplit("/", 1)[-1]
    key = _EXT.sub("", filename)
    if not key:
        raise ValueError("无法从链接中解析出频道标识：%s" % url)
    if filename.lower().endswith((".mp4", ".flv", ".mkv", ".avi")):
        raise ValueError("不是 HLS 直播链接，无法盲猜")

    # 通用文件名：真正的频道号通常在上一级数字目录里
    if _is_generic(key):
        hit = _numeric_segment(path.split("/"))
        if hit is None:
            raise ValueError("通用文件名 %r 附近没有可推测的频道号" % filename)
        index, token = hit
        segments = path.split("/")
        segments[index] = "{name}"
        pattern = urlunsplit((parts.scheme, parts.netloc, "/".join(segments),
                              parts.query, ""))
        return Template(pattern, token, "", token, "", parts.netloc,
                        kind="number")

    # 纯数字 / 数字带固定后缀：/1005_1.m3u8、/20261201111516_00001.m3u8
    if not re.search(r"[A-Za-z]", key) and _DIGITS_RE.search(key):
        picked = _pick_numeric_token(key)
        if picked is not None:
            prefix, core, suffix = picked
            pattern = _build_pattern(parts, key)
            return Template(pattern, key, prefix, core, suffix, parts.netloc,
                            kind="number")

    # 频道名写法
    prefix, core, suffix = split_core(key, known_cores)
    pattern = _build_pattern(parts, key)
    return Template(pattern, key, prefix, core, suffix, parts.netloc,
                    kind="name")


def split_core(key, known_cores):
    """优先用字典里的已知频道名定位核心，否则按常见前后缀规则兜底。"""
    upper = key.upper()
    best = None
    for core in sorted(known_cores, key=len, reverse=True):
        idx = upper.find(core.upper())
        if idx < 0:
            continue
        if best is None or len(core) > len(best[1]):
            best = (idx, core, key[idx:idx + len(core)])
    if best is not None:
        idx, _, matched = best
        return key[:idx], matched, key[idx + len(matched):]

    # cctv1 / CCTV1 这类字典里没有连字符的写法
    match = _KNOWN_CORE_RE.search(key)
    if match:
        idx = match.start()
        return key[:idx], match.group(0), key[match.end():]

    prefix = ""
    suffix = ""
    match = _UNDERSCORE_PREFIX.match(key)
    if match and len(key) > len(match.group(1)):
        prefix = match.group(1)
        rest = key[len(prefix):]
    else:
        rest = key
    match = _QUALITY_SUFFIX.search(rest)
    if match and match.start() > 0:
        suffix = rest[match.start():]
        rest = rest[:match.start()]
    return prefix, rest, suffix


def _build_pattern(parts, key):
    new_path = parts.path.replace(key, "{name}")
    return urlunsplit((parts.scheme, parts.netloc, new_path, parts.query, ""))


def _is_generic(key):
    lowered = key.lower()
    return lowered in GENERIC_STEMS or bool(GENERIC_RE.match(lowered))


def _numeric_segment(segments):
    """从文件名往左找最近的纯数字目录。"""
    for index in range(len(segments) - 2, 0, -1):
        segment = segments[index]
        if re.fullmatch(r"\d{1,6}", segment):
            return index, segment
    return None


def _pick_numeric_token(key):
    """在 1005_1 / 20261201111516_00001 里挑出真正代表频道的数字段。"""
    groups = list(_DIGITS_RE.finditer(key))
    if not groups:
        return None
    first = groups[0]
    last = groups[-1]
    first_width = first.end() - first.start()
    last_width = last.end() - last.start()
    if len(groups) > 1 and first_width >= 10 and last_width >= 3:
        # 长串是时间戳，最后一段才是频道序号
        chosen = last
    else:
        # 1005_1 这种：前一段是频道号，后面是流序号
        chosen = first
    return key[:chosen.start()], chosen.group(0), key[chosen.end():]
