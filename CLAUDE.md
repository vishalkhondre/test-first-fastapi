# CLAUDE.md — start here

This repository builds the course **Build a Feature-Flag Service, Test-First**, the first course made
with Vishal's "How to build a build-along course" SOP v0.1 (in his Notion). It is the test course: its
lessons go back into the SOP. The project code lives in `vishalkhondre/test-first-fastapi-project`.

## Read before doing anything

| Order | File | What it holds |
|---|---|---|
| 1 | [`project/GOAL.md`](project/GOAL.md) | The brief and the decisions Vishal took |
| 2 | [`project/STATUS.md`](project/STATUS.md) | Where the work stands and the one next action |
| 3 | [`project/DECISIONS.md`](project/DECISIONS.md) | Decisions taken. Do not reopen without Vishal |
| 4 | [`project/BUILD-LOG.md`](project/BUILD-LOG.md) | Every error met building the project; feeds "If it failed" |

## Rules that matter most

1. The TestDriven.io course is a format reference only. Nothing is copied or paraphrased from it.
2. The course follows the project. Code and output on a page come from a checkpoint, never typed in.
3. Nothing is public until Vishal runs the Pages deploy by hand. Both repositories are public, so
   anything pushed is readable.
4. Review policy: Vishal looks at the three-chapter pilot, then gives one final review.

## Validation

```bash
scripts/replay_local.sh https://github.com/vishalkhondre/test-first-fastapi-project   # Python and Postgres, no Docker
```
The Docker and Compose steps are checked by the **Replay chapter checkpoints** workflow.
