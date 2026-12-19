# -*- coding: utf-8 -*-
"""编排：推断模板 -> 生成候选 -> 并发验活 -> 去重排序。"""

import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

from . import candidates, names, template
from .probe import ProbeResult, check_live

GROUP_ORDER = {"央视": 0, "卫视": 1, "地方": 2, "其他": 3}


class Channel(object):
    __slots__ = ("key", "name", "group", "url", "alive", "segments", "seg_bytes", "detail")

    def __init__(self, key, name, group, url, alive, segments, seg_bytes, detail):
        self.key = key
        self.name = name
        self.group = group
        self.url = url
        self.alive = alive
        self.segments = segments
        self.seg_bytes = seg_bytes
        self.detail = detail

    def as_dict(self):
        return {
            "key": self.key,
            "name": self.name,
            "group": self.group,
            "url": self.url,
            "alive": self.alive,
            "segments": self.segments,
            "seg_bytes": self.seg_bytes,
            "detail": self.detail,
        }


class ScanOptions(object):
    def __init__(self, url, workers=16, timeout=8.0, deep=True,
                 extended=False, retries=1, headers=None):
        self.url = url
        self.workers = max(1, int(workers))
        self.timeout = float(timeout)
        self.deep = bool(deep)
        self.extended = bool(extended)
        self.retries = max(0, int(retries))
        self.headers = headers or {}


class ScanReport(object):
    def __init__(self, tpl, channels, probed, elapsed):
        self.template = tpl
        self.channels = channels
        self.probed = probed
        self.elapsed = elapsed

    @property
    def alive(self):
        return [c for c in self.channels if c.alive]

    @property
    def dead(self):
        return [c for c in self.channels if not c.alive]

    def counts(self):
        stat = {}
        for ch in self.alive:
            stat[ch.group] = stat.get(ch.group, 0) + 1
        return stat


def _probe_all(items, opts, done_counter, total, on_progress, stop_event, phase):
    results = {}
    with ThreadPoolExecutor(max_workers=opts.workers) as pool:
        futures = {
            pool.submit(check_live, url, opts.timeout, opts.deep, opts.headers): (key, core)
            for key, url, core in items
        }
        for fut in as_completed(futures):
            if stop_event is not None and stop_event.is_set():
                for f in futures:
                    f.cancel()
                break
            key, core = futures[fut]
            try:
                results[key] = fut.result()
            except Exception as exc:  # noqa: BLE001
                results[key] = ProbeResult(False, 0, 0, str(exc))
            done_counter[0] += 1
            if on_progress:
                on_progress(done_counter[0], total, phase)
    return results


def scan(opts, on_progress=None, stop_event=None):
    started = time.time()
    stop_event = stop_event or threading.Event()

    tpl = template.infer(opts.url, names.all_cores())
    items = candidates.build_candidates(tpl, extended=opts.extended)
    total = len(items)

    done_counter = [0]
    results = _probe_all(items, opts, done_counter, total, on_progress, stop_event, "探测")

    # 空清单可能是瞬时抖动，对失败项再复查几轮
    for round_no in range(opts.retries):
        if stop_event.is_set():
            break
        pending = [it for it in items
                   if it[0] in results and not results[it[0]].alive
                   and not _is_final_miss(results[it[0]])]
        if not pending:
            break
        total += len(pending)
        if on_progress:
            on_progress(done_counter[0], total, "复查第%d轮" % (round_no + 1))
        retried = _probe_all(pending, opts, done_counter, total, on_progress,
                             stop_event, "复查第%d轮" % (round_no + 1))
        results.update(retried)

    channels = []
    for key, url, core in items:
        res = results.get(key)
        if res is None:
            continue
        channels.append(Channel(
            key=key,
            name=names.display_name(core),
            group=names.group_of(core),
            url=url,
            alive=res.alive,
            segments=res.segments,
            seg_bytes=res.seg_bytes,
            detail=res.detail,
        ))

    channels.sort(key=lambda c: (0 if c.alive else 1,
                                 GROUP_ORDER.get(c.group, 9),
                                 c.name))
    return ScanReport(tpl, _dedupe(channels), len(items), time.time() - started)


def _is_final_miss(result):
    """响应非 m3u8 / 404 这类结果不必复查。"""
    return result.detail in ("响应不是 m3u8",) or result.detail.startswith("HTTP 4")


def _dedupe(channels):
    """同频道多种写法只保留最好的一条。"""
    best = {}
    order = []
    for ch in channels:
        slot = (ch.group, ch.name)
        if slot not in best:
            best[slot] = ch
            order.append(slot)
            continue
        cur = best[slot]
        if ch.alive and (not cur.alive or ch.seg_bytes > cur.seg_bytes):
            best[slot] = ch
    return [best[slot] for slot in order]
