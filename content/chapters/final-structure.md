---
outcome: you can trace a flag decision through the finished project and find the first test to open when it goes wrong.
checkpoint: ch-faster-pipeline
---

A tester sends you a response from Flagpost. “Checkout is turned on. Why did this request get `group_mismatch`?” You can answer that question by reading a handful of files. Start with what the caller asked for, then follow the decision to the row that records it.

You can do this walk-through in your browser. The [file index](#open-any-project-file) opens the exact source used here. If you have a local checkout, [Chapter 18](command-reference.md#open-the-finished-project) shows how to open the same version.

## Follow one decision

Suppose `checkout` is enabled, targets `staff` and has a 100% rollout. A guest asks for a decision.

```http
GET /flags/checkout/evaluation?group=guest
```

The expected response has status 200 and this body.

```json
{"key":"checkout","enabled":false,"reason":"group_mismatch"}
```

1. **Find the route.** Open [`app/main.py`](https://github.com/vishalkhondre/test-first-fastapi-project/blob/7d84ee6b4754ed0f46e0c932cefb16ad34a84930/app/main.py). It creates the FastAPI application and registers `flags.router`. In [`app/api/flags.py`](https://github.com/vishalkhondre/test-first-fastapi-project/blob/7d84ee6b4754ed0f46e0c932cefb16ad34a84930/app/api/flags.py), the router supplies the `/flags` prefix. Find `evaluate_flag` for the rest of the path and the optional `group` and `user_id` arguments.
2. **Read the saved settings.** The route receives a session through `SessionDep` in [`app/db.py`](https://github.com/vishalkhondre/test-first-fastapi-project/blob/7d84ee6b4754ed0f46e0c932cefb16ad34a84930/app/db.py). It looks up the `Flag` row by key and copies its key, switch, target group and rollout into a `FlagState`. The row is described in [`app/models.py`](https://github.com/vishalkhondre/test-first-fastapi-project/blob/7d84ee6b4754ed0f46e0c932cefb16ad34a84930/app/models.py).
3. **Find the reason.** Open `evaluate` in [`app/evaluation.py`](https://github.com/vishalkhondre/test-first-fastapi-project/blob/7d84ee6b4754ed0f46e0c932cefb16ad34a84930/app/evaluation.py). The flag exists and its switch is on, so those first two checks pass. The saved group is `staff` and the caller supplied `guest`. The function returns `Decision(False, "group_mismatch")` there. It never reaches the percentage check. A 100% rollout still respects the group rule.
4. **Read what the caller gets.** Back in `evaluate_flag`, the route schedules the history write and returns an `EvaluationRead`. Open [`app/schemas.py`](https://github.com/vishalkhondre/test-first-fastapi-project/blob/7d84ee6b4754ed0f46e0c932cefb16ad34a84930/app/schemas.py) to find the three response fields. The `enabled` field here describes the answer for this request. The switch stored on the flag is still on.
5. **Find the record.** After the app sends the response body, `record_evaluation` in [`app/history.py`](https://github.com/vishalkhondre/test-first-fastapi-project/blob/7d84ee6b4754ed0f46e0c932cefb16ad34a84930/app/history.py) opens its own session and writes the known key, the Boolean result and the reason. The history row omits the caller’s group and user ID. If the write fails with a SQLAlchemy error, the writer logs a warning. The response has already gone out. [Evaluation log](evaluation-log.md)

## Pick the first test

| What did you observe? | Open first | What to look for |
| --- | --- | --- |
| Guests get the wrong reason for a staff flag | `tests/test_evaluation.py` | `test_group_targeting` supplies a saved state and a group directly to the decision function. |
| The direct call is right but the HTTP response is wrong | `tests/test_flags_api.py` | `test_targeted_checkout` creates a flag and calls the route. Follow the request parameters, saved settings and returned JSON. |
| A user loses access when the rollout grows | `tests/test_rollout.py` | Compare the user’s bucket with the cutoff. Then check the PATCH followed by evaluation in `tests/test_flags_api.py`. |
| A timed-out lookup gets treated as a missing flag | `tests/test_doubles.py` | The test session can raise a timeout on demand. An unknown key gives an off decision. A lookup timeout should give 503. |
| A deleted flag’s earlier decisions disappear | `tests/test_history.py` | `test_decisions_survive_flag_deletion` reads the saved history after deleting the flag. |
| The API can’t reach Postgres | `tests/test_health.py` and `app/main.py` | The health route executes a database query. For a local failure, check the running services and the URL used by `app/db.py`. |

The API tests get their client and database session from `tests/conftest.py`. Open that file when you need to know which database a test writes to. For the commands to run a single test or the full suite, use the [command reference](command-reference.md#run-the-tests).

## Find the database change

Imagine adding a saved setting to a flag. Open `app/schemas.py` to see what the API accepts, then `app/models.py` to see how SQLAlchemy represents a saved row. Existing databases need a migration to gain a column. The rollout feature shows all three changes in context. [Percentage rollout](percentage-rollout.md)

Under `migrations/versions/`, look for `91cd0a3f728b_add_rollout.py`. Its `upgrade` adds the rollout column with a default of 100, so existing flags keep their behaviour. To follow migration order, read each file’s `down_revision`. Alphabetical order in the file index can put a later change first.

`db/init.sql` has a smaller job. When the development Postgres volume is first initialised, it creates the separate `flagpost_test` database. Alembic applies schema changes to the development database. During API tests, the session fixture creates the test tables from the models. A passing API test alone can therefore miss an omitted migration.

## Find the build or deployment file

| You want to know… | Files to read | What connects them |
| --- | --- | --- |
| Where a local edit shows up | `compose.yaml` and `Dockerfile` | Compose mounts the project at `/app`. The development image supplies Python, the installed packages and the server command. |
| Which versions get installed | `pyproject.toml` and `uv.lock` | The first declares the project requirements and development tools. The lockfile records the resolved dependencies used by the build. |
| What must pass before packaging | `.github/workflows/ci.yml` and `check.sh` | The workflow starts the services, applies migrations and runs the script for lint, formatting, tests and coverage. |
| What goes into the release | `Dockerfile.release` and `check-image.sh` | The runtime stage copies the installed environment, application and migrations. The script checks the contents and runtime user of the built image. |
| Which image was deployed | `.github/workflows/ci.yml`, `deploy.sh` and `compose.release.yaml` | The package job saves the checked image. The deploy job loads the archive, and the script uses its release tag to migrate and start the practice service. |

## Open any project file

Choose a folder to open a file on GitHub. The index comes from the Git tag used for the finished application. It includes hidden files such as `.dockerignore`. Local virtual environments, caches and containers live outside this tracked file list.

{{file-index ch-faster-pipeline}}

## Try it

Without changing any files, find the line that explains what happens when the checkout sends **no group** for an enabled staff flag. Predict the status and reason, then find a test case that checks your answer.

<!-- course-check -->
### Which branch makes the decision?

In `evaluate`, a saved target group together with `group is None` returns `Decision(False, "group_missing")`. The evaluation route returns a normal 200 response. The `test_group_targeting` cases in `tests/test_evaluation.py` include that exact combination. In `tests/test_flags_api.py`, the `test_targeted_checkout` case with an empty parameter dictionary also checks the 200 status and the reason in the JSON.

### Where would you look if the reason was correct in Python but missing from the JSON?

Compare the return statement in `evaluate_flag` with `EvaluationRead` in `app/schemas.py`. Then open the route test in `tests/test_flags_api.py` to check the response body the client sees.
<!-- /course-check -->

## Next

[Chapter 20](next-steps.md) revisits what you’ve built and suggests changes you can try with your own tests.
