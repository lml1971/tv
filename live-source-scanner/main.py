# -*- coding: utf-8 -*-
"""茂哥盲猜 —— 直播源盲猜扫描器入口。

用法：
    MaogeGuess.exe                              # 双击/无参 -> 图形界面
    MaogeGuess.exe "https://.../G_CCTV-1-HQ.m3u8"
    MaogeGuess.exe -f 节目源.txt -o 输出目录
"""

import argparse
import os
import sys
from datetime import datetime

from scanner import __version__, export, names, pipeline, seeds


def _say(text=""):
    stream = sys.stdout
    if stream is None:
        return
    stream.write(text + "\n")
    stream.flush()


def run_cli(argv):
    parser = argparse.ArgumentParser(
        prog="茂哥盲猜",
        description="给一条或多条可用直播链接，盲猜多台服务器上的同类频道，并导出 txt / m3u",
    )
    parser.add_argument("urls", nargs="*", help="一条或多条可用的 m3u8 链接")
    parser.add_argument("-f", "--file", action="append", default=[],
                        help="从 txt / m3u 文件导入节目源，可重复")
    parser.add_argument("-o", "--out", default=".", help="输出目录（默认当前目录）")
    parser.add_argument("--name", default=None, help="输出文件名（不含扩展名）")
    parser.add_argument("-w", "--workers", type=int, default=24, help="并发数（默认 24）")
    parser.add_argument("-t", "--timeout", type=float, default=8.0, help="单请求超时秒（默认 8）")
    parser.add_argument("--no-deep", action="store_true", help="只查清单不下载分片，更快但易误判")
    parser.add_argument("--extended", action="store_true", help="扩展写法（多后缀/大小写），候选更多")
    parser.add_argument("--retries", type=int, default=1, help="失效项复查轮数（默认 1）")
    parser.add_argument("--csv", action="store_true", help="同时导出 CSV 报表")
    parser.add_argument("--include-dead", action="store_true", help="导出时保留失效频道")
    args = parser.parse_args(argv)

    urls = []
    for path in args.file:
        try:
            urls.extend(seeds.extract_urls(seeds.read_text_file(path)))
        except OSError as exc:
            _say("读取失败 %s：%s" % (path, exc))
    urls.extend(args.urls)
    urls = _dedupe(urls)
    if not urls:
        parser.error("请至少提供一条链接，或用 -f 导入节目源文件")

    opts = pipeline.ScanOptions(
        urls=urls,
        workers=args.workers,
        timeout=args.timeout,
        deep=not args.no_deep,
        extended=args.extended,
        retries=args.retries,
    )

    last = [-1]

    def on_progress(done, total, phase):
        if total and (done == total or done - last[0] >= 25):
            last[0] = done
            pct = 100.0 * done / total
            _say("\r[%s] %d/%d  %5.1f%%" % (phase, done, total, pct))

    _say("茂哥盲猜 v%s" % __version__)
    _say("已载入 %d 条节目源，正在解析真实源址并推断模板..." % len(urls))
    try:
        report = pipeline.scan(opts, on_progress=on_progress)
    except ValueError as exc:
        _say(str(exc))
        return 2
    _say("")

    if report.redirects:
        _say("种子重定向：%d 条（已按真实地址推断）" % len(report.redirects))
        for original, final in report.redirects[:5]:
            _say("  %s" % original)
            _say("  → %s" % final)
    _say("服务器：%d 台" % len(report.servers))
    for stat in report.servers:
        _say("  %s  候选 %d  可用 %d" % (stat.label, stat.candidates, stat.alive))
    for err in report.errors[:10]:
        _say("  跳过：%s" % err)
    _say("候选 %d 条，可用 %d 条，耗时 %.1fs"
         % (report.probed, len(report.alive), report.elapsed))
    if report.redirected_count:
        _say("其中 %d 条已替换为重定向后的真实地址" % report.redirected_count)
    for group, count in sorted(report.counts().items()):
        _say("  %s：%d" % (group, count))

    base_name = args.name or ("茂哥盲猜_%s" % datetime.now().strftime("%Y%m%d_%H%M"))
    base_path = os.path.join(args.out, base_name)
    txt_path, m3u_path, count = export.export_all(
        report.channels, base_path, include_dead=args.include_dead)
    _say("已导出 %s（%d 条）" % (txt_path, count))
    _say("已导出 %s（%d 条）" % (m3u_path, count))
    if args.csv:
        csv_path = base_path + ".csv"
        export.write_csv(report.channels, csv_path, include_dead=args.include_dead)
        _say("已导出 %s" % csv_path)
    return 0 if count else 1


