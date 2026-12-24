# Course status

All 20 chapters are published on [GitHub Pages](https://vishalkhondre.github.io/test-first-fastapi/). The [final review](FINAL-REVIEW.md) records the learner replay, the fixes and the checks that still need a human reader.

## Archived pilot status

**Last verified:** 2026-12-03. Local replay of six checkpoints passed (Python 3.13.18, PostgreSQL 16.15):
`ch-first-endpoint` 1 test, `ch-containers` 1, `ch-database` 1 + migration, `ch-test-setup` 1 + migration,
`ch-create-and-read-flags` 11 + migration, `ch-evaluate-a-flag` 16 + migration.

**Docker replay:** passed on 2026-12-03, run 47045761215 of Replay chapter checkpoints: `ch-containers`,
`ch-database`, `ch-test-setup`, `ch-create-and-read-flags` and `ch-evaluate-a-flag` each built with Docker
Compose on a clean runner (Python 3.13.18 in the image), ran their tests and answered `/health`.

## Done
- Brief, decisions, reference project to chapter 8, build log, checkpoints published as branches and tags.
- Pilot (branch `pilot`): course generator (`site/generate.py`), captures (`scripts/capture.py`, 7 captures,
  each with expected text), course map, growing system figure, chapters 1, 3 and 8.
- Pilot checks on 2026-12-03: 6 page loads in Chrome at 1280 and 390 pixels with no page errors and no
  sideways page scroll; chapter 3 followed from an empty folder using only the page (found and fixed
  B-012 and B-013); pages opened in the artifact viewer, with chapter links, previous/next and
  mark-complete working.

## Next (one action)
- Vishal's look at the pilot preview. Then adjust the template and write chapters 2, 4, 5, 6, 7.

## Open
- Not done in the pilot: screen-reader walk; an independent reader (all checks so far are the author's own);
  Docker-based captures (chapter 8's API outputs were captured with uv on a local Postgres, labelled on the page).
- Deploy host not chosen (needs official pricing pages and a real deploy).
- Tags for chapters after 8 are pushed by Vishal at release (D-009).
- A person's clean-machine run of the Docker chapters is pending.
- Part colours follow the design system's band order (amber, grey); Part 2 in grey may read as inactive.
