# Phase 4 — Tests · Phase 5 — Docs (inline)

## Testing
1. **Discover tooling:** `AGENTS.md` testing section, else the detector's `tests:` and `test=` command, else existing test folders. Mirror their structure, naming and mocking style.
2. **Write tests for the changed behaviour, not the whole app:**
   - unit tests for business logic/services/utilities;
   - widget/component or endpoint/route tests for UI/API surfaces;
   - integration tests only where the project already has them and the change crosses layers.
   Cover the happy path, at least one error path, and the edge cases you noticed during review.
3. **Boundary:** while testing, only touch test files (`test/`, `tests/`, `__tests__/`, `integration_test/`, `*_test.*`, `*.spec.*`). If the test reveals a production bug, fix it as a *separate, explicit* step (back in Implement), not silently inside the test phase.
4. **Run** the relevant suite plus analyzer with the project's own commands. Report command + pass/fail counts. A failing test is `FAIL` with the error and the production `file:line` you suspect. Fix loop capped at 3 rounds; after a production fix, re-run Review/Security on the new diff.
5. Never delete or weaken an existing test to get green, and say plainly if a suite could not be run (no emulator, missing env) rather than implying it passed.

Stack commands: Flutter `flutter test` (+`flutter test integration_test` if present) · Python `uv run pytest` / `poetry run pytest` / `pytest` · Node `npm test` / `pnpm test` (vitest/jest) · Go `go test ./...` · Rust `cargo test` · Gradle `./gradlew test`.

## Docs
Only when behaviour, API, data models, setup or a significant decision changed. Update in place; never duplicate a topic.

- Follow the layout in `AGENTS.md` / existing `docs/`. Default if `docs/` is missing (copy from `templates/docs/` first):
  `docs/README.md` (index) · `CHANGELOG.md` (dated entry) · `business/{overview,glossary,features/<feature>.md}` · `technical/{architecture,api,data-models,setup}.md` · `technical/decisions/NNNN-<title>.md` (ADR for significant design choices).
- Document what the code actually does, cite source paths; business docs in plain language, technical docs precise.
- Env vars: names only. Never include secrets, tokens or real credentials.
- Only touch Markdown under `docs/`, plus the "Shared API Contract" section of `AGENTS.md` if endpoints changed. Never rewrite the rest of `AGENTS.md`/`CLAUDE.md`.
- Keep `docs/README.md` links current.
