# avtoday FongMi 爬虫 v1.0.0（Rocky，2026-12-09）
import re
import json
import gzip
import zlib
import urllib.parse

from lxml import etree

TIMEOUT_MS = 8000
PAGE_SIZE = 16
DESKTOP_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
)

CATS = [
    ("latest", "最新", "/cht/index.html"),
    ("wuma", "無碼", "/cht/catalog/無碼.html"),
    ("siwa", "絲襪", "/cht/catalog/絲襪.html"),
    ("fc2", "FC2", "/cht/catalog/FC2.html"),
    ("duoren", "多人", "/cht/catalog/多人.html"),
    ("changtui", "長腿", "/cht/catalog/長腿.html"),
    ("juru", "巨乳", "/cht/catalog/巨乳.html"),
    ("ziwei", "自慰", "/cht/catalog/自慰.html"),
    ("suren", "素人", "/cht/catalog/素人.html"),
    ("zujiao", "足交", "/cht/catalog/足交.html"),
    ("chaochui", "潮吹", "/cht/catalog/潮吹.html"),
    ("chinu", "痴女", "/cht/catalog/痴女.html"),
    ("shunu", "熟女", "/cht/catalog/熟女.html"),
    ("zhifu", "制服", "/cht/catalog/制服.html"),
    ("renqi", "人妻", "/cht/catalog/人妻.html"),
    ("paopaoyu", "泡泡浴", "/cht/catalog/泡泡浴.html"),
]

try:
    from base.spider import Spider as BaseSpider
except Exception:
    class BaseSpider(object):
        pass


def format_remarks(brand="蝴蝶影视", meta=""):
    clean_meta = str(meta or "").strip()
    clean_meta = re.sub(r"[\r\n\t]+", " ", clean_meta).strip()
    if clean_meta:
        return "%s | %s" % (brand, clean_meta)
    return brand


