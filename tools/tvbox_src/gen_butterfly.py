#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
蝴蝶影视（TVBOX.txt）移植器 —— 把 127 个 type:3 采集站的域名改成「可直连」的形态。

背景（实测）：
  · 采集脚本本体 https://sub.lytvs.top/pydl/<key>.py?tk=... 直连 200，可用
  · 脚本里写死的 defaultDomains（如 https://www.grko8wh.vip）在本机直连失败
  · 同一个域名经 CF Worker（https://tvboxsaber.dpdns.org/<fullURL>）返回 200
  · 播放地址所在的 CDN（如 xiahduashujkh966.com）直连就是 200

所以只改一处：给每个站点的 ext 塞 {"domain": "<可用基址>"}。
Python spider 的 _check_drift_domain() 会优先读 options["domain"]，
之后所有相对路径都拼在这个基址上 —— 脚本的解析逻辑一行都不用动。

用法：
    python gen_butterfly.py            # 全量
    python gen_butterfly.py --limit 8  # 只处理前 8 个（试跑）
"""

import argparse
import json
import os
import re
import sys
import urllib.parse

try:
    import requests
    import urllib3

    urllib3.disable_warnings()
except ImportError:
    sys.exit("需要 requests：pip install requests")

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = r"C:\Users\saber\Desktop\TVBOX.txt"
KEYS_FILE = os.path.join(HERE, "keys.txt")
PARTS_DIR = os.path.join(HERE, "parts")
OUT = os.path.join(HERE, "butterfly.json")
REPORT = os.path.join(HERE, "probe_report.json")

RELAY = "https://tvboxsaber.dpdns.org"
PY_BASE = "https://sub.lytvs.top/pydl/"
PY_TK = "?tk=tk_7ffd681f"
UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36"
)

DOMAIN_RE = re.compile(r'"(https?://[^"\s]+)"')


def load_keys():
    with open(KEYS_FILE, encoding="utf-8") as f:
        return [ln.strip() for ln in f if ln.strip()]


def py_url(key):
    return PY_BASE + urllib.parse.quote(key, safe="") + ".py" + PY_TK


def fetch(url, timeout=15):
    try:
        r = requests.get(url, headers={"User-Agent": UA}, timeout=timeout, verify=False)
        return r.status_code, r.text
    except Exception as e:
        return 0, "ERR:%s" % type(e).__name__


def parse_domains(src):
    """从 spider 源码里取 defaultDomains / publishUrls 两段。"""
    out = {"defaultDomains": [], "publishUrls": []}
    for name, key in (("defaultDomains", "defaultDomains"), ("publishUrls", "publishUrls")):
        m = re.search(r"self\.%s\s*=\s*\[(.*?)\]" % name, src, re.S)
        if not m:
            continue
        out[key] = [u.rstrip("/") for u in DOMAIN_RE.findall(m.group(1))]
    return out


def probe(url, timeout=8):
    """直连探测。返回 (ok, note)。"""
    try:
        r = requests.get(
            url.rstrip("/") + "/",
            headers={"User-Agent": UA},
            timeout=timeout,
            verify=False,
            allow_redirects=True,
        )
        if r.status_code < 400:
            return True, "direct:%d" % r.status_code
        return False, "direct:%d" % r.status_code
    except Exception as e:
        return False, "direct:%s" % type(e).__name__


def relay_of(url):
    return RELAY + "/" + url.rstrip("/")


def choose_base(key, info):
    """选一个可用基址：优先直连，其次中转；都没有就用中转的第一个候选（占位，站点可能已换域名）。"""
    cands = list(info.get("defaultDomains") or []) + list(info.get("publishUrls") or [])
    seen, ordered = set(), []
    for c in cands:
        c = c.rstrip("/")
        if c and c not in seen:
            seen.add(c)
            ordered.append(c)

    report = {"key": key, "candidates": [], "chosen": None, "mode": None}
    for c in ordered:
        ok, note = probe(c)
        report["candidates"].append({"url": c, "ok": ok, "note": note})
        if ok:
            report["chosen"], report["mode"] = c, "direct"
            return c, report

    if ordered:
        report["chosen"], report["mode"] = relay_of(ordered[0]), "relay"
        return relay_of(ordered[0]), report
    return None, report


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--no-probe", action="store_true", help="跳过直连探测，全部走中转")
    args = ap.parse_args()

    with open(SRC, encoding="utf-8-sig") as f:
        cfg = json.load(f)

    keys = load_keys()
    if args.limit:
        keys = keys[: args.limit]
    keyset = set(keys)

    reports = []
    for i, key in enumerate(keys, 1):
        st, src = fetch(py_url(key))
        if st != 200 or "class Spider" not in src:
            print("[%3d/%d] %-22s PY_FAIL %s" % (i, len(keys), key, st), flush=True)
            reports.append({"key": key, "error": "py_fetch_%s" % st})
            continue

        info = parse_domains(src)
        if args.no_probe:
            base = relay_of(info["defaultDomains"][0]) if info["defaultDomains"] else None
            rep = {
                "key": key,
                "mode": "relay-forced",
                "chosen": base,
                "candidates": [{"url": u} for u in info["defaultDomains"]],
            }
        else:
            base, rep = choose_base(key, info)
        rep["py"] = py_url(key)
        rep["defaultDomains"] = info["defaultDomains"]
        rep["publishUrls"] = info["publishUrls"]
        reports.append(rep)

        # 回写到对应 site
        for s in cfg.get("sites", []):
            if s.get("key") == key and base:
                s["ext"] = json.dumps({"domain": base}, ensure_ascii=False)
        print("[%3d/%d] %-22s %-8s %s" % (i, len(keys), key, rep.get("mode"), base), flush=True)

    # 没处理的站点保持原样（ext 清空，避免脏数据）
    for s in cfg.get("sites", []):
        if s.get("key") not in keyset:
            continue

    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)
    with open(REPORT, "w", encoding="utf-8") as f:
        json.dump(reports, f, ensure_ascii=False, indent=2)

    ok = sum(1 for r in reports if r.get("chosen"))
    print("\n生成 %s ：%d/%d 站有基址，报告 %s" % (OUT, ok, len(keys), REPORT))


if __name__ == "__main__":
    main()
