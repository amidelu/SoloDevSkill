#!/usr/bin/env python3
"""Rank the skills ALREADY INSTALLED on this machine against the project stack and the user's task.

Usage: find_skills.py --tags flutter,dart,riverpod --task "add offline cache" [--project-dir .] [--top 6]

Scans Claude Code (global + project + plugins), the shared ~/.agents store and Antigravity skill folders.
Prints only the top matches (name, scope, score, verdict, path) so the model never has to read the full
skill list. Verdict: strong >= 9, ok >= 5, weak < 5. Exit code 0 always; "NO GOOD MATCH" is printed
when nothing reaches `ok`, which is the cue to try search_registry.py.
"""
import argparse
import glob
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _skilllib import parse_frontmatter, score, verdict, words  # noqa: E402

HOME = os.path.expanduser("~")
SELF_NAMES = {"solo-dev", "dev-agent"}  # never recommend the orchestrators themselves


def roots(project):
    r = [(os.path.join(HOME, ".claude", "skills"), "global/claude"),
         (os.path.join(HOME, ".agents", "skills"), "global/shared"),
         (os.path.join(HOME, ".gemini", "config", "skills"), "global/antigravity"),
         (os.path.join(HOME, ".gemini", "antigravity", "skills"), "global/antigravity"),
         (os.path.join(HOME, ".gemini", "antigravity", "builtin", "skills"), "builtin/antigravity")]
    if project:
        r += [(os.path.join(project, ".claude", "skills"), "project/claude"),
              (os.path.join(project, ".agents", "skills"), "project/shared"),
              (os.path.join(project, ".agent", "skills"), "project/antigravity")]
    return r


def skill_files(base, max_depth):
    if not os.path.isdir(base): return
    base_depth = base.rstrip(os.sep).count(os.sep)
    for dp, dn, fn in os.walk(base, followlinks=True):
        if dp.count(os.sep) - base_depth >= max_depth: dn[:] = []
        dn[:] = [d for d in dn if d not in ("node_modules", ".git", "templates", "references", "scripts")]
        if "SKILL.md" in fn: yield os.path.join(dp, "SKILL.md")


def collect(project):
    seen, out = set(), []
    sources = [(b, s, 3) for b, s in roots(project)]
    # Claude Code plugins: use the install paths Claude itself recorded (avoids stale cached versions).
    try:
        with open(os.path.join(HOME, ".claude", "plugins", "installed_plugins.json")) as fh:
            for entries in json.load(fh).get("plugins", {}).values():
                for e in entries:
                    if e.get("installPath"): sources.append((e["installPath"], "plugin", 5))
    except (OSError, ValueError):
        pass
    sources.append((os.path.join(HOME, ".claude", "plugins", "data"), "plugin", 6))
    # Claude desktop app: org/account plugins and skills live under Application Support.
    app = os.path.join(HOME, "Library", "Application Support", "Claude", "local-agent-mode-sessions")
    for pat in ("*/*/rpm/plugin_*/skills", "skills-plugin/*/*/skills", "*/*/skills-plugin/*/*/skills"):
        for b in glob.glob(os.path.join(app, pat)): sources.append((b, "plugin/app", 2))
    for base, scope, depth in sources:
        for f in skill_files(base, depth):
            real = os.path.realpath(f)
            if real in seen: continue
            seen.add(real)
            try:
                with open(f, encoding="utf-8", errors="replace") as fh:
                    fm = parse_frontmatter(fh.read(4000))
            except OSError:
                continue
            name = fm.get("name") or os.path.basename(os.path.dirname(f))
            if name in SELF_NAMES: continue
            out.append({"name": name, "desc": fm.get("description", ""), "scope": scope, "path": f})
    # Same skill linked into several stores: keep one, prefer project > global.
    best = {}
    for s in out:
        k = s["name"]
        if k not in best or ("project" in s["scope"] and "project" not in best[k]["scope"]): best[k] = s
    return list(best.values())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tags", default="", help="comma list from detect_stack.py")
    ap.add_argument("--task", default="")
    ap.add_argument("--project-dir", default=".")
    ap.add_argument("--top", type=int, default=6)
    a = ap.parse_args()
    tags = [t.strip().lower() for t in a.tags.split(",") if t.strip()]
    tw = list(dict.fromkeys(words(a.task)))
    skills = collect(os.path.abspath(a.project_dir))
    ranked = []
    for s in skills:
        sc, why = score(s["name"], s["desc"], tags, tw)
        if sc > 0: ranked.append((sc, why, s))
    ranked.sort(key=lambda x: -x[0])
    print(f"Scanned {len(skills)} installed skills. Tags: {','.join(tags) or '-'} | task words: {' '.join(tw[:10]) or '-'}")
    top = ranked[: a.top]
    for sc, why, s in top:
        print(f"- [{verdict(sc):6}] {s['name']}  score={sc:.1f}  ({s['scope']})  matched: {', '.join(why)}\n    {s['desc'][:140]}\n    {s['path']}")
    if not top or verdict(top[0][0]) == "weak":
        print("\nNO GOOD MATCH among installed skills -> run search_registry.py next.")
    else:
        print(f"\nBEST: {top[0][2]['name']}  (read its SKILL.md and follow it for the matching part of the task)")


if __name__ == "__main__":
    main()
