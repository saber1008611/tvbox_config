import json
import re
import urllib.request
import urllib.parse
import urllib.error

try:
    from base.spider import Spider as BaseSpider
except Exception:
    class BaseSpider(object):
        def init(self, extend=""):
            pass
        def getName(self):
            return ""
        def getProxyUrl(self):
            return "http://127.0.0.1:9978/proxy?do=py"
        def isVideoFormat(self, url):
            return False
        def manualVideoCheck(self):
            return False
        def destroy(self):
            pass
        def localProxy(self, param):
            return [404, "text/plain", "", None]


class Spider(BaseSpider):
    def __init__(self):
        super().__init__()
        self._base = "https://daga88n.com"
        self.UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36"
        self._headers = {"User-Agent": self.UA, "Referer": self._base + "/"}
        self._pic_cache = {}
        self._info = {}
        self._opener = urllib.request.build_opener(urllib.request.ProxyHandler())
        self._page_cache = {}
        self._detail_cache = {}

    def init(self, extend=""):
        pass

    def getName(self):
        return "萝莉窝"

    def getDependence(self):
        return ""

    def getCache(self, key):
        return None

    def setCache(self, key, value):
        return "fail"

    def delCache(self, key):
        return "fail"

    def _fetch(self, url, timeout=20):
        try:
            req = urllib.request.Request(url, headers=self._headers)
            with self._opener.open(req, timeout=timeout) as r:
                return r.read().decode("utf-8", "ignore")
        except Exception:
            return ""

    def _fetch_cached(self, url, timeout=10, ttl=120):
        try:
            import time as _time
            now = _time.time()
            ent = self._page_cache.get(url)
            if ent and now - ent[0] < ttl:
                return ent[1]
            html = self._fetch(url, timeout=timeout)
            if html:
                if len(self._page_cache) > 200:
                    self._page_cache.clear()
                self._page_cache[url] = (now, html)
            return html
        except Exception:
            return self._fetch(url, timeout=timeout)

    def _pics_of(self, vods):
        out = []
        for v in vods:
            try:
                info = self._info.get(v.get("vod_id") or "")
                if info and info.get("pic"):
                    out.append(info["pic"])
            except Exception:
                pass
        return out

    def _prefetch_pics(self, urls):
        try:
            import threading as _th
            def _run():
                try:
                    import concurrent.futures as _cf
                    def _one(u):
                        try:
                            if u and u not in self._pic_cache:
                                raw = self._fetch_bytes(u, timeout=10)
                                if raw:
                                    mime = self._mime(raw) or "image/jpeg"
                                    if len(self._pic_cache) < 300:
                                        self._pic_cache[u] = [200, mime, raw, {}]
                        except Exception:
                            pass
                    with _cf.ThreadPoolExecutor(max_workers=6) as _ex:
                        list(_ex.map(_one, urls))
                except Exception:
                    pass
            _th.Thread(target=_run, daemon=True).start()
        except Exception:
            pass

    def _warm_list(self, lst, next_url=None):
        try:
            self._prefetch_pics(self._pics_of(lst[:24]))
            if next_url:
                import threading as _th
                _th.Thread(target=lambda: self._fetch_cached(next_url, timeout=10, ttl=120), daemon=True).start()
        except Exception:
            pass
        return lst

    def _fetch_bytes(self, url, timeout=15):
        try:
            req = urllib.request.Request(url, headers=self._headers)
            with self._opener.open(req, timeout=timeout) as r:
                return r.read()
        except Exception:
            pass
        try:
            import requests
            r = requests.get(url, headers=self._headers, timeout=timeout)
            if r.content:
                return r.content
        except Exception:
            pass
        return b""

    def _mime(self, data):
        if data[:3] == b"\xff\xd8\xff":
            return "image/jpeg"
        if data[:8] == b"\x89PNG\r\n\x1a\n":
            return "image/png"
        if data[:6] in (b"GIF87a", b"GIF89a"):
            return "image/gif"
        return ""

    def _proxy_pic_url(self, pic):
        if not pic or pic.startswith("http://127.0.0.1"):
            return pic
        base = ""
        try:
            base = self.getProxyUrl() or ""
        except Exception:
            base = ""
        if not base:
            base = "http://127.0.0.1:9978/proxy?do=py"
        sep = "&" if "?" in base else "?"
        return "%s%stype=pic&url=%s" % (base, sep, urllib.parse.quote(pic, safe=""))

    def _resolve(self, base_url, ref):
        if ref.startswith("http://") or ref.startswith("https://"):
            return ref
        if ref.startswith("/"):
            p = urllib.parse.urlparse(base_url)
            return "%s://%s%s" % (p.scheme, p.netloc, ref)
        return urllib.parse.urljoin(base_url, ref)

    def localProxy(self, params):
        try:
            if not isinstance(params, dict):
                return [404, "text/plain", b"Not Found", {}]
            url = (params.get("url") or params.get("pic") or "").strip()
            if not url or url.startswith("http://127.0.0.1"):
                return [404, "text/plain", b"Not Found", {}]
            if url in self._pic_cache:
                return self._pic_cache[url]
            raw = self._fetch_bytes(url, timeout=15)
            if not raw:
                return [404, "text/plain", b"Not Found", {}]
            mime = self._mime(raw) or "image/jpeg"
            res = [200, mime, raw, {}]
            if len(self._pic_cache) < 300:
                self._pic_cache[url] = res
            return res
        except Exception:
            return [404, "text/plain", b"Not Found", {}]

    def proxy(self, param):
        return self.localProxy(param)

    def _parse_cards(self, html):
        out = []
        seen = set()
        for m in re.finditer(r'<a href="/index\.php/vod/play/id/(\d+)/sid/1/nid/1\.html" class="video-item">(.*?)</a>', html, re.S):
            vid = m.group(1)
            if vid in seen:
                continue
            seen.add(vid)
            blk = m.group(2)
            pic = re.search(r'data-src="([^"]+)"', blk)
            pic = pic.group(1) if pic else ""
            title = re.search(r'<div class="video-desc[^>]*>([^<]+)</div>', blk)
            title = title.group(1).strip() if title else ""
            dur = re.search(r'video-item-tag-duration">([^<]+)</span>', blk)
            dur = dur.group(1).strip() if dur else ""
            vip = "video-item-tag-is-vip" in blk
            m3u8 = pic.replace("/1.xxoo", "/index.m3u8") if pic else ""
            self._info[vid] = {"title": title, "pic": pic, "duration": dur, "vip": vip, "m3u8": m3u8}
            out.append({
                "vod_id": vid,
                "vod_name": title,
                "vod_pic": self._proxy_pic_url(pic),
                "vod_remarks": ("VIP·" + dur) if vip else dur,
            })
        return out

    def homeContent(self, filter):
        cats = [
            {"type_id": "score_122", "type_name": "爱看"},
            {"type_id": "122", "type_name": "最新视频"},
            {"type_id": "hits_122", "type_name": "最多播放"},
            {"type_id": "64", "type_name": "萝莉"},
            {"type_id": "113", "type_name": "国外萝莉"},
            {"type_id": "67", "type_name": "乱伦"},
            {"type_id": "66", "type_name": "人兽"},
            {"type_id": "65", "type_name": "猎奇"},
        ]
        tagmap = [("姐妹系列", "105"), ("真实插入", "99"), ("精品嫩穴", "118"), ("日本鬼父", "115"), ("福建兄妹", "112"), ("真实破处", "121"), ("小马大车", "126"), ("暗网视频", "127"), ("雏鸟系列", "129"), ("国外小美女", "120"), ("中东女孩", "135"), ("紫色面具", "130"), ("小表妹", "133"), ("T先生", "134"), ("精选萝莉", "138"), ("口交内射", "139"), ("农村系列", "141"), ("幼儿园", "142"), ("泰国兄妹", "143"), ("母女双飞", "144"), ("羚羊系列", "146"), ("赵小贝", "147"), ("足交", "149"), ("越南妹子", "148"), ("邻家小妹", "150"), ("泰国家庭监控", "152"), ("母女系列", "145"), ("正太系列", "153"), ("国内人兽", "128"), ("媲美欣", "102"), ("哄骗处女自慰", "117"), ("畜生老师", "131"), ("韩国N号房", "132"), ("印度强奸", "137"), ("无毛处女", "140"), ("颜值超高", "tag_颜值"), ("美国格林童话", "tag_美国"), ("东南亚萝莉", "tag_东南亚"), ("父女", "tag_父女"), ("母子", "tag_母子"), ("家庭", "tag_家庭"), ("台湾姐妹", "tag_台湾姐妹"), ("发育不错的", "tag_发育"), ("痴迷系列", "tag_痴迷系列"), ("陈子欣荡漾", "tag_陈子欣"), ("白胖子", "tag_白胖子"), ("黄胖子", "tag_黄胖子"), ("张婉莹合集", "tag_张婉莹合集"), ("激萌小萝莉", "tag_激萌小萝莉"), ("我本系列", "tag_我本系列"), ("初中生", "tag_初中生"), ("家庭作业系列", "tag_家庭作业系列"), ("qq招嫖小学生", "tag_小学生"), ("少女罗智莹", "tag_罗智莹"), ("叫床严重", "tag_叫床"), ("江陵舍大叔", "tag_大叔"), ("九岁嫩女陈曦", "tag_九岁"), ("四五六年级", "tag_年级"), ("暑假不停操", "tag_暑假不停操"), ("小嫩女高云烁", "tag_小嫩女高云烁"), ("小明", "tag_小明"), ("农科系列", "tag_农科系列")]
        have = set()
        for c in cats:
            have.add(c["type_name"])
        for name, tid in tagmap:
            if name not in have:
                have.add(name)
                cats.append({"type_id": tid, "type_name": name})
        try:
            import concurrent.futures as _cf
            urls = [self._base + "/",
                    "%s/index.php/vod/type/id/122.html" % self._base,
                    "%s/index.php/vod/type/id/122/page/2.html" % self._base,
                    "%s/index.php/vod/type/id/122/page/3.html" % self._base]
            with _cf.ThreadPoolExecutor(max_workers=4) as _ex:
                htmls = list(_ex.map(lambda u: self._fetch_cached(u, timeout=10, ttl=120), urls))
            recs = []
            seen = set()
            for html in htmls:
                for v in self._parse_cards(html):
                    if v["vod_id"] not in seen:
                        seen.add(v["vod_id"])
                        recs.append(v)
            self._prefetch_pics(self._pics_of(recs[:24]))
            return {"class": cats, "list": recs, "filters": {}}
        except Exception:
            return {"class": cats, "list": [], "filters": {}}

    def categoryContent(self, tid, pg, filter, extend):
        try:
            pg = int(pg or 1)
        except Exception:
            pg = 1
        try:
            if str(tid).startswith("tag_"):
                q = urllib.parse.quote(str(tid)[4:])
                if pg <= 1:
                    url = "%s/index.php/vod/search.html?wd=%s" % (self._base, q)
                else:
                    url = "%s/index.php/vod/search/page/%d.html?wd=%s" % (self._base, pg, q)
                nxt = "%s/index.php/vod/search/page/%d.html?wd=%s" % (self._base, pg + 1, q)
                html = self._fetch_cached(url, timeout=10, ttl=120)
                lst = self._warm_list(self._parse_cards(html), nxt)
                return {"list": lst, "page": pg, "pagecount": 9999, "limit": 90, "total": 999999}
            if str(tid).startswith("hits_"):
                cid = str(tid)[5:]
                if pg <= 1:
                    url = "%s/index.php/vod/type/id/%s/by/hits.html" % (self._base, cid)
                else:
                    url = "%s/index.php/vod/type/id/%s/page/%d/by/hits.html" % (self._base, cid, pg)
                nxt = "%s/index.php/vod/type/id/%s/page/%d/by/hits.html" % (self._base, cid, pg + 1)
                html = self._fetch_cached(url, timeout=10, ttl=120)
                pages = re.findall(r'/index.php/vod/type/id/%s/page/([0-9]+).html' % cid, html)
                pagecount = max([int(p) for p in pages]) if pages else 1
                lst = self._warm_list(self._parse_cards(html), nxt if pg < pagecount else None)
                return {"list": lst, "page": pg, "pagecount": pagecount, "limit": 90, "total": 999999}
            if str(tid).startswith("score_"):
                cid = str(tid)[6:]
                if pg <= 1:
                    url = "%s/index.php/vod/type/id/%s/by/score.html" % (self._base, cid)
                else:
                    url = "%s/index.php/vod/type/id/%s/page/%d/by/score.html" % (self._base, cid, pg)
                nxt = "%s/index.php/vod/type/id/%s/page/%d/by/score.html" % (self._base, cid, pg + 1)
                html = self._fetch_cached(url, timeout=10, ttl=120)
                pages = re.findall(r'/index.php/vod/type/id/%s/page/([0-9]+).html' % cid, html)
                pagecount = max([int(p) for p in pages]) if pages else 1
                lst = self._warm_list(self._parse_cards(html), nxt if pg < pagecount else None)
                return {"list": lst, "page": pg, "pagecount": pagecount, "limit": 90, "total": 999999}
            if str(tid) == "0":
                html = self._fetch_cached(self._base + "/", timeout=10, ttl=120)
                lst = self._warm_list(self._parse_cards(html))
                return {"list": lst, "page": pg, "pagecount": 1, "limit": 90, "total": 999999}
            if pg <= 1:
                url = "%s/index.php/vod/type/id/%s.html" % (self._base, tid)
            else:
                url = "%s/index.php/vod/type/id/%s/page/%d.html" % (self._base, tid, pg)
            nxt = "%s/index.php/vod/type/id/%s/page/%d.html" % (self._base, tid, pg + 1)
            html = self._fetch_cached(url, timeout=10, ttl=120)
            pages = re.findall(r'/index\.php/vod/type/id/%s/page/(\d+)\.html' % tid, html)
            pagecount = max([int(p) for p in pages]) if pages else 1
            lst = self._warm_list(self._parse_cards(html), nxt if pg < pagecount else None)
            return {"list": lst, "page": pg, "pagecount": pagecount, "limit": 90, "total": 999999}
        except Exception:
            return {"list": [], "page": pg, "pagecount": 1, "limit": 90, "total": 999999}

    def _play_m3u8(self, vid):
        html = self._fetch_cached("%s/index.php/vod/play/id/%s/sid/1/nid/1.html" % (self._base, vid), timeout=15, ttl=300)
        if not html:
            return "", "", "", False
        i = html.find("var player_aaaa=")
        if i >= 0:
            js = html[i + len("var player_aaaa="):]
            depth = 0
            for j, c in enumerate(js):
                if c == "{":
                    depth += 1
                elif c == "}":
                    depth -= 1
                    if depth == 0:
                        try:
                            d = json.loads(js[:j + 1])
                            url = str(d.get("url") or "")
                            if url:
                                return url, html, "", False
                        except Exception:
                            pass
                        break
        pic = ""
        pm = re.search(r'video-before-ad[^>]*background-image:\s*url\(([^)]+)\)', html)
        if pm:
            pic = pm.group(1).strip()
        if not pic:
            pm = re.search(r'mac_history_set[^>]*data-pic="([^"]+)"', html)
            if pm:
                pic = pm.group(1)
        if not pic:
            pm = re.search(r'(https?://[^\s"\'<>]*?1\.xxoo)', html)
            if pm:
                pic = pm.group(1)
        if pic:
            return pic.replace("/1.xxoo", "/index.m3u8"), html, pic, True
        return "", html, "", True

    def detailContent(self, ids):
        vid = str(ids[0]) if ids else ""
        try:
            import time as _time
            ent = self._detail_cache.get(vid)
            if ent and _time.time() - ent[0] < 300:
                return {"list": [ent[1]]}
            info = self._info.get(vid, {})
            m3u8, html, pic, vip = self._play_m3u8(vid)
            title = info.get("title", "")
            if not title and html:
                tm = re.search(r'<title>在线播放(.+?) 第1集', html)
                if tm:
                    title = tm.group(1).strip()
            if not pic:
                pic = info.get("pic", "")
            if not m3u8:
                m3u8 = info.get("m3u8", "")
            dur = info.get("duration", "")
            if vip:
                remarks = ("VIP·" + dur) if dur else "VIP"
            else:
                remarks = dur
            vod = {
                "vod_id": vid,
                "vod_name": title or vid,
                "vod_pic": self._proxy_pic_url(pic),
                "vod_remarks": remarks,
                "vod_play_from": "高清",
                "vod_play_url": "正片$%s" % m3u8,
            }
            if len(self._detail_cache) > 200:
                self._detail_cache.clear()
            self._detail_cache[vid] = (_time.time(), vod)
            return {"list": [vod]}
        except Exception:
            return {"list": [{"vod_id": vid, "vod_name": vid, "vod_pic": "", "vod_remarks": "", "vod_play_from": "高清", "vod_play_url": ""}]}

    def _relay_url(self, real_url):
        try:
            import threading as _th
            import urllib.parse as _up
            srv = getattr(self, "_relay_srv", None)
            if srv is None:
                import http.server as _hs
                import socketserver as _ss
                spider = self

                class _H(_hs.BaseHTTPRequestHandler):
                    def log_message(self, *a):
                        pass

                    def _serve(self, head_only=False):
                        try:
                            import urllib.parse as _up2
                            q = _up2.parse_qs(_up2.urlparse(self.path).query)
                            target = (q.get("u") or [""])[0]
                            typ = (q.get("t") or ["raw"])[0]
                            if not target:
                                self.send_response(404)
                                self.end_headers()
                                return
                            if typ == "m3u8":
                                raw = ""
                                try:
                                    cache = getattr(spider, "_m3u8_cache", None) or {}
                                    raw = cache.get(target, "")
                                except Exception:
                                    raw = ""
                                if not raw:
                                    raw = spider._fetch(target, timeout=12)
                                if not raw:
                                    self.send_response(502)
                                    self.end_headers()
                                    return
                                port = int(getattr(spider, "_relay_port", 0) or 0)
                                body = spider._rewrite_m3u8_relay(raw, target, port)
                                data = body.encode("utf-8")
                                self.send_response(200)
                                self.send_header("Content-Type", "application/vnd.apple.mpegurl")
                                self.send_header("Content-Length", str(len(data)))
                                self.end_headers()
                                if not head_only:
                                    self.wfile.write(data)
                                return
                            data = spider._fetch_bytes(target, timeout=12)
                            if not data:
                                self.send_response(502)
                                self.end_headers()
                                return
                            self.send_response(200)
                            if target.endswith(".ts"):
                                self.send_header("Content-Type", "video/MP2T")
                            else:
                                self.send_header("Content-Type", "application/octet-stream")
                            self.send_header("Content-Length", str(len(data)))
                            self.send_header("Accept-Ranges", "bytes")
                            self.end_headers()
                            if not head_only:
                                self.wfile.write(data)
                        except Exception:
                            try:
                                self.send_response(502)
                                self.end_headers()
                            except Exception:
                                pass

                    def do_GET(self):
                        self._serve(False)

                    def do_HEAD(self):
                        self._serve(True)

                class _Srv(_ss.ThreadingTCPServer):
                    daemon_threads = True
                    allow_reuse_address = True

                srv = _Srv(("127.0.0.1", 0), _H)
                self._relay_srv = srv
                self._relay_port = int(srv.server_address[1])
                _th.Thread(target=srv.serve_forever, daemon=True).start()
            port = int(getattr(self, "_relay_port", 0) or 0)
            if not port:
                return real_url
            return "http://127.0.0.1:%d/play.m3u8?t=m3u8&u=%s" % (port, _up.quote(real_url, safe=""))
        except Exception:
            return real_url

    def _rewrite_m3u8_relay(self, text, base_url, port):
        import urllib.parse as _up
        out = []
        for line in text.splitlines():
            s = line.strip()
            if not s:
                out.append(line)
                continue
            if s.startswith("#EXT-X-KEY"):
                m = re.search(r'URI="([^"]+)"', s)
                if m:
                    absu = self._resolve(base_url, m.group(1))
                    s = s[:m.start(1)] + "http://127.0.0.1:%d/key.key?t=raw&u=%s" % (port, _up.quote(absu, safe="")) + s[m.end(1):]
                out.append(s)
                continue
            if s.startswith("#"):
                out.append(line)
                continue
            absu = self._resolve(base_url, s)
            if absu.endswith(".m3u8"):
                out.append("http://127.0.0.1:%d/play.m3u8?t=m3u8&u=%s" % (port, _up.quote(absu, safe="")))
            else:
                out.append("http://127.0.0.1:%d/seg.ts?t=raw&u=%s" % (port, _up.quote(absu, safe="")))
        return "\n".join(out)

    def _resolve_variant(self, m3u8_url):
        try:
            raw = self._fetch_cached(m3u8_url, timeout=15, ttl=60)
            if not raw or "#EXTINF" in raw:
                if raw:
                    if not hasattr(self, "_m3u8_cache"):
                        self._m3u8_cache = {}
                    self._m3u8_cache[m3u8_url] = raw
                return m3u8_url
            for line in raw.splitlines():
                s = line.strip()
                if s and not s.startswith("#"):
                    vurl = self._resolve(m3u8_url, s)
                    vraw = self._fetch(vurl, timeout=15)
                    if vraw:
                        if not hasattr(self, "_m3u8_cache"):
                            self._m3u8_cache = {}
                        self._m3u8_cache[vurl] = vraw
                    return vurl
            return m3u8_url
        except Exception:
            return m3u8_url

    def playerContent(self, flag, id, vipFlags, *args, **kwargs):
        url = str(id or "")
        m = re.search(r'https?://[^\s"\']+?\.m3u8[^\s"\']*', url)
        if m:
            real = self._resolve_variant(m.group(0))
            relay = self._relay_url(real)
            return {"parse": 0, "url": relay, "header": {"Referer": self._base + "/", "User-Agent": ""}}
        vid = re.sub(r"\D", "", url)
        if vid:
            m3u8, _, _, _ = self._play_m3u8(vid)
            if m3u8:
                real = self._resolve_variant(m3u8)
                relay = self._relay_url(real)
                return {"parse": 0, "url": relay, "header": {"Referer": self._base + "/", "User-Agent": ""}}
        return {"parse": 0, "url": "", "header": ""}

    def searchContent(self, key, quick, pg=1):
        try:
            pg = int(pg or 1)
        except Exception:
            pg = 1
        try:
            q = urllib.parse.quote(key)
            if pg <= 1:
                url = "%s/index.php/vod/search.html?wd=%s" % (self._base, q)
            else:
                url = "%s/index.php/vod/search/page/%d.html?wd=%s" % (self._base, pg, q)
            html = self._fetch(url, timeout=10)
            return {"list": self._parse_cards(html), "page": pg, "pagecount": 9999, "limit": 90, "total": 999999}
        except Exception:
            return {"list": [], "page": pg, "pagecount": 1, "limit": 90, "total": 999999}

    def isVideoFormat(self, url):
        return False

    def manualVideoCheck(self):
        return False

    def destroy(self):
        pass
