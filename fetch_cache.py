#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""多次抓取并缓存响应体，供离线判定"""
import json, os, time, warnings
from concurrent.futures import ThreadPoolExecutor, as_completed
import requests
warnings.filterwarnings("ignore")

SRC = "/workspace/maoge.txt"
CACHE = "/workspace/cache.json"
BDIR = "/workspace/bodies"
os.makedirs(BDIR, exist_ok=True)

UAS = [
 "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36",
 "okhttp/3.15",
 "Mozilla/5.0 (Linux; Android 11) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/110 Mobile Safari/537.36",
 "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0",
]

def fetch_once(url, ua, idx, att):
    try:
        r = requests.get(url, timeout=22, headers={"User-Agent":ua},
                         verify=False, allow_redirects=True)
        body = r.content
        path = os.path.join(BDIR, f"{idx}_{att}.bin")
        with open(path, "wb") as f:
            f.write(body[:300000])
        return {"ok":True,"status":r.status_code,"len":len(body),
                "ct":r.headers.get("content-type",""),"path":path,"ua":ua}
    except Exception as e:
        return {"ok":False,"err":f"{type(e).__name__}:{str(e)[:60]}","ua":ua}

def worker(args):
    idx, item = args
    url = item["url"]; name = item.get("name","")
    attempts = []
    for att, ua in enumerate(UAS):
        a = fetch_once(url, ua, idx, att)
        attempts.append(a)
        if att < len(UAS)-1:
            time.sleep(2)
    return {"idx":idx,"name":name,"url":url,"attempts":attempts}

def main():
    data = json.load(open(SRC, encoding="utf-8"))
    urls = data["urls"]
    print(f"抓取 {len(urls)} 条，每条 {len(UAS)} 次...")
    out = []
    with ThreadPoolExecutor(max_workers=5) as ex:
        futs = [ex.submit(worker,(i,it)) for i,it in enumerate(urls)]
        done=0
        for f in as_completed(futs):
            r = f.result(); out.append(r); done+=1
            if done%10==0: print(f"  进度 {done}/{len(urls)}")
    out.sort(key=lambda x:x["idx"])
    json.dump(out, open(CACHE,"w",encoding="utf-8"), ensure_ascii=False, indent=2)
    print(f"缓存完成 -> {CACHE}，响应体在 {BDIR}")

if __name__ == "__main__":
    main()
