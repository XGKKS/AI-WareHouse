# Migration Status

## Completed

* The refactor is isolated under `AutoDW-New`; the original workspace is not
  changed by this work.
* Root-level `AGENTS.md` and `PROJECT_INDEX.md` now provide the project agent
  rules, module/API navigation index, stable boundaries, validation commands,
  and targeted index-maintenance policy.
* Backend feature slices use API, application-service and repository layers for
  prompts, prompt segments, DDL history, database connections, standards, root
  catalog, logs, templates, file parsing and LLM connection tests.
* Generation task input, runtime, field generation, result persistence and
  unified validation are application services. Single-table generation remains
  copy-only; database execution remains limited to DDL history records.
* Frontend requests are behind `src/api`; extracted modules include the shell,
  history list, prompt segments, database connections, the single-table and
  batch-generation workbenches, and the root-governance workbench.
* The package includes the frontend, built-in prompt, legacy roots, standard
  roots and historical roots.

## Remaining Work

| Area | Remaining boundary | Completion evidence |
| --- | --- | --- |
| Project documentation | Keep `AGENTS.md` and `PROJECT_INDEX.md` synchronized with structural, API, workflow, persistence, and test-entry changes. | Each future project change checks and updates only the affected index sections. |
| Frontend | The visible feature pages, DDL-history dialogs, configuration dialogs and root-catalog dialogs are modules. Database connection and LLM configuration workflows are now in `useDbConnections` and `useLlmConfig`; root-catalog workflow still lives in `App.vue`. | Move the remaining root-catalog workflow into a feature composable. |
| Performance | Element Plus now uses direct component ESM imports; batch generation and governance remain separate async chunks. | The optional `xlsx` vendor chunk remains `424 KB` minified and can be deferred or optimized if deployment bandwidth becomes a concern. |
| Test hygiene | CI now runs backend tests plus frontend tests, lint, formatting and production build. Two tests that require a separately started local API and LLM are explicitly skipped. | Add coverage thresholds and replace skipped external-service tests with controlled integration fixtures. |
| Delivery | The frontend build and PyInstaller package are rebuilt by the local verifier and the manually triggered CI package job. | Add a disposable packaged-runtime HTTP smoke test to CI. |

## Current Verification

Run from `backend`:

```powershell
python -m pytest -q
python -m PyInstaller --noconfirm AI-WarHouse.spec
```

The current backend suite reports `136 passed, 2 skipped`, with no return-value
warnings. The latest package contains
`standard_roots.json`, `historical_roots.json` and `word_roots.json` under
`dist/AutoDW/_internal`.

The current frontend suite reports `12` test files and `19` tests passing.
The application entry script is approximately `57 KB` after minification. Direct
Element Plus imports reduce its JavaScript vendor chunk from `929 KB` to
`452.5 KB`, so the production build has no chunk-size warning.

Run the full local gate from the project root:

```powershell
.\scripts\verify.ps1
```

The CI definition is in `.github/workflows/verify.yml`. It also supports a
manual Windows package build that publishes the packaged executable as an
artifact.

Run from `frontend`:

```powershell
npm.cmd test
npm.cmd run lint
npm.cmd run format:check
npm.cmd run build
```
