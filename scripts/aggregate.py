#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""aggregate.py —— 多源聚合、语义分组、URL 去重与测速择优。

核心约束：
    ★ 分组统一由 output.classify_channel 判定；无法可靠分组的节目直接舍弃。
    ★ 所有来源的同一标准组直接合并，不再给同名组加序号。
    ★ 按完整 URL 全局去重；同频道不同 URL 保留，并按首包速度排序。
    ★ 无效源剔除、分辨率探测和测速均有超时/预算，测速异常不阻断聚合。
    ★ 茂哥TV 只认 mgou_tv.txt，保持人工顺序并置顶。
    ★ --snapshot 保存已清洗但未归一的中间条目，供增强阶段复用，
      避免二次抓取，也保留分辨率标签供 ffprobe 实测。
    ★ tv.txt 与 tv.m3u 由同一份分组结果同步写出。
"""
import os
import re
import sys
import time
import urllib.parse
import urllib.request
from collections import OrderedDict

import settings  # noqa: F401  必须先应用 settings.txt，再读下面的环境变量常量
from canonical import canonical_name
from output import (
    write_txt, write_m3u, build_groups, classify_channel, CANONICAL_GROUPS,
)
from validate_lite import validate_urls, is_definitively_dead
from speed_test_lite import (
    speed_test as lite_speed_test,
    cached_results as cached_speed_results,
)
from probe_resolution import (
    probe_batch, relabel_name, ProbeCache, cached_heights,
)
import rank_lite
import local_tv
from grouping_common import (
    VALID_SCHEMES, HTTP_SCHEMES, DIRTY_NAME_MARKERS, MGOU_GROUP,
    parse_txt_groups, parse_m3u_groups, looks_like_m3u,
)

SOURCES_FILE = "sources.txt"             # ★ 上游源列表（可修改：仓库根目录 sources.txt）
MGOU_FILE = "mgou_tv.txt"                # ★ 茂哥TV 置顶节目（可修改：仓库根目录 mgou_tv.txt）
GROUP_BLACKLIST_FILE = os.environ.get("GROUP_BLACKLIST", "group_blacklist.txt")
NAME_BLACKLIST_FILE = os.environ.get("NAME_BLACKLIST", "name_blacklist.txt")
OUTPUT = "tv.txt"
RAW_OUTPUT = "tv_raw.txt"

REQUEST_TIMEOUT = float(os.environ.get("REQUEST_TIMEOUT", "20"))
MIRROR_TIMEOUT = float(os.environ.get("MIRROR_TIMEOUT", "15"))
MAX_RETRY = int(os.environ.get("MAX_RETRY", "2"))
PROBE_WORKERS = int(os.environ.get("PROBE_WORKERS", "8"))
FIRST_PROBE_MAX_ITEMS = int(os.environ.get("FIRST_PROBE_MAX_ITEMS", "1200"))
FIRST_PROBE_BUDGET_SEC = float(os.environ.get("FIRST_PROBE_BUDGET_SEC", "600"))
USER_AGENT = "Mozilla/5.0 (compatible; IPTV-Aggregator/2.0)"

# ★ 以下开关都来自仓库根目录 settings.txt（每行都有中文注释）
MIN_HEIGHT = int(os.environ.get("MIN_HEIGHT", "1080"))
DELETE_MODE = settings.get("DELETE_MODE", "definitive").strip().lower()

# 本地节目：用户自己实测可播，不参与死链剔除 / 清晰度门槛
_LOCAL_URLS = set()
# 本地节目里「模板中没有规则」的分组：url -> 组名，产物中原样保留该分组
_LOCAL_FORCED_GROUPS = {}
# 本轮校验是否完全没有收到有效 HTTP 响应，供后续出图校验避免二次误删
_NETWORK_ONLY_VALIDATION = False


# ==================== [1] 抓取与解析（自动识别 txt / m3u）====================

# ★ 抓取加速策略：GitHub raw 在国内常被拒连（WinError 10061 / 超时），
#   直连失败后依次尝试公共镜像；若系统代理配置了但代理没开，也自动改直连。
#   SOURCE_ACCEL=0 可关闭镜像加速。
SOURCE_ACCEL = os.environ.get("SOURCE_ACCEL", "1").strip().lower() not in (
    "0", "false", "no", "off")
GITHUB_HOSTS = {"raw.githubusercontent.com", "github.com", "gist.githubusercontent.com"}
GITHUB_MIRRORS = (
    "https://gh-proxy.com/",
    "https://ghfast.top/",
    "https://ghproxy.net/",
)


def _opener(direct: bool):
    """direct=True 时忽略系统代理，用于代理客户端未启动时的直连兜底。"""
    handlers = [urllib.request.ProxyHandler({})] if direct else []
    return urllib.request.build_opener(*handlers)


def _has_proxy() -> bool:
    try:
        return bool(urllib.request.getproxies())
    except Exception:
        return False


def _jsdelivr(url: str):
    """raw.githubusercontent.com/<owner>/<repo>/[refs/heads/]<branch>/<path> → jsDelivr。"""
    parsed = urllib.parse.urlsplit(url)
    if parsed.netloc.lower() != "raw.githubusercontent.com":
        return None
    parts = [p for p in parsed.path.split("/") if p]
    if len(parts) < 4:
        return None
    owner, repo, rest = parts[0], parts[1], parts[2:]
    if len(rest) >= 3 and rest[0] == "refs" and rest[1] == "heads":
        branch, path = rest[2], rest[3:]
    else:
        branch, path = rest[0], rest[1:]
    if not path:
        return None
    return f"https://cdn.jsdelivr.net/gh/{owner}/{repo}@{branch}/{'/'.join(path)}"


def mirror_urls(url: str):
    """GitHub 链接的镜像候选；普通链接返回空列表。"""
    if not SOURCE_ACCEL:
        return []
    host = urllib.parse.urlsplit(url).netloc.lower()
    if host not in GITHUB_HOSTS:
        return []
    mirrors = [prefix + url for prefix in GITHUB_MIRRORS]
    jsdelivr = _jsdelivr(url)
    if jsdelivr:
        mirrors.append(jsdelivr)
    return mirrors


def _fetch_once(target: str, timeout: float, direct: bool) -> str:
    encoded = urllib.parse.quote(target, safe=":/?#[]@!$&'()*+,;=%")
    req = urllib.request.Request(encoded, headers={"User-Agent": USER_AGENT})
    with _opener(direct).open(req, timeout=timeout) as resp:
        text = resp.read().decode("utf-8", errors="ignore")
    if not text.strip():
        raise ValueError("响应为空")
    return text


def fetch_url(url: str) -> str:
    errors = []
    mirrors = mirror_urls(url)
    # 有镜像时直连只试一次，避免在已被墙的 GitHub 上反复等超时。
    attempts = 1 if mirrors else MAX_RETRY + 1
    for attempt in range(attempts):
        try:
            return _fetch_once(url, REQUEST_TIMEOUT, False)
        except Exception as e:
            errors.append(e)
            if attempt + 1 < attempts:
                time.sleep(0.5)
    # 系统代理配了但代理客户端没开时，所有请求都会被拒连，改直连再试一次。
    if _has_proxy():
        try:
            text = _fetch_once(url, REQUEST_TIMEOUT, True)
            print(f"[ACCEL] 系统代理不可用，已改为直连: {url}")
            return text
        except Exception as e:
            errors.append(e)
    for mirror in mirrors:
        try:
            text = _fetch_once(mirror, MIRROR_TIMEOUT, False)
        except Exception:
            continue
        print(f"[ACCEL] 直连失败，已改走镜像: {mirror}")
        return text
    last = errors[-1] if errors else "未知错误"
    extra = f"（已尝试 {len(mirrors)} 个加速镜像）" if mirrors else ""
    raise RuntimeError(f"下载失败 {url}: {last}{extra}")


def read_local_or_remote(src: str) -> str:
    if src.startswith(("http://", "https://")):
        return fetch_url(src)
    with open(src, "rb") as f:
        return f.read().decode("utf-8", errors="ignore")


def load_sources(path: str = SOURCES_FILE):
    if not os.path.exists(path):
        print(f"[WARN] 未找到 {path}，跳过抓取", file=sys.stderr)
        return []
    lines = []
    for raw in read_local_or_remote(path).splitlines():
        s = raw.strip()
        if not s or s.startswith("#"):
            continue
        lines.append(s)
    return lines


def parse_m3u_or_txt(text: str):
    """自适应解析 m3u / txt，返回 [(组名, 频道名, 地址), ...]。

    · txt：以「组名,#genre#」行为分组头，头前条目归「未分组」。
    · m3u：取 #EXTINF 的 group-title 属性（兼容 #EXTGRP: 行），缺失归「未分组」。
    · 格式按内容自动识别（#EXTM3U / #EXTINF 计数），与文件后缀无关。
    · 解析实现委托 grouping_common（与 normalize / ci 共用一份），此处只做分发。
    """
    if looks_like_m3u(text):
        return parse_m3u_groups(text)
    return parse_txt_groups(text)


def aggregate(sources):
    """逐源抓取解析，返回 [每个源的 [(组名, 频道名, 地址), ...]]（保持源顺序）。"""
    sources_items = []
    ok = 0
    for src in sources:
        try:
            text = read_local_or_remote(src)
        except Exception as e:
            print(f"[WARN] 抓取失败，跳过: {src} ({e})", file=sys.stderr)
            sources_items.append([])
            continue
        try:
            items = parse_m3u_or_txt(text)
        except Exception as e:
            print(f"[WARN] 解析失败，跳过: {src} ({e})", file=sys.stderr)
            sources_items.append([])
            continue
        # 这里不提前按 URL 去重：若同 URL 的首条无法分组、后续条目可分组，
        # 提前去重会误杀有效源。最终由 output.build_groups 在归类后全局去重。
        lst = [(g, nm, u) for g, nm, u in items
               if nm and u.startswith(VALID_SCHEMES)]
        groups = len({g for g, _, _ in lst})
        sources_items.append(lst)
        ok += 1
        print(f"[FETCH] {src} -> {len(lst)} 条 / {groups} 组")
    print(f"[AGG] {ok}/{len(sources)} 个源成功")
    return sources_items


# ==================== [2] 黑名单与组名处理 ====================

def _read_text(path: str) -> str:
    data = open(path, "rb").read()
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return data.decode("utf-8", errors="ignore")


def _load_blacklist(path: str, label: str) -> set:
    """黑名单文件：每行一个名称，# 开头为注释（不支持行内注释）。"""
    if not os.path.exists(path):
        print(f"[WARN] 未找到{label}: {path}（在仓库根目录创建即可启用）", file=sys.stderr)
        return set()
    names = set()
    for raw in _read_text(path).splitlines():
        s = raw.strip()
        if s and not s.startswith("#"):
            names.add(s)
    print(f"[BL] {label}载入 {len(names)} 条（{path}）")
    return names


