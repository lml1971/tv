#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""geo_lite.py —— 线路宿主机归属地 / 运营商查询（只作排序先验，失败即降级）。

★ 为什么需要
    工作流跑在 GitHub 的海外 runner 上，「首包快 + 深度校验通过」只能证明
    该 runner 到源站可达。一批寄居在美国机房的转播源，在国内（例如山西
    电信）早已 502 / 不可达，却因为 runner 侧的 TTFB 只有 20ms，被排到每个
    频道的第 1 条。播放器默认只打开第一条，于是「第一条永远打不开」。

    这里给排序补一个来源先验：国内宿主 → 归属未知 → 境外宿主。
    只影响顺序、不影响去留；港澳台分组不参与处置（见 rank_lite）。

★ 做法
    · 主机名解析成 IPv4（socket.getaddrinfo）；
    · 批量查国家码 / 运营商（ip-api.com 免费批量接口，100 个 IP 一次请求）；
    · 结果缓存 30 天（地理归属几乎不变），落盘 geo_cache.json 跨轮复用；
    · 任何异常（DNS 失败、接口超时、限流、返回异常）都退化为「未知」，
      绝不阻断聚合；normalize / ci_assert 只读缓存，零网络。

环境变量：
    DISABLE_GEO        1=关闭归属查询（全部按「未知」排序）
    GEO_CACHE          缓存文件            默认 geo_cache.json
    GEO_API            批量查询接口        默认 ip-api 免费批量接口
    GEO_TTL            缓存有效期（秒）    默认 30 天
    GEO_TIMEOUT        单次接口超时（秒）  默认 8
    GEO_MAX_ITEMS      单轮最多查询 IP 数  默认 1200
    GEO_BUDGET_SEC     单轮总耗时上限（秒）默认 90
    GEO_DNS_WORKERS    主机名解析并发      默认 24
