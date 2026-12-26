#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import contextlib
import io
import os
import sys
import tempfile
import time
import unittest
import urllib.error
from unittest.mock import patch

import aggregate
import canonical
import ci_assert
import local_tv
import output
import rank_lite
import speed_test_lite
from grouping_common import parse_txt_groups


class FakeResponse:
    def __init__(self, body=b"x", error=None, status=200):
        self.body = body
        self.error = error
        self.status = status
        self.headers = {}

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self, _size):
        if self.error:
            raise self.error
        return self.body


class SpeedTestTests(unittest.TestCase):
    def test_only_a_real_first_byte_passes(self):
        cases = [
            (FakeResponse(body=b"x"), True),
            (FakeResponse(body=b""), False),
            (FakeResponse(error=TimeoutError()), False),
        ]
        for response, expected in cases:
            with self.subTest(response=response.body, error=response.error):
                with patch.object(speed_test_lite.urllib.request, "urlopen",
                                  return_value=response):
                    result = speed_test_lite._probe("https://media.test/live")
                self.assertEqual(result["ok"], expected)
                self.assertEqual(result["v"], speed_test_lite.CACHE_VERSION)

    def test_http_405_does_not_fall_back_to_head(self):
        error = urllib.error.HTTPError("https://media.test/live", 405, "no", {}, None)
        with patch.object(speed_test_lite.urllib.request, "urlopen",
                          side_effect=error) as request:
            result = speed_test_lite._probe("https://media.test/live")
        self.assertFalse(result["ok"])
        self.assertEqual(request.call_count, 1)
        self.assertEqual(request.call_args.args[0].get_method(), "GET")

    def test_html_error_page_and_invalid_playlist_are_rejected(self):
        cases = [
            ("https://media.test/live", b"<html>404 not found</html>", "error_page"),
            ("https://media.test/live.m3u8", b"error: no stream", "playlist_invalid"),
        ]
        for url, body, reason in cases:
            with self.subTest(url=url):
                with patch.object(speed_test_lite.urllib.request, "urlopen",
                                  return_value=FakeResponse(body=body)):
                    result = speed_test_lite._probe(url)
                self.assertFalse(result["ok"])
                self.assertEqual(result["reason"], reason)

    def test_playlist_passes_without_rate_while_media_reports_kbps(self):
        with patch.object(speed_test_lite.urllib.request, "urlopen",
                          return_value=FakeResponse(body=b"#EXTM3U\n#EXTINF:5,\nseg.ts\n")):
            playlist = speed_test_lite._probe("https://media.test/live.m3u8")
        self.assertTrue(playlist["ok"])
        self.assertIsNone(playlist["kbps"])
        with patch.object(speed_test_lite.urllib.request, "urlopen",
                          return_value=FakeResponse(body=b"G" * 4096)):
            media = speed_test_lite._probe("https://media.test/live.ts")
        self.assertTrue(media["ok"])
        self.assertIsInstance(media["kbps"], float)

    def test_audio_streams_skip_rate_check(self):
        response = FakeResponse(body=b"ID3" + b"\x00" * 4096)
        response.headers = {"Content-Type": "audio/mpeg"}
        with patch.object(speed_test_lite.urllib.request, "urlopen",
                          return_value=response):
            result = speed_test_lite._probe("https://media.test/radio.php")
        self.assertTrue(result["ok"])
        self.assertIsNone(result["kbps"])

    def test_transient_failure_is_retried_but_definitive_404_is_not(self):
        ok = {"response_time": 0.1, "ok": True, "status": 200,
              "reason": "ok", "kbps": None}
        with patch.object(speed_test_lite, "_probe_once",
                          side_effect=[None, ok]) as probe, \
                patch.object(speed_test_lite.time, "sleep"):
            result = speed_test_lite._probe("https://media.test/live")
        self.assertTrue(result["ok"])
        self.assertEqual(probe.call_count, 2)
        dead = {"response_time": 0.05, "ok": False, "status": 404,
                "reason": "http_404", "kbps": None}
        with patch.object(speed_test_lite, "_probe_once",
                          side_effect=[dead, ok]) as probe, \
                patch.object(speed_test_lite.time, "sleep"):
            result = speed_test_lite._probe("https://media.test/live")
        self.assertFalse(result["ok"])
        self.assertEqual(probe.call_count, 1)

    def test_old_or_invalid_cache_is_rejected(self):
        now = time.time()
        version = speed_test_lite.CACHE_VERSION
        self.assertTrue(speed_test_lite._cache_valid(
            {"ok": True, "response_time": 0.1, "ts": now, "v": version}))
        invalid = [
            {"ok": True, "ts": now},
            {"ok": True, "v": version},
            {"ok": True, "ts": 0, "v": version},
            {"ok": True, "ts": now + 60, "v": version},
            {"ok": True, "ts": now, "v": version},
        ]
        if speed_test_lite.TTL_SEC > 0:
            invalid.append({"ok": True, "ts": now - speed_test_lite.TTL_SEC - 1,
                            "v": version})
        for entry in invalid:
            with self.subTest(entry=entry):
                self.assertFalse(speed_test_lite._cache_valid(entry))


