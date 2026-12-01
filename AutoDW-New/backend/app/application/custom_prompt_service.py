import logging

from app.repositories.custom_prompt_repository import CustomPromptRepository


class CustomPromptService:
    def __init__(self, repository: CustomPromptRepository, logger: logging.Logger):
        self._repository = repository
        self._logger = logger

    def get(self) -> str:
        content = self._repository.load()
        if content is not None:
            self._logger.info("成功读取自定义提示词，长度: %s", len(content))
            return content

        self._logger.info("自定义提示词文件不存在或为空，尝试从内置默认文件初始化")
        return self.reset() or ""

    def save(self, content: str) -> None:
        self._repository.save(content)
        self._logger.info("自定义提示词保存成功")

    def reset(self) -> str | None:
        content = self._repository.load_builtin()
        if content is None:
            self._logger.warning("内置默认提示词文件不可用")
            return None
        self._repository.save(content)
        self._logger.info("已从内置默认文件初始化自定义提示词")
        return content
