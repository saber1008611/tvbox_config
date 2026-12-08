# -*- coding: utf-8 -*-
# 樱花动漫 - FongMi/TVBox Python spider, converted from the Hamo JS plugin (com.butterfly.yinghuadongman)
import base64
import copy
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

DEFAULT_HOST = "https://www.91yhdm.com"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
BRAND_ACTOR = ""
BRAND_DIRECTOR = ""
BRAND = ""
SITE_NAME = "樱花动漫"
PAGE_SIZE = 36
POSTER_RATIO = 0.75

CATEGORIES = [
    ("1", "国内动漫"),
    ("2", "日韩动漫"),
    ("3", "欧美动漫"),
    ("20", "动漫电影"),
]

FILTERS = {
    "1": [
        {
            "key": "class",
            "name": "剧情",
            "init": "",
            "value": [
                {"n": "全部", "v": ""},
                {"n": "喜剧", "v": "喜剧"},
                {"n": "爱情", "v": "爱情"},
                {"n": "恐怖", "v": "恐怖"},
                {"n": "动作", "v": "动作"},
                {"n": "科幻", "v": "科幻"},
                {"n": "剧情", "v": "剧情"},
                {"n": "战争", "v": "战争"},
                {"n": "警匪", "v": "警匪"},
                {"n": "犯罪", "v": "犯罪"},
                {"n": "动画", "v": "动画"},
                {"n": "奇幻", "v": "奇幻"},
                {"n": "武侠", "v": "武侠"},
                {"n": "冒险", "v": "冒险"},
            ],
        },
        {
            "key": "area",
            "name": "地区",
            "init": "",
            "value": [
                {"n": "全部", "v": ""},
                {"n": "大陆", "v": "大陆"},
                {"n": "香港", "v": "香港"},
                {"n": "台湾", "v": "台湾"},
                {"n": "澳门", "v": "澳门"},
            ],
        },
        {
            "key": "year",
            "name": "年份",
            "init": "",
            "value": [
                {"n": "全部", "v": ""},
                {"n": "2026", "v": "2026"},
                {"n": "2025", "v": "2025"},
                {"n": "2024", "v": "2024"},
                {"n": "2023", "v": "2023"},
                {"n": "2022", "v": "2022"},
                {"n": "2021", "v": "2021"},
                {"n": "2020", "v": "2020"},
                {"n": "2019", "v": "2019"},
                {"n": "2018", "v": "2018"},
                {"n": "2017", "v": "2017"},
                {"n": "2016", "v": "2016"},
            ],
        },
        {
            "key": "lang",
            "name": "语言",
            "init": "",
            "value": [
                {"n": "全部", "v": ""},
                {"n": "国语", "v": "国语"},
                {"n": "粤语", "v": "粤语"},
                {"n": "英语", "v": "英语"},
            ],
        },
        {
            "key": "by",
            "name": "排序",
            "init": "",
            "value": [
                {"n": "默认", "v": ""},
                {"n": "最新", "v": "time"},
                {"n": "人气", "v": "hits"},
                {"n": "评分", "v": "score"},
            ],
        },
        {
            "key": "letter",
            "name": "字母",
            "init": "",
            "value": [
                {"n": "全部", "v": ""},
                {"n": "A", "v": "A"},
                {"n": "B", "v": "B"},
                {"n": "C", "v": "C"},
                {"n": "D", "v": "D"},
                {"n": "E", "v": "E"},
                {"n": "F", "v": "F"},
                {"n": "G", "v": "G"},
                {"n": "H", "v": "H"},
                {"n": "I", "v": "I"},
                {"n": "J", "v": "J"},
                {"n": "K", "v": "K"},
                {"n": "L", "v": "L"},
                {"n": "M", "v": "M"},
                {"n": "N", "v": "N"},
                {"n": "O", "v": "O"},
                {"n": "P", "v": "P"},
                {"n": "Q", "v": "Q"},
                {"n": "R", "v": "R"},
                {"n": "S", "v": "S"},
                {"n": "T", "v": "T"},
                {"n": "U", "v": "U"},
                {"n": "V", "v": "V"},
                {"n": "W", "v": "W"},
                {"n": "X", "v": "X"},
                {"n": "Y", "v": "Y"},
                {"n": "Z", "v": "Z"},
                {"n": "0-9", "v": "0"},
            ],
        },
    ],
    "2": [
        {
            "key": "class",
            "name": "剧情",
            "init": "",
            "value": [
                {"n": "全部", "v": ""},
                {"n": "喜剧", "v": "喜剧"},
                {"n": "爱情", "v": "爱情"},
                {"n": "恐怖", "v": "恐怖"},
                {"n": "动作", "v": "动作"},
                {"n": "科幻", "v": "科幻"},
                {"n": "剧情", "v": "剧情"},
                {"n": "战争", "v": "战争"},
                {"n": "警匪", "v": "警匪"},
                {"n": "犯罪", "v": "犯罪"},
                {"n": "动画", "v": "动画"},
                {"n": "奇幻", "v": "奇幻"},
                {"n": "武侠", "v": "武侠"},
                {"n": "冒险", "v": "冒险"},
            ],
        },
        {
            "key": "area",
            "name": "地区",
            "init": "",
            "value": [
                {"n": "全部", "v": ""},
                {"n": "日本", "v": "日本"},
                {"n": "韩国", "v": "韩国"},
            ],
        },
        {
            "key": "year",
            "name": "年份",
            "init": "",
            "value": [
                {"n": "全部", "v": ""},
                {"n": "2026", "v": "2026"},
                {"n": "2025", "v": "2025"},
                {"n": "2024", "v": "2024"},
                {"n": "2023", "v": "2023"},
                {"n": "2022", "v": "2022"},
                {"n": "2021", "v": "2021"},
                {"n": "2020", "v": "2020"},
                {"n": "2019", "v": "2019"},
                {"n": "2018", "v": "2018"},
                {"n": "2017", "v": "2017"},
                {"n": "2016", "v": "2016"},
            ],
        },
        {
            "key": "lang",
            "name": "语言",
            "init": "",
            "value": [
                {"n": "全部", "v": ""},
                {"n": "日语", "v": "日语"},
                {"n": "韩语", "v": "韩语"},
                {"n": "国语", "v": "国语"},
                {"n": "粤语", "v": "粤语"},
                {"n": "英语", "v": "英语"},
            ],
        },
        {
            "key": "by",
            "name": "排序",
            "init": "",
            "value": [
                {"n": "默认", "v": ""},
                {"n": "最新", "v": "time"},
                {"n": "人气", "v": "hits"},
                {"n": "评分", "v": "score"},
            ],
        },
        {
            "key": "letter",
            "name": "字母",
            "init": "",
            "value": [
                {"n": "全部", "v": ""},
                {"n": "A", "v": "A"},
                {"n": "B", "v": "B"},
                {"n": "C", "v": "C"},
                {"n": "D", "v": "D"},
                {"n": "E", "v": "E"},
                {"n": "F", "v": "F"},
                {"n": "G", "v": "G"},
                {"n": "H", "v": "H"},
                {"n": "I", "v": "I"},
                {"n": "J", "v": "J"},
                {"n": "K", "v": "K"},
                {"n": "L", "v": "L"},
                {"n": "M", "v": "M"},
                {"n": "N", "v": "N"},
                {"n": "O", "v": "O"},
                {"n": "P", "v": "P"},
                {"n": "Q", "v": "Q"},
                {"n": "R", "v": "R"},
                {"n": "S", "v": "S"},
                {"n": "T", "v": "T"},
                {"n": "U", "v": "U"},
                {"n": "V", "v": "V"},
                {"n": "W", "v": "W"},
                {"n": "X", "v": "X"},
                {"n": "Y", "v": "Y"},
                {"n": "Z", "v": "Z"},
                {"n": "0-9", "v": "0"},
            ],
        },
    ],
    "3": [
        {
            "key": "class",
            "name": "剧情",
            "init": "",
            "value": [
                {"n": "全部", "v": ""},
                {"n": "喜剧", "v": "喜剧"},
                {"n": "爱情", "v": "爱情"},
                {"n": "恐怖", "v": "恐怖"},
                {"n": "动作", "v": "动作"},
                {"n": "科幻", "v": "科幻"},
                {"n": "剧情", "v": "剧情"},
                {"n": "战争", "v": "战争"},
                {"n": "警匪", "v": "警匪"},
                {"n": "犯罪", "v": "犯罪"},
                {"n": "动画", "v": "动画"},
                {"n": "奇幻", "v": "奇幻"},
                {"n": "武侠", "v": "武侠"},
                {"n": "冒险", "v": "冒险"},
            ],
        },
        {
            "key": "area",
            "name": "地区",
            "init": "",
            "value": [
                {"n": "全部", "v": ""},
                {"n": "美国", "v": "美国"},
                {"n": "法国", "v": "法国"},
                {"n": "英国", "v": "英国"},
                {"n": "德国", "v": "德国"},
                {"n": "意大利", "v": "意大利"},
                {"n": "西班牙", "v": "西班牙"},
                {"n": "葡萄牙", "v": "葡萄牙"},
                {"n": "比利时", "v": "比利时"},
                {"n": "挪威", "v": "挪威"},
                {"n": "丹麦", "v": "丹麦"},
                {"n": "俄罗斯", "v": "俄罗斯"},
            ],
        },
        {
            "key": "year",
            "name": "年份",
            "init": "",
            "value": [
                {"n": "全部", "v": ""},
                {"n": "2026", "v": "2026"},
                {"n": "2025", "v": "2025"},
                {"n": "2024", "v": "2024"},
                {"n": "2023", "v": "2023"},
                {"n": "2022", "v": "2022"},
                {"n": "2021", "v": "2021"},
                {"n": "2020", "v": "2020"},
                {"n": "2019", "v": "2019"},
                {"n": "2018", "v": "2018"},
                {"n": "2017", "v": "2017"},
                {"n": "2016", "v": "2016"},
            ],
        },
        {
            "key": "lang",
            "name": "语言",
            "init": "",
            "value": [
                {"n": "全部", "v": ""},
                {"n": "英语", "v": "英语"},
                {"n": "法语", "v": "法语"},
                {"n": "德语", "v": "德语"},
                {"n": "国语", "v": "国语"},
                {"n": "粤语", "v": "粤语"},
            ],
        },
        {
            "key": "by",
            "name": "排序",
            "init": "",
            "value": [
                {"n": "默认", "v": ""},
                {"n": "最新", "v": "time"},
                {"n": "人气", "v": "hits"},
                {"n": "评分", "v": "score"},
            ],
        },
        {
            "key": "letter",
            "name": "字母",
            "init": "",
            "value": [
                {"n": "全部", "v": ""},
                {"n": "A", "v": "A"},
                {"n": "B", "v": "B"},
                {"n": "C", "v": "C"},
                {"n": "D", "v": "D"},
                {"n": "E", "v": "E"},
                {"n": "F", "v": "F"},
                {"n": "G", "v": "G"},
                {"n": "H", "v": "H"},
                {"n": "I", "v": "I"},
                {"n": "J", "v": "J"},
                {"n": "K", "v": "K"},
                {"n": "L", "v": "L"},
                {"n": "M", "v": "M"},
                {"n": "N", "v": "N"},
                {"n": "O", "v": "O"},
                {"n": "P", "v": "P"},
                {"n": "Q", "v": "Q"},
                {"n": "R", "v": "R"},
                {"n": "S", "v": "S"},
                {"n": "T", "v": "T"},
                {"n": "U", "v": "U"},
                {"n": "V", "v": "V"},
                {"n": "W", "v": "W"},
                {"n": "X", "v": "X"},
                {"n": "Y", "v": "Y"},
                {"n": "Z", "v": "Z"},
                {"n": "0-9", "v": "0"},
            ],
        },
    ],
    "20": [
        {
            "key": "class",
            "name": "剧情",
            "init": "",
            "value": [
                {"n": "全部", "v": ""},
                {"n": "喜剧", "v": "喜剧"},
                {"n": "爱情", "v": "爱情"},
                {"n": "恐怖", "v": "恐怖"},
                {"n": "动作", "v": "动作"},
                {"n": "科幻", "v": "科幻"},
                {"n": "剧情", "v": "剧情"},
                {"n": "战争", "v": "战争"},
                {"n": "警匪", "v": "警匪"},
                {"n": "犯罪", "v": "犯罪"},
                {"n": "动画", "v": "动画"},
                {"n": "奇幻", "v": "奇幻"},
                {"n": "武侠", "v": "武侠"},
                {"n": "冒险", "v": "冒险"},
            ],
        },
        {
            "key": "area",
            "name": "地区",
            "init": "",
            "value": [
                {"n": "全部", "v": ""},
                {"n": "大陆", "v": "大陆"},
                {"n": "香港", "v": "香港"},
                {"n": "台湾", "v": "台湾"},
                {"n": "日本", "v": "日本"},
                {"n": "韩国", "v": "韩国"},
                {"n": "美国", "v": "美国"},
                {"n": "法国", "v": "法国"},
                {"n": "英国", "v": "英国"},
                {"n": "德国", "v": "德国"},
                {"n": "意大利", "v": "意大利"},
                {"n": "西班牙", "v": "西班牙"},
                {"n": "葡萄牙", "v": "葡萄牙"},
                {"n": "比利时", "v": "比利时"},
                {"n": "挪威", "v": "挪威"},
                {"n": "丹麦", "v": "丹麦"},
                {"n": "俄罗斯", "v": "俄罗斯"},
                {"n": "泰国", "v": "泰国"},
                {"n": "印度", "v": "印度"},
            ],
        },
        {
            "key": "year",
            "name": "年份",
            "init": "",
            "value": [
                {"n": "全部", "v": ""},
                {"n": "2026", "v": "2026"},
                {"n": "2025", "v": "2025"},
                {"n": "2024", "v": "2024"},
                {"n": "2023", "v": "2023"},
                {"n": "2022", "v": "2022"},
                {"n": "2021", "v": "2021"},
                {"n": "2020", "v": "2020"},
                {"n": "2019", "v": "2019"},
                {"n": "2018", "v": "2018"},
                {"n": "2017", "v": "2017"},
                {"n": "2016", "v": "2016"},
            ],
        },
        {
            "key": "lang",
            "name": "语言",
            "init": "",
            "value": [
                {"n": "全部", "v": ""},
                {"n": "国语", "v": "国语"},
                {"n": "粤语", "v": "粤语"},
                {"n": "日语", "v": "日语"},
                {"n": "韩语", "v": "韩语"},
                {"n": "英语", "v": "英语"},
                {"n": "法语", "v": "法语"},
                {"n": "德语", "v": "德语"},
            ],
        },
        {
            "key": "by",
            "name": "排序",
            "init": "",
            "value": [
                {"n": "默认", "v": ""},
                {"n": "最新", "v": "time"},
                {"n": "人气", "v": "hits"},
                {"n": "评分", "v": "score"},
            ],
        },
        {
            "key": "letter",
            "name": "字母",
            "init": "",
            "value": [
                {"n": "全部", "v": ""},
                {"n": "A", "v": "A"},
                {"n": "B", "v": "B"},
                {"n": "C", "v": "C"},
                {"n": "D", "v": "D"},
                {"n": "E", "v": "E"},
                {"n": "F", "v": "F"},
                {"n": "G", "v": "G"},
                {"n": "H", "v": "H"},
                {"n": "I", "v": "I"},
                {"n": "J", "v": "J"},
                {"n": "K", "v": "K"},
                {"n": "L", "v": "L"},
                {"n": "M", "v": "M"},
                {"n": "N", "v": "N"},
                {"n": "O", "v": "O"},
                {"n": "P", "v": "P"},
                {"n": "Q", "v": "Q"},
                {"n": "R", "v": "R"},
                {"n": "S", "v": "S"},
                {"n": "T", "v": "T"},
                {"n": "U", "v": "U"},
                {"n": "V", "v": "V"},
                {"n": "W", "v": "W"},
                {"n": "X", "v": "X"},
                {"n": "Y", "v": "Y"},
                {"n": "Z", "v": "Z"},
                {"n": "0-9", "v": "0"},
            ],
        },
    ],
}

