#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ci_assert.py —— tv.txt / tv.m3u 断言（供 GitHub Actions 调用）。

用法：
    python scripts/ci_assert.py [tv.txt]

退出码：
    0 = 通过（或仅有警告）
    1 = 存在阻断级违规

本版断言（标准目录分组模式 —— 普通条目必须命中上传目录或电视台别名白名单）：
    1. 名称唯一形态（阻断）：非茂哥TV 组内不允许残留 canonical 别名写法。
    2. 标准分组与白名单（阻断）：普通组必须标准，且每条仍可被目录规则识别。
    3. URL 唯一（阻断）：tv.txt 全文件不允许重复地址。
    4. 严格测速与顺序（阻断）：网络源必须有合格实测，本地源优先且不参与测速。
    5. 茂哥TV 不变量（阻断）：分组存在、非空、置顶第一、顺序与 mgou_tv.txt 一致。
    6. 双格式一致性（阻断）：tv.m3u 与 tv.txt 的组名 / 条目 / 顺序完全一致。
    7. 环境警告（非阻断）：上游全挂时仅有茂哥TV；CI_STRICT=1 可升级为阻断。
"""
import os
import re
import sys

from collections import OrderedDict

import settings
from canonical import canonical_name
from grouping_common import is_genre_line, clean_group_name, MGOU_GROUP
from output import CANONICAL_GROUPS, classify_channel
from local_tv import group_names as local_group_names
from local_tv import preserved_urls as local_preserved_urls
from speed_test_lite import cached_results
from probe_resolution import cached_heights
from rank_lite import rank_key, local_urls

DEFAULT = "tv.txt"
STRICT = os.environ.get("CI_STRICT", "0").lower() in ("1", "true", "yes")
MGOU_FILE = "mgou_tv.txt"


def warn(msg: str):
    _WARN_MSGS.append(msg)


_WARN_MSGS = []


def _load_txt(path: str):
    """返回 (OrderedDict[group] -> [name...], [(group, name, url)...] 顺序条目)。"""
    if not os.path.exists(path):
        print(f"[FATAL] 未找到 {path}", file=sys.stderr)
        sys.exit(2)
    groups = OrderedDict()
    entries = []
    cur = None
    with open(path, encoding="utf-8", errors="ignore") as f:
        lines = f.read().splitlines()
    for raw in lines:
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if is_genre_line(line):
            cur = clean_group_name(line)
            groups.setdefault(cur, [])
            continue
        if "," not in line:
            continue
        nm, url = (x.strip() for x in line.split(",", 1))
        if cur:
            groups[cur].append(nm)
            entries.append((cur, nm, url))
    return groups, entries


def _load_m3u(path: str):
    """解析 m3u 为 [(group, name, url)...]（与 write_m3u 的写出格式对应）。"""
    entries = []
    cur_group, pending = "", None
    with open(path, encoding="utf-8", errors="ignore") as f:
        lines = f.read().splitlines()
    for raw in lines:
        line = raw.strip()
        if not line:
            continue
        if line.startswith("#EXTINF"):
            m = re.search(r"""group-title\s*=\s*["']([^"']*)["']""", line, re.I)
            cur_group = m.group(1) if m else ""
            pending = line.partition(",")[2].strip()
        elif line.startswith("#"):
            continue
        elif pending is not None:
            entries.append((cur_group, pending, line))
            pending = None
    return entries


def _load_mgou_names():
    """受版本控制的置顶节目名（顺序即展示顺序）。"""
    if not os.path.exists(MGOU_FILE):
        return []
    names, started = [], False
    with open(MGOU_FILE, encoding="utf-8", errors="ignore") as f:
        lines = f.read().splitlines()
    for raw in lines:
        line = raw.strip()
        if not line:
            continue
        if is_genre_line(line):
            started = clean_group_name(line) == MGOU_GROUP
            continue
        if started and "," in line:
            names.append(line.split(",", 1)[0].strip())
    return names


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else DEFAULT
    groups, entries = _load_txt(path)
    failures = []

    # 1. 名称唯一形态（阻断级）：产物里不允许残留任何别名写法
    alias_left = []
    for g, names in groups.items():
        if g == MGOU_GROUP:
            continue  # 人工维护，豁免改名
        for nm in names:
            if canonical_name(nm, g) != nm:
                alias_left.append(f"{g}: {nm} -> {canonical_name(nm, g)}")
    if alias_left:
        shown = alias_left[:20]
        failures.append("[名称规范] 仍存在未归一的别名写法"
                        f"（共 {len(alias_left)} 处，示例：{'；'.join(shown)}）")

    # 2. 标准分组（阻断级）：不允许未分组、其他或任意上游组名漏进产物；
    #    例外是 local_tv.txt 里的分组（原样保留），以及其中已分组本地源
    #    不属于该组语义频道名的情况（约定不参与语义归类）。
    extra_groups = local_group_names()
    local_kept = local_preserved_urls()
    invalid_groups = [g for g in groups
                      if g != MGOU_GROUP and g not in CANONICAL_GROUPS
                      and g not in extra_groups]
    if invalid_groups:
        failures.append(f"[分组] 存在非标准分组：{'、'.join(invalid_groups[:20])}")
    invalid_entries = [(g, nm) for g, nm, url in entries
                       if g != MGOU_GROUP and g not in extra_groups
                       and url not in local_kept
                       and classify_channel(nm, g) != g]
    if invalid_entries:
        shown = "；".join(f"{g}/{nm}" for g, nm in invalid_entries[:20])
        failures.append(f"[白名单] 外国、不规则或错组条目 {len(invalid_entries)} 条：{shown}")

    # 3. URL 唯一（阻断级）：包括置顶区在内，一个地址只能出现一次
    seen_urls = set()
    duplicate_urls = []
    for _, _, url in entries:
        if url in seen_urls and url not in duplicate_urls:
            duplicate_urls.append(url)
        seen_urls.add(url)
    if duplicate_urls:
        failures.append(f"[去重] 重复 URL {len(duplicate_urls)} 个，示例：{duplicate_urls[:5]}")

    # 4. 严格测速 + 同频道顺序（阻断级）：本地和茂哥TV 免测，其余必须真实成功
    speed_results = cached_results([(nm, url) for _, nm, url in entries])
    heights = cached_heights([url for _, _, url in entries])
    try:
        lag_max = float(settings.get("LAG_MAX_SEC", "0") or 0)
    except (ValueError, TypeError):
        lag_max = 0.0
    if lag_max > 0:
        local_url_set = local_urls()
        not_passed = []
        for g, nm, url in entries:
            if g == MGOU_GROUP or url in local_url_set:
                continue
            result = speed_results.get(url)
            try:
                rt = float(result["response_time"]) if result else None
            except (KeyError, TypeError, ValueError):
                rt = None
            if not result or not result.get("ok") or rt is None or rt > lag_max:
                not_passed.append(f"{g}/{nm}")
        if not_passed:
            failures.append(f"[严格测速] 存在失败、过慢或无有效实测的网络源 {len(not_passed)} 条："
                            f"{'、'.join(not_passed[:10])}")

    by_channel = OrderedDict()
    for g, nm, url in entries:
        if g != MGOU_GROUP:
            by_channel.setdefault((g, nm), []).append(url)
    bad_speed_order = []
    bad_local_order = []
    for (g, nm), urls in by_channel.items():
        # 已分组本地源保持原顺序且整体在前；新增源（其余条目）按既定规则排序。
        first_new = next((i for i, u in enumerate(urls) if u not in local_kept), None)
        if first_new is not None and any(u in local_kept for u in urls[first_new:]):
            bad_local_order.append(f"{g}/{nm}")
        fresh_urls = [u for u in urls if u not in local_kept]
        keys = [rank_key(url, speed_results, heights) for url in fresh_urls]
        if keys != sorted(keys):
            bad_speed_order.append(f"{g}/{nm}")
    if bad_local_order:
        failures.append(f"[排序] 已分组本地源未整体排在新增源之前："
                        f"{'、'.join(bad_local_order[:10])}")
    if bad_speed_order:
        failures.append(f"[排序] 同频道线路未按「本地→清晰度→速度」排序："
                        f"{'、'.join(bad_speed_order[:10])}")

    # 5. 不变量：茂哥TV 必须存在、非空、置顶第一、顺序不变（阻断级）
    if MGOU_GROUP not in groups:
        failures.append("[不变量] 缺少「茂哥TV」分组")
    elif not groups[MGOU_GROUP]:
        failures.append("[不变量] 「茂哥TV」分组为空")
    else:
        if next(iter(groups), None) != MGOU_GROUP:
            failures.append("[不变量] 「茂哥TV」未置顶（必须在第一个分组）")
        want = _load_mgou_names()
        got = groups[MGOU_GROUP]
        if want and len(got) < len(want):
            failures.append(f"[不变量] 「茂哥TV」条目缺失 {len(got)}/{len(want)} 条")
        elif want and got[:len(want)] != want:
            failures.append(f"[不变量] 「茂哥TV」顺序被改动：{got[:len(want)]}")

    # 6. 双格式一致性（阻断级）：tv.m3u 必须与 tv.txt 完全对应
    m3u_path = path[:-len(".txt")] + ".m3u" if path.endswith(".txt") else path + ".m3u"
    if not os.path.exists(m3u_path):
        failures.append(f"[双格式] 缺少 {m3u_path}（normalize_tv.py 应同步产出）")
    else:
        m3u_entries = _load_m3u(m3u_path)
        if m3u_entries != entries:
            diff_at = next((i for i, (a, b) in enumerate(zip(entries, m3u_entries)) if a != b), None)
            failures.append(
                f"[双格式] {m3u_path} 与 {path} 不一致"
                f"（txt {len(entries)} 条 / m3u {len(m3u_entries)} 条"
                f"{f'，首个差异在第 {diff_at + 1} 条' if diff_at is not None else ''}）")

    # 7. 环境警告（非阻断级）
    total = sum(len(v) for v in groups.values())
    if total <= len(groups.get(MGOU_GROUP, [])):
        msg = "[环境] 除茂哥TV 外无任何频道（上游源可能全部不可用）"
        (failures if STRICT else _WARN_MSGS).append(msg)

    print("=" * 60)
    if failures:
        print(f"CI ASSERT FAILED ({len(failures)} 项阻断)")
        print("=" * 60)
        for f in failures:
            print("  - " + f)
        for w in _WARN_MSGS:
            print(f"  ! {w} (warn)")
        sys.exit(1)

    print("CI ASSERT PASSED")
    print("=" * 60)
    print(f"  分组数        : {len(groups)}")
    print(f"  总条目        : {total}")
    print("  双格式        : tv.txt 与 tv.m3u 完全一致")
    print("  名称规范      : 无别名残留（CCTV / CGTN / CETV / CHC 均为唯一形态）")
    for w in _WARN_MSGS:
        print(f"  ! {w} (warn, 非阻断；CI_STRICT=1 可升级为阻断)")
    print("=" * 60)
    sys.exit(0)


if __name__ == "__main__":
    main()
