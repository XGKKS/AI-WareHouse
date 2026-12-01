import logging
import uuid
from dataclasses import dataclass
from typing import Any, Callable, Dict

from app.application.task_runtime import TaskRuntimeStore
from app.schemas.requests import TextGenerateTaskRequest


@dataclass(frozen=True)
class BatchGenerationCommand:
    task_id: str
    api_key: str
    api_url: str
    model: str
    industry_context: str
    db_type: str
    root_match_priority: str
    custom_prompt: str
    enable_validation: bool
    max_workers: int
    temperature: float
    cut_mode: str
    abbr_max_len: int
    operator_name: str
    identifier_case: str


class GenerationTaskService:
    """Application service for the lifecycle of generation tasks."""

    def __init__(
        self,
        runtime: TaskRuntimeStore,
        submit_background_task: Callable[..., Any],
        process_batch_task: Callable[..., None],
        process_text_task: Callable[[TextGenerateTaskRequest], None],
        logger: logging.Logger,
    ):
        self._runtime = runtime
        self._submit_background_task = submit_background_task
        self._process_batch_task = process_batch_task
        self._process_text_task = process_text_task
        self._logger = logger

    def start_batch(self, command: BatchGenerationCommand, content: bytes) -> Dict[str, Any]:
        self._runtime.prepare(command.task_id, command.enable_validation)
        self._submit_background_task(
            self._process_batch_task,
            command.task_id,
            content,
            command.api_key,
            command.api_url,
            command.model,
            command.db_type,
            command.root_match_priority,
            command.custom_prompt,
            command.enable_validation,
            command.max_workers,
            command.temperature,
            command.cut_mode,
            command.abbr_max_len,
            command.industry_context,
            True,
            command.operator_name,
            command.identifier_case,
        )
        return {
            "code": 0,
            "message": "任务已启动",
            "data": {
                "task_id": command.task_id,
                "enable_validation": command.enable_validation,
                "max_workers": command.max_workers,
                "abbr_max_len": command.abbr_max_len,
            },
        }

    def start_text(self, request: TextGenerateTaskRequest) -> Dict[str, Any]:
        task_id = request.task_id or str(uuid.uuid4())
        operator_name = str(request.operator_name or "").strip()[:40]
        self._runtime.prepare(task_id, request.enable_validation)
        payload = request.model_copy(update={"task_id": task_id, "operator_name": operator_name})
        self._submit_background_task(self._process_text_task, payload)
        return {
            "code": 0,
            "message": "任务已启动",
            "data": {
                "task_id": task_id,
                "enable_validation": request.enable_validation,
                "max_workers": 1,
                "abbr_max_len": request.llm_config.abbr_max_len,
            },
        }

    def get_result(self, task_id: str) -> Dict[str, Any]:
        return self._runtime.get_result(task_id) or {"code": 1, "message": "任务处理中或不存在"}

    def cancel(self, task_id: str, mark_cancelled: Callable[[str], None]) -> Dict[str, Any]:
        result = self._runtime.get_result(task_id)
        if result and result.get("code") == 0:
            return {"code": 1, "message": "任务已完成，无需终止"}
        if not self._runtime.exists(task_id):
            return {"code": 1, "message": "任务不存在或已结束"}
        self._runtime.cancel(task_id)
        mark_cancelled(task_id)
        return {"code": 0, "message": "任务已终止"}

    def get_progress(self, task_id: str) -> Dict[str, Any]:
        result = self._runtime.get_result(task_id)
        if result and result.get("code") == 1:
            return {
                "code": 0,
                "data": {
                    "current": 8,
                    "total": 8,
                    "stage": "⛔ 任务已终止" if result.get("cancelled") else f"❌ {result.get('message', '任务失败')}",
                    "overall_progress": 100,
                    "failed": not result.get("cancelled", False),
                    "cancelled": result.get("cancelled", False),
                    "message": result.get("message", "任务失败"),
                },
            }

        progress = self._runtime.get_progress(task_id)
        if not progress:
            return {"code": 1, "message": "任务不存在或已完成"}

        cache = self._runtime.get_batch_cache(task_id) or {}
        results = cache.get("results", {})
        return {
            "code": 0,
            "data": {
                **progress,
                "current_ddl": "\n\n".join(results.values()) if results else "",
                "new_roots": cache.get("new_roots", []),
            },
        }

    def get_cache(self, task_id: str) -> Dict[str, Any]:
        cache = self._runtime.get_batch_cache(task_id)
        if not cache:
            return {"code": 0, "data": {"has_cache": False}}
        return {
            "code": 0,
            "data": {
                "has_cache": True,
                "table_names": cache.get("table_names", []),
                "completed": cache.get("next_index", 0),
                "total": len(cache.get("table_names", [])),
                "errors": cache.get("errors", []),
            },
        }

    def clear_cache(self, task_id: str) -> Dict[str, Any]:
        if self._runtime.clear_batch_cache(task_id):
            return {"code": 0, "message": "缓存已清除"}
        return {"code": 1, "message": "缓存不存在"}
