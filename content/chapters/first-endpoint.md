---
outcome: you’ll have a running health check and a test that catches a missing route or a wrong response.
checkpoint: ch-first-endpoint
previous: ch-start
---

Suppose the shop can’t get a decision from Flagpost. Before you investigate checkout rules, you’d like to know whether the service can answer a request at all.

You’ll give it one small job. When someone sends `GET /health`, Flagpost should reply with HTTP status `200` and the JSON body `{"status": "ok"}`. This tells you the application answered. It doesn’t tell you whether a flag exists or whether a database is working.

## Before you start

Allow about 35 minutes. Use a terminal on Linux, macOS or Windows with WSL 2. You’ll need a text editor, internet access, [Git](https://git-scm.com/downloads) and [uv](https://docs.astral.sh/uv/getting-started/installation/). Docker and Postgres can wait.

Follow the steps in order. Skip the recovery section unless you need a fresh copy. Start in a directory where you can create a **new** folder called `flagpost`. If you already have one, choose another parent directory. Keep your pilot work.

```bash
git --version
uv --version
```

These steps were checked with uv 0.13.9 and Python 3.13. You’ll need Git 2.23 or later for `git restore` and `git switch`. The first installation may take a few minutes.

## Where we are

{{figure system | The test calls FastAPI directly. You’ll start a web server later, when you want to use a browser. | pytest runs the test. The test client sends a request straight to the FastAPI application in the same Python process.}}

We’ll start by deciding what a caller should see. Then we’ll write a test for that behaviour and watch it fail. Once it passes, we can change how the code works and run the same test again. That’s the idea behind test-driven development, or TDD.

{{figure tdd-loop | Red means the test fails. Green means the test passes. During refactoring, the test should stay green.}}

## 1. Set up an empty project

```bash
mkdir flagpost && cd flagpost
git init
git config user.name
git config user.email
git remote add course https://github.com/vishalkhondre/test-first-fastapi-project.git
git fetch course --tags
git restore --source=refs/tags/ch-first-endpoint -- .gitignore .python-version pyproject.toml uv.lock
```

The two `git config` commands print the name and email Git will use for your commits. If either is blank, [set your commit identity](https://git-scm.com/book/en/v2/Getting-Started-First-Time-Git-Setup) before you commit.

You’ve given the course repository a short name, `course`. Fetching downloads its history. The last command copies just four files into your working folder. You still have to write every line of the application and its test.

| File | Why you need it |
| --- | --- |
| `.python-version` | Tells uv to use Python 3.13. |
| `pyproject.toml` | Lists the packages and tells pytest where to look for tests. |
| `uv.lock` | Records the resolved package versions, including packages those tools need. |
| `.gitignore` | Keeps the local Python environment and caches out of your commits. |

Open `pyproject.toml` in your editor. You should see the following. You don’t need to type it again.

{{file ch-first-endpoint pyproject.toml}}

FastAPI handles requests. Uvicorn runs the application as a web server. The two development tools are pytest, which runs the tests, and httpx2, which FastAPI’s test client uses to send requests.

```bash
uv sync --locked
uv run --locked python --version
mkdir app tests
touch app/__init__.py tests/__init__.py
```

Expect Python 3.13.x. The last two commands create two Python packages. Leave both `__init__.py` files empty. Keep running commands from the `flagpost` folder. The `--locked` option tells uv to stop if it would need to change the lock file.

## 2. Describe the response in a test

Create `tests/test_health.py`. Save it with the following contents.

{{file ch-first-endpoint tests/test_health.py}}

Read the test from the caller’s point of view. `client.get("/health")` asks for a response. The first assertion checks that the request succeeded. The second checks the entire JSON object. A route that returned `200` with `{"status": "broken"}` would pass the first check and fail the second.

:::predict
You haven’t created `app/main.py`. Will Python reach the line that sends the request? Pick a line where you think it will stop.
:::

```bash
uv run --locked pytest
```

{{output first-endpoint/red-no-app last=7}}

Find `from app.main import app` in the output. Before pytest can run your function it has to import the test file. Python can find the `app` folder, but there’s no `main.py` inside it. That’s why pytest reports an **error during collection**. Neither assertion has run.

Your timings, paths and Python patch version may differ. Look for the error message and the line it points to.

## 3. Reach the missing route

Create `app/main.py` with just these lines.

{{step first-endpoint-main-no-route.py app/main.py}}

The first `app` in `from app.main import app` names the folder. The last one names the FastAPI object you just created. The import should now work.

:::predict
There’s still no health check. Which assertion will fail first? What status would you expect for a path that doesn’t exist?
:::

```bash
uv run --locked pytest
```

{{output first-endpoint/red-no-route last=9}}

Now the test ran. FastAPI received the request and answered `404 Not Found`. The test expected `200`, so it stopped at the first assertion. That’s the failure we wanted to see before adding the route.

If you still see an import error, fix that first. Adding a route won’t help if the test can’t load the file.

## 4. Make the test pass

Replace the contents of `app/main.py` with this version. We’ll build the response one line at a time so you can see where its only field comes from.

{{step health-before-refactor.py app/main.py}}

The line `@app.get("/health")` tells FastAPI which function to call for this request. The function builds a Python dictionary. FastAPI sends it back as JSON with a default success status of `200`.

```bash
uv run --locked pytest
```

{{output first-endpoint/green last=3}}

Both assertions passed. Before moving on, try this small experiment. In the function, change `"ok"` to `"broken"`. Leave the test alone.

```bash
uv run --locked pytest
```

{{output first-endpoint/red-body last=11}}

The status is still `200`. This time the second assertion caught the mistake. Change `"broken"` back to `"ok"` and run the test again.

```bash
uv run --locked pytest
```

You should see `1 passed` before you change the implementation.

## 5. Refactor while the test is green

The function creates an empty dictionary, adds one field and returns it. We already know the whole response, so we can return it in one line. Replace `app/main.py` with the following version.

{{file ch-first-endpoint app/main.py}}

```bash
uv run --locked pytest
```

{{output first-endpoint/refactor last=3}}

You changed how the function builds its answer. The caller still receives the same status and body. That’s a refactoring. The test didn’t need to change because it never depended on a variable named `result`.

## 6. Call the running service

So far the test client has called the application inside Python. To try the same request from a browser, start Uvicorn.

```bash
uv run --locked uvicorn app.main:app --reload
```

In `app.main:app`, the part before the colon identifies the module. The part after it names the application object. Leave the terminal running.

1. Open [the health check](http://127.0.0.1:8000/health) on the machine running Uvicorn. You should see `{"status":"ok"}`.
2. Open [the API documentation](http://127.0.0.1:8000/docs). Expand **GET /health**, choose **Try it out**, then **Execute**. Look for response code `200` and the same body.
3. Return to the terminal and press **Ctrl+C** to stop the server.

Run the test once more with the server stopped.

```bash
uv run --locked pytest
```

It should still pass. The browser needed a listening server. The test client didn’t.

## If something went wrong

- **No module named `app`.** Check that you’re in the folder containing `pyproject.toml`, `app` and `tests`. The expected first error names `app.main`, which is different.
- **No tests ran.** Check that you saved `tests/test_health.py` and that the function name starts with `test_`.
- **Address already in use.** Try `uv run --locked uvicorn app.main:app --reload --port 8001`. Change the port in both browser addresses to `8001`.
- **The browser can’t connect.** Make sure Uvicorn is still running and the address matches the one it printed. Opening the link on a phone points to the phone itself.

## Checkpoint

Your project should contain these files. The tree leaves out Git’s internal files and the local environment.

{{tree ch-first-endpoint ch-start}}

```bash
git status --short
git add .gitignore .python-version pyproject.toml uv.lock app tests
git diff --cached --stat
```

Check that exactly eight files are staged. If you see unexpected files, stop and check their names before committing.

```bash
git commit -m "Add a health endpoint, test first"
git diff --exit-code refs/tags/ch-first-endpoint HEAD -- . ':(exclude)README.md' ':(exclude)LICENSE'
git status --short
```

The last two commands should print nothing. The first compares your commit with the checkpoint, leaving out the course README and licence. The second checks for uncommitted changes and untracked files. If the comparison prints a diff, look below the line starting with `@@`. A line starting with `-` shows text from the checkpoint. A line starting with `+` shows text from your commit. If Git reports `No newline at end of file`, save the file with a final newline. Commit your correction and compare again.

If you corrected a file after committing, Git still compares the earlier commit. Stage the corrected file with `git add` followed by its path, run `git commit -m "Match the health checkpoint"`, then repeat the `git diff` and `git status` commands above.

### Optional recovery — start again without losing your work

Skip this section if your checkpoint passed. If you’re stuck, leave your folder intact. From inside `flagpost`, use these commands to create a separate, working copy alongside it. Choose a fresh directory name if `flagpost-recovery` already exists.

```bash
cd ..
git clone --origin course https://github.com/vishalkhondre/test-first-fastapi-project.git flagpost-recovery
cd flagpost-recovery
git switch -c practice-health refs/tags/ch-first-endpoint
uv run --locked pytest
```

Expect one passing test. You can compare the two folders in your editor or continue from this copy. If your own checkpoint passed, skip the recovery commands.

## Check yourself

<!-- course-check -->
### Why didn’t the first run tell you whether the route existed?

Python stopped while importing the test file. No request reached FastAPI.

### Would a test that checked only the status code catch a change from `ok` to `broken`?

No. Both versions returned 200. The body assertion caught the change.

### What did you learn by running pytest after stopping Uvicorn?

The test client can call FastAPI directly. A passing test doesn’t tell you whether Uvicorn has started.
<!-- /course-check -->

## Try it on a separate branch

Start with a clean `git status --short`. Use a branch so you can keep the exercise without changing the starting point for chapter 4.

```bash
git switch -c exercise-version
```

Add a second test to `tests/test_health.py`. Ask for `GET /version` and expect status `200` with `{"version": "0.1.0"}`. Run `uv run --locked pytest`. Look for one pass and a 404 failure. Add the route to `app/main.py` and run the tests again. You’re done when both pass.

```bash
git add app/main.py tests/test_health.py
git commit -m "Practise adding a version endpoint"
git switch -
uv run --locked pytest
```

You should be back to **one passing test**. Your extra route is saved on `exercise-version`.

## Next

In [chapter 4](containers.md) you’ll run Flagpost in a container. The health check will give you a quick way to tell whether the application started.
