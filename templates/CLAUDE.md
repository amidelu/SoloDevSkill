<!--
  SAMPLE FILE — copy to the root of your project as CLAUDE.md (next to AGENTS.md).
  Claude Code loads CLAUDE.md automatically at the start of every session; it does not read AGENTS.md
  on its own, so this file imports it. Keep project rules in AGENTS.md only (single source of truth,
  shared with Antigravity and other tools) and put only Claude Code–specific notes here.
  Replace every [bracketed placeholder], delete lines that do not apply, and remove this comment.
  Personal, uncommitted preferences belong in CLAUDE.local.md (add it to .gitignore).
-->
# CLAUDE.md

## Project Rules
@AGENTS.md

## Project Documentation
@docs/README.md

<!-- Monorepo: also import each sub-project's rules, e.g.
@mobile/AGENTS.md
@backend/AGENTS.md
-->

## Working in This Repo with Claude Code

- **Multi-step features and bug fixes:** run `/solo-dev <task>`. One agent detects the stack, picks the best skill, then implements, reviews, security-checks, tests and documents the change, following the quality gates in `AGENTS.md`. It does not spawn subagents.
- **Small, single-file changes:** work directly, but still follow `AGENTS.md`, run its lint and test commands before finishing, and ask the `doc-writer` agent to update `docs/` if behaviour, APIs, or data models changed.
- **Documentation:** all business and technical Markdown lives in `docs/` (structure in `AGENTS.md` §8). Update existing docs in place; never scatter new `.md` files elsewhere in the repo.
- **Git:** never commit, push, or open PRs unless asked. [e.g., Branch naming: `feature/<ticket>-<slug>`; Conventional Commits.]

## Claude Code–Specific Notes
- [e.g., MCP servers this project relies on: Dart MCP for analysis/hot reload, Figma MCP for designs]
- [e.g., Commands that need approval or must never run: `flutter clean`, database migrations against shared environments]
- [e.g., Generated files never to edit by hand: `*.g.dart`, `*.freezed.dart`, `openapi/` client]
