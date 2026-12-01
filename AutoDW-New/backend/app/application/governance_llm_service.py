class GovernanceLlmService:
    """Owns retry policy and request shaping for governance LLM rounds."""

    _RETRYABLE_PREFIXES = (
        "词根治理失败: 模型返回为空或结果无法解析",
        "词根治理失败: 上游模型响应超时",
        "词根治理失败: HTTP 429",
        "词根治理失败: HTTP 500",
        "词根治理失败: HTTP 502",
        "词根治理失败: HTTP 503",
        "词根治理失败: HTTP 504",
    )

    def __init__(self, run_once, log_event, logger):
        self._run_once = run_once
        self._log_event = log_event
        self._logger = logger

    def run_round(self, **kwargs):
        max_attempts = 2
        total_elapsed_ms = 0
        last_result = {}

        for attempt in range(1, max_attempts + 1):
            result = self._run_once(**kwargs)
            total_elapsed_ms += int(result.get("llm_elapsed_ms") or 0)
            result["attempt"] = attempt
            result["attempts"] = max_attempts
            result["llm_elapsed_ms"] = total_elapsed_ms
            last_result = result
            if result.get("ok"):
                return result

            message = str(result.get("message") or "")
            retryable = any(message.startswith(prefix) for prefix in self._RETRYABLE_PREFIXES)
            if not retryable or attempt >= max_attempts:
                return result

            self._logger.warning(
                "%s第%s次失败，准备重试: %s",
                kwargs.get("phase_label", "词根治理"),
                attempt,
                message,
            )
            self._log_event(
                "llm_retry_scheduled",
                task_id=kwargs.get("task_id"),
                phase=kwargs.get("phase_label"),
                chunk_index=kwargs.get("chunk_index"),
                total_chunks=kwargs.get("total_chunks"),
                merge_round=kwargs.get("merge_round"),
                prompt_kind=kwargs.get("prompt_kind"),
                item_count=kwargs.get("item_count"),
                elapsed_ms=total_elapsed_ms,
                extra={"attempt": attempt, "next_attempt": attempt + 1, "message": message},
            )

        return last_result

    def run_chunk(self, index, total_chunks, request, prompt):
        result = self.run_round(
            phase_label=f"词根治理分批 {index}/{total_chunks}",
            api_url=request.llm_config.api_url,
            api_key=request.llm_config.api_key,
            model=request.llm_config.model,
            temperature=request.llm_config.temperature or 0.3,
            prompt=prompt,
            timeout_seconds=600,
            prompt_kind="chunk",
            task_id=request.task_id,
            chunk_index=index,
            total_chunks=total_chunks,
        )
        return index, result
