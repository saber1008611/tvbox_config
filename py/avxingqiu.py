# -*- coding: utf-8 -*-
# AV星球 (com.butterfly.avxingqiu)

import json
import re
from urllib.parse import quote

# --- bf urllib shim ---
try:
    import requests
except Exception:
    import gzip as _bf_gzip
    import json as _bf_json
    import ssl as _bf_ssl
    import urllib.parse as _bf_parse
    import urllib.request as _bf_req

    class _BfResp(object):
        def __init__(self, code, body, url, headers):
            self.status_code = code
            self.content = body
            self.url = url
            self.headers = headers
            try:
                self.text = body.decode("utf-8")
            except Exception:
                self.text = body.decode("latin-1", "ignore")

        @property
        def ok(self):
            return 200 <= self.status_code < 400

        def json(self):
            return _bf_json.loads(self.text)

        def raise_for_status(self):
            if not self.ok:
                raise RuntimeError("HTTP %s for %s" % (self.status_code, self.url))

    class _BfRequests(object):
        UA = (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36"
        )

        def _open(self, url, headers=None, timeout=10, data=None):
            hdrs = {"User-Agent": self.UA}
            if headers:
                for k, v in headers.items():
                    hdrs[str(k)] = str(v)
            body = None
            if data is not None:
                if isinstance(data, dict):
                    body = _bf_parse.urlencode(data).encode()
                    hdrs.setdefault("Content-Type", "application/x-www-form-urlencoded")
                elif isinstance(data, str):
                    body = data.encode()
                else:
                    body = data
            ctx = _bf_ssl.create_default_context()
            ctx.check_hostname = False
            ctx.verify_mode = _bf_ssl.CERT_NONE
            req = _bf_req.Request(url, data=body, headers=hdrs)
            try:
                with _bf_req.urlopen(req, timeout=timeout, context=ctx) as r:
                    raw = r.read()
                    if raw[:2] == b"\x1f\x8b":
                        raw = _bf_gzip.decompress(raw)
                    return _BfResp(r.getcode(), raw, r.geturl(), dict(r.headers))
            except Exception as exc:
                code = getattr(exc, "code", -1)
                try:
                    code = int(code)
                except Exception:
                    code = -1
                err = _BfResp(code, b"", url, {})
                err.error = str(exc)
                return err

        def get(self, url, headers=None, timeout=10, **kwargs):
            return self._open(url, headers=headers, timeout=timeout)

        def post(self, url, data=None, headers=None, timeout=10, **kwargs):
            return self._open(url, headers=headers, timeout=timeout, data=data)

        def request(self, method, url, headers=None, timeout=10, **kwargs):
            return self._open(url, headers=headers, timeout=timeout, data=kwargs.get("data"))

    requests = _BfRequests()
# --- end bf urllib shim ---
from base.spider import Spider as BaseSpider

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
DEFAULT_HOST = "https://xqxq1.cc"
CLEAN_WORKER = "https://clean.5568999.cc.cd/clean"
SITE_NAME = "AV星球"
BRAND = ""
ACTOR = ""
DIRECTOR = ""
LINE_NAME = "线路"
RELATED_LINE = "相关推荐"
HOT_LINE = "热门推荐"
PAGE_SIZE = 32
PIC_RATIO = 1.78

CLASSES = [
    ("66", "学生萝莉"),
    ("44", "日本av"),
    ("62", "口交自慰"),
    ("63", "群交多P"),
    ("67", "强奸迷奸"),
    ("68", "丝袜制服"),
    ("46", "国产AV"),
    ("45", "乱伦系列"),
    ("65", "素人特摄"),
    ("47", "探花约炮"),
    ("61", "日韩精选"),
    ("64", "VR专区"),
    ("48", "主播大秀"),
    ("70", "反差母狗"),
    ("50", "国产传媒"),
    ("49", "网曝吃瓜"),
    ("71", "异域风情"),
    ("53", "中文字幕"),
    ("51", "偷拍偷窥"),
    ("55", "色情动漫"),
]

