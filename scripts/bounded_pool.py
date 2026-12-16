#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""有界线程池：只保留少量待执行任务，避免大源列表一次性创建全部 Future。"""
import concurrent.futures as futures


def run_bounded(items, func, workers, on_result, label=""):
    """逐项执行并回调 on_result(item, result)。

    队列最多保留 workers*2 个任务；回调返回 False 时停止接收新任务。
    已开始的少量任务由线程池按原有超时收尾，不会无限等待。
    label 非空时按约 1% 的粒度打印 `[PROGRESS] 标签 已完成 总数`，
    供桌面工具解析成进度百分比与剩余时间。
    返回 (已完成条数, 是否提前停止)。
    """
    workers = max(1, int(workers))
    total = len(items) if hasattr(items, "__len__") else 0
    iterator = iter(items)
    executor = futures.ThreadPoolExecutor(max_workers=workers)
    pending = {}
    stopped = False
    completed = 0

    def report():
        if not label or total <= 0:
            return
        step = max(1, total // 100)
        if completed % step == 0 or completed == total:
            print(f"[PROGRESS] {label} {completed} {total}", flush=True)

    if label and total > 0:
        print(f"[PROGRESS] {label} 0 {total}", flush=True)

    def fill():
        while not stopped and len(pending) < workers * 2:
            try:
                item = next(iterator)
            except StopIteration:
                return
            pending[executor.submit(func, item)] = item

    fill()
    try:
        while pending:
            done, _ = futures.wait(tuple(pending), return_when=futures.FIRST_COMPLETED)
            for future in done:
                item = pending.pop(future)
                try:
                    result = future.result()
                except Exception as exc:
                    result = exc
                completed += 1
                report()
                if on_result(item, result) is False:
                    stopped = True
                if stopped:
                    for waiting in pending:
                        waiting.cancel()
                    break
                fill()
    finally:
        for waiting in pending:
            waiting.cancel()
        executor.shutdown(wait=False, cancel_futures=True)
    return completed, stopped
