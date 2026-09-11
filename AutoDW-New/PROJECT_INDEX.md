# AutoDW-New Project Index

> Index baseline: 2026-09-11. This file is a navigation aid, not a replacement for source code. Update affected sections when project behavior or structure changes.

## 1. Project Structure

```text
AutoDW-New/
  backend/
    app/
      api/             FastAPI routers
      application/     Application services and workflows
      config/          Runtime examples and configuration helpers
      domain/          Naming and type rules
      infrastructure/ Database adapters
      processors/      Field-level naming and DDL preparation
      repositories/    JSON/file persistence
      schemas/         Request and response contracts
      validators/      DDL and model validation
    builtin/           Built-in prompt and standards fallback files
    standards/         Saved standards documents
    test_*.py          Backend regression and unit tests
    start.py           Backend startup entry
  frontend/
    src/
      api/             HTTP facades
      composables/     Shared workflow state and operations
      modules/         Feature and presentation components
      styles/          Application styles
      App.vue          Top-level composition and legacy workflow owner
    tests/             Vitest component/composable tests
  scripts/             Local verification scripts
  ARCHITECTURE.md      Architecture narrative and boundaries
  MIGRATION_STATUS.md  Refactor status and verification history
```

Excluded from this index: `backend/build`, `backend/dist`, `backend/logs`, Python caches, `frontend/node_modules`, `frontend/dist`, secrets, and runtime data that is not an interface or stable configuration.

## 2. Backend Module Index

| Area | Key files | Responsibility |
| --- | --- | --- |
| Composition | `backend/app/main.py` | Creates the FastAPI app, wires services, keeps compatibility helpers, and registers routers. |
| HTTP API | `backend/app/api/` | Thin routers for generation, history, configuration, files, governance, roots, standards, and templates. |
| Task lifecycle | `application/generation_task_service.py`, `application/task_runtime.py` | Starts background tasks, exposes progress/results, cancellation, and batch cache. |
| Input | `application/generation_input_service.py` | Parses batch Excel or text input before structured generation. |
| DDL workflow | `application/structured_ddl_workflow.py` | Coordinates field generation, validation, result persistence, and history. |
| Field generation | `application/field_generation_service.py`, `processors/field_processor.py` | Normalizes fields, matches/splits roots, calls LLM only for unresolved roots, and assembles DDL. |
| Naming/types | `domain/naming/`, `domain/types/`, `name_normalizer.py`, `sql_case.py` | Governs identifiers, root selection, type resolution, and case policy. |
| Validation | `application/unified_validation_service.py`, `validators/` | Validates DDL, corrects field issues, and reports violations. |
| Persistence | `repositories/` | Reads/writes local JSON and secrets through bounded services. |
| Database execution | `infrastructure/database/native_ddl_executor.py`, `application/ddl_history_service.py` | Executes only selected DDL history records through configured connections. |

## 3. API Index

| Route group | Representative routes | Owner |
| --- | --- | --- |
| Generation | `/api/generate-ddl`, `/api/batch-generate-ddl`, `/api/text-generate-ddl-task`, `/api/batch-result/{task_id}`, `/api/progress/{task_id}` | `api/generation_tasks.py` plus composition-root compatibility route |
| Batch control | `/api/batch-task/{task_id}/cancel`, `/api/batch-cache/{task_id}` | `api/generation_tasks.py` |
| History | `/api/ddl-history`, `/api/ddl-history/{record_id}/execute` | `api/ddl_history.py` |
| Files/templates | `/api/parse-file`, `/api/download-template`, `/api/download-batch-template` | `api/file_parse.py`, `api/workspace_templates.py` |
| Configuration | `/api/db-connections`, `/api/test-connection`, `/api/custom-prompt`, `/api/standards` | Feature routers under `backend/app/api/` |
| Governance/roots | `/api/governance/*`, `/api/word-roots`, `/api/history-fields` | `api/governance.py`, `api/root_catalog.py` |

When adding or changing a route, update this table and the matching schema/service entry before considering the change complete.

## 4. Frontend Index

| Area | Key files | Responsibility |
| --- | --- | --- |
| Shell | `modules/shell/ApplicationShell.vue` | Navigation and page title presentation. |
| Single-table generation | `modules/generation/SingleTableGenerationWorkbench.vue` | Single-table form and DDL result presentation; parent keeps generation action. |
| Batch generation | `modules/generation/BatchGeneration*.vue` | Batch input, preview, progress, and result presentation. |
| History | `modules/history/` | History list, SQL detail, execution dialog presentation. |
| Configuration | `modules/config/` | LLM project settings and database connection panels. |
| Governance | `modules/governance/` | Root governance and root-catalog presentation. |
| HTTP facades | `src/api/` | One frontend request facade per backend feature. |
| Shared workflows | `src/composables/` | Task polling, configuration, root catalog, and workspace operations. |
| Composition | `App.vue`, `useWorkspaceApp.js` | Selected menu, dialog state, API actions, and remaining legacy workflow coordination. |

