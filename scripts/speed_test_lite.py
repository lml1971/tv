#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""speed_test_lite.py —— 轻量级测速（首包耗时 + 实测速率 + 持久化缓存 + 预算）。

★ 目标：给每个节目挑出「开局最快且跟得上码率」的源，且任何情况下都不能拖垮工作流。

  1. 首包测速，而不是只看响应头。
     使用 GET 先读 1 字节拿到真实的「首包到达耗时」，空响应、读取异常或
     非成功状态都判失败，不再用 HEAD 响应冒充可播。

  2. 首包之后再读一小块数据（SPEED_READ_BYTES，默认 32KB）实测下行速率，
     用来识别「首包很快但随后卡住」的伪活源。速率只统计首包之后那一段的
     读取耗时，不含 TTFB；m3u8/m3u 播放列表本身只有几百字节，只看首包。

  3. 200 也可能回的是网站错误页：正文以 `<`/`{`/`[` 开头或 Content-Type 是
     html/json，以及 .m3u8 地址却拿不到 `#EXTM3U`，一律判失败。这些都是
     确定性错误，不会误伤真实流。

  4. 瞬时失败（超时/连接异常/空包/速率过低）自动重试一次并取更好的结果，
     避免外网到国内的抖动把可播源判死。

  5. 排序键交给 rank_lite.rank_key 统一合成：本地源固定在前，网络源只在
     严格筛选通过后按 settings.txt 的 SORT_SPEED 决定是否按首包耗时排序。

  6. 双预算：SPEED_MAX_ITEMS（条数）+ SPEED_BUDGET_SEC（时间），
     增量落盘缓存，job 被取消也保留已完成部分。

  7. 崩溃隔离：单条探测吞掉所有异常，返回失败结果而不抛出；
     线程池不阻塞等待（shutdown(wait=False)）。

环境变量（默认值见下）：
    SPEED_TIMEOUT     单条探测上限（秒）        默认 2
    SPEED_WORKERS     并发线程数                默认 32
    SPEED_MAX_ITEMS   单轮最多探测条数          默认 2000（-1 不限）
    SPEED_BUDGET_SEC  单轮总耗时上限（秒）      默认 240
    SPEED_READ_BYTES  速率采样字节数            默认 32768
    SPEED_CACHE       缓存文件路径              默认 speed_cache.json
    SPEED_CACHE_TTL   缓存有效期（秒）          默认 3 天

