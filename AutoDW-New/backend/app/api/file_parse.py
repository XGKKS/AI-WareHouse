from fastapi import APIRouter, File, Form, HTTPException, UploadFile


def build_router(service):
    router = APIRouter(tags=["workspace-files"])

    @router.post("/api/parse-file")
    async def parse_file(file: UploadFile = File(...), parse_type: str = Form("auto")):
        try:
            return service.parse(file.filename, await file.read(), parse_type)
        except ValueError as error:
            raise HTTPException(status_code=500, detail=str(error)) from error

    return router
