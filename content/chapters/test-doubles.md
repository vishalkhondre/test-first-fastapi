---
outcome: you’ll test a timeout without starting Postgres, then break the query to see what those tests miss.
checkpoint: ch-test-doubles
previous: ch-percentage-rollout
---

The checkout asks whether to show the new payment form. Flagpost waits for a database connection. None becomes available in time.

Should Flagpost say the flag is off?

The checkout might decide to show the old form either way. But imagine you’re trying to fix the problem. If you see `flag_not_found`, you’ll probably check the spelling of the key. You could spend all morning looking at a perfectly good key.

## Before you start

Allow about 35 minutes. You’ll need Git, Bash and [Docker Compose](containers.md#before-you-start). On Windows, use WSL 2. If you finished [chapter 14](percentage-rollout.md), open your project folder and skip the clone. Otherwise start somewhere without a `flagpost` folder.

```bash
git clone --origin course https://github.com/vishalkhondre/test-first-fastapi-project.git flagpost
cd flagpost
git switch -c learn-doubles refs/tags/ch-percentage-rollout
```

Check that your work is saved and your files match chapter 14.

```bash
git fetch course --tags
git status --short
git diff --exit-code refs/tags/ch-percentage-rollout HEAD -- . ':(exclude)README.md' ':(exclude)LICENSE'
git rev-parse --verify refs/tags/ch-test-doubles
```

The status and diff should be empty apart from any deliberate port change. Review anything else before you continue. The final command should print a commit starting with `0535ebb`.

Keep one terminal open. Pick a fresh Compose project so we can tell whether a test needs the database. Build just the web image.

If you cloned the checkpoint for this chapter, change the web port mapping in `compose.yaml` from `"8000:8000"` to `"127.0.0.1:8000:8000"` before starting the services. This keeps the practice API on your computer. A local port edit can appear in Git status or checkpoint comparisons.

```bash
export COMPOSE_PROJECT_NAME="flagpost_15_$(date +%s)_$$"
echo "$COMPOSE_PROJECT_NAME"
docker compose build web
```

## Where we are

Open `evaluate_flag` in `app/api/flags.py`. The line that starts with `flag = await session.scalar` asks for one flag. A successful lookup can give us a row or `None`. Both are useful answers. If SQLAlchemy raises its timeout exception, we still don’t know whether the key exists.

Here’s the behaviour we want for a flag with no group restriction and a 100% rollout.

{{figure doubles | Read across each row. Only the first two lookups give Flagpost enough information to make a decision.}}

We could keep every database connection busy and wait for another request to time out. That would make the test depend on timing. Instead, we’ll choose exactly what happens when the route awaits `scalar`. A **test double** is a stand-in for something your code uses. Here it takes the place of the database session.

## 1. Give the route a session you control

Look at `tests/conftest.py`. The usual `client` fixture asks for `session`, which connects to Postgres and resets the test tables. Even if we replaced the session inside the test, that setup would already have run.

Create `tests/test_doubles.py`. Start with these imports, a fixture and a helper that sends one request.

{{excerpt ch-test-doubles tests/test_doubles.py 1-26}}

`pytestmark` applies the AnyIO marker to every test in this file so pytest can run our async tests. `ASGITransport` sends the request straight to the FastAPI app in the same process. We still exercise the route and its response model. We don’t need a running web server.

FastAPI uses `get_session` to supply the route’s session. We put that same function in the override dictionary as the key. The value is a function FastAPI can call to get our double. The fixture returns the same object to the test, so the test can tell it how to answer.

`monkeypatch` puts the dictionary entry back the way it was when the test ends, even if an assertion fails. Without that cleanup a later test could pick up our pretend session.

`spec=AsyncSession` gives the double the names of real session methods. Try spelling `scalar` as `scalra` and you’ll get an `AttributeError`. It still has no idea what a SQL query means.

## 2. Start with two answers you already know

Write two async tests in the same file. Leave two blank lines between top-level functions throughout this file. If you use the examples below, keep only one copy of each test. Give each a `lookup_session` argument and call `await request_decision()` after setting up the answer.

- Set `lookup_session.scalar.return_value = None`. Expect 200, the requested key, `enabled` set to false and the reason `flag_not_found`.
- Return a `Flag` for `new-checkout` with `enabled=True`, `target_group=None` and `rollout=100`. Expect 200, true and `flag_enabled`. Set the percentage yourself because this object never goes through a database insert.

{{solution ch-test-doubles tests/test_doubles.py 29-51 | Compare the two tests below the helper}}

Run only this file. The one-off container uses your working files. The `--no-deps` option keeps Compose from starting the database.

```bash
docker compose run --rm --no-deps web pytest -q tests/test_doubles.py
docker compose ps -q db
```

Expect two passes and no database container ID. Here the double acts as a **stub**. We give it an answer in advance and check what the API does with it.

## 3. Make the lookup time out

Add a test that sets `lookup_session.scalar.side_effect` to `SQLAlchemyTimeoutError("pool busy")`. Now awaiting the call raises that exception. Expect HTTP 503 with `{"detail": "Flag lookup timed out"}`. Keep the internal error out of the response. For this endpoint we’ll make one lookup attempt per request. Check that with `assert_awaited_once()`.

That last assertion gives the double a second job. We’re using it as a **mock** to check how the route used it. If a second attempt would be fine, there’d be little reason to pin the count down.

Add one more test. Raise an unrelated `RuntimeError` and use `pytest.raises` to check it still reaches the test. This will catch a fix that treats every programming mistake as a temporary database problem.

{{solution ch-test-doubles tests/test_doubles.py 54-68 | Compare the two exception tests}}

:::predict
Will you see an HTTP response with the wrong status, or will the request itself raise an exception?
:::

```bash
docker compose run --rm --no-deps web pytest -q tests/test_doubles.py
```

{{output test-doubles/red}}

The in-process transport passes unhandled application exceptions back to the test by default. The request raises before the first status assertion runs. Over HTTP, a client would normally see a 500 response for an unhandled error.

## 4. Handle the timeout where it happens

In `app/api/flags.py`, add `from sqlalchemy.exc import TimeoutError as SQLAlchemyTimeoutError` below the `IntegrityError` import. The alias helps distinguish it from Python’s built-in `TimeoutError`.

In `evaluate_flag`, wrap just the lookup in `try` and `except SQLAlchemyTimeoutError`. Raise `HTTPException` with status 503 and the detail `Flag lookup timed out`. Leave the decision function alone. Passing `None` to it would turn a failed lookup into a claim that the flag was missing.

{{solution ch-test-doubles app/api/flags.py 72-94 | Compare the evaluation route}}

```bash
docker compose run --rm --no-deps web pytest -q tests/test_doubles.py
docker compose ps -q db
```

All four tests should pass with no database container running. We’ve tested how the route handles this specific SQLAlchemy exception. A dropped connection or a driver timeout could raise something else.

## Try it

Let’s find a bug these four tests can’t see. Free up the web port if an earlier project is still using it. Start the practice services. The full suite resets tables in the local `flagpost_test` database.

```bash
docker compose up -d --build --wait
docker compose exec -T web alembic upgrade head
docker compose exec -T web sh check.sh
```

Expect 64 passes. Now change just the comparison **inside evaluate_flag** from `Flag.key == key` to `Flag.key == "wrong-key"`. Save the file. Leave the other routes alone.

:::predict
The request still asks for `new-checkout`. Which test will notice that we looked up a different key?
:::

```bash
docker compose run --rm --no-deps web pytest -q tests/test_doubles.py
docker compose exec -T web pytest -q tests/test_flags_api.py::test_evaluate_reports_an_enabled_flag_as_on
```

{{output test-doubles/broken}}

The stub hands back the row we gave it for any query. Even the mock’s count is correct. The existing API test writes `new-checkout` into Postgres, then asks for a decision. Looking up `wrong-key` finds no row. Both responses have status 200, so checking the body is what catches the bug.

Would a **fake** help? Imagine a small store with `save(flag)` and `get(key)` methods backed by a Python dictionary. Save one key and ask for another, and it really does return nothing. That’s a working implementation with simpler storage. It could test a sequence of saves and reads if our route used that interface. Here we’d have to interpret a SQLAlchemy query to make the fake work. We already have Postgres for that.

Change `Flag.key == "wrong-key"` back to `Flag.key == key`. Save and run the full check again.

```bash
docker compose exec -T web sh check.sh
```

## If it failed

- **The isolated tests try to connect to db.** Check the test arguments. Asking for `client` or `session` starts the database fixture. Use only `lookup_session` and call the helper.
- **The timeout test returns 200.** Check for an `except` block that assigns `None`. Raise the HTTP exception there instead.
- **The last test says DID NOT RAISE.** Look for `except Exception`. Catch only `SQLAlchemyTimeoutError`.
- **The broken query still passes the database test.** Check that you edited the lookup inside `evaluate_flag` and saved the file. Run `git diff -- app/api/flags.py` to see the actual change.

## Checkpoint

Expect 64 tests to pass again. Stage the two files and compare them with the checkpoint before committing.

```bash
git add app/api/flags.py tests/test_doubles.py
git diff --cached refs/tags/ch-test-doubles -- app/api/flags.py tests/test_doubles.py
git diff --cached --stat
```

The first diff is empty for the worked solution. Check that the summary shows only the two files above and that the temporary key is gone.

```bash
git commit -m "Return 503 when the evaluation lookup times out"
git status --short
docker compose down
```

## Check yourself

<!-- course-check -->
### Why do we need a separate request helper?

The usual client fixture sets up a real database session before the test runs. The helper can send the same request without that setup.

### Could we replace the Postgres test with a check that scalar ran once?

No. The broken query ran exactly once too. We need to check which row the query finds.

### If the checkout shows the old form after a 503, who made that choice?

The checkout did. Flagpost couldn’t make a decision. A 503 lets the caller choose a fallback and report the failed lookup separately.
<!-- /course-check -->

## Next

The checkout has its answer. Can we record the decision without making the customer wait for another database write? In [chapter 16](evaluation-log.md) you’ll add an evaluation log.
