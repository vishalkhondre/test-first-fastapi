---
outcome: you can find the command you need, run it in the right place and tell whether it worked.
checkpoint: ch-faster-pipeline
---

Use the quick lookup when you already have Flagpost running. If you’ve just cloned the project, start at **Open the finished project** and work down the page. For an earlier version of the service, open **Commands by chapter** and choose the chapter you were following.

## Quick lookup

Returning in a new terminal? Open the project folder and run `docker compose ls` to find your running stack. If you gave it a project name, set `COMPOSE_PROJECT_NAME` to that name with `export COMPOSE_PROJECT_NAME=your_saved_name`. Replace `your_saved_name` with the actual name. Run `docker compose ps` to check the services. For curl examples, set `base=http://127.0.0.1:8000`, using the host port shown by `docker compose port web 8000`.

| What do you need? | Where to look |
| --- | --- |
| Start the API or find its address | [Start the development services](#start-the-development-services) |
| Find out why a request failed | [Read the response and logs](#read-the-response-and-logs) |
| Run one test or the full checks | [Run the tests](#run-the-tests) |
| Try a flag and see its saved decision | [Work with a practice flag](#work-with-a-practice-flag) |
| Check the database revision or inspect rows | [Inspect the database](#inspect-the-database) |
| Build the image used by the deploy job | [Check a release image](#check-a-release-image) |
| Find an exact command from a lesson | [Commands by chapter](#commands-by-chapter) |

## Open the finished project

Use Bash with Git, curl and Docker Compose installed. On Windows, use WSL 2. These commands run from the project folder containing `compose.yaml`. If you already finished chapter 17, open that folder. To start a separate copy, run this in a directory with room for a new `flagpost-reference` folder.

```bash
git clone --origin course https://github.com/vishalkhondre/test-first-fastapi-project.git flagpost-reference
cd flagpost-reference
git switch --detach refs/tags/ch-faster-pipeline
```

Check which files you’re about to run. The tag resolves to a commit beginning with `7d84ee6`. The diff shows tracked changes since that checkpoint. The status also shows untracked files.

```bash
git rev-parse --short refs/tags/ch-faster-pipeline
git diff refs/tags/ch-faster-pipeline --stat
git status --short
```

## Start the development services

To return to a project with existing data, use the same folder and Compose project name you used earlier. For the practice session below, choose a fresh name with this command and keep this terminal open. Save the printed name if you want to return to its database later.

```bash
export COMPOSE_PROJECT_NAME="flagpost_ref_$(date +%s)_$$"
echo "$COMPOSE_PROJECT_NAME"
```

In `compose.yaml`, check the port mapping under `web`. For a fresh clone, change `"8000:8000"` to `"127.0.0.1:8000:8000"` so only your computer can reach the practice API. If you already chose a different host port, keep it in the middle. Free the development port if an earlier stack occupies it. Start both services, apply the migrations and ask the running API to check its database connection.

```bash
docker compose up -d --build --wait
docker compose exec -T web alembic upgrade head
docker compose ps
docker compose port web 8000
```

Read the host port in the last line and use it in the address below.

```bash
base=http://127.0.0.1:8000
curl -fsS "$base/health"
```

With the course port mapping, the address above returns `{"status":"ok","database":"ok"}`. If you changed the published port, set `base` to that port before running curl. `exec -T web` runs a command inside the running web container. The `-T` option lets you use it in scripts without an interactive terminal.

## Read the response and logs

```bash
curl -i "$base/flags"
docker compose logs --tail=30 web
docker compose logs --tail=30 db
```

`curl -i` includes the status line and headers. An empty list with 200 is a successful read of an empty database. If curl can’t connect, check the port and `docker compose ps`. If the server answers but reports a database error, check the web and database logs and the migration revision.

## Run the tests

For the complete check, run the same script as the CI job. The API tests reset tables in the course’s `flagpost_test` database. Use the local practice configuration.

```bash
docker compose exec -T web sh check.sh
```

At the published checkpoint, all 67 tests pass. The script also checks lint, formatting and coverage. For a shorter feedback loop, run the one test that exercises the behaviour you’re changing.

```bash
docker compose exec -T web pytest -q tests/test_flags_api.py::test_evaluate_reports_an_enabled_flag_as_on
```

The five tests in `test_doubles.py` can run in a one-off web container. Build the web image first if you’re starting here. `--no-deps` allows this command to run with Postgres stopped.

```bash
docker compose build web
docker compose run --rm --no-deps web pytest -q tests/test_doubles.py
```

## Work with a practice flag

Use the `base` address from startup. Create one flag in your local development database.

```bash
curl -i "$base/flags" -H 'Content-Type: application/json' -d '{"key":"reference-demo","enabled":true,"target_group":"staff"}'
```

Continue only after **201 Created**. A 409 means someone already created that key in this database. Use a fresh practice project before changing or deleting it.

```bash
flag="$base/flags/reference-demo"
curl -i "$flag"
curl -i "$flag/evaluation?group=staff"
curl -i "$flag/evaluation?group=guest"
```

The first request reads the saved settings. The next two ask for decisions. Look for `group_match` for staff and `group_mismatch` for guests. Now turn the flag off and evaluate it again.

```bash
curl -i -X PATCH "$flag" -H 'Content-Type: application/json' -d '{"enabled":false}'
curl -i "$flag/evaluation?group=staff"
```

Expect `flag_disabled`. To practise a percentage change, send `{"rollout":10}` in a separate PATCH. Enable the flag again and supply a user ID and the matching group when you evaluate it. [Percentage rollout](percentage-rollout.md)

Once you’ve finished with the flag you created here, delete it. Compare the last two responses.

```bash
curl -i -X DELETE "$flag"
curl -i "$flag"
curl -i "$flag/evaluation"
```

Delete returns **204** with an empty body. Reading the deleted record gives **404**. Evaluating its key gives **200** with `enabled` set to false and reason `flag_not_found`.

## Inspect the database

```bash
docker compose exec -T web alembic current
docker compose exec -T web alembic check
docker compose exec -T db psql -U postgres -d flagpost -c 'SELECT key, enabled, rollout FROM flags ORDER BY key;'
docker compose exec -T db psql -U postgres -d flagpost -c 'SELECT flag_key, enabled, reason FROM evaluations ORDER BY id DESC LIMIT 10;'
```

The current revision at this checkpoint is `b450ead71c02`. The check compares the model with the migrated database. Expect `No new upgrade operations detected.`

The first query reads current flags. The second reads recent decisions. After the practice requests, the deleted flag can still appear in earlier decisions. An unknown flag has a null key. The writer runs after the response, so repeat just the query if the newest row hasn’t appeared yet. [Evaluation log](evaluation-log.md)

## Check a release image

Run these commands from the project root. The final dot gives Docker the project files to build from. The image check runs against that image with the network disabled.

```bash
docker build -f Dockerfile.release -t flagpost:reference18 .
sh check-image.sh flagpost:reference18
```

Expect `Release image checks passed`. To inspect the cache output, add `--progress=plain` to the build. To start a practice deployment on port 8011, use the release procedure, including its migration and cleanup commands. [Production image and deploy](production-image-and-deploy.md) · [Faster pipeline](faster-pipeline.md)

## Stop the development services

```bash
docker compose down
```

This removes the practice containers and network. The named database volume stays on disk. Reuse the printed Compose project name when you start it again. Adding `-v` removes the named volume and its saved rows.

## Commands by chapter

Open a chapter below to see its Bash examples in their original order. Each group links back to the lesson with the prerequisites, expected failures and instructions for changing data. Some examples intentionally fail or remove practice data. Read the surrounding step before running one on an existing project.

{{command-examples}}

## Next

[Chapter 19](final-structure.md) walks through the finished project folder so you can find the file behind each command.
