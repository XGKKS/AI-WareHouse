import logging
import uuid
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Callable, Dict

from app.schemas.requests import TextGenerateTaskRequest


@dataclass(frozen=True)
class GenerationInputDependencies:
    ensure_not_cancelled: Callable[[str], None]
    parse_batch_excel: Callable[[bytes], Dict[str, Any]]
    parse_text_schema: Callable[..., Dict[str, Any]]
    mark_cancelled: Callable[[str], None]
    mark_failed: Callable[..., None]
    update_progress: Callable[..., None]
    run_structured_task: Callable[..., None]
    cancelled_error: type[Exception]
    logger: logging.Logger


class GenerationInputService:
    """Prepares batch/text input before the shared structured DDL workflow."""

    def __init__(self, dependencies: GenerationInputDependencies):
        self._deps = dependencies

    def process_batch(
        self,
        task_id: str,
        content: bytes,
        api_key: str,
        api_url: str,
        model: str,
        db_type: str,
        root_match_priority: str,
        custom_prompt: str = "",
        enable_validation: bool = True,
        max_workers: int = 5,
        temperature: float = 0.3,
        cut_mode: str = "accurate",
        abbr_max_len: int = 4,
        industry_context: str = "",
        use_field_level: bool = True,
        operator_name: str = "",
        identifier_case: str = "upper",
    ) -> None:
        start_time = datetime.now()
        try:
            self._deps.ensure_not_cancelled(task_id)
            tables = self._deps.parse_batch_excel(content)
            if not tables:
                raise ValueError("未解析到有效的表数据")
        except self._deps.cancelled_error:
            self._deps.mark_cancelled(task_id)
            return
        except Exception as error:
            elapsed_time = (datetime.now() - start_time).total_seconds()
            self._deps.logger.error(f"Excel解析失败: {error}，耗时: {elapsed_time:.2f}秒")
            self._deps.mark_failed(task_id, f"Excel解析失败: {error}", elapsed_time=elapsed_time, stage="❌ Excel解析失败")
            return

        self._deps.run_structured_task(
            task_id, tables, api_key, api_url, model, db_type, root_match_priority,
            custom_prompt, enable_validation, max_workers, temperature, cut_mode,
            abbr_max_len, industry_context, history_type="batch",
            history_description=f"批量建表: {', '.join(list(tables.keys()))[:50]}...",
            input_stage_label="解析Excel文件...",
            operator_name=operator_name,
            identifier_case=identifier_case,
        )

    def process_text(self, request: TextGenerateTaskRequest) -> None:
        task_id = request.task_id or str(uuid.uuid4())
        start_time = datetime.now()
        self._deps.update_progress(task_id, 1, 8, stage="输入解析中...", source_label="输入解析")

        try:
            self._deps.ensure_not_cancelled(task_id)
            tables = self._deps.parse_text_schema(request.description, request.llm_config, request.db_type)
            if len(tables) != 1:
                raise ValueError("输入解析返回了多张表")
            self._deps.update_progress(task_id, 1, 8, stage="输入解析完成", source_label="输入解析")
        except self._deps.cancelled_error:
            self._deps.mark_cancelled(task_id)
            return
        except Exception as error:
            elapsed_time = (datetime.now() - start_time).total_seconds()
            self._deps.logger.error(f"输入解析失败: {error}")
            self._deps.mark_failed(task_id, f"输入解析失败: {error}", elapsed_time=elapsed_time, stage="❌ 输入解析失败")
            return

        self._deps.run_structured_task(
            task_id, tables,
            request.llm_config.api_key, request.llm_config.api_url, request.llm_config.model,
            request.db_type, request.root_match_priority, "", request.enable_validation,
            1, request.llm_config.temperature or 0.3, request.cut_mode, request.llm_config.abbr_max_len,
            request.llm_config.industry_context or "", history_type="single",
            history_description=request.description[:80],
            input_stage_label="输入解析结果整理中...",
            operator_name=request.operator_name or "",
            identifier_case=request.identifier_case,
        )
