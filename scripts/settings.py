#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""settings.py —— 读取仓库根目录 settings.txt 里的开关。

设计目的：
    工作流跑在海外服务器上，「细测速」「深度判死」这类依赖网络的判断对国内
    用户并不可靠。把这类开关集中放进 settings.txt（每行都有中文注释），
    改文件 → 提交 → 下次运行生效，不用碰代码。

规则：
    · 格式为「键=值  # 注释」，只认「前面是空白（或行首）」的 # 作注释；
    · 文件里的值优先于工作流 env（避免两处配置打架）；
    · 文件不存在 / 某行写错，只是该键不生效，不影响聚合；
    · 各脚本在读取 env 之前必须先 import settings（模块首行已 import）。
"""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILE = os.environ.get("SETTINGS_FILE") or os.path.join(ROOT, "settings.txt")

VALUES = {}


def _strip_inline_comment(line: str) -> str:
    """去掉「空白后的 #」起的行内注释，保留值里可能出现的 #。"""
    for i, ch in enumerate(line):
        if ch == "#" and (i == 0 or line[i - 1].isspace()):
            return line[:i]
    return line


def _parse(path: str) -> dict:
    out = {}
    try:
        with open(path, "r", encoding="utf-8") as f:
            lines = f.read().splitlines()
    except OSError:
        return out
    for raw in lines:
        line = _strip_inline_comment(raw).strip().lstrip("\ufeff")
        if not line or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key, value = key.strip(), value.strip().strip('"').strip("'")
        if key:
            out[key] = value
    return out


def apply(path: str = None):
    """把 settings.txt 的键值写进 os.environ（覆盖同名 env）。"""
    values = _parse(path or FILE)
    VALUES.update(values)
    for key, value in values.items():
        os.environ[key] = value
    return values


def get(key: str, default: str = "") -> str:
    value = os.environ.get(key)
    return default if value is None or value == "" else value


def flag(key: str, default: bool = False) -> bool:
    value = os.environ.get(key)
    if value is None or value == "":
        return default
    return value.strip().lower() in ("1", "true", "yes", "on")


apply()
