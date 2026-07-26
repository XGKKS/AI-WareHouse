# AutoDW-New

Independent refactoring workspace for AutoDW. The original project remains unchanged.

## First migration slice

- Request/response models moved to `backend/app/schemas`.
- Database execution adapter moved to `backend/app/infrastructure/database`.
- Naming and type-resolution rules moved to `backend/app/domain`.
- Legacy imports remain as compatibility shims while `main.py` is progressively decomposed.
- New frontend code uses `frontend/src/api/http.js`; feature modules will be migrated one menu at a time.

## Invariants

- Single-table generation remains copy-only.
- Only history DDL may execute through a configured database connection.
- Batch generation stays field-level, with its orchestration moved incrementally into application services.
