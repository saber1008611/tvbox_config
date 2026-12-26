import json
from pathlib import Path

import httpx
import pytest
import respx

from tvbox_config import moyu


def _result(url: str, rank: int, seconds: float = 0.1) -> moyu.ProbeResult:
    return moyu.ProbeResult(url=url, status=str(rank), seconds=seconds, rank=rank)


class TestSiteHosts:
    def test_dict_site_list(self) -> None:
        site = {"ext": {"site": ["https://a.com", "https://b.com"]}}
        assert moyu.site_hosts(site) == ["https://a.com", "https://b.com"]

    def test_dict_site_string_with_commas(self) -> None:
        site = {"ext": {"site": "https://a.com,https://b.com"}}
        assert moyu.site_hosts(site) == ["https://a.com", "https://b.com"]

    def test_plain_string_ext(self) -> None:
        assert moyu.site_hosts({"ext": "https://a.com"}) == ["https://a.com"]

    def test_skips_local_and_asset_urls(self) -> None:
        asset = next(iter(moyu.ASSETS))
        site = {"ext": {"site": ["http://127.0.0.1:5266/x", asset, "https://a.com"]}}
        assert moyu.site_hosts(site) == ["https://a.com"]

    def test_skips_encrypted_blob(self) -> None:
        assert moyu.site_hosts({"ext": "Acf4n+FgSJlps29HFqyt+ECG19M+iLto9fx"}) == []

    def test_missing_ext(self) -> None:
        assert moyu.site_hosts({}) == []


class TestOrdering:
    def test_alive_first_then_latency(self) -> None:
        results = {
            "https://slow.com": _result("https://slow.com", moyu.ALIVE_RANK, 2.0),
            "https://fast.com": _result("https://fast.com", moyu.ALIVE_RANK, 0.2),
            "https://dead.com": _result("https://dead.com", moyu.DEAD_RANK, 0.0),
        }
        hosts = ["https://dead.com", "https://slow.com", "https://fast.com"]
        assert moyu.order_hosts(hosts, results) == [
            "https://fast.com",
            "https://slow.com",
            "https://dead.com",
        ]

    def test_protected_before_dead(self) -> None:
        results = {
            "https://ok.com": _result("https://ok.com", moyu.ALIVE_RANK),
            "https://cf.com": _result("https://cf.com", moyu.PROTECTED_RANK),
            "https://dead.com": _result("https://dead.com", moyu.DEAD_RANK),
        }
        hosts = ["https://dead.com", "https://cf.com", "https://ok.com"]
        assert moyu.order_hosts(hosts, results) == [
            "https://ok.com",
            "https://cf.com",
            "https://dead.com",
        ]

    def test_site_rank_uses_best_host(self) -> None:
        results = {
            "https://dead.com": _result("https://dead.com", moyu.DEAD_RANK),
            "https://ok.com": _result("https://ok.com", moyu.ALIVE_RANK),
        }
        site = {"ext": {"site": ["https://dead.com", "https://ok.com"]}}
        assert moyu.site_rank(site, results) == moyu.ALIVE_RANK

    def test_site_rank_without_hosts_is_alive(self) -> None:
        assert moyu.site_rank({}, {}) == moyu.ALIVE_RANK


class TestReorderAndDrop:
    def test_reorder_site_mutates_list(self) -> None:
        results = {
            "https://dead.com": _result("https://dead.com", moyu.DEAD_RANK),
            "https://ok.com": _result("https://ok.com", moyu.ALIVE_RANK),
        }
        site = {"ext": {"site": ["https://dead.com", "https://ok.com"]}}
        moyu.reorder_site(site, results)
        assert site["ext"]["site"] == ["https://ok.com", "https://dead.com"]

    def test_reorder_site_keeps_string_shape(self) -> None:
        results = {
            "https://dead.com": _result("https://dead.com", moyu.DEAD_RANK),
            "https://ok.com": _result("https://ok.com", moyu.ALIVE_RANK),
        }
        site = {"ext": "https://dead.com,https://ok.com"}
        moyu.reorder_site(site, results)
        assert site["ext"] == "https://dead.com,https://ok.com"

    def test_reorder_site_string_host_field(self) -> None:
        results = {
            "https://dead.com": _result("https://dead.com", moyu.DEAD_RANK),
            "https://ok.com": _result("https://ok.com", moyu.ALIVE_RANK),
        }
        site = {"ext": {"site": "https://dead.com,https://ok.com"}}
        moyu.reorder_site(site, results)
        assert site["ext"]["site"] == "https://ok.com,https://dead.com"

    def test_drop_dead_hosts_keeps_alive(self) -> None:
        results = {
            "https://dead.com": _result("https://dead.com", moyu.DEAD_RANK),
            "https://ok.com": _result("https://ok.com", moyu.ALIVE_RANK),
        }
        site = {"ext": {"site": ["https://dead.com", "https://ok.com"]}}
        moyu.drop_dead_hosts(site, results)
        assert site["ext"]["site"] == ["https://ok.com"]

    def test_drop_dead_hosts_keeps_field_when_all_dead(self) -> None:
        results = {"https://dead.com": _result("https://dead.com", moyu.DEAD_RANK)}
        site = {"ext": {"site": ["https://dead.com"]}}
        moyu.drop_dead_hosts(site, results)
        assert site["ext"]["site"] == ["https://dead.com"]


