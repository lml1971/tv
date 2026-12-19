# -*- coding: utf-8 -*-
"""图形界面（tkinter，随 exe 一起打包）。"""

import queue
import sys
import threading
import traceback
from datetime import datetime
from urllib.parse import urlsplit

import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from . import __version__, export, pipeline


def _enable_dpi():
    if sys.platform != "win32":
        return
    try:
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:  # noqa: BLE001
        try:
            import ctypes
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:  # noqa: BLE001
            pass


class App(object):
    def __init__(self, root):
        self.root = root
        self.queue = queue.Queue()
        self.stop_event = threading.Event()
        self.report = None
        self.worker = None
        self._build_ui()
        self.root.after(120, self._drain)

    # ---------- 界面 ----------
    def _build_ui(self):
        root = self.root
        root.title("直播源盲猜扫描器 v%s" % __version__)
        root.geometry("1080x660")
        root.minsize(900, 520)

        outer = ttk.Frame(root, padding=12)
        outer.pack(fill="both", expand=True)

        seed = ttk.LabelFrame(outer, text=" 种子链接（填一条已知可用的即可） ", padding=10)
        seed.pack(fill="x")
        self.var_url = tk.StringVar()
        entry = ttk.Entry(seed, textvariable=self.var_url)
        entry.pack(side="left", fill="x", expand=True, padx=(0, 8))
        entry.insert(0, "")
        self.btn_start = ttk.Button(seed, text="开始扫描", command=self.start_scan)
        self.btn_start.pack(side="left", padx=4)
        self.btn_stop = ttk.Button(seed, text="停止", command=self.stop_scan, state="disabled")
        self.btn_stop.pack(side="left")

        opts = ttk.Frame(outer)
        opts.pack(fill="x", pady=8)
        self.var_workers = tk.IntVar(value=16)
        self.var_timeout = tk.IntVar(value=8)
        self.var_retries = tk.IntVar(value=1)
        self.var_deep = tk.BooleanVar(value=True)
        self.var_extended = tk.BooleanVar(value=False)

        ttk.Label(opts, text="并发").pack(side="left")
        ttk.Spinbox(opts, from_=1, to=64, width=4, textvariable=self.var_workers).pack(side="left", padx=(2, 12))
        ttk.Label(opts, text="超时(秒)").pack(side="left")
        ttk.Spinbox(opts, from_=2, to=30, width=4, textvariable=self.var_timeout).pack(side="left", padx=(2, 12))
        ttk.Label(opts, text="失效复查").pack(side="left")
        ttk.Spinbox(opts, from_=0, to=3, width=3, textvariable=self.var_retries).pack(side="left", padx=(2, 12))
        ttk.Checkbutton(opts, text="下载分片校验（更准）", variable=self.var_deep).pack(side="left", padx=(0, 12))
        ttk.Checkbutton(opts, text="扩展写法（候选更多）", variable=self.var_extended).pack(side="left")

        table = ttk.Frame(outer)
        table.pack(fill="both", expand=True)
        columns = ("state", "name", "group", "seg", "size", "url")
        self.tree = ttk.Treeview(table, columns=columns, show="headings", height=16)
        widths = {"state": 60, "name": 170, "group": 60, "seg": 60, "size": 90, "url": 520}
        titles = {"state": "状态", "name": "频道", "group": "分组",
                  "seg": "分片数", "size": "首分片", "url": "地址"}
        for key in columns:
            self.tree.heading(key, text=titles[key])
            self.tree.column(key, width=widths[key],
                             anchor="center" if key != "url" else "w",
                             stretch=(key == "url"))
        ysb = ttk.Scrollbar(table, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=ysb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        ysb.pack(side="right", fill="y")
        self.tree.tag_configure("alive", foreground="#1a7f37")
        self.tree.tag_configure("dead", foreground="#9a9a9a")
        self.tree.bind("<Double-1>", self._copy_selected)

        bottom = ttk.Frame(outer)
        bottom.pack(fill="x", pady=(10, 0))
        self.progress = ttk.Progressbar(bottom, mode="determinate", maximum=100)
        self.progress.pack(fill="x")
        line = ttk.Frame(bottom)
        line.pack(fill="x", pady=(8, 0))
        self.var_status = tk.StringVar(value="就绪：粘贴一条可用链接后点「开始扫描」")
        ttk.Label(line, textvariable=self.var_status).pack(side="left")
        self.btn_csv = ttk.Button(line, text="导出 CSV", command=self.export_csv, state="disabled")
        self.btn_csv.pack(side="right", padx=4)
        self.btn_m3u = ttk.Button(line, text="导出 M3U", command=self.export_m3u, state="disabled")
        self.btn_m3u.pack(side="right", padx=4)
        self.btn_copy = ttk.Button(line, text="复制全部链接", command=self.copy_all, state="disabled")
        self.btn_copy.pack(side="right", padx=4)

    # ---------- 扫描 ----------
    def start_scan(self):
        url = self.var_url.get().strip()
        if not url:
            messagebox.showwarning("提示", "请先粘贴一条可用的 m3u8 链接")
            return
        self.tree.delete(*self.tree.get_children())
        self.report = None
        self.stop_event.clear()
        self.progress["value"] = 0
        self.var_status.set("正在推断模板...")
        self.btn_start.configure(state="disabled")
        self.btn_stop.configure(state="normal")
        for btn in (self.btn_m3u, self.btn_csv, self.btn_copy):
            btn.configure(state="disabled")

        opts = pipeline.ScanOptions(
            url=url,
            workers=self.var_workers.get(),
            timeout=self.var_timeout.get(),
            deep=self.var_deep.get(),
            extended=self.var_extended.get(),
            retries=self.var_retries.get(),
        )
        self.worker = threading.Thread(target=self._run, args=(opts,), daemon=True)
        self.worker.start()

    def _run(self, opts):
        try:
            report = pipeline.scan(
                opts,
                on_progress=lambda done, total, phase:
                    self.queue.put(("progress", (done, total, phase))),
                stop_event=self.stop_event,
            )
            self.queue.put(("done", report))
        except Exception:  # noqa: BLE001
            self.queue.put(("error", traceback.format_exc()))

    def stop_scan(self):
        self.stop_event.set()
        self.var_status.set("正在停止（等待在途请求返回）...")

    # ---------- 消息泵 ----------
    def _drain(self):
        try:
            while True:
                kind, payload = self.queue.get_nowait()
                if kind == "progress":
                    done, total, phase = payload
                    pct = 100.0 * done / total if total else 0
                    self.progress["value"] = pct
                    self.var_status.set("%s  %d/%d  %.0f%%" % (phase, done, total, pct))
                elif kind == "done":
                    self._on_done(payload)
                elif kind == "error":
                    self._on_error(payload)
        except queue.Empty:
            pass
        self.root.after(120, self._drain)

    def _on_done(self, report):
        self.report = report
        self.progress["value"] = 100
        self.btn_start.configure(state="normal")
        self.btn_stop.configure(state="disabled")
        for ch in report.channels:
            if ch.alive:
                size = "%.1f MB" % (ch.seg_bytes / 1048576.0) if ch.seg_bytes else "-"
                self.tree.insert("", "end", values=("可用", ch.name, ch.group,
                                                    ch.segments, size, ch.url), tags=("alive",))
            else:
                self.tree.insert("", "end", values=("失效", ch.name, ch.group,
                                                    ch.segments, "-", ch.url), tags=("dead",))
        stat = "，".join("%s %d" % (g, c) for g, c in sorted(report.counts().items()))
        self.var_status.set("完成：候选 %d 条，可用 %d 条（%s），用时 %.1fs"
                            % (report.probed, len(report.alive), stat or "无", report.elapsed))
        state = "normal" if report.alive else "disabled"
        for btn in (self.btn_m3u, self.btn_csv, self.btn_copy):
            btn.configure(state=state)
        if not report.alive:
            messagebox.showinfo("提示", "没有探测到可用频道。\n可尝试提高超时、开启「扩展写法」再扫一次。")

    def _on_error(self, text):
        self.btn_start.configure(state="normal")
        self.btn_stop.configure(state="disabled")
        self.var_status.set("出错，详见弹窗")
        messagebox.showerror("扫描失败", text[-1500:])

    # ---------- 导出 ----------
    def _default_filename(self, ext):
        host = urlsplit(self.var_url.get().strip()).netloc.split(":")[0] or "live"
        return "%s_%s.%s" % (host.replace(".", "_"), datetime.now().strftime("%Y%m%d_%H%M"), ext)

    def export_m3u(self):
        if not self.report:
            return
        path = filedialog.asksaveasfilename(
            title="导出 M3U", defaultextension=".m3u",
            initialfile=self._default_filename("m3u"),
            filetypes=[("M3U 播放列表", "*.m3u"), ("所有文件", "*.*")])
        if not path:
            return
        n = export.write_m3u(self.report.channels, path)
        self.var_status.set("已导出 %s（%d 条）" % (path, n))
        messagebox.showinfo("完成", "已导出 %d 条到：\n%s" % (n, path))

    def export_csv(self):
        if not self.report:
            return
        path = filedialog.asksaveasfilename(
            title="导出 CSV", defaultextension=".csv",
            initialfile=self._default_filename("csv"),
            filetypes=[("CSV 报表", "*.csv"), ("所有文件", "*.*")])
        if not path:
            return
        n = export.write_csv(self.report.channels, path)
        self.var_status.set("已导出 %s（%d 条）" % (path, n))
        messagebox.showinfo("完成", "已导出 %d 条到：\n%s" % (n, path))

    def copy_all(self):
        if not self.report:
            return
        urls = "\n".join(ch.url for ch in self.report.alive)
        self.root.clipboard_clear()
        self.root.clipboard_append(urls)
        self.var_status.set("已复制 %d 条链接到剪贴板" % len(self.report.alive))

    def _copy_selected(self, _event=None):
        sel = self.tree.selection()
        if not sel:
            return
        values = self.tree.item(sel[0], "values")
        if values:
            self.root.clipboard_clear()
            self.root.clipboard_append(values[-1])
            self.var_status.set("已复制：%s" % values[-1])


def run_gui():
    _enable_dpi()
    root = tk.Tk()
    try:
        style = ttk.Style()
        if "vista" in style.theme_names():
            style.theme_use("vista")
    except Exception:  # noqa: BLE001
        pass
    App(root)
    root.mainloop()
