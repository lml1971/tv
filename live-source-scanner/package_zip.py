# -*- coding: utf-8 -*-
"""把 dist/茂哥盲猜.exe 打包成 ZIP，保留中文文件名且跨平台解压不乱码。"""

import os
import shutil
import time
import zipfile

ROOT = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(ROOT, "dist", "茂哥盲猜.exe")
OUT = os.path.join(ROOT, "dist", "MaogeGuess-windows-x64.zip")
NAME = "茂哥盲猜.exe"


def main():
    if not os.path.isfile(SRC):
        raise SystemExit("找不到打包产物：%s" % SRC)

    info = zipfile.ZipInfo(NAME)
    # 标记为 Unix 来源，部分 unzip 版本对 MS-DOS 来源会按 OEM 代码页解码，
    # 即使 ZIP 已带 UTF-8 标志也会显示乱码。
    info.create_system = 3
    info.compress_type = zipfile.ZIP_DEFLATED
    info.external_attr = 0o100644 << 16
    info.date_time = time.localtime()[:6]

    with zipfile.ZipFile(OUT, "w") as archive:
        with archive.open(info, "w") as dst, open(SRC, "rb") as src:
            shutil.copyfileobj(src, dst)
    print("packed", OUT)


if __name__ == "__main__":
    main()
