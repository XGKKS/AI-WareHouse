from fastapi import APIRouter, Body, File, HTTPException, UploadFile


def build_router(service, parse_docx, parse_excel, parse_csv):
    router = APIRouter(tags=["standards"])

    @router.get("/api/standards")
    async def list_standards(): return service.list()

    @router.post("/api/standards")
    async def create_standard(data: dict = Body(...)): return service.create(data)

    @router.put("/api/standards/{standard_id}")
    async def update_standard(standard_id: str, data: dict = Body(...)): return service.update(standard_id, data)

    @router.delete("/api/standards/{standard_id}")
    async def delete_standard(standard_id: str): return service.delete(standard_id)

    @router.put("/api/standards/{standard_id}/activate")
    async def activate_standard(standard_id: str): return service.activate(standard_id)

    @router.put("/api/standards/{standard_id}/deactivate")
    async def deactivate_standard(standard_id: str): return service.deactivate(standard_id)

    @router.post("/api/standards/reset")
    async def reset_standards(): return service.reset()

    @router.post("/api/standards/upload")
    async def upload_standards(file: UploadFile = File(...)):
        content = await file.read()
        filename = (file.filename or "").lower()
        try:
            if filename.endswith((".md", ".txt")):
                try: text = content.decode("utf-8")
                except UnicodeDecodeError: text = content.decode("gbk")
            elif filename.endswith(".docx"): text = parse_docx(content)
            elif filename.endswith(".xlsx"): text = parse_excel(content)
            elif filename.endswith(".csv"): text = parse_csv(content)
            else: raise HTTPException(status_code=400, detail="不支持的文件类型，支持 .md, .txt, .docx, .xlsx, .csv")
            return service.save_uploaded_content(text)
        except HTTPException: raise
        except Exception as error: raise HTTPException(status_code=500, detail=f"上传规范文件失败: {error}")

    return router
