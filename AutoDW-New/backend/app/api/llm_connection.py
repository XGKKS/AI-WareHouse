from fastapi import APIRouter

from app.models import TestConnectionRequest, TestConnectionResponse


def build_router(service):
    router = APIRouter(tags=["llm-connection"])

    @router.post("/api/test-connection", response_model=TestConnectionResponse)
    async def test_connection(request: TestConnectionRequest):
        return service.test(request)

    return router
