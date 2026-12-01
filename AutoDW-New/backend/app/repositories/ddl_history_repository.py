import json
import os
import threading
import uuid
from datetime import datetime
from typing import Any, Dict, List


class DdlHistoryRepository:
    """Thread-safe JSON persistence for generated DDL history and execution state."""

    def __init__(self, path: str, lock: threading.Lock, logger):
        self._path = path
        self._lock = lock
        self._logger = logger

    def create(self, data: Dict[str, Any], normalize_operator_name) -> None:
        record = {
            "id": str(uuid.uuid4())[:8], "timestamp": datetime.now().isoformat(),
            "type": data.get("type", "single"), "tables_count": data.get("tables_count", 1),
            "success_count": data.get("success_count", 1), "ddl": data.get("ddl", ""),
            "description": data.get("description", ""), "db_type": data.get("db_type", ""),
            "root_match_priority": data.get("root_match_priority", ""),
            "operator_name": normalize_operator_name(data.get("operator_name", "")),
        }
        with self._lock:
            history = self._read_unlocked()
            history.insert(0, record)
            self._write_unlocked(history[:20])

    def list(self, limit: int = 20) -> List[Dict[str, Any]]:
        with self._lock:
            return self._read_unlocked()[:limit]

    def delete(self, record_id: str) -> bool:
        with self._lock:
            history = self._read_unlocked()
            remaining = [item for item in history if item.get("id") != record_id]
            if len(remaining) == len(history):
                return False
            self._write_unlocked(remaining)
            return True

    def update_execution(self, record_id: str, info: Dict[str, Any]) -> bool:
        try:
            with self._lock:
                history = self._read_unlocked()
                for record in history:
                    if record.get("id") == record_id:
                        record.update({
                            "execute_status": info.get("status", ""), "execute_time": info.get("time", ""),
                            "connection_name": info.get("connection_name", ""),
                            "execute_message": info.get("message", ""), "executed_count": info.get("executed_count", 0),
                        })
                        self._write_unlocked(history)
                        return True
        except Exception as error:
            self._logger.error(f"更新建表执行历史失败: {error}")
        return False

    def _read_unlocked(self) -> List[Dict[str, Any]]:
        try:
            if os.path.exists(self._path):
                with open(self._path, "r", encoding="utf-8") as handle:
                    records = json.load(handle)
                    return records if isinstance(records, list) else []
        except Exception as error:
            self._logger.error(f"读取建表历史失败: {error}")
        return []

    def _write_unlocked(self, history: List[Dict[str, Any]]) -> None:
        directory = os.path.dirname(self._path)
        if directory:
            os.makedirs(directory, exist_ok=True)
        temporary_path = f"{self._path}.{uuid.uuid4().hex}.tmp"
        with open(temporary_path, "w", encoding="utf-8") as handle:
            json.dump(history, handle, ensure_ascii=False, indent=2)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary_path, self._path)
