# -*- coding: utf-8 -*-
"""从一条链接推断「同类节目」的命名模板。"""

import re
from urllib.parse import urlsplit, urlunsplit

_QUALITY_SUFFIX = re.compile(
    r"[\-_](HQ|HD|SD|FHD|UHD|4K|8K|IPV6|IPV4|M3U8)$", re.IGNORECASE
)
_UNDERSCORE_PREFIX = re.compile(r"^([A-Za-z]{1,4}_)")
_EXT = re.compile(r"\.(m3u8|m3u|txt)$", re.IGNORECASE)


class Template(object):
    """pattern 里用 {name} 占位；prefix/core/suffix 是频道标识的拆解结果。"""

    def __init__(self, pattern, seed_key, prefix, core, suffix, host):
        self.pattern = pattern
        self.seed_key = seed_key
        self.prefix = prefix
        self.core = core
        self.suffix = suffix
        self.host = host

    def url_of(self, key):
        return self.pattern.replace("{name}", key)

    @property
    def server(self):
        """同一台服务器（协议 + 主机 + 目录）视为一组，便于合并候选。"""
        parts = urlsplit(self.pattern)
        folder = parts.path.rsplit("/", 1)[0] if "/" in parts.path else ""
        return "%s://%s%s" % (parts.scheme, parts.netloc, folder)

    def __repr__(self):
        return "Template(pattern=%r, seed=%r, pre=%r, core=%r, suf=%r)" % (
            self.pattern,
            self.seed_key,
            self.prefix,
            self.core,
            self.suffix,
        )


def infer(url, known_cores):
    """把单条链接拆成模板 + 前缀/频道核心/后缀。"""
    raw = (url or "").strip().strip('"').strip("'")
    if not raw:
        raise ValueError("链接为空")
    if "://" not in raw:
        raw = "http://" + raw
    parts = urlsplit(raw)
    path = parts.path
    filename = path.rsplit("/", 1)[-1]
    key = _EXT.sub("", filename)
    if not key or "/" in key:
        raise ValueError("无法从链接中解析出频道标识：%s" % url)
    if key not in path:
        raise ValueError("频道标识未出现在路径中：%s" % key)
    pattern = urlunsplit(
        (parts.scheme, parts.netloc, path.replace(key, "{name}"), parts.query, "")
    )
    prefix, core, suffix = split_core(key, known_cores)
    return Template(pattern, key, prefix, core, suffix, parts.netloc)


def split_core(key, known_cores):
    """优先用字典里的已知频道名定位核心，否则按常见前后缀规则兜底。"""
    upper = key.upper()
    best = None
    for core in sorted(known_cores, key=len, reverse=True):
        idx = upper.find(core.upper())
        if idx < 0:
            continue
        # 允许命中在中间，但要求前后边界不是字母数字（避免 CCTV-1 命中 CCTV-10）
        if best is None or len(core) > len(best[1]):
            best = (idx, core, key[idx:idx + len(core)])
    if best is not None:
        idx, _, matched = best
        return key[:idx], matched, key[idx + len(matched):]

    prefix = ""
    suffix = ""
    m = _UNDERSCORE_PREFIX.match(key)
    if m and len(key) > len(m.group(1)):
        prefix = m.group(1)
        rest = key[len(prefix):]
    else:
        rest = key
    m = _QUALITY_SUFFIX.search(rest)
    if m and m.start() > 0:
        suffix = rest[m.start():]
        rest = rest[:m.start()]
    return prefix, rest, suffix
