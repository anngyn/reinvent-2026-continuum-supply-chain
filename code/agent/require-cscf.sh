#!/usr/bin/env bash
# PreToolUse hook for a coding agent (Kiro CLI, Claude Code and others that pass the
# tool call as JSON on stdin and treat exit 2 as "deny").
#
# It denies shell commands that install packages unless they run through cscf, and
# denies package managers cscf cannot wrap. Everything else exits 0.
#
# shortcut: this is a string check on the command text, not a parser. It catches the
# common forms an agent types (npm install, npx -y, pip install, ...). A determined
# process can still install another way, which is why the build pipeline also runs
# cscf fail-closed.
set -euo pipefail

cmd=$(python3 -c 'import json,sys; d=json.load(sys.stdin); print((d.get("tool_input") or {}).get("command",""))' 2>/dev/null || true)
[ -z "$cmd" ] && exit 0

# Split on ; && || | so each simple command is checked.
while IFS= read -r part; do
  part="${part#"${part%%[![:space:]]*}"}"          # trim leading spaces
  part="$(printf '%s' "$part" | sed -E 's/^([A-Z_]+=[^ ]* )+//')"   # drop leading VAR=value
  case "$part" in
    cscf\ *) continue ;;
  esac
  if printf '%s' "$part" | grep -Eq '^(pnpm|yarn|bun|uv|poetry|pipx)( |$)'; then
    echo "Blocked: cscf can't check installs from '${part%% *}'. Use npm or pip through cscf, for example: cscf npm install <pkg>" >&2
    exit 2
  fi
  if printf '%s' "$part" | grep -Eq '^(npm (install|i|ci|add|exec|update)|npx |pip[0-9.]* install|python[0-9.]* -m pip install|cargo (add|install|build|fetch)|gem install|go (get|install|mod download)|mvnw? )'; then
    echo "Blocked: package installs must go through the Continuum CLI. Run: cscf $part" >&2
    exit 2
  fi
done < <(printf '%s\n' "$cmd" | sed -E 's/(&&|\|\||;|\|)/\n/g')

exit 0
