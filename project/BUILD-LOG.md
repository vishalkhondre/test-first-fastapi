# Build log — Flagpost reference project

Every error met while building the reference project, its cause and its fix (course SOP step 2).
Entries feed the "If it failed" blocks. Environment: build workspace, Python 3.13.18, uv 0.11.32,
PostgreSQL 16.15 (local, not in Docker). Date: 2026-12-03.

## ch-first-endpoint

- **B-001 Collection error, `ModuleNotFoundError: No module named 'app.main'`.** Cause: the test was
  written before the application file existed. This is the intended first red. Fix: create `app/main.py`.
- **B-002 `assert 404 == 200`.** Cause: the app exists but has no `/health` route. Intended second red.
  Fix: add the route.
- **B-003 `StarletteDeprecationWarning: Using httpx with starlette.testclient is deprecated; install
  httpx2 instead`.** Cause: FastAPI's test client now runs on httpx2 (Starlette test client docs,
  checked 2026-12-03). The brief listed HTTPX. Fix: `uv remove --dev httpx`, `uv add --dev httpx2==2.17.0`.
  Lesson for the SOP: the stack in a brief is a hypothesis until the project is built.
- **B-004 `uv add "pkg"` writes `>=` constraints.** Fix: give exact versions (`uv add "pytest==9.2.0"`)
  so the course text, `pyproject.toml` and `uv.lock` agree.

## ch-containers

- Not runnable in the build workspace: Docker Hub is blocked there. Verified only by the hosted replay.

## ch-database

- No errors. `alembic init -t async` plus two edits to `migrations/env.py` worked first time.
- Decision: Compose uses `postgres:16` because 16 is the version verified locally.

## ch-test-setup

- **B-005 `fixture 'client' not found`.** Intended red: the test asks for a fixture that does not exist yet.
- **B-006 `assert {'status': 'ok'} == {'status': 'ok', 'database': 'ok'}`.** Intended red: the endpoint
  does not check the database yet.

## ch-create-and-read-flags

- **B-007 `sqlalchemy.exc.IntegrityError ... duplicate key value violates unique constraint "ix_flags_key"`.**
  Cause: a second flag with the same key reaches the database and the error escapes as a 500. This was a
  real, unplanned red. Fix: catch `IntegrityError`, roll back, return 409.
- **B-008 The five invalid-key cases passed on first run.** Cause: the key pattern was already in the
  schema. A test that has never failed has not been shown to test anything. Chapter text must have the
  learner break the pattern once to see it fail.

## ch-evaluate-a-flag

- **B-009 `ModuleNotFoundError: No module named 'app.evaluation'`.** Intended red.
- **B-010 `assert 404 == 200` on `/flags/{key}/evaluation`.** Intended red.

## Publishing

- **B-011 Tag pushes are refused (HTTP 403) by the build workspace's git proxy.** Branch pushes work.
  Checkpoints are published as branches named `ch-<id>` for now. Tags exist only in the local clone.

## Pilot — replay review of chapter 3 (following only the page, in an empty folder)

- **B-012 `.venv` was committed.** Cause: after `git init`, `uv init` does not write a `.gitignore`,
  and the page never created one. Fix: the page now has a `.gitignore` step.
- **B-013 `git diff ch-first-endpoint -- app tests` reported every file as deleted.** Cause: the files
  were not committed yet, so Git did not see them. Fix: commit first, then `git diff <checkpoint> HEAD`.
- **B-014 API captures reported errors, not failures (`ConnectionRefusedError`).** Cause: the local
  Postgres had stopped. Fix: captures now declare the text they expect, and the run fails without it.
  This became an "If it failed" entry in chapter 8.
- Lesson for the SOP: the replay review found two defects that the checkpoint replay could not, because
  the checkpoints were correct and the page's commands were not.
