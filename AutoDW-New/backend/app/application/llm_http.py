import logging
import re
from typing import Tuple
from urllib.parse import urlparse


logger = logging.getLogger(__name__)


def build_llm_url(api_url: str) -> str:
    """Build an OpenAI-compatible chat completions URL."""
    api_url = api_url.rstrip("/")
    if api_url.endswith("/chat/completions"):
        return api_url
    return f"{api_url}/chat/completions"


def is_deepseek_native_api(api_url: str) -> bool:
    try:
        return urlparse((api_url or "").strip()).hostname == "api.deepseek.com"
    except Exception:
        return False


def add_deepseek_thinking_body(api_url: str, payload: dict) -> dict:
    """OpenAI SDK extra_body maps to top-level JSON fields for raw HTTP calls."""
    if is_deepseek_native_api(api_url):
        payload["thinking"] = {"type": "disabled"}
    return payload


def extract_create_table_content(response_content: str) -> str:
    if not response_content:
        return ""
    match = re.search(r"\bCREATE\s+TABLE\b", response_content, re.IGNORECASE)
    if not match:
        return response_content.strip()
    sql = response_content[match.start():].strip()
    fence = sql.find("```")
    if fence > 0:
        sql = sql[:fence].strip()
    return sql


def clean_ddl_response(response_content: str, table_name: str = "") -> Tuple[bool, str]:
    """Extract the DDL portion from an LLM response."""
    if not response_content:
        logger.warning("表 %s 的LLM响应为空", table_name)
        return False, "-- 生成失败: LLM响应为空"

    create_table_pattern = r"\bCREATE\s+TABLE\b"
    descriptive_patterns = [
        r"^已就绪",
        r"^请提供",
        r"^根据",
        r"^收到后",
        r"^我将",
        r"^以下是",
        r"^提示：",
        r"^说明：",
        r"^注意：",
        r"^【.*】.*请",
        r"^已收到",
        r"^好的",
        r"^明白",
        r"^收到后将",
        r"^请检查",
    ]

    if not re.search(create_table_pattern, response_content, re.IGNORECASE):
        logger.warning("表 %s 的LLM响应中未找到CREATE TABLE语句", table_name)
        clean_lines = [
            line
            for line in response_content.split("\n")
            if line.strip()
            and not line.strip().startswith("--")
            and not any(re.match(pattern, line.strip()) for pattern in descriptive_patterns)
        ]
        filtered_content = "\n".join(clean_lines).strip()
        if filtered_content:
            logger.info("表 %s 使用过滤后的响应内容，长度: %s", table_name, len(filtered_content))
            return True, filtered_content
        for pattern in (r"请提供", r"需要", r"请补充", r"缺少", r"请输入"):
            if pattern in response_content:
                return False, f"-- LLM需要更多信息：{response_content.strip()}"
        return False, f"-- 生成失败: LLM未生成有效的DDL语句（原始响应: {response_content[:100]}...)"

    clean_lines = []
    in_create_table = False
    for line in response_content.split("\n"):
        stripped = line.strip()
        if re.search(create_table_pattern, stripped, re.IGNORECASE):
            in_create_table = True
        if in_create_table and stripped and not stripped.startswith("--") and not any(
            re.match(pattern, stripped) for pattern in descriptive_patterns
        ):
            clean_lines.append(line)

    cleaned = "\n".join(clean_lines).strip()
    return (True, cleaned) if cleaned else (False, "-- 生成失败: DDL内容为空")
