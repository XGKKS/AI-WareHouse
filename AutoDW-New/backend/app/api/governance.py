from fastapi import APIRouter, Body
from typing import Any, Dict, List
from app.schemas.requests import GovernanceRequest


def build_router(service):
    router = APIRouter(tags=["governance"])
    @router.post("/api/governance/preview")
    async def preview(): return await service.preview()
    @router.get("/api/governance/progress/{task_id}")
    async def progress(task_id: str): return await service.progress(task_id)
    @router.post("/api/governance/run")
    async def run(request: GovernanceRequest): return await service.run(request)
    @router.post("/api/governance/apply")
    async def apply(roots: List[Dict[str, Any]] = Body(...)): return await service.apply(roots)
    @router.delete("/api/historical-roots")
    async def clear_historical(): return await service.clear_historical()
    return router
