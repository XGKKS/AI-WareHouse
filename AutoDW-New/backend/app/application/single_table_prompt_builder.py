from app.config.db_examples import get_db_example
from app.root_policy import (
    DEFAULT_ABBR_MAX_LEN,
    get_root_constraints,
    get_root_reuse_principle,
    infer_theme_prefix,
    render_theme_prefix_guide,
)
from app.sql_case import build_identifier_case_prompt


class SingleTablePromptBuilder:
    def __init__(
        self,
        *,
        load_standards,
        normalize_industry_context,
        merge_standards_with_industry,
        build_industry_context_block,
        format_word_roots_for_prompt,
        append_root_mode_constraints,
        append_new_roots_instruction,
        logger,
    ):
        self._load_standards = load_standards
        self._normalize_industry_context = normalize_industry_context
        self._merge_standards_with_industry = merge_standards_with_industry
        self._build_industry_context_block = build_industry_context_block
        self._format_word_roots_for_prompt = format_word_roots_for_prompt
        self._append_root_mode_constraints = append_root_mode_constraints
        self._append_new_roots_instruction = append_new_roots_instruction
        self._logger = logger

    def build(
        self,
        table_name: str,
        table_info: dict,
        word_roots: list,
        db_type: str,
        root_priority: str,
        custom_prompt: str = "",
        semantic_description: str = "",
        industry_context: str = "",
        abbr_max_len: int = DEFAULT_ABBR_MAX_LEN,
        identifier_case: str = "upper",
    ) -> str:
        fields_description = "\n".join(f"- {field['name']} ({field['type']})" for field in table_info["fields"])
        layer = table_info["layer"]
        standards = self._load_standards()
        industry_context = self._normalize_industry_context(industry_context)
        standards_content = self._merge_standards_with_industry(standards.get("content", ""), industry_context)
        root_match_name = {"full": "全称", "abbr": "缩写"}.get(root_priority, root_priority)

        user_subject_domain = (table_info.get("user_specified_subject_domain") or "").strip().lower()
        subject_domain_line = f"\n主题域缩写：{user_subject_domain}" if user_subject_domain else ""
        description = (
            semantic_description
            if semantic_description
            else f"表名：{table_name}\n数据分层：{layer}{subject_domain_line}\n字段信息：\n{fields_description}"
        )

        db_type_lower = {"mysql": "mysql", "postgresql": "postgresql", "oracle": "oracle", "dm": "dm"}.get(
            db_type.lower(), "mysql"
        )
        db_example_config = get_db_example(db_type_lower, root_priority)
        db_example = f"表名格式: {db_example_config['table_format']}\n\n示例DDL:\n{db_example_config['example']}"
        industry_context_block = self._build_industry_context_block(industry_context)
        root_constraints = get_root_constraints(root_priority, abbr_max_len)
        root_reuse_principle = get_root_reuse_principle(root_priority, abbr_max_len)
        identifier_case_rule = build_identifier_case_prompt(identifier_case)
        theme_prefix = user_subject_domain or infer_theme_prefix(
            description, table_name, layer, standards_content=standards_content
        )
        layer_prefix = f"{layer}_" if layer else ""
        if theme_prefix:
            theme_prefix_block = (
                f"\n\n【主题域缩写】{theme_prefix}"
                f"\n【主题域缩写规则】\n{render_theme_prefix_guide(standards_content)}"
                f"\n【表名要求】表名必须使用 {layer_prefix}{theme_prefix}_业务名 的结构。"
            )
        else:
            theme_prefix_block = (
                f"\n\n【表名要求】表名必须使用 {layer_prefix}业务域_业务名 的结构。"
                "\n未明确命中业务域时，不要默认使用 pub；只能根据表名语义选择一个业务域。"
            )

        if custom_prompt:
            prompt = self._build_custom_prompt(
                custom_prompt,
                table_name,
                layer,
                fields_description,
                description,
                industry_context,
                industry_context_block,
                db_type,
                db_example,
                word_roots,
                root_priority,
                root_match_name,
                standards_content,
                root_constraints,
                root_reuse_principle,
                identifier_case_rule,
            )
        else:
            prompt = self._build_default_prompt(
                description,
                industry_context_block,
                word_roots,
                root_priority,
                db_type,
                db_example,
                identifier_case_rule,
                standards_content,
                root_constraints,
                root_reuse_principle,
            )

        if theme_prefix_block not in prompt:
            prompt = f"{prompt}{theme_prefix_block}"
        return self._append_new_roots_instruction(prompt)

    def _build_custom_prompt(
        self,
        custom_prompt,
        table_name,
        layer,
        fields_description,
        description,
        industry_context,
        industry_context_block,
        db_type,
        db_example,
        word_roots,
        root_priority,
        root_match_name,
        standards_content,
        root_constraints,
        root_reuse_principle,
        identifier_case_rule,
    ):
        try:
            prompt = custom_prompt.format(
                table_name=table_name,
                layer=layer,
                fields_description=fields_description,
                description=description,
                industry_context=industry_context,
                industry_context_block=industry_context_block,
                db_type=db_type,
                word_roots_content=self._format_word_roots_for_prompt(word_roots, root_priority),
                standards_content=standards_content,
                root_match_priority=root_match_name,
                db_example=db_example,
                root_constraints=root_constraints,
                root_reuse_principle=root_reuse_principle,
                identifier_case_rule=identifier_case_rule,
            )
        except KeyError:
            self._logger.warning("自定义提示词中缺少必要的占位符，将附加建表需求")
            prompt = self._fallback_custom_prompt(
                custom_prompt, description, industry_context_block, db_type, db_example, identifier_case_rule,
                word_roots, root_priority,
            )

        if description and description not in prompt:
            self._logger.info("自定义提示词中未包含建表需求，自动附加")
            prompt = self._fallback_custom_prompt(
                custom_prompt, description, industry_context_block, db_type, db_example, identifier_case_rule,
                word_roots, root_priority,
            )
        prompt = self._append_root_mode_constraints(prompt, root_constraints, root_reuse_principle)
        if identifier_case_rule not in prompt:
            prompt = f"{prompt}\n\n{identifier_case_rule}"
        return prompt

    def _fallback_custom_prompt(
        self, custom_prompt, description, industry_context_block, db_type, db_example, identifier_case_rule,
        word_roots, root_priority,
    ):
        return (
            f"{custom_prompt}\n\n【建表需求】\n{description}\n\n{industry_context_block}\n\n"
            f"【数据库类型】\n{db_type}\n{db_example}\n\n{identifier_case_rule}\n\n"
            f"【词根参考】\n{self._format_word_roots_for_prompt(word_roots, root_priority)}"
        )

    def _build_default_prompt(
        self,
        description,
        industry_context_block,
        word_roots,
        root_priority,
        db_type,
        db_example,
        identifier_case_rule,
        standards_content,
        root_constraints,
        root_reuse_principle,
    ):
        return f"""你是一位数据仓库专家。请根据以下参考信息生成 DDL，不要任何解释和任何思考过程：

【建表需求】
{description}

{industry_context_block}

【词根参考】
{self._format_word_roots_for_prompt(word_roots, root_priority)}

【数据库类型】
{db_type}
{db_example}

{identifier_case_rule}

【开发规范】
{standards_content}

{root_constraints}

要求：
1. 严格按照建表需求创建表，确保所有字段都被正确创建。
2. 字段命名必须符合【词根命名规则】。
3. 严格遵循开发规范（表名，字段名等）。
4. 只输出 CREATE TABLE 和 COMMENT 语句，不要解释和思考过程。
5. 严格按照【数据库类型】中的格式生成DDL，包括表名格式和注释语法。
6. {root_reuse_principle}
7. 【新词根扩展】如果已保存的词根中检索不到要建表的字段，请按当前词根模式生成命名用词根，并在 SQL 输出结束后，单独一行按以下格式补全词根库信息：【新词根】词根全称(例如：create_time):词根缩写(例如：crt_tm):中文名称:推荐字段类型"""
