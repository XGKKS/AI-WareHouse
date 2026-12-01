import logging
from dataclasses import dataclass
from typing import Any, Callable, Dict, List


@dataclass(frozen=True)
class GenerationResultDependencies:
    clear_cache: Callable[[str], bool]
    save_history: Callable[[Dict[str, Any]], None]
    set_result: Callable[[str, Dict[str, Any]], None]
    update_progress: Callable[..., None]
    cleanup_runtime: Callable[[str], None]
    logger: logging.Logger


class GenerationResultService:
    """Persists a completed DDL task and publishes its final runtime state."""

    def __init__(self, dependencies: GenerationResultDependencies):
        self._deps = dependencies

    def complete(
        self,
        *,
        task_id: str,
        tables: Dict[str, Any],
        results: Dict[str, str],
        errors: List[str],
        full_ddl: str,
        db_type: str,
        root_match_priority: str,
        history_type: str,
        history_description: str,
        operator_name: str,
        new_roots: List[Dict[str, Any]],
        elapsed_time: float,
        validation_info: Any,
        field_stats: Any,
    ) -> None:
        success_count = sum(
            1 for ddl in results.values()
            if isinstance(ddl, str) and ddl.strip() and not ddl.startswith("-- 生成失败")
        )
        error_count = max(0, len(tables) - success_count)
        partial_success = success_count > 0 and error_count > 0
        elapsed_time_str = f"{int(elapsed_time // 60)}分{int(elapsed_time % 60)}秒" if elapsed_time >= 60 else f"{elapsed_time:.2f}秒"

        if self._deps.clear_cache(task_id):
            self._deps.logger.info(f"任务 {task_id} 完成，已清除缓存")

        self._deps.save_history({
            "type": history_type,
            "tables_count": len(tables),
            "success_count": success_count,
            "ddl": full_ddl,
            "description": history_description,
            "db_type": db_type,
            "root_match_priority": root_match_priority,
            "new_roots": new_roots,
            "operator_name": operator_name,
        })

        data = {
            "tables": results,
            "total_tables": len(tables),
            "success_count": success_count,
            "error_count": error_count,
            "errors": errors,
            "partial_success": partial_success,
            "full_ddl": full_ddl,
            "new_roots": new_roots,
            "new_roots_count": len(new_roots),
            "elapsed_time": elapsed_time,
            "elapsed_time_str": elapsed_time_str,
            "validation_info": validation_info,
        }
        if field_stats:
            data["field_stats"] = field_stats

        self._deps.set_result(task_id, {"code": 0, "data": data})
        finish_stage = f"⚠️ 部分完成 ({success_count}/{len(tables)})" if partial_success else "✅ 完成建表"
        self._deps.update_progress(task_id, 8, 8, stage=finish_stage)
        self._deps.cleanup_runtime(task_id)
        self._deps.logger.info(f"任务 {task_id} 进度数据已清除")
