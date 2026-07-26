from typing import Any, Callable, Dict, List


class GovernanceService:
    """HTTP-facing application operations for the root-governance workflow."""

    def __init__(self, load_historical, get_progress, run_task, apply_result, normalize_root, clear_historical, add_historical):
        self._load_historical = load_historical
        self._get_progress = get_progress
        self._run_task = run_task
        self._apply_result = apply_result
        self._normalize_root = normalize_root
        self._clear_historical = clear_historical
        self._add_historical = add_historical

    async def preview(self):
        roots = self._load_historical()
        return {"code": 0, "data": {"count": len(roots), "roots": roots}}

    async def progress(self, task_id: str):
        progress = self._get_progress(task_id)
        return {"code": 0, "data": progress} if progress else {"code": 1, "message": "治理任务不存在", "data": None}

    async def run(self, request): return await self._run_task(request)

    async def apply(self, roots: List[Dict[str, Any]]):
        normalized = [self._normalize_root(item) for item in roots if isinstance(item, dict)]
        result = self._apply_result(normalized)
        return {"code": 0, "message": f"governance applied: {len(result)} standard roots", "data": result}

    async def clear_historical(self):
        self._clear_historical([])
        return {"code": 0, "message": "historical roots cleared"}

    async def save_new_roots(self, roots: List[Dict[str, Any]]):
        for root in roots: self._add_historical(root)
        return {"code": 0, "message": f"{len(roots)} roots saved to historical"}
