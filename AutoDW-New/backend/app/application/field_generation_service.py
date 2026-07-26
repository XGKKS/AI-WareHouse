from dataclasses import dataclass
from typing import Any, Callable, Dict, List


@dataclass
class FieldGenerationResult:
    results: Dict[str, str]
    errors: List[str]
    new_roots: List[Dict[str, Any]]
    field_stats: Dict[str, Any] | None
    field_mapping_count: int


class FieldGenerationService:
    """Runs the field-level pipeline while keeping workflow concerns outside."""

    def __init__(self, ensure_not_cancelled: Callable[[str], None], load_word_roots: Callable[[], List[Dict[str, Any]]], logger):
        self._ensure_not_cancelled = ensure_not_cancelled
        self._load_word_roots = load_word_roots
        self._logger = logger

    def generate(self, task_id: str, processor, tables: Dict[str, Any], db_type: str, root_match_priority: str,
                 standards_content: str, abbr_max_len: int) -> FieldGenerationResult:
        self._ensure_not_cancelled(task_id)
        tables_data, field_mapping, field_stats, root_translations = processor.build_field_mapping(tables_data=tables)
        self._logger.info(f"字段映射构建完成，共 {len(field_mapping)} 个字段映射")
        self._ensure_not_cancelled(task_id)
        results = processor.generate_all_ddl(tables_data, field_mapping, db_type, root_match_priority, standards_content)
        errors = [
            f"{name}: {ddl.replace('-- 生成失败:', '').strip()}"
            for name, ddl in results.items()
            if isinstance(ddl, str) and ddl.startswith("-- 生成失败")
        ]
        existing_chinese = {item.get("chinese_name", "") for item in self._load_word_roots()}
        new_roots = [
            {
                "chinese_name": chinese,
                "full_root": english,
                "abbr_root": english[:abbr_max_len] if len(english) > abbr_max_len else english,
                "category": "root",
                "recommended_type": "VARCHAR(255)",
                "business_domain": "基础通用",
            }
            for chinese, english in root_translations.items()
            if chinese not in existing_chinese
        ]
        return FieldGenerationResult(results, errors, new_roots, field_stats, len(field_mapping))