_NAME_BL = None


def _name_blacklist() -> set:
    global _NAME_BL
    if _NAME_BL is None:
        _NAME_BL = _load_blacklist(NAME_BLACKLIST_FILE, "频道名黑名单")
    return _NAME_BL


def apply_group_blacklist(sources_items, blacklist: set):
    """对上游「原始组名」生效：命中的分组整组剔除。"""
    if not blacklist:
        return sources_items, 0
    out, dropped = [], 0
    dropped_groups = []
    for src in sources_items:
        keep = []
        for g, nm, url in src:
            if g in blacklist:
                dropped += 1
                if g not in dropped_groups:
                    dropped_groups.append(g)
            else:
                keep.append((g, nm, url))
        out.append(keep)
    if dropped:
        shown = "、".join(dropped_groups[:8]) + ("…" if len(dropped_groups) > 8 else "")
        print(f"[BL] 组名黑名单剔除 {dropped} 条（组：{shown}）")
    return out, dropped


def drop_reserved_group(sources_items):
    """剥离上游混入的「茂哥TV」组：保留组名只归置顶区（mgou_tv.txt）。"""
    out, dropped = [], 0
    for src in sources_items:
        keep = [(g, nm, url) for g, nm, url in src if g != MGOU_GROUP]
        dropped += len(src) - len(keep)
        out.append(keep)
    if dropped:
        print(f"[MGOU] 上游同名组剔除 {dropped} 条（由置顶源 {MGOU_FILE} 接管）")
    return out


