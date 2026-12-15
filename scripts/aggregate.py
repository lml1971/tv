#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""aggregate.py —— 多源聚合、语义分组、URL 去重与测速择优。

核心约束：
    ★ 分组统一由 output.classify_channel 判定；无法可靠分组的节目直接舍弃。
    ★ 所有来源的同一标准组直接合并，不再给同名组加序号。
    ★ 按完整 URL 全局去重；同频道不同 URL 保留，并按「归属 → 可播性 → 首包
      速度」排序（rank_lite），死链与只快不稳的境外中转源不再抢占首条。
    ★ 无效源剔除、分辨率探测、归属查询和测速均有超时/预算，异常不阻断聚合。
    ★ 茂哥TV 只认 mgou_tv.txt，保持人工顺序并置顶。
    ★ --snapshot 保存已清洗但未归一的中间条目，供增强阶段复用，
      避免二次抓取，也保留分辨率标签供 ffprobe 实测。
    ★ tv.txt 与 tv.m3u 由同一份分组结果同步写出。
"""
import os
import re
import shutil
import sys
import time
import urllib.parse
import urllib.request
from collections import OrderedDict

from canonical import canonical_name
from output import write_txt, write_m3u, build_groups, classify_channel
from validate_lite import validate_urls
from speed_test_lite import (
    speed_test as lite_speed_test,
    cached_results as cached_speed_results,
)
from probe_resolution import (
    probe_batch, relabel_name, first_probe_cache,
)
from geo_lite import resolve_urls as resolve_geo
from rank_lite import Ranker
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
MAX_RETRY = int(os.environ.get("MAX_RETRY", "2"))
PROBE_WORKERS = int(os.environ.get("PROBE_WORKERS", "8"))
FIRST_PROBE_MAX_ITEMS = int(os.environ.get("FIRST_PROBE_MAX_ITEMS", "1200"))
FIRST_PROBE_BUDGET_SEC = float(os.environ.get("FIRST_PROBE_BUDGET_SEC", "600"))
USER_AGENT = "Mozilla/5.0 (compatible; IPTV-Aggregator/2.0)"

MIN_HEIGHT = int(os.environ.get("MIN_HEIGHT", "1080"))


# ==================== [1] 抓取与解析（自动识别 txt / m3u）====================

def fetch_url(url: str) -> str:
    encoded_url = urllib.parse.quote(url, safe=":/?#[]@!$&'()*+,;=%")
    req = urllib.request.Request(encoded_url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=REQUEST_TIMEOUT) as resp:
        return resp.read().decode("utf-8", errors="ignore")


def read_local_or_remote(src: str) -> str:
    if src.startswith(("http://", "https://")):
        last_err = None
        for _ in range(MAX_RETRY + 1):
            try:
                return fetch_url(src)
            except Exception as e:
                last_err = e
                time.sleep(1)
        raise RuntimeError(f"下载失败 {src}: {last_err}")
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


def validate_stage(items):
    """剔除无效节目源（http/https 才能探测；rtp/rtsp/udp 保守保留）。

    返回 (保留条目, 剔除条数, 校验结果表)。校验结果同时用于排序：
    「本轮深度校验通过」的线路会排在同一频道的最前面。
    """
    if os.environ.get("DISABLE_VALIDATE", "0") == "1":
        print("[VALIDATE] 已关闭（DISABLE_VALIDATE=1），跳过剔除")
        return items, 0, {}
    http_items = [(g, nm, u) for g, nm, u in items if u.startswith(HTTP_SCHEMES)]
    other_items = [(g, nm, u) for g, nm, u in items if not u.startswith(HTTP_SCHEMES)]
    results = validate_urls([(nm, u) for _, nm, u in http_items])
    kept, dropped = list(other_items), 0
    for g, nm, u in http_items:
        info = results.get(u)
        if info is not None and not info.get("alive"):
            dropped += 1
            continue
        kept.append((g, nm, u))
    print(f"[VALIDATE] 剔除无效源 {dropped} 条（未覆盖项保守保留）")
    return kept, dropped, results


def m3u_path_of(txt_path: str) -> str:
    """tv.txt → tv.m3u：m3u 路径跟随 txt 路径派生。"""
    return txt_path[:-len(".txt")] + ".m3u" if txt_path.endswith(".txt") else txt_path + ".m3u"


_FFPROBE_OK = None


def _probe_ready() -> bool:
    """ffprobe 可用性检查。

    CI 里 `apt-get install ffmpeg` 是 continue-on-error：装不上时旧逻辑会把
    每一条抓流都当成「无视频」，进而误删每频道首源。这里显式检查一次，
    缺 ffprobe 就整体跳过抓流阶段，宁可少一层校验也不误删。
    """
    global _FFPROBE_OK
    if os.environ.get("DISABLE_PROBE") == "1":
        return False
    if _FFPROBE_OK is None:
        _FFPROBE_OK = shutil.which("ffprobe") is not None
        if not _FFPROBE_OK:
            print("[WARN] 未找到 ffprobe，跳过抓流实测 / 首源出图校验", file=sys.stderr)
    return _FFPROBE_OK


def _write_out(items, mgou_items, dst, ranker=None, label="[DONE]"):
    """组装分组 → 排序 → 写 tv.txt + tv.m3u，返回总条数。

    分组归类 / 去重 / 排序 / 组间排队全部委托 output.build_groups（唯一实现），
    与 normalize_tv.py 共用同一套规则，避免多处逻辑漂移。ranker 提供同频道
    多线路的排序键（归属 → 可播性 → 速度）。
    """
    groups = build_groups(items, mgou_items=mgou_items, ranker=ranker)
    write_txt(groups, dst)
    write_m3u(groups, m3u_path_of(dst))
    total = sum(len(it) for _, it in groups)
    print(f"{label} {dst} + {m3u_path_of(dst)}（{len(groups)} 组 / {total} 条，茂哥TV 置顶）")
    return total


def regroup_and_write(items, dst: str, mgou_items=None, snapshot=None):
    """主管线：清洗 → 保底写出 → 实测 → 归属 → 测速 → 首源复核 → 最终写出。"""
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
                 if not _label_height(nm) or _label_height(nm) >= MIN_HEIGHT]
        if before != len(other):
            print(f"[INFO] 名称标签门槛 <{MIN_HEIGHT}p 预筛 {before - len(other)} 条")

    # ---- [阶段 0c] 外国 / 不规则条目先舍弃，不占用后续网络探测预算 ----
    before = len(other)
    other = [(g, nm, u) for g, nm, u in other if classify_channel(nm, g) is not None]
    if before != len(other):
        print(f"[GROUP] 外国、未知或不规则条目预筛 {before - len(other)} 条")

    # ---- [阶段 0d] 剔除无效源（内容级并发探测，带缓存与预算）----
    other, _vdropped, validate_results = validate_stage(other)

    # 增强阶段复用这一份已清洗、仍带清晰度标签的条目，不重复抓取；
    # 内容校验结果带缓存，增强阶段可继续覆盖快速阶段未探测的源。
    if snapshot:
        write_raw(other, snapshot)

    # ---- [阶段 1] 保底写出 ----
    # 纯 CPU 秒级完成。即使后面的抓流/测速把 job 拖到超时被取消，
    # 仓库里也已经有一份合法、规范、过了门槛的 tv.txt / tv.m3u。
    # 这一版还没有测速/归属信息，但已经可以按「深度校验通过」把可播源排前。
    if os.environ.get("EARLY_WRITE", "true").lower() in ("1", "true", "yes"):
        early_ranker = Ranker(validate=validate_results)
        _write_out([(g, canonical_name(nm, g), u) for g, nm, u in other],
                   mgou_items, dst, ranker=early_ranker, label="[EARLY] 保底写出")

    # ---- [阶段 2] 抓流实测（并发 + 条数/时间双预算）----
    probe_info = {}
    if _probe_ready():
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

    # ---- [阶段 4] 归属查询 + 测速择优（并发 + 双预算，按「每个节目的源」排序）----
    # ★ 归属查询：工作流跑在海外 runner 上，「快」只代表海外网络。先查清每条
    #   线路的宿主归属，国内公网源排在境外中转源之前，避免「海外机房源 TTFB
    #   很低 → 被钉在第一条 → 国内用户（如山西电信）点开就是 502」。
    # ★ 测速只提供「首包耗时」一个维度，快慢由 rank_lite 与其他维度合成。
    # ★ 无论是否开启网络测速都参与排序：关闭网络测速时仅读本地缓存（零网络、
    #   不阻塞）。任何异常都只跳过该维度，绝不让整个聚合失败。
    geo_results = {}
    try:
        geo_results = resolve_geo([u for _, _, u in other])
    except Exception as e:
        print(f"[WARN] 归属查询异常，跳过国内优先: {e}", file=sys.stderr)

    speed_results = {}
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

    ranker = Ranker(speed_results, validate_results, geo_results)

    # ---- [阶段 4b] 默认首源出图复核（迭代到「第一条真能解码」，只降权不删除）----
    # HTTP/TS 签名只能证明「有字节」，不能证明能解码出视频。播放器通常只打开
    # 第一源，因此按当前排序挑出每频道首源，用 ffprobe 复核是否真有可解码视频
    # 流：复核失败的源降到本频道末尾，备用源顺位，最多迭代 FIRST_SOURCE_TRIES 轮。
    #
    # ★ 只降权、不剔除：runner 在海外，国内专网源「复核失败」很可能只是跨境
    #   网络问题（甚至 ffmpeg 没装），删掉就再也回不来；真正的死链交给
    #   validate_lite 的内容级校验剔除。
    # ★ 首源用独立短 TTL 缓存，保证每轮都重新复核，不会被十天前的成功挡住。
    if (_probe_ready() and
            os.environ.get("FIRST_SOURCE_PROBE", "1") != "0"):
        tries = max(1, int(os.environ.get("FIRST_SOURCE_TRIES", "3")))
        first_cache = first_probe_cache()
        playable_results = {}
        deadline = time.time() + FIRST_PROBE_BUDGET_SEC
        for attempt in range(1, tries + 1):
            remain = deadline - time.time()
            if remain <= 1:
                print("[PLAYABLE] 时间预算耗尽，剩余首源留待下次复核")
                break
            by_channel = OrderedDict()
            for g, nm, url in other:
                by_channel.setdefault((g, canonical_name(nm, g)), []).append(url)
            # 先把缓存里的复核结果读进排序键，让历史失败的首源直接让位。
            for urls in by_channel.values():
                for url in urls:
                    if url not in playable_results and first_cache.has(url):
                        playable_results[url] = first_cache.get(url) is not None
            ranker.playable = playable_results

            first_items = []
            for (g, nm), urls in by_channel.items():
                first = min(urls, key=lambda u: ranker.key(u, g))
                if first.startswith(HTTP_SCHEMES) and first not in playable_results:
                    first_items.append((nm, first))
            if not first_items:
                break
            print(f"[PLAYABLE] 第 {attempt} 轮默认首源出图复核候选 {len(first_items)} 条")
            probe_batch(first_items, workers=PROBE_WORKERS, cache=first_cache,
                        budget=remain, max_items=FIRST_PROBE_MAX_ITEMS)
            learned = 0
            for _, url in first_items:
                if first_cache.has(url):
                    playable_results[url] = first_cache.get(url) is not None
                    learned += 1
            if not learned:
                break
            bad = sum(1 for _, u in first_items if playable_results.get(u) is False)
            if not bad:
                print(f"[PLAYABLE] 第 {attempt} 轮首源全部可解码")
                break
            print(f"[PLAYABLE] 第 {attempt} 轮复核：{bad} 条首源无视频/无法解码，"
                  f"降至本频道末尾，备用源顺位")
        ranker.playable = playable_results
        if playable_results:
            ok_n = sum(1 for v in playable_results.values() if v)
            print(f"[PLAYABLE] 出图复核覆盖 {len(playable_results)} 条"
                  f"（可解码 {ok_n} 条，仅参与排序、不删除）")

    # ---- [阶段 5] 最终写出（此处归一，保证命名满足 CI 断言）----
    _write_out([(g, canonical_name(nm, g), u) for g, nm, u in other],
               mgou_items, dst, ranker=ranker)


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
