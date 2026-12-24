---
outcome: you’ll save a flag, read it back and check what happens when someone tries to create it twice.
checkpoint: ch-create-and-read-flags
previous: ch-test-setup
---

Two people on the checkout team have the same idea. Both try to create a flag called `new-checkout`. One leaves it off. The other asks for it to be on. Which setting should the shop use?

We’ll keep the first flag and tell the second person the key is taken. By the end you’ll be able to try both requests and see what the shop actually saved.

## Before you start

Allow about 45 minutes. Use Bash, Git, curl and [Docker Compose](containers.md#before-you-start). On Windows, use WSL 2. If you finished [chapter 6](test-setup.md), open your project folder, stop the previous stack with `docker compose down` under its original project name and skip the clone. Otherwise start where there’s no `flagpost` folder.

```bash
git clone --origin course https://github.com/vishalkhondre/test-first-fastapi-project.git flagpost
cd flagpost
git switch -c learn-create-and-read-flags refs/tags/ch-test-setup
```

Check your starting point. The first two commands should be quiet apart from any host port change. The last should print a commit ID. If Git can’t find the tags, run `git fetch course --tags`. Resolve any unexpected differences before continuing.

```bash
git status --short
git diff --exit-code refs/tags/ch-test-setup HEAD -- . ':(exclude)README.md' ':(exclude)LICENSE'
git rev-parse --verify refs/tags/ch-create-and-read-flags
```

**Use the local Compose file from the course.** The test fixture drops and recreates tables. Never use a shared database or one containing data you need. Start a fresh project, save its printed name and stay in this terminal. The migration prepares the development database. The fixtures prepare the test database.

If you cloned the checkpoint for this chapter, change the web port mapping in `compose.yaml` from `"8000:8000"` to `"127.0.0.1:8000:8000"` before starting the services. This keeps the practice API on your computer. A local port edit can appear in Git status or checkpoint comparisons.

```bash
export COMPOSE_PROJECT_NAME="flagpost_07_$(date +%s)_$$"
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

Expect `1 passed`. If you reopen Bash, export the saved project name again and paste the function again. For the curl examples, change port 8000 if you chose a different one.

## Where we are

The health route can reach Postgres. So far, the only way you’ve put a flag in the table is with Python or SQL. Let’s give the team three ways to work with flags over HTTP.

| Request | What the team wants | Success |
| --- | --- | --- |
| `POST /flags` | Save a new flag | 201 and the saved flag |
| `GET /flags/new-checkout` | Look up one key | 200 and one flag |
| `GET /flags` | See all the flags | 200 and a list ordered by key |

{{figure tdd-loop | Run the tests once before adding each group of routes. The first failure tells you what the app does today.}}

## 1. Write the rules for creating a flag

Create `tests/test_flags_api.py` with just these first 32 lines. We’ll add the read tests later.

{{excerpt ch-create-and-read-flags tests/test_flags_api.py 1-32}}

The first test leaves `enabled` out of the request. That’s deliberate. A new checkout shouldn’t go live just because someone forgot a field. The second test sends two requests in one test. If we split them into separate tests, the fixture would clear the table between them.

The last test uses `parametrize`. Pytest runs the same test once for each example. That gives us seven new cases in three functions.

:::predict
Will the duplicate request get a conflict yet? What would have to exist before FastAPI could even look at the key?
:::

```bash
run_tests
```

{{output create-and-read-flags/create-excerpt}}

Look for `404` in the first failure. FastAPI can’t find a route for `POST /flags`. All seven new cases fail, even the ones with invalid keys. The health test still passes.

## 2. Decide what callers can send and receive

Create `app/schemas.py`. A schema describes the shape of a request or response.

{{file ch-create-and-read-flags app/schemas.py}}

Read the pattern in two pieces. The first character must be a lowercase ASCII letter or digit. The next 1 to 63 characters can also include hyphens. That makes the total length 2 to 64. A trailing hyphen is allowed. The rule applies when creating a flag. It doesn’t validate the path in a lookup.

`FlagCreate` supplies the defaults. `FlagRead` includes the creation time and leaves out the internal row ID. With `from_attributes=True`, Pydantic can read fields from the SQLAlchemy object the route returns.

## 3. Save the flag

Create a Python package for the routes.

```bash
mkdir -p app/api
touch app/api/__init__.py
```

Leave `__init__.py` empty. Create `app/api/flags.py` with these lines.

{{excerpt ch-create-and-read-flags app/api/flags.py 1-25}}

The router supplies the prefix `/flags`. The empty string on `@router.post` adds nothing to it. FastAPI validates the request before calling the function. A key that fails the pattern gets a `422` response.

Follow the first request. `model_dump()` gives us the validated fields. `session.add` tells SQLAlchemy to save the new object. `commit` writes the change and finishes the transaction. `refresh` reads the saved row back, including the database timestamp.

Now follow the second request. Two requests could both check for a key before either one saves it. The unique index from chapter 5 settles the question even then. If the unique index rejects the insert, `rollback` clears the failed transaction before we return `409 Conflict`.

There’s a limitation here. This code treats every `IntegrityError` as a duplicate key. A different constraint could fail too. If you add more constraints, check which one failed before telling someone the key is taken.

Replace `app/main.py`. The two new lines import the router and register it. Keep the health check.

{{file ch-create-and-read-flags app/main.py}}

```bash
run_tests
```

Expect `8 passed`. Before going further, look at the first test again. A route could return the submitted fields without saving them. The next tests ask for that data in a separate request.

## 4. Ask for one flag and the full list

Replace `tests/test_flags_api.py` with the full file below. The first three functions stay the same. Read from `test_read_flag_returns_the_flag` onwards.

{{file ch-create-and-read-flags tests/test_flags_api.py}}

Why create `search-v2` before `dark-mode`? If we insert them in alphabetical order, the test could pass by accident when the app returns rows in insertion order.

```bash
run_tests
```

{{output create-and-read-flags/read-excerpt}}

Look at the unknown key test. It expected a `404` and got one. Why did it fail? FastAPI’s default response says `Not Found`. Our test also checks the message, so it can tell a missing route from a missing flag. For `GET /flags`, the path exists but only accepts POST. That gives us `405 Method Not Allowed`.

## 5. Read the rows

Replace `app/api/flags.py` with the complete file. The new code starts at the first `@router.get`.

{{file ch-create-and-read-flags app/api/flags.py}}

`scalars` gives us the matching flag objects. `order_by` asks Postgres to sort them before it sends them back. With no rows, the list is empty. For a single key, `scalar` returns the first matching object or `None`. The unique index means there can be at most one match.

```bash
run_tests
```

Expect `11 passed`. This is a good time to review the code. The two GET routes both use `select(Flag)`, but one needs an ordered collection and the other needs a single object. Keep those differences visible. We’ll revisit the single-key lookup when another route needs it.

## Try it

Send these requests to the running server. They use the development database. Wait a moment for Uvicorn to reload if you’ve just saved the file.

```bash
curl -i http://127.0.0.1:8000/flags
curl -i -X POST http://127.0.0.1:8000/flags -H 'Content-Type: application/json' -d '{"key":"new-checkout"}'
curl -i -X POST http://127.0.0.1:8000/flags -H 'Content-Type: application/json' -d '{"key":"new-checkout","enabled":true}'
curl -i http://127.0.0.1:8000/flags/new-checkout
curl -i http://127.0.0.1:8000/flags
```

The first GET should return `200` and `[]`. For the remaining requests, look for `201`, `409`, `200` and `200`. The flag should still be off. Run `run_tests` and repeat the last GET. Your development row should still be there. If you repeat the first POST, expect a conflict too.

## If it failed

- **All the new requests still return 404.** Check `app.include_router(flags.router)` in `app/main.py`. A decorator adds a route to the router. The app also needs to know about the router.
- **The first POST returns 422.** Read the response’s `detail` field. Check the key, the JSON quotes and the content type.
- **The tests pass but curl returns 500.** Check `docker compose logs web`. If the table is missing, run `docker compose exec -T web alembic upgrade head` in this project. The tests build their own tables.
- **The address check stops the run.** Compare the Compose file with [chapter 5](database.md#1-start-postgres). Use a new local project if you aren’t sure which database you’ve connected to.

## Checkpoint

```bash
git add app/api/__init__.py app/api/flags.py app/main.py app/schemas.py tests/test_flags_api.py
git diff --cached --stat
```

Check that only those five files are staged. Then commit and compare your work.

```bash
git commit -m "Create, list and read flags"
git diff --exit-code refs/tags/ch-create-and-read-flags HEAD -- . ':(exclude)README.md' ':(exclude)LICENSE'
git status --short
docker compose down
```

Expect a clean working tree. The comparison should be quiet apart from a deliberate port edit. If you see a difference, compare the file with the final version above. Keep a copy of your work before replacing anything.

## Check yourself

<!-- course-check -->
### Why doesn’t a second POST turn the flag on?

POST creates a new row here. The key already exists, so the database rejects the insert. We haven’t built an update route.

### Why does a list with no flags return 200?

The collection exists. Its current contents are an empty list. A request for a specific missing flag asks for a row we can’t return.

### What could a passing 404 assertion hide?

The route might never have been registered. Check the response body and test a key that exists too.
<!-- /course-check -->

## Next

The team can now inspect a flag. The checkout screen has a different question. Should it show the new design if someone typed the key incorrectly? In [chapter 8](evaluate-a-flag.md) you’ll give it an answer and a reason.
