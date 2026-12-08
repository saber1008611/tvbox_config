#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""深挖：1) 封面图能不能取到  2) 5x5x 详情页为什么没有播放地址  3) 51黑料哪些分类有数据"""

import importlib.util
import os
import re
import ssl
import sys
import time
import urllib.request

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

PY_DIR = r"G:\code\tvbox\myrepo\repo\py"
UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36"
)
CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE


def fetch(url, referer="", timeout=15):
    hdr = {"User-Agent": UA}
    if referer:
        hdr["Referer"] = referer
    req = urllib.request.Request(url, headers=hdr)
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=CTX) as r:
            return r.getcode(), r.read(), r.headers.get("Content-Type", "")
    except Exception as e:
        return -1, str(e).encode(), ""


def load(stem):
    path = os.path.join(PY_DIR, stem + ".py")
    spec = importlib.util.spec_from_file_location("sp_" + stem, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


print("### 1) 封面图可达性")
PICS = [
    "https://jhfduadgiyhas.com:1443/p2/db872d59d03b4ac60c5a3a8221ef31bc/cover.webp",
]
for u in PICS:
    code, body, ctype = fetch(u)
    print("  %s -> %s len=%d type=%s" % (u[:70], code, len(body), ctype))

print("\n### 2) 5x5x 详情页")
mod = load("5x5x18")
sp = mod.Spider()
sp.init('{"domain":"https://www.8lk5cso.vip"}')
base = getattr(sp, "siteUrl", "")
print("  siteUrl =", base)
code, body, ctype = fetch(base + "/vd/24420/", referer=base + "/")
text = body.decode("utf-8", "ignore")
print("  detail http=%s len=%d" % (code, len(text)))
for pat in ["data-m3u8", "data-mp4", "m3u8", ".mp4", "player", "iframe", "source"]:
    print("    contains %-12s %s" % (pat, pat in text))
m = re.findall(r'data-[a-z0-9]+=["\']([^"\']{8,140})["\']', text, re.I)
print("  data-* attrs:", m[:8])
m2 = re.findall(r'["\'](https?://[^"\']+\.(?:m3u8|mp4)[^"\']*)["\']', text, re.I)
print("  media urls:", m2[:5])

print("\n### 3) 51黑料 各分类条数")
mod2 = load("51heiliao")
sp2 = mod2.Spider()
sp2.init("")
home = sp2.homeContent(False)
for c in home.get("class", []):
    tid = c.get("type_id")
    try:
        r = sp2.categoryContent(tid, "1", False, {})
        n = len((r or {}).get("list") or [])
    except Exception as e:
        n = "EXC:%s" % type(e).__name__
    print("  %-28s %-14s %s" % (c.get("type_name"), tid, n))
