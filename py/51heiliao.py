# 51黑料 FongMi 爬虫 v1.0.2（nl373，2026-12-01）
import re
import json
import base64
import urllib.parse
import gzip
import zlib
import html as html_mod
import random

TIMEOUT_MS = 8000
_IMG_KEY = b"f5d965df75336270"
_IMG_IV = b"97b60394abc2fbe1"
_BRAND = ""
_LINE_MAIN = "线路"
_LINE_FEED = "线路$$$沉浸连刷"

try:
    from base.spider import Spider as BaseSpider
except Exception:
    class BaseSpider(object):
        pass

_AES_SBOX = (
    0x63,0x7c,0x77,0x7b,0xf2,0x6b,0x6f,0xc5,0x30,0x01,0x67,0x2b,0xfe,0xd7,0xab,0x76,
    0xca,0x82,0xc9,0x7d,0xfa,0x59,0x47,0xf0,0xad,0xd4,0xa2,0xaf,0x9c,0xa4,0x72,0xc0,
    0xb7,0xfd,0x93,0x26,0x36,0x3f,0xf7,0xcc,0x34,0xa5,0xe5,0xf1,0x71,0xd8,0x31,0x15,
    0x04,0xc7,0x23,0xc3,0x18,0x96,0x05,0x9a,0x07,0x12,0x80,0xe2,0xeb,0x27,0xb2,0x75,
    0x09,0x83,0x2c,0x1a,0x1b,0x6e,0x5a,0xa0,0x52,0x3b,0xd6,0xb3,0x29,0xe3,0x2f,0x84,
    0x53,0xd1,0x00,0xed,0x20,0xfc,0xb1,0x5b,0x6a,0xcb,0xbe,0x39,0x4a,0x4c,0x58,0xcf,
    0xd0,0xef,0xaa,0xfb,0x43,0x4d,0x33,0x85,0x45,0xf9,0x02,0x7f,0x50,0x3c,0x9f,0xa8,
    0x51,0xa3,0x40,0x8f,0x92,0x9d,0x38,0xf5,0xbc,0xb6,0xda,0x21,0x10,0xff,0xf3,0xd2,
    0xcd,0x0c,0x13,0xec,0x5f,0x97,0x44,0x17,0xc4,0xa7,0x7e,0x3d,0x64,0x5d,0x19,0x73,
    0x60,0x81,0x4f,0xdc,0x22,0x2a,0x90,0x88,0x46,0xee,0xb8,0x14,0xde,0x5e,0x0b,0xdb,
    0xe0,0x32,0x3a,0x0a,0x49,0x06,0x24,0x5c,0xc2,0xd3,0xac,0x62,0x91,0x95,0xe4,0x79,
    0xe7,0xc8,0x37,0x6d,0x8d,0xd5,0x4e,0xa9,0x6c,0x56,0xf4,0xea,0x65,0x7a,0xae,0x08,
    0xba,0x78,0x25,0x2e,0x1c,0xa6,0xb4,0xc6,0xe8,0xdd,0x74,0x1f,0x4b,0xbd,0x8b,0x8a,
    0x70,0x3e,0xb5,0x66,0x48,0x03,0xf6,0x0e,0x61,0x35,0x57,0xb9,0x86,0xc1,0x1d,0x9e,
    0xe1,0xf8,0x98,0x11,0x69,0xd9,0x8e,0x94,0x9b,0x1e,0x87,0xe9,0xce,0x55,0x28,0xdf,
    0x8c,0xa1,0x89,0x0d,0xbf,0xe6,0x42,0x68,0x41,0x99,0x2d,0x0f,0xb0,0x54,0xbb,0x16
)
_AES_INV_SBOX = [0] * 256
for _i, _v in enumerate(_AES_SBOX):
    _AES_INV_SBOX[_v] = _i
_AES_INV_SBOX = tuple(_AES_INV_SBOX)
_AES_RCON = (0x01,0x02,0x04,0x08,0x10,0x20,0x40,0x80,0x1b,0x36)


def _aes_xtime(a):
    return (((a << 1) ^ 0x1b) & 0xff) if (a & 0x80) else ((a << 1) & 0xff)


def _aes_gmul(a, b):
    p = 0
    while b:
        if b & 1:
            p ^= a
        a = _aes_xtime(a)
        b >>= 1
    return p


