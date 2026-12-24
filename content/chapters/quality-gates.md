---
outcome: you’ll run one command that checks your Python code, its formatting and how much of the app your tests exercise.
checkpoint: ch-quality-gates
previous: ch-evaluate-a-flag
---

The three decision tests pass. You run them again with coverage turned on. All three still pass, but the command fails.

Should you change a test? Write another one? Or did you ask the wrong question?

You’ll reproduce that result in this chapter. Then you’ll put the checks in a short script so anyone on the team can run them in the same order.

## Before you start

Allow about 35 minutes. Use Bash, Git and [Docker Compose](containers.md#before-you-start). On Windows, use WSL 2. You’ll need internet access for the new packages.

If you finished [chapter 8](evaluate-a-flag.md), open your project folder. If you’re still on `practise-disabled-flag`, finish the [chapter 8 exercise](evaluate-a-flag.md#try-it) first. Restore `if flag else None`, check that all 17 tests pass, commit only the extra test if you haven’t already and switch back to your original branch. Stop the previous stack under its old project name with `docker compose down`. Skip the clone.

If you’re joining here, start in a directory that doesn’t contain a folder named `flagpost`.

```bash
git clone --origin course https://github.com/vishalkhondre/test-first-fastapi-project.git flagpost
cd flagpost
git switch -c learn-quality refs/tags/ch-evaluate-a-flag
```

Fetch the new checkpoint. It was added after Part 1, so an older clone won’t have it yet.

```bash
git fetch course --tags
git status --short
git diff --exit-code refs/tags/ch-evaluate-a-flag HEAD -- . ':(exclude)README.md' ':(exclude)LICENSE'
git rev-parse --verify refs/tags/ch-quality-gates
```

Expect a clean working tree, no differences apart from a deliberate port edit and a commit starting with `472180c`. If the extra test appears in the diff, check your branch before going further. We’ll add it once below.

## Where we are

In Part 1 you decided when to run each test. Now you’ll choose what must pass before you share a change. Each requirement is a **quality gate**. For this project we’ll check three things in order.

{{figure checks | If the formatter stops the script, you still don’t know whether the tests pass.}}

These checks run locally. You can still commit without running them. In chapter 10 we’ll run them on GitHub too.

## 1. Install the tools

**Ruff** can spot problems such as an unused import. Its formatter also gives everyone the same layout. **pytest-cov** runs coverage measurement alongside pytest. You’ll install both in the web image.

Replace `pyproject.toml` with the file below. The changes start in the development dependencies.

{{file ch-quality-gates pyproject.toml}}

Look at `source = ["app"]`. We want the whole application in the report, including modules that a particular run never imports. `branch = true` also checks which paths the tests take through decisions. For example, a test might reach `if flag is None` every time without ever taking the missing-flag path.

The `concurrency` setting tells coverage which kinds of execution to track. Why include `greenlet`? When we first ran all 17 tests without that setting, coverage said the return line in `health` never ran. Yet we’d checked the response it returned. SQLAlchemy uses greenlets when it moves between async and synchronous code. Telling coverage how to follow that work makes the report useful. See the [coverage configuration guide](https://coverage.readthedocs.io/en/latest/config.html#run-concurrency).

We’ll use 95% as the minimum for the whole app. That’s a choice for this small project. It isn’t a score for how good the tests are. When we deliberately broke the route in chapter 8, all 16 tests still passed.

Copy the matching dependency lockfile. Add the two generated paths to the end of `.gitignore` so test results and Ruff’s cache stay out of your commit.

```bash
git restore --source=refs/tags/ch-quality-gates -- uv.lock
printf '.coverage\n.ruff_cache/\n' >> .gitignore
```

Run that append command once. Here’s the complete file to compare with yours.

{{file ch-quality-gates .gitignore}}

## 2. Protect the test database

Until now the address check lived in a Bash function. Running pytest from an editor skipped it. Let’s put the check where the tables get reset.

Replace `tests/conftest.py`. Find `checked_test_url()` and its call inside `session`.

{{file ch-quality-gates tests/conftest.py}}

Python evaluates `checked_test_url()` before it calls `create_async_engine` for the test session. If either address differs from our local setup, the fixture stops before `drop_all`. This also applies when pytest runs directly. The decision tests don’t ask for the session, so they can run without this fixture.

An address check can’t tell whether someone put important data in a database called `flagpost_test`. **Use the course Compose file and a fresh local project.** Keep the terminal open and save the name it prints.

If you cloned the checkpoint for this chapter, change the web port mapping in `compose.yaml` from `"8000:8000"` to `"127.0.0.1:8000:8000"` before starting the services. This keeps the practice API on your computer. A local port edit can appear in Git status or checkpoint comparisons.

```bash
export COMPOSE_PROJECT_NAME="flagpost_09_$(date +%s)_$$"
echo "$COMPOSE_PROJECT_NAME"
docker compose up -d --build --wait
docker compose exec -T web alembic upgrade head
```

Try an invalid address for just one command. The value `unused` points nowhere. Leave the Compose file alone.

```bash
docker compose exec -T -e TEST_DATABASE_URL=unused web pytest -q tests/test_health.py
```

Look for `RuntimeError: Use the course Compose databases for API tests`. Pytest reports an error during setup. It never reached the health assertion. The override ends when the command exits.

## 3. Keep the test that caught the bug

Append the following function to `tests/test_flags_api.py` after two blank lines. If you did the chapter 8 exercise, you’ll recognise it. We’re making it part of the normal suite. The line numbers below refer to the finished file. They’ll shift when you format it in the next step.

{{excerpt ch-quality-gates tests/test_flags_api.py 88-97}}

```bash
docker compose exec -T web pytest -q
```

Expect `17 passed`. The API now has a lasting check that a saved disabled flag gets the reason `flag_disabled`.

## 4. Separate lint from formatting

```bash
docker compose exec -T web ruff check app tests
docker compose exec -T web ruff format --check app tests
```

The first command should print `All checks passed!`. The second should name `tests/test_flags_api.py`. Neither command edits your files.

The duplicate-key test from chapter 7 puts the whole expected response on one line. Ruff wants to spread it over several lines. Review the difference before you commit it.

```bash
docker compose exec -T web ruff format tests/test_flags_api.py
git diff -- tests/test_flags_api.py
docker compose exec -T web ruff format --check app tests
```

The diff should show the reformatted assertion and the new test you added. The editor on your computer sees the change because Compose mounts your project folder at `/app`. The second format check should now pass.

## 5. Make three passing tests fail the coverage check

:::predict
You’re about to run only the decision tests. Will the coverage report measure the decision module alone or everything under `app`?
:::

```bash
docker compose exec -T web pytest -q tests/test_evaluation.py --cov --cov-report=term-missing
```

{{output quality-gates/focused}}

Look for the `app/evaluation.py` row and compare it with `TOTAL`. In this run the decision module reached 100%, while the whole app reached 77.88%. The file name on the command line selects tests. The `source` setting selects the code we measure. You ran three tests against a target set for the entire app.

Some other files show coverage too. Pytest loads `conftest.py`, which imports the application. Defining a route runs Python code even if the test never sends a request to it.

For quick feedback while editing a rule, run `docker compose exec -T web pytest -q tests/test_evaluation.py` without coverage. Keep the 95% check for the full suite.

## 6. Run the whole check

Create `check.sh` beside `compose.yaml`. Save it with LF line endings.

{{file ch-quality-gates check.sh}}

The shell runs each line in order. In this script `-e` stops it when a command fails. `-u` treats an unset variable as an error. We’ll call the script through `sh`, so you don’t have to make the file executable.

```bash
docker compose exec -T web sh check.sh
```

{{output quality-gates/full}}

Here’s how to read the total. The report counts 107 executable statements and 6 possible branch destinations. The tests missed two statements. That gives us 111 out of 113, or **98.23%**. The minimum applies to that combined total. A single file can fall below 95% and the command can still pass.

Find the missing lines in `app/db.py`. Open that file and look at `get_session`. The API tests replace it with their own session provider. The real provider runs when you use the live server, which is a separate process. Those requests don’t count towards this pytest run.

## Try it

At the very end of `app/evaluation.py`, add a blank line and then `import math`. It’s deliberately unused. Run the script again.

```bash
docker compose exec -T web sh check.sh
```

Find `F401` in the output. You may also see a warning about where the import sits. There should be no new pytest summary. The script stopped at the first command.

Remove the import and the extra blank line. Save the file and run both commands.

```bash
git diff -- app/evaluation.py
docker compose exec -T web sh check.sh
```

The diff should be empty. You should see 17 passing tests again.

## If it failed

- **Ruff is missing or pytest rejects --cov.** Check that both packages are in the development group. Rebuild with `docker compose up -d --build --wait`. Restarting an old image won’t install new packages.
- **The database check fails on an ordinary run.** Compare both addresses with [chapter 5](database.md#1-start-postgres). Check that you’re running inside `web`. Keep the guard in place.
- **The format check already passes.** Your editor may have formatted the file when you saved it. Check the diff for the multiline assertion.
- **The full run misses 95%.** Check that all 17 tests ran. Start with the missing lines and ask what behaviour should reach them. A missing test and an intentionally replaced dependency call for different fixes.

## Checkpoint

```bash
git add .gitignore check.sh pyproject.toml uv.lock tests/conftest.py tests/test_flags_api.py
git diff --cached --stat
```

Expect six changed files. If that matches your work, commit them.

```bash
git commit -m "Run lint, formatting and test coverage together"
git diff --exit-code refs/tags/ch-quality-gates HEAD -- . ':(exclude)README.md' ':(exclude)LICENSE'
git status --short
docker compose down
```

Expect a clean working tree. The comparison should be quiet apart from a deliberate host port change.

## Check yourself

<!-- course-check -->
### Can all the tests pass and the script still fail?

Yes. Pytest can run every selected test successfully and still report that coverage fell below the minimum.

### Why does the script use format --check?

A check should leave the files you’re reviewing alone. Run the formatter separately when you want it to make edits.

### Would 100% coverage have guaranteed the correct reason in chapter 8?

No. A test could run the line that returns the reason and assert only the Boolean. You need an assertion about the reason itself.
<!-- /course-check -->

## Next

The script works on your computer. What happens when someone forgets to run it? In [chapter 10](continuous-integration.md) you’ll have GitHub start the services and run the same command on a push.
