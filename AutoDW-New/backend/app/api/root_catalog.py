from fastapi import APIRouter, Body
from typing import Any, Dict, List
from app.models import WordRootItem, WordRootsResponse


def build_router(service):
    router = APIRouter(tags=["root-catalog"])
    @router.get("/api/word-roots")
    async def word_roots(): return service.word_roots()
    @router.post("/api/word-roots")
    async def save_word_roots(roots: List[Dict[str, Any]] = Body(...)): return service.save_word_roots(roots)
    @router.delete("/api/word-roots")
    async def clear_word_roots(): return service.clear_word_roots()
    @router.get("/api/standard-roots")
    async def standard_roots(): return service.standard_roots()
    @router.put("/api/standard-roots/{root_id}")
    async def update_standard_root(root_id: str, payload: Dict[str, Any] = Body(...)): return service.update_standard_root(root_id, payload)
    @router.delete("/api/standard-roots/{root_id}")
    async def delete_standard_root(root_id: str): return service.delete_standard_root(root_id)
    @router.get("/api/historical-roots")
    async def historical_roots(): return service.historical_roots()
    @router.post("/api/historical-roots")
    async def save_historical_roots(roots: List[Dict[str, Any]] = Body(...)): return service.save_historical_roots(roots)
    @router.post("/api/save-new-roots")
    async def save_new_roots(roots: List[WordRootItem] = Body(...)):
        return service.save_new_roots([root.dict() for root in roots])
    @router.get("/api/history-fields", response_model=WordRootsResponse)
    async def history_fields(): return service.history_fields()
    @router.get("/api/business-domains")
    async def business_domains(): return service.business_domains()
    return router
