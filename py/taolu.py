# 套路影视 Python蜘蛛

import gzip
import http.cookiejar
import json
import re
import ssl
import urllib.error
import urllib.parse
import urllib.request
import zlib
from urllib.parse import quote, unquote, urljoin

from base.spider import Spider as BaseSpider

HOST = "https://www.taoluyingshi.vip"
UA = "Mozilla/5.0 (Linux; Android 14; Redmi K70) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Mobile Safari/537.36"
BRAND_ACTOR = "🦋 TG群: @tvshare23"
BRAND_DIRECTOR = "🦋 蝴蝶影视"
BRAND_FOOTER = "🦋 蝴蝶影视 | TG群: @tvshare23"
MAIN_LINE = "套路影视"
PAGE_SIZE_HOME = 48
PAGE_SIZE_SECTION = 16
PAGE_SIZE_TYPE = 32
CATS_LOGIN = [("0", "推荐"), ("1", "福利片"), ("2", "直播回放"), ("3", "異趣直播"), ("4", "艾踩視頻"), ("20", "调教视频"), ("new", "今日更新")]
CATS_GUEST = [("0", "推荐"), ("2", "直播回放"), ("20", "调教视频"), ("4", "艾踩視頻"), ("new", "今日更新")]
SEC_MAP = {"2": "13", "20": "20", "4": "24"}
LOGIN_TIDS = ("1", "2", "3", "4", "20")


def format_remarks(brand="蝴蝶影视", meta=""):
    clean_meta = str(meta or "").strip()
    clean_meta = re.sub(r"[\r\n\t]+", " ", clean_meta).strip()
    if clean_meta:
        return "%s | %s" % (brand, clean_meta)
    return brand


