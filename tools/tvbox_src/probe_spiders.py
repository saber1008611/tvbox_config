#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""在本地真跑 TVBox 的 Python 蜘蛛，逐个站点报告：能不能出分类、列表、详情、播放地址。

用法：
    python probe_spiders.py            # 全部
    python probe_spiders.py dushe 5x5x18
"""

import importlib.util
import os
import sys
import time
import traceback
import urllib.parse

PY_DIR = r"G:\code\tvbox\myrepo\repo\py"

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

# 模拟 TVBox 引擎没有 requests 的情况：BF_NO_REQUESTS=1
if os.environ.get("BF_NO_REQUESTS") == "1":

    class _BlockRequests(object):
        def find_module(self, name, path=None):
            return None

        def find_spec(self, name, path=None, target=None):
            if name == "requests" or name.startswith("requests."):
                raise ImportError("blocked for test")
            return None

    sys.meta_path.insert(0, _BlockRequests())
    print("[test mode] requests is blocked")

# 与配置里的 ext 保持一致
EXT = {
    "5x5x18": '{"domain":"https://www.8lk5cso.vip"}',
}


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def brief(text, n=60):
    if text is None:
        return ""
    s = str(text).replace("\n", " ").strip()
    return s[:n]


def main():
    names = sys.argv[1:]
    files = sorted(f for f in os.listdir(PY_DIR) if f.endswith(".py"))
    if names:
        files = [f for f in files if any(n in f for n in names)]

    for fn in files:
        stem = fn[:-3]
        path = os.path.join(PY_DIR, fn)
        t0 = time.time()
        print("\n===== %s =====" % stem, flush=True)
        try:
            mod = load(path, "sp_" + stem)
            cls = getattr(mod, "Spider", None)
            if cls is None:
                print("  NO Spider class", flush=True)
                continue
            sp = cls()
            ext = EXT.get(stem, "")
            sp.init(ext)

            r = sp.homeContent(False)
            classes = (r or {}).get("class") or []
            print(
                "  home: %d classes  %s"
                % (
                    len(classes),
                    ", ".join(
                        "%s=%s" % (c.get("type_name"), c.get("type_id")) for c in classes[:4]
                    ),
                ),
                flush=True,
            )
            if not classes:
                print("  -> 没有分类，停止", flush=True)
                continue

            tid = classes[0].get("type_id")
            lst = sp.categoryContent(tid, "1", False, {})
            items = (lst or {}).get("list") or []
            print("  list[%s]: %d items in %.1fs" % (tid, len(items), time.time() - t0), flush=True)
            if not items:
                print("  -> 列表为空，停止", flush=True)
                continue

            it = items[0]
            print(
                "  first: id=%s name=%s"
                % (brief(it.get("vod_id"), 30), brief(it.get("vod_name"), 40)),
                flush=True,
            )
            pic = it.get("vod_pic") or ""
            print("  pic: %s" % brief(pic, 90), flush=True)

            d = sp.detailContent([it.get("vod_id")])
            v = ((d or {}).get("list") or [{}])[0]
            play = v.get("vod_play_url") or ""
            print(
                "  detail: name=%s play=%s" % (brief(v.get("vod_name"), 30), brief(play, 110)),
                flush=True,
            )

            first_url = ""
            if "$" in play:
                first_url = play.split("#")[0].split("$")[-1]
            if first_url:
                pc = sp.playerContent(v.get("vod_play_from") or "", first_url, [])
                print(
                    "  player: parse=%s url=%s"
                    % ((pc or {}).get("parse"), brief((pc or {}).get("url"), 100)),
                    flush=True,
                )
            print("  total %.1fs" % (time.time() - t0), flush=True)
        except Exception as exc:
            print("  EXC %s: %s" % (type(exc).__name__, brief(exc, 160)), flush=True)
            tb = traceback.format_exc().strip().splitlines()
            if tb:
                print("      at %s" % brief(tb[-3] if len(tb) >= 3 else tb[-1], 140), flush=True)


if __name__ == "__main__":
    main()
