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

from canonical import canonical_name, is_known_alias
from speed_test_lite import speed_sort_key

M3U_HEAD = "#EXTM3U"
CENTRAL_GROUP = "央视频道"
_MGOU_GROUP = "茂哥TV"
_CENTRAL_RE = re.compile(r"^(CCTV|央视|CGTN|CETV|CHC|中国教育)", re.I)

# 唯一允许出现在产物中的普通分组；顺序就是最终展示顺序。
GROUP_ORDER = (
    "央视频道", "卫视频道", "地方频道", "香港频道", "台湾频道", "澳门频道",
    "体育频道", "影视解说", "剧集轮播", "电影轮播", "电影频道", "数字频道",
    "新闻频道", "儿童频道", "纪实频道", "财经频道", "音乐频道", "春晚频道",
    "广播频道", "戏曲频道", "教育频道", "社会与法频道", "生活频道",
)
CANONICAL_GROUPS = frozenset(GROUP_ORDER)
_GROUP_RANK = {name: i for i, name in enumerate(GROUP_ORDER, 1)}
_CHANNEL_GROUP_FILE = os.path.join(os.path.dirname(__file__), "..", "channel_groups.txt")
_WS_ANY_RE = re.compile(r"\s+")


def _squash_key(name: str) -> str:
    """忽略空白与大小写的查表键：兼容「睛彩 青少」「NEWTV…」这类写法差异。"""
    return _WS_ANY_RE.sub("", (name or "").strip()).casefold()


def _load_channel_groups():
    """上传模板导出的「规范频道名 → 标准组」，未知内容不提供兜底组。

    模板里同一个频道可能被重复列进多个组（省级卫视常同时出现在
    「卫视频道」和「地方频道」）。若按行序直接覆盖，后写的「地方频道」
    会把卫视整批抢走。因此这里先做两件事：

    1. 键与产物命名保持一致 —— 别名归一后的写法（CCTV-1 综合）才是产物
       中的真实名称，目录键（CCTV-1综合）必须归一到同一形态才能命中。
    2. 同名冲突按 GROUP_ORDER 裁决 —— 卫视频道排在地方频道之前，
       因此卫视永远归卫视组。
    """
    catalog = {}
    conflicts = {}
    try:
        with open(_CHANNEL_GROUP_FILE, encoding="utf-8") as f:
            for raw in f:
                line = raw.strip()
                if not line or line.startswith("#") or "|" not in line:
                    continue
                group, name = (part.strip() for part in line.split("|", 1))
                if group not in CANONICAL_GROUPS or not name:
                    continue
                for key in dict.fromkeys((canonical_name(name), name, _squash_key(name))):
                    old = catalog.get(key)
                    if old is None:
                        catalog[key] = group
                    elif old != group:
                        keep = min((old, group), key=lambda g: _GROUP_RANK.get(g, 99))
                        catalog[key] = keep
                        conflicts[key] = (keep, group if keep == old else old)
    except OSError:
        pass
    if conflicts:
        sample = "、".join(f"{n}→{keep}" for n, (keep, _) in list(conflicts.items())[:3])
        print(f"[GROUP] 目录同名冲突 {len(conflicts)} 项，按分组优先级裁决（{sample}…）")
    return catalog


_CHANNEL_GROUPS = _load_channel_groups()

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
        nm = canonical_name(nm, g)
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
_FOREIGN_RE = re.compile(
    r"(?<![A-Za-z0-9])(?:CNN|BBC|NHK|CNBC|Bloomberg|Discovery|"
    r"National Geographic|Al[ -]?Jazeera|DW|France ?24|Arirang|KBS|MBC|SBS|"
    r"AXN|HBO|Cinemax|ESPN|FOX|Nickelodeon|Disney|Cartoon Network|"
    r"Animal Planet|TLC|DreamWorks|ANIMAX|WOWOW|TBS|ABC|CBS|NBC)"
    r"(?![A-Za-z0-9])|[ぁ-んァ-ン]|[가-힣]", re.I)

# 地名只作频道名前缀判断，不能像旧版那样在任意位置匹配，避免把节目主题误判成地方台。
_PLACE_RE = re.compile(
    r"^(北京|上海|天津|重庆|广东|广州|深圳|湖南|长沙|浙江|杭州|江苏|南京|"
    r"苏州|四川|成都|湖北|武汉|辽宁|沈阳|大连|山东|济南|青岛|河南|郑州|"
    r"河北|石家庄|福建|福州|厦门|安徽|合肥|江西|南昌|黑龙江|哈尔滨|"
    r"吉林|长春|云南|昆明|贵州|贵阳|陕西|西安|甘肃|兰州|广西|南宁|"
    r"新疆|乌鲁木齐|内蒙古|呼和浩特|西藏|拉萨|宁夏|银川|青海|西宁|"
    r"海南|海口|山西|太原)")

def _name_has(name: str, keywords) -> bool:
    low = (name or "").lower()
    return any(kw.lower() in low for kw in keywords)


# 虎牙轮播等上游节目用「电影_」「剧集_」「解说_」前缀和「「音乐」」后缀标类型，
# 目录里已逐条收录；这里再做一层兜底，覆盖以后新增的同名前缀节目。
_ROLL_PREFIX = (
    ("电影_", "电影轮播"), ("电影·", "电影轮播"),
    ("剧集_", "剧集轮播"), ("剧集·", "剧集轮播"),
    ("搞笑_", "剧集轮播"),
    ("解说_", "影视解说"), ("解说·", "影视解说"),
)
_ROLL_SUFFIX = (
    ("「音乐」", "音乐频道"),
    ("「动漫」", "儿童频道"), ("「动画」", "儿童频道"),
    ("「解说」", "影视解说"),
    ("「其他」", "生活频道"),
)


def _program_roll_group(name: str):
    n = (name or "").strip()
    for prefix, group in _ROLL_PREFIX:
        if n.startswith(prefix):
            return group
    for suffix, group in _ROLL_SUFFIX:
        if n.endswith(suffix):
            return group
    return None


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
    """只接受上传目录或别名表可确认的正规频道，其余一律返回 None。

    内容频道必须命中 channel_groups.txt；电视台可再由别名表配合央视、
    港澳台、卫视或地名前缀识别。上游组名不再为任意节目提供入组资格。

    港澳台判定先于「卫视」，避免凤凰卫视这类境外台被抢进卫视频道；
    「卫视」再先于目录，省级卫视即使被模板重复列进地方频道也一律回归
    卫视频道，地方频道只保留城市台与地面频道。
    """
    nm = canonical_name(name, current_group)
    if not nm or _FOREIGN_RE.search(nm):
        return None
    region = _region_from_name(nm)
    if region:
        return region
    if "卫视" in nm:
        return "卫视频道"
    target = _CHANNEL_GROUPS.get(nm) or _CHANNEL_GROUPS.get(_squash_key(nm))
    if target:
        return target
    roll = _program_roll_group(nm)
    if roll:
        return roll
    if not is_known_alias(nm):
        return None
    if is_central_channel(nm):
        return CENTRAL_GROUP
    if _PLACE_RE.match(nm):
        return "地方频道"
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
