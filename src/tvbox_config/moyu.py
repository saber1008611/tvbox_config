from pathlib import Path
from typing import Any

from . import mirror as engine
from .mirror import Mirror, ProbeResult

MOYU = Mirror(
    slug="moyu",
    title="摸鱼源",
    output_name="moyu",
    assets={
        "https://tc-new.z.wiki/autoupload/k2fxc/20260918/r68R/douban.json": "douban.json",
        "https://tc-new.z.wiki/autoupload/k2fxc/20260918/yAKC/tmdb.json": "tmdb.json",
        "https://tc-new.z.wiki/autoupload/k2fxc/20260918/VbeD/share.json": "share.json",
        "https://tc-new.z.wiki/autoupload/k2fxc/20260918/8aF9/360.json": "360.json",
        "https://tc-new.z.wiki/autoupload/iYHTWVx6T8RrCmqdGD6MOdiO_OyvX7mIgxFBfDMDErs/20260320/oOf4/wogg.json": "wogg.json",
        "https://tc-new.z.wiki/autoupload/iYHTWVx6T8RrCmqdGD6MOdiO_OyvX7mIgxFBfDMDErs/20260715/bf45/fishdrive.json": "fishdrive.json",
        "https://nos.netease.com/ysf/89370c8ddf36b5e1beb4d71adb921bda.txt": "bili_kids_edu.json",
        "https://nos.netease.com/ysf/d7a21cf34ede56f5c686ecfba5fc7e3f.txt": "bili_primary.json",
        "https://nos.netease.com/ysf/8f55d520f8d70056695740ef151744a7.txt": "bili_junior.json",
        "https://nos.netease.com/ysf/c66a4b5356141c49fd45ec51568017b4.txt": "bili_senior.json",
        "https://nos.netease.com/ysf/0075389dca9afadd4614e9713765ff17.txt": "bili_heji.json",
        "https://nos.netease.com/ysf/6496356286589c68f52c2f99c0c674c7.txt": "bili_gequ.json",
        "https://lanyingjisu.oss-cn-wuhan-lr.aliyuncs.com/lyjszx.txt": "lyjszx.txt",
        "https://allinadmin.oss-cn-hangzhou.aliyuncs.com/bk/9.txt": "moli9.txt",
    },
    mirrors={
        "raw": "https://raw.githubusercontent.com/saber1008611/tvbox_config/main/moyu",
        "jsdelivr": "https://cdn.jsdelivr.net/gh/saber1008611/tvbox_config@main/moyu",
        "testingcf": "https://testingcf.jsdelivr.net/gh/saber1008611/tvbox_config@main/moyu",
        "ghproxy": (
            "https://gh-proxy.com/https://raw.githubusercontent.com/saber1008611/"
            "tvbox_config/main/moyu"
        ),
    },
    jar_url=(
        "https://qiniu.gongxueyun.com/upload/4919333/2026-11-29/report/"
        "905948676_2_1795953602223.jar"
    ),
    jar_pattern="moyu-spider-*.zip",
    jar_suffix=".zip",
    merge_sources=(engine.PROJECT_ROOT / "xiaosa" / "source" / "xiaosa-app.raw.json",),
    tool_keys=frozenset({"FishConfig", "Local", "Market", "push_agent", "Wallpaper"}),
    audit_file="source/site-audit.json",
    lite_variant="testingcf",
)

MOYU_DIR = MOYU.dir
SOURCE_FILE = MOYU.source_file
ASSET_DIR = MOYU.asset_dir
JAR_DIR = MOYU.jar_dir
ASSETS = MOYU.assets
MIRRORS = MOYU.mirrors
SPIDER_URL = MOYU.jar_url
JAR_PATTERN = MOYU.jar_pattern
TOOL_KEYS = MOYU.tool_keys
ALIVE_RANK = engine.ALIVE_RANK
PROTECTED_RANK = engine.PROTECTED_RANK
DEGRADED_RANK = engine.DEGRADED_RANK
DEAD_RANK = engine.DEAD_RANK
HOST_FIELDS = engine.HOST_FIELDS
LOCAL_FIELDS = engine.LOCAL_FIELDS
LOCAL_PREFIXES = engine.LOCAL_PREFIXES
PROJECT_ROOT = engine.PROJECT_ROOT


def load_config() -> dict[str, Any]:
    return engine.load_config(MOYU)


def jar_file() -> Path:
    return engine.jar_file(MOYU)


def spider_value(base: str) -> str:
    return engine.spider_value(MOYU, base)


def site_hosts(site: dict[str, Any]) -> list[str]:
    return engine.site_hosts(MOYU, site)


def _probe_one(client, url: str) -> ProbeResult:
    return engine.probe_one(client, url)


def _probe_with_retry(client, url: str, attempts: int) -> ProbeResult:
    return engine.probe_with_retry(client, url, attempts)


def probe_hosts(urls: list[str], **kwargs: Any) -> dict[str, ProbeResult]:
    return engine.probe_hosts(urls, **kwargs)


def probe_config(config: dict[str, Any], **kwargs: Any) -> dict[str, ProbeResult]:
    return engine.probe_config(MOYU, config, **kwargs)


def write_probe_cache(results: dict[str, ProbeResult]) -> None:
    engine.write_probe_cache(MOYU, results)


def load_probe_cache() -> dict[str, ProbeResult]:
    return engine.load_probe_cache(MOYU)


def order_hosts(hosts: list[str], results: dict[str, ProbeResult]) -> list[str]:
    return engine.order_hosts(hosts, results)


def site_rank(site: dict[str, Any], results: dict[str, ProbeResult]) -> int:
    return engine.site_rank(MOYU, site, results)


def reorder_site(site: dict[str, Any], results: dict[str, ProbeResult]) -> None:
    engine.reorder_site(site, results)


def drop_dead_hosts(site: dict[str, Any], results: dict[str, ProbeResult]) -> None:
    engine.drop_dead_hosts(site, results)


def normalize_site(site: dict[str, Any]) -> None:
    engine.normalize_site(MOYU, site)


def localize(value: Any, base: str) -> Any:
    return engine.localize(MOYU, value, base)


def dedupe_sites(sites: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return engine.dedupe_sites(sites)


def strip_local_endpoints(config: dict[str, Any]) -> None:
    engine.strip_local_endpoints(config)


def build_config(
    raw: dict[str, Any],
    *,
    base: str,
    results: dict[str, ProbeResult],
    lite: bool = False,
    audit: engine.Audit | None = None,
) -> dict[str, Any]:
    return engine.build_config(
        MOYU, raw, base=base, results=results, lite=lite, spider=spider_value, audit=audit
    )


def write_json(config: dict[str, Any], path: Path) -> None:
    engine.write_json(config, path)


def download_assets(**kwargs: Any) -> list[tuple[str, str, int]]:
    return engine.download_assets(MOYU, **kwargs)


def write_report(
    raw: dict[str, Any],
    config: dict[str, Any],
    *,
    results: dict[str, ProbeResult],
    lite: dict[str, Any],
) -> None:
    engine.write_report(MOYU, raw, config, results=results, lite=lite)


def build_all(*, refresh: bool, probe: bool, workers: int, timeout: float) -> None:
    engine.build_all(MOYU, refresh=refresh, probe=probe, workers=workers, timeout=timeout)


def main() -> None:
    engine.main(MOYU, prog="moyu-build")


if __name__ == "__main__":
    main()
