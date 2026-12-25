#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""local_tv.py —— 解析仓库根目录 local_tv.txt（本地实测节目）。

支持两种写法：
    1. 不分组：直接一行一个「频道名,地址」，与远程聚合源统一参与分组 / 排序；
    2. 分组：先写「分组名,#genre#」作组头，再写「频道名,地址」。

分组规则（按约定）：
    · 已分组（有组头）→ 原样保留该组名与文件内顺序，不参与语义分组 / 排序；
      远程源若归入同名组，一律排在所有原有本地源之后。
    · 未分组（无组头）→ 与远程聚合源统一参与语义分组与排序。

另外：本地节目只参与分组，不参与内容校验、抓流、清晰度门槛或测速；
同一地址重复出现在本地文件时，只保留首次出现的那条的组名与顺序。
"""
import os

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


def load():
    """返回 (条目 [(组名, 频道名, 地址)], 保留分组 {url: 组名}, 统计信息 dict)。

    保留分组里的 URL 是「已分组」的本地源：产物中固定落在该组，保持文件内
    相对顺序，不参与语义归类与组内排序。未分组的条目（组名为「未分组」）
    不在保留分组里，由调用方与远程源一起参与统一分组 / 排序。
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
        if g == UNGROUPED:
            regroup += 1                    # 未分组 → 参与统一分组 / 排序
        else:
            forced[u] = g                   # 已分组 → 原组名、原顺序原样保留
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


def group_names() -> set:
    """本地文件里原样保留的分组名（供 CI 断言放行这些分组）。"""
    items, _, stats = load()
    if not stats.get("exists"):
        return set()
    return {g for g, _, _ in items if g != UNGROUPED}


def preserved_urls() -> set:
    """已分组的本地源地址：保持原组名 / 原顺序，不参与语义分组与组内排序。"""
    _, forced, _ = load()
    return set(forced)


if __name__ == "__main__":
    items, forced, stats = load()
    print(f"本地节目 {path()}: {stats}")
    for g, nm, u in items[:20]:
        print(f"  [{g}] {nm} -> {u}")