class TestNormalize:
    def test_drops_quick_search_when_not_searchable(self) -> None:
        site = {"key": "x", "searchable": 0, "quickSearch": 1}
        moyu.normalize_site(site)
        assert "quickSearch" not in site

    def test_tool_site_gets_searchable_zero(self) -> None:
        site = {"key": "FishConfig"}
        moyu.normalize_site(site)
        assert site["searchable"] == 0

    def test_string_type_becomes_int(self) -> None:
        site = {"key": "x", "type": "3"}
        moyu.normalize_site(site)
        assert site["type"] == 3

    def test_keeps_declared_searchable(self) -> None:
        site = {"key": "x", "searchable": 1}
        moyu.normalize_site(site)
        assert site["searchable"] == 1


class TestLocalize:
    def test_replaces_asset_url(self) -> None:
        asset = next(iter(moyu.ASSETS))
        name = moyu.ASSETS[asset]
        assert moyu.localize(asset, "BASE") == f"BASE/assets/{name}"

    def test_keeps_unknown_url(self) -> None:
        assert moyu.localize("https://example.org/x.json", "BASE") == "https://example.org/x.json"

    def test_walks_nested_structures(self) -> None:
        asset = next(iter(moyu.ASSETS))
        value = {"a": [asset, 1], "b": {"c": asset}}
        result = moyu.localize(value, "BASE")
        assert result["a"][1] == 1
        assert result["b"]["c"].startswith("BASE/assets/")


class TestDedupe:
    def test_removes_identical_api_and_ext(self) -> None:
        sites = [
            {"key": "a", "api": "csp_X", "ext": {"site": ["https://a.com"]}},
            {"key": "b", "api": "csp_X", "ext": {"site": ["https://a.com"]}},
            {"key": "c", "api": "csp_X", "ext": {"site": ["https://b.com"]}},
        ]
        assert [site["key"] for site in moyu.dedupe_sites(sites)] == ["a", "c"]

    def test_keeps_sites_without_ext(self) -> None:
        sites = [{"key": "a", "api": "csp_X"}, {"key": "b", "api": "csp_X"}]
        assert len(moyu.dedupe_sites(sites)) == 2


class TestStripLocalEndpoints:
    def test_removes_local_wallpaper_and_danmaku(self) -> None:
        config = {"wallpaper": "http://127.0.0.1:9978/x", "danmaku": "http://127.0.0.1:5266/y"}
        moyu.strip_local_endpoints(config)
        assert config == {}

    def test_removes_local_lives_only(self) -> None:
        config = {
            "lives": [
                {"name": "local", "url": "http://127.0.0.1:5266/iptv.m3u"},
                {"name": "remote", "url": "https://live.example.com/a.m3u"},
            ]
        }
        moyu.strip_local_endpoints(config)
        assert config["lives"] == [{"name": "remote", "url": "https://live.example.com/a.m3u"}]

    def test_keeps_remote_values(self) -> None:
        config = {"wallpaper": "https://wall.example.com/a.jpg"}
        moyu.strip_local_endpoints(config)
        assert config["wallpaper"] == "https://wall.example.com/a.jpg"


