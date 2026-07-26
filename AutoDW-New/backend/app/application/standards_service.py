import uuid
from typing import Any, Dict


class StandardsService:
    """Application workflow for managed standards and active-standard changes."""

    def __init__(self, repository, builtin_content: str, refresh_cache, logger):
        self._repository = repository
        self._builtin_content = builtin_content
        self._refresh_cache = refresh_cache
        self._logger = logger

    def list(self) -> Dict[str, Any]:
        return {"code": 0, "data": self._repository.list_all(self._builtin_content)}

    def create(self, data: Dict[str, Any]) -> Dict[str, Any]:
        standard_id = str(uuid.uuid4())[:8]
        try:
            self._repository.save(standard_id, data.get("content", ""), data.get("name", "未命名规范"))
            self._refresh_cache()
            return {"code": 0, "message": "规范创建成功", "data": {"id": standard_id}}
        except Exception as error:
            self._logger.error("创建规范失败: %s", error)
            return {"code": 1, "message": "规范创建失败"}

    def update(self, standard_id: str, data: Dict[str, Any]) -> Dict[str, Any]:
        try:
            self._repository.save(standard_id, data.get("content", ""), data.get("name"))
            self._refresh_cache()
            return {"code": 0, "message": "规范更新成功"}
        except Exception as error:
            self._logger.error("更新规范失败: %s", error)
            return {"code": 1, "message": "规范更新失败"}

    def delete(self, standard_id: str) -> Dict[str, Any]:
        try:
            deleted = self._repository.delete(standard_id)
            if deleted:
                self._refresh_cache()
            return {"code": 0, "message": "删除成功"} if deleted else {"code": 1, "message": "删除失败"}
        except Exception as error:
            self._logger.error("删除规范失败: %s", error)
            return {"code": 1, "message": "删除失败"}

    def activate(self, standard_id: str) -> Dict[str, Any]:
        try:
            if not self._repository.set_active(standard_id):
                return {"code": 1, "message": "规范不存在"}
            self._refresh_cache()
            return {"code": 0, "message": "已启用默认规范" if standard_id == "default" else "已启用规范"}
        except Exception as error:
            self._logger.error("启用规范失败: %s", error)
            return {"code": 1, "message": f"启用规范失败: {error}"}

    def deactivate(self, standard_id: str) -> Dict[str, Any]:
        try:
            if not self._repository.set_inactive(standard_id):
                return {"code": 1, "message": "规范不存在"}
            self._refresh_cache()
            return {"code": 0, "message": "已禁用规范"}
        except Exception as error:
            self._logger.error("禁用规范失败: %s", error)
            return {"code": 1, "message": "设置失败"}

    def reset(self) -> Dict[str, Any]:
        try:
            content = self._repository.reset_to_builtin(self._builtin_content)
            self._refresh_cache()
            return {"code": 0, "data": content, "message": "已重置为内置默认规范"}
        except Exception as error:
            self._logger.error("重置规范失败: %s", error)
            return {"code": 1, "message": "内置默认规范文件不可用"}

    def save_uploaded_content(self, content: str) -> Dict[str, Any]:
        try:
            self._repository.save("default", content)
            self._refresh_cache()
            return {"code": 0, "message": "规范文件上传成功"}
        except Exception as error:
            self._logger.error("保存上传规范失败: %s", error)
            return {"code": 1, "message": "规范文件上传失败"}
