# -*- coding: utf-8 -*-
"""OCR 识别未知频道名：ffmpeg 抓一帧，读左上/右上角台标。"""

import io
import os
import shutil
import subprocess
import sys
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed

from . import names, pipeline

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
)

_ENGINE = None
_ENGINE_LOCK = threading.Lock()
_INFER_LOCK = threading.Lock()


def available():
    """返回 (是否可用, 不可用原因)。"""
    if not _ffmpeg_path():
        return False, "未找到 ffmpeg"
    try:
        import numpy  # noqa: F401
        import PIL  # noqa: F401
        import rapidocr_onnxruntime  # noqa: F401
    except Exception as exc:  # noqa: BLE001
        return False, "OCR 组件未安装：%s" % exc
    return True, ""


def _ffmpeg_path():
    try:
        import imageio_ffmpeg
        path = imageio_ffmpeg.get_ffmpeg_exe()
        if path and os.path.isfile(path):
            return path
    except Exception:  # noqa: BLE001
        pass
    return shutil.which("ffmpeg")


def _engine():
    global _ENGINE
    with _ENGINE_LOCK:
        if _ENGINE is None:
            from rapidocr_onnxruntime import RapidOCR
            _ENGINE = RapidOCR()
    return _ENGINE


def _creationflags():
    if sys.platform == "win32":
        return 0x08000000  # CREATE_NO_WINDOW
    return 0


def capture_frame(url, timeout=20.0):
    ffmpeg = _ffmpeg_path()
    if not ffmpeg:
        raise RuntimeError("未找到 ffmpeg")
    base = [
        ffmpeg, "-hide_banner", "-loglevel", "error", "-nostdin",
        "-user_agent", USER_AGENT,
        "-rw_timeout", str(int(timeout * 1000000)),
    ]
    attempts = (["-ss", "1", "-i", url], ["-i", url])
    last_error = ""
    for input_args in attempts:
        cmd = base + input_args + [
            "-frames:v", "1", "-vf", "scale=1280:-1",
            "-f", "image2pipe", "-vcodec", "png", "pipe:1",
        ]
        try:
            proc = subprocess.run(
                cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                timeout=timeout + 5, creationflags=_creationflags())
        except subprocess.TimeoutExpired:
            last_error = "抓帧超时"
            continue
        if proc.returncode == 0 and proc.stdout:
            from PIL import Image
            return Image.open(io.BytesIO(proc.stdout)).convert("RGB")
        last_error = (proc.stderr or b"").decode("utf-8", "ignore")[-200:]
    raise RuntimeError(last_error or "抓帧失败")


def _ocr_image(image):
    from PIL import Image  # noqa: F401 - 确保 PyInstaller 收集
    import numpy as np

    width, height = image.size
    crop = image.crop((0, 0, width, int(height * 0.32)))
    if crop.width < 800:
        crop = crop.resize((crop.width * 2, crop.height * 2))
    engine = _engine()
    with _INFER_LOCK:
        result, _elapse = engine(np.array(crop))

    lines = []
    for item in result or []:
        try:
            text = item[1]
            score = float(item[2])
        except (IndexError, TypeError, ValueError):
            continue
        if text and score >= 0.25:
            lines.append(text)
    return names.recognize_ocr(lines)


def enrich_report(report, limit=20, on_progress=None, stop_event=None):
    """识别 report 里 "频道 N" 的台标，原地更新名字，返回成功数量。"""
    report.ocr_count = 0
    report.ocr_error = ""
    if limit <= 0:
        return 0
    unknown = [ch for ch in report.alive if ch.name.startswith("频道 ")]
    if not unknown:
        return 0
    usable, reason = available()
    if not usable:
        report.ocr_error = reason
        return 0
    unknown = unknown[:limit]
    total = len(unknown)
    if on_progress:
        on_progress(0, total, "OCR 识别")

    done = 0
    errors = []

    def work(channel):
        try:
            return channel, _ocr_image(capture_frame(channel.url))
        except Exception as exc:  # noqa: BLE001 - 单个频道失败不影响其它
            return channel, ("__error__", str(exc))

    pool = ThreadPoolExecutor(max_workers=3)
    try:
        futures = [pool.submit(work, channel) for channel in unknown]
        for future in as_completed(futures):
            if stop_event is not None and stop_event.is_set():
                for item in futures:
                    item.cancel()
                break
            channel, result = future.result()
            done += 1
            if isinstance(result, tuple) and result and result[0] == "__error__":
                errors.append(result[1])
            elif result:
                channel.name, channel.group = result
                report.ocr_count += 1
            if on_progress:
                on_progress(done, total, "OCR 识别")
    finally:
        pool.shutdown(wait=False, cancel_futures=True)

    if report.ocr_count:
        pipeline.sort_channels(report.channels)
    elif errors:
        report.ocr_error = errors[-1][:120]
    return report.ocr_count
