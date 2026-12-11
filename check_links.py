#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""智能检测 TVBox 接口源链接死活"""
import json, re, sys, time, warnings
from concurrent.futures import ThreadPoolExecutor, as_completed
import requests

warnings.filterwarnings("ignore")

SRC = "/workspace/maoge.txt"
REPORT = "/workspace/report.json"
TIMEOUT = 22
WORKERS = 6
RETRIES = 1

CONFIG_MARKERS = [
    '"sites"', '"lives"', '"spider"', '"video"', '"parses"', '"wallpaper"',
    '"logo"', '"doh"', '"hosts"', '"flags"', '"rule"', '"site_urls"',
    '解析', '直播', '点播', '"key"', '"api"',
]
DEAD_PATTERNS = [
    'not found', '404', '页面不存在', '找不到该', '无法访问', '无法找到',
    '域名出售', '域名售卖', '此域名', 'parking', 'for sale',
    'access denied', 'permission denied', 'bad gateway', '502', '503',
    'service unavailable', 'connection timed out',
]

def classify(text, status, ct):
    t = (text or "")[:200000]
    low = t.lower()
    reasons = []
    # size
    if len(t) < 60:
        return False, f"内容过短({len(t)}B)"
    # HTTP error
    if status and status >= 400:
        return False, f"HTTP {status}"
    # m3u8 video placeholder (catvod redirect case)
    if "#extm3u" in low or "#extinf" in low:
        if not any(m in low for m in CONFIG_MARKERS):
            return False, "返回M3U8视频流占位(非配置)"
    # JSON parse success
    parsed_json = False
    try:
        obj = json.loads(t)
        if isinstance(obj, (dict, list)):
            parsed_json = True
    except Exception:
        parsed_json = False
    # config markers
    has_marker = any(m in low for m in CONFIG_MARKERS)
    # error page patterns
    err_hit = [p for p in DEAD_PATTERNS if p in low]
    if err_hit and not has_marker:
        return False, f"错误页特征: {err_hit[0]}"
    # HTML landing page without config
    if ("<!doctype html" in low or re.search(r"<html[\s>]", low)) and not has_marker and not parsed_json:
        return False, "HTML落地页(无配置内容)"
    # success: valid json or has markers
    if parsed_json or has_marker:
        if parsed_json:
            return True, "有效JSON配置"
        return True, "含配置关键字"
    # default: 200 + non-trivial + non-html -> treat alive but uncertain
    if status and 200 <= status < 400:
        return True, "200但未识别出配置(存疑保留)"
    return False, f"未通过校验 status={status}"

def probe(item):
    url = item["url"]
    name = item.get("name","")
    headers = {"User-Agent":"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"}
    last_err = None
    for attempt in range(RETRIES + 1):
        try:
            r = requests.get(url, timeout=TIMEOUT, headers=headers,
                             verify=False, allow_redirects=True)
            try:
                text = r.content.decode("utf-8", errors="replace")
            except Exception:
                text = ""
            alive, reason = classify(text, r.status_code, r.headers.get("content-type",""))
            return {
                "name": name, "url": url, "alive": alive, "reason": reason,
                "status": r.status_code, "final_url": r.url,
                "length": len(r.content),
                "content_type": r.headers.get("content-type",""),
            }
        except requests.exceptions.Timeout:
            last_err = "连接超时"
        except requests.exceptions.ConnectionError as e:
            last_err = f"连接失败: {str(e)[:80]}"
        except Exception as e:
            last_err = f"{type(e).__name__}: {str(e)[:80]}"
        time.sleep(1)
    return {"name": name, "url": url, "alive": False, "reason": f"无法访问({last_err})",
            "status": None, "final_url": None, "length": 0, "content_type": ""}

def main():
    with open(SRC, encoding="utf-8") as f:
        data = json.load(f)
    urls = data["urls"]
    print(f"共 {len(urls)} 条链接，开始检测...")
    results = []
    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        futs = {ex.submit(probe, it): it for it in urls}
        for i, fut in enumerate(as_completed(futs), 1):
            res = fut.result()
            results.append(res)
            mark = "✓活" if res["alive"] else "✗死"
            print(f"[{i:>3}/{len(urls)}] {mark} [{res['status']}] {res['name']} -> {res['reason']}")
    # preserve original order
    order = {it["url"]: i for i, it in enumerate(urls)}
    results.sort(key=lambda r: order.get(r["url"], 9999))
    alive = [r for r in results if r["alive"]]
    dead = [r for r in results if not r["alive"]]
    out = {
        "total": len(results),
        "alive": len(alive),
        "dead": len(dead),
        "alive_list": alive,
        "dead_list": dead,
    }
    with open(REPORT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(f"\n完成: 活链 {len(alive)} / 死链 {len(dead)} / 总计 {len(results)}")
    print(f"报告已保存: {REPORT}")

if __name__ == "__main__":
    main()
