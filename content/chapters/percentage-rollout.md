---
outcome: you’ll start with 10 of 100 buckets, then add one without moving anyone out of the trial.
checkpoint: ch-percentage-rollout
previous: ch-targeting-rules
---

A customer puts a book in their basket and opens the new checkout. They go back to change the quantity. When they return, they see the old checkout.

That can happen if you pick a random number every time someone opens the page. The team wanted to try the new design with 10% of customers. Picking 10% of requests answers a different question.

Let’s give each customer a number they’ll keep, even when the server restarts.

## Before you start

Allow about 50 minutes. Use Git, Bash, curl and [Docker Compose](containers.md#before-you-start). On Windows, use WSL 2. If you finished [chapter 13](targeting-rules.md), open your project folder and skip the clone. Otherwise start in a directory that doesn’t contain a folder named `flagpost`.

```bash
git clone --origin course https://github.com/vishalkhondre/test-first-fastapi-project.git flagpost
cd flagpost
git switch -c learn-rollout refs/tags/ch-targeting-rules
```

Check your starting files and fetch the new checkpoint.

```bash
git fetch course --tags
git status --short
git diff --exit-code refs/tags/ch-targeting-rules HEAD -- . ':(exclude)README.md' ':(exclude)LICENSE'
git rev-parse --verify refs/tags/ch-percentage-rollout
```

Expect a clean working tree and a commit starting with `6877635`. Review unexpected differences before you continue. If you changed the development port, use your port in the `url` line below.

Use a fresh local practice project. Tests reset the tables in `flagpost_test`. We’ll migrate `flagpost` with a row already in it. Keep this terminal open and save the printed project name.

If you cloned the checkpoint for this chapter, change the web port mapping in `compose.yaml` from `"8000:8000"` to `"127.0.0.1:8000:8000"` before starting the services. This keeps the practice API on your computer. A local port edit can appear in Git status or checkpoint comparisons.

```bash
export COMPOSE_PROJECT_NAME="flagpost_14_$(date +%s)_$$"
echo "$COMPOSE_PROJECT_NAME"
docker compose up -d --build --wait
docker compose exec -T web alembic upgrade head
docker compose exec -T web pytest -q
```

Expect `36 passed`. Before editing the code, create a staff flag with the chapter 13 app.

```bash
url=http://127.0.0.1:8000/flags
curl -i "$url" -H 'Content-Type: application/json' -d '{"key":"existing-demo","enabled":true,"target_group":"staff"}'
```

Look for `201`. If you see `409`, check the project name. Start with a fresh practice database before moving on.

## Where we are

The switch and the group rule still get the first say. If the flag is off, nobody gets the new checkout. If it’s for staff, a request marked `guest` still gets the old checkout at 100%.

We’ll split the eligible audience into 100 numbered groups, called **buckets**. They run from 0 to 99. At 10%, buckets 0 through 9 get the feature.

{{figure rollout | Watch bucket 10. Raising the percentage changes which buckets get in. The users stay where they are.}}

Here’s how we’ll assign a bucket.

1. Join the flag key and a stable user ID with a colon. For our first example, that gives `checkout-demo:u3`.
2. Encode the text as UTF-8. Use SHA-256 to turn those bytes into a fixed sequence of 32 bytes.
3. Read the result as one big integer, most significant byte first. Take the remainder after dividing by 100.

For `checkout-demo`, user `u3` gets 9 and `u24` gets 10. The percentage never goes into the calculation. Change the percentage and the numbers stay put. Include the flag key so different features can have different audiences.

**10% describes the share of buckets.** You won’t necessarily get exactly ten people out of the first hundred. Several people can land in the same bucket. Someone who visits fifty times still counts as one user if the shop supplies the same ID.

Use made-up IDs throughout the exercise. Query strings can end up in logs. Don’t put names, email addresses or credentials in them. A caller can choose a different ID, so these decisions can’t establish access rights.

## 1. Ask the API to expand a rollout

Start in `tests/test_flags_api.py`. Keep the previous tests. Try writing a test that creates an enabled flag, changes its percentage and evaluates the same two users after each change.

| Rollout | u3, bucket 9 | u24, bucket 10 |
| --- | --- | --- |
| 10% | In | Out |
| 11% | In | In |
| 0% | Out | Out |

Then try a staff-only flag. What happens to a guest in bucket 9? Finally, send invalid percentages. Check that PATCH leaves the existing value alone.

Append the worked tests after two blank lines if you want to match the checkpoint exactly. Keep just one copy of each test.

{{solution ch-percentage-rollout tests/test_flags_api.py 197-249 | Compare the rollout, group and validation tests}}

```bash
docker compose exec -T web pytest -q
```

{{output percentage-rollout/red}}

The chapter 13 API rejects a valid rollout because it doesn’t recognise the field yet. Look at the last test too. The old API already rejects invalid inputs, but when the test reads the flag back, the response has no `rollout` field. That’s where the `KeyError` comes from.

## 2. Pin down the boundary

Create `tests/test_rollout.py`. Use the four known examples in the first test to catch an accidental change to the calculation. If you computed the expected bucket by calling the same function you’re testing, the test could pass even after every assignment changed.

{{solution ch-percentage-rollout tests/test_rollout.py | Compare the 16 decision and bucket cases}}

Read the two cases for `u24` together. The same user is out at 10% and in at 11%.

:::predict
Which comparison lets exactly ten buckets through at 10%? Try counting the numbers that satisfy `bucket <= 10` and `bucket < 10`.
:::

The first includes 0 through 10. That’s eleven buckets. We need the second comparison.

The new test imports `bucket`. Until you add that function, pytest will stop during collection. Keep the existing tests in `tests/test_evaluation.py`. They check the decisions your change must preserve.

## 3. Extend the decision function

Try adding `rollout` to `FlagState` with a default of 100. Add `user_id` as the last optional argument to `evaluate`. Then work through the rules in this order.

| First condition that applies | Answer |
| --- | --- |
| Flag missing, switched off or group check failed | Keep the chapter 13 reason and return off |
| 100% | Keep the earlier success reason, `flag_enabled` or `group_match` |
| 0% | Off with `rollout_out` |
| 1–99% and user ID missing or empty | Off with `user_missing` |
| Bucket below the percentage | On with `rollout_in` |
| Any other bucket | Off with `rollout_out` |

At 0% and 100% there’s no need to identify the user. At 100%, this also lets existing callers keep working without a user ID.

Compare your code with the complete `app/evaluation.py`. Notice the change in the group check. A matching group used to return immediately. Now a match means we can continue to the percentage check.

{{solution ch-percentage-rollout app/evaluation.py | Compare the bucket calculation and decision function}}

```bash
docker compose exec -T web pytest -q tests/test_rollout.py
```

Expect `16 passed`. Now deliberately change `< flag.rollout` to `<= flag.rollout` in the last comparison and run the same command. Two cases should fail. Look for bucket 10 at 10% and bucket 99 at 99%. Change it back to `<` and confirm all 16 pass again.

## 4. Give existing flags a default

An existing staff flag should keep working for every staff member. A default of zero would quietly turn it off. We’ll use 100 and leave the switch and target unchanged.

Replace `app/models.py`. The database constraint rejects integers outside the range even if another program writes directly to Postgres.

{{file ch-percentage-rollout app/models.py}}

Create `migrations/versions/91cd0a3f728b_add_rollout.py`. Keep both earlier migrations.

{{file ch-percentage-rollout migrations/versions/91cd0a3f728b_add_rollout.py}}

The default on the database column gives existing rows a value. The default in the Python decision object covers callers that construct `FlagState` directly. Neither can substitute for the other.

```bash
docker compose exec -T web alembic upgrade head
docker compose exec -T web alembic check
```

Look for the upgrade to `91cd0a3f728b` and no new upgrade operations. A downgrade drops the saved percentages. If you ever return to an older app, first switch off every enabled flag with a rollout below 100%, including flags set to 0%. Old code won’t enforce the percentage.

## 5. Accept a percentage and a user ID

Replace `app/schemas.py`.

{{file ch-percentage-rollout app/schemas.py}}

`Rollout` gives the same validation rule to POST and PATCH. It accepts a whole number from 0 to 100. The string `"10"`, a fraction and a Boolean all fail. On POST, leaving the percentage out means 100. On PATCH, you can send either `{"enabled":false}` or `{"rollout":10}`. Send them separately. Both request models reject extra fields.

**Set the percentage before you switch a flag on.** Suppose a flag is off and its saved rollout is 100%. If you enable it first, everyone who qualifies could see the feature until the second request arrives. Set it to 10%, check the saved value, then enable it.

In `app/api/flags.py`, update the schema import, the PATCH handler and the evaluation route. The create handler already passes validated values to the model.

{{solution ch-percentage-rollout app/api/flags.py | Compare the complete router}}

The route reads `user_id` from the query string. It doesn’t store customer IDs in the flag table. The shop must supply the same ID each time. The strings `u3` and `U3` are different inputs.

```bash
docker compose exec -T web sh check.sh
```

Expect `60 passed`. That’s 36 earlier tests, eight API cases and 16 new unit cases. The [tests-only commit](https://github.com/vishalkhondre/test-first-fastapi-project/actions/runs/47099740753) stopped the pipeline. The [implementation run](https://github.com/vishalkhondre/test-first-fastapi-project/actions/runs/47099864902) reached 98.91% coverage.

## 6. Check the migration and restart the server

```bash
docker compose restart web
```

Wait for the app to answer. The first command below retries while the server starts.

```bash
curl -fsS --retry 12 --retry-all-errors --retry-delay 1 "$url"
curl -i "$url/existing-demo"
curl -i "$url/existing-demo/evaluation?group=staff"
```

Check for `"rollout":100`, `"target_group":"staff"` and the reason `group_match`. There’s no user ID in the request. If the rollout field is missing, stop and check which server you’re calling. Use the development port, not the release image on 8011.

Now create a separate flag. Use the exact key below so the example buckets match yours.

```bash
curl -i "$url" -H 'Content-Type: application/json' -d '{"key":"checkout-demo","enabled":true,"rollout":10}'
```

Only continue if you get `201` and the response shows `"rollout":10`. Don’t change a flag someone else created.

```bash
flag="$url/checkout-demo"
curl -i "$flag/evaluation?user_id=u3"
curl -i "$flag/evaluation?user_id=u24"
```

Expect `rollout_in` for `u3` and `rollout_out` for `u24`. Write down both results. Now restart the web process.

```bash
docker compose restart web
```

```bash
curl -fsS --retry 12 --retry-all-errors --retry-delay 1 "$url"
curl -i "$flag/evaluation?user_id=u3"
curl -i "$flag/evaluation?user_id=u24"
```

Both answers should match your notes. The new process didn’t need a list of people who had already seen the feature. It calculated the same numbers from the same inputs.

## Try it

Increase the rollout by one percentage point. Predict the two answers before you ask again.

```bash
curl -i -X PATCH "$flag" -H 'Content-Type: application/json' -d '{"rollout":11}'
curl -i "$flag/evaluation?user_id=u3"
curl -i "$flag/evaluation?user_id=u24"
```

Both users should now get `rollout_in`. Try the two endpoints of the range without a user ID.

```bash
curl -i -X PATCH "$flag" -H 'Content-Type: application/json' -d '{"rollout":0}'
curl -i "$flag/evaluation"
curl -i -X PATCH "$flag" -H 'Content-Type: application/json' -d '{"rollout":100}'
curl -i "$flag/evaluation"
```

You should get `rollout_out` and then `flag_enabled`. The flag stayed enabled throughout. Setting the rollout to zero excluded every bucket. Switching the flag off would have given you `flag_disabled` instead.

## If it failed

- **The same user keeps changing sides.** Compare the exact flag key and ID, including case. Check that the input contains just the key, a colon and the ID. Don’t use a random draw or Python’s built-in string `hash()`, which can change between processes.
- **Every staff member gets in at 10%.** Check for an early return from the group match. Save the reason and continue to the rollout check.
- **The API says the column is missing.** Check `docker compose exec -T web alembic current` in the project where you started the database. Tests build their own tables, so they may pass even if the development migration is missing.
- **PATCH returns 422.** Use an integer without quotes. Send one field at a time and check that the router accepts both request models.
- **Your shell has lost the variables.** Export the saved Compose project name again and repeat the `url=` and `flag=` lines in the same terminal.

## Checkpoint

```bash
git add app/evaluation.py app/models.py app/schemas.py app/api/flags.py migrations/versions/91cd0a3f728b_add_rollout.py tests/test_rollout.py tests/test_flags_api.py
git diff --cached --stat
```

Expect seven changed files. Then commit and compare.

```bash
git commit -m "Roll out a flag to a stable share of eligible users"
git diff --exit-code refs/tags/ch-percentage-rollout HEAD -- . ':(exclude)README.md' ':(exclude)LICENSE'
git status --short
docker compose down
```

Expect a clean working tree. The worked solution should match apart from a deliberate port edit. If you wrote your own version, review the differences against the boundary cases.

## Check yourself

<!-- course-check -->
### Why leave the percentage out of the hash?

Changing it would give users new buckets. Some of the first people to get the feature could lose it when you expanded the rollout.

### Can a request marked guest pass a staff-only rule at 100%?

No. The group check runs first. The percentage applies only to requests that pass it. Flagpost takes the caller’s word for the group.

### Why keep the known bucket numbers in tests?

Replacing the algorithm could change who sees a feature even if the overall percentage stayed the same. Fixed examples help catch that change.
<!-- /course-check -->

## Next

We used a real database to check that a changed percentage survives another request. In [chapter 15](test-doubles.md) you’ll decide when a simpler stand-in can answer a test’s question and when it would hide the very problem you want to catch.
