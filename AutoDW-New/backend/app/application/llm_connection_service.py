from datetime import datetime


class LlmConnectionService:
    """Tests an LLM endpoint without coupling the HTTP route to requests."""

    def __init__(self, post, build_url, add_thinking_body, logger):
        self._post = post
        self._build_url = build_url
        self._add_thinking_body = add_thinking_body
        self._logger = logger

    def test(self, request):
        self._logger.info("测试连接请求 - API URL: %s, Model: %s", request.api_url, request.model)
        started_at = datetime.now()
        try:
            payload = self._add_thinking_body(request.api_url, {
                "model": request.model,
                "messages": [{"role": "user", "content": "Hi"}],
                "max_tokens": 10,
            })
            response = self._post(
                self._build_url(request.api_url),
                headers={"Authorization": f"Bearer {request.api_key}", "Content-Type": "application/json"},
                json=payload,
                timeout=30,
            )
            elapsed = (datetime.now() - started_at).total_seconds()
            self._logger.info("请求完成，耗时: %.2f秒，状态码: %s", elapsed, response.status_code)
            if response.status_code == 200:
                return {"code": 0, "message": "连接成功"}
            return {"code": response.status_code, "message": f"连接失败: {response.text}"}
        except Exception as error:
            elapsed = (datetime.now() - started_at).total_seconds()
            self._logger.error("连接测试异常（耗时 %.2f秒）: %s", elapsed, error)
            return {"code": 500, "message": f"连接异常: {error}"}
