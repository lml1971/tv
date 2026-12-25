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

    def test_grouped_local_keeps_group_and_order_then_appends_new_sources(self):
        l1, l2 = "https://local.test/cctv1", "https://local.test/cctv2"
        r1, r3 = "https://net.test/cctv1", "https://net.test/cctv3"
        items = [
            ("央视频道", "CCTV-2", l2),      # 本地文件内 CCTV-2 先于 CCTV-1
            ("央视频道", "CCTV-1", l1),
            ("央视频道", "CCTV-1", r1),
            ("央视频道", "CCTV-3", r3),
        ]
        results = {r1: {"ok": True, "response_time": 0.3},
                   r3: {"ok": True, "response_time": 0.1}}
        with patch.object(output, "local_entries",
                          return_value={("CCTV-1 综合", l1), ("CCTV-2 财经", l2)}), \
                patch.object(rank_lite, "local_urls", return_value={l1, l2}), \
                patch.object(rank_lite, "LOCAL_FIRST", True), \
                patch.object(rank_lite, "SORT_SPEED", True), \
                patch.object(rank_lite, "SORT_HEIGHT", False):
            groups = output.build_groups(
                items, speed_results=results,
                forced_groups={l1: "央视频道", l2: "央视频道"})
        self.assertEqual(groups, [("央视频道", [
            ("CCTV-2 财经", l2), ("CCTV-1 综合", l1),   # 原分组、原顺序
            ("CCTV-1 综合", r1), ("CCTV-3 综艺", r3),   # 新增源后置并按规则排序
        ])])

    def test_ungrouped_local_joins_semantic_group_with_speed_sort(self):
        local, remote = "https://local.test/hunan", "https://net.test/hunan"
        items = [("未分组", "湖南卫视", local), ("未分组", "湖南卫视", remote)]
        with patch.object(output, "local_entries", return_value={("湖南卫视", local)}), \
                patch.object(rank_lite, "local_urls", return_value={local}), \
                patch.object(rank_lite, "LOCAL_FIRST", True), \
                patch.object(rank_lite, "SORT_SPEED", True), \
                patch.object(rank_lite, "SORT_HEIGHT", False):
            groups = output.build_groups(
                items, speed_results={remote: {"ok": True, "response_time": 0.5}})
        self.assertEqual(groups, [("卫视频道", [("湖南卫视", local), ("湖南卫视", remote)])])

    def test_foreign_and_unknown_sources_keep_upstream_group(self):
        foreign = "https://net.test/cnn"
        unknown = "https://net.test/unknown"
        items = [("境外频道", "CNN", foreign),
                 ("自有分组", "某个不认识的台", unknown)]
        with patch.object(output, "local_entries", return_value=set()):
            groups = output.build_groups(items)
        self.assertEqual(groups, [("境外频道", [("CNN", foreign)]),
                                  ("自有分组", [("某个不认识的台", unknown)])])


class CiAssertionTests(unittest.TestCase):
    def test_network_source_without_speed_result_is_blocked(self):
        groups = [("茂哥TV", [("置顶", "https://pin.test/live")]),
                  ("央视频道", [("CCTV-1 综合", "https://bad.test/live")])]
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "tv.txt")
            output.write_txt(groups, path)
            output.write_m3u(groups, os.path.join(tmp, "tv.m3u"))
            with patch.object(sys, "argv", ["ci_assert.py", path]), \
                    patch.object(ci_assert.settings, "get", return_value="2"), \
                    patch.object(ci_assert, "cached_results", return_value={}), \
                    patch.object(ci_assert, "cached_heights", return_value={}), \
                    patch.object(ci_assert, "local_urls", return_value=set()), \
                    patch.object(ci_assert, "local_preserved_urls", return_value=set()), \
                    patch.object(ci_assert, "_load_mgou_names", return_value=["置顶"]), \
                    contextlib.redirect_stdout(io.StringIO()):
                with self.assertRaises(SystemExit) as exited:
                    ci_assert.main()
        self.assertEqual(exited.exception.code, 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
