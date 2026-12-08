# -*- coding: utf-8 -*-
# Xanimu卡通 - FongMi/TVBox Python spider, converted from the Hamo JS plugin (com.butterfly.xanimu)
import base64
import json
import re
from urllib.parse import quote, unquote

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

DEFAULT_HOST = "https://xanimu.one"
NAV_URLS = ["https://x99dh.cc", "https://x99dh.one", "https://x99dh.net", "https://x99dh.lat"]
SITE_NAME = "Xanimu"
BRAND_NAME = "Xanimu卡通"
SITE_DESC_KEY = "免费2D、3D、动漫性爱、漫画、卡通"
MIRROR_POOL = ["https://xanimu.ws", "https://www.xanimu.ws", "https://xanimu.com"]
ENTRY_PATH = "/zh-CN/"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36"
LINE_NAME = "专线"
PLACEHOLDER_PIC = "https://img.icons8.com/color/480/anime.png"
BRAND_ACTOR = ""
BRAND_DIRECTOR = ""
PAGE_SIZE = 47

STATIC_CATS = [
    ("/zh-CN/36900-2d/", "2D"),
    ("/zh-CN/5-3d-%E6%97%A0%E5%B0%BD/", "3D"),
    ("/zh-CN/17-ahegao-%E6%97%A0%E5%B0%BD/", "Ahegao"),
    (
        "/zh-CN/%E7%94%9F%E6%88%90%E4%BA%86-61627-%E4%B8%AA%E4%BA%BA%E5%B7%A5%E6%99%BA%E8%83%BD/",
        "AI色情",
    ),
    ("/zh-CN/47418%E5%A4%96%E6%98%9F%E4%BA%BA/", "外侨"),
]

FALLBACK_CATS = [
    ("/zh-CN/36900-2d/", "2D"),
    ("/zh-CN/5-3d-%E6%97%A0%E5%B0%BD/", "3D"),
    ("/zh-CN/17-ahegao-%E6%97%A0%E5%B0%BD/", "Ahegao"),
    (
        "/zh-CN/%E7%94%9F%E6%88%90%E4%BA%86-61627-%E4%B8%AA%E4%BA%BA%E5%B7%A5%E6%99%BA%E8%83%BD/",
        "AI色情",
    ),
    ("/zh-CN/47418%E5%A4%96%E6%98%9F%E4%BA%BA/", "外侨"),
]

FALLBACK_ACTORS = [
    ("/zh-CN/?actors=13612-tifa-lockhart", "Tifa Lockhart"),
    ("/zh-CN/?actors=168-d-va", "D.Va"),
    ("/zh-CN/?actors=78442-honoka", "Honoka"),
    ("/zh-CN/?actors=78377-marie-rose", "Marie Rose"),
    ("/zh-CN/?actors=247-widowmaker", "Widowmaker"),
    ("/zh-CN/?actors=81405-loveskysanx", "LoveSkySan69"),
    ("/zh-CN/?actors=229-mercy", "Mercy"),
    ("/zh-CN/?actors=641-hinata-hyuga", "Hinata Hyuga"),
]

FALLBACK_TAGS = [
    ("/zh-CN/%E8%A1%8C%E6%9D%8E%E7%89%8C/1025%E5%A3%B0%E9%9F%B3/", "声音"),
    ("/zh-CN/%E8%A1%8C%E6%9D%8E%E7%89%8C/39%E6%B1%87%E7%BC%96/", "汇编"),
    ("/zh-CN/%E8%A1%8C%E6%9D%8E%E7%89%8C/731%E6%89%93%E6%89%8B%E6%9E%AA/", "手淫"),
    ("/zh-CN/%E8%A1%8C%E6%9D%8E%E7%89%8C/47877%E4%B9%B1%E4%BC%A6/", "乱伦"),
    ("/zh-CN/%E8%A1%8C%E6%9D%8E%E7%89%8C/10883-%E8%87%AD%E5%B1%81%E5%B1%81/", "斯库德巴特"),
    ("/zh-CN/%E8%A1%8C%E6%9D%8E%E7%89%8C/71210-%E6%9C%AC-10-%E6%A0%BC%E6%B8%A9/", "本 10 格温"),
]

