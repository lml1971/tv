#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""normalize_tv.py —— tv.txt / tv.m3u 最终归一、分组、去重与排序。

非置顶条目先做 canonical 归一，再交给 output.build_groups 统一处理：
无法分组的条目舍弃、按 URL 全局去重、同频道按「校验结论 + 归属 + 速度」排序。
茂哥TV 只认 mgou_tv.txt，保留人工顺序；文件缺失时才回退到当前 tv.txt 的置顶条目。
"""
import os
import sys

from canonical import canonical_name, split_clarity
from output import write_txt, write_m3u, build_groups
from speed_test_lite import cached_results
from validate_lite import cached_results as cached_validate
from geo_lite import cached_urls as cached_geo
from probe_resolution import cached_playable
from rank_lite import Ranker
from grouping_common import (
    VALID_SCHEMES, DIRTY_NAME_MARKERS, MGOU_GROUP, UNGROUPED,
    is_genre_line, clean_group_name, parse_txt_groups,
)

OUTPUT = "tv.txt"
MGOU_FILE = "mgou_tv.txt"
KEEP_ORDER_GROUPS = (MGOU_GROUP,)


def _parse_normalized(path: str):
    """解析 tv.txt，返回 (扁平条目, 结构脏行数)；非置顶频道名先归一。"""
    items = []
    dropped = 0
    current = UNGROUPED
    with open(path, encoding="utf-8", errors="ignore") as f:
        lines = f.read().splitlines()
    for line in lines:
        line = line.strip()
        if not line:
            continue
        if is_genre_line(line):
            current = clean_group_name(line)
            continue
        if line.startswith("#") or "," not in line:
            dropped += 1
            continue
        name, _, url = (x.strip() for x in line.partition(","))
        if not name or not url or not url.startswith(VALID_SCHEMES):
            dropped += 1
            continue
        if any(m in name for m in DIRTY_NAME_MARKERS):
            dropped += 1
            continue
        if current not in KEEP_ORDER_GROUPS:
            name = canonical_name(name, current)
        items.append((current, name, url))
    return items, dropped


def _fold_clarity_labels(items):
    """带清晰度标签的频道若已有同名裸频道，则折回裸名。"""
    bare = {nm for g, nm, _ in items
            if g not in KEEP_ORDER_GROUPS and not split_clarity(nm)[1]}
    folded = 0
    out = []
    for g, nm, url in items:
        if g not in KEEP_ORDER_GROUPS and split_clarity(nm)[1]:
            base = canonical_name(nm, g)
            if base in bare and base != nm:
                folded += 1
                nm = base
        out.append((g, nm, url))
    return out, folded


def _load_mgou_items(fallback):
    """置顶区以 mgou_tv.txt 为准；读取失败才使用 tv.txt 中的原顺序。"""
    configured = []
    try:
        if os.path.exists(MGOU_FILE):
            with open(MGOU_FILE, encoding="utf-8", errors="ignore") as f:
                configured = [(nm, url) for g, nm, url in parse_txt_groups(f.read())
                              if g == MGOU_GROUP]
    except OSError:
        configured = []
    return configured or fallback


def build(path: str = OUTPUT):
    if not os.path.exists(path):
        print(f"[FATAL] 未找到 {path}，请先运行 aggregate.py", file=sys.stderr)
        sys.exit(1)

    items, dropped = _parse_normalized(path)
    fallback_mgou = [(nm, url) for g, nm, url in items if g == MGOU_GROUP]
    other = [(g, nm, url) for g, nm, url in items if g != MGOU_GROUP]
    other, folded = _fold_clarity_labels(other)
    mgou_items = _load_mgou_items(fallback_mgou)

    pairs = [(nm, url) for _, nm, url in other]
    urls = [url for _, _, url in other]
    try:
        speed_results = cached_results(pairs)
    except Exception:
        speed_results = {}
    try:
        validate_results = cached_validate(pairs)
    except Exception:
        validate_results = {}
    try:
        geo_results = cached_geo(urls)
    except Exception:
        geo_results = {}
    try:
        playable_results = cached_playable(urls)
    except Exception:
        playable_results = {}
    ranker = Ranker(speed_results, validate_results, geo_results, playable_results)

    # 不在此处提前去重：build_groups 必须先归类，再按 URL 全局去重。
    groups = build_groups(other, mgou_items=mgou_items, sort=True, ranker=ranker)
    if folded:
        print(f"[FIX] 清晰度标签折叠 {folded} 条（与同名裸频道合并）")
    return groups, dropped


def verify(lines):
    for i, raw in enumerate(lines, 1):
        s = raw.strip()
        if not s or is_genre_line(s):
            continue
        if "," not in s:
            print(f"[FAIL] 第 {i} 行无逗号: {s[:120]}")
            return False
        name, url = (x.strip() for x in s.split(",", 1))
        if not name or not url:
            print(f"[FAIL] 第 {i} 行缺名称/地址: {s[:120]}")
            return False
        if not url.startswith(VALID_SCHEMES):
            print(f"[FAIL] 第 {i} 行地址非法: {s[:120]}")
            return False
    return True


def normalize(path: str = OUTPUT):
    groups, dropped = build(path)
    out = []
    for gi, (g, items) in enumerate(groups):
        if gi > 0:
            out.append("")
        out.append(f"{g},#genre#")
        out += [f"{nm},{url}" for nm, url in items]
    if not verify(out):
        print("存在非标准行，未写入", file=sys.stderr)
        sys.exit(1)
    m3u_path = path[:-len(".txt")] + ".m3u" if path.endswith(".txt") else path + ".m3u"
    write_txt(groups, path)
    write_m3u(groups, m3u_path)
    genres = sum(1 for g, items in groups if items)
    items_n = sum(len(items) for _, items in groups)
    print(f"[DONE] {path} + {m3u_path}: {genres} 分组, {items_n} 条（结构脏行 {dropped}）")


if __name__ == "__main__":
    normalize()
