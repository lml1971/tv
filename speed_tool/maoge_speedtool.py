#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""茂哥TV 直播源测速工具：Windows 单文件桌面版。

正常运行进入图形界面；--worker 供界面启动独立处理进程；--self-test 供构建机
验证内嵌规则与聚合管线。只使用 Python 标准库，无需用户安装 Python。
"""
import argparse
import json
import os
from pathlib import Path
import queue
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
import zipfile

APP_NAME = "茂哥TV 直播源测速工具"
APP_VERSION = "1.0.5"
SOURCE_SUFFIXES = {".txt", ".m3u", ".m3u8"}
NON_SOURCE_FILES = {
    "settings.txt", "sources.txt", "channel_alias.txt", "channel_groups.txt",
    "group_blacklist.txt", "name_blacklist.txt", "logo_index.txt",
}
CACHE_FILES = ("probe_cache.json", "speed_cache.json", "validate_cache.json")
FFMPEG_ZIP_URL = "https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip"
# 工作进程按阶段上报 `[PROGRESS] 阶段 已完成 总数`，界面把它折算成整体进度：
# 阶段 -> (起始%, 结束%, 显示名称)
PROGRESS_PHASES = {
    "prepare": (0, 5, "准备源文件"),
    "validate": (5, 30, "死链探测"),
    "probe": (30, 55, "清晰度实测"),
    "speed": (55, 90, "本机测速"),
    "firstprobe": (90, 98, "首源出图校验"),
}


def format_duration(seconds) -> str:
    seconds = max(0, int(seconds))
    hours, rem = divmod(seconds, 3600)
    minutes, secs = divmod(rem, 60)
    if hours:
        return f"{hours}:{minutes:02d}:{secs:02d}"
    return f"{minutes:02d}:{secs:02d}"


def configure_output():
    """Windows 的窗口/控制台子系统可能使用 cp1252，统一日志为 UTF-8。"""
    for stream in (sys.stdout, sys.stderr):
        try:
            reconfigure = getattr(stream, "reconfigure", None)
            if reconfigure:
                reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, OSError):
            pass


def resource_root() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys._MEIPASS)
    return Path(__file__).resolve().parent.parent


def user_data_dir() -> Path:
    base = os.environ.get("LOCALAPPDATA")
    root = Path(base) if base else Path.home() / ".maoge-speedtool"
    path = root / "MaogeTV-SpeedTool"
    path.mkdir(parents=True, exist_ok=True)
    return path


def list_source_files(input_dir: str, output_dir: str = ""):
    """递归列出源文件；输出目录位于输入目录内时排除其产物。"""
    root = Path(input_dir).expanduser()
    if not root.is_dir():
        return []
    try:
        output = Path(output_dir).expanduser().resolve() if output_dir else None
    except OSError:
        output = None
    files = []
    for path in root.rglob("*"):
        if not path.is_file() or path.suffix.lower() not in SOURCE_SUFFIXES:
            continue
        if path.name.lower() in NON_SOURCE_FILES:
            continue
        if any(part in {".git", "__pycache__", "tools"} for part in path.parts):
            continue
        if output:
            try:
                path.resolve().relative_to(output)
                continue
            except (ValueError, OSError):
                pass
        files.append(str(path.resolve()))
    return sorted(files, key=lambda p: p.lower())


def parse_online_urls(text: str):
    urls = []
    for raw in text.splitlines():
        line = raw.strip()
        if line and not line.startswith("#") and line.startswith(("http://", "https://")):
            urls.append(line)
    return list(dict.fromkeys(urls))


def default_options():
    home = Path.home()
    return {
        "input_dir": str(home / "输入源"),
        "output_dir": str(home / "MaogeTV-Output"),
        "online_urls": "",
        "delete_mode": "strict",
        "min_height": 1080,
        "sort_speed": True,
        "sort_height": True,
        "first_source_probe": True,
        "lag_filter": True,
        "lag_max_sec": 2.0,
        "speed_timeout": 3.0,
        "speed_workers": 8,
        "speed_budget_sec": 1800,
        "speed_max_items": -1,
        "validate_timeout": 5.0,
        "validate_workers": 8,
        "validate_budget_sec": 300,
        "probe_timeout": 8.0,
        "probe_workers": 2,
        "probe_budget_sec": 900,
        "clear_cache": False,
        "open_output": True,
        "ffprobe_path": "",
        "download_ffprobe": False,
    }


def settings_text(cfg) -> str:
    """生成随产物保存、可复查的完整运行配置。"""
    def flag(key):
        return "1" if cfg.get(key) else "0"

    lag = cfg["lag_max_sec"] if cfg.get("lag_filter") else 0
    return f"""# 茂哥TV 测速工具运行配置，由图形界面自动生成