CARD_RE = re.compile(
    r'<a class="poster[^"]*" href="(/index\.php/vod/play/id/(\d+)\.html)" data-url="([^"]+)">\s*<img[^>]+data-src="([^"]+)"[^>]*alt="([^"]*)"'
)
CARD_RE2 = re.compile(
    r'href="(/index\.php/vod/play/id/(\d+)\.html)"[^>]*data-url="([^"]+)"[\s\S]*?data-src="([^"]+)"[^>]*alt="([^"]*)"'
)
DURATION_RE = re.compile(r'<span class="text-sm">([^<]+)</span>')
H1_RE = re.compile(r"<h1[^>]*>([^<]+)</h1>")
OG_IMAGE_RE = re.compile(r'<meta[^>]+property="og:image"[^>]+content="([^"]+)"')
LET_POSTER_RE = re.compile(r"let poster = '([^']+)'")
CONST_SOURCE_RE = re.compile(r"const source = '([^']+)'")
M3U8_RE = re.compile(r"(https?://[^\s\"']+\.m3u8[^\s\"']*)")
MEDIA_EXT_RE = re.compile(r"\.(m3u8|mp4|flv|ts)(\?|$)", re.I)
M3U8_WASH_RE = re.compile(r"\.m3u8(\?|$)", re.I)
REL_ANCHOR_RE = re.compile(
    r'<a class="poster[^"]*" href="/index\.php/vod/play/id/(\d+)\.html" data-url="[^"]*">\s*<img[^>]+?(?:data-src|src)="[^"]+"[^>]*alt="([^"]*)"'
)
HOT_ANCHOR_RE = re.compile(
    r'<a class="w-1/2 flex-shrink-0 mr-1" href="/index\.php/vod/play/id/(\d+)\.html">[\s\S]*?<img[^>]+?alt="([^"]*)"'
)
NUM_ENTITY_RE = re.compile(r"&#(\d+);")
TAG_RE = re.compile(r"<[^>]+>")
WS_RE = re.compile(r"\s+")


def format_remarks(meta=""):
    clean_meta = str(meta or "").strip()
    clean_meta = re.sub(r"[\r\n\t]+", " ", clean_meta).strip()
    if clean_meta:
        return "%s | %s" % (BRAND, clean_meta)
    return BRAND


def _num_entity(m):
    try:
        return chr(int(m.group(1), 10))
    except Exception:
        return m.group(0)


def unescape_html(s):
    s = str(s or "")
    s = s.replace("&amp;", "&")
    s = s.replace("&lt;", "<")
    s = s.replace("&gt;", ">")
    s = s.replace("&quot;", '"')
    s = re.sub(r"&#0?39;", "'", s)
    s = s.replace("&nbsp;", " ")
    s = NUM_ENTITY_RE.sub(_num_entity, s)
    return s


def strip_tags(s):
    return TAG_RE.sub("", str(s or ""))


def clean_text(s):
    return WS_RE.sub(" ", unescape_html(strip_tags(str(s or "")))).strip()


def sanitize_ep_name(name):
    return str(name or "").replace("$", "_").replace("#", "_")


