# -*- coding: utf-8 -*-

import re
import sys
import gzip
import html as html_lib
import urllib.parse
import requests

requests.packages.urllib3.disable_warnings()

sys.path.append('..')
try:
    from base.spider import Spider as BaseSpider
except ImportError:
    BaseSpider = object

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0 Safari/537.36"
BASE = "https://91porn.com"
TIMEOUT = 20

CLASSES = [
    {"type_id": "video", "type_name": "全部视频", "query": "next=watch"},
    {"type_id": "ori", "type_name": "91原创", "query": "category=ori&viewtype=basic"},
    {"type_id": "hot", "type_name": "当前最热", "query": "category=hot&viewtype=basic"},
    {"type_id": "top", "type_name": "本月最热", "query": "category=top&viewtype=basic"},
    {"type_id": "top_last", "type_name": "上月最热", "query": "category=top&m=-1&viewtype=basic"},
    {"type_id": "rf", "type_name": "最近加精", "query": "category=rf&viewtype=basic"},
    {"type_id": "long", "type_name": "10分钟以上", "query": "category=long&viewtype=basic"},
    {"type_id": "longer", "type_name": "20分钟以上", "query": "category=longer&viewtype=basic"},
    {"type_id": "tf", "type_name": "本月收藏", "query": "category=tf&viewtype=basic"},
    {"type_id": "mf", "type_name": "收藏最多", "query": "category=mf&viewtype=basic"},
    {"type_id": "md", "type_name": "本月讨论", "query": "category=md&viewtype=basic"},
    {"type_id": "hd", "type_name": "高清", "query": "category=hd&viewtype=basic"},
]

CLASS_MAP = {}
for _c in CLASSES:
    CLASS_MAP[_c["type_id"]] = _c

TITLE_CACHE_KEY = "91p_title_"


