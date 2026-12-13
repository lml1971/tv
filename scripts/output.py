#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""output.py —— 产物写出：tv.txt + tv.m3u 双格式（aggregate / normalize 共用）。
分组结构统一传入：[(组名, [(频道名, 地址), ...]), ...]，顺序即写出顺序。
order_groups() 负责组间排队：「茂哥TV」钉在首位，其余
央视 → 卫视 → 地方 → 香港 → 台湾/澳门 → 体育 → 影视 → 新闻 → 少儿 → 其余（同档保持出现先后）。

is_central_channel() 判断频道名是否属于央视（CCTV/CGTN/CETV/CHC），
用于将所有央视频道从多个上游组合并到单一「央视频道」组。
merge_group_name() 将上游含关键词的组名合并到统一分组名。

组名 / 频道名里若混入逗号、引号、换行，会破坏 txt / m3u 行结构，
写出前统一清洗（逗号 → 全角，引号 → 单引号）。

tv.m3u 在表头挂 EPG 节目单地址，并为每个频道写 tvg-id（节目单匹配 ID）
与 tvg-logo（节目图标）；图标地址在写出时并发校验，只保留真实存在的图，
避免客户端显示裂图。
"""

import json
import os
import re
import tempfile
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
_LOGO_TIMEOUT = 8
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


def _resolve_one(name: str):
    if name in _logo_cache:
        return _logo_cache[name]
    found = None
    for key in _logo_keys(name):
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
        with ThreadPoolExecutor(max_workers=_LOGO_WORKERS) as ex:
            list(ex.map(_resolve_one, uniq))
        try:
            with open(_LOGO_CACHE_FILE, "w", encoding="utf-8") as f:
                json.dump(_logo_cache, f, ensure_ascii=False)
        except Exception:
            pass
    return {n: _logo_cache[n] for n in names if _logo_cache.get(n)}


def is_central_channel(name: str) -> bool:
    """判断频道名是否属于央视（CCTV/CGTN/CETV/CHC/中国教育）。"""
    return bool(_CENTRAL_RE.match(name or ""))


# ==================== 分组合并：按关键词将上游组名归并 ====================
# 顺序很重要：先匹配更具体的关键词，再匹配更宽泛的。
# 「港澳台」「港台」是混合地域统称，无法判定归属，保留原名交给
# classify_channel() 按频道名逐个精确分流到香港/台湾/澳门，避免整组误并入香港。
_GROUP_MERGE_RULES = [
    ("央视", "央视频道"),
    ("卫视", "卫视频道"),
    ("地方", "地方频道"),
    ("香港", "香港频道"),
    ("台湾", "台湾频道"),
    ("澳门", "澳门频道"),
]


def merge_group_name(group: str) -> str:
    """将上游组名合并到统一分组名。

    · 含「央视」→ 央视频道；含「卫视」→ 卫视频道；含「地方」→ 地方频道
    · 含「香港」→ 香港频道；含「台湾」→ 台湾频道；含「澳门」→ 澳门频道
    · 「港澳台」「港台」等混合地域统称保留原名，交给 classify_channel 按频道名分流
    · 「茂哥TV」「其他」「未分组」等保留原名，不合并
    · 其余组名原样返回
    """
    g = (group or "").strip()
    if not g or g == _MGOU_GROUP or g in ("其他", "其他频道", "未分组"):
        return g
    for kw, target in _GROUP_MERGE_RULES:
        if kw in g:
            return target
    return g


# 组内排序：CCTV 按编号升序，其余按名称（aggregate / normalize 共用）
_CCTV_RE = re.compile(r"CCTV[- ]?(\d+)")


def channel_sort_key(name: str):
    """组内频道排序键：CCTV 按编号升序（带 + 的排同号之后），其余按名称。"""
    m = _CCTV_RE.search(name or "")
    if m:
        return (0, int(m.group(1)), 1 if "+" in name else 0, (name or "").lower())
    return (1, 0, 0, (name or "").lower())


def build_groups(items, mgou_items=None, speed_results=None, sort=True):
    """把扁平 [(组名, 频道名, 地址), ...] 组装成有序分组结构（全场唯一实现）。

    ★ aggregate（保底写出 / 最终写出）与 normalize_tv 共用本函数，
      分组归类、去重、排序、组间排队只此一份，杜绝多处逻辑漂移。

    步骤：
        1. 频道名→分组归类：classify_channel 命中则用其分组，否则 merge_group_name。
        2. 组内按 (频道名, 地址) 去重，保留首次出现顺序。
        3. 茂哥TV 强制置顶（条目顺序由 mgou_tv.txt 人工维护，不排序）。
        4. 其余组组内排序（CCTV 编号序 + 测速快者在前），组间按档排队。
    items 里的频道名应已 canonical 归一（调用方负责）。
    返回 [(组名, [(频道名, 地址), ...]), ...]。
    """
    speed_results = speed_results or {}
    mgou_items = mgou_items or []
    buckets = OrderedDict()
    for g, nm, url in items:
        classified = classify_channel(nm, g)
        target = classified if classified is not None else merge_group_name(g)
        bucket = buckets.setdefault(target, OrderedDict())
        bucket.setdefault(nm, OrderedDict())  # 同 (组, 频道名) 下按 URL 去重
        bucket[nm].setdefault(url, None)

    groups = []
    if mgou_items:
        groups.append((_MGOU_GROUP, list(mgou_items)))  # ★ 茂哥TV 永远置顶
    for g, by_name in buckets.items():
        flat = [(nm, url) for nm, urls in by_name.items() for url in urls]
        if sort:
            flat = sorted(flat, key=lambda nu: (
                channel_sort_key(nu[0]),
                speed_sort_key(nu[1], speed_results)))
        groups.append((g, flat))
    groups = [(g, it) for g, it in groups if it]        # 空组剔除
    return order_groups(groups, pin_first=(_MGOU_GROUP,))


# ==================== 频道名→分组归类 ====================
# 按频道名关键词判断应属分组，用于：
#   1. 香港/台湾频道准确分组（避免互混）
#   2. 「其他频道」中的节目按名称重新归类
_HK_KEYWORDS = (
    "TVB", "翡翠台", "J2", "Pearl", "明珠台", "VIU TV", "Now TV",
    "香港卫视", "HKC", "RHK", "凤凰香港", "凤凰中文", "凤凰资讯", "凤凰", "HKS", "香港",
)
_TW_KEYWORDS = (
    "台视", "中视", "华视", "民视", "公共电视", "PTS", "三立", "TVBS",
    "东森", "中天", "年代", "八大", "霹雳", "客家电视", "原住民电视台",
    "台湾",
)
_MACAU_KEYWORDS = ("澳门",)

# 「其他频道」重分类规则（频道名关键词 → 目标分组）
# 央视/香港/台湾/澳门已在 classify_channel() 前段处理，此处不重复
_RECLASSIFY_RULES = [
    # 卫视
    (("卫视",), "卫视频道"),
    # 地方（省/市名）
    (("北京", "上海", "广东", "湖南", "浙江", "江苏", "深圳", "四川",
      "湖北", "辽宁", "山东", "河南", "河北", "福建", "安徽", "江西",
      "黑龙江", "吉林", "云南", "贵州", "重庆", "陕西", "甘肃", "广西",
      "新疆", "内蒙古", "西藏", "宁夏", "青海", "海南", "天津", "山西",
      "地方", "省台", "市台", "都市"), "地方频道"),
    # 体育
    (("体育", "NBA", "足球", "篮球", "网球", "高尔夫", "搏击", "赛车"), "体育频道"),
    # 影视
    (("电影", "影视", "CINEMA", "MOVIE"), "电影频道"),
    # 新闻
    (("新闻", "资讯"), "新闻频道"),
    # 少儿
    (("少儿", "卡通", "动漫", "动画", "亲子", "BABY", "儿童"), "少儿频道"),
    # 纪实
    (("纪录", "DOC"), "纪实频道"),
    # 财经
    (("财经",), "财经频道"),
    # 音乐
    (("音乐", "MUSIC"), "音乐频道"),
    # 戏曲
    (("戏曲", "京剧"), "戏曲频道"),
    # 教育
    (("教育",), "教育频道"),
    # 社会与法
    (("法治", "社会"), "社会与法频道"),
    # 生活
    (("旅游", "美食", "生活", "健康"), "生活频道"),
]


def _name_has(name: str, keywords) -> bool:
    """频道名是否包含任一关键词（大小写不敏感）。"""
    low = (name or "").lower()
    return any(kw.lower() in low for kw in keywords)


def classify_channel(name: str, current_group: str) -> str:
    """根据频道名关键词判断应属分组。

    · 央视频道（CCTV/CGTN/CETV/CHC）→ 央视频道
    · 香港/台湾/澳门频道按频道名关键词准确判断（避免互混）
    · 「其他频道」/「其他」/「未分组」中的节目按名称重新归类
    · 无法匹配的保留上游分组
    """
    nm = name or ""

    # 央视频道
    if is_central_channel(nm):
        return CENTRAL_GROUP

    # 香港/台湾/澳门互斥判断
    # ★ "TVBS"(台湾) 含 "TVB"(香港) 子串：检查香港关键词时先剔除 TVBS
    low_nm = (nm or "").lower()
    low_no_tvbs = low_nm.replace("tvbs", "")
    has_tw = any(kw.lower() in low_nm for kw in _TW_KEYWORDS)
    has_hk = any(kw.lower() in low_no_tvbs for kw in _HK_KEYWORDS)
    if has_tw and not has_hk:
        return "台湾频道"
    if has_hk and not has_tw:
        return "香港频道"
    if has_hk and has_tw:
        if "台湾" in nm:
            return "台湾频道"
        return "香港频道"
    if _name_has(nm, _MACAU_KEYWORDS):
        return "澳门频道"

    # 「其他频道」/「其他」/「未分组」中的节目按名称重新归类
    g = (current_group or "").strip()
    if g in ("其他频道", "其他", "未分组"):
        for keywords, target in _RECLASSIFY_RULES:
            if _name_has(nm, keywords):
                return target

    # 无法匹配，保留上游分组（经 merge_group_name 处理后）
    return None


# ==================== 分组分档排序 ====================
# 央视→卫视→地方→香港→台湾/澳门→体育→影视→新闻→少儿→其余按上游顺序
_GROUP_TIERS = (
    (1, ("央视", "中央", "cctv", "cgtn")),                          # 央视
    (2, ("卫视",)),                                                 # 卫视
    (3, ("地方", "省市", "省台", "省级")),                           # 地方
    (4, ("香港",)),                                                 # 香港
    (5, ("台湾", "澳门")),                                          # 台湾/澳门
    (6, ("体育",)),                                                 # 体育
    (7, ("电影", "影视", "轮播")),                                   # 影视
    (8, ("新闻", "new", "资讯")),                                   # 新闻
    (9, ("少儿", "卡通", "动漫", "儿童")),                          # 少儿
    (10, ("纪实", "纪录")),                                        # 纪实
    (11, ("财经",)),                                               # 财经
    (12, ("音乐", "music")),                                       # 音乐
    (13, ("戏曲",)),                                               # 戏曲
    (14, ("教育",)),                                               # 教育
    (15, ("社会", "法治")),                                        # 社会与法
    (16, ("生活", "旅游", "美食", "健康")),                         # 生活
)


def group_tier(name: str) -> int:
    """组名分档排序号（越小越靠前）。"""
    low = (name or "").lower()
    for tier, kws in _GROUP_TIERS:
        if any(k in low for k in kws):
            return tier
    return 99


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
