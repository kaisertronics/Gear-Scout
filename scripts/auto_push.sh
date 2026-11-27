#!/bin/bash
# Push local main to GitHub (origin) after a routine run, with a safety check first.
# Refuses (and logs why) if the commits being pushed touch config.yaml, .env or any *.bak* file,
# or if the added lines look like a real secret (API key, token, password). Never force-pushes;
# a rejected or failed push is logged and the next run tries again. Uses the Mac's existing
# git sign-in (gh auth setup-git); it never reads tokens itself and never asks for a password.
# Usage: scripts/auto_push.sh [--check]   (--check: run the safety check only, push nothing)
PROJECT="/Users/blakekaiser/Documents/gear-scout"
LOG="$HOME/Library/Logs/gear-scout/auto_push.log"
export GIT_TERMINAL_PROMPT=0 GCM_INTERACTIVE=never
cd "$PROJECT" || exit 0
say() { echo "$(date '+%F %T') $*" >> "$LOG"; }

[ "$(git rev-parse --abbrev-ref HEAD)" = main ] || { say "skipped: not on main"; exit 0; }
range="origin/main..main"
n=$(git rev-list --count "$range" 2>/dev/null || echo 0)
[ "$n" -gt 0 ] || exit 0

# 1. Files that must never reach the public repo.
bad=$(git diff --name-only "origin/main" "main" | grep -E '(^|/)(config\.yaml|\.env)$|\.bak' )
if [ -n "$bad" ]; then
  say "REFUSED: $n commit(s) not pushed; they touch private files: $(echo $bad)"
  exit 0
fi

# 2. Secret-looking values in the added lines (quoted long values next to key/token/password,
#    or well-known key prefixes). Only reports the file name, never the value.
hits=$(git diff "origin/main" "main" | awk '
  /^\+\+\+ /{f=substr($0,7); next}
  /^\+/ && tolower($0) ~ /(api[_-]?key|apikey|access[_-]?token|auth[_-]?token|secret|password|passwd|token)["'"'"']?[[:space:]]*[:=][[:space:]]*["'"'"'][A-Za-z0-9_\/+=-]{16,}["'"'"']/ {print f; next}
  /^\+/ && $0 ~ /(ghp_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}|sk-[A-Za-z0-9_-]{30,}|AIza[0-9A-Za-z_-]{30,}|xox[abp]-[A-Za-z0-9-]{20,}|AKIA[0-9A-Z]{16})/ {print f}
' | sort -u)
if [ -n "$hits" ]; then
  say "REFUSED: $n commit(s) not pushed; secret-looking value added in: $(echo $hits)"
  exit 0
fi

[ "$1" = "--check" ] && { echo "check passed: $n commit(s) would be pushed"; exit 0; }

# 3. Plain push (never --force), cut off after 2 minutes so a network hang can't stall the runner.
out=$(mktemp)
git push origin main > "$out" 2>&1 & pid=$!
( sleep 120; kill "$pid" 2>/dev/null ) & guard=$!
wait "$pid"; rc=$?
kill "$guard" 2>/dev/null
if [ "$rc" -eq 0 ]; then
  say "pushed $n commit(s) to GitHub (now at $(git rev-parse --short main))"
else
  say "push failed (exit $rc), will retry after the next run: $(tr '\n' ' ' < "$out" | grep -oE '(rejected|denied|fatal|error)[^.]*' | head -1)"
fi
rm -f "$out"
exit 0
