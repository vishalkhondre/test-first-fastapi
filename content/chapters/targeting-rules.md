---
outcome: you’ll let staff try the new checkout while everyone else keeps the old one, then check what happens when the shop forgets to send a group.
checkpoint: ch-targeting-rules
previous: ch-update-and-delete
---

The checkout team has fixed the payment problem. They’d like the people who work at the shop to try the fix before customers see it.

Right now, switching `new-checkout` on gives everyone the new screen. How can we give two people different answers without changing the flag between requests?

We’ll save one group on the flag and ask the shop to tell us which group each visitor belongs to.

## Before you start

Allow about 45 minutes. Use Git, Bash, curl and [Docker Compose](containers.md#before-you-start). On Windows, use WSL 2. If you finished [chapter 12](update-and-delete.md), open your project folder and skip the clone. Otherwise start in a directory that doesn’t contain a folder called `flagpost`.

```bash
git clone --origin course https://github.com/vishalkhondre/test-first-fastapi-project.git flagpost
cd flagpost
git switch -c learn-targeting refs/tags/ch-update-and-delete
```

```bash
git fetch course --tags
git status --short
git diff --exit-code refs/tags/ch-update-and-delete HEAD -- . ':(exclude)README.md' ':(exclude)LICENSE'
git rev-parse --verify refs/tags/ch-targeting-rules
```

Expect a clean working tree, no unexpected differences and a commit starting with `08521da`. If you chose another host port in an earlier chapter, keep it and adjust the `url` line below.

Use a fresh local practice project. The tests reset the tables in `flagpost_test`. The migration will change `flagpost`. Keep this terminal open and save the printed project name.

If you cloned the checkpoint for this chapter, change the web port mapping in `compose.yaml` from `"8000:8000"` to `"127.0.0.1:8000:8000"` before starting the services. This keeps the practice API on your computer. A local port edit can appear in Git status or checkpoint comparisons.

```bash
export COMPOSE_PROJECT_NAME="flagpost_13_$(date +%s)_$$"
echo "$COMPOSE_PROJECT_NAME"
docker compose up -d --build --wait
docker compose exec -T web alembic upgrade head
docker compose exec -T web pytest -q
```

Expect `24 passed`. Before you edit any files, create a flag using the old API. We’ll need it to check the migration.

```bash
url=http://127.0.0.1:8000/flags
curl -i "$url" -H 'Content-Type: application/json' -d '{"key":"existing-demo","enabled":true}'
```

Look for `201`. If you see `409`, check the project name. Don’t change an existing database just to make the example work.

## Where we are

Two names look similar, but they come from different places.

- `target_group` belongs to the flag. You set it when you create the flag. It stays in Postgres.
- `group` belongs to one request. The shop sends it when it asks Flagpost for a decision. The next request can supply a different value.

{{figure target | All three requests read the same row. Only the group in the request changes.}}

For this exercise, anyone can type `?group=staff`. That makes it useful for testing a screen. **Never use this decision to grant access to staff records or other private data.** Flagpost doesn’t verify who made the request.

## 1. Show what goes wrong today

Start with an API test. Create an enabled flag with `target_group` set to `staff`. Ask for a decision as a staff member, as a guest and without a group. Check the reason in every case.

Now try creating the flag with an empty target. Try again with a spelling mistake, `target_grop`. If the app ignores that field, an enabled flag meant for staff could reach everyone.

Append the two test functions below to `tests/test_flags_api.py` after two blank lines. If you wrote your own, compare them first and keep just one set.

{{solution ch-targeting-rules tests/test_flags_api.py 160-194 | Compare the five API cases}}

```bash
docker compose exec -T web pytest -q
```

{{output targeting-rules/red}}

All five new cases fail. The old request model ignores fields it doesn’t recognise. Even the staff case fails because the old route says `flag_enabled`. That tells us nothing about whether it checked the group.

## 2. Decide which rule wins

Suppose the team turns the flag off in the middle of the trial. A staff member refreshes the page.

:::predict
Should matching the group switch the feature back on? Which reason would help the team understand the result?
:::

The switch wins. Read the table from the top and stop at the first matching row.

| First condition that applies | Show new checkout? | Reason |
| --- | --- | --- |
| No flag exists | No | `flag_not_found` |
| The switch is off | No | `flag_disabled` |
| The flag has no target | Yes | `flag_enabled` |
| The request omitted the group | No | `group_missing` |
| The group differs from the target | No | `group_mismatch` |
| The group matches | Yes | `group_match` |

The third row matters for every flag you created before this chapter. If there’s no target, an enabled flag should still work for everyone.

Replace `tests/test_evaluation.py` with the following. The original three tests stay. The new function runs once for each row in its list of examples.

{{solution ch-targeting-rules tests/test_evaluation.py | Compare the decision tests}}

Look at the second and third examples. Both use a disabled flag. One supplies the right group and the other leaves it out. Together they tell us whether the switch wins in both situations.

## 3. Make the decision tests fail for the right reason

The tests pass an extra value into `FlagState` and `evaluate`. If you run them now, Python can’t build the new examples. Start by accepting the inputs. Leave the old decision logic alone.

In `app/evaluation.py`, add this line immediately after `enabled: bool` in `FlagState`. Leave `Decision` unchanged.

```python
    target_group: str | None = None
```

Change only the first line of the `evaluate` function.

```python
def evaluate(flag: FlagState | None, group: str | None = None) -> Decision:
```

```bash
docker compose exec -T web pytest -q tests/test_evaluation.py
```

Expect `3 failed, 7 passed`. The old function can now accept both inputs, but it still says `flag_enabled` for every enabled flag. The three examples with an enabled, targeted flag expose that mistake.

Try implementing the table from step 2. Keep the rule independent of FastAPI and Postgres. Then compare your file with this one.

{{solution ch-targeting-rules app/evaluation.py | Compare the complete decision function and its inputs}}

```bash
docker compose exec -T web pytest -q tests/test_evaluation.py
```

Expect `10 passed`. The rule works when you give it Python values. The app still needs a place to save the target.

## 4. Keep the flags you already have

Replace `app/models.py`. The new column is `target_group`. The `str | None` annotation lets the column hold a group name or SQL `NULL`.

{{file ch-targeting-rules app/models.py}}

Editing the model won’t change an existing table. Create `migrations/versions/7d3b21f6c9a4_add_target_group.py` with this revision. Keep the original migration.

{{file ch-targeting-rules migrations/versions/7d3b21f6c9a4_add_target_group.py}}

`down_revision` points to the migration that created the table. The upgrade adds a nullable column without a default. Existing rows get `NULL`, which means there’s no targeting restriction. An empty string would be a different value.

```bash
docker compose exec -T web alembic upgrade head
docker compose exec -T web alembic check
```

Look for the upgrade from `cf5c84ed4d84` to `7d3b21f6c9a4` and no new upgrade operations. Don’t run the downgrade as a way to switch targeting off. It removes the column and every saved target.

## 5. Connect the request to the rule

Replace `app/schemas.py`.

{{file ch-targeting-rules app/schemas.py}}

`FlagCreate` now rejects unknown fields. That catches `target_grop` and also changes what happens to any other unexpected field an older caller sends. If you omit `target_group` or send `null`, the flag has no target. A supplied name follows the flag key rules, including the 2 to 64 character limit.

`FlagRead` includes the target so the team can check what was saved. The chapter 12 PATCH route still changes only `enabled`. This version sets the target at creation time.

In `app/api/flags.py`, replace the final evaluation route, starting at its decorator and continuing to the end of the file. Leave the earlier routes alone.

{{solution ch-targeting-rules app/api/flags.py 66-77 | Compare the evaluation route}}

FastAPI reads `key` from the path. It reads `group` from the query string because it’s a simple string parameter outside the path. The default `None` lets the caller leave it out. The route gets `target_group` from the database row, then passes the state and the caller’s group to `evaluate`.

There’s no change to the POST handler. It already passes the validated fields from `payload.model_dump()` into `Flag`.

```bash
docker compose exec -T web sh check.sh
```

Expect `36 passed` with the worked examples. We added seven unit cases and five API cases. The [first pipeline run](https://github.com/vishalkhondre/test-first-fastapi-project/actions/runs/47097388253) stopped before packaging. The [completed implementation](https://github.com/vishalkhondre/test-first-fastapi-project/actions/runs/47097494619) reached 98.65% coverage.

## 6. Check the old flag first

Restart the development web service to load all your edits.

```bash
docker compose restart web
```

Give the server a few seconds to start. If the first request can’t connect, refresh [the health check](http://127.0.0.1:8000/health) on your chosen port until it answers, then repeat the two requests.

```bash
curl -i "$url/existing-demo"
curl -i "$url/existing-demo/evaluation?group=guest"
```

Look for `"target_group":null` in the record and `flag_enabled` in the decision. This is why we saved the flag before changing the model. The regular tests create fresh tables, so they can’t tell us what happened to a row from chapter 12.

**Check the version before you create a targeted flag.** If the record omits `target_group` entirely, stop. The old app ignores this field and treats an enabled flag as on for everyone. Check that you’re using the updated development server. If you ever switch back to the older code, turn off targeted flags first. The old code won’t honour their saved targets.

## Try it

Create a second flag and check that the response says `201` and includes `"target_group":"staff"`.

```bash
curl -i "$url" -H 'Content-Type: application/json' -d '{"key":"checkout-demo","enabled":true,"target_group":"staff"}'
```

If the key is already taken, stop and use a fresh practice project. Only change a flag you created for this exercise.

```bash
curl -i "$url/checkout-demo/evaluation?group=staff"
curl -i "$url/checkout-demo/evaluation?group=guest"
curl -i "$url/checkout-demo/evaluation"
curl -i "$url/checkout-demo/evaluation?group=Staff"
```

All four requests should return `200`. Look for `group_match`, `group_mismatch`, `group_missing` and `group_mismatch`, in that order. The comparison is case-sensitive. A missing query parameter gives Python `None`. Passing `?group=` gives it an empty string, which won’t match `staff`.

Now switch off the flag and ask again as a staff member.

```bash
curl -i -X PATCH "$url/checkout-demo" -H 'Content-Type: application/json' -d '{"enabled":false}'
curl -i "$url/checkout-demo/evaluation?group=staff"
```

Look at the PATCH response first. It should show `"enabled":false` and `"target_group":"staff"`. The next response should say `flag_disabled`. The team can stop the trial without losing its targeting rule.

## If it failed

- **Pytest stops during collection.** Check that you added `target_group` to `FlagState` and gave it a default. Pytest creates the example objects when it imports the test file.
- **The tests pass but the running API says the column is missing.** Run `docker compose exec -T web alembic current`. The development database should be at `7d3b21f6c9a4`. Check the project name before applying the migration.
- **Guests still see the feature.** Read the saved flag. If its target is null, check the POST body and the creation schema. If the target says `staff`, check that the route copies it into `FlagState`.
- **The curl commands can’t connect.** Check `docker compose logs web`. If you changed terminals, export the saved Compose project name again and repeat the `url=` line. Use the development port, not the chapter 11 release port.

## Checkpoint

```bash
git add app/evaluation.py app/models.py app/schemas.py app/api/flags.py tests/test_evaluation.py tests/test_flags_api.py migrations/versions/7d3b21f6c9a4_add_target_group.py
git diff --cached --stat
```

Expect seven changed files. Commit and compare them with the checkpoint.

```bash
git commit -m "Target a flag to one group and preserve existing decisions"
git diff --exit-code refs/tags/ch-targeting-rules HEAD -- . ':(exclude)README.md' ':(exclude)LICENSE'
git status --short
docker compose down
```

Expect a clean working tree. The worked solution should match apart from a deliberate port edit. If you kept your own code, review the differences against the decision table.

## Check yourself

<!-- course-check -->
### What’s the difference between a missing target and a missing group?

A missing target means an enabled flag is open to everyone. A missing group means the caller left out a value. That matters only when the flag has a target.

### Why does the disabled check come before the group comparison?

A staff match must never turn a disabled flag back on. Checking the switch first also gives the team the right reason.

### Why can’t the shop use group=staff to protect a private page?

The caller supplies the group. This example doesn’t establish anyone’s identity or permissions.
<!-- /course-check -->

## Next

What if the team wants to try the new checkout with 10% of customers? In [chapter 14](percentage-rollout.md) you’ll make sure the same customer gets the same answer when they refresh the page.