class Spider(BaseSpider):
    def __init__(self):
        self.host = DEFAULT_HOST

    # ---------- lifecycle ----------

    def init(self, extend=""):
        self.host = DEFAULT_HOST
        custom = ""
        ext = extend
        if isinstance(ext, str) and ext.strip():
            try:
                parsed = json.loads(ext)
                if isinstance(parsed, dict):
                    ext = parsed
            except Exception:
                pass
        if isinstance(ext, dict):
            custom = str(ext.get("host") or "").strip()
        elif isinstance(ext, str):
            custom = ext.strip()
        if custom.startswith("http"):
            self.host = custom.rstrip("/")

    def destroy(self):
        pass

    # ---------- http ----------

    def _abs_url(self, u):
        u = str(u or "").strip()
        if not u:
            return ""
        if u.startswith("//"):
            return "https:" + u
        if u.startswith("/"):
            return self.host + u
        if u.startswith("http"):
            return u
        return self.host + "/" + u

    def _fetch(self, target, referer=""):
        url = str(target or "")
        if url.startswith("//"):
            url = "https:" + url
        elif url.startswith("/"):
            url = self.host + url
        elif not url.startswith("http"):
            url = self.host + "/" + url
        headers = {
            "User-Agent": UA,
            "Referer": referer or (self.host + "/"),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
        }
        try:
            resp = requests.get(url, headers=headers, timeout=8)
            return resp.content.decode("utf-8", "replace")
        except Exception:
            return ""

    # ---------- cards ----------

    def _collect_cards(self, h, pattern):
        items = []
        seen = set()
        for m in pattern.finditer(h):
            href, vid, pic, title = m.group(1), m.group(2), m.group(4), m.group(5)
            if vid in seen:
                continue
            seen.add(vid)
            duration = ""
            block_m = re.search(re.escape(href) + r'"[^>]*>[\s\S]*?</a>', h)
            if block_m:
                dm = DURATION_RE.search(block_m.group(0))
                if dm:
                    duration = dm.group(1).strip()
            name = clean_text(title) or ("视频 " + vid)
            items.append(
                {
                    "vod_id": vid,
                    "vod_name": name,
                    "vod_pic": self._abs_url(pic),
                    "vod_remarks": format_remarks(duration if duration else "高清"),
                    "style": {"type": "rect", "ratio": PIC_RATIO},
                }
            )
        return items

    def _parse_cards(self, h):
        items = self._collect_cards(h, CARD_RE)
        if not items:
            items = self._collect_cards(h, CARD_RE2)
        return items

    def _page_form(self, items, page):
        if items:
            return {
                "list": items,
                "page": page,
                "pagecount": page + 1,
                "limit": PAGE_SIZE,
                "total": (page + 1) * PAGE_SIZE,
            }
        return {"list": [], "page": page, "pagecount": page, "limit": PAGE_SIZE, "total": 0}

    def _to_page(self, pg):
        try:
            page = int(pg)
        except Exception:
            page = 1
        if page < 1:
            page = 1
        return page

    # ---------- home / category / search ----------

    def homeContent(self, filter):
        classes = [{"type_id": cid, "type_name": cname} for cid, cname in CLASSES]
        return {"class": classes}

    def homeVideoContent(self):
        h = self._fetch("/index.php/vod/type/id/66.html")
        return {"list": self._parse_cards(h)}

    def categoryContent(self, tid, pg, filter, extend):
        page = self._to_page(pg)
        tid = str(tid or "66").strip() or "66"
        if page > 1:
            url = self.host + "/index.php/vod/type.html?id=" + tid + "&page=" + str(page)
        else:
            url = self.host + "/index.php/vod/type/id/" + tid + ".html"
        h = self._fetch(url)
        return self._page_form(self._parse_cards(h), page)

    def searchContent(self, key, quick, pg="1"):
        page = self._to_page(pg)
        keyword = str(key or "").strip()
        if not keyword:
            return self._page_form([], page)
        url = "/index.php/vod/search.html?wd=" + quote(keyword, safe="") + "&page=" + str(page)
        h = self._fetch(url)
        return self._page_form(self._parse_cards(h), page)

    # ---------- detail ----------

    def _extract_play_url(self, h, vid):
        play_url = ""
        src_m = CONST_SOURCE_RE.search(h)
        if src_m:
            play_url = src_m.group(1)
        if not play_url:
            dm = re.search(
                r'href="/index\.php/vod/play/id/'
                + re.escape(str(vid))
                + r'\.html"[^>]*data-url="([^"]+)"',
                h,
            )
            if dm:
                du = dm.group(1)
                play_url = "$".join(du.split("$")[1:]) if "$" in du else du
        if not play_url:
            mm = M3U8_RE.search(h)
            if mm:
                play_url = mm.group(1)
        return self._abs_url(play_url) if play_url else ""

    def _parse_related(self, h, self_vid):
        items = []
        seen = set()
        for m in REL_ANCHOR_RE.finditer(h):
            vid = m.group(1)
            if vid == str(self_vid) or vid in seen:
                continue
            seen.add(vid)
            title = clean_text(m.group(2)) or ("视频 " + vid)
            items.append((vid, title))
        return items

    def _parse_hot(self, h, self_vid):
        items = []
        seen = set()
        for m in HOT_ANCHOR_RE.finditer(h):
            vid = m.group(1)
            if vid == str(self_vid) or vid in seen:
                continue
            seen.add(vid)
            title = clean_text(m.group(2)) or ("视频 " + vid)
            items.append((vid, title))
        return items

    def _brand_block(self):
        lines = [
            "" + SITE_NAME + "",
            "导演：",
            "当前主站：" + self.host,
            "━" * 28,
            "━" * 7,
        ]
        return "\n".join(lines)

    def _summary(self, title, vid, related_titles):
        parts = [self._brand_block()]
        parts.append("标题：" + title)
        parts.append("分类：")
        parts.append("片源：" + LINE_NAME)
        parts.append("编号：" + str(vid))
        if related_titles:
            parts.append("相关推荐：" + "、".join(related_titles[:6]))
        return "\n".join(parts)

    def detailContent(self, ids):
        vid = str(ids[0]) if ids else ""
        if not vid:
            return {"list": []}
        play_page = self.host + "/index.php/vod/play/id/" + vid + ".html"
        h = self._fetch(play_page)
        if not h:
            return {"list": []}

        title = ""
        h1 = H1_RE.search(h)
        if h1:
            title = clean_text(h1.group(1))
        if not title:
            title = vid

        pic = ""
        og = OG_IMAGE_RE.search(h)
        if og:
            pic = og.group(1)
        if not pic:
            lp = LET_POSTER_RE.search(h)
            if lp:
                pic = lp.group(1)
        poster = self._abs_url(pic) if pic else ""

        play_url = self._extract_play_url(h, vid)
        if play_url:
            ep_ref = {"playUrl": play_url}
        else:
            ep_ref = {"pageUrl": play_page}

        related = self._parse_related(h, vid)
        hot = self._parse_hot(h, vid)

        from_names = [LINE_NAME]
        url_groups = ["正片$" + json.dumps(ep_ref, ensure_ascii=False)]
        if related:
            from_names.append(RELATED_LINE)
            eps = []
            for rvid, rtitle in related:
                eps.append(sanitize_ep_name(rtitle) + "$rel:" + rvid)
            url_groups.append("#".join(eps))
        if hot:
            from_names.append(HOT_LINE)
            eps = []
            for hvid, htitle in hot:
                eps.append(sanitize_ep_name(htitle) + "$rel:" + hvid)
            url_groups.append("#".join(eps))

        vod = {
            "vod_id": vid,
            "vod_name": title,
            "vod_pic": poster,
            "vod_bg": poster,
            "vod_background": poster,
            "vod_banner": poster,
            "vod_actor": ACTOR,
            "vod_director": DIRECTOR,
            "vod_remarks": format_remarks("超清正片"),
            "vod_content": self._summary(title, vid, [t for _, t in related]),
            "vod_play_from": "$$$".join(from_names),
            "vod_play_url": "$$$".join(url_groups),
        }
        return {"list": [vod]}

    # ---------- player ----------

    def _wash_url(self, url):
        return url

    def _play_headers(self):
        return {"User-Agent": UA, "Referer": self.host + "/"}

    def _resolve_stream(self, play_url):
        return {"parse": 0, "url": self._wash_url(play_url), "header": self._play_headers()}

    def _resolve_page(self, page_url):
        if MEDIA_EXT_RE.search(page_url or ""):
            return {"parse": 0, "url": page_url, "header": self._play_headers()}
        h = self._fetch(page_url)
        src_m = CONST_SOURCE_RE.search(h)
        if src_m:
            return self._resolve_stream(src_m.group(1))
        return {"parse": 1, "url": page_url, "header": self._play_headers()}

    def playerContent(self, flag, id, vipFlags):
        pid = str(id or "")
        if pid.startswith("rel:"):
            rid = pid[4:].strip()
            if not rid:
                return {"parse": 1, "url": self.host + "/", "header": self._play_headers()}
            page_url = self.host + "/index.php/vod/play/id/" + rid + ".html"
            h = self._fetch(page_url)
            play_url = self._extract_play_url(h, rid) if h else ""
            if play_url:
                return self._resolve_stream(play_url)
            return {"parse": 1, "url": page_url, "header": self._play_headers()}
        ref = {}
        try:
            parsed = json.loads(pid)
            if isinstance(parsed, dict):
                ref = parsed
        except Exception:
            ref = {}
        play_url = str(ref.get("playUrl") or "")
        if play_url:
            return self._resolve_stream(play_url)
        page_url = str(ref.get("pageUrl") or "")
        if page_url:
            return self._resolve_page(page_url)
        return {"parse": 1, "url": self.host + "/", "header": self._play_headers()}

    def isVideoFormat(self, url):
        return False

    def manualVideoCheck(self):
        return False


