import io
import os

MARK = "# --- bf pic relay ---"
REPO = r"G:\code\tvbox\myrepo\repo\py"

BLOCK = r"""
# --- bf pic relay ---
import base64 as _bf_b64
import urllib.parse as _bf_up

_BF_PIC_BASE = "https://tvboxsaber.dpdns.org/"


def _bf_b64url(text):
    return _bf_b64.urlsafe_b64encode(str(text).encode("utf-8")).decode("ascii").rstrip("=")


def _bf_pic_split(u):
    s = str(u or "").strip()
    ref = ""
    if not s.startswith("http"):
        return s, ref
    for sep in ("@Referer=", "@referer="):
        if sep in s:
            s, ref = s.split(sep, 1)
            break
    for cut in ("@User-Agent=", "&User-Agent=", "@Origin=", "&Origin=", "@Headers=", "&Headers="):
        if cut in ref:
            ref = ref.split(cut, 1)[0]
        if cut in s:
            s = s.split(cut, 1)[0]
    ref = _bf_up.unquote(ref.split("@")[0].strip())
    return s.strip(), ref


def _bf_site_ref(sp):
    for attr in ("home_url", "site_url", "siteUrl", "base_url", "HOST", "host", "site", "DOMAIN", "domain"):
        v = getattr(sp, attr, None)
        if isinstance(v, str) and v.startswith("http"):
            p = _bf_up.urlsplit(v)
            if p.scheme and p.netloc:
                return p.scheme + "://" + p.netloc + "/"
    return ""


def _bf_pic_one(u, sp):
    s, ref = _bf_pic_split(u)
    if not s.startswith("http") or "dpdns.org" in s:
        return s
    if not ref:
        ref = _bf_site_ref(sp)
    out = _BF_PIC_BASE + "?u=" + _bf_b64url(s)
    if ref:
        out += "&ref=" + _bf_b64url(ref)
    return out


def _bf_pic_fix(res, sp):
    if not isinstance(res, dict):
        return res
    items = res.get("list")
    if not isinstance(items, list) or not items:
        return res
    for it in items:
        if isinstance(it, dict) and isinstance(it.get("vod_pic"), str) and it.get("vod_pic"):
            it["vod_pic"] = _bf_pic_one(it["vod_pic"], sp)
    return res


def _bf_pic_wrap(cls):
    for name in ("homeContent", "categoryContent", "searchContent", "detailContent"):
        fn = getattr(cls, name, None)
        if not callable(fn) or getattr(fn, "_bf_pic", False):
            continue

        def make(f):
            def wrapper(self, *a, **kw):
                return _bf_pic_fix(f(self, *a, **kw), self)

            wrapper._bf_pic = True
            return wrapper

        setattr(cls, name, make(fn))
    return cls


_bf_pic_wrap(Spider)
"""

for f in sorted(os.listdir(REPO)):
    if not f.endswith(".py"):
        continue
    p = os.path.join(REPO, f)
    t = io.open(p, encoding="utf-8").read()
    if MARK in t:
        t = t[: t.index(MARK)]
    if "class Spider" not in t:
        print("skip (no Spider class):", f)
        continue
    io.open(p, "w", encoding="utf-8", newline="").write(t.rstrip("\n") + "\n" + BLOCK)
    print("patched:", f)
