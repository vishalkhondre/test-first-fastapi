#!/usr/bin/env bash
# Local replay (no Docker): fresh clone of each chapter tag, install from the lock file, run its checks.
# Usage: replay_local.sh <path-or-url-of-project-repo>
set -u
REPO="$1"; WORK="$(mktemp -d)"; FAIL=0
TAGS="ch-first-endpoint ch-containers ch-database ch-test-setup ch-create-and-read-flags ch-evaluate-a-flag"
export PGPASSWORD=postgres
for TAG in $TAGS; do
  D="$WORK/$TAG"
  git clone -q --branch "$TAG" --depth 1 "$REPO" "$D" 2>/dev/null || { echo "$TAG: CLONE FAILED"; FAIL=1; continue; }
  cd "$D"
  uv sync --locked -q 2>/dev/null || { echo "$TAG: uv sync --locked FAILED"; FAIL=1; continue; }
  MIG="-"
  if [ -f alembic.ini ]; then
    psql -h localhost -U postgres -qc "DROP DATABASE IF EXISTS flagpost_replay" -c "CREATE DATABASE flagpost_replay" >/dev/null
    if DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/flagpost_replay uv run alembic upgrade head >/dev/null 2>&1; then MIG="ok"; else MIG="FAILED"; FAIL=1; fi
  fi
  OUT="$(uv run pytest -q 2>&1 | tail -1)"
  case "$OUT" in *failed*|*error*) FAIL=1;; esac
  echo "$TAG: migrations=$MIG tests=[$OUT]"
done
rm -rf "$WORK"; exit $FAIL