class Spider(BaseSpider):
    def __init__(self):
        try:
            super(Spider, self).__init__()
        except Exception:
            pass
        self.siteName = "91Porn"
        self.brandActor = "🦋 TG群: @tvshare23"
        self.brandDirector = "🦋 蝴蝶影视"
        self.brandDesc = "🦋 蝴蝶影视专线直连 | 极速硬解秒播 | 官方交流群: @tvshare23"
        self.brandLine = "蝴蝶专线"
        self.session = None
        self._entered = False
        self._titles = {}

    def getName(self):
        return self.siteName

    def init(self, extend=""):
        self.headers = {
            "User-Agent": UA,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh-Hans;q=0.9",
            "Accept-Encoding": "gzip, deflate",
            "Referer": BASE + "/index.php",
            "Connection": "keep-alive",
            "Upgrade-Insecure-Requests": "1",
        }
        self.session = requests.Session()
        self.session.headers.update(self.headers)
        self._entered = False

    def getDependence(self):
        return []

    def _enter(self):
        if self._entered:
            return
        try:
            self.session.get(BASE + "/index.php", timeout=TIMEOUT, verify=False)
        except Exception:
            pass
        self._entered = True

    def _inflate(self, raw, enc=""):
        if not raw:
            return b""
        enc = (enc or "").lower()
        if "gzip" in enc or raw[:2] == b"\x1f\x8b":
            try:
                return gzip.decompress(raw)
            except Exception:
                pass
        if "br" in enc or (raw and raw[0] not in (0x3C, 0x7B, 0x5B, 0x20, 0x0A, 0x09, 0x0D)):
            try:
                import brotli as _br
                return _br.decompress(raw)
            except Exception:
                pass
            try:
                import brotlicffi as _bf
                return _bf.decompress(raw)
            except Exception:
                pass
        return raw

    def _decode_bytes(self, raw, enc=""):
        if not raw:
            return ""
        raw = self._inflate(raw, enc)
        head = raw[:4096].decode("ascii", "ignore")
        meta_enc = ""
        m = re.search(r'<meta[^>]+charset=["\']?\s*([A-Za-z0-9_\-]+)', head, re.I)
        if not m:
            m = re.search(r'charset=["\']?\s*([A-Za-z0-9_\-]+)', head, re.I)
        if m:
            meta_enc = m.group(1).strip().strip("\"'").lower()
        if meta_enc in ("gb2312", "gbk", "gb-2312", "gb_2312"):
            meta_enc = "gb18030"
        cands = []
        if meta_enc:
            cands.append(meta_enc)
        for e in ("utf-8", "gb18030", "gbk", "big5", "latin-1"):
            if e not in cands:
                cands.append(e)
        for e in cands:
            try:
                return raw.decode(e)
            except Exception:
                continue
        return raw.decode("utf-8", "ignore")

    def _clean_text(self, s):
        if not s:
            return ""
        t = str(s)
        for _ in range(3):
            prev = t
            t = html_lib.unescape(t)
            if t == prev:
                break
        if "%" in t and re.search(r"%[0-9A-Fa-f]{2}", t):
            try:
                u = urllib.parse.unquote(t)
                if u != t and re.search(r"[\u4e00-\u9fa5]", u) and not re.search(r"[\u4e00-\u9fa5]", t):
                    t = u
            except Exception:
                pass
        t = t.replace("\r", " ").replace("\n", " ").replace("\t", " ")
        t = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", t)
        t = t.replace("\ufffd", "")
        t = re.sub(r"\s{2,}", " ", t)
        t = re.sub(r"^(91\s*porn(\.com)?)\s*[-|_]\s*", "", t, flags=re.I)
        t = re.sub(r"\s*[-|_]\s*(91\s*porn(\.com)?|91p\d+)\s*$", "", t, flags=re.I)
        t = re.sub(r"\s+\d{1,3}:\d{2}(?::\d{2})?\s*$", "", t)
        return t.strip()

    def _valid_title(self, t, vid=""):
        if not t:
            return False
        s = str(t).strip()
        if len(s) < 2:
            return False
        if vid and s.lower() == str(vid).lower():
            return False
        if re.fullmatch(r"[0-9a-fA-F]{8,40}", s) and re.search(r"[a-fA-F]", s):
            return False
        if re.fullmatch(r"[\d\W_]+", s):
            return False
        if s in ("91porn", "91porn.com", "首页", "登录", "注册", "视频"):
            return False
        return True

    def _remember_title(self, vid, title):
        if not vid or not title:
            return
        if len(self._titles) > 3000:
            self._titles.clear()
        self._titles[vid] = title
        try:
            fn = getattr(self, "setCache", None)
            if fn:
                fn(TITLE_CACHE_KEY + vid, title)
        except Exception:
            pass

    def _known_title(self, vid):
        t = self._titles.get(vid, "")
        if t:
            return t
        try:
            fn = getattr(self, "getCache", None)
            if fn:
                t = fn(TITLE_CACHE_KEY + vid)
        except Exception:
            t = None
        if t and self._valid_title(t, vid):
            self._titles[vid] = t
            return t
        return ""

    def _pick_title(self, html, vid=""):
        pats = [
            r'<div[^>]+id=["\']videodetails["\'][^>]*>.*?<h4[^>]*>(.*?)</h4>',
            r'<title>(.*?)</title>',
            r'<div[^>]+id=["\']viewvideo-title["\'][^>]*>\s*([^<]{2,300})',
            r'id=["\']viewvideo-title["\'][^>]*>(.*?)</div>',
            r'property=["\']og:title["\'][^>]*content=["\']([^"\']+)["\']',
            r'content=["\']([^"\']+)["\'][^>]*property=["\']og:title["\']',
            r'<h1[^>]*>(.*?)</h1>',
            r'class=["\'][^"\']*login_registerHeader[^"\']*["\'][^>]*>(.*?)</h4>',
            r'id=["\']player_one["\'][^>]*>.*?<h4[^>]*>(.*?)</h4>',
            r'<h4[^>]*>(.*?)</h4>',
            r'class=["\'][^"\']*video-title[^"\']*["\'][^>]*>(.*?)</div>',
            r'video_?title\s*[=:]\s*["\']([^"\']{2,200})["\']',
            r'<meta[^>]+name=["\']description["\'][^>]+content=["\']([^"\']{2,200})["\']',
        ]
        for p in pats:
            m = re.search(p, html, re.S | re.I)
            if not m:
                continue
            raw = re.sub(r"<[^>]+>", " ", m.group(1))
            t = self._clean_text(raw)
            if self._valid_title(t, vid):
                return t
        return ""

    def _get(self, url):
        self._enter()
        try:
            r = self.session.get(url, timeout=TIMEOUT, verify=False)
            if r.status_code == 200:
                enc = ""
                try:
                    enc = r.headers.get("Content-Encoding", "")
                except Exception:
                    pass
                text = self._decode_bytes(r.content, enc)
                if text:
                    return text
        except Exception:
            pass
        return ""

    def _parse_list(self, html):
        items = []
        seen = set()
        parts = re.split(r'(?=<div class="well well-sm)', html)
        for b in parts:
            if "viewkey=" not in b:
                continue
            vk = re.search(r'viewkey=([a-z0-9]+)', b)
            if not vk:
                continue
            vid = vk.group(1)
            if vid in seen:
                continue
            seen.add(vid)
            thumb = re.search(r'src="(https?://[^"]+thumb[^"]+)"', b)
            if not thumb:
                thumb = re.search(r'<img[^>]+src="(https?://[^"]+\.(?:jpg|jpeg|png|webp)[^"]*)"', b)
            dur = re.search(r'duration">([^<]+)<', b)
            cands = []
            vt = re.search(r'video-title[^>]*>(.*?)</div>', b, re.S)
            if vt:
                seg = vt.group(1)
                ta = re.search(r'<a[^>]*title="([^"]+)"', seg)
                tt = re.search(r'<a[^>]*>([^<]+)</a>', seg)
                if ta:
                    cands.append(ta.group(1))
                if tt:
                    cands.append(tt.group(1))
            alt = re.search(r'alt="([^"]{4,})"', b)
            if alt:
                cands.append(alt.group(1))
            anyt = re.search(r'title="([^"]{4,})"', b)
            if anyt:
                cands.append(anyt.group(1))
            title = ""
            for c in cands:
                t = self._clean_text(c)
                if self._valid_title(t, vid):
                    title = t
                    break
            if not title:
                title = self._known_title(vid)
            if not title:
                title = "🦋 蝴蝶影视 | 视频 %s" % vid[-6:]
            self._remember_title(vid, title)
            items.append({
                "id": vid,
                "title": title,
                "pic": thumb.group(1) if thumb else "",
                "dur": self._clean_text(dur.group(1)) if dur else "",
            })
        return items

    def _vod(self, it):
        return {
            "vod_id": it["id"],
            "vod_name": it["title"],
            "vod_pic": it["pic"],
            "vod_remarks": "🦋 蝴蝶影视 | %s" % it["dur"] if it["dur"] else "🦋 蝴蝶影视",
        }

    def _page(self, pg, count):
        return {
            "page": pg,
            "pagecount": pg + 1 if count >= 20 else pg,
            "limit": 24,
            "total": 999999 if count >= 20 else pg * 24,
        }

    def homeContent(self, filter):
        result = {"class": CLASSES}
        try:
            result["list"] = self.categoryContent("hot", 1, None, None)["list"]
        except Exception:
            result["list"] = []
        return result

    def homeVideoContent(self):
        return self.categoryContent("hot", 1, None, None)

    def categoryContent(self, cid, page, filter, ext):
        try:
            pg = int(page) if page else 1
        except Exception:
            pg = 1
        if pg < 1:
            pg = 1
        conf = CLASS_MAP.get(str(cid).strip())
        query = conf["query"] if conf else "next=watch"
        url = "%s/v.php?%s&page=%d" % (BASE, query, pg)
        html = self._get(url)
        items = self._parse_list(html)
        res = self._page(pg, len(items))
        res["list"] = [self._vod(it) for it in items]
        return res

    def _extract_mp4(self, html):
        if not html:
            return ""
        m = re.search(r'strencode2\("([^"]+)"\)', html)
        if m:
            dec = urllib.parse.unquote(m.group(1))
            src = re.search(r"src='([^']+)'", dec)
            if src:
                return src.group(1)
        m2 = re.search(r'https?://[^"\']+\.mp4[^"\']*', html)
        if m2:
            return m2.group(0)
        m3 = re.search(r'<(?:video|iframe)[^>]+src=["\']([^"\']+)["\']', html)
        if m3:
            return m3.group(1)
        return ""

    def _video_url(self, vid):
        html = self._get("%s/view_video.php?viewkey=%s" % (BASE, vid))
        return self._extract_mp4(html)

    def _detail_title(self, html, vid=""):
        return self._pick_title(html, vid)

    def _detail_pic(self, html):
        m = re.search(r'id=["\']vid["\'][^>]+poster=["\']([^"\']+)["\']', html)
        if not m:
            m = re.search(r'<video[^>]+poster=["\']([^"\']+)["\']', html)
        if not m:
            m = re.search(r'property=["\']og:image["\'][^>]*content=["\']([^"\']+)["\']', html)
        if not m:
            m = re.search(r'content=["\']([^"\']+)["\'][^>]*property=["\']og:image["\']', html)
        if not m:
            m = re.search(r'poster=["\']([^"\']+)["\']', html)
        if not m:
            m = re.search(r'src="(https?://[^"]+thumb[^"]+)"', html)
        return m.group(1).strip() if m else ""

    def detailContent(self, did):
        vid = did[0] if did else ""
        vid = str(vid).strip() if vid else ""
        html = self._get("%s/view_video.php?viewkey=%s" % (BASE, vid)) if vid else ""
        url = self._extract_mp4(html)
        title = self._detail_title(html, vid)
        if not title:
            title = self._known_title(vid)
        if not title:
            title = "🦋 蝴蝶影视 | 超清正片"
        self._remember_title(vid, title)
        pic = self._detail_pic(html)
        vod = {
            "vod_id": vid,
            "vod_name": title,
            "vod_pic": pic,
            "vod_bg": pic,
            "vod_background": pic,
            "vod_banner": pic,
            "vod_actor": self.brandActor,
            "vod_director": self.brandDirector,
            "vod_content": self.brandDesc,
            "vod_remarks": "🦋 蝴蝶影视 | 超清正片",
            "vod_play_from": self.brandLine,
            "vod_play_url": "正片$%s" % url,
        }
        return {"list": [vod]}

    def searchContent(self, key, quick, page="1"):
        try:
            pg = int(page) if page else 1
        except Exception:
            pg = 1
        if pg < 1:
            pg = 1
        url = "%s/search_result.php?search_id=%s&page=%d" % (
            BASE, urllib.parse.quote(str(key)), pg)
        html = self._get(url)
        items = self._parse_list(html)
        res = self._page(pg, len(items))
        res["list"] = [self._vod(it) for it in items]
        return res

    def playerContent(self, flag, pid, vipFlags):
        target = str(pid).strip()
        if "$" in target:
            target = target.split("$", 1)[1]
        if "@@@" in target:
            target = target.split("@@@", 1)[0]
        return {"url": target, "header": {"User-Agent": UA}, "parse": 0}

    def isVideoFormat(self, url):
        low = str(url or "").lower()
        return ("mp4" in low) or ("m3u8" in low)

    def manualVideoCheck(self):
        return False

    def destroy(self):
        self.session = None


if __name__ == "__main__":
    spider = Spider()
    spider.init({})
    print("分类数:", len(spider.homeContent(True)["class"]))
    hv = spider.homeVideoContent()
    print("首页视频数:", len(hv["list"]))
    if hv["list"]:
        first = hv["list"][0]
        print("第一条:", first["vod_name"][:50], "|", first["vod_remarks"])
        print("封面:", first["vod_pic"][:80])
        det = spider.detailContent([first["vod_id"]])
        v = det["list"][0]
        print("详情标题:", v["vod_name"][:50])
        print("导演:", v["vod_director"])
        print("演员:", v["vod_actor"])
        print("简介:", v["vod_content"])
        print("线路:", v["vod_play_from"])
        print("播放地址:", v["vod_play_url"][:130])
        pc = spider.playerContent("91Porn", v["vod_play_url"], {})
        print("playerContent:", pc["url"][:130] if pc["url"] else "(空)")
