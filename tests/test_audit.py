import json
import zipfile
from pathlib import Path

from tvbox_config import mirror


def _mirror(root: Path, *, audit_file: str | None = "source/site-audit.json") -> mirror.Mirror:
    return mirror.Mirror(
        slug="demo",
        title="演示源",
        output_name="demo",
        assets={},
        mirrors={"raw": "https://example.com/demo"},
        jar_url="https://example.com/demo.jar",
        jar_pattern="demo-spider-*.jar",
        root=root,
        audit_file=audit_file,
    )


def _jar(root: Path) -> None:
    path = root / "jar" / "demo-spider-abc.jar"
    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, "w") as jar:
        jar.writestr("classes.dex", b"")


def _raw() -> dict:
    return {
        "spider": "x",
        "sites": [
            {
                "key": "keep",
                "name": "留",
                "api": "csp_A",
                "categories": [
                    {"type_id": "1", "type_name": "空分类"},
                    {"type_id": "2", "type_name": "有货分类"},
                ],
            },
            {"key": "drop", "name": "删", "api": "csp_B"},
        ],
    }


class TestLoadAudit:
    def test_missing_file_is_empty(self, tmp_path: Path) -> None:
        audit = mirror.load_audit(_mirror(tmp_path))
        assert audit.empty
        assert audit.drop == frozenset()

    def test_unconfigured_mirror_is_empty(self, tmp_path: Path) -> None:
        assert mirror.load_audit(_mirror(tmp_path, audit_file=None)).empty

    def test_reads_drop_and_categories(self, tmp_path: Path) -> None:
        path = tmp_path / "source" / "site-audit.json"
        path.parent.mkdir(parents=True)
        path.write_text(
            json.dumps(
                {
                    "audited_at": "2026-12-09T00:00:00Z",
                    "drop": ["b"],
                    "categories": {"a": ["2"]},
                    "sites": {"a": {"names": {"2": "有货分类"}}},
                }
            ),
            encoding="utf-8",
        )
        audit = mirror.load_audit(_mirror(tmp_path))
        assert audit.drop == frozenset({"b"})
        assert audit.categories["a"] == (("2", "有货分类"),)
        assert audit.audited_at == "2026-12-09T00:00:00Z"


class TestApplyAudit:
    def test_drop_returns_false(self) -> None:
        assert mirror.apply_audit(mirror.Audit(drop=frozenset({"x"})), {"key": "x"}) is False

    def test_sets_categories_from_whitelist(self) -> None:
        site: dict = {"key": "x", "categories": [{"type_id": "1", "type_name": "空"}]}
        audit = mirror.Audit(categories={"x": (("2", "有货"),)})
        assert mirror.apply_audit(audit, site) is True
        assert site["categories"] == [{"type_id": "2", "type_name": "有货"}]

    def test_no_whitelist_keeps_all(self) -> None:
        site = {"key": "x", "categories": [{"type_id": "1"}]}
        mirror.apply_audit(mirror.Audit(), site)
        assert len(site["categories"]) == 1

    def test_unknown_key_untouched(self) -> None:
        site = {"key": "y", "categories": [{"type_id": "1"}]}
        assert mirror.apply_audit(mirror.Audit(drop=frozenset({"x"})), site) is True
        assert len(site["categories"]) == 1


class TestBuildConfigWithAudit:
    def test_drops_and_prunes(self, tmp_path: Path) -> None:
        _jar(tmp_path)
        audit = mirror.Audit(drop=frozenset({"drop"}), categories={"keep": (("2", "有货"),)})
        config = mirror.build_config(
            _mirror(tmp_path),
            _raw(),
            base="https://example.com/demo",
            results={},
            audit=audit,
        )
        assert [site["key"] for site in config["sites"]] == ["keep"]
        assert [item["type_id"] for item in config["sites"][0]["categories"]] == ["2"]

    def test_without_audit_keeps_all(self, tmp_path: Path) -> None:
        _jar(tmp_path)
        config = mirror.build_config(
            _mirror(tmp_path), _raw(), base="https://example.com/demo", results={}
        )
        assert [site["key"] for site in config["sites"]] == ["keep", "drop"]
