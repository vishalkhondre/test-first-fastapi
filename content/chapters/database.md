---
outcome: you’ll create the flags table, write a flag and check what survives when you replace the containers.
checkpoint: ch-database
previous: ch-containers
---

The shop wants to save a flag called `new-checkout`. You open `/health` and see `{"status":"ok"}`. Can Flagpost store the flag yet?

Let’s try to count the flags before we create the table. There’s a useful difference between getting zero and getting an error.

## Before you start

Allow about 45 minutes. You’ll need the [Docker and Git setup from chapter 4](containers.md#before-you-start), an internet connection and a Bash terminal. On Windows, use WSL 2. Run every command from the project folder after you switch into it.

If you finished chapter 4, open your project and run `docker compose down` to free the port. Skip the clone below. If you’re joining here, start in a folder that doesn’t contain a directory named `flagpost`.

```bash
git clone --origin course https://github.com/vishalkhondre/test-first-fastapi-project.git flagpost
cd flagpost
git switch -c learn-database refs/tags/ch-containers
```

Check your starting point.

```bash
git status --short
git diff --exit-code refs/tags/ch-containers HEAD -- . ':(exclude)README.md' ':(exclude)LICENSE'
git rev-parse --verify refs/tags/ch-database
```

The first two commands should be quiet. Keep any deliberate change to the host port. Review other differences before continuing. The last command should print a commit starting with `678f290`. If Git can’t find the tag, run `git fetch course --tags` and check again.

## Where we are

You have one service called `web`. You’ll add a second service called `db`. Both run on your computer. Compose gives them a private network where they can reach each other by name.

{{figure database | The health check stops at FastAPI. Follow the lower path to see where the table comes from.}}

## 1. Start Postgres

Compose normally uses the folder name to identify a project. Two copies named `flagpost` can share the same database even if you keep them in different directories. If you’ve used that name before, choose a fresh project name before starting. For example, run `export COMPOSE_PROJECT_NAME=flagpost_practice_05` in Bash. Use the same name whenever you reopen the terminal for this project.

Bring in the package list and its matching lockfile. This replaces the two chapter 4 files, so save any edits first.

```bash
git restore --source=refs/tags/ch-database -- pyproject.toml uv.lock
git diff -- pyproject.toml
mkdir -p db
```

Look for four additions. **SQLAlchemy** lets you describe a row as a Python object. **asyncpg** carries queries to Postgres. **Alembic** keeps a history of changes to the database structure. **pydantic-settings** reads configuration from the environment.

Create `db/init.sql`. We’ll use this separate database for tests in chapter 6.

{{file ch-database db/init.sql}}

Read “first created” in the comment as “when Postgres first sets up an empty data directory”. A replacement container can reuse an existing directory.

Replace `compose.yaml` with the following. Keep any change you made to the host port in chapter 4. To keep this practice API on your computer, use `"127.0.0.1:8000:8000"` in place of `"8000:8000"`. The example credentials are for this local exercise only.

{{file ch-database compose.yaml}}

Look at the end of `DATABASE_URL`. From inside `web`, `localhost` means the web container itself. The address `db:5432` reaches Postgres. You don’t need to install Postgres on your computer or publish its port.

On its first start with an empty data directory, the Postgres image creates `flagpost` from `POSTGRES_DB` and runs `init.sql` to create `flagpost_test`. Docker keeps the data directory in a named volume called `db-data` in Compose. Docker normally names it `<project>_db-data`. Replacing the container leaves those files in place. Editing the SQL file later won’t run it again.

```bash
docker compose config --quiet
docker compose up -d --build --wait
docker compose exec -T db psql -U postgres -d flagpost_test -Atc 'SELECT current_database();'
```

The first command checks the Compose file. The second rebuilds `web` with the new packages and waits for Postgres to accept connections. The last runs `psql`, the Postgres command-line client, inside `db`. You should see `flagpost_test`. The `-d` option picks the database. We’ll switch to `flagpost` now.

## 2. Ask for a count

Open [the health check](http://127.0.0.1:8000/health) in your browser. Change the port if you used another one. Wait for `{"status":"ok"}`.

:::predict
Postgres accepts connections and the web server answers. What will happen if you ask how many flags the shop has saved?
:::

```bash
docker compose exec -T db psql -U postgres -d flagpost -Atc 'SELECT count(*) FROM flags;'
```

{{output database/missing}}

That’s the failure we wanted. Here, *relation* means the table. It understood the query but couldn’t find `flags`. A connection error would tell us nothing about the table. **If you get a count, even zero, stop here.** The table already exists. Follow the instructions under [If it failed](#if-it-failed) to start with a fresh volume before you apply a migration.

## 3. Describe a flag in Python

Create `app/config.py`.

{{file ch-database app/config.py}}

Inside `web`, the environment variable `DATABASE_URL` overrides the default in `Settings`. The first call to `get_settings()` reads it. Later calls in the same process reuse the result. If you change the URL in Compose, run `docker compose up -d --wait` to pick up the change.

Create `app/db.py`.

{{file ch-database app/db.py}}

The engine manages connections. Creating it doesn’t prove a connection works. Each call to `SessionFactory()` gives you a session where you can group changes and decide whether to save them. Later, a route will get a session from `get_session()`. The `async with` block closes it when the caller finishes. Nothing here commits a change for you.

Create `app/models.py`.

{{file ch-database app/models.py}}

The shop uses `key` to look up a flag. Two rows with the same key would leave the shop guessing which answer to use. The unique index prevents that. The integer `id` identifies the row even if someone changes the key.

Look closely at `enabled` and `created_at`. When SQLAlchemy inserts a flag without an explicit value for `enabled`, it supplies `False`. Postgres supplies the creation time. You can see the difference in the next file.

Run the count again.

```bash
docker compose exec -T db psql -U postgres -d flagpost -Atc 'SELECT count(*) FROM flags;'
```

You should see the same missing table error. Saving a Python class hasn’t sent any SQL to Postgres.

## 4. Create the table

A **migration** is a saved change to a database. Everyone on the team runs the same change. Bring in the Alembic configuration and the template it uses for new migrations.

```bash
git restore --source=refs/tags/ch-database -- alembic.ini migrations/README migrations/env.py migrations/script.py.mako
```

Open `migrations/env.py`. Find `get_settings().database_url` and `target_metadata = Base.metadata`. The first tells Alembic where to connect. The second describes the tables Python knows about, including `flags`.

When you design your own table, you can ask Alembic to draft a migration with `docker compose exec -T web alembic revision --autogenerate -m "create flags"`. Skip that command here. It would give you a different revision ID. Use the shop’s saved revision so later chapters can refer to it.

```bash
git restore --source=refs/tags/ch-database -- migrations/versions/cf5c84ed4d84_create_flags.py
```

Read the file before you apply it.

{{file ch-database migrations/versions/cf5c84ed4d84_create_flags.py}}

In `upgrade()`, find the table and the unique index. Only `created_at` has an explicit `server_default` in the file. Postgres also generates `id` using a sequence for the integer primary key. If you write an insert by hand in SQL, you’ll need to supply `description` and `enabled` yourself. Look at `downgrade()` too. It drops the table and all its rows. Leave it alone.

```bash
docker compose exec -T web alembic upgrade head
docker compose exec -T web alembic current
docker compose exec -T web alembic check
docker compose exec -T db psql -U postgres -d flagpost -Atc 'SELECT count(*) FROM flags;'
```

`head` means the latest revision in this history. Alembic records the revision it applied in `alembic_version`. Look for `cf5c84ed4d84 (head)` in the current revision. The check compares the database with the model for changes Alembic can detect. It can miss differences, so keep reading each migration.

On a fresh database the count is now **0**. The table exists and has no rows. We’ve only migrated `flagpost`. The test database is still waiting for its tables.

## 5. Try a flag without keeping it

There’s no route to create a flag yet. Use a short Python program inside `web`. Paste the whole block, including the final `PY` on a line by itself. Use a fresh practice database for this exercise.

```bash
docker compose exec -T web python - <<'PY'
import asyncio
from app.db import SessionFactory, engine
from app.models import Flag

async def try_flag():
    async with SessionFactory() as session:
        flag = Flag(key="new-checkout")
        session.add(flag)
        await session.flush()
        print(flag.key, flag.enabled, repr(flag.description), flag.created_at is not None)
        assert (flag.enabled, flag.description) == (False, "")
        assert flag.created_at is not None
        await session.rollback()
    await engine.dispose()

asyncio.run(try_flag())
PY
```

Look for `new-checkout False '' True`. The last value means Postgres supplied a creation time. `flush()` sends the insert to Postgres while the transaction is still open. `rollback()` cancels it. The next flag may still get a higher ID because Postgres can use up a number even when you roll back.

## Try it

Remove the containers and start them again. Leave off `-v`. That option would remove the project’s named volume and its data.

```bash
docker compose down
docker compose up -d --wait
docker compose exec -T web alembic current
docker compose exec -T db psql -U postgres -d flagpost -Atc 'SELECT count(*) FROM flags;'
docker compose exec -T web pytest
```

You should still see `cf5c84ed4d84 (head)`, a count of `0` and one passing test. The table and Alembic’s revision record survived in the volume. The migration script lives in your project. The flag disappeared because we rolled back the insert. The test still checks only the health response.

## If it failed

- **The browser says the connection was reset.** Give Uvicorn a few seconds and refresh. Compose can report `web` running before it answers requests. If it keeps failing, check `docker compose logs web`.
- **Postgres won’t start.** Check `docker compose logs db` and make sure `db/init.sql` is a file. If `flagpost_test` is missing or the count already works in step 2, you may be reusing an old volume. Stop the stack with `docker compose down`. In the same terminal, run `export COMPOSE_PROJECT_NAME=flagpost_practice_05` using a name you’ve never used. Repeat step 1 from the Compose commands. Keep that name in later sessions to find the same data.
- **Alembic can’t find a revision.** Check `git status --short` and the files in `migrations/versions`. Confirm you’re using the right project and volume before applying another migration.
- **The key already exists.** The practice database already has a flag with that name. Choose a different key in the Python example. The row count should return to its previous value.

## Checkpoint

Review the files before committing. If you have other work in these folders, stage only the chapter files.

```bash
git add pyproject.toml uv.lock compose.yaml db/init.sql app/config.py app/db.py app/models.py alembic.ini migrations
git diff --cached --stat
```

Expect twelve changed files. Then run the following.

```bash
git commit -m "Create the flags table with Alembic"
git diff --exit-code refs/tags/ch-database HEAD -- . ':(exclude)README.md' ':(exclude)LICENSE'
git status --short
docker compose down
```

The comparison should be quiet apart from any deliberate port change. Your working tree should be clean. The database stays in the volume.

### Start again from the checkpoint

If your files differ and you want a working copy, keep your work and run `docker compose down` from the project folder. From its parent directory, choose an unused folder and Compose project name.

```bash
git clone --origin course https://github.com/vishalkhondre/test-first-fastapi-project.git flagpost-db-recovery
cd flagpost-db-recovery
git switch -c learn-recovery refs/tags/ch-database
```

Set the web port mapping in this fresh copy to `"127.0.0.1:8000:8000"`. If you previously changed the host port, use that port in the middle.

```bash
export COMPOSE_PROJECT_NAME="flagpost_db_recovery_$(date +%s)_$$"
echo "$COMPOSE_PROJECT_NAME"
docker compose up -d --build --wait
docker compose exec -T web alembic upgrade head
docker compose exec -T web pytest
```

Expect one passing test. Repeat the count from step 2 to check the table, then run `docker compose down`.

## Check yourself

<!-- course-check -->
### Can a passing health test tell you the migration ran?

No. The handler returns a fixed response. Query the table and check the current revision.

### Why did we need both a model and a migration?

The model tells Python how to work with a row. The migration tells Postgres how to change the database so it can store those rows.

### What happens if you run the upgrade again?

Alembic sees that the database is already at the latest revision and skips the migration. It won’t recreate a table that someone dropped by hand.
<!-- /course-check -->

## Further reading

See [how SQLAlchemy supplies defaults](https://docs.sqlalchemy.org/en/20/core/defaults.html), [what Alembic can detect](https://alembic.sqlalchemy.org/en/latest/autogenerate.html) and [how Docker stores volumes](https://docs.docker.com/engine/storage/volumes/).

## Next

What happens if a test creates `new-checkout` and the next test expects an empty table? In [chapter 6](test-setup.md) you’ll give tests their own database and keep one test’s changes out of the next.
