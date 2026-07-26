from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from app.application.ddl_history_service import DdlHistoryService
from app.schemas.requests import ExecuteDDLRequest


def build_router(service: DdlHistoryService):
    router = APIRouter(tags=["ddl-history"])

    @router.get("/api/ddl-history")
    async def list_history(limit: int = 20): return service.list(limit)

    @router.delete("/api/ddl-history/{record_id}")
    async def delete_history(record_id: str): return service.delete(record_id)

    @router.post("/api/ddl-history/{record_id}/execute")
    async def execute_history(record_id: str, request: ExecuteDDLRequest): return service.execute(record_id, request.connection_id)

    @router.get("/api/ddl-history/{record_id}/download")
    async def download_history(record_id: str):
        record = service.find(record_id)
        if not record: raise HTTPException(status_code=404, detail="记录不存在")
        filename = f"ddl_{record_id}_{record['timestamp'][:10]}.sql"
        return StreamingResponse(iter([record.get("ddl", "")]), media_type="text/plain; charset=utf-8", headers={"Content-Disposition": f"attachment; filename={filename}"})

    return router
