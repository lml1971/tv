#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""最终校验：支持 明文JSON / hex编码 / base64编码 三种 TVBox 配置形态"""
import json, re, base64, warnings
from concurrent.futures import ThreadPoolExecutor, as_completed
import requests
warnings.filterwarnings("ignore")

SRC = "/workspace/maoge.txt"
OUT = "/workspace/final_report.json"

QUOTED = ['"sites"','"lives"','"spider"','"video"','"parses"','"wallpaper"','"logo"',
          '"doh"','"hosts"','"flags"','"site_urls"','"key"','"api"','"parse"','"ads"']
CN = ['解析','直播','点播']

def try_json(s):
    try:
        obj = json.loads(s)
        return isinstance(obj, (dict, list))
    except Exception:
        return False

def decode_hex(text):
    t = text.strip()
    if len(t) >= 40 and len(t) % 2 == 0 and re.fullmatch(r'[0-9a-fA-F]+', t):
        try:
            dec = bytes.fromhex(t).decode("utf-8", "replace")
            return dec if try_json(dec) else None
        except Exception:
            return None
    return None

def decode_b64(text):
    t = text.strip()
    if len(t) >= 40 and re.fullmatch(r'[A-Za-z0-9+/=\s]+', t):
        try:
            dec = base64.b64decode(t, validate=False).decode("utf-8", "replace")
            return dec if try_json(dec) else None
        except Exception:
            return None
    return None

def validate(text, status, ct):
    t = (text or "")
    low = t.lower()
    if status and status >= 400:
        return False, f"HTTP {status}"
    # image / binary non-text
    if ct.startswith("image/") or t[:4] in (b"\x89PNG",) or t.startswith("\x89PNG"):
        return False, "返回图片(非配置)"
    # m3u8 placeholder
    if "#extm3u" in low:
        return False, "跳转M3U8占位(非配置)"
    # tiny
    if len(t) < 40:
        return False, f"内容过短({len(t)})"
    # 1) plain JSON
    if try_json(t):
        return True, "明文JSON"
    # 2) hex encoded
    dec = decode_hex(t)
    if dec:
        return True, "hex编码配置"
    # 3) base64 encoded
    dec = decode_b64(t)
    if dec:
        return True, "base64编码配置"
    # 4) error / blocked page
    for p in ['repository has been blocked','rate limit exceeded','403 forbidden',
              '404 not found','<title>404','<title>403','页面不存在','域名']:
        if p in low:
            return False, f"错误页({p})"
    # 5) marker fallback (weak)
    q_hit = [m for m in QUOTED if m in low]
    cn_hit = [m for m in CN if m in t]
    is_html = ("<html" in low or "<!doctype html" in low)
    if (len(q_hit) >= 2 or (q_hit and not is_html)) and not is_html:
        return True, f"关键字匹配({','.join(q_hit[:3])})"
    if is_html:
        return False, "HTML页面(非JSON配置)"
    if q_hit or cn_hit:
        return True, f"弱匹配({','.join((q_hit+cn_hit)[:3])})-存疑"
    return False, "未识别出配置内容"

def fetch(item):
    url = item["url"]; name = item.get("name","")
    headers = {"User-Agent":"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
    try:
        r = requests.get(url, timeout=22, headers=headers, verify=False, allow_redirects=True)
        text = r.content.decode("utf-8","replace")
        alive, reason = validate(text, r.status_code, r.headers.get("content-type",""))
        return {"name":name,"url":url,"alive":alive,"reason":reason,
                "status":r.status_code,"len":len(r.content),
                "ct":r.headers.get("content-type","")}
    except Exception as e:
        return {"name":name,"url":url,"alive":False,"reason":f"无法访问:{type(e).__name__}",
                "status":None,"len":0,"ct":""}

def main():
    data = json.load(open(SRC, encoding="utf-8"))
    urls = data["urls"]
    print(f"最终校验 {len(urls)} 条...\n")
    res = []
    with ThreadPoolExecutor(max_workers=6) as ex:
        futs = [ex.submit(fetch, it) for it in urls]
        for f in as_completed(futs):
            r = f.result(); res.append(r)
    order = {it["url"]:i for i,it in enumerate(urls)}
    res.sort(key=lambda r: order.get(r["url"],9999))
    alive=[r for r in res if r["alive"]]; dead=[r for r in res if not r["alive"]]
    for r in res:
        m="✓" if r["alive"] else "✗"
        print(f"{m} [{r['status']}] {r['name']:<22} {r['reason']}")
    print(f"\n活链 {len(alive)} / 死链 {len(dead)} / 总计 {len(res)}")
    suspicious = [r for r in alive if "存疑" in r["reason"]]
    if suspicious:
        print("\n=== 存疑(弱匹配)条目，建议人工复核 ===")
        for r in suspicious:
            print(f"  {r['name']}  {r['url']}  ({r['reason']})")
    json.dump({"alive":alive,"dead":dead}, open(OUT,"w",encoding="utf-8"), ensure_ascii=False, indent=2)

if __name__ == "__main__":
    main()