# ==================== [3] 规范化与写出 ====================

def normalize_text_line(name: str, url: str):
    name, url = name.strip(), url.strip()
    if not name or not url or not url.startswith(VALID_SCHEMES):
        return None
    if any(m in name for m in DIRTY_NAME_MARKERS):
        return None
    return (name, url)


def write_raw(items, path: str = RAW_OUTPUT):
    """写出保留原始组名和清晰度标签的扁平快照（不写 m3u）。"""
    groups = OrderedDict()
    for g, nm, url in items:
        groups.setdefault(g, []).append((nm, url))
    write_txt(list(groups.items()), path)
    print(f"[SNAPSHOT] {path}（{len(items)} 条）")


def _load_mgou_items() -> list:
    """读取受版本控制的茂哥TV 置顶节目；缺失则返回空（不阻断）。"""
    if not os.path.exists(MGOU_FILE):
        return []
    try:
        items = parse_m3u_or_txt(_read_text(MGOU_FILE))
        mgou, _ = split_mgou(items)
        dedup = OrderedDict()
        for nm, url in mgou:
            dedup.setdefault(url, (nm, url))  # 置顶区同样按 URL 去重，顺序不变
        items = list(dedup.values())
        print(f"[MGOU] 置顶源 {MGOU_FILE} -> {len(items)} 条（完全隔离、不参与黑名单 / 探测 / 剔除）")
        return items
    except Exception as e:
        print(f"[WARN] 读取 {MGOU_FILE} 失败: {e}", file=sys.stderr)
        return []


