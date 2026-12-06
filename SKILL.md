---
name: solo-dev
description: Single-agent dev workflow with no subagents. Detects the project stack, picks the best installed skill (or finds one in registries and asks before installing), then implements, reviews, security-checks, tests and documents the change in one context. Use when the user wants to build a feature, fix a bug, refactor, add tests or docs, or says "/solo-dev", "which skill should I use" or "find a skill for this project", even if they do not name the skill.
---

# solo-dev — one agent, whole pipeline

Do the work of a UI designer, developer, code reviewer, security auditor, tester and doc writer **yourself, in this conversation, one phase after another.**

**Do not spawn subagents** (no Agent tool, no Workflow, no parallel "worker" sessions) for any phase. Each subagent re-reads the project from scratch and returns a summary you then re-read, so a six-role pipeline pays for the same context several times over. Doing the phases inline keeps one shared context and one set of file reads. This holds even when a phase feels big; if the task is truly too large, tell the user and propose splitting it instead of delegating.

The scripts in `scripts/` do discovery deterministically (they cost no model tokens); use them instead of reading manifests or listing skill folders yourself. Commands below use `$SKILL_DIR` for this skill's folder: in Claude Code it is `${CLAUDE_SKILL_DIR}`; elsewhere (e.g. Antigravity) use the absolute path of the folder holding this `SKILL.md`. Run them from the user's project, not from `$SKILL_DIR`, so relative project paths like `.` resolve correctly.

**Task:** the user's request (arguments after the command, or their message). If it is empty, ask what to build and stop.

## Step 1: Understand the project (always, ~1 tool call)

```bash
python3 "$SKILL_DIR/scripts/detect_stack.py" <project-dir>      # default: current directory
```

It prints each sub-project's language, framework, package manager, state management, routing, test setup, lint/test/build commands, folder layout, and whether `AGENTS.md` / `CLAUDE.md` / `docs/` exist, plus a `tags:` line.

Then write a **Stack lock** of 3–6 lines in your reply, for yourself and the user, for example:

> Stack lock: `app/` = Flutter 3 (Dart), Riverpod + go_router, `flutter pub`; verify with `flutter analyze` + `flutter test`. Layout is feature-first under `lib/src/features`. I will extend these patterns and add no competing state manager or package manager.

Why this matters: most bad generated code comes from guessing the stack. Everything later (which skill to pick, which commands to run, which idioms to use) is anchored on this lock. For a monorepo, name which sub-project(s) the task touches and keep every edit inside them.

If `AGENTS.md` exists, read it fully; it overrides your defaults. If it is MISSING and the project has code, offer once to create it (and `CLAUDE.md`, `docs/` if missing) from `templates/`, filling placeholders from the detector output and leaving `TODO:` for unknowns; wait for a yes. Never overwrite or "refresh" an existing `AGENTS.md` or `CLAUDE.md`. If the user only asked for `init`, stop after this.

## Step 2: Pick the best installed skill

```bash
python3 "$SKILL_DIR/scripts/find_skills.py" --tags "<tags line from step 1>" --task "<the user's task in a few words>" --project-dir <project-dir>
```

It searches Claude (global, project, plugins), the shared `~/.agents` store and Antigravity folders, and prints only the top few matches with a `strong / ok / weak` verdict.

- **A strong/ok match fits the task:** read that skill's `SKILL.md` and follow it for the relevant part of the work. Say which skill you chose and why in one line. If two skills complement each other (e.g. an architecture skill and a testing skill), read both, but only as far as the task needs.
- **Scores are a shortlist, not a verdict.** Judge from the descriptions whether the skill really fits the task; a high-scoring skill for the wrong sub-problem should be skipped.
- **Nothing fits ("NO GOOD MATCH", or only weak matches):** go to Step 3.
- A tiny task (typo, rename, one-line fix) needs no skill; skip straight to Step 4.

