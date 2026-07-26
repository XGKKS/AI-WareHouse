import logging
from dataclasses import dataclass
from typing import Any, Callable, Dict, List


@dataclass(frozen=True)
class UnifiedValidationDependencies:
    ensure_not_cancelled: Callable[[str], None]
    update_progress: Callable[..., None]
    load_word_roots: Callable[[], List[Dict[str, Any]]]
    load_standards: Callable[[], Dict[str, Any]]
    render_prompt_segment: Callable[[str, str, Dict[str, Any]], Dict[str, str]]
    get_system_prompt: Callable[[], str]
    build_identifier_case_prompt: Callable[[str], str]
    build_llm_url: Callable[[str], str]
    add_deepseek_thinking_body: Callable[[str, Dict[str, Any]], Dict[str, Any]]
    extract_llm_content: Callable[[Dict[str, Any]], str]
    post: Callable[..., Any]
    apply_identifier_case: Callable[[str, str], str]
    validator_factory: Callable[..., Any]
    prompt_segments_base_dir: str
    logger: logging.Logger


@dataclass
class UnifiedValidationResult:
    results: Dict[str, str]
    full_ddl: str
    validation_info: Dict[str, Any] | None


class UnifiedValidationService:
    """Validates generated DDL and applies narrowly scoped field corrections."""

    def __init__(self, dependencies: UnifiedValidationDependencies):
        self._deps = dependencies

    def validate_and_correct(
        self, *, task_id: str, results: Dict[str, str], api_key: str, api_url: str,
        model: str, db_type: str, root_match_priority: str, abbr_max_len: int,
        temperature: float, identifier_case: str, enabled: bool,
    ) -> UnifiedValidationResult:
        valid_results = {
            name: ddl for name, ddl in results.items()
            if isinstance(ddl, str) and ddl.strip() and not ddl.startswith("-- 生成失败")
        }
        error_count = warning_count = 0
        all_violations: List[Dict[str, Any]] = []
        corrected = False

        if enabled and valid_results:
            self._deps.ensure_not_cancelled(task_id)
            self._deps.update_progress(task_id, 7, 8, stage="🔍 统一校验中...")
            self._deps.logger.info(f"开始统一校验，共 {len(valid_results)} 张表")
            try:
                validator = self._deps.validator_factory(
                    word_roots=self._deps.load_word_roots(),
                    standards=self._deps.load_standards(),
                    root_match_priority=root_match_priority,
                    abbr_max_len=abbr_max_len,
                )
                validation = validator.validate_batch(valid_results)
                all_violations = validation['single_violations'] + validation['cross_violations']
                error_count = validation['error_count']
                warning_count = validation['warning_count']
                if error_count:
                    results, corrected = self._correct_fields(
                        task_id, results, valid_results, validator, validation, api_key, api_url,
                        model, db_type, temperature, identifier_case,
                    )
            except Exception as exc:
                self._deps.logger.error(f"统一校验或修正失败: {exc}")
                self._deps.update_progress(task_id, 7, 8, stage=f"❌ 校验失败: {str(exc)[:50]}")

        if str(db_type or "").lower() in ("oracle", "dm"):
            results = {
                name: self._deps.apply_identifier_case(ddl, identifier_case)
                if isinstance(ddl, str) and not ddl.startswith("-- 生成失败") else ddl
                for name, ddl in results.items()
            }

        validation_info = None
        if enabled and valid_results:
            validation_info = {
                "error_count": error_count,
                "warning_count": warning_count,
                "violations": all_violations[:50],
                "total_violations": len(all_violations),
                "corrected": corrected,
            }
        return UnifiedValidationResult(results, "\n\n".join(results.values()), validation_info)

    def _correct_fields(
        self, task_id: str, results: Dict[str, str], valid_results: Dict[str, str], validator,
        validation: Dict[str, Any], api_key: str, api_url: str, model: str, db_type: str,
        temperature: float, identifier_case: str,
    ) -> tuple[Dict[str, str], bool]:
        self._deps.ensure_not_cancelled(task_id)
        self._deps.update_progress(task_id, 7, 8, stage="🔧 统一修正中...")
        try:
            parsed_tables = validator.parse_all_ddl(valid_results)
            error_fields = validator.extract_error_fields(validation['single_violations'], parsed_tables)
            if not error_fields:
                return results, False
            fields_text = self._format_error_fields(error_fields)
            segment = self._deps.render_prompt_segment(self._deps.prompt_segments_base_dir, "validation_field_fix", {
                "get_system_prompt": self._deps.get_system_prompt(),
                "fields_text": fields_text,
                "roots_text": ", ".join(validator.get_available_roots_for_mode()),
                "table_validation_rules": validator.get_table_validation_rules_text(),
                "field_validation_rules": validator.get_field_validation_rules_text(),
                "root_mode_block": validator.get_root_mode_prompt_block(),
                "identifier_case_rule": self._deps.build_identifier_case_prompt(identifier_case),
            })
            fallback_prompt = validator.generate_field_fix_prompt(error_fields)
            payload = self._deps.add_deepseek_thinking_body(api_url, {
                "model": model,
                "messages": [
                    {"role": "system", "content": segment["system_prompt"] or self._deps.get_system_prompt()},
                    {"role": "user", "content": segment["user_prompt"] or fallback_prompt},
                ],
                "max_tokens": 2048,
                "temperature": temperature,
            })
            self._deps.ensure_not_cancelled(task_id)
            response = self._deps.post(
                self._deps.build_llm_url(api_url), headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                json=payload, timeout=300,
            )
            if response.status_code != 200:
                self._deps.logger.error(f"修正请求失败: {response.status_code}")
                return results, False
            response.encoding = "utf-8"
            fixes = validator.parse_field_fix_result(self._deps.extract_llm_content(response.json()))
            if not fixes:
                return results, False
            corrected = validator.reassemble_ddl(valid_results, fixes, parsed_tables)
            results = {**results, **corrected}
            return results, True
        except Exception as exc:
            self._deps.logger.error(f"统一修正异常: {exc}")
            self._deps.update_progress(task_id, 7, 8, stage=f"⚠️ 修正失败: {str(exc)[:50]}")
            return results, False

    @staticmethod
    def _format_error_fields(error_fields: Dict[str, Any]) -> str:
        lines = []
        for table_name, fields in error_fields.items():
            for info in fields.values():
                violations = "\n".join(f"  - {item['message']}" for item in info['violations'])
                lines.append(
                    f"表: {table_name}\n字段序号: {info.get('field_index') or ''}\n"
                    f"当前字段: {info['current_name']}\n中文注释: {info['comment']}\n"
                    f"jieba分词词根: {', '.join(info.get('token_roots') or [])}\n违规问题:\n{violations}\n"
                )
        return "\n".join(lines)
