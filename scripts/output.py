#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""output.py —— 语义分组、URL 去重、速度排序与双格式写出。

分组优先使用频道名强特征，再使用明确的上游地区/内容组名；地方/其他频道可按
region_keywords.txt 细分到省组，港澳台、音乐和外国台继续归类。其他/未分组、
来源容器及无法识别国家的外国台不作兜底，无法可靠归类的条目直接舍弃。

build_groups() 是产物组装的唯一入口：归类后按 URL 全局去重（置顶区优先），
本地自定义组紧跟置顶，标准组按 GROUP_ORDER 排列，其它上游组置于末尾。
组内频道按名称排序；同频道本地线路保持文件顺序，网络线路再按速度排序。
tv.txt 与 tv.m3u 始终使用同一份分组结果。

tv.m3u 在表头挂 EPG 节目单地址，并可写 tvg-id / tvg-logo；图标地址来自
myTVlogo 图库，按随仓库维护的 logo_index.txt 离线匹配，不发网络请求。
"""

import os
import re
import unicodedata
import urllib.parse
from collections import OrderedDict

from canonical import canonical_name, is_known_alias, strip_icons
from grouping_common import UNGROUPED
from rank_lite import rank_key, local_entries

M3U_HEAD = "#EXTM3U"
CENTRAL_GROUP = "央视频道"
_MGOU_GROUP = "茂哥TV"
_CENTRAL_RE = re.compile(r"^(CCTV|央视|CGTN|CETV|CHC|中国教育)", re.I)

PROVINCES = (
    ("北京市", "北京频道"), ("天津市", "天津频道"),
    ("河北省", "河北频道"), ("山西省", "山西频道"),
    ("内蒙古自治区", "内蒙古频道"), ("辽宁省", "辽宁频道"),
    ("吉林省", "吉林频道"), ("黑龙江省", "黑龙江频道"),
    ("上海市", "上海频道"), ("江苏省", "江苏频道"),
    ("浙江省", "浙江频道"), ("安徽省", "安徽频道"),
    ("福建省", "福建频道"), ("江西省", "江西频道"),
    ("山东省", "山东频道"), ("河南省", "河南频道"),
    ("湖北省", "湖北频道"), ("湖南省", "湖南频道"),
    ("广东省", "广东频道"), ("广西壮族自治区", "广西频道"),
    ("海南省", "海南频道"), ("重庆市", "重庆频道"),
    ("四川省", "四川频道"), ("贵州省", "贵州频道"),
    ("云南省", "云南频道"), ("西藏自治区", "西藏频道"),
    ("陕西省", "陕西频道"), ("甘肃省", "甘肃频道"),
    ("青海省", "青海频道"), ("宁夏回族自治区", "宁夏频道"),
    ("新疆维吾尔自治区", "新疆频道"),
)
PROVINCE_GROUPS = tuple(group for _, group in PROVINCES)

COUNTRY_GROUPS = (
    "美国频道", "英国频道", "日本频道", "韩国频道", "新加坡频道",
    "马来西亚频道", "德国频道", "法国频道", "加拿大频道", "澳大利亚频道",
    "印度频道", "泰国频道", "越南频道", "卡塔尔频道", "俄罗斯频道",
    "意大利频道", "西班牙频道", "土耳其频道", "阿联酋频道",
    "印度尼西亚频道", "菲律宾频道", "巴西频道", "伊朗频道", "科威特频道",
    "摩洛哥频道", "阿尔及利亚频道", "苏丹频道", "缅甸频道", "黎巴嫩频道",
)

# 有汉语节目的境外组紧跟在卫视之后；无汉语节目的外国组一律排在最后。
CHINESE_OVERSEAS_GROUPS = (
    "香港频道", "澳门频道", "台湾频道", "新加坡频道", "马来西亚频道",
)
FOREIGN_COUNTRY_GROUPS = tuple(
    group for group in COUNTRY_GROUPS if group not in CHINESE_OVERSEAS_GROUPS
)
CONTENT_GROUPS = (
    "体育频道", "影视解说", "剧集轮播", "电影轮播", "电影频道", "数字频道",
    "新闻频道", "儿童频道", "纪实频道", "财经频道", "音乐频道", "春晚频道",
    "广播频道", "戏曲频道", "教育频道", "社会与法频道", "生活频道",
)

# 唯一允许出现在产物中的普通分组；顺序就是最终展示顺序。
GROUP_ORDER = (("央视频道", "卫视频道") + CHINESE_OVERSEAS_GROUPS
               + ("地方频道",) + PROVINCE_GROUPS + CONTENT_GROUPS
               + FOREIGN_COUNTRY_GROUPS)
CANONICAL_GROUPS = frozenset(GROUP_ORDER)
_GROUP_RANK = {name: i for i, name in enumerate(GROUP_ORDER, 1)}
_CHANNEL_GROUP_FILE = os.path.join(os.path.dirname(__file__), "..", "channel_groups.txt")
_REGION_KEYWORD_FILE = os.path.join(os.path.dirname(__file__), "..", "region_keywords.txt")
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
# 图标来自 myTVlogo 图库；仓库默认分支是 main（旧的 master 已不存在）。
LOGO_BASE = "https://github.com/mytv-android/myTVlogo/raw/refs/heads/main/img/"
_LOGO_INDEX_FILE = os.path.join(os.path.dirname(__file__), "..", "logo_index.txt")
_logo_cache = {}  # 频道名 -> 图标地址 / None（进程内缓存）
_EMOJI_PREFIX_RE = re.compile(r"^[^\w\u4e00-\u9fff]+")


def _load_logo_index():
    """加载图库文件名清单（小写），用于本地判断图标是否存在，避免逐条发请求。"""
    names = set()
    try:
        with open(_LOGO_INDEX_FILE, encoding="utf-8") as f:
            for raw in f:
                n = raw.strip()
                if n:
                    names.add(n.casefold())
    except OSError:
        pass
    return names


_LOGO_INDEX = _load_logo_index()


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
    """频道名 → myTVlogo 文件名的候选（按优先级）。

    图库命名并不统一：央视为「-CCTV1」，CGTN/CETV 去掉连字符，
    其余多数是频道原名；少数上游名带 emoji 装饰或被加了「台」后缀。
    """
    n = _EMOJI_PREFIX_RE.sub("", (name or "").strip())
    keys = []
    m = re.match(r"^CCTV\s*-?\s*(\d{1,2})\s*(\+)?\s*(\d?\s*[Kk])?", n, re.I)
    if m:
        num, plus = m.group(1), m.group(2)
        k = (m.group(3) or "").replace(" ", "").upper()
        base = f"CCTV{num}{'+' if plus else ''}{k}"
        keys += [f"-{base}", base]
        if num == "4" and "欧洲" in n:
            keys.insert(0, "-CCTV4欧洲")
        if num == "4" and "美洲" in n:
            keys.insert(0, "-CCTV4美洲")
    m = re.match(r"^(CGTN|CETV|CHC)[-\s]*(.+)$", n, re.I)
    if m and m.group(2):
        keys.insert(0, m.group(1).upper() + m.group(2))
    keys += [n, n.replace(" ", ""), n + "台"]
    return list(dict.fromkeys(k for k in keys if k))


def _resolve_one(name: str):
    if name in _logo_cache:
        return _logo_cache[name]
    found = None
    for key in _logo_keys(name):
        if key.casefold() in _LOGO_INDEX:
            found = LOGO_BASE + urllib.parse.quote(key) + ".png"
            break
    _logo_cache[name] = found
    return found


def resolve_logos(names):
    """按图库清单匹配图标，返回 {频道名: 图标地址}（无图的不在结果中）。"""
    if os.environ.get("DISABLE_LOGOS", "").lower() not in ("1", "true", "yes"):
        for name in dict.fromkeys(n for n in names if n):
            _resolve_one(name)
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


def _group_merge_key(name: str) -> str:
    """上游组名归并键：忽略 emoji、标点、空白、全半角与大小写。"""
    normalized = unicodedata.normalize("NFKC", name or "").casefold()
    return "".join(ch for ch in normalized if ch.isalnum())


def _upstream_group_aliases(items, local_groups):
    """返回可安全归并的上游组名映射，未命中别名时保留原组名。

    标准组的装饰写法（如「📡地方频道」）并入标准组；其它组仅在归并键
    相同（如「广东频道」与「☘️广东频道」）时合并，并优先采用无装饰名称。
    本地自定义组名优先作为显示名，但本地条目自身的组名始终原样保留。
    """
    standard = {_group_merge_key(g): g for g in GROUP_ORDER}
    short = {}
    for key, group in standard.items():
        if key.endswith("频道"):
            short.setdefault(key[:-2], group)

    local_by_key = {_group_merge_key(g): g for g in local_groups}
    candidates = {}
    names = list(dict.fromkeys(list(local_groups) + [g for g, _, _ in items if g]))
    for index, group in enumerate(names):
        key = _group_merge_key(group)
        if key:
            candidates.setdefault(key, []).append((index, group))

    aliases = {}
    for key, entries in candidates.items():
        if key in local_by_key:
            chosen = local_by_key[key]
        elif key in standard:
            chosen = standard[key]
        elif key in short:
            chosen = short[key]
        else:
            chosen = min(
                entries,
                key=lambda entry: (
                    sum(not ch.isalnum() for ch in entry[1]),
                    len(entry[1]), entry[0],
                ),
            )[1]
        aliases.update({group: chosen for _, group in entries})
    return aliases


def build_groups(items, mgou_items=None, speed_results=None, sort=True, heights=None,
                 forced_groups=None):
    """把扁平 [(组名, 频道名, 地址), ...] 组装成唯一、有序的分组。

    归类先于去重：地方/其他频道可按唯一地域关键词细分到省组，港澳台、音乐、
    内容和外国台按强特征或明确组名归类；无效兜底组及无法可靠归类的条目舍弃。
    完整 URL 全局去重，茂哥TV 优先，同 URL 始终保留本地版本。

    组内始终按频道名排序；同频道本地线路保持 local_tv.txt 的相对顺序，
    不参与清晰度或速度重排，网络线路随后按 rank_lite.rank_key 排序。
    本地自定义组紧跟置顶组并保持文件内组间顺序，标准组按 GROUP_ORDER
    排列，其余上游组放在最后。
    """
    speed_results = speed_results or {}
    heights = heights or {}
    forced_groups = forced_groups or {}
    seen_urls = set()
    duplicate_count = 0
    dropped_count = 0

    pinned = []
    for nm, url in mgou_items or []:
        nm = strip_icons(nm)
        if not nm:
            continue
        if url in seen_urls:
            duplicate_count += 1
            continue
        seen_urls.add(url)
        pinned.append((nm, url))

    local_custom_groups = tuple(dict.fromkeys(
        g for g in forced_groups.values() if g not in CANONICAL_GROUPS
    ))
    items = list(items)
    group_aliases = _upstream_group_aliases(items, local_custom_groups)

    # 同 URL 冲突时按「规范频道名 + URL」识别本地版本；本地与网络各自
    # 保持原相对顺序，一次遍历完成分区，避免重复解析本地文件。
    local_entry_set = local_entries()

    def is_local(item):
        g, nm, url = item
        return (canonical_name(nm, g), url) in local_entry_set

    local_items, network_items = [], []
    for item in items:
        (local_items if is_local(item) else network_items).append(item)
    items = local_items + network_items

    collected = OrderedDict()  # 组名 -> [(频道名, 地址, 是否本地)]
    for g, nm, url in items:
        local = is_local((g, nm, url))
        nm = canonical_name(nm, g)
        if not nm or _JUNK_NAME_RE.match(nm):
            dropped_count += 1
            continue
        forced = forced_groups.get(url)
        semantic = classify_channel(nm, g)
        context = None if semantic else _group_context_group(g)
        target = (forced or semantic or context
                  or group_aliases.get(g, g or UNGROUPED))
        province = _subdivide_local_channel(nm)
        if province and (
                target == "地方频道" or target in PROVINCE_GROUPS
                or (not forced and (
                    _group_merge_key(g) in _OTHER_GROUP_KEYS | _LOCAL_GROUP_KEYS
                    or _is_unusable_fallback_group(target)
                    or (not semantic and not context)
                ))):
            target = province
        if not forced and (
                _is_unusable_fallback_group(target)
                or (local and not semantic and not context
                    and _group_merge_key(g) not in _CANONICAL_GROUP_KEYS)):
            dropped_count += 1
            continue
        if url in seen_urls:
            duplicate_count += 1
            continue
        seen_urls.add(url)
        collected.setdefault(target, []).append((nm, url, local))

    if duplicate_count:
        print(f"[DEDUP] 按 URL 全局去重 {duplicate_count} 条")
    if dropped_count:
        print(f"[GROUP] 无法可靠归类，剔除 {dropped_count} 条")

    groups = [(_MGOU_GROUP, pinned)] if pinned else []
    for group, entries in collected.items():
        if sort:
            entries.sort(key=lambda entry: (
                channel_sort_key(entry[0]),
                0 if entry[2] else 1,
                () if entry[2] else rank_key(entry[1], speed_results, heights),
            ))
        flat = [(nm, url) for nm, url, _ in entries]
        if flat:
            groups.append((group, flat))
    return order_groups(groups, pin_first=(_MGOU_GROUP,),
                        local_groups=local_custom_groups)


# ==================== 语义分组 ====================
# 地区识别优先于内容识别，避免「凤凰资讯」进新闻、「香港卫视」进卫视。
_HK_KEYWORDS = (
    "TVB", "翡翠台", "J2", "Pearl", "明珠台", "VIU TV", "ViuTV", "Now TV",
    "NOW新闻", "Now宽频", "Now爆谷", "HOY", "香港卫视", "HKC", "RHK", "凤凰香港", "凤凰中文", "凤凰资讯", "凤凰",
    "HKS", "香港",
)
_TW_KEYWORDS = (
    "台视", "中视", "华视", "民视", "公共电视", "PTS", "三立", "TVBS",
    "东森", "中天", "年代", "八大", "霹雳", "客家电视", "原住民电视台", "台湾",
    "纬来", "靖天", "靖洋", "龙华偶像", "龙华戏剧", "龙华经典",
)
_MACAU_KEYWORDS = ("澳门",)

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


_PROVINCE_GROUP_BY_NAME = dict(PROVINCES)
_REGION_SUFFIXES = (
    "特别行政区", "维吾尔自治区", "壮族自治区", "回族自治区", "自治区",
    "自治州", "自治县", "地区", "林区", "矿区", "省", "市", "县", "区", "旗", "盟",
)
_OTHER_GROUP_KEYS = frozenset(("其他", "其它", "其他频道", "其它频道"))
_REGION_SHORT_EXCLUSIONS = frozenset(("东方",))  # 东方影视/财经等媒体品牌
_REGION_SHORT_PREFIXES = tuple(_group_merge_key(s) for s in ("云上", "直播", "智慧", "无线", "掌上"))


def _region_aliases(name: str):
    """行政区全名及常用简称；简称不足两个汉字时不用于频道匹配。"""
    aliases = {name}
    for suffix in _REGION_SUFFIXES:
        if name.endswith(suffix):
            short = name[:-len(suffix)]
            if len(short) >= 2:
                aliases.add(short)
            break
    return aliases


def _load_region_keywords():
    """载入省—市—县关键词；跨省重名简称不归类，省级名称始终优先。"""
    province_keywords = {}
    for official, group in PROVINCES:
        for alias in _region_aliases(official):
            province_keywords[_group_merge_key(alias)] = group
    owners = {}
    try:
        with open(_REGION_KEYWORD_FILE, encoding="utf-8") as f:
            for raw in f:
                line = raw.strip()
                if not line or line.startswith("#") or "|" not in line:
                    continue
                province, name = (part.strip() for part in line.split("|", 1))
                group = _PROVINCE_GROUP_BY_NAME.get(province)
                if not group or not name:
                    continue
                for alias in _region_aliases(name):
                    key = _group_merge_key(alias)
                    if (len(key) < 2 or key in province_keywords
                            or (alias != name and key in _REGION_SHORT_EXCLUSIONS)):
                        continue
                    entry = owners.setdefault(key, [set(), False])
                    entry[0].add(group)
                    entry[1] |= alias == name
    except OSError:
        pass
    keywords = [(key, group, True) for key, group in province_keywords.items()]
    keywords += [(key, next(iter(groups)), anywhere)
                 for key, (groups, anywhere) in owners.items() if len(groups) == 1]
    keywords.sort(key=lambda item: (-len(item[0]), item[0]))
    return province_keywords, keywords


_PROVINCE_KEYWORDS, _REGION_KEYWORDS = _load_region_keywords()


def _province_for_channel(name: str):
    """省名/全称可任意位置匹配，简称只认开头；多重归属则放弃。"""
    key = _group_merge_key(name)
    if not key:
        return None
    matches = []
    for keyword, group, anywhere in _REGION_KEYWORDS:
        matched = (keyword in key) if anywhere else (
            key.startswith(keyword)
            or any(key.startswith(prefix + keyword) for prefix in _REGION_SHORT_PREFIXES)
        )
        if matched:
            matches.append((keyword, group))
    groups = {group for _, group in matches}
    if len(groups) == 1:
        return next(iter(groups))
    province_groups = {group for keyword, group in matches
                       if keyword in _PROVINCE_KEYWORDS}
    return next(iter(province_groups)) if len(province_groups) == 1 else None


# ==================== 地方频道细分 ====================
# 省、市、县目录能唯一定位时已由 _province_for_channel 处理；以下两张表专门
# 覆盖两类无法直接定位的地面频道：电视台品牌名（如「东方影视」属上海），
# 以及与其它省重名的城市（如「西安区」让「西安新闻」失去唯一归属）。

# 品牌 / 台标关键字 → 省组；按顺序匹配，命中即返回
_LOCAL_BRAND_RULES = (
    ("上海频道", ("东方", "哈哈炫动", "五星体育", "魔都", "新视觉", "金色学堂",
                 "法治天地", "财富天下", "新纪实", "七彩戏剧",
                 "艺术人文", "纪实人文", "东方购物", "乐游")),
    ("湖南频道", ("金鹰卡通", "快乐购", "经视", "芒果")),
    ("广东频道", ("嘉佳卡通", "珠江", "岭南", "南方")),
    ("江苏频道", ("优漫卡通",)),
    ("浙江频道", ("中国蓝", "钱江", "民生休闲")),
    ("黑龙江频道", ("龙视",)),
    ("福建频道", ("厦视", "海峡")),
    ("内蒙古频道", ("内蒙", "蒙语", "乌兰察布")),
    ("四川频道", ("峨眉",)),
    ("新疆频道", ("兵团", "石河子")),
    ("河北频道", ("国学频道",)),
    ("广东频道", ("grtn", "南国都市", "经济科教")),
    # 台标明确属于内容/境外频道时，直接进入对应标准组
    ("戏曲频道", ("梨园",)),
    ("剧集轮播", ("都市剧场", "经典剧专区", "天地争霸美猴王", "笑看风云")),
    ("电影轮播", ("邵氏",)),
    ("儿童频道", ("kartoonchannel", "卡通")),
    ("体育频道", ("武搏",)),
    ("教育频道", ("党员频道", "空中课堂")),
    ("生活频道", ("环球旅游",)),
    ("数字频道", ("中华特产", "购物", "shopping")),
    ("韩国频道", ("cj onstyle", "kctv", "korea", "lotte")),
    ("美国频道", ("ewtn",)),
)

# 跨省重名城市的归属优先：取实际开办地面频道的那个行政区
_AMBIGUOUS_REGION_PRIORITY = {
    "西安": "陕西频道", "象山": "浙江频道", "普陀": "浙江频道",
    "金川": "甘肃频道", "天祝": "甘肃频道", "长阳": "湖北频道",
    "中山": "广东频道", "清河": "河北频道", "滨海": "天津频道",
}

# 上游混入的时间戳、纯数字等无效名称，直接剔除
_JUNK_NAME_RE = re.compile(r"^\d{4}[-/]\d{1,2}[-/]\d{1,2}|^\d+$")


def _subdivide_local_channel(name: str):
    """把地面频道按台标关键字或重名城市优先表细分到省组。"""
    if _province_for_channel(name):
        return _province_for_channel(name)
    low = name.casefold()
    for group, keywords in _LOCAL_BRAND_RULES:
        if any(keyword.casefold() in low for keyword in keywords):
            return group
    for keyword, group in _AMBIGUOUS_REGION_PRIORITY.items():
        if keyword in name:
            return group
    return None


_COUNTRY_RULES = (
    ("美国频道", ("美国", "usa", "america", "cnn", "hbo", "abc news", "nbc",
                 "cnbc", "msnbc", "bloomberg", "hallmark", "pbs", "amc", "bravo",
                 "cinemax", "showtime", "syfy", "vh1", "court tv", "newsmax", "ntd tv")),
    ("英国频道", ("英国", "uk", "britain", "bbc", "bbcnews", "itv", "channel 4",
                 "gb news", "britbox", "sonyonefavesuk")),
    ("日本频道", ("日本", "japan", "nhk", "tbs", "tokyo mx", "tv tokyo", "ntv",
                 "tv asahi", "fuji tv", "fnn", "mbs")),
    ("韩国频道", ("韩国", "korea", "kbs", "mbc", "sbs", "jtbc", "tvn", "ytn",
                 "arirang", "ebs1", "ebskids", "ebse", "tvchosun", "tv chosun")),
    ("新加坡频道", ("新加坡", "singapore", "cna", "channel newsasia", "mediacorp",
                 "yey", "asian food", "亚洲美食")),
    ("马来西亚频道", ("马来西亚", "malaysia", "astro", "rtm", "8tv", "ntv7", "tv okey")),
    ("德国频道", ("德国", "germany", "dw", "deutsche welle", "zdf", "ard", "kika")),
    ("法国频道", ("法国", "france", "france24", "france 24", "tf1", "bfm")),
    ("加拿大频道", ("加拿大", "canada", "cbc", "ctv", "global news", "citynews",
                   "ici montréal", "theweathernetworkca")),
    ("澳大利亚频道", ("澳大利亚", "australia", "abc australia", "sbs australia",
                     "7news", "9news", "sky news")),
    ("印度频道", ("印度", "india", "ndtv", "times now", "india today", "odisha",
                 "sanskar", "sunadithya", "dd sports", "wion")),
    ("泰国频道", ("泰国", "thailand", "thai pbs", "workpoint", "dltv")),
    ("越南频道", ("越南", "vietnam", "vtv", "can tho")),
    ("卡塔尔频道", ("卡塔尔", "qatar", "al jazeera", "aje", "半岛")),
    ("俄罗斯频道", ("俄罗斯", "russia", "rt arabic", "rt news", "rtr")),
    ("意大利频道", ("意大利", "italy", "rai")),
    ("西班牙频道", ("西班牙", "spain", "rtve", "antena 3")),
    ("土耳其频道", ("土耳其", "turkey", "trt", "minika")),
    ("阿联酋频道", ("阿联酋", "uae", "dubai tv", "abu dhabi")),
    ("印度尼西亚频道", ("印尼", "印度尼西亚", "indonesia", "trans tv")),
    ("菲律宾频道", ("菲律宾", "philippines", "gma", "abs-cbn")),
    ("巴西频道", ("巴西", "brazil", "brasil")),
    ("伊朗频道", ("伊朗", "iran", "press tv")),
    ("科威特频道", ("科威特", "kuwait")),
    ("摩洛哥频道", ("摩洛哥", "morocco", "2m")),
    ("阿尔及利亚频道", ("阿尔及利亚", "algerie", "algeria")),
    ("苏丹频道", ("苏丹", "sudan")),
    ("缅甸频道", ("缅甸", "myanmar", "dvb tv")),
    ("黎巴嫩频道", ("黎巴嫩", "lebanon", "al mayadeen")),
)


def _country_keyword_pattern(keyword: str) -> str:
    escaped = re.escape(keyword)
    if re.fullmatch(r"[a-z0-9]+", keyword.casefold()) and len(keyword) <= 3:
        return rf"(?<![a-z0-9]){escaped}(?![a-z0-9])"
    return escaped


_COUNTRY_PATTERNS = tuple(
    (group, re.compile("|".join(
        _country_keyword_pattern(keyword)
        for keyword in sorted(keywords, key=len, reverse=True)
    ), re.I))
    for group, keywords in _COUNTRY_RULES
)


def _country_from_text(text: str):
    normalized = _WS_ANY_RE.sub(" ", unicodedata.normalize("NFKC", text or "").casefold())
    for group, pattern in _COUNTRY_PATTERNS:
        if pattern.search(normalized):
            return group
    return None


_DROP_FALLBACK_KEYS = frozenset((
    "其他", "其它", "其他频道", "其它频道", "未分组", "未分类", "uncategorized",
    "境外", "境外频道", "境外台", "国外", "国外频道", "外国台", "海外频道",
    "国际台", "国际频道", "全球频道", "世界频道", "欧美频道", "亚洲频道",
    "使用公告", "公告", "北方广电",
    "天翼有线", "广东荔枝网", "广东台荔枝网", "xpt港台", "印尼频特",
    "地方频道",
))
_LOCAL_GROUP_KEYS = frozenset(("地方", "地方频道", "地方综合"))
_CANONICAL_GROUP_KEYS = frozenset(_group_merge_key(group) for group in CANONICAL_GROUPS)
_CANONICAL_GROUP_BY_KEY = {_group_merge_key(group): group for group in CANONICAL_GROUPS}


def _is_unusable_fallback_group(name: str) -> bool:
    key = _group_merge_key(name)
    if not key or key in _DROP_FALLBACK_KEYS:
        return True
    if "港澳台" in key or "港台" in key or "银河" in key or "咪咕" in key:
        return True
    return key not in _CANONICAL_GROUP_KEYS and key.endswith(("iptv", "网络"))


_CONTENT_NAME_RULES = (
    (re.compile(r"春晚"), "春晚频道"),
    (re.compile(r"说电影|电影解说|解说电影"), "影视解说"),
    (re.compile(r"纪录片|纪录电影|影像志"), "纪实频道"),
    (re.compile(r"动画|动漫|卡通"), "儿童频道"),
    (re.compile(r"教育|课堂"), "教育频道"),
    (re.compile(r"电子竞技|电竞"), "体育频道"),
    (re.compile(r"电视剧|连续剧|高分好剧|经典版|全集|剧场|第[0-9一二三四五六七八九十]+季"), "剧集轮播"),
    (re.compile(r"电影|影院|大片"), "电影轮播"),
    (re.compile(r"相声|小品"), "剧集轮播"),
)
_MUSIC_RE = re.compile(
    r"音乐|演唱会|音乐会|歌曲|金曲|情歌|舞曲|串烧|合集|精选[0-9]+首|热曲|"
    r"摇滚|民谣|说唱|嘻哈|电音|mp3|(?<![a-z])dj(?![a-z])|(?<![a-z])mv(?![a-z])",
    re.I,
)
_MUSIC_ARTIST_TITLE_RE = re.compile(r"^[^\-—–_]{2,30}[\-—–][^\-—–]{1,60}$")


def _content_from_name(name: str):
    for pattern, group in _CONTENT_NAME_RULES:
        if pattern.search(name):
            return group
    return None


def _music_from_name(name: str, current_group: str):
    if _MUSIC_RE.search(name):
        return "音乐频道"
    if _group_merge_key(current_group) in {"未分组", "未分类"}:
        if (_MUSIC_ARTIST_TITLE_RE.match(name)
                and not re.search(r"电影|电视剧|剧集|纪录片|解说|综艺", name)):
            return "音乐频道"
        if (re.fullmatch(r"[a-z0-9 .&'!]+", name, re.I)
                and not _country_from_text(name)
                and not re.search(r"tv|television|news|channel|sports?|movies?|kids|cartoon|anime",
                                  name, re.I)):
            return "音乐频道"
    return None


_GROUP_CONTEXT_RULES = (
    (re.compile(r"解说"), "影视解说"),
    (re.compile(r"春晚"), "春晚频道"),
    (re.compile(r"电视剧|剧集|剧场"), "剧集轮播"),
    (re.compile(r"影视频道"), "电影频道"),
    (re.compile(r"影视轮播|经典轮播|电影|影院|ak电影"), "电影轮播"),
    (re.compile(r"体育|竞技"), "体育频道"),
    (re.compile(r"动画|动漫|少儿|儿童|卡通"), "儿童频道"),
    (re.compile(r"纪录|纪实"), "纪实频道"),
    (re.compile(r"财经"), "财经频道"),
    (re.compile(r"音乐|mp3|mtv|演唱会|歌曲|dj"), "音乐频道"),
    (re.compile(r"广播|收音机|电台"), "广播频道"),
    (re.compile(r"戏曲"), "戏曲频道"),
    (re.compile(r"教育|课堂"), "教育频道"),
    (re.compile(r"文旅|旅游|生活"), "生活频道"),
)


def _group_context_group(group_name: str):
    """无频道名强特征时，使用明确的上游地区/内容组名；来源容器不兜底。"""
    key = _group_merge_key(group_name)
    if not key:
        return None
    standard = _CANONICAL_GROUP_BY_KEY.get(key)
    if standard:
        return standard
    if key in _PROVINCE_KEYWORDS:
        return _PROVINCE_KEYWORDS[key]
    for alias, group in _PROVINCE_KEYWORDS.items():
        if key in {alias + "综合", alias + "地方", alias + "地方频道"}:
            return group
    if key in _LOCAL_GROUP_KEYS:
        return "地方频道"
    if key == "中国国际电视台":
        return CENTRAL_GROUP
    if "香港" in key:
        return "香港频道"
    if "台湾" in key:
        return "台湾频道"
    if "澳门" in key:
        return "澳门频道"
    if "港澳台" in key or "港台" in key:
        return None
    country = _country_from_text(group_name)
    if country:
        return country
    for pattern, group in _GROUP_CONTEXT_RULES:
        if pattern.search(key):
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
    """识别频道名强特征；识别不出时返回 None，由调用方检查组名上下文或舍弃。

    内容频道优先命中 channel_groups.txt；电视台可再由别名表配合央视、
    港澳台、卫视、地名、国家与音乐关键词识别。来源容器名称不提供兜底。

    港澳台判定先于「卫视」，避免凤凰卫视这类境外台被抢进卫视频道；
    「卫视」再先于目录，省级卫视即使被模板重复列进地方频道也一律回归
    卫视频道，地方频道只保留城市台与地面频道。
    """
    nm = canonical_name(name, current_group)
    if not nm:
        return None
    # 「凤凰传奇」是歌手组合，名字里的「凤凰」不是香港凤凰卫视，一律归音乐组。
    if "凤凰传奇" in nm:
        return "音乐频道"
    region = _region_from_name(nm)
    if region:
        return region
    if re.match(r"^BRTV", nm, re.I):
        return "北京频道"
    known = is_known_alias(nm)
    central = is_central_channel(nm)
    if not known and not central and "卫视" not in nm:
        content = _content_from_name(nm)
        if content:
            return content
        music = _music_from_name(nm, current_group)
        if music:
            return music
    country = None if central else _country_from_text(nm)
    if country:
        return country
    if "卫视" in nm:
        return "卫视频道"
    # 已知名称但带强内容特征（如 NewTV·动作电影）：无地名冲突时按内容归类，
    # 央视/央卫品牌仍由上方 central 分支优先处理。
    if known and not central and not _province_for_channel(nm):
        content = _content_from_name(nm)
        if content:
            return content
    target = _CHANNEL_GROUPS.get(nm) or _CHANNEL_GROUPS.get(_squash_key(nm))
    if target:
        return target
    roll = _program_roll_group(nm)
    if roll:
        return roll
    if not known and not central:
        return None
    if central:
        return CENTRAL_GROUP
    if _PLACE_RE.match(nm):
        return "地方频道"
    return None


# ==================== 分组排序 ====================
def group_tier(name: str) -> int:
    """标准组按 GROUP_ORDER 排序；非标准组仅用于兼容调用，排在末尾。"""
    return _GROUP_RANK.get(name, 99)


def order_groups(groups, pin_first=(), local_groups=()):
    """置顶组 → 本地自定义组 → 标准组 → 其它上游组，组内顺序不动。"""
    pin = tuple(pin_first)
    local_rank = {name: i for i, name in enumerate(local_groups)}
    pinned = [g for g in groups if g[0] in pin]
    rest = [g for g in groups if g[0] not in pin]
    rest.sort(key=lambda g: (
        (0, local_rank[g[0]]) if g[0] in local_rank
        else (1, group_tier(g[0]))
    ))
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
