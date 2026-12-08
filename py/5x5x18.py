#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import sys
import os
import re
import json
import base64
import html as html_lib
import urllib.request
import urllib.parse
import http.cookiejar
import gzip
import zlib
import ssl

try:
    from base.spider import Spider as SpiderBase
except ImportError:

    class SpiderBase(object):
        def getCache(self, key):
            return None

        def setCache(self, key, value):
            return "fail"

        def delCache(self, key):
            return "fail"


def format_remarks(brand="", meta=""):
    clean_meta = str(meta or "").strip()
    clean_meta = re.sub(r"[\r\n\t]+", " ", clean_meta).strip()
    if clean_meta:
        return "%s | %s" % (brand, clean_meta)
    return brand


class Spider(SpiderBase):
    def __init__(self):
        super(Spider, self).__init__()
        self.publishUrls = ["https://5x5x.tv"]
        self.defaultDomains = [
            "https://www.grko8wh.vip",
            "https://www.8lk5cso.vip",
            "https://www.51miscl.vip",
            "https://www.uqhf6f3.vip",
            "https://uqhf6f3.vip",
        ]
        self.siteUrl = self.defaultDomains[0]
        self.tgGroup = ""
        self.brandActor = ""
        self.brandDirector = ""
        self._ua = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36"
        self.options = {}
        # 域名漂移节流：并发失败时不各自重探，避免把站点打成限流
        self._drift_at = 0.0

        self.ctx = ssl.create_default_context()
        self.ctx.check_hostname = False
        self.ctx.verify_mode = ssl.CERT_NONE

        self.cj = http.cookiejar.CookieJar()
        self._init_opener()

    def _init_opener(self, proxy_url=None):
        handlers = [
            urllib.request.HTTPCookieProcessor(self.cj),
            urllib.request.HTTPSHandler(context=self.ctx),
        ]
        if proxy_url:
            handlers.append(urllib.request.ProxyHandler({"http": proxy_url, "https": proxy_url}))
        self.opener = urllib.request.build_opener(*handlers)

    def init(self, extend=""):
        if isinstance(extend, dict):
            self.options = extend
        elif extend:
            try:
                self.options = json.loads(extend)
            except Exception:
                self.options = {}

        if self.options.get("proxy"):
            self._init_opener(self.options.get("proxy"))

        cached_domain = self.getCache("spider_active_domain_5x5x")
        if cached_domain and str(cached_domain).startswith("http"):
            self.siteUrl = str(cached_domain).strip().rstrip("/")
        else:
            self._check_drift_domain()
        return True

    def getName(self):
        return "·5x5x影院"

    def isVideoFormat(self, url):
        low = (url or "").lower()
        return any(k in low for k in (".m3u8", ".mp4", ".flv", ".mkv", ".avi", ".ts", ".mpd"))

    def manualVideoCheck(self):
        return False

    def _check_drift_domain(self):
        cand_domains = []
        custom_domain = self.options.get("domain") or self.options.get("host")
        if custom_domain:
            if not str(custom_domain).startswith("http"):
                custom_domain = "https://" + str(custom_domain).strip()
            cand_domains.append(str(custom_domain).rstrip("/"))

        for d in self.defaultDomains:
            if d not in cand_domains:
                cand_domains.append(d)

        headers = {
            "User-Agent": self._ua,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        }

        for domain in cand_domains:
            try:
                req = urllib.request.Request(domain, headers=headers)
                with self.opener.open(req, timeout=4) as resp:
                    if resp.getcode() == 200:
                        self.siteUrl = domain
                        self.setCache("spider_active_domain_5x5x", domain)
                        return
            except Exception:
                continue

        for pub_url in self.publishUrls:
            try:
                req = urllib.request.Request(pub_url, headers=headers)
                with self.opener.open(req, timeout=5) as resp:
                    raw = resp.read()
                    try:
                        html_text = raw.decode("utf-8")
                    except Exception:
                        html_text = raw.decode("latin1", errors="ignore")

                    found_urls = re.findall(
                        r"https?://[a-zA-Z0-9_\-\.]+\.(?:vip|com|top|tv|me|xyz)", html_text
                    )
                    for u in found_urls:
                        clean_u = u.rstrip("/")
                        if "5x5x.tv" in clean_u:
                            continue
                        try:
                            chk_req = urllib.request.Request(clean_u, headers=headers)
                            with self.opener.open(chk_req, timeout=4) as chk_resp:
                                if chk_resp.getcode() == 200:
                                    self.siteUrl = clean_u
                                    self.setCache("spider_active_domain_5x5x", clean_u)
                                    return
                        except Exception:
                            continue
            except Exception:
                continue

    def _fetch(self, target_url, referer=""):
        if not target_url:
            return {"code": 0, "text": "", "err": ""}
        if target_url.startswith("/"):
            target_url = self.siteUrl + target_url

        headers = {
            "User-Agent": self._ua,
            "Referer": referer if referer else (self.siteUrl + "/"),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8,ja;q=0.7",
            "Connection": "close",
        }

        for attempt in range(2):
            try:
                req = urllib.request.Request(target_url, headers=headers)
                with self.opener.open(req, timeout=6) as resp:
                    code = resp.getcode()
                    raw = resp.read()
                    if raw.startswith(b"\x1f\x8b"):
                        raw = gzip.decompress(raw)
                    elif getattr(resp, "headers", {}).get("Content-Encoding") == "deflate":
                        try:
                            raw = zlib.decompress(raw)
                        except Exception:
                            raw = zlib.decompress(raw, -zlib.MAX_WBITS)
                    try:
                        text = raw.decode("utf-8")
                    except Exception:
                        text = raw.decode("latin1", errors="ignore")
                    if code == 200 and not text.strip() and attempt == 0:
                        raise ValueError("empty body")
                    return {"code": code, "text": text, "err": ""}
            except Exception as e:
                if attempt == 0:
                    import time as _bt

                    if _bt.time() - getattr(self, "_drift_at", 0) > 3.0:
                        self._drift_at = _bt.time()
                        self._check_drift_domain()
                    if target_url.startswith("http"):
                        p = urllib.parse.urlparse(target_url)
                        target_url = self.siteUrl + p.path + ("?" + p.query if p.query else "")
                else:
                    return {"code": -1, "text": "", "err": str(e)}
        return {"code": -1, "text": "", "err": "timeout"}

    def homeContent(self, filter):
        classes = [
            {"type_name": "🇨🇳 大陆视频", "type_id": "/category/1/"},
            {"type_name": "🇯🇵 日韩精选", "type_id": "/category/2/"},
            {"type_name": "🇺🇸 欧美高清", "type_id": "/category/3/"},
            {"type_name": "🎨 动漫精品", "type_id": "/category/4/"},
            {"type_name": "🔞 三级经典", "type_id": "/category/5/"},
            {"type_name": "🔥 热门黑料", "type_id": "/tags/%e7%83%ad%e9%97%a8%e9%bb%91%e6%96%99/"},
            {"type_name": "💬 中文字幕", "type_id": "/tags/%e4%b8%ad%e6%96%87%e5%ad%97%e5%b9%95/"},
            {"type_name": "📸 网红主播", "type_id": "/tags/%e7%bd%91%e7%ba%a2%e4%b8%bb%e6%92%ad/"},
            {"type_name": "✨ 高清无码", "type_id": "/tags/%e9%ab%98%e6%b8%85%e6%97%a0%e7%a0%81/"},
        ]
        classes = _bf_prune_empty_cats(self, classes)
        result = {"class": classes}
        if filter:
            result["filters"] = {}
        return result

    def homeVideoContent(self):
        return {"list": []}

    def categoryContent(self, tid, pg, filter, extend):
        del filter
        slug = str(tid).strip()
        pg_num = int(pg) if str(pg).isdigit() else 1

        target_path = slug
        if pg_num > 1:
            if target_path.endswith("/"):
                target_path = "%spage/%d/" % (target_path, pg_num)
            else:
                target_path = "%s/page/%d/" % (target_path, pg_num)

        res = self._fetch(target_path)
        html_text = res.get("text", "")

        # 站点在空闲后/被限流时首个请求会返回 200 空壳（0.1s 就回来），
        # 这里对「解析不到任何 /vd/ 条目」再补两次重试，而不是直接把空列表交给 TVBox。
        if "/vd/" not in html_text:
            for _try in range(2):
                import time as _ct

                _ct.sleep(0.35 + 0.35 * _try)
                res = self._fetch(target_path)
                html_text = res.get("text", "")
                if "/vd/" in html_text:
                    break

        videos = []
        seen_ids = set()

        blocks = re.split(r"<a\s+(?:[^>]*\s+)?href=", html_text, flags=re.I)
        for block in blocks[1:]:
            href_m = re.match(r'["\']?([^"\'\s>]+)["\']?', block)
            if not href_m:
                continue
            href = href_m.group(1).strip()
            if not href.startswith("/vd/") or href in seen_ids:
                continue

            pic_m = re.search(r'data-src=["\']?([^"\'\s>]+)["\']?', block, re.I)
            pic = pic_m.group(1).strip() if pic_m else ""
            if pic.startswith("//"):
                pic = "https:" + pic
            elif pic.startswith("/"):
                pic = self.siteUrl + pic

            title = ""
            title_m = re.search(r'class=["\']?card-title["\']?[^>]*>([\s\S]*?)</div>', block, re.I)
            if title_m:
                title = title_m.group(1).strip()
            else:
                alt_m = re.search(r'alt=["\']?([^"\'\s>]+)["\']?', block, re.I)
                if alt_m:
                    title = alt_m.group(1).strip()

            title = re.sub(r"<[^>]+>", "", title).strip()

            raw_duration = ""
            dur_m = re.search(
                r'class=["\']?(?:duration|badge|card-remark|time)["\']?[^>]*>([\s\S]*?)</span>',
                block,
                re.I,
            )
            if dur_m:
                raw_duration = re.sub(r"<[^>]+>", "", dur_m.group(1)).strip()

            remarks = format_remarks("", raw_duration if raw_duration else "高清")

            if href and (title or pic):
                seen_ids.add(href)
                videos.append(
                    {
                        "vod_id": href,
                        "vod_name": html_lib.unescape(title) if title else "精彩视频",
                        "vod_pic": pic
                        if pic
                        else "https://dummyimage.com/600x338/1a1a1a/ffffff.png&text=No+Pic",
                        "vod_remarks": remarks,
                        "style": {"type": "rect", "ratio": 1.78},
                    }
                )

        page_count = pg_num + 1 if len(videos) >= 15 else (pg_num if len(videos) > 0 else 1)
        total_count = (
            9999 if len(videos) >= 15 else (pg_num * len(videos) if len(videos) > 0 else 0)
        )

        return {
            "page": pg_num,
            "pagecount": page_count,
            "limit": len(videos),
            "total": total_count,
            "list": videos,
        }

    def detailContent(self, ids):
        raw_id = ids[0] if isinstance(ids, (list, tuple)) else str(ids)
        detail_url = raw_id if raw_id.startswith("http") else self.siteUrl + raw_id
        res = self._fetch(detail_url)
        html_text = res.get("text", "")

        m3u8_url = ""
        mp4_url = ""

        m3u8_m = re.search(r'data-m3u8=["\']?([^"\'\s>]+)["\']?', html_text, re.I)
        if m3u8_m and m3u8_m.group(1).strip():
            m3u8_url = m3u8_m.group(1).strip()

        mp4_m = re.search(r'data-mp4=["\']?([^"\'\s>]+)["\']?', html_text, re.I)
        if mp4_m and mp4_m.group(1).strip():
            _cand = mp4_m.group(1).strip()
            # data-mp4 全是相对路径，实测各种 base 拼出来都是 404（CDN 已不发 mp4），
            # 只有它本身是绝对地址时才当作备用线路。
            if _cand.startswith("http"):
                mp4_url = _cand

        if not m3u8_url and not mp4_url:
            gen_m = re.search(r'["\'](https?://[^"\']+\.m3u8[^"\']*)["\']', html_text, re.I)
            if gen_m:
                m3u8_url = gen_m.group(1).strip()

        play_entries = []
        if m3u8_url:
            clean_m3u8 = m3u8_url.replace("$", "").replace("#", "")
            play_entries.append("M3U8极速直链$%s" % clean_m3u8)
        # 站点的 data-mp4 是相对路径，实测拼接后 404（CDN 侧已不发 mp4），
        # 只保留可用的 M3U8 直链，避免用户切到坏线路时误判「播放失败」。
        if mp4_url and mp4_url.startswith("http"):
            clean_mp4 = mp4_url.replace("$", "").replace("#", "")
            play_entries.append("MP4备用直链$%s" % clean_mp4)

        if not play_entries:
            play_entries.append("暂无直链$http://127.0.0.1")

        title_m = re.search(r"<title>(.*?)</title>", html_text, re.I)
        vod_name = title_m.group(1).split("-")[0].strip() if title_m else "精彩影视"

        desc_lines = [
            "【🔥 : %s】" % self.tgGroup,
            "━━━━━━━━━━━━━━━━━━━━━━━━━━━━",
            "• 影片名称: %s" % vod_name,
            "• 当前活跃节点: %s" % self.siteUrl,
            "• 播放模式: 纯直链零嗅探秒播",
            "• 已启用动态域名漂移防护机制。",
        ]
        escaped_desc = (
            "\n".join(desc_lines).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        )

        cover = ""
        # 站点把每部的海报放在 video 标签的 data-poster 上，形如
        # https://<pic_host>:1443/p2/<videokey>.jpg
        for _pat in (
            r'data-poster=["\']?([^"\'\s>]+)',
            r'(https?://[^"\'\s>]+?/cover\.(?:webp|jpe?g|png))',
            r'<meta[^>]+og:image[^>]+content=["\']([^"\']+)["\']',
        ):
            _cm = re.search(_pat, html_text, re.I)
            if _cm and _cm.group(1).strip():
                cover = _cm.group(1).strip()
                break
        if cover.startswith("//"):
            cover = "https:" + cover

        return {
            "list": [
                {
                    "vod_id": raw_id,
                    "vod_name": html_lib.unescape(vod_name),
                    "vod_pic": cover,
                    "vod_actor": self.brandActor,
                    "vod_director": self.brandDirector,
                    "vod_remarks": format_remarks("", "1080P直链"),
                    "vod_content": escaped_desc,
                    "vod_play_from": "极速线路",
                    "vod_play_url": "#".join(play_entries),
                }
            ]
        }

    def playerContent(self, flag, id, vipFlags):
        real_url = str(id).strip()
        return {
            "parse": 0,
            "jx": 0,
            "url": real_url,
            "header": {"User-Agent": self._ua, "Referer": self.siteUrl + "/"},
        }

    def searchContent(self, key, quick, pg="1"):
        pg_num = int(pg) if str(pg).isdigit() else 1
        search_path = "/search/%s/" % urllib.parse.quote(key)
        if pg_num > 1:
            search_path = "%spage/%d/" % (search_path, pg_num)

        res = self._fetch(search_path)
        html_text = res.get("text", "")

        videos = []
        seen_ids = set()

        blocks = re.split(r"<a\s+(?:[^>]*\s+)?href=", html_text, flags=re.I)
        for block in blocks[1:]:
            href_m = re.match(r'["\']?([^"\'\s>]+)["\']?', block)
            if not href_m:
                continue
            href = href_m.group(1).strip()
            if not href.startswith("/vd/") or href in seen_ids:
                continue

            pic_m = re.search(r'data-src=["\']?([^"\'\s>]+)["\']?', block, re.I)
            pic = pic_m.group(1).strip() if pic_m else ""
            if pic.startswith("//"):
                pic = "https:" + pic
            elif pic.startswith("/"):
                pic = self.siteUrl + pic

            title = ""
            title_m = re.search(r'class=["\']?card-title["\']?[^>]*>([\s\S]*?)</div>', block, re.I)
            if title_m:
                title = title_m.group(1).strip()
            else:
                alt_m = re.search(r'alt=["\']?([^"\'\s>]+)["\']?', block, re.I)
                if alt_m:
                    title = alt_m.group(1).strip()

            title = re.sub(r"<[^>]+>", "", title).strip()

            if href and (title or pic):
                seen_ids.add(href)
                videos.append(
                    {
                        "vod_id": href,
                        "vod_name": html_lib.unescape(title) if title else key,
                        "vod_pic": pic
                        if pic
                        else "https://dummyimage.com/600x338/1a1a1a/ffffff.png&text=Search",
                        "vod_remarks": format_remarks("", "搜索"),
                        "style": {"type": "rect", "ratio": 1.78},
                    }
                )

        return {
            "page": pg_num,
            "pagecount": pg_num + 1 if len(videos) >= 15 else 1,
            "limit": len(videos),
            "total": 9999 if len(videos) >= 15 else len(videos),
            "list": videos,
        }

    def action(self, action):
        if action == "toast":
            return {"msg": "正在为您极速解析"}
        return {"msg": "ok"}

    def liveContent(self):
        return ""

    def localProxy(self, params):
        return [404, "text/plain; charset=utf-8", "Proxy not configured"]

    def destroy(self):
        self.options = {}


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


