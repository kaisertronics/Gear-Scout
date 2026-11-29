#!/bin/bash
# Run one Gear Scout routine (hourly|nightly|code-review) headlessly via claude_job.sh (plan 2 first, plan 1 as backup).
# Usage: scripts/run_routine.sh <routine>      Exit 75 = both accounts out of usage (nothing ran).
# Errors go to a log: the loop runs this with its output thrown away (Nov 12: runs stopped silently).
exec 2>>"$HOME/Library/Logs/gear-scout/routine_errors.log"
echo "$(date '+%F %T') run_routine $* (pid $$, cwd $(pwd))" >&2
DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT="/Users/blakekaiser/Documents/gear-scout"
SKILLS="$HOME/.claude/scheduled-tasks"
LOGDIR="$HOME/Library/Logs/gear-scout"

NOTE='HEADLESS NOTE: you are running via `claude -p` on a background Claude account, not as a desktop-app scheduled task. The mcp__scheduled-tasks__*, mcp__ccd_session_mgmt__* and other app tools are NOT available: skip the BUDGET GUARD and the stuck-run check steps entirely. Everything else applies as written.'

# Body of SKILL.md: frontmatter and the PLAN-2 CHECK paragraph removed, HEADLESS NOTE prepended.
build_prompt() {
  awk -v note="$NOTE" '
    BEGIN{fm=0; skip=0; print note; print ""}
    fm<2 { if ($0=="---") fm++; next }
    skip { if ($0 ~ /^[[:space:]]*$/) skip=0; next }
    /^PLAN-2 CHECK:/ { skip=1; next }
    { print }' "$1"
}

# True while docs/build_next.md has an item that isn't ticked (✓) or skipped with a reason:
# such lines still start with "N. **".
list_has_work() {
  grep -qE '^[0-9]+\. \*\*' "$PROJECT/docs/build_next.md" 2>/dev/null
}

# Stall alarm: when the routines can't make progress (unfinished edits in the tree, or a run's
# code had to be set aside) and nothing has been committed for 3+ hours, say so plainly in
# routine_errors.log and send the owner one phone push a day (through Gear Scout's own ntfy).
stall_alarm() {
  why="$1"
  last=$(git -C "$PROJECT" log -1 --format=%ct 2>/dev/null || echo 0)
  [ $(( $(date +%s) - last )) -ge 10800 ] || return 0
  echo "$(date '+%F %T') stall: no commit for $(( ($(date +%s) - last) / 3600 )) hours; $why" >&2
  stamp="$LOGDIR/stall_push.day"
  [ "$(cat "$stamp" 2>/dev/null)" = "$(date +%F)" ] && return 0
  date +%F > "$stamp"
  /Users/blakekaiser/.docker/bin/docker exec gear-scout python -c "import yaml; from scrapers.notify import send_push; send_push(yaml.safe_load(open('/config/config.yaml')) or {}, 'Gear Scout routines are stuck', 'Nothing committed for 3+ hours: $why. Details in routine_errors.log on the Mac.', tags=['warning'])" >/dev/null 2>&1
}