_AES_M09 = tuple(_aes_gmul(i, 0x09) for i in range(256))
_AES_M0B = tuple(_aes_gmul(i, 0x0b) for i in range(256))
_AES_M0D = tuple(_aes_gmul(i, 0x0d) for i in range(256))
_AES_M0E = tuple(_aes_gmul(i, 0x0e) for i in range(256))


def _aes_expand_key(key):
    ek = list(key)
    for i in range(10):
        t = ek[-4:]
        t = t[1:] + t[:1]
        t = [_AES_SBOX[b] for b in t]
        t[0] ^= _AES_RCON[i]
        for _j in range(4):
            t = [t[k] ^ ek[-16+k] for k in range(4)]
            ek += t
    return [ek[i:i+16] for i in range(0, 176, 16)]


def _aes_decrypt_block(blk, rk):
    s = [a ^ b for a, b in zip(blk, rk[10])]
    for r in range(9, 0, -1):
        s = [s[0],s[13],s[10],s[7],s[4],s[1],s[14],s[11],s[8],s[5],s[2],s[15],s[12],s[9],s[6],s[3]]
        s = [_AES_INV_SBOX[b] for b in s]
        s = [a ^ b for a, b in zip(s, rk[r])]
        o = [0] * 16
        for c in range(4):
            a0, a1, a2, a3 = s[c*4], s[c*4+1], s[c*4+2], s[c*4+3]
            o[c*4] = _AES_M0E[a0] ^ _AES_M0B[a1] ^ _AES_M0D[a2] ^ _AES_M09[a3]
            o[c*4+1] = _AES_M09[a0] ^ _AES_M0E[a1] ^ _AES_M0B[a2] ^ _AES_M0D[a3]
            o[c*4+2] = _AES_M0D[a0] ^ _AES_M09[a1] ^ _AES_M0E[a2] ^ _AES_M0B[a3]
            o[c*4+3] = _AES_M0B[a0] ^ _AES_M0D[a1] ^ _AES_M09[a2] ^ _AES_M0E[a3]
        s = o
    s = [s[0],s[13],s[10],s[7],s[4],s[1],s[14],s[11],s[8],s[5],s[2],s[15],s[12],s[9],s[6],s[3]]
    s = [_AES_INV_SBOX[b] for b in s]
    return bytes(a ^ b for a, b in zip(s, rk[0]))


class FastAesCbc(object):
    def __init__(self, key, iv):
        self.rk = _aes_expand_key(key)
        self.iv = bytes(iv)

    def decrypt(self, data):
        out = bytearray()
        prev = self.iv
        for i in range(0, len(data) - 15, 16):
            blk = _aes_decrypt_block(data[i:i+16], self.rk)
            out += bytes(a ^ b for a, b in zip(blk, prev))
            prev = data[i:i+16]
        if not out:
            return b""
        pad = out[-1]
        if 1 <= pad <= 16 and bytes(out[-pad:]) == bytes([pad]) * pad:
            del out[-pad:]
        return bytes(out)


def format_remarks(brand="", meta=""):
    clean_meta = str(meta or "").strip()
    clean_meta = re.sub(r"[\r\n\t]+", " ", clean_meta).strip()
    if clean_meta:
        return "%s | %s" % (brand, clean_meta)
    return brand


