#  · iXXX-XnX蜘蛛

import html
import http.client
import json
import re
import ssl
import urllib.error
import urllib.parse
import urllib.request
import zlib

try:
    from base.spider import Spider as BaseSpider
except Exception:

    class BaseSpider(object):
        def getCache(self, key):
            return None

        def setCache(self, key, value):
            return "fail"

        def delCache(self, key):
            return "fail"


SITE_NAME = "iXXX-XnX"
DEFAULT_HOST = "https://ixxx-xnx.click"
USER_AGENT = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1"
ASPECT = 1.33
PAGE_SIZE = 60
BAR28 = "━" * 28
BAR7 = "━" * 7
GROUP_LINE = "iXXX-XnX"

CATEGORIES = [
    ("zAdd", "全部", "zAdd"),
    ("tits", "乳房", "tits"),
    ("blowjob", "口交", "blowjob"),
    ("big-tits", "巨乳", "big tits"),
    ("big-ass", "大屁股", "big ass"),
    ("hardcore", "重口味", "hardcore"),
    ("asian", "亚洲", "asian"),
    ("amateur", "素人", "amateur"),
    ("big-dick", "大鸡巴", "big dick"),
    ("milf", "熟女", "milf"),
    ("creampie", "内射", "creampie"),
    ("cumshot", "射精", "cumshot"),
    ("model", "模特", "model"),
    ("babe", "美女", "babe"),
    ("anal", "肛交", "anal"),
    ("cock-riding", "骑乘", "cock riding"),
    ("tit-fucking", "乳交", "tit fucking"),
    ("doggystyle", "后入式", "doggystyle"),
    ("brunette", "棕发", "brunette"),
    ("petite", "娇小", "petite"),
    ("young", "年轻", "young"),
    ("blonde", "金发", "blonde"),
    ("cum-on-ass", "射臀", "cum on ass"),
    ("boobs", "奶子", "boobs"),
    ("japanese", "日本", "japanese"),
    ("deepthroat", "深喉", "deepthroat"),
    ("group-sex", "群交", "group sex"),
    ("cum-on-tits", "射奶", "cum on tits"),
    ("sexy", "性感", "sexy"),
    ("orgasm", "高潮", "orgasm"),
    ("black-cock", "黑人巨根", "black cock"),
    ("licking", "舔舐", "licking"),
    ("homemade", "自拍", "homemade"),
    ("rough", "粗暴", "rough"),
    ("cowgirl", "女牛仔", "cowgirl"),
    ("interracial", "跨种族", "interracial"),
    ("small-tits", "贫乳", "small tits"),
    ("facial-cumshot", "颜射", "facial cumshot"),
    ("cum-on-pussy", "射穴", "cum on pussy"),
    ("threesome", "三人行", "threesome"),
    ("pov", "第一视角", "pov"),
    ("natural-tits", "天然巨乳", "natural tits"),
    ("indian", "印度", "indian"),
    ("pussy-licking", "舔穴", "pussy licking"),
    ("masturbation", "自慰", "masturbation"),
    ("oral-sex", "口活", "oral sex"),
    ("latin", "拉丁", "latin"),
    ("shaved-pussy", "白虎", "shaved pussy"),
    ("pornstar", "AV明星", "pornstar"),
    ("pussy-fingering", "指插", "pussy fingering"),
    ("reality", "真实", "reality"),
    ("wife", "人妻", "wife"),
    ("fingering", "指交", "fingering"),
    ("handjob", "打手枪", "handjob"),
    ("slut", "荡妇", "slut"),
    ("jerking", "打飞机", "jerking"),
    ("ass-licking", "舔臀", "ass licking"),
    ("ebony", "黑人", "ebony"),
    ("horny", "发情", "horny"),
    ("compilation", "合集", "compilation"),
    ("lesbian", "女同", "lesbian"),
    ("cum-in-mouth", "口爆", "cum in mouth"),
    ("fetish", "恋物", "fetish"),
    ("chinese", "中国", "chinese"),
    ("stepmom", "继母", "stepmom"),
    ("ass-to-mouth", "臀口", "ass to mouth"),
    ("couple", "情侣", "couple"),
    ("cute", "可爱", "cute"),
    ("skinny", "骨感", "skinny"),
    ("tied", "被绑", "tied"),
    ("old-and-young", "老少配", "old and young"),
    ("sex-toys", "性玩具", "sex toys"),
    ("tattoo", "纹身", "tattoo"),
    ("squirting", "潮吹", "squirting"),
    ("family-sex", "家庭性爱", "family sex"),
    ("girlfriend", "女友", "girlfriend"),
    ("hairy-pussy", "毛穴", "hairy pussy"),
    ("naughty", "调皮", "naughty"),
    ("lingerie", "内衣", "lingerie"),
    ("gangbang", "轮奸", "gangbang"),
    ("table", "桌子", "table"),
    ("solo", "单人", "solo"),
    ("public", "公共场合", "public"),
    ("european", "欧洲", "european"),
    ("reverse-cowgirl", "反向女牛仔", "reverse cowgirl"),
    ("swallow", "吞精", "swallow"),
    ("domination", "支配", "domination"),
    ("moaning", "呻吟", "moaning"),
    ("huge-cock", "巨根", "huge cock"),
    ("massage", "按摩", "massage"),
    ("dildo", "假阳具", "dildo"),
    ("kissing", "接吻", "kissing"),
    ("stockings", "丝袜", "stockings"),
    ("fun", "欢乐", "fun"),
    ("outdoors", "野外", "outdoors"),
    ("redhead", "红发", "redhead"),
    ("stepsister", "继姐妹", "stepsister"),
    ("toys", "玩具", "toys"),
    ("beautiful", "美丽", "beautiful"),
    ("orgy", "淫乱派对", "orgy"),
    ("double-penetration", "双插", "double penetration"),
    ("closeup", "特写", "closeup"),
    ("russian", "俄罗斯", "russian"),
    ("double-blowjob", "双口交", "double blowjob"),
    ("cuckold", "绿帽", "cuckold"),
    ("submission", "臣服", "submission"),
    ("high-heels", "高跟鞋", "high heels"),
    ("erotic", "情色", "erotic"),
    ("stepdad", "继父", "stepdad"),
    ("stripping", "脱衣舞", "stripping"),
    ("bdsm", "SM调教", "bdsm"),
    ("casting", "试镜", "casting"),
    ("stepdaughter", "继女", "stepdaughter"),
    ("voyeur", "偷窥", "voyeur"),
    ("stepbrother", "继兄", "stepbrother"),
    ("anal-orgasm", "肛交高潮", "anal orgasm"),
    ("femdom", "女主", "femdom"),
    ("dirty-talk", "淫语", "dirty talk"),
    ("panties", "内裤", "panties"),
    ("pretty", "漂亮", "pretty"),
    ("american", "美国", "american"),
    ("sport", "运动", "sport"),
    ("party", "派对", "party"),
    ("juicy", "多汁", "juicy"),
    ("college", "校园", "college"),
    ("gorgeous", "艳丽", "gorgeous"),
    ("sweet", "甜美", "sweet"),
    ("69", "69式", "69"),
    ("bondage", "捆绑", "bondage"),
    ("shower", "淋浴", "shower"),
    ("bubble-butt", "蜜桃臀", "bubble butt"),
    ("nude", "裸体", "nude"),
    ("thai", "泰国", "thai"),
    ("webcam", "摄像头", "webcam"),
    ("office", "办公室", "office"),
    ("teacher", "教师", "teacher"),
    ("innocent", "清纯", "innocent"),
    ("18-year-old", "18岁", "18-year-old"),
    ("housewife", "家庭主妇", "housewife"),
    ("piercing", "穿孔", "piercing"),
    ("spanish", "西班牙", "spanish"),
    ("uniform", "制服", "uniform"),
    ("romantic", "浪漫", "romantic"),
    ("ass-worship", "恋臀", "ass worship"),
    ("ball-licking", "舔蛋", "ball licking"),
    ("facesitting", "坐脸", "facesitting"),
    ("czech", "捷克", "czech"),
    ("glasses", "眼镜", "glasses"),
    ("punishment", "惩罚", "punishment"),
    ("long-hair", "长发", "long hair"),
    ("3d", "3D", "3d"),
    ("money", "金钱", "money"),
    ("ffm", "两女一男", "ffm"),
    ("humiliation", "羞辱", "humiliation"),
    ("sofa", "沙发", "sofa"),
    ("british", "英国", "british"),
    ("oiled", "抹油", "oiled"),
    ("german", "德国", "german"),
    ("vibrator", "振动棒", "vibrator"),
    ("hotel", "酒店", "hotel"),
    ("pantyhose", "连裤袜", "pantyhose"),
    ("foot-fetish", "恋足", "foot fetish"),
    ("korean", "韩国", "korean"),
    ("interview", "采访", "interview"),
    ("french", "法国", "french"),
    ("bedroom", "卧室", "bedroom"),
    ("bukkake", "多人颜射", "bukkake"),
    ("foursome", "四人行", "foursome"),
    ("bitch", "贱货", "bitch"),
    ("doll", "洋娃娃", "doll"),
    ("philippine", "菲律宾", "philippine"),
    ("doctor", "医生", "doctor"),
    ("bikini", "比基尼", "bikini"),
    ("kitchen", "厨房", "kitchen"),
    ("exotic", "异域风情", "exotic"),
    ("upskirt", "裙底", "upskirt"),
    ("short-hair", "短发", "short hair"),
    ("pool", "泳池", "pool"),
    ("bathroom", "浴室", "bathroom"),
    ("softcore", "软色情", "softcore"),
    ("cfnm", "着衣女裸男", "cfnm"),
    ("nurse", "护士", "nurse"),
    ("gonzo", "纪实", "gonzo"),
    ("private", "私密", "private"),
    ("crazy", "疯狂", "crazy"),
    ("brazilian", "巴西", "brazilian"),
    ("club", "夜店", "club"),
    ("secretary", "秘书", "secretary"),
    ("on-knees", "跪姿", "on knees"),
    ("pickup", "搭讪", "pickup"),
    ("peeing", "撒尿", "peeing"),
    ("mini-skirt", "超短裙", "mini skirt"),
    ("brutal", "残暴", "brutal"),
    ("pigtails", "双马尾", "pigtails"),
    ("cum-swapping", "换精", "cum swapping"),
    ("cameltoe", "骆驼趾", "cameltoe"),
    ("dorm", "宿舍", "dorm"),
    ("latex", "乳胶", "latex"),
    ("blue-eyes", "蓝眼睛", "blue eyes"),
    ("19-year-old", "19岁", "19-year-old"),
    ("long-legs", "长腿", "long legs"),
    ("hungarian", "匈牙利", "hungarian"),
    ("campus", "校园风", "campus"),
    ("schoolgirl", "女学生", "schoolgirl"),
    ("puffynips", "凸乳头", "puffynips"),
]

