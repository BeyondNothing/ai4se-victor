"""节点 ID 别名迁移测试。

背景：节点改名（review_plan_and_tests → review_plan）后，旧配置里的规则
曾被静默丢弃，导致对应节点实际没有注入项目规则。

运行：
    .venv/bin/python -m unittest discover -s tests -v
"""

from __future__ import annotations

import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.webapp import NODE_IDS, canonical_node_id, WebApp  # noqa: E402


class CanonicalNodeIdTest(unittest.TestCase):
    def test_legacy_review_id_maps_to_current(self) -> None:
        self.assertEqual(canonical_node_id("review_plan_and_tests"), "review_plan")

    def test_current_id_unchanged(self) -> None:
        for node_id in NODE_IDS:
            self.assertEqual(canonical_node_id(node_id), node_id)

    def test_unknown_id_preserved(self) -> None:
        self.assertEqual(canonical_node_id("totally_unknown"), "totally_unknown")

    def test_blank_input(self) -> None:
        self.assertEqual(canonical_node_id(""), "")


class NormalizeNodeRulesTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp()).resolve()
        self.app = WebApp(self.tmp)
        self.normalize = self.app.state._normalize_node_rules

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_legacy_id_is_migrated(self) -> None:
        result = self.normalize({"review_plan_and_tests": ["coding-style.md"]})
        self.assertEqual(result, {"review_plan": ["coding-style.md"]})

    def test_legacy_and_current_are_merged(self) -> None:
        result = self.normalize(
            {
                "review_plan_and_tests": ["coding-style.md"],
                "review_plan": ["api-design.md"],
            }
        )
        self.assertEqual(
            result["review_plan"], ["coding-style.md", "api-design.md"]
        )

    def test_merge_deduplicates(self) -> None:
        result = self.normalize(
            {
                "review_plan_and_tests": ["coding-style.md"],
                "review_plan": ["coding-style.md"],
            }
        )
        self.assertEqual(result["review_plan"], ["coding-style.md"])

    def test_unknown_id_dropped(self) -> None:
        result = self.normalize({"nope": ["a.md"], "review_plan": ["b.md"]})
        self.assertEqual(result, {"review_plan": ["b.md"]})

    def test_empty_rule_list_dropped(self) -> None:
        self.assertEqual(self.normalize({"review_plan": ["  ", ""]}), {})

    def test_non_list_value_ignored(self) -> None:
        self.assertEqual(self.normalize({"review_plan": "a.md"}), {})


class MigrationOnLoadTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp()).resolve()
        state_dir = self.tmp / ".dev-workflow" / "web-ui"
        state_dir.mkdir(parents=True)

        (state_dir / "bindings.json").write_text(
            json.dumps(
                [
                    {
                        "project_id": "p1",
                        "name": "proj",
                        "app_root": str(self.tmp),
                        "docs_dir": "docs",
                        "ai_rules_dir": "ai-rules",
                        "node_rules": {
                            "analyze_requirements": ["req.md"],
                            "review_plan_and_tests": ["coding-style.md"],
                        },
                    }
                ]
            ),
            encoding="utf-8",
        )
        (state_dir / "rule-sets.json").write_text(
            json.dumps(
                [
                    {
                        "rule_set_id": "rs1",
                        "name": "规则",
                        "folder_path": str(self.tmp),
                        "node_rules": {"review_plan_and_tests": ["coding-style.md"]},
                    }
                ]
            ),
            encoding="utf-8",
        )

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_binding_migrated_on_startup(self) -> None:
        app = WebApp(self.tmp)
        binding = app.state.get_binding("p1")
        self.assertNotIn("review_plan_and_tests", binding.node_rules)
        self.assertEqual(binding.node_rules["review_plan"], ["coding-style.md"])
        self.assertEqual(binding.node_rules["analyze_requirements"], ["req.md"])

    def test_rule_set_migrated_on_startup(self) -> None:
        app = WebApp(self.tmp)
        rule_set = app.state.get_rule_set("rs1")
        self.assertNotIn("review_plan_and_tests", rule_set.node_rules)
        self.assertEqual(rule_set.node_rules["review_plan"], ["coding-style.md"])

    def test_migration_is_persisted(self) -> None:
        WebApp(self.tmp)  # 第一次启动触发迁移
        raw = json.loads(
            (self.tmp / ".dev-workflow" / "web-ui" / "bindings.json").read_text(
                encoding="utf-8"
            )
        )
        self.assertNotIn("review_plan_and_tests", raw[0]["node_rules"])
        self.assertIn("review_plan", raw[0]["node_rules"])

        # 二次启动不应再变化
        app2 = WebApp(self.tmp)
        self.assertEqual(
            app2.state.get_binding("p1").node_rules["review_plan"], ["coding-style.md"]
        )


if __name__ == "__main__":
    unittest.main()
