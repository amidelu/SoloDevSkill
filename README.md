# solo-dev

Single-agent development workflow skill for **Claude Code** and **Antigravity** (no subagents).

Runs the full engineering pipeline (**Design → Implement → Review → Security → Test → Docs**) inside one conversation context so project files are read once instead of once per subagent, while deterministic Python scripts handle stack detection and skill discovery without spending model tokens.

## Installation

```bash
./install.sh claude                        # Global: ~/.claude/skills/solo-dev
./install.sh claude --project <dir>        # Project: <dir>/.claude/skills/solo-dev
./install.sh antigravity                   # Global: ~/.gemini/config/skills/solo-dev
./install.sh antigravity --project <dir>   # Project: <dir>/.agent/skills/solo-dev
./install.sh all                           # Both, globally
```

Open a new session and run:

```text
/solo-dev <your task>
```

You can also ask `"which skill should I use"` / `"find a skill for this project"`, or run `/solo-dev init` to scaffold `AGENTS.md`, `CLAUDE.md`, and `docs/` from `templates/` when missing.

### Uninstall

Mirrors `install.sh` flags and verifies `SKILL.md` (`name: solo-dev`) before removing:

```bash
./uninstall.sh claude|antigravity|all [--project <dir>] [--dry-run]
```

## How It Works

1. **Understand the project (`scripts/detect_stack.py`)**
   - Scans manifests (monorepo-aware, default `--depth 3`, supports `--json`) across Dart/Flutter, Node.js/TypeScript/JavaScript, Python, Rust, Go, Java (Maven/Gradle), Kotlin/Android, Swift, Ruby, PHP, C#/.NET, and Elixir.
   - Outputs language, framework, package manager, state/routing/notable libs, layout hints, lint/format/typecheck/test/build commands, git status, existing `AGENTS.md`/`CLAUDE.md`/`docs/`, and stack `tags`.
   - Anchors the session with a **Stack lock** and loads `AGENTS.md` (or offers to initialize missing context files from `templates/`).

2. **Match installed skills (`scripts/find_skills.py`)**
   - Scans installed skills across Claude (`~/.claude/skills`, project `.claude/skills`, installed plugins, Claude Desktop app plugins), shared (`~/.agents/skills`, project `.agents/skills`), and Antigravity (`~/.gemini/config/skills`, `~/.gemini/antigravity/skills`, builtin skills, project `.agent/skills`).
   - Scores and ranks matches (`strong`, `ok`, `weak`) by stack tags and task keywords.

3. **Search registries on miss (`scripts/search_registry.py` & `scripts/install_skill.py`)**
   - When no local skill reaches `ok`, searches GitHub skill repositories configured in `scripts/registries.json` (`claude`, `antigravity`, and `shared` lists), caching metadata for 24 hours in `~/.cache/solo-dev` (falls back to `npx skills find` if needed).
   - Vets candidate `SKILL.md` files and asks whether to install **globally**, **project-only**, or **skip** before running `npx --yes skills add ...` via `scripts/install_skill.py --execute`.

4. **Execute phases inline (`references/`)**
   - Scales phases to task size, loading checklists only when needed:
     - **Phase 1 — Design (UI):** `references/ui-work.md` (design source, tokens, presentation-only seam, states, accessibility, responsiveness).
     - **Phase 2 — Implement:** follows Stack lock and `AGENTS.md`; asks before adding third-party dependencies.
     - **Phase 3 — Review & Security:** `references/quality-gates.md` (Pass A code quality + analyzer/linter, Pass B security & resource lifecycle over `git diff`, capped at 3 fix rounds).
     - **Phase 4 — Test & Phase 5 — Docs:** `references/testing-docs.md` (targeted tests without weakening existing ones; in-place `docs/` updates).

5. **Finish**
   - Reports a concise summary with changed files, guiding skills, actual commands and counts run, and anything skipped or unresolved. Never commits, pushes, branches, or opens PRs unless asked.

## Project Structure

```text
solo-dev/
├── SKILL.md                    # Skill definition and 5-step orchestration instructions
├── install.sh                  # Installer for Claude Code and Antigravity
├── uninstall.sh                # Uninstaller with --dry-run safety check
├── references/
│   ├── ui-work.md              # Phase 1 UI design checklist
│   ├── quality-gates.md        # Phase 3 code review & security audit checklists
│   └── testing-docs.md         # Phase 4 testing & Phase 5 documentation rules
├── scripts/
│   ├── _skilllib.py            # Frontmatter parser and keyword/tag scoring
│   ├── detect_stack.py         # Manifest-based stack & command detector
│   ├── find_skills.py          # Local skill scanner and ranker
│   ├── search_registry.py      # GitHub skill registry searcher with 24h cache
│   ├── install_skill.py        # Dry-run/execute wrapper around `npx skills add`
│   └── registries.json         # Registry repo definitions (claude, antigravity, shared)
├── templates/
│   ├── AGENTS.md               # Starter project rules template
│   ├── CLAUDE.md               # Claude Code entrypoint importing @AGENTS.md
│   └── docs/                   # Starter business/ and technical/ docs structure
└── LICENSE                     # MIT License
```

## Configuration & Requirements

- **Python 3** (stdlib only; Python 3.11+ uses `tomllib` for structured `pyproject.toml` parsing).
- **Node.js (`npx`)** required only when installing or searching skills via `npx skills`.
- **Registries:** Edit `scripts/registries.json` to add or remove GitHub repositories following `<path>/<skill-name>/SKILL.md`.
- **GitHub rate limits:** `search_registry.py` uses public GitHub APIs; set `GITHUB_TOKEN` to raise the unauthenticated 60 req/hr limit.

## License

[MIT](LICENSE)
