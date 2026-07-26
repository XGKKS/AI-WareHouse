import time
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

import requests

from app.application.llm_http import add_deepseek_thinking_body, build_llm_url


def extract_llm_content(result: dict) -> str:
    choices = result.get("choices") or []
    if not choices:
        return ""
    choice = choices[0] or {}
    message = choice.get("message") or {}
    delta = choice.get("delta") or {}
    content = message.get("content") or delta.get("content")
    if isinstance(content, list):
        content = "\n".join(item.get("text", "") if isinstance(item, dict) else str(item) for item in content)
    if content and str(content).strip():
        return str(content).strip()
    fallback_text = str(choice.get("text") or "").strip()
    if fallback_text:
        return fallback_text
    return ""


@dataclass
class LlmChatResult:
    ok: bool
    content: str = ""
    status_code: Optional[int] = None
    error_text: str = ""
    response: Any = None


class LlmClient:
    def __init__(self, session=None, logger=None):
        self._session = session or requests.Session()
        self._logger = logger

    def chat(
        self,
        *,
        api_url: str,
        api_key: str,
        model: str,
        messages: List[Dict[str, str]],
        max_tokens: int = 2048,
        temperature: float = 0.3,
        timeout: int = 300,
        retries: int = 1,
        retry_delay: int = 5,
        stream: bool = False,
        context_label: str = "LLM请求",
    ) -> LlmChatResult:
        payload = add_deepseek_thinking_body(
            api_url,
            {"model": model, "messages": messages, "max_tokens": max_tokens, "temperature": temperature},
        )
        headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
        llm_url = build_llm_url(api_url)
        response = None

        for attempt in range(retries):
            try:
                response = self._session.post(llm_url, headers=headers, json=payload, timeout=timeout, stream=stream)
                if response.status_code == 200:
                    response.encoding = "utf-8"
                    return LlmChatResult(True, extract_llm_content(response.json()), response.status_code, response=response)
                if response.status_code not in [429, 500, 502, 503, 504]:
                    return LlmChatResult(False, status_code=response.status_code, error_text=response.text, response=response)
                self._warn("%s 第 %s 次失败，状态码: %s，将重试", context_label, attempt + 1, response.status_code)
            except Exception as error:
                self._warn("%s 第 %s 次异常: %s", context_label, attempt + 1, error)
                if attempt >= retries - 1:
                    return LlmChatResult(False, error_text=str(error), response=response)

            if attempt < retries - 1:
                time.sleep(retry_delay * (attempt + 1))

        if response is not None:
            return LlmChatResult(False, status_code=response.status_code, error_text=response.text, response=response)
        return LlmChatResult(False, error_text="多次尝试后仍失败")

    def _warn(self, message, *args):
        if self._logger:
            self._logger.warning(message, *args)
