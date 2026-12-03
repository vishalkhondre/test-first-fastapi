---
outcome: a running service with one endpoint, GET /health, and a test that was written before it.
checkpoint: ch-first-endpoint
previous: ch-start
---

## Where we are

{{figure system | The system at the end of this chapter: a test suite that calls a FastAPI application.}}

There is no database and no container yet. This chapter is about the working rhythm you will use for
the rest of the course.

## The rhythm: red, green, refactor

{{figure tdd-loop | One turn of the loop adds one behaviour.}}

"Red" and "green" are the colours test runners use for failing and passing. The rule that matters is
the first one: **see the test fail before you write the code**. A test you have never seen fail has
not been shown to test anything.

## Step 1 — Create the project

Create a folder, make it a Git repository, and let uv set up a Python project in it.

```bash
mkdir flagpost && cd flagpost
git init
uv init --app --name flagpost --python 3.13 --no-readme
rm main.py
```

`uv init` writes `pyproject.toml`, which lists what the project depends on. It also writes a sample
`main.py`, which you do not need.

Add the web framework, the server that runs it, and the two test tools. The versions are exact, so
your project matches this course.

```bash
uv add "fastapi==0.165.0" "uvicorn[standard]==0.55.0"
uv add --dev "pytest==9.2.0" "httpx2==2.17.0"
```

`--dev` marks packages that are needed to work on the project but not to run it. `httpx2` is the
HTTP client that FastAPI's test client is built on.

Create the two packages, one for the application and one for its tests.

```bash
mkdir app tests
touch app/__init__.py tests/__init__.py
```

Git should not track the virtual environment or Python's caches. Create a file named `.gitignore`
with these lines:

{{file ch-first-endpoint .gitignore}}

Last, tell pytest where the tests are and where to import the application from. Add the
`[tool.pytest.ini_options]` section so that your `pyproject.toml` matches this one:

{{file ch-first-endpoint pyproject.toml}}

## Step 2 — Red: write the test

The first behaviour is small: a caller asks whether the service is up, and it says yes. Write the
test for it before any application code exists.

{{file ch-first-endpoint tests/test_health.py}}

The test client calls the application in-process, with no server running. The test makes one
request and checks two things: the status code and the body.

:::predict
There is no `app/main.py` yet. What will pytest report when you run it: a failed test, or something
else? Decide, then run it.
:::

```bash
uv run pytest
```

{{output first-endpoint/red-no-app last=7}}

It is an **error**, not a failure. pytest could not even import the test file, because the test
imports `app.main` and that module does not exist. The test has told you the next thing to do.

## Step 3 — Still red, for a better reason

Create the application, with no routes yet.

{{step first-endpoint-main-no-route.py app/main.py}}

Run the test again.

{{output first-endpoint/red-no-route last=9}}

Now it is a real failure, and a more useful one. The import works, the request is made, and the
application answers 404 because nothing is registered at `/health`. Each run moves the failure one
step closer to the behaviour you want.

## Step 4 — Green: the least code that passes

Add the route.

{{file ch-first-endpoint app/main.py}}

`@app.get("/health")` registers the function for GET requests to that path. FastAPI turns the
returned dictionary into a JSON response with status 200.

```bash
uv run pytest
```

{{output first-endpoint/green}}

## Step 5 — Refactor, and run it for real

The third step of the loop is to tidy up. With four lines of application code there is nothing to
tidy, and that is a fine outcome. Check each time anyway, because a clean-up skipped now gets harder
later.

So far only the test has called the application. Start the server and call it yourself.

```bash
uv run uvicorn app.main:app --reload
```

Open `http://localhost:8000/health` in a browser. You get the same JSON the test asserts. Then open
`http://localhost:8000/docs`, the interactive documentation FastAPI generates from your code. Stop the
server with Ctrl+C.

:::failed
**A warning that says "Using httpx with starlette.testclient is deprecated; install httpx2
instead".** You installed `httpx` rather than `httpx2`. We met this ourselves while building the
project. Run `uv remove --dev httpx`, then `uv add --dev "httpx2==2.17.0"`.

**`ModuleNotFoundError: No module named 'app'` after you created `app/main.py`.** pytest does not
know where to import from. Check that `pythonpath = ["."]` is in `pyproject.toml` and that
`app/__init__.py` exists.

**`git status` lists hundreds of files under `.venv`.** The `.gitignore` file is missing or misnamed.
We made this mistake when we first followed this page. Create it as shown in step 1.
:::

:::checkpoint
Your project should now contain these files.

{{tree ch-first-endpoint ch-start}}

Commit your work:

```bash
git add -A
git commit -m "Add a health endpoint, test first"
```

Then compare it with the checkpoint. Add the course's project repository as a second remote, once,
and ask Git for the differences between the checkpoint and your commit:

```bash
git remote add course https://github.com/vishalkhondre/test-first-fastapi-project.git
git fetch course --tags
git diff ch-first-endpoint HEAD -- app tests
```

No output means your `app` and `tests` folders match the checkpoint.
:::

:::check
? The first run reported an error and the second a failure. What is the difference?
An error means pytest could not run the test at all; here it could not import it. A failure means the
test ran and an assertion was false.

? Why run the test before writing `app/main.py`, when you already know it will not pass?
To see it fail for the reason you expect. That shows the test can fail, so a later pass means something.

? The test never started a server. How did it get a response?
The test client calls the application object directly, in the same process.
:::

:::try
Add a second endpoint, `GET /version`, that returns `{"version": "0.1.0"}`. Write the test first and
watch it fail with a 404 before you add the route. Later chapters do not depend on it, so keep it or
remove it as you like.
:::

## Next

The service runs on your machine with your Python. In the next chapter it runs in a container, so it
behaves the same on any machine.
