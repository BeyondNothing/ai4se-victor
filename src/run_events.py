"""Run 事件总线：供 SSE 推送进度。

项目级订阅（key = ``project:<id>``）需要看到该项目下**所有** run 的事件，
所以除了每个 run 的最新快照，还要保留一段按 seq 有序的事件日志，
否则同一项目并发跑多个 run 时会大量丢事件（日志看起来像「错挂/缺失」）。
"""

from __future__ import annotations

import threading
import time
from collections import defaultdict, deque
from typing import Any

# 事件缓冲区大小：足够覆盖一次慢轮询间隔内产生的日志，又不会无限吃内存
_EVENT_BUFFER_SIZE = 2000


class RunEventBus:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._seq = 0
        self._latest: dict[str, dict[str, Any]] = {}
        self._waiters: dict[str, list[threading.Event]] = defaultdict(list)
        self._project_index: dict[str, set[str]] = defaultdict(set)
        # 全局有序事件日志，供项目级订阅按 seq 增量消费
        self._buffer: deque[dict[str, Any]] = deque(maxlen=_EVENT_BUFFER_SIZE)

    def publish(self, *, run_id: str, project_id: str, event: str, payload: dict[str, Any]) -> int:
        with self._lock:
            self._seq += 1
            seq = self._seq
            message = {
                "seq": seq,
                "event": event,
                "run_id": run_id,
                "project_id": project_id,
                "ts": time.time(),
                "payload": payload,
            }
            self._latest[run_id] = message
            self._buffer.append(message)
            self._project_index[project_id].add(run_id)
            waiters = list(self._waiters.get(run_id, []))
            waiters.extend(self._waiters.get(f"project:{project_id}", []))
        for event_flag in waiters:
            event_flag.set()
        return seq

    def latest(self, run_id: str) -> dict[str, Any] | None:
        with self._lock:
            item = self._latest.get(run_id)
            return dict(item) if item else None

    def since(self, *, project_id: str, last_seq: int) -> list[dict[str, Any]]:
        """返回该项目下 seq > last_seq 的全部事件（按 seq 升序）。"""
        with self._lock:
            runs = self._project_index.get(project_id, set())
            return [
                dict(item)
                for item in self._buffer
                if int(item.get("seq") or 0) > last_seq and item.get("run_id") in runs
            ]

    def wait(self, key: str, *, last_seq: int, timeout: float = 25.0) -> dict[str, Any] | None:
        """key = run_id 或 project:{project_id}。

        项目级只返回**最旧**的未消费事件，保证不跳号；调用方可循环消费。
        """
        deadline = time.time() + timeout
        while True:
            flag: threading.Event | None = None
            with self._lock:
                if key.startswith("project:"):
                    project_id = key.split(":", 1)[1]
                    runs = self._project_index.get(project_id, set())
                    for item in self._buffer:
                        if int(item.get("seq") or 0) > last_seq and item.get("run_id") in runs:
                            return dict(item)
                else:
                    item = self._latest.get(key)
                    if item and int(item.get("seq") or 0) > last_seq:
                        return dict(item)
                flag = threading.Event()
                self._waiters[key].append(flag)
            remaining = deadline - time.time()
            if remaining <= 0:
                with self._lock:
                    waiters = self._waiters.get(key, [])
                    if flag in waiters:
                        waiters.remove(flag)
                return None
            flag.wait(timeout=min(remaining, 1.0))
            with self._lock:
                waiters = self._waiters.get(key, [])
                if flag in waiters:
                    waiters.remove(flag)


EVENT_BUS = RunEventBus()
