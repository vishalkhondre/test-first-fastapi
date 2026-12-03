---
outcome: you can explain how a shop chooses between two checkout screens and how to tell a disabled flag from a missing one.
---

Imagine you’ve built a new checkout screen for an online shop. You want to put the code into production on Tuesday, try it with your team on Wednesday and let customers use it on Thursday.

What should a customer see on Tuesday?

The old checkout. Both screens are in the application, but the application still has to decide which one to show. A **feature flag** is a setting you can change without releasing the application again. It tells the shop which screen to show. We’ll call ours `new-checkout`.

In this course you’ll build **Flagpost**, a small service that keeps track of flags and answers questions about them. The shop owns the screens. Flagpost answers a question the shop asks before it displays one.

You can follow this chapter without installing anything. The examples come from the working service at the end of Part 1. You’ll start writing code in chapter 3.

## What happens when someone checks out?

A developer creates a flag and gives it a **key**, the name the shop will use to look it up. We want to keep the old checkout for now, so we set `enabled` to `false`.

```http
POST /flags
Content-Type: application/json

{"key": "new-checkout", "enabled": false}
```

The service replies with `201 Created`. It stores the flag in Postgres. We only need to do this once.

When a customer reaches checkout, the shop asks Flagpost for a decision. We call this **evaluating** the flag.

```http
GET /flags/new-checkout/evaluation
```

Flagpost replies with `200 OK` and this JSON body.

```json
{"key": "new-checkout", "enabled": false, "reason": "flag_disabled"}
```

The shop reads `enabled` and shows the old checkout. It can also record the reason if someone later asks why the new screen didn’t appear.

<!-- course-figure: end-state | The developer creates the flag once. The shop asks for a decision each time it needs one. -->

The distinction matters on Thursday. Sending the same `POST` again gives us `409 Conflict` because the key already exists. We’ll add a way to change an existing flag in chapter 12. Later, we’ll add rules so the team can try the new checkout before customers do.

## Why give a reason when the answer is off?

A teammate has just created the flag. The shop still reports that it can’t find it. You look at the request the shop sent.

```http
GET /flags/new-chekout/evaluation
```

Can you spot the difference?

```json
{"key": "new-chekout", "enabled": false, "reason": "flag_not_found"}
```

There’s a missing **c** in `checkout`. The shop asked about a different key. Changing the saved flag won’t fix the spelling in the shop’s code.

Here are the three answers you’ll build in chapter 8.

| What Flagpost finds | What the shop shows | Reason |
| --- | --- | --- |
| The flag is on | New checkout | `flag_enabled` |
| The flag is off | Old checkout | `flag_disabled` |
| No flag has that key | Old checkout | `flag_not_found` |

For this shop, the old checkout still works. That’s why we choose to keep using it when the key is missing. If Flagpost can’t reach its database, it hasn’t checked the key at all. The shop needs a separate plan for that situation.

## Why does one request return 404 and another return 200?

Imagine you’re looking after the flags. You ask to see the record for `new-chekout`. There’s no record to show. Now imagine you’re the shop. You need to choose a screen even when that record is missing.

| Request for the misspelt key | Answer |
| --- | --- |
| `GET /flags/new-chekout` | `404 Not Found` because the record doesn’t exist |
| `GET /flags/new-chekout/evaluation` | `200 OK` with `enabled: false` and `flag_not_found` |

The second answer is a choice we made for Flagpost. The `200` means the service answered the question. The value of `enabled` tells the shop which screen to show.

## How will we know the decision is right?

Here’s a bug worth thinking about. A developer writes code that treats every disabled flag as if it were missing. The customer sees the old checkout either way. Would a test that checks only the screen catch the bug?

It wouldn’t. We need to check the reason too. And we need to check it in two places.

- A **unit test** gives a Python function a disabled flag and checks the answer. This tells us whether the rule works.
- An **API test** should save a disabled flag, ask the service to evaluate it and check the response. This tells us whether the route reads the saved flag and passes the right information to the function.

The original chapter 8 checkpoint checks the API for an enabled flag and a missing key. It misses the disabled case. We’ll use that gap to practise writing a test that catches a real mistake.

A third check comes when we run the service. We’ll send a request to the running application over the network. This **smoke test** can catch a problem such as a server that never started, even when the Python tests pass.

## What does test-first mean?

Your first task will be much smaller than evaluating a flag. You’ll give the service a health check at `GET /health`.

1. **Red.** Write a test that expects a successful response. Run it. If Python can’t import the application, fix the import problem first. You want to see the test reach the application and fail because the route is missing.
2. **Green.** Add the route and run the test again. Does it return the status and body you expected?
3. **Refactor.** Look for something that would make the code easier to change. If you make an improvement, run the same test again. The response should stay the same.

The first run matters. A broken import and a missing route can both leave you with a red terminal. They call for different fixes.

## What you’ll use

You should be comfortable reading Python functions, running commands in a terminal and making a Git commit. It helps if you’ve seen a web endpoint before. We’ll explain containers and pipelines as we use them.

| When | Tools | What you’ll do |
| --- | --- | --- |
| First endpoint | Python 3.13, uv and pytest | Set up a project and run a test |
| First request | FastAPI and Uvicorn | Define a route and start a web server |
| Local setup | Docker and Compose | Run the application and database together |
| Saving flags | Postgres, SQLAlchemy and Alembic | Store flags, query them and keep a history of changes to the tables |
| API tests | httpx2 and pytest | Send requests to the application from Python and check the answers |
| Later in the course | GitHub Actions | Run checks automatically when you push code |

The commands use a shell on macOS, Linux or Windows with WSL 2. You’ll need Git and uv for chapter 3. Docker can wait until chapter 4.

## How to use the checkpoints

A **checkpoint** is a saved version of the project at the end of a build chapter. If you’d like to look ahead, open the [chapter 8 project](https://github.com/vishalkhondre/test-first-fastapi-project/tree/ch-evaluate-a-flag). Look at [`app/evaluation.py`](https://github.com/vishalkhondre/test-first-fastapi-project/blob/59bb32039774bf6c079fd3aa5d6c52f8f15d4176/app/evaluation.py) first, then [`tests/test_evaluation.py`](https://github.com/vishalkhondre/test-first-fastapi-project/blob/59bb32039774bf6c079fd3aa5d6c52f8f15d4176/tests/test_evaluation.py). Can you match each row in the decision table to a test?

When you build the service yourself, keep your own work in Git. Each build chapter gives you a checkpoint to compare it with. The examples here use the Part 1 service. Your first health check won’t need a database yet.

## What this course leaves out

You’ll build the service that answers the shop’s question. You won’t have to build the shop or either checkout screen. The flags and the shop are fictional.

We’ll also leave out sign-in, separate accounts for different teams, a management screen and a client library. Keep the practice service local while you work through Part 1. It doesn’t check who is allowed to change a flag.

## Check yourself

<!-- course-check -->
### The service returned 200. Does that mean the new checkout is on?

No. Read `enabled` in the response. A successful request can tell you the flag is off.

### The reason is `flag_not_found`. What would you check first?

Compare the key in the shop’s request with the saved key, character by character. If they match, check whether the shop is using the same database where you created the flag.

### The unit test passes, but a saved disabled flag gets the wrong reason. Where would you look?

Start with the route. Check what it read from the database and what it passed to the decision function. The unit test supplied its own input, so it couldn’t tell you whether the route built that input correctly.
<!-- /course-check -->

## Next

The [changelog](changelog.md) explains what changed since the pilot. If you’re starting from scratch, you can go straight to [First endpoint](first-endpoint.md).
