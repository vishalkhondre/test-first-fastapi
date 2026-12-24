---
outcome: you’ll give the shop a checkout decision, explain why the flag is off and catch a bug that slips past 16 tests.
checkpoint: ch-evaluate-a-flag
previous: ch-create-and-read-flags
---

Remember `new-chekout` from [chapter 1](what-we-build.md)? The shop left out a letter. Customers still saw the old checkout, just as they would if the team had switched the flag off.

The screen looked right. The team needed to know why. Let’s build the answer they were missing.

## Before you start

Allow about 35 minutes. Use Bash, Git, curl and [Docker Compose](containers.md#before-you-start). On Windows, use WSL 2. If you finished [chapter 7](create-and-read-flags.md), open your project folder, stop the previous stack with `docker compose down` under its original project name and skip the clone. Otherwise start where there’s no `flagpost` folder.

```bash
git clone --origin course https://github.com/vishalkhondre/test-first-fastapi-project.git flagpost
cd flagpost
git switch -c learn-evaluate-a-flag refs/tags/ch-create-and-read-flags
```

Check your starting point. The first two commands should be quiet apart from any host port change. The last should print a commit ID. If Git can’t find the tags, run `git fetch course --tags`. Resolve any unexpected differences before continuing.

```bash
git status --short
git diff --exit-code refs/tags/ch-create-and-read-flags HEAD -- . ':(exclude)README.md' ':(exclude)LICENSE'
git rev-parse --verify refs/tags/ch-evaluate-a-flag
```

**Use the local Compose file from the course.** The test fixture drops and recreates tables. Never use a shared database or one containing data you need. Start a fresh project, save its printed name and stay in this terminal. The migration prepares the development database. The fixtures prepare the test database.

If you cloned the checkpoint for this chapter, change the web port mapping in `compose.yaml` from `"8000:8000"` to `"127.0.0.1:8000:8000"` before starting the services. This keeps the practice API on your computer. A local port edit can appear in Git status or checkpoint comparisons.

```bash
export COMPOSE_PROJECT_NAME="flagpost_08_$(date +%s)_$$"
echo "$COMPOSE_PROJECT_NAME"
docker compose up -d --build --wait
docker compose exec -T web alembic upgrade head
```

Paste this function, including the last line. It checks the two addresses before running pytest. It can’t tell whether a database contains valuable data. Running pytest directly or from an editor bypasses the check.

```bash
run_tests() {
  docker compose exec -T web python - "$@" <<'PY'
import os
import sys

base = "postgresql+asyncpg://postgres:postgres@db:5432/"
if os.getenv("DATABASE_URL") != base + "flagpost" or os.getenv("TEST_DATABASE_URL") != base + "flagpost_test":
    sys.exit("Stop and check the database addresses")
os.execvp("pytest", ["pytest", "-q", *sys.argv[1:]])
PY
}
run_tests
```

Expect `11 passed`. If you reopen Bash, export the saved project name again and paste the function again. For the curl commands, change port 8000 if you chose a different one.

## Where we are

`GET /flags/new-checkout` asks to see a record. If there’s no record, the answer is `404`. The shop has a different question. Should it show the new checkout? We’ll answer that at `GET /flags/new-checkout/evaluation`.

| What Postgres returns | enabled | reason |
| --- | --- | --- |
| A row with the flag on | `true` | `flag_enabled` |
| A row with the flag off | `false` | `flag_disabled` |
| No matching row | `false` | `flag_not_found` |

All three decisions return `200`. The shop can keep using the old checkout when it asks for a key that doesn’t exist. That’s a choice for this shop. If the database is down, we haven’t looked up the key. We can’t honestly report it missing. We’ll let that error surface.

{{figure test-levels | A unit test supplies a value. An API test makes the route find that value in Postgres.}}

## 1. Write the three decisions as tests

Create `tests/test_evaluation.py`.

{{file ch-evaluate-a-flag tests/test_evaluation.py}}

Each test gives `evaluate` one input. `None` stands for a lookup that found no row. Notice how the two off cases expect different reasons. Test both fields together so a wrong explanation fails the test.

```bash
run_tests
```

{{output evaluate-a-flag/missing last=7}}

Pytest stopped while importing the file. It hasn’t run a single decision yet. Let’s get far enough to see an assertion fail.

## 2. Make the simplest guess

Create `app/evaluation.py` with the following code. The last line is deliberately wrong for two of the cases.

```python
"""Decide whether a flag is on.

Nothing in this module touches the database or the web framework, so its tests need neither.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class FlagState:
    """What the decision needs to know about a flag."""

    key: str
    enabled: bool


@dataclass(frozen=True)
class Decision:
    enabled: bool
    reason: str


def evaluate(flag: FlagState | None) -> Decision:
    return Decision(enabled=False, reason="flag_not_found")
```

A dataclass gives us a constructor and compares instances of the same class by their fields. `frozen=True` prevents ordinary assignments to those fields. A decision is a value we can pass around without changing the flag.

:::predict
Which new test will pass? The disabled flag gets the right Boolean. Is that enough?
:::

```bash
run_tests
```

{{output evaluate-a-flag/rule last=13}}

Only the missing case gets both fields right. The other eleven passing tests came from chapter 7. Look at the line comparing `flag_not_found` with `flag_disabled`. That’s the distinction the checkout team needs.

## 3. Give each case its own answer

Replace `app/evaluation.py` with the full file.

{{file ch-evaluate-a-flag app/evaluation.py}}

Handle `None` first. That way we only read `flag.enabled` when there’s a flag to read. Once we’ve handled a missing flag and a disabled one, the only remaining case is an enabled flag.

```bash
run_tests tests/test_evaluation.py
```

Expect `3 passed`. This is a **pure function**. Give it the same value and you get the same decision. It doesn’t look up a row, send a response or change anything outside the function. The key travels with the state, though this rule only needs `enabled`.

The unit tests don’t request the database fixture. We’re still running them inside the course container, and pytest still loads `tests/conftest.py`. That’s why the project’s web packages need to be installed even for this focused run.

## 4. Ask through the API

Append these two tests to `tests/test_flags_api.py`. Leave two blank lines after the previous function. Keep the imports and tests from chapter 7.

{{excerpt ch-evaluate-a-flag tests/test_flags_api.py 62-83}}

The first test creates a flag and asks for a decision. The second starts with an empty table. It checks that even when the record is missing, the response includes the key the shop asked about.

```bash
run_tests
```

{{output evaluate-a-flag/api last=10}}

Both requests return `404`. The existing `/{key}` route matches one path segment after `/flags/`. It doesn’t cover the extra `/evaluation` segment.

## 5. Connect the route to the rule

Replace `app/schemas.py`. The only addition is `EvaluationRead` at the bottom. A decision needs a key, a Boolean and a reason. The shop has no use for the database ID or creation time here.

{{file ch-evaluate-a-flag app/schemas.py}}

Replace `app/api/flags.py`. Look for the two changed imports and the last function.

{{file ch-evaluate-a-flag app/api/flags.py}}

The two single-key routes use the same query. Why not call `read_flag` from `evaluate_flag`? It raises a `404` as soon as a row is missing. We need to carry `None` into the decision instead. If you later move the query into a shared helper, let it return a row or `None`. Each route can decide what to do next.

Look at `if flag else None`. A saved SQLAlchemy object still counts as true when its `enabled` field is false. We’ll test what happens if someone mixes up those two checks.

```bash
run_tests
```

Expect `16 passed`. That’s eleven earlier cases, three decision tests and two new API tests.

## Check the running service

Give Uvicorn a few seconds to reload after saving. Try this once on the fresh development database. Use `curl -i` so you can see the HTTP status as well as the body.

```bash
curl -i http://127.0.0.1:8000/flags/new-checkout
curl -i http://127.0.0.1:8000/flags/new-checkout/evaluation
```

The first request gets `404`. The second gets `200` with `flag_not_found`. Now create a flag without supplying `enabled`.

```bash
curl -i -X POST http://127.0.0.1:8000/flags -H 'Content-Type: application/json' -d '{"key":"new-checkout"}'
curl -i http://127.0.0.1:8000/flags/new-checkout/evaluation
```

You should see `201` and then `200`. The answer is still false, but the reason has changed to `flag_disabled`. Try a second key to see the third decision.

```bash
curl -i -X POST http://127.0.0.1:8000/flags -H 'Content-Type: application/json' -d '{"key":"dark-mode","enabled":true}'
curl -i http://127.0.0.1:8000/flags/dark-mode/evaluation
```

Look for `true` and `flag_enabled`. These requests went through the running server. The API tests called FastAPI inside pytest.

## If it failed

- **Pytest still can’t import the decision function.** Check the name `app/evaluation.py` and make sure you saved the file in the folder mounted into `web`.
- **A new test returns 404 after step 5.** Check the decorator on the last function. The router supplies `/flags`. Adding the prefix again changes the URL.
- **The missing flag is already present.** You may have repeated the exercise. Try a new key in every request for that flag. A second POST with an existing key returns 409.
- **The address check stopped pytest.** Check the local Compose settings against [chapter 5](database.md#1-start-postgres). Don’t bypass the guard to get a passing run.

## Checkpoint

```bash
git add app/api/flags.py app/evaluation.py app/schemas.py tests/test_evaluation.py tests/test_flags_api.py
git diff --cached --stat
```

Check that only those five files are staged. Then commit and compare your work.

```bash
git commit -m "Evaluate flags and explain each decision"
git diff --exit-code refs/tags/ch-evaluate-a-flag HEAD -- . ':(exclude)README.md' ':(exclude)LICENSE'
git status --short
docker compose down
```

Expect a clean working tree. The comparison should be quiet apart from a deliberate port edit. If you see a difference, compare the file with the final version above. Keep a copy of your work before replacing anything.

## Try it

Here’s the bug from chapter 1. Work on a separate branch so you can keep your new test without changing the saved checkpoint. Start from the clean working tree above and use the same terminal.

```bash
git switch -c practise-disabled-flag
docker compose up -d --wait
```

In `app/api/flags.py`, change just the end of the `state =` line from `if flag else None` to `if flag and flag.enabled else None`. Run `run_tests`. All 16 tests still pass. The unit tests supply their own state, and neither API test sends a disabled flag through this line.

Append this test to `tests/test_flags_api.py` after two blank lines.

```python
async def test_disabled_flag_is_not_missing(client):
    created = await client.post("/flags", json={"key": "new-checkout"})
    assert created.status_code == 201
    response = await client.get("/flags/new-checkout/evaluation")
    assert response.status_code == 200
    assert response.json() == {
        "key": "new-checkout",
        "enabled": False,
        "reason": "flag_disabled",
    }
```

Run `run_tests` again. Look for the two different reasons.

{{output evaluate-a-flag/disabled last=8}}

The route handed `None` to the rule, so the answer says `flag_not_found`. The flag is there. It’s off.

Restore the original expression `if flag else None` in your editor. Run `run_tests` and look for `17 passed`. Check that the only change left is the extra test.

```bash
git diff --stat
```

If only `tests/test_flags_api.py` changed, save the test and return to the branch you started on.

```bash
git add tests/test_flags_api.py
git commit -m "Check the reason for a disabled flag through the API"
git switch -
docker compose down
```

The checkpoint branch still has 16 tests. Your extra test is on `practise-disabled-flag`.

## Check yourself

<!-- course-check -->
### Why can a missing key get a successful response?

The shop asked for a decision. The lookup finished and the rule says to keep the old checkout. Asking for the missing record itself still gets 404.

### Could we return flag_not_found when Postgres times out?

No. A timeout leaves us unsure whether the flag exists. Treating it as missing would hide the outage.

### What did the seventeenth test prove?

The API returned `flag_disabled` for a saved disabled flag. Checking only the Boolean would have missed the wrong reason.
<!-- /course-check -->

## Next

That completes Part 1. You can now create a flag, read it back and ask the running service for a decision. In [chapter 9](quality-gates.md) you’ll decide which checks a change should pass before the team accepts it.
