---
outcome: you can tell whether a course update means you need to change your code.
---

Suppose you’ve finished a chapter and your tests pass. A week later, you come back and the example looks different. Do you need to redo the chapter?

Start here. This page records what changed and what, if anything, you need to do. If this is your first visit, you can skip the history. There’s nothing to install for this chapter.

## Edition 1.0.1 · 24 December 2026

If you rejoin from a checkpoint, check the port setting before starting Docker. Chapter 5 now gives each recovery run its own database. Chapter 20 names the helper to keep when you edit the list route. You can also choose a light or dark page in the footer. Your project code and checkpoint tags stay the same.

## Edition 1.0 · 24 December 2026

All 20 chapters are available. [Chapter 20](next-steps.md) ends the course with a test-first list filter for your own practice branch. The finished project checkpoint is `ch-faster-pipeline`.

## Edition 0.19 · 24 December 2026

[Chapter 19](final-structure.md) follows one decision through the finished service and links every tracked file to the chapter 17 checkpoint.

## Edition 0.18 · 24 December 2026

[Chapter 18](command-reference.md) collects the commands from the build chapters and gives you a short practice session on the finished service. The examples use the chapter 17 checkpoint.

## Edition 0.17 · 3 December 2026

[Chapter 17](faster-pipeline.md) checks the contents of the release image and reuses dependency layers across GitHub Actions runs. Start from chapter 16. Your development image and database stay as they are.

## Edition 0.16 · 3 December 2026

[Chapter 16](evaluation-log.md) adds an evaluation log. Start from chapter 15 and apply the migration before using the new route code. The response format stays the same.

## Edition 0.15 · 3 December 2026

[Chapter 15](test-doubles.md) adds four tests you can run without Postgres. If SQLAlchemy reports a timeout during evaluation, the API now returns 503. Start from chapter 14. No migration is needed.

## Edition 0.14 · 3 December 2026

[Chapter 14](percentage-rollout.md) adds a whole-number rollout percentage. Start with chapter 13. Existing flags get 100% and keep their group rules. You can change the percentage with PATCH.

## Edition 0.13 · 3 December 2026

[Chapter 13](targeting-rules.md) adds an optional target group and a database migration. Existing flags keep their behaviour. Creating a flag now rejects unknown fields, so check the spelling of any fields you send.

## Edition 0.12 · 3 December 2026

[Chapter 12](update-and-delete.md) adds PATCH and DELETE. Use the development stack again. Keep the chapter 11 release files as they are. Try writing the tests before opening the worked examples.

## Edition 0.11 · 3 December 2026

[Chapter 11](production-image-and-deploy.md) adds a release image and two jobs to the chapter 10 workflow. The hosted deployment runs for the duration of the job. You can keep a separate copy running on your computer.

## Edition 0.10 · 3 December 2026

[Chapter 10](continuous-integration.md) adds a GitHub Actions workflow. Keep your chapter 9 files. You’ll need a GitHub repository you can push to. The chapter also links to three worked runs you can inspect.

## Edition 0.9 · 3 December 2026

[Chapter 9](quality-gates.md) starts Part 2. Return to the chapter 8 checkpoint if you tried the extra exercise. We’ll keep that test, check the database addresses inside the fixture and add one command for lint, formatting and coverage.

## Edition 0.8 · 3 December 2026

[Chapter 8](evaluate-a-flag.md) completes Part 1. Start with chapter 7. The original checkpoint still has 16 tests. An extra exercise shows how a seventeenth test catches a disabled flag reported as missing.

## Edition 0.7 · 3 December 2026

[Chapter 7](create-and-read-flags.md) adds three routes. Keep your chapter 6 files and start a fresh practice database. The new test command accepts file names.

## Edition 0.6 · 3 December 2026

[Chapter 6](test-setup.md) changes the health response. Keep your chapter 5 files. You’ll replace the health test and run it against a separate, disposable database. Read the database checks before you run pytest.

## Edition 0.5 · 3 December 2026

[Chapter 5](database.md) adds Postgres. Start with your chapter 4 files. You’ll rebuild the web image and save your database in a Docker volume.

## Edition 0.4 · 3 December 2026

[Chapter 4](containers.md) adds Docker to the project. Keep your chapter 3 code. You’ll add three files, run the same test in a container and check what happens when you edit the response on your computer.

## Edition 0.3 · 3 December 2026

**Chapter 3 is ready.** If you already built the health check, keep your work. The final code hasn’t changed. The new setup uses four saved configuration files so different versions of uv won’t give you different starter projects. Compare your files at the [checkpoint](first-endpoint.md#checkpoint) before you continue. Older setups may include an extra `src` folder. To practise the refactoring, try [steps 4 and 5](first-endpoint.md#4-make-the-test-pass) in a separate copy.

## Edition 0.2 · 3 December 2026

**If you read the pilot, keep your work.** This update changes the explanation in chapter 1. The Flagpost code is the same.

The pilot said a teammate could use `POST /flags` to switch a flag on or off. That’s only true when you first create the flag. If you send another `POST` with the same key, Flagpost replies with `409 Conflict`. It leaves the saved flag alone.

Take the shop from [What we build](what-we-build.md). You created `new-checkout` with `enabled` set to `false`. You send a second request with the same key and `enabled` set to `true`.

**Which checkout will the next customer see?**

<!-- course-check -->
### Show the answer

The old checkout. The second request failed, so the saved value is still `false`. The shop gets `flag_disabled` when it asks for a decision. We’ll add a way to change an existing flag in chapter 12.
<!-- /course-check -->

Chapter 1 also shows why a spelling mistake can leave a customer on the old checkout. Compare the reasons in the [decision table](what-we-build.md#why-give-a-reason-when-the-answer-is-off).

The reading site now adds chapters in order. If you’ve already tried the pilot, you can keep your files while you wait for the next chapter.

## Edition 0.1 · 3 December 2026

The pilot included three sample chapters. Chapter 1 introduced Flagpost, chapter 3 built a health check and chapter 8 evaluated a flag. Chapters 4 to 7 weren’t included, so you couldn’t build straight through from chapter 3 to chapter 8.

## Which version should I compare?

A **course edition** tells you which instructions you’re reading. A **project checkpoint** is a saved copy of the code after a build chapter. They can change independently.

For example, the explanation of `409 Conflict` changed in edition 0.2. The [Part 1 checkpoint](https://github.com/vishalkhondre/test-first-fastapi-project/tree/59bb32039774bf6c079fd3aa5d6c52f8f15d4176) stayed the same. You don’t need to download it again.

When you’re checking your own code, use the checkpoint named in the chapter you just finished. Comparing your first health check with the end of Part 1 would show a long list of differences, including a whole database you haven’t added yet.

## Next

In [chapter 3](first-endpoint.md) you’ll start with an empty folder and write a test for `GET /health`. You’ll see what happens when Python can’t find the application, then what happens when the application can’t find the route.
