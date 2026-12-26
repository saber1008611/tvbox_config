import argparse
import hashlib
import json
import re
import time
import zipfile
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from urllib.parse import urljoin

import httpx

from .logger import get_logger

logger = get_logger()

PROJECT_ROOT = Path(__file__).resolve().parents[2]

LOCAL_PREFIXES: tuple[str, ...] = ("http://127.0.0.1", "http://localhost")
LOCAL_FIELDS: tuple[str, ...] = ("wallpaper", "danmaku")
HOST_FIELDS: tuple[str, ...] = ("site", "host", "url")
ALIVE_RANK = 0
PROTECTED_RANK = 1
DEGRADED_RANK = 2
DEAD_RANK = 3

USER_AGENT = "okhttp/4.12.0"
URL_RE = re.compile(r"https?://[^\s\"'\\<>,;]+")
SPIDER_CLASS_RE = re.compile(r"Lcom/github/catvod/spider/([A-Za-z0-9_$]+);")


@dataclass
class Mirror:
    slug: str
    title: str
    output_name: str
    assets: dict[str, str]
    mirrors: dict[str, str]
    source_name: str | None = None
    base_url: str | None = None
    jar_url: str | None = None
    jar_pattern: str = "spider-*.jar"
    jar_suffix: str = ".jar"
    api_url: str | None = None
    tool_keys: frozenset[str] = field(default_factory=frozenset)
    snapshot_filter: Callable[[dict[str, Any]], dict[str, Any]] | None = None
    probe_assets: bool = False
    merge_sources: tuple[Path, ...] = ()
    root: Path | None = None
    extra_actions: tuple[str, ...] = ()
    audit_file: str | None = None
    lite_variant: str = "raw"

    @property
    def dir(self) -> Path:
        return self.root or PROJECT_ROOT / self.slug

    @property
    def source_file(self) -> Path:
        return self.dir / "source" / f"{self.source_name or self.slug}.raw.json"

    @property
    def asset_dir(self) -> Path:
        return self.dir / "assets"

    @property
    def jar_dir(self) -> Path:
        return self.dir / "jar"

    @property
    def probe_file(self) -> Path:
        return self.dir / "probe.json"

    @property
    def report_file(self) -> Path:
        return self.dir / "REPORT.md"

    @property
    def audit_path(self) -> Path | None:
        return None if self.audit_file is None else self.dir / self.audit_file


@dataclass(frozen=True)
class Audit:
    drop: frozenset[str] = frozenset()
    categories: dict[str, tuple[tuple[str, str], ...]] = field(default_factory=dict)
    audited_at: str = ""

    @property
    def empty(self) -> bool:
        return not self.drop and not self.categories


@dataclass(frozen=True)
class ProbeResult:
    url: str
    status: str
    seconds: float
    rank: int

    @property
    def alive(self) -> bool:
        return self.rank < DEAD_RANK


def load_config(mirror: Mirror) -> dict[str, Any]:
    with mirror.source_file.open(encoding="utf-8") as file:
        data: dict[str, Any] = json.load(file)
    return data


def jar_file(mirror: Mirror) -> Path:
    candidates = sorted(mirror.jar_dir.glob(mirror.jar_pattern))
    if not candidates:
        raise FileNotFoundError(f"缺少 spider jar: {mirror.jar_dir / mirror.jar_pattern}")
    return candidates[-1]


def spider_value(mirror: Mirror, base: str) -> str:
    jar = jar_file(mirror)
    digest = hashlib.md5(jar.read_bytes()).hexdigest()
    return f"{base}/jar/{jar.name};md5;{digest}"


def load_audit(mirror: Mirror) -> Audit:
    path = mirror.audit_path
    if path is None or not path.exists():
        return Audit()
    data: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    sites: dict[str, Any] = data.get("sites") or {}
    categories: dict[str, tuple[tuple[str, str], ...]] = {}
    for key, value in (data.get("categories") or {}).items():
        if not isinstance(value, list):
            continue
        names = (sites.get(str(key)) or {}).get("names") or {}
        categories[str(key)] = tuple((str(tid), str(names.get(str(tid)) or tid)) for tid in value)
    return Audit(
        drop=frozenset(str(key) for key in data.get("drop") or []),
        categories=categories,
        audited_at=str(data.get("audited_at") or ""),
    )