# After a run: deploy what it changed if the live containers don't have it yet
# (scrapers/ and gearflip/ -> both, main.py -> scout, dashboard.py/templates/static -> dashboard),
# and make sure the run left a docs/hourly_log.md line.
post_run() {
  r="$1"; before="$2"; code="$3"
  cd "$PROJECT" || return 0
  # A run that left only notes in docs/ uncommitted would block every later run (Nov 8, Nov 10):
  # commit those notes. Code left uncommitted is never touched here; it's logged instead.
  left=$(git status --porcelain --untracked-files=no | awk '{print $2}')
  if [ -n "$left" ]; then
    if ! echo "$left" | grep -qv '^docs/'; then
      git add $left && git commit -q -m "Hourly ($(date '+%b %-d %-I:%M%p')): notes left uncommitted by the $r run" -- $left
    else
      # Unfinished code would block every later run (Nov 13-14): set it aside in a named stash,
      # kept for review, never deleted, and say so in the log and the run log.
      msg="left by the $r run $(date '+%Y-%m-%d %H:%M')"
      if git stash push -q -m "$msg" -- $left; then
        echo "$(date '+%Y-%m-%d %H:%M:%S') $r left uncommitted code, set aside as stash \"$msg\": $(echo $left)" >> "$LOGDIR/runner_deploys.log"
        echo "- Hourly: $(date '+%b %-d (%-I:%M%p)') runner note: the $r run left unfinished code ($(echo $left)); set aside as git stash \"$msg\" so later runs aren't blocked." >> docs/hourly_log.md
        stall_alarm "the $r run left unfinished code, set aside as git stash \"$msg\""
        git add docs/hourly_log.md && git commit -q -m "Hourly ($(date '+%b %-d %-I:%M%p')): runner set aside unfinished code" -- docs/hourly_log.md
      else
        echo "$(date '+%Y-%m-%d %H:%M:%S') $r left uncommitted code (stash failed): $(echo $left)" >> "$LOGDIR/runner_deploys.log"
      fi
    fi
  fi
  after=$(git rev-parse HEAD)
  files=""
  [ "$after" != "$before" ] && files=$(git diff --name-only "$before" "$after")
  scout=0; dash=0
  for f in $files; do
    [ -f "$f" ] || continue
    case "$f" in
      scrapers/*|gearflip/*) svc="gear-scout gear-scout-dashboard" ;;
      main.py) svc="gear-scout" ;;
      dashboard.py|templates/*|static/*) svc="gear-scout-dashboard" ;;
      *) continue ;;
    esac
    here=$(shasum "$f" | cut -c1-40)
    for c in $svc; do
      live=$(docker exec "$c" sha1sum "/app/$f" 2>/dev/null | cut -c1-40)
      if [ "$live" != "$here" ]; then
        [ "$c" = gear-scout ] && scout=1
        [ "$c" = gear-scout-dashboard ] && dash=1
      fi
    done
  done
  target=""
  [ "$scout" = 1 ] && target=scout
  [ "$dash" = 1 ] && target=dashboard
  [ "$scout" = 1 ] && [ "$dash" = 1 ] && target=both
  deployed="nothing to deploy"
  if [ -n "$target" ]; then
    if "$DIR/safe_deploy.sh" "$target" >> "$LOGDIR/runner_deploys.log" 2>&1; then deployed="runner deployed $target"
    else deployed="runner deploy of $target refused (see runner_deploys.log), next run retries"; fi
  fi
  if ! git diff --name-only "$before" "$after" | grep -qx 'docs/hourly_log.md'; then
    n=$(git rev-list --count "$before..$after")
    echo "- Hourly: $(date '+%b %-d (%-I:%M%p)') runner note: the $r run (exit $code) left no log line; $n commit(s); $deployed." >> docs/hourly_log.md
    git add docs/hourly_log.md && git commit -q -m "Hourly ($(date '+%b %-d %-I:%M%p')): runner log" -- docs/hourly_log.md
  elif [ -n "$target" ]; then
    echo "$(date '+%Y-%m-%d %H:%M:%S') $r: $deployed" >> "$LOGDIR/runner_deploys.log"
  fi
  return 0
}

note_status() { # routine, text: the watchdog in Gear Scout reads this (every outcome counts as the runner being alive)
  mkdir -p "$PROJECT/.runner_status" && echo "$(date '+%F %T') $2" > "$PROJECT/.runner_status/$1" 2>/dev/null
  return 0
}

run_main() {
  r="$1"
  case "$r" in hourly) tmo=75;; block) tmo=150;; nightly|code-review) tmo=120;; *) echo "usage: $0 hourly|nightly|code-review|block" >&2; exit 2;; esac
  mkdir -p "$LOGDIR"; cd "$PROJECT" || exit 2
  # Someone else's unfinished edits in the tree: the run would only skip, so don't spend an AI run on it.
  if [ -n "$(git status --porcelain --untracked-files=no)" ]; then
    echo "$(date '+%Y-%m-%d %H:%M:%S') $r skipped: uncommitted changes in the tree (no AI used): $(git status --porcelain --untracked-files=no | awk '{print $2}' | tr '\n' ' ')" >> "$LOGDIR/accounts_runs.log"
    note_status "$r" "skipped: unfinished edits in the project folder"
    "$DIR/auto_push.sh" >/dev/null 2>&1
    stall_alarm "uncommitted changes block every run ($(git status --porcelain --untracked-files=no | awk '{print $2}' | tr '\n' ' '))"
    exit 0
  fi
  pf="$LOGDIR/prompt-$r.txt"
  if [ "$r" = block ]; then
    { echo "$NOTE"; echo; cat "$DIR/block_prompt.txt"; } > "$pf"
  elif [ "$r" = hourly ] && ! list_has_work; then
    # Nothing left to build: check accuracy and refill the list instead, so the next run has work.
    # A refill at most every 3 hours: in between there's nothing to build, so no AI run at all.
    last=$(stat -f %m "$LOGDIR/last_refill" 2>/dev/null || echo 0)
    if [ $(( $(date +%s) - last )) -lt 10800 ]; then
      echo "$(date '+%Y-%m-%d %H:%M:%S') hourly skipped: build list empty, refilled under 3 hours ago (no AI used)" >> "$LOGDIR/accounts_runs.log"
      exit 0
    fi
    touch "$LOGDIR/last_refill"
    { echo "$NOTE"; echo; cat "$DIR/refill_prompt.txt"; } > "$pf"
  else
    skill="$SKILLS/gear-scout-$r/SKILL.md"; [ -f "$skill" ] || { echo "missing $skill" >&2; exit 2; }
    build_prompt "$skill" > "$pf"
  fi
  if [ -n "$DRY_RUN" ]; then echo "would run $r with $pf: $(sed -n 3p "$pf" | cut -c1-90)"; exit 0; fi
  before=$(git -C "$PROJECT" rev-parse HEAD)
  "$DIR/claude_job.sh" "$r" "$tmo" "$pf" >/dev/null; code=$?
  # Signed out of the background account (Nov 29: "OAuth session expired"): every run fails in
  # seconds and nothing gets built. Say so plainly, with one phone push a day.
  if [ "$code" -ne 0 ] && grep -qs "Failed to authenticate" "$(ls -t "$LOGDIR"/job-"$r"-*.log 2>/dev/null | head -1)"; then
    echo "$(date '+%F %T') signed out: the background Claude account (info@kaisertronics.com) needs signing in again" >&2
    stamp="$LOGDIR/signin_push.day"
    if [ "$(cat "$stamp" 2>/dev/null)" != "$(date +%F)" ]; then
      date +%F > "$stamp"
      /Users/blakekaiser/.docker/bin/docker exec gear-scout python -c "import yaml; from scrapers.notify import send_push; send_push(yaml.safe_load(open('/config/config.yaml')) or {}, 'Gear Scout builder is signed out', 'The background Claude account (info@kaisertronics.com) needs signing in again. Nothing gets built until then.', tags=['warning'])" >/dev/null 2>&1
    fi
  fi
  # Every routine, not just hourly and block: the Nov 14 code review left its edits behind and
  # blocked all runs for two days.
  [ "$code" -ne 75 ] && post_run "$r" "$before" "$code"
  [ "$code" -eq 0 ] && note_status "$r" "finished OK" || note_status "$r" "ended with exit $code (143 = hit its time limit)"
  [ "$code" -eq 0 ] && [ "$r" != hourly ] && touch "$LOGDIR/plan2_heartbeat_$r"
  "$DIR/auto_push.sh" >/dev/null 2>&1  # push new commits to GitHub (safety-checked, never forced)
  exit "$code"
}

if [ "${BASH_SOURCE[0]}" = "$0" ]; then run_main "$1"; fi
