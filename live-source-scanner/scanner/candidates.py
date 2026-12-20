# -*- coding: utf-8 -*-
"""用字典 + 数字区间 + 前后缀组合，穷举同一套 CDN 下可能存在的频道。"""

import re

from . import names

DIGIT_NEIGHBOR_RANGE = 12
MAX_CANDIDATES = 3000
MAX_NUMERIC_CANDIDATES = 600
QUALITY_SUFFIXES = [
    "", "-HQ", "-HD", "-FHD", "-SD", "-UHD", "-4K", "-8K",
    "-1080P", "-720P", "_HQ", "_HD",
]
PREFIX_CANDIDATES = ["G_", "TV_", "IPTV_", "LIVE_", "HLS_", ""]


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
    if tpl.kind == "number":
        keys = _numeric_keys(tpl, extended)
        return [(key, tpl.url_of(key), tpl.numeric_core(key)) for key in keys]

    cores = cores or names.all_cores()
    lower_style = any(c.islower() for c in tpl.core)

    prefixes = [tpl.prefix]
    if lower_style and tpl.prefix:
        prefixes.append(tpl.prefix.lower())
    if extended and not tpl.prefix:
        # 种子本身没带包装时，补上同类 CDN 常见前缀
        for pre in PREFIX_CANDIDATES:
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


def _numeric_keys(tpl, extended):
    """按数字 ID 猜测：1..200、1005±200、98347±80。"""
    try:
        base = int(tpl.core)
    except (TypeError, ValueError):
        return [tpl.seed_key]
    width = len(tpl.core)

    if width <= 2:
        low = 1
        high = max(200, base + 150)
    elif base < 10000:
        pad = 400 if extended else 200
        low = max(0, base - pad)
        high = base + pad + 100
    else:
        pad = 150 if extended else 80
        low = max(0, base - pad)
        high = base + pad + 40

    keys = []
    seen = set()

    def add(number):
        text = str(number).zfill(width)
        key = tpl.prefix + text + tpl.suffix
        if key not in seen:
            seen.add(key)
            keys.append(key)
        return len(keys) >= MAX_NUMERIC_CANDIDATES

    add(base)
    for number in range(base + 1, high + 1):
        if add(number):
            break
    if len(keys) < MAX_NUMERIC_CANDIDATES:
        for number in range(base - 1, low - 1, -1):
            if add(number):
                break
    return keys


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