FILTER_SLOT = {
    "tid": 0,
    "area": 1,
    "by": 2,
    "class": 3,
    "lang": 4,
    "letter": 5,
    "plot": 6,
    "state": 7,
    "page": 8,
    "tag": 9,
    "version": 10,
    "year": 11,
}

CARD_PRIMARY_RE = re.compile(
    r'<a[^>]+class=["\'][^"\']*stui-vodlist__thumb[^"\']*["\'][^>]*>([\s\S]{0,600}?)</a>', re.I
)
CARD_FALLBACK_RE = re.compile(
    r'class=["\']title text-overflow["\'][^>]*>\s*<a[^>]+href=["\']/vodhtml/(\d+)\.html["\'][^>]*title=["\']([^"\']*)["\']',
    re.I,
)
HREF_VID_RE = re.compile(r'href=["\']/vodhtml/(\d+)\.html["\']', re.I)
TITLE_ATTR_RE = re.compile(r'title=["\']([^"\']*)["\']', re.I)
PIC_TEXT_RE = re.compile(
    r'<span[^>]+class=["\'][^"\']*pic-text[^"\']*["\'][^>]*>([\s\S]*?)</span>', re.I
)
DETAIL_BLOCK_RE1 = re.compile(
    r'<div[^>]+class=["\']stui-content__detail["\'][^>]*>([\s\S]*?)<div[^>]+class=["\']play-btn',
    re.I,
)
DETAIL_BLOCK_RE2 = re.compile(
    r'<div[^>]+class=["\']stui-content__detail["\'][^>]*>([\s\S]{0,4000})', re.I
)
H1_RE = re.compile(r"<h1[^>]*>([\s\S]*?)</h1>", re.I)
DETAIL_PIC_RE = re.compile(
    r'<div[^>]+class=["\']stui-content__thumb["\'][^>]*>[\s\S]{0,400}?data-original=["\']([^"\']+)["\']',
    re.I,
)
OG_IMAGE_RE = re.compile(
    r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)["\']', re.I
)
THUMB_REM_RE = re.compile(
    r'<div[^>]+class=["\']stui-content__thumb["\'][^>]*>[\s\S]{0,600}?<span[^>]+class=["\'][^"\']*pic-text[^"\']*["\'][^>]*>([\s\S]*?)</span>',
    re.I,
)
DESC_RE1 = re.compile(
    r'id=["\']desc["\'][\s\S]{0,800}?<div[^>]+class=["\']stui-pannel_bd["\'][^>]*>\s*<p[^>]*>([\s\S]*?)</p>',
    re.I,
)
DESC_RE2 = re.compile(r'<p[^>]+class=["\']desc[^"\']*["\'][^>]*>([\s\S]*?)</p>', re.I)
YEAR_FALLBACK_RE = re.compile(r"年份：\s*</span>\s*<a[^>]*>\s*((?:19|20)\d{2})", re.I)
YEAR_VALID_RE = re.compile(r"^(19|20)\d{2}$")
TABS_UL_RE = re.compile(r'<ul[^>]+class=["\']nav nav-tabs[^"\']*["\'][^>]*>([\s\S]*?)</ul>', re.I)
TAB_A_RE = re.compile(r'<a[^>]+data-toggle=["\']tab["\'][^>]*>([\s\S]*?)</a>', re.I)
SMALL_RE = re.compile(r"<small>[\s\S]*?</small>", re.I)
PLAYLIST_UL_RE = re.compile(
    r'<ul[^>]+class=["\']stui-content__playlist[^"\']*["\'][^>]*>([\s\S]*?)</ul>', re.I
)
EP_A_RE = re.compile(r'<a[^>]+href=["\'](/vodplay/[^"\']+\.html)["\'][^>]*>([^<]*)</a>', re.I)
GUESS_UL_RE = re.compile(
    r'<ul[^>]+class=["\'][^"\']*stui-vodlist__bd[^"\']*["\'][^>]*>([\s\S]*?)</ul>', re.I
)
PLAYER_AAAA_RE = re.compile(r"player_aaaa\s*=\s*(\{[\s\S]*?\})\s*</script>", re.I)
CFG_URL_RE = re.compile(r'"url"\s*:\s*"([^"]*)"')
CFG_ENC_RE = re.compile(r'"encrypt"\s*:\s*"?(\d)"?')
IFRAME_RE = re.compile(r'<iframe[^>]+src=["\']([^"\']+)["\']', re.I)
IFRAME_URL_PARAM_RE = re.compile(r"[?&]url=([^&\"']+)")
M3U8_SCAN_RE = re.compile(r"(https?://[^\s\"'\\]+\.m3u8[^\s\"'\\]*)", re.I)
VIDEO_DIRECT_RE = re.compile(r"\.(m3u8|mp4|flv|mkv|avi|ts|m4a)(?:[?#]|$)", re.I)
COMMENT_RE = re.compile(r"<!--[\s\S]*?-->")
TAG_RE = re.compile(r"<[^>]+>")
WS_RE = re.compile(r"\s+")