速率下限（KB/s）由上层按 settings.txt 的 SPEED_MIN_KBPS 判定，本模块只负责实测。
"""
import os
import json
import time
import random
import urllib.request
import urllib.error
import urllib.parse

import settings  # noqa: F401  先应用 settings.txt，再读下面的 SPEED_* 常量
from bounded_pool import run_bounded

TIMEOUT = float(os.environ.get("SPEED_TIMEOUT", "2"))
CACHE_FILE = os.environ.get("SPEED_CACHE", "speed_cache.json")
WORKERS = int(os.environ.get("SPEED_WORKERS", "32"))
MAX_ITEMS = int(os.environ.get("SPEED_MAX_ITEMS", "2000"))
BUDGET_SEC = float(os.environ.get("SPEED_BUDGET_SEC", "240"))
SAVE_EVERY = int(os.environ.get("SPEED_SAVE_EVERY", "200"))
TTL_SEC = float(os.environ.get("SPEED_CACHE_TTL", str(3 * 24 * 3600)))
READ_BYTES = max(1024, int(os.environ.get("SPEED_READ_BYTES", "32768")))
CACHE_VERSION = 3  # v3 起要求真实首包 + 速率采样，旧结果不得复用
# 首个成功结果若速率低于该值，再测一次取更好的结果（只是复核，不是剔除阈值）。
_RETRY_KBPS = 32.0
_PLAYLIST_MAGIC = b"#EXTM3U"
# 音频流码率天然低，速率下限不适用，只看首包时间。
_AUDIO_CTYPES = ("audio/", "application/ogg", "application/x-ogg")
_AUDIO_SUFFIXES = (".mp3", ".aac", ".ogg", ".oga", ".opus", ".flac", ".m4a", ".wma")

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
    """只接受本版、带有效时间戳且未过期的结果；旧缓存必须重新实测。"""
    if not isinstance(entry, dict) or "ok" not in entry or entry.get("v") != CACHE_VERSION:
        return False
    try:
        ts = float(entry["ts"])
    except (KeyError, TypeError, ValueError):
        return False
    if ts <= 0:
        return False
    if entry.get("ok"):
        try:
            if float(entry["response_time"]) < 0:
                return False
        except (KeyError, TypeError, ValueError):
            return False
    if TTL_SEC <= 0:
        return True
    age = time.time() - ts
    return 0 <= age <= TTL_SEC


def _fail(status, reason, ttfb=None):
    return {"response_time": ttfb, "ok": False, "status": status, "reason": reason,
            "ts": time.time(), "v": CACHE_VERSION}


def _probe_once(url: str, method: str = "GET"):
    """单次探测；连接失败返回 None，HTTP/首包/速率结果返回字典。"""
    t0 = time.perf_counter()
    status = None
    try:
        req = urllib.request.Request(url, method=method, headers={
            "User-Agent": _USER_AGENT,
            "Connection": "close",
        })
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            status = resp.status
            ctype = (resp.headers.get("Content-Type") or "").lower()
            if method == "GET":
                first = resp.read(1)  # 真实的第一个字节才算首包
                ttfb = round(time.perf_counter() - t0, 3)
                if not first:
                    return _fail(status, "empty", ttfb)
                ok = status in _OK
                result = {"response_time": ttfb, "ok": ok, "status": status,
                          "reason": "ok" if ok else f"http_{status}",
                          "ts": time.time(), "v": CACHE_VERSION}
                if not ok:
                    return result
                path = urllib.parse.urlsplit(url).path.lower()
                # 音频/广播码率天然很低（64-128kbps ≈ 8-16KB/s），不参与速率下限，
                # 只按首包时间判定；仍嗅探一小段正文，防止 200 的网页错误页混进来。
                if (any(hint in ctype for hint in _AUDIO_CTYPES)
                        or path.endswith(_AUDIO_SUFFIXES)):
                    head = (first + resp.read(2048)).lstrip()
                    if head.startswith((b"<", b"{", b"[")):
                        return _fail(status, "error_page", ttfb)
                    result["kbps"] = None
                    return result
                read_start = time.perf_counter()
                rest = resp.read(READ_BYTES - 1)  # 速率采样，不含 TTFB
                read_span = time.perf_counter() - read_start
                text = (first + rest).lstrip()
                if text.startswith(_PLAYLIST_MAGIC):
                    # 播放列表只有几百字节，速率没有意义，只保留首包耗时。
                    result["kbps"] = None
                    return result
                if path.endswith((".m3u8", ".m3u")):
                    return _fail(status, "playlist_invalid", ttfb)
                if (text.startswith((b"<", b"{", b"[")) or "text/html" in ctype
                        or "json" in ctype):
                    return _fail(status, "error_page", ttfb)
                if read_span > 0 and rest:
                    result["kbps"] = round(len(rest) / read_span / 1024, 1)
                else:
                    result["kbps"] = 0.0
                return result
    except urllib.error.HTTPError as e:
        status = e.code
    except Exception:
        if status is None:
            return None
        return _fail(status, "read", round(time.perf_counter() - t0, 3))
    rt = round(time.perf_counter() - t0, 3)
    return {"response_time": rt, "ok": status in _OK, "status": status,
            "reason": "ok" if status in _OK else f"http_{status}",
            "ts": time.time(), "v": CACHE_VERSION}


def _better(a, b):
    """两次结果取更好的一个：成功的优先，其次首包更快、速率更高。"""
    if a is None:
        return b
    if b is None:
        return a
    if a.get("ok") != b.get("ok"):
        return a if a.get("ok") else b
    if not a.get("ok"):
        return a
    return a if (a.get("kbps") or 0) >= (b.get("kbps") or 0) else b


def _probe(url: str) -> dict:
    """GET 首包 + 速率测速；瞬时失败重试一次，避免抖动造成误删。

    首包很快但速率明显偏低时也复核一次，两次取更稳的结果；确定性错误
    （404/410、HTML 错误页、非法播放列表）不重试，节省预算。
    """
    best = None
    for attempt in range(2):
        try:
            data = _probe_once(url)
        except Exception:
            data = None
        if data is None:
            data = _fail(None, "network")
        best = _better(best, data)
        if data.get("ok") and (data.get("kbps") is None
                               or data["kbps"] >= _RETRY_KBPS):
            return data
        if not data.get("ok") and str(data.get("reason", "")).startswith("http_"):
            code = str(data.get("status") or "")
            if code[:1] == "4" and code not in ("408", "429"):
                return data  # 404/403 等确定性失败不必重试
        if attempt == 0:
            time.sleep(0.3)
    return best or _fail(None, "network")


def _uniq_urls(items):
    pairs = list(items) if isinstance(items, list) else list(items.items())
    return list(dict((u, n) for n, u in pairs if u).keys())


def cached_results(items):
    """只读缓存，绝不发起网络请求；返回有效缓存项 {url: entry}。

    供 DISABLE_SPEED 调试和最终规范化复算使用；零网络、零线程、不会阻塞。
    严格筛选下没有有效缓存即视为未通过，任何异常都退化为空结果。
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

        def handle_result(url, data):
            nonlocal done
            done += 1
            if isinstance(data, Exception) or not isinstance(data, dict):
                data = {"response_time": None, "ok": False, "status": None,
                        "reason": "exception", "ts": time.time(), "v": CACHE_VERSION}
            data.setdefault("ts", time.time())
            _CACHE[url] = data
            results[url] = data
            if done % SAVE_EVERY == 0 and use_cache:
                _save_disk(_CACHE)
            return time.time() <= deadline

        done, stopped = run_bounded(pending, _probe, workers, handle_result,
                                    label="speed")
        if stopped and done < len(pending):
            print(f"[SPEED] 时间预算耗尽，剩余 {len(pending) - done} 条留待下次")

    if use_cache:
        _save_disk(_CACHE)

    ok_count = sum(1 for v in results.values() if v.get("ok"))
    print(f"[SPEED-LITE] 覆盖 {len(results)} 条（本轮实测 {done}），"
          f"可达 {ok_count} 条，耗时 {time.time() - t0:.0f}s")
    return results


if __name__ == "__main__":
    import sys
    urls = sys.argv[1:] or ["https://example.com"]
    items = [(f"ch{i}", u) for i, u in enumerate(urls)]
    for u, r in speed_test(items).items():
        print(f"{r.get('response_time')}s ok={r.get('ok')} {u}")
