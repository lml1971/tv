# -*- coding: utf-8 -*-
"""图形界面（tkinter，随 exe 一起打包）。"""

import os
import queue
import subprocess
import sys
import threading
import time
import traceback
import webbrowser
from datetime import datetime
from urllib.parse import urlsplit

import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from . import __version__, export, ocr, pipeline, seeds

APP_NAME = "茂哥盲猜"
WELCOME_TEXT = "欢迎使用茂哥影视"
WELCOME_URL = ("https://wj.lmlcyp.ccwu.cc/"
               "?p=%E8%8C%82%E5%93%A5%E5%BD%B1%E8%A7%86%2F")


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


def _fmt_size(num):
    if not num:
        return "-"
    if num >= 1048576:
        return "%.1f MB" % (num / 1048576.0)
    if num >= 1024:
        return "%.0f KB" % (num / 1024.0)
    return "%d B" % num


def _fmt_duration(seconds):
    seconds = int(max(0, seconds))
    if seconds < 60:
        return "%d秒" % seconds
    return "%d分%02d秒" % (seconds // 60, seconds % 60)


def _resource_path(*parts):
    base = getattr(sys, "_MEIPASS",
                   os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    return os.path.join(base, *parts)


def _set_window_icon(root):
    try:
        ico = _resource_path("assets", "maoge.ico")
        if os.path.isfile(ico):
            root.iconbitmap(default=ico)
    except Exception:  # noqa: BLE001 - 非 Windows 或缺少图标时忽略
        pass
    try:
        png = _resource_path("assets", "maoge.png")
        if os.path.isfile(png):
            root._maoge_icon = tk.PhotoImage(file=png)
            root.iconphoto(True, root._maoge_icon)
    except Exception:  # noqa: BLE001
        pass


def _fit_window(root, width, height, min_width, min_height):
    """按屏幕可用区域自适应初始尺寸，并允许用户手动缩放窗口。"""
    try:
        screen_w = root.winfo_screenwidth()
        screen_h = root.winfo_screenheight()
    except tk.TclError:
        screen_w, screen_h = width, height
    width = max(1, min(width, int(screen_w * 0.92)))
    height = max(1, min(height, int(screen_h * 0.88)))
    width = max(width, min(min_width, int(screen_w * 0.92)))
    height = max(height, min(min_height, int(screen_h * 0.88)))
    x = max(0, (screen_w - width) // 2)
    y = max(0, (screen_h - height) // 3)
    root.geometry("%dx%d+%d+%d" % (width, height, x, y))
    root.minsize(min(width, min_width), min(height, min_height))
    root.resizable(True, True)


class App(object):
    def __init__(self, root):
        self.root = root
        self.queue = queue.Queue()
        self.stop_event = threading.Event()
        self.report = None
        self.worker = None
        self.out_dir = None
        self.scan_started = 0.0
        self.count_job = None
        self._build_ui()
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        self.root.after(100, self._drain)
        self.root.bind("<Control-Return>", lambda _e: self.start_scan())
        self.root.bind("<Escape>", lambda _e: self.stop_scan())

    # ---------- 界面 ----------
    def _build_ui(self):
        root = self.root
        root.title("%s · 直播源盲猜扫描器 v%s —— %s"
                   % (APP_NAME, __version__, WELCOME_TEXT))
        _fit_window(root, 1180, 760, 980, 620)
        _set_window_icon(root)

        outer = ttk.Frame(root, padding=12)
        outer.pack(fill="both", expand=True)
        outer.columnconfigure(0, weight=1)
        outer.rowconfigure(4, weight=1)

        header = ttk.Frame(outer)
        header.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        ttk.Label(header, text="%s · 直播源盲猜扫描器" % APP_NAME,
                  font=("Microsoft YaHei UI", 15, "bold")).pack(side="left")
        welcome = tk.Label(header, text=WELCOME_TEXT, cursor="hand2",
                           bg="#e8453c", fg="#ffffff",
                           font=("Microsoft YaHei UI", 12, "bold"),
                           padx=10, pady=2)
        welcome.pack(side="left", padx=(12, 0))
        welcome.bind("<Button-1>", lambda _e: self.open_welcome())
        welcome.bind("<Enter>", lambda _e: welcome.configure(bg="#c9362f"))
        welcome.bind("<Leave>", lambda _e: welcome.configure(bg="#e8453c"))
        ttk.Label(header, text="v%s" % __version__,
                  foreground="#6b7280").pack(side="right")

        source = ttk.LabelFrame(
            outer,
            text=" 节目源（单条或批量；支持 txt / m3u / url$备注，自动跟随重定向） ",
            padding=10,
        )
        source.grid(row=1, column=0, sticky="ew")

        body = ttk.Frame(source)
        body.pack(fill="both", expand=True)
        text_box = ttk.Frame(body)
        text_box.pack(side="left", fill="both", expand=True, padx=(0, 8))
        self.text = tk.Text(text_box, height=6, wrap="none", undo=True)
        ysb = ttk.Scrollbar(text_box, orient="vertical", command=self.text.yview)
        xsb = ttk.Scrollbar(text_box, orient="horizontal", command=self.text.xview)
        self.text.configure(yscrollcommand=ysb.set, xscrollcommand=xsb.set)
        self.text.grid(row=0, column=0, sticky="nsew")
        ysb.grid(row=0, column=1, sticky="ns")
        xsb.grid(row=1, column=0, sticky="ew")
        text_box.rowconfigure(0, weight=1)
        text_box.columnconfigure(0, weight=1)

        actions = ttk.Frame(body)
        actions.pack(side="left", fill="y")
        ttk.Button(actions, text="导入文件", command=self.import_file, width=10).pack(fill="x", pady=(0, 6))
        ttk.Button(actions, text="粘贴", command=self.paste_clipboard, width=10).pack(fill="x", pady=(0, 6))
        ttk.Button(actions, text="清空", command=self.clear_sources, width=10).pack(fill="x")

        self.var_seed_info = tk.StringVar(value="已识别 0 条链接 / 0 台服务器")
        ttk.Label(source, textvariable=self.var_seed_info).pack(anchor="w", pady=(6, 0))
        self.text.bind("<<Modified>>", self._on_text_modified)

        opts = ttk.Frame(outer)
        opts.grid(row=2, column=0, sticky="ew", pady=8)
        self.var_workers = tk.IntVar(value=24)
        self.var_timeout = tk.IntVar(value=8)
        self.var_retries = tk.IntVar(value=1)
        self.var_deep = tk.BooleanVar(value=True)
        self.var_extended = tk.BooleanVar(value=False)

        ttk.Label(opts, text="并发").pack(side="left")
        ttk.Spinbox(opts, from_=1, to=128, width=4, textvariable=self.var_workers).pack(side="left", padx=(2, 14))
        ttk.Label(opts, text="超时(秒)").pack(side="left")
        ttk.Spinbox(opts, from_=2, to=30, width=4, textvariable=self.var_timeout).pack(side="left", padx=(2, 14))
        ttk.Label(opts, text="失效复查").pack(side="left")
        ttk.Spinbox(opts, from_=0, to=3, width=3, textvariable=self.var_retries).pack(side="left", padx=(2, 14))
        ttk.Checkbutton(opts, text="下载分片校验（更准）", variable=self.var_deep).pack(side="left", padx=(0, 14))
        ttk.Checkbutton(opts, text="扩展写法（候选更多）", variable=self.var_extended).pack(side="left")

        opts2 = ttk.Frame(outer)
        opts2.grid(row=3, column=0, sticky="ew", pady=(0, 8))
        self.var_ocr = tk.BooleanVar(value=True)
        self.var_ocr_limit = tk.IntVar(value=20)
        ttk.Checkbutton(opts2, text="OCR 识别未知频道名的台标", variable=self.var_ocr).pack(side="left")
        ttk.Label(opts2, text="最多识别").pack(side="left", padx=(14, 2))
        ttk.Spinbox(opts2, from_=1, to=200, width=5,
                    textvariable=self.var_ocr_limit).pack(side="left")
        ttk.Label(opts2, text="条（只处理显示为「频道 N」的条目，较慢）",
                  foreground="#6b7280").pack(side="left", padx=(6, 0))

        table_frame = ttk.LabelFrame(outer, text=" 扫描结果 ", padding=(10, 6))
        table_frame.grid(row=4, column=0, sticky="nsew")

        toolbar = ttk.Frame(table_frame)
        toolbar.pack(fill="x", pady=(0, 6))
        self.var_show_dead = tk.BooleanVar(value=False)
        self.chk_dead = ttk.Checkbutton(toolbar, text="显示失效项", variable=self.var_show_dead,
                                        command=self.refresh_table)
        self.chk_dead.pack(side="left")
        self.var_table_info = tk.StringVar(value="尚无结果")
        ttk.Label(toolbar, textvariable=self.var_table_info).pack(side="left", padx=12)
        ttk.Label(toolbar, text="双击任意行可复制地址").pack(side="right")

        columns = ("state", "name", "group", "server", "seg", "size", "url")
        tree_area = ttk.Frame(table_frame)
        tree_area.pack(fill="both", expand=True)
        self.tree = ttk.Treeview(tree_area, columns=columns, show="headings", height=15)
        widths = {"state": 55, "name": 170, "group": 70, "server": 210,
                  "seg": 55, "size": 80, "url": 480}
        titles = {"state": "状态", "name": "频道", "group": "分组", "server": "服务器",
                  "seg": "分片数", "size": "首分片", "url": "地址"}
        for key in columns:
            self.tree.heading(key, text=titles[key])
            self.tree.column(key, width=widths[key],
                             anchor="center" if key != "url" else "w",
                             stretch=(key == "url"))
        ysb = ttk.Scrollbar(tree_area, orient="vertical", command=self.tree.yview)
        xsb = ttk.Scrollbar(tree_area, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=ysb.set, xscrollcommand=xsb.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        ysb.grid(row=0, column=1, sticky="ns")
        xsb.grid(row=1, column=0, sticky="ew")
        tree_area.rowconfigure(0, weight=1)
        tree_area.columnconfigure(0, weight=1)
        self.tree.tag_configure("alive", foreground="#1a7f37")
        self.tree.tag_configure("dead", foreground="#9a9a9a")
        self.tree.bind("<Double-1>", self._copy_selected)

        progress_box = ttk.Frame(outer)
        progress_box.grid(row=5, column=0, sticky="ew", pady=(10, 0))
        self.progress = ttk.Progressbar(progress_box, mode="determinate", maximum=100)
        self.progress.pack(side="left", fill="x", expand=True)
        self.var_percent = tk.StringVar(value="0%")
        ttk.Label(progress_box, textvariable=self.var_percent, width=6,
                  anchor="e").pack(side="left", padx=(8, 0))

        bottom = ttk.Frame(outer)
        bottom.grid(row=6, column=0, sticky="ew", pady=(8, 0))
        self.var_status = tk.StringVar(value="就绪：填入一条或多条节目源，点「开始扫描」")

        self.btn_open = ttk.Button(bottom, text="打开目录", command=self.open_out_dir, state="disabled")
        self.btn_open.pack(side="right", padx=3)
        self.btn_csv = ttk.Button(bottom, text="导出 CSV", command=self.export_csv, state="disabled")
        self.btn_csv.pack(side="right", padx=3)
        self.btn_export = ttk.Button(bottom, text="导出 TXT + M3U", command=self.export_both, state="disabled")
        self.btn_export.pack(side="right", padx=3)
        self.btn_copy = ttk.Button(bottom, text="复制链接", command=self.copy_all, state="disabled")
        self.btn_copy.pack(side="right", padx=3)
        self.btn_detail = ttk.Button(bottom, text="扫描详情", command=self.show_detail, state="disabled")
        self.btn_detail.pack(side="right", padx=3)
        self.btn_stop = ttk.Button(bottom, text="停止", command=self.stop_scan, state="disabled")
        self.btn_stop.pack(side="right", padx=3)
        self.btn_start = ttk.Button(bottom, text="开始扫描", command=self.start_scan)
        self.btn_start.pack(side="right", padx=3)
        ttk.Label(bottom, textvariable=self.var_status, anchor="w").pack(
            side="left", fill="x", expand=True, padx=(0, 8))

    # ---------- 欢迎链接 ----------
    def open_welcome(self):
        try:
            threading.Thread(target=webbrowser.open, args=(WELCOME_URL,),
                             daemon=True).start()
        except Exception:  # noqa: BLE001
            pass

    # ---------- 节目源 ----------
    def _text_content(self):
        return self.text.get("1.0", "end-1c")

    def _append_urls(self, urls):
        if not urls:
            return
        content = self._text_content()
        if content and not content.endswith("\n"):
            self.text.insert("end", "\n")
        self.text.insert("end", "\n".join(urls) + "\n")
        self.text.see("end")
        self._update_seed_count()

    def import_file(self):
        path = filedialog.askopenfilename(
            title="导入节目源文件",
            filetypes=[("播放列表 / 文本", "*.txt *.m3u *.m3u8"), ("所有文件", "*.*")])
        if not path:
            return
        try:
            urls = seeds.extract_urls(seeds.read_text_file(path))
        except Exception as exc:  # noqa: BLE001
            messagebox.showerror("导入失败", str(exc))
            return
        if not urls:
            messagebox.showwarning("提示", "文件里没有识别到可用链接")
            return
        self._append_urls(urls)
        self.var_status.set("已从 %s 导入 %d 条链接" % (os.path.basename(path), len(urls)))

    def paste_clipboard(self):
        try:
            content = self.root.clipboard_get()
        except Exception:  # noqa: BLE001
            messagebox.showwarning("提示", "剪贴板里没有文本")
            return
        urls = seeds.extract_urls(content)
        if not urls:
            messagebox.showwarning("提示", "剪贴板里没有识别到可用链接")
            return
        self._append_urls(urls)
        self.var_status.set("已粘贴 %d 条链接" % len(urls))

    def clear_sources(self):
        if self.worker and self.worker.is_alive():
            messagebox.showwarning("提示", "扫描进行中，请先停止")
            return
        self.text.delete("1.0", "end")
        self.report = None
        self.out_dir = None
        self.tree.delete(*self.tree.get_children())
        self.progress["value"] = 0
        self.var_percent.set("0%")
        self.var_table_info.set("尚无结果")
        self.var_status.set("就绪：填入一条或多条节目源，点「开始扫描」")
        for btn in (self.btn_export, self.btn_csv, self.btn_copy, self.btn_detail, self.btn_open):
            btn.configure(state="disabled")
        self._update_seed_count()

    def _on_text_modified(self, _event=None):
        if not self.text.edit_modified():
            return
        self.text.edit_modified(False)
        if self.count_job:
            self.root.after_cancel(self.count_job)
        self.count_job = self.root.after(250, self._update_seed_count)

    def _update_seed_count(self):
        self.count_job = None
        urls = seeds.extract_urls(self._text_content())
        netlocs = set()
        for url in urls:
            try:
                netlocs.add(urlsplit(url).netloc)
            except Exception:  # noqa: BLE001
                pass
        self.var_seed_info.set("已识别 %d 条链接 / %d 台服务器（按域名粗分）"
                               % (len(urls), len(netlocs)))

    # ---------- 扫描 ----------
    def start_scan(self):
        if self.worker and self.worker.is_alive():
            return
        urls = seeds.extract_urls(self._text_content())
        if not urls:
            messagebox.showwarning("提示", "请先填入至少一条可用的 m3u8 链接")
            return
        try:
            workers = max(1, int(self.var_workers.get()))
            timeout = max(1.0, float(self.var_timeout.get()))
            retries = max(0, int(self.var_retries.get()))
        except (tk.TclError, ValueError):
            messagebox.showwarning("提示", "并发 / 超时 / 复查参数不合法")
            return
        ocr_limit = 0
        if self.var_ocr.get():
            try:
                ocr_limit = max(0, int(self.var_ocr_limit.get()))
            except (tk.TclError, ValueError):
                ocr_limit = 20

        self.tree.delete(*self.tree.get_children())
        self.report = None
        self.out_dir = None
        self.stop_event.clear()
        self.progress["value"] = 0
        self.var_percent.set("0%")
        self.var_table_info.set("扫描中...")
        self.var_status.set("正在解析真实源址并生成候选...")
        self.scan_started = time.time()
        self.btn_start.configure(state="disabled")
        self.btn_stop.configure(state="normal")
        for btn in (self.btn_export, self.btn_csv, self.btn_copy,
                    self.btn_detail, self.btn_open):
            btn.configure(state="disabled")

        opts = pipeline.ScanOptions(
            urls=urls,
            workers=workers,
            timeout=timeout,
            deep=self.var_deep.get(),
            extended=self.var_extended.get(),
            retries=retries,
        )
        self.worker = threading.Thread(target=self._run, args=(opts, ocr_limit), daemon=True)
        self.worker.start()

    def _run(self, opts, ocr_limit=0):
        try:
            report = pipeline.scan(
                opts,
                on_progress=lambda done, total, phase:
                    self.queue.put(("progress", (done, total, phase))),
                stop_event=self.stop_event,
            )
            if ocr_limit > 0 and report.alive and not self.stop_event.is_set():
                self._run_ocr(report, ocr_limit)
            self.queue.put(("done", report))
        except Exception:  # noqa: BLE001
            self.queue.put(("error", traceback.format_exc()))

    def _run_ocr(self, report, limit):
        usable, reason = ocr.available()
        if not usable:
            report.ocr_error = reason
            return
        self.queue.put(("ocr_begin", 0))
        try:
            ocr.enrich_report(
                report, limit,
                on_progress=lambda done, total, phase:
                    self.queue.put(("progress", (done, total, phase))),
                stop_event=self.stop_event,
            )
        except Exception as exc:  # noqa: BLE001 - OCR 失败不影响扫描结果
            report.ocr_error = str(exc)[:120]

    def stop_scan(self):
        if not (self.worker and self.worker.is_alive()):
            return
        self.stop_event.set()
        self.btn_stop.configure(state="disabled")
        self.var_status.set("正在停止（等待在途请求返回）...")

    # ---------- 消息泵 ----------
    def _drain(self):
        try:
            while True:
                kind, payload = self.queue.get_nowait()
                if kind == "progress":
                    done, total, phase = payload
                    if not total:
                        self.var_status.set("%s..." % phase)
                        continue
                    pct = 100.0 * done / total if total else 0
                    self.progress["value"] = pct
                    self.var_percent.set("%.0f%%" % pct)
                    elapsed = max(0.001, time.time() - self.scan_started)
                    rate = done / elapsed
                    remain = (total - done) / rate if rate > 0 else 0
                    self.var_status.set(
                        "%s  %d/%d · 用时 %s · %.0f 条/秒 · 剩余约 %s"
                        % (phase, done, total, _fmt_duration(elapsed), rate,
                           _fmt_duration(remain)))
                elif kind == "ocr_begin":
                    self.scan_started = time.time()
                    self.progress["value"] = 0
                    self.var_percent.set("0%")
                    self.var_status.set("扫描完成，正在 OCR 识别未知频道的台标...")
                elif kind == "done":
                    self._on_done(payload)
                elif kind == "error":
                    self._on_error(payload)
        except queue.Empty:
            pass
        self.root.after(100, self._drain)

    def _on_done(self, report):
        self.report = report
        self.progress["value"] = 100
        self.var_percent.set("100%")
        self.btn_start.configure(state="normal")
        self.btn_stop.configure(state="disabled")
        self.refresh_table()
        stat = "，".join("%s %d" % (g, c) for g, c in sorted(report.counts().items()))
        prefix = "已停止" if report.stopped else "完成"
        extras = []
        if report.redirects:
            extras.append("种子重定向 %d 条" % len(report.redirects))
        if report.redirected_count:
            extras.append("真实地址 %d 条" % report.redirected_count)
        if report.errors:
            extras.append("跳过 %d 条" % len(report.errors))
        if report.ocr_count:
            extras.append("OCR 认出 %d 条频道名" % report.ocr_count)
        elif report.ocr_error:
            extras.append("OCR 未执行（%s）" % report.ocr_error)
        tail = ("；" + "，".join(extras)) if extras else ""
        self.var_status.set("%s：%d 台服务器 · 候选 %d 条 · 可用 %d 条（%s）· 用时 %.1fs%s"
                            % (prefix, len(report.servers), report.probed,
                               len(report.alive), stat or "无", report.elapsed, tail))
        state = "normal" if report.channels else "disabled"
        for btn in (self.btn_copy, self.btn_detail):
            btn.configure(state=state)
        alive_state = "normal" if report.alive else "disabled"
        for btn in (self.btn_export, self.btn_csv):
            btn.configure(state=alive_state)
        if not report.alive:
            messagebox.showinfo(
                "提示",
                "没有探测到可用频道。\n可尝试提高超时、勾选「扩展写法」，或换一条真实可播的种子链接。")

    def _on_error(self, text):
        self.btn_start.configure(state="normal")
        self.btn_stop.configure(state="disabled")
        self.var_status.set("出错，详见弹窗")
        messagebox.showerror("扫描失败", text[-2000:])

    # ---------- 表格 ----------
    def refresh_table(self):
        self.tree.delete(*self.tree.get_children())
        if not self.report:
            return
        show_dead = self.var_show_dead.get()
        shown = 0
        for ch in self.report.channels:
            if not ch.alive and not show_dead:
                continue
            self.tree.insert(
                "", "end",
                values=("可用" if ch.alive else "失效", ch.name, ch.group,
                        ch.server, ch.segments, _fmt_size(ch.seg_bytes), ch.url),
                tags=("alive" if ch.alive else "dead",),
            )
            shown += 1
        extra = "（含失效，共 %d 条）" % shown if show_dead else ""
        self.var_table_info.set("可用 %d 条%s" % (len(self.report.alive), extra))

    def _copy_selected(self, _event=None):
        sel = self.tree.selection()
        if not sel:
            return
        values = self.tree.item(sel[0], "values")
        if values:
            self.root.clipboard_clear()
            self.root.clipboard_append(values[-1])
            self.var_status.set("已复制：%s" % values[-1])

    def copy_all(self):
        if not self.report or not self.report.alive:
            return
        urls = "\n".join(ch.url for ch in self.report.alive)
        self.root.clipboard_clear()
        self.root.clipboard_append(urls)
        self.var_status.set("已复制 %d 条可用链接到剪贴板" % len(self.report.alive))

    # ---------- 导出 ----------
    def _default_dir(self):
        desktop = os.path.join(os.path.expanduser("~"), "Desktop")
        if os.path.isdir(desktop):
            return desktop
        home = os.path.expanduser("~")
        return home if os.path.isdir(home) else os.getcwd()

    def _default_name(self):
        return "茂哥盲猜_%s" % datetime.now().strftime("%Y%m%d_%H%M")

    def export_both(self):
        if not self.report or not self.report.alive:
            messagebox.showwarning("提示", "没有可用频道可导出")
            return
        path = filedialog.asksaveasfilename(
            title="导出 TXT + M3U（会自动生成同名两个文件）",
            defaultextension=".txt",
            initialdir=self._default_dir(),
            initialfile=self._default_name() + ".txt",
            filetypes=[("TXT 播放列表", "*.txt"), ("所有文件", "*.*")],
        )
        if not path:
            return
        txt_path, m3u_path, count = export.export_all(self.report.channels, path)
        self.out_dir = os.path.dirname(os.path.abspath(txt_path))
        self.btn_open.configure(state="normal")
        self.var_status.set("已导出 %d 条：%s 与 %s" % (count, os.path.basename(txt_path),
                                                      os.path.basename(m3u_path)))
        messagebox.showinfo("导出完成",
                            "已导出 %d 条频道：\n\n%s\n%s" % (count, txt_path, m3u_path))

    def export_csv(self):
        if not self.report or not self.report.alive:
            messagebox.showwarning("提示", "没有可用频道可导出")
            return
        path = filedialog.asksaveasfilename(
            title="导出 CSV 报表",
            defaultextension=".csv",
            initialdir=self._default_dir(),
            initialfile=self._default_name() + ".csv",
            filetypes=[("CSV 报表", "*.csv"), ("所有文件", "*.*")],
        )
        if not path:
            return
        count = export.write_csv(self.report.channels, path)
        self.out_dir = os.path.dirname(os.path.abspath(path))
        self.btn_open.configure(state="normal")
        self.var_status.set("已导出 CSV：%d 条" % count)
        messagebox.showinfo("导出完成", "已导出 %d 条到：\n%s" % (count, path))

    def open_out_dir(self):
        folder = self.out_dir
        if not folder or not os.path.isdir(folder):
            folder = self._default_dir()
        try:
            if sys.platform == "win32":
                os.startfile(folder)  # noqa: S606
            elif sys.platform == "darwin":
                subprocess.Popen(["open", folder])
            else:
                subprocess.Popen(["xdg-open", folder])
        except Exception as exc:  # noqa: BLE001
            messagebox.showerror("打开失败", str(exc))

    def show_detail(self):
        if not self.report:
            return
        lines = ["服务器统计："]
        for stat in self.report.servers:
            lines.append("  %s：候选 %d，可用 %d" % (stat.label, stat.candidates, stat.alive))
        if self.report.redirects:
            lines.append("")
            lines.append("种子重定向（已按真实地址推断）：")
            for original, final in self.report.redirects[:10]:
                lines.append("  %s" % original)
                lines.append("  → %s" % final)
            if len(self.report.redirects) > 10:
                lines.append("  ... 共 %d 条" % len(self.report.redirects))
        if self.report.redirected_count:
            lines.append("")
            lines.append("导出时已使用 %d 条重定向后的真实地址（CSV 可查看原地址）。"
                         % self.report.redirected_count)
        if self.report.errors:
            lines.append("")
            lines.append("已跳过的链接：")
            for err in self.report.errors[:20]:
                lines.append("  " + err)
            if len(self.report.errors) > 20:
                lines.append("  ... 共 %d 条" % len(self.report.errors))
        lines.append("")
        lines.append("OCR 台标识别：认出 %d 条频道名%s"
                     % (self.report.ocr_count,
                        "；最后一次失败：%s" % self.report.ocr_error
                        if self.report.ocr_error else ""))
        lines.append("")
        lines.append("总候选 %d 条，可用 %d 条，用时 %.1fs"
                     % (self.report.probed, len(self.report.alive), self.report.elapsed))
        messagebox.showinfo("扫描详情", "\n".join(lines))

    # ---------- 关闭 ----------
    def _on_close(self):
        if self.worker and self.worker.is_alive():
            if not messagebox.askyesno("退出", "扫描仍在进行，确定退出吗？"):
                return
            self.stop_event.set()
        self.root.destroy()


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
