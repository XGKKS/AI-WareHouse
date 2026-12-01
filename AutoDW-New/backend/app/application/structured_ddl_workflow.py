from datetime import datetime

from app.application.field_generation_service import FieldGenerationService


class StructuredDdlWorkflow:
    """Coordinates field-level generation, validation and persisted results."""

    def __init__(self, **dependencies):
        self._deps = dependencies

    def run(
        self, task_id, tables, api_key, api_url, model, db_type, root_match_priority,
        custom_prompt="", enable_validation=True, max_workers=5, temperature=0.3,
        cut_mode="accurate", abbr_max_len=4, industry_context="", history_type="batch",
        history_description="", input_stage_label="解析Excel文件...", operator_name="",
        identifier_case="upper",
    ):
        started_at = datetime.now()
        ensure_not_cancelled = self._deps["ensure_not_cancelled"]
        ensure_not_cancelled(task_id)
        max_workers = self._deps["resolve_workers"](max_workers)
        abbr_max_len = self._deps["resolve_abbr_max_len"](abbr_max_len)
        identifier_case = self._deps["normalize_identifier_case"](identifier_case)
        standards = self._deps["load_standards"]()
        industry_context = self._deps["normalize_industry_context"](industry_context)
        standards_content = self._deps["merge_standards"](standards.get("content", ""), industry_context)
        table_names = list((tables or {}).keys())
        if not table_names:
            raise ValueError("未解析到有效的表数据")

        description = "批量建表，涵盖以下表和字段：" + "；".join(
            f"{name}({','.join(field['name'] for field in info.get('fields', []))})"
            for name, info in tables.items()
        )
        filtered_roots, _ = self._deps["filter_roots"](description, root_match_priority)
        self._deps["logger"].info("结构化建表词根筛选完成: 精选 %s 条词根", len(filtered_roots))
        processor = self._deps["field_processor_factory"](
            api_key=api_key, api_url=api_url, model=model, temperature=temperature, task_id=task_id,
            progress_callback=self._deps["update_progress"], max_workers=max_workers,
            custom_prompt=custom_prompt, word_roots=self._deps["load_word_roots"](),
            root_match_priority=root_match_priority, cut_mode=cut_mode, standards=standards_content,
            industry_context=industry_context, abbr_max_len=abbr_max_len,
            input_stage_label=input_stage_label, should_cancel=lambda: self._deps["is_cancelled"](task_id),
            identifier_case=identifier_case,
        )

        errors = []
        try:
            field_generation = FieldGenerationService(
                ensure_not_cancelled, self._deps["load_word_roots"], self._deps["logger"]
            ).generate(task_id, processor, tables, db_type, root_match_priority, standards_content, abbr_max_len)
            results = field_generation.results
            field_stats = field_generation.field_stats
            errors.extend(field_generation.errors)
            new_roots = field_generation.new_roots
            progress_payload = None
            if field_stats:
                progress_payload = {
                    "phase": "field_generation_completed", "phase_label": "字段级处理完成",
                    "unique_root_count": field_stats.get("total_fields", 0), "target_item_label": "字段映射",
                    "total_items": field_generation.field_mapping_count,
                    "completed_items": field_generation.field_mapping_count, "batch_count": 0,
                    "completed_batches": 0, "thread_count": max_workers,
                }
            self._deps["update_progress"](
                task_id, 6, 8, stage="✅ 字段级处理完成",
                matched_count=field_stats.get("matched_count") if field_stats else None,
                unmatched_count=field_stats.get("unmatched_count") if field_stats else None,
                total_fields=field_stats.get("total_fields") if field_stats else None,
                field_progress=progress_payload,
            )
            ensure_not_cancelled(task_id)
        except self._deps["cancelled_error"]:
            self._deps["mark_cancelled"](task_id)
            return
        except Exception as error:
            elapsed = (datetime.now() - started_at).total_seconds()
            self._deps["logger"].error("字段级处理失败，终止任务: %s", error)
            self._deps["mark_failed"](
                task_id, f"字段级主流程失败: {str(error)}", errors=errors.copy(), elapsed_time=elapsed,
                stage="❌ 字段级处理失败",
            )
            return

        deduplicated_roots = []
        seen_names = set()
        for root in new_roots:
            if root["chinese_name"] not in seen_names:
                deduplicated_roots.append(root)
                seen_names.add(root["chinese_name"])
        self._deps["set_cache"](task_id, {
            "table_names": table_names, "results": results.copy(), "errors": errors.copy(),
            "next_index": len(table_names), "db_type": db_type,
            "root_match_priority": root_match_priority, "new_roots": deduplicated_roots.copy(),
        })

        validation = self._deps["validation_service_factory"]().validate_and_correct(
            task_id=task_id, results=results, api_key=api_key, api_url=api_url, model=model,
            db_type=db_type, root_match_priority=root_match_priority, abbr_max_len=abbr_max_len,
            temperature=temperature, identifier_case=identifier_case, enabled=enable_validation,
        )
        elapsed = (datetime.now() - started_at).total_seconds()
        self._deps["result_service_factory"]().complete(
            task_id=task_id, tables=tables, results=validation.results, errors=errors,
            full_ddl=validation.full_ddl, db_type=db_type, root_match_priority=root_match_priority,
            history_type=history_type, history_description=history_description, operator_name=operator_name,
            new_roots=deduplicated_roots, elapsed_time=elapsed,
            validation_info=validation.validation_info, field_stats=field_stats,
        )
