"""飞书 Webhook 通知：任务结束（完成 / 失败 / 中断）时推送卡片消息。

只用自定义机器人的 Webhook，不需要 App 凭证或公网地址。
"""

from __future__ import annotations

import json
import logging
import threading
import urllib.error
import urllib.request
from datetime import datetime
from typing import Any

logger = logging.getLogger(__name__)

_STATUS_META = {
    "completed": ("✅", "完成", "green"),
    "failed": ("❌", "失败", "red"),
    "cancelled": ("⏹", "已取消", "grey"),
    "interrupted": ("⚠️", "中断", "orange"),
}


def notify_run_finished(
    *,
    webhook_url: str,
    run: Any,
    project_name: str = "",
    board_url: str = "",
    extra_lines: list[str] | None = None,
) -> None:
    """异步推送一条飞书卡片；失败只记日志，不影响工作流。"""
    if not webhook_url:
        return
    try:
        payload = build_run_card(
            run=run,
            project_name=project_name,
            board_url=board_url,
            extra_lines=extra_lines,
        )
    except Exception:  # noqa: BLE001
        logger.exception("构建飞书通知内容失败")
        return

    thread = threading.Thread(
        target=_post_sync,
        args=(webhook_url, payload),
        daemon=True,
        name="feishu-notify",
    )
    thread.start()


def build_run_card(
    *,
    run: Any,
    project_name: str = "",
    board_url: str = "",
    extra_lines: list[str] | None = None,
) -> dict[str, Any]:
    """组装飞书交互卡片 JSON。"""
    status = str(getattr(run, "status", "") or "")
    icon, status_label, color = _STATUS_META.get(status, ("ℹ️", status or "未知", "blue"))

    task = str(getattr(run, "requirement_name", "") or "未命名任务")
    project = project_name or str(getattr(run, "project_id", "") or "")
    run_id = str(getattr(run, "run_id", "") or "")

    result = getattr(run, "result", None) or {}
    completed = [str(n) for n in (result.get("completed_nodes") or [])]
    current = str(result.get("current_node") or "")
    error = str(getattr(run, "error", "") or "").strip()
    started = str(getattr(run, "started_at", "") or "")
    ended = str(getattr(run, "ended_at", "") or "")

    fields: list[str] = [f"**项目**：{project}" if project else "", f"**任务**：{task}"]

    if status == "completed":
        fields.append(f"**完成节点**：{len(completed)} 个")
    elif current:
        fields.append(f"**卡在节点**：`{current}`")

    duration = _format_duration(started, ended)
    if duration:
        fields.append(f"**耗时**：{duration}")

    if error:
        fields.append(f"**错误**：{error[:180]}")

    body_lines = [line for line in fields if line]
    if extra_lines:
        body_lines.extend(extra_lines)

    elements: list[dict[str, Any]] = [
        {
            "tag": "div",
            "text": {"tag": "lark_md", "content": "\n".join(body_lines)},
        },
    ]
    if board_url:
        elements.append(
            {
                "tag": "action",
                "actions": [
                    {
                        "tag": "button",
                        "text": {"tag": "plain_text", "content": "查看任务看板"},
                        "type": "primary",
                        "url": board_url,
                    }
                ],
            }
        )
    elements.append(
        {
            "tag": "note",
            "elements": [
                {"tag": "plain_text", "content": f"run {run_id[:8]} · {ended or started}"}
            ],
        }
    )

    return {
        "msg_type": "interactive",
        "card": {
            "config": {"wide_screen_mode": True},
            "header": {
                "template": color,
                "title": {"tag": "plain_text", "content": f"{icon} {status_label}：{task}"},
            },
            "elements": elements,
        },
    }


def build_test_card() -> dict[str, Any]:
    """设置页「测试」按钮用的一次性卡片。"""
    return {
        "msg_type": "interactive",
        "card": {
            "config": {"wide_screen_mode": True},
            "header": {
                "template": "blue",
                "title": {"tag": "plain_text", "content": "🔔 SDD 操作台通知测试"},
            },
            "elements": [
                {
                    "tag": "div",
                    "text": {
                        "tag": "lark_md",
                        "content": "Webhook 配置成功。任务完成或失败时会在这里收到通知。",
                    },
                }
            ],
        },
    }