class Spider(BaseSpider):
    def __init__(self):
        super(Spider, self).__init__()
        self.siteUrl = "https://jetyz1.wqbxlomb.cc"
        self.siteName = "51黑料"
        self.tgGroup = ""
        self.brandActor = ""
        self.brandDirector = ""
        self._crypto = None
        self._ua = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36"
        self.options = {}
        self.extend = ""
        self.cats = [
            ("AIfuli", "精选动漫"),
            ("AVnvyou", "AV女优"),
            ("bichiregua", "必吃热瓜"),
            ("bilujingping", "网黄专区"),
            ("gouxueduanju", "AI短剧"),
            ("jingxuanheji", "探花精选"),
            ("jinriheiliao", "今日黑料"),
            ("lieqizhongkou", "猎奇重口"),
            ("luanlunshequ", "乱伦社区"),
            ("shenghuoheiliao", "素人私拍"),
            ("toupaixiemi", "偷拍泄密"),
            ("wanghongheiliao", "明星网红"),
            ("xiaoyuanyinluan", "校园淫乱"),
            ("zhutidasai", "主题大赛")
        ]

    def init(self, extend=""):
        self.extend = extend or ""
        options = {}
        if isinstance(extend, dict):
            options = extend
        elif extend:
            try:
                options = json.loads(extend)
            except Exception:
                options = {}
        host = ""
        if isinstance(options, dict):
            host_raw = options.get("host") or options.get("web_url") or ""
            host = str(host_raw).strip()
        if not host and isinstance(extend, str):
            raw = extend.strip()
            if raw.startswith("http://") or raw.startswith("https://"):
                host = raw
        if host:
            host = host.rstrip("/")
            if host.startswith("http://") or host.startswith("https://"):
                self.siteUrl = host
        self.options = options
        return None

    def isVideoFormat(self, url):
        u = (url or "").lower()
        return u.endswith(".m3u8") or ".m3u8?" in u

    def manualVideoCheck(self):
        return False

    def destroy(self):
        self.options = {}
        return None

    def _to_int(self, v, default=1):
        try:
            return int(v)
        except Exception:
            return default

    def _fetch(self, target_url, referer=""):
        if not target_url:
            return {"code": 0, "text": "", "bytes": b"", "err": "", "final_url": ""}
        if target_url.startswith("//"):
            target_url = "https:" + target_url
        elif target_url.startswith("/"):
            target_url = self.siteUrl + target_url

        headers = {
            "User-Agent": self._ua,
            "Referer": referer if referer else (self.siteUrl + "/"),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            "Accept-Encoding": "gzip, deflate",
            "Connection": "keep-alive"
        }

        last_err = ""
        for attempt in range(2):
            try:
                resp = self.net.req(target_url, {
                    "headers": headers,
                    "timeout": TIMEOUT_MS,
                    "buffer": 3,
                })
            except Exception as e:
                last_err = str(e)
                if attempt == 0:
                    continue
                return {"code": -1, "text": "", "bytes": b"", "err": last_err, "final_url": target_url}
            if resp.get("error"):
                last_err = str(resp.get("error"))
                if attempt == 0:
                    continue
                return {"code": -1, "text": "", "bytes": b"", "err": last_err, "final_url": target_url}
            code = resp.get("code", 0)
            raw = resp.get("content", b"")
            if isinstance(raw, str):
                raw = raw.encode("utf-8")
            if not 200 <= code < 300:
                if code in (451, 403, 429) and attempt == 0:
                    continue
                try:
                    text = raw.decode("utf-8")
                except Exception:
                    text = raw.decode("latin1", errors="ignore")
                return {"code": code, "text": text, "bytes": b"", "err": "HTTP %s" % code, "final_url": target_url}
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
            return {"code": code, "text": text, "bytes": raw, "err": "", "final_url": target_url}

        return {"code": -1, "text": "", "bytes": b"", "err": last_err, "final_url": target_url}

    def _fetch_html(self, url, must_contain=None, referer=None):
        res = self._fetch(url, referer=referer)
        if res.get("code", 0) != 200:
            return ""
        html_data = res.get("text", "")
        if not must_contain or must_contain in html_data:
            return html_data
        return ""

    @staticmethod
    def _clean(text):
        if not text:
            return ""
        text = html_mod.unescape(text)
        return re.sub(r"<[^>]+>", "", text).strip()

    @staticmethod
    def _clean_ep_name(text):
        t = str(text or "").strip()
        t = t.replace("@@@", " ")
        t = re.sub(r"[$#\r\n\t]+", " ", t).strip()
        return t

    def _abs_url(self, url):
        if not url:
            return ""
        url = url.strip()
        if url.startswith("http"):
            return url
        if url.startswith("//"):
            return "https:" + url
        return urllib.parse.urljoin(self.siteUrl, url)

    @staticmethod
    def _mime_of(data):
        if data[:3] == b"\xff\xd8\xff":
            return "image/jpeg"
        if data[:4] == b"\x89PNG":
            return "image/png"
        if data[:4] == b"GIF8":
            return "image/gif"
        if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
            return "image/webp"
        return ""

    def _proxy_pic(self, url):
        url = self._abs_url(url)
        if not url:
            return ""
        try:
            return self.proxyUrl({"type": "img", "url": url})
        except Exception:
            return "%s@Referer=%s@User-Agent=%s" % (
                url,
                self.siteUrl + "/",
                urllib.parse.quote(self._ua, safe="")
            )

    def _parse_vod_list(self, html_data, feed=False):
        cards = []
        seen = set()
        if not html_data:
            return cards
        for m in re.finditer(r"<article[^>]*>(.*?)</article>", html_data, re.S | re.I):
            inner = m.group(1)
            am = re.search(r'href="(?:https?://[^"/]+)?/archives/(\d+)/"', inner)
            if not am:
                continue
            vid = am.group(1)
            if vid in seen:
                continue
            seen.add(vid)
            title = ""
            tm = re.search(r'alt="([^"]*)"', inner)
            if tm:
                title = self._clean(tm.group(1))
            if not title:
                continue
            pic = ""
            pm = re.search(r'z-image-loader-url="([^"]+)"', inner)
            if pm:
                pic = self._proxy_pic(pm.group(1))
            if feed:
                card_id = "feed/" + vid
            else:
                card_id = "vod/" + vid
            cards.append({
                "vod_id": card_id,
                "vod_name": title,
                "vod_pic": pic,
                "vod_remarks": format_remarks("", "现场实录"),
                "style": {"type": "rect", "ratio": 2.03}
            })
        return cards

    def _page(self, cards, pg, limit=30):
        pg = self._to_int(pg, 1)
        if pg < 1:
            pg = 1
        if not cards:
            return {"list": [], "page": pg, "pagecount": 1, "limit": limit, "total": 0}
        return {"list": cards, "page": pg, "pagecount": pg + 1, "limit": limit, "total": pg * len(cards) + 100}

    def _brand_head(self):
        host = self.siteUrl.replace("https://", "").replace("http://", "")
        return [
            "",
            "当前主站：" + host,
            "━" * 28,
            "━" * 7
        ]

    def _brand_content(self, title, type_name, vid, rec_names):
        lines = self._brand_head()
        lines.append("片名：" + title)
        if type_name:
            lines.append("分类：" + type_name)
        lines.append("片源：" + _BRAND)
        lines.append("编号：" + str(vid))
        if rec_names:
            lines.append("相关推荐：" + "、".join(rec_names[:6]))
        lines.append("━" * 7)
        lines.append(" | ")
        return "\n".join(lines)

    def _extract_players(self, html_data):
        players = []
        if not html_data:
            return players
        for m in re.finditer(r'<div class="dplayer"[^>]*>', html_data, re.I):
            tag = m.group(0)
            tm = re.search(r'data-video_title="([^"]*)"', tag)
            cm = re.search(r"data-config='([^']*)'", tag)
            if not cm:
                continue
            try:
                cfg = json.loads(cm.group(1).replace("\\/", "/"))
            except Exception:
                continue
            video = cfg.get("video") if isinstance(cfg, dict) else None
            if not isinstance(video, dict):
                continue
            url = str(video.get("url") or "").strip()
            if not url:
                continue
            title = self._clean(tm.group(1)) if tm else ""
            players.append((title, url))
        return players

    def _extract_recs(self, html_data, self_aid):
        recs = []
        if not html_data:
            return recs
        idx = html_data.find("相关文章推荐")
        if idx < 0:
            return recs
        win = html_data[idx:idx + 2000]
        cut_a = win.find("关键词")
        cut_b = win.find("post-entry-actions")
        cut = -1
        if cut_a >= 0 and cut_b >= 0:
            cut = cut_a if cut_a < cut_b else cut_b
        elif cut_a >= 0:
            cut = cut_a
        elif cut_b >= 0:
            cut = cut_b
        if cut >= 0:
            win = win[:cut]
        seen = set()
        md_pat = r"\[([^\]]+?)<br>\]\(<a[^>]*href=\"[^\"]*/archives/(\d+)/\)\""
        for m in re.finditer(md_pat, win):
            aid = m.group(2)
            if not aid or aid == self_aid or aid in seen:
                continue
            seen.add(aid)
            title = self._clean(m.group(1).replace("<br>", " "))
            if not title:
                continue
            recs.append((aid, title))
        an_pat = r'<a[^>]*href="[^"]*/archives/(\d+)/"[^>]*>([^<]*)</a>'
        for m in re.finditer(an_pat, win):
            aid = m.group(1)
            if not aid or aid == self_aid or aid in seen:
                continue
            seen.add(aid)
            title = self._clean(m.group(2))
            if not title:
                continue
            recs.append((aid, title))
        return recs

    def _extract_sub_links(self, html_data, self_aid):
        subs = []
        if not html_data:
            return subs
        start = html_data.find("post-content")
        if start < 0:
            return subs
        seg = html_data[start:start + 40000]
        seen = set()
        for m in re.finditer(r'<a[^>]*href="(?:https?://[^"/]+)?/archives/(\d+)/"[^>]*>([^<]*)</a>', seg):
            aid = m.group(1)
            if not aid or aid == self_aid or aid in seen:
                continue
            seen.add(aid)
            title = self._clean(m.group(2))
            subs.append((aid, title))
            if len(subs) >= 25:
                break
        return subs

    def _parse_detail(self, html_data, aid):
        title = ""
        tm = re.search(r'"headline":\s*"([^"]+)"', html_data)
        if tm:
            title = self._clean(tm.group(1))
        if not title:
            tm = re.search(r"<title>([^<]+)</title>", html_data, re.I)
            if tm:
                title = self._clean(tm.group(1))
                title = title.split(" - 51黑料网")[0].strip()
        desc = ""
        dm = re.search(r'<meta name="description" content="([^"]*)"', html_data)
        if dm:
            desc = self._clean(dm.group(1))
        section = ""
        sm = re.search(r'"articleSection":\s*"([^"]+)"', html_data)
        if sm:
            section = self._clean(sm.group(1))
        keywords = ""
        km = re.search(r'"keywords":\s*"([^"]*)"', html_data)
        if km:
            keywords = self._clean(km.group(1))
        pic = ""
        pm = re.search(r'<meta itemprop="image" content="([^"]+)"', html_data)
        if pm:
            pic = self._proxy_pic(pm.group(1))
        players = self._extract_players(html_data)
        recs = self._extract_recs(html_data, aid)
        subs = []
        if not players:
            subs = self._extract_sub_links(html_data, aid)
        return {
            "title": title,
            "desc": desc,
            "section": section,
            "keywords": keywords,
            "pic": pic,
            "players": players,
            "recs": recs,
            "subs": subs
        }

    def _detail(self, video_id):
        vid = str(video_id or "").strip()
        if not vid:
            return {"list": [], "msg": "缺少影片 ID"}
        if vid.startswith("feed/"):
            return self._feed_detail(vid[5:])
        if vid.startswith("vod/"):
            aid = vid[4:]
        elif re.match(r"^\d+$", vid):
            aid = vid
        else:
            return {"list": [], "msg": "无效的影片 ID"}
        if not aid:
            return {"list": [], "msg": "缺少影片 ID"}
        durl = "%s/archives/%s/" % (self.siteUrl, aid)
        html_data = self._fetch_html(durl, referer=self.siteUrl + "/")
        if not html_data:
            return {"list": [], "msg": "详情页拉取失败"}
        det = self._parse_detail(html_data, aid)
        title = det["title"] or aid
        rec_names = []
        for rec_aid, rec_title in det["recs"]:
            rec_names.append(rec_title)
        if det["desc"]:
            lines = self._brand_head()
            lines.append(det["desc"])
            lines.append("━" * 7)
            lines.append(" | ")
            content = "\n".join(lines)
        else:
            content = self._brand_content(title, det["section"], aid, rec_names)
        episodes = []
        players = det["players"]
        for i in range(len(players)):
            p_title, p_url = players[i]
            base = re.sub(r"\d+$", "", p_title).strip()
            if len(players) == 1:
                name = base if base else title
            else:
                name = base + " P" + str(i + 1) if base else "P" + str(i + 1)
            name = self._clean_ep_name(name)
            if not name:
                name = "P" + str(i + 1)
            value = "vod/" + aid + "/" + str(i)
            episodes.append(name + "$" + value)
        for rec_aid, rec_title in det["recs"]:
            name = self._clean_ep_name(rec_title)
            if not name:
                continue
            value = "vod/" + rec_aid + "/0@@@" + name
            episodes.append(name + "$" + value)
        if not episodes:
            for sub_aid, sub_title in det["subs"]:
                name = self._clean_ep_name(sub_title)
                if not name:
                    name = "子帖" + sub_aid
                value = "vod/" + sub_aid + "/0@@@" + name
                episodes.append(name + "$" + value)
        if not episodes:
            episodes.append("正片$vod/" + aid + "/0")
        vod = {
            "vod_id": vid,
            "vod_name": title,
            "vod_pic": det["pic"],
            "vod_bg": det["pic"],
            "vod_background": det["pic"],
            "vod_banner": det["pic"],
            "vod_remarks": format_remarks("", "现场实录"),
            "vod_actor": self.brandActor,
            "vod_director": self.brandDirector,
            "vod_content": content,
            "vod_play_from": _LINE_MAIN,
            "vod_play_url": "#".join(episodes),
            "style": {"type": "rect", "ratio": 2.03}
        }
        if det["section"]:
            vod["type_name"] = det["section"]
        if det["keywords"]:
            vod["vod_tag"] = det["keywords"].replace(",", "、")
        return {"list": [vod]}

    def _feed_detail(self, aid):
        aid = str(aid or "").strip()
        if not aid:
            return {"list": [], "msg": "缺少影片 ID"}
        durl = "%s/archives/%s/" % (self.siteUrl, aid)
        html_data = self._fetch_html(durl, referer=self.siteUrl + "/")
        if not html_data:
            return {"list": [], "msg": "详情页拉取失败"}
        det = self._parse_detail(html_data, aid)
        title = det["title"] or aid
        if det["desc"]:
            lines = self._brand_head()
            lines.append(det["desc"])
            lines.append("━" * 7)
            lines.append(" | ")
            content = "\n".join(lines)
        else:
            rec_names = []
            for rec_aid, rec_title in det["recs"]:
                rec_names.append(rec_title)
            content = self._brand_content(title, det["section"], aid, rec_names)
        pool = self._sample_pool(aid)
        episodes = []
        first_title = self._clean_ep_name(title)
        if not first_title:
            first_title = aid
        episodes.append("01 · " + first_title + "$vod/" + aid + "/0@@@" + first_title)
        seq = 2
        for pool_aid, pool_title, _pool_pic in pool:
            seq_str = ("0" + str(seq)) if seq < 10 else str(seq)
            name = self._clean_ep_name(pool_title)
            if not name:
                continue
            value = "vod/" + pool_aid + "/0@@@" + name
            episodes.append(seq_str + " · " + name + "$" + value)
            seq += 1
        vod = {
            "vod_id": "feed/" + aid,
            "vod_name": "🔥 沉浸连刷·" + title,
            "vod_pic": det["pic"],
            "vod_bg": det["pic"],
            "vod_background": det["pic"],
            "vod_banner": det["pic"],
            "vod_remarks": format_remarks("", "现场实录"),
            "vod_actor": self.brandActor,
            "vod_director": self.brandDirector,
            "vod_content": content,
            "vod_play_from": _LINE_FEED,
            "vod_play_url": "#".join(episodes) + "$$$" + "#".join(episodes),
            "style": {"type": "rect", "ratio": 2.03}
        }
        if det["section"]:
            vod["type_name"] = "沉浸连刷"
        return {"list": [vod]}

    def _sample_pool(self, exclude_aid):
        pool = []
        seen = set()
        seen.add(str(exclude_aid))
        sources = []
        home_html = self._fetch_html(self.siteUrl + "/", referer=self.siteUrl + "/")
        sources.append(home_html)
        slugs = []
        for slug, _name in self.cats:
            slugs.append(slug)
        random.shuffle(slugs)
        cat_html = self._fetch_html("%s/category/%s/" % (self.siteUrl, slugs[0]), referer=self.siteUrl + "/")
        sources.append(cat_html)
        for html_data in sources:
            cards = self._parse_vod_list(html_data)
            for card in cards:
                card_id = str(card.get("vod_id") or "")
                if not card_id.startswith("vod/"):
                    continue
                card_aid = card_id[4:]
                if card_aid in seen:
                    continue
                seen.add(card_aid)
                pool.append((card_aid, str(card.get("vod_name") or ""), str(card.get("vod_pic") or "")))
        random.shuffle(pool)
        return pool[:30]

    def detailContent(self, ids):
        if not ids:
            return {"list": []}
        responses = [self._detail(video_id) for video_id in ids]
        for response in responses:
            if not response.get("list"):
                return {"list": [], "msg": response.get("msg", "详情解析失败")}
        return {**responses[0], "list": [item for response in responses for item in response["list"]]}

    def playerContent(self, flag, id, vipFlags):
        if not isinstance(vipFlags, list):
            vipFlags = []
        raw_id = str(id or "").strip()
        if "@@@" in raw_id:
            raw_id = raw_id.split("@@@", 1)[0]
        headers = {
            "User-Agent": self._ua,
            "Referer": self.siteUrl + "/",
            "Origin": self.siteUrl
        }
        aid = ""
        index = 0
        m = re.match(r"^vod/(\d+)/(\d+)$", raw_id)
        if m:
            aid = m.group(1)
            index = int(m.group(2))
        elif re.match(r"^\d+$", raw_id):
            aid = raw_id
            index = 0
        elif raw_id.startswith("http") and self.isVideoFormat(raw_id):
            return {"parse": 0, "url": raw_id, "header": headers}
        else:
            return {"parse": 0, "msg": "无效的播放 ID"}
        durl = "%s/archives/%s/" % (self.siteUrl, aid)
        html_data = self._fetch_html(durl, referer=self.siteUrl + "/")
        if not html_data:
            return {"parse": 0, "msg": "详情页拉取失败"}
        players = self._extract_players(html_data)
        if index < 0 or index >= len(players):
            return {"parse": 0, "msg": "播放地址未返回"}
        url = players[index][1]
        if url and self.isVideoFormat(url):
            return {"parse": 0, "url": url, "header": headers}
        return {"parse": 0, "msg": "播放地址未返回"}

    def homeContent(self, filter):
        classes = []
        classes.append({"type_id": "feed_stream", "type_name": "🔥 沉浸连刷"})
        for tid, name in self.cats:
            classes.append({"type_id": tid, "type_name": name})
        result = {"class": classes}
        if filter:
            result["filters"] = {}
        return result

    def homeVideoContent(self):
        html_data = self._fetch_html(self.siteUrl + "/", must_contain="/archives/")
        cards = self._parse_vod_list(html_data)
        return {"list": cards}

    def categoryContent(self, tid, pg, filter, extend):
        pg = self._to_int(pg, 1)
        if pg < 1:
            pg = 1
        if str(tid) == "feed_stream":
            pool = self._sample_pool("")
            cards = []
            for pool_aid, pool_title, pool_pic in pool:
                cards.append({
                    "vod_id": "feed/" + pool_aid,
                    "vod_name": pool_title,
                    "vod_pic": pool_pic,
                    "vod_remarks": format_remarks("", "现场实录"),
                    "style": {"type": "rect", "ratio": 2.03}
                })
            return self._page(cards, pg)
        if pg <= 1:
            url = "%s/category/%s/" % (self.siteUrl, tid)
        else:
            url = "%s/category/%s/%d/" % (self.siteUrl, tid, pg)
        html_data = self._fetch_html(url, must_contain="/archives/")
        cards = self._parse_vod_list(html_data)
        return self._page(cards, pg)

    def searchContent(self, key, quick, pg="1"):
        pg = self._to_int(pg, 1)
        if pg < 1:
            pg = 1
        kw = urllib.parse.quote(str(key or "").strip())
        if not kw:
            return self._page([], pg)
        if pg <= 1:
            url = "%s/search/%s/" % (self.siteUrl, kw)
        else:
            url = "%s/search/%s/%d/" % (self.siteUrl, kw, pg)
        html_data = self._fetch_html(url, must_contain="/archives/")
        cards = self._parse_vod_list(html_data)
        return self._page(cards, pg)

    def action(self, action):
        return {"msg": "不支持此操作"}

    def liveContent(self, url=""):
        return {"list": []}

    def _native_decrypt(self, raw):
        if self._crypto is None:
            try:
                from java import jclass
                self._crypto = jclass("com.github.catvod.utils.Crypto")
            except Exception:
                self._crypto = False
        if not self._crypto:
            raise RuntimeError("native crypto unavailable")
        data_b64 = base64.b64encode(raw).decode("ascii")
        key = _IMG_KEY.decode("ascii")
        iv = _IMG_IV.decode("ascii")
        res = self._crypto.aes("AES/CBC", False, data_b64, True, key, iv, True)
        if not isinstance(res, str):
            raise ValueError("native crypto bad return")
        if res.startswith("String:"):
            raise ValueError(res[:120])
        return base64.b64decode(res)

    def proxy(self, params):
        if not isinstance(params, dict):
            params = {}
        url = str(params.get("url", "") or "").strip()
        if not url.startswith("http"):
            return [400, "text/plain", b"bad url"]
        try:
            resp = self.net.req(url, {
                "headers": {
                    "User-Agent": self._ua,
                    "Referer": self.siteUrl + "/",
                    "Accept": "*/*"
                },
                "timeout": TIMEOUT_MS,
                "buffer": 3
            })
        except Exception:
            return [502, "text/plain", b"proxy fetch failed"]
        if resp.get("error"):
            return [502, "text/plain", b"proxy fetch failed"]
        code = resp.get("code", 0)
        if not 200 <= code < 300:
            return [502, "text/plain", b"proxy upstream error"]
        raw = resp.get("content", b"")
        if isinstance(raw, str):
            raw = raw.encode("utf-8")
        if len(raw) > 20 * 1024 * 1024:
            return [502, "text/plain", b"body over 20MiB"]
        mime = self._mime_of(raw)
        if mime:
            return [200, mime, raw]
        if len(raw) % 16 != 0:
            return [404, "text/plain", b"bad image data"]
        try:
            dec = self._native_decrypt(raw)
        except Exception:
            try:
                dec = FastAesCbc(_IMG_KEY, _IMG_IV).decrypt(raw)
            except Exception:
                return [404, "text/plain", b"bad image data"]
        mime = self._mime_of(dec)
        if not mime:
            return [404, "text/plain", b"bad image magic"]
        return [200, mime, dec]




