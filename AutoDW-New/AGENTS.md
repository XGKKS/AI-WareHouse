# AutoDW-New Agent Instructions

## Project Boundary ss

- This directory is the isolated `AutoDW-New` refactor track.
- Do not modify the original project outside `AutoDW-New` unless the user explicitly requests it.
- Read this file first for every project task, then use `PROJECT_INDEX.md` to locate the smallest relevant surface.
- Read `ARCHITECTURE.md` and `MIGRATION_STATUS.md` only when the task concerns architecture, migration status, or a boundary not covered by the index.

## Project Positioning

AutoDW-New is a local, desktop-first FastAPI + Vue 3 + Element Plus data-warehouse DDL workbench. It generates and validates DDL from table requirements, batch Excel input, and future metric-modeling input.

## Quick Entry Points

- Backend composition root: `backend/app/main.py`
- Request and response schemas: `backend/app/schemas/requests.py`
- Batch input and task lifecycle: `backend/app/application/generation_input_service.py`, `backend/app/application/generation_task_service.py`
- Structured DDL workflow: `backend/app/application/structured_ddl_workflow.py`
- Field naming and root matching: `backend/app/processors/field_processor.py`
- DDL validation: `backend/app/application/unified_validation_service.py`, `backend/app/validators/ddl_validator.py`
- Frontend shell and workflow composition: `frontend/src/App.vue`, `frontend/src/composables/useWorkspaceApp.js`
- Frontend feature modules: `frontend/src/modules/`
- Detailed project index: `PROJECT_INDEX.md`

## Core Invariants

- Single-table generation returns DDL and validation only; it does not execute database writes.
- Database execution is allowed only for a DDL record already stored in history.
- Batch generation remains a field-level pipeline, not a table-by-table full LLM workflow.
- Naming must continue to follow the governed roots, identifier-case, and validation rules.
- Local JSON persistence must preserve UTF-8 and atomic-write behavior where already established.
- Passwords, API keys, and decrypted database credentials must not be written to documentation or returned in list responses.
- The application remains single-process and local-file backed; do not introduce services, queues, tenants, or distributed infrastructure without an explicit requirement.

## Current Target Capability

The planned extension is:

```text
metric document Excel -> dimensional model -> user confirmation -> DIM/DWD table list -> existing DDL workflow
```

The first version should generate DIM/DWD table definitions and DDL only. Source SQL or source table references are modeling metadata; they are not executed. The model strategy is system recommendation plus user confirmation, supporting star and snowflake models.

## Change and Index Maintenance

After every code, API, directory, configuration, persistence, workflow, or test-entry change:

1. Check whether `PROJECT_INDEX.md` needs a targeted update.
2. Update this file when a stable invariant, boundary, entry point, or required command changes.
3. Update `MIGRATION_STATUS.md` when a migration item is completed or its boundary changes.
4. Mention index maintenance in the final change summary.

For a local implementation that does not change an external contract, update only the affected index entry. Do not rebuild the whole index. Exclude build output, dependencies, caches, logs, secrets, and runtime-generated data from the index.

## Validation Commands

Run the smallest relevant checks first:

```powershell
# Backend, from backend
python -m pytest test_progress_sync.py test_history_concurrency.py test_batch_field_level_pipeline.py -q

# Frontend, from frontend
npm.cmd test
npm.cmd run lint
npm.cmd run format:check
npm.cmd run build

# Full local gate, from project root
.\scripts\verify.ps1
```

Use `npm.cmd` on Windows when the PowerShell npm shim is unavailable.
