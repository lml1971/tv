#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""离线分析缓存的响应体，判定死活"""
import json, re, base64, os

CACHE = "/workspace/cache.json"
SRC = "/workspace/maoge.txt"
OUT = "/workspace/final.json"

QUOTED = ['"sites"','"lives"','"spider"','"video"','"parses"','"wallpaper"','"logo"',
          '"doh"','"hosts"','"flags"','"site_urls"','"key"','"api"','"parse"','"ads"','"rules"']

def try_json(s):
    try:
        obj = json.loads(s)
        return isinstance(obj,(dict,list))
    except Exception:
        return False

def body_text(path):
    try:
        with open(path,"rb") as f:
            b = f.read()
        return b.decode("utf-8","replace")
    except Exception:
        return ""

def validate(text, status, ct):
    low = text.lower()
    # image: 按真实文件头判断，不依赖 content-type（避免误判带注释的 JSON）
    if text.startswith("\x89PNG") or text.startswith("\xff\xd8\xff") or text.startswith("GIF8"):
        return False, "返回图片"
    if "#extm3u" in low:
        return False, "M3U8占位"
    if len(text) < 40:
        return False, f"过短({len(text)})"
    # 去掉 BOM 和行首 // 注释后再尝试 JSON 解析
    cleaned = text.lstrip("\ufeff\n\r\t ")
    cleaned = re.sub(r"^//[^\n]*\n", "", cleaned)
    if try_json(text) or try_json(cleaned):
        return True, "明文JSON"
    t = text.strip()
    # hex 解密配置：大体积纯 hex（TVBox 内置解密，解码后不一定是明文 JSON）
    if len(t) >= 200 and re.fullmatch(r"[0-9a-fA-F]+", t):
        return True, "hex加密配置"
    # base64 加密配置：大体积纯 base64 字符
    if len(t) >= 200 and re.fullmatch(r"[A-Za-z0-9+/=\s]+", t):
        return True, "b64加密配置"
    # hex/b64 能解出 JSON 的（更严格的一种）
    if len(t)>=40 and len(t)%2==0 and re.fullmatch(r"[0-9a-fA-F]+", t):
        try:
            if try_json(bytes.fromhex(t).decode("utf-8","replace")):
                return True, "hex编码"
        except Exception:
            pass
    if len(t)>=40 and re.fullmatch(r"[A-Za-z0-9+/=\s]+", t):
        try:
            if try_json(base64.b64decode(t, validate=False).decode("utf-8","replace")):
                return True, "b64编码"
        except Exception:
            pass
    # hard error patterns (safe ones)
    for p in ['repository has been blocked','rate limit exceeded','403 forbidden',
              '404 not found','<title>404','<title>403','页面不存在','找不到页面','cannot get']:
        if p in low:
            return False, f"错误页:{p}"
    q_hit = [m for m in QUOTED if m in low]
    is_html = ("<!doctype html" in low or re.search(r"<html[\s>]", low))
    if len(q_hit) >= 2 and not is_html:
        return True, f"关键字({','.join(q_hit[:3])})"
    if q_hit and not is_html and status and 200<=status<300:
        return True, f"关键字({','.join(q_hit[:3])})"
    if is_html:
        return False, "HTML页面"
    return False, "未识别配置"

def main():
    cache = json.load(open(CACHE, encoding="utf-8"))
    src = json.load(open(SRC, encoding="utf-8"))
    name_map = {it["url"]: it.get("name","") for it in src["urls"]}
    rows = []
    for item in cache:
        best = None
        for a in item["attempts"]:
            if not a.get("ok"):
                continue
            text = body_text(a["path"])
            alive, reason = validate(text, a["status"], a.get("ct",""))
            rec = {"alive":alive,"reason":reason,"status":a["status"],
                   "len":a["len"],"text":text,"ct":a.get("ct","")}
            if best is None or (alive and not best["alive"]) or (alive==best["alive"] and a["len"]>best["len"]):
                best = rec
        if best is None:
            # all attempts failed (network)
            errs = [a.get("err","?") for a in item["attempts"] if not a.get("ok")]
            best = {"alive":False,"reason":f"网络失败:{errs[0] if errs else '?'}","status":None,"len":0,"text":"","ct":""}
        rows.append({"idx":item["idx"],"name":item["name"],"url":item["url"],**best})
    rows.sort(key=lambda r:r["idx"])
    alive=[r for r in rows if r["alive"]]; dead=[r for r in rows if not r["alive"]]
    print("="*90)
    for r in rows:
        m="✓活" if r["alive"] else "✗死"
        print(f"{m} [{r['status']}] {r['name']:<24} {r['reason']:<22} len={r['len']}")
    print("="*90)
    print(f"\n活链 {len(alive)}  死链 {len(dead)}  总计 {len(rows)}")
    print("\n########## 死链候选响应体预览（人工复核）##########")
    for r in dead:
        print(f"\n--- {r['name']}  ({r['url']})  reason={r['reason']} status={r['status']} len={r['len']} ---")
        print(r["text"][:300].replace("\n"," "))
    json.dump({"alive":[{"name":r["name"],"url":r["url"],"reason":r["reason"]} for r in alive],
               "dead":[{"name":r["name"],"url":r["url"],"reason":r["reason"],"preview":r["text"][:200]} for r in dead]},
              open(OUT,"w",encoding="utf-8"), ensure_ascii=False, indent=2)
    print(f"\n-> {OUT}")

if __name__ == "__main__":
    main()
