import json
import zipfile
from pathlib import Path

import pytest

from tvbox_config import mirror


def _fake_jar(path: Path, classes: list[str]) -> Path:
    body = "".join(f"Lcom/github/catvod/spider/{name};" for name in classes)
    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, "w") as jar:
        jar.writestr("classes.dex", body.encode("latin-1"))
    return path


def _fake_mirror(root: Path, merge_sources: tuple[Path, ...] = ()) -> mirror.Mirror:
    return mirror.Mirror(
        slug="demo",
        title="演示源",
        output_name="demo",
        assets={},
        mirrors={"raw": "https://example.com/demo"},
        jar_url="https://example.com/demo.jar",
        jar_pattern="demo-spider-*.jar",
        merge_sources=merge_sources,
        root=root,
    )


class TestJarClasses:
    def test_reads_all_dex_entries(self, tmp_path: Path) -> None:
        jar = _fake_jar(tmp_path / "demo-spider-abc.jar", ["AppFox", "App99$1"])
        assert mirror.jar_classes(jar) == {"AppFox", "App99"}

    def test_missing_jar_raises(self, tmp_path: Path) -> None:
        with pytest.raises(FileNotFoundError):
            mirror.jar_classes(tmp_path / "nope.jar")


class TestMergeSites:
    def test_appends_only_supported_sites(self, tmp_path: Path) -> None:
        _fake_jar(tmp_path / "jar" / "demo-spider-abc.jar", ["AppFox"])
        snapshot = tmp_path / "source" / "extra.json"
        snapshot.parent.mkdir(parents=True)
        snapshot.write_text(
            json.dumps(
                {
                    "sites": [
                        {"key": "a", "name": "支持", "api": "csp_AppFox"},
                        {"key": "b", "name": "不支持", "api": "csp_Gulu"},
                        {"key": "c", "name": "普通", "type": 1, "api": "https://x.test"},
                    ]
                }
            ),
            encoding="utf-8",
        )
        demo = _fake_mirror(tmp_path, (snapshot,))
        raw = {"sites": [{"key": "base", "name": "基础", "api": "csp_AppFox"}]}
        merged = mirror.merge_sites(demo, raw)
        assert [site["key"] for site in merged["sites"]] == ["base", "a"]
        assert [site["key"] for site in raw["sites"]] == ["base"]

    def test_appends_without_dedupe(self, tmp_path: Path) -> None:
        _fake_jar(tmp_path / "jar" / "demo-spider-abc.jar", ["AppFox"])
        snapshot = tmp_path / "source" / "extra.json"
        snapshot.parent.mkdir(parents=True)
        snapshot.write_text(
            json.dumps(
                {"sites": [{"key": "dup", "name": "重复", "api": "csp_AppFox", "ext": "x"}]}
            ),
            encoding="utf-8",
        )
        demo = _fake_mirror(tmp_path, (snapshot,))
        raw = {"sites": [{"key": "base", "name": "基础", "api": "csp_AppFox", "ext": "x"}]}
        merged = mirror.merge_sites(demo, raw)
        assert [site["key"] for site in merged["sites"]] == ["base", "dup"]
        assert [site["key"] for site in mirror.dedupe_sites(merged["sites"])] == ["base"]

    def test_no_merge_sources_is_noop(self, tmp_path: Path) -> None:
        demo = _fake_mirror(tmp_path)
        raw = {"sites": [{"key": "base", "name": "基础", "api": "csp_AppFox"}]}
        assert mirror.merge_sites(demo, raw) is raw

    def test_missing_snapshot_skipped(self, tmp_path: Path) -> None:
        _fake_jar(tmp_path / "jar" / "demo-spider-abc.jar", ["AppFox"])
        demo = _fake_mirror(tmp_path, (tmp_path / "source" / "absent.json",))
        raw = {"sites": []}
        assert mirror.merge_sites(demo, raw)["sites"] == []

    @pytest.mark.parametrize("api", ["csp_AppFox", "csp_AppFox$1"])
    def test_class_suffix_stripped(self, tmp_path: Path, api: str) -> None:
        _fake_jar(tmp_path / "jar" / "demo-spider-abc.jar", ["AppFox"])
        snapshot = tmp_path / "source" / "extra.json"
        snapshot.parent.mkdir(parents=True)
        snapshot.write_text(
            json.dumps({"sites": [{"key": "a", "name": "支持", "api": api}]}),
            encoding="utf-8",
        )
        demo = _fake_mirror(tmp_path, (snapshot,))
        assert len(mirror.merge_sites(demo, {"sites": []})["sites"]) == 1
