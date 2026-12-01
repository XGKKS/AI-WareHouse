import asyncio
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from functools import partial


class GovernanceRunner:
    """Application workflow for concurrent historical-root governance."""

    EMPTY_RESULT_MESSAGE = "词根治理失败: 模型返回为空或结果无法解析"

    def __init__(self, **dependencies):
        self._deps = dependencies

    async def run(self, request):
        task_id = request.task_id or str(uuid.uuid4())
        request.task_id = task_id
        industry_context = self._deps["normalize_industry_context"](request.llm_config.industry_context)
        started_at = time.monotonic()
        log = self._deps["log_event"]
        progress = self._deps["set_progress"]

        try:
            log("task_started", task_id=task_id, phase="governance_run", extra={
                "requested_workers": request.max_workers,
                "model": request.llm_config.model,
                "industry_context_chars": len(industry_context),
            })
            progress(task_id, status="running", stage="loading_history", message="正在加载历史词根",
                     raw_root_count=0, prepared_root_count=0, filtered_root_count=0,
                     excluded_standard_count=0, standard_root_count=0, chunk_count=0,
                     requested_workers=request.max_workers, actual_workers=0,
                     completed_chunks=0, current_chunk=0, active_chunks=[],
                     merge_started=False, final_candidate_count=0)

            input_result = self._deps["input_service_factory"]().prepare()
            historical = input_result["historical"]
            if not historical:
                log("task_no_historical_roots", task_id=task_id, phase="loading_history")
                progress(task_id, status="completed", stage="completed", message="暂无可治理的历史词根",
                         raw_root_count=0, prepared_root_count=0, filtered_root_count=0,
                         excluded_standard_count=0, standard_root_count=len(self._deps["load_standard"]()),
                         chunk_count=0, actual_workers=0)
                return {"code": 0, "message": "暂无可治理的历史词根", "data": []}

            prepared = input_result["prepared_historical"]
            filtered = input_result["filtered_historical"]
            filter_result = input_result["filter_result"]
            excluded_count = filter_result["excluded_count"]
            standard_count = filter_result["standard_count"]
            log("roots_prepared", task_id=task_id, phase="preprocess", item_count=len(historical),
                result_count=len(filtered), extra={"prepared_root_count": len(prepared),
                "excluded_standard_count": excluded_count, "standard_root_count": standard_count})
            progress(task_id, stage="filtering_standard",
                     message=f"已按标准词根过滤，剔除 {excluded_count} 条冲突词根，剩余 {len(filtered)} 条待治理",
                     raw_root_count=len(historical), prepared_root_count=len(prepared),
                     filtered_root_count=len(filtered), excluded_standard_count=excluded_count,
                     standard_root_count=standard_count)

            if not filtered:
                elapsed = self._elapsed_ms(started_at)
                log("task_skipped_all_standardized", task_id=task_id, phase="preprocess",
                    item_count=len(historical), result_count=0)
                progress(task_id, status="completed", stage="completed",
                         message="历史词根在去重后均已存在于标准词根，无需再次治理",
                         chunk_count=0, actual_workers=0, completed_chunks=0, current_chunk=0,
                         active_chunks=[], merge_started=False, final_candidate_count=0, elapsed_ms=elapsed)
                return self._response(task_id, historical, prepared, filtered, excluded_count, standard_count,
                                      request, 0, 0, 0, 0, 0, 0, elapsed, 0,
                                      "历史词根已被标准词根覆盖，无需再次治理", [])

            chunks = self._deps["chunk_roots"](filtered, self._deps["chunk_size"])
            requested_workers = max(1, request.max_workers)
            actual_workers = min(requested_workers, max(1, len(chunks)))
            log("chunks_built", task_id=task_id, phase="chunking", item_count=len(filtered),
                result_count=len(chunks), extra={"chunk_size": self._deps["chunk_size"],
                "requested_workers": requested_workers, "actual_workers": actual_workers,
                "chunk_item_counts": [len(chunk) for chunk in chunks]})
            progress(task_id, stage="chunking", message="已完成切块，准备发起分批治理",
                     raw_root_count=len(historical), prepared_root_count=len(prepared),
                     filtered_root_count=len(filtered), excluded_standard_count=excluded_count,
                     standard_root_count=standard_count, chunk_count=len(chunks),
                     chunk_size=self._deps["chunk_size"], requested_workers=requested_workers,
                     actual_workers=actual_workers)

            if len(chunks) == 1:
                result = self._deps["run_round"](**self._round_kwargs(
                    request, task_id, "词根治理单批", self._deps["build_prompt"](chunks[0], industry_context),
                    "chunk", chunk_index=1, total_chunks=1, item_count=len(chunks[0])))
                if not result.get("ok"):
                    return self._fail(task_id, "chunk_failed", result.get("message", "词根治理失败"))
                roots = self._deps["dedupe"](result.get("data", []))
                elapsed = self._elapsed_ms(started_at)
                log("task_completed_single_chunk", task_id=task_id, phase="completed", chunk_index=1,
                    total_chunks=1, item_count=len(chunks[0]), result_count=len(roots), elapsed_ms=elapsed)
                progress(task_id, status="completed", stage="completed",
                         message=f"治理完成，生成 {len(roots)} 条候选标准词根", completed_chunks=1,
                         current_chunk=1, active_chunks=[], merge_started=False,
                         final_candidate_count=len(roots), elapsed_ms=elapsed)
                return self._response(task_id, historical, prepared, filtered, excluded_count, standard_count,
                                      request, 1, requested_workers, 1, len(roots), len(roots),
                                      result.get("prompt_length", 0), elapsed, result.get("llm_elapsed_ms", 0),
                                      f"治理完成，生成 {len(roots)} 条标准词根候选", roots)

            loop = asyncio.get_running_loop()
            with ThreadPoolExecutor(max_workers=actual_workers) as executor:
                chunk_results = await self._run_chunks(request, task_id, industry_context, chunks, actual_workers, loop, executor)
                failed = next((item for _, item in chunk_results if not item.get("ok")), None)
                if failed:
                    return self._fail(task_id, "chunk_failed", failed.get("message", "词根治理失败"))
                candidates = self._deps["dedupe"]([root for _, item in chunk_results for root in item.get("data", [])])
                chunk_elapsed = sum(item.get("llm_elapsed_ms", 0) for _, item in chunk_results)
                log("chunks_merged_locally", task_id=task_id, phase="chunk_merged",
                    item_count=sum(len(item.get("data", [])) for _, item in chunk_results),
                    result_count=len(candidates), elapsed_ms=chunk_elapsed,
                    extra={"chunk_prompt_lengths": [item.get("prompt_length", 0) for _, item in chunk_results]})
                if not candidates:
                    return self._fail(task_id, "chunk_empty", "词根治理失败: 分批结果为空")
                merge_result = await self._merge(request, task_id, industry_context, candidates, loop, executor)

            if not merge_result.get("ok"):
                return self._fail(task_id, "merge_failed", merge_result.get("message", "词根治理失败"))
            roots = merge_result["data"]
            elapsed = self._elapsed_ms(started_at)
            total_llm = chunk_elapsed + merge_result["llm_elapsed_ms"]
            log("task_completed", task_id=task_id, phase="completed", item_count=len(filtered),
                result_count=len(roots), elapsed_ms=elapsed, extra={"chunk_count": len(chunks),
                "merge_rounds": merge_result["merge_rounds"], "chunk_candidate_count": len(candidates)})
            progress(task_id, status="completed", stage="completed",
                     message=f"治理完成，生成 {len(roots)} 条候选标准词根", completed_chunks=len(chunks),
                     current_chunk=len(chunks), active_chunks=[], final_candidate_count=len(roots),
                     elapsed_ms=elapsed, llm_elapsed_ms=total_llm)
            return self._response(task_id, historical, prepared, filtered, excluded_count, standard_count,
                                  request, len(chunks), requested_workers, actual_workers, len(candidates), len(roots),
                                  merge_result["prompt_length"], elapsed, total_llm,
                                  f"治理完成，生成 {len(roots)} 条标准词根候选", roots)
        except Exception as error:
            self._deps["logger"].exception("词根治理未知异常")
            log("task_failed", task_id=task_id, phase="failed", extra={"error": str(error)})
            return self._fail(task_id, "failed", f"词根治理失败: {str(error)}")

    async def _run_chunks(self, request, task_id, context, chunks, workers, loop, executor):
        log, progress = self._deps["log_event"], self._deps["set_progress"]
        tasks = []
        for index, chunk in enumerate(chunks, start=1):
            prompt = self._deps["build_prompt"](chunk, context)
            log("chunk_scheduled", task_id=task_id, phase="chunk_running", chunk_index=index,
                total_chunks=len(chunks), prompt_kind="chunk", prompt_length=len(prompt), item_count=len(chunk))
            tasks.append(loop.run_in_executor(executor, partial(self._deps["run_chunk"], index, len(chunks), request, prompt)))
        progress(task_id, stage="chunk_running", message=f"正在并发治理，共 {len(chunks)} 批，当前并发 {workers} 个线程",
                 active_chunks=list(range(1, min(workers, len(chunks)) + 1)))
        results, active, completed = [], list(range(1, min(workers, len(chunks)) + 1)), 0
        for future in asyncio.as_completed(tasks):
            index, result = await future
            completed += 1
            results.append((index, result))
            if index in active:
                active.remove(index)
            next_index = completed + workers
            if next_index <= len(chunks):
                active.append(next_index)
            log("chunk_finished", task_id=task_id, phase="chunk_running", chunk_index=index,
                total_chunks=len(chunks), prompt_kind=result.get("prompt_kind"),
                prompt_length=result.get("prompt_length"), result_count=len(result.get("data", [])) if result.get("ok") else 0,
                elapsed_ms=result.get("llm_elapsed_ms"), extra={"ok": result.get("ok", False), "stage": result.get("stage", "")})
            progress(task_id, stage="chunk_running", message=f"正在处理第 {completed}/{len(chunks)} 批",
                     completed_chunks=completed, current_chunk=completed, active_chunks=active)
        return results

    async def _merge(self, request, task_id, context, candidates, loop, executor):
        total_elapsed, merge_round = 0, 0
        while len(candidates) > self._deps["merge_chunk_size"]:
            merge_round += 1
            batches = self._deps["chunk_roots"](candidates, self._deps["merge_chunk_size"])
            if len(batches) <= 1:
                break
            self._deps["set_progress"](task_id, stage="merge_running",
                message=f"分批治理完成，正在第 {merge_round} 轮压缩 {len(candidates)} 条候选词根",
                merge_started=True, active_chunks=[])
            futures = [loop.run_in_executor(executor, partial(self._deps["run_round"], **self._round_kwargs(
                request, task_id, f"词根治理全局合并-第{merge_round}轮 {index}/{len(batches)}",
                self._deps["build_merge_prompt"](batch, context), "merge", chunk_index=index,
                total_chunks=len(batches), merge_round=merge_round, item_count=len(batch))))
                for index, batch in enumerate(batches, start=1)]
            results = await asyncio.gather(*futures)
            next_candidates = []
            for batch, result in zip(batches, results):
                total_elapsed += result.get("llm_elapsed_ms", 0)
                if result.get("ok"):
                    next_candidates.extend(result.get("data", []))
                elif result.get("message") == self.EMPTY_RESULT_MESSAGE:
                    next_candidates.extend(batch)
                else:
                    return {"ok": False, "message": result.get("message", "词根治理失败")}
            compressed = self._deps["dedupe"](next_candidates)
            if len(compressed) >= len(candidates):
                break
            candidates = compressed
        prompt = self._deps["build_merge_prompt"](candidates, context)
        self._deps["set_progress"](task_id, stage="merge_running",
            message=f"分批治理完成，正在全局合并 {len(candidates)} 条候选词根", merge_started=True, active_chunks=[])
        result = await loop.run_in_executor(executor, partial(self._deps["run_round"], **self._round_kwargs(
            request, task_id, "词根治理全局合并", prompt, "merge", merge_round=merge_round + 1 if merge_round else 0,
            item_count=len(candidates))))
        total_elapsed += result.get("llm_elapsed_ms", 0)
        if not result.get("ok"):
            if result.get("message") != self.EMPTY_RESULT_MESSAGE:
                return {"ok": False, "message": result.get("message", "词根治理失败")}
            result = {"data": candidates, "prompt_length": len(prompt)}
        return {"ok": True, "data": self._deps["dedupe"](result.get("data", [])),
                "merge_rounds": merge_round, "prompt_length": result.get("prompt_length", len(prompt)),
                "llm_elapsed_ms": total_elapsed}

    def _round_kwargs(self, request, task_id, phase_label, prompt, prompt_kind, **extra):
        return {"phase_label": phase_label, "api_url": request.llm_config.api_url,
                "api_key": request.llm_config.api_key, "model": request.llm_config.model,
                "temperature": request.llm_config.temperature or 0.3, "prompt": prompt,
                "timeout_seconds": 600, "prompt_kind": prompt_kind, "task_id": task_id, **extra}

    def _fail(self, task_id, stage, message):
        self._deps["set_progress"](task_id, status="failed", stage=stage, message=message)
        return self._deps["error_response"](message)

    def _response(self, task_id, historical, prepared, filtered, excluded, standard_count, request, chunk_count,
                  requested_workers, actual_workers, chunk_candidates, final_candidates, prompt_length, elapsed,
                  llm_elapsed, message, roots):
        return {"code": 0, "message": message, "data": roots, "meta": {
            "task_id": task_id, "raw_root_count": len(historical), "prepared_root_count": len(prepared),
            "filtered_root_count": len(filtered), "excluded_standard_count": excluded,
            "standard_root_count": standard_count, "chunk_size": self._deps["chunk_size"],
            "chunk_count": chunk_count, "requested_workers": requested_workers,
            "actual_workers": actual_workers, "chunk_candidate_count": chunk_candidates,
            "final_candidate_count": final_candidates, "prompt_length": prompt_length,
            "elapsed_ms": elapsed, "llm_elapsed_ms": llm_elapsed}}

    @staticmethod
    def _elapsed_ms(started_at):
        return int((time.monotonic() - started_at) * 1000)
