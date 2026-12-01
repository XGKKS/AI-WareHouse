from fastapi import APIRouter, File, Form, UploadFile

from app.application.generation_task_service import BatchGenerationCommand, GenerationTaskService
from app.domain.naming.root_policy import DEFAULT_ABBR_MAX_LEN, resolve_abbr_max_len
from app.schemas.requests import TextGenerateTaskRequest
from app.sql_case import normalize_identifier_case_mode


def _resolve_workers(value: int, maximum: int) -> int:
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        parsed = maximum
    return max(1, min(maximum, parsed))


def build_router(service: GenerationTaskService, max_task_workers: int, mark_cancelled) -> APIRouter:
    router = APIRouter(tags=["generation-tasks"])

    @router.post("/api/batch-generate-ddl")
    async def batch_generate_ddl(
        file: UploadFile = File(...),
        api_key: str = Form(...),
        api_url: str = Form(...),
        model: str = Form(...),
        industry_context: str = Form(""),
        db_type: str = Form("mysql"),
        root_match_priority: str = Form("abbr"),
        task_id: str = Form(None),
        custom_prompt: str = Form(""),
        enable_validation: bool = Form(True),
        max_workers: int = Form(5),
        temperature: float = Form(0.3),
        cut_mode: str = Form("accurate"),
        abbr_max_len: int = Form(DEFAULT_ABBR_MAX_LEN),
        operator_name: str = Form(""),
        identifier_case: str = Form("upper"),
    ):
        if not task_id:
            return {"code": 1, "message": "缺少任务ID"}
        workers = _resolve_workers(max_workers, max_task_workers)
        command = BatchGenerationCommand(
            task_id=task_id,
            api_key=api_key,
            api_url=api_url,
            model=model,
            industry_context=industry_context,
            db_type=db_type,
            root_match_priority=root_match_priority,
            custom_prompt=custom_prompt,
            enable_validation=enable_validation,
            max_workers=workers,
            temperature=temperature,
            cut_mode=cut_mode,
            abbr_max_len=resolve_abbr_max_len(abbr_max_len),
            operator_name=str(operator_name or "").strip()[:40],
            identifier_case=normalize_identifier_case_mode(identifier_case),
        )
        return service.start_batch(command, await file.read())

    @router.post("/api/text-generate-ddl-task")
    async def text_generate_ddl_task(request: TextGenerateTaskRequest):
        return service.start_text(request)

    @router.get("/api/batch-result/{task_id}")
    async def get_batch_result(task_id: str):
        return service.get_result(task_id)

    @router.post("/api/batch-task/{task_id}/cancel")
    async def cancel_batch_task(task_id: str):
        return service.cancel(task_id, mark_cancelled=mark_cancelled)

    @router.get("/api/progress/{task_id}")
    async def get_progress(task_id: str):
        return service.get_progress(task_id)

    @router.get("/api/batch-cache/{task_id}")
    async def get_batch_cache(task_id: str):
        return service.get_cache(task_id)

    @router.delete("/api/batch-cache/{task_id}")
    async def clear_batch_cache(task_id: str):
        return service.clear_cache(task_id)

    return router