def strip_tags(html_text):
    s = str(html_text or "")
    s = COMMENT_RE.sub("", s)
    s = TAG_RE.sub(" ", s)
    s = s.replace("&nbsp;", " ")
    s = s.replace("&amp;", "&").replace("&quot;", '"').replace("&#39;", "'")
    s = s.replace("&lt;", "<").replace("&gt;", ">")
    return WS_RE.sub(" ", s).strip()


class Spider(BaseSpider):
    def __init__(self):
        super().__init__()
        self.host = DEFAULT_HOST

    def getName(self):
        return SITE_NAME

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
        if host.startswith("http"):
            self.host = host.rstrip("/")

    def isVideoFormat(self, url):
        return False

    def manualVideoCheck(self):
        return False

    # ---------- fetch ----------

    def _headers(self, referer=None):
        return {
            "User-Agent": UA,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9",
            "Referer": referer if referer else (self.host + "/"),
        }

    def _fetch_once(self, url, referer=None):
        resp = requests.get(url, headers=self._headers(referer), timeout=8)
        if resp is not None and resp.status_code == 200 and resp.text:
            return resp.text
        return ""

    def _fetch(self, url, referer=None):
        target = url
        if target.startswith("//"):
            target = "https:" + target
        elif target.startswith("/"):
            target = self.host + target
        try:
            body = self._fetch_once(target, referer)
            if body:
                return body
        except Exception:
            if target.startswith("https://"):
                try:
                    return self._fetch_once("http://" + target[8:], referer)
                except Exception:
                    return ""
        return ""

    # ---------- url / poster ----------

    def _resolve_url(self, raw_url):
        if not raw_url:
            return ""
        u = str(raw_url).strip().replace("&amp;", "&")
        if not u:
            return ""
        if u.startswith("//"):
            return "https:" + u
        if u.startswith("http://") or u.startswith("https://"):
            return u
        path = u if u.startswith("/") else ("/" + u)
        return self.host.rstrip("/") + path

    def _format_poster(self, raw_url):
        if not raw_url:
            return ""
        u = str(raw_url).strip()
        if not u or "load.gif" in u:
            return ""
        full = self._resolve_url(u)
        if not full:
            return ""
        referer = self.host + "/"
        return full + "@Referer=" + quote(referer, safe="") + "&User-Agent=" + quote(UA, safe="")

    # ---------- cards ----------

    def _parse_cards(self, html_text):
        text = str(html_text or "")
        items = []
        seen = set()
        if not text:
            return items
        for m in CARD_PRIMARY_RE.finditer(text):
            full_tag = m.group(0)
            inner = m.group(1) or ""
            hm = HREF_VID_RE.search(full_tag)
            if not hm:
                continue
            vid = hm.group(1)
            if not vid or vid in seen:
                continue
            tm = TITLE_ATTR_RE.search(full_tag)
            title = strip_tags(tm.group(1)) if tm else ""
            if not title:
                title = strip_tags(inner) or vid
            raw_pic = ""
            for attr in ("data-original", "data-src", "src"):
                pm = re.search(attr + r'=["\']([^"\']*)["\']', full_tag, re.I)
                if pm:
                    raw_pic = pm.group(1)
                    break
            rm = PIC_TEXT_RE.search(inner)
            remark = strip_tags(rm.group(1)) if rm else ""
            status = (BRAND + " | " + remark) if remark else BRAND
            seen.add(vid)
            items.append(
                {
                    "vod_id": vid,
                    "vod_name": title,
                    "vod_pic": self._format_poster(raw_pic),
                    "vod_remarks": status,
                    "style": {"type": "rect", "ratio": POSTER_RATIO},
                }
            )
        if items:
            return items
        for m in CARD_FALLBACK_RE.finditer(text):
            f_vid = m.group(1)
            if not f_vid or f_vid in seen:
                continue
            seen.add(f_vid)
            items.append(
                {
                    "vod_id": f_vid,
                    "vod_name": strip_tags(m.group(2)) or f_vid,
                    "vod_pic": "",
                    "vod_remarks": BRAND,
                    "style": {"type": "rect", "ratio": POSTER_RATIO},
                }
            )
        return items

    # ---------- url builders ----------

    def _build_show_url(self, tid, page, filters):
        segs = ["", "", "", "", "", "", "", "", "", "", "", ""]
        segs[0] = str(tid or "")
        f = filters or {}
        for k in f:
            slot = FILTER_SLOT.get(k)
            if slot is None:
                continue
            val = str(f.get(k) or "").strip()
            if not val or val == "全部" or val == "0":
                continue
            segs[slot] = val
        try:
            pn = int(page)
        except Exception:
            pn = 1
        if pn > 1:
            segs[8] = str(pn)
        return self.host + "/vodshow/" + "-".join(quote(s, safe="") for s in segs) + ".html"

    def _build_type_url(self, tid, page):
        try:
            pn = int(page)
        except Exception:
            pn = 1
        if pn > 1:
            return self._build_show_url(tid, pn, {})
        return self.host + "/vodtypehtml/" + quote(str(tid), safe="") + ".html"

    def _build_search_url(self, keyword, page):
        segs = ["", "", "", "", "", "", "", "", "", "", "", "", "", ""]
        segs[0] = str(keyword or "")
        try:
            pn = int(page)
        except Exception:
            pn = 1
        if pn > 1:
            segs[10] = str(pn)
        return self.host + "/vodsearch/" + "-".join(quote(s, safe="") for s in segs) + ".html"

    # ---------- home / category / search ----------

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

    def homeContent(self, filter):
        classes = [{"type_id": cid, "type_name": cname} for cid, cname in CATEGORIES]
        result = {"class": classes}
        if filter:
            result["filters"] = copy.deepcopy(FILTERS)
        return result

    def homeVideoContent(self):
        html = self._fetch(self.host + "/")
        items = self._parse_cards(html)
        if not items and CATEGORIES:
            html2 = self._fetch(self._build_type_url(CATEGORIES[0][0], 1))
            items = self._parse_cards(html2)
        return {"list": items}

    def categoryContent(self, tid, pg, filter, extend):
        try:
            page = int(pg)
        except Exception:
            page = 1
        if page < 1:
            page = 1
        cid = str(tid or "").strip("/")
        if not cid:
            cid = "1"
        filters = extend if isinstance(extend, dict) else {}
        has_active = False
        for k in filters:
            v = str(filters.get(k) or "").strip()
            if v and v != "全部" and v != "0":
                has_active = True
                break
        if page == 1 and not has_active:
            target = self._build_type_url(cid, 1)
        else:
            target = self._build_show_url(cid, page, filters)
        html = self._fetch(target)
        items = self._parse_cards(html)
        if not items and page == 1 and not has_active:
            html2 = self._fetch(self._build_show_url(cid, 1, {}))
            items = self._parse_cards(html2)
        return self._page_form(items, page)

    def searchContent(self, key, quick, pg="1"):
        try:
            page = int(pg)
        except Exception:
            page = 1
        if page < 1:
            page = 1
        keyword = str(key or "").strip()
        if not keyword:
            return self._page_form([], page)
        html = self._fetch(self._build_search_url(keyword, page))
        items = self._parse_cards(html)
        if not items and page == 1:
            fallback = self.host + "/vodsearch/-------------.html?wd=" + quote(keyword, safe="")
            html2 = self._fetch(fallback)
            items = self._parse_cards(html2)
        return self._page_form(items, page)

    # ---------- detail ----------

    def _extract_field(self, block, label):
        reg = re.compile(
            r'<span[^>]+class=["\']text-muted[^"\']*["\'][^>]*>\s*'
            + label
            + r'：\s*</span>([\s\S]*?)(?:<span[^>]+class=["\']split-line["\']|</p>)',
            re.I,
        )
        m = reg.search(block or "")
        return strip_tags(m.group(1)) if m else ""

    def _parse_sources(self, html_text):
        text = str(html_text or "")
        tab_names = []
        tabs_m = TABS_UL_RE.search(text)
        if tabs_m:
            for tm in TAB_A_RE.finditer(tabs_m.group(1)):
                tab_names.append(strip_tags(SMALL_RE.sub("", tm.group(1))))
        sources = []
        idx = 0
        for pm in PLAYLIST_UL_RE.finditer(text):
            ul_body = pm.group(1) or ""
            episodes = []
            count = 0
            for em in EP_A_RE.finditer(ul_body):
                count += 1
                play_path = em.group(1)
                ep_name = strip_tags(em.group(2)) or ("第" + str(count) + "集")
                ep_name = ep_name.replace("$", "_").replace("#", "_")
                episodes.append((ep_name, play_path))
            if episodes:
                raw_name = (
                    tab_names[idx]
                    if idx < len(tab_names) and tab_names[idx]
                    else ("专线" + str(idx + 1))
                )
                sources.append(("" + raw_name, episodes))
            idx += 1
        return sources

    def _guess_like(self, html_text, self_vid):
        text = str(html_text or "")
        pos = text.find("猜你喜欢")
        if pos < 0:
            return []
        seg = text[pos:]
        m = GUESS_UL_RE.search(seg)
        if not m:
            return []
        block = m.group(0)
        out = []
        seen = set()
        for cm in CARD_PRIMARY_RE.finditer(block):
            full_tag = cm.group(0)
            hm = HREF_VID_RE.search(full_tag)
            if not hm:
                continue
            rvid = hm.group(1)
            if not rvid or rvid == self_vid or rvid in seen:
                continue
            tm = TITLE_ATTR_RE.search(full_tag)
            title = strip_tags(tm.group(1)) if tm else ""
            if not title:
                title = strip_tags(cm.group(1) or "") or rvid
            seen.add(rvid)
            out.append((rvid, title))
        return out

    def _brand_block(self):
        lines = [
            "" + SITE_NAME + "",
            "导演：" + BRAND_DIRECTOR,
            "当前主站：" + self.host,
            "━" * 28,
            "━" * 7,
        ]
        return "\n".join(lines)

    def detailContent(self, ids):
        raw = str(ids[0]) if ids else ""
        vid = re.sub(r"\D", "", raw)
        if not vid:
            return {"list": []}
        page_url = self.host + "/vodhtml/" + vid + ".html"
        html = self._fetch(page_url)

        dm = DETAIL_BLOCK_RE1.search(html) or DETAIL_BLOCK_RE2.search(html)
        detail_block = dm.group(1) if dm else html

        h1m = H1_RE.search(detail_block) or H1_RE.search(html)
        title = strip_tags(h1m.group(1)) if h1m else vid

        pic_m = DETAIL_PIC_RE.search(html) or OG_IMAGE_RE.search(html)
        poster = self._format_poster(pic_m.group(1)) if pic_m else ""

        type_text = self._extract_field(detail_block, "类型")
        area_text = self._extract_field(detail_block, "地区")
        year_text = self._extract_field(detail_block, "年份")
        update_text = self._extract_field(detail_block, "更新")
        if not YEAR_VALID_RE.match(year_text or ""):
            ym = YEAR_FALLBACK_RE.search(detail_block)
            year_text = ym.group(1) if ym else ""

        rem_m = THUMB_REM_RE.search(html)
        remark = (
            strip_tags(rem_m.group(1))
            if rem_m
            else (("更新：" + update_text) if update_text else "")
        )
        status = (BRAND + " | " + remark) if remark else BRAND

        desc_m = DESC_RE1.search(html)
        raw_desc = strip_tags(desc_m.group(1)) if desc_m else ""
        if not raw_desc:
            dm2 = DESC_RE2.search(detail_block)
            if dm2:
                raw_desc = strip_tags(dm2.group(1))
                raw_desc = re.sub(r"^简介：\s*", "", raw_desc)
                raw_desc = re.sub(r"\s*详情\s*$", "", raw_desc)

        sources = self._parse_sources(html)
        related = self._guess_like(html, vid)

        play_from_parts = []
        play_url_parts = []
        for sname, episodes in sources:
            play_from_parts.append(sname)
            ep_strs = []
            for ep_name, play_path in episodes:
                ep_strs.append(ep_name + "$" + play_path)
            play_url_parts.append("#".join(ep_strs))
        if related:
            play_from_parts.append("相关推荐")
            rel_strs = []
            for rvid, rtitle in related:
                clean_title = rtitle.replace("$", "_").replace("#", "_")
                rel_strs.append(clean_title + "$rel:" + rvid)
            play_url_parts.append("#".join(rel_strs))

        block = self._brand_block()
        if raw_desc:
            content = block + "\n" + raw_desc
        else:
            lines = [
                "标题：" + title,
                "分类：" + type_text,
                "片源：" + (play_from_parts[0] if play_from_parts else ""),
                "编号：" + vid,
            ]
            if related:
                names = [rtitle for _, rtitle in related[:6]]
                lines.append("相关推荐：" + " / ".join(names))
            content = block + "\n" + "\n".join(lines)

        vod = {
            "vod_id": vid,
            "vod_name": title,
            "vod_pic": poster,
            "vod_bg": poster,
            "vod_background": poster,
            "vod_banner": poster,
            "vod_actor": BRAND_ACTOR,
            "vod_director": BRAND_DIRECTOR,
            "vod_remarks": status,
            "vod_content": content,
            "vod_play_from": "$$$".join(play_from_parts),
            "vod_play_url": "$$$".join(play_url_parts),
        }
        if type_text:
            vod["type_name"] = type_text
        if area_text:
            vod["vod_area"] = area_text
        if year_text:
            vod["vod_year"] = year_text
        return {"list": [vod]}

    # ---------- player ----------

    def _resolve_play(self, play_path, headers):
        if play_path.startswith("http") and VIDEO_DIRECT_RE.search(play_path):
            return {"parse": 0, "url": play_path, "header": headers}
        target = self._resolve_url(play_path)
        html = self._fetch(target)
        real = ""
        pm = PLAYER_AAAA_RE.search(html)
        if pm:
            raw_json = pm.group(1)
            obj = None
            try:
                parsed = json.loads(raw_json)
                if isinstance(parsed, dict):
                    obj = parsed
            except Exception:
                obj = None
            if obj is None:
                um = CFG_URL_RE.search(raw_json)
                em = CFG_ENC_RE.search(raw_json)
                obj = {"url": um.group(1) if um else "", "encrypt": em.group(1) if em else "0"}
            if isinstance(obj, dict) and obj.get("url"):
                real = str(obj.get("url")).replace("\\/", "/")
                enc = str(obj.get("encrypt") or "0")
                if enc == "1":
                    real = unquote(real)
                elif enc == "2":
                    decoded = ""
                    try:
                        decoded = base64.b64decode(real).decode("utf-8", "ignore")
                    except Exception:
                        decoded = ""
                    if decoded:
                        real = unquote(decoded)
        if not real:
            im = IFRAME_RE.search(html)
            if im:
                src = im.group(1)
                sm = IFRAME_URL_PARAM_RE.search(src)
                real = unquote(sm.group(1)) if sm else self._resolve_url(src)
        if not real:
            mm = M3U8_SCAN_RE.search(html)
            if mm:
                real = mm.group(1)
        if not real:
            return {"parse": 1, "url": target, "header": headers}
        final = self._resolve_url(real)
        if VIDEO_DIRECT_RE.search(final):
            return {"parse": 0, "url": final, "header": headers}
        return {"parse": 1, "url": final, "header": headers}

    def playerContent(self, flag, pid, vipFlags):
        headers = {
            "User-Agent": UA,
            "Referer": self.host + "/",
            "Origin": self.host,
        }
        raw = str(pid or "")
        if raw.startswith("rel:"):
            rvid = raw[4:].strip()
            target_url = self.host + "/vodhtml/" + rvid + ".html"
            html = self._fetch(target_url)
            sources = self._parse_sources(html)
            first_path = ""
            for sname, episodes in sources:
                if episodes:
                    first_path = episodes[0][1]
                    break
            if first_path:
                return self._resolve_play(first_path, headers)
            return {"parse": 1, "url": target_url, "header": headers}
        if not raw:
            return {"parse": 1, "url": self.host + "/", "header": headers}
        return self._resolve_play(raw, headers)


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
