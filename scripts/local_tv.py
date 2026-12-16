#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""local_tv.py —— 解析仓库根目录 local_tv.txt（本地实测节目）。

支持两种写法：
    1. 不分组：直接一行一个「频道名,地址」，全部归入「未分组频道」；
    2. 分组：先写「分组名,#genre#」作组头，再写「频道名,地址」。

分组规则（按约定）：
    · 组头是标准分组（央视频道 / 卫视频道 / …，即模板里有规则）→ 条目照常
      参与语义重新分组，最终回到它该在的标准组；
    · 组头不在模板规则里（含「未分组」「未分组频道」）→ 原样保留这个分组，
      整组输出在标准分组之后，不再重分类。

另外：本地节目只参与分组，不参与内容校验、抓流、清晰度门槛或测速。
"""
import os

import settings
from canonical import canonical_name
from grouping_common import (
    UNGROUPED, VALID_SCHEMES, looks_like_m3u, parse_txt_groups, parse_m3u_groups,
)
from output import CANONICAL_GROUPS, classify_channel

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UNGROUPED_CHANNEL = "未分组频道"   # 不分组 / 无规则且无法归类的本地节目统一落这里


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
    """返回 (条目 [(组名, 频道名, 地址)], 强制分组 {url: 组名}, 统计信息 dict)。

    强制分组里的 URL 在产物中固定落在该组，不再参与语义归类。
    """
    text = _read()
    if text is None:
        return [], {}, {"exists": False, "items": 0, "kept": 0, "regroup": 0,
                        "groups": []}

    items, forced = [], {}
    kept, regroup, dropped = 0, 0, 0
    for g, nm, u in _parse(text):
        if not nm or not u or not u.startswith(VALID_SCHEMES):
            dropped += 1
            continue
        if g in CANONICAL_GROUPS and classify_channel(canonical_name(nm, g), g):
            items.append((g, nm, u))        # 模板里有规则 → 交给重新分组
            regroup += 1
            continue
        group = UNGROUPED_CHANNEL if (g == UNGROUPED or g in CANONICAL_GROUPS) else g
        items.append((group, nm, u))        # 模板里没有规则 → 原样保留分组
        forced[u] = group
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
    """本地文件里会被「原样保留」的分组名（供 CI 断言放行这些分组）。"""
    _, _, stats = load()
    if not stats.get("exists"):
        return set()
    return {g for g in stats.get("groups", [])
            if g == UNGROUPED_CHANNEL or g not in CANONICAL_GROUPS}


if __name__ == "__main__":
    items, forced, stats = load()
    print(f"本地节目 {path()}: {stats}")
    for g, nm, u in items[:20]:
        print(f"  [{g}] {nm} -> {u}")
