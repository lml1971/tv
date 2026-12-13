#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""output.py —— 语义分组、URL 去重、速度排序与双格式写出。

分组只走 classify_channel()：先识别频道名的强特征，再使用可识别的上游组名；
两者都无法判断时返回 None，由 build_groups() 直接舍弃，不再产出
「未分组」「其他」或任意上游组名。所有来源的同一频道合并到同一标准组。

build_groups() 是产物组装的唯一入口：归类后按 URL 全局去重（置顶区优先），
组内先按频道名排列，同一频道的多条线路再按首包速度排列。组间顺序由
GROUP_ORDER 固定，tv.txt 与 tv.m3u 始终使用同一份分组结果。

tv.m3u 在表头挂 EPG 节目单地址，并可写 tvg-id / tvg-logo；图标校验使用
LOGO_BUDGET_SEC 总预算，超时只省略剩余图标，不会拖住聚合任务。
"""

import json
import os
import re
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor

from speed_test_lite import speed_sort_key

M3U_HEAD = "#EXTM3U"
CENTRAL_GROUP = "央视频道"
_MGOU_GROUP = "茂哥TV"
_CENTRAL_RE = re.compile(r"^(CCTV|央视|CGTN|CETV|CHC|中国教育)", re.I)

# 唯一允许出现在产物中的普通分组；顺序就是最终展示顺序。
GROUP_ORDER = (
    "央视频道", "卫视频道", "地方频道",
    "香港频道", "台湾频道", "澳门频道", "国际频道",
    "体育频道", "电影频道", "新闻频道", "少儿频道", "纪实频道",
    "财经频道", "音乐频道", "广播频道", "戏曲频道", "教育频道",
    "社会与法频道", "生活频道",
)
CANONICAL_GROUPS = frozenset(GROUP_ORDER)
_GROUP_RANK = {name: i for i, name in enumerate(GROUP_ORDER, 1)}

# ==================== 节目单（EPG）====================
# 频道 id 即频道名（CCTV1 / CCTV5+ / 湖南卫视 …）
EPG_URL = "https://live.fanmingming.cn/e.xml"

_EPG_IDS = frozenset({
    "4K少儿专区", "4K纪实专区", "4K视界专区",
    "CCTV1", "CCTV2", "CCTV3", "CCTV4", "CCTV5", "CCTV5+", "CCTV6", "CCTV7",
    "CCTV8", "CCTV9", "CCTV10", "CCTV11", "CCTV12", "CCTV13", "CCTV14",
    "CCTV15", "CCTV16", "CCTV17", "CCTV4K", "CCTV8K",
    "CETV1", "CETV2", "CGTN英语", "CGTN法语", "CGTN西班牙语",
    "CHC动作电影", "CHC家庭影院", "CHC影迷电影",
    "SCTV2", "SCTV3", "SCTV4", "SCTV5", "SCTV7", "SCTV科教",
    "三沙卫视", "东南卫视", "东方卫视", "东方财经", "中国交通", "中国天气",
    "乐游", "书画频道", "云南卫视", "优漫卡通", "全球大片专区", "兵团卫视",
    "内蒙古卫视", "凤凰中文", "凤凰资讯", "动漫秀场", "动画", "北京卫视",
    "北京纪实科教", "华语影院专区", "卡酷少儿", "厦门卫视", "吉林卫视",
    "四川乡村", "四川卫视", "四海钓鱼", "天元围棋", "天津卫视", "宁夏卫视",
    "安多卫视", "安徽卫视", "宝宝动画专区", "家庭理财", "山东卫视",
    "山东教育卫视", "山西卫视", "峨眉电影", "广东卫视", "广西卫视",
    "康巴卫视", "延边卫视", "快乐垂钓", "戏曲精选专区", "新疆卫视",
    "星光院线专区", "梨园", "求索频道", "江苏卫视", "江西卫视", "河北卫视",
    "河南卫视", "法治天地", "浙江卫视", "海南卫视", "深圳卫视", "游戏风云",
    "湖北卫视", "湖南卫视", "热播剧场", "环球旅游", "甘肃卫视", "百变课堂专区",
    "看天下精选专区", "精彩影视", "经典电影", "西藏卫视", "谍战剧场专区",
    "财富天下", "贵州卫视", "辽宁卫视", "都市剧场", "重庆卫视", "金色学堂",
    "金鹰卡通", "金鹰纪实", "陕西卫视", "青春动漫专区", "青海卫视",
    "魅力时尚", "黑龙江卫视",
})

# ==================== 节目图标 ====================
LOGO_BASE = "https://tb.zbds.top/logo/"
_LOGO_UA = "Mozilla/5.0 (compatible; IPTV-Aggregator/2.0)"
_LOGO_TIMEOUT = float(os.environ.get("LOGO_TIMEOUT", "2"))
_LOGO_BUDGET_SEC = float(os.environ.get("LOGO_BUDGET_SEC", "20"))
_LOGO_WORKERS = 16
_logo_cache = {}  # 频道名 -> 图标地址 / None（进程内缓存）
_LOGO_CACHE_FILE = os.environ.get(
    "LOGO_CACHE_FILE", os.path.join(tempfile.gettempdir(), "iptv_logo_cache.json"))


def epg_id(name: str):
    """频道名 → 节目单 id（仅返回 EPG 中存在的 id，否则 None）。"""
    n = (name or "").strip()
    if not n:
        return None
    m = re.match(r"^CCTV\s*-?\s*(\d)\s*[Kk]\b", n)
    if m:
        return _pick(f"CCTV{m.group(1)}K")
    m = re.match(r"^CCTV\s*-?\s*(\d{1,2})\s*(\+)?", n, re.I)
    if m:
        return _pick(f"CCTV{int(m.group(1))}{'+' if m.group(2) else ''}")
    if re.match(r"^CGTN\s*-", n, re.I):
        return _pick("CGTN" + n.split("-", 1)[1].strip())
    if n.upper() == "CGTN":
        return _pick("CGTN英语")
    if re.match(r"^(CETV|CHC)", n, re.I):
        return _pick(n.replace("-", "").replace(" ", ""))
    return _pick(n)


def _pick(cid: str):
    return cid if cid in _EPG_IDS else None


def _logo_keys(name: str):
    """频道名 → 图标文件名的候选（按优先级）。"""
    n = (name or "").strip()
    m = re.match(r"^CCTV\s*-?\s*(\d)\s*[Kk]\b", n)
    if m:
        return [f"CCTV{m.group(1)}K"]
    m = re.match(r"^CCTV\s*-?\s*(\d{1,2})\s*(\+)?", n, re.I)
    if m:
        return [f"CCTV{int(m.group(1))}{'+' if m.group(2) else ''}"]
    if n.upper().startswith("CCTV"):
        body = n[4:].lstrip("- ").strip()
        return [f"CCTV{body}", f"CCTV-{body}"]
    if re.match(r"^(CETV|CHC)", n, re.I):
        return [n.replace("-", "").replace(" ", ""), n.replace(" ", "")]
    keys = [n]
    if " " in n:
        keys.append(n.replace(" ", ""))
    return keys


def _logo_exists(url: str) -> bool:
    """HEAD 校验图标是否存在；404 直接判无，其余异常重试一次。"""
    for attempt in range(2):
        try:
            req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": _LOGO_UA})
            with urllib.request.urlopen(req, timeout=_LOGO_TIMEOUT) as resp:
                return resp.status == 200 and \
                    resp.headers.get("Content-Type", "").startswith("image/")
        except urllib.error.HTTPError as e:
            return e.code == 200
        except Exception:
            if attempt == 0:
                continue
    return False


def _resolve_one(name: str, deadline=None):
    if name in _logo_cache:
        return _logo_cache[name]
    found = None
    for key in _logo_keys(name):
        if deadline is not None and time.monotonic() >= deadline:
            break
        url = LOGO_BASE + urllib.parse.quote(key) + ".png"
        if _logo_exists(url):
            found = url
            break
    _logo_cache[name] = found
    return found


def resolve_logos(names):
    """批量校验频道图标（并发），返回 {频道名: 图标地址}（无图的不在结果中）。"""
    if not _logo_cache and os.path.exists(_LOGO_CACHE_FILE):
        try:
            with open(_LOGO_CACHE_FILE, encoding="utf-8") as f:
                _logo_cache.update(json.load(f))
        except Exception:
            pass
    uniq = list(dict.fromkeys(n for n in names if n and n not in _logo_cache))
    if uniq and os.environ.get("DISABLE_LOGOS", "").lower() not in ("1", "true", "yes"):
        # map 会一次性排队，但每个任务在发起请求前检查 deadline；预算耗尽后
        # 排队任务立即返回，最多只剩正在执行的请求（单请求有独立超时）。
        deadline = time.monotonic() + max(0, _LOGO_BUDGET_SEC)
        with ThreadPoolExecutor(max_workers=_LOGO_WORKERS) as ex:
            list(ex.map(lambda n: _resolve_one(n, deadline), uniq))
        try:
            with open(_LOGO_CACHE_FILE, "w", encoding="utf-8") as f:
                json.dump(_logo_cache, f, ensure_ascii=False)
        except Exception:
            pass
    return {n: _logo_cache[n] for n in names if _logo_cache.get(n)}


def is_central_channel(name: str) -> bool:
    """判断频道名是否属于央视（CCTV/CGTN/CETV/CHC/中国教育）。"""
    return bool(_CENTRAL_RE.match(name or ""))


# ==================== 组内排序 ====================
_CCTV_RE = re.compile(r"CCTV[- ]?(\d+)")


def channel_sort_key(name: str):
    """组内频道排序键：CCTV 按编号升序（带 + 的排同号之后），其余按名称。"""
    m = _CCTV_RE.search(name or "")
    if m:
        return (0, int(m.group(1)), 1 if "+" in name else 0, (name or "").lower())
    return (1, 0, 0, (name or "").lower())


def build_groups(items, mgou_items=None, speed_results=None, sort=True):
    """把扁平 [(组名, 频道名, 地址), ...] 组装成唯一、有序的标准分组。

    归类先于去重：无法归类的条目直接舍弃，不能占用 URL；之后按完整 URL
    全局去重，茂哥TV 置顶区优先，其余保留首次出现的可归类条目。不同 URL
    即使属于同一频道也全部保留，并按 speed_sort_key 快者在前、未测居中、
    判死沉底。调用方负责提前 canonical 归一频道名。
    """
    speed_results = speed_results or {}
    seen_urls = set()
    duplicate_count = 0

    pinned = []
    for nm, url in mgou_items or []:
        if url in seen_urls:
            duplicate_count += 1
            continue
        seen_urls.add(url)
        pinned.append((nm, url))

    buckets = OrderedDict()
    ungrouped_count = 0
    for g, nm, url in items:
        target = classify_channel(nm, g)
        if target is None:
            ungrouped_count += 1
            continue
        if url in seen_urls:
            duplicate_count += 1
            continue
        seen_urls.add(url)
        bucket = buckets.setdefault(target, OrderedDict())
        bucket.setdefault(nm, OrderedDict())[url] = None

    if ungrouped_count:
        print(f"[GROUP] 无法可靠分组，舍弃 {ungrouped_count} 条")
    if duplicate_count:
        print(f"[DEDUP] 按 URL 全局去重 {duplicate_count} 条")

    groups = []
    if pinned:
        groups.append((_MGOU_GROUP, pinned))
    for g, by_name in buckets.items():
        flat = [(nm, url) for nm, urls in by_name.items() for url in urls]
        if sort:
            flat = sorted(flat, key=lambda nu: (
                channel_sort_key(nu[0]), speed_sort_key(nu[1], speed_results)))
        groups.append((g, flat))
    return order_groups(groups, pin_first=(_MGOU_GROUP,))


# ==================== 语义分组 ====================
# 地区识别优先于内容识别，避免「凤凰资讯」进新闻、「香港卫视」进卫视。
_HK_KEYWORDS = (
    "TVB", "翡翠台", "J2", "Pearl", "明珠台", "VIU TV", "Now TV",
    "香港卫视", "HKC", "RHK", "凤凰香港", "凤凰中文", "凤凰资讯", "凤凰",
    "HKS", "香港",
)
_TW_KEYWORDS = (
    "台视", "中视", "华视", "民视", "公共电视", "PTS", "三立", "TVBS",
    "东森", "中天", "年代", "八大", "霹雳", "客家电视", "原住民电视台", "台湾",
)
_MACAU_KEYWORDS = ("澳门",)
_INTERNATIONAL_RE = re.compile(
    r"\b(CNN|BBC|NHK|CNBC|Bloomberg|Discovery|National Geographic|"
    r"Al[ -]?Jazeera|DW|France ?24|Arirang|KBS|MBC|SBS)\b", re.I)

# 地名只作频道名前缀判断，不能像旧版那样在任意位置匹配，避免把节目主题误判成地方台。
_PLACE_RE = re.compile(
    r"^(北京|上海|天津|重庆|广东|广州|深圳|湖南|长沙|浙江|杭州|江苏|南京|"
    r"苏州|四川|成都|湖北|武汉|辽宁|沈阳|大连|山东|济南|青岛|河南|郑州|"
    r"河北|石家庄|福建|福州|厦门|安徽|合肥|江西|南昌|黑龙江|哈尔滨|"
    r"吉林|长春|云南|昆明|贵州|贵阳|陕西|西安|甘肃|兰州|广西|南宁|"
    r"新疆|乌鲁木齐|内蒙古|呼和浩特|西藏|拉萨|宁夏|银川|青海|西宁|"
    r"海南|海口|山西|太原)")

# 频道名规则按优先级排列；生活类刻意不使用裸「生活」关键词，避免误收歌曲名。
_NAME_RULES = (
    ("广播频道", ("广播", "电台")),
    ("体育频道", ("体育", "NBA", "足球", "篮球", "网球", "高尔夫", "搏击", "赛车", "世界杯")),
    ("电影频道", ("电影", "影院", "影视", "剧场", "CINEMA", "MOVIE")),
    ("新闻频道", ("新闻", "资讯", "NEWS")),
    ("少儿频道", ("少儿", "卡通", "动漫", "动画", "亲子", "BABY", "儿童")),
    ("纪实频道", ("纪录", "纪实", "DOC")),
    ("财经频道", ("财经", "证券", "股票")),
    ("音乐频道", ("音乐", "歌曲", "舞曲", "演唱会", "女团", "MV", "MUSIC")),
    ("戏曲频道", ("戏曲", "京剧", "豫剧", "越剧", "黄梅戏")),
    ("教育频道", ("教育", "课堂", "教学")),
    ("社会与法频道", ("法治", "社会与法", "普法")),
    ("生活频道", ("旅游", "美食", "养生", "生活频道", "生活台", "健康频道")),
)

# 上游组名只作为「补充证据」：运营商、合集、数字频道等没有内容语义的组名
# 不在此表中，因此不会把整组杂项错误归入某一个标准组。
_GROUP_RULES = (
    ("香港频道", ("香港", "港剧", "TVB", "翡翠")),
    ("台湾频道", ("台湾", "台视", "民视", "三立", "TVBS")),
    ("澳门频道", ("澳门",)),
    ("央视频道", ("央视", "CCTV", "CGTN", "CETV")),
    ("国际频道", ("国际", "海外", "境外", "外语")),
    ("卫视频道", ("卫视",)),
    ("地方频道", ("地方", "省市", "省台", "市台", "地面频道")),
    ("广播频道", ("广播", "电台", "收音机")),
    ("体育频道", ("体育", "足球", "篮球", "赛事")),
    ("电影频道", ("电影", "影视", "影院", "轮播", "剧场")),
    ("新闻频道", ("新闻", "资讯")),
    ("少儿频道", ("少儿", "卡通", "动漫", "儿童")),
    ("纪实频道", ("纪实", "纪录")),
    ("财经频道", ("财经", "证券")),
    ("音乐频道", ("音乐", "歌曲", "舞曲", "演唱会", "女团", "MV")),
    ("戏曲频道", ("戏曲", "京剧", "豫剧", "越剧")),
    ("教育频道", ("教育", "课堂")),
    ("社会与法频道", ("法治", "社会与法")),
    ("生活频道", ("生活", "旅游", "美食", "健康")),
)


def _name_has(name: str, keywords) -> bool:
    low = (name or "").lower()
    return any(kw.lower() in low for kw in keywords)


def _region_from_name(name: str):
    low = (name or "").lower()
    # TVBS 含 TVB 子串，必须先排除，否则台湾频道会被误判成香港频道。
    has_tw = _name_has(low, _TW_KEYWORDS)
    has_hk = _name_has(low.replace("tvbs", ""), _HK_KEYWORDS)
    if has_tw and not has_hk:
        return "台湾频道"
    if has_hk and not has_tw:
        return "香港频道"
    if has_tw and has_hk:
        return "台湾频道" if "台湾" in (name or "") else "香港频道"
    if _name_has(name, _MACAU_KEYWORDS):
        return "澳门频道"
    return None


def classify_channel(name: str, current_group: str):
    """返回标准分组名；没有足够语义证据时返回 None（调用方必须舍弃）。

    判定顺序：频道名强特征（地区 → 国际台标 → 卫视 → 地名前缀 → 类型）→
    可识别的上游组名。绝不把原始组名本身当作兜底分组。
    """
    nm = (name or "").strip()
    if not nm:
        return None
    if is_central_channel(nm):
        return CENTRAL_GROUP
    region = _region_from_name(nm)
    if region:
        return region
    if _INTERNATIONAL_RE.search(nm):
        return "国际频道"
    if "卫视" in nm:
        return "卫视频道"
    # 地名前缀是地方台的强特征，优先于「北京纪实科教」中的内容词。
    if _PLACE_RE.match(nm):
        return "地方频道"
    for target, keywords in _NAME_RULES:
        if _name_has(nm, keywords):
            return target
    for target, keywords in _GROUP_RULES:
        if _name_has(current_group, keywords):
            return target
    return None


# ==================== 分组排序 ====================
def group_tier(name: str) -> int:
    """标准组按 GROUP_ORDER 排序；非标准组仅用于兼容调用，排在末尾。"""
    return _GROUP_RANK.get(name, 99)


def order_groups(groups, pin_first=()):
    """分组按档稳定排序。

    groups: [(组名, [(频道名, 地址), ...]), ...]
    pin_first 中的组（如「茂哥TV」）钉在最前、组内顺序不变；
    其余组只调组间顺序，组内条目顺序不动。
    """
    pin = tuple(pin_first)
    pinned = [g for g in groups if g[0] in pin]
    rest = [g for g in groups if g[0] not in pin]
    rest.sort(key=lambda g: group_tier(g[0]))  # 同档保持原顺序（sorted 稳定）
    return pinned + rest


def _sanitize(s: str) -> str:
    s = (s or "").strip()
    return (s.replace(",", "，").replace('"', "'")
             .replace("\r", " ").replace("\n", " ").strip())


def write_txt(groups, path: str):
    """写 tv.txt：分组头「组名,#genre#」，条目「频道名,地址」，组间空行。"""
    blocks = []
    for g, items in groups:
        if not items:
            continue  # 空组不写出（无效组源自然消失）
        lines = [f"{_sanitize(g)},#genre#"]
        lines += [f"{_sanitize(nm)},{url.strip()}" for nm, url in items]
        blocks.append("\n".join(lines))
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n\n".join(blocks) + ("\n" if blocks else ""))


def write_m3u(groups, path: str):
    """写 tv.m3u：与 tv.txt 同一组名、同一条目、同一顺序。

    · 表头挂 EPG 节目单地址（url-tvg / x-tvg-url）
    · 每条写 tvg-id（节目单 ID）、tvg-logo（已校验存在的图标）
    """
    logos = resolve_logos([nm for _, items in groups for nm, _ in items])
    lines = [f'{M3U_HEAD} url-tvg="{EPG_URL}" x-tvg-url="{EPG_URL}"']
    for g, items in groups:
        if not items:
            continue
        gs = _sanitize(g)
        for nm, url in items:
            ns = _sanitize(nm)
            attrs = ""
            eid = epg_id(ns)
            if eid:
                attrs += f'tvg-id="{eid}" '
            logo = logos.get(nm)
            if logo:
                attrs += f'tvg-logo="{logo}" '
            lines.append(f'#EXTINF:-1 {attrs}tvg-name="{ns}" group-title="{gs}",{ns}')
            lines.append(url.strip())
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
