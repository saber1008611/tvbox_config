# --- bf mp4 resolve ---
def _bf_no_redirect(u, referer=""):
    import ssl as _bf_ssl
    import urllib.request as _bf_ur

    ctx = _bf_ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = _bf_ssl.CERT_NONE

    class _NoRedir(_bf_ur.HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, hdrs, newurl):
            return None

    hdrs = {"User-Agent": _BF_PROBE_UA}
    if referer:
        hdrs["Referer"] = referer
    opener = _bf_ur.build_opener(_NoRedir, _bf_ur.HTTPSHandler(context=ctx))
    try:
        with opener.open(_bf_ur.Request(u, headers=hdrs), timeout=15) as r:
            return r.getcode(), r.headers.get("Location") or ""
    except Exception as e:
        code = getattr(e, "code", None)
        hdrs2 = getattr(e, "headers", None)
        if code and hdrs2:
            return code, hdrs2.get("Location") or ""
        return None, ""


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


Spider.playerContent = _bf_playerContent
# --- end bf mp4 resolve ---