def apply_audit(audit: Audit, site: dict[str, Any]) -> bool:
    key = str(site.get("key"))
    if key in audit.drop:
        return False
    allowed = audit.categories.get(key)
    if allowed:
        site["categories"] = [{"type_id": tid, "type_name": name} for tid, name in allowed]
    return True


def _is_ascii_host(url: str) -> bool:
    host = url.split("//", 1)[-1].split("/", 1)[0]
    return host.isascii()


def site_hosts(mirror: Mirror, site: dict[str, Any]) -> list[str]:
    hosts: list[str] = []
    ext = site.get("ext")
    if isinstance(ext, dict):
        for field in HOST_FIELDS:
            value = ext.get(field)
            if isinstance(value, str):
                hosts.extend(part.strip() for part in value.split(",") if part.strip())
            elif isinstance(value, list):
                hosts.extend(str(part).strip() for part in value if str(part).strip())
    elif isinstance(ext, str):
        hosts.extend(part.strip() for part in ext.split(",") if part.strip())
    mirror_prefixes = tuple(mirror.mirrors.values())
    return [
        host
        for host in dict.fromkeys(hosts)
        if host.startswith("http")
        and not host.startswith(LOCAL_PREFIXES)
        and not host.startswith(mirror_prefixes)
        and host not in mirror.assets
    ]


def jar_classes(jar: Path) -> set[str]:
    classes: set[str] = set()
    with zipfile.ZipFile(jar) as archive:
        for name in archive.namelist():
            if name.endswith(".dex"):
                text = archive.read(name).decode("latin-1")
                classes.update(
                    match.group(1).split("$")[0] for match in SPIDER_CLASS_RE.finditer(text)
                )
    return classes


def merge_sites(mirror: Mirror, raw: dict[str, Any]) -> dict[str, Any]:
    if not mirror.merge_sources:
        return raw
    available = jar_classes(jar_file(mirror))
    sites = list(raw.get("sites", []))
    for source in mirror.merge_sources:
        if not source.exists():
            logger.warning(f"⚠️ 合并源不存在: {source}")
            continue
        extra = json.loads(source.read_text(encoding="utf-8"))
        for site in extra.get("sites", []):
            api = str(site.get("api", ""))
            if api.startswith("csp_") and api[4:].split("$")[0] in available:
                sites.append(site)
    logger.info(
        f"🔀 合并站点: 本源 {len(raw.get('sites', []))} + 外部 {len(sites) - len(raw.get('sites', []))}"
    )
    return {**raw, "sites": sites}


def asset_backends(mirror: Mirror) -> dict[str, list[str]]:
    if not mirror.probe_assets or not mirror.asset_dir.exists():
        return {}
    backends: dict[str, list[str]] = {}
    for name in mirror.assets.values():
        path = mirror.asset_dir / name
        if not path.exists():
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        urls = [match.group(0).rstrip("/") for match in URL_RE.finditer(text)]
        backends[name] = [url for url in dict.fromkeys(urls) if not url.startswith(LOCAL_PREFIXES)]
    return backends


def site_backends(
    mirror: Mirror, site: dict[str, Any], backends: dict[str, list[str]]
) -> list[str]:
    ext = site.get("ext")
    values: list[str] = []
    if isinstance(ext, str):
        values.append(ext)
    elif isinstance(ext, dict):
        values.extend(value for value in ext.values() if isinstance(value, str))
    hosts: list[str] = []
    for value in values:
        name = mirror.assets.get(value)
        if name:
            hosts.extend(backends.get(name, []))
    return list(dict.fromkeys(hosts))


def probe_one(client: httpx.Client, url: str) -> ProbeResult:
    if not _is_ascii_host(url):
        return ProbeResult(url=url, status="INVALID_HOST", seconds=0.0, rank=DEAD_RANK)
    started = time.perf_counter()
    try:
        response = client.get(url)
    except httpx.HTTPError as exc:
        elapsed = round(time.perf_counter() - started, 2)
        return ProbeResult(url=url, status=type(exc).__name__, seconds=elapsed, rank=DEAD_RANK)
    elapsed = round(time.perf_counter() - started, 2)
    code = response.status_code
    rank = ALIVE_RANK if code < 400 else PROTECTED_RANK if code < 500 else DEGRADED_RANK
    return ProbeResult(url=url, status=str(code), seconds=elapsed, rank=rank)