class BlacklistRuleTests(unittest.TestCase):
    def test_group_blacklist_matches_keywords_case_and_full_width(self):
        keep = "https://net.test/keep"
        sources = [[
            ("广告时间", "正常台", "https://net.test/ad"),
            ("ＴＥＳＴ直播", "正常台", "https://net.test/test"),
            ("体育频道", "正常台", keep),
        ]]
        filtered, dropped = aggregate.apply_group_blacklist(sources, {"广告", "test"})
        self.assertEqual(dropped, 2)
        self.assertEqual([url for src in filtered for _, _, url in src], [keep])

    def test_name_blacklist_matches_keywords_before_output(self):
        keep = "https://net.test/keep"
        items = [
            ("体育频道", "正常节目", keep),
            ("其他频道", "节目广告时间", "https://net.test/ad"),
            ("其他频道", "ＴＥＳＴ频道", "https://net.test/test"),
        ]
        speed_results = {url: {"ok": True, "response_time": 0.1} for _, _, url in items}
        with tempfile.TemporaryDirectory() as tmp, \
                patch.dict(os.environ, {"EARLY_WRITE": "false", "DISABLE_VALIDATE": "1",
                                        "DISABLE_PROBE": "1", "DISABLE_SPEED": "0",
                                        "FIRST_SOURCE_PROBE": "0"}), \
                patch.object(aggregate, "MIN_HEIGHT", 0), \
                patch.object(aggregate, "_LOCAL_URLS", set()), \
                patch.object(aggregate, "_LOCAL_FORCED_GROUPS", {}), \
                patch.object(aggregate, "_name_blacklist", return_value={"广告", "test"}), \
                patch.object(aggregate, "lite_speed_test", return_value=speed_results), \
                patch.object(aggregate, "cached_heights", return_value={}), \
                patch.object(output, "local_entries", return_value=set()), \
                patch.object(rank_lite, "local_urls", return_value=set()):
            dst = os.path.join(tmp, "tv.txt")
            aggregate.regroup_and_write(items, dst)
            with open(dst, encoding="utf-8") as f:
                actual = parse_txt_groups(f.read())
        self.assertEqual([url for _, _, url in actual], [keep])