# --- bf relay fallback ---
_BF_PROBE_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36"
)

_BF_RELAY = "https://tvboxsaber.dpdns.org/"


def _bf_usable(res):
    if res is None:
        return False
    if isinstance(res, dict):
        code = res.get("code", res.get("status"))
        if code is not None:
            try:
                if int(code) != 200:
                    return False
            except Exception:
                pass
        body = res.get("text") or res.get("html") or res.get("data") or ""
        if isinstance(body, (bytes, bytearray)):
            return len(body) > 0
        return bool(str(body).strip())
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


def _bf_max_host(url):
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
        with _bf_ur.urlopen(req, timeout=0.9, context=ctx) as r:
            r.read(1)
        return True
    except Exception:
        return False


_BF_ALWAYS_RELAY = ("grko8wh.vip", "uqhf6f3.vip", "91yhdm.com")


def _bf_relay_first(url):
    host = _bf_max_host(url)
    if not host:
        return False
    if any(h in host for h in _BF_ALWAYS_RELAY):
        return True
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


for _bf_name in ("_fetch", "_get", "_fetch_text", "_http", "_fetch_page"):
    if hasattr(Spider, _bf_name):
        _bf_wrap(_bf_name)
# --- end bf relay fallback ---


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
    for attr in (
        "home_url",
        "site_url",
        "siteUrl",
        "base_url",
        "HOST",
        "host",
        "site",
        "DOMAIN",
        "domain",
    ):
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
    s = re.sub(r"[ \t]{2,}", " ", s)
    return s.strip(" \t:：|-|·/，,")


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
            if g2 in ("", "专线", "极速专线", "专属线路"):
                g2 = "线路"
            groups.append(g2)
        seen = {}
        uniq = []
        for g2 in groups:
            seen[g2] = seen.get(g2, 0) + 1
            uniq.append(g2 if seen[g2] == 1 else "%s%d" % (g2, seen[g2]))
        it["vod_play_from"] = "$$$".join(uniq)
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


