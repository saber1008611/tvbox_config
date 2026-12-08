#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""给每个蜘蛛加「直连失败 → 走自建中转」的兜底。

思路：不碰任何解析逻辑，只在 Spider 的取页面方法外面套一层：
先按原样直连，结果为空/非 200 时，把同一个绝对 URL 前缀到
https://tvboxsaber.dpdns.org/ 再取一次。

这样被墙的页面域名能取到，而播放地址仍然是 CDN 直连（不经中转，不卡）。
"""

import io
import os

PY_DIR = r"G:\code\tvbox\myrepo\repo\py"
MARK = "# --- bf relay fallback ---"

TARGETS = {
    "5x5x18.py": ["_fetch"],
    "51heiliao.py": ["_fetch"],
    "avxingqiu.py": ["_fetch"],
    "cartoon18.py": ["_fetch"],
    "dushe.py": ["_fetch"],
    "ixxx.py": ["_fetch"],
    "lubo.py": ["_fetch"],
    "qimao.py": ["_fetch"],
    "taolu.py": ["_http"],
    "xanimu.py": ["_get", "_fetch_text"],
    "yinghua.py": ["_fetch"],
}

TEMPLATE = """
# --- bf relay fallback ---
_BF_RELAY = "https://tvboxsaber.dpdns.org/"


def _bf_usable(res):
    if res is None:
        return False
    if isinstance(res, tuple):
        if len(res) == 2 and isinstance(res[0], int):
            try:
                return res[0] == 200 and bool(str(res[1]).strip())
            except Exception:
                return False
        return bool(res)
    if isinstance(res, str):
        return bool(res.strip())
    if isinstance(res, (bytes, bytearray)):
        return len(res) > 0
    code = getattr(res, "status_code", None)
    if code is not None:
        try:
            return int(code) == 200
        except Exception:
            return True
    return bool(res)


def _bf_wrap(name):
    orig = getattr(Spider, name, None)
    if not callable(orig):
        return

    def wrapper(self, url, *args, **kwargs):
        method = str(kwargs.get("method") or "GET").upper()
        res = orig(self, url, *args, **kwargs)
        if method != "GET" or _bf_usable(res):
            return res
        if not isinstance(url, str) or not url.startswith("http") or _BF_RELAY in url:
            return res
        try:
            alt = orig(self, _BF_RELAY + url, *args, **kwargs)
        except Exception:
            return res
        return alt if _bf_usable(alt) else res

    wrapper.__name__ = getattr(orig, "__name__", name)
    wrapper.__doc__ = getattr(orig, "__doc__", None)
    setattr(Spider, name, wrapper)


for _bf_name in {names!r}:
    _bf_wrap(_bf_name)
# --- end bf relay fallback ---
"""


def main():
    for name, methods in TARGETS.items():
        path = os.path.join(PY_DIR, name)
        with io.open(path, "r", encoding="utf-8") as f:
            text = f.read()
        if MARK in text:
            print("%-16s already patched" % name)
            continue
        block = TEMPLATE.format(names=tuple(methods))
        text = text.rstrip("\n") + "\n" + block
        with io.open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        print("%-16s patched %s" % (name, ",".join(methods)))


if __name__ == "__main__":
    main()
