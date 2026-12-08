#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""追踪蜘蛛内部真实发出的 HTTP 请求（url / 状态码 / 长度 / 是否含关键标记）。"""

import importlib.util
import io
import os
import sys
import urllib.request

sys.path.insert(0, r"G:\code\tvbox\bf\stub")
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

PY_DIR = r"G:\code\tvbox\myrepo\repo\py"
LOG = []

if os.environ.get("BF_NO_REQUESTS") == "1":

    class _BlockRequests(object):
        def find_spec(self, name, path=None, target=None):
            if name == "requests" or name.startswith("requests."):
                raise ImportError("blocked for test")
            return None

    sys.meta_path.insert(0, _BlockRequests())
    print("[test mode] requests blocked")


class _Cap(object):
    def __init__(self, resp, url):
        self._resp = resp
        self.url = url
        self.status = getattr(resp, "status", None) or resp.getcode()
        self._body = None

    def read(self, *a):
        self._body = self._resp.read(*a)
        LOG.append((self.url, self.status, len(self._body), self._body[:400]))
        return self._body

    def __getattr__(self, name):
        return getattr(self._resp, name)

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return self._resp.__exit__(*a)


_orig = urllib.request.urlopen


def _patched(req, *a, **kw):
    url = req.full_url if hasattr(req, "full_url") else str(req)
    try:
        r = _orig(req, *a, **kw)
        return _Cap(r, url)
    except Exception as exc:
        LOG.append((url, getattr(exc, "code", -1), 0, str(exc).encode()))
        raise


urllib.request.urlopen = _patched


def load(name):
    path = os.path.join(PY_DIR, name + ".py")
    spec = importlib.util.spec_from_file_location("sp_" + name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def run(name, cls_id, page="1"):
    LOG.clear()
    mod = load(name)
    sp = mod.Spider()
    sp.init({})
    home = sp.homeContent(False) or {}
    classes = home.get("class") or []
    print("=" * 60)
    print(name, "| classes:", [(c["type_id"], c["type_name"]) for c in classes][:6])
    cls_id = cls_id or (classes[0]["type_id"] if classes else "1")
    res = sp.categoryContent(cls_id, page, False, {})
    print("categoryContent(%r) -> %d items" % (cls_id, len(res.get("list", []))))
    for u, code, ln, head in LOG:
        flag = ""
        for mark in (b"<li", b'class="', b"video", b"m3u8", b"item"):
            if mark in head:
                flag += " " + mark.decode()
        print("  HTTP %-4s len=%-7d %s %s" % (code, ln, u[:130], flag))
    if not res.get("list"):
        for u, code, ln, head in LOG:
            if ln:
                txt = head.decode("utf-8", "ignore")
                print("  --- head of %s ---" % u[:80])
                print("  " + txt[:300].replace("\n", " "))
                break


if __name__ == "__main__":
    args = sys.argv[1:]
    name = args[0]
    cls_id = args[1] if len(args) > 1 and args[1] != "-" else None
    run(name, cls_id)
