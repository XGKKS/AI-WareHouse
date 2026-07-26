from pathlib import Path


class LogRepository:
    """Read-only access to application log files under one configured directory."""

    def __init__(self, directory):
        self._directory = Path(directory)

    def read_current(self, filename):
        path = self._directory / filename
        return self._read(path) if path.exists() else None

    def list_files(self):
        if not self._directory.exists():
            return []
        return sorted((path.name for path in self._directory.glob("*.log") if path.is_file()), reverse=True)

    def read_named(self, filename):
        if not self._is_safe_log_name(filename):
            return None
        path = self._directory / filename
        return self._read(path) if path.exists() and path.is_file() else None

    @staticmethod
    def _read(path):
        with path.open("r", encoding="utf-8") as handle:
            return handle.readlines()

    @staticmethod
    def _is_safe_log_name(filename):
        candidate = Path(str(filename or ""))
        return candidate.name == str(filename or "") and candidate.suffix == ".log"
