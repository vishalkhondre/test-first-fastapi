---
outcome: you’ll save a flag decision after sending the response and prove which happened first.
checkpoint: ch-evaluation-log
previous: ch-test-doubles
---

“Was the new checkout on this morning?”

You look up the flag. It’s gone. Someone deleted it at lunchtime.

Until now, Flagpost could tell you what it would do if you asked right now. To answer a question about this morning, we need to keep a record of the answers it actually gave.

## Before you start

Allow about 45 minutes. Use Git, Bash, curl and [Docker Compose](containers.md#before-you-start). On Windows, use WSL 2. If you finished [chapter 15](test-doubles.md), open your project folder and skip the clone. Otherwise start somewhere without a `flagpost` folder.

```bash
git clone --origin course https://github.com/vishalkhondre/test-first-fastapi-project.git flagpost
cd flagpost
git switch -c learn-history refs/tags/ch-test-doubles
```

```bash
git fetch course --tags
git status --short
git diff --exit-code refs/tags/ch-test-doubles HEAD -- . ':(exclude)README.md' ':(exclude)LICENSE'
git rev-parse --verify refs/tags/ch-evaluation-log
```

Review unexpected changes before continuing. The status and diff should be empty apart from a deliberate port change. The last command should print a commit starting with `871873d`.

Free port 8000 if an earlier project still uses it. Keep this terminal open. We’ll use a fresh local practice database and run tests that reset the tables in `flagpost_test`.

If you cloned the checkpoint for this chapter, change the web port mapping in `compose.yaml` from `"8000:8000"` to `"127.0.0.1:8000:8000"` before starting the services. This keeps the practice API on your computer. A local port edit can appear in Git status or checkpoint comparisons.

```bash
export COMPOSE_PROJECT_NAME="flagpost_16_$(date +%s)_$$"
echo "$COMPOSE_PROJECT_NAME"
docker compose up -d --build --wait
docker compose exec -T web alembic upgrade head
```

## Where we are

The route reads a flag, calls `evaluate` and returns a decision. We could insert a row right before returning. That would make every checkout wait for a second database operation.

FastAPI gives us a way to put that write after the response. A **background task** runs in the same application process. We tell FastAPI what to call and give it the values it will need.

{{figure history | The app sends the answer before the log write starts. The customer’s browser may still be receiving it.}}

There’s a price for doing it this way. If the process stops between those last two steps, the decision never reaches the log. We’ll use the log to help investigate behaviour. We couldn’t use it to bill a customer for every request.

## 1. Decide what to keep

Imagine two requests for `checkout`. The first finds an enabled flag. Then someone deletes it. The next request finds nothing.

We want two rows. The first keeps `checkout`, true and `flag_enabled`. The second keeps a null key, false and `flag_not_found`. Anyone can type an arbitrary key into a URL. We’ll only save keys we recognise. We can count misses, but we won’t know which missing key someone asked for.

A lookup timeout returns 503. There’s no decision to save. We’ll also leave user IDs and groups out of this table. We can answer “Did Flagpost ever return on for checkout?” A row can’t tell us who saw the form or whether the browser displayed it.

Append this class to `app/models.py` after two blank lines. The imports are already there.

{{excerpt ch-evaluation-log app/models.py 28-37}}

Notice the missing foreign key. A foreign key would require us to decide what happens to old rows when we delete the flag. We want the key to stay exactly as it was. If someone later reuses it, this log won’t distinguish the two flags. `recorded_at` comes from the database when we write the record. It’s an approximate time for the decision.

Create `migrations/versions/b450ead71c02_add_evaluations.py` with this migration. It follows the rollout migration. The downgrade drops the history table and all its rows.

{{file ch-evaluation-log migrations/versions/b450ead71c02_add_evaluations.py}}

```bash
docker compose exec -T web alembic upgrade head
docker compose exec -T web alembic check
```

Expect the upgrade to reach `b450ead71c02` and the check to find no new operations. The tests create their own tables from the models. They could pass even if we forgot the migration.

## 2. Keep the test writes in the test database

In `tests/conftest.py`, the `client` fixture replaces `get_session` for requests. The background task will open its own session. It will never ask FastAPI for `get_session`. Without another change, a test could write into your development database.

Add `from app import db` above `from app.db import get_session`. Replace the `session` fixture, including its decorator. Keep the existing URL check and the other fixtures.

{{excerpt ch-evaluation-log tests/conftest.py 32-43}}

The factory is a function-like object that creates sessions. Both the request and the writer will use the same test database through separate sessions. After the test, `monkeypatch` restores the original factory.

## 3. Write the history test first

Create `tests/test_history.py`. Write an async test that creates an enabled flag, evaluates it, deletes it and evaluates the same key again. Check both responses succeeded. Ask the database for every log row in ID order and compare the three values in each row with the ones you chose in step 1.

{{solution ch-evaluation-log tests/test_history.py 1-23 | Compare the first test and imports}}

```bash
docker compose exec -T web pytest -q tests/test_history.py
```

{{output evaluation-log/red}}

The API calls succeeded. The empty list tells us the table exists and the route hasn’t written anything yet.

## 4. Give the writer its own transaction

Create `app/history.py`. Write an async function called `record_evaluation` that takes a key or `None`, a Boolean and a reason. Open a session with `async with db.SessionFactory() as session`. Add one `Evaluation` and commit it. If SQLAlchemy raises `SQLAlchemyError`, log the warning `Could not record evaluation`.

{{solution ch-evaluation-log app/history.py | Compare the writer}}

Use `db.SessionFactory` here. Importing the factory directly would keep a reference to the original object even after the test replaces it on `db`.

The session belongs to this task. It closes when the block ends. We pass plain values so the task never has to read a model attached to the request’s session. The request may still be holding a connection when the writer asks for another. If every connection is busy, writers can time out and lose records. Our test fixture uses `NullPool`, which opens a fresh connection each time. It won’t show you what happens when the app runs out of pooled connections.

## 5. Schedule the write and protect the isolated tests

In `app/api/flags.py`, add `BackgroundTasks` to the FastAPI imports and `from app.history import record_evaluation` below the evaluation import. Give `evaluate_flag` a `background_tasks: BackgroundTasks` parameter before the optional arguments. FastAPI supplies that object.

After `evaluate` returns, call `background_tasks.add_task` with the function followed by the three values. Pass `record_evaluation` without parentheses. Calling it yourself with `await` would put the write back in the customer’s path.

{{solution ch-evaluation-log app/api/flags.py 73-105 | Compare the evaluation route}}

Before running the suite, open `tests/test_doubles.py`. Chapter 15 replaced the lookup session. The writer would still try to connect. Import `flags` from `app.api` and replace `flags.record_evaluation` with an `AsyncMock` in `lookup_session`. In the timeout test, check that the writer was never called.

:::predict
If a test sees the right row after `await client.get(...)`, does that prove the response went out first?
:::

No. Our in-process client waits for the app to finish, including its background work. A write before the response would leave exactly the same row. To check the order, add one test at the bottom of the file.

The app communicates with its server through messages. The interface is called ASGI. In the example below, `forward` passes each message along. When the final body has been sent, it records `"body"`. The mock records `"write"` when it runs. Read `test_write_follows_final_body` first, then compare the rest of the file.

{{solution ch-evaluation-log tests/test_doubles.py | Compare the complete isolated test file, including the order check}}

```bash
docker compose run --rm --no-deps web pytest -q tests/test_doubles.py
docker compose exec -T web pytest -q tests/test_history.py
```

Expect five isolated tests and one history test to pass. The first command leaves any running database alone. The mock lets us observe the write without making a connection. The second command checks a real commit to Postgres.

## 6. Make the write fail

Check that you have `from app import db` and `from sqlalchemy.exc import SQLAlchemyError` at the top of the test file. Append a second test to `tests/test_history.py` after two blank lines. The client already has a working request session. Replace `db.SessionFactory` with a function that raises `SQLAlchemyError` when the writer tries to open its session. Check the response and use pytest’s `caplog` fixture to look for the warning.

{{solution ch-evaluation-log tests/test_history.py 26-35 | Compare the failed-write test}}

```bash
docker compose exec -T web sh check.sh
docker compose exec -T db psql -U postgres -d flagpost -c 'SELECT count(*) FROM evaluations;'
```

Expect 67 passes and zero rows in the fresh development database. The warning tells us a record was lost. Nothing retries the write.

## Try it

Restart the server to pick up the new files. Change the port in `base` if needed. Wait for the health check to report `ok` before continuing.

```bash
docker compose restart web
base=http://localhost:8000
curl --retry 12 --retry-delay 1 --retry-all-errors -fsS "$base/health"
url="$base/flags"
```

Create a practice flag. Check the HTTP status at the end of the output.

```bash
curl -sS -w '\nHTTP %{http_code}\n' -H 'Content-Type: application/json' -d '{"key":"checkout","enabled":true}' "$url"
```

Continue only if you see `HTTP 201`. If you see 409, the flag already exists. Stop here so you don’t delete someone else’s flag. Check that you started a fresh practice project.

```bash
curl -fsS "$url/checkout/evaluation?user_id=alice"
```

Check the first decision says `flag_enabled`. Now delete the practice flag you just created and ask again.

```bash
curl -fsS -X DELETE "$url/checkout"
curl -fsS "$url/checkout/evaluation"
```

The second response should say `flag_not_found`. Check the rows from a separate database connection. If you catch the writer still working, repeat just this query.

```bash
docker compose exec -T db psql -U postgres -d flagpost -At -c 'select flag_key,enabled,reason from evaluations order by reason'
```

{{output evaluation-log/rows}}

The empty field before the first bar in the second row is SQL null. We sorted by reason so the display doesn’t depend on which write finished first. The first row survived deletion. Calling the evaluation URL again adds another row, so a count of rows won’t tell you how many distinct people used the checkout.

## If it failed

- **The table doesn’t exist.** Run `docker compose exec -T web alembic current`. Check for `b450ead71c02` in the same Compose project you started above.
- **The test sees no rows after the fix.** Check for `await session.commit()` and confirm the writer looks up the factory on `db`. If test rows appeared in `flagpost`, fix the fixture before continuing.
- **The order is write, then body.** Look for a direct call to the writer. Give `add_task` the function and its arguments separately.
- **The live request works but the log stays empty.** Run `docker compose logs --tail=50 web` and look for the warning. A successful response only confirms the decision.

## Checkpoint

```bash
git add app/models.py app/history.py app/api/flags.py tests/conftest.py tests/test_history.py tests/test_doubles.py migrations/versions/b450ead71c02_add_evaluations.py
git diff --cached --stat
git diff --cached refs/tags/ch-evaluation-log -- app tests migrations
```

Expect seven changed files and an empty second diff for the worked solution. Review any differences before committing.

```bash
git commit -m "Record evaluation decisions after sending the response"
git status --short
docker compose down
```

## Check yourself

<!-- course-check -->
### Can an empty log prove nobody asked about a flag?

No. The process could stop before the write or the database could reject it. Unknown keys are also left out of the key column.

### Why keep the order test if we already check the database?

The database can show what was saved. The order test catches a write that makes the response wait.

### What would you change if losing a row were unacceptable?

Save the event durably before acknowledging success. If another worker processes it later, plan for retries and make sure processing the same event twice is safe.
<!-- /course-check -->

## Next

We’ve added a migration, a writer and three tests. In [chapter 17](faster-pipeline.md) you’ll look at what the pipeline rebuilds each time you change a Python file and which steps Docker can reuse.
