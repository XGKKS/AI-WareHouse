from typing import Any, Dict, Optional


class GovernanceEventLogger:
    """Formats governance workflow events consistently at the application boundary."""

    def __init__(self, logger):
        self._logger = logger

    def log(self, event: str, *, task_id: Optional[str] = None, phase: Optional[str] = None,
            chunk_index: Optional[int] = None, total_chunks: Optional[int] = None,
            merge_round: Optional[int] = None, prompt_kind: Optional[str] = None,
            prompt_length: Optional[int] = None, prompt_hash: Optional[str] = None,
            item_count: Optional[int] = None, result_count: Optional[int] = None,
            elapsed_ms: Optional[int] = None, retry_count: Optional[int] = None,
            extra: Optional[Dict[str, Any]] = None):
        details = [f"event={event}"]
        for name, value in (("task_id", task_id), ("phase", phase), ("merge_round", merge_round), ("prompt_kind", prompt_kind), ("prompt_chars", prompt_length), ("prompt_hash", prompt_hash), ("item_count", item_count), ("result_count", result_count), ("elapsed_ms", elapsed_ms), ("retry_count", retry_count)):
            if value is not None and value != "": details.append(f"{name}={value}")
        if chunk_index is not None: details.append(f"chunk={chunk_index}/{total_chunks}" if total_chunks is not None else f"chunk={chunk_index}")
        if extra:
            details.extend(f"{key}={value}" for key, value in extra.items())
        self._logger.info("【词根治理】%s", ", ".join(details))
