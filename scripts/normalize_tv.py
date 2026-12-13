#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""normalize_tv.py —— tv.txt / tv.m3u 最后一道关卡：归一 / 去重 / 排序 / 校验 / 双格式产出。

本版（不重新分组模式）：
    1. 频道名归一（canonical）+ 清晰度标签折叠 + 跨组 URL 去重。
    2. 分组归类 / 组内排序 / 组间排队全部委托 output.build_groups（唯一实现），
       与 aggregate.py 走完全相同的分组语义，杜绝两处逻辑漂移。
    3. 茂哥TV 强制置顶（条目顺序由 mgou_tv.txt 人工维护，不排序、不改名）。
    4. 同步产出 tv.txt 与 tv.m3u（组名、条目、顺序完全一致）。

★ 与 aggregate 的分工：aggregate 负责「抓取 + 剔除 + 门槛」后写出初版；
  normalize 负责「对产物再归一 / 折叠 / 去重」并复用同一套 build_groups 收口。
"""
import os
import sys

from canonical import canonical_name, split_clarity
from output import write_txt, write_m3u, build_groups
from speed_test_lite import cached_results
from grouping_common import (
    VALID_SCHEMES, DIRTY_NAME_MARKERS, MGOU_GROUP, UNGROUPED,
    is_genre_line, clean_group_name,
)

OUTPUT = "tv.txt"

# 顺序由人工维护、规范化阶段不得重排 / 不得改名的分组
KEEP_ORDER_GROUPS = (MGOU_GROUP,)


def _parse_normalized(path: str):
    """解析 tv.txt → (已归一的扁平条目 [(组名, 频道名, 地址)], 丢弃条数)。

    · 非茂哥TV 组的频道名先做 canonical 归一（去重前归一，否则 CCTV-1 与
      CCTV-1 综合 是两条 key，永远合并不掉）。
    · 统计并跳过脏行 / 非法地址行。
    """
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
            name = canonical_name(name)
        items.append((current, name, url))
    return items, dropped


def _fold_clarity_labels(items):
    """清晰度标签折叠：带 (1080p) 的频道若存在同名裸频道，则折回裸名。

    返回 (折叠后条目, 折叠条数)。仅作用于非茂哥TV 组。
    """
    bare = {nm for g, nm, _ in items
            if g not in KEEP_ORDER_GROUPS and not split_clarity(nm)[1]}
    folded = 0
    out = []
    for g, nm, url in items:
        if g not in KEEP_ORDER_GROUPS and split_clarity(nm)[1]:
            base = canonical_name(nm)
            if base in bare and base != nm:
                folded += 1
                nm = base
        out.append((g, nm, url))
    return out, folded


def _mgou_order():
    """mgou_tv.txt 中的置顶节目名顺序；读取失败返回空。"""
    try:
        from grouping_common import parse_txt_groups
        txt = open(MGOU_FILE, encoding='utf-8', errors='ignore').read()
        return [nm for g, nm, _ in parse_txt_groups(txt) if g == MGOU_GROUP]
    except Exception:
        return []


def _dedup_keep_first(items, dropped):
    """跨组按 URL 去重，保留首次出现（同 URL 重复出现计入 dropped）。"""
    seen, out = set(), []
    for g, nm, url in items:
        if url in seen:
            dropped += 1
            continue
        seen.add(url)
        out.append((g, nm, url))
    return out, dropped


def build(path: str = OUTPUT):
    if not os.path.exists(path):
        print(f"[FATAL] 未找到 {path}，请先运行 aggregate.py", file=sys.stderr)
        sys.exit(1)

    items, dropped = _parse_normalized(path)
    items, folded = _fold_clarity_labels(items)

    # ★ 分组归类 + 组内去重 + 排序 + 组间排队：与 aggregate 共用 build_groups
    speed_results = {}
    try:
        speed_results = cached_results([(nm, url) for _, nm, url in items])
    except Exception:
        speed_results = {}

    # 茂哥TV 置顶条目只取「置顶区（首个茂哥TV 分组）」，顺序人工维护、不排序。
    # ★ 按区域切分而非按组名：上游若带同名「茂哥TV」组，renumber 后落入普通区，
    #   不会被误并入置顶区（与 aggregate 的 drop_reserved_group 口径一致）。
    first = next((i for i, (g, _, _) in enumerate(items) if g == MGOU_GROUP), len(items))
    # 只认首个茂哥TV 分组，且仅取与 mgou_tv.txt 同名的条目（按人工顺序），
    # 上游多出的同名组条目留在普通区，避免混入置顶区打乱顺序。
    want = _mgou_order()
    mgou_items = [(nm, url) for nm in want
                  for g, n2, url in items[:first]
                  if g == MGOU_GROUP and n2 == nm][:len(want)] or [
        (nm, url) for g, nm, url in items[:first] if g == MGOU_GROUP]
    deduped, dropped = _dedup_keep_first(items[first:], dropped)

    groups = build_groups(deduped, mgou_items=mgou_items,
                          speed_results=speed_results, sort=True)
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
    print(f"[DONE] {path} + {m3u_path}: {genres} 分组, {items_n} 条（丢弃 {dropped}）")


if __name__ == "__main__":
    normalize()
