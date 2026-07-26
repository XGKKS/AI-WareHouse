from typing import Literal


IdentifierCase = Literal["upper", "lower"]


def normalize_identifier_case_mode(value: str = "") -> IdentifierCase:
    return "lower" if str(value or "").lower() == "lower" else "upper"


def build_identifier_case_prompt(value: str = "") -> str:
    mode = normalize_identifier_case_mode(value)
    label = "全部小写" if mode == "lower" else "全部大写"
    example = "dwd.order_info / order_id" if mode == "lower" else "DWD.ORDER_INFO / ORDER_ID"
    return (
        f"【大小写要求】最终 DDL 的表名、schema 名、字段名和 COMMENT ON 引用中的英文标识符必须{label}，"
        f"不得混用大小写；示例：{example}。"
    )


def apply_ddl_identifier_case(sql: str, value: str = "") -> str:
    if not sql:
        return sql

    transform = str.upper if normalize_identifier_case_mode(value) == "upper" else str.lower
    result = []
    in_string = False
    i = 0

    while i < len(sql):
        ch = sql[i]
        if ch == "'":
            result.append(ch)
            if in_string and i + 1 < len(sql) and sql[i + 1] == "'":
                result.append(sql[i + 1])
                i += 2
                continue
            in_string = not in_string
            i += 1
            continue

        result.append(ch if in_string else transform(ch))
        i += 1

    return "".join(result)