TAG_RE = re.compile(r"<[^>]+>")
WS_RE = re.compile(r"\s+")
BLOCK_RE = re.compile(
    r'<div[^>]*class=["\']([^"\']*video-block[^"\']*)["\'][^>]*>([\s\S]*?)</div>\s*</div>'
)
HREF_RE = re.compile(r'href=["\']([^"\']+)["\']')
IMG_RE = re.compile(r'(?:data-src|src)=["\']([^"\']+)["\']')
TITLE_ATTR_RE = re.compile(r'title=["\']([^"\']+)["\']')
TITLE_SPAN_RE = re.compile(r'<span[^>]*class=["\'][^"\']*title[^"\']*["\'][^>]*>([\s\S]*?)</span>')
DUR_RE = re.compile(r'class=["\'][^"\']*(?:duration|time)[^"\']*["\'][^>]*>([^<]*)<')
SLUG_RE = re.compile(r"/zh-CN/\d+-([^/]+)/?")
ANCHOR_RE = re.compile(r'<a[^>]+href=["\']([^"\']+)["\'][^>]*>([\s\S]*?)</a>')
TITLE_TAG_RE = re.compile(r"<title>([\s\S]*?)</title>", re.I)
OG_IMAGE_RE = re.compile(
    r'<meta[^>]*property=["\']og:image["\'][^>]*content=["\']([^"\']+)["\']', re.I
)
VIDEO_POSTER_RE = re.compile(r'<video[^>]+poster=["\']([^"\']+)["\']', re.I)
VIDEO_SRC_RE = re.compile(r'<video[^>]+src=["\']([^"\']+)["\']', re.I)
MP4_POOL_RE = re.compile(r'["\'](https?:[^"\']+\.mp4[^"\']*)["\']', re.I)
DURATION_JSON_RE = re.compile(
    r'"duration":\s*"P(?:(\d+)D)?T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+(?:\.\d+)?)S)?"'
)
NAV_B64_RE = re.compile(r'["\']([A-Za-z0-9+/=]{100,})["\']')
NAV_HREF_RE = re.compile(r'href=["\'](https?://[^"\'/?#]+)[^"\']*["\']', re.I)
HOST_ORIGIN_RE = re.compile(r"^(https?://[^/?#]+)", re.I)
ABS_PATH_RE = re.compile(r"^https?://[^/]+(/[^\"']*)$")


# ---------- text helpers ----------


def strip_tags(s):
    return TAG_RE.sub("", str(s or ""))


def decode_entities(s):
    t = str(s or "")
    t = t.replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">")
    t = t.replace("&quot;", '"').replace("&#39;", "'").replace("&#039;", "'")
    t = t.replace("&nbsp;", " ")
    return t


def clean_text(s):
    return WS_RE.sub(" ", decode_entities(strip_tags(str(s or "")))).strip()


def normalize_host(raw):
    h = str(raw or "").strip()
    if not h:
        return ""
    if not re.match(r"^https?://", h, re.I):
        h = "https://" + h
    m = HOST_ORIGIN_RE.match(h)
    if m:
        return m.group(1).rstrip("/")
    return ""


def decode_base64_utf8(b64_str):
    if not b64_str:
        return ""
    clean = WS_RE.sub("", str(b64_str))
    try:
        raw = base64.b64decode(clean)
        return raw.decode("utf-8")
    except Exception:
        pass
    try:
        raw = base64.b64decode(clean + "=" * (-len(clean) % 4))
        return raw.decode("utf-8", "replace")
    except Exception:
        return ""


def abs_url(raw, host):
    u = str(raw or "").strip()
    if not u:
        return ""
    if u.startswith("//"):
        return "https:" + u
    if u.startswith("/"):
        return host + u
    return u


def path_of(raw, host):
    u = str(raw or "").strip()
    if not u:
        return ""
    if host and u.startswith(host):
        u = u[len(host) :]
    m = ABS_PATH_RE.match(u)
    if m:
        u = m.group(1)
    return u


# ---------- spider ----------


