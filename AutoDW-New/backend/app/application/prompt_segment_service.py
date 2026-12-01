import logging
from typing import Any, Dict, List, Tuple

from app.prompt_segments import (
    load_prompt_segments_response,
    reset_prompt_segment,
    reset_prompt_segments,
    save_prompt_segment,
    save_prompt_segments,
)


class PromptSegmentService:
    def __init__(self, base_dir: str, logger: logging.Logger):
        self._base_dir = base_dir
        self._logger = logger

    def list(self) -> Tuple[List[Dict[str, Any]], str | None]:
        self._logger.info("获取分段提示词配置请求")
        return load_prompt_segments_response(self._base_dir)

    def save_all(self, segments: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        self._logger.info("保存分段提示词配置请求")
        return save_prompt_segments(self._base_dir, segments)

    def save_one(self, key: str, segment: Dict[str, Any]) -> List[Dict[str, Any]]:
        self._logger.info("保存单段提示词配置请求: %s", key)
        return save_prompt_segment(self._base_dir, key, segment)

    def reset_all(self) -> List[Dict[str, Any]]:
        self._logger.info("重置分段提示词为内置默认")
        return reset_prompt_segments(self._base_dir)

    def reset_one(self, key: str) -> List[Dict[str, Any]]:
        self._logger.info("重置单段提示词为内置默认: %s", key)
        return reset_prompt_segment(self._base_dir, key)
