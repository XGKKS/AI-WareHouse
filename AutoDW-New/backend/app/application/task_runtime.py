from threading import RLock
from typing import Any, Dict, Optional


class TaskRuntimeStore:
    """Thread-safe in-memory state for one desktop-process task runtime.

    This is deliberately an in-memory implementation. A future shared-service
    deployment can replace this class without changing generation use cases.
    """

    def __init__(self):
        self._lock = RLock()
        self.progress_store: Dict[str, Dict[str, Any]] = {}
        self.results: Dict[str, Dict[str, Any]] = {}
        self.validation_flags: Dict[str, bool] = {}
        self.batch_cache: Dict[str, Dict[str, Any]] = {}
        self.cancel_flags: Dict[str, bool] = {}

    def prepare(self, task_id: str, enable_validation: bool) -> None:
        self.cleanup(task_id, clear_result=True)
        with self._lock:
            self.validation_flags[task_id] = enable_validation
            self.cancel_flags[task_id] = False

    def cleanup(self, task_id: str, clear_result: bool = False) -> None:
        with self._lock:
            self.validation_flags.pop(task_id, None)
            self.cancel_flags.pop(task_id, None)
            self.progress_store.pop(task_id, None)
            self.batch_cache.pop(task_id, None)
            if clear_result:
                self.results.pop(task_id, None)

    def is_cancelled(self, task_id: Optional[str]) -> bool:
        with self._lock:
            return bool(task_id and self.cancel_flags.get(task_id, False))

    def cancel(self, task_id: str) -> None:
        with self._lock:
            self.cancel_flags[task_id] = True

    def validation_enabled(self, task_id: str) -> bool:
        with self._lock:
            return self.validation_flags.get(task_id, False)

    def set_progress(self, task_id: str, progress: Dict[str, Any]) -> None:
        with self._lock:
            self.progress_store[task_id] = progress

    def get_progress(self, task_id: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            progress = self.progress_store.get(task_id)
            return dict(progress) if progress else None

    def set_result(self, task_id: str, result: Dict[str, Any]) -> None:
        with self._lock:
            self.results[task_id] = result

    def get_result(self, task_id: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            result = self.results.get(task_id)
            return dict(result) if result else None

    def set_batch_cache(self, task_id: str, cache: Dict[str, Any]) -> None:
        with self._lock:
            self.batch_cache[task_id] = cache

    def get_batch_cache(self, task_id: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            cache = self.batch_cache.get(task_id)
            return dict(cache) if cache else None

    def clear_batch_cache(self, task_id: str) -> bool:
        with self._lock:
            return self.batch_cache.pop(task_id, None) is not None

    def exists(self, task_id: str) -> bool:
        with self._lock:
            return task_id in self.progress_store or task_id in self.results
