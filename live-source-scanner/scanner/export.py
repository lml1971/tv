# -*- coding: utf-8 -*-
"""导出 m3u / csv / txt。"""

import csv
import os

GROUP_ORDER = {"央视": 0, "卫视": 1, "地方": 2, "其他": 3}


def _rows(channels, include_dead):
    rows = [c for c in channels if c.alive or include_dead]
    rows.sort(key=lambda c: (GROUP_ORDER.get(c.group, 9), c.name))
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
            % (_esc(ch.name), _esc(ch.group), ch.name, suffix)
        )
        lines.append(ch.url)
    with open(path, "w", encoding="utf-8", newline="\n") as fp:
        fp.write("\n".join(lines) + "\n")
    return len(rows)


def write_csv(channels, path, include_dead=False):
    rows = _rows(channels, include_dead)
    _ensure(path)
    with open(path, "w", encoding="utf-8-sig", newline="") as fp:
        writer = csv.writer(fp)
        writer.writerow(["频道名", "分组", "状态", "分片数", "首分片字节", "标识", "地址", "备注"])
        for ch in rows:
            writer.writerow([
                ch.name,
                ch.group,
                "可用" if ch.alive else "失效",
                ch.segments,
                ch.seg_bytes,
                ch.key,
                ch.url,
                ch.detail,
            ])
    return len(rows)


def write_txt(channels, path, include_dead=False):
    rows = _rows(channels, include_dead)
    _ensure(path)
    with open(path, "w", encoding="utf-8") as fp:
        for ch in rows:
            fp.write("%s,%s\n" % (ch.name, ch.url))
    return len(rows)


def _esc(text):
    return (text or "").replace('"', "'")