def split_mgou(items):
    """[(组名, 频道名, 地址)] -> (茂哥TV条目 [(名, 地址)], 其余 [(组名, 名, 地址)])。"""
    mgou, others = [], []
    for g, nm, url in items:
        if g == MGOU_GROUP:
            mgou.append((nm, url))
        else:
            others.append((g, nm, url))
    return mgou, others


def _strip_mgou(items):
    """入口防御：剥离同名组或名称含「茂哥TV」的普通条目，置顶区只认人工文件。"""
    others, leaked = [], 0
    for g, nm, url in items:
        if g == MGOU_GROUP or MGOU_GROUP in (nm or ""):
            leaked += 1
        else:
            others.append((g, nm, url))
    if leaked:
        print(f"[MGOU] 入口剥离混入的茂哥TV条目 {leaked} 条（已交由置顶区单独输出）")
    return others


_LABEL_H_RE = re.compile(r"[\(（](\d{2,4})[ip]p?[\)）]", re.I)
_TAG_RE = re.compile(r"[\(（]\d{2,4}[ip]p?[\)）]|HD|UHD", re.I)


def _label_height(nm: str) -> int:
    m = _LABEL_H_RE.search(nm or "")
    return int(m.group(1)) if m else 0


def _load_local_items():
    """读取本地节目文件，返回 ([(组名, 频道名, 地址)], {url: 强制分组})。

    这些是用户在自己网络里实测过的源：会与上游节目一起聚合分组，排在每个
    频道最前面（settings.txt 里 LOCAL_FIRST=1），且不参与死链剔除与清晰度门槛。
    分组规则见 local_tv.py：标准分组照常重新归类，非标准分组原样保留。
    """
    try:
        items, forced, stats = local_tv.load()
    except Exception as e:
        print(f"[WARN] 解析本地节目失败: {e}", file=sys.stderr)
        return [], {}
    if not stats.get("exists"):
        print(f"[LOCAL] 未找到本地节目 {local_tv.path()}（可选，在仓库根目录创建即可）")
        return [], {}
    print(f"[LOCAL] 本地节目 {local_tv.path()} -> {stats['items']} 条"
          f"（重新分组 {stats['regroup']} 条、保留分组 {stats['kept']} 条）")
    if stats["kept"]:
        groups = [g for g in stats["groups"] if g not in CANONICAL_GROUPS]
        print(f"[LOCAL] 模板中没有规则、原样保留的分组：{'、'.join(groups) or '无'}")
    return items, forced


