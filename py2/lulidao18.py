# 萝莉岛 FongMi 蜘蛛 v1.0.0（Butterfly，2026-12-03）
try:
    from base.spider import Spider as BaseSpider
except Exception:
    class BaseSpider(object):
        pass

TIMEOUT_MS = 8000

import re


def format_remarks(brand="蝴蝶影视", meta=""):
    clean_meta = str(meta or "").strip()
    clean_meta = re.sub(r"[\r\n\t]+", " ", clean_meta).strip()
    if clean_meta:
        return "%s | %s" % (brand, clean_meta)
    return brand
H = "https://dag29jmgma1g.site"
U = "Mozilla/5.0 (Linux; Android 12; TFY-AN00 Build/HONORTFY-AN00; wv) AppleWebKit/537.36 (KHTML, like Gecko) Version/4.0 Chrome/92.0.4515.105 Mobile Safari/537.36 uni-app Html5Plus/1.0 (Immersed/33.0)"

class Spider(BaseSpider):
    def init(self, extend=""):
        self.token = ""
        self._register()
        return None

    def isVideoFormat(self, url):
        low = str(url or "").lower()
        return ".m3u8" in low or ".mp4" in low or "preview" in low

    def manualVideoCheck(self):
        return False

    def _headers(self):
        return {
            "User-Agent": U
        }

    def _register(self):
        url = H + "/api/newreg.php"
        data = {
            "device": "android",
            "ntoken": "",
            "channel_code": "vbtQg9D8"
        }
        try:
            r = self.net.json(
                url,
                {
                    "method": "POST",
                    "postType": "form",
                    "data": data,
                    "headers": self._headers(),
                    "timeout": TIMEOUT_MS
                }
            )
            self.token = r.get("user", {}).get("token", "")
        except Exception:
            self.token = ""

    def homeContent(self, filter=False):
        url = H + "/api/setapp.php"
        try:
            r = self.net.json(
                url,
                {
                    "headers": self._headers(),
                    "timeout": TIMEOUT_MS
                }
            )
            classes = []
            filters = {}
            tabs = r.get("vodtab", []) + r.get("vodtaban", [])
            for tab in tabs:
                tid = tab.get("type_id")
                classes.append(
                    {
                        "type_id": tid,
                        "type_name": tab.get("type_name")
                    }
                )
                tags = tab.get("vodtags", [])
                if tags:
                    tag_values = [
                        {
                            "n": "全部",
                            "v": ""
                        }
                    ]
                    for tag in tags:
                        tag_values.append(
                            {
                                "n": tag.get("name"),
                                "v": tag.get("name")
                            }
                        )
                    filters[tid] = [
                        {
                            "key": "class",
                            "name": "标签",
                            "value": tag_values
                        }
                    ]
            return {
                "class": classes,
                "filters": filters if filter else {}
            }
        except Exception:
            return {
                "class": [],
                "filters": {}
            }

    def homeVideoContent(self):
        return {
            "list": []
        }

    def categoryContent(self, tid, pg=1, filter=False, extend=None):
        if not extend:
            extend = {}
        page = 1
        try:
            page = int(pg)
        except Exception:
            page = 1
        if page < 1:
            page = 1
        url = H + "/api/vlist.php"
        num = (page - 1) * 30
        payload = {
            "num": str(num),
            "pid": str(tid),
            "area": "全部",
            "vodclass": extend.get("class", ""),
            "vodyear": "全部",
            "sort": "1",
            "token": self.token
        }
        try:
            r = self.net.json(
                url,
                {
                    "method": "POST",
                    "postType": "form",
                    "data": payload,
                    "headers": self._headers(),
                    "timeout": TIMEOUT_MS
                }
            )
            videos = []
            for item in r.get("list", []):
                videos.append(
                    {
                        "vod_id": str(item.get("vod_id", "")),
                        "vod_name": item.get("vod_name", ""),
                        "vod_pic": item.get("vod_pic", ""),
                        "vod_remarks": format_remarks(
                            "蝴蝶影视",
                            item.get("vod_class", "") or item.get("vod_remarks", "")
                        )
                    }
                )
            pagecount = page
            if len(videos) >= 30:
                pagecount = page + 1
            return {
                "list": videos,
                "page": page,
                "pagecount": pagecount,
                "limit": 30,
                "total": 0
            }
        except Exception:
            return {
                "list": [],
                "page": page,
                "pagecount": 1,
                "limit": 30,
                "total": 0
            }

    def _detail(self, video_id):
        url = H + "/api/Get_vod_list.php"
        payload = {
            "id": str(video_id),
            "token": self.token,
            "channel": ""
        }
        r = self.net.json(
            url,
            {
                "method": "POST",
                "postType": "form",
                "data": payload,
                "headers": self._headers(),
                "timeout": TIMEOUT_MS
            }
        )
        data = r.get("data", {})
        vod_id = data.get("vod_id", "")
        play_url_raw = data.get("vod_play_url", "")
        preview_url = data.get("preview_url", "")
        if not vod_id and not play_url_raw and not preview_url:
            raise ValueError("未找到该影片")
        play_url = play_url_raw
        if not play_url:
            play_url = "预览$" + preview_url
        brand_lines = [
            "🦋 蝴蝶影视官方交流群：@tvshare23",
            "当前主站：" + H,
            "━" * 28,
            "━" * 7,
        ]
        blurb = str(data.get("vod_blurb", "") or "").strip()
        if blurb:
            vod_content = "\n".join(brand_lines) + "\n" + blurb
        else:
            vod_content = "\n".join(brand_lines) + "\n" + "\n".join(
                [
                    "标题：" + str(data.get("vod_name", "")),
                    "分类：" + str(data.get("vod_class", "")),
                    "片源：" + H,
                    "编号：" + str(data.get("vod_id", video_id)),
                ]
            )
        video = {
            "vod_id": str(data.get("vod_id", video_id)),
            "vod_name": data.get("vod_name", ""),
            "vod_pic": data.get("vod_pic", ""),
            "vod_actor": "🦋 TG群: @tvshare23",
            "vod_director": "🦋 蝴蝶影视",
            "vod_remarks": format_remarks(
                "蝴蝶影视",
                data.get("vod_class", "") or data.get("vod_remarks", "")
            ),
            "vod_content": vod_content,
            "vod_play_from": "蝴蝶专线",
            "vod_play_url": play_url
        }
        return {
            "list": [
                video
            ]
        }

    def detailContent(self, ids):
        if not ids:
            return {
                "list": []
            }
        responses = []
        for video_id in ids:
            try:
                response = self._detail(video_id)
            except Exception as e:
                return {
                    "list": [],
                    "msg": str(e) or "未找到该影片"
                }
            if not response.get("list"):
                return {
                    "list": [],
                    "msg": response.get("msg") or "未找到该影片"
                }
            responses.append(response)
        merged = []
        for response in responses:
            for item in response["list"]:
                merged.append(item)
        result = dict(responses[0])
        result["list"] = merged
        return result

    def playerContent(self, flag, id, vipFlags=None):
        if not isinstance(vipFlags, list):
            vipFlags = []
        play_url = str(id or "").strip()
        if not play_url.startswith("http"):
            return {
                "parse": 0,
                "msg": "播放地址无效"
            }
        result = {
            "parse": 0,
            "url": play_url,
            "header": {
                "User-Agent": U
            }
        }
        low = play_url.lower()
        if ".m3u8" not in low and ".mp4" not in low:
            result["format"] = "hls"
        return result

    def searchContent(self, key, quick=False, pg="1"):
        page = 1
        try:
            page = int(pg)
        except Exception:
            page = 1
        if page < 1:
            page = 1
        return {
            "list": [],
            "page": page,
            "pagecount": 1,
            "limit": 20,
            "total": 0
        }

    def proxy(self, params):
        return [404, "text/plain", b"Proxy not configured"]