# 死链策略：strict=本机打不开即删除；definitive=只删彻底死链；off=不删除
DELETE_MODE={cfg['delete_mode']}
# 低于该帧高的源删除；0=不限制。无标注且未实测的源保守保留
MIN_HEIGHT={int(cfg['min_height'])}
# 按本机首包耗时排序
SORT_SPEED={flag('sort_speed')}
# 按实测帧高排序
SORT_HEIGHT={flag('sort_height')}
# 每频道首源进行 FFprobe 出图校验，失败的源剔除并由备用源顺位
FIRST_SOURCE_PROBE={flag('first_source_probe')}
# 首包超过该秒数或测速失败的 HTTP 源剔除；0=关闭卡顿剔除
LAG_MAX_SEC={float(lag)}
# 桌面工具把所有输入目录文件视作待测源，不额外套用 local_tv.txt 特权
LOCAL_TV=__none__.txt
LOCAL_FIRST=0
# 测速参数
SPEED_TIMEOUT={float(cfg['speed_timeout'])}
SPEED_WORKERS={int(cfg['speed_workers'])}
SPEED_MAX_ITEMS={int(cfg['speed_max_items'])}
SPEED_BUDGET_SEC={int(cfg['speed_budget_sec'])}
SPEED_CACHE_TTL=86400
# 内容校验参数
VALIDATE_TIMEOUT={float(cfg['validate_timeout'])}
VALIDATE_WORKERS={int(cfg['validate_workers'])}
VALIDATE_BUDGET_SEC={int(cfg['validate_budget_sec'])}
VALIDATE_MAX_ITEMS=-1
# FFprobe 参数
PROBE_TIMEOUT={float(cfg['probe_timeout'])}
PROBE_WORKERS={int(cfg['probe_workers'])}
PROBE_MAX_ITEMS=-1
PROBE_BUDGET_SEC={int(cfg['probe_budget_sec'])}
FIRST_PROBE_MAX_ITEMS=-1
"""


def stat_result(path):
    path = Path(path)
    groups = {}
    current = None
    if not path.exists():
        return None
    for raw in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.endswith(",#genre#"):
            current = line[:-len(",#genre#")]
            groups[current] = 0
        elif current and "," in line:
            groups[current] += 1
    return {"groups": len(groups), "total": sum(groups.values())}


def find_ffprobe(configured=""):
    candidates = []
    if configured:
        candidates.append(Path(configured).expanduser())
    bundled = resource_root() / ("ffprobe.exe" if os.name == "nt" else "ffprobe")
    candidates.append(bundled)
    downloaded = user_data_dir() / "ffmpeg" / ("ffprobe.exe" if os.name == "nt" else "ffprobe")
    candidates.append(downloaded)
    for path in candidates:
        if path.is_file():
            return str(path.resolve())
    return shutil.which("ffprobe")


def download_ffprobe():
    """首次需要实测时下载 Windows FFprobe，保存到用户目录供以后复用。"""
    if os.name != "nt":
        return None
    tools = user_data_dir() / "ffmpeg"
    tools.mkdir(parents=True, exist_ok=True)
    target = tools / "ffprobe.exe"
    print(f"[准备] 正在下载 FFprobe（约 80MB，仅首次）：{FFMPEG_ZIP_URL}", flush=True)
    fd, temp_name = tempfile.mkstemp(suffix=".zip", prefix="maoge-ffmpeg-")
    os.close(fd)
    try:
        urllib.request.urlretrieve(FFMPEG_ZIP_URL, temp_name)
        with zipfile.ZipFile(temp_name) as archive:
            member = next((n for n in archive.namelist()
                           if n.lower().replace("\\", "/").endswith("/bin/ffprobe.exe")), None)
            if not member:
                raise RuntimeError("下载包里没有找到 ffprobe.exe")
            with archive.open(member) as src, open(target, "wb") as dst:
                shutil.copyfileobj(src, dst)
        print(f"[准备] FFprobe 已保存到 {target}", flush=True)
        return str(target)
    finally:
        try:
            os.remove(temp_name)
        except OSError:
            pass


def validate_options(cfg):
    sources = list(cfg.get("sources") or []) + list(cfg.get("online_sources") or [])
    if not sources:
        raise ValueError("请至少选择一个源文件，或填写一个在线源地址")
    for path in cfg.get("sources") or []:
        if not Path(path).is_file():
            raise ValueError(f"源文件不存在：{path}")
    ranges = (
        ("lag_max_sec", 0, 60, "卡顿阈值"),
        ("speed_timeout", 0.5, 60, "测速超时"),
        ("speed_workers", 1, 128, "测速并发"),
        ("speed_budget_sec", 1, 86400, "测速预算"),
        ("validate_timeout", 0.5, 60, "死链探测超时"),
        ("validate_workers", 1, 128, "死链探测并发"),
        ("validate_budget_sec", 1, 86400, "死链探测预算"),
        ("probe_timeout", 1, 120, "清晰度探测超时"),
        ("probe_workers", 1, 64, "清晰度探测并发"),
        ("probe_budget_sec", 1, 86400, "清晰度探测预算"),
    )
    for key, low, high, label in ranges:
        value = float(cfg[key])
        if not low <= value <= high:
            raise ValueError(f"{label}应在 {low}～{high} 之间")
    if cfg["delete_mode"] not in {"strict", "definitive", "off"}:
        raise ValueError("死链策略无效")
    if int(cfg["min_height"]) not in {0, 720, 1080, 2160}:
        raise ValueError("清晰度门槛无效")
    if int(cfg["speed_max_items"]) < -1:
        raise ValueError("测速条数上限应为 -1（不限）或正整数")


def run_pipeline(cfg):
    """在独立进程中执行，避免重复运行时受到模块缓存和工作目录影响。"""
    configure_output()
    print("[PROGRESS] prepare 0 1", flush=True)
    validate_options(cfg)
    # 老版本配置可能保存了 32/8 等高并发；有界队列控制任务数，这里再限制
    # 实际并发，尤其避免多个 ffprobe 子进程同时占满内存。
    safe_limits = {"speed_workers": 16, "validate_workers": 16, "probe_workers": 2}
    for key, limit in safe_limits.items():
        requested = int(cfg[key])
        if requested > limit:
            cfg[key] = limit
            print(f"[资源] {key}={requested} 过高，本次自动降为 {limit}", flush=True)
    output = Path(cfg["output_dir"]).expanduser().resolve()
    output.mkdir(parents=True, exist_ok=True)
    os.chdir(output)

    needs_probe = (int(cfg["min_height"]) > 0 or cfg.get("sort_height")
                   or cfg.get("first_source_probe"))
    ffprobe = find_ffprobe(cfg.get("ffprobe_path", "")) if needs_probe else None
    if needs_probe and not ffprobe and cfg.get("download_ffprobe"):
        try:
            ffprobe = download_ffprobe()
        except Exception as exc:
            print(f"[警告] FFprobe 下载失败：{exc}", flush=True)
    if needs_probe and not ffprobe:
        cfg = dict(cfg)
        cfg["first_source_probe"] = False
        cfg["sort_height"] = False
        print("[警告] 未找到 FFprobe，本次跳过抓流实测与首源出图校验；"
              "清晰度门槛仍按名称标签执行", flush=True)
    elif ffprobe:
        print(f"[准备] FFprobe：{ffprobe}", flush=True)
        os.environ["PATH"] = str(Path(ffprobe).parent) + os.pathsep + os.environ.get("PATH", "")

    (output / "settings.txt").write_text(settings_text(cfg), encoding="utf-8")
    all_sources = list(cfg.get("sources") or []) + list(cfg.get("online_sources") or [])
    (output / "sources.txt").write_text("\n".join(all_sources) + "\n", encoding="utf-8")
    print(f"[输入] 本地文件 {len(cfg.get('sources') or [])} 个，"
          f"在线地址 {len(cfg.get('online_sources') or [])} 个", flush=True)
    print(f"[输出] {output}", flush=True)

    if cfg.get("clear_cache"):
        for name in CACHE_FILES:
            try:
                (output / name).unlink()
            except FileNotFoundError:
                pass
        print("[缓存] 已清空旧测速、校验与清晰度缓存", flush=True)

    resources = resource_root()
    env = {
        "SETTINGS_FILE": str(output / "settings.txt"),
        "PROBE_CACHE": str(output / "probe_cache.json"),
        "SPEED_CACHE": str(output / "speed_cache.json"),
        "VALIDATE_CACHE": str(output / "validate_cache.json"),
        "GROUP_BLACKLIST": str(resources / "group_blacklist.txt"),
        "NAME_BLACKLIST": str(resources / "name_blacklist.txt"),
        "DISABLE_PROBE": "0" if ffprobe else "1",
        "DISABLE_SPEED": "0",
        "DISABLE_VALIDATE": "0",
        "EARLY_WRITE": "true",
        # 所有上游源都抓不到时保留上次产物，避免整次运行失败退出。
        "FORCE_KEEP": "true",
        "PYTHONUNBUFFERED": "1",
    }
    os.environ.update(env)
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(resources / "scripts"))

    import aggregate
    import normalize_tv

    print("[PROGRESS] prepare 1 1", flush=True)
    sys.argv = ["aggregate.py", "--out", "TV.txt"]
    try:
        aggregate.main()
    except SystemExit as exc:
        if exc.code not in (None, 0):
            raise RuntimeError(f"聚合失败，退出码 {exc.code}") from exc
    if not (output / "TV.txt").exists():
        raise RuntimeError("未能生成 TV.txt")

    normalize_tv.normalize("TV.txt")
    result = stat_result(output / "TV.txt")
    if not result or result["total"] <= 0:
        raise RuntimeError("处理完成但没有可输出频道，请检查源内容或放宽剔除选项")
    print(f"[完成] TV.txt / TV.m3u：{result['groups']} 个分组，"
          f"{result['total']} 条节目源", flush=True)
    return result


def self_test():
    """无网络、无窗口的单文件冒烟测试，验证内嵌资源和完整产出。"""
    with tempfile.TemporaryDirectory(prefix="maoge-speedtool-test-") as temp:
        root = Path(temp)
        source_dir = root / "输入源"
        output_dir = root / "输出"
        source_dir.mkdir()
        (source_dir / "test.txt").write_text(
            "央视频道,#genre#\nCCTV-1 综合,rtp://239.1.1.1:1000\n"
            "卫视频道,#genre#\n湖南卫视,rtp://239.1.2.1:1000\n",
            encoding="utf-8",
        )
        cfg = default_options()
        cfg.update({
            "input_dir": str(source_dir), "output_dir": str(output_dir),
            "sources": [str(source_dir / "test.txt")], "online_sources": [],
            "delete_mode": "off", "min_height": 0, "sort_speed": False,
            "sort_height": False, "first_source_probe": False, "lag_filter": False,
            "open_output": False,
        })
        previous_cwd = Path.cwd()
        try:
            result = run_pipeline(cfg)
            txt = (output_dir / "TV.txt").read_text(encoding="utf-8")
            assert result == {"groups": 2, "total": 2}, result
            assert "CCTV-1 综合,rtp://239.1.1.1:1000" in txt
            assert (output_dir / "TV.m3u").is_file()
            assert (output_dir / "settings.txt").is_file()
            print("SELF-TEST PASSED", flush=True)
        finally:
            # Windows 不允许删除进程当前所在的目录。
            os.chdir(previous_cwd)


def open_folder(path):
    path = Path(path)
    path.mkdir(parents=True, exist_ok=True)
    open_file(path)


def open_file(path):
    path = Path(path)
    if os.name == "nt":
        os.startfile(str(path))
    elif sys.platform == "darwin":
        subprocess.Popen(["open", str(path)])
    else:
        subprocess.Popen(["xdg-open", str(path)])


class DesktopApp:
    def __init__(self, root):
        import tkinter as tk
        from tkinter import ttk

        self.tk = tk
        self.ttk = ttk
        self.root = root
        self.process = None
        self.events = queue.Queue()
        self.log_file = None
        self.log_handle = None
        self.source_files = []
        self.listed_input = None
        self.stopping = False
        self.kept_old = False
        self.started_at = None
        self.finished_at = None
        self.phase = ""
        self.phase_started = None
        self.phase_done = 0
        self.phase_total = 0
        self.last_percent = 0.0
        self.config_path = user_data_dir() / "gui_config.json"
        self.vars = {}
        defaults = default_options()
        saved = self.load_saved()
        # 在线源地址不跨次记忆：每次重新生成/启动工具都是空表，避免旧网址残留。
        saved.pop("online_urls", None)
        defaults.update({k: v for k, v in saved.items() if k in defaults})

        for key in ("sort_speed", "sort_height", "first_source_probe", "lag_filter",
                    "clear_cache", "open_output"):
            self.vars[key] = tk.BooleanVar(value=bool(defaults[key]))
        for key in ("input_dir", "output_dir", "ffprobe_path", "lag_max_sec",
                    "speed_timeout", "speed_workers", "speed_budget_sec", "speed_max_items",
                    "validate_timeout", "validate_workers", "validate_budget_sec",
                    "probe_timeout", "probe_workers", "probe_budget_sec"):
            self.vars[key] = tk.StringVar(value=str(defaults[key]))
        self.delete_display = tk.StringVar()
        self.height_display = tk.StringVar()
        self.status = tk.StringVar(value="请选择测试源目录和输出目录")
        self.source_summary = tk.StringVar(value="尚未读取源文件")
        self.result_summary = tk.StringVar(value="")
        self.delete_map = {
            "本机打不开就删除（严格）": "strict",
            "只删彻底死链（保守）": "definitive",
            "不删除死链": "off",
        }
        self.height_map = {"不限制": 0, "至少 720p": 720, "至少 1080p": 1080, "只要 4K": 2160}
        self.delete_display.set(next(k for k, v in self.delete_map.items()
                                     if v == defaults["delete_mode"]))
        self.height_display.set(next(k for k, v in self.height_map.items()
                                     if v == defaults["min_height"]))
        self.build_ui()
        self.refresh_sources(select_all=True)
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)
        self.root.after(100, self.poll_events)

    def load_saved(self):
        try:
            return json.loads(self.config_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}

    def save_saved(self):
        data = {key: var.get() for key, var in self.vars.items()}
        data["delete_mode"] = self.delete_map[self.delete_display.get()]
        data["min_height"] = self.height_map[self.height_display.get()]
        try:
            self.config_path.write_text(json.dumps(data, ensure_ascii=False, indent=2),
                                        encoding="utf-8")
        except OSError:
            pass

    def build_ui(self):
        tk = self.tk
        ttk = self.ttk
        self.root.title(f"{APP_NAME}  v{APP_VERSION}")
        self.root.geometry("1080x860")
        self.root.minsize(900, 720)
        style = ttk.Style()
        if "vista" in style.theme_names():
            style.theme_use("vista")
        style.configure("Title.TLabel", font=("Microsoft YaHei UI", 18, "bold"))
        style.configure("Sub.TLabel", foreground="#596579")
        style.configure("Start.TButton", font=("Microsoft YaHei UI", 11, "bold"), padding=12)

        outer = ttk.Frame(self.root, padding=16)
        outer.pack(fill="both", expand=True)
        ttk.Label(outer, text=APP_NAME, style="Title.TLabel").pack(anchor="w")
        ttk.Label(outer, text="所有测速均在本机网络执行；选择源文件、设置规则，然后开始。",
                  style="Sub.TLabel").pack(anchor="w", pady=(2, 12))

        paths = ttk.LabelFrame(outer, text="目录", padding=10)
        paths.pack(fill="x")
        paths.columnconfigure(1, weight=1)
        self.path_row(paths, 0, "测试源目录", self.vars["input_dir"], self.browse_input)
        self.path_row(paths, 1, "输出目录", self.vars["output_dir"], self.browse_output)

        middle = ttk.Panedwindow(outer, orient="horizontal")
        middle.pack(fill="both", expand=True, pady=12)
        sources = ttk.LabelFrame(middle, text="源文件（可多选）", padding=8)
        options = ttk.LabelFrame(middle, text="处理选项", padding=8)
        middle.add(sources, weight=3)
        middle.add(options, weight=2)

        list_frame = ttk.Frame(sources)
        list_frame.pack(fill="both", expand=True)
        self.source_list = tk.Listbox(list_frame, selectmode="extended", exportselection=False,
                                      font=("Microsoft YaHei UI", 9), activestyle="dotbox")
        scroll = ttk.Scrollbar(list_frame, orient="vertical", command=self.source_list.yview)
        self.source_list.configure(yscrollcommand=scroll.set)
        self.source_list.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        ttk.Label(sources, textvariable=self.source_summary).pack(anchor="w", pady=4)
        row = ttk.Frame(sources)
        row.pack(fill="x")
        ttk.Button(row, text="刷新", command=lambda: self.refresh_sources(select_all=True)).pack(side="left")
        ttk.Button(row, text="全选", command=self.select_all).pack(side="left", padx=4)
        ttk.Button(row, text="清空选择", command=lambda: self.source_list.selection_clear(0, "end")).pack(side="left")
        ttk.Label(sources, text="在线源地址（可选，每行一个）").pack(anchor="w", pady=(8, 2))
        online_bar = ttk.Frame(sources)
        online_bar.pack(fill="x")
        self.online_text = tk.Text(online_bar, height=5, wrap="none", font=("Consolas", 9))
        self.online_text.pack(side="left", fill="x", expand=True)
        ttk.Button(online_bar, text="清空",
                   command=lambda: self.online_text.delete("1.0", "end")).pack(
                       side="right", padx=(4, 0))

        notebook = ttk.Notebook(options)
        notebook.pack(fill="both", expand=True)
        basic = ttk.Frame(notebook, padding=8)
        advanced = ttk.Frame(notebook, padding=8)
        notebook.add(basic, text="基本设置")
        notebook.add(advanced, text="高级设置")
        basic.columnconfigure(1, weight=1)
        ttk.Label(basic, text="死链处理").grid(row=0, column=0, sticky="w", pady=5)
        ttk.Combobox(basic, textvariable=self.delete_display, state="readonly",
                     values=list(self.delete_map)).grid(row=0, column=1, sticky="ew", pady=5)
        ttk.Label(basic, text="清晰度门槛").grid(row=1, column=0, sticky="w", pady=5)
        ttk.Combobox(basic, textvariable=self.height_display, state="readonly",
                     values=list(self.height_map)).grid(row=1, column=1, sticky="ew", pady=5)
        checks = (
            ("sort_speed", "按本机首包速度排序（快的在前）"),
            ("sort_height", "按实测清晰度排序（高清在前）"),
            ("first_source_probe", "校验每个频道首源能否出图"),
            ("lag_filter", "剔除测速失败或首包过慢的卡顿源"),
            ("clear_cache", "本次运行前清空旧缓存"),
            ("open_output", "完成后打开输出目录"),
        )
        for i, (key, text) in enumerate(checks, 2):
            ttk.Checkbutton(basic, text=text, variable=self.vars[key]).grid(
                row=i, column=0, columnspan=2, sticky="w", pady=4)
        ttk.Label(basic, text="卡顿阈值（秒）").grid(row=8, column=0, sticky="w", pady=5)
        ttk.Spinbox(basic, from_=0.1, to=60, increment=0.5,
                    textvariable=self.vars["lag_max_sec"], width=10).grid(
            row=8, column=1, sticky="w", pady=5)
        ttk.Label(basic, text="提示：本机网络下的严格剔除更符合电视实际播放。\n"
                              "组播 rtp/udp 源始终保留。", foreground="#596579",
                  wraplength=340, justify="left").grid(row=9, column=0, columnspan=2,
                                                       sticky="w", pady=(12, 4))

        advanced.columnconfigure(1, weight=1)
        fields = (
            ("测速单条超时（秒）", "speed_timeout"),
            ("测速并发数", "speed_workers"),
            ("测速总预算（秒）", "speed_budget_sec"),
            ("测速条数上限（-1 不限）", "speed_max_items"),
            ("死链单条超时（秒）", "validate_timeout"),
            ("死链探测并发数", "validate_workers"),
            ("死链探测预算（秒）", "validate_budget_sec"),
            ("清晰度单条超时（秒）", "probe_timeout"),
            ("清晰度探测并发数", "probe_workers"),
            ("清晰度探测预算（秒）", "probe_budget_sec"),
        )
        for row, (label, key) in enumerate(fields):
            ttk.Label(advanced, text=label).grid(row=row, column=0, sticky="w", pady=3)
            ttk.Entry(advanced, textvariable=self.vars[key], width=14).grid(
                row=row, column=1, sticky="w", pady=3)
        row = len(fields)
        ttk.Label(advanced, text="FFprobe 路径（可留空）").grid(row=row, column=0, sticky="w", pady=5)
        ffrow = ttk.Frame(advanced)
        ffrow.grid(row=row, column=1, sticky="ew", pady=5)
        ttk.Entry(ffrow, textvariable=self.vars["ffprobe_path"]).pack(side="left", fill="x", expand=True)
        ttk.Button(ffrow, text="浏览", command=self.browse_ffprobe).pack(side="left", padx=(4, 0))
        ttk.Label(advanced, text="留空时自动检测；Windows 缺少时会询问是否下载。",
                  foreground="#596579", wraplength=320).grid(row=row + 1, column=0,
                                                              columnspan=2, sticky="w")

        controls = ttk.Frame(outer)
        controls.pack(fill="x")
        self.start_button = ttk.Button(controls, text="开始测速", style="Start.TButton",
                                       command=self.start)
        self.start_button.pack(side="left")
        self.stop_button = ttk.Button(controls, text="停止", command=self.stop, state="disabled")
        self.stop_button.pack(side="left", padx=8)
        ttk.Button(controls, text="打开输出目录",
                   command=lambda: open_folder(self.vars["output_dir"].get())).pack(side="left")
        ttk.Button(controls, text="打开日志", command=self.open_log).pack(side="left", padx=8)
        ttk.Label(controls, textvariable=self.status).pack(side="left", padx=12)
        progress_row = ttk.Frame(outer)
        progress_row.pack(fill="x", pady=(8, 2))
        self.progress = ttk.Progressbar(progress_row, mode="determinate", maximum=100,
                                        value=0)
        self.progress.pack(side="left", fill="x", expand=True)
        self.progress_text = tk.StringVar(value="0%")
        ttk.Label(progress_row, textvariable=self.progress_text, width=5,
                  anchor="e", style="Sub.TLabel").pack(side="left", padx=(8, 0))
        self.time_text = tk.StringVar(value="")
        ttk.Label(progress_row, textvariable=self.time_text,
                  style="Sub.TLabel").pack(side="left", padx=(12, 0))
        ttk.Label(outer, textvariable=self.result_summary, foreground="#087f3b").pack(anchor="w")

        log_frame = ttk.LabelFrame(outer, text="运行日志", padding=6)
        log_frame.pack(fill="both", expand=True, pady=(6, 0))
        from tkinter.scrolledtext import ScrolledText
        self.log_text = ScrolledText(log_frame, height=12, wrap="word", state="disabled",
                                     font=("Consolas", 9), background="#101722",
                                     foreground="#d9e2ef", insertbackground="#d9e2ef")
        self.log_text.pack(fill="both", expand=True)

    def path_row(self, parent, row, label, variable, command):
        self.ttk.Label(parent, text=label, width=12).grid(row=row, column=0, sticky="w", pady=4)
        self.ttk.Entry(parent, textvariable=variable).grid(row=row, column=1, sticky="ew", padx=4)
        self.ttk.Button(parent, text="浏览…", command=command).grid(row=row, column=2)

    def browse_input(self):
        from tkinter import filedialog
        path = filedialog.askdirectory(title="选择存放测试源的目录",
                                       initialdir=self.vars["input_dir"].get() or str(Path.home()))
        if path:
            self.vars["input_dir"].set(path)
            self.refresh_sources(select_all=True)

    def browse_output(self):
        from tkinter import filedialog
        path = filedialog.askdirectory(title="选择产出文件保存目录",
                                       initialdir=self.vars["output_dir"].get() or str(Path.home()))
        if path:
            self.vars["output_dir"].set(path)
            self.refresh_sources(select_all=False)

    def browse_ffprobe(self):
        from tkinter import filedialog
        path = filedialog.askopenfilename(title="选择 ffprobe.exe",
                                          filetypes=[("FFprobe", "ffprobe.exe"), ("可执行文件", "*.exe")])
        if path:
            self.vars["ffprobe_path"].set(path)

    def refresh_sources(self, select_all=False):
        input_dir = self.vars["input_dir"].get().strip()
        previous = {self.source_files[i] for i in self.source_list.curselection()} \
            if hasattr(self, "source_list") else set()
        self.source_files = list_source_files(input_dir, self.vars["output_dir"].get().strip())
        self.listed_input = input_dir
        self.source_list.delete(0, "end")
        root = Path(input_dir).expanduser()
        for path in self.source_files:
            try:
                display = str(Path(path).relative_to(root))
            except ValueError:
                display = path
            self.source_list.insert("end", display)
        for i, path in enumerate(self.source_files):
            if select_all or not previous or path in previous:
                self.source_list.selection_set(i)
        self.source_summary.set(f"发现 {len(self.source_files)} 个源文件，已选择 "
                                f"{len(self.source_list.curselection())} 个")
        self.source_list.bind("<<ListboxSelect>>", self.on_source_selection)

    def on_source_selection(self, _event=None):
        self.source_summary.set(f"发现 {len(self.source_files)} 个源文件，已选择 "
                                f"{len(self.source_list.curselection())} 个")

    def select_all(self):
        self.source_list.selection_set(0, "end")
        self.on_source_selection()

    def collect_options(self):
        from tkinter import messagebox
        if self.listed_input != self.vars["input_dir"].get().strip():
            self.refresh_sources(select_all=True)
        cfg = default_options()
        for key, var in self.vars.items():
            cfg[key] = var.get().strip() if hasattr(var.get(), "strip") else var.get()
        numeric_float = ("lag_max_sec", "speed_timeout", "validate_timeout", "probe_timeout")
        numeric_int = ("speed_workers", "speed_budget_sec", "speed_max_items",
                       "validate_workers", "validate_budget_sec", "probe_workers",
                       "probe_budget_sec")
        try:
            for key in numeric_float:
                cfg[key] = float(cfg[key])
            for key in numeric_int:
                cfg[key] = int(cfg[key])
            cfg["delete_mode"] = self.delete_map[self.delete_display.get()]
            cfg["min_height"] = self.height_map[self.height_display.get()]
            cfg["sources"] = [self.source_files[i] for i in self.source_list.curselection()]
            cfg["online_sources"] = parse_online_urls(self.online_text.get("1.0", "end"))
            validate_options(cfg)
            Path(cfg["output_dir"]).mkdir(parents=True, exist_ok=True)
        except (ValueError, KeyError, OSError) as exc:
            messagebox.showerror("设置有误", str(exc))
            return None
        return cfg

    def start(self):
        from tkinter import messagebox
        if self.process:
            return
        cfg = self.collect_options()
        if not cfg:
            return
        needs_probe = cfg["min_height"] > 0 or cfg["sort_height"] or cfg["first_source_probe"]
        configured_ffprobe = cfg.get("ffprobe_path")
        if configured_ffprobe and not Path(configured_ffprobe).is_file():
            messagebox.showerror("FFprobe 不存在", "请重新选择有效的 ffprobe.exe，或清空路径使用自动检测。")
            return
        if needs_probe and not find_ffprobe(configured_ffprobe):
            if os.name == "nt":
                cfg["download_ffprobe"] = messagebox.askyesno(
                    "需要 FFprobe",
                    "实测清晰度和首源出图需要 FFprobe（约 80MB，仅首次下载）。\n"
                    "是否现在自动下载？\n\n选择“否”仍会处理源，但本次跳过抓流实测。")
            else:
                messagebox.showwarning("未找到 FFprobe", "本次将跳过抓流实测，清晰度门槛只按名称标签执行。")
        self.save_saved()
        output = Path(cfg["output_dir"])
        config_file = output / "run_config.json"
        config_file.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")
        if self.log_handle:
            try:
                self.log_handle.close()
            except OSError:
                pass
        self.log_file = output / "run.log"
        try:
            self.log_handle = open(self.log_file, "w", encoding="utf-8", buffering=1)
        except OSError as exc:
            messagebox.showerror("无法写日志", f"{self.log_file}\n{exc}")
            self.log_handle = None
            return
        self.log_text.configure(state="normal")
        self.log_text.delete("1.0", "end")
        self.log_text.configure(state="disabled")
        self.append_log(f"[启动] 工作进程即将开始，日志实时保存到 {self.log_file}")
        self.result_summary.set("")
        self.stopping = False
        self.kept_old = False
        command = [sys.executable]
        if not getattr(sys, "frozen", False):
            command.append(str(Path(__file__).resolve()))
        command += ["--worker", str(config_file)]
        creationflags = 0
        if os.name == "nt":
            creationflags = 0x00000008 | 0x08000000  # 新进程组 + 不显示黑色控制台
        env = os.environ.copy()
        env["PYTHONUNBUFFERED"] = "1"
        env["PYTHONIOENCODING"] = "utf-8"
        try:
            self.process = subprocess.Popen(
                command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, encoding="utf-8", errors="replace", bufsize=1,
                creationflags=creationflags, env=env)
        except OSError as exc:
            self.process = None
            messagebox.showerror("无法启动", str(exc))
            return
        threading.Thread(target=self.read_output, args=(self.process,), daemon=True).start()
        self.start_button.configure(state="disabled")
        self.stop_button.configure(state="normal")
        self.started_at = time.monotonic()
        self.finished_at = None
        self.phase = ""
        self.phase_started = time.monotonic()
        self.phase_done = 0
        self.phase_total = 0
        self.last_percent = 0.0
        self.progress.configure(value=0)
        self.progress_text.set("0%")
        self.time_text.set("已用 00:00 · 剩余时间估算中…")
        self.status.set("正在准备源文件…")

    def read_output(self, process):
        try:
            for line in process.stdout:
                self.events.put(("log", line.rstrip()))
        finally:
            code = process.wait()
            self.events.put(("done", code))

    def poll_events(self):
        try:
            while True:
                kind, value = self.events.get_nowait()
                if kind == "log":
                    self.append_log(value)
                elif kind == "done":
                    self.finish(value)
        except queue.Empty:
            pass
        self.update_clock()
        self.root.after(100, self.poll_events)

    def on_progress(self, phase, done, total):
        low, high, title = PROGRESS_PHASES.get(
            phase, (self.last_percent, 100, phase))
        if phase != self.phase:
            self.phase = phase
            self.phase_started = time.monotonic()
        self.phase_done = done
        self.phase_total = total
        fraction = done / total if total > 0 else 1.0
        percent = low + (high - low) * min(1.0, max(0.0, fraction))
        self.last_percent = max(self.last_percent, percent)
        self.progress.configure(value=self.last_percent)
        self.progress_text.set(f"{self.last_percent:.0f}%")
        if total > 1:
            self.status.set(f"正在{title} {done}/{total}")
        else:
            self.status.set(f"正在{title}…")

    def update_clock(self):
        if self.started_at is None:
            return
        now = self.finished_at or time.monotonic()
        elapsed = now - self.started_at
        if self.finished_at is not None:
            self.time_text.set(f"总用时 {format_duration(elapsed)}")
            return
        estimates = []
        # 当前阶段按实测速率估算，比整体百分比更贴合测速这类长阶段。
        if self.phase_total > 1 and self.phase_done >= 3:
            phase_elapsed = now - self.phase_started
            if phase_elapsed >= 1:
                estimates.append(phase_elapsed / self.phase_done *
                                 (self.phase_total - self.phase_done))
        if self.last_percent >= 2:
            estimates.append(elapsed * (100 - self.last_percent) / self.last_percent)
        if estimates:
            self.time_text.set(f"已用 {format_duration(elapsed)} · "
                               f"剩余约 {format_duration(max(estimates))}")
        else:
            self.time_text.set(f"已用 {format_duration(elapsed)} · 剩余时间估算中…")

    def append_log(self, line):
        if line.startswith("[PROGRESS] "):
            parts = line.split()
            if len(parts) >= 4:
                try:
                    self.on_progress(parts[1], int(parts[2]), int(parts[3]))
                except ValueError:
                    pass
            return
        if "保留旧 tv.txt" in line:
            self.kept_old = True
        if self.log_handle:
            try:
                self.log_handle.write(line + "\n")
                self.log_handle.flush()
            except (OSError, ValueError):
                pass
        self.log_text.configure(state="normal")
        self.log_text.insert("end", line + "\n")
        if int(self.log_text.index("end-1c").split(".")[0]) > 6000:
            self.log_text.delete("1.0", "1001.0")
        self.log_text.see("end")
        self.log_text.configure(state="disabled")

    def open_log(self):
        from tkinter import messagebox
        path = self.log_file or Path(self.vars["output_dir"].get()) / "run.log"
        if not path.exists():
            messagebox.showinfo("日志尚未生成", f"开始测速后会实时写入：\n{path}")
            return
        try:
            open_file(path)
        except OSError as exc:
            messagebox.showerror("无法打开日志", f"{path}\n{exc}")

    def finish(self, code):
        from tkinter import messagebox
        self.append_log(f"[进程] 工作进程退出码：{code}")
        self.process = None
        self.finished_at = time.monotonic()
        self.start_button.configure(state="normal")
        self.stop_button.configure(state="disabled")
        if code == 0 and not self.stopping:
            self.last_percent = 100.0
            self.progress.configure(value=100)
            self.progress_text.set("100%")
        self.update_clock()
        if self.stopping:
            self.status.set("已停止，日志和缓存已保留")
            return
        output = Path(self.vars["output_dir"].get())
        log_path = self.log_file or output / "run.log"
        result = stat_result(output / "TV.txt") if code == 0 else None
        if code == 0 and result and result["total"]:
            self.status.set("处理完成")
            self.result_summary.set(f"已产出 {result['groups']} 个分组、{result['total']} 条源：TV.txt + TV.m3u")
            if self.kept_old:
                self.status.set("上游源全部抓取失败，已保留上次产物")
                self.result_summary.set(f"未更新：上游源全部抓取失败，沿用上次 {result['groups']} 个分组、"
                                        f"{result['total']} 条源（详见日志）")
            if self.vars["open_output"].get():
                try:
                    open_folder(output)
                except OSError:
                    pass
        else:
            self.status.set(f"运行失败（退出码 {code}），日志已保存")
            try:
                lines = log_path.read_text(encoding="utf-8", errors="replace").splitlines()
                tail = "\n".join(lines[-8:]) or "（工作进程没有输出日志）"
            except OSError:
                tail = "（日志文件读取失败）"
            if code == -1:
                hint = "可能存在内存不足，已自动限制并发并使用有界任务队列。"
            elif "无可用上游源" in tail or "0/" in tail:
                hint = ("在线源全部下载失败（程序已自动重试并尝试 GitHub 镜像加速）。\n"
                        "请检查本机网络或系统代理是否可用，或改用本地源文件。")
            else:
                hint = "请根据最后日志定位原因。"
            messagebox.showerror(
                "处理失败",
                f"处理进程退出码：{code}\n{hint}\n\n日志文件：{log_path}\n\n最后日志：\n{tail}")

    def stop(self):
        if not self.process:
            return
        self.stopping = True
        self.status.set("正在停止…")
        process = self.process
        try:
            if os.name == "nt":
                subprocess.run(["taskkill", "/F", "/T", "/PID", str(process.pid)],
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            else:
                process.terminate()
        except OSError:
            pass

    def on_close(self):
        from tkinter import messagebox
        if self.process and not messagebox.askyesno("正在运行", "测速仍在进行，确定停止并退出吗？"):
            return
        self.save_saved()
        if self.process:
            self.stop()
            time.sleep(0.2)
        if self.log_handle:
            try:
                self.log_handle.close()
            except OSError:
                pass
            self.log_handle = None
        self.root.destroy()


def main():
    configure_output()
    parser = argparse.ArgumentParser(description=APP_NAME)
    parser.add_argument("--worker", metavar="CONFIG", help="按 JSON 配置执行处理（图形界面内部使用）")
    parser.add_argument("--self-test", action="store_true", help="运行无网络冒烟测试")
    parser.add_argument("--version", action="version", version=APP_VERSION)
    args = parser.parse_args()
    if args.worker:
        try:
            cfg = json.loads(Path(args.worker).read_text(encoding="utf-8"))
            run_pipeline(cfg)
        except MemoryError:
            print("[错误] 内存不足。请降低高级设置中的并发数，或分批处理源文件。", file=sys.stderr, flush=True)
            return 2
        except Exception as exc:
            print(f"[错误] {exc}", file=sys.stderr, flush=True)
            return 1
        return 0
    if args.self_test:
        self_test()
        return 0

    import tkinter as tk
    root = tk.Tk()
    try:
        from ctypes import windll
        windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass
    DesktopApp(root)
    root.mainloop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