def validate_stage(items):
    """剔除无效节目源（http/https 才能探测；rtp/rtsp/udp 保守保留）。

    ★ 工作流跑在海外服务器：深度校验判死不等于国内不能播。因此默认
      DELETE_MODE=definitive 只删「彻底死链」（404/410、域名解析失败、
      明确返回网页错误页），超时 / 403 / 502 等一律保留。
    """
    global _NETWORK_ONLY_VALIDATION
    _NETWORK_ONLY_VALIDATION = False
    if os.environ.get("DISABLE_VALIDATE", "0") == "1":
        print("[VALIDATE] 已关闭（DISABLE_VALIDATE=1），跳过剔除")
        return items, 0
    if DELETE_MODE == "off":
        print("[VALIDATE] 策略=off，一条都不删")
        return items, 0

    http_items = [(g, nm, u) for g, nm, u in items if u.startswith(HTTP_SCHEMES)]
    other_items = [(g, nm, u) for g, nm, u in items if not u.startswith(HTTP_SCHEMES)]
    results = validate_urls([(nm, u) for _, nm, u in http_items])
    # 整批都是无 HTTP 状态的网络失败时，不能把「本机网络/代理整体不可用」
    # 误判成所有源都死了；否则 strict 会把节目单清空。混合结果仍按严格策略处理。
    if (DELETE_MODE == "strict" and results and
            all(not info.get("alive") and info.get("status") is None and
                info.get("reason") in {"network", "timeout", "exception"}
                for info in results.values())):
        print(f"[VALIDATE] {len(results)} 条均为网络层失败，未收到任何有效 HTTP 响应；"
              "本次跳过剔除，保留原始源（请检查本机网络/代理）")
        _NETWORK_ONLY_VALIDATION = True
        return items, 0
    kept, dropped, kept_unknown = list(other_items), 0, 0
    for g, nm, u in http_items:
        info = results.get(u)
        if u in _LOCAL_URLS:
            kept.append((g, nm, u))          # 本地实测源永不剔除
            continue
        if info is None:
            kept.append((g, nm, u))          # 预算未覆盖：保守保留
            continue
        should_drop = (not info.get("alive")) if DELETE_MODE == "strict" \
            else is_definitively_dead(info)
        if should_drop:
            dropped += 1
            continue
        if not info.get("alive"):
            kept_unknown += 1
        kept.append((g, nm, u))
    print(f"[VALIDATE] 策略={DELETE_MODE}，剔除 {dropped} 条彻底死链"
          f"（外网不可达但保留 {kept_unknown} 条，国外打不开国内可能能播）")
    return kept, dropped


def m3u_path_of(txt_path: str) -> str:
    """tv.txt → tv.m3u：m3u 路径跟随 txt 路径派生。"""
    return txt_path[:-len(".txt")] + ".m3u" if txt_path.endswith(".txt") else txt_path + ".m3u"


def _write_out(items, mgou_items, dst, speed_results=None, heights=None,
               forced_groups=None, label="[DONE]"):
    """组装分组 → 排序 → 写 tv.txt + tv.m3u，返回总条数。

    分组归类 / 去重 / 排序 / 组间排队全部委托 output.build_groups（唯一实现），
    与 normalize_tv.py 共用同一套规则，避免多处逻辑漂移。
    """
    groups = build_groups(items, mgou_items=mgou_items,
                          speed_results=speed_results, heights=heights,
                          forced_groups=forced_groups)
    write_txt(groups, dst)
    write_m3u(groups, m3u_path_of(dst))
    total = sum(len(it) for _, it in groups)
    print(f"{label} {dst} + {m3u_path_of(dst)}（{len(groups)} 组 / {total} 条，茂哥TV 置顶）")
    return total


