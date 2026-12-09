import argparse
import json
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import httpx

from . import moyu
from . import mirror as engine
from .logger import get_logger
from .mirror import PROJECT_ROOT, Audit, Mirror, write_json

logger = get_logger()

DEFAULT_SERVICE = "http://127.0.0.1:55991"
CALL_TIMEOUT_MS = 180_000
CATEGORY_LIMIT = 40
CONFIG_WORDS = ("配置", "设置", "登陆", "登录", "peizhi", "config", "setting")
PAGES = ("1", "2")


def looks_like_config(item: dict[str, Any]) -> bool:
    name = str(item.get("type_name") or item.get("type_id") or "")
    return any(word in name.lower() for word in CONFIG_WORDS)


def call(service: str, body: dict[str, Any], *, timeout: float = 900.0) -> Any:
    with httpx.Client(timeout=timeout) as client:
        response = client.post(f"{service}/spider/call", json=body)
    response.raise_for_status()
    payload = response.json()
    if payload.get("code") not in (0, None):
        message = payload.get("msg") or payload.get("error") or "spider 调用失败"
        raise RuntimeError(str(message))
    data = payload.get("data")
    if isinstance(data, str):
        data = json.loads(data) if data.strip() else None
    return data


def _classes(service: str, base: dict[str, Any]) -> list[dict[str, Any]]:
    data = call(service, {**base, "method": "homeContent", "filter": True})
    raw = data.get("class") if isinstance(data, dict) else None
    return [
        item
        for item in (raw or [])
        if isinstance(item, dict)
        and item.get("type_id") is not None
        and not looks_like_config(item)
    ]


def _count(service: str, base: dict[str, Any], tid: str) -> int:
    best = 0
    for page in PAGES:
        try:
            data = call(
                service,
                {
                    **base,
                    "method": "categoryContent",
                    "tid": tid,
                    "pg": page,
                    "filter": True,
                    "extend": {},
                },
            )
        except Exception:  # noqa: BLE001
            continue
        items = data.get("list") if isinstance(data, dict) else None
        if items:
            best = max(best, len(items))
    return best


def audit_site(service: str, site: dict[str, Any], jar: str) -> dict[str, Any]:
    base: dict[str, Any] = {
        "siteKey": site["key"],
        "api": site.get("api"),
        "ext": site.get("ext"),
        "jar": jar,
        "timeoutMs": CALL_TIMEOUT_MS,
    }
    started = time.time()
    try:
        classes = _classes(service, base)
    except Exception as exc:  # noqa: BLE001
        return {
            "verdict": "FAILED",
            "classes": 0,
            "ms": int((time.time() - started) * 1000),
            "error": f"{type(exc).__name__}: {exc}",
            "counts": {},
            "names": {},
        }
    names: dict[str, str] = {}
    counts: dict[str, int] = {}
    for item in classes[:CATEGORY_LIMIT]:
        tid = str(item["type_id"])
        names[tid] = str(item.get("type_name") or tid)
        counts[tid] = _count(service, base, tid)
    verdict = "OK" if any(counts.values()) else "DEGRADED"
    return {
        "verdict": verdict,
        "classes": len(classes),
        "ms": int((time.time() - started) * 1000),
        "error": "",
        "counts": counts,
        "names": names,
    }


def build_audit(
    sites: dict[str, dict[str, Any]], *, service: str, keep: frozenset[str] = frozenset()
) -> dict[str, Any]:
    drop: list[str] = []
    categories: dict[str, list[str]] = {}
    for key, row in sites.items():
        if key in keep:
            continue
        alive = [tid for tid, count in row["counts"].items() if count > 0]
        if row["verdict"] == "FAILED" or not alive:
            drop.append(key)
            continue
        if len(alive) < len(row["counts"]):
            categories[key] = alive
    return {
        "audited_at": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "service": service,
        "pages": list(PAGES),
        "drop": sorted(drop),
        "categories": categories,
        "sites": sites,
    }


def main() -> None:
    parser = argparse.ArgumentParser(prog="moyu-audit")
    parser.add_argument("--service", default=DEFAULT_SERVICE)
    parser.add_argument("--only", default="", help="逗号分隔的站点 key，只体检这些站")
    parser.add_argument("--out", default="", help="输出路径，默认 mirror.audit_path")
    parser.add_argument("--merge", action="store_true", help="与已有体检结果合并，不丢其它站点")
    args = parser.parse_args()

    mirror: Mirror = moyu.MOYU
    out = Path(args.out) if args.out else mirror.audit_path
    if out is None:
        raise SystemExit("该镜像未配置 audit_file")
    config = moyu.load_config()
    jar = moyu.spider_value(mirror.mirrors["raw"]).split(";md5;")[0]
    only = {item.strip() for item in args.only.split(",") if item.strip()}
    merged = engine.merge_sites(mirror, config)
    targets = [site for site in merged.get("sites", []) if not only or site.get("key") in only]
    logger.info(f"🔍 体检站点: {len(targets)} / jar {jar}")

    rows: dict[str, dict[str, Any]] = {}
    if args.merge and out.exists():
        previous: dict[str, Any] = json.loads(out.read_text(encoding="utf-8"))
        rows.update(previous.get("sites") or {})
        logger.info(f"♻️ 合并已有体检: {len(rows)} 站")
    for index, site in enumerate(targets, start=1):
        row = audit_site(args.service, site, jar)
        rows[str(site["key"])] = row
        alive = sum(1 for count in row["counts"].values() if count > 0)
        logger.info(
            f"[{index}/{len(targets)}] {row['verdict']:8s} {site['key']:20s}"
            f" 分类 {row['classes']:2d} 有货 {alive:2d} {row['ms']}ms {row['error'][:60]}"
        )
        payload = build_audit(rows, service=args.service, keep=mirror.tool_keys)
        payload["sites"] = rows
        write_json(payload, out)

    payload = build_audit(rows, service=args.service, keep=mirror.tool_keys)
    write_json(payload, out)
    logger.info(
        f"✅ 体检完成: 剔除 {len(payload['drop'])} 站 / 修剪分类 {len(payload['categories'])} 站"
        f" → {out.relative_to(PROJECT_ROOT)}"
    )


if __name__ == "__main__":
    main()