class Spider(BaseSpider):
    def __init__(self):
        super().__init__()
        self.host = DEFAULT_HOST
        self._custom_host = False

    def getName(self):
        return BRAND_NAME

    def init(self, extend=""):
        host = ""
        ext = extend
        if isinstance(ext, str) and ext.strip():
            text = ext.strip()
            if text.startswith("http"):
                host = text
            else:
                try:
                    data = json.loads(text)
                    if isinstance(data, dict):
                        host = str(data.get("host") or "")
                except Exception:
                    pass
        elif isinstance(ext, dict):
            host = str(ext.get("host") or "")
        normalized = normalize_host(host)
        if normalized:
            self.host = normalized
            self._custom_host = True

    def isVideoFormat(self, url):
        return False

    def manualVideoCheck(self):
        return False

    def destroy(self):
        pass

    # ---------- fetch ----------

    def _page_headers(self, host):
        return {
            "User-Agent": UA,
            "Referer": host + ENTRY_PATH,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
        }

    def _get(self, url, host):
        try:
            resp = requests.get(url, headers=self._page_headers(host), timeout=8)
            text = resp.text if resp is not None else ""
            status = resp.status_code if resp is not None else 0
            final_url = resp.url if resp is not None else ""
            return text, status, final_url
        except Exception:
            return "", 0, ""

    def _resp_ok(self, text, status):
        if not text:
            return False
        return status == 0 or status < 400

    def _check_host_alive(self, base_url):
        clean_base = normalize_host(base_url)
        if not clean_base:
            return ""
        target = clean_base + ENTRY_PATH
        text, status, final_url = self._get(target, clean_base)
        if (status == 0 or 200 <= status < 400) and "video-block" in text:
            return normalize_host(final_url) or clean_base
        if target.startswith("https://"):
            http_target = "http://" + target[8:]
            text2, status2, final_url2 = self._get(http_target, clean_base)
            if (status2 == 0 or 200 <= status2 < 400) and "video-block" in text2:
                return normalize_host(final_url2) or clean_base
        return ""

    def _collect_candidate_base_urls(self, item):
        urls = []
        if not isinstance(item, dict):
            return urls
        raw_list = []
        for key in ("url", "link", "href", "directUrl", "bestUrl"):
            if item.get(key):
                raw_list.append(str(item.get(key)))
        if isinstance(item.get("urls"), list):
            for u_obj in item.get("urls"):
                if isinstance(u_obj, str):
                    raw_list.append(u_obj)
                elif isinstance(u_obj, dict):
                    if u_obj.get("url"):
                        raw_list.append(str(u_obj.get("url")))
                    if u_obj.get("href"):
                        raw_list.append(str(u_obj.get("href")))
        for raw in raw_list:
            base = normalize_host(raw)
            if base and base not in urls:
                urls.append(base)
        return urls

    def _fetch_nav_host(self):
        for nav in NAV_URLS:
            try:
                resp = requests.get(
                    nav, headers={"User-Agent": UA, "Accept": "text/html,*/*"}, timeout=8
                )
                text = resp.text if resp is not None else ""
            except Exception:
                text = ""
            if not text:
                continue
            for m in NAV_B64_RE.finditer(text):
                dec = decode_base64_utf8(m.group(1))
                if not dec:
                    continue
                unq = dec
                if "%5B" in dec or "%7B" in dec:
                    try:
                        unq = unquote(dec)
                    except Exception:
                        pass
                if "[" not in unq or "{" not in unq:
                    continue
                if SITE_NAME.lower() not in unq.lower() and "动漫性爱" not in unq:
                    continue
                try:
                    lst = json.loads(unq)
                except Exception:
                    continue
                if not isinstance(lst, list):
                    continue
                for item in lst:
                    if not isinstance(item, dict):
                        continue
                    nm = str(item.get("name") or item.get("title") or "").strip().lower()
                    desc = str(item.get("desc") or item.get("description") or "").strip()
                    if SITE_NAME.lower() in nm or SITE_DESC_KEY in desc:
                        for cand in self._collect_candidate_base_urls(item):
                            alive = self._check_host_alive(cand)
                            if alive:
                                return alive
            card_idx = text.lower().find(SITE_NAME.lower())
            if card_idx != -1:
                snippet = text[max(0, card_idx - 100) : card_idx + 500]
                for hm in NAV_HREF_RE.finditer(snippet):
                    cand = normalize_host(hm.group(1))
                    if cand and "x99dh" not in cand:
                        alive = self._check_host_alive(cand)
                        if alive:
                            return alive
        for mirror in MIRROR_POOL:
            alive = self._check_host_alive(mirror)
            if alive:
                return alive
        alive = self._check_host_alive(DEFAULT_HOST)
        if alive:
            return alive
        return ""

    def _fetch_text(self, url, host):
        best = None
        text, status, final_url = self._get(url, host)
        if self._resp_ok(text, status):
            eff = normalize_host(final_url) or host
            return text, eff
        if text and best is None:
            best = (text, host)
        if not self._custom_host:
            nav_host = self._fetch_nav_host()
            if nav_host and nav_host != host:
                url2 = url.replace(host, nav_host, 1)
                text2, status2, final_url2 = self._get(url2, nav_host)
                if self._resp_ok(text2, status2):
                    eff2 = normalize_host(final_url2) or nav_host
                    self.host = nav_host
                    return text2, eff2
                if text2 and best is None:
                    best = (text2, nav_host)
        if url.startswith("https://"):
            url3 = "http://" + url[8:]
            host3 = host.replace("https://", "http://", 1)
            text3, status3, final_url3 = self._get(url3, host3)
            if self._resp_ok(text3, status3):
                return text3, host3
            if text3 and best is None:
                best = (text3, host3)
        if best is not None:
            return best
        return "", host

    # ---------- posters and cards ----------

    def _image_address(self, raw_url, host):
        url = str(raw_url or "").strip()
        if not url:
            return ""
        if "icons8.com" in url:
            return url
        if url.startswith("//"):
            url = "https:" + url
        elif url.startswith("/"):
            url = host + url
        return url + "@Referer=" + quote(host + "/", safe="") + "&User-Agent=" + quote(UA, safe="")

    def _parse_cards(self, html, host):
        items = []
        seen = {}
        for bm in BLOCK_RE.finditer(html or ""):
            cls = bm.group(1)
            if "video-block" not in cls or "video-block-cat" in cls:
                continue
            b = bm.group(2)
            href_m = HREF_RE.search(b)
            img_m = IMG_RE.search(b)
            title_m = TITLE_ATTR_RE.search(b) or TITLE_SPAN_RE.search(b)
            dur_m = DUR_RE.search(b)
            if not href_m or (not img_m and not title_m):
                continue
            path = path_of(href_m.group(1), host)
            if not path.startswith("/zh-CN/"):
                continue
            if (
                "/%E7%B1%BB%E5%88%AB/" in path
                or "/4875-" in path
                or "/%E8%A1%8C%E6%9D%8E%E7%89%8C/" in path
            ):
                continue
            if path in ("/zh-CN/", "/zh-CN"):
                continue
            if path in seen:
                continue
            pic = img_m.group(1).strip() if img_m else ""
            if re.search(r"flags", pic, re.I) or re.search(r"logo", pic, re.I):
                pic = PLACEHOLDER_PIC
            title = clean_text(title_m.group(1)) if title_m else ""
            if not title:
                slug_m = SLUG_RE.search(path)
                if slug_m:
                    try:
                        title = unquote(slug_m.group(1)).replace("-", " ")
                    except Exception:
                        title = slug_m.group(1).replace("-", " ")
            if not title or len(title) < 2:
                continue
            seen[path] = True
            dur = clean_text(dur_m.group(1)) if dur_m else ""
            remarks = " | " + dur if dur else ""
            vod = {
                "vod_id": path,
                "vod_name": title,
                "vod_pic": self._image_address(pic, host),
                "vod_remarks": remarks,
                "style": {"type": "rect", "ratio": 1.78},
            }
            items.append(vod)
        return items

    # ---------- home / category / search ----------

    def _filter_row(self, name, options):
        values = [{"n": "全部", "v": ""}]
        for value, opt_name in options:
            values.append({"n": opt_name, "v": value})
        return [{"key": "slug", "name": name, "init": "", "value": values}]

    def homeContent(self, filter):
        classes = []
        for value, name in STATIC_CATS:
            classes.append({"type_id": value, "type_name": name})
        classes.append({"type_id": "filter@@cat", "type_name": "📁 分类"})
        classes.append({"type_id": "filter@@actor", "type_name": "👤 人物"})
        classes.append({"type_id": "filter@@tag", "type_name": "🏷️ 标签"})
        result = {"class": classes}
        if filter:
            result["filters"] = {
                "filter@@cat": self._filter_row("选择分类", FALLBACK_CATS),
                "filter@@actor": self._filter_row("选择人物", FALLBACK_ACTORS),
                "filter@@tag": self._filter_row("选择标签", FALLBACK_TAGS),
            }
        return result

    def homeVideoContent(self):
        text, eff_host = self._fetch_text(self.host + ENTRY_PATH, self.host)
        if not text:
            return {"list": []}
        return {"list": self._parse_cards(text, eff_host)[:20]}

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

    def _listing_url(self, host, value, page):
        base = value or ENTRY_PATH
        if "?" in base:
            return host + base + (("&page=" + str(page)) if page > 1 else "")
        p = base
        if not p.endswith("/"):
            p += "/"
        return host + p + (("page/" + str(page) + "/") if page > 1 else "")

    def _to_page(self, pg):
        try:
            page = int(pg)
        except Exception:
            page = 1
        if page < 1:
            page = 1
        return page

    def categoryContent(self, tid, pg, filter, extend):
        page = self._to_page(pg)
        category_id = str(tid or "")
        value = ""
        if category_id.startswith("filter@@"):
            slug = ""
            if isinstance(extend, dict):
                slug = str(extend.get("slug") or "")
            value = slug if slug else ENTRY_PATH
        else:
            value = category_id if category_id else ENTRY_PATH
        url = self._listing_url(self.host, value, page)
        text, eff_host = self._fetch_text(url, self.host)
        if not text:
            return self._page_form([], page)
        items = self._parse_cards(text, eff_host)
        if not items and page == 1:
            text2, eff_host2 = self._fetch_text(url, self.host)
            if text2:
                retry_items = self._parse_cards(text2, eff_host2)
                if retry_items:
                    items = retry_items
        return self._page_form(items, page)

    def searchContent(self, key, quick, pg="1"):
        page = self._to_page(pg)
        keyword = str(key or "").strip()
        if not keyword:
            return self._page_form([], page)
        enc = quote(keyword, safe="")
        if page > 1:
            url = self.host + "/zh-CN/page/" + str(page) + "/?s=" + enc
        else:
            url = self.host + "/zh-CN/?s=" + enc
        text, eff_host = self._fetch_text(url, self.host)
        if not text:
            return self._page_form([], page)
        items = self._parse_cards(text, eff_host)
        if not items and page == 1:
            text2, eff_host2 = self._fetch_text(url, self.host)
            if text2:
                retry_items = self._parse_cards(text2, eff_host2)
                if retry_items:
                    items = retry_items
        return self._page_form(items, page)

    # ---------- detail ----------

    def _parse_duration_text(self, html):
        m = DURATION_JSON_RE.search(html or "")
        if not m:
            return ""
        days = int(m.group(1) or "0")
        hours = int(m.group(2) or "0")
        minutes = int(m.group(3) or "0")
        seconds = int(round(float(m.group(4) or "0")))
        total = days * 86400 + hours * 3600 + minutes * 60 + seconds
        if not total:
            return ""
        h = total // 3600
        mm = (total % 3600) // 60
        ss = total % 60
        if h > 0:
            return (
                str(h)
                + ":"
                + ("0" + str(mm) if mm < 10 else str(mm))
                + ":"
                + ("0" + str(ss) if ss < 10 else str(ss))
            )
        return str(mm) + ":" + ("0" + str(ss) if ss < 10 else str(ss))

    def _parse_detail_tags(self, html):
        tags = []
        seen = {}
        for m in ANCHOR_RE.finditer(html or ""):
            if "/%E8%A1%8C%E6%9D%8E%E7%89%8C/" not in m.group(1):
                continue
            text = clean_text(m.group(2))
            if not text or len(text) > 30 or text in seen:
                continue
            if "显示更多" in text:
                continue
            seen[text] = True
            tags.append(text)
            if len(tags) >= 8:
                break
        return tags

    def _brand_block(self):
        lines = [
            "" + SITE_NAME + "",
            "导演：" + BRAND_DIRECTOR,
            "当前主站：" + self.host,
            "━" * 28,
            "━" * 7,
        ]
        return "\n".join(lines)

    def _summary(self, title, aid, related_titles):
        block = self._brand_block()
        fallback = [
            "标题：" + title,
            "分类：",
            "片源：" + LINE_NAME,
            "编号：" + aid,
        ]
        if related_titles:
            fallback.append("相关推荐：" + "、".join(related_titles[:6]))
        return block + "\n" + "\n".join(fallback)

    def detailContent(self, ids):
        item_id = str(ids[0]) if ids else ""
        if not item_id:
            return {"list": [], "msg": "缺少条目标识"}
        text, eff_host = self._fetch_text(self.host + item_id, self.host)
        if not text:
            return {"list": [], "msg": "详情请求失败，请稍后重试"}
        html = text
        title_m = TITLE_TAG_RE.search(html)
        if title_m:
            title = clean_text(title_m.group(1).split("-")[0])
        else:
            title = "动漫正片"
        pic_m = OG_IMAGE_RE.search(html)
        if not pic_m:
            pic_m = VIDEO_POSTER_RE.search(html)
        poster = self._image_address(pic_m.group(1), eff_host) if pic_m else ""
        tags = self._parse_detail_tags(html)
        duration = self._parse_duration_text(html)

        episode_strs = []
        first_name = "正片".replace("$", "_").replace("#", "_")
        episode_strs.append(first_name + "$" + item_id)
        related_titles = []
        related = self._parse_cards(html, eff_host)
        for card in related:
            if len(episode_strs) >= 20:
                break
            if card["vod_id"] == item_id:
                continue
            ep_name = card["vod_name"].replace("$", "_").replace("#", "_")
            episode_strs.append(ep_name + "$" + card["vod_id"])
            related_titles.append(card["vod_name"])

        remarks = " | " + duration if duration else ""
        vod = {
            "vod_id": item_id,
            "vod_name": title,
            "vod_pic": poster,
            "vod_bg": poster,
            "vod_background": poster,
            "vod_banner": poster,
            "vod_actor": BRAND_ACTOR,
            "vod_director": BRAND_DIRECTOR,
            "vod_remarks": remarks,
            "vod_content": self._summary(title, item_id, related_titles),
            "vod_play_from": LINE_NAME,
            "vod_play_url": "#".join(episode_strs),
        }
        if tags:
            vod["vod_type"] = ",".join(tags)
        return {"list": [vod]}

    # ---------- player ----------

    def _extract_stream_url(self, html):
        v_m = VIDEO_SRC_RE.search(html or "")
        if v_m:
            return v_m.group(1)
        pool = []
        for m in MP4_POOL_RE.finditer(html or ""):
            u = m.group(1).replace("\\/", "/")
            if "trailer" in u or "preview" in u:
                continue
            pool.append(u)
        for u in pool:
            if "high" in u:
                return u
        return pool[0] if pool else ""

    def playerContent(self, flag, id, vipFlags):
        vod_id = str(id or "")
        if not vod_id:
            return {
                "parse": 1,
                "url": self.host + "/",
                "header": {"User-Agent": UA, "Referer": self.host + "/"},
            }
        text, eff_host = self._fetch_text(self.host + vod_id, self.host)
        headers = {"User-Agent": UA, "Referer": eff_host + "/"}
        if not text:
            return {"parse": 1, "url": eff_host + vod_id, "header": headers}
        url = self._extract_stream_url(text)
        if not url:
            return {"parse": 1, "url": eff_host + vod_id, "header": headers}
        return {"parse": 0, "url": abs_url(url, eff_host), "header": headers}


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