def _bf_prune_empty_cats(spider, classes, workers=1, cap=4.0, limit=2):
    """并发探活剔空分类。任何异常都退回原始列表，绝不因为探测失败少分类。"""
    try:
        import threading
        import time as _t

        keep = []
        lock = threading.Lock()
        deadline = _t.time() + cap

        def work(item):
            if _t.time() > deadline:
                return
            try:
                html = spider._fetch(item["type_id"]).get("text") or ""
                if re.search(r'href=["\']?/vd/\d+', html):
                    with lock:
                        keep.append(item)
            except Exception:
                with lock:
                    keep.append(item)

        threads = []
        probe_list = list(classes[:limit])
        untouched = list(classes[limit:])
        for it in probe_list:
            th = threading.Thread(target=work, args=(it,))
            th.daemon = True
            th.start()
            threads.append(th)
            while sum(1 for x in threads if x.is_alive()) >= workers:
                _t.sleep(0.05)
        for th in threads:
            th.join(1.0)

        if not keep:
            return classes
        # 未被探测的分类原样接在后面（不丢分类）
        keep = keep + [c for c in untouched if c not in keep]
        order = {id(c): i for i, c in enumerate(classes)}
        keep.sort(key=lambda c: order.get(id(c), 99))
        return keep
    except Exception:
        return classes


_bf_media_wrap(Spider)
# --- bf media relay end ---
