#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
把 sub.lytvs.top 的采集脚本「镜像」到本地/仓库，并把站点自身域名改成中转形态。

为什么要改写而不是只改 ext：
  实测 32 个 .py，只有 5x5x18 那一族用 self.defaultDomains（读 ext 的 domain）；
  其余用模块级 DEFAULT_HOST / HOST / SITE / siteUrl 等常量，**根本不读 ext**。
  所以对多数站点，唯一可靠的办法是把脚本里的域名常量替换掉。

改写规则（很窄，避免误伤）：
  只替换 parts/*.json 里登记过的「站点自身域名」，把这些 URL 前缀换成
      https://tvboxsaber.dpdns.org/https://<原域名>
  播放 CDN、图片 CDN 一律不动。

用法：
    python mirror_py.py            # 处理 parts 里已有的站点
    python mirror_py.py --check    # 只打印会替换哪些 host，不写文件
"""
import argparse
import glob
import json
import os
import sys
import urllib.parse

try:
    import requests
    import urllib3
    urllib3.disable_warnings()
except ImportError:
    sys.exit("需要 requests")

HERE = os.path.dirname(os.path.abspath(__file__))
PARTS = os.path.join(HERE, "parts")
OUT_PY = os.path.join(HERE, "py")
OUT_CFG = os.path.join(HERE, "butterfly.json")
SRC = r"C:\Users\saber\Desktop\TVBOX.txt"

RELAY = "https://tvboxsaber.dpdns.org"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36")

# 这些 host 是「站点自身」，替换；其余一律不动
SKIP_HOSTS = {
    "t.me", "telegram.org", "dummyimage.com", "www.w3.org", "googletagmanager.com",
}


def load_parts():
    rows = {}
    for fp in sorted(glob.glob(os.path.join(PARTS, "*.json"))):
        with open(fp, encoding="utf-8") as f:
            for r in json.load(f):
                key = r.get("key")
                if not key:
                    continue
                hosts = set()
                for field in ("defaultDomains", "siteHosts", "domains", "publishUrls"):
                    for u in (r.get(field) or []):
                        if not isinstance(u, str):
                            continue
                        u = u.strip()
                        if u.startswith("http"):
                            hosts.add(u)
                        elif "." in u:
                            hosts.add("https://" + u)
                rows[key] = {"hosts": sorted(hosts), "py": r.get("py"), "raw": r}
    return rows


def normalize(u):
    """取 scheme://host[:port]，去掉路径。"""
    p = urllib.parse.urlparse(u if "://" in u else "https://" + u)
    if not p.netloc:
        return None
    host = p.netloc
    if host.split(":")[0] in SKIP_HOSTS:
        return None
    return "%s://%s" % (p.scheme, host)


def rewrite(src, hosts):
    """把每个 host 的 https/http 前缀替换为中转前缀。长的先替换，避免前缀互相吃掉。"""
    hits = {}
    for h in sorted(hosts, key=len, reverse=True):
        n = normalize(h)
        if not n:
            continue
        bare = n.split("://", 1)[1]
        count = 0
        for scheme in ("https", "http"):
            needle = scheme + "://" + bare
            if needle in src:
                count += src.count(needle)
                src = src.replace(needle, RELAY + "/" + "https://" + bare)
        if count:
            hits[n] = count
    return src, hits


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()

    parts = load_parts()
    if not parts:
        sys.exit("parts/ 里没有数据，先跑采集")

    os.makedirs(OUT_PY, exist_ok=True)
    with open(SRC, encoding="utf-8-sig") as f:
        cfg = json.load(f)

    done, skipped = [], []
    for key, info in parts.items():
        url = info.get("py")
        if not url:
            skipped.append((key, "no py url"))
            continue
        try:
            r = requests.get(url, headers={"User-Agent": UA}, timeout=20, verify=False)
        except Exception as e:
            skipped.append((key, "fetch %s" % type(e).__name__))
            continue
        if r.status_code != 200 or "class Spider" not in r.text:
            skipped.append((key, "py %s" % r.status_code))
            continue

        new, hits = rewrite(r.text, info["hosts"])
        if args.check:
            print("%-22s %s" % (key, hits))
            continue

        fn = urllib.parse.quote(key, safe="") + ".py"
        with open(os.path.join(OUT_PY, fn), "w", encoding="utf-8") as f:
            f.write(new)
        done.append((key, fn, len(hits)))

        # 配置里的 api 指向仓库里的镜像文件
        for s in cfg.get("sites", []):
            if s.get("key") == key:
                s["api"] = ("https://fastly.jsdelivr.net/gh/saber1008611/tvbox_config"
                            "@main/py/" + fn)
                s["ext"] = ""

    if args.check:
        return

    with open(OUT_CFG, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)

    print("\n镜像 %d 个，跳过 %d 个 → %s" % (len(done), len(skipped), OUT_PY))
    for k, fn, n in done:
        print("  %-22s %-28s host替换=%d" % (k, fn, n))
    for k, why in skipped:
        print("  SKIP %-22s %s" % (k, why))


if __name__ == "__main__":
    main()
