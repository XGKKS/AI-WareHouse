from fastapi import APIRouter
from fastapi.responses import StreamingResponse


_EXCEL_MEDIA_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def build_router(service):
    router = APIRouter(tags=["workspace-templates"])

    @router.get("/api/download-template")
    async def download_template():
        return StreamingResponse(
            service.root_template(),
            media_type=_EXCEL_MEDIA_TYPE,
            headers={"Content-Disposition": "attachment; filename*=UTF-8''%E8%AF%8D%E6%A0%B9%E6%A8%A1%E6%9D%BF.xlsx"},
        )

    @router.get("/api/download-batch-template")
    async def download_batch_template():
        return StreamingResponse(
            service.batch_template(),
            media_type=_EXCEL_MEDIA_TYPE,
            headers={"Content-Disposition": "attachment; filename*=UTF-8''%E6%89%B9%E9%87%8F%E5%BB%BA%E8%A1%A8%E6%A8%A1%E6%9D%BF.xlsx"},
        )

    return router
