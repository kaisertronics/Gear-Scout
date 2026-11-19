# Open items report (Nov 16, 2026) — read-only research, nothing changed

## 1. Powered USB hub for the Mac Studio (UC1, UF8, UF1, Stream Deck + 1-3 more)

**Important limit:** I could NOT load live product/checkout pages. Amazon returned an error, and CDW, Newegg and
Connection blocked me (403). CalDigit's US shop page 404'd. So every price below is from search results or
review roundups, NOT a live check. Shipping is unknown on all three. Tax below is 10.7% on the item price only;
add 10.7% on any shipping once you see it at checkout. Check the price on the store page before buying.

| | Budget | Mid | Premium |
|---|---|---|---|
| Model | Anker 10-Port USB 3.0 Hub (USB-A only) | StarTech 10-port USB-C hub, 8x USB-A + 2x USB-C, self-powered, 65 W supply (model 10G8A2CS-USB-C-HUB) | CalDigit Thunderbolt Station 4 (TS4) |
| Ports | 10x USB-A 3.0 | 8x USB-A + 2x USB-C, 10 Gbps | 5x USB-A + 3x USB-C (10 Gbps), 2 extra Thunderbolt 4, DisplayPort, SD, Ethernet, audio |
| Power | Own 12 V brick | Own 65 W brick | Own 230 W brick |
| Price (unverified) | about $40 | $152.99 (CDW listing) | about $380 (roundup) |
| Tax 10.7% | about $4.28 | about $16.37 | about $40.66 |
| Total before shipping | about $44.28 | about $169.36 | about $420.66 |
| Store | Amazon (US) | [CDW](https://www.cdw.com/product/startech-10-port-usb-c-hub-8x-usb-a-2x-usb-c-self-powered-w-65w-power-s/7298086) | CalDigit US shop / Amazon US; [spec page](https://www.caldigit.com/thunderbolt-station-4/) |
| Shipping | not verified | not verified (CDW often free over a threshold; unconfirmed) | not verified |

Notes:
- Your three SSL boxes are USB-C data only, so the Anker needs USB-C-to-A cables or adapters. That works but adds
  clutter. The StarTech has real USB-C ports and is the best fit for "mix of A and C".
- TS4 is Thunderbolt 4 and will work in the Mac's Thunderbolt 5 port, but at Thunderbolt 4 speed. CalDigit also
  sells the newer TS5 and TS5 Plus (Thunderbolt 5). I could not get a price for those. For controllers only, a
  dock is more than you need.
- Noise: none of these vendors publish whine/noise specs. Mains-powered hubs with their own brick are generally
  fine. A dock's big fan-less brick is also fine, but I can't promise silence into audio gear. Keep the brick
  and cables away from analog audio cables. Not verified for any of the three.
- Plugable (USBC-10IN1E, $74.95) and RSHTECH RSH-ST10C (60 W) came up too but are docks or less proven; skipped.

**Recommendation:** the StarTech 10G8A2CS (mid). It has the most useful port mix (8 A + 2 C), its own power,
10 Gbps, and sells through business stores like CDW, which suggests dependable stock and returns. Only go to the
CalDigit if you want Ethernet, SD or extra displays on the same cable. Re-check price and shipping first.

## 2. CLAUDE.md out of date or conflicting (file NOT edited)

1. **Line "Nightly routine ... Set it up to run nightly (~1:45 AM) on whatever computer runs Gear Scout."**
   Now: the nightly runs from `scripts/routine_loop.sh` on the info@kaisertronics.com account, in a window of
   10:10 AM-1:10 PM; code review 11:30 AM-2:30 PM; hourly at :27; a "block" routine every 5 hours. The
   scheduled-tasks entries (hourly, nightly, code-review) are PAUSED since Nov 8 and only run as backup.
   Replace with: "Routines run through `scripts/routine_loop.sh` using `scripts/claude_job.sh` (info@kaisertronics.com
   account first, main account only as backup): hourly at :27, nightly 10:10 AM-1:10 PM, code review 11:30 AM-2:30 PM.
   The scheduled-tasks copies are paused backups. Logs: ~/Library/Logs/gear-scout."
2. **"docs/nightly-routine.md ... commit + push" and the file's own step 9 "git push origin main".**
   Conflicts with the owner's rule (control-chat-handoff memory: never push, repo is public) and the deny rule in
   .claude/settings.local.json (`git push` blocked). Replace with: "Commit locally only. Never `git push`
   (blocked by a deny rule); the owner pushes when they choose." Also fix step 9 in docs/nightly-routine.md.