# --- bf net shim (engine did not provide self.net) ---
class _BfNet(object):
    def req(self, url, opts=None):
        import urllib.request as _u
        opts = opts or {}
        headers = opts.get('headers') or {}
        try:
            timeout = float(opts.get('timeout') or 15000) / 1000.0
        except Exception:
            timeout = 15.0
        if timeout <= 0:
            timeout = 15.0
        try:
            req = _u.Request(url, headers={str(k): str(v) for k, v in headers.items()})
            with _u.urlopen(req, timeout=timeout) as r:
                return {'code': r.getcode(), 'content': r.read(), 'headers': dict(r.headers), 'error': ''}
        except Exception as exc:
            code = getattr(exc, 'code', -1)
            try:
                code = int(code)
            except Exception:
                code = -1
            return {'code': code, 'content': b'', 'headers': {}, 'error': str(exc)}


_bf_orig_init = Spider.init


def _bf_init(self, options=None):
    _bf_orig_init(self, options)
    if not getattr(self, 'net', None):
        self.net = _BfNet()


Spider.init = _bf_init
# --- end bf net shim ---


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


for _bf_name in ('_fetch', '_get', '_fetch_text', '_http', '_fetch_page'):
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
    "\u8774\u8776\u5f71\u89c6",
    "\u8774\u8776\u4e13\u7ebf",
    "\u8774\u8776\u6781\u901f\u4e13\u7ebf",
    "\u8774\u8776\u4e13\u5c5e\u7ebf\u8def",
    "\u8774\u8776",
    "@tv" "share23",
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
_BF_CF_PORTS = {"1443", "", "80", "443", "8080", "8443", "2052", "2053", "2082", "2083",
                "2086", "2087", "2095", "2096", "8880"}
_BF_SELF_HOSTS = ("tvboxsaber.dpdns.org", "raw.githubusercontent.com", "jsdelivr.net")
_BF_BLOCKED_HOSTS = ("www.grko8wh.vip", "www.uqhf6f3.vip", "www.91yhdm.com",
                      "mp4-cdn77.xvideos-cdn.com", "clean.5568999.cc.cd")
_BF_MEDIA_MODE = {}
_BF_PLAYER_UA = ("Mozilla/5.0 (Linux; Android 12; TV) AppleWebKit/537.36 "
                 "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")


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
