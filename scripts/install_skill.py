#!/usr/bin/env python3
"""Install ONE skill the user has approved, via the open `skills` CLI (npx skills add).

Usage:
  install_skill.py --source owner/repo --skill name --platform claude|antigravity --scope global|project
                   [--project-dir .] [--execute]

Without --execute this only prints the command (dry run). Run with --execute only after the user said yes.
  scope global  -> user-level (-g): available in every project
  scope project -> run inside --project-dir without -g: files land in that project only
                   (.claude/skills or .agent/skills, depending on platform)
"""
import argparse
import os
import shutil
import subprocess
import sys

AGENT_FLAG = {"claude": "claude-code", "antigravity": "antigravity"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", required=True, help="owner/repo or git URL")
    ap.add_argument("--skill", required=True)
    ap.add_argument("--platform", choices=list(AGENT_FLAG), default="claude")
    ap.add_argument("--scope", choices=["global", "project"], required=True)
    ap.add_argument("--project-dir", default=".")
    ap.add_argument("--execute", action="store_true")
    a = ap.parse_args()
    cmd = ["npx", "--yes", "skills", "add", a.source, "--skill", a.skill, "-a", AGENT_FLAG[a.platform], "-y"]
    if a.scope == "global": cmd.append("-g")
    cwd = os.path.abspath(a.project_dir)
    print(f"[{a.scope}] (cwd={cwd if a.scope == 'project' else '~'}) $ {' '.join(cmd)}")
    if not a.execute:
        print("Dry run. Re-run with --execute after the user approves.")
        return
    if not shutil.which("npx"):
        sys.exit("npx not found. Install Node.js, or copy the skill folder from the source repo into the target skills dir manually.")
    r = subprocess.run(cmd, cwd=cwd if a.scope == "project" else os.path.expanduser("~"))
    if r.returncode == 0:
        print("Installed. A restart/new session may be needed before the host lists it; you can still read its SKILL.md now.")
    sys.exit(r.returncode)


if __name__ == "__main__":
    main()