3. **Rules list lacks "never commit migration/ or docs/studio-wiring/".** Add: "Never commit config.yaml, .env,
   migration/ or docs/studio-wiring/. The repo is public."
4. **"Co-Authored-By" rule:** still correct and matches the routines. No change. (The repo also is "PUBLIC" on
   GitHub kaisertronics/Gear-Scout; fine.)
5. **Pages list in "Before and after every change" ("Dashboard, Deals, Steals, Telex List, Price Board").**
   Now "/" is Home in Mic Focus mode: New since last visit, Best deals (Telex List items posted in last 150
   days, 50%+ under used), Coming next, Mic sections, collapsed "Check these". nightly-routine.md still says
   "Feed" and "Dashboard". Replace with: "Walk Home (New, Best deals, Mic sections), Deals, Steals, Telex List, Price
   Board at phone width."
6. **No mic rules.** Add: "Mic deals = 50%+ under used value, $300 floor, except United and Dachman ($300-$1,000
   and 20%+ under). Distressor single under $1,300, pair under $2,400. Warm Audio only CX12, Fentone, WA-14
   (WA-14 at $300 or less). Lauten minimum $150. Used value = median of 3+ US asks, or Reverb confirmed sales
   once there are 3+." (as of Nov 1; check the latest changelog before pasting).
7. **Deploy rule is incomplete.** safe_deploy.sh also waits up to 11 minutes for the 15-minute Mic sweep and
   `FORCE_DEPLOY=1` skips the checks. Add: "Never use FORCE_DEPLOY unless the owner says. In zsh write
   `gear-scout-${svc}:latest` with braces. Build from committed code only (`git archive HEAD`)."
8. **Missing standing rules from memory:** add "No Canadian stores or sources; no overseas ads; budgets must be
   live-verified with WA tax 10.7% + shipping; an ad the owner hides (X) must never return; never ask the owner
   for permissions or approvals (bypass mode is on); test pages in a real browser, not just the Flask test client."
9. **"Don't change global git config" / data rules:** still right.
10. **Heavy work:** add "Long jobs go through `scripts/claude_job.sh <name> <minutes> <promptfile>` so they use the
    info@ account and keep the main chat's usage low."
11. **Owner description** ("Facebook Marketplace and Craigslist first", fresh ads, $500-$2,000) still matches. The
    "Mac" is described in nightly-routine.md as a 2-core 2017 MacBook Pro; memory shows `blakes-MacBook-Pro-2`.
    Unconfirmed whether that is still the machine. Leave "the Mac" wording.
12. Checked OK: scrapers/freshness.py exists; "Start Gear Scout.command" and migration/gear_scout_data.tgz exist;
    static/changelog.json is still used (latest entry Nov 14).

## 3. Camera status ("Telex Cam", YI Home 1080p with yi-hack-v5)

- Scrypted was fully removed on Oct 21 (memory). Today there is no ~/.scrypted folder, no Scrypted LaunchAgent and
  no Scrypted process. `docker ps -a` shows only gear-scout (scout, dashboard, ngrok) and homebox (3 containers);
  no camera container.
- Newest camera-related git commit (Nov 13) is only about filtering camera ads out of Home; unrelated.
- The "scrypoted-remote-control" worktree has no camera/Scrypted files (just an untracked `signin/` folder and
  Nov 1 health-check commits). No camera logs in ~/Library/Logs/gear-scout.
- IP: 192.168.1.31 (moved from .30 on Oct 28 via DHCP; .30 is now a different device). I did NOT contact the
  camera, so I can't confirm it is online today. Last known: snapshot worked via
  `http://192.168.1.31/cgi-bin/snapshot.sh` (about 10 s); RTSP at rtsp://192.168.1.31/ch0_0.h264.
- Unfinished (owner side): set a camera password and reserve 192.168.1.31 in the router so the address stops
  moving. Left-over from the Scrypted attempt: Node.js 22 in /usr/local, Homebrew folders there, the Local
  Network permission for "node", maybe a "Scrypted" bridge in Apple Home, and a Scrypted cloud registration on
  your Google account. The Trash copy of ~/.scrypted couldn't be checked (macOS blocked it).
- Known weakness: the camera sends one keyframe per stream, so extra viewers go blank without re-encoding.
