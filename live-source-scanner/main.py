# -*- coding: utf-8 -*-
"""直播源盲猜扫描器 —— 命令行入口。

用法：
    LiveSourceScanner.exe                      # 双击/无参 -> 图形界面
    python main.py "https://.../G_CCTV-1-HQ.m3u8" -o cctv.m3u
"""

import argparse
import os
import sys
from urllib.parse import urlsplit

from scanner import __version__, export, pipeline


def _default_name(url):
    host = urlsplit(url).netloc.split(":")[0] or "live"
    return "%s_%s.m3u" % (host.replace(".", "_"), "channels")


def run_cli(argv):
    parser = argparse.ArgumentParser(
        prog="LiveSourceScanner",
        description="给一条可用的直播链接，盲猜同 CDN 下的其他频道并导出 m3u",
    )
    parser.add_argument("url", help="任意一条可用的 m3u8 链接")
    parser.add_argument("-o", "--out", default=None, help="m3u 输出路径")
    parser.add_argument("--csv", default=None, help="同时输出 csv 报表")
    parser.add_argument("--txt", default=None, help="同时输出 txt 清单")
    parser.add_argument("-w", "--workers", type=int, default=16, help="并发数（默认 16）")
    parser.add_argument("-t", "--timeout", type=float, default=8.0, help="单请求超时秒（默认 8）")
    parser.add_argument("--no-deep", action="store_true", help="只查清单不下载分片，更快但易误判")
    parser.add_argument("--extended", action="store_true", help="扩展写法（多后缀/大小写），候选更多")
    parser.add_argument("--retries", type=int, default=1, help="失效项复查轮数（默认 1）")
    parser.add_argument("--include-dead", action="store_true", help="导出时保留失效频道")
    args = parser.parse_args(argv)

    opts = pipeline.ScanOptions(
        url=args.url,
        workers=args.workers,
        timeout=args.timeout,
        deep=not args.no_deep,
        extended=args.extended,
        retries=args.retries,
    )

    state = {"last": -1}

    def on_progress(done, total, phase):
        if total and (done == total or done - state["last"] >= 5):
            state["last"] = done
            pct = 100.0 * done / total
            sys.stdout.write("\r[%s] %d/%d  %5.1f%%" % (phase, done, total, pct))
            sys.stdout.flush()

    print("模板推断中...")
    report = pipeline.scan(opts, on_progress=on_progress)
    print("")

    tpl = report.template
    print("模板：%s" % tpl.pattern)
    print("前缀 %r  核心 %r  后缀 %r" % (tpl.prefix, tpl.core, tpl.suffix))
    print("候选 %d 条，可用 %d 条，耗时 %.1fs"
          % (report.probed, len(report.alive), report.elapsed))
    for group, count in sorted(report.counts().items()):
        print("  %s：%d" % (group, count))

    out = args.out or _default_name(args.url)
    n = export.write_m3u(report.channels, out, include_dead=args.include_dead)
    print("已导出 %s（%d 条）" % (out, n))
    if args.csv:
        export.write_csv(report.channels, args.csv, include_dead=args.include_dead)
        print("已导出 %s" % args.csv)
    if args.txt:
        export.write_txt(report.channels, args.txt, include_dead=args.include_dead)
        print("已导出 %s" % args.txt)
    return 0


def main():
    argv = sys.argv[1:]
    if not argv or argv[0] in ("--gui", "-g"):
        from scanner.gui import run_gui
        run_gui()
        return 0
    if argv[0] in ("-h", "--help"):
        run_cli(["-h"])
        return 0
    if argv[0] in ("-V", "--version"):
        print(__version__)
        return 0
    return run_cli(argv)


if __name__ == "__main__":
    sys.exit(main())