def _dedupe(urls):
    out = []
    seen = set()
    for url in urls:
        if url and url not in seen:
            seen.add(url)
            out.append(url)
    return out


def run_self_test():
    """打包后的冒烟测试：不联网，验证解析、模板、候选和导出链路。"""
    import tempfile

    from scanner import candidates, template

    sample = (
        "CCTV1,http://example.com/live/G_CCTV-1-HQ.m3u8\n"
        "#EXTM3U\n"
        "http://another.example.com/a/G_HUNAN-HD.m3u8\n"
    )
    urls = seeds.extract_urls(sample)
    assert len(urls) == 2, urls

    tpl = template.infer(urls[0], names.all_cores())
    assert tpl.core == "CCTV-1", tpl
    assert tpl.prefix == "G_", tpl
    assert tpl.suffix == "-HQ", tpl

    items = candidates.build_candidates(tpl)
    assert len(items) >= 10, len(items)
    assert any("G_CCTV-2-HQ" in key for key, _url, _core in items), items[:3]

    # 数字 ID：1005_1 -> 1006_1，查询串保留
    num_tpl = template.infer(
        "http://h:9901/tsfile/live/1005_1.m3u8?key=x", names.all_cores())
    assert num_tpl.kind == "number", num_tpl
    assert num_tpl.core == "1005" and num_tpl.suffix == "_1", num_tpl
    num_items = candidates.build_candidates(num_tpl)
    assert any(key == "1006_1" and "key=x" in url
               for key, url, _core in num_items), num_items[:5]

    # 通用文件名：频道号在上一级目录
    path_tpl = template.infer("http://h:8085/hls/1/index.m3u8", names.all_cores())
    assert path_tpl.kind == "number" and path_tpl.core == "1", path_tpl
    assert path_tpl.url_of("2") == "http://h:8085/hls/2/index.m3u8"

    # 时间戳 + 序号
    ts_tpl = template.infer(
        "http://h/so/tool/live/20261201111516_00001.m3u8", names.all_cores())
    assert ts_tpl.kind == "number" and ts_tpl.core == "00001", ts_tpl
    assert ts_tpl.prefix == "20261201111516_", ts_tpl
    assert any(key == "20261201111516_00002"
               for key, _url, _core in candidates.build_candidates(ts_tpl))

    # 目录和文件名同名的模板
    dir_tpl = template.infer(
        "https://x.com/gitv_live/G_CCTV-1-HQ/G_CCTV-1-HQ.m3u8", names.all_cores())
    assert dir_tpl.url_of("G_CCTV-2-HQ") == \
        "https://x.com/gitv_live/G_CCTV-2-HQ/G_CCTV-2-HQ.m3u8"

    # 组播源应明确拒绝
    try:
        template.infer("http://1.2.3.4:4002/rtp/239.1.1.1:8000", names.all_cores())
    except ValueError:
        pass
    else:
        raise AssertionError("组播源不应被当成 HLS 模板")

    assert seeds.clean_url("http://a.com/b.m3u8$山东联通12") == "http://a.com/b.m3u8"

    channel = pipeline.Channel(
        key="G_CCTV-1-HQ", name="CCTV-1 综合", group="央视",
        url="http://example.com/live/G_CCTV-1-HQ.m3u8",
        alive=True, segments=3, seg_bytes=2048, detail="OK",
        server_key="http://example.com/live", server="example.com/live")
    with tempfile.TemporaryDirectory() as tmp:
        base = os.path.join(tmp, "selftest")
        txt_path, m3u_path, count = export.export_all([channel], base)
        assert count == 1
        with open(txt_path, encoding="utf-8") as fp:
            txt = fp.read()
        with open(m3u_path, encoding="utf-8") as fp:
            m3u = fp.read()
        assert "央视频道,#genre#" in txt
        assert "CCTV-1 综合,http://example.com" in txt
        assert "#EXTM3U" in m3u and 'group-title="央视频道"' in m3u

    from scanner import gui  # noqa: F401 - 确认 tkinter 界面已打进包里
    _say("self-test OK")
    return 0


def main():
    argv = sys.argv[1:]
    if "--self-test" in argv:
        return run_self_test()
    if not argv or argv[0] in ("--gui", "-g"):
        from scanner.gui import run_gui
        run_gui()
        return 0
    if argv[0] in ("-V", "--version"):
        _say(__version__)
        return 0
    return run_cli(argv)


if __name__ == "__main__":
    sys.exit(main())
