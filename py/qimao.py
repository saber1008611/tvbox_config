# -*- coding: utf-8 -*-
# 七猫短剧（成人版）蜘蛛（源自 Hamo 插件 com.butterfly.qimaoduanju 的接口逻辑移植）
import json
import re
import time
import uuid
import urllib.request
import urllib.error
import urllib.parse

from base.spider import Spider as BaseSpider


class Spider(BaseSpider):
    HOST = "https://7maoduanju.com"
    API_PATH = "/api/toc/v1"
    UA = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1"
    PAGE_SIZE = 12
    LINES = [
        ("10000000-0000-4000-8000-0000000000c0", "热门短剧"),
        ("10000000-0000-4000-8000-000000000002", "原创短剧"),
        ("10000000-0000-4000-8000-0000000000b0", "真人短剧"),
        ("10000000-0000-4000-8000-000000000005", "擦边短剧"),
        ("10000000-0000-4000-8000-0000000000b3", "AI短剧"),
        ("10000000-0000-4000-8000-000000000003", "AI漫剧"),
        ("10000000-0000-4000-8000-0000000000b1", "AI魔改"),
        ("10000000-0000-4000-8000-0000000000b2", "AI换脸"),
        ("10000000-0000-4000-8000-0000000000b4", "影视综艺"),
    ]
    LINE_FILTERS = [
        {
            "key": "sort",
            "name": "排序",
            "value": [
                {"n": "默认", "v": "default"},
                {"n": "最新", "v": "latest"},
                {"n": "最热", "v": "hot"},
            ],
        },
        {
            "key": "status",
            "name": "状态",
            "value": [
                {"n": "全部", "v": "all"},
                {"n": "连载中", "v": "ongoing"},
                {"n": "已完结", "v": "completed"},
            ],
        },
    ]

    def getName(self):
        return "七猫短剧"

    def init(self, extend=""):
        self.host = self.HOST
        if isinstance(extend, str) and extend.strip().startswith("http"):
            self.host = extend.strip().rstrip("/")
        self.home_cache = None
        self.token = ""
        self.token_ts = 0

    def _headers(self, token=""):
        h = {
            "User-Agent": self.UA,
            "Accept": "application/json, text/plain, */*",
            "Referer": self.host + "/",
            "Origin": self.host,
        }
        if token:
            h["Authorization"] = "Bearer " + token
        return h

    def _fetch(self, url, method="GET", body=None, token=""):
        urls = [url]
        if url.startswith("https://"):
            urls.append("http://" + url[8:])
        for u in urls:
            for _ in range(2):
                try:
                    data = None
                    headers = self._headers(token)
                    if body is not None:
                        data = json.dumps(body).encode("utf-8")
                        headers["Content-Type"] = "application/json"
                    req = urllib.request.Request(u, headers=headers, data=data, method=method)
                    with urllib.request.urlopen(req, timeout=20) as resp:
                        raw = resp.read()
                    if raw:
                        text = raw.decode("utf-8", "replace")
                        if text.strip():
                            return text
                except Exception:
                    pass
                time.sleep(0.5)
        return ""

    def _api(self, path, params=None, method="GET", body=None, token=""):
        url = self.host + self.API_PATH + path
        if params:
            url += "?" + urllib.parse.urlencode(params)
        text = self._fetch(url, method=method, body=body, token=token)
        if not text:
            return None
        try:
            return json.loads(text)
        except Exception:
            return None

    def _device_token(self):
        now = time.time()
        if self.token and now - self.token_ts < 1800:
            return self.token
        res = self._api("/auth/device", method="POST", body={"deviceId": str(uuid.uuid4())})
        tok = ""
        if isinstance(res, dict) and res.get("token"):
            tok = str(res["token"]).strip()
        if tok:
            self.token = tok
            self.token_ts = now
        return tok

    def _clean_pic(self, url):
        if not url:
            return ""
        u = str(url).strip()
        if u.startswith("//"):
            return "https:" + u
        return u.split("@Referer")[0].split("@User-Agent")[0].strip()

    def _remarks(self, info):
        i = str(info or "").strip()
        if not i:
            return ""
        return " | " + i

    def _num(self, v):
        try:
            return int(float(v))
        except Exception:
            return 0

    def _card(self, item):
        if not isinstance(item, dict):
            return None
        did = str(item.get("id") or "")
        title = str(item.get("title") or "").strip()
        if not did or not title:
            return None
        eps = self._num(item.get("episodeCount"))
        free = self._num(item.get("freeEpisodeCount"))
        pay = str(item.get("payMode") or "")
        vip = bool(item.get("isVipBadge"))
        notes = []
        if eps > 0:
            notes.append(str(eps) + "集")
        if vip or pay == "vip_only":
            if 0 < free < 9000:
                notes.append("免" + str(free) + "·VIP")
            else:
                notes.append("VIP")
        elif 0 < free < 9000 and eps > 0:
            notes.append("免" + str(free) + "集")
        return {
            "vod_id": did,
            "vod_name": title,
            "vod_pic": self._clean_pic(item.get("coverUrl")),
            "vod_remarks": self._remarks(" · ".join(notes)),
            "style": {"type": "rect", "ratio": 0.75},
        }

    def _card_list(self, items):
        out = []
        if isinstance(items, list):
            for it in items:
                card = self._card(it)
                if card:
                    out.append(card)
        return out

    def _build_seo(self, prefix, index):
        if not prefix or not index or index <= 0:
            return ""
        ep = ("0" + str(index)) if index < 10 else str(index)
        return prefix + "/hls/ep" + ep + "/ep" + ep + ".m3u8"

    def _fetch_detail(self, did):
        res = self._api("/dramas/" + urllib.parse.quote(str(did), safe=""))
        if not isinstance(res, dict):
            return None, "", []
        raw_eps = res.get("episodes") if isinstance(res.get("episodes"), list) else []
        episodes = []
        for e in raw_eps:
            if not isinstance(e, dict):
                continue
            episodes.append(
                {
                    "id": str(e.get("id") or ""),
                    "index": self._num(e.get("indexNo")),
                    "title": str(e.get("title") or ""),
                    "locked": bool(e.get("locked")),
                    "seo": str(e.get("seoContentUrl") or ""),
                }
            )
        episodes.sort(key=lambda x: x["index"])
        prefix = ""
        for ep in episodes:
            m = re.match(r"(https?://[^/\s]+/7cat/[^/\s]+)/hls/", ep["seo"], re.I)
            if m:
                prefix = m.group(1)
                break
        return res, prefix, episodes

    def homeContent(self, filter=False):
        classes = [{"type_id": lid, "type_name": name} for lid, name in self.LINES]
        result = {"class": classes}
        if filter:
            result["filters"] = dict((lid, self.LINE_FILTERS) for lid, _ in self.LINES)
        return result

    def homeVideoContent(self):
        if self.home_cache is not None:
            return {"list": self.home_cache}
        items = []
        seen = set()
        res = self._api("/home")
        if isinstance(res, dict) and isinstance(res.get("blocks"), list):
            for blk in res["blocks"]:
                if isinstance(blk, dict):
                    for card in self._card_list(blk.get("items")):
                        if card["vod_id"] not in seen:
                            seen.add(card["vod_id"])
                            items.append(card)
        if not items:
            res2 = self._api("/browse", {"line": self.LINES[0][0], "offset": 0})
            if isinstance(res2, dict):
                items = self._card_list(res2.get("items"))
        self.home_cache = items
        return {"list": items}

    def categoryContent(self, tid, pg, filter, extend):
        try:
            page = int(pg)
        except Exception:
            page = 1
        params = {"line": str(tid), "offset": (page - 1) * self.PAGE_SIZE}
        if isinstance(extend, dict):
            so = str(extend.get("sort") or "").strip()
            st = str(extend.get("status") or "").strip()
            if so and so != "sort" and so != "default":
                params["sort"] = so
            if st and st != "all":
                params["status"] = st
        res = self._api("/browse", params)
        items = []
        pagecount = page
        if isinstance(res, dict):
            items = self._card_list(res.get("items"))
            total = self._num(res.get("total"))
            if total > 0:
                pagecount = (total + self.PAGE_SIZE - 1) // self.PAGE_SIZE
            elif res.get("hasMore"):
                pagecount = page + 1
        return {
            "list": items,
            "page": page,
            "pagecount": pagecount,
            "limit": len(items),
            "total": len(items),
        }

    def searchContent(self, key, quick, pg="1"):
        try:
            page = int(pg)
        except Exception:
            page = 1
        if not str(key or "").strip():
            return {"list": [], "page": page, "pagecount": page, "limit": 0, "total": 0}
        res = self._api("/search", {"q": str(key)})
        items = []
        if isinstance(res, list):
            items = self._card_list(res)
        elif isinstance(res, dict):
            items = self._card_list(res.get("items"))
        return {
            "list": items,
            "page": page,
            "pagecount": page,
            "limit": len(items),
            "total": len(items),
        }

    def detailContent(self, ids):
        if not ids:
            return {"list": []}
        did = str(ids[0] or "")
        if "|" in did:
            did = did.split("|")[0].strip()
        drama, prefix, raw_eps = self._fetch_detail(did)
        title = did
        cover = ""
        desc = ""
        tags = []
        if isinstance(drama, dict):
            title = str(drama.get("title") or did).strip()
            cover = drama.get("coverUrl") or ""
            desc = str(drama.get("description") or "").strip()
            if isinstance(drama.get("tags"), list):
                tags = [str(t) for t in drama["tags"]]
        episodes = []
        for ep in raw_eps:
            idx = ep["index"]
            name = ep["title"] or ("第" + str(idx) + "集")
            candidate = ep["seo"] or self._build_seo(prefix, idx)
            val = json.dumps(
                {"did": did, "epId": ep["id"], "idx": idx, "seo": candidate}, ensure_ascii=False
            )
            episodes.append(name + "$" + val)
        notes = []
        eps_n = self._num(drama.get("episodeCount")) if isinstance(drama, dict) else len(raw_eps)
        free_n = self._num(drama.get("freeEpisodeCount")) if isinstance(drama, dict) else 0
        if eps_n > 0:
            notes.append(str(eps_n) + "集")
        if 0 < free_n < 9000:
            notes.append("免" + str(free_n) + "集")
        if tags:
            notes.append("/".join(tags[:3]))
        lines = [
            "七猫短剧",
            "导演：",
            "当前主站：" + self.host,
            "━━━━━━━━━━━━━━━━━━━━━━━━━━━━",
            "━━━━━━━",
        ]
        if desc:
            lines.append(desc)
        else:
            lines.append("标题：" + title)
            if tags:
                lines.append("分类：" + "/".join(tags[:3]))
            lines.append("片源：线路")
            lines.append("编号：" + did)
        play_url = "#".join(episodes)
        vod = {
            "vod_id": did,
            "vod_name": title,
            "vod_pic": self._clean_pic(cover),
            "vod_remarks": self._remarks(" · ".join(notes)),
            "vod_actor": "",
            "vod_director": "",
            "vod_content": "\n".join(lines),
            "vod_play_from": "线路$$$⚡ 全集秒播",
            "vod_play_url": play_url + "$$$" + play_url,
            "style": {"type": "rect", "ratio": 0.75},
        }
        return {"list": [vod]}

    def playerContent(self, flag, id, vipFlags):
        did = ""
        ep_id = ""
        idx = 0
        seo = ""
        try:
            data = json.loads(id)
            if isinstance(data, dict):
                did = str(data.get("did") or "")
                ep_id = str(data.get("epId") or "")
                idx = self._num(data.get("idx"))
                seo = str(data.get("seo") or "")
        except Exception:
            pass
        target = ""
        if seo.startswith("http"):
            target = seo
        if not target and did:
            drama, prefix, eps = self._fetch_detail(did)
            for ep in eps:
                if (ep_id and ep["id"] == ep_id) or (idx > 0 and ep["index"] == idx):
                    target = ep["seo"] or self._build_seo(prefix, ep["index"])
                    break
            if not target and prefix and idx > 0:
                target = self._build_seo(prefix, idx)
        if not target and did and ep_id:
            tok = self._device_token()
            if tok:
                res = self._api(
                    "/dramas/"
                    + urllib.parse.quote(did, safe="")
                    + "/episodes/"
                    + urllib.parse.quote(ep_id, safe="")
                    + "/play",
                    token=tok,
                )
                if isinstance(res, dict) and res.get("playUrl"):
                    target = str(res["playUrl"]).strip()
        headers = {"User-Agent": self.UA, "Referer": self.host + "/"}
        if target.startswith("http"):
            low = target.lower()
            if ".m3u8" not in low and ".mp4" not in low and ".flv" not in low and ".ts" not in low:
                sep = "&" if "?" in target else "?"
                target = target + sep + "format=.m3u8"
            return {"parse": 0, "playUrl": "", "url": target, "header": headers}
        return {"parse": 1, "playUrl": "", "url": self.host + "/drama/" + did, "header": headers}

    def isVideoFormat(self, url):
        return False

    def manualVideoCheck(self):
        return False

    def destroy(self):
        pass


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
