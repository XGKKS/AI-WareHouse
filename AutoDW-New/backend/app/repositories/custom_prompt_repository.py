from pathlib import Path
from typing import Optional


class CustomPromptRepository:
    """Local-file persistence for the user-customized prompt."""

    def __init__(self, prompt_path: Path, builtin_prompt_path: Path):
        self._prompt_path = prompt_path
        self._builtin_prompt_path = builtin_prompt_path

    def load(self) -> Optional[str]:
        if not self._prompt_path.exists():
            return None
        content = self._prompt_path.read_text(encoding="utf-8")
        return content if content.strip() else None

    def save(self, content: str) -> None:
        self._prompt_path.parent.mkdir(parents=True, exist_ok=True)
        self._prompt_path.write_text(content, encoding="utf-8")

    def load_builtin(self) -> Optional[str]:
        if not self._builtin_prompt_path.exists():
            return None
        return self._builtin_prompt_path.read_text(encoding="utf-8")
