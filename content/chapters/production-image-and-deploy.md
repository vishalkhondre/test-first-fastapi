---
outcome: you’ll build a release image, deploy it on a temporary GitHub runner and check the running API over HTTP.
checkpoint: ch-production-image-and-deploy
previous: ch-continuous-integration
---

Your tests passed on GitHub. You send the image to a teammate. They start it without your project folder. Will it find the app? Can it create the tables? Can they reach it from a browser?

So far, Docker has mounted your project folder over `/app`. That’s handy while you edit the code. It can also hide a file you forgot to put in the image.

Let’s run Flagpost on a machine that has to use the files we shipped.

## Before you start

Allow about 45 minutes. You’ll need [Docker with Compose](containers.md#before-you-start), Git, curl and Bash. On Windows, use WSL 2. Leave port `8011` free.

You’ll have two places to run the service.

- **Your computer.** Open the health check at `http://127.0.0.1:8011/health` while the containers run. You can leave it running for practice.
- **A temporary GitHub runner.** Your pipeline will start the API, send two requests and stop it. The runner’s address won’t work in your browser.

Flagpost has no sign-in. The database password in this exercise is for local practice only. Keep the API bound to the loopback address. Don’t put this setup on the public internet.

For the hosted steps, use the practice repository from [chapter 10](continuous-integration.md#1-give-yourself-somewhere-to-push). Check your [Actions allowance](https://docs.github.com/en/billing/concepts/product-billing/github-actions) first. Each push now uses up to three runners and stores an image archive for one day. If you’d prefer to stay local, follow the build and use the [worked deployment](#worked-deployment) instead of pushing.

### Check your starting point

If you finished chapter 10, open your project folder. Otherwise start in a directory where `flagpost` doesn’t exist.

```bash
git clone --origin course https://github.com/vishalkhondre/test-first-fastapi-project.git flagpost
cd flagpost
git switch -c learn-deploy refs/tags/ch-continuous-integration
```

Check the files and fetch the new tag.

```bash
git fetch course --tags
git status --short
git diff --exit-code refs/tags/ch-continuous-integration HEAD -- . ':(exclude)README.md' ':(exclude)LICENSE'
git rev-parse --verify refs/tags/ch-production-image-and-deploy
docker compose ls -a
docker volume ls --filter name=flagpost-release
```

Expect a clean working tree, no unexpected differences and a commit ID starting with `0ddb595`. A port change in the development Compose file is fine. The exercise uses the project name `flagpost-release`. If another project or volume already uses that name, stop and identify it first. Don’t run migrations against an unfamiliar database.

## Where we are

Chapter 10 tested a development image. This time a second job will build a release image from the same commit. A third job will load it on another machine.

{{figure deploy | The tests and the HTTP checks answer different questions. Only the last job runs the release image.}}

The 17 tests still use the development setup. We’ll check the release image by making real requests through its published port. A short check like this is often called a **smoke test**.

## 1. Decide what belongs in the image

Create `Dockerfile.release` beside `Dockerfile`. Keep the existing file for development.

{{file ch-production-image-and-deploy Dockerfile.release}}

Read the `COPY` lines as a packing list. Docker gets the package files first. Then it gets the app and everything Alembic needs to upgrade the database. There’s no test directory or copy of the whole project.

`--no-dev` leaves out pytest and Ruff. Both tools belong in the check job. The release still needs Alembic because we’ll use the same image to run the migration.

`USER 10001:10001` runs subsequent container commands as a non-root user. The server starts without `--reload`. Saving a Python file on your computer won’t change this running copy.

## 2. Give the release its own database

Create `compose.release.yaml`. This is a complete Compose file. We’ll pass it explicitly so Docker doesn’t use the development file.

{{file ch-production-image-and-deploy compose.release.yaml}}

The database has a named volume. The web service has no source mount and no `build` instruction. You supply the image tag through `RELEASE`. With `pull_policy: never`, Docker must find the image on that machine.

There are two different ports here. Inside the web container, Uvicorn listens on 8000. On your computer, Docker forwards `127.0.0.1:8011` to that port. The database has no published host port.

The database health check waits until Postgres accepts connections. The web health check calls `/health` inside the container. Remember that this route only runs `SELECT 1`. It can pass before the `flags` table exists.

:::predict
If the web health check passes, which request could still fail because we forgot to apply the migration?
:::

`GET /flags` needs the table. We’ll make that request from outside the container after startup.

## 3. Write down the deployment order

Create `deploy.sh` at the project root. Use LF line endings.

{{file ch-production-image-and-deploy deploy.sh}}

The `stack` function gives every Compose command the same project name and file. Here’s what happens when you run the script.

1. Inspect the image and print its ID. If it’s missing, stop before changing the database.
2. Start just Postgres and wait for it to be ready.
3. Run Alembic in a temporary container using the release image. `--rm` removes that container when it exits. We’ve already started the database, so we can use `--no-deps`.
4. Start the web service and wait for its health check.
5. Send two HTTP requests through the host port. With `-f`, curl fails on HTTP errors such as 404 or 500. The script prints the responses so you can check their contents.

If a migration fails, `set -e` stops the script before the web startup step. It won’t undo a migration that already succeeded. Rolling back database changes needs a separate plan.

Try an image name you haven’t built. Run the following from the folder containing `deploy.sh`.

```bash
export RELEASE="missing-$(date +%s)"
docker compose -p flagpost-release -f compose.release.yaml config --quiet
sh deploy.sh
```

The configuration check should be quiet. The script should stop at `docker image inspect` with a missing image error. A valid Compose file alone can’t tell you whether you have the image.

## 4. Send the image to another machine

Replace `.github/workflows/ci.yml` with the complete file below. Keep the `check` job from chapter 10. The new jobs start at `package` and `deploy`.

{{file ch-production-image-and-deploy .github/workflows/ci.yml}}

Follow one commit through the jobs.

**Check.** The first job builds the development image, runs the migration and calls `check.sh`. If the checks fail, `needs: check` keeps the package job from starting.

**Package.** The next runner builds the release image and tags it with the full Git commit ID. A tag is a name that can be reused. The image ID printed by `docker image inspect` tells you which image that name points to. `docker save` writes the image to an archive. We compress it with gzip and upload it as a workflow artifact called `flagpost-image`.

**Deploy.** The third runner has its own Docker installation. Checking out the repository gives it the deployment script and Compose file. It still needs the image. It downloads the archive and runs `docker load`. The script then starts Flagpost using that image. There’s no second release build here.

The last step stops the practice deployment, including after a failed check. The image archive is temporary too. Keep the Dockerfile and lockfile in Git so you can build again.

## 5. Run the release on your computer

Commit the four files before using the commit ID as an image tag.

```bash
git add Dockerfile.release compose.release.yaml deploy.sh .github/workflows/ci.yml
git diff --cached --stat
```

Expect four files. Then run the following.

```bash
git commit -m "Deploy the saved Flagpost image after checks pass"
git status --short
```

If the working tree is clean, build and start the release.

```bash
export RELEASE=$(git rev-parse HEAD)
docker build -f Dockerfile.release -t "flagpost:$RELEASE" .
sh deploy.sh
```

Docker reads the files on disk, including uncommitted changes. The tag alone can’t guarantee what went into the image.

On a fresh volume, look for these two responses at the end.

```json
{"status":"ok","database":"ok"}
```

```json
[]
```

Open [the running health check](http://127.0.0.1:8011/health) and [the list of flags](http://127.0.0.1:8011/flags). You’re using the release copy even if you still have a development server on port 8000.

## 6. Watch the pipeline deploy

If you’re staying local, skip to the [worked deployment](#worked-deployment). If you joined here or did chapter 10 without pushing, [set up your own empty repository](continuous-integration.md#1-give-yourself-somewhere-to-push) before running these commands. If you chose another remote name, use it instead of `practice`.

```bash
git remote get-url --push practice
git log -3 --oneline
```

Confirm the address belongs to your own practice repository. If you used a different remote or destination branch in chapter 10, use those names here too.

```bash
git push practice HEAD:refs/heads/ci-practice
```

Open **Actions**, select **Flagpost checks** and match the run to the commit you pushed. Open **package** and copy the `sha256:` image ID printed after the build. In **deploy**, find the ID printed by `sh deploy.sh` and compare the two. Then check the two HTTP responses and the cleanup step. You’re checking the IDs and response bodies yourself. The script prints them but doesn’t compare them.

Compare IDs within that run. Your own computer may build a different image from the same source, especially if it uses a different processor architecture.

## Worked deployment

In [the course run for commit 0ddb595](https://github.com/vishalkhondre/test-first-fastapi-project/actions/runs/47088724114), all 17 tests passed. The [package job](https://github.com/vishalkhondre/test-first-fastapi-project/actions/runs/47088724114/job/144192115605) printed the image ID below. The [deploy job](https://github.com/vishalkhondre/test-first-fastapi-project/actions/runs/47088724114/job/144192332785) printed exactly the same ID after loading the archive.

```text
sha256:54f4995c6dbeecb6d92a2bdd61b0ae7fc2e0dfa62236d067ceb428799c1c1ca5
```

Alembic applied revision `cf5c84ed4d84`. The health request returned `{"status":"ok","database":"ok"}` and the list returned `[]`. Those responses came from the release image on the deploy runner. The runner then stopped both services.

A [separate build of the same commit](https://github.com/vishalkhondre/test-first-fastapi/actions/runs/47088798517) produced an image ID beginning with `4bc8cc03`. That’s why the pipeline sends the archive instead of asking the last runner to build it again.

## Try it

Will a flag survive when you remove the containers? Use the local release from step 5. If you opened another terminal, go back to the project folder and run `export RELEASE=$(git rev-parse HEAD)` with the same commit checked out.

```bash
curl -i -H 'Content-Type: application/json' -d '{"key":"release-demo"}' http://127.0.0.1:8011/flags
docker compose -p flagpost-release -f compose.release.yaml down
sh deploy.sh
curl -i http://127.0.0.1:8011/flags/release-demo/evaluation
```

Expect `201` on the first creation. The list printed during the second deployment should now contain `release-demo`. The final request should return `200` with `enabled` set to false and the reason `flag_disabled`. The row survived in the Postgres volume. It was never part of the web image.

If you repeat this exercise, creating the same key returns `409`. You can still look up the existing flag.

## If it failed

- **Compose asks you to set RELEASE.** Export the tag again in the current terminal. Compose reads it even for `down`.
- **The image is missing after you built it.** Run `docker image ls flagpost` and compare the tag with `echo "$RELEASE"`. Check that you’re using the same Docker installation.
- **Port 8011 is busy.** The simplest fix is to free that port. Otherwise, after committing the course files, change 8011 locally in `compose.release.yaml`, both curl lines in `deploy.sh`, the browser addresses and the Try it commands. Keep the internal port at 8000. Stop the release with the command below, then undo just your port edits before comparing with the checkpoint.
- **The server won’t start.** Run `docker compose -p flagpost-release -f compose.release.yaml logs web db`. If Alembic failed, read the output from the temporary migration container in your terminal.
- **The deploy job never starts.** Open the first failed job. Check whether the tests passed and whether GitHub accepted the artifact. A failed upload leaves the next runner without an image.

## Checkpoint

```bash
git diff --exit-code refs/tags/ch-production-image-and-deploy HEAD -- . ':(exclude)README.md' ':(exclude)LICENSE'
git status --short
```

Expect a clean working tree and no unexpected differences. Your earlier development port choice may still appear. To stop the local release when you’re finished, run the following. Leave off `-v` to keep the database.

```bash
docker compose -p flagpost-release -f compose.release.yaml down
```

## Check yourself

<!-- course-check -->
### Why can’t the deploy job just use the image tag from the package job?

A tag names an image. The next runner needs the actual image files too. The archive carries them across.

### Why call both health and flags?

The health route checks a simple database query. Listing flags also needs the migrated table. Both requests go through the published port.

### If you edit a route and restart the release container, will you see the change?

No. The code is inside the image. Commit the change, build a new image, set the new release tag and run the deployment script again.
<!-- /course-check -->

## Next

The shop can create a flag, but a second POST with the same key gives it a conflict. In [chapter 12](update-and-delete.md) you’ll let the team change an existing flag and remove one they no longer need.