def probe_with_retry(client: httpx.Client, url: str, attempts: int) -> ProbeResult:
    best = probe_one(client, url)
    for _ in range(max(attempts, 1) - 1):
        if best.rank < DEAD_RANK:
            break
        retry = probe_one(client, url)
        if retry.rank < best.rank:
            best = retry
    return best


def probe_hosts(
    urls: list[str],
    *,
    workers: int = 16,
    timeout: float = 10.0,
    attempts: int = 2,
) -> dict[str, ProbeResult]:
    unique = list(dict.fromkeys(urls))
    limits = httpx.Limits(max_connections=workers * 2, max_keepalive_connections=workers)
    results: dict[str, ProbeResult] = {}
    headers = {"User-Agent": USER_AGENT, "Accept": "*/*"}
    with (
        httpx.Client(
            headers=headers, follow_redirects=True, timeout=timeout, limits=limits
        ) as client,
        ThreadPoolExecutor(max_workers=workers) as pool,
    ):
        for result in pool.map(lambda url: probe_with_retry(client, url, attempts), unique):
            results[result.url] = result
    return results


def probe_config(
    mirror: Mirror,
    config: dict[str, Any],
    *,
    workers: int = 16,
    timeout: float = 10.0,
    attempts: int = 2,
) -> dict[str, ProbeResult]:
    backends = asset_backends(mirror)
    urls = [
        host
        for site in config.get("sites", [])
        for host in site_hosts(mirror, site) + site_backends(mirror, site, backends)
    ]
    logger.info(f"⏳ 探测线路主机: {len(set(urls))} 个")
    results = probe_hosts(urls, workers=workers, timeout=timeout, attempts=attempts)
    dead = sum(1 for result in results.values() if result.rank == DEAD_RANK)
    logger.info(f"✅ 探测完成: 存活 {len(results) - dead} / 失效 {dead}")
    return results


