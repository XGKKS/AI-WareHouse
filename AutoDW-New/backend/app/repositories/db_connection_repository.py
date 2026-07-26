import json
import os
import threading
from typing import Any, Dict, List


class DbConnectionRepository:
    """Thread-safe storage for encrypted database connection records."""

    def __init__(self, path: str, lock: threading.Lock, logger):
        self._path, self._lock, self._logger = path, lock, logger

    def load(self) -> List[Dict[str, Any]]:
        with self._lock:
            try:
                if not os.path.exists(self._path):
                    return []
                with open(self._path, "r", encoding="utf-8") as handle:
                    records = json.load(handle)
                    return records if isinstance(records, list) else []
            except Exception as error:
                self._logger.error(f"加载数据库连接配置失败: {error}")
                return []

    def save(self, records: List[Dict[str, Any]]) -> None:
        cleaned = []
        for record in records:
            item = dict(record)
            item.pop("password", None)
            item.pop("has_password", None)
            cleaned.append(item)
        with self._lock:
            directory = os.path.dirname(self._path)
            if directory:
                os.makedirs(directory, exist_ok=True)
            with open(self._path, "w", encoding="utf-8") as handle:
                json.dump(cleaned, handle, ensure_ascii=False, indent=2)
