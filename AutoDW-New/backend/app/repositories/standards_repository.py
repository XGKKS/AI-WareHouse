import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional


class StandardsRepository:
    """JSON persistence for managed standards and the active default record."""

    def __init__(self, active_path: Path, records_dir: Path):
        self._active_path = active_path
        self._records_dir = records_dir

    def list_custom(self) -> List[Dict[str, Any]]:
        self._records_dir.mkdir(parents=True, exist_ok=True)
        records = []
        for path in self._records_dir.glob("*.json"):
            if path.stem == "default":
                continue
            data = self._read(path) or {}
            records.append({
                "id": path.stem, "name": data.get("name", "未命名规范"),
                "content": data.get("content", ""), "updated_at": data.get("last_modified", ""),
                "is_active": bool(data.get("is_active", False)),
            })
        return records

    def load_default(self) -> Optional[Dict[str, Any]]:
        return self._read(self._active_path)

    def load_legacy_default(self) -> Optional[Dict[str, Any]]:
        data = self._read(self._records_dir / "default.json")
        if not data or not str(data.get("content", "")).strip():
            return None
        return {"content": data["content"].strip(), "updated_at": data.get("last_modified", ""), "name": data.get("name") or "默认规范"}

    def list_all(self, builtin_content: str) -> List[Dict[str, Any]]:
        custom = self.list_custom()
        has_active_custom = any(item["is_active"] for item in custom)
        current = self.load_default() or {}
        content = str(current.get("content", "")).strip()
        legacy = self.load_legacy_default()
        if content:
            default = {"id": "default", "name": "默认规范", "content": content,
                       "updated_at": current.get("last_modified", ""), "is_active": not has_active_custom}
        elif legacy:
            default = {"id": "default", "name": "默认规范", "content": legacy["content"],
                       "updated_at": legacy["updated_at"], "is_active": not has_active_custom}
        else:
            default = {"id": "default", "name": "默认规范（内置）", "content": builtin_content,
                       "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "is_active": not has_active_custom}
        return sorted([default, *custom], key=lambda item: item["updated_at"] or "", reverse=True)

    def load_active(self, builtin_content: str) -> Dict[str, Any]:
        """Return the active custom standard, or the compatible default fallback."""
        for standard in self.list_custom():
            content = str(standard.get("content", "")).strip()
            if standard["is_active"] and content:
                return {
                    "version": "1.0",
                    "last_modified": standard["updated_at"] or self._now(),
                    "content": content,
                }

        current = self.load_default() or {}
        content = str(current.get("content", "")).strip()
        if content:
            return {
                "version": current.get("version", "1.0"),
                "last_modified": current.get("last_modified", self._now()),
                "content": content,
            }

        legacy = self.load_legacy_default()
        if legacy:
            return {
                "version": "1.0",
                "last_modified": legacy["updated_at"] or self._now(),
                "content": legacy["content"],
            }

        # Persist the built-in fallback once so later reads have a stable source.
        self.save("default", builtin_content)
        return {
            "version": "1.0",
            "last_modified": self._now(),
            "content": builtin_content,
        }

    def reset_to_builtin(self, builtin_content: str) -> str:
        self.save("default", builtin_content)
        return builtin_content

    def save(self, standard_id: str, content: str, name: Optional[str] = None, is_active: bool = False) -> None:
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        if standard_id == "default":
            self._write(self._active_path, {"version": "1.0", "last_modified": now, "content": content})
            return
        self._write(self._records_dir / f"{standard_id}.json", {
            "name": name or "未命名规范", "content": content, "last_modified": now, "is_active": is_active,
        })

    def delete(self, standard_id: str) -> bool:
        if standard_id == "default":
            data = self._read(self._active_path) or {}
            data.update({"content": "", "last_modified": datetime.now().strftime("%Y-%m-%d %H:%M:%S")})
            self._write(self._active_path, data)
            return True
        path = self._records_dir / f"{standard_id}.json"
        if not path.exists():
            return False
        path.unlink()
        return True

    def set_active(self, standard_id: str) -> bool:
        self._records_dir.mkdir(parents=True, exist_ok=True)
        if standard_id != "default" and not (self._records_dir / f"{standard_id}.json").exists():
            return False
        for path in self._records_dir.glob("*.json"):
            if path.stem == "default":
                continue
            data = self._read(path) or {}
            data["is_active"] = path.stem == standard_id
            self._write(path, data)
        if standard_id == "default":
            data = self._read(self._active_path) or {}
            data.update({"content": "", "last_modified": datetime.now().strftime("%Y-%m-%d %H:%M:%S")})
            self._write(self._active_path, data)
        return True

    def set_inactive(self, standard_id: str) -> bool:
        path = self._records_dir / f"{standard_id}.json"
        data = self._read(path)
        if data is None:
            return False
        data["is_active"] = False
        self._write(path, data)
        return True

    @staticmethod
    def _read(path: Path) -> Optional[Dict[str, Any]]:
        if not path.exists(): return None
        with path.open("r", encoding="utf-8-sig") as handle: return json.load(handle)

    @staticmethod
    def _write(path: Path, data: Dict[str, Any]) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", encoding="utf-8") as handle: json.dump(data, handle, ensure_ascii=False, indent=2)

    @staticmethod
    def _now() -> str:
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")
