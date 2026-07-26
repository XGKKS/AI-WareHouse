import json
import logging
from pathlib import Path
from threading import RLock
from typing import Any, List


class RootCatalogRepository:
    """UTF-8 JSON persistence for standard, historical and legacy root catalogs."""

    def __init__(self, standard_path: Path, historical_path: Path, legacy_path: Path, mapping_path: Path, logger=None):
        self._standard_path = standard_path
        self._historical_path = historical_path
        self._legacy_path = legacy_path
        self._mapping_path = mapping_path
        self._logger = logger or logging.getLogger(__name__)
        self._lock = RLock()

    def load_standard(self) -> List[dict]: return self._read_list(self._standard_path)
    def save_standard(self, roots: List[dict]) -> None: self._write_list(self._standard_path, roots)
    def load_historical(self) -> List[dict]: return self._read_list(self._historical_path)
    def save_historical(self, roots: List[dict]) -> None: self._write_list(self._historical_path, roots)
    def load_legacy(self) -> List[dict]: return self._read_list(self._legacy_path)
    def load_mapping(self) -> List[dict]: return self._read_list(self._mapping_path)
    def save_mapping(self, mapping: List[dict]) -> None: self._write_list(self._mapping_path, mapping)

    def _read_list(self, path: Path) -> List[dict]:
        with self._lock:
            if not path.exists():
                return []
            try:
                with path.open("r", encoding="utf-8") as handle:
                    data = json.load(handle)
            except Exception as error:
                self._logger.exception("读取词根文件失败: %s -> %s", path, error)
                raise
            if not isinstance(data, list):
                self._logger.warning("词根文件格式异常，期望 list 但实际为 %s: %s", type(data).__name__, path)
                return []
            return data

    def _write_list(self, path: Path, data: List[Any]) -> None:
        if not isinstance(data, list):
            raise ValueError("词根持久化数据必须为 list")
        with self._lock:
            path.parent.mkdir(parents=True, exist_ok=True)
            temporary_path = path.with_suffix(path.suffix + ".tmp")
            with temporary_path.open("w", encoding="utf-8") as handle:
                json.dump(data, handle, ensure_ascii=False, indent=2)
            temporary_path.replace(path)
