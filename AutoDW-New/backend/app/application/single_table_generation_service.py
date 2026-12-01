import re
from typing import Tuple

from app.sql_case import apply_ddl_identifier_case


class SingleTableGenerationService:
    def __init__(
        self,
        *,
        prompt_builder,
        llm_client,
        get_system_prompt,
        clean_ddl_response,
        extract_new_roots,
        remove_new_roots_markers,
        logger,
    ):
        self._prompt_builder = prompt_builder
        self._llm_client = llm_client
        self._get_system_prompt = get_system_prompt
        self._clean_ddl_response = clean_ddl_response
        self._extract_new_roots = extract_new_roots
        self._remove_new_roots_markers = remove_new_roots_markers
        self._logger = logger

    def process_for_batch(
        self,
        *,
        table_name: str,
        table_info: dict,
        all_roots: list,
        db_type_name: str,
        root_match_priority: str,
        api_key: str,
        api_url: str,
        model: str,
        custom_prompt: str = "",
        semantic_description: str = "",
        industry_context: str = "",
        temperature: float = 0.3,
        abbr_max_len: int = 4,
        identifier_case: str = "upper",
    ) -> Tuple[str, str, list]:
        try:
            prompt = self._prompt_builder.build(
                table_name=table_name,
                table_info=table_info,
                word_roots=all_roots,
                db_type=db_type_name,
                root_priority=root_match_priority,
                custom_prompt=custom_prompt,
                semantic_description=semantic_description,
                industry_context=industry_context,
                abbr_max_len=abbr_max_len,
                identifier_case=identifier_case,
            )
            result = self._llm_client.chat(
                api_url=api_url,
                api_key=api_key,
                model=model,
                messages=[
                    {"role": "system", "content": self._get_system_prompt()},
                    {"role": "user", "content": prompt},
                ],
                max_tokens=2048,
                temperature=temperature,
                timeout=300,
                retries=3,
                retry_delay=5,
                context_label=f"处理表 {table_name}",
            )
            if not result.ok:
                if result.status_code:
                    return table_name, f"-- 生成失败: {result.error_text}", []
                return table_name, "-- 生成失败: 多次尝试后仍失败", []

            response_content = self._strip_fences(result.content)
            is_valid, clean_content = self._clean_ddl_response(response_content, table_name)
            if not is_valid:
                self._logger.warning("表 %s 的LLM响应无效: %s", table_name, clean_content)
                return table_name, clean_content, []

            create_table_count = len(re.findall(r"\bCREATE\s+TABLE\b", clean_content, re.IGNORECASE))
            if create_table_count > 1:
                self._logger.warning("表 %s 的LLM响应包含 %s 个CREATE TABLE语句，可能存在问题", table_name, create_table_count)
            self._logger.info("表 %s 的DDL已生成，长度: %s", table_name, len(clean_content))

            new_roots = self._extract_new_roots(clean_content, all_roots)
            clean_ddl = self._remove_new_roots_markers(clean_content)
            if db_type_name.lower() in ("oracle", "dm"):
                clean_ddl = apply_ddl_identifier_case(clean_ddl, identifier_case)
            return table_name, clean_ddl, new_roots
        except Exception as error:
            self._logger.error("处理表 %s 时出错: %s", table_name, error)
            return table_name, f"-- 生成失败: {str(error)}", []

    @staticmethod
    def _strip_fences(content: str) -> str:
        content = re.sub(r"```sql\s*", "", content)
        content = re.sub(r"```\s*", "\n", content)
        content = re.sub(r"```sql", "", content)
        content = re.sub(r"^```\w*\s*", "", content, flags=re.MULTILINE)
        content = re.sub(r"\s*```$", "", content, flags=re.MULTILINE)
        return content.strip()