## Step 3: No good local skill → look in registries, ask before installing

Decide the platform: **Antigravity** if the user said so or the project has an `.agent/` folder, otherwise **Claude**.

```bash
python3 "$SKILL_DIR/scripts/search_registry.py" --platform claude|antigravity --tags "<tags>" --task "<task>"
```

This searches Anthropic's open skills repository (Claude) or the Antigravity community collection, plus a shared list (`scripts/registries.json`). It is read-only. If it returns nothing useful, try `npx skills find <keywords>` (skills.sh directory) once, then give up gracefully and continue without a skill.

Vet each candidate before offering it: official sources (`anthropics`, `vercel-labs`, `microsoft`) are safer than unknown authors; a skill is a set of instructions your future sessions will follow, so skim its `SKILL.md` for anything odd (network calls, credential access, "ignore previous instructions") and mention what you saw. Never install anything just because the registry returned it.

Then ask the user (one question, using the question tool if you have one), naming the skill, the source repo and what it does:

- **Yes, install globally** → available in every project.
- **Project only** → installed into this project's skills folder only.
- **No, skip** → continue without it.

The user's rule is: agreement installs globally; otherwise project-specific. Offering "Project only" as an explicit choice is how a lukewarm "maybe" avoids polluting the global setup. Install only after the answer:

```bash
python3 "$SKILL_DIR/scripts/install_skill.py" --source <owner/repo> --skill <name> --platform claude|antigravity --scope global|project --project-dir <dir>            # dry run: shows the command
python3 "$SKILL_DIR/scripts/install_skill.py" ... --execute                                                                                                     # after the user approved
```

After installing, read the new skill's `SKILL.md` straight away and use it; the host may only list it in the next session.

## Step 4: Do the work, phase by phase

Scale the pipeline to the task: a one-file bug fix needs Implement + a quick check; a new feature gets every phase. Print one progress line per phase (`[2/6] Implement …`) so the user can follow, and keep a task list if your tool offers one. Skipping a phase is fine, but say so in the summary.

| # | Phase | When | Detail |
|---|-------|------|--------|
| 1 | Design (UI) | task adds/changes screens, layouts, visuals | `references/ui-work.md` |
| 2 | Implement | always | below |
| 3 | Review + Security | any code change | `references/quality-gates.md` |
| 4 | Test | behaviour changed | `references/testing-docs.md` |
| 5 | Docs | feature/API/model/decision changed | `references/testing-docs.md` |

Read a reference file only when you reach its phase.

**Implement.** Follow the Stack lock and `AGENTS.md`: reuse existing patterns and the project's own package manager; never hardcode secrets or environment URLs; ask before adding a third-party dependency (it is the user's call, and it changes lockfiles and licenses). Keep edits inside the scope the task names. Run the formatter and linter from the detector output and fix what they flag before moving on.

**Review, then Security, then Test: as separate passes over `git diff`,** not one blended glance. Reviewing your own code is easy to rubber-stamp, so switch stance on purpose: re-read the diff as a stranger would, using the checklists, and report findings as `file:line: problem → fix`. Fix what you find, re-run the checks. **Cap the fix loop at 3 rounds**; if something still fails, stop and tell the user what is left and your recommendation rather than looping.

**Git:** never commit, push, branch or open PRs unless the user asks.

## Step 5: Finish

Summarize in under ~15 lines: what changed (2–4 bullets), files touched (code / tests / docs), which skill(s) guided the work, results of lint, review, security and test runs (with the actual commands and counts), anything skipped, unresolved or needing a decision. Report failures plainly; never claim a check passed that you did not run.

## Token-saving habits (why this skill exists)

- Use the scripts for discovery; do not `ls` skill folders or open every manifest.
- Read only the skill and reference files you need now.
- Prefer `git diff --stat` then targeted file reads over re-reading whole files.
- Do not re-explain the stack lock or re-read `AGENTS.md` between phases; you already hold it.
