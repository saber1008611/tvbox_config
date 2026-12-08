import re
import pathlib

D = pathlib.Path(r"G:\code\tvbox\myrepo\repo\py")

FILES = [
    "dushe.py",
    "5x5x18.py",
    "51heiliao.py",
    "cartoon18.py",
    "qimao.py",
    "taolu.py",
    "yinghua.py",
    "lubo.py",
    "avxingqiu.py",
    "ixxx.py",
    "xanimu.py",
]

NEW_WRAP = """def _bf_max_host(url):
    try:
        return url.split("://", 1)[1].split("/", 1)[0].lower()
    except Exception:
        return ""


_BF_HOST_MODE = {}


def _bf_probe_host(host):
    import ssl as _bf_ssl
    import urllib.request as _bf_ur

    ctx = _bf_ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = _bf_ssl.CERT_NONE
    try:
        req = _bf_ur.Request("https://" + host + "/", headers={"User-Agent": _BF_PROBE_UA})
        with _bf_ur.urlopen(req, timeout=2.5, context=ctx) as r:
            r.read(1)
        return True
    except Exception:
        return False


def _bf_relay_first(url):
    host = _bf_max_host(url)
    if not host:
        return False
    mode = _BF_HOST_MODE.get(host)
    if mode is None:
        mode = "direct" if _bf_probe_host(host) else "relay"
        _BF_HOST_MODE[host] = mode
    return mode == "relay"


def _bf_wrap(name):
    orig = getattr(Spider, name, None)
    if not callable(orig):
        return

    def wrapper(self, url, *args, **kwargs):
        method = str(kwargs.get("method") or "GET").upper()
        http = isinstance(url, str) and url.startswith("http") and _BF_RELAY not in url
        if method == "GET" and http and _bf_relay_first(url):
            try:
                alt = orig(self, _BF_RELAY + url, *args, **kwargs)
                if _bf_usable(alt):
                    return alt
            except Exception:
                pass
            return orig(self, url, *args, **kwargs)
        res = orig(self, url, *args, **kwargs)
        if method != "GET" or _bf_usable(res) or not http:
            return res
        try:
            alt = orig(self, _BF_RELAY + url, *args, **kwargs)
        except Exception:
            return res
        return alt if _bf_usable(alt) else res

    wrapper.__name__ = getattr(orig, "__name__", name)
    wrapper.__doc__ = getattr(orig, "__doc__", None)
    setattr(Spider, name, wrapper)


for _bf_name in ("""

BRAND_BLOCK = """

# --- bf brand strip ---
_BF_BRAND_WORDS = (
    "\u8774\u8776\u5f71\u89c6",
    "\u8774\u8776\u4e13\u7ebf",
    "\u8774\u8776\u6781\u901f\u4e13\u7ebf",
    "\u8774\u8776\u4e13\u5c5e\u7ebf\u8def",
    "\u8774\u8776",
    "@tvshare23",
    "TG\u7fa4\uff1a",
    "TG\u7fa4:",
    "TG\u7fa4",
    "\u5b98\u65b9\u4ea4\u6d41\u7fa4\uff1a",
    "\u5b98\u65b9\u4ea4\u6d41\u7fa4",
    "\u4ea4\u6d41\u7fa4\uff1a",
    "\u4ea4\u6d41\u7fa4",
    "\U0001f98b",
)


def _bf_strip_brand(text):
    s = str(text or "")
    for w in _BF_BRAND_WORDS:
        s = s.replace(w, "")
    s = re.sub(r"[ \\t]{2,}", " ", s)
    return s.strip(" \\t:：|-|·/，,")


def _bf_clean_item(it):
    if not isinstance(it, dict):
        return it
    for k in ("vod_remarks", "vod_actor", "vod_director", "vod_area", "vod_lang", "vod_year"):
        if isinstance(it.get(k), str) and it[k]:
            it[k] = _bf_strip_brand(it[k])
    if "vod_content" in it:
        it["vod_content"] = ""
    pf = it.get("vod_play_from")
    if isinstance(pf, str) and pf:
        groups = []
        for g in pf.split("$$$"):
            g2 = _bf_strip_brand(g)
            groups.append(g2 or "\u7ebf\u8def")
        it["vod_play_from"] = "$$$".join(groups)
    return it


def _bf_clean_res(res):
    if not isinstance(res, dict):
        return res
    items = res.get("list")
    if isinstance(items, list):
        for it in items:
            _bf_clean_item(it)
    classes = res.get("class")
    if isinstance(classes, list):
        for c in classes:
            if isinstance(c, dict) and isinstance(c.get("type_name"), str):
                c["type_name"] = _bf_strip_brand(c["type_name"]) or c["type_name"]
    return res


def _bf_brand_wrap(cls):
    for name in ("homeContent", "categoryContent", "searchContent", "detailContent"):
        fn = getattr(cls, name, None)
        if not callable(fn) or getattr(fn, "_bf_brand", False):
            continue

        def make(f):
            def wrapper(self, *a, **kw):
                return _bf_clean_res(f(self, *a, **kw))

            wrapper._bf_brand = True
            return wrapper

        setattr(cls, name, make(fn))
    return cls


_bf_brand_wrap(Spider)
# --- end bf brand strip ---
"""