class Spider(BaseSpider):
    def __init__(self):
        super(Spider, self).__init__()
        self.siteUrl = "https://avtoday.io"
        self.brandActor = "🦋 TG群: @tvshare23"
        self.brandDirector = "🦋 蝴蝶影视"
        self._ua = DESKTOP_UA
        self.options = {}

    def init(self, extend=""):
        if isinstance(extend, dict):
            self.options = extend
        elif extend:
            try:
                self.options = json.loads(extend)
            except Exception:
                self.options = {}
        host = str(self.options.get("host") or "").strip().rstrip("/")
        if host.startswith("http://") or host.startswith("https://"):
            self.siteUrl = host
        return None

    def isVideoFormat(self, url):
        low = (url or "").lower()
        return any(
            k in low
            for k in (".m3u8", ".mp4", ".flv", ".mkv", ".avi", ".ts", ".mpd")
        )

    def manualVideoCheck(self):
        return False

    def destroy(self):
        self.options = {}

    def _headers(self, referer=""):
        return {
            "User-Agent": self._ua,
            "Accept-Language": "zh-TW",
            "Accept": (
                "text/html,application/xhtml+xml,application/xml;q=0.9,"
                "image/avif,image/webp,*/*;q=0.8"
            ),
            "Accept-Encoding": "gzip, deflate",
            "Referer": referer if referer else (self.siteUrl + "/"),
            "Connection": "keep-alive",
        }

    def _fetch(self, target_url, referer="", follow=True):
        if target_url.startswith("//"):
            target_url = "https:" + target_url
        elif target_url.startswith("/"):
            target_url = self.siteUrl + target_url
        options = {
            "headers": self._headers(referer),
            "timeout": TIMEOUT_MS,
            "buffer": 3,
        }
        if not follow:
            options["redirect"] = 0
        last_err = ""
        for attempt in range(2):
            try:
                resp = self.net.req(target_url, options)
            except Exception as e:
                last_err = str(e)
                if attempt == 0:
                    continue
                return {"code": -1, "text": "", "bytes": b"", "err": last_err}
            if resp.get("error"):
                last_err = str(resp.get("error"))
                if attempt == 0:
                    continue
                return {"code": -1, "text": "", "bytes": b"", "err": last_err}
            code = resp.get("code", 0)
            raw = resp.get("content", b"")
            if isinstance(raw, str):
                raw = raw.encode("utf-8")
            if code in (451, 403, 429) and attempt == 0:
                continue
            headers_out = resp.get("headers") or {}
            enc = ""
            if isinstance(headers_out, dict):
                enc = headers_out.get("Content-Encoding", "") or ""
                if isinstance(enc, list):
                    enc = enc[0] if enc else ""
            if raw.startswith(b"\x1f\x8b") or enc == "gzip":
                try:
                    raw = gzip.decompress(raw)
                except Exception:
                    pass
            elif enc == "deflate":
                try:
                    raw = zlib.decompress(raw)
                except Exception:
                    try:
                        raw = zlib.decompress(raw, -zlib.MAX_WBITS)
                    except Exception:
                        pass
            try:
                text = raw.decode("utf-8")
            except Exception:
                text = raw.decode("latin1", errors="ignore")
            err = "" if 200 <= code < 300 else "HTTP %s" % code
            return {"code": code, "text": text, "bytes": raw, "err": err}
        return {"code": -1, "text": "", "bytes": b"", "err": last_err}

    def _full_url(self, url):
        s = str(url or "").strip()
        if not s:
            return ""
        if s.startswith("//"):
            return "https:" + s
        if s.startswith("http://") or s.startswith("https://"):
            return s
        return urllib.parse.urljoin(self.siteUrl + "/", s)

    def _pic_url(self, poster):
        if not poster:
            return ""
        try:
            return self.proxyUrl({"type": "img", "url": poster})
        except Exception:
            return poster

    def _cat_path(self, tid):
        for cid, _name, path in CATS:
            if cid == tid:
                return path
        return CATS[0][2]

    def _parse_cards(self, html_text):
        root = etree.HTML(html_text or "")
        items = []
        if root is None:
            return items
        for node in root.xpath("//*[contains(@class,'thumbnail')]"):
            anchors = node.xpath(".//*[contains(@class,'video-title')]//a")
            if not anchors:
                continue
            anchor = anchors[0]
            title = "".join(anchor.itertext()).strip()
            if not title or "[廣告]" in title:
                continue
            href = anchor.get("href") or ""
            m = re.search(r"/video/([^/.]+)\.html", href)
            if not m:
                continue
            cover = ""
            previews = node.xpath(".//*[contains(@class,'preview-video')]")
            if previews:
                style = previews[0].get("style") or ""
                cm = re.search(r"url\('(.*?)'\)", style)
                if cm:
                    cover = self._full_url(cm.group(1))
            badge_parts = []
            durs = node.xpath(".//*[contains(@class,'video-duration')]")
            if durs:
                dur_text = "".join(durs[0].itertext()).strip()
                if dur_text:
                    badge_parts.append(dur_text)
            tags = node.xpath(".//*[contains(@class,'video-tag')]")
            if tags:
                tag_text = "".join(tags[0].itertext()).strip()
                if tag_text:
                    badge_parts.append(tag_text)
            badge = " ".join(badge_parts)[:24]
            items.append(
                {
                    "vod_id": m.group(1),
                    "vod_name": title,
                    "vod_pic": self._pic_url(cover),
                    "vod_remarks": format_remarks("蝴蝶影视", badge),
                    "style": {"type": "rect", "ratio": 1.78},
                }
            )
        return items

    def _page_result(self, items, page):
        if not items:
            return {
                "list": [],
                "page": page,
                "pagecount": 1,
                "limit": PAGE_SIZE,
                "total": 0,
            }
        full = len(items) >= PAGE_SIZE
        pagecount = page + 1 if full else page
        total = pagecount * PAGE_SIZE if full else (page - 1) * PAGE_SIZE + len(items)
        return {
            "list": items,
            "page": page,
            "pagecount": pagecount,
            "limit": PAGE_SIZE,
            "total": total,
        }

    def _list_page(self, tid, page):
        url = self.siteUrl + self._cat_path(tid)
        if page > 1:
            url += "?page=" + str(page)
        res = self._fetch(url, follow=False)
        code = res.get("code", 0)
        if code == 302 or code == 301:
            if page > 1:
                return []
            raise RuntimeError("列表暂时不可用（HTTP %s）" % code)
        if code == -1:
            raise RuntimeError("列表请求失败：" + str(res.get("err") or "网络错误"))
        if not 200 <= code < 300:
            raise RuntimeError("列表暂时不可用（HTTP %s）" % code)
        return self._parse_cards(res.get("text", ""))

    def homeContent(self, filter):
        return {
            "class": [
                {"type_id": cid, "type_name": name} for cid, name, _p in CATS
            ]
        }

    def homeVideoContent(self):
        return {"list": self._list_page("latest", 1)}

    def categoryContent(self, tid, pg, filter, extend):
        try:
            page = int(pg)
        except Exception:
            page = 1
        if page < 1:
            page = 1
        items = self._list_page(str(tid or "latest"), page)
        return self._page_result(items, page)

    def searchContent(self, key, quick, pg="1"):
        try:
            page = int(pg)
        except Exception:
            page = 1
        if page < 1:
            page = 1
        keyword = str(key or "").strip()
        if not keyword:
            return self._page_result([], page)
        url = self.siteUrl + "/search?s=" + urllib.parse.quote(keyword)
        if page > 1:
            url += "&page=" + str(page)
        res = self._fetch(url)
        code = res.get("code", 0)
        text = res.get("text", "")
        if code == -1:
            raise RuntimeError("搜索请求失败：" + str(res.get("err") or "网络错误"))
        if "Just a moment" in text or "challenges.cloudflare.com" in text:
            raise RuntimeError("站方搜索被 Cloudflare 验证拦截，请通过分类找片")
        if not 200 <= code < 300:
            raise RuntimeError("搜索暂时不可用（HTTP %s）" % code)
        return self._page_result(self._parse_cards(text), page)

    def _brand_block(self):
        rule = ""
        for _i in range(28):
            rule += "━"
        return [
            "🦋 蝴蝶影视交流群: @tvshare23",
            "当前主站: " + self.siteUrl,
            rule,
        ]

    def _summary(self, title, intro, actress, genres, date):
        lines = self._brand_block()
        body = ""
        clean_intro = re.sub(r"\s+", " ", str(intro or "")).strip()
        if clean_intro and clean_intro != title and "导演" not in clean_intro:
            body = clean_intro[:400]
        if not body:
            parts = [title]
            if actress:
                parts.append("女优：" + actress)
            if genres:
                parts.append("、".join(genres))
            if date:
                parts.append("上架：" + date)
            body = " · ".join(parts)
        if body:
            lines.append(body)
        return "\n".join(lines)

    def _detail(self, video_id):
        code = str(video_id or "").strip()
        if not code:
            raise ValueError("未找到该影片")
        url = self.siteUrl + "/cht/video/" + code + ".html"
        res = self._fetch(url)
        status = res.get("code", 0)
        if status == 404:
            raise ValueError("未找到该影片")
        if status == -1:
            raise RuntimeError("详情请求失败：" + str(res.get("err") or "网络错误"))
        if not 200 <= status < 300:
            raise RuntimeError("详情暂时不可用（HTTP %s）" % status)
        html_text = res.get("text", "")
        root = etree.HTML(html_text or "")
        if root is None:
            raise ValueError("未找到该影片")
        titles = root.xpath("//h1")
        title = "".join(titles[0].itertext()).strip() if titles else ""
        if not title:
            raise ValueError("未找到该影片")
        poster = ""
        og_images = root.xpath("//meta[@property='og:image']/@content")
        if og_images:
            poster = self._full_url(og_images[0])
        intro = ""
        og_descs = root.xpath("//meta[@property='og:description']/@content")
        if og_descs:
            intro = og_descs[0].strip()
        body_text = re.sub(r"\s+", " ", "".join(root.itertext()))

        def pick(label):
            pattern = (
                label
                + r"[:：]\s*(.+?)(?=\s+(?:番号|標題|上架日期|女優|標籤|推薦影片)[:：]|\s+推薦影片|$)"
            )
            m = re.search(pattern, body_text)
            return m.group(1).strip() if m else ""

        date = pick("上架日期")
        actress = pick("女優")
        tags_raw = pick("標籤")
        genres = [t for t in re.split(r"\s+", tags_raw) if t] if tags_raw else []
        year_m = re.search(r"(\d{4})", date)
        actor = self.brandActor
        if actress:
            actor = actress + " " + self.brandActor
        vod = {
            "vod_id": code,
            "vod_name": title,
            "vod_pic": self._pic_url(poster),
            "vod_bg": poster,
            "vod_background": poster,
            "vod_banner": poster,
            "vod_year": year_m.group(1) if year_m else "",
            "vod_area": "",
            "vod_actor": actor,
            "vod_director": self.brandDirector,
            "vod_remarks": format_remarks(
                "蝴蝶影视", ("上架 " + date) if date else "正片"
            ),
            "vod_content": self._summary(title, intro, actress, genres, date),
            "vod_play_from": "蝴蝶专线",
            "vod_play_url": "正片$" + code,
        }
        if genres:
            vod["vod_class"] = "、".join(genres)
        return {"list": [vod]}

    def detailContent(self, ids):
        if not ids:
            return {"list": []}
        try:
            responses = [self._detail(video_id) for video_id in ids]
        except Exception as e:
            return {"list": [], "msg": str(e)}
        return {
            "list": [
                item for response in responses for item in response["list"]
            ]
        }

    def playerContent(self, flag, id, vipFlags):
        code = str(id or "").strip()
        code = re.sub(r"^.*/video/", "", code)
        code = re.sub(r"\.html$", "", code).rstrip("/")
        if not code:
            return {"parse": 0, "url": "", "msg": "作品编号无效"}
        player_url = self.siteUrl + "/player?s=" + urllib.parse.quote(code)
        referer = self.siteUrl + "/cht/video/" + code + ".html"
        res = self._fetch(player_url, referer=referer)
        status = res.get("code", 0)
        if status == -1:
            return {
                "parse": 0,
                "url": "",
                "msg": "播放解析请求失败：" + str(res.get("err") or "网络错误"),
            }
        if not 200 <= status < 300:
            return {
                "parse": 0,
                "url": "",
                "msg": "播放解析暂时不可用（HTTP %s）" % status,
            }
        html_text = res.get("text", "")
        headers = {
            "User-Agent": DESKTOP_UA,
            "Referer": player_url,
            "Origin": self.siteUrl,
        }
        vm = re.search(r"var video_link\s*=\s*'([^']+)'", html_text)
        if vm and re.match(r"https?://", vm.group(1)):
            return {"parse": 0, "url": vm.group(1), "header": headers}
        mm = re.search(r"var m3u8_url\s*=\s*'([^']+)'", html_text)
        if mm and re.match(r"https?://", mm.group(1)):
            result = {"parse": 0, "url": mm.group(1), "header": headers}
            if ".m3u8" not in mm.group(1).lower():
                result["format"] = "hls"
            return result
        return {"parse": 0, "url": "", "msg": "未解析到播放地址"}

    def proxy(self, params):
        ptype = str(params.get("type") or "")
        url = str(params.get("url") or "")
        if ptype != "img" or not url:
            return [404, "text/plain", b"not found"]
        res = self._fetch(url, referer=self.siteUrl + "/")
        raw = res.get("bytes", b"")
        if res.get("code", 0) != 200 or not raw:
            return [502, "text/plain", b"upstream error"]
        if len(raw) > 20 * 1024 * 1024:
            return [502, "text/plain", b"too large"]
        mime = ""
        if raw.startswith(b"\xff\xd8\xff"):
            mime = "image/jpeg"
        elif raw.startswith(b"\x89PNG"):
            mime = "image/png"
        elif raw.startswith(b"GIF8"):
            mime = "image/gif"
        elif raw[:4] == b"RIFF" and raw[8:12] == b"WEBP":
            mime = "image/webp"
        if not mime:
            return [502, "text/plain", b"bad image"]
        return [200, mime, raw]
