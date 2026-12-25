#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""local_tv.py —— 解析仓库根目录 local_tv.txt（本地实测节目）。

支持两种写法：
    1. 不分组：直接一行一个「频道名,地址」，与远程聚合源统一参与分组 / 排序；
    2. 分组：先写「分组名,#genre#」作组头，再写「频道名,地址」。

分组规则（按约定）：
    · 仅「4K频道」「银河 / 银河gitv」保留独立本地组与文件内线路顺序。
    · 其它已分组和未分组本地节目都重新参与统一语义分组；不能可靠归类的舍弃。
    · 所有本地节目仍免联网校验和测速，同频道本地线路保持文件内相对顺序。

另外：本地节目只参与分组，不参与内容校验、抓流、清晰度门槛或测速；
同一地址重复出现在本地文件时，只保留首次出现的那条的组名与顺序。
"""
import os
import unicodedata

import settings
from grouping_common import (
    UNGROUPED, VALID_SCHEMES, looks_like_m3u, parse_txt_groups, parse_m3u_groups,
)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def path() -> str:
    configured = settings.get("LOCAL_TV", "local_tv.txt")
    return configured if os.path.isabs(configured) else os.path.join(ROOT, configured)


def _parse(text: str):
    return parse_m3u_groups(text) if looks_like_m3u(text) else parse_txt_groups(text)


def _read():
    p = path()
    if not p or not os.path.exists(p):
        return None
    try:
        with open(p, "r", encoding="utf-8", errors="ignore") as f:
            return f.read()
    except OSError:
        return None


def _is_preserved_group(name: str) -> bool:
    normalized = unicodedata.normalize("NFKC", name or "").casefold()
    key = "".join(ch for ch in normalized if ch.isalnum())
    return key in {"4k", "4k频道", "银河", "银河gitv"}


def load():
    """返回 (条目 [(组名, 频道名, 地址)], 保留分组 {url: 组名}, 统计信息 dict)。

    保留分组只包含 4K / 银河：产物中固定落在对应独立组，同频道内保持
    文件内相对顺序。其它本地条目无论是否有组头，都参与统一语义归类；
    本地节目始终不参与线路速度排序。
    """
    text = _read()
    if text is None:
        return [], {}, {"exists": False, "items": 0, "kept": 0, "regroup": 0,
                        "dropped": 0, "groups": []}

    items, forced = [], {}
    kept, regroup, dropped = 0, 0, 0
    seen = set()
    for g, nm, u in _parse(text):
        if not nm or not u or not u.startswith(VALID_SCHEMES):
            dropped += 1
            continue
        if u in seen:                       # 同址重复：保留首次出现的组名与顺序
            dropped += 1
            continue
        seen.add(u)
        items.append((g, nm, u))
        if g == UNGROUPED or not _is_preserved_group(g):
            regroup += 1                    # 普通本地组也重新参与统一分组
        else:
            forced[u] = g                   # 仅 4K / 银河保留独立本地组
            kept += 1

    stats = {
        "exists": True,
        "items": len(items),
        "kept": kept,
        "regroup": regroup,
        "dropped": dropped,
        "groups": sorted({g for g, _, _ in items}),
    }
    return items, forced, stats


if __name__ == "__main__":
    items, forced, stats = load()
    print(f"本地节目 {path()}: {stats}")
    for g, nm, u in items[:20]:
        print(f"  [{g}] {nm} -> {u}")
