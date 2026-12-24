# Final review of the Flagpost course

Edition 1.0.1 was reviewed on 24 December 2026. The [full checkpoint replay](https://github.com/vishalkhondre/test-first-fastapi/actions/runs/51542271051) and [verified release build](https://github.com/vishalkhondre/test-first-fastapi/actions/runs/51542271045) record the checks for the published changes.

The review covered the published 20 chapters, 15 tagged build checkpoints, the final exercise, the generated reading site and its verification workflow. The independent learner replay and the public comparison have different scopes.

| Area | Verdict |
| --- | --- |
| Accuracy | **Pass.** All tagged suites passed. Four migrations and the final exercise reproduced the documented results. |
| Learner walkthrough | **Pass.** The sequence works from the first empty folder through the last exercise. Fresh-clone port guidance and recovery steps were corrected. |
| Editorial, design and accessibility | **Pass with changes.** The reviewed site passed the desktop and mobile browser checks. A human screen-reader walkthrough remains open. |
| Originality | **Pass within the public comparison.** The public comparison supports the independent Flagpost project and examples. The paid course was unavailable. |
| Course SOP and factory | **Pass with changes.** Replay, release guards and staged generation have regression checks. Capture matching and manual review still have the limits recorded below. |

## Verification on GitHub Pages

All 26 public files (21 HTML pages, two stylesheets, two scripts and the favicon) matched both the local release and the [published Git commit](https://github.com/vishalkhondre/test-first-fastapi/commit/2358c4e1b6013be4d75a1776e8fbcb7d55a79a21) byte for byte. Chromium opened the public site at a 390-pixel viewport, selected dark mode, followed the final chapter link, marked it complete with the keyboard and reloaded. The saved theme and completion survived, and the course map counted one completed chapter.

## What changed in the final review

| Severity | Where the reviewer got stuck | Fix and check |
| --- | --- | --- |
| Major | Chapter 5 said “Repeat the count from step 3” and reused `flagpost_db_recovery`. A prior recovery could supply old rows. | The count is in step 2. Each recovery now prints a fresh Compose project name. Chapter 5’s hosted job checks the migration and row counts across a restart. |
| Major | The fresh-copy instructions inherited `8000:8000` from the tag. Someone entering a later chapter could miss chapter 4’s port change. | The affected start and recovery paths now give the loopback setting before Docker starts. |
| Minor | Chapter 3 explained what an empty diff meant but gave little help with a nonempty one. Chapter 17 sent the learner to chapter 16 for `Dockerfile.release`. Chapter 20 could leave a learner unsure where to stop replacing code. | Chapter 3 explains both sides of its diff. Chapter 17 links to chapter 11. Chapter 20 names `require_flag` as the next function to keep. |
| Major | The course README said “nothing is published yet”; the project README promised a tag for each chapter and omitted the change into the cloned directory. | Both public entry points link to the published course and distinguish the 15 build tags from the reference chapters. |
| Major | The map’s linked nodes sat inside an SVG exposed as a single image. Completed links lacked an announced state. The light palette was the only option. | The map exposes its links. Completion has a text label. The reader can follow the operating system’s appearance or choose light or dark. Separate browser checks exercise keyboard navigation, saved state and both palettes. |
| Major | The generator could remove a previous build before discovering a broken link. Captures could be replaced after the wrong exit status. | Generation validates in a staging directory. Capture setup and expected exit status are checked before a file is replaced. Four regression tests exercise these paths. |
| Major | The historic terminal output and the checkpoint suite could drift apart while the suite still passed. | The release now ties every published terminal excerpt to the same commit’s course replay. Five chapter 3 excerpts are checked during execution. Another 22 compare significant output against the relevant hosted job. Timing, temporary paths and image-layer numbers can differ between runs. |

The pilot ZIP supplied the landing page and chapters 1, 3 and 8 for comparison. The review also used the original brief, SOP and locked design system in Notion, both public repositories, the current reading site and the original review findings. Only repository files and the reading site were updated.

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

All 20 published chapters opened. Chapter-to-chapter links and internal anchors resolved, and every chapter contained a completion control. Chapter 19’s walkthrough connects the saved flag, request group, returned decision and recorded reason. The closing exercise distinguishes an explicit false filter from an omitted one. The final audit found a README describing the course as unpublished. The revised README now links to the published course, chapter 1 and the finished service. [Course entry point](../README.md)

An axe-core 4.14.1 scan found low contrast on the current chapter link and Predict labels, plus overflowing code that a keyboard reader could not scroll. The accent contrast on its tinted background rose from 4.28:1 to 5.80:1. Overflowing code and diagrams now receive a tab stop while they need scrolling. The repeat scan reported zero violations for its WCAG A/AA rule set across all 21 pages in both themes. The separate browser walk passed all 63 page and width combinations.

The pilot recorded mobile and desktop Chrome checks at 390 and 1280 pixels. Those results cover the pilot pages. Link checks and the presence of completion controls do not establish that a screen reader announces their state, or that every diagram’s reading order is clear. A human screen-reader walkthrough and a learner’s clean-machine Docker session remain separate checks. [Pilot record](STATUS.md)

## Originality

The comparison covered the public TestDriven.io course outline and preview, plus its public FastAPI and Docker repository. Its application summarises text. Flagpost instead follows a checkout team through saved switches, group rules, stable percentage rollout and evaluation history. Shared FastAPI, pytest and Docker conventions are expected. In the compared Python files, the scan found no match longer than two consecutive normalized, nonblank, non-comment lines. The paid lessons were unavailable for comparison. This establishes the scope of the public comparison and does not certify every phrase or third-party source. [Public course](https://testdriven.io/courses/tdd-fastapi/) · [Public reference repository](https://github.com/testdrivenio/fastapi-tdd-docker)

## Course SOP and factory

The preserved pilot notes already identified B-012 (a missing ignore rule allowed the virtual environment into Git), B-013 (the chapter compared a checkpoint before committing the learner’s files), and B-014 (a stopped database produced a connection error instead of the intended assertion). The pilot also recorded that the reviews so far were the author’s own. The independent replay adds evidence for the full course and surfaced the fresh-clone port, recovery and final-edit issues above. The recovered pilot findings are reconciled below. The build log and status record corroborate the original replay scope. [Build log](BUILD-LOG.md) · [Pilot status](STATUS.md)

For another course, keep a tagged code checkpoint, the learner-facing input and the expected observable result for each build chapter. Replay from both an empty directory and the preceding chapter. Check the specific assertion or HTTP response for intentional failures. Test recovery and voluntary detours with real branch names, working directories, ports and database state. Generate the site and test its rendered links and controls separately from the project suite. Archive the hosted run alongside the exact source revision so a later reviewer can repeat the same checks.

## Disposition of the recovered pilot findings

| Pilot finding | Current evidence and disposition |
| --- | --- |
| A01–A03, project initialization, pins and dataclass semantics | Chapter 3 starts in a new folder, restores four identified setup files and uses the lockfile. It separates Python’s patch version from the required minor version. Chapter 8 attributes field-wise equality to the dataclass and assignment protection to `frozen=True`. |
| A04–A07, disabled flags, test imports, table reset and migrations | Chapter 8 demonstrates the missing disabled-flag API case on a practice branch. Chapter 9 adds the regression to the normal suite. Chapter 8 explains the imports from the shared pytest setup. Chapter 6 checks database addresses before invoking its reset fixture through the supplied shell function. Running pytest directly bypasses that historical safeguard. Chapter 9 moves the check into the fixture. Chapter 5 and the CI job apply migrations separately from the fixture’s model-based table creation. |
| A08–A10, create versus switch, evaluation logging and Compose output | Chapters 1 and 7 distinguish creating a flag from changing it in chapter 12. Flagpost starts recording decisions in chapter 16. The earlier shop can choose to record a returned reason itself. Chapter 4 gives observable readiness checks, identifies sample output as captured and distinguishes a running container from a ready web server. Compose versions can display different output. |
| A11–A15, pytest diagnostics and selection, unused key, constraints and API docs | Chapter 3 distinguishes collection errors from failed assertions and directs readers to the precise line and response. Chapters 8 and 18 select a test file or a fully qualified test. Chapter 8 explains why the early decision object carries a key. Chapter 7 documents the checkpoint’s broad `IntegrityError` handler. Chapter 3 names the Swagger UI controls and tells readers which response to inspect. |
| L01–L05, entering chapter 8, service startup, remotes, comparisons and optional changes | Chapter 8 has a fresh clone and a continuing path, an explicit course remote, setup commands and a baseline. Checkpoint comparisons cover the project while excluding the course README and licence. The optional chapter 3 version route goes on a branch, followed by switching back and rerunning the baseline. |
| L06–L12, reading a diff, refactoring, scope, recovery and prompts | Chapter 3 now explains which side each sign represents in its checkpoint diff. It demonstrates an actual refactor and reruns the unchanged test. Chapter 8 discusses a possible shared lookup and the two routes’ different missing-key handling. Chapter 1 identifies when coding starts and what the finished service includes. Recovery copies and optional branches preserve earlier work. Prediction prompts precede different observable failures. Repeated phrasing and intrusions of author commentary are editorial judgments covered by the critical read. |
| E01–E13, claims and language | The editorial review checked the learning claims against the demonstrated behaviour. Examples now distinguish a passing health route from a migrated table, a successful HTTP response from an enabled feature, and a coverage percentage from evidence that a particular bug is caught. The outcome and acceptance criteria in chapter 20 can be exercised with the final four test cases. |
| D01–D14, figures, contrast, link names, IDs and page structure | The critical reader covered the design findings. The full-site browser check passed on 21 pages at 320, 390 and 1280 pixels. Its assertions cover headings, landmarks, keyboard skip navigation, named links, diagram text equivalents, theme switching, progress persistence and overflow. Automated checks provide partial accessibility coverage. Human screen-reader use and visual judgment of contrast and diagram meaning require separate review. [Browser assertions](../scripts/check_audit_pages.py) |
| O01–O02, sequence, changelog and primary-source mapping | The public comparison above covers the common instructional sequence as well as differences in the project, decisions and exercises. The changelog records Flagpost-specific changes and their consequences for learners. The chapter-by-chapter evidence map ties material teaching claims to pinned code and tests, replay scripts and upstream documentation. [Sources](SOURCES.md) |
| S01–S05, forward replay, stale captures, weak assertions, failed setup and overwritten evidence | The learner replay and hosted jobs exercise the progression. Capture generation now requires successful dependency setup, the declared command exit status and the expected text. A failed individual capture preserves its prior output. Text matching still uses a substring, and a successful comparison of that substring alone cannot establish that an entire transcript is current. The final release also compares all published excerpt outcomes with the completed replay and exercises specific response bodies and persisted decisions. [Capture script](../scripts/capture.py) · [Factory regression tests](../scripts/check_factory.py) |
| S06–S10, release guard, release checks, inventory, counts and diagrams | The release guard rejects a pilot edition or an incomplete set of reviewed chapters. Reading-mode previews and full release builds have distinct entry conditions. The browser check compares generated HTML with the expected page set. The release workflow checks the baseline, command reference, live decisions and final exercise. Checkpoint counts are recorded above. Page and figure checks supplement the manual comparison of worked examples against behaviour. |
| S11–S15, project-first evidence, test levels, versions, independent replay and figure review | Worked code is tied to tagged project revisions. Unit and in-process API tests are supplemented by HTTP requests against a running service. Lockfiles fix Python dependencies. Container image tags such as `python:3.13-slim` can still move. Independent replay and the browser audit add evidence beyond the author’s pilot. Diagram text equivalents and layout checks do not establish that every figure was recaptured from a live execution. |
| S16–S17, progress persistence and fixed troubleshooting-entry counts | Each course derives its storage key from the repository name. Flagpost keeps the original progress stored by chapter ID under `test-first-fastapi.done`. Refresh and course-map persistence are tested. Editions share that key, so an earlier completion can carry forward when a lesson changes. Troubleshooting entries should follow observed failures. A fixed quota can force filler into a simple lesson or omit real failure modes from a complex one. The lessons vary their entry counts and the reference chapters use task-specific guidance. |

The published tags preserve the service learners originally built. The review addresses their limitations in the instructions, recovery paths, later checkpoints and release checks. In particular, early tags retain the original development port mapping, and the chapter 6–8 shell guard protects only runs made through its wrapper.

## Five practices to carry into the next course

1. Run the chapter from its stated starting point twice, once in a continuing project and once in a fresh clone. Check the optional exercise and the way back.
2. Record the command, its expected exit status and the output that distinguishes the intended failure. Check those against the published excerpt and archive the run.
3. Exercise the rule, the route and a live HTTP request. Include a case that could pass at one level and fail at another.
4. Check all entry points before publication, including both default-branch READMEs. Test figures, keyboard focus, completion, mobile width and colour contrast on the actual rendered edition.
5. Publish the exact tested build. Compare the live pages and assets with that build. Retain immutable checkpoints and a source map, and record platform or human checks that did not take place.

## What earns its place on the page

The course map answers “where can I go next?” Its numbered list gives the same route as the drawing. The chapter 1 figure answers “who creates a flag, and who asks for a decision?” The chapter 3 system figure earns its space because it shows the test calling FastAPI before a server is running. The red–green–refactor loop is more abstract. Its value comes from the later wrong-body experiment and the refactor that leaves the test passing. Chapter 8 now uses one focused figure to show where each test gets its input. The saved disabled flag is the example that makes the difference visible.

Keep **Where we are**, **Steps** and **Checkpoint** in build chapters. A returning learner needs the starting tag, the edits and a way to recognise the resulting state. **Predict** earns its space before a failure with more than one plausible explanation. **If it failed** earns it when the symptom identifies a specific recovery step. **Check yourself** and **Try it** serve different purposes in chapter 8: explaining HTTP 200 is a reading check, while introducing the disabled-flag mistake tests whether the suite can catch it. **Next** gives the learner somewhere to continue or return. The changelog and command reference work as lookup pages without forcing them through this template.