"""
import ipaddress
import json
import os
import re
import socket
import time
import urllib.parse
import urllib.request
import concurrent.futures as futures

CACHE_FILE = os.environ.get("GEO_CACHE", "geo_cache.json")
API = os.environ.get(
    "GEO_API", "http://ip-api.com/batch?fields=countryCode,isp,query")
TTL_SEC = float(os.environ.get("GEO_TTL", str(30 * 24 * 3600)))
TIMEOUT = float(os.environ.get("GEO_TIMEOUT", "8"))
MAX_ITEMS = int(os.environ.get("GEO_MAX_ITEMS", "1200"))
BUDGET_SEC = float(os.environ.get("GEO_BUDGET_SEC", "90"))
DNS_WORKERS = int(os.environ.get("GEO_DNS_WORKERS", "24"))
DISABLED = os.environ.get("DISABLE_GEO", "0").lower() in ("1", "true", "yes")
CACHE_VERSION = 1

_USER_AGENT = "Mozilla/5.0 (compatible; IPTV-Geo/1.0)"
_IPV4_RE = re.compile(r"^\d{1,3}(?:\.\d{1,3}){3}$")


# ==================== 缓存 ====================

def _load_disk() -> dict:
    """返回 {"v", "hosts": {host: ip}, "ips": {ip: {cc, isp, ts}}}。"""
    try:
        with open(CACHE_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception:
        data = None
    if not isinstance(data, dict) or data.get("v") != CACHE_VERSION:
        return {"v": CACHE_VERSION, "hosts": {}, "ips": {}}
    if not isinstance(data.get("hosts"), dict):
        data["hosts"] = {}
    if not isinstance(data.get("ips"), dict):
        data["ips"] = {}
    return data


def _save_disk(data: dict):
    tmp = CACHE_FILE + ".tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False)
        os.replace(tmp, CACHE_FILE)
    except Exception:
        pass


_CACHE = _load_disk()


def _entry_valid(entry) -> bool:
    if not isinstance(entry, dict):
        return False
    try:
        age = time.time() - float(entry.get("ts") or 0)
    except (TypeError, ValueError):
        return False
    return 0 <= age <= TTL_SEC


def _public_ip(ip: str):
    """返回可用 IPv4；私网 / 保留 / 非法地址返回 None（不做归属查询）。"""
    try:
        addr = ipaddress.ip_address(ip)
    except ValueError:
        return None
    if addr.version != 4 or addr.is_private or addr.is_loopback or addr.is_reserved:
        return None
    return str(addr)


# ==================== 解析与查询 ====================

def _host_of(url: str):
    try:
        host = urllib.parse.urlsplit(url).hostname
    except ValueError:
        return None
    return host.lower() if host else None


def _resolve_host(host: str):
    if _IPV4_RE.match(host):
        return host
    try:
        infos = socket.getaddrinfo(host, None, socket.AF_INET)
    except Exception:
        return None
    for info in infos:
        ip = info[4][0] if len(info) > 4 and info[4] else None
        if ip and _IPV4_RE.match(ip):
            return ip
    return None


def _lookup(ips) -> dict:
    """批量查国家码 / 运营商；返回 {ip: entry}。任何异常都返回已拿到的部分。"""
    out = {}
    for start in range(0, len(ips), 100):
        chunk = ips[start:start + 100]
        try:
            req = urllib.request.Request(
                API, data=json.dumps(chunk).encode("utf-8"),
                headers={"Content-Type": "application/json",
                         "User-Agent": _USER_AGENT})
            with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
                data = json.loads(resp.read().decode("utf-8", errors="ignore"))
        except Exception:
            break
        if not isinstance(data, list):
            break
        for item in data:
            if not isinstance(item, dict):
                continue
            ip = item.get("query")
            if not ip:
                continue
            out[ip] = {
                "cc": (item.get("countryCode") or "").upper() or None,
                "isp": item.get("isp") or "",
                "ts": time.time(),
            }
    return out


def _resolve_hosts(hosts):
    """并发解析主机名；返回 {host: ip}。受 GEO_MAX_ITEMS / GEO_BUDGET_SEC 约束。"""
    pending = [h for h in hosts if h not in _CACHE["hosts"]]
    if MAX_ITEMS >= 0 and len(pending) > MAX_ITEMS:
        pending = pending[:MAX_ITEMS]
    if not pending:
        return
    deadline = time.time() + BUDGET_SEC
    ex = futures.ThreadPoolExecutor(max_workers=DNS_WORKERS)
    try:
        fut_map = {ex.submit(_resolve_host, h): h for h in pending}
        for fut in futures.as_completed(fut_map):
            host = fut_map[fut]
            try:
                ip = fut.result()
            except Exception:
                ip = None
            if ip:
                _CACHE["hosts"][host] = ip
            if time.time() > deadline:
                for f in fut_map:
                    f.cancel()
                break
    finally:
        ex.shutdown(wait=False, cancel_futures=True)


def _resolve_ips(hosts):
    """补齐本轮相关主机名对应的、未查询或已过期的 IP 归属。"""
    todo = []
    for host in hosts:
        ip = _CACHE["hosts"].get(host)
        if not ip or not _public_ip(ip):
            continue
        if _entry_valid(_CACHE["ips"].get(ip)):
            continue
        if ip not in todo:
            todo.append(ip)
    if MAX_ITEMS >= 0 and len(todo) > MAX_ITEMS:
        todo = todo[:MAX_ITEMS]
    if not todo:
        return 0
    found = _lookup(todo)
    _CACHE["ips"].update(found)
    return len(found)


def _entries_for(urls) -> dict:
    """按 URL 取出缓存中仍有效的归属信息（无网络）。"""
    out = {}
    for url in dict.fromkeys(u for u in urls if u):
        host = _host_of(url)
        if not host:
            continue
        ip = _CACHE["hosts"].get(host)
        entry = _CACHE["ips"].get(ip) if ip else None
        if entry and _entry_valid(entry):
            out[url] = entry
    return out


def resolve_urls(urls) -> dict:
    """联网补齐归属信息并返回 {url: {"cc": "CN", "isp": "...", ...}}。

    只处理 http(s)；失败一律降级为空结果，调用方按「未知」排序。
    """
    urls = [u for u in urls if u and u.startswith(("http://", "https://"))]
    if DISABLED or not urls:
        return _entries_for(urls)
    try:
        hosts = []
        for url in urls:
            host = _host_of(url)
            if host and host not in hosts:
                hosts.append(host)
        if MAX_ITEMS >= 0 and len(hosts) > MAX_ITEMS:
            hosts = hosts[:MAX_ITEMS]
        _resolve_hosts(hosts)
        _resolve_ips(hosts)
        _save_disk(_CACHE)
        out = _entries_for(urls)
        known = sum(1 for e in out.values() if e.get("cc"))
        foreign = sum(1 for e in out.values() if e.get("cc") not in (None, "CN"))
        print(f"[GEO] 归属查询覆盖 {len(out)} 条线路（已知 {known} 条，境外 {foreign} 条）")
        return out
    except Exception as e:
        print(f"[WARN] 归属查询异常，按「未知」排序: {e}")
        return _entries_for(urls)


def cached_urls(urls) -> dict:
    """只读缓存、零网络（normalize / ci_assert 使用）。"""
    try:
        return _entries_for(list(urls))
    except Exception:
        return {}


if __name__ == "__main__":
    import sys
    sample = sys.argv[1:] or ["http://www.cctv.com/"]
    for url, info in resolve_urls(sample).items():
        print(f"{info.get('cc')} {info.get('isp')} {url}")
