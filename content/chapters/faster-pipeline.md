---
outcome: you’ll leave uv out of the release image and check whether Docker reuses installed packages after a code change.
checkpoint: ch-faster-pipeline
previous: ch-evaluation-log
---

You change one line in `app/main.py`. The tests pass. While you wait for the release image, you see the same packages being installed again.

On your laptop, Docker usually skips that step. Why does GitHub do it again?

Open `Dockerfile.release` in your project. You created it in [chapter 11](production-image-and-deploy.md). We already copy the dependency files before the application code. That helps when Docker has a previous build to draw on. Each GitHub-hosted package job starts on a fresh machine. We’ll give it somewhere to look for the work a previous run did.

## Before you start

Allow about 40 minutes, plus any time you spend waiting for GitHub. Use Git, Bash and [Docker with Compose](containers.md#before-you-start). On Windows, use WSL 2. If you finished chapter 16, open your project folder and skip the clone. Otherwise start somewhere without a `flagpost` folder.

```bash
git clone --origin course https://github.com/vishalkhondre/test-first-fastapi-project.git flagpost
cd flagpost
git switch -c learn-cache refs/tags/ch-evaluation-log
```

```bash
git fetch course --tags
git status --short
git diff --exit-code refs/tags/ch-evaluation-log HEAD -- . ':(exclude)README.md' ':(exclude)LICENSE'
git rev-parse --verify refs/tags/ch-faster-pipeline
docker buildx version
```

Expect a clean tree apart from a deliberate port change, a commit starting with `7d84ee6` and a Buildx version. Review unexpected differences before continuing. Buildx is the Docker tool we’ll use to ask the build engine, BuildKit, to show its work.

For the optional hosted exercise, use your own [practice repository](continuous-integration.md#1-give-yourself-somewhere-to-push). Check your [Actions allowance](https://docs.github.com/en/billing/concepts/product-billing/github-actions) first. Two runs use runner time, image artifacts and cache storage. You can follow the worked runs below without pushing anything.

## Where we are

Our development image needs pytest and Ruff. The release image needs to run the API and apply migrations. It also contains `uv`, the program we used to install packages. Once the packages are in place, neither of those jobs needs it.

We’ll keep two questions separate. What should ship? Which work can the next build reuse?

{{figure cache | Follow the two paths out of base. The uv executable stays in the upper stage. Only the installed environment crosses into the lower one.}}

## 1. Write a test for the image

Create `check-image.sh` in the project root. Give it an image name as its first argument. Run Python inside that image and check the working directory contains the app and migration files. Check the user ID is 10001 and both Alembic and Uvicorn are available. Fail if the shell could find pytest, Ruff, uv or uvx on the executable search path.

{{solution ch-faster-pipeline check-image.sh | Compare the image check}}

The lines between `<<'PY'` and the final `PY` are the Python program. The shell sends them to Docker. The `-i` option keeps standard input open so `python -` can read them. Put the closing `PY` at the start of its line.

There’s no project folder mounted here. The check sees the files in the image. It runs without a network and doesn’t need Postgres. It checks which commands are available on `PATH`. It can’t tell us whether the server will start or whether a migration works. The deploy job still does that.

Build the old image and run the check.

```bash
docker build -f Dockerfile.release -t flagpost:before17 .
sh check-image.sh flagpost:before17
```

{{output faster-pipeline/red}}

This is the failure we wanted. If you see a missing file or a Docker error instead, fix that first. Removing the line that copies `uv` would break the install. We need it for only part of the build.

## 2. Separate installation from the running app

Leave `Dockerfile` alone. Rewrite `Dockerfile.release` using three named stages. Each `FROM` starts a stage.

1. **base** sets up Python, the working directory and the environment variables the other two stages share.
2. **dependencies** starts from `base`, brings in `uv` and installs the locked packages into `/opt/venv`. Keep `--no-dev` so test tools stay out. We run the app from its source folder, so `--no-install-project` skips installing Flagpost itself.
3. **runtime** starts from `base` again. Copy `/opt/venv` from `dependencies`, then copy the migration files and application from the project. Keep the existing user and start command.

{{solution ch-faster-pipeline Dockerfile.release | Compare the three stages}}

Why keep the same path? Open a script such as `uvicorn` in a virtual environment and its first line may point to the interpreter by its full path. Moving the directory can break that link. Starting both stages from the same Python image also keeps compiled packages on the same Python and operating system base.

```bash
docker build --progress=plain -f Dockerfile.release -t flagpost:after17 .
sh check-image.sh flagpost:after17
```

Expect `Release image checks passed`. Keep this builder and terminal for the next step.

## 3. Change one input and watch the build

:::predict
The install line ends in `--no-cache`. If we change a Python comment, will Docker have to run `uv sync` again?
:::

Make a temporary copy of the build inputs. We’ll change only that copy. The final argument to `docker build` tells Docker which directory to read files from. That directory is called the build context.

```bash
scratch=$(mktemp -d)
cp -R app migrations alembic.ini pyproject.toml uv.lock .python-version Dockerfile.release .dockerignore "$scratch/"
printf '\n# Chapter 17 cache experiment\n' >> "$scratch/app/main.py"
docker build --progress=plain -f "$scratch/Dockerfile.release" -t flagpost:edit17 "$scratch"
```

Find `RUN uv sync` and read the next line with the same step number. Then find `COPY app/ app/`. Here’s an excerpt from the worked build. Your numbers can differ.

{{output faster-pipeline/cache}}

`--no-cache` belongs to uv. It controls uv’s own package cache when the installer runs. Docker can reuse the result of the whole instruction and skip starting uv at all. The installer saw the same inputs. The application copy saw a changed file.

A cache hit would be bad news if we accidentally shipped yesterday’s code. Read the file inside the new image.

```bash
docker run --rm flagpost:edit17 tail -1 app/main.py
sh check-image.sh flagpost:edit17
git status --short
```

Expect `# Chapter 17 cache experiment` and a passing image check. Your working copy of `app/main.py` should be unchanged. The temporary folder is outside the repository. You can remove that folder once you’ve finished experimenting.

## 4. Share the cache between runners

Open `.github/workflows/ci.yml`. In `package`, replace the step named `Build and save the release image` with the three steps below. Keep checkout above them and the existing artifact upload below them. Leave `check` and `deploy` alone.

{{solution ch-faster-pipeline .github/workflows/ci.yml 41-56 | Compare the replacement steps, including indentation}}

Read the steps in order.

- `setup-buildx-action` prepares a builder. The next action builds from the checked-out files in `.` using `Dockerfile.release`.
- `cache-from` asks GitHub’s cache service for earlier results under `flagpost-release`. `cache-to` saves results under the same name. `mode=max` includes intermediate stages, which is useful because `uv sync` runs in `dependencies`. It can also mean more data to transfer.
- `load: true` makes the image available to local Docker commands on this runner. The last step checks it, prints its ID and saves it for the deploy job.

The cache and the artifact have different jobs. If the cache is empty, Docker can build everything again. If the image archive is missing, the deploy job has nothing to load. We still want to deploy the exact image that passed the check.

The `check` job builds the development image as before. We’ve only changed how `package` builds the release image. No tests are skipped when the cache hits.

## Checkpoint

```bash
git add Dockerfile.release check-image.sh .github/workflows/ci.yml
git diff --cached --stat
git diff --cached refs/tags/ch-faster-pipeline -- Dockerfile.release check-image.sh .github/workflows/ci.yml
```

Expect three changed files and an empty second diff for the worked solution. Review the changes before committing.

```bash
git commit -m "Check the release image and reuse dependency layers"
git status --short
```

## Try it

If you’re working locally, skip to the worked runs. To see the cache travel between two machines, make two pushes to the same new branch in your own practice repository. If you cloned the project for this chapter, [add the practice remote](continuous-integration.md#1-give-yourself-somewhere-to-push) first. If you used another name in chapter 10, substitute it for `practice` below.

```bash
git remote get-url --push practice
git status --short
```

Check that the URL belongs to your practice repository and the working tree is clean. Fetch the branch list and review the commits your practice repository doesn’t already have.

```bash
git fetch practice
git log --oneline HEAD --not --remotes=practice
git branch --list cache-practice
git ls-remote --heads practice refs/heads/cache-practice
```

Continue only if the last two commands succeed without printing any branches. If either lists a branch, choose a fresh name throughout this exercise. This temporary branch keeps the experiment out of your course work.

```bash
git switch -c cache-practice
git push practice HEAD:refs/heads/cache-practice
```

Open **Actions → Flagpost checks → package → Build the release image**. Look for `sending cache export`. Wait for the run to finish successfully before you push again. Otherwise the next runner might look for a cache that’s still being uploaded.

```bash
printf '\n\n# Chapter 17 cache experiment\n' >> app/main.py
git diff -- app/main.py
git add app/main.py
git commit -m "Check cache reuse after a comment change"
git push practice HEAD:refs/heads/cache-practice
git switch -
git status --short
```

You’re back on your course branch. The comment stays on `cache-practice`. In the second run, look for `RUN uv sync` in the **package** job. Did the matching step number say `CACHED`? Did the app copy run again? Compare the image ID in **Check and save the release image** with the one printed by **Load the saved image and deploy** in that same run.

## Worked runs

In the [first run](https://github.com/vishalkhondre/test-first-fastapi-project/actions/runs/47105675348), Docker ran the installer and exported the cache. The export alone took 13.5 seconds. Our [first attempt at the edit](https://github.com/vishalkhondre/test-first-fastapi-project/actions/runs/47105998402) stopped before packaging. Ruff wanted two blank lines after the function. That’s why the hosted command adds two newlines before the comment.

In the [corrected run](https://github.com/vishalkhondre/test-first-fastapi-project/actions/runs/47106206728), the new runner reported `CACHED` for `uv sync` and copied the changed app. Here’s what the package logs showed.

| What we timed | First build | After the edit |
| --- | --- | --- |
| Release build step | About 25 seconds | About 12 seconds |
| Installing dependencies | 1.0 second | Cached |
| Sending the cache export | 13.5 seconds | 2.3 seconds |

We measured the build step from the start of the build action to the start of the image check. Both rows below it are included in that time. Skipping a one-second install can’t explain a 13-second difference. Most of the gap was in sending the cache.

A shorter install step doesn’t guarantee a shorter pipeline. Downloading layers, exporting the cache and moving the release archive all take time. Compare several similar runs before deciding whether the saved work is worth it.

## If it failed

- **The image check still finds uv.** Check that the last stage starts with `FROM base AS runtime`. Starting from `dependencies` would bring the installer along.
- **Docker can’t find the image after the build.** Check `load: true` and compare the tag with `flagpost:$GITHUB_SHA`. Run the image check in the same job that built it.
- **The second install runs again.** Check the branch, cache scope and first export. Look for an earlier change to the Python image, dependency files or install command. A cache entry can also expire or be evicted. See [Docker’s GitHub Actions cache guide](https://docs.docker.com/build/cache/backends/gha/).
- **The comment is missing.** Check the last argument of the experimental build. It should point to `"$scratch"`. The `-f` option selects the Dockerfile, while the final argument selects the files available to `COPY`.

## Check yourself

<!-- course-check -->
### If we update the lockfile, should Docker skip the install?

A change to the lockfile contents changes an input to the install. Docker needs a matching result for those inputs or it must run the installer again.

### Could we drop the image archive now that we have a cache?

The deploy job still loads the checked image from that archive. Rebuilding from a cache would give us another build to verify.

### What would happen if we copied the whole app before installing packages?

Changing a comment could invalidate the layer before the install. Docker would have to look for a result built with that changed input, even though the packages stayed the same.
<!-- /course-check -->

## Next

You’ve finished the last build chapter. [Chapter 18](command-reference.md) brings the commands together so you can find the one you need without retracing the whole course.