class AggregationRuleTests(unittest.TestCase):
    def test_local_is_untested_and_network_is_strictly_filtered(self):
        shared = "https://local.test/shared"
        good = "https://net.test/good"
        slow = "https://net.test/slow"
        dead = "https://net.test/dead"
        untested = "https://net.test/untested"
        items = [
            ("我的本地", "本地收藏(1080p)", shared),
            ("央视频道", "CCTV1(1080p)", shared),
            ("央视频道", "CCTV1(1080p)", good),
            ("央视频道", "CCTV1(1080p)", slow),
            ("央视频道", "CCTV1(1080p)", dead),
            ("央视频道", "CCTV1(1080p)", untested),
        ]
        speed_results = {
            good: {"ok": True, "response_time": 0.2},
            slow: {"ok": True, "response_time": 3.0},
            dead: {"ok": False, "response_time": None},
        }

        def validate(pairs):
            return {url: {"alive": True, "status": 200} for _, url in pairs}

        def probe(pairs, **_kwargs):
            return {url: {"width": 1920, "height": 1080, "label": "1080p"}
                    for _, url in pairs}

        with tempfile.TemporaryDirectory() as tmp, \
                patch.dict(os.environ, {"EARLY_WRITE": "false", "DISABLE_VALIDATE": "0",
                                        "DISABLE_PROBE": "0", "DISABLE_SPEED": "0",
                                        "FIRST_SOURCE_PROBE": "0"}), \
                patch.object(aggregate, "DELETE_MODE", "strict"), \
                patch.object(aggregate, "MIN_HEIGHT", 1080), \
                patch.object(aggregate, "_LOCAL_URLS", {shared}), \
                patch.object(aggregate, "_LOCAL_FORCED_GROUPS", {shared: "我的本地"}), \
                patch.object(aggregate, "validate_urls", side_effect=validate) as validated, \
                patch.object(aggregate, "probe_batch", side_effect=probe) as probed, \
                patch.object(aggregate, "lite_speed_test", return_value=speed_results) as speeded, \
                patch.object(aggregate, "cached_heights", return_value={}), \
                patch.object(output, "local_entries", return_value={("本地收藏", shared)}), \
                patch.object(rank_lite, "local_urls", return_value={shared}), \
                patch.object(rank_lite, "LOCAL_FIRST", True), \
                patch.object(rank_lite, "SORT_SPEED", True), \
                patch.object(rank_lite, "SORT_HEIGHT", False):
            dst = os.path.join(tmp, "tv.txt")
            aggregate.regroup_and_write(items, dst)
            with open(dst, encoding="utf-8") as f:
                actual = parse_txt_groups(f.read())

        by_url = {url: (group, name) for group, name, url in actual}
        self.assertEqual(set(by_url), {shared, good})
        self.assertEqual(by_url[shared], ("我的本地", "本地收藏"))
        self.assertEqual(by_url[good], ("央视频道", "CCTV-1 综合"))
        for mock in (validated, probed, speeded):
            tested_urls = {url for _, url in mock.call_args.args[0]}
            self.assertNotIn(shared, tested_urls)
        self.assertEqual({url for _, url in speeded.call_args.args[0]},
                         {good, slow, dead, untested})

    def test_strict_speed_stage_drops_low_rate_but_keeps_playlist(self):
        low = "https://net.test/low-rate"
        playlist = "https://net.test/playlist"
        fast = "https://net.test/fast"
        items = [("央视频道", "CCTV1", low),
                 ("央视频道", "CCTV1", playlist),
                 ("央视频道", "CCTV1", fast)]
        speed_results = {
            low: {"ok": True, "response_time": 0.2, "kbps": 4.0},
            playlist: {"ok": True, "response_time": 0.3, "kbps": None},
            fast: {"ok": True, "response_time": 0.1, "kbps": 300.0},
        }
        with tempfile.TemporaryDirectory() as tmp, \
                patch.dict(os.environ, {"EARLY_WRITE": "false", "DISABLE_VALIDATE": "1",
                                        "DISABLE_PROBE": "1", "DISABLE_SPEED": "0",
                                        "FIRST_SOURCE_PROBE": "0"}), \
                patch.object(aggregate, "MIN_HEIGHT", 0), \
                patch.object(aggregate, "SPEED_MIN_KBPS", 24.0), \
                patch.object(aggregate, "_LOCAL_URLS", set()), \
                patch.object(aggregate, "_LOCAL_FORCED_GROUPS", {}), \
                patch.object(aggregate, "lite_speed_test", return_value=speed_results), \
                patch.object(aggregate, "cached_heights", return_value={}), \
                patch.object(output, "local_entries", return_value=set()), \
                patch.object(rank_lite, "local_urls", return_value=set()):
            dst = os.path.join(tmp, "tv.txt")
            aggregate.regroup_and_write(items, dst)
            with open(dst, encoding="utf-8") as f:
                actual = parse_txt_groups(f.read())
        self.assertEqual({url for _, _, url in actual}, {playlist, fast})

    def test_no_speed_results_keeps_only_local(self):
        local = "https://local.test/keep"
        remote = "https://net.test/drop"
        multicast = "udp://239.0.0.1:1234"
        items = [("央视频道", "CCTV1", local),
                 ("央视频道", "CCTV1", remote),
                 ("央视频道", "CCTV1", multicast)]
        with tempfile.TemporaryDirectory() as tmp, \
                patch.dict(os.environ, {"EARLY_WRITE": "false", "DISABLE_VALIDATE": "1",
                                        "DISABLE_PROBE": "1", "DISABLE_SPEED": "0",
                                        "FIRST_SOURCE_PROBE": "0"}), \
                patch.object(aggregate, "MIN_HEIGHT", 0), \
                patch.object(aggregate, "_LOCAL_URLS", {local}), \
                patch.object(aggregate, "_LOCAL_FORCED_GROUPS", {}), \
                patch.object(aggregate, "lite_speed_test", return_value={}) as speeded, \
                patch.object(aggregate, "cached_heights", return_value={}), \
                patch.object(output, "local_entries", return_value={("CCTV-1 综合", local)}), \
                patch.object(rank_lite, "local_urls", return_value={local}):
            dst = os.path.join(tmp, "tv.txt")
            aggregate.regroup_and_write(items, dst)
            with open(dst, encoding="utf-8") as f:
                actual = parse_txt_groups(f.read())
        self.assertEqual([(name, url) for _, name, url in actual], [("CCTV-1 综合", local)])
        self.assertNotIn(local, {url for _, url in speeded.call_args.args[0]})

    def test_duplicate_url_keeps_local_even_when_network_comes_first(self):
        url = "https://shared.test/live"
        items = [("央视频道", "CCTV1", url), ("我的本地", "本地收藏", url)]
        with patch.object(output, "local_entries", return_value={("本地收藏", url)}):
            groups = output.build_groups(items, sort=False, forced_groups={url: "我的本地"})
        self.assertEqual(groups, [("我的本地", [("本地收藏", url)])])

    def test_passed_network_sources_sort_after_local_by_speed(self):
        local = "https://local.test/live"
        slow = "https://net.test/slow"
        fast = "https://net.test/fast"
        items = [("央视频道", "CCTV1", url) for url in (local, slow, fast)]
        results = {slow: {"ok": True, "response_time": 0.8},
                   fast: {"ok": True, "response_time": 0.1}}
        with patch.object(output, "local_entries", return_value={("CCTV-1 综合", local)}), \
                patch.object(rank_lite, "local_urls", return_value={local}), \
                patch.object(rank_lite, "LOCAL_FIRST", True), \
                patch.object(rank_lite, "SORT_SPEED", True), \
                patch.object(rank_lite, "SORT_HEIGHT", False):
            groups = output.build_groups(items, speed_results=results)
        self.assertEqual([url for _, items in groups for _, url in items],
                         [local, fast, slow])

    def test_grouped_local_sorts_channels_but_preserves_source_order(self):
        l1a, l1b = "https://local.test/cctv1-a", "https://local.test/cctv1-b"
        l2a, l2b = "https://local.test/cctv2-a", "https://local.test/cctv2-b"
        r1, r3 = "https://net.test/cctv1", "https://net.test/cctv3"
        items = [
            ("央视频道", "CCTV-2", l2a),
            ("央视频道", "CCTV-1", l1a),
            ("央视频道", "CCTV-2", l2b),
            ("央视频道", "CCTV-1", l1b),
            ("央视频道", "CCTV-1", r1),
            ("央视频道", "CCTV-3", r3),
        ]
        results = {
            l1a: {"ok": True, "response_time": 0.9},
            l1b: {"ok": True, "response_time": 0.1},
            l2a: {"ok": True, "response_time": 0.8},
            l2b: {"ok": True, "response_time": 0.2},
            r1: {"ok": True, "response_time": 0.3},
            r3: {"ok": True, "response_time": 0.1},
        }
        local_urls = {l1a, l1b, l2a, l2b}
        with patch.object(output, "local_entries", return_value={
                ("CCTV-1 综合", l1a), ("CCTV-1 综合", l1b),
                ("CCTV-2 财经", l2a), ("CCTV-2 财经", l2b)}), \
                patch.object(rank_lite, "local_urls", return_value=local_urls), \
                patch.object(rank_lite, "LOCAL_FIRST", True), \
                patch.object(rank_lite, "SORT_SPEED", True), \
                patch.object(rank_lite, "SORT_HEIGHT", False):
            groups = output.build_groups(
                items, speed_results=results,
                forced_groups={url: "央视频道" for url in local_urls})
        self.assertEqual(groups, [("央视频道", [
            ("CCTV-1 综合", l1a), ("CCTV-1 综合", l1b), ("CCTV-1 综合", r1),
            ("CCTV-2 财经", l2a), ("CCTV-2 财经", l2b),
            ("CCTV-3 综艺", r3),
        ])])

    def test_local_custom_groups_follow_pinned_and_upstream_groups_come_last(self):
        local_4k = "https://local.test/4k"
        local_galaxy = "https://local.test/galaxy"
        items = [
            ("上游自定义", "未知频道", "https://net.test/unknown"),
            ("央视频道", "CCTV-1", "https://net.test/cctv1"),
            ("📚银河gitv", "自定义银河台", local_galaxy),
            ("4K频道", "CCTV-4K", local_4k),
        ]
        with patch.object(output, "local_entries", return_value={
                ("CCTV-4K", local_4k), ("自定义银河台", local_galaxy)}), \
                patch.object(rank_lite, "local_urls", return_value={local_4k, local_galaxy}):
            groups = output.build_groups(
                items, mgou_items=[("置顶", "https://pin.test/live")],
                forced_groups={local_4k: "4K频道", local_galaxy: "📚银河gitv"})
        self.assertEqual([name for name, _ in groups],
                         ["茂哥TV", "4K频道", "📚银河gitv", "央视频道", "上游自定义"])

    def test_mergeable_upstream_group_names_share_one_group(self):
        items = [
            ("☘️广东频道", "未知1", "https://net.test/a"),
            ("广东频道", "未知2", "https://net.test/b"),
            ("📡电影频道", "未知丙", "https://net.test/c"),
            ("🏀体育频道", "未知丁", "https://net.test/d"),
        ]
        with patch.object(output, "local_entries", return_value=set()):
            groups = output.build_groups(items)
        self.assertEqual([name for name, _ in groups], ["广东频道", "体育频道", "电影频道"])
        guangdong = next(urls for name, urls in groups if name == "广东频道")
        self.assertEqual([url for _, url in guangdong],
                         ["https://net.test/a", "https://net.test/b"])

    def test_local_and_other_channels_match_unique_region_keywords_by_province(self):
        items = [
            ("地方频道", "佛山新闻综合", "https://net.test/foshan"),
            ("📺其他频道", "昆山新闻", "https://net.test/kunshan"),
            ("地方频道", "河北农民", "https://net.test/hebei"),
            ("地方频道", "海南少儿", "https://net.test/hainan"),
            ("地方频道", "东方财经", "https://net.test/media-brand"),            ("地方频道", "朝阳新闻", "https://net.test/ambiguous"),
            ("其他频道", "长安新闻", "https://net.test/ambiguous-other"),
            ("卫视频道", "湖南卫视", "https://net.test/hunan"),
            ("地方频道", "普通收藏", "https://net.test/unknown"),
            ("咪咕视频", "云上潜江", "https://net.test/qianjiang"),
            ("广东荔枝网", "广东科教", "https://net.test/guangdong-jiaoyu"),
            ("天翼有线", "东方综合", "https://net.test/tianyi"),
            ("港澳台频道", "HOY TV", "https://net.test/hoy"),
            ("印尼频特", "Transtv", "https://net.test/transtv"),
        ]
        with patch.object(output, "local_entries", return_value=set()):
            groups = output.build_groups(items)
        by_url = {url: group for group, entries in groups for _, url in entries}
        self.assertEqual(by_url["https://net.test/foshan"], "广东频道")
        self.assertEqual(by_url["https://net.test/kunshan"], "江苏频道")
        self.assertEqual(by_url["https://net.test/hebei"], "河北频道")
        self.assertEqual(by_url["https://net.test/hainan"], "海南频道")
        self.assertEqual(by_url["https://net.test/media-brand"], "上海频道")
        self.assertNotIn("https://net.test/ambiguous", by_url)
        self.assertNotIn("https://net.test/ambiguous-other", by_url)
        self.assertEqual(by_url["https://net.test/hunan"], "卫视频道")
        self.assertNotIn("https://net.test/unknown", by_url)
        self.assertEqual(by_url["https://net.test/qianjiang"], "湖北频道")
        self.assertEqual(by_url["https://net.test/guangdong-jiaoyu"], "广东频道")
        self.assertEqual(by_url["https://net.test/hoy"], "香港频道")
        self.assertEqual(by_url["https://net.test/transtv"], "印度尼西亚频道")
        self.assertEqual(by_url["https://net.test/tianyi"], "上海频道")

    def test_local_ground_channels_are_subdivided_by_brand_keywords(self):
        cases = {
            "东方影视": "上海频道", "哈哈炫动": "上海频道", "五星体育频道": "上海频道",
            "魔都眼": "上海频道", "金鹰卡通": "湖南频道", "嘉佳卡通": "广东频道",
            "优漫卡通": "江苏频道", "中国蓝新闻": "浙江频道", "龙视新闻": "黑龙江频道",
            "厦视一套": "福建频道", "内蒙新闻": "内蒙古频道", "西安新闻": "陕西频道",
            "中山综合": "广东频道", "峨眉电影": "四川频道", "象山新闻综合": "浙江频道",
            "南国都市": "广东频道", "南国都市4K": "广东频道", "中华特产": "数字频道",
            "经济科教": "广东频道", "Home & Shopping": "数字频道", "Lotte OneTV": "韩国频道",
            "邵氏武侠": "电影轮播", "网络热曲": "音乐频道",
            "动作电影": "电影轮播",
        }
        items = [("地方频道", name, f"https://net.test/{index}")
                 for index, name in enumerate(cases)]
        items.append(("地方频道", "2026-08-27 14:06:22", "https://net.test/junk"))
        items.append(("地方频道", "CGTN-1", "https://net.test/cgtn-1"))
        with patch.object(output, "local_entries", return_value=set()):
            groups = output.build_groups(items)
        by_url = {url: (group, name) for group, entries in groups for name, url in entries}
        for index, (name, expected) in enumerate(cases.items()):
            with self.subTest(name=name):
                self.assertEqual(by_url[f"https://net.test/{index}"], (expected, name))
        self.assertEqual(by_url["https://net.test/cgtn-1"][0], "央视频道")
        self.assertNotIn("https://net.test/junk", by_url)

    def test_unlocatable_local_channel_is_dropped_instead_of_grouped(self):
        items = [("地方频道", "某个无法定位的城市台", "https://net.test/none"),
                 ("地方频道", "新闻综合", "https://net.test/news")]
        with patch.object(output, "local_entries", return_value=set()):
            groups = output.build_groups(items)
        self.assertEqual(groups, [])

    def test_chinese_overseas_groups_follow_satellite_and_foreign_groups_come_last(self):
        items = [
            ("美国UA(挂梯子)", "CNN", "https://net.test/us"),
            ("英国UK(挂梯子)", "BBC News", "https://net.test/uk"),
            ("音乐广播", "张学友-吻别", "https://net.test/music"),
            ("体育偏特", "NBA TV", "https://net.test/sport"),
            ("地方频道", "东方影视", "https://net.test/sh"),
            ("港澳台", "ViuTV", "https://net.test/hk"),
            ("港澳台", "台视", "https://net.test/tw"),
            ("港澳台", "澳门卫视", "https://net.test/mo"),
            ("🌏国外频道", "CNA", "https://net.test/sg"),
            ("🌏国外频道", "8TV", "https://net.test/my"),
            ("卫视频道", "湖南卫视", "https://net.test/ws"),
        ]
        with patch.object(output, "local_entries", return_value=set()):
            groups = output.build_groups(items)
        self.assertEqual([group for group, _ in groups], [
            "卫视频道", "香港频道", "澳门频道", "台湾频道", "新加坡频道",
            "马来西亚频道", "上海频道", "体育频道", "音乐频道",
            "美国频道", "英国频道",
        ])

    def test_ungrouped_local_joins_semantic_group_without_reordering_sources(self):
        local1 = "https://local.test/hunan-1"
        local2 = "https://local.test/hunan-2"
        remote = "https://net.test/hunan"
        local = {local1, local2}
        items = [("未分组", "湖南卫视", local1),
                 ("未分组", "湖南卫视", local2),
                 ("未分组", "湖南卫视", remote)]
        results = {
            local1: {"ok": True, "response_time": 0.9},
            local2: {"ok": True, "response_time": 0.1},
            remote: {"ok": True, "response_time": 0.5},
        }
        with patch.object(output, "local_entries", return_value={
                ("湖南卫视", local1), ("湖南卫视", local2)}), \
                patch.object(rank_lite, "local_urls", return_value=local), \
                patch.object(rank_lite, "LOCAL_FIRST", True), \
                patch.object(rank_lite, "SORT_SPEED", True), \
                patch.object(rank_lite, "SORT_HEIGHT", False):
            groups = output.build_groups(items, speed_results=results)
        self.assertEqual(groups, [("卫视频道", [
            ("湖南卫视", local1), ("湖南卫视", local2), ("湖南卫视", remote),
        ])])

    def test_foreign_channel_uses_country_and_unknown_custom_group_is_kept(self):
        foreign = "https://net.test/cnn"
        unknown = "https://net.test/unknown"
        items = [("境外频道", "CNN", foreign),
                 ("自有分组", "某个不认识的台", unknown)]
        with patch.object(output, "local_entries", return_value=set()):
            groups = output.build_groups(items)
        self.assertEqual(groups, [("美国频道", [("CNN", foreign)]),
                                  ("自有分组", [("某个不认识的台", unknown)])])


    def test_singapore_brands_are_grouped_and_asia_names_keep_their_country(self):
        items = [
            ("其他频道", "Yey!", "https://net.test/yey"),
            ("其他频道", "亚洲美食", "https://net.test/afn"),
            ("其他频道", "Asian Food Network", "https://net.test/afn-en"),
            ("其他频道", "Bloomberg TV Asia", "https://net.test/bloomberg"),
            ("地方频道", "EWTN Africa Asia", "https://net.test/ewtn"),
        ]
        with patch.object(output, "local_entries", return_value=set()):
            groups = output.build_groups(items)
        by_url = {url: group for group, entries in groups for _, url in entries}
        self.assertEqual(by_url["https://net.test/yey"], "新加坡频道")
        self.assertEqual(by_url["https://net.test/afn"], "新加坡频道")
        self.assertEqual(by_url["https://net.test/afn-en"], "新加坡频道")
        self.assertEqual(by_url["https://net.test/bloomberg"], "美国频道")
        self.assertEqual(by_url["https://net.test/ewtn"], "美国频道")

    def test_generic_groups_are_classified_or_dropped_and_music_is_merged(self):
        items = [
            ("未分组", "周杰伦-晴天", "https://net.test/song"),
            ("未分组", "Burning", "https://net.test/latin-song"),
            ("未分组", "完全无法识别", "https://net.test/drop-ungrouped"),
            ("其他频道", "BBC News", "https://net.test/bbc"),
            ("其他频道", "CGTN-西班牙语", "https://net.test/cgtn"),
            ("其他频道", "普通直播", "https://net.test/drop-other"),
            ("国外频道", "Unknown TV", "https://net.test/drop-foreign"),
            ("🎵MP3合集", "费玉清", "https://net.test/mp3"),
            ("地方综合", "春晚1983", "https://net.test/spring"),
            ("自定义收藏", "某个不认识的台", "https://net.test/custom"),
        ]
        with patch.object(output, "local_entries", return_value=set()):
            groups = output.build_groups(items)
        by_url = {url: group for group, entries in groups for _, url in entries}
        self.assertEqual(by_url["https://net.test/song"], "音乐频道")
        self.assertEqual(by_url["https://net.test/latin-song"], "音乐频道")
        self.assertEqual(by_url["https://net.test/bbc"], "英国频道")
        self.assertEqual(by_url["https://net.test/cgtn"], "央视频道")
        self.assertEqual(by_url["https://net.test/mp3"], "音乐频道")
        self.assertEqual(by_url["https://net.test/spring"], "春晚频道")
        self.assertEqual(by_url["https://net.test/custom"], "自定义收藏")
        self.assertNotIn("https://net.test/drop-ungrouped", by_url)
        self.assertNotIn("https://net.test/drop-other", by_url)
        self.assertNotIn("https://net.test/drop-foreign", by_url)

    def test_phoenix_legend_is_music_not_hongkong(self):
        items = [
            ("港澳台", "凤凰传奇-温柔姑娘", "https://net.test/phoenix-song"),
            ("港澳台", "凤凰传奇-歌唱二小放牛郎", "https://net.test/phoenix-song2"),
            ("港澳台", "凤凰中文", "https://net.test/phoenix-tv"),
        ]
        with patch.object(output, "local_entries", return_value=set()):
            groups = output.build_groups(items)
        by_url = {url: group for group, entries in groups for _, url in entries}
        self.assertEqual(by_url["https://net.test/phoenix-song"], "音乐频道")
        self.assertEqual(by_url["https://net.test/phoenix-song2"], "音乐频道")
        self.assertEqual(by_url["https://net.test/phoenix-tv"], "香港频道")

    def test_hongkong_taiwan_split_and_unknown_is_discarded(self):
        items = [
            ("港澳台", "ViuTV", "https://net.test/viu"),
            ("港澳台", "纬来综合", "https://net.test/tw"),
            ("港澳台", "HBO", "https://net.test/hbo"),
            ("港澳台", "资讯频道", "https://net.test/drop-region"),
            ("港澳台专区", "NOW新闻台", "https://net.test/now"),
        ]
        with patch.object(output, "local_entries", return_value=set()):
            groups = output.build_groups(items)
        by_url = {url: group for group, entries in groups for _, url in entries}
        self.assertEqual(by_url["https://net.test/viu"], "香港频道")
        self.assertEqual(by_url["https://net.test/now"], "香港频道")
        self.assertEqual(by_url["https://net.test/tw"], "台湾频道")
        self.assertEqual(by_url["https://net.test/hbo"], "美国频道")
        self.assertNotIn("https://net.test/drop-region", by_url)

    def test_source_containers_do_not_survive_as_fallback(self):
        items = [
            ("北京银河", "YY用户", "https://net.test/drop-streamer"),
            ("北京银河", "CCTV1", "https://net.test/cctv"),
            ("北京银河", "BRTV影视", "https://net.test/brtv"),
            ("咪咕视频", "十堰新闻综合", "https://net.test/shiyan"),
            ("北方广电", "鞍山新闻综合", "https://net.test/anshan"),
            ("📺央卫IPTV", "谍战剧场", "https://net.test/theater"),
            ("体育频特", "未知体育", "https://net.test/sport"),
            ("纪录纪实", "未知纪录", "https://net.test/doc"),
            ("影视轮播", "未知电影", "https://net.test/movie"),
            ("电影频道", "华语影视", "https://net.test/movie-standard"),
            ("📺中国国际电视台", "国际新闻", "https://net.test/china-intl"),
        ]
        with patch.object(output, "local_entries", return_value=set()):
            groups = output.build_groups(items)
        by_url = {url: group for group, entries in groups for _, url in entries}
        self.assertEqual(by_url["https://net.test/cctv"], "央视频道")
        self.assertEqual(by_url["https://net.test/brtv"], "北京频道")
        self.assertEqual(by_url["https://net.test/shiyan"], "湖北频道")
        self.assertEqual(by_url["https://net.test/anshan"], "辽宁频道")
        self.assertEqual(by_url["https://net.test/theater"], "剧集轮播")
        self.assertEqual(by_url["https://net.test/sport"], "体育频道")
        self.assertEqual(by_url["https://net.test/doc"], "纪实频道")
        self.assertEqual(by_url["https://net.test/movie"], "电影轮播")
        self.assertEqual(by_url["https://net.test/movie-standard"], "电影频道")
        self.assertEqual(by_url["https://net.test/china-intl"], "央视频道")
        self.assertNotIn("https://net.test/drop-streamer", by_url)


