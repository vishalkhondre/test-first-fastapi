# DECISIONS

| ID | Date | Decision | By |
|---|---|---|---|
| D-001 | 2026-12-03 | Topic, feature-flag project, brand family, free, diagrams only, pilot then final review, two repos | Vishal |
| D-002 | 2026-12-03 | Python 3.13: the version present in the build workspace, so every Python step is verified | Maintainer |
| D-003 | 2026-12-03 | Test client runs on httpx2, not HTTPX: Starlette deprecates HTTPX for its test client (B-003) | Maintainer |
| D-004 | 2026-12-03 | Async SQLAlchemy with asyncpg; tests use an in-process async client and a fresh schema per test | Maintainer |
| D-005 | 2026-12-03 | Compose uses postgres:16, the version verified locally | Maintainer |
| D-006 | 2026-12-03 | An unknown flag evaluates to off with reason `flag_not_found`, not a 404, so a caller fails safe | Maintainer |
| D-007 | 2026-12-03 | Checkpoints are branches `ch-<id>`, not tags, because the build workspace cannot push tags (B-011). Revisit | Maintainer |
| D-008 | 2026-12-03 | Evaluation is `GET /flags/{key}/evaluation` until a test needs user context (rollout chapter) | Maintainer |
| D-009 | 2026-12-03 | Checkpoints are published as both branches and tags. The maintainer pushes `ch-<id>` branches while building; Vishal pushes matching tags from his machine, signed in as `vishalkhondre`. Seven tags pushed and verified against the branches on 2026-12-03. Tag the remaining chapters once, at release | Vishal and maintainer |
| D-010 | 2026-12-24 | Vishal requested chapter-by-chapter publication on GitHub Pages, followed by a final critical and learner review. The reviewed source is on course/reading. Publish the verified static build to gh-pages. | Vishal |