class TestBuildConfig:
    @pytest.fixture(autouse=True)
    def _patch_spider(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setattr(moyu, "spider_value", lambda base: f"{base}/jar/spider.jar;md5;abc")

    def _raw(self) -> dict:
        asset = next(iter(moyu.ASSETS))
        return {
            "spider": "https://upstream/spider.jar",
            "wallpaper": "http://127.0.0.1:9978/proxy?do=wallpaper",
            "lives": [{"name": "l", "type": 0, "url": "http://127.0.0.1:5266/iptv.m3u"}],
            "sites": [
                {"key": "dead", "name": "x", "type": 3, "api": "csp_A", "ext": "https://dead.com"},
                {"key": "ok", "name": "y", "type": 3, "api": "csp_B", "ext": asset},
                {"key": "ok2", "name": "z", "type": 3, "api": "csp_B", "ext": asset},
            ],
        }

    def test_spider_is_rewritten(self) -> None:
        config = moyu.build_config(self._raw(), base="BASE", results={})
        assert config["spider"] == "BASE/jar/spider.jar;md5;abc"

    def test_dead_site_moved_last(self) -> None:
        results = {"https://dead.com": _result("https://dead.com", moyu.DEAD_RANK)}
        config = moyu.build_config(self._raw(), base="BASE", results=results)
        assert [site["key"] for site in config["sites"]] == ["ok", "dead"]

    def test_lite_drops_dead_site_and_local_endpoints(self) -> None:
        results = {"https://dead.com": _result("https://dead.com", moyu.DEAD_RANK)}
        config = moyu.build_config(self._raw(), base="BASE", results=results, lite=True)
        assert [site["key"] for site in config["sites"]] == ["ok"]
        assert "wallpaper" not in config
        assert "lives" not in config

    def test_lite_uses_ghproxy_mirror(self) -> None:
        base = moyu.MIRRORS[moyu.MOYU.lite_variant]
        config = moyu.build_config(self._raw(), base=base, results={}, lite=True)
        ext = next(site["ext"] for site in config["sites"] if site["key"] == "ok")
        assert base == (
            "https://gh-proxy.com/https://raw.githubusercontent.com/saber1008611/"
            "tvbox_config/main/moyu"
        )
        assert config["spider"].startswith(f"{base}/jar/")
        assert ext.startswith(f"{base}/assets/")

    def test_asset_url_localized(self) -> None:
        config = moyu.build_config(self._raw(), base="BASE", results={})
        ext = next(site["ext"] for site in config["sites"] if site["key"] == "ok")
        assert ext.startswith("BASE/assets/")


class TestProbe:
    @respx.mock
    def test_ok_status_ranked_alive(self) -> None:
        respx.get("https://ok.com").mock(return_value=httpx.Response(200))
        with httpx.Client(follow_redirects=True, timeout=5.0) as client:
            result = moyu._probe_one(client, "https://ok.com")
        assert result.rank == moyu.ALIVE_RANK
        assert result.status == "200"

    @respx.mock
    def test_forbidden_ranked_protected(self) -> None:
        respx.get("https://cf.com").mock(return_value=httpx.Response(403))
        with httpx.Client(follow_redirects=True, timeout=5.0) as client:
            result = moyu._probe_one(client, "https://cf.com")
        assert result.rank == moyu.PROTECTED_RANK

    @respx.mock
    def test_server_error_ranked_degraded(self) -> None:
        respx.get("https://err.com").mock(return_value=httpx.Response(500))
        with httpx.Client(follow_redirects=True, timeout=5.0) as client:
            result = moyu._probe_one(client, "https://err.com")
        assert result.rank == moyu.DEGRADED_RANK

    @respx.mock
    def test_connect_error_ranked_dead(self) -> None:
        respx.get("https://dead.com").mock(side_effect=httpx.ConnectError("boom"))
        with httpx.Client(follow_redirects=True, timeout=5.0) as client:
            result = moyu._probe_one(client, "https://dead.com")
        assert result.rank == moyu.DEAD_RANK
        assert result.status == "ConnectError"

    def test_non_ascii_host_is_dead(self) -> None:
        with httpx.Client(follow_redirects=True, timeout=5.0) as client:
            result = moyu._probe_one(client, "https://www.教父.com")
        assert result.rank == moyu.DEAD_RANK
        assert result.status == "INVALID_HOST"

    @respx.mock
    def test_retry_recovers_transient_failure(self) -> None:
        respx.get("https://flaky.com").mock(
            side_effect=[httpx.ConnectError("boom"), httpx.Response(200)]
        )
        with httpx.Client(follow_redirects=True, timeout=5.0) as client:
            result = moyu._probe_with_retry(client, "https://flaky.com", attempts=2)
        assert result.rank == moyu.ALIVE_RANK


class TestProbeCache:
    def test_roundtrip(self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
        monkeypatch.setattr(moyu.MOYU, "root", tmp_path)
        results = {"https://a.com": _result("https://a.com", moyu.ALIVE_RANK, 0.3)}
        moyu.write_probe_cache(results)
        loaded = moyu.load_probe_cache()
        assert loaded["https://a.com"].rank == moyu.ALIVE_RANK
        assert loaded["https://a.com"].seconds == 0.3

    def test_missing_file_is_empty(self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
        monkeypatch.setattr(moyu.MOYU, "root", tmp_path)
        assert moyu.load_probe_cache() == {}


class TestSourceSnapshot:
    def test_snapshot_is_valid_json(self) -> None:
        path = Path("moyu/source/moyu.raw.json")
        data = json.loads(path.read_text(encoding="utf-8"))
        assert data["spider"]
        assert isinstance(data["sites"], list)
        assert all(site.get("api", "").startswith("csp_") for site in data["sites"])

    def test_all_asset_urls_are_mapped(self) -> None:
        data = json.loads(Path("moyu/source/moyu.raw.json").read_text(encoding="utf-8"))
        urls: set[str] = set()

        def walk(value: object) -> None:
            if isinstance(value, str):
                if value.startswith("http"):
                    urls.add(value)
            elif isinstance(value, dict):
                for item in value.values():
                    walk(item)
            elif isinstance(value, list):
                for item in value:
                    walk(item)

        for site in data["sites"]:
            walk(site.get("ext"))
        remote = {url for url in urls if "tc-new.z.wiki" in url or "nos.netease.com" in url}
        assert remote
        assert remote <= set(moyu.ASSETS)

    def test_jar_present(self) -> None:
        assert moyu.jar_file().stat().st_size > 0
