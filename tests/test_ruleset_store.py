"""规则目录副本（copy-to-store）测试。

目标：导入或复制后，规则不依赖用户原始路径；原目录删除后规则仍可用。

运行：
    .venv/bin/python -m unittest discover -s tests -v
"""

from __future__ import annotations

import base64
import io
import json
import shutil
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.ruleset_pack import (  # noqa: E402
    build_export_zip,
    copy_rule_files,
    iter_rule_files,
)
from src.webapp import WebApp  # noqa: E402


def make_zip(files: dict[str, str], *, name: str = "导入规则") -> str:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as zf:
        manifest = {
            "format": "loop-ai-ruleset-v1",
            "name": name,
            "node_rules": {"implement_code": ["api.md"]},
        }
        zf.writestr(
            "ruleset.manifest.json",
            json.dumps(manifest, ensure_ascii=False),
        )
        for rel, content in files.items():
            zf.writestr(f"files/{rel}", content)
    return base64.b64encode(buffer.getvalue()).decode()


class RuleFileHelpersTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp()).resolve()
        self.src = self.tmp / "src"
        self.src.mkdir()
        (self.src / "a.md").write_text("# a", encoding="utf-8")
        (self.src / "sub").mkdir()
        (self.src / "sub" / "b.md").write_text("# b", encoding="utf-8")
        (self.src / "notes.txt").write_text("t", encoding="utf-8")
        (self.src / "pic.png").write_bytes(b"\x89PNG")
        (self.src / ".hidden.md").write_text("h", encoding="utf-8")

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_iter_skips_hidden_and_binary(self) -> None:
        names = sorted(p.name for p in iter_rule_files(self.src))
        self.assertEqual(names, ["a.md", "b.md", "notes.txt"])

    def test_copy_preserves_structure(self) -> None:
        dst = self.tmp / "dst"
        written = copy_rule_files(self.src, dst)
        rels = sorted(
            Path(w).resolve().relative_to(dst.resolve()).as_posix() for w in written
        )
        self.assertEqual(rels, ["a.md", "notes.txt", "sub/b.md"])
        self.assertFalse((dst / "pic.png").exists())

    def test_export_zip_excludes_binary(self) -> None:
        data = build_export_zip(name="t", node_rules={}, folder=self.src)
        names = zipfile.ZipFile(io.BytesIO(data)).namelist()
        self.assertTrue(any(n.endswith("a.md") for n in names))
        self.assertFalse(any(n.endswith(".png") for n in names))


class CopyToStoreTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp()).resolve()
        self.app = WebApp(self.tmp)
        self.ext = self.tmp / "external-rules"
        self.ext.mkdir()
        (self.ext / "api-design.md").write_text("# api", encoding="utf-8")
        (self.ext / "coding.md").write_text("# coding", encoding="utf-8")

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _register_external(self) -> str:
        created = self.app.state.create_rule_set(
            name="外部规则", folder_path=str(self.ext)
        )
        return created["rule_set_id"]

    def test_external_rule_set_is_not_managed(self) -> None:
        rid = self._register_external()
        enriched = self.app._enrich_rule_set(self.app.state.get_rule_set(rid))
        self.assertFalse(enriched["managed"])

    def test_copy_moves_registration_into_store(self) -> None:
        rid = self._register_external()
        result = self.app.state.copy_rule_set_to_store(rid)
        self.assertTrue(result["copied"])
        self.assertEqual(result["copied_files"], 2)

        new_path = Path(result["rule_set"]["folder_path"])
        self.assertTrue(new_path.is_dir())
        self.assertTrue(str(new_path).startswith(str(self.app.state.rule_store_dir)))
        self.assertTrue((new_path / "api-design.md").is_file())

        enriched = self.app._enrich_rule_set(self.app.state.get_rule_set(rid))
        self.assertTrue(enriched["managed"])

    def test_survives_source_deletion(self) -> None:
        rid = self._register_external()
        result = self.app.state.copy_rule_set_to_store(rid)
        new_path = Path(result["rule_set"]["folder_path"])

        shutil.rmtree(self.ext)

        self.assertTrue((new_path / "api-design.md").is_file())
        enriched = self.app._enrich_rule_set(self.app.state.get_rule_set(rid))
        self.assertTrue(enriched["exists"])
        self.assertEqual(enriched["file_count"], 2)

    def test_copy_is_idempotent(self) -> None:
        rid = self._register_external()
        self.app.state.copy_rule_set_to_store(rid)
        again = self.app.state.copy_rule_set_to_store(rid)
        self.assertFalse(again["copied"])
        self.assertIn("工作目录", again["reason"])

    def test_copy_rejects_missing_source(self) -> None:
        rid = self._register_external()
        shutil.rmtree(self.ext)
        with self.assertRaises(ValueError):
            self.app.state.copy_rule_set_to_store(rid)

    def test_copy_rejects_empty_directory(self) -> None:
        empty = self.tmp / "empty-rules"
        empty.mkdir()
        created = self.app.state.create_rule_set(name="空目录", folder_path=str(empty))
        with self.assertRaises(ValueError):
            self.app.state.copy_rule_set_to_store(created["rule_set_id"])


class ImportToStoreTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp()).resolve()
        self.app = WebApp(self.tmp)

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_import_writes_into_work_dir(self) -> None:
        payload = make_zip({"api.md": "# api", "sub/x.md": "# x"}, name="导入包")
        imported = self.app.import_rule_set_zip({"zip_base64": payload})

        path = Path(imported["rule_set"]["resolved_path"])
        self.assertTrue(str(path).startswith(str(self.app.state.rule_store_dir)))
        self.assertTrue(imported["rule_set"]["managed"])
        self.assertEqual(imported["file_count"], 2)
        self.assertTrue((path / "api.md").is_file())
        self.assertTrue((path / "sub" / "x.md").is_file())

    def test_import_ignores_client_folder_path(self) -> None:
        """客户端传 folder_path 不应生效，一律落到工作目录。"""
        payload = make_zip({"api.md": "# api"})
        elsewhere = self.tmp / "somewhere-else"
        imported = self.app.import_rule_set_zip(
            {"zip_base64": payload, "folder_path": str(elsewhere)}
        )
        path = Path(imported["rule_set"]["resolved_path"])
        self.assertFalse(path == elsewhere.resolve())
        self.assertFalse(elsewhere.exists())
        self.assertTrue(str(path).startswith(str(self.app.state.rule_store_dir)))

    def test_two_imports_get_separate_folders(self) -> None:
        first = self.app.import_rule_set_zip(
            {"zip_base64": make_zip({"a.md": "# a"}, name="A"), "name": "A"}
        )
        second = self.app.import_rule_set_zip(
            {"zip_base64": make_zip({"b.md": "# b"}, name="B"), "name": "B"}
        )
        p1 = Path(first["rule_set"]["resolved_path"])
        p2 = Path(second["rule_set"]["resolved_path"])
        self.assertNotEqual(p1, p2)
        self.assertTrue((p1 / "a.md").is_file())
        self.assertTrue((p2 / "b.md").is_file())

    def test_store_path_is_sanitized(self) -> None:
        path = self.app.state.rule_store_path("abc123", "../../坏 名字/../x")
        self.assertTrue(str(path).startswith(str(self.app.state.rule_store_dir)))
        self.assertNotIn("..", path.name)


if __name__ == "__main__":
    unittest.main()