IX_MP4_BLOCK = """

# --- bf mp4 resolve ---
def _bf_no_redirect(u, referer=""):
    import ssl as _bf_ssl
    import urllib.request as _bf_ur

    ctx = _bf_ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = _bf_ssl.CERT_NONE

    class _NoRedir(_bf_ur.HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, hdrs, newurl):
            return None

    hdrs = {"User-Agent": _BF_PROBE_UA}
    if referer:
        hdrs["Referer"] = referer
    opener = _bf_ur.build_opener(_NoRedir, _bf_ur.HTTPSHandler(context=ctx))
    try:
        with opener.open(_bf_ur.Request(u, headers=hdrs), timeout=15) as r:
            return r.getcode(), r.headers.get("Location") or ""
    except Exception as e:
        code = getattr(e, "code", None)
        hdrs2 = getattr(e, "headers", None)
        if code and hdrs2:
            return code, hdrs2.get("Location") or ""
        return None, ""


_bf_pc_orig = Spider.playerContent


def _bf_playerContent(self, flag, vid, vip_flags=None):
    res = _bf_pc_orig(self, flag, vid, vip_flags)
    if not isinstance(res, dict):
        return res
    url = res.get("url") or ""
    if "/video.php" not in url:
        return res
    site = ""
    for attr in ("host", "site_url", "siteUrl", "base_url"):
        v = getattr(self, attr, None)
        if isinstance(v, str) and v.startswith("http"):
            site = v.rstrip("/") + "/"
            break
    code, loc = _bf_no_redirect(url, site)
    if code in (301, 302, 303, 307, 308) and loc.startswith("http"):
        res["url"] = _BF_RELAY + loc
        res["parse"] = 0
        if loc.lower().split("?")[0].endswith(".mp4"):
            res["format"] = "mp4"
    return res


Spider.playerContent = _bf_playerContent
# --- end bf mp4 resolve ---
"""


def patch_relay_wrap(text):
    if "def _bf_wrap(name):" not in text:
        return text
    head, rest = text.split("def _bf_wrap(name):", 1)
    marker = "\nfor _bf_name in ("
    idx = rest.find(marker)
    if idx < 0:
        return text
    tail = rest[idx + 1 :]
    head = head.replace(
        "_BF_RELAY = ",
        '_BF_PROBE_UA = (\n    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "\n    "(KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36"\n)\n\n_BF_RELAY = ',
        1,
    )
    return head + NEW_WRAP + tail.lstrip("\n")


def main():
    report = {}
    for name in FILES:
        p = D / name
        if not p.exists():
            report[name] = "missing"
            continue
        text = p.read_text(encoding="utf-8")
        before = len(text)
        text = patch_relay_wrap(text)
        if name == "avxingqiu.py":
            old = (
                "    def _wash_url(self, url):\n"
                '        if not M3U8_WASH_RE.search(url or ""):\n'
                "            return url\n"
                '        return CLEAN_WORKER + "?u=" + quote(url, safe="") + "&r=" + quote(self.host + "/", safe="")\n'
            )
            new = "    def _wash_url(self, url):\n        return url\n"
            if old in text:
                text = text.replace(old, new)
                report["avxingqiu.wash"] = "patched"
            else:
                report["avxingqiu.wash"] = "pattern-miss"
        if "# --- bf brand strip ---" not in text:
            text = text.rstrip("\n") + "\n" + BRAND_BLOCK
        if name == "ixxx.py" and "# --- bf mp4 resolve ---" not in text:
            text = text.rstrip("\n") + "\n" + IX_MP4_BLOCK
        p.write_text(text, encoding="utf-8")
        report[name] = "%d -> %d" % (before, len(text))
    for k, v in report.items():
        print(k, v)


main()
