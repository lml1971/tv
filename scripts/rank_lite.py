#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""rank_lite.py —— 同频道多线路的统一排序键。

★ 为什么改：
    工作流跑在海外服务器上，首包耗时（细测速）只代表海外网络；用它排序会把
    「海外 20ms、国内打不开」的中转源排到第一条。现在默认关掉测速（见
    settings.txt），排序只剩三个稳定维度：

        (1) 本地优先    settings.txt 里 LOCAL_FIRST=1 时，local_tv.txt 的源排最前
        (2) 清晰度      SORT_HEIGHT=1 时，实测帧高高的在前（没测到的按 0 处理）
        (3) 首包耗时    SORT_SPEED=1 时才参与（默认关闭，等价于保持上游顺序）

    三个维度都关闭时，键完全相同 → 稳定排序 → 原样保留上游/本地文件里的顺序，
    不再因为一次海外测速把好源挤走。

★ 一致性：normalize_tv.py 与 ci_assert.py 用同一个函数、读同一份缓存复算，
    所以 CI 的比较断言不会因为排序规则变化而误报。
"""
import os

import settings  # noqa: F401  确保 settings.txt 已写进 os.environ

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOCAL_FILE = settings.get("LOCAL_TV", "local_tv.txt")
LOCAL_FIRST = settings.flag("LOCAL_FIRST", True)
SORT_HEIGHT = settings.flag("SORT_HEIGHT", False)
SORT_SPEED = settings.flag("SORT_SPEED", False)

_local_urls = None


def _parse_local_urls(text: str) -> set:
    urls = set()
    if "#EXTM3U" in text or "#EXTINF" in text:
        for raw in text.splitlines():
            line = raw.strip()
            if line and not line.startswith("#"):
                urls.add(line)
        return urls
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or line.endswith("#genre#") or "," not in line:
            continue
        urls.add(line.rsplit(",", 1)[1].strip())
    return urls


def local_urls() -> set:
    """local_tv.txt 里的全部地址（只读一次，失败退化为空集合）。"""
    global _local_urls
    if _local_urls is not None:
        return _local_urls
    _local_urls = set()
    path = LOCAL_FILE if os.path.isabs(LOCAL_FILE) else os.path.join(ROOT, LOCAL_FILE)
    try:
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            _local_urls = _parse_local_urls(f.read())
    except OSError:
        pass
    return _local_urls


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