def write_json(config: dict[str, Any], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as file:
        json.dump(config, file, ensure_ascii=False, indent=4)
        file.write("\n")


def write_probe_cache(mirror: Mirror, results: dict[str, ProbeResult]) -> None:
    payload = [
        {"url": item.url, "status": item.status, "seconds": item.seconds, "rank": item.rank}
        for item in sorted(results.values(), key=lambda entry: (entry.rank, entry.url))
    ]
    probed_at = datetime.now(UTC).strftime("%Y-%m-%d %H:%M:%SZ")
    write_json({"probed_at": probed_at, "hosts": payload}, mirror.probe_file)


def load_probe_cache(mirror: Mirror) -> dict[str, ProbeResult]:
    if not mirror.probe_file.exists():
        return {}
    data = json.loads(mirror.probe_file.read_text(encoding="utf-8"))
    results: dict[str, ProbeResult] = {}
    for item in data.get("hosts", []):
        url = item.get("url")
        if not isinstance(url, str):
            continue
        results[url] = ProbeResult(
            url=url,
            status=str(item.get("status", "")),
            seconds=float(item.get("seconds", 0.0)),
            rank=int(item.get("rank", DEAD_RANK)),
        )
    return results


def order_hosts(hosts: list[str], results: dict[str, ProbeResult]) -> list[str]:
    def sort_key(item: tuple[int, str]) -> tuple[int, float, int]:
        index, host = item
        result = results.get(host)
        if result is None:
            return (ALIVE_RANK, 0.0, index)
        return (result.rank, result.seconds, index)

    return [host for _, host in sorted(enumerate(hosts), key=sort_key)]


def site_rank(
    mirror: Mirror,
    site: dict[str, Any],
    results: dict[str, ProbeResult],
    backends: dict[str, list[str]] | None = None,
) -> int:
    hosts = site_hosts(mirror, site)
    if backends:
        hosts += site_backends(mirror, site, backends)
    if not hosts:
        return ALIVE_RANK
    return min(results.get(host, ProbeResult(host, "-", 0.0, ALIVE_RANK)).rank for host in hosts)


def reorder_site(site: dict[str, Any], results: dict[str, ProbeResult]) -> None:
    ext = site.get("ext")
    if not isinstance(ext, dict):
        return
    for name in HOST_FIELDS:
        value = ext.get(name)
        if isinstance(value, list):
            hosts = [str(part) for part in value]
            ordered = order_hosts(hosts, results)
            if ordered != hosts:
                ext[name] = ordered
        elif isinstance(value, str) and "," in value:
            hosts = [part.strip() for part in value.split(",") if part.strip()]
            ordered = order_hosts(hosts, results)
            if ordered != hosts:
                ext[name] = ",".join(ordered)


def drop_dead_hosts(site: dict[str, Any], results: dict[str, ProbeResult]) -> None:
    ext = site.get("ext")
    if not isinstance(ext, dict):
        return
    for name in HOST_FIELDS:
        value = ext.get(name)
        if isinstance(value, list):
            kept = [
                str(part)
                for part in value
                if results.get(str(part), ProbeResult(str(part), "-", 0.0, 0)).rank < DEAD_RANK
            ]
            if kept:
                ext[name] = kept
        elif isinstance(value, str) and "," in value:
            kept = [
                part.strip()
                for part in value.split(",")
                if part.strip()
                and results.get(part.strip(), ProbeResult(part.strip(), "-", 0.0, 0)).rank
                < DEAD_RANK
            ]
            if kept:
                ext[name] = ",".join(kept)


def normalize_site(mirror: Mirror, site: dict[str, Any]) -> None:
    if site.get("searchable") == 0:
        site.pop("quickSearch", None)
    elif site.get("searchable") is None and site.get("key") in mirror.tool_keys:
        site["searchable"] = 0
    if isinstance(site.get("type"), str):
        site["type"] = int(site["type"])


def localize(mirror: Mirror, value: Any, base: str) -> Any:
    if isinstance(value, str):
        name = mirror.assets.get(value)
        return f"{base}/assets/{name}" if name else value
    if isinstance(value, dict):
        return {key: localize(mirror, item, base) for key, item in value.items()}
    if isinstance(value, list):
        return [localize(mirror, item, base) for item in value]
    return value


def dedupe_sites(sites: list[dict[str, Any]]) -> list[dict[str, Any]]:
    seen: set[str] = set()
    unique: list[dict[str, Any]] = []
    for site in sites:
        ext = site.get("ext")
        signature = json.dumps(
            {"api": site.get("api"), "ext": ext, "key": site.get("key") if ext is None else None},
            ensure_ascii=False,
            sort_keys=True,
        )
        if signature in seen:
            logger.debug(f"🔁 去重站点: {site.get('key')}")
            continue
        seen.add(signature)
        unique.append(site)
    return unique


def _is_local_url(value: Any) -> bool:
    return isinstance(value, str) and value.startswith(LOCAL_PREFIXES)


def strip_local_endpoints(config: dict[str, Any]) -> None:
    for name in LOCAL_FIELDS:
        if _is_local_url(config.get(name)):
            config.pop(name)
    lives = config.get("lives")
    if isinstance(lives, list):
        kept = [
            item
            for item in lives
            if not (isinstance(item, dict) and _is_local_url(item.get("url")))
        ]
        if kept:
            config["lives"] = kept
        else:
            config.pop("lives")


def build_config(
    mirror: Mirror,
    raw: dict[str, Any],
    *,
    base: str,
    results: dict[str, ProbeResult],
    lite: bool = False,
    spider: Callable[[str], str] | None = None,
    audit: Audit | None = None,
) -> dict[str, Any]:
    config: dict[str, Any] = {
        key: localize(mirror, value, base) for key, value in raw.items() if key != "sites"
    }
    config["spider"] = (spider or (lambda value: spider_value(mirror, value)))(base)
    backends = asset_backends(mirror)
    ranked: list[tuple[int, dict[str, Any]]] = []
    for site in raw.get("sites", []):
        rank = site_rank(mirror, site, results, backends)
        item: dict[str, Any] = localize(mirror, site, base)
        if audit is not None and not apply_audit(audit, item):
            logger.debug(f"🩺 体检剔除站点: {item.get('key')}")
            continue
        reorder_site(item, results)
        if lite and rank == DEAD_RANK:
            logger.debug(f"🚫 精简丢弃站点: {item.get('key')}")
            continue
        if lite:
            drop_dead_hosts(item, results)
        normalize_site(mirror, item)
        ranked.append((rank, item))
    ranked.sort(key=lambda pair: pair[0])
    config["sites"] = dedupe_sites([item for _, item in ranked])
    if lite:
        strip_local_endpoints(config)
    return config


def _fetch(url: str, *, timeout: float) -> bytes:
    headers = {"User-Agent": USER_AGENT}
    proxies = [None, "http://127.0.0.1:7897"]
    last: Exception | None = None
    for proxy in proxies:
        try:
            with httpx.Client(
                headers=headers, follow_redirects=True, timeout=timeout, proxy=proxy
            ) as client:
                response = client.get(url)
                response.raise_for_status()
                return response.content
        except httpx.HTTPError as exc:
            last = exc
    raise RuntimeError(f"下载失败: {url}") from last


def refresh_source(mirror: Mirror, *, timeout: float = 60.0) -> None:
    if mirror.api_url is None:
        return
    payload = json.loads(_fetch(mirror.api_url, timeout=timeout).decode("utf-8"))
    config = mirror.snapshot_filter(payload) if mirror.snapshot_filter else payload
    write_json(config, mirror.source_file)
    logger.info(f"✅ 上游快照: {mirror.source_file.relative_to(PROJECT_ROOT)}")


def download_assets(mirror: Mirror, *, timeout: float = 60.0) -> list[tuple[str, str, int]]:
    mirror.asset_dir.mkdir(parents=True, exist_ok=True)
    mirror.jar_dir.mkdir(parents=True, exist_ok=True)
    entries: list[tuple[str, str, int]] = []
    for raw_url, name in mirror.assets.items():
        url = urljoin(f"{mirror.base_url}/", raw_url) if mirror.base_url else raw_url
        content = _fetch(url, timeout=timeout)
        (mirror.asset_dir / name).write_bytes(content)
        entries.append((raw_url, name, len(content)))
        logger.debug(f"✅ 资源: {name} ({len(content)} B)")
    if mirror.jar_url is None:
        return entries
    jar = _fetch(mirror.jar_url, timeout=timeout)
    digest = hashlib.md5(jar).hexdigest()
    target = mirror.jar_dir / f"{mirror.slug}-spider-{digest[:8]}{mirror.jar_suffix}"
    target.write_bytes(jar)
    for stale in mirror.jar_dir.glob(mirror.jar_pattern):
        if stale != target:
            stale.unlink()
    logger.info(f"✅ spider jar: {target.name} ({len(jar)} B, md5 {digest})")
    return entries


def _md5(path: Path) -> str:
    return hashlib.md5(path.read_bytes()).hexdigest()


def write_report(
    mirror: Mirror,
    raw: dict[str, Any],
    config: dict[str, Any],
    *,
    results: dict[str, ProbeResult],
    lite: dict[str, Any],
    audit: Audit | None = None,
) -> None:
    lines: list[str] = [f"# {mirror.title}优化报告", ""]
    raw_sites = raw.get("sites", [])
    lines += [
        f"- 原始站点数: {len(raw_sites)}",
        f"- 体检剔除站点数: {0 if audit is None else len(audit.drop)}",
        f"- 优化后站点数: {len(config['sites'])}",
        f"- 精简版站点数: {len(lite['sites'])}",
        f"- 探测主机数: {len(results)}",
        f"- 探测无法连通主机数: {sum(1 for item in results.values() if item.rank == DEAD_RANK)}",
        f"- 探测异常响应主机数: {sum(1 for item in results.values() if item.rank == DEGRADED_RANK)}",
        "",
        "## 资源本地化",
        "",
        "| 本地文件 | 大小 (B) | md5 |",
        "| --- | --- | --- |",
    ]
    for path in sorted(mirror.asset_dir.iterdir()) if mirror.asset_dir.exists() else []:
        lines.append(
            f"| `{mirror.slug}/assets/{path.name}` | {path.stat().st_size} | `{_md5(path)}` |"
        )
    jar = jar_file(mirror)
    lines.append(f"| `{mirror.slug}/jar/{jar.name}` | {jar.stat().st_size} | `{_md5(jar)}` |")
    lines += [
        "",
        "## 线路探测",
        "",
        "| 站点 key | 名称 | 线路 | 状态 | 耗时 (s) |",
        "| --- | --- | --- | --- | --- |",
    ]
    backends = asset_backends(mirror)
    for site in raw_sites:
        for host in site_hosts(mirror, site) + site_backends(mirror, site, backends):
            result = results.get(host)
            status = "-" if result is None else result.status
            seconds = "-" if result is None else f"{result.seconds:.2f}"
            lines.append(
                f"| `{site.get('key')}` | {site.get('name')} | {host} | {status} | {seconds} |"
            )
    dead_sites = [
        site
        for site in raw_sites
        if (site_hosts(mirror, site) or site_backends(mirror, site, backends))
        and site_rank(mirror, site, results, backends) == DEAD_RANK
    ]
    lines += ["", "## 全线路失效站点", ""]
    if dead_sites:
        lines += [f"- `{site.get('key')}` {site.get('name')}" for site in dead_sites]
    else:
        lines.append("- 无")
    if audit is not None and not audit.empty:
        lines += ["", "## 站点体检", "", f"- 体检时间: {audit.audited_at or '-'}"]
        lines.append(f"- 剔除站点: {len(audit.drop)}")
        lines += [f"  - `{key}`" for key in sorted(audit.drop)]
        lines.append(f"- 只保留有货分类: {len(audit.categories)} 站")
        for key, pairs in sorted(audit.categories.items()):
            names = ", ".join(name for _, name in pairs)
            lines.append(f"  - `{key}` 保留 {len(pairs)} 个分类: {names}")
    lines += ["", "## 优化动作", ""]
    lines += [
        "- spider jar 与全部 ext 资源镜像到本仓库: 原站失效不再影响使用",
        "- 站点内多线路按存活状态与响应耗时重排: 失效线路置后、精简版直接剔除",
        "- 按 `api + ext` 去重: 移除重复站点",
        "- 全线路失效站点移到列表末尾: 精简版直接剔除",
        "- `searchable: 0` 的站点移除 `quickSearch`; 工具类站点补 `searchable: 0`",
        "- 精简版剔除 127.0.0.1 本地依赖: wallpaper / danmaku / lives",
        "- 真实播放器体检（`uv run moyu-audit`）剔除不可用站点、修剪空分类",
        *mirror.extra_actions,
    ]
    mirror.report_file.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


def build_all(
    mirror: Mirror,
    *,
    refresh: bool,
    probe: bool,
    workers: int,
    timeout: float,
) -> None:
    if refresh:
        refresh_source(mirror, timeout=max(timeout, 60.0))
        download_assets(mirror, timeout=max(timeout, 60.0))
    raw = merge_sites(mirror, load_config(mirror))
    results = (
        probe_config(mirror, raw, workers=workers, timeout=timeout)
        if probe
        else load_probe_cache(mirror)
    )
    if probe and results:
        write_probe_cache(mirror, results)
    audit = load_audit(mirror)
    if not audit.empty:
        logger.info(
            f"🩺 体检名单: 剔除 {len(audit.drop)} 站 / 修剪分类 {len(audit.categories)} 站"
            f" ({audit.audited_at or '未标注时间'})"
        )
    outputs: dict[str, dict[str, Any]] = {}
    for name, base in mirror.mirrors.items():
        outputs[name] = build_config(mirror, raw, base=base, results=results, audit=audit)
        target = (
            mirror.dir / f"{mirror.output_name}.json"
            if name == "raw"
            else mirror.dir / f"{mirror.output_name}-{name}.json"
        )
        write_json(outputs[name], target)
    lite = build_config(
        mirror,
        raw,
        base=mirror.mirrors[mirror.lite_variant],
        results=results,
        lite=True,
        audit=audit,
    )
    write_json(lite, mirror.dir / f"{mirror.output_name}-lite.json")
    write_report(mirror, raw, outputs["raw"], results=results, lite=lite, audit=audit)
    logger.info(
        f"✅ 生成完成: {len(outputs['raw']['sites'])} 站点 / 精简版 {len(lite['sites'])} 站点"
    )


def main(mirror: Mirror, *, prog: str) -> None:
    parser = argparse.ArgumentParser(prog=prog)
    parser.add_argument("--refresh", action="store_true", help="重新下载上游 jar 与 ext 资源")
    parser.add_argument("--no-probe", action="store_true", help="复用 probe.json 不重新探测")
    parser.add_argument("--workers", type=int, default=16)
    parser.add_argument("--timeout", type=float, default=10.0)
    args = parser.parse_args()
    build_all(
        mirror,
        refresh=bool(args.refresh),
        probe=not bool(args.no_probe),
        workers=int(args.workers),
        timeout=float(args.timeout),
    )