CATEGORY_NAMES = dict([(s, z) for s, z, _e in CATEGORIES])
SLUGS = set(CATEGORY_NAMES)
NAME_TO_SLUG = dict([(z.strip().lower(), s) for s, z, _e in CATEGORIES])
NAME_TO_SLUG.update(dict([(e.strip().lower(), s) for s, _z, e in CATEGORIES]))

CARD_RE = re.compile(r'<a class="thumb-image" href="/video/([^"/]+)/"[^>]*>([\s\S]*?)</a>')
DUR_RE = re.compile(r"<span>([^<]*)</span>")
IMG_RE = re.compile(r'<img[^>]+src="([^"]+)"')
TITLE_RE = re.compile(r'<div class="thumb-info">([^<]*)</div>')
ALT_RE = re.compile(r'alt="([^"]*)"')
H1_RE = re.compile(r"<h1[^>]*>([^<]+)</h1>")
TITLE_TAG_RE = re.compile(r"<title>(.*?)</title>")
POSTER_RE = re.compile(r'<video[^>]*poster="([^"]+)"')
SOURCE_RE = re.compile(r'<source[^>]*src="([^"]+)"')
TAGLINK_RE = re.compile(r'href="/category/([A-Za-z0-9\-]+)/"')
PAGA_RE = re.compile(r'<ul class="paga">([\s\S]*?)</ul>')
PAGENUM_RE = re.compile(r">(\d+)</a>")
YEAR_RE = re.compile(r"\((19\d\d|20\d\d)\)")


