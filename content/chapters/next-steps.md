---
outcome: you can take a small request, turn it into a failing test, and check that your change still works with the rest of Flagpost.
checkpoint: ch-faster-pipeline
---

The checkout team opens the flag list before a release. There are enough flags now that someone asks, “Can I see just the ones we’ve switched off?”

You already have a list endpoint, a test database and a pipeline. This last exercise lets you use them for a change of your own. Allow about 10 minutes to read the chapter, or 30 minutes to try the exercise.

## What you can take with you

| When you need to know… | What you built in Flagpost |
| --- | --- |
| Does the rule give the right answer? | A decision function you can call with a saved flag, group and user ID. [Evaluate a flag](evaluate-a-flag.md) |
| Does the caller get that answer? | HTTP tests that send a request through FastAPI and check the response. Some read real rows from a separate test database. [Test setup](test-setup.md) |
| What happens when a dependency fails? | A test that makes a lookup time out on demand and checks for HTTP 503. [Test doubles](test-doubles.md) |
| Can someone run the version I checked? | A pipeline that tests the project, builds and checks a release image, then loads the saved image and makes real HTTP requests. [Production image and deploy](production-image-and-deploy.md) |

## Set up a place to experiment

The finished service is saved at `ch-faster-pipeline`. Work on a separate branch so you can compare your changes with that tag. For a fresh start, use a directory without a folder called `flagpost-next`.

```bash
git clone --origin course https://github.com/vishalkhondre/test-first-fastapi-project.git flagpost-next
cd flagpost-next
git switch -c learn-list-filter refs/tags/ch-faster-pipeline
```

If you already have a clean course checkout, run `git fetch course --tags` in that folder, then run the branch command above. Use a fresh branch name if you’ve tried the exercise before. In `compose.yaml`, bind the web port to your computer with `"127.0.0.1:8000:8000"`. If port 8000 is taken, change the middle number to a free port. Keep the same terminal open for the rest of the exercise.

```bash
export COMPOSE_PROJECT_NAME="flagpost_next_$(date +%s)_$$"
docker compose up -d --build --wait
docker compose exec -T web alembic upgrade head
docker compose exec -T web sh check.sh
```

Start with 67 passing tests. The API tests reset tables in the local `flagpost_test` database. If the checks fail before your edit, use the [command reference](command-reference.md#run-the-tests) to get back to a working starting point.

## Choose the behaviour before you edit

The team means the **saved switch** on each flag. A flag can be switched on and still evaluate to off for a guest. That guest’s group and user ID have no bearing on this list.

Suppose `beta-checkout` is on and `archived-checkout` is off. Create them in that order. These are the requests we want the service to handle.

| Request | Expected result |
| --- | --- |
| `GET /flags?enabled=false` | 200 and only `archived-checkout` |
| `GET /flags?enabled=true` | 200 and only `beta-checkout` |
| `GET /flags` | 200 and both keys in alphabetical order |
| `GET /flags?enabled=maybe` | 422 because the value cannot be read as a Boolean |

## Make the test fail

Open `tests/test_flags_api.py`. It already imports pytest and supplies the async test marker. Append the test below, leaving two blank lines after the previous function. Each parameter row gets a fresh test database session through the existing `client` fixture.

```python
@pytest.mark.parametrize(
    "params, status, keys",
    [
        ({"enabled": "false"}, 200, ["archived-checkout"]),
        ({"enabled": "true"}, 200, ["beta-checkout"]),
        ({}, 200, ["archived-checkout", "beta-checkout"]),
        ({"enabled": "maybe"}, 422, []),
    ],
)
async def test_filter_flags_by_saved_switch(client, params, status, keys):
    for key, enabled in [("beta-checkout", True), ("archived-checkout", False)]:
        created = await client.post("/flags", json={"key": key, "enabled": enabled})
        assert created.status_code == 201

    response = await client.get("/flags", params=params)

    assert response.status_code == status
    if status == 200:
        assert [flag["key"] for flag in response.json()] == keys
```

```bash
docker compose exec -T web pytest -q tests/test_flags_api.py::test_filter_flags_by_saved_switch
```

Expect three failures and one pass. The current route ignores the extra query parameter and returns both flags. The request without a filter already passes. For `maybe`, the failure is the status itself. An import error or a database connection failure means the test hasn’t reached the behaviour yet.

## Make the smallest change

Try the edit before opening the worked version. Find `list_flags` in `app/api/flags.py`. Give it an optional Boolean query parameter called `enabled` with a default of `None`. Start with the existing ordered query. When the caller supplies either Boolean value, add a condition on `Flag.enabled` before executing it.

:::predict
What happens to the disabled-only test if your condition reads `if enabled:`?
:::

<details>
<summary>Compare the worked list route</summary>

```python
@router.get("", response_model=list[FlagRead])
async def list_flags(session: SessionDep, enabled: bool | None = None) -> list[Flag]:
    query = select(Flag).order_by(Flag.key)
    if enabled is not None:
        query = query.where(Flag.enabled == enabled)
    result = await session.scalars(query)
    return list(result)
```

</details>

Replace only the decorated `list_flags` function. The next function, `require_flag`, is a helper used by several other routes. Keep it in place. `None` means the caller omitted the filter. `False` means the caller asked for switched-off flags. A truthiness check would skip that second case. The column already exists, so the change needs no migration.

```bash
docker compose exec -T web pytest -q tests/test_flags_api.py::test_filter_flags_by_saved_switch
docker compose exec -T web sh check.sh
```

Look for four passing cases in the focused run and 71 passing tests in the full check. The same script also checks lint, formatting and coverage. Review the diff, then save your solution on your practice branch.

```bash
git diff -- app/api/flags.py tests/test_flags_api.py
git add app/api/flags.py tests/test_flags_api.py
git commit -m "Filter the flag list by its saved switch"
docker compose down
```

The local port edit stays in your working tree unless you commit it separately. You can find the original route at the [finished checkpoint](https://github.com/vishalkhondre/test-first-fastapi-project/tree/ch-faster-pipeline).

## Choose your own next change

Pick a question you’d like to answer. Write down one example that should pass and one that should fail before choosing the files to edit.

| If you want to practise… | A first test to write |
| --- | --- |
| Filtering by two fields | Create two enabled flags, one for staff and one for guests. Ask for enabled staff flags. Expect only the staff flag. Decide what an untargeted flag should do before implementing the filter. |
| Reading evaluation history | Evaluate an enabled flag, switch it off, and evaluate it again. Ask for its most recent decision. Expect one row with reason `flag_disabled`. Decide how to order rows that have the same recorded time. |
| Changing a stored setting | Give a flag a description. Change just the description and read it back. Check that the switch, target group and rollout kept their previous values. |

## Finish the course

To walk someone through your project, show them a test failing for the reason you expected, the change that made it pass, and the result of the full check. Then ask which part they’d like to inspect. The [file guide](final-structure.md) takes them from an HTTP request to the decision and its history row. The [command reference](command-reference.md) gives them the commands to run it themselves.

Mark this chapter complete below. The [course map](index.html#map) keeps your progress in this browser.
