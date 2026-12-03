---
outcome: you know what Flagpost does, which tools build it and why, and how every chapter is laid out.
---

A feature flag is a switch that lives outside your code. Your application asks "is the new checkout
on?" before showing it, and someone can turn it on or off without a new release. In this course you
build the service that answers that question. It is called Flagpost.

## What Flagpost does

{{figure end-state | Two kinds of caller use Flagpost. A teammate manages flags. Your application asks whether a flag is on.}}

A flag has a **key** such as `new-checkout`, a description, and an **enabled** switch. Part 2 adds
rules, so a flag can be on for some users and off for others.

The answer to "is it on?" always comes with a **reason**. A caller that receives
`{"enabled": false, "reason": "flag_disabled"}` can log why a feature stayed hidden, which makes a
surprising result easy to explain later.

## The API at the end of Part 1

| Request | What it does |
| --- | --- |
| `GET /health` | Reports that the service and its database are up |
| `POST /flags` | Creates a flag |
| `GET /flags` | Lists all flags, ordered by key |
| `GET /flags/{key}` | Returns one flag |
| `GET /flags/{key}/evaluation` | Says whether the flag is on, and why |

Part 2 adds updating and deleting flags, targeting rules and a percentage rollout.

## How you will work: test first

Every behaviour in this course starts as a test that fails. You then write the least code that makes
it pass, and tidy up while the tests stay green. This order is called test-driven development.

It has one practical benefit you will feel from chapter 3 onwards: you always know what to do next,
because a failing test tells you.

## The tools, and why these

| Tool | Its job here | Why this one |
| --- | --- | --- |
| FastAPI | The web layer | Request and response shapes are declared as Python types, so validation and API documentation come for free |
| pytest | Runs the tests | Tests are plain functions with plain `assert` statements |
| Postgres | Stores the flags | The tests run against the same database engine as production, so a passing test means something |
| SQLAlchemy and Alembic | Talk to the database and change its schema | Schema changes become versioned files you can review |
| Docker and Compose | Run the service and the database | Everyone gets the same environment with one command |
| uv | Installs Python packages | One lock file pins every version |
| GitHub Actions | Runs the tests on every push | Arrives in Part 2 |

The exact versions are pinned in the project. This is the dependency list at the end of Part 1:

{{file ch-evaluate-a-flag pyproject.toml}}

## How each chapter is laid out

Every build chapter has the same parts, in the same order.

1. **Where we are.** One diagram of the system, with this chapter's additions marked NEW.
2. **Steps.** Each step says what changes, shows the change, and shows the real output of running it.
3. **Predict.** Before some commands you are asked to guess the result. Guess before you look.
4. **If it failed.** The errors we actually met while building this project, and their fixes.
5. **Checkpoint.** The project files at this point, and how to compare yours with ours.
6. **Check yourself** and **Try it.** A few questions, and one small change to make on your own.

:::note Where the code and output on these pages come from
Nothing on a page is typed in by hand. Code is read from the project repository at the chapter's
checkpoint, and terminal output is captured by running the command at that checkpoint. If a page
and the project ever disagree, the build of this site fails.
:::

## Checkpoints

Each chapter ends at a checkpoint in the
[project repository](https://github.com/vishalkhondre/test-first-fastapi-project), named
`ch-<chapter>`. If your project stops working and you cannot see why, you can compare it with the
checkpoint or restart from it. You will set this up in chapter 3.

## What you need

- Python basics, and you have written or read a small web endpoint before.
- Git, for committing your work at the end of each chapter.
- [uv](https://docs.astral.sh/uv/) from chapter 3, and Docker from chapter 4.
- macOS, Linux, or Windows with WSL 2.

## What this course leaves out

Flagpost has no login, no separate tenants, no client library and no user interface. A flag service
used by many teams needs all four. They are left out so the course can stay on its subject: building
and shipping a service test-first.

:::check
? Why does an evaluation return a reason as well as on or off?
So a caller can record why a feature was shown or hidden. Without a reason, "it was off" cannot be
told apart from "the flag does not exist".

? In test-driven development, what do you write first?
A test that fails, for a behaviour that does not exist yet.

? Where does the code shown on these pages come from?
From the project repository at the chapter's checkpoint. It is not typed into the page.
:::
