from fastapi import APIRouter


def build_router(service):
    router = APIRouter(tags=["logs"])

    @router.get("/api/logs")
    async def recent_logs(lines: int = 100): return service.recent(lines)

    @router.get("/api/logs/list")
    async def list_logs(): return service.list_files()

    @router.get("/api/logs/file/{filename}")
    async def read_log(filename: str): return service.read_file(filename)

    return router