class LocalSourceTests(unittest.TestCase):
    def test_only_4k_and_galaxy_keep_custom_groups(self):
        text = """4K频道,#genre#
CCTV-4K,https://local.test/4k
📚银河gitv,#genre#
CCTV-1,https://local.test/galaxy
我的本地,#genre#
CCTV-1,https://local.test/cctv1
无法识别,https://local.test/drop-local
未分组,#genre#
CCTV-2,https://local.test/cctv2
"""
        with patch.object(local_tv, "_read", return_value=text):
            items, forced, stats = local_tv.load()
        self.assertEqual(set(forced.values()), {"4K频道", "📚银河gitv"})
        self.assertEqual((stats["kept"], stats["regroup"]), (2, 3))
        local_set = {(canonical.canonical_name(n, g), u) for g, n, u in items}
        with patch.object(output, "local_entries", return_value=local_set), \
                patch.object(rank_lite, "local_urls", return_value={u for _, _, u in items}):
            groups = output.build_groups(items, forced_groups=forced)
        by_url = {url: group for group, entries in groups for _, url in entries}
        self.assertEqual(by_url["https://local.test/4k"], "4K频道")
        self.assertEqual(by_url["https://local.test/galaxy"], "📚银河gitv")
        self.assertEqual(by_url["https://local.test/cctv1"], "央视频道")
        self.assertEqual(by_url["https://local.test/cctv2"], "央视频道")
        self.assertNotIn("https://local.test/drop-local", by_url)


