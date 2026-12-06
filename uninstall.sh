#!/usr/bin/env bash
# Uninstall the solo-dev skill (mirror of install.sh).
#   ./uninstall.sh claude                    # ~/.claude/skills/solo-dev
#   ./uninstall.sh claude --project <dir>    # <dir>/.claude/skills/solo-dev
#   ./uninstall.sh antigravity               # ~/.gemini/config/skills/solo-dev
#   ./uninstall.sh antigravity --project <dir>  # <dir>/.agent/skills/solo-dev
#   ./uninstall.sh all                       # both, globally
# Add --dry-run (anywhere) to list what would be removed without deleting.
set -euo pipefail
NAME="solo-dev"

dry=0; args=()
for a in "$@"; do [[ "$a" == "--dry-run" ]] && dry=1 || args+=("$a"); done
set -- "${args[@]+"${args[@]}"}"

remove_from() {  # remove_from <skills_dir>
  local dest="$1/$NAME"
  if [[ ! -e "$dest" ]]; then echo "– Not installed: $dest"; return; fi
  # Safety: only delete a folder that really is this skill.
  if [[ ! -f "$dest/SKILL.md" ]] || ! grep -q "^name: $NAME\$" "$dest/SKILL.md"; then
    echo "⚠️  Skipping $dest: no SKILL.md with 'name: $NAME' (not this skill?)" >&2; return
  fi
  if (( dry )); then echo "Would remove $dest"; else rm -rf "$dest"; echo "🗑️  Removed $dest"; fi
}

platform="${1:-}"; shift || true
project=""
if [[ "${1:-}" == "--project" ]]; then
  [[ -n "${2:-}" && -d "$2" ]] || { echo "--project needs an existing directory." >&2; exit 1; }
  project="$(cd "$2" && pwd)"
fi

case "$platform" in
  claude)      remove_from "${project:-$HOME}/.claude/skills" ;;
  antigravity) if [[ -n $project ]]; then remove_from "$project/.agent/skills"; else remove_from "$HOME/.gemini/config/skills"; fi ;;
  all)         remove_from "$HOME/.claude/skills"; remove_from "$HOME/.gemini/config/skills" ;;
  *) sed -n '2,9p' "$0" | sed 's/^# \{0,1\}//' >&2; exit 1 ;;
esac
echo "Skills already loaded in a running session stay until you open a new one."
