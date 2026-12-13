#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""speed_test_lite.py —— 轻量级测速（首包耗时 + 持久化缓存 + 真并发 + 预算）。

★ 目标：给每个节目挑出「开局最快」的源，且任何情况下都不能拖垮工作流。

  1. 首包测速，而不是只看响应头。
     旧版用 HEAD：不少直播服务器不支持 HEAD（返回 403/405/400），
     于是「能播但慢」的源被误判成失败、沉底，排序形同虚设。
     现改为 GET 并只读首块数据（默认 1 字节，SPEED_READ_BYTES 可调），
     以「首包到达耗时」近似播放器开局的卡顿时间；GET 被拒再回退 HEAD。

  2. 三级排序键（快者在前、未测居中、判死沉底）：
        可达（ok）    → (0, 首包耗时)      快者在前
        未测（无数据）→ (1, 0)            排在可达之后
        判死（失败）  → (2, 0)            沉底
     旧版把「未测」与「判死」并成同一档，导致已知死源可能排在未测源前面，
     播放器开局先撞死源 → 更卡。

  3. 双预算：SPEED_MAX_ITEMS（条数）+ SPEED_BUDGET_SEC（时间），
     增量落盘缓存，job 被取消也保留已完成部分。

  4. 崩溃隔离：单条探测吞掉所有异常，返回失败结果而不抛出；
     线程池不阻塞等待（shutdown(wait=False)）。

环境变量（默认值见下）：
    SPEED_TIMEOUT     单条探测上限（秒）        默认 2
    SPEED_WORKERS     并发线程数                默认 32
    SPEED_MAX_ITEMS   单轮最多探测条数          默认 2000（-1 不限）
    SPEED_BUDGET_SEC  单轮总耗时上限（秒）      默认 240
    SPEED_READ_BYTES  首包读取字节数（TTFB）    默认 1
    SPEED_CACHE       缓存文件路径              默认 speed_cache.json
    SPEED_CACHE_TTL   缓存有效期（秒）          默认 3 天