# --- bf media relay ---
_BF_CF_PORTS = {
    "1443",
    "",
    "80",
    "443",
    "8080",
    "8443",
    "2052",
    "2053",
    "2082",
    "2083",
    "2086",
    "2087",
    "2095",
    "2096",
    "8880",
}
_BF_SELF_HOSTS = ("tvboxsaber.dpdns.org", "raw.githubusercontent.com", "jsdelivr.net")
_BF_BLOCKED_HOSTS = (
    "www.grko8wh.vip",
    "www.uqhf6f3.vip",
    "www.91yhdm.com",
    "mp4-cdn77.xvideos-cdn.com",
    "clean.5568999.cc.cd",
)
_BF_MEDIA_MODE = {}
_BF_PLAYER_UA = (
    "Mozilla/5.0 (Linux; Android 12; TV) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
)


def _bf_b64url2(data):
    import base64

    return base64.urlsafe_b64encode(data.encode("utf-8")).decode("ascii").rstrip("=")


def _bf_media_port(parts):
    port = parts.port
    if port in (None, 80, 443):
        return ""
    return str(port)


def _bf_media_proxy_url(u):
    from urllib.parse import urlsplit

    try:
        parts = urlsplit(u)
    except Exception:
        return u
    host = (parts.hostname or "").lower()
    if not host:
        return u
    if any(host == s or host.endswith("." + s) for s in _BF_SELF_HOSTS):
        return u
    if _bf_media_port(parts) not in _BF_CF_PORTS:
        return u
    name = (parts.path or "").rsplit("/", 1)[-1] or "x"
    if not re.match(r"^[A-Za-z0-9._-]{1,40}$", name):
        name = "x"
    return _BF_RELAY + "p/" + _bf_b64url2(u) + "/" + name


def _bf_url_reachable(u, timeout=1.6):
    import ssl
    import urllib.error as _bf_ue
    import urllib.request as _bf_ur

    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    try:
        req = _bf_ur.Request(u, headers={"User-Agent": _BF_PLAYER_UA})
        with _bf_ur.urlopen(req, timeout=timeout, context=ctx) as r:
            r.read(1)
        return True
    except _bf_ue.HTTPError:
        return True
    except Exception:
        return False


