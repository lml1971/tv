#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""grouping_common.py —— TVBox 文本解析与公共常量的「单一真相来源」。

职责边界（重要）：
    · 本模块只管「结构解析 + 公共常量」：把 TVBox「组名,#genre#」文本、
      m3u 文本解析成扁平 [(组名, 频道名, 地址), ...]，以及协议 / 脏名等常量。
    · 分组归类、组内排序、组间排队等「分组语义」统一归 output.py
      （build_groups / channel_sort_key / classify_channel / merge_group_name /
      order_groups），本模块不重复实现，避免两处口径漂移。

    原先 aggregate.parse_m3u_or_txt 的 txt 分支、normalize_tv.build、
    ci_assert._load_txt 三处各写一份 genre 解析，此处统一为 parse_txt_groups()。

设计约束：零依赖（仅标准库），绝不 import aggregate / normalize_tv，避免循环导入。
"""
import re

# ==================== 公共常量 ====================

VALID_SCHEMES = ("http://", "https://", "rtp://", "rtsp://", "udp://")
HTTP_SCHEMES = ("http://", "https://")
GENRE_SUFFIX = "#genre#"
UNGROUPED = "未分组"
MGOU_GROUP = "茂哥TV"

# 频道名里若混入这些片段，说明这一行是脏数据（属性串误入名称位），整条丢弃
DIRTY_NAME_MARKERS = (
    '"', "group-title=", "tvg-logo=", "tvg-name=",
    "tvg-id=", "response-time=", "#EXT",
)

_M3U_GROUP_RE = re.compile(r"""group-title\s*=\s*["']([^"']*)["']""", re.I)


# ==================== 分组头 / 组名 处理 ====================

def is_genre_line(line: str) -> bool:
    """是否为 TVBox 分组头行：「组名,#genre#」（容忍结尾多余逗号）。"""
    s = (line or "").strip()
    return s.endswith(GENRE_SUFFIX) or s.endswith(GENRE_SUFFIX + ",")


def clean_group_name(raw: str) -> str:
    """分组头 → 规范组名：去 #genre# / 逗号 / 空白，空名归「未分组」。"""
    g = (raw or "").strip()
    if g.endswith(GENRE_SUFFIX):
        g = g[:-len(GENRE_SUFFIX)]
    g = g.strip().rstrip(",").strip()
    g = g.replace(",", "，").replace("\t", " ").strip()
    return g or UNGROUPED


# ==================== 文本解析 ====================

def parse_txt_groups(text: str, strict: bool = False):
    """TVBox「组名,#genre#」文本 → [(组名, 频道名, 地址), ...]。

    · 以「组名,#genre#」为分组头，头之前的条目归「未分组」。
    · 跳过空行 / 注释行 / 无逗号行。
    · 默认只做结构解析（不过滤协议 / 脏名）——协议校验与脏名剔除是上层
      （aggregate.normalize_text_line）的职责，避免此处多滤导致行为漂移。
    · strict=True 时额外剔除协议非法与脏名行（供 normalize / ci 直接消费产物用）。
    · 不做归一、不去重、不归类（交给 output.build_groups）。
    """
    items = []
    current = UNGROUPED
    for raw in (text or "").splitlines():
        line = raw.strip().rstrip(",")
        if not line or line.startswith("#"):
            continue
        if is_genre_line(line):
            current = clean_group_name(line)
            continue
        if "," not in line:
            continue
        name, _, url = line.partition(",")
        name, url = name.strip(), url.strip()
        if not name or not url:
            continue
        if strict:
            if not url.startswith(VALID_SCHEMES):
                continue
            if any(m in name for m in DIRTY_NAME_MARKERS):
                continue
        items.append((current, name, url))
    return items


def parse_m3u_groups(text: str):
    """m3u 文本 → [(组名, 频道名, 地址), ...]。

    · 取 #EXTINF 的 group-title 属性（兼容 #EXTGRP: 行），缺失归「未分组」。
    · 只在确认是 m3u（#EXTM3U 或足够多 #EXTINF）时才有意义，格式判定见
      aggregate._looks_like_m3u。
    """
    items = []
    pending_name = None
    pending_group = UNGROUPED
    for raw in (text or "").splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.startswith("#EXTINF"):
            _, _, title = line.partition(",")
            m = _M3U_GROUP_RE.search(line)
            pending_group = clean_group_name(m.group(1)) if m else UNGROUPED
            pending_name = title.strip() or None
        elif line.startswith("#EXTGRP:"):
            pending_group = clean_group_name(line[len("#EXTGRP:"):])
        elif line.startswith("#") or not pending_name:
            continue
        elif line.startswith(VALID_SCHEMES):
            items.append((pending_group, pending_name or "unknown", line))
            pending_name = None
        else:
            pending_name = None
    return items


def looks_like_m3u(text: str) -> bool:
    """按内容判定是否为 m3u（与文件后缀无关）。"""
    lines = (text or "").splitlines()
    head = any(l.strip().startswith("#EXTM3U") for l in lines[:20])
    extinf = sum(1 for l in lines if "#EXTINF" in l)
    return head or extinf > 3