def regroup_and_write(items, dst: str, mgou_items=None, snapshot=None):
    """主管线：清洗 → 保底写出 → 实测 → 测速 → 最终写出。"""
    if mgou_items is None:
        mgou_items = []
    # 置顶区只认 mgou_tv.txt；普通条目即使伪装成同名组也不进入置顶区。
    other = _strip_mgou(items)

    # ---- [阶段 0a] 频道名黑名单 ----
    name_bl = _name_blacklist()
    if name_bl:
        before = len(other)
        other = [t for t in other if t[1] not in name_bl]
        if before != len(other):
            print(f"[BL] 频道名黑名单剔除 {before - len(other)} 条")

    # ---- [阶段 0b] 名称标签门槛 ----
    # 必须用「原始名称」判定：canonical 会剥掉 (360p) 这类分辨率标签。
    if MIN_HEIGHT > 0:
        before = len(other)
        other = [(g, nm, u) for g, nm, u in other
                 if u in _LOCAL_URLS
                 or not _label_height(nm) or _label_height(nm) >= MIN_HEIGHT]
        if before != len(other):
            print(f"[INFO] 名称标签门槛 <{MIN_HEIGHT}p 预筛 {before - len(other)} 条")

    # ---- [阶段 0c] 外国 / 不规则条目先舍弃，不占用后续网络探测预算 ----
    # 本地节目里「模板中没有规则」的分组按约定原样保留，不做归类预筛。
    before = len(other)
    other = [(g, nm, u) for g, nm, u in other
             if u in _LOCAL_FORCED_GROUPS or classify_channel(nm, g) is not None]
    if before != len(other):
        print(f"[GROUP] 外国、未知或不规则条目预筛 {before - len(other)} 条")

    # ---- [阶段 0d] 剔除无效源（内容级并发探测，带缓存与预算）----
    other, _vdropped = validate_stage(other)

    # 增强阶段复用这一份已清洗、仍带清晰度标签的条目，不重复抓取；
    # 内容校验结果带缓存，增强阶段可继续覆盖快速阶段未探测的源。
    if snapshot:
        write_raw(other, snapshot)

    # ---- [阶段 1] 保底写出 ----
    # 纯 CPU 秒级完成。即使后面的抓流/测速把 job 拖到超时被取消，
    # 仓库里也已经有一份合法、规范、过了门槛的 tv.txt / tv.m3u。
    if os.environ.get("EARLY_WRITE", "true").lower() in ("1", "true", "yes"):
        _write_out([(g, canonical_name(nm, g), u) for g, nm, u in other],
                   mgou_items, dst, forced_groups=_LOCAL_FORCED_GROUPS,
                   label="[EARLY] 保底写出")

    # ---- [阶段 2] 抓流实测（并发 + 条数/时间双预算）----
    probe_info = {}
    if os.environ.get("DISABLE_PROBE") != "1":
        seen_url, to_probe = set(), []
        for g, nm, url in other:
            if _TAG_RE.search(nm) and url not in seen_url:
                seen_url.add(url)
                to_probe.append((nm, url))
        if to_probe:
            print(f"[INFO] 抓流实测候选 {len(to_probe)} 条（PROBE_MAX_ITEMS 限流）...")
            results = probe_batch(to_probe, workers=PROBE_WORKERS)
            # ★ 逐条按「自己的名称 + 该 URL 的实测」改名，不能按 url 建映射再回填：
            #   多个频道共用同一条线路时（多源聚合极常见），url 键会互相覆盖。
            relabelled, changed = [], 0
            for g, nm, url in other:
                new_nm = relabel_name(nm, results.get(url))
                if new_nm != nm:
                    changed += 1
                relabelled.append((g, new_nm, url))
            other = relabelled
            print(f"[INFO] 清晰度修正 {changed} 条（DISABLE_PROBE=1 可关闭）")
            probe_info = {u: results[u] for u in dict.fromkeys(u for _, u in to_probe)
                          if results.get(u)}
        else:
            print("[INFO] 无标注清晰度的源，跳过抓流实测")

    # ---- [阶段 3] 清晰度门槛：实测优先，回退名称标签 ----
    def _eff_height(nm: str, info: dict) -> int:
        measured = (info or {}).get("height", 0)
        return measured or _label_height(nm)

    below = kept_fb = 0
    kept = []
    for g, nm, url in other:
        if url in _LOCAL_URLS:               # 本地实测源不参与清晰度门槛
            kept.append((g, nm, url))
            continue
        h = _eff_height(nm, probe_info.get(url))
        if not h:
            kept_fb += 1
            kept.append((g, nm, url))
        elif h < MIN_HEIGHT:
            below += 1
        else:
            kept.append((g, nm, url))
    other = kept
    if below:
        print(f"[INFO] 清晰度门槛 <{MIN_HEIGHT}p 舍弃 {below} 条"
              f"（保守保留无标注 {kept_fb} 条）")

    # ---- [阶段 4] 本机测速（速度排序或卡顿剔除任一开启时执行）----
    # ★ 工作流在海外服务器，默认 SORT_SPEED=0、LAG_MAX_SEC=0，完全不测速。
    #   桌面版由用户在自己网络里运行，可分别选择是否按速度排序、是否剔除卡顿。
    try:
        lag_max = float(settings.get("LAG_MAX_SEC", "0") or 0)
    except (ValueError, TypeError):
        lag_max = 0.0
    need_speed = settings.flag("SORT_SPEED", False) or lag_max > 0
    speed_results = {}
    heights = cached_heights()               # 只读缓存，零网络（SORT_HEIGHT=0 时不参与排序）
    if need_speed:
        seen, all_urls = set(), []
        for g, nm, url in other:
            if url not in seen:
                seen.add(url)
                all_urls.append((f"{g}|{nm}", url))
        try:
            if os.environ.get("DISABLE_SPEED") == "1":
                speed_results = cached_speed_results(all_urls)
                if speed_results:
                    print(f"[SPEED] 已关闭网络测速，按缓存为 {len(speed_results)} 条源排序")
            else:
                speed_results = lite_speed_test(all_urls)
        except Exception as e:
            print(f"[WARN] 测速异常，跳过择优: {e}", file=sys.stderr)
    else:
        print("[SPEED] 速度排序与卡顿剔除均关闭：不测速")

    # ---- [阶段 4a] 卡顿剔除（LAG_MAX_SEC>0 且已测速时启用）----
    # 本地网络下，首包耗时近似播放器开局卡顿：http 源中「测速失败 / 首包超过阈值 /
    # 未被测到」的一律判定为预测卡顿并删除；rtp/rtsp/udp 组播源无法 http 测速，保守保留。
    # 测速也采用同样的故障保护：全部连 HTTP 状态都没拿到时，卡顿剔除没有
    # 可靠依据，不能把整批源删空；有成功或明确 HTTP 响应时仍按阈值处理。
    all_speed_network = bool(speed_results) and all(
        not r.get("ok") and r.get("status") is None for r in speed_results.values())
    if lag_max > 0 and all_speed_network:
        print(f"[LAG] {len(speed_results)} 条均为无状态网络失败，跳过卡顿剔除，保留原始源")
    elif lag_max > 0 and speed_results:
        before = len(other)
        kept = []
        drop_fail = drop_slow = drop_untested = 0
        for g, nm, url in other:
            if not url.startswith(HTTP_SCHEMES):
                kept.append((g, nm, url))          # 组播源保留
                continue
            r = speed_results.get(url)
            if r is None:
                drop_untested += 1                 # 未测到=不可靠，删
                continue
            if not r.get("ok"):
                drop_fail += 1                     # 测速失败=卡顿/死链，删
                continue
            rt = r.get("response_time")
            if rt is not None and rt > lag_max:
                drop_slow += 1                     # 首包过慢=预测卡顿，删
                continue
            kept.append((g, nm, url))
        other = kept
        print(f"[LAG] 卡顿剔除 {before - len(other)} 条"
              f"（测速失败 {drop_fail}、首包>{lag_max}s {drop_slow}、未测 {drop_untested}），"
              f"保留 {len(other)} 条")

    # ---- [阶段 4b] 默认首源出图校验（仅当 settings.txt 里 FIRST_SOURCE_PROBE=1）----
    # 海外 ffprobe 探测国内源容易误判，默认关闭；开启后仅剔除已实际探测失败的源。
    if (settings.flag("FIRST_SOURCE_PROBE", False) and
            os.environ.get("DISABLE_PROBE") != "1" and
            not _NETWORK_ONLY_VALIDATION and not all_speed_network):
        by_channel = OrderedDict()
        for g, nm, url in other:
            key = (g, canonical_name(nm, g))
            urls = by_channel.setdefault(key, [])
            if url not in urls:
                urls.append(url)
        first_items = []
        for (_g, nm), urls in by_channel.items():
            first = sorted(urls, key=lambda u: rank_lite.rank_key(
                u, speed_results, heights))[0]
            if first.startswith(HTTP_SCHEMES):
                first_items.append((nm, first))
        if first_items:
            print(f"[PLAYABLE] 默认首源出图校验候选 {len(first_items)} 条")
            first_cache = ProbeCache()
            probe_batch(first_items, workers=PROBE_WORKERS, cache=first_cache,
                        budget=FIRST_PROBE_BUDGET_SEC,
                        max_items=FIRST_PROBE_MAX_ITEMS, label="firstprobe")
            failed_first = {u for _, u in first_items
                            if first_cache.has(u) and first_cache.get(u) is None}
            if failed_first:
                before = len(other)
                other = [item for item in other if item[2] not in failed_first]
                print(f"[PLAYABLE] 首源无视频或无法解码，剔除 {before - len(other)} 条；"
                      f"同频道备用源自动顺位")

    # ---- [阶段 5] 最终写出（此处归一，保证命名满足 CI 断言）----
    _write_out([(g, canonical_name(nm, g), u) for g, nm, u in other],
               mgou_items, dst, speed_results=speed_results, heights=heights,
               forced_groups=_LOCAL_FORCED_GROUPS)


