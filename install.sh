#!/usr/bin/env bash
# Install the solo-dev skill (single agent, no subagents).
#   ./install.sh claude                    # ~/.claude/skills/solo-dev           (all projects)
#   ./install.sh claude --project <dir>    # <dir>/.claude/skills/solo-dev        (one project)
#   ./install.sh antigravity               # ~/.gemini/config/skills/solo-dev
#   ./install.sh antigravity --project <dir>  # <dir>/.agent/skills/solo-dev
#   ./install.sh all                       # both, globally
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
NAME="solo-dev"

copy_to() {  # copy_to <skills_dir>
  local dest="$1/$NAME"
  mkdir -p "$1"
  rm -rf "$dest"
  mkdir -p "$dest"
  cp -R "$HERE/SKILL.md" "$HERE/scripts" "$HERE/references" "$HERE/templates" "$dest/"
  find "$dest" -name "__pycache__" -type d -prune -exec rm -rf {} + 2>/dev/null || true
  chmod +x "$dest"/scripts/*.py
  echo "✅ Installed $NAME → $dest"
}

platform="${1:-}"; shift || true
project=""
if [[ "${1:-}" == "--project" ]]; then
  [[ -n "${2:-}" && -d "$2" ]] || { echo "--project needs an existing directory." >&2; exit 1; }
  project="$(cd "$2" && pwd)"
fi

case "$platform" in
  claude)      copy_to "${project:-$HOME}/.claude/skills" ;;
  antigravity) if [[ -n $project ]]; then copy_to "$project/.agent/skills"; else copy_to "$HOME/.gemini/config/skills"; fi ;;
  all)         copy_to "$HOME/.claude/skills"; copy_to "$HOME/.gemini/config/skills" ;;
  *) sed -n '2,8p' "$0" | sed 's/^# \{0,1\}//' >&2; exit 1 ;;
esac
echo "Open a new session and run: /$NAME <your task>"