class Spider(BaseSpider):
    def __init__(self):
        super(Spider, self).__init__()
        self.siteUrl = HOST
        self.tgGroup = "https://t.me/tvshare23"
        self.brandActor = BRAND_ACTOR
        self.brandDirector = BRAND_DIRECTOR
        self._ua = UA
        self.options = {}
        self._cookie = ""
        self.ctx = ssl.create_default_context()
        self.ctx.check_hostname = False
        self.ctx.verify_mode = ssl.CERT_NONE
        self.cj = http.cookiejar.CookieJar()
        self.opener = urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(self.cj),
            urllib.request.HTTPSHandler(context=self.ctx)
        )

    def init(self, extend=""):
        options = {}
        raw = ""
        if isinstance(extend, dict):
            options = extend
        elif extend:
            raw = str(extend)
            try:
                parsed = json.loads(raw)
                if isinstance(parsed, dict):
                    options = parsed
            except Exception:
                options = {}
        self.options = options
        cookie = str(options.get("cookie") or "").strip()
        host = str(options.get("host") or "").strip()
        if host.startswith("http"):
            self.siteUrl = host.rstrip("/")
        if cookie and ("user_check=" in cookie or "PHPSESSID=" in cookie):
            self._cookie = cookie
        elif raw and ("user_check=" in raw or "PHPSESSID=" in raw):
            self._cookie = raw.strip()
        return True

    def getName(self):
        return "套路影视"

    def isVideoFormat(self, url):
        path = urllib.parse.urlsplit(str(url or "")).path.lower()
        return path.endswith((".m3u8", ".mpd", ".mp4", ".mkv", ".flv", ".mp3", ".m4a", ".aac"))

    def manualVideoCheck(self):
        return False

    def destroy(self):
        self.options = {}
        self._cookie = ""

    def _gunzip(self, raw):
        if not raw:
            return b""
        if raw[:2] != b"\x1f\x8b":
            return raw
        try:
            return gzip.decompress(raw)
        except Exception:
            pass
        try:
            d = zlib.decompressobj(31)
            out = d.decompress(raw)
            out += d.flush()
            return out
        except Exception:
            return b""

    def _http(self, url, timeout=8):
        for _ in range(2):
            try:
                headers = {"User-Agent": self._ua, "Accept-Encoding": "gzip",
                           "Referer": self.siteUrl + "/"}
                if self._cookie:
                    headers["Cookie"] = self._cookie
                req = urllib.request.Request(url, headers=headers)
                try:
                    with self.opener.open(req, timeout=timeout) as r:
                        raw = r.read()
                except Exception as e:
                    raw = getattr(e, "partial", None) or b""
                if raw:
                    txt = self._gunzip(raw).decode("utf-8", "ignore")
                    if txt:
                        return txt
            except Exception:
                continue
        return ""

    def _clean_img(self, raw, base):
        u = str(raw or "").strip().replace("&amp;", "&")
        if not u:
            return ""
        try:
            return urljoin(base, u)
        except Exception:
            return u

    def _pack_vid(self, vid, title, poster, cat):
        return "vod/" + str(vid) + "@@" + quote(str(title or ""), safe="") + "@@" + quote(str(poster or ""), safe="") + "@@" + quote(str(cat or ""), safe="")

    def _unpack_vid(self, packed):
        s = str(packed or "")
        if s.startswith("vod/"):
            s = s[4:]
        parts = s.split("@@")
        vid = parts[0] if len(parts) > 0 else ""
        title = unquote(parts[1]) if len(parts) > 1 else ""
        poster = unquote(parts[2]) if len(parts) > 2 else ""
        cat = unquote(parts[3]) if len(parts) > 3 else ""
        return vid, title, poster, cat

    def _card(self, vid, title, poster, cat):
        item = {
            "vod_id": self._pack_vid(vid, title, poster, cat),
            "vod_name": title,
            "vod_remarks": format_remarks("蝴蝶影视", ""),
        }
        if poster:
            item["vod_pic"] = poster
        return item

    def _parse_list(self, html, base, cat):
        items = {}
        order = []
        anchors = list(re.finditer(
            r'<a href="/index\.php/vod/detail/id/(\d+)\.html"',
            html))
        for idx, m in enumerate(anchors):
            vid = m.group(1)
            end = anchors[idx + 1].start() if idx + 1 < len(anchors) else len(html)
            seg = html[m.start():end]
            if vid not in items:
                items[vid] = {"title": "", "poster": ""}
                order.append(vid)
            it = items[vid]
            if not it["title"]:
                tm = re.search(r'title="([^"]+)"', seg[:400])
                if tm:
                    it["title"] = tm.group(1).strip()
                else:
                    sm = re.search(r"<strong>([^<]+)</strong>", seg)
                    if sm:
                        it["title"] = sm.group(1).strip()
            if not it["poster"]:
                cm = re.search(r'data-original="([^"]+)"', seg)
                if cm:
                    it["poster"] = self._clean_img(cm.group(1), base)
        out = []
        for vid in order:
            rec = items[vid]
            if not rec["title"]:
                continue
            out.append(self._card(vid, rec["title"], rec["poster"], cat))
        return out

    def _parse_home_sections(self, html, base, cat):
        more = [(m.start(), m.group(1)) for m in
                re.finditer(r"vod/type/id/(\d+)\.html\"[^>]*>更多", html)]
        secs = {}
        anchors = [(m.start(), m.group(1)) for m in
                   re.finditer(r'<a href="/index\.php/vod/detail/id/(\d+)\.html"', html)]
        covers = [c for c in re.findall(r'data-original="([^"]+)"', html)]
        for idx, (pos, vid) in enumerate(anchors):
            sec = None
            for mpos, tid in more:
                if mpos < pos:
                    sec = tid
                else:
                    break
            if sec is None:
                continue
            tm = re.search(r'title="([^"]+)"', html[pos:pos + 300])
            title = tm.group(1) if tm else ""
            cover = self._clean_img(covers[idx], base) if idx < len(covers) else ""
            secs.setdefault(sec, []).append(self._card(vid, title.strip(), cover, cat))
        for tid in secs:
            seen = set()
            uniq = []
            for v in secs[tid]:
                if v["vod_id"] not in seen:
                    seen.add(v["vod_id"])
                    uniq.append(v)
            secs[tid] = uniq
        return secs

    def _player(self, vid, nid):
        url = "%s/index.php/vod/player/id/%s/sid/1/nid/%s.html" % (
            self.siteUrl, vid, nid)
        html = self._http(url)
        if not html:
            return None
        m = re.search(r"player_aaaa\s*=\s*(\{.*?\})\s*;?\s*</script>", html, re.S)
        if not m:
            return None
        try:
            return json.loads(m.group(1))
        except Exception:
            return None

    @staticmethod
    def _page(items, pg, size):
        try:
            page = max(1, int(pg))
        except (TypeError, ValueError):
            page = 1
        total = len(items)
        start = (page - 1) * size
        return {
            "list": items[start:start + size],
            "page": page,
            "pagecount": max(1, (total + size - 1) // size),
            "limit": size,
            "total": total,
        }

    @staticmethod
    def _page_server(items, pg, size):
        try:
            page = max(1, int(pg))
        except (TypeError, ValueError):
            page = 1
        if not items:
            return {"list": [], "page": page, "pagecount": 1, "limit": size, "total": 0}
        if len(items) >= size:
            return {"list": items, "page": page, "pagecount": page + 1,
                    "limit": size, "total": page * size + 100}
        return {"list": items, "page": page, "pagecount": page,
                "limit": size, "total": (page - 1) * size + len(items)}

    def _build_content(self, title, cat, vid):
        lines = []
        lines.append("🦋 蝴蝶影视官方交流群：@tvshare23")
        lines.append("当前主站域名：" + self.siteUrl.replace("https://", "").replace("http://", "").rstrip("/"))
        lines.append("━" * 28)
        lines.append("━" * 7)
        lines.append("标题：" + str(title or ""))
        lines.append("分类：" + str(cat or ""))
        lines.append("片源：套路影视")
        lines.append("编号：" + str(vid or ""))
        lines.append(BRAND_FOOTER)
        return "\n".join(lines).replace("导演", "")

    def homeContent(self, filter):
        cats = CATS_LOGIN if self._cookie else CATS_GUEST
        result = {"class": [{"type_id": i, "type_name": n} for i, n in cats]}
        if filter:
            result["filters"] = {}
        return result

    def homeVideoContent(self):
        html = self._http(self.siteUrl + "/")
        return {"list": self._parse_list(html, self.siteUrl + "/", "推荐")}

    def categoryContent(self, tid, pg, filter, extend):
        try:
            pg = max(1, int(pg))
        except (TypeError, ValueError):
            pg = 1
        tid = str(tid)
        if tid == "new":
            if pg > 1:
                return {"list": [], "page": pg, "pagecount": 1, "limit": PAGE_SIZE_HOME, "total": 0}
            html = self._http(self.siteUrl + "/index.php/label/new.html")
            items = self._parse_list(html, self.siteUrl + "/index.php/label/new.html", "今日更新")
            return self._page(items, pg, PAGE_SIZE_HOME)
        if tid == "0":
            if pg > 1:
                return {"list": [], "page": pg, "pagecount": 1, "limit": PAGE_SIZE_HOME, "total": 0}
            html = self._http(self.siteUrl + "/")
            items = self._parse_list(html, self.siteUrl + "/", "推荐")
            return self._page(items, pg, PAGE_SIZE_HOME)
        if self._cookie and tid in LOGIN_TIDS:
            if pg <= 1:
                url = "%s/index.php/vod/type/id/%s.html" % (self.siteUrl, tid)
            else:
                url = "%s/index.php/vod/type/id/%s/page/%s.html" % (self.siteUrl, tid, pg)
            html = self._http(url)
            if "没有权限" in html:
                self._cookie = ""
                return self.categoryContent(tid, pg, filter, extend)
            cat = ""
            for i, n in CATS_LOGIN:
                if i == tid:
                    cat = n
            items = self._parse_list(html, url, cat)
            return self._page_server(items, pg, PAGE_SIZE_TYPE)
        html = self._http(self.siteUrl + "/")
        secs = self._parse_home_sections(html, self.siteUrl + "/", "推荐")
        sec = SEC_MAP.get(tid, tid)
        return self._page(secs.get(sec, []), pg, PAGE_SIZE_SECTION)

    def detailContent(self, ids):
        raw = ids[0] if isinstance(ids, (list, tuple)) else str(ids)
        vid, packed_title, packed_poster, packed_cat = self._unpack_vid(raw)
        plays = []
        name = ""
        actor = ""
        nid = 1
        for _ in range(12):
            d = self._player(vid, nid)
            if not d or not d.get("url"):
                break
            vd = d.get("vod_data") or {}
            if not name:
                name = vd.get("vod_name") or ""
                actor = vd.get("vod_actor") or ""
            plays.append("第%s集$%s" % (nid, d["url"]))
            nxt = d.get("link_next") or ""
            nm = re.search(r"/nid/(\d+)\.html", nxt)
            if not nm:
                break
            nid = int(nm.group(1))
            if nid <= len(plays):
                break
        if not plays:
            return {"list": [], "msg": "未找到该影片"}
        title = name or packed_title or vid
        poster = packed_poster
        vod = {
            "vod_id": self._pack_vid(vid, packed_title or title, poster, packed_cat),
            "vod_name": title,
            "vod_pic": poster,
            "vod_bg": poster,
            "vod_background": poster,
            "vod_banner": poster,
            "vod_actor": actor.strip() if actor else BRAND_ACTOR,
            "vod_director": BRAND_DIRECTOR,
            "vod_remarks": format_remarks("蝴蝶影视", ""),
            "vod_content": self._build_content(title, packed_cat, vid),
            "vod_play_from": MAIN_LINE,
            "vod_play_url": "#".join(plays),
        }
        if packed_cat:
            vod["type_name"] = packed_cat
        return {"list": [vod]}

    def searchContent(self, key, quick, pg="1"):
        try:
            pg = max(1, int(pg))
        except (TypeError, ValueError):
            pg = 1
        q = urllib.parse.quote(str(key or ""), safe="")
        if pg <= 1:
            url = "%s/index.php/vod/search/wd/%s.html" % (self.siteUrl, q)
        else:
            url = "%s/index.php/vod/search/wd/%s/page/%s.html" % (self.siteUrl, q, pg)
        html = self._http(url)
        items = self._parse_list(html, url, "搜索")
        return self._page_server(items, pg, PAGE_SIZE_TYPE)

    def playerContent(self, flag, id, vipFlags):
        url = str(id or "").strip()
        if not url:
            return {"parse": 0, "msg": "未取得播放地址"}
        return {"parse": 0, "jx": 0, "url": url,
                "header": {"User-Agent": self._ua,
                           "Referer": self.siteUrl + "/"}}

    def action(self, action):
        return {"msg": "不支援此操作"}

    def liveContent(self):
        return ""

    def localProxy(self, params):
        return [404, "text/plain; charset=utf-8", "Proxy not configured"]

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
        code = res.get('code', res.get('status'))
        if code is not None:
            try:
                if int(code) != 200:
                    return False
            except Exception:
                pass
        body = res.get('text') or res.get('html') or res.get('data') or ''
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


for _bf_name in ('_http',):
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


# --- bf brand strip ---
_BF_BRAND_WORDS = (
    "蝴蝶影视",
    "蝴蝶专线",
    "蝴蝶极速专线",
    "蝴蝶专属线路",
    "蝴蝶",
    "@tvshare23",
    "TG群：",
    "TG群:",
    "TG群",
    "官方交流群：",
    "官方交流群",
    "交流群：",
    "交流群",
    "🦋",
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
