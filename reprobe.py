#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""对初步判定为死链的条目进行多次复探，排除瞬时故障/限流误判"""
import json, time, warnings, socket
import requests
warnings.filterwarnings("ignore")

REPORT = "/workspace/report.json"
OUT = "/workspace/reprobe.json"

UA_TVBOX = "okhttp/3.15"
UA_BROWSER = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"

CONFIG_MARKERS = ['"sites"','"lives"','"spider"','"video"','"parses"','"wallpaper"','"logo"','"doh"','解析','直播','点播']

def looks_alive(text, status):
    low = (text or "").lower()
    if status and status >= 400:
        return False
    if any(m in low for m in CONFIG_MARKERS):
        return True
    try:
        obj = json.loads(text)
        if isinstance(obj,(dict,list)) and len(text) > 60:
            return True
    except Exception:
        pass
    return False

def dns_ok(url):
    from urllib.parse import urlparse
    host = urlparse(url).hostname
    try:
        socket.gethostbyname(host)
        return True
    except Exception as e:
        return f"DNS失败:{e}"

def try_fetch(url, ua, timeout=20):
    try:
        r = requests.get(url, timeout=timeout, headers={"User-Agent":ua},
                         verify=False, allow_redirects=True)
        text = r.content.decode("utf-8","replace")
        alive = looks_alive(text, r.status_code)
        return {"ok": True, "status": r.status_code, "alive": alive,
                "len": len(r.content), "final": r.url[:90],
                "head": text[:120].replace("\n"," ")}
    except Exception as e:
        return {"ok": False, "err": f"{type(e).__name__}:{str(e)[:70]}"}

def main():
    rep = json.load(open(REPORT, encoding="utf-8"))
    dead = rep["dead_list"]
    print(f"复探 {len(dead)} 条可疑死链，每条 3 轮...\n")
    results = []
    for item in dead:
        url = item["url"]; name = item["name"]
        dns = dns_ok(url)
        attempts = []
        for i in range(3):
            ua = UA_TVBOX if i == 0 else UA_BROWSER
            a = try_fetch(url, ua)
            a["ua"] = "tvbox" if ua == UA_TVBOX else "browser"
            attempts.append(a)
            print(f"  [{name}] round{i+1} ua={a['ua']} -> " +
                  (f"status={a['status']} alive={a['alive']} len={a['len']}" if a["ok"] else a["err"]))
            time.sleep(3)
        # 任一round判定alive => 复活
        revived = any(a.get("alive") for a in attempts)
        final_status = [a.get("status") for a in attempts if a.get("ok")]
        results.append({"name":name,"url":url,"dns":dns,"attempts":attempts,
                        "revived":revived, "statuses":final_status})
        print(f"  => 复活={revived}  dns={dns}\n")
    json.dump(results, open(OUT,"w",encoding="utf-8"), ensure_ascii=False, indent=2)
    revived_cnt = sum(1 for r in results if r["revived"])
    print(f"复探结束: 复活 {revived_cnt} 条, 仍死 {len(results)-revived_cnt} 条 -> {OUT}")

if __name__ == "__main__":
    main()
