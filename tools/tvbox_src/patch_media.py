from __future__ import annotations

import re
from pathlib import Path

PY_DIR = Path(r"G:\code\tvbox\myrepo\repo\py")
MARK = "# --- bf media relay ---"

BLOCK = """# --- bf media relay ---
_BF_CF_PORTS = {"", "80", "443", "8080", "8443", "2052", "2053", "2082", "2083",
                "2086", "2087", "2095", "2096", "8880"}
_BF_SELF_HOSTS = ("tvboxsaber.dpdns.org", "raw.githubusercontent.com", "jsdelivr.net")
_BF_BLOCKED_HOSTS = ("www.grko8wh.vip", "www.uqhf6f3.vip", "www.91yhdm.com",\n                      "mp4-cdn77.xvideos-cdn.com", "clean.5568999.cc.cd")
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
    mode = _BF_MEDIA_MODE.get(host)
    if mode is None:
        mode = "relay" if not _bf_url_reachable(u) else "direct"
        _BF_MEDIA_MODE[host] = mode
    return _bf_media_proxy_url(u) if mode == "relay" else u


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
"""


def patch(path: Path) -> None:
    text = path.read_text(encoding="utf-8", errors="replace")
    if MARK in text:
        head = text.split(MARK)[0].rstrip() + "\n"
        text = head
    text = text.rstrip() + "\n\n\n" + BLOCK
    path.write_text(text, encoding="utf-8")
    print("patched", path.name, len(text))


if __name__ == "__main__":
    for name in [
        "5x5x18",
        "51heiliao",
        "cartoon18",
        "qimao",
        "yinghua",
        "avxingqiu",
        "ixxx",
        "xanimu",
    ]:
        patch(PY_DIR / (name + ".py"))