def _bf_relay_alive(u):
    """探测中转能否真的取到这个地址（六秒内 200 且非 CF 错误页）。"""
    import ssl as _bf_s
    import urllib.request as _bf_u
    from urllib.parse import quote

    try:
        enc = _bf_b64url(u)
        probe = _bf_media_proxy_url(u)
        if not probe or probe == u:
            return False
        ctx = _bf_s.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = _bf_s.CERT_NONE
        req = _bf_u.Request(probe, headers={"User-Agent": _BF_PROBE_UA})
        with _bf_u.urlopen(req, timeout=6.0, context=ctx) as r:
            if r.getcode() != 200:
                return False
            head = r.read(24)
        return head.startswith(b"#EXTM3U") or len(head) > 0
    except Exception:
        return False


def _bf_media_url(u):
    from urllib.parse import urlsplit

    if not isinstance(u, str) or not u.startswith("http"):
        return u
    try:
        host = (urlsplit(u).hostname or "").lower()
    except Exception:
        return u
    if not host:
        return u
    if any(h in host for h in _BF_BLOCKED_HOSTS):
        return _bf_media_proxy_url(u)
    try:
        _bf_port = urlsplit(u).port
    except Exception:
        _bf_port = None
    if _bf_port not in (None, 80, 443):
        # 非标端口（:1443 / :8081 之类）：直连常被 RST，但也只有「中转真的能用」时才能中转
        # —— Worker 没放开这个端口时 CF 会直接 520，会把本来能播的站打死。
        _pkey = "port:" + host
        _pmode = _BF_MEDIA_MODE.get(_pkey)
        if _pmode is None:
            _pmode = "relay" if _bf_relay_alive(u) else "direct"
            _BF_MEDIA_MODE[_pkey] = _pmode
        return _bf_media_proxy_url(u) if _pmode == "relay" else u
    mode = _BF_MEDIA_MODE.get(host)
    if mode is None:
        mode = _bf_media_mode(u)
        _BF_MEDIA_MODE[host] = mode
    return _bf_media_proxy_url(u) if mode == "relay" else u


def _bf_media_mode(u):
    """媒体主机该直连还是走中转。

    - 有 HTTP 响应（200/206/403/404）→ 直连
    - 连接超时（>3s 毫无响应，多半是慢 CDN）→ 也直连：交给中转只会在 Worker 侧挂 12~20s，
      最终表现成"连接超时"，比直连拿到 404 更糟
    - 1.5s 内就 DNS 失败 / 拒连 / RST → 判定被墙 → 中转
    """
    import ssl as _bf_s
    import time as _bf_t
    import urllib.request as _bf_u

    ctx = _bf_s.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = _bf_s.CERT_NONE
    t0 = _bf_t.time()
    try:
        req = _bf_u.Request(u, headers={"User-Agent": _BF_PROBE_UA})
        with _bf_u.urlopen(req, timeout=3.0, context=ctx) as r:
            r.read(64)
        return "direct"
    except Exception as e:
        if getattr(e, "code", None):
            return "direct"
        return "relay" if (_bf_t.time() - t0) < 1.5 else "direct"


def _bf_media_wrap(cls):
    orig = getattr(cls, "playerContent", None)
    if orig is None or getattr(orig, "_bf_media", False):
        return cls

    def playerContent(self, flag, pid, vip_flags):
        res = orig(self, flag, pid, vip_flags)
        if not isinstance(res, dict):
            return res
        try:
            url = res.get("url") or ""
            if isinstance(url, str) and url.startswith("//"):
                url = "https:" + url
            if isinstance(url, str) and url.startswith("http"):
                res["url"] = _bf_media_url(url)
            header = res.get("header")
            if not isinstance(header, dict):
                header = {}
            if not any(k.lower() == "referer" for k in header):
                ref = None
                try:
                    ref = _bf_site_ref(self)
                except Exception:
                    ref = None
                if ref:
                    header["Referer"] = ref
            if not any(k.lower() == "user-agent" for k in header):
                header["User-Agent"] = _BF_PLAYER_UA
            res["header"] = header
            res["parse"] = 0
        except Exception:
            pass
        return res

    playerContent._bf_media = True
    cls.playerContent = playerContent
    return cls


_bf_media_wrap(Spider)
# --- bf media relay end ---