## 5. Stable Data and Configuration Files

| Path | Purpose | Handling |
| --- | --- | --- |
| `backend/word_roots.json` | User/legacy word roots | Preserve UTF-8 and existing root semantics. |
| `backend/standard_roots.json` | Governed standard roots | Used by naming governance. |
| `backend/historical_roots.json` | Historical root candidates | Used by governance workflows. |
| `backend/dev_standards.json`, `backend/standards/` | Active and saved development standards | Standards changes must refresh prompt context. |
| `backend/custom_prompt.txt` | Custom prompt content | Keep prompt compatibility. |
| `backend/builtin/` | Built-in fallback prompt/standards | Update when default behavior changes. |
| `backend/ddl_history.json` | Generated DDL history and execution metadata | Only history records may reach database execution. |
| `backend/db_connections.json` | Saved connection metadata | Never document passwords or decrypted credentials. |
| `backend/db_secret.key` | Local secret material | Never commit or include in index content. |

## 6. Main Data Flows

### Single Table

```text
Vue form -> /api/generate-ddl -> prompt/context assembly -> LLM -> DDL cleaning/validation -> response
```

This flow is copy-only and does not execute SQL.

### Batch

```text
Excel upload or text -> input parsing -> normalized tables
  -> field grouping/root matching -> unresolved-root LLM translation
  -> local field mapping -> DDL assembly -> validation/correction
  -> result/cache/history
```

Batch generation is field-level and uses bounded task concurrency.

### History Execution

```text
history record -> selected DB connection -> native DDL executor -> execution result persisted to history
```

No generation endpoint may directly execute database writes.

## 7. Target Metric-Modeling Flow

Planned capability, not yet implemented:

```text
metric Excel document
  -> metric normalization and source-reference checks
  -> star/snowflake model candidate
  -> user confirmation/editing
  -> DIM/DWD table-list intermediate structure
  -> existing field naming and DDL workflow
```

首期约束：

- Excel is the formal input contract.
- Each metric should provide name, definition, calculation, grain/time grain, and source SQL or source table reference.
- Source SQL is metadata and modeling evidence only; it is not executed.
- The system recommends star or snowflake and requires user confirmation.
- Confirmed models are converted to the existing normalized `tables -> {layer, fields, subject domain}` shape.
- First delivery generates DIM/DWD table definitions and DDL; ODS-to-DIM/DWD load SQL is future scope.

## 8. Test and Delivery Index

Backend tests are in `backend/test_*.py`, with focused coverage for field-level batch generation, naming/root governance, validation, database syntax, progress, history concurrency, and route behavior. Frontend tests are in `frontend/tests/` and cover extracted modules/composables.

Primary commands:

```powershell
cd backend
python -m pytest -q

cd ..\frontend
npm.cmd test
npm.cmd run lint
npm.cmd run format:check
npm.cmd run build

cd ..
.\scripts\verify.ps1
```

Packaging uses the PyInstaller specs under `backend/`; generated package output is intentionally excluded from the project index.

## 9. Current Migration and Known Limits

- The refactor is isolated under `AutoDW-New`; the original project remains unchanged.
- Most backend feature slices and major frontend views are modularized.
- Root-catalog workflow still has remaining coordination in `App.vue`.
- The optional `xlsx` frontend vendor chunk remains a performance follow-up.
- External-service tests requiring a separately running API/LLM remain skipped.
- A disposable packaged-runtime HTTP smoke test remains a delivery follow-up.

For authoritative migration details and historical verification numbers, see `MIGRATION_STATUS.md`.

## 10. Index Update Checklist

Update only affected sections after a change:

- New/removed directory or module: update Structure and relevant module table.
- New/changed API or schema: update API Index and backend owner.
- Changed workflow/boundary: update Core Flows and `AGENTS.md` invariants.
- New data/configuration file: update Stable Data table; exclude secrets/runtime output.
- New test or command: update Test and Delivery Index.
- Completed migration item: update `MIGRATION_STATUS.md`.
- Metric-modeling change: update Target Metric-Modeling Flow and its current status.
