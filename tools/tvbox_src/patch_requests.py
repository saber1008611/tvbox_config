#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""给依赖 requests 的蜘蛛加一层 urllib 兜底。

TVBox 的 Python 引擎不一定带 requests（实测 5 个站因此在真机上直接报错），
所以把 `import requests` 换成 "有就用、没有就用内置 urllib 实现"。
不需要改后续任何代码：shim 只实现这些脚本实际用到的那部分接口
（get/post + status_code/text/content/url/headers/json）。
"""

import io
import os
import sys

PY_DIR = r"G:\code\tvbox\myrepo\repo\py"
TARGETS = ["avxingqiu.py", "cartoon18.py", "lubo.py", "xanimu.py", "yinghua.py"]
MARK = "# --- bf urllib shim ---"

SHIM = """# --- bf urllib shim ---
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
        UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
              "(KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36")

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
                    if raw[:2] == b"\\x1f\\x8b":
                        raw = _bf_gzip.decompress(raw)
                    return _BfResp(r.getcode(), raw, r.geturl(), dict(r.headers))
            except Exception as exc:
                code = getattr(exc, "code", -1)
                try:
                    code = int(code)
                except Exception:
                    code = -1
                return _BfResp(code, str(exc).encode(), url, {})

        def get(self, url, headers=None, timeout=10, **kwargs):
            return self._open(url, headers=headers, timeout=timeout)

        def post(self, url, data=None, headers=None, timeout=10, **kwargs):
            return self._open(url, headers=headers, timeout=timeout, data=data)

        def request(self, method, url, headers=None, timeout=10, **kwargs):
            return self._open(url, headers=headers, timeout=timeout, data=kwargs.get("data"))

    requests = _BfRequests()
# --- end bf urllib shim ---
"""


def main():
    for name in TARGETS:
        path = os.path.join(PY_DIR, name)
        with io.open(path, "r", encoding="utf-8") as f:
            text = f.read()
        if MARK in text:
            print("%-16s already patched" % name)
            continue
        if "\nimport requests\n" not in text:
            print("%-16s no plain 'import requests' line" % name)
            continue
        text = text.replace("\nimport requests\n", "\n" + SHIM, 1)
        with io.open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        print("%-16s patched" % name)


if __name__ == "__main__":
    main()
