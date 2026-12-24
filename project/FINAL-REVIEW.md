# Final review of the Flagpost course

## Accuracy

All 15 build checkpoints reproduced their tagged file trees in sequence, starting with an empty Git repository. All four migrations applied to a fresh PostgreSQL 16.2 database. The finished project passed lint, formatting and all 67 tests with 99.04% coverage. For the chapter 20 list filter, the new test initially produced three failures and one pass as predicted. Adding the worked route brought the full suite to 71 passes and 99.06% coverage.

| Chapters | Tests passing at each checkpoint |
| --- | --- |
| 3–6, first endpoint through test setup | 1, 1, 1, 1 |
| 7–11, create flags through deployment | 11, 16, 17, 17, 17 |
| 12–17, update flags through pipeline caching | 24, 36, 60, 64, 67, 67 |

The local replay used the final locked Python environment across checkpoints and directed the course database hostname to isolated local PostgreSQL. Docker coverage comes from the successful hosted course replay. Its workflow has separate jobs for the early build, containers, database, deployment, feature chapters and cache. The final release workflow is a separate check. [Hosted course replay 51540562194](https://github.com/vishalkhondre/test-first-fastapi/actions/runs/51540562194) · [Course replay workflow](../.github/workflows/replay-course.yml) · [Final release workflow](../.github/workflows/verify-final-release.yml)

## Following the course as a learner

The reviewer followed the chapters in order, including fresh-clone and continuing-project paths. The empty-folder chapter 3 exercise reproduced the missing import, missing route and incorrect response body. The branch exercise preserved the extra test and restored the one-test starting point. Chapter 10’s three pushes to an isolated practice repository produced the expected history and identical first and third file trees.

Fresh chapter entry and recovery exposed a recurring problem. Cloning a checkpoint also restores its original port mapping, even if a returning learner previously bound the API to loopback. Chapters 4–9 and 13–16 now explain how to bind the local practice API before starting it. Chapter 5 recovery uses a fresh Compose project name and points to the correct count query. Chapter 17 identifies chapter 11 as the source of the release Dockerfile. Chapter 20 identifies the exact function to replace so the neighbouring lookup helper survives.

The fresh local check covered all 228 Bash blocks for syntax. The chapter-by-chapter walkthrough, individual exercises and tag replay answer different questions. Applying the differences between tags verifies continuity of the code. Following the displayed commands checks what a learner must actually type. Hosted jobs exercise Docker and Compose in a clean runner.

## Editorial, design and accessibility

All 20 published chapters opened. Chapter-to-chapter links and internal anchors resolved, and every chapter contained a completion control. Chapter 19’s walkthrough connects the saved flag, request group, returned decision and recorded reason. The closing exercise distinguishes an explicit false filter from an omitted one. The public repository README reviewed during the audit still described the course as unpublished, although all 20 lesson pages were reachable. That entry point needs to agree with the reading site.

The pilot recorded mobile and desktop Chrome checks at 390 and 1280 pixels. Those results cover the pilot pages. Link checks and the presence of completion controls do not establish that a screen reader announces their state, or that every diagram’s reading order is clear. A human screen-reader walkthrough and a learner’s clean-machine Docker session remain separate checks. [Pilot record](STATUS.md)

## Originality

The comparison covered the public TestDriven.io course outline and preview, plus its public FastAPI and Docker repository. Its application summarises text. Flagpost instead follows a checkout team through saved switches, group rules, stable percentage rollout and evaluation history. Shared FastAPI, pytest and Docker conventions are expected. In the compared Python files, the scan found no match longer than two consecutive normalized, nonblank, non-comment lines. The paid lessons were unavailable for comparison. This establishes the scope of the public comparison and does not certify every phrase or third-party source. [Public course](https://testdriven.io/courses/tdd-fastapi/) · [Public reference repository](https://github.com/testdrivenio/fastapi-tdd-docker)

## Course SOP and factory

The preserved pilot notes already identified B-012 (a missing ignore rule allowed the virtual environment into Git), B-013 (the chapter compared a checkpoint before committing the learner’s files), and B-014 (a stopped database produced a connection error instead of the intended assertion). The pilot also recorded that the reviews so far were the author’s own. The independent replay adds evidence for the full course and surfaced the fresh-clone port, recovery and final-edit issues above. No separate original findings list was located. The comparison with earlier findings is limited to the preserved notes. [Build log](BUILD-LOG.md) · [Pilot status](STATUS.md)

For another course, keep a tagged code checkpoint, the learner-facing input and the expected observable result for each build chapter. Replay from both an empty directory and the preceding chapter. Check the specific assertion or HTTP response for intentional failures. Test recovery and voluntary detours with real branch names, working directories, ports and database state. Generate the site and test its rendered links and controls separately from the project suite. Archive the hosted run alongside the exact source revision so a later reviewer can repeat the same checks.
