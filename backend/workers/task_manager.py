import asyncio
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Awaitable, Callable, Dict, Optional, Set
from uuid import uuid4

from fastapi import WebSocket


@dataclass
class TaskRecord:
    task_id: str
    task_type: str
    project_id: str
    status: str = "queued"  # queued | running | completed | failed | cancelled
    progress: float = 0.0
    stage: str = "Queued"
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    retries: int = 0
    created_at: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    updated_at: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "task_id": self.task_id,
            "task_type": self.task_type,
            "project_id": self.project_id,
            "status": self.status,
            "progress": self.progress,
            "stage": self.stage,
            "result": self.result,
            "error": self.error,
            "retries": self.retries,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }


class TaskManager:
    def __init__(self) -> None:
        self._records: Dict[str, TaskRecord] = {}
        self._handles: Dict[str, asyncio.Task[Any]] = {}
        self._cancel_events: Dict[str, asyncio.Event] = {}
        self._subscribers: Dict[str, Set[WebSocket]] = {}

    def get(self, task_id: str) -> Optional[TaskRecord]:
        return self._records.get(task_id)

    def is_cancelled(self, task_id: str) -> bool:
        ev = self._cancel_events.get(task_id)
        return ev.is_set() if ev else False

    async def subscribe(self, task_id: str, websocket: WebSocket) -> None:
        await websocket.accept()
        self._subscribers.setdefault(task_id, set()).add(websocket)
        rec = self._records.get(task_id)
        if rec:
            await websocket.send_json(rec.to_dict())

    def unsubscribe(self, task_id: str, websocket: WebSocket) -> None:
        subs = self._subscribers.get(task_id)
        if subs and websocket in subs:
            subs.remove(websocket)

    async def update_progress(
        self,
        task_id: str,
        *,
        progress: float,
        stage: str,
        status: Optional[str] = None,
    ) -> None:
        rec = self._records.get(task_id)
        if not rec:
            return
        rec.progress = max(0.0, min(1.0, progress))
        rec.stage = stage
        if status:
            rec.status = status
        rec.updated_at = datetime.now(timezone.utc).isoformat()
        await self._broadcast(task_id, rec)

    async def _broadcast(self, task_id: str, rec: TaskRecord) -> None:
        subs = list(self._subscribers.get(task_id, ()))
        for ws in subs:
            try:
                await ws.send_json(rec.to_dict())
            except Exception:
                self.unsubscribe(task_id, ws)

    def submit(
        self,
        *,
        task_type: str,
        project_id: str,
        worker_fn: Callable[[str], Awaitable[Dict[str, Any]]],
        max_retries: int = 1,
    ) -> TaskRecord:
        task_id = str(uuid4())
        record = TaskRecord(
            task_id=task_id,
            task_type=task_type,
            project_id=project_id,
        )
        self._records[task_id] = record
        self._cancel_events[task_id] = asyncio.Event()

        async def _runner() -> None:
            attempt = 0
            while True:
                if self.is_cancelled(task_id):
                    record.status = "cancelled"
                    record.stage = "Cancelled"
                    record.updated_at = datetime.now(timezone.utc).isoformat()
                    await self._broadcast(task_id, record)
                    return

                try:
                    record.status = "running"
                    record.updated_at = datetime.now(timezone.utc).isoformat()
                    await self._broadcast(task_id, record)

                    result = await worker_fn(task_id)
                    if self.is_cancelled(task_id):
                        record.status = "cancelled"
                        record.stage = "Cancelled"
                    else:
                        record.status = "completed"
                        record.progress = 1.0
                        record.stage = "Completed"
                        record.result = result
                    record.updated_at = datetime.now(timezone.utc).isoformat()
                    await self._broadcast(task_id, record)
                    return
                except asyncio.CancelledError:
                    record.status = "cancelled"
                    record.stage = "Cancelled"
                    record.updated_at = datetime.now(timezone.utc).isoformat()
                    await self._broadcast(task_id, record)
                    return
                except Exception as exc:
                    attempt += 1
                    record.retries = attempt
                    if attempt > max_retries:
                        record.status = "failed"
                        record.error = str(exc)
                        record.stage = "Failed"
                        record.updated_at = datetime.now(timezone.utc).isoformat()
                        await self._broadcast(task_id, record)
                        return
                    await asyncio.sleep(0.5)

        self._handles[task_id] = asyncio.create_task(_runner())
        return record

    async def cancel(self, task_id: str) -> Optional[TaskRecord]:
        rec = self._records.get(task_id)
        if not rec:
            return None
        ev = self._cancel_events.get(task_id)
        if ev:
            ev.set()
        handle = self._handles.get(task_id)
        if handle and not handle.done():
            handle.cancel()
        rec.status = "cancelled"
        rec.stage = "Cancelled"
        rec.updated_at = datetime.now(timezone.utc).isoformat()
        await self._broadcast(task_id, rec)
        return rec


task_manager = TaskManager()
