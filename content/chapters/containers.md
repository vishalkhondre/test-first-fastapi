---
outcome: you’ll run Flagpost in Docker, edit its response and see the test catch the change inside the container.
checkpoint: ch-containers
previous: ch-first-endpoint
---

A teammate wants to try your health check. They have Docker installed, but they don’t have Python or uv. Can they run Flagpost?

They can if you give Docker the instructions to set up Python and install the packages. You’ll write those instructions now. Keep the Python code from chapter 3. By the end, you’ll be able to open the same address in your browser and explain where the response came from.

## Before you start

Allow about 40 minutes after installing Docker. You’ll need a text editor and Git 2.23 or later. If you skipped chapter 3, [set your Git name and email](https://git-scm.com/book/en/v2/Getting-Started-First-Time-Git-Setup) so you can commit your work. The first build downloads Python and several packages. You’ll need internet access.

Follow [Docker’s installation guide](https://docs.docker.com/get-started/get-docker/) for your system. Docker Desktop includes Compose. If you use Docker Engine on Linux, check that you also have the [Compose plugin](https://docs.docker.com/compose/install/linux/). On Windows, enable Docker Desktop integration for your WSL 2 distribution and use the same terminal as in chapter 3.

```bash
docker version
docker compose version
docker compose up --help
curl --version
```

Look for both **Client** and **Server** in the first result. The client is the command you run. The server does the work. If the client can’t connect, start Docker Desktop or Docker Engine and try again. Look for `--wait` in the help text. If it’s missing, update Compose before continuing. The examples were checked on Linux with Docker 29.4.2 and Compose 5.1.3.

### If you finished chapter 3

Open your project folder. If Uvicorn is running, press **Ctrl+C** in its terminal to free port 8000. Make sure you’ve switched back from the optional version exercise. Skip to [Check your starting point](#check-your-starting-point).

### If you’re starting here

From a directory where `flagpost` doesn’t already exist, run the following. You’ll get your own branch starting at the end of chapter 3.

```bash
git clone --origin course https://github.com/vishalkhondre/test-first-fastapi-project.git flagpost
cd flagpost
git switch -c learn-containers refs/tags/ch-first-endpoint
```

### Check your starting point

From the folder containing `pyproject.toml`, run both commands.

```bash
git status --short
git diff --exit-code refs/tags/ch-first-endpoint HEAD -- . ':(exclude)README.md' ':(exclude)LICENSE'
```

Both should be quiet. If you see differences, check them before continuing. Keep any work you want. You can always start in another folder using the instructions above. If you have uv installed, run `uv run --locked pytest` to confirm that one test passes.

## Where we are

An **image** is a prepared copy of the software and files needed to run Flagpost. A **container** is an instance of that image. You can remove the container and create another one from the same image.

**Docker Compose** reads a file that tells Docker what to build, which folder to share and where to send requests. We’ll call our one service `web`.

{{figure container | Follow the top arrow when you open the health check. Follow the bottom one when you save a Python file.}}

You’ll add three files beside `pyproject.toml`. Save each one with a newline at the end so that Git can compare it exactly. The first controls what goes into the build. The second describes how to build the image. The third connects the running container to your computer.

## 1. Choose what goes into the build

Create `.dockerignore`. Include the leading dot.

{{file ch-containers .dockerignore}}

Your project folder is the **build context**, the files available to Docker during the build. This list leaves out Git history, caches and your local Python environment. Your computer’s Python packages may have been built for a different operating system.

Git uses `.gitignore` when deciding what to track. Docker uses `.dockerignore` when preparing the build. Neither file deletes anything from your folder.

## 2. Describe the build

Create `Dockerfile` with a capital D and no extension.

{{file ch-containers Dockerfile}}

### Start with Python

`FROM python:3.13-slim` gives you a small Linux image with Python. The next instruction copies uv from another image. That’s why your teammate doesn’t need to install either tool on their computer. The image uses uv 0.11.32. The copy on your computer can be different.

`WORKDIR /app` sets the working folder inside the image. A dot in the destination of the next `COPY` instructions now means `/app`.

### Install the packages

We copy `pyproject.toml`, `uv.lock` and `.python-version` before the rest of the project. When those files and the earlier build steps stay the same, Docker can reuse the installation step. Changing one line in `app/main.py` shouldn’t mean installing every package again.

`uv sync --locked --no-install-project` installs the locked dependencies, including pytest. It skips installing Flagpost itself as a package. Python can load our code from the working folder.

Why put the environment in `/opt/venv`? We’re about to make your project folder appear at `/app`. That would cover up anything the image put there, including a virtual environment. Keeping the packages in `/opt/venv` avoids that problem. Adding its `bin` folder to the front of `PATH` lets us run `pytest` directly.

### Choose the startup command

`COPY . .` copies the rest of the project into the image. The final `CMD` tells Docker what to run when the container starts.

Uvicorn listens on `0.0.0.0` inside the container so it can receive requests forwarded by Docker. You’ll still open `127.0.0.1` on your computer. The `--reload` option tells Uvicorn to restart the application when it detects a Python file change.

## 3. Connect your editor and browser

Create `compose.yaml` beside `Dockerfile`. Keep the indentation as shown. Use spaces.

This is a development setup. The checkpoint’s short port mapping can make the service reachable from other computers on your network. For local practice, use `"127.0.0.1:8000:8000"` instead of `"8000:8000"` to keep it on your computer. Expect that one difference when you compare your files at the end.

{{file ch-containers compose.yaml}}

| Setting | What it means |
| --- | --- |
| `web` | The service name you’ll use in commands. |
| `build: .` | Build from this project folder. |
| `"8000:8000"` | Forward port 8000 on your computer to port 8000 in the container. |
| `.:/app` | Make your current folder visible at `/app` inside the container. |

That last line is a **bind mount**. The file you edit on your computer and the file the container reads at `/app/app/main.py` are the same file. The first `app` is the working folder. The second is your Python package.

The mount hides the copy made during the build. It can also show files excluded from the build, such as your local `.venv`. That’s why the container keeps its own packages elsewhere.

```bash
docker compose config --quiet
```

A successful check normally prints nothing. Compose has read the file. It hasn’t checked whether port 8000 is free.

## 4. Build and start

```bash
docker compose build
```

Look for the dependency installation and the final image export. A later build may show `CACHED` beside steps Docker can reuse.

:::predict
The build has finished. You stopped the chapter 3 server. Is anything listening on port 8000 yet?
:::

You have an image. You still need to start a container.

```bash
docker compose up -d --wait
docker compose ps
```

The `-d` option leaves the service running in the background. Look for a row for `web` with port 8000 published.

The application has a health route, but we haven’t told Docker to call it. With this Compose file, `--wait` waits for the container to run. Uvicorn may still be starting.

## 5. Check the service two ways

First, send a request from your computer.

```bash
curl -fsS http://127.0.0.1:8000/health
```

Expect `{"status":"ok"}`. The `-f` option makes curl fail on HTTP errors such as 404. The `-sS` options hide the progress meter but keep error messages. Curl prints the body without checking whether the JSON says `"ok"`. On our first run, curl reported `Recv failure: Connection reset by peer` just after startup. If that happens, wait a moment and repeat the request. If it still fails, check `docker compose logs --tail 20 web` for a startup error. You can also open [the health check](http://127.0.0.1:8000/health) in your browser.

Now run the test inside the container.

```bash
docker compose exec -T web pytest
```

{{output containers/green}}

`exec` starts another process inside the running `web` container. The `-T` option turns off interactive terminal allocation. Look at `rootdir` in the output. It says `/app`, the working folder in the container.

The test still calls FastAPI directly. It doesn’t use the published port. If pytest passes but curl fails, check the server and port mapping before changing the health function.

## 6. Watch a saved edit reach the container

Open `app/main.py` on your computer. Change the return value from `"ok"` to `"broken"` and save. Leave the test alone. Don’t rebuild the image.

:::predict
Will curl report an HTTP error? Will pytest still pass? Think about what each one checks.
:::

```bash
docker compose logs --tail 20 web
```

Look for a fresh startup message after the reload. If you still get the old response or a connection reset, wait a few seconds and repeat the request.

```bash
curl -fsS http://127.0.0.1:8000/health
docker compose exec -T web pytest
```

Once the server reloads, curl should print `{"status":"broken"}`. The HTTP status is still 200. The test goes further and checks the body.

{{output containers/red-body last=11}}

Change `"broken"` back to `"ok"`, save and wait for the reload. Repeat both checks.

```bash
curl -fsS http://127.0.0.1:8000/health
docker compose exec -T web pytest
```

You should get `{"status":"ok"}` and one passing test. The response changed twice without rebuilding the image.

## When do I need to rebuild?

| What changed | What to do |
| --- | --- |
| A Python file under `app/` | Save it and wait for Uvicorn to reload. |
| A test file | Save it and run pytest again. |
| Dependencies or the Dockerfile | Update the lock file if needed, then run `docker compose up -d --build --wait`. |
| The published port | Run `docker compose up -d --wait` to apply the new mapping. |

## If something went wrong

- **Compose can’t find its configuration.** Run `pwd` and `ls -a`. Check that you’re in the project folder and your editor didn’t add `.txt` to a filename.
- **Port 8000 is already in use.** Stop the chapter 3 server. If another application needs that port, change the mapping to `"127.0.0.1:8001:8000"`, run `docker compose up -d --wait` again and use port 8001 in the browser and curl commands.
- **The test sees your change but the browser doesn’t.** Check `docker compose logs --tail 20 web`. If the watcher missed the edit, run `docker compose restart web`, wait for startup and try again.
- **Neither check sees your edit.** Run `docker compose exec -T web cat /app/app/main.py`. Compare the output with the file you edited. Check the folder on the left of the mount.

## Try it

Keep the service running. Predict where the container’s Python executable lives, then check.

```bash
docker compose exec -T web python -c "import sys; print(sys.executable)"
```

Look for `/opt/venv/bin/python`. Find the two settings in the Dockerfile that explain where uv installed Python’s environment and why typing `python` finds it.

## Stop and compare your work

```bash
docker compose down
docker compose ps
```

There should be no running `web` row for this project. Compose removed the container and its project network. Your files and the built image remain. Next time, `docker compose up -d --wait` can start a new container.

## Checkpoint

{{tree ch-containers ch-first-endpoint}}

You should have added exactly three files. Check that the temporary edit to `app/main.py` is gone before committing.

```bash
git status --short
git add .dockerignore Dockerfile compose.yaml
git diff --cached --stat
```

If the three new files are the only changes, commit them.

```bash
git commit -m "Run Flagpost in Docker Compose"
git diff --exit-code refs/tags/ch-containers HEAD -- . ':(exclude)README.md' ':(exclude)LICENSE'
git status --short
```

With the original mapping, the last two commands should print nothing. If you chose a different port mapping, expect that line to differ. If you see an unintended change, correct it, stage the file, commit the correction and compare again.

### Optional recovery

If you’re stuck, keep your project and make a separate copy. Stop the original service with `docker compose down` first. Run these commands from your project folder, using an unused folder name.

```bash
cd ..
git clone --origin course https://github.com/vishalkhondre/test-first-fastapi-project.git flagpost-containers
cd flagpost-containers
git switch -c practice-containers refs/tags/ch-containers
```

Before starting this fresh copy, change its web port mapping to `"127.0.0.1:8000:8000"`. If you previously chose another host port, use it in the middle.

```bash
docker compose up -d --build --wait
docker compose exec -T web pytest
docker compose down
```

Expect one passing test. You can continue from this copy.

## Check yourself

<!-- course-check -->
### Why can pytest pass while the browser can’t connect?

The test client calls the application directly. The browser also needs a running server and a working port mapping.

### Why copy the code into the image if the mount hides it?

The copy lets the image run without a shared project folder. During development, the mount makes your edits visible without a rebuild.

### Would changing the host port to 8001 mean changing Uvicorn too?

No. The browser would use 8001 on your computer. Docker would still forward requests to port 8000 inside the container.
<!-- /course-check -->

## Further reading

For more on what happens to the files under `/app`, see [Docker’s guide to bind mounts](https://docs.docker.com/engine/storage/bind-mounts/). The [uv Docker guide](https://docs.astral.sh/uv/guides/integration/docker/) explains how to keep a separate Python environment in the image.

## Next

So far Flagpost only answers a health check. In [chapter 5](database.md) you’ll add Postgres and create a table to store flags.
