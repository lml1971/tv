#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""核验可疑条目的真实响应内容"""
import json, warnings
import requests
warnings.filterwarnings("ignore")

targets = [
 ("酷佬", "https://gh-proxy.org/https://raw.githubusercontent.com/Jsnzkpg/Jsnzkpg/Jsnzkpg/Jsnzkpg"),
 ("南风(yoursmile66)", "https://gh-proxy.com/https://raw.githubusercontent.com/yoursmile66/TVBox/main/XC.json"),
 ("黄金(gitlab)", "https://gitlab.com/lzc1021lzc/hjfggzs.hjys/-/raw/main/hjys.free.json"),
 ("道长(gitlab)", "https://gitlab.com/duomv/dzhipy/-/raw/main/index.json"),
 ("欧歌2", "https://xn--dkw0c.v.nxog.top/m/"),
 ("如意(gitee)", "https://gitee.com/wynp/ys/raw/master/yc.json"),
 ("省心(catvod)", "https://iptv.catvod.com/catvod.json"),
]
s = requests.Session()
s.headers.update({"User-Agent":"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"})
for name, url in targets:
    print("="*80)
    print(f"### {name}\n{url}")
    try:
        r = s.get(url, timeout=25, verify=False, allow_redirects=True)
        body = r.content
        text = body.decode("utf-8","replace")
        print(f"status={r.status_code} len={len(body)} ct={r.headers.get('content-type')} final={r.url[:80]}")
        # json parse test
        try:
            obj = json.loads(text)
            print(f"JSON解析: 成功 -> 类型={type(obj).__name__}", end="")
            if isinstance(obj, dict):
                print(f" 顶层键={list(obj.keys())[:12]}")
            else:
                print()
        except Exception as e:
            print(f"JSON解析: 失败 ({str(e)[:60]})")
        # markers
        low = text.lower()
        markers = ['"sites"','"lives"','"spider"','"video"','"parses"','"wallpaper"','"logo"','"doh"','解析','直播','点播','"key"','"api"']
        hit = [m for m in markers if m in low]
        print(f"配置关键字命中: {hit}")
        print(f"含'404'子串: {'404' in low} | 含'not found': {'not found' in low} | 含'<html': {'<html' in low} | 含'#extm3u': {'#extm3u' in low}")
        print("--- 前 400 字符 ---")
        print(text[:400].replace("\n"," "))
        print()
    except Exception as e:
        print(f"请求失败: {type(e).__name__}: {str(e)[:100]}")
