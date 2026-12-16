"""Simple JSON file storage for coding tasks."""

import json
import os
import threading
import uuid
from pathlib import Path
from typing import List

from app.models import CodingTask, ManualTaskCreate

DEFAULT_STORAGE_PATH = "data/tasks.json"


class TaskStorage:
    """Thread-safe JSON file storage for CodingTask records."""

    def __init__(self, path: str | Path | None = None) -> None:
        resolved = path or os.getenv("TASKS_STORAGE_PATH", DEFAULT_STORAGE_PATH)
        self.path = Path(resolved)
        self._lock = threading.Lock()

    def _read_all_unlocked(self) -> List[dict]:
        if not self.path.exists():
            return []
        raw = self.path.read_text(encoding="utf-8").strip()
        if not raw:
            return []
        data = json.loads(raw)
        return data if isinstance(data, list) else []

    def _write_all_unlocked(self, items: List[dict]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp_path = self.path.with_suffix(".tmp")
        tmp_path.write_text(
            json.dumps(items, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        tmp_path.replace(self.path)

    def list_tasks(self) -> List[CodingTask]:
        """Return all stored coding tasks."""
        with self._lock:
            return [CodingTask(**item) for item in self._read_all_unlocked()]

    def create_task(self, payload: ManualTaskCreate) -> CodingTask:
        """Persist a validated CodingTask and return it with a generated id."""
        with self._lock:
            items = self._read_all_unlocked()
            task = CodingTask(
                id=f"task-{uuid.uuid4().hex[:8]}",
                title=payload.title,
                topic=payload.topic,
                difficulty=payload.difficulty,
                estimated_minutes=payload.estimated_minutes,
            )
            items.append(task.model_dump())
            self._write_all_unlocked(items)
            return task
