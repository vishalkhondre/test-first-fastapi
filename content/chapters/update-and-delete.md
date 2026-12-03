---
outcome: you’ll switch a flag on and off, delete it and prove that the shop can tell the difference.
checkpoint: ch-update-and-delete
previous: ch-production-image-and-deploy
---

The new checkout went live this morning. A few customers can’t finish paying. The team wants the old screen back while they investigate.

Would you switch the flag off or delete it?

Either way, this shop will show the old checkout. But if you delete the flag, you lose its description and creation time. You also lose the distinction between “we turned it off” and “we couldn’t find it”. For a temporary fix, switch it off.

This time you’ll write more of the code yourself. Each exercise gives you the behaviour first. Open the worked solution when you’re ready to compare.

## Before you start

Allow about 40 minutes. Use Git, Bash, curl and [Docker Compose](containers.md#before-you-start). On Windows, use WSL 2.

If you finished [chapter 11](production-image-and-deploy.md), open your project folder and skip the clone. We’re back in the development setup on port 8000. The release copy on 8011 won’t pick up your edits.

If you’re joining here, start where there’s no `flagpost` folder.

```bash
git clone --origin course https://github.com/vishalkhondre/test-first-fastapi-project.git flagpost
cd flagpost
git switch -c learn-update refs/tags/ch-production-image-and-deploy
```

Check the starting files and fetch the new tag.

```bash
git fetch course --tags
git status --short
git diff --exit-code refs/tags/ch-production-image-and-deploy HEAD -- . ':(exclude)README.md' ':(exclude)LICENSE'
git rev-parse --verify refs/tags/ch-update-and-delete
```

Expect a clean working tree and a commit starting with `0e61ab4`. Check any differences before continuing. If you chose a different host port earlier, keep it and use it in the curl examples below.

**Use a fresh local practice database.** The tests reset the tables in `flagpost_test`. Use the course Compose file and keep this terminal open. The API still has no sign-in. Keep it on your own machine. To restrict the development port to your computer, use `"127.0.0.1:8000:8000"` in `compose.yaml`. Keep your chosen host port if it differs. If you just made this change, review `git diff -- compose.yaml`. When the port is the only edit, commit it separately with `git commit -m "Keep the development API local" -- compose.yaml`. That keeps the three chapter changes easy to compare.

```bash
export COMPOSE_PROJECT_NAME="flagpost_12_$(date +%s)_$$"
echo "$COMPOSE_PROJECT_NAME"
docker compose up -d --build --wait
docker compose exec -T web alembic upgrade head
docker compose exec -T web pytest -q
```

Save the printed project name. Expect `17 passed`. If port 8000 is busy, stop your previous development stack under its original project name before retrying.

## Where we are

Chapter 7 gave us a way to create a flag. Sending another POST for the same key returns a conflict. We’ll add two methods to the path we already use for reading a flag.

{{figure switch | The GET status here is for the saved record. The evaluation endpoint still returns 200 in all three states.}}

| Request | What should happen |
| --- | --- |
| `PATCH /flags/new-checkout` with `{"enabled": false}` | Return 200 and the updated flag. Keep its other fields. |
| `DELETE /flags/new-checkout` | Remove the row and return 204 with an empty body. |
| Either request for a missing key, with a valid body for PATCH | Return 404 with the same message as a missing record lookup. |

We’re deliberately limiting this update to one field. The caller must send a JSON Boolean. Sending the string `"false"`, leaving out `enabled`, passing `null` or trying to rename the key should return `422`.

## 1. Write the tests first

Open `tests/test_flags_api.py`. Keep its imports, the AnyIO marker and the earlier tests. Try adding four test functions at the end.

1. Create `new-checkout` with a description. Switch it on, then off. Compare the entire returned flag with the original, changing only `enabled`. Ask for an evaluation after each switch.
2. Use `pytest.mark.parametrize` to send four bad bodies. After each rejection, read the original flag again. Did anything change?
3. Try switching a key that doesn’t exist. Check the status and error message.
4. Create two flags. Delete one and check the response body. Read both keys, evaluate the deleted one and try deleting it again.

For the last test, use `response.content`. Calling `response.json()` on an empty body tries to decode a document that isn’t there.

{{solution ch-update-and-delete tests/test_flags_api.py 100-157 | Compare your four tests with the worked solution}}

For an exact checkpoint match, append the worked tests after two blank lines. Don’t keep two copies. If you wrote a different solution, keep it on a separate branch or save a copy before replacing it.

:::predict
The app already recognises `/flags/new-checkout`. What will it return when the path matches but the HTTP method doesn’t?
:::

```bash
docker compose exec -T web pytest -q
```

{{output update-and-delete/short}}

The first switch gets `405 Method Not Allowed`. Even the missing-key test gets 405. FastAPI hasn’t found a PATCH handler, so it hasn’t looked for the row. In the worked solution, four functions gave us seven cases because pytest runs the invalid-body test four times.

If you see an import error or a connection error, fix that first. You want the new requests to reach FastAPI.

## 2. Accept only the change we intend

Open `app/schemas.py`. Try adding a model called `FlagSwitch`. You already have the imports you need.

- Make `enabled` required. A default of `False` would make an empty JSON object `{}` switch the feature off.
- Ask Pydantic to accept only a Boolean for this field. Try `Field(strict=True)`.
- Set `extra="forbid"` in `ConfigDict`. If someone sends a new key along with the switch, reject the whole request.

{{solution ch-update-and-delete app/schemas.py 30-33 | Compare your FlagSwitch model}}

Append the model after two blank lines. We haven’t changed the database structure. The `enabled` column already exists, so there’s no migration to write.

## 3. Share the lookup and add the routes

In `app/api/flags.py`, find `read_flag`. It already does the lookup and raises the right error. Move that part into a helper called `require_flag`. Have the existing GET route call it.

Now write the two handlers. Use the existing router prefix. The paths in your decorators should be `"/{key}"`.

**PATCH.** Ask the helper for the row. Assign `payload.enabled` directly, commit, refresh the row and return it using the `FlagRead` response model. Avoid `if payload.enabled` before the assignment. That would skip the very change the checkout team needs.

**DELETE.** Ask for the row, await `session.delete(flag)` and commit. Return an empty `Response` with status 204. Import `Response` from FastAPI and `FlagSwitch` from the schemas module.

**Evaluation.** Leave this route alone. If it used `require_flag`, a missing flag would raise 404 before the decision function had a chance to explain why the flag is off.

{{solution ch-update-and-delete app/api/flags.py | Compare the complete router, including the imports}}

Run the same tests again. Then run the full set of checks from chapter 9.

```bash
docker compose exec -T web pytest -q
docker compose exec -T web sh check.sh
```

With the worked tests, expect `24 passed`. The [verified run](https://github.com/vishalkhondre/test-first-fastapi-project/actions/runs/47095491878) measured 98.47% coverage. The [earlier run with just the tests](https://github.com/vishalkhondre/test-first-fastapi-project/actions/runs/47095391102) failed and skipped both packaging and deployment.

## 4. Check what was actually saved

There’s a reason to try this over HTTP even when the tests pass. In a single test, the client can reuse the same database session across requests. That session can see its own uncommitted changes. A request to the running app gets a fresh session. It gives us a way to check that a later request can see the change.

Wait a moment for the development server to reload. Use the following commands only with the disposable project you started above. We’ll create a flag called `checkout-demo` specifically for this exercise.

```bash
url=http://127.0.0.1:8000/flags
curl -i "$url" -H 'Content-Type: application/json' -d '{"key":"checkout-demo","description":"Fewer steps"}'
```

Check for `201` before continuing. If you get `409`, that key already exists. Start with a fresh practice project instead of changing an existing flag.

```bash
curl -i -X PATCH "$url/checkout-demo" -H 'Content-Type: application/json' -d '{"enabled":true}'
curl -i "$url/checkout-demo"
```

Both should return `200`. Check the second response for `"enabled":true` and the description `Fewer steps`.

## Try it

The checkout team wants to turn the feature off. What’s wrong with this first attempt?

```bash
curl -i -X PATCH "$url/checkout-demo" -H 'Content-Type: application/json' -d '{"enabled":"false"}'
curl -i "$url/checkout-demo/evaluation"
```

The quotes make `"false"` a string. The update gets `422`. The next request still says `flag_enabled`. Try the Boolean instead.

```bash
curl -i -X PATCH "$url/checkout-demo" -H 'Content-Type: application/json' -d '{"enabled":false}'
curl -i "$url/checkout-demo/evaluation"
```

Now the reason should be `flag_disabled`. This is where you’d stop during the checkout incident. The team can switch the same flag back on after fixing the problem.

Imagine the team has now retired the experiment. Delete only the practice flag you just created.

```bash
curl -i -X DELETE "$url/checkout-demo"
curl -i "$url/checkout-demo"
curl -i "$url/checkout-demo/evaluation"
curl -i -X DELETE "$url/checkout-demo"
```

Read the four responses in order.

| Request | Expected result |
| --- | --- |
| First DELETE | 204 with no response body |
| Read the record | 404 because the row is gone |
| Evaluate the key | 200 with `enabled` false and `flag_not_found` |
| Second DELETE | 404 because there’s nothing left to delete |

DELETE is **idempotent** here. After one request or two, the row is absent. The status codes can differ.

## If it failed

- **Still getting 405.** Check the method decorators and make sure you’re calling the development port. The chapter 11 release image still contains the old routes.
- **A quoted Boolean gets 200.** Check that the PATCH handler uses `FlagSwitch` and that its field uses strict validation.
- **The update looks right but the next request shows the old value.** Look for `await session.commit()`. Changing a Python object alone doesn’t save it for the next request.
- **A missing flag now returns 404 during evaluation.** Keep `require_flag` in the record routes. The evaluation route needs to pass `None` to `evaluate`.
- **The new terminal doesn’t know the project or URL.** Export the saved Compose project name again and repeat the `url=` line from step 4.

## Checkpoint

```bash
git add app/schemas.py app/api/flags.py tests/test_flags_api.py
git diff --cached --stat
```

Expect three changed files. Commit and compare them with the checkpoint.

```bash
git commit -m "Switch and delete flags by key"
git diff --exit-code refs/tags/ch-update-and-delete HEAD -- . ':(exclude)README.md' ':(exclude)LICENSE'
git status --short
docker compose down
```

The worked solution should match apart from any deliberate development port edit. Check any other differences. If you kept your own implementation, compare its behaviour with the cases above.

To run the pipeline again, use [chapter 11’s push instructions](production-image-and-deploy.md#6-watch-the-pipeline-deploy) with your own practice repository. The temporary deployment will start with an empty database.

## Check yourself

<!-- course-check -->
### Why test the switch in both directions?

Code that checks whether the new value is truthy can turn a feature on and silently skip a request to turn it off.

### Why create a second flag in the delete test?

A handler that deleted every row could pass a test that checked only the target. Reading the other key catches that mistake.

### Should deleting a flag make its evaluation fail?

No. The record is gone, but the shop still needs a decision. Flagpost returns false with the reason `flag_not_found`.
<!-- /course-check -->

## Next

So far, everyone gets the same answer for a given flag. In [chapter 13](targeting-rules.md) you’ll let the team try a change with a smaller group first.