def _clean(text):
    if not text:
        return ""
    text = html.unescape(text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def _strip_tags(text):
    if not text:
        return ""
    text = re.sub(r"<[^>]*>", "", text)
    return _clean(text)


def _clean_ep_name(text):
    text = _clean(text)
    text = text.replace("$", "＄").replace("#", "＃")
    return text


def _abs_url(url, host):
    url = (url or "").strip()
    if url.startswith("//"):
        return "https:" + url
    if url.startswith("/"):
        return host + url
    return url


class Spider(BaseSpider):
    def __init__(self, *args, **kwargs):
        try:
            super(Spider, self).__init__(*args, **kwargs)
        except Exception:
            try:
                super(Spider, self).__init__()
            except Exception:
                pass
        self.host = DEFAULT_HOST
        self.proxy_base = ""
        self.ctx = ssl.create_default_context()
        self.ctx.check_hostname = False
        self.ctx.verify_mode = ssl.CERT_NONE

    def init(self, extend=""):
        self.host = DEFAULT_HOST
        self.proxy_base = ""
        ext = extend
        if isinstance(ext, str) and ext.strip():
            ext_s = ext.strip()
            if ext_s.startswith("http"):
                self.host = ext_s.rstrip("/")
                return
            try:
                ext = json.loads(ext_s)
            except Exception:
                ext = {}
        if isinstance(ext, dict):
            h = ext.get("host") or ext.get("domain") or ""
            if isinstance(h, str) and h.startswith("http"):
                self.host = h.rstrip("/")
            pb = ext.get("proxy_base") or ""
            if isinstance(pb, str):
                self.proxy_base = pb

    def getName(self):
        return SITE_NAME

    def isVideoFormat(self, url):
        if not isinstance(url, str):
            return False
        low = url.lower()
        try:
            parts = urllib.parse.urlparse(low)
        except Exception:
            return False
        if parts.path.endswith("/video.php") and "video=" in parts.query:
            return True
        u = low.split("?")[0]
        return (
            u.endswith(".m3u8")
            or u.endswith(".mp4")
            or u.endswith(".mkv")
            or u.endswith(".ts")
            or u.endswith(".flv")
            or u.endswith(".avi")
            or u.endswith(".mov")
            or u.endswith(".webm")
        )

    def manualVideoCheck(self):
        return False

    def _fetch(self, url, headers=None, data=None):
        hdrs = {
            "User-Agent": USER_AGENT,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9",
            "Accept-Encoding": "gzip",
        }
        if headers:
            hdrs.update(headers)
        best = (0, "")
        for attempt in range(2):
            try:
                req = urllib.request.Request(url, data=data, headers=hdrs)
                with urllib.request.urlopen(req, context=self.ctx, timeout=5) as resp:
                    chunks = []
                    complete = True
                    try:
                        while True:
                            c = resp.read(8192)
                            if not c:
                                break
                            chunks.append(c)
                    except http.client.IncompleteRead as e:
                        complete = False
                        if e.partial:
                            chunks.append(e.partial)
                    raw = b"".join(chunks)
                    if resp.headers.get("Content-Encoding") == "gzip" and raw:
                        try:
                            raw = zlib.decompress(raw, 16 + zlib.MAX_WBITS)
                        except Exception:
                            d = zlib.decompressobj(16 + zlib.MAX_WBITS)
                            try:
                                raw = d.decompress(raw)
                            except Exception:
                                raw = b""
                            complete = False
                    text = raw.decode("utf-8", "ignore")
                    if len(text) > len(best[1]):
                        best = (resp.status, text)
                    if complete:
                        return best
            except urllib.error.HTTPError as e:
                code = e.code
                try:
                    body = e.read().decode("utf-8", "ignore")
                except Exception:
                    body = ""
                if code in (451, 403, 429) and attempt == 0:
                    continue
                return (code, body)
            except Exception:
                pass
        return best

    def _parse_cards(self, html_text):
        items = []
        seen = set()
        for m in CARD_RE.finditer(html_text):
            slug = m.group(1)
            if slug in seen:
                continue
            chunk = m.group(2)
            im = IMG_RE.search(chunk)
            pic = _abs_url(im.group(1), self.host) if im else ""
            if not pic:
                continue
            dm = DUR_RE.search(chunk)
            dur = _clean(dm.group(1)) if dm else ""
            tm = TITLE_RE.search(chunk)
            title = _clean(tm.group(1)) if tm else ""
            if not title:
                am = ALT_RE.search(chunk)
                title = _clean(am.group(1)) if am else ""
            if not title:
                title = slug.replace("-", " ").strip()
            if not title:
                title = "视频"
            seen.add(slug)
            remarks = ""
            if dur:
                remarks += " | " + dur
            items.append(
                {
                    "vod_id": slug + "@@" + dur,
                    "vod_name": title,
                    "vod_pic": pic,
                    "vod_remarks": remarks,
                    "style": {"type": "rect", "ratio": ASPECT},
                }
            )
        return items

    def _page_no(self, pg):
        try:
            pg = int(pg)
        except (TypeError, ValueError):
            pg = 1
        if pg < 1:
            pg = 1
        return pg

    def _pagecount(self, html_text, pg, item_count):
        pm = PAGA_RE.search(html_text)
        if pm:
            nums = []
            for p in PAGENUM_RE.findall(pm.group(1)):
                try:
                    nums.append(int(p))
                except ValueError:
                    continue
            if nums:
                return max([pg] + nums)
        if item_count >= PAGE_SIZE:
            return pg + 1
        return pg

    def homeContent(self, filter=False):
        classes = [{"type_id": slug, "type_name": zh} for slug, zh, _e in CATEGORIES[:100]]
        result = {"class": classes}
        if filter:
            result["filters"] = {}
        return result

    def homeVideoContent(self):
        code, html_text = self._fetch(self.host + "/top/")
        if code != 200 or not html_text:
            return {"list": []}
        return {"list": self._parse_cards(html_text)}

    def categoryContent(self, tid, pg, filter=False, extend=None):
        pg = self._page_no(pg)
        slug = str(tid or "").strip().strip("/")
        if slug not in SLUGS:
            slug = NAME_TO_SLUG.get(slug.lower(), slug)
        url = self.host + "/category/" + slug + "/"
        if pg > 1:
            url += str(pg) + "/"
        code, html_text = self._fetch(url)
        if code != 200 or not html_text:
            return {"list": [], "page": pg, "pagecount": 1, "limit": PAGE_SIZE, "total": 0}
        items = self._parse_cards(html_text)
        if not items:
            return {"list": [], "page": pg, "pagecount": 1, "limit": PAGE_SIZE, "total": 0}
        pagecount = self._pagecount(html_text, pg, len(items))
        if pg >= pagecount:
            total = (pagecount - 1) * PAGE_SIZE + len(items)
        else:
            total = pagecount * PAGE_SIZE
        return {
            "list": items,
            "page": pg,
            "pagecount": pagecount,
            "limit": PAGE_SIZE,
            "total": total,
        }

    def searchContent(self, key, quick, pg="1"):
        pg = self._page_no(pg)
        if not key or not str(key).strip():
            return {"list": [], "page": pg, "pagecount": 1, "limit": PAGE_SIZE, "total": 0}
        q = urllib.parse.quote(re.sub(r"\s+", "+", str(key).strip()), safe="+")
        url = self.host + "/search/" + q + "/"
        if pg > 1:
            url += str(pg) + "/"
        code, html_text = self._fetch(
            url, headers={"Content-Type": "application/x-www-form-urlencoded"}, data=b""
        )
        if code != 200 or not html_text:
            return {"list": [], "page": pg, "pagecount": 1, "limit": PAGE_SIZE, "total": 0}
        items = self._parse_cards(html_text)
        if not items:
            return {"list": [], "page": pg, "pagecount": 1, "limit": PAGE_SIZE, "total": 0}
        pagecount = self._pagecount(html_text, pg, len(items))
        if pg >= pagecount:
            total = (pagecount - 1) * PAGE_SIZE + len(items)
        else:
            total = pagecount * PAGE_SIZE
        return {
            "list": items,
            "page": pg,
            "pagecount": pagecount,
            "limit": PAGE_SIZE,
            "total": total,
        }

    def searchContentPage(self, key, quick, pg="1"):
        return self.searchContent(key, quick, pg)

    def _parse_detail(self, html_text, vid, slug, dur):
        hm = H1_RE.search(html_text)
        title = _strip_tags(hm.group(1)) if hm else ""
        if not title:
            tm = TITLE_TAG_RE.search(html_text)
            if tm:
                title = _strip_tags(tm.group(1))
                suffix = " - iXXX-XnX Porn"
                if title.endswith(suffix):
                    title = title[: -len(suffix)].strip()
        if not title:
            return None
        poster = ""
        pm = POSTER_RE.search(html_text)
        if pm:
            poster = _abs_url(pm.group(1), self.host)
        has_source = SOURCE_RE.search(html_text) is not None
        tags = []
        ti = html_text.find("categories-row")
        if ti >= 0:
            window = html_text[ti : ti + 2000]
            for t in TAGLINK_RE.findall(window):
                if t not in tags:
                    tags.append(t)
        related = []
        for it in self._parse_cards(html_text):
            if it["vod_id"].split("@@")[0] != slug:
                related.append((it["vod_id"], it["vod_name"]))
        if not has_source and not related:
            return None
        cat = ""
        for t in tags:
            if t != "zAdd" and t in CATEGORY_NAMES:
                cat = t
                break
        cat_name = CATEGORY_NAMES.get(cat, "")
        lines = [GROUP_LINE, "导演：", "当前主站：" + self.host, BAR28, BAR7]
        fb = ["标题：" + title]
        cat_line = "分类：" + cat_name
        tag_names = [
            CATEGORY_NAMES[t]
            for t in tags
            if t != "zAdd" and t in CATEGORY_NAMES and CATEGORY_NAMES[t] != cat_name
        ]
        if tag_names:
            cat_line += " · " + "、".join(tag_names)
        fb.append(cat_line)
        if has_source:
            fb.append("片源：线路")
        fb.append("编号：" + slug)
        if related:
            fb.append("相关推荐：")
            for i, (_rid, rname) in enumerate(related[:6]):
                fb.append(str(i + 1) + ". " + rname)
        content = "\n".join(lines) + "\n" + "\n".join(fb)
        remarks = ""
        if dur:
            remarks += " | " + dur
        watch_url = self.host + "/video/" + slug + "/"
        froms = []
        urls = []
        if has_source:
            froms.append("线路")
            urls.append("正片$" + watch_url)
        if related:
            froms.append("相关推荐")
            urls.append("#".join([_clean_ep_name(name) + "$rel:" + rid for rid, name in related]))
        year = ""
        ym = YEAR_RE.search(title)
        if ym:
            year = ym.group(1)
        return {
            "vod_id": vid,
            "vod_name": title,
            "vod_pic": poster,
            "vod_bg": poster,
            "vod_background": poster,
            "vod_banner": poster,
            "vod_actor": "",
            "vod_director": "",
            "vod_remarks": remarks,
            "vod_content": content,
            "vod_year": year,
            "type_name": cat_name,
            "vod_play_from": "$$$".join(froms),
            "vod_play_url": "$$$".join(urls),
        }

    def detailContent(self, ids):
        if not ids:
            return {"list": [], "msg": "缺少影片编号"}
        if isinstance(ids, (list, tuple)):
            vid = str(ids[0]).strip()
        else:
            vid = str(ids).strip()
        if not vid or "/" in vid or any(c.isspace() for c in vid):
            return {"list": [], "msg": "影片编号无效"}
        parts = vid.split("@@")
        slug = parts[0] if parts else ""
        if not slug:
            return {"list": [], "msg": "影片编号无效"}
        dur = parts[1] if len(parts) > 1 else ""
        url = self.host + "/video/" + urllib.parse.quote(slug, safe="") + "/"
        code, html_text = self._fetch(url)
        if code != 200 or not html_text:
            return {"list": [], "msg": "详情加载失败"}
        vod = self._parse_detail(html_text, vid, slug, dur)
        if vod is None:
            return {"list": [], "msg": "详情解析失败"}
        return {"list": [vod]}

    def _resolve_watch(self, watch_url):
        code, html_text = self._fetch(watch_url)
        if code != 200 or not html_text:
            raise ValueError("详情加载失败")
        m = SOURCE_RE.search(html_text)
        if not m:
            raise ValueError("无播放源")
        url = _abs_url(m.group(1), self.host)
        return (0, url, {"User-Agent": USER_AGENT, "Referer": watch_url})

    def playerContent(self, flag, id, vipFlags=None):
        if not id or not isinstance(id, str):
            return {"parse": 0, "url": "", "msg": "缺少播放地址"}
        value = id.strip()
        desc = ""
        if value.startswith("rel:"):
            vid = value[4:].strip()
            if not vid:
                return {"parse": 0, "url": "", "msg": "相关视频编号无效"}
            detail = self.detailContent([vid])
            vods = detail.get("list") or []
            if not vods:
                return {"parse": 0, "url": "", "msg": detail.get("msg") or "相关视频详情加载失败"}
            play_url = vods[0].get("vod_play_url", "")
            if not play_url:
                return {"parse": 0, "url": "", "msg": "相关视频无播放源"}
            first_ep = play_url.split("$$$")[0].split("#")[0]
            if "$" not in first_ep:
                return {"parse": 0, "url": "", "msg": "相关视频播放源解析失败"}
            value = first_ep.split("$", 1)[1]
            if value.startswith("rel:"):
                return {"parse": 0, "url": "", "msg": "相关视频无播放源"}
            desc = vods[0].get("vod_name", "")
        if not value.startswith("http"):
            return {"parse": 0, "url": "", "msg": "播放地址无效"}
        try:
            parse, url, header = self._resolve_watch(value)
        except ValueError as e:
            return {"parse": 0, "url": "", "msg": str(e)}
        except Exception:
            return {"parse": 0, "url": "", "msg": "播放解析失败"}
        result = {"parse": parse, "url": url, "header": header, "format": "mp4"}
        if desc:
            result["desc"] = desc
        return result

    def localProxy(self, param):
        return [404, "text/plain; charset=utf-8", b"not found"]

    def liveContent(self):
        return ""

    def action(self, action):
        return {}

    def destroy(self):
        return None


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


# --- bf mp4 resolve ---
_BF_RESOLVE_UAS = (
    _BF_PROBE_UA,
    (
        "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 "
        "(KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1"
    ),
)


def _bf_no_redirect(u, referer=""):
    """取 302 的 Location。站点对 UA/Referer 组合敏感，逐个组合试，避免偶发空响应。"""
    import ssl as _bf_ssl
    import urllib.request as _bf_ur

    ctx = _bf_ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = _bf_ssl.CERT_NONE

    class _NoRedir(_bf_ur.HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, hdrs, newurl):
            return None

    opener = _bf_ur.build_opener(_NoRedir, _bf_ur.HTTPSHandler(context=ctx))
    last = (None, "")
    combos = [(ua, referer) for ua in _BF_RESOLVE_UAS]
    for _round in range(2):
        res = _bf_no_redirect_once(opener, u, combos)
        if res[0] in (301, 302, 303, 307, 308) and res[1]:
            return res
        last = res
        try:
            import time as _bf_t

            _bf_t.sleep(0.35)
        except Exception:
            pass
    return last


def _bf_no_redirect_once(opener, u, combos):
    import urllib.request as _bf_ur

    last = (None, "")
    for ua, ref in combos:
        hdrs = {"User-Agent": ua, "Accept": "*/*"}
        if ref:
            hdrs["Referer"] = ref
        try:
            with opener.open(_bf_ur.Request(u, headers=hdrs), timeout=12) as r:
                code = r.getcode()
                loc = r.headers.get("Location") or ""
                if code in (301, 302, 303, 307, 308) and loc:
                    return code, loc
                last = (code, loc)
        except Exception as e:
            code = getattr(e, "code", None)
            hdrs2 = getattr(e, "headers", None)
            loc = (hdrs2.get("Location") if hdrs2 else "") or ""
            if code in (301, 302, 303, 307, 308) and loc:
                return code, loc
            last = (code, loc)
    return last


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
        res["url"] = _bf_media_url(loc)
        res["parse"] = 0
        if loc.lower().split("?")[0].endswith(".mp4"):
            res["format"] = "mp4"
        return res
    # 站点上游偶发 200 空响应（xvideos 那一端被限），此时没有可用源，不能把
    # 空 200 包装成播放地址，否则 TVBox 会拿 HTML 当视频播。
    res["url"] = ""
    res["parse"] = 1
    res["msg"] = "源站暂无播放地址（稍后重试）"
    return res


Spider.playerContent = _bf_playerContent
# --- end bf mp4 resolve ---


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
    "xvideos-cdn.com",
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
