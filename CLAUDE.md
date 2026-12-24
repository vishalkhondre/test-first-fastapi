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
3. Publish the verified site to gh-pages. The source readers can browse is on course/reading. Keep the project checkpoint tags stable.
4. Use a second reader to follow the lesson from the previous checkpoint. See [the final review](project/FINAL-REVIEW.md) for the release checks and their limits.

## Validation

```bash
scripts/replay_local.sh https://github.com/vishalkhondre/test-first-fastapi-project   # Python and Postgres, no Docker
```
The **Replay the complete Flagpost course** workflow covers the build chapters. The **Verify final course release** workflow rebuilds the site, checks the reference chapters and tests it in Chromium. For a local release build, use Python 3.13, install scripts/requirements.txt, and run `python site/generate.py --release --project /path/to/project-clone --out _site`. Fetch tags in the project clone first.
