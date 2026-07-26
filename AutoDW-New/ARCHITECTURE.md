# AutoDW-New Architecture

## Scope

`AutoDW-New` is an isolated, desktop-first modular monolith. It keeps the
existing FastAPI and Vue application contract while moving responsibilities
away from the original entry-point and single-file UI.

## Runtime Boundaries

* Single-table generation returns DDL and validation only.
* Database execution is available only for a DDL history record.
* Batch generation remains a field-level pipeline. It does not become a
  table-by-table LLM workflow.
* The application stays single-process and local-file backed. No microservice,
  queue, tenant, or distributed-cache infrastructure is introduced.

## Backend Layout

```
backend/app/
  api/             HTTP routers
  application/     task and business workflows
  domain/          naming and type rules
  infrastructure/  native database adapter
  repositories/    JSON and file persistence
  schemas/         request and response contracts
```

### Migrated Slices

| Slice | Router | Application | Persistence |
| --- | --- | --- | --- |
| Custom prompt | `api/custom_prompt.py` | `application/custom_prompt_service.py` | `repositories/custom_prompt_repository.py` |
| Prompt segments | `api/prompt_segments.py` | `application/prompt_segment_service.py` | managed prompt segment files |
| LLM connection test | `api/llm_connection.py` | `application/llm_connection_service.py` | no persistence |
| Workspace file parsing | `api/file_parse.py` | `application/file_parse_service.py` | no persistence |
| Workspace templates | `api/workspace_templates.py` | `application/workspace_template_service.py` | no persistence |
| Application logs | `api/logs.py` | `application/log_service.py` | `repositories/log_repository.py` |
| Generation tasks | `api/generation_tasks.py` | input, structured workflow, field, validation, result and runtime services | history repository |
| DDL history | `api/ddl_history.py` | `application/ddl_history_service.py` | `repositories/ddl_history_repository.py` |
| DB connections | `api/db_connections.py` | `application/db_connection_service.py` | `repositories/db_connection_repository.py` |
| Standards | `api/standards.py` | `application/standards_service.py` | `repositories/standards_repository.py` |
| Root catalog | `api/root_catalog.py` | `application/root_catalog_service.py` | `repositories/root_catalog_repository.py` |
| Task progress stream | `api/task_progress.py` | `TaskRuntimeStore` | in-memory task runtime |
| Governance | `api/governance.py` | `application/governance_service.py`, `application/governance_runner.py`, input, LLM, progress and event services | `repositories/root_catalog_repository.py` |

`main.py` remains the composition root and still owns some legacy compatibility
helpers and lower-level LLM utilities. `StructuredDdlWorkflow` owns batch/text
generation orchestration by composing the input, field generation, unified
validation and result services. The governance retry policy and chunk
request shaping live in `GovernanceLlmService`; `GovernanceRunner` owns input
preparation, concurrent chunk execution, candidate compression and final merge.
Network access, event logging and response parsing remain injected from the
composition root. The standards service
now owns active-standard selection, fallback persistence, and cache refresh;
the root repository owns UTF-8, locked, atomic JSON writes for the root stores.
The governance input phase (history loading, deduplication and standard-root
filtering) is isolated in `GovernanceInputService`, and the thread-safe
governance task-progress store is isolated in `GovernanceProgressStore`. The
lower-level response execution remains in `main.py` and is injected into the
runner through `GovernanceLlmService`. The old duplicate governance event logger
has been removed; all governance events use `GovernanceEventLogger`.

## Frontend Layout

```
frontend/src/
  api/             one facade per backend feature
  composables/     shared task-state behavior
  modules/         feature UI components and application shell
```

All requests from `App.vue` now use `src/api/*`; it does not import Axios.
`modules/history/HistoryListView.vue` owns the history list presentation while
`modules/history/HistoryDialogs.vue` owns the SQL detail and history-execution
dialog presentation. The parent retains the execute confirmation, API call,
history refresh and execution state, so SQL execution remains exclusive to a
history record.
`modules/shell/ApplicationShell.vue` owns navigation and page title rendering;
the parent retains the selected-menu state and all dialog state.
`modules/standards/PromptSegmentsView.vue` owns prompt-segment presentation and
emits selection, save/reset and guidance-edit actions to the parent workflow.
`modules/config/DbConnectionsPanel.vue` owns the visible connection table and
emits refresh, create, test, edit and delete actions to the parent workflow.
`modules/generation/BatchGenerationControls.vue` owns the batch/text input,
Excel preview and generation parameter controls; task state and API actions
remain in the parent workflow.
`modules/generation/BatchGenerationProgress.vue` and
`modules/generation/BatchGenerationResult.vue` own batch-task presentation,
while `modules/governance/GovernanceWorkbench.vue` owns the governance-screen
presentation. Their parent retains task polling, dialogs, file parsing and all
API actions.
`modules/generation/SingleTableGenerationWorkbench.vue` owns the complete
single-table form, timing, result and new-root presentation. The parent retains
the generation request, copy operation, root persistence and generation state;
the extracted module has no database-execution control.
The configuration page no longer retains hidden legacy LLM or database
connection templates; the current visible panels are its sole UI implementation.
History, prompt segments, database connections, the complete batch workbench
and the governance workbench are loaded with dynamic imports. The Vite build
separates Vue, Element Plus, Excel parsing and common third-party code from the
application entry; the remaining oversized Element Plus vendor chunk is a
performance follow-up rather than an application-entry bundle issue.

## Data Files

The local files below remain intentionally compatible with the existing app:

* `dev_standards.json` and `standards/*.json`
* `standard_roots.json`, `historical_roots.json`, `word_roots.json`
* `ddl_history.json`
* `db_connections.json` and `db_secret.key`
* `custom_prompt.txt`

Repository changes must retain UTF-8 data, atomic history writes, and the
system-prompt cache refresh after standards changes.

DDL history is the only workflow allowed to execute SQL. Its service looks up
the requested connection through `DbConnectionService`, then invokes the native
database adapter and persists the execution result back to history. Connection
list responses are always password-free; decrypted credentials remain inside
the execution and connection-test workflows.

## Validation

Run the focused regression suite from `backend`:

```powershell
python -m pytest test_progress_sync.py test_history_concurrency.py test_batch_field_level_pipeline.py -q
```

Run the frontend build from `frontend`:

```powershell
npm.cmd run build
```

For extracted frontend modules, also run:

```powershell
npm.cmd run lint
npm.cmd test
npm.cmd run format:check
```

The frontend lint and formatting gate intentionally covers `src/modules`,
`src/composables`, and `tests` first. `App.vue` remains a legacy migration
target and will enter the same gate as its feature views are extracted.

The full backend regression suite currently passes (`136 passed, 2 skipped`). Its naming
fixtures cover the strict root safety policy: a table name must include a safe
business body and a theme prefix alone is not a valid fallback. `pytest.ini`
excludes scripts that are not pytest test cases. Two manual integration checks
are skipped because they require a separately started local API and configured
LLM. All collected automated tests use pytest assertions and complete without
return-value warnings.