def _bootstrap(dst: str, mgou_items: list):
    """无源可用时的兜底：写出「仅茂哥TV」的种子 tv.txt / tv.m3u 并正常退出（ecode 0）。

    保证仓库在任何情况下都有一份可被订阅的产物，工作流不会因首次运行而变红。
    """
    if not mgou_items:
        print("[FATAL] 无可用上游源，且 mgou_tv.txt 为空，无法产出 tv.txt", file=sys.stderr)
        sys.exit(1)
    print(f"[WARN] 无可用上游源且无旧 tv.txt；仅输出茂哥TV 兜底 {len(mgou_items)} 条",
          file=sys.stderr)
    _write_out([], mgou_items, dst, label="[BOOTSTRAP] 仅茂哥TV")
    sys.exit(0)


def main():
    import argparse
    parser = argparse.ArgumentParser(
        description="多源聚合 + 语义分组 + URL 去重 + 测速排序，产出 tv.txt / tv.m3u")
    parser.add_argument("--no-final", action="store_true", help="只产出扁平 tv_raw.txt（调试）")
    parser.add_argument("--in", dest="infile", default=None, help="指定输入文件（跳过抓取）")
    parser.add_argument("--out", dest="outfile", default=OUTPUT, help="最终输出路径")
    parser.add_argument("--snapshot", default=None, help="保存供增强阶段复用的已清洗中间条目")
    args = parser.parse_args()

    mgou_items = _load_mgou_items()

    if args.infile:
        if not os.path.exists(args.infile):
            keep = os.environ.get("FORCE_KEEP", "true").lower() in ("1", "true", "yes")
            if keep and os.path.exists(args.outfile):
                print(f"[WARN] 输入文件 {args.infile} 不存在，保留已有 {args.outfile}", file=sys.stderr)
                sys.exit(0)
            print(f"[WARN] 输入文件不存在: {args.infile}", file=sys.stderr)
            _bootstrap(args.outfile, mgou_items)
        file_mgou, other = split_mgou(parse_m3u_or_txt(_read_text(args.infile)))
        if file_mgou and not mgou_items:
            # 仅在人工置顶文件缺失时回退到输入中的置顶区，且按 URL 去重。
            mgou_items = list(OrderedDict((url, (nm, url)) for nm, url in file_mgou).values())
        sources_items = [other]
        print(f"[AGG] 从 {args.infile} 读取 {len(other)} 条（跳过抓取）")
    else:
        sources = load_sources()
        if not sources:
            keep = os.environ.get("FORCE_KEEP", "true").lower() in ("1", "true", "yes")
            if keep and os.path.exists(args.outfile):
                print("[WARN] 未找到 sources.txt 且无 --in，FORCE_KEEP 保留旧文件", file=sys.stderr)
                sys.exit(0)
            _bootstrap(args.outfile, mgou_items)
        sources_items = aggregate(sources)

    # ---- 本地节目：最先入场（去重时先占位），与上游节目一起聚合分组 ----
    global _LOCAL_URLS, _LOCAL_FORCED_GROUPS
    local_items, local_forced = _load_local_items()
    _LOCAL_URLS = {u for _, _, u in local_items}
    _LOCAL_FORCED_GROUPS = dict(local_forced)
    if local_items:
        sources_items.insert(0, local_items)

    # ---- 组名处理：黑名单 + 保留组剥离；标准组在 build_groups 统一归类合并 ----
    group_bl = _load_blacklist(GROUP_BLACKLIST_FILE, "组名黑名单")
    sources_items, _ = apply_group_blacklist(sources_items, group_bl)
    sources_items = drop_reserved_group(sources_items)

    items = [t for src in sources_items for t in src]
    if not items:
        keep = os.environ.get("FORCE_KEEP", "true").lower() in ("1", "true", "yes")
        # ★ 保底顺序：旧 tv.txt > 茂哥TV 种子 > 失败退出。
        if keep and os.path.exists(args.outfile):
            print("[WARN] 聚合结果为空；FORCE_KEEP=true，保留旧 tv.txt", file=sys.stderr)
            sys.exit(0)
        _bootstrap(args.outfile, mgou_items)

    cleaned = []
    for g, nm, url in items:
        pair = normalize_text_line(nm, url)
        if pair is None:
            continue
        nm2, url2 = pair
        cleaned.append((g, nm2, url2))

    # ★ --no-final 产出带组名的扁平调试中间产物
    if args.no_final:
        write_raw(cleaned)
        print(f"[DONE] 调试中间产物 {RAW_OUTPUT}（{len(cleaned)} 条，跳过正式写出）")
        return

    regroup_and_write(cleaned, args.outfile, mgou_items=mgou_items,
                      snapshot=args.snapshot)


if __name__ == "__main__":
    main()
