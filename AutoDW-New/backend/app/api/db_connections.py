from fastapi import APIRouter
from app.schemas.requests import DbConnectionRequest


def build_router(service):
    router = APIRouter(tags=["db-connections"])

    @router.get("/api/db-connections")
    async def list_connections(): return service.list()

    @router.post("/api/db-connections")
    async def create_connection(data: DbConnectionRequest): return service.save(data)

    @router.put("/api/db-connections/{connection_id}")
    async def update_connection(connection_id: str, data: DbConnectionRequest): return service.save(data, connection_id)

    @router.delete("/api/db-connections/{connection_id}")
    async def delete_connection(connection_id: str): return service.delete(connection_id)

    @router.post("/api/db-connections/{connection_id}/test")
    async def test_connection(connection_id: str): return service.test_connection(connection_id)

    return router
