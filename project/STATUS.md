# STATUS

**Last verified:** 2026-12-03. Local replay of six checkpoints passed (Python 3.13.18, PostgreSQL 16.15):
`ch-first-endpoint` 1 test, `ch-containers` 1, `ch-database` 1 + migration, `ch-test-setup` 1 + migration,
`ch-create-and-read-flags` 11 + migration, `ch-evaluate-a-flag` 16 + migration.

**Docker replay:** passed on 2026-12-03, run 47045761215 of Replay chapter checkpoints: `ch-containers`,
`ch-database`, `ch-test-setup`, `ch-create-and-read-flags` and `ch-evaluate-a-flag` each built with Docker
Compose on a clean runner (Python 3.13.18 in the image), ran their tests and answered `/health`.

## Done
- Brief, decisions, reference project to chapter 8, build log, checkpoints published as branches.

## Next (one action)
- Build the three-chapter pilot (chapters 1, 3, 8): extend the generator from `ai-sdlc-kpis-map` with a
  chapter page type, code pulled from checkpoints, previous/next links and progress; write the chapters
  with their figures; deliver a preview to Vishal.

## Open
- Deploy host not chosen (needs official pricing pages and a real deploy).
- Tags for chapters after 8 are pushed by Vishal at release (D-009).
- A person's clean-machine run of the Docker chapters is pending.
