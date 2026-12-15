#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""rank_lite.py —— 同频道多线路的统一排序键（判死 → 归属 → 可播性 → 速度）。

★ 旧版只按 runner 侧的「首包耗时」排序，由此产生两个用户可见的问题：

  1. 首包有字节 ≠ 能播。分享页、502 友好错误页、空响应在旧测速里都可能被
     算成「可达且很快」，于是死链反而被钉在第一条。
  2. runner 在海外，「快」只代表海外网络。美国机房的中转源对国内用户
     （例如山西电信）往往直接 502，却因为 TTFB 低被排到首位。

★ 排序键（越小越靠前）：

    ① 深度校验（validate_lite）判死            → 永远沉底
    ② 宿主机归属：国内公网 < 归属未知 < 境外     → 港澳台分组不处置
         境外源「从 runner 看很快/能播」对国内用户几乎没有参考价值，必须
         整体排在所有国内源之后，而不是靠一次海外侧的成功挤到第一条。
    ③ 默认首源出图复核（ffprobe）
         本轮复核可解码 < 未复核 < 复核失败
         只影响顺序、不删除源：runner 在海外，国内专网源「复核失败」可能只是
         跨境网络问题，删掉就再也回不来了。
    ④ 本轮深度校验通过（playlist / 分片真可取）→ 同档内优先
         再细分：首包可达 < 未测 < 首包失败
    ⑤ 首包耗时                                  → 同档内快者在前

  这样「刚验证过能播」的国内线路稳定排在前面，只快不稳的境外中转与死链沉到
  每组末尾；预算没覆盖到的源仍保守保留，只是不再抢占第一条。

环境变量：
    PREFERRED_ISP   优先的运营商（电信 / 联通 / 移动），留空表示不区分
"""
import os

# 港澳台的源本来就在境外，不做「国内优先」处置。
OVERSEAS_GROUPS = frozenset({"香港频道", "台湾频道", "澳门频道"})

_ISP_HINTS = {
    "电信": ("chinanet", "china telecom", "chinatelecom", "telecom", "ctc"),
    "联通": ("unicom", "china169", "netcom", "cnc"),
    "移动": ("chinamobile", "china mobile", "cmnet"),
}


def _isp_matches(isp: str, want: str) -> bool:
    low = (isp or "").lower()
    hints = _ISP_HINTS.get(want)
    return any(h in low for h in hints) if hints else bool(want and want.lower() in low)


class Ranker:
    """把「校验结论 + 首包结果 + 宿主机归属」合成一个可比较的排序键。

    speed    {url: {"ok": bool, "response_time": float, ...}}（speed_test_lite）
    validate {url: {"alive": bool, ...}}（validate_lite）
    geo      {url: {"cc": "CN", "isp": "...", ...}}（geo_lite）
    playable {url: True/False}（probe_resolution 首源出图复核）
    四份数据缺失任意一份都只是少一个维度，不会抛错。
    """

    def __init__(self, speed=None, validate=None, geo=None, playable=None,
                 preferred_isp=None):
        self.speed = speed or {}
        self.validate = validate or {}
        self.geo = geo or {}
        self.playable = playable or {}
        want = os.environ.get("PREFERRED_ISP", "") if preferred_isp is None else preferred_isp
        self.preferred_isp = (want or "").strip()

    # ---- 维度 ②：宿主机归属 ----
    def priority(self, url: str, group: str = None) -> int:
        """0=国内（且符合首选运营商） 1=未知 / 非首选运营商 2=境外。"""
        if group in OVERSEAS_GROUPS:
            return 0
        if not self.geo:
            return 1
        entry = self.geo.get(url) or {}
        cc = entry.get("cc")
        if not cc:
            return 1
        if cc != "CN":
            return 2
        if self.preferred_isp and not _isp_matches(entry.get("isp", ""), self.preferred_isp):
            return 1
        return 0

    # ---- 维度 ③：默认首源出图复核 ----
    def playback(self, url: str) -> int:
        """0=本轮 ffprobe 复核可解码 1=本轮未复核 2=复核失败。"""
        value = self.playable.get(url)
        if value is True:
            return 0
        if value is False:
            return 2
        return 1

    # ---- 维度 ①④⑤ ----
    def key(self, url: str, group: str = None) -> tuple:
        verdict = self.validate.get(url)
        dead = 1 if (verdict is not None and not verdict.get("alive")) else 0
        # 0=本轮深度校验通过、1=未通过（预算没覆盖也算未通过）
        unverified = 0 if (verdict is not None and verdict.get("alive")) else 1

        entry = self.speed.get(url)
        if entry is None:
            speed_tier, rt = 1, 0.0            # 未测：居中
        elif entry.get("ok") and entry.get("response_time") is not None:
            speed_tier, rt = 0, float(entry["response_time"])
        else:
            speed_tier, rt = 2, 0.0            # 首包失败：同档末尾

        return (dead, self.priority(url, group), self.playback(url),
                unverified, speed_tier, rt)
