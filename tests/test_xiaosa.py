import hashlib
import json
from pathlib import Path
from typing import Any

import pytest

from tvbox_config import mirror as engine
from tvbox_config import xiaosa

BASE = "https://example.test/xiaosa"


def _payload() -> dict[str, Any]:
    return {
        "spider": "./spider.jar;md5;deadbeef",
        "wallpaper": "http://127.0.0.1:9978/file/wallpaper.json",
        "logo": "https://pic.example/logo.webp",
        "danmaku": "http://127.0.0.1:9978/file/danmaku.json",
        "parses": [{"name": "jx", "type": 1, "url": "https://jx.example/?url="}],
        "rules": [{"name": "qq", "hosts": ["v.qq.com"], "rule": "a"}],
        "doh": [{"name": "ali", "url": "https://doh.example/dns-query"}],
        "flags": ["youku", "qq"],
        "ads": ["mimg.0c1q0l.cn"],
        "lives": [{}],
        "sites": [
            {
                "key": "app1",
                "name": "热播 • APP",
                "type": 3,
                "api": "csp_AppRJ",
                "ext": {"url": "http://v.rbotv.cn"},
            },
            {
                "key": "app2",
                "name": "快映 • APP",
                "type": 3,
                "api": "csp_AppFox",
                "ext": "./json/ky4kbgq7b273.json",
            },
            {"key": "magnet", "name": "New6V • 磁力", "type": 0, "api": "csp_New6V"},
            {"key": "listen", "name": "世界听书", "type": 4, "api": "./py/世界听书.py"},
        ],
    }


class TestSnapshotFilter:
    def test_keeps_only_app_sites(self) -> None:
        config = xiaosa.app_only(_payload())
        assert [site["key"] for site in config["sites"]] == ["app1", "app2"]

    def test_keeps_global_keys_only(self) -> None:
        config = xiaosa.app_only(_payload())
        assert set(config) == {"spider", "logo", "parses", "rules", "doh", "flags", "ads", "sites"}

    def test_drops_local_wallpaper_and_lives(self) -> None:
        config = xiaosa.app_only(_payload())
        assert "wallpaper" not in config
        assert "danmaku" not in config
        assert "lives" not in config


class TestBuildConfig:
    def test_localizes_ext_asset(self) -> None:
        config = engine.build_config(
            xiaosa.XIAOSA, xiaosa.app_only(_payload()), base=BASE, results={}
        )
        fox = next(site for site in config["sites"] if site["key"] == "app2")
        assert fox["ext"] == f"{BASE}/assets/ky4kbgq7b273.json"

    def test_no_local_endpoints(self) -> None:
        config = engine.build_config(
            xiaosa.XIAOSA, xiaosa.app_only(_payload()), base=BASE, results={}
        )
        assert "127.0.0.1" not in json.dumps(config, ensure_ascii=False)

    def test_spider_points_to_mirrored_jar(self) -> None:
        config = engine.build_config(
            xiaosa.XIAOSA, xiaosa.app_only(_payload()), base=BASE, results={}
        )
        jar = engine.jar_file(xiaosa.XIAOSA)
        digest = hashlib.md5(jar.read_bytes()).hexdigest()
        assert config["spider"] == f"{BASE}/jar/{jar.name};md5;{digest}"
        assert jar.name.startswith("xiaosa-spider-")

    def test_logo_localized(self) -> None:
        config = engine.build_config(
            xiaosa.XIAOSA, xiaosa.app_only(_payload()), base=BASE, results={}
        )
        logo_url = next(url for url, name in xiaosa.XIAOSA.assets.items() if name == "logo.webp")
        payload = xiaosa.app_only(_payload())
        payload["logo"] = logo_url
        config = engine.build_config(xiaosa.XIAOSA, payload, base=BASE, results={})
        assert config["logo"] == f"{BASE}/assets/logo.webp"


@pytest.fixture
def temp_mirror(tmp_path: Path) -> engine.Mirror:
    mirror = engine.Mirror(
        slug="tmp",
        title="临时源",
        output_name="tmp",
        assets={"cfg": "cfg.txt"},
        mirrors={"raw": "https://example.test/tmp"},
        probe_assets=True,
        root=tmp_path,
    )
    (tmp_path / "assets").mkdir()
    (tmp_path / "assets" / "cfg.txt").write_text(
        '{"domain": "http://1.2.3.4:5678", "enabled": true}', encoding="utf-8"
    )
    return mirror


class TestAssetBackends:
    def test_extracts_backend_urls(self, temp_mirror: engine.Mirror) -> None:
        backends = engine.asset_backends(temp_mirror)
        assert backends == {"cfg.txt": ["http://1.2.3.4:5678"]}

    def test_disabled_when_flag_off(self, temp_mirror: engine.Mirror) -> None:
        temp_mirror.probe_assets = False
        assert engine.asset_backends(temp_mirror) == {}

    def test_site_backends_follows_ext(self, temp_mirror: engine.Mirror) -> None:
        backends = engine.asset_backends(temp_mirror)
        site = {"key": "x", "name": "x", "type": 3, "api": "csp_AppQi", "ext": "cfg"}
        assert engine.site_backends(temp_mirror, site, backends) == ["http://1.2.3.4:5678"]

    def test_rank_counts_dead_backend(self, temp_mirror: engine.Mirror) -> None:
        backends = engine.asset_backends(temp_mirror)
        site = {"key": "x", "name": "x", "type": 3, "api": "csp_AppQi", "ext": "cfg"}
        results = {
            "http://1.2.3.4:5678": engine.ProbeResult(
                "http://1.2.3.4:5678", "500", 0.2, engine.DEAD_RANK
            )
        }
        assert engine.site_rank(temp_mirror, site, results, backends) == engine.DEAD_RANK

    def test_lite_drops_dead_backend_site(self, temp_mirror: engine.Mirror) -> None:
        raw = {
            "spider": "x",
            "sites": [
                {"key": "dead", "name": "死 • APP", "type": 3, "api": "csp_AppQi", "ext": "cfg"},
                {"key": "live", "name": "活 • APP", "type": 3, "api": "csp_Gulu"},
            ],
        }
        results = {
            "http://1.2.3.4:5678": engine.ProbeResult(
                "http://1.2.3.4:5678", "500", 0.2, engine.DEAD_RANK
            )
        }
        lite = engine.build_config(
            temp_mirror, raw, base="B", results=results, lite=True, spider=lambda base: "x"
        )
        assert [site["key"] for site in lite["sites"]] == ["live"]
        full = engine.build_config(
            temp_mirror, raw, base="B", results=results, spider=lambda base: "x"
        )
        assert [site["key"] for site in full["sites"]] == ["live", "dead"]
