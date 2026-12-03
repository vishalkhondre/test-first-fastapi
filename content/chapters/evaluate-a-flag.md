---
outcome: Flagpost can say whether a flag is on and why, and that decision is tested at two levels.
checkpoint: ch-evaluate-a-flag
previous: ch-create-and-read-flags
---

## Where we are

{{figure system | The system at the end of this chapter. The decision function is new, and the tests reach it two ways.}}

Flags can be created and read. Nothing yet answers the question the service exists for: is this flag
on?

## One decision, tested at two levels

{{figure test-levels | The same behaviour is checked directly, and again through the whole request.}}

The decision will grow. Part 2 adds targeting rules and a percentage rollout, and each one adds cases
to check. If every case needed an HTTP request and a database row, the test suite would get slow and
the tests would be hard to read.

So the decision goes in a **pure function**: it takes plain values, returns a plain value, and touches
nothing else. Its tests need no database and no web layer. The route then becomes thin: load the flag,
ask the function, return the answer. A couple of API tests are enough to show the route is wired up.

## A design choice: an unknown flag is off

What should happen when a caller asks about a flag that does not exist? The read route from the last
chapter answers 404. For evaluation we choose differently: the answer is **off**, with the reason
`flag_not_found`.

A caller is usually deciding whether to show a feature. If a key is misspelt, or a flag was deleted,
the safe result is that the feature stays hidden and the application keeps working. The reason tells
anyone reading the logs what happened.

## Step 1 — Red: unit tests for the decision

Three behaviours, three tests. Create `tests/test_evaluation.py`.

{{file ch-evaluate-a-flag tests/test_evaluation.py}}

These tests are ordinary functions. They use no fixtures, so they need neither the database nor the
application.

:::predict
`app/evaluation.py` does not exist. You saw this situation in chapter 3. What will pytest report?
:::

Unit tests run without containers, so you can use uv directly:

```bash
uv run pytest tests/test_evaluation.py
```

{{output evaluate-a-flag/red-unit last=7}}

## Step 2 — Green: the decision function

Create `app/evaluation.py`.

{{file ch-evaluate-a-flag app/evaluation.py}}

`FlagState` holds only what the decision needs. It is not the database model, so this module imports
nothing from SQLAlchemy or FastAPI. `frozen=True` makes both classes read-only, which is why the tests
can compare a result with an expected `Decision` using `==`.

```bash
uv run pytest tests/test_evaluation.py -v
```

{{output evaluate-a-flag/green-unit}}

Look at the time on the last line. Tests this fast can be run after every small change.

## Step 3 — Red: API tests for the endpoint

Now the route. Add two tests to `tests/test_flags_api.py`: one for a flag that is on, one for a key
that does not exist.

{{diff ch-create-and-read-flags ch-evaluate-a-flag tests/test_flags_api.py}}

These tests use the `client` fixture, so they need the database. Run them inside Compose:

```bash
docker compose exec web pytest -k evaluate
```

`-k evaluate` runs only the tests with "evaluate" in their names. The capture below ran the same
tests with `uv run pytest` against a local Postgres. Inside Compose the result is the same.

{{output evaluate-a-flag/red-api last=9}}

Both fail with 404, because the route does not exist. The unknown-flag test fails too. That is worth
noticing: it expects 200, so a "not found" from the framework does not satisfy it.

## Step 4 — Green: a thin route

Add a response shape to `app/schemas.py`.

{{diff ch-create-and-read-flags ch-evaluate-a-flag app/schemas.py}}

Then add the route to `app/api/flags.py`.

{{diff ch-create-and-read-flags ch-evaluate-a-flag app/api/flags.py}}

The route does three things. It loads the flag, which may be missing. It copies what the decision
needs into a `FlagState`. It asks `evaluate` and returns the answer. There is no `if` about enabled
or disabled here, because that logic has one home.

Run the whole suite.

```bash
docker compose exec web pytest
```

{{output evaluate-a-flag/green-all}}

## Step 5 — Refactor

The new route and `read_flag` run the same query to find a flag by key. Two copies are not yet worth
a helper, and the next chapters add a third. Leave it, and notice it.

:::failed
**Every API test reports an error with `ConnectionRefusedError: [Errno 111] Connect call failed`,
while the three unit tests pass.** The database is not running. We hit this ourselves when our
Postgres had stopped. Start the services with `docker compose up -d` and run the tests again. It also
shows the two levels at work: the unit tests did not notice.

**`ImportError: cannot import name 'evaluate' from 'app.evaluation'`.** The file exists but the
function is missing or misnamed. Compare your `app/evaluation.py` with the one above.
:::

:::checkpoint
Files added in this chapter are marked.

{{tree ch-evaluate-a-flag ch-create-and-read-flags}}

Commit, then compare your commit with the checkpoint. No output means they match.

```bash
git add -A
git commit -m "Evaluate a flag: a pure decision function and its endpoint"
git fetch course --tags
git diff ch-evaluate-a-flag HEAD -- app tests
```
:::

:::check
? Why do the tests in `test_evaluation.py` not need the database?
`evaluate` takes a `FlagState` and returns a `Decision`. It reads and writes nothing else, so there is
nothing to set up.

? Why does evaluating an unknown flag return 200 with `enabled: false` and not a 404?
So a caller fails safe. A misspelt or deleted key hides the feature and the application keeps working.
The reason `flag_not_found` records what happened.

? There are three unit tests but only two API tests. Is a case missing?
No. The unit tests cover every branch of the decision. The API tests only need to show the route
loads a flag, handles a missing one, and returns what the function decided.
:::

:::try
In `app/evaluation.py`, change the reason `"flag_disabled"` to `"disabled"` and run the whole suite.
Which tests fail, and at which level? Then put it back. A test earns trust when you have seen it catch
a change.
:::

## Next

Part 1 ends here: a tested service that stores flags and evaluates them, running in containers. Part
2 starts by adding quality gates, then a pipeline that runs these tests on every push.
