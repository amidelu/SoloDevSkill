# Phase 3 — Review pass, then Security pass (inline, read-only stance)

Get the change set cheaply: `git status --porcelain` and `git diff --stat`, then `git diff` for the files that matter. For files that are new/untracked, read them. Never edit while you are in a pass; collect findings first, fix after, then re-run the pass on what you changed.

Report findings as `file:line — problem — fix` and end each pass with **PASS** or **FAIL**. Don't fail on style the project doesn't enforce.

## Pass A — Code quality
Run the project's analyzer/linter/typechecker in check mode (commands from `detect_stack.py`: `flutter analyze`, `ruff check .`, `eslint`, `tsc --noEmit`, `cargo clippy`, `go vet ./...`, …) through the project's package manager. Then read the diff for:
- Respects `AGENTS.md` and existing architecture: layer boundaries, folder placement, naming, no competing state/DI/routing library.
- Separation of concerns: no business logic in UI, no UI types in data/domain layers.
- Duplication and over-engineering: reuse existing helpers; no speculative abstractions.
- Error handling: failures surfaced as the project's error type, no empty `catch`, no swallowed futures/promises.
- Resource disposal and lifecycle (see Pass B).
- Null/edge cases at boundaries, off-by-one, time zones, empty collections.
- Leftover debug code: `print`, `console.log`, TODO hacks, commented-out blocks.

## Pass B — Security and resource leaks
**Leaks / lifecycle**
- Streams, subscriptions, controllers, timers, listeners, animation controllers, focus nodes, text controllers: created ⇒ disposed/cancelled.
- DB sessions/connections, file handles, HTTP clients, sockets: closed or scoped (`with`, `using`, `finally`, `defer`).
- Async work touching UI/context after the component is gone (Flutter `mounted`, React effect cleanup, abort controllers).
- Unbounded caches, growing lists, global singletons holding references.

**Security**
- Injection: string-built SQL/NoSQL/shell/HTML; use parameters, escaping, allowlists.
- AuthN/AuthZ: every new endpoint/screen action checks identity *and* ownership; no trusting client-supplied IDs/roles.
- Input validation at every trust boundary (request bodies, deep links, files, env).
- Secrets: no keys/tokens/passwords/real URLs in code, config, tests, docs or logs. `.env` stays gitignored.
- Storage: tokens in secure storage/keychain, not plain preferences/localStorage.
- Logging: no PII/tokens/full payloads.
- Transport: HTTPS only; no disabled certificate checks; CORS not `*` for credentialed APIs.
- Dependencies: any package you added is justified and from a trusted source.

Severity: CRITICAL/HIGH ⇒ FAIL. MEDIUM ⇒ fix if cheap, else list. LOW ⇒ advisory only.

## Loop
FAIL → fix → re-run the failing pass only → at most 3 rounds, then stop and report what remains.
