import asyncio
import json

from fastapi import APIRouter
from fastapi.responses import StreamingResponse


def build_router(runtime):
    router = APIRouter(tags=["generation-tasks"])

    @router.get("/api/progress/sse/{task_id}")
    async def progress_sse(task_id: str):
        async def event_stream():
            last_progress = None
            while True:
                progress = runtime.get_progress(task_id)
                if progress != last_progress:
                    last_progress = progress
                    yield f"data: {json.dumps(progress)}\n\n"
                await asyncio.sleep(0.5)

        return StreamingResponse(
            event_stream(),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "Connection": "keep-alive"},
        )

    return router
