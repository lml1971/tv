#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""validate_lite.py —— 有预算的 HTTP 直播源内容级有效性探测。

只有 HTTP 2xx 且取得真实媒体内容才判活：
    · 空响应、HTML/JSON/XML 错误页、文本错误信息均判死；
    · TS / fMP4 / FLV / MPEG / 常见音频按二进制签名识别；
    · M3U8 必须有有效结构，并继续验证子播放列表及首/末分片；
    · 单条 URL 的全部子请求共享超时，批次另有条数与总时间预算。

缓存使用独立版本，旧版“HTTP 有响应即活”的结果不会迁移。成功缓存默认
6 小时，失败缓存默认 15 分钟；预算未覆盖的条目由上层保守保留，下一轮再测。
"""
import concurrent.futures as futures
import json
import os
import random
import re
import socket
import time
import urllib.error
import urllib.parse
import urllib.request

TIMEOUT = float(os.environ.get("VALIDATE_TIMEOUT", "5"))
WORKERS = int(os.environ.get("VALIDATE_WORKERS", "32"))
MAX_ITEMS = int(os.environ.get("VALIDATE_MAX_ITEMS", "3000"))
BUDGET_SEC = float(os.environ.get("VALIDATE_BUDGET_SEC", "300"))
CACHE_FILE = os.environ.get("VALIDATE_CACHE", "validate_cache.json")
TTL_SEC = float(os.environ.get("VALIDATE_CACHE_TTL", str(6 * 3600)))
FAIL_TTL_SEC = float(os.environ.get("VALIDATE_FAIL_TTL", "900"))
SAVE_EVERY = int(os.environ.get("VALIDATE_SAVE_EVERY", "100"))
READ_BYTES = max(4096, min(1024 * 1024, int(os.environ.get("VALIDATE_READ_BYTES", "32768"))))
CACHE_VERSION = 2

_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
)
_ERROR_TEXT_RE = re.compile(
    r"(?:\berror\b|\bnot found\b|\bforbidden\b|\bexpired\b|"
    r"access denied|invalid (?:token|url|request)|upstream.*(?:error|timeout)|"
    r"不存在|已过期|无权访问|禁止访问|无效(?:链接|地址|令牌)|连接失败)", re.I)


class _Dead(Exception):
    def __init__(self, reason, status=None):
        super().__init__(reason)
        self.reason = reason
        self.status = status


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
    if not isinstance(entry, dict) or entry.get("v") != CACHE_VERSION:
        return False
    if "alive" not in entry:
        return False
    try:
        age = time.time() - float(entry["ts"])
    except (KeyError, TypeError, ValueError):
        return False
    ttl = TTL_SEC if entry.get("alive") else FAIL_TTL_SEC
    return 0 <= age <= ttl


def _read_url(url, deadline):
    remaining = deadline - time.monotonic()
    if remaining <= 0.05:
        raise _Dead("timeout")
    if not url.startswith(("http://", "https://")):
        raise _Dead("invalid_child_url")
    req = urllib.request.Request(url, headers={
        "User-Agent": _USER_AGENT,
        "Accept": "*/*",
        "Accept-Encoding": "identity",
        "Connection": "close",
    })
    try:
        with urllib.request.urlopen(req, timeout=remaining) as resp:
            status = resp.status
            if not 200 <= status < 300:
                raise _Dead(f"http_{status}", status)
            body = resp.read(READ_BYTES)
            return status, resp.geturl(), resp.headers.get("Content-Type", "").lower(), body
    except urllib.error.HTTPError as e:
        raise _Dead(f"http_{e.code}", e.code) from e
    except (urllib.error.URLError, socket.timeout, TimeoutError, OSError, ValueError) as e:
        raise _Dead("network") from e


def _text_prefix(body):
    return body.decode("utf-8", errors="replace").lstrip("\ufeff \t\r\n")


def _looks_like_error(body, content_type):
    text = _text_prefix(body[:4096])
    low = text.lstrip().lower()
    if low.startswith(("<", "{", "[")):
        return True
    if any(t in content_type for t in ("text/html", "application/json", "xml", "problem+")):
        return True
    if len(body) <= 4096 and _ERROR_TEXT_RE.search(text):
        return True
    return False


def _media_signature(body):
    if len(body) < 16:
        return False
    if body.startswith((b"FLV\x01", b"ID3", b"OggS", b"\x1a\x45\xdf\xa3",
                        b"\x00\x00\x01\xba", b"\x00\x00\x01\xb3")):
        return True
    # TS 至少校验两个连续包的同步字节，避免把以 G 开头的文本当成视频流。
    if body[0] == 0x47 and any(
            len(body) > size and body[size] == 0x47 for size in (188, 192, 204)):
        return True
    if len(body) > 12 and body[4:8] in (b"ftyp", b"moov", b"mdat", b"styp", b"sidx"):
        return True
    if body.startswith(b"RIFF") and body[8:12] in (b"AVI ", b"WAVE"):
        return True
    return body[0] == 0xFF and (body[1] & 0xE0) == 0xE0


def _mostly_text(body):
    sample = body[:512]
    if not sample:
        return True
    printable = sum(b in (9, 10, 13) or 32 <= b < 127 for b in sample)
    return printable / len(sample) > 0.85


def _playlist_lines(body):
    return [line.strip() for line in _text_prefix(body).splitlines() if line.strip()]


def _variant_urls(lines):
    urls = []
    take_next = False
    for line in lines:
        if line.startswith("#EXT-X-STREAM-INF"):
            take_next = True
            continue
        if take_next and not line.startswith("#"):
            urls.append(line)
            take_next = False
        elif line.startswith("#"):
            continue
    return urls


def _segment_urls(lines):
    if not any(line.startswith(("#EXTINF", "#EXT-X-TARGETDURATION")) for line in lines):
        return []
    return [line for line in lines if not line.startswith("#")]


def _inspect(url, deadline, depth=0):
    status, final_url, content_type, body = _read_url(url, deadline)
    if not body:
        raise _Dead("empty", status)
    text = _text_prefix(body)
    path = urllib.parse.urlparse(final_url).path.lower()
    is_playlist = text.startswith("#EXTM3U")
    if is_playlist:
        if depth >= 3:
            raise _Dead("playlist_depth", status)
        lines = _playlist_lines(body)
        variants = _variant_urls(lines)
        segments = _segment_urls(lines)
        if variants:
            # 多变体列表至少一条子线路必须真正可取流。
            for child in dict.fromkeys(variants[:2]):
                try:
                    _inspect(urllib.parse.urljoin(final_url, child), deadline, depth + 1)
                    return status
                except _Dead:
                    continue
            raise _Dead("playlist_variant", status)
        if segments:
            candidates = list(dict.fromkeys([segments[0], segments[-1]]))
            try:
                for segment in candidates:
                    _inspect(urllib.parse.urljoin(final_url, segment), deadline, depth + 1)
            except _Dead as e:
                raise _Dead("playlist_segment", status) from e
            return status
        raise _Dead("playlist_empty", status)
    if path.endswith((".m3u8", ".m3u")) or "mpegurl" in content_type:
        raise _Dead("playlist_invalid", status)
    if _looks_like_error(body, content_type):
        raise _Dead("error_page", status)
    if _media_signature(body):
        return status
    # 加密分片等没有固定文件头，但媒体 Content-Type + 非文本内容仍可确认。
    if (content_type.startswith(("video/", "audio/")) or
            "octet-stream" in content_type) and not _mostly_text(body):
        return status
    raise _Dead("not_media", status)


def _probe(url: str) -> dict:
    """单条内容级探测；播放列表的所有子请求共享同一超时预算。"""
    t0 = time.monotonic()
    status = None
    try:
        status = _inspect(url, t0 + TIMEOUT)
        alive, reason = True, "ok"
    except _Dead as e:
        alive, reason, status = False, e.reason, e.status
    except Exception:
        alive, reason = False, "exception"
    return {
        "alive": alive, "status": status, "reason": reason,
        "rt": round(time.monotonic() - t0, 3), "ts": time.time(),
        "v": CACHE_VERSION,
    }


def validate_urls(items, use_cache=True, workers=None, budget=None, max_items=None):
    """返回 {url: 结果}，只包含命中有效缓存或本轮实际覆盖的地址。"""
    workers = workers or WORKERS
    budget = BUDGET_SEC if budget is None else budget
    max_items = MAX_ITEMS if max_items is None else max_items

    from speed_test_lite import _uniq_urls
    uniq_urls = _uniq_urls(items)
    results, pending = {}, []
    for url in uniq_urls:
        entry = _CACHE.get(url) if use_cache else None
        if entry is not None and _cache_valid(entry):
            results[url] = entry
        else:
            pending.append(url)

    if max_items >= 0 and len(pending) > max_items:
        random.shuffle(pending)
        print(f"[VALIDATE] 待探测 {len(pending)} 条 > 上限 {max_items}，"
              f"本轮随机采样 {max_items} 条（未覆盖项保守保留）")
        pending = pending[:max_items]

    t0 = time.time()
    done = 0
    if pending and budget > 0:
        print(f"[VALIDATE] 本轮内容探测 {len(pending)} 条：并发 {workers}，"
              f"单条总上限 {TIMEOUT}s，批次预算 {budget:.0f}s")
        deadline = time.monotonic() + budget
        ex = futures.ThreadPoolExecutor(max_workers=workers)
        try:
            fut_map = {ex.submit(_probe, url): url for url in pending}
            for fut in futures.as_completed(fut_map):
                url = fut_map[fut]
                done += 1
                try:
                    data = fut.result()
                except Exception:
                    data = {"alive": False, "status": None, "reason": "exception",
                            "ts": time.time(), "v": CACHE_VERSION}
                _CACHE[url] = data
                results[url] = data
                if done % SAVE_EVERY == 0 and use_cache:
                    _save_disk(_CACHE)
                if time.monotonic() > deadline:
                    print(f"[VALIDATE] 时间预算耗尽，剩余 {len(pending) - done} 条留待下次")
                    for f in fut_map:
                        f.cancel()
                    break
        finally:
            ex.shutdown(wait=False, cancel_futures=True)

    if use_cache:
        _save_disk(_CACHE)
    dead = sum(1 for value in results.values() if not value.get("alive"))
    print(f"[VALIDATE-LITE] 覆盖 {len(results)} 条（本轮实测 {done}），"
          f"判死 {dead} 条，耗时 {time.time() - t0:.0f}s")
    return results


if __name__ == "__main__":
    import sys
    urls = sys.argv[1:] or ["https://example.com"]
    for url, result in validate_urls([(f"ch{i}", u) for i, u in enumerate(urls)]).items():
        print(f"alive={result.get('alive')} status={result.get('status')} "
              f"reason={result.get('reason')} {url}")
