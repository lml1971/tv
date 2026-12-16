#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""rank_lite.py —— 同频道多线路的统一排序键。

★ 为什么改：
    工作流只让通过网络源严格筛选的结果进入产物。排序使用三个稳定维度：

        (1) 本地优先    settings.txt 里 LOCAL_FIRST=1 时，local_tv.txt 的源排最前
        (2) 清晰度      SORT_HEIGHT=1 时，实测帧高高的在前（没测到的按 0 处理）
        (3) 首包耗时    SORT_SPEED=1 时参与；本地源始终先于网络源

    三个维度都关闭时，键完全相同 → 稳定排序 → 原样保留上游/本地文件里的顺序，
    不再因为一次海外测速把好源挤走。

★ 一致性：normalize_tv.py 与 ci_assert.py 用同一个函数、读同一份缓存复算，
    所以 CI 的比较断言不会因为排序规则变化而误报。
"""
import os

import settings  # noqa: F401  确保 settings.txt 已写进 os.environ
from canonical import canonical_name
from grouping_common import (
    VALID_SCHEMES, looks_like_m3u, parse_m3u_groups, parse_txt_groups,
)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOCAL_FILE = settings.get("LOCAL_TV", "local_tv.txt")
LOCAL_FIRST = settings.flag("LOCAL_FIRST", True)
SORT_HEIGHT = settings.flag("SORT_HEIGHT", False)
SORT_SPEED = settings.flag("SORT_SPEED", False)

_local_entries = None


def local_entries() -> set:
    """本地节目的 (规范频道名, URL)，只读一次，供本地优先去重与排序共用。"""
    global _local_entries
    if _local_entries is not None:
        return _local_entries
    path = LOCAL_FILE if os.path.isabs(LOCAL_FILE) else os.path.join(ROOT, LOCAL_FILE)
    try:
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            text = f.read()
        parsed = parse_m3u_groups(text) if looks_like_m3u(text) else parse_txt_groups(text)
        _local_entries = {(canonical_name(nm, g), u) for g, nm, u in parsed
                          if nm and u.startswith(VALID_SCHEMES)}
    except OSError:
        _local_entries = set()
    return _local_entries


def local_urls() -> set:
    """local_tv.txt 里的全部地址。"""
    return {url for _, url in local_entries()}


def rank_key(url: str, speed_results=None, heights=None) -> tuple:
    """同频道排序键：本地优先 → 清晰度 → 首包耗时（越小越靠前）。"""
    local_rank = 0 if (LOCAL_FIRST and url in local_urls()) else 1

    height_rank = 0
    if SORT_HEIGHT:
        height_rank = -int((heights or {}).get(url) or 0)

    if SORT_SPEED:
        info = (speed_results or {}).get(url)
        if info is None:
            speed_tier, rt = 1, 0.0          # 未测：居中
        elif info.get("ok") and info.get("response_time") is not None:
            speed_tier, rt = 0, float(info["response_time"])
        else:
            speed_tier, rt = 2, 0.0          # 判死：沉底
    else:
        speed_tier, rt = 0, 0.0              # 关闭测速：不参与排序

    return (local_rank, height_rank, speed_tier, rt)
