# -*- coding: utf-8 -*-
"""用字典 + 前后缀组合，穷举同一套 CDN 下可能存在的频道。"""

import re

from . import names

DIGIT_NEIGHBOR_RANGE = 12
MAX_CANDIDATES = 3000
QUALITY_SUFFIXES = ["", "-HQ", "-HD", "-FHD", "-SD", "-4K"]


def _core_variants(core, lower_style=False):
    """同一频道的不同写法：CCTV-1 / CCTV1 / CCTV_1。"""
    out = [core]
    up = core.upper()
    if up.startswith("CCTV-"):
        num = core[5:]
        out.append("CCTV" + num)
        out.append("CCTV_" + num)
    elif up.startswith("CCTV") and len(core) > 4 and core[4] not in "-_":
        num = core[4:]
        out.append("CCTV-" + num)
        out.append("CCTV_" + num)
    if lower_style:
        out.append(core.lower())
    seen = set()
    res = []
    for item in out:
        if item and item not in seen:
            seen.add(item)
            res.append(item)
    return res


def build_candidates(tpl, extended=False, cores=None):
    """返回 [(key, url, core)]，已按出现顺序去重。"""
    cores = cores or names.all_cores()
    lower_style = any(c.islower() for c in tpl.core)

    prefixes = [tpl.prefix]
    if lower_style and tpl.prefix:
        prefixes.append(tpl.prefix.lower())
    if extended and not tpl.prefix:
        # 种子本身没带包装时，补上同类 CDN 常见前缀
        for pre in ("G_", "TV_", ""):
            if pre not in prefixes:
                prefixes.append(pre)

    suffixes = [tpl.suffix]
    if tpl.suffix:
        # 同一套源里常混用「带画质后缀」和「不带后缀」两种写法
        suffixes.append("")
    if extended:
        suffixes = []
        for suf in [tpl.suffix] + QUALITY_SUFFIXES:
            if suf not in suffixes:
                suffixes.append(suf)
        if lower_style:
            suffixes.extend([s.lower() for s in list(suffixes)])

    keys = []
    seen = set()

    def add(key):
        if key and key not in seen:
            seen.add(key)
            keys.append(key)

    add(tpl.seed_key)

    # 后缀放外层：候选被截断时，优先保留种子后缀那一批（命中率最高）
    for suf in suffixes:
        for core in cores:
            for pre in prefixes:
                for core_v in _core_variants(core, lower_style):
                    add(pre + core_v + suf)
                    if lower_style:
                        add((pre + core_v + suf).lower())
        if len(keys) >= MAX_CANDIDATES:
            break

    # 纯数字标识：尝试相邻频道号
    if re.match(r"^\d+$", tpl.core or ""):
        base = int(tpl.core)
        width = len(tpl.core)
        for delta in range(-DIGIT_NEIGHBOR_RANGE, DIGIT_NEIGHBOR_RANGE + 1):
            num = base + delta
            if num < 0:
                continue
            add(tpl.prefix + str(num).zfill(width) + tpl.suffix)

    keys = keys[:MAX_CANDIDATES]
    return [(k, tpl.url_of(k), _core_for(k, tpl, cores)) for k in keys]


def _core_for(key, tpl, cores):
    """从拼出的 key 反推它对应的频道核心（用于命名和分组）。"""
    core = key
    if tpl.prefix and core.startswith(tpl.prefix):
        core = core[len(tpl.prefix):]
    if tpl.suffix and core.endswith(tpl.suffix) and len(core) > len(tpl.suffix):
        core = core[: -len(tpl.suffix)]
    upper = core.upper()
    for known in sorted(cores, key=len, reverse=True):
        if upper.endswith(known.upper()):
            return core[-len(known):]
    return core
