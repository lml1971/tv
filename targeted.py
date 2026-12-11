#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""针对性复探：gitlab限流 / 403防盗链 / DNS"""
import json, time, warnings, socket
import requests
warnings.filterwarnings("ignore")

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"

def dns(url):
    from urllib.parse import urlparse
    h = urlparse(url).hostname
    try:
        return socket.gethostbyname(h)
    except Exception as e:
        return f"DNS失败:{e}"

def get(url, headers=None, timeout=25):
    h = {"User-Agent":UA}
    if headers: h.update(headers)
    try:
        r = requests.get(url, timeout=timeout, headers=h, verify=False, allow_redirects=True)
        t = r.content.decode("utf-8","replace")
        return r.status_code, len(r.content), r.headers.get("content-type",""), t[:200].replace("\n"," ")
    except Exception as e:
        return None, 0, "", f"{type(e).__name__}:{str(e)[:60]}"

# 道长/黄金：间隔重试 gitlab
print("== 道长 (gitlab duomv/dzhipy) ==")
for i in range(5):
    s,l,ct,prev = get("https://gitlab.com/duomv/dzhipy/-/raw/main/index.json")
    print(f"  try{i+1}: status={s} len={l} ct={ct} {prev!r}")
    time.sleep(8)

print("\n== 黄金 (gitlab lzc1021lzc) ==")
for i in range(3):
    s,l,ct,prev = get("https://gitlab.com/lzc1021lzc/hjfggzs.hjys/-/raw/main/hjys.free.json")
    print(f"  try{i+1}: status={s} len={l} ct={ct} {prev!r}")
    time.sleep(8)

# 欧歌/欧歌2：加 Referer 多种
print("\n== 欧歌2 / 欧歌 (403, 加Referer) ==")
for url in ["https://xn--dkw0c.v.nxog.top/m/","http://a.nxog.top/m/"]:
    for ref in [None, "https://www.baidu.com/", "https://tvbox.com/", url]:
        hd = {"Referer":ref} if ref else None
        s,l,ct,prev = get(url, headers=hd)
        print(f"  {url} ref={ref} -> status={s} len={l} {prev!r}")
        time.sleep(1)

# 公子短剧 DNS
print("\n== 公子短剧 (乐哥.xyz) DNS ==")
print("  ", dns("https://乐哥.xyz/dj.json"))
print("  ", dns("https://xn--fjq53n.xyz/dj.json"))
