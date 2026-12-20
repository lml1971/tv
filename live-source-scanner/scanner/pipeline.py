# -*- coding: utf-8 -*-
"""编排：多服务器模板推断 -> 生成候选 -> 并发验活 -> 跨服务器去重排序。"""

import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.parse import urlsplit

from . import candidates, names, template
from .probe import ProbeResult, check_live

GROUP_ORDER = {"央视": 0, "卫视": 1, "地方": 2, "其他": 3}
MAX_CANDIDATES_PER_SERVER = 3000


class Channel(object):
    __slots__ = ("key", "name", "group", "url", "server_key", "server",
                 "alive", "segments", "seg_bytes", "detail")

    def __init__(self, key, name, group, url, alive, segments, seg_bytes, detail,
                 server_key="", server=""):
        self.key = key
        self.name = name
        self.group = group
        self.url = url
        self.server_key = server_key
        self.server = server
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
            "server": self.server,
            "alive": self.alive,
            "segments": self.segments,
            "seg_bytes": self.seg_bytes,
            "detail": self.detail,
        }


class ScanOptions(object):
    def __init__(self, urls=None, url=None, workers=16, timeout=8.0, deep=True,
                 extended=False, retries=1, headers=None):
        if urls is None:
            urls = [url] if url else []
        if isinstance(urls, str):
            urls = [urls]
        cleaned = []
        seen = set()
        for item in urls:
            item = (item or "").strip()
            if item and item not in seen:
                seen.add(item)
                cleaned.append(item)
        self.urls = cleaned
        self.workers = max(1, int(workers))
        self.timeout = float(timeout)
        self.deep = bool(deep)
        self.extended = bool(extended)
        self.retries = max(0, int(retries))
        self.headers = headers or {}


class ServerStat(object):
    __slots__ = ("key", "label", "seeds", "patterns", "candidates", "alive")

    def __init__(self, key):
        parts = urlsplit(key)
        label = parts.netloc
        if parts.path and parts.path != "/":
            label += parts.path
        self.key = key
        self.label = label
        self.seeds = 0
        self.patterns = set()
        self.candidates = 0
        self.alive = 0


class ScanReport(object):
    def __init__(self, servers, channels, probed, elapsed, errors=None, stopped=False):
        self.servers = servers
        self.channels = channels
        self.probed = probed
        self.elapsed = elapsed
        self.errors = errors or []
        self.stopped = stopped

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

    def alive_by_server(self):
        return [(s.label, s.alive) for s in self.servers if s.alive]


def _probe_all(items, opts, total, on_progress, stop_event, phase, base_done=0):
    results = {}
    done = [base_done]
    pool = ThreadPoolExecutor(max_workers=opts.workers)
    try:
        futures = {
            pool.submit(check_live, url, opts.timeout, opts.deep, opts.headers):
                (url, core, server)
            for url, core, server in items
        }
        for fut in as_completed(futures):
            if stop_event is not None and stop_event.is_set():
                for pending in futures:
                    pending.cancel()
                break
            url, _core, _server = futures[fut]
            try:
                results[url] = fut.result()
            except Exception as exc:  # noqa: BLE001
                results[url] = ProbeResult(False, 0, 0, str(exc))
            done[0] += 1
            if on_progress:
                on_progress(done[0], total, phase)
    finally:
        pool.shutdown(wait=False, cancel_futures=True)
    return results


def scan(opts, on_progress=None, stop_event=None):
    started = time.time()
    stop_event = stop_event or threading.Event()

    if not opts.urls:
        raise ValueError("没有可扫描的节目源")

    known = names.all_cores()
    templates = []
    errors = []
    seen_patterns = set()
    server_map = {}

    for seed in opts.urls:
        try:
            tpl = template.infer(seed, known)
        except Exception as exc:  # noqa: BLE001 - 单条坏源不影响其它源
            errors.append("%s：%s" % (_short(seed), exc))
            continue
        stat = server_map.get(tpl.server)
        if stat is None:
            stat = ServerStat(tpl.server)
            server_map[tpl.server] = stat
        stat.seeds += 1
        stat.patterns.add(tpl.pattern)
        if tpl.pattern in seen_patterns:
            continue
        seen_patterns.add(tpl.pattern)
        templates.append(tpl)

    if not templates:
        detail = "\n".join(errors[:5]) if errors else "链接无法解析"
        raise ValueError("没有可用的节目源：\n" + detail)

    items = []
    seen_urls = set()
    for tpl in templates:
        stat = server_map[tpl.server]
        for key, url, core in candidates.build_candidates(tpl, extended=opts.extended):
            if stat.candidates >= MAX_CANDIDATES_PER_SERVER:
                break
            if url in seen_urls:
                continue
            seen_urls.add(url)
            stat.candidates += 1
            items.append((url, core, tpl.server))

    if not items:
        raise ValueError("没有生成任何候选链接")

    total = len(items)
    if on_progress:
        on_progress(0, total, "探测")
    results = _probe_all(items, opts, total, on_progress, stop_event, "探测")

    for round_no in range(opts.retries):
        if stop_event.is_set():
            break
        pending = [it for it in items
                   if it[0] in results and not results[it[0]].alive
                   and not _is_final_miss(results[it[0]])]
        if not pending:
            break
        total += len(pending)
        phase = "复查第%d轮" % (round_no + 1)
        base_done = total - len(pending)
        if on_progress:
            on_progress(base_done, total, phase)
        retried = _probe_all(pending, opts, total, on_progress, stop_event, phase, base_done)
        results.update(retried)

    channels = []
    for url, core, server_key in items:
        res = results.get(url)
        if res is None:
            continue
        channels.append(Channel(
            key=url,
            name=names.display_name(core),
            group=names.group_of(core),
            url=url,
            alive=res.alive,
            segments=res.segments,
            seg_bytes=res.seg_bytes,
            detail=res.detail,
            server_key=server_key,
            server=server_map[server_key].label,
        ))

    channels = _dedupe_per_server(channels)
    channels.sort(key=lambda c: (0 if c.alive else 1,
                                 GROUP_ORDER.get(c.group, 9),
                                 c.name,
                                 c.server))
    for stat in server_map.values():
        stat.alive = sum(1 for c in channels if c.alive and c.server_key == stat.key)

    servers = sorted(server_map.values(), key=lambda s: s.label)
    return ScanReport(servers, channels, len(items), time.time() - started,
                      errors=errors, stopped=stop_event.is_set())


def _short(url, limit=70):
    url = url or ""
    return url if len(url) <= limit else url[:limit - 1] + "…"


def _is_final_miss(result):
    """响应非 m3u8 / 404 这类结果不必复查。"""
    return result.detail in ("响应不是 m3u8",) or result.detail.startswith("HTTP 4")


def _dedupe_per_server(channels):
    """同一服务器内，同频道多种写法只保留最好的一条；不同服务器各自保留。"""
    best = {}
    order = []
    for ch in channels:
        slot = (ch.server_key, ch.group, ch.name)
        if slot not in best:
            best[slot] = ch
            order.append(slot)
            continue
        cur = best[slot]
        if ch.alive and (not cur.alive or ch.seg_bytes > cur.seg_bytes):
            best[slot] = ch
    return [best[slot] for slot in order]
