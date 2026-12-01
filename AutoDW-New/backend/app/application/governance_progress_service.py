from datetime import datetime
from threading import Lock
from typing import Any, Dict, Optional


class GovernanceProgressStore:
    """Thread-safe in-memory state for a single-process governance task."""

    def __init__(self):
        self._lock = Lock()
        self._states: Dict[str, Dict[str, Any]] = {}

    def update(self, task_id: Optional[str], **updates) -> None:
        if not task_id:
            return
        with self._lock:
            state = self._states.setdefault(task_id, {})
            state.update(updates)
            state["updated_at"] = datetime.now().isoformat()

    def get(self, task_id: str) -> Dict[str, Any]:
        with self._lock:
            return dict(self._states.get(task_id, {}))
