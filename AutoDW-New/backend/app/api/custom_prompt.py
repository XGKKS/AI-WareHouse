from fastapi import APIRouter, Body

from app.application.custom_prompt_service import CustomPromptService


def build_router(service: CustomPromptService) -> APIRouter:
    router = APIRouter(prefix="/api/custom-prompt", tags=["custom-prompt"])

    @router.get("")
    async def get_custom_prompt():
        return {"code": 0, "data": service.get()}

    @router.post("")
    async def save_custom_prompt(data: dict = Body(...)):
        content = data.get("content", "")
        if not isinstance(content, str):
            return {"code": 1, "message": "提示词内容必须是字符串"}
        try:
            service.save(content)
            return {"code": 0, "message": "保存成功"}
        except OSError:
            return {"code": 1, "message": "保存失败"}

    @router.post("/reset")
    async def reset_custom_prompt():
        content = service.reset()
        if content is None:
            return {"code": 1, "message": "内置默认提示词文件不可用"}
        return {"code": 0, "data": content, "message": "已重置为内置默认提示词"}

    return router
