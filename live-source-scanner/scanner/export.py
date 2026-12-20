# -*- coding: utf-8 -*-
"""导出 txt / m3u / csv。"""

import csv
import os

from .names import natural_key

GROUP_ORDER = {"央视": 0, "卫视": 1, "地方": 2, "其他": 3}
GROUP_TITLES = {
    "央视": "央视频道",
    "卫视": "卫视频道",
    "地方": "地方频道",
    "其他": "其他频道",
}


def _rows(channels, include_dead):
    rows = [c for c in channels if c.alive or include_dead]
    rows.sort(key=lambda c: (GROUP_ORDER.get(c.group, 9), natural_key(c.name),
                             c.server))
    return rows


def _ensure(path):
    folder = os.path.dirname(os.path.abspath(path))
    if folder and not os.path.isdir(folder):
        os.makedirs(folder, exist_ok=True)


def write_m3u(channels, path, include_dead=False, epg_url=""):
    rows = _rows(channels, include_dead)
    _ensure(path)
    lines = ['#EXTM3U x-tvg-url="%s"' % epg_url, ""]
    for ch in rows:
        suffix = "" if ch.alive else " [失效]"
        lines.append(
            '#EXTINF:-1 tvg-name="%s" group-title="%s",%s%s'
            % (_esc(ch.name), _esc(_group_title(ch.group)), ch.name, suffix)
        )
        lines.append(ch.url)
    with open(path, "w", encoding="utf-8", newline="\n") as fp:
        fp.write("\n".join(lines) + "\n")
    return len(rows)


def write_txt(channels, path, include_dead=False):
    """TVBox 常用写法：分组名,#genre# 组头 + 频道名,地址。"""
    rows = _rows(channels, include_dead)
    _ensure(path)
    current = None
    with open(path, "w", encoding="utf-8", newline="\n") as fp:
        for ch in rows:
            if ch.group != current:
                current = ch.group
                fp.write("%s,#genre#\n" % _group_title(current))
            suffix = "" if ch.alive else " [失效]"
            fp.write("%s%s,%s\n" % (ch.name, suffix, ch.url))
    return len(rows)


def write_csv(channels, path, include_dead=False):
    rows = _rows(channels, include_dead)
    _ensure(path)
    with open(path, "w", encoding="utf-8-sig", newline="") as fp:
        writer = csv.writer(fp)
        writer.writerow(["频道名", "分组", "状态", "服务器", "分片数",
                         "首分片字节", "地址", "探测地址", "重定向",
                         "标识", "备注"])
        for ch in rows:
            writer.writerow([
                ch.name,
                _group_title(ch.group),
                "可用" if ch.alive else "失效",
                ch.server,
                ch.segments,
                ch.seg_bytes,
                ch.url,
                ch.origin_url,
                "是" if ch.redirected else "否",
                ch.key,
                ch.detail,
            ])
    return len(rows)


def export_all(channels, base_path, include_dead=False):
    """按同一个基名同时导出 txt 和 m3u，返回 (txt 路径, m3u 路径, 条数)。"""
    base = os.path.splitext(base_path)[0] or base_path
    txt_path = base + ".txt"
    m3u_path = base + ".m3u"
    count = write_txt(channels, txt_path, include_dead=include_dead)
    write_m3u(channels, m3u_path, include_dead=include_dead)
    return txt_path, m3u_path, count


def _group_title(group):
    return GROUP_TITLES.get(group, group or "其他频道")


def _esc(text):
    return (text or "").replace('"', "'")