class NameCleaningTests(unittest.TestCase):
    def test_emoji_is_removed_without_removing_plus_sign(self):
        self.assertEqual(canonical.canonical_name("💚❤️河南卫视4K"), "河南卫视4K")
        self.assertEqual(canonical.canonical_name("💚FIFA+❤️"), "FIFA+")
        groups = output.build_groups([], mgou_items=[("💚置顶❤️", "https://pin.test/live")])
        self.assertEqual(groups, [("茂哥TV", [("置顶", "https://pin.test/live")])])


class CiAssertionTests(unittest.TestCase):
    def _run_ci(self, groups, *, local_items=(), local_forced=None, lag="0"):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "tv.txt")
            output.write_txt(groups, path)
            output.write_m3u(groups, os.path.join(tmp, "tv.m3u"))
            stdout = io.StringIO()
            with patch.object(sys, "argv", ["ci_assert.py", path]), \
                    patch.object(ci_assert.settings, "get", return_value=lag), \
                    patch.object(ci_assert, "cached_results", return_value={}), \
                    patch.object(ci_assert, "cached_heights", return_value={}), \
                    patch.object(ci_assert.local_tv, "load",
                                 return_value=(list(local_items), local_forced or {}, {})), \
                    patch.object(ci_assert, "_load_mgou_names", return_value=["置顶"]), \
                    contextlib.redirect_stdout(stdout):
                with self.assertRaises(SystemExit) as exited:
                    ci_assert.main()
        return exited.exception.code, stdout.getvalue()

    def test_network_source_without_speed_result_is_blocked(self):
        groups = [("茂哥TV", [("置顶", "https://pin.test/live")]),
                  ("央视频道", [("CCTV-1 综合", "https://bad.test/live")])]
        code, _ = self._run_ci(groups, lag="2")
        self.assertEqual(code, 1)

    def test_channel_name_order_is_enforced(self):
        groups = [("茂哥TV", [("置顶", "https://pin.test/live")]),
                  ("央视频道", [("CCTV-2 财经", "https://net.test/2"),
                               ("CCTV-1 综合", "https://net.test/1")])]
        code, stdout = self._run_ci(groups)
        self.assertEqual(code, 1)
        self.assertIn("组内频道未按名称规则排序", stdout)

    def test_group_order_is_enforced(self):
        local = "https://local.test/custom"
        groups = [("茂哥TV", [("置顶", "https://pin.test/live")]),
                  ("央视频道", [("CCTV-1 综合", "https://net.test/1")]),
                  ("我的本地", [("自定义台", local)])]
        code, stdout = self._run_ci(
            groups, local_items=[("我的本地", "自定义台", local)],
            local_forced={local: "我的本地"})
        self.assertEqual(code, 1)
        self.assertIn("分组顺序错误", stdout)

    def test_local_source_file_order_is_enforced(self):
        first, second = "https://local.test/1", "https://local.test/2"
        groups = [("茂哥TV", [("置顶", "https://pin.test/live")]),
                  ("央视频道", [("CCTV-1 综合", second), ("CCTV-1 综合", first)])]
        local_items = [("央视频道", "CCTV-1 综合", first),
                       ("央视频道", "CCTV-1 综合", second)]
        code, stdout = self._run_ci(
            groups, local_items=local_items,
            local_forced={first: "央视频道", second: "央视频道"})
        self.assertEqual(code, 1)
        self.assertIn("本地线路未保持 local_tv.txt 文件顺序", stdout)


if __name__ == "__main__":
    unittest.main(verbosity=2)
