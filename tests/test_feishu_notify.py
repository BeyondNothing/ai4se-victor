"""飞书 Webhook 通知测试：卡片构建与配置存取（不发真实请求）。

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

from src.feishu_notify import build_node_card, build_run_card, build_test_card  # noqa: E402
from src.webapp import WebApp, mask_webhook  # noqa: E402


class FakeRun:
    def __init__(self, **kwargs) -> None:
        self.status = kwargs.get("status", "completed")
        self.requirement_name = kwargs.get("requirement_name", "test02")
        self.project_id = kwargs.get("project_id", "p1")
        self.run_id = kwargs.get("run_id", "abc12345def")
        self.result = kwargs.get("result", {"completed_nodes": ["a", "b"]})
        self.error = kwargs.get("error", "")
        self.started_at = kwargs.get("started_at", "2026-12-01T12:00:00")
        self.ended_at = kwargs.get("ended_at", "2026-12-01T12:07:13")


class MaskWebhookTest(unittest.TestCase):
    def test_masks_long_url(self) -> None:
        url = "https://open.feishu.cn/open-apis/bot/v2/hook/1234-5678-abcd"
        masked = mask_webhook(url)
        self.assertIn("…", masked)
        self.assertNotIn("1234-5678-abcd", masked)

    def test_empty_stays_empty(self) -> None:
        self.assertEqual(mask_webhook(""), "")

    def test_short_url_keeps_prefix_only(self) -> None:
        masked = mask_webhook("https://x.io/abc")
        self.assertTrue(masked.endswith("…") or "…" in masked)


class BuildRunCardTest(unittest.TestCase):
    def test_completed_card(self) -> None:
        card = build_run_card(run=FakeRun(), project_name="deepin")
        header = card["card"]["header"]
        self.assertEqual(header["template"], "green")
        self.assertIn("完成", header["title"]["content"])
        self.assertIn("test02", header["title"]["content"])
        body = card["card"]["elements"][0]["text"]["content"]
        self.assertIn("deepin", body)
        self.assertIn("2 个", body)
        self.assertIn("7m13s", body)

    def test_failed_card_shows_stuck_node(self) -> None:
        run = FakeRun(
            status="failed",
            result={"completed_nodes": ["a"], "current_node": "split_tasks"},
            error="未知节点: oh_my_pi",
        )
        card = build_run_card(run=run, project_name="deepin")
        self.assertEqual(card["card"]["header"]["template"], "red")
        body = card["card"]["elements"][0]["text"]["content"]
        self.assertIn("split_tasks", body)
        self.assertIn("未知节点", body)

    def test_board_button_only_when_url_given(self) -> None:
        without = build_run_card(run=FakeRun())
        tags = [e["tag"] for e in without["card"]["elements"]]
        self.assertNotIn("action", tags)

        with_url = build_run_card(run=FakeRun(), board_url="http://x/board")
        tags = [e["tag"] for e in with_url["card"]["elements"]]
        self.assertIn("action", tags)

    def test_payload_is_json_serializable(self) -> None:
        card = build_run_card(run=FakeRun(), project_name="p", board_url="http://x")
        self.assertTrue(json.dumps(card, ensure_ascii=False))


class BuildNodeCardTest(unittest.TestCase):
    def test_success_card_shows_current_and_next(self) -> None:
        card = build_node_card(
            node_id="split_tasks",
            node_name="任务拆分",
            task="test02",
            project="deepin",
            success=True,
            duration_ms=95_000,
            done_count=5,
            total_nodes=11,
            completed_names=["需求分析", "制定计划", "任务拆分"],
            next_node_name="技术方案设计",
        )
        header = card["card"]["header"]
        self.assertEqual(header["template"], "green")
        self.assertIn("完成", header["title"]["content"])
        body = card["card"]["elements"][0]["text"]["content"]
        self.assertIn("运行中", body)
        self.assertIn("刚完成", body)
        self.assertIn("任务拆分", body)
        self.assertIn("当前所在", body)
        self.assertIn("技术方案设计", body)
        self.assertIn("5/11", body)
        self.assertIn("1m35s", body)

    def test_blocking_card(self) -> None:
        card = build_node_card(
            node_id="verify_tests",
            node_name="测试自验证",
            success=False,
            done_count=7,
            total_nodes=11,
            blocking=True,
            blocking_reason="测试失败：3 个用例未通过",
        )
        header = card["card"]["header"]
        self.assertEqual(header["template"], "red")
        self.assertIn("阻断", header["title"]["content"])
        body = card["card"]["elements"][0]["text"]["content"]
        self.assertIn("已阻断", body)
        self.assertIn("3 个用例未通过", body)
        self.assertNotIn("当前所在", body)

    def test_warning_without_blocking(self) -> None:
        card = build_node_card(
            node_id="x",
            node_name="某节点",
            success=False,
            done_count=3,
            total_nodes=11,
            next_node_name="下一节点",
        )
        self.assertEqual(card["card"]["header"]["template"], "orange")
        body = card["card"]["elements"][0]["text"]["content"]
        self.assertIn("警告", body)
        self.assertIn("当前所在", body)

    def test_completed_list_truncated_to_five(self) -> None:
        names = [f"节点{i}" for i in range(8)]
        card = build_node_card(
            node_id="x",
            node_name="末节点",
            done_count=8,
            total_nodes=11,
            completed_names=names,
        )
        body = card["card"]["elements"][0]["text"]["content"]
        self.assertIn("8 个", body)
        self.assertIn("节点3", body)
        self.assertNotIn("节点0", body)


class TestCardTest(unittest.TestCase):
    def test_test_card_shape(self) -> None:
        card = build_test_card()
        self.assertEqual(card["msg_type"], "interactive")
        self.assertIn("测试", card["card"]["header"]["title"]["content"])


class FeishuConfigTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp()).resolve()
        self.app = WebApp(self.tmp)

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_default_is_empty(self) -> None:
        self.assertEqual(self.app.state.get_feishu_webhook(), "")
        payload = self.app.state.get_system_config()
        self.assertFalse(payload["feishu_webhook_configured"])
        self.assertEqual(payload["feishu_webhook_masked"], "")

    def test_save_and_mask(self) -> None:
        url = "https://open.feishu.cn/open-apis/bot/v2/hook/secret-token-here"
        payload = self.app.state.update_system_config(
            {"default_tool": "omp", "feishu_webhook": url}
        )
        self.assertTrue(payload["feishu_webhook_configured"])
        self.assertNotIn("secret-token-here", payload["feishu_webhook_masked"])
        self.assertEqual(self.app.state.get_feishu_webhook(), url)

    def test_omitting_field_keeps_value(self) -> None:
        url = "https://open.feishu.cn/open-apis/bot/v2/hook/keepme"
        self.app.state.update_system_config({"default_tool": "omp", "feishu_webhook": url})
        # 只改 default_tool，不应清掉 webhook
        self.app.state.update_system_config({"default_tool": "omp"})
        self.assertEqual(self.app.state.get_feishu_webhook(), url)

    def test_empty_string_clears(self) -> None:
        url = "https://open.feishu.cn/open-apis/bot/v2/hook/abc"
        self.app.state.update_system_config({"default_tool": "omp", "feishu_webhook": url})
        self.app.state.update_system_config({"default_tool": "omp", "feishu_webhook": ""})
        self.assertEqual(self.app.state.get_feishu_webhook(), "")

    def test_persisted_across_restart(self) -> None:
        url = "https://open.feishu.cn/open-apis/bot/v2/hook/persist"
        self.app.state.update_system_config({"default_tool": "omp", "feishu_webhook": url})
        reopened = WebApp(self.tmp)
        self.assertEqual(reopened.state.get_feishu_webhook(), url)


class NotifyGuardTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp()).resolve()
        self.app = WebApp(self.tmp)

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_no_webhook_is_silent(self) -> None:
        # 未配置时不应抛异常，也不应发请求
        self.app._notify_run_finished("nonexistent-run")

    def test_unknown_run_does_not_raise(self) -> None:
        url = "https://open.feishu.cn/open-apis/bot/v2/hook/x"
        self.app.state.update_system_config({"default_tool": "omp", "feishu_webhook": url})
        # 已配置但 run 不存在：内部捕获异常，不影响调用方
        self.app._notify_run_finished("does-not-exist")


if __name__ == "__main__":
    unittest.main()
