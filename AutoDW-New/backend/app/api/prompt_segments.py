from fastapi import APIRouter, Body

from app.application.prompt_segment_service import PromptSegmentService


def build_router(service: PromptSegmentService) -> APIRouter:
    router = APIRouter(prefix="/api/prompt-segments", tags=["prompt-segments"])

    @router.get("")
    async def get_prompt_segments():
        data, migration_notice = service.list()
        return {"code": 0, "data": data, "migration_notice": migration_notice}

    @router.post("")
    async def save_prompt_segments(data: dict = Body(...)):
        try:
            saved = service.save_all(data.get("segments", []))
            return {"code": 0, "message": "分段提示词保存成功", "data": saved}
        except ValueError as exc:
            return {"code": 1, "message": str(exc)}

    @router.put("/{segment_key}")
    async def save_prompt_segment(segment_key: str, data: dict = Body(...)):
        try:
            saved = service.save_one(segment_key, data)
            return {"code": 0, "message": "本段提示词保存成功", "data": saved}
        except KeyError:
            return {"code": 1, "message": f"未知提示词分段: {segment_key}"}
        except ValueError as exc:
            return {"code": 1, "message": str(exc)}

    @router.post("/reset")
    async def reset_all_prompt_segments():
        return {
            "code": 0,
            "message": "已重置为内置默认分段提示词",
            "data": service.reset_all(),
        }

    @router.post("/{segment_key}/reset")
    async def reset_one_prompt_segment(segment_key: str):
        try:
            return {
                "code": 0,
                "message": "本段已恢复内置提示词",
                "data": service.reset_one(segment_key),
            }
        except KeyError:
            return {"code": 1, "message": f"未知提示词分段: {segment_key}"}

    return router