"""
import os
import json
import time
import random
import urllib.request
import urllib.error
import concurrent.futures as futures

TIMEOUT = float(os.environ.get("SPEED_TIMEOUT", "2"))
CACHE_FILE = os.environ.get("SPEED_CACHE", "speed_cache.json")
WORKERS = int(os.environ.get("SPEED_WORKERS", "32"))
MAX_ITEMS = int(os.environ.get("SPEED_MAX_ITEMS", "2000"))
BUDGET_SEC = float(os.environ.get("SPEED_BUDGET_SEC", "240"))
SAVE_EVERY = int(os.environ.get("SPEED_SAVE_EVERY", "200"))
TTL_SEC = float(os.environ.get("SPEED_CACHE_TTL", str(3 * 24 * 3600)))
READ_BYTES = max(1, int(os.environ.get("SPEED_READ_BYTES", "1")))

_OK = {200, 206, 301, 302, 303, 307, 308}
_USER_AGENT = "Mozilla/5.0 (compatible; IPTV-Aggregator/2.0)"


def _load_disk():
    if not os.path.exists(CACHE_FILE):
        return {}
    try:
        with open(CACHE_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _save_disk(cache):
    tmp = CACHE_FILE + ".tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(cache, f, ensure_ascii=False)
        os.replace(tmp, CACHE_FILE)
    except Exception:
        pass


_CACHE = _load_disk()


def _cache_valid(entry) -> bool:
    """旧版缓存无 ts 字段，视为有效以平滑迁移。"""
    if not isinstance(entry, dict) or "ok" not in entry:
        return False
    ts = float(entry.get("ts") or 0)
    if ts == 0 or TTL_SEC <= 0:
        return True
    return (time.time() - ts) <= TTL_SEC


def _probe_once(url: str, method: str):
    """单次探测；连接类失败返回 None，HTTP 响应返回结果字典。"""
    t0 = time.perf_counter()
    try:
        req = urllib.request.Request(url, method=method, headers={
            "User-Agent": _USER_AGENT,
            "Connection": "close",
        })
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            status = resp.status
            if method == "GET":
                try:
                    resp.read(READ_BYTES)  # ★ 首包：拿到即断，避免整段下载
                except Exception:
                    pass
    except urllib.error.HTTPError as e:
        # 服务器有响应（403/405/404…）：记录状态，按 _OK 判定可达与否
        status = e.code
    except Exception:
        return None
    rt = round(time.perf_counter() - t0, 3)
    return {"response_time": rt, "ok": status in _OK, "status": status, "ts": time.time()}


def _probe(url: str) -> dict:
    """首包测速：GET 读首块数据（近似播放器开局取流耗时），仅当服务器
    明确拒绝 GET（405/501）时才回退 HEAD 再试一次。

    · 读到首包 / 仅拿到响应头 → ok 取决于状态码，response_time=首包耗时
    · 连接失败 / DNS 失败 / 超时 → ok=False，response_time=None
    · 任何异常都在此吞掉，绝不向上抛，保证测速永远不拖垮工作流
    """
    try:
        data = _probe_once(url, "GET")
        if data is None:
            return {"response_time": None, "ok": False, "status": None, "ts": time.time()}
        if not data["ok"] and data.get("status") in (405, 501):
            alt = _probe_once(url, "HEAD")
            if alt is not None and alt["ok"]:
                return alt
        return data
    except Exception:
        return {"response_time": None, "ok": False, "status": None, "ts": time.time()}


def _uniq_urls(items):
    pairs = list(items) if isinstance(items, list) else list(items.items())
    return list(dict((u, n) for n, u in pairs if u).keys())


def cached_results(items):
    """只读缓存，绝不发起网络请求；返回有效缓存项 {url: entry}。

    供「不测速也要按上次结果排序」的场景（快速通道 / 最终规范化）使用，
    零网络、零线程、不会阻塞，任何异常都退化为空结果。
    """
    try:
        out = {}
        for u in _uniq_urls(items):
            e = _CACHE.get(u)
            if e is not None and _cache_valid(e):
                out[u] = e
        return out
    except Exception:
        return {}


def speed_test(items, workers=None, timeout=None, use_cache=True,
               budget=None, max_items=None):
    """对每条唯一线路做一次首包探测，返回 {url: {...}}。

    items: [(name, url), ...] 或 dict，内部按 url 去重；
           仅 http(s) 参与探测，rtp/rtsp/udp 视为「未测」（排序居中）。
    """
    global TIMEOUT
    workers = workers or WORKERS
    TIMEOUT = timeout or TIMEOUT
    budget = BUDGET_SEC if budget is None else budget
    max_items = MAX_ITEMS if max_items is None else max_items

    # ★ 仅 http(s) 可测；其余留给上层当作「未测」
    probe_urls = [u for u in _uniq_urls(items)
                  if u.startswith(("http://", "https://"))]

    results, pending = {}, []
    for u in probe_urls:
        entry = _CACHE.get(u) if use_cache else None
        if entry is not None and _cache_valid(entry):
            results[u] = entry
        else:
            pending.append(u)

    if max_items >= 0 and len(pending) > max_items:
        random.shuffle(pending)
        print(f"[SPEED] 待探测 {len(pending)} 条 > 上限 {max_items}，"
              f"本轮随机采样 {max_items} 条")
        pending = pending[:max_items]

    t0 = time.time()
    done = 0
    if pending:
        print(f"[SPEED] 本轮首包探测 {len(pending)} 条：并发 {workers}，"
              f"单条上限 {TIMEOUT}s，总预算 {budget:.0f}s")
        deadline = t0 + budget
        ex = futures.ThreadPoolExecutor(max_workers=workers)
        try:
            fut_map = {ex.submit(_probe, u): u for u in pending}
            for fut in futures.as_completed(fut_map):
                u = fut_map[fut]
                done += 1
                try:
                    data = fut.result()
                except Exception:
                    data = {"response_time": None, "ok": False,
                            "status": None, "ts": time.time()}
                if not isinstance(data, dict):
                    data = {"response_time": None, "ok": False,
                            "status": None, "ts": time.time()}
                data.setdefault("ts", time.time())
                _CACHE[u] = data
                results[u] = data
                if done % SAVE_EVERY == 0 and use_cache:
                    _save_disk(_CACHE)
                if time.time() > deadline:
                    print(f"[SPEED] 时间预算耗尽，剩余 {len(pending) - done} 条留待下次")
                    for f in fut_map:
                        f.cancel()
                    break
        finally:
            # ★ 不阻塞等待：预算耗尽时立即返回，避免拖住工作流
            ex.shutdown(wait=False, cancel_futures=True)

    if use_cache:
        _save_disk(_CACHE)

    ok_count = sum(1 for v in results.values() if v.get("ok"))
    print(f"[SPEED-LITE] 覆盖 {len(results)} 条（本轮实测 {done}），"
          f"可达 {ok_count} 条，耗时 {time.time() - t0:.0f}s")
    return results


def speed_sort_key(url, results):
    """组内「每个节目的源」排序键：可达快者在前 < 未测 < 判死沉底。

    返回三元组的后两段，配合频道名排序键使用，示例：
        sorted(items, key=lambda x: (name_key(x[0]), speed_sort_key(x[1], res)))
    """
    info = (results or {}).get(url)
    if info is None:
        return (1, 0.0)                 # 未测：可达源之后、判死源之前
    rt = info.get("response_time")
    if info.get("ok") and rt is not None:
        return (0, float(rt))           # 可达：首包耗时升序，快者在前
    return (2, 0.0)                     # 判死：沉底


if __name__ == "__main__":
    import sys
    urls = sys.argv[1:] or ["https://example.com"]
    items = [(f"ch{i}", u) for i, u in enumerate(urls)]
    for u, r in speed_test(items).items():
        print(f"{r.get('response_time')}s ok={r.get('ok')} {u}")
