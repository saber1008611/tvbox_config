#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""给 TVBox type:3 Python 蜘蛛注入 / 刷新 bf 运行期补丁块。

所有补丁块都放在 blocks/*.py 里（从线上已验证的脚本里抽出来的原文），
本脚本只做两件事：把文件截断到"第一个补丁块之前"，再按固定顺序追加。
因此是幂等的，可以反复跑。

用法（在 tools/tvbox_src 目录下）：

    python bfpatch.py --dir ../../py                 # 处理该目录下全部 .py
    python bfpatch.py --dir ../../py newsite.py      # 只处理指定文件
    python bfpatch.py --dir ../../py --with mp4 ixxx.py
    python bfpatch.py --dir ../../py --check         # 只体检，不改文件

注入顺序（有依赖，别调换）：

    shim   →  # --- bf urllib shim ---          替换 `import requests`
    relay  →  # --- bf relay fallback ---       页面中转 + 探活
    pic    →  # --- bf pic relay ---            封面中转（带 ref）
    brand  →  # --- bf brand strip ---          品牌词清洗
    mp4    →  # --- bf mp4 resolve ---          （可选）播放页 302 → mp4
    media  →  # --- bf media relay ---          播放地址 /p/ 中转 + header

`mp4` 只给"播放地址是 `video.php?video=...` 这种会 302 到真实 mp4"的站用（例如 ixxx）。
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BLOCKS_DIR = HERE / "blocks"

SHIM_MARK = "# --- bf urllib shim ---"
APPEND_ORDER = ["relay", "pic", "brand", "mp4", "media"]

BLOCK_START = {
    "relay": "# --- bf relay fallback ---",
    "pic": "# --- bf pic relay ---",
    "brand": "# --- bf brand strip ---",
    "mp4": "# --- bf mp4 resolve ---",
    "media": "# --- bf media relay ---",
}


def load_block(name: str) -> str:
    return (BLOCKS_DIR / f"{name}.py").read_text(encoding="utf-8").rstrip("\n") + "\n"


def detect_newline(text: str) -> str:
    return "\r\n" if "\r\n" in text else "\n"


BLOCK_END = {
    "relay": "# --- end bf relay fallback ---",
    "pic": None,
    "brand": "# --- end bf brand strip ---",
    "mp4": "# --- end bf mp4 resolve ---",
    "media": "# --- bf media relay end ---",
}


PROTECTED = [
    ("# --- bf net shim", "# --- end bf net shim ---"),
]


def _protected_spans(text: str) -> list[tuple[int, int]]:
    out = []
    for start, end in PROTECTED:
        i = text.find(start)
        while i >= 0:
            j = text.find(end, i)
            j = (j + len(end)) if j >= 0 else len(text)
            out.append((i, j))
            i = text.find(start, j)
    return out


def _subtract(span: tuple[int, int], keep: list[tuple[int, int]]) -> list[tuple[int, int]]:
    pieces = [span]
    for k0, k1 in keep:
        nxt = []
        for p0, p1 in pieces:
            if k1 <= p0 or k0 >= p1:
                nxt.append((p0, p1))
                continue
            if p0 < k0:
                nxt.append((p0, k0))
            if k1 < p1:
                nxt.append((k1, p1))
        pieces = nxt
    return pieces


def strip_known_blocks(text: str) -> str:
    """删掉已知补丁块；块外的自定义代码（net shim、_wash_url 改动等）一律保留。"""
    protected = _protected_spans(text)
    spans = []
    for name, start in BLOCK_START.items():
        i = text.find(start)
        while i >= 0:
            end_mark = BLOCK_END[name]
            if end_mark and end_mark in text[i:]:
                j = text.index(end_mark, i) + len(end_mark)
            else:
                nxt = [text.find(m, i + len(start)) for m in BLOCK_START.values()]
                nxt = [p for p in nxt if p >= 0]
                j = min(nxt) if nxt else len(text)
            spans.extend(_subtract((i, j), protected))
            i = text.find(start, j)
    for i, j in sorted(spans, reverse=True):
        text = text[:i] + text[j:]
    return text.rstrip("\n") + "\n"


def inject_shim(text: str) -> tuple[str, str]:
    if SHIM_MARK in text:
        return text, "shim:present"
    lines = text.split("\n")
    for i, line in enumerate(lines):
        if line.strip() == "import requests":
            shim = load_block("shim")
            lines[i] = shim.rstrip("\n")
            return "\n".join(lines), "shim:injected"
    if "import requests" in text:
        return text, "shim:indented-skip"
    return text, "shim:absent"


def patch_file(path: Path, with_mp4: bool) -> str:
    raw = path.read_text(encoding="utf-8")
    nl = detect_newline(raw)
    text = raw.replace("\r\n", "\n")

    text, shim_state = inject_shim(text)
    text = strip_known_blocks(text)

    if "class Spider" not in text:
        return f"skip (no Spider class) [{shim_state}]"

    parts = [text.rstrip("\n")]
    for name in APPEND_ORDER:
        if name == "mp4" and not with_mp4:
            continue
        parts.append(load_block(name))
    out = "\n\n\n".join(parts).rstrip("\n") + "\n"
    if nl == "\r\n":
        out = out.replace("\n", "\r\n")
    path.write_text(out, encoding="utf-8", newline="")
    return f"patched {len(raw)} -> {len(out)}B [{shim_state}]"


def check_file(path: Path) -> str:
    text = path.read_text(encoding="utf-8")
    have = [n for n, m in BLOCK_START.items() if m in text]
    miss = [n for n in BLOCK_START if n not in have]
    shim = (
        "shim"
        if SHIM_MARK in text
        else ("NO-shim(has import requests)" if "import requests" in text else "no-requests")
    )
    return f"{shim:>26} | have={','.join(have) or '-'} | miss={','.join(miss) or '-'}"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default="../../py", help="脚本目录，默认 ../../py")
    ap.add_argument("--with", dest="with_blocks", default="", help="额外块，逗号分隔，例如 mp4")
    ap.add_argument("--check", action="store_true", help="只体检不改文件")
    ap.add_argument("files", nargs="*", help="只处理这些文件名（默认全部 .py）")
    args = ap.parse_args()

    root = (HERE / args.dir).resolve() if not Path(args.dir).is_absolute() else Path(args.dir)
    if not root.is_dir():
        print(f"目录不存在: {root}", file=sys.stderr)
        return 2

    extras = {x.strip() for x in args.with_blocks.split(",") if x.strip()}
    with_mp4 = "mp4" in extras
    targets = [root / f for f in args.files] if args.files else sorted(root.glob("*.py"))

    for p in targets:
        if p.suffix != ".py":
            print(f"{p.name:<20} skip (not .py)")
            continue
        if not p.exists():
            print(f"{p.name:<20} MISSING")
            continue
        if args.check:
            print(f"{p.name:<20} {check_file(p)}")
        else:
            print(f"{p.name:<20} {patch_file(p, with_mp4)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