def post_webhook_sync(url: str, payload: dict[str, Any]) -> tuple[bool, str]:
    """同步发送，返回 (是否成功, 提示信息)，供设置页测试使用。"""
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=body,
        headers={"Content-Type": "application/json; charset=utf-8"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            raw = response.read().decode("utf-8", errors="replace")
        data = json.loads(raw) if raw.strip() else {}
    except urllib.error.HTTPError as exc:
        return False, f"HTTP {exc.code}"
    except Exception as exc:  # noqa: BLE001
        return False, str(exc)
    code = data.get("code", data.get("StatusCode", 0))
    msg = str(data.get("msg") or data.get("StatusMessage") or "").strip()
    if code in (0, None):
        return True, "已发送，请查看飞书群"
    return False, msg or f"code={code}"


def build_node_card(
    *,
    node_id: str,
    node_name: str = "",
    task: str = "",
    project: str = "",
    success: bool = True,
    duration_ms: int | None = None,
    done_count: int = 0,
    total_nodes: int = 0,
    completed_names: list[str] | None = None,
    next_node_name: str = "",
    blocking: bool = False,
    blocking_reason: str = "",
) -> dict[str, Any]:
    """单个节点结束时推送的卡片：说清刚完成什么、当前在哪、是否卡住。"""
    label = node_name or node_id
    if blocking:
        icon, color, title = "⛔", "red", f"阻断：{label}"
    elif success:
        icon, color, title = "✅", "green", f"完成：{label}"
    else:
        icon, color, title = "⚠️", "orange", f"有警告：{label}"
    percent = round(done_count / total_nodes * 100) if total_nodes else 0

    lines: list[str] = [f"**项目**：{project}" if project else "", f"**任务**：{task}"]

    if blocking:
        lines.append("**状态**：⛔ 已阻断，需要人工处理")
        if blocking_reason:
            lines.append(f"**原因**：{blocking_reason[:160]}")
    elif success:
        lines.append("**状态**：▶ 运行中，自动继续")
    else:
        lines.append("**状态**：⚠️ 节点有警告，流程可能停在这里")

    lines.append(f"**刚完成**：{label}")
    if next_node_name:
        lines.append(f"**当前所在**：{next_node_name}")

    if total_nodes:
        lines.append(f"**进度**：{done_count}/{total_nodes}（{percent}%）")
    if duration_ms is not None:
        lines.append(f"**本节点耗时**：{_format_ms(duration_ms)}")

    if completed_names:
        shown = "、".join(completed_names[-5:])
        more = len(completed_names) - 5
        lines.append(f"**已完成节点**：{shown}" + (f" 等 {len(completed_names)} 个" if more > 0 else ""))

    elements: list[dict[str, Any]] = [
        {
            "tag": "div",
            "text": {
                "tag": "lark_md",
                "content": "\n".join(line for line in lines if line),
            },
        }
    ]
    if total_nodes:
        elements.append(
            {
                "tag": "note",
                "elements": [
                    {"tag": "plain_text", "content": f"{done_count}/{total_nodes} 节点已完成"}
                ],
            }
        )

    return {
        "msg_type": "interactive",
        "card": {
            "config": {"wide_screen_mode": True},
            "header": {
                "template": color,
                "title": {"tag": "plain_text", "content": f"{icon} {title}"},
            },
            "elements": elements,
        },
    }


def _format_ms(duration_ms: int) -> str:
    seconds = max(0, int(duration_ms / 1000))
    if seconds < 60:
        return f"{seconds}s"
    if seconds < 3600:
        return f"{seconds // 60}m{seconds % 60:02d}s"
    return f"{seconds // 3600}h{(seconds % 3600) // 60:02d}m"


def send_card_sync(webhook_url: str, payload: dict[str, Any]) -> None:
    """异步发送已构建好的卡片（失败只记日志）。"""
    if not webhook_url:
        return
    threading.Thread(
        target=_post_sync,
        args=(webhook_url, payload),
        daemon=True,
        name="feishu-notify",
    ).start()


def _format_duration(started: str, ended: str) -> str:
    if not started or not ended:
        return ""
    try:
        begin = datetime.fromisoformat(started)
        finish = datetime.fromisoformat(ended)
    except ValueError:
        return ""
    seconds = int((finish - begin).total_seconds())
    if seconds < 0:
        return ""
    if seconds < 60:
        return f"{seconds}s"
    if seconds < 3600:
        return f"{seconds // 60}m{seconds % 60:02d}s"
    return f"{seconds // 3600}h{(seconds % 3600) // 60:02d}m"


def _post_sync(url: str, payload: dict[str, Any]) -> None:
    """阻塞 POST 到飞书 Webhook；只在子线程里调用。"""
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=body,
        headers={"Content-Type": "application/json; charset=utf-8"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            raw = response.read().decode("utf-8", errors="replace")
        data = json.loads(raw) if raw.strip() else {}
        code = data.get("code", data.get("StatusCode", 0))
        if code not in (0, None):
            logger.warning("飞书通知被拒绝: %s", raw[:200])
        else:
            logger.info("飞书通知已发送")
    except urllib.error.HTTPError as exc:
        logger.warning("飞书通知 HTTP 错误: %s", exc)
    except Exception:  # noqa: BLE001
        logger.exception("飞书通知发送失败")
