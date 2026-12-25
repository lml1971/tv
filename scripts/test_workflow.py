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
import ci_assert
import output
import rank_lite
import speed_test_lite
from grouping_common import parse_txt_groups


class FakeResponse:
    def __init__(self, body=b"x", error=None, status=200):
        self.body = body
        self.error = error
        self.status = status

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


class ContentFilterTests(unittest.TestCase):
    def test_private_and_encrypted_groups_are_dropped_without_matching_program_text(self):
        private = "https://net.test/private"
        encrypted = "https://net.test/encrypted"
        password = "https://net.test/password"
        lyrics = "https://net.test/lyrics"
        game = "https://net.test/game"
        keep = "https://net.test/keep"
        sources = [[
            ("🔒 私密频道", "普通台", private),
            ("加 密 组", "CCTV1", encrypted),
            ("PASSWORD", "普通台", password),
            ("其他频道", "谁能凭爱意要富士山私有~~", lyrics),
            ("其他频道", "挑战：解锁所有卡池！", game),
            ("央视频道", "CCTV1", keep),
        ]]

        filtered, dropped = aggregate.apply_content_filter(sources)

        self.assertEqual(dropped, 3)
        self.assertEqual([url for src in filtered for _, _, url in src],
                         [lyrics, game, keep])

    def test_adult_groups_names_and_hosts_are_dropped_conservatively(self):
        adult_group = "https://net.test/adult-group"
        adult_name = "https://net.test/adult-name"
        porn = "https://net.test/porn"
        adult_host = "http://live.adultiptv.net/asian.m3u8"
        education = "https://net.test/education"
        concert = "https://net.test/concert"
        asianet = "https://net.test/asianet"
        query = "https://media.test/live?next=adultiptv.net"
        sources = [[
            ("🔞 成人频道", "普通台", adult_group),
            ("其他频道", "惊艳成人电影台", adult_name),
            ("其他频道", "Pornstar", porn),
            ("📺其他频道", "Asian", adult_host),
            ("教育频道", "成人教育", education),
            ("🎸演唱会现场", "邓紫棋《2015年XXX北京演唱会 完整版》", concert),
            ("其他频道", "Asianet", asianet),
            ("其他频道", "赛事回放", query),
        ]]

        filtered, dropped = aggregate.apply_content_filter(sources)

        self.assertEqual(dropped, 4)
        self.assertEqual([url for src in filtered for _, _, url in src],
                         [education, concert, asianet, query])

    def test_mixed_language_group_labels_and_adult_education(self):
        private = "https://net.test/private-mixed"
        adult = "https://net.test/adult-mixed"
        education = "https://net.test/adult-education"
        sources = [[
            ("Private频道", "普通台", private),
            ("Adult频道", "普通台", adult),
            ("Education", "Adult Education", education),
        ]]

        filtered, dropped = aggregate.apply_content_filter(sources)

        self.assertEqual(dropped, 2)
        self.assertEqual([url for src in filtered for _, _, url in src], [education])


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

    def test_province_groups_merge_into_local_channel_group(self):
        items = [
            ("☘️广东频道", "未知1", "https://net.test/a"),
            ("广东频道", "未知2", "https://net.test/b"),
            ("📡地方频道", "未知丙", "https://net.test/c"),
            ("🏀体育频道", "未知丁", "https://net.test/d"),
        ]
        with patch.object(output, "local_entries", return_value=set()):
            groups = output.build_groups(items)
        self.assertEqual([name for name, _ in groups], ["地方频道", "体育频道"])
        local = next(urls for name, urls in groups if name == "地方频道")
        self.assertEqual([url for _, url in local],
                         ["https://net.test/a", "https://net.test/b", "https://net.test/c"])

    def test_sports_replay_groups_stay_intact_merge_and_follow_satellite(self):
        items = [
            ("地方频道", "未知地方", "https://net.test/local"),
            ("🏀今日", "CCTV1", "https://net.test/today-1"),
            ("今日", "CCTV-5+", "https://net.test/today-2"),
            ("☘️昨天", "湖南卫视", "https://net.test/yesterday-1"),
            ("昨日", "CCTV1", "https://net.test/yesterday-2"),
            ("明日", "CCTV1", "https://net.test/tomorrow-1"),
            ("明 天", "未知赛事", "https://net.test/tomorrow-2"),
            ("卫视频道", "湖南卫视", "https://net.test/satellite"),
            ("央视频道", "CCTV-1", "https://net.test/central"),
        ]
        with patch.object(output, "local_entries", return_value=set()):
            groups = output.build_groups(items)
        self.assertEqual([name for name, _ in groups],
                         ["央视频道", "卫视频道", "昨天", "今天", "明天", "地方频道"])
        by_group = {name: {url for _, url in entries} for name, entries in groups}
        self.assertEqual(by_group["昨天"], {
            "https://net.test/yesterday-1", "https://net.test/yesterday-2"})
        self.assertEqual(by_group["今天"], {
            "https://net.test/today-1", "https://net.test/today-2"})
        self.assertEqual(by_group["明天"], {
            "https://net.test/tomorrow-1", "https://net.test/tomorrow-2"})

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

    def test_foreign_and_unknown_sources_keep_upstream_group(self):
        foreign = "https://net.test/cnn"
        unknown = "https://net.test/unknown"
        items = [("境外频道", "CNN", foreign),
                 ("自有分组", "某个不认识的台", unknown)]
        with patch.object(output, "local_entries", return_value=set()):
            groups = output.build_groups(items)
        self.assertEqual(groups, [("境外频道", [("CNN", foreign)]),
                                  ("自有分组", [("某个不认识的台", unknown)])])

    def test_generic_group_is_dropped_when_no_semantic_or_upstream_group_exists(self):
        known = "https://net.test/known"
        foreign = "https://net.test/foreign"
        items = [
            ("📺其他频道", "无法识别甲", "https://net.test/drop-other"),
            ("其它频道", "无法识别乙", "https://net.test/drop-other-2"),
            ("", "无组名", "https://net.test/drop-empty"),
            ("未分组", "湖南卫视", known),
            ("境外频道", "CNN", foreign),
        ]
        with patch.object(output, "local_entries", return_value=set()):
            groups = output.build_groups(items)
        self.assertEqual(groups, [("卫视频道", [("湖南卫视", known)]),
                                  ("境外频道", [("CNN", foreign)])])

    def test_icons_are_removed_from_program_names_and_mgou_stays_pinned(self):
        pin = "https://pin.test/live"
        cctv = "https://net.test/cctv"
        fifa = "https://net.test/fifa"
        items = [("体育频道", "💚FIFA+✌️", fifa),
                 ("央视频道", "💚CCTV1💚", cctv)]
        with patch.object(output, "local_entries", return_value=set()):
            groups = output.build_groups(
                items, mgou_items=[("💚幸福家🔄", pin)])
        self.assertEqual(groups[0], ("茂哥TV", [("幸福家", pin)]))
        self.assertIn(("CCTV-1 综合", cctv), groups[1][1])
        self.assertIn(("FIFA+", fifa), groups[2][1])

    def test_pinned_and_sports_replay_groups_are_not_listed_in_group_blacklist(self):
        path = os.path.join(os.path.dirname(__file__), "..", aggregate.GROUP_BLACKLIST_FILE)
        with open(path, encoding="utf-8") as f:
            names = {line.strip() for line in f
                     if line.strip() and not line.startswith("#")}
        self.assertTrue({"茂哥TV", "昨天", "今天", "明天"}.isdisjoint(names))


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
