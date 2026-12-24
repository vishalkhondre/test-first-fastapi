---
outcome: you’ll make the health check query Postgres and prove that running a test clears only the practice table.
checkpoint: ch-test-setup
previous: ch-database
---

Imagine you’ve spent ten minutes setting up flags for a demo. You run the tests one last time. When you open the app again, all your flags are gone.

How do you give each test an empty table and still keep your demo data? We’ll use two databases. Then we’ll put a row in each and see what happens when pytest runs again.

## Before you start

Allow about 40 minutes. Use Bash, Git and [Docker Compose from chapter 4](containers.md#before-you-start). Windows users can follow along in WSL 2.

If you finished chapter 5, open your project folder and run `docker compose down` using the project name you used there. Skip the clone. If you’re joining here, start in a directory where `flagpost` doesn’t exist.

```bash
git clone --origin course https://github.com/vishalkhondre/test-first-fastapi-project.git flagpost
cd flagpost
git switch -c learn-test-setup refs/tags/ch-database
```

Check your files and confirm you have the next checkpoint.

```bash
git status --short
git diff --exit-code refs/tags/ch-database HEAD -- . ':(exclude)README.md' ':(exclude)LICENSE'
git rev-parse --verify refs/tags/ch-test-setup
```

Expect no changes apart from any deliberate host port edit. If other files differ, check them before continuing. The last command should print a commit starting with `8e749c7`. If the tag is missing, run `git fetch course --tags`.

**Use a fresh Compose project for this exercise.** The fixture you’ll write drops and recreates tables. Use the chapter 5 Compose file with its own local Postgres container. Never point this exercise at a shared database or one with data you need.

Use the time and your shell’s process ID to pick a new name. Save the name the terminal prints. Keep this terminal open so Bash remembers it. Your chapter 5 volume will stay where it is.

If you cloned the checkpoint for this chapter, change the web port mapping in `compose.yaml` from `"8000:8000"` to `"127.0.0.1:8000:8000"` before starting the services. This keeps the practice API on your computer. A local port edit can appear in Git status or checkpoint comparisons.

```bash
export COMPOSE_PROJECT_NAME="flagpost_06_$(date +%s)_$$"
echo "$COMPOSE_PROJECT_NAME"
docker compose up -d --build --wait
docker compose exec -T web alembic upgrade head
docker compose exec -T web pytest
```

You should see one passing test. That’s the old test. We ran the migration again because the new project has a fresh volume.

## Where we are

In chapter 5, the health check said `ok` before we even had a table. Let’s give it a more useful job. Before it reports `"database": "ok"`, it must ask Postgres to run `SELECT 1`. You can run that query on an empty database. It tells you whether Postgres can answer a simple query. It says nothing about whether the `flags` table exists.

{{figure fixtures | Follow the database name on the right. Both requests will run the same Python function.}}

## 1. Give the test its own session

A **fixture** is a function pytest calls to prepare something a test needs. You ask for it by naming it in the test’s parameters. Our test will ask for `client`. The client will ask for `session`. That means pytest has to prepare the database session first.

Create `tests/conftest.py`. Pytest looks in this file for fixtures available to tests in this directory and below it. You don’t have to import them in each test file.

{{file ch-test-setup tests/conftest.py}}

Start with the two lines containing `drop_all` and `create_all`. Before each test that asks for this session, SQLAlchemy drops the tables it knows about and creates them again from the models. Right now that means `flags`. It doesn’t run our Alembic migration. A passing test here can’t tell you whether the migration works.

Read the rest in the order pytest uses it.

1. `anyio_backend` selects asyncio so the test and the Postgres driver use the same async framework.
2. `session` opens an engine for `TEST_DATABASE_URL`. `NullPool` means the engine won’t keep returned connections for reuse. `run_sync` lets the table setup functions work with the async connection.
3. At `yield session`, the fixture pauses. The client fixture now has a session it can give to FastAPI.
4. `app.dependency_overrides` tells FastAPI to call `use_test_session` whenever a route asks for `get_session`. The dictionary key is the original function itself. Don’t add parentheses.
5. `ASGITransport` passes the request straight to the app in the pytest process. The address `http://test` gives the client a base for paths such as `/health`. It never has to find a server called `test`.

After the test, pytest resumes the fixtures in reverse order. The client closes, the override is cleared, the session closes and the engine is disposed of. The next test that needs the session gets a fresh table. Run these tests one at a time. Two tests resetting the same table at once could interfere with each other.

## 2. Ask for the new response

Replace `tests/test_health.py`.

{{file ch-test-setup tests/test_health.py}}

`pytestmark` applies the AnyIO marker to the module so pytest can run the async test with the plugin. `await` lets the test wait for the response before checking it.

:::predict
The route still returns `{"status":"ok"}`. Which assertion will fail? Will you see an HTTP error?
:::

Before running the new test, paste this Bash function into the same terminal. It checks both database addresses inside `web` every time you use it. If either address differs from the course setup, it stops before pytest runs. This check belongs to your shell. A plain `pytest` command or an editor’s test button bypasses it. The checkpoint itself has no such check. Even a matching address can point to old data, which is why we started a fresh project.

```bash
check_health() {
  docker compose exec -T web python - <<'PY'
import os
import sys

base = "postgresql+asyncpg://postgres:postgres@db:5432/"
if os.getenv("DATABASE_URL") != base + "flagpost":
    sys.exit("Stop and check DATABASE_URL")
if os.getenv("TEST_DATABASE_URL") != base + "flagpost_test":
    sys.exit("Stop and check TEST_DATABASE_URL")
os.execvp("pytest", ["pytest", "-q"])
PY
}
check_health
```

{{output test-setup/red last=10}}

The status code passed. The second assertion shows the missing field. If you see a connection error or a missing fixture, fix that first. You want to see the response from the old route before you change it.

## 3. Check which session runs the query

What if someone just adds the word `ok` to the response? The first test would pass. Append this temporary test to `tests/test_health.py`, leaving two blank lines above it.

```python
async def test_health_queries_test_session(client, session):
    from unittest.mock import AsyncMock, patch

    query = AsyncMock(wraps=session.execute)
    with patch.object(session, "execute", query):
        await client.get("/health")
    query.assert_awaited_once()
    assert str(query.await_args.args[0]) == "SELECT 1"
```

Both the test and the client ask pytest for `session`. Pytest gives them the same object for this test. The wrapper records calls and lets the real query run. When the `with` block ends, Python puts the original method back.

Run `check_health` again. Expect two failures. The new one says the method was awaited zero times. Even a successful query on a different session would leave this counter at zero.

## 4. Make the route use the session

Replace `app/db.py`. Compare the last line with the key in `app.dependency_overrides`.

{{file ch-test-setup app/db.py}}

`SessionDep` is a short name for two pieces of information. The value is an `AsyncSession`, and FastAPI should call `get_session` to supply it. The test replaces that provider. A browser request still uses the original one.

Now replace `app/main.py`.

{{file ch-test-setup app/main.py}}

`text()` tells SQLAlchemy that the string is SQL. If the query raises an exception, the function never reaches the return statement. We haven’t added a custom error response for an outage.

```bash
check_health
```

Expect `2 passed`. The extra test checks the exact SQL, so even an equivalent query would break it. The saved checkpoint keeps only the response test. Remove the temporary function and its extra blank lines. Run `check_health` again and expect `1 passed`.

Now open [the running health check](http://127.0.0.1:8000/health), adjusting the port if needed. After Uvicorn reloads, you should see `{"status":"ok","database":"ok"}`.

We’ve checked which session ran the query. Now let’s see what happens to rows left by an earlier test.

## Try it

Run these commands only in the fresh practice project. Add one row to each database. We’ll leave the development row in this disposable project. The first count should be `1`.

```bash
docker compose exec -T db psql -U postgres -d flagpost -c "INSERT INTO flags (key,description,enabled) VALUES ('keep-me','',false);"
docker compose exec -T db psql -U postgres -d flagpost_test -c "INSERT INTO flags (key,description,enabled) VALUES ('practice-only','',false);"
docker compose exec -T db psql -U postgres -d flagpost_test -Atc 'SELECT count(*) FROM flags;'
```

:::predict
The health route only runs `SELECT 1`. Which row will still be there after the test?
:::

```bash
check_health
docker compose exec -T db psql -U postgres -d flagpost_test -Atc 'SELECT count(*) FROM flags;'
```

Check the development database too.

```bash
docker compose exec -T db psql -U postgres -d flagpost -Atc 'SELECT key FROM flags;'
```

Expect zero rows in `flagpost_test` and a development key of `keep-me`. The fixture removed the test row before the request reached the route. It would have done the same thing even if the assertion failed.

## If it failed

- **Bash can’t find check_health.** If you opened a new terminal, set the same Compose project name again and paste the whole function from step 2.
- **The address check stops the test.** Compare the two environment entries in `compose.yaml` with [chapter 5](database.md#1-start-postgres). Check that `db` is the local Postgres service. Recreate the containers with `docker compose up -d --wait` after correcting the file.
- **The fixture can’t connect to flagpost_test.** Run `docker compose logs db`. The initialization script runs only on an empty data directory. Check the project name and `db/init.sql` before starting a fresh practice project.
- **Pytest can’t find client.** Check the spelling and location of `tests/conftest.py`. The file belongs beside `test_health.py`.
- **The browser still shows the old response.** Check `docker compose logs web` for an import error. Save both application files and refresh. Pytest imports the files afresh, while the browser depends on Uvicorn reloading them.

## Checkpoint

```bash
git add app/db.py app/main.py tests/conftest.py tests/test_health.py
git diff --cached --stat
```

Expect four changed files. If that’s what you see, commit them.

```bash
git commit -m "Check Postgres from the health route using a separate test session"
git diff --exit-code refs/tags/ch-test-setup HEAD -- . ':(exclude)README.md' ':(exclude)LICENSE'
git status --short
docker compose down
```

Expect a clean working tree. The comparison may show your local port change. Keep the practice project name for chapter 7.

## Check yourself

<!-- course-check -->
### Why can this test run without a server listening on port 8000?

The client calls FastAPI directly. It still needs the Postgres container because the session makes a real database connection.

### What would happen if you removed the override?

The fixture would still reset the test table. The route would use the ordinary development database. Both databases can answer `SELECT 1`, so the response test could still pass. The temporary test would catch the missing call on the test session.

### Would a missing migration make the test fail?

It could pass. The fixture builds tables from the current Python models, and the query doesn’t read a table. Check the migration separately on a fresh database.
<!-- /course-check -->

## Further reading

See [pytest’s guide to fixtures](https://docs.pytest.org/en/stable/how-to/fixtures.html) and [FastAPI’s examples of replacing dependencies in tests](https://fastapi.tiangolo.com/advanced/testing-dependencies/).

## Next

In [chapter 7](create-and-read-flags.md) you’ll send a request to create `new-checkout`, then read it back. That’s when it matters whether another test has already used the same key.
