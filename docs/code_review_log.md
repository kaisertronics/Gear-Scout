# Code review log

Daily line-by-line review (scheduled task "Gear Scout daily code review", 4 AM):
new changes since the last reviewed commit, plus a rotating full read of the
whole codebase (about once a week).

Last reviewed commit: c12c83d (2026-11-21: reviewed 5e5ac2d..c12c83d; this run's fixes are committed on top of it) — next run's diff starts at the "Code review (Nov 21)" commit

## Files — last fully read

| File | Last fully read | Notes |
|------|-----------------|-------|
| Everything changed 5e5ac2d..c12c83d (code only, ~1,700 diff lines): dashboard.py (all hunks: serviced tag, brand_dim, tube question, lot-of-several / qty_each, says_sold, Deals above-budget fold, monitor strips, /insurance, Sellers mid-band, Mics lowest, Health Facebook round, starred-new rhythm/weekdays, favorites drop odds / pair-up, hide reason, cache warm-up), enrich (monitor-only, fire gear), home_new_filter (spacing-proof key, monitors), models (is_multi_unit), templates (_listing_card, base, deals, favorites, flips, health, insurance, model, sellers, starred_new), style.css; NEW whole files: arrival_forecast, brand_dim, brand_weekday, drop_odds, hide_reasons, insurance_list, midband_sellers, mixed_lot, offer_window, pair_up, private_floor, private_lane, service_record, sold_words, tube_question. Rotation whole files: sold_check, assistant, shipping_backfill, manual_scrape, live_search | 2026-11-21 | 2 bugs fixed (Findings, Nov 21). Every GET page returns 200 on a copy (cold ones slow as before: /learning 290 s, /fb-posts 78 s); deployed with safe_deploy.sh both, /login and / 200, no Traceback. Not read: test_*.py, gearflip/, style.css beyond the diff |
| Everything changed d235714..f299598 (code only, ~800 diff lines): dashboard.py (all hunks: hide-dim, new tag filters, Deals + Home one-card-per-model), enrich (junk words, filler teasers, hi-fi), home_new_filter (one_card_per_model, hi-fi, live mixers), odd_gear (live mixers, console parts), mic_focus (email extra block), deal_checks (photo extras/condition), ebay_api, store (edited_title), templates/_listing_card; NEW whole files: ad_edit, maybe_sold, model_hide_dim, clone_floor, reverb_hint, starred_drops, box_papers. Rotation whole files: term_hit_rate, closeout, trade_in, wanted_ads | 2026-11-20 | 2 small fixes (Findings). Pages on a copy: /login, /deals, /favorites, /starred-new, /health, /telex, /, /second-chance, /mics all 200. Not read: test_*.py, gearflip/, style.css |
| Everything changed c9032ad..d235714 (code only, ~610 diff lines): dashboard.py (all hunks: Deals + Steals merge, steals band, lowest-listed chips, best/lowest sorts, /steals redirect, Health background cache + near-miss + stale panels), main.py (digest uses shared junk filter), freshness_check (report), home_new_filter (filter_listings, digest strip), near_miss (new, whole), reverb_api (stats sample log), telex.sweep_state, templates deals / health / _listing_card / base. Rotation whole files: ebay_api.py (462), html_scraper.py 1–600 | 2026-11-19 | 1 bug fixed (Findings). Not read: test_*.py, gearflip/, style.css |
| Everything changed 615ba60..a6a9cdd (code only, ~760 diff lines): dashboard.py (all hunks: sold-before tag, pair real-price line, show_title filter, card_ship, starred-model / gold badges, Health maker + star-habit panels, /listing/opened, /second-chance), enrich (USB/camcorder accessories, headphone keys), home_new_filter (two-ad fold, addon_part strip filter, show_title), addon_part, odd_gear, price_check, ribbon_note, shipping_check, store (starred_at, record_open, second_chance_rows), templates (_listing_card, base, health, home, second_chance), style.css; NEW whole files: sold_photo, star_habit, maker_sources, gold_maker, taste_score (all). Rotation whole files: lowest.py, auctions.py, price_drops.py, analytics.py, price_check.py | 2026-11-18 | 2 bugs fixed + 2 cosmetic (Findings). Not read: test_*.py, gearflip/, style.css beyond the diff |
| Everything changed bcdab54..d77bcd5 (code only, ~2,400 diff lines incl. tests): dashboard.py (all hunks: clone tag, serial repeat, new tag filters, over-budget / seen-last-hour, buy plan on /funding, pair guard, cable fold, Local/Hot stacks, cross-strip fold, model ladder, Health background cache, /starred-new), enrich quantity, home_new_filter (fold_title, fold_across_strips), market_value (pair prices), mic_focus daily_email, odd_gear, run_routine.sh, templates (_listing_card, base, funding, health, home, mics, model, starred_new); NEW whole files: accessory_terms, addon_part, apollo_generation, bg_cache, buy_plan, clone_tag, hidden_brand_peek, learned_buy_price, lineage_ladder, mixed_lot, nickname_learner, pair_guard, price_cut_timing, serial_repeat, starred_arrivals. Rotation whole files: dashboard.py (all 6,065 lines, in chunks), telex.py, emailer.py, fb_posts.py, scripts/run_routine.sh, claude_job.sh, routine_loop.sh, supervisor.sh, healthcheck.sh, status_push.sh | 2026-11-17 | 3 bugs fixed (Findings, Nov 17). Not read: test_*.py (except test_serial_repeat), gearflip/, static/style.css, the other scripts |
| Everything changed bacee82..0084d33 (code only, ~900 diff lines): dashboard.py (all hunks: render timer, mic_alone, missing_parts, new template filters, Deals/Feed shared junk filter, Lowest-badge accessory skip, UA pulse, return clocks, Health panels, /packet, Saved star range, Settings paused shops), enrich quantity "(x2)", home_new_filter, market_value fair_range_wide, mic_focus deep_crawl exact-link update, shopify_store pause/backoff, condition_grade, hide_patterns, odd_gear (all new filters + broadcast desks), run_routine.sh stall alarm, templates (_listing_card, favorites, funding, health, home, mics, packet, savings, settings); NEW whole files: buy_packet, buyer_protection, drive_or_ship, lowest_price, mic_kit_split, neighbour_compare, non_audio_report, price_num, quiet_sellers, return_window, search_effort, service_cost, shop_ad_tag, ua_reverb_pulse. Rotation whole files: main.py (991 lines), runner.py, routine_watch.py, savings_slides.py | 2026-11-14 | 2 bugs fixed + 2 cosmetic (Findings). Not read: test_*.py (except test_neighbour_compare), gearflip/ |
| Everything changed 504606f..8d1bbbc (code only, ~2,600 diff lines): dashboard.py (all hunks: Ships-only, Telex tag, model page, buy sheet, taste order, stacks fold, across-strips dedupe, funding spend/real price, health falling/regret, favorites bought/star-drop, hide options), enrich (C414 generations), market_value (3x asks), odd_gear, home_new_filter, reposts (near-dupes, across strips), shopify_store (429 rest), healthcheck.sh, run_routine.sh, templates (_listing_card, base, deals, steals, favorites, funding, health, home, mics); NEW whole files: buy_sheet, dealer_ceiling, falling_market, hidden_regret, hide_patterns, pickup_checks, real_price, repeat_lister, star_drop, taste_score, telex_tag, templates/model.html. Rotation whole files: wanted.py, odd_gear.py, savings.py, market.py | 2026-11-12 | 1 bug fixed (Findings). All GET pages return 200 on a copy (see run notes); Home built on the copy in full (178 s cold, same as before). Not read: test_*.py files, gearflip/ |
| Everything changed 3cc0fcf..e3d1903 (all code hunks): dashboard.py (Deals cable fold, Home gem lane / final dedupe / placeholder mask), main.py (peak-hours skip), enrich (Gefell, junk words), home_new_filter, odd_gear (field recorders, headphone amps, conference mics, "console with case"), reposts, templates (_listing_card, deals, home), gearflip alerts/engine diffs, run_routine.sh; NEW whole files: gem_lane, peak_hours, placeholder_price. Rotation whole files: gearflip/ (engine, economics, verify, photos, alerts, feedback, portfolio, jobs, scour, ledger, settings, web, source), finder_rows, home_new_filter, odd_gear, scripts/status_server.py, status_push.sh, agent_status.py, templates offers, sellers | 2026-11-09 | 2 bugs fixed (Findings). All GET pages return 200 on a copy (only /offer 404 without args, /ebay/connect and /callback redirect). Deployed with safe_deploy.sh both; /login and / 200, no Traceback. Not read: gearflip/__init__.py, gearflip templates, ~35 test_*.py files |
| Everything changed 29f1576..3cc0fcf (all code hunks, ~1,290 diff lines): dashboard.py, main.py (failure streaks / digest skip), emailer, fast_lane, mic_focus (older price cuts), reposts (cross-site / same-site fold), runner, store, freshness.posted_days, sold_check, wishlist_drift, templates (_listing_card, base, home, offers, funding, favorites), style.css, send_window.py; NEW whole files: brand_fit, odd_gear, region_order, trade_friendly, logfile; home_new_filter diff. Rotation whole files: board.py, funding.py, facebook_marketplace_regions.py, wanted_ads.py, wanted_ad.py, term_hit_rate.py, trade_in.py, closeout.py | 2026-11-08 | No bugs found, no code changed, no deploy. 18 dashboard pages return 200 on the running site (the other two I tried, /board and /changelog, aren't page addresses); no Traceback in either container for the last 4 hours. NOT read: gearflip/, templates diffs not listed, static/style.css beyond the diff, ~30 test_*.py files |
| Everything changed d229e88..29f1576 in: dashboard.py (all hunks, 855 diff lines), main.py, assistant, comps, geo, html_scraper (Craigslist dates), market_value, price_drops, sold_check, store, telex, wanted diffs; NEW whole files: freshness, freshness_check, home_new_filter, gemini_pause, local_deals, relisted_cheaper, restock_watch, hide_patterns, term_silence, serial_plate, overseas_search, municibid; rotation whole file: learning.py | 2026-11-07 | All 49 GET pages render 200 on a copy (only /offer 404 without args, /ebay/* redirect). **Bug: overseas_search saved an empty list (wiping the Overseas page) when every eBay call failed** — now saves only when eBay answered at least once. Stale comment fixed (serial reads are 3/hour, not 10). Cosmetic, left: restock_watch._cares has a duplicate first `if`; serial_plate counts a no-photo skip against its hourly read budget. NOT read this run: gearflip/ (new package, ~3,000 lines), funding, wanted_ad(s), maker_auctions, quiet_makers, preamp_lane, reverb_ladder, term_hit_rate, trade_in, sweet_spot, ship_tag, saved_changes, wishlist_drift, enrich.py/ mic_focus diffs (520+66 lines), templates diffs; rotation still to do: board.py, facebook_marketplace_regions.py |
| d229e88..29f1576 (149 files, ~9,000 lines; the Gear Flip module gearflip/ and most small new finders NOT read line by line): dashboard.py diff (all hunks), main.py, store, sold_check, telex, html_scraper, geo, comps, price_drops, reposts, enrich (new interface readers), market, market_value, mic_focus diffs; whole files freshness, local_deals, retail_new, home_new_filter, ship_tag, sweet_spot, reverb_ladder, relisted_cheaper, saved_changes, quiet_makers, maker_auctions, preamp_lane | 2026-11-07 | 2 bugs fixed (Findings). Warm pages all 200 (cold /learning >120 s, /outboard 83 s, /favorites 47 s right after a restart, as before). Not yet read: gearflip/*, funding, overseas*, gemini_pause, municibid, serial_plate, restock_watch, offer_log, term_*, hide_patterns, wishlist_drift, trade_in, closeout, ribbon_note, templates diffs. Rotation not done today (the diff took the budget). |
| Everything changed 0f96254..d229e88: dashboard.py hunks (_decorate mic_case, fair_range and scarcity filters), enrich._JUNK (Wi-Fi/camera words), market_value.fair_range + samples cache, templates/_listing_card diff; NEW whole files: scarcity.py, mic_extras.py (still untracked) | 2026-11-05 | no bugs. Rotation, whole files: ai_reports, rss_scraper, shopgoodwill, long_mcquade, offerup (never read before) — no bugs. No code changed, so no deploy; /login 200, no Traceback in the dashboard log for the last hour. Cosmetic, left: mic_extras badge says "Case + mount included" even when only "in original box" matched; rss_scraper reports a connect timeout as "Connection failed" (ConnectionError is caught before Timeout). Next rotation: learning.py, facebook_marketplace_regions.py, board.py, scripts/status_server.py/status_push.sh/agent_status.py, templates offers/sellers/pickup_route. |
| Everything changed 49aa83c..HEAD (+ uncommitted): dashboard.py and main.py diffs (all hunks); diffs of ebay_api, html_scraper, telex, sold_check, shopping_list, mic_focus, market_value, wanted, base, auctions, savings, seller_reply; NEW whole files: hidden_sellers, ebay_web, finder_rows, lot_splitter, lot_hunter, pair_up, wanted_ads, fixer_upper, mod_finder, parts_radar, price_windows, clone_makers, build_planner, bundle_shipping, deal_calibration, deal_vanish, hold_tracker, offer_odds, posting_times, price_cut_sniper, resale_drafter, star_sold_tracker, unnamed_mic, prebuy_questions, pawn_shops, mic_extras; template diffs (_listing_card, favorites, home, mics, savings, settings, shopping) | 2026-11-04 | **Bug: /saved took 200+ s** (resale drafter parsed a date for each of 81k ads for each purchase) — fixed, now ~1.4 s; deal_calibration date parsing also sped up (ISO first). Changelog said eBay web backup works; it is blocked by eBay (the file /data/ebay_web_blocked_until.txt shows a block) — wording corrected. |
| scrapers/fb_posts_background.py, watches.py, comps.py, kijiji.py, price_check.py, manual_scrape.py, live_search.py, notify.py, timefmt.py, run_status.py, dispatch.py, scripts/safe_deploy.sh, templates sweetwater/steals/health | 2026-11-04 | whole files; no bugs. Dead code left: `prio = []` in fb_posts_background._next_jobs (priority loop never runs, harmless) |
| Everything changed b3e487e..c964b4e: main.py, dashboard.py diff (all hunks), base/dispatch/ebay_api/reverb_api/enrich/geo/learning/live_search/lowest/manual_scrape/notify/reposts/steals/store/telex/wanted/market/market_pulse/market_value/mic_focus/deal_checks/fast_lane/shopping_list diffs; NEW whole files: cable_family, collision_guard, fb_twins, hibid, liquidation, hidden_brands, shop_fold, seller_watch, star_nudge, sold_alerts, shoplist_alerts, price_targets, instant_offer, reverb_offer, ebay_offer, mislabeled, motivated, quiet_auctions, outboard, rare_finds, price_history, best_month, regional_gap, wait_signal, catch_speed, pickup_route, flips, offer_log, weekly_report, spec_mismatch, price_per_channel, seller_reply, price_band, bundle_breakdown, resale_profit, shipping_check, accessory_check, condition_grade, serial_check; templates _listing_card, base, home, index, mics, offer, flips, outboard, settings, sources diffs | 2026-11-03 | ~6,100 changed lines; fixes below. Not read: scripts/status_server.py, status_push.sh, agent_status.py, templates offers/sellers/pickup_route (render 200, small) |
| scrapers/enrich.py (600–1198) | 2026-11-03 | whole chunk; only two stale comments (fixed). enrich.py now fully read this week |
| scrapers/brand.py, models.py, steals.py | 2026-11-02 (second run) | whole files; no bugs. Only a stale "60%+" docstring in dashboard._steals (code uses the 50% the owner chose) — comment fixed, no deploy needed. No new commits since the morning review. |
| scrapers/facebook_scraper.py (whole file), scrapers/enrich.py (1–600), templates/feed.html, feed_all.html | 2026-11-02 (second run) | no new commits since the earlier review; no bugs. Checked the Marketplace "sold"/"pending" card regexes against 29,834 stored Facebook titles: only 3 look sold (all genuinely "Sold…"), no false hits |
| scrapers/fast_lane.py, deal_checks.py, deal_clock.py, market_pulse.py, market_value.py, reposts.py, proposals.py, shopping_list.py, telex_suggest.py | 2026-11-02 | all new since Oct 31, whole files; repost count mutated cached dicts (fixed) |
| scrapers/telex.py, emailer.py, fb_posts.py, scripts/safe_deploy.sh, claude_job.sh, healthcheck.sh, routine_loop.sh, run_routine.sh | 2026-11-02 | whole files; telex.py had one dead assignment (removed) |
| scrapers/mic_focus.py (find, build, _check_deals, alert, daily_email, _email_hits), main.py, base.py, comps.py, ebay_api.py, store.mark_seen, dashboard.py (_mics_ctx, _home_page, shopping, proposals, _decorate), templates home/shopping/mics/_listing_card/base/telex | 2026-11-02 (diff + surrounding functions) | all 31 GET pages return 200 |
| scrapers/reverb_api.py (curl fallback diff), market.py, mic_focus.py deep_crawl, sold_check.check_url, shipping_backfill.py | 2026-10-31 (diff) | reverb_get fallback correct; sold_check now returns "unknown" on any non-OK answer |
| scrapers/reverb_api.py, shopify_store.py, geo.py, image_cache.py | 2026-10-31 | whole files; no bugs (geo._load never retries after one failed download until restart — noted) |
| scrapers/html_scraper.py | 2026-10-31 (600–1140) | file now fully read this week; Reverb page, eBay, Audiogon, Vintage King, USAM, forums |
| scrapers/assistant.py | 2026-10-31 (355–456) | verdict ad-text fetch |
| scrapers/sold_check.py | 2026-10-30 | whole file; Reverb's own 250/hour slots verified live (368–388 checked per run, ~5 min) |
| scrapers/lowest.py, price_drops.py, auctions.py, analytics.py | 2026-10-30 | no bugs; lowest.py's alert email doesn't escape the title (cosmetic) |
| scrapers/html_scraper.py | 2026-10-30 (1–600) | Guitar Center, Sweetwater, Craigslist, start of Reverb; next chunk 600–1140 |
| scrapers/mic_focus.py | 2026-10-30 (diff + find, deep_crawl) | pair total fix and deep-read "still listed" update both correct; every stored Reverb URL has the -slug so the new LIKE is safe |
| scrapers/store.py | 2026-10-29 | |
| scrapers/runner.py | 2026-10-29 | one-term = 1 FB worker |
| scrapers/savings_slides.py | 2026-10-29 | |
| scrapers/mic_focus.py | 2026-10-29 (diff) | Distressor caps, deep_crawl, email |
| scrapers/routine_watch.py | 2026-10-29 | new |
| scrapers/base.py (LooseTerm), telex.py, board.py, enrich.py, steals.py, main.py, dashboard.mics_page | 2026-10-29 (diff) | |
| scrapers/dispatch.py | 2026-10-27 | |
| scrapers/reverb_api.py | 2026-10-27 | term search newest first |
| scrapers/ebay_api.py | 2026-10-27 | ebay_lowest now drops overseas |
| scrapers/kijiji.py | 2026-10-27 | |
| scrapers/price_check.py | 2026-10-27 | FB favorites respect pause |
| scrapers/manual_scrape.py | 2026-10-27 | |
| scripts/safe_deploy.sh | 2026-10-27 | |
| scrapers/comps.py | 2026-10-25 | |
| scrapers/wanted.py | 2026-10-28 | gear check, cable terms |
| scrapers/notify.py | 2026-10-25 | push photo |
| scrapers/mic_focus.py | 2026-10-28 | 8 new brands, deal_pct, 20% floor |
| scrapers/fb_posts_background.py | 2026-10-25 | facebook_paused, quiet hours |
| scrapers/watches.py | 2026-10-25 | |
| scrapers/live_search.py | 2026-10-25 | |
| scrapers/timefmt.py, run_status.py | 2026-10-25 | |
| templates/mics.html, sweetwater.html | 2026-10-25 | new |
| templates/base.html, steals.html, settings.html, health.html | 2026-10-25 (diff) | |
| dashboard.py | 2026-10-28 (diff) | mics_page: per-model table, model_lowest |
| scrapers/board.py | 2026-10-28 | aligned with Feed; check_fb respects the pause |
| scrapers/sold_check.py | partly | checker + _record + candidates |
| scrapers/telex.py | partly | sweep + matchers |
| scrapers/market.py | partly | lookups, load_market |
| scrapers/enrich.py | partly | filters 300–520, price_context |
| scrapers/facebook_scraper.py | partly | Marketplace region scraper |
| scrapers/fb_posts.py | partly | 1–230 |
| scrapers/emailer.py | partly | 28–200 |
| dashboard.py | partly | Feed, Health, Telex, deals cache |
| main.py | 2026-10-27 | full scrape respects FB pause |
| scrapers/steals.py | 2026-10-28 | |
| scrapers/models.py | 2026-10-28 | |
| scrapers/brand.py | 2026-10-28 | |
| scrapers/savings.py | 2026-10-28 | also Mic Focus's model prices |
| scrapers/savings_slides.py | 2026-10-18 | next in rotation |
| scrapers/shipping_backfill.py | 2026-10-28 | |
| templates/mics.html, static/style.css (mic-models) | 2026-10-28 (diff) | |
| scrapers/lowest.py | 2026-10-20 | FB every 6 h, carry-over |
| scrapers/base.py | 2026-10-20 | keyword_match Wanted fallback only for ScrapeKeywords ✓ |
| scrapers/price_drops.py | 2026-10-20 | |
| scrapers/auctions.py | 2026-10-20 | |
| scrapers/analytics.py | 2026-10-20 | new |
| templates/feed.html, feed_all.html | 2026-10-20 (diff) | inbox |
| everything else | never | |

## Findings

| Date | Finding | Fix |
|------|---------|-----|
| 2026-11-21 | "Private seller" label was wrong: midband_sellers.is_shop only caught Reverb Brand New/B-Stock and shop-sounding titles, so dealer-site ads (Vintage King, Alto, L&M, Rudy's, Perfect Circuit, GC, Sweetwater) counted as private on the model page's "Lowest private-seller ask", Sellers mid-band list and Home's private-first order | is_shop now also treats those source names as shops |
| 2026-11-21 | brand_weekday and offer_window worked out weekdays with astimezone() = the container's UTC, so an evening-Pacific post/accept landed on the next weekday | Both now use America/Los_Angeles |
| 2026-11-21 | Left for the owner/next run (cosmetic): pair_up._INTERFACE matches any Universal Audio / Motu / Lynx item, so a starred UA compressor can get "Another … from a different seller" (harmless, still same-model); assistant.ask assumes Gemini's plan is a JSON object (a list answer would raise, shown as an error) | none |
| 2026-10-06 | Manual "Scrape now" purged everything over 30 days; didn't search Wanted terms | Fixed |
| 2026-10-06 | Wanted fallback in keyword_match caught exclude-word checks (all Wanted ads dropped ~45 min) | ScrapeKeywords only |
| 2026-10-06 | Feed / Telex / Price Board / digest used different deal formulas and matching | One Wanted list, one deal calc |
| 2026-10-06 | Telex page hid everything under 10% off (31 of 126 new ads shown) | Built from Feed listings |
| 2026-10-06 | Reverb/Kijiji term searches sorted by relevance; eBay only Pro Audio category | Newest first; all eBay for specific terms |
| 2026-10-18 | Gear check for broad/short-code terms (added Oct 7) hid real gear whose title has no gear word and no glued model code: SSL Big Six/Fusion/AWS 948, Peluso SR 14, Audioscape, Stam Audio, BeesNeez, Sebatron, Warm Audio WA 19, Golden Age GA 47 (~84 listings) | wanted._looks_like_gear: spaced models ("SR 14") count; a title that starts with a one-word maker term counts. Re-run on real rows: 0 lost, 84 gained, junk among them (comics, car stereo, anhydrous applicator) filtered in enrich._OFF_TOPIC |
| 2026-10-18 | Feed with a term + Deals/Steals/distance: pinned "cheapest per model" skipped the filters (ssl + Steals: ~48 ads, 1 steal) | pinned limited to the filtered view |
| 2026-10-18 | Price Board partial rebuilds (verify_cheapest, term adds) reset "built", so the hourly full rebuild was put off (03:18 → 07:10 overnight) | partial builds keep the last full build time |
| 2026-10-18 | enrich._JUNK "(LP)" / "[LP]" patterns could never match (wrapped in \b…\b) | lp(?=[)\]]) |
| 2026-10-18 | Saved: "NS10s" / "C414s" counted as 1 (docstring said pair) | letter+digits+s = pair, searched without the s (note: a model really ending in S, e.g. Yamaha HS8S sub, would read as a pair) |
| 2026-10-20 | Inbox: ✓ Done on a steal (or any card) brought the same ad straight back under "New since you last looked" until your next visit | Done anywhere keeps it out of Steals/New; a further price cut or an auction ending still shows |
| 2026-10-20 | All-ads page (/?all=1): "All", "Newest first" and "show all terms" sent you back to the inbox | links keep all=1 |
| 2026-10-20 | Price Board trackers (Oct 19 change) skipped Facebook 5 checks in 6 and rebuilt the top 10 without it: the lowest jumped up and a pricier ad could be pushed as a "new lowest" | last Facebook results carried over between Facebook checks (unless sold/pending/hidden) |
| 2026-10-20 | Background tracker / saved-search searches ignored the Facebook pause and the 1–7 AM quiet hours | live search drops Facebook while paused; trackers/watches skip it overnight |
| 2026-10-20 | Analytics: two page loads at once could both start the hourly rebuild | flag set before the thread starts |
| 2026-10-25 | Mic Focus didn't pause Telex pushes: the hourly refresh still called wanted.alert_new (20 pushes in 24 h) and the full scrape still ran check_telex_lowest | Skipped in Mic Focus. These edits (plus ISO-timestamp cutoffs in dashboard._for_you, main.market_job, image_cache.cache_recent) were sitting uncommitted in the working tree since Oct 23 and not deployed; reviewed and committed here |
| 2026-10-25 | Mic auctions ignored per-model caps: a $350 WA-14 auction listed/pushed with "your limit $900" (reproduced with a test row on a DB copy) | auctions() uses the lower model cap |
| 2026-10-25 | Deals/Steals in Mic Focus let Canadian mics through (Mics page is US-only): 2 of 73 | skipped in focus mode |
| 2026-10-25 | "Rolls RM67 Mic/Source Mixer", "Vanguard VM304a … Sound Mixer" classified as focus mics | mixers in _NOT_MIC |
| 2026-10-25 | Saving Mics settings didn't invalidate the Deals/Steals cache (up to 10 min stale) | _data_changed() |
| 2026-10-25 | Mic "fresh" (push window) used last_seen only, not COALESCE(last_seen, first_seen) | COALESCE (0 rows affected today) |
| 2026-10-27 | Scheduled full scrape, "Scrape now" and the favorites price check ignored facebook_paused() (8 Marketplace regions + 3 groups + every FB favorite opened while paused); only the hourly refresh checked it | Facebook sources / FB favorites skipped while paused (tested with the pause forced on and off) |
| 2026-10-27 | Lowest Price trackers: ebay_lowest didn't drop overseas sellers (live: 12 of 38 "neve 1073" results from GB/KR/CN) | is_overseas check; country + shipping now recorded (26 results, 0 overseas) |
| 2026-10-27 | main.py comment said steals are 60%+; manual_scrape return type said 2 values (returns 3) | comments fixed |
| 2026-10-28 | Mic Focus's 8 new brands (8d56455): the "is a mic" check was written with doubled backslashes (`\\bmic…\\b` inside r"…"), so "mic", "microphone", "tube", "fet", "large diaphragm" never matched; only titles with a model code got in (JZ's match had the same problem). 408 stored listings misjudged | One shared _MIC_WORDS pattern. On a DB copy: ~120 more listed, 18 more in the price range (Soyuz 013/011 FET, Josephson C551FA/C42MP, Telefunken tube mic, plain "Neumann mic" ads…), nothing dropped. Added _STUDIO_ONLY so the fix doesn't bring in "V76 Mic Pre", Telefunken direct boxes or loose "vacuum tube" ads; a first try that also left out dynamics/stands was reverted (owner searches "telefunken m80"; "MA-50 bundle with stand" is a real mic) |
| 2026-10-28 | steals.py docstring said 60%+ (MIN_PCT is 50); board.py comment said the Feed window is 45 days (it's 90) | comments fixed |
| 2026-10-29 | Mic Focus Distressor: a pair priced "$1,300 each" got total = $1,300 (qty 2), so it passed the $2,400 pair cap as a "hit" (reproduced with price_basis: basis 'each', qty 2) | total = unit × qty + shipping |
| 2026-10-29 | mic_focus.deep_crawl refreshed last_seen only; a Reverb mic wrongly marked sold stayed sold while the crawl saw it live. Its LIKE '%item/123%' also could match a longer id | also confirmed_live_at, un-marks sold; pattern '%item/ID-%' (all 19,649 stored Reverb links have the -slug) |

| 2026-10-31 | The AI "verdict" button read a Reverb ad's full text with plain requests, which Cloudflare has been turning away (the Oct 31 curl fallback skipped it); it silently fell back to the short stored text | assistant._full_ad_text uses reverb_get. Tested live on a DB-free copy; all 30 dashboard GET pages return 200 |
| 2026-11-02 | collapse_reposts() set repost_count on the original listing dict; Home passes it dicts from the shared Feed cache, so "reposted N×" could stay on a cached card on pages that don't fold the ad (reproduced: cached dict mutated) | folds into a copy (dict(best, repost_count=…)); re-run: cached dicts stay clean, 31 pages 200 |
| 2026-11-02 | telex.run_wanted_sweep built `fb_due` once and then overwrote it in both branches (dead code) | removed |
| 2026-11-03 | Mics page took ~10 s warm (51 s when a second page waited behind it): price_targets.status rescanned all 59,000 stored ads on every load (profiled: 9.9 of 11.6 s), and it was serialised by the new single-flight lock, so loads queued | status cached 7 min (keyed on the targets), and the cache warm-up now also refreshes it plus price history / best month / regional gap / Flips every 5 min. Tested on a copy: first call 12.6 s, next 0 s |
| 2026-11-03 | fb_twins.hide_twins compared every Facebook ad with every kept ad: 0.6 s on Telex now, 90 s on 4,000 Facebook ads, growing with the square of the count; it runs on every Telex / Home / Mics / inbox load | Only same/neighbouring $5 price buckets are compared. On 1,500 real rows: same ads hidden (8 of 8, identical list), 9.7 s → 0.3 s |
| 2026-11-03 | Rare-find pushes skipped the guards the Wanted push has: an ad posted weeks ago, a title saying sold, exclude words; "AMS Neve 33609/JD … 2010s" counted as a rare vintage find (the "modern" year check missed "2010s") | same guards as wanted.hits_in; modern check accepts "2010s". Run on the last 3 days of real ads (pushes captured, none sent) |
| 2026-11-03 | mics.html lost the space between "Mic Focus" / "Mic deals" and the count; dashboard.py had a comment glued to a code line and `grouped =_group…`; enrich.price_context docstring/comment gave the wrong deal thresholds (code: 25% sold, 30% local, 40% Reverb/eBay) | cosmetic / comment fixes |

| 2026-11-07 | Home's "Reverb ads that have sat a while" (reverb_ladder, 30+ days old by design) was passed through the new freshness filter, which drops anything posted over 7 days ago: 12 of 12 ladder ads dropped (reproduced on the live data), so the section could never show. It was also left out of the sold-check list, so its ads were never confirmed | Ladder now only needs "still for sale" (freshness.keep live_only=True) and its ads go into /data/shown_home.txt before filtering, so the sold check confirms them. Right now 0 of the 12 are confirmed in the last 24 h, so it fills in over the next checks |
| 2026-11-07 | mic_focus.reverb_first ("Reverb price cut" in the 8 AM email) went through the full freshness rule, so a cut on an ad older than 7–11 days never reached the email, unlike price_drops.alert (live_only) | cuts use live_only=True, new ads keep the full rule |

| 2026-11-09 | Home's finders (finder_rows.recent_rows: gem lane, preamp lane, lot hunter, fixer-upper, mod finder, parts radar) did not skip "search-only" ads (live_only), which the Feed skips: 3,216 of 13,500 ads from the last 7 days (almost all Gear Flip's own Reverb/eBay searches). 2 of the 8 gem-lane cards were such ads | recent_rows now requires live_only = 0 (same rule as the Feed); gem lane also drops generic look-alike mics ("Silver TLM103 Neumann … Matte US STOCK" were 3 of 8 cards). Re-run on live data: knockoffs and Gear Flip rows gone, 8 cards still shown |
| 2026-11-09 | Gear Flip alerts.send marked every due ad as "already alerted" even when the phone push failed, so a failed push was never retried | only ads whose push (or summary push) went out are marked; test added (failed push, then retry sends once) |
| 2026-11-09 | odd_gear: `_BIG_STAGEBOX =re.compile` spacing | cosmetic fix |

| 2026-11-12 | Home's new "+N more <model>" fold (Nov 12 hourly) pulled ads out of the New list before the shared freshness filter ran, and the folded ads were kept in a list the filter doesn't look at: old, relisted, sold or not-seen-in-24h ads could show behind a "+N more" card (and weren't sold-checked or price-placeholder masked) | stack ads are now stored as "rows" (which the freshness filter, placeholder mask and sold-check list already handle), a fold whose ads all fail is dropped; template uses rows. Home rebuilt on a copy: folds still render (+2 more avalon 737 etc.) |

| 2026-11-14 | The new broadcast-desk rule (odd_gear._is_broadcast_console, Nov 14) skipped the channel-count check: "Trident Series 65 8 channel mixing desk" and "Neve 5060 Centerpiece desktop console" counted as big consoles (reproduced), so a small desktop mixer would leave New / Local / Deals / Feed | A stated channel count under 16 now means "not a big desk", and "centerpiece" / "desktop" are excluded. Re-run: SSL C10HD, Amek 9098, Neve 5088, Genesys 24ch still big |
| 2026-11-14 | neighbour_compare.annotate wrote "neighbour_line" into the card dicts it was given; Home and Mics pass cards from the shared Feed cache, so a "1 other at $X" line worked out for Home's top 24 could stay on the same card on other pages (same kind of bug as the Nov 2 repost one) | annotate works on copies; test updated (originals stay untouched) |
| 2026-11-14 | Cosmetic: Health "Gemini calls today" lost its space before the count; `falling =falling_market` spacing; routine_watch docstring had old run times (10:10 / 11:40) | fixed |

| 2026-11-17 | dashboard.py had TWO functions called `_ago`; the second silently replaced the first, so the "Last manual scrape / Last Telex search / Last live search / Last post search" lines under every Scrape / Search button got a file time (a number) the second can't read and printed the word "None" (reproduced on the live Deals page: "Last manual scrape: None"). Present since Oct 4 | One `_ago` that reads both ISO strings and file times; the dead first copy removed. The automatic-refresh line already showed "1h ago", unchanged |
| 2026-11-17 | serial_repeat (new Nov 17 card warning "Same serial N is in another seller's ad"): a blank seller name or a spelling difference counted as a different seller. 3 of the 3000 newest ads were flagged, all false: one dealer (Top Track) cross-posting the same U87 on Reverb, eBay and 14 Facebook region ads (Facebook has no seller name; "top track" vs "toptrack") | Both sellers must be named and different after ignoring case, spaces and punctuation. Same 3000 ads: 0 flagged. Test added (test_serial_repeat.py) |
| 2026-11-17 | learned_buy_price and hidden_brand_peek (new, Health page) compared the ISO times stored in last_seen ("2026-11-15T00:17…") with SQLite datetime('now', '-2 days') ("2026-11-15 19:38"): the "T" sorts after the space, so the 2-day window began at midnight two days ago, not 48 h (17,691 ads read instead of 16,103). Freshness.keep still filtered the final list, so nothing stale was shown | Python ISO cutoff, as everywhere else |

| 2026-11-18 | The new Reverb favorite price check (price_check._reverb_api_price, Nov 17) called Reverb with plain requests. Cloudflare has been turning those away with a 403 (the reason for reverb_get's curl fallback), and the old page fallback was removed, so a blocked answer would silently skip every starred Reverb ad's price check | Uses reverb_get (curl fallback). Tested with a stubbed answer: returns $875 |
| 2026-11-18 | star_habit (Health "When you usually star gear") worked out the hour and weekday with the computer's clock, which in the container is UTC: a star at 7 PM Pacific would show as "3 AM, Wednesday" (reproduced). Star times are being saved since Nov 18 | Uses Pacific time (timefmt.DEFAULT_TZ). Re-run: "7 PM, Tuesday" |
| 2026-11-18 | Cosmetic: `_RIBBON_WORD =re.compile` / `_RE_RIBBONED =re.compile` spacing in ribbon_note | fixed |

| 2026-11-19 | ebay_api.scrape_ebay_api: for a one-term search with a cable-part alternate query, the second ("brand + connectors") eBay call sat inside the same try as the first. If it was refused by the budget (EbayBudgetError), timed out or hit the 429, the whole search was reported failed (or sent to the web backup) and the first search's good results were thrown away (reproduced with stubbed calls: success False, 0 listings) | The second call is wrapped on its own: on any problem the first results are kept (a 429 still pauses eBay). Re-run: success True, 1 listing |

| 2026-11-20 | maybe_sold ("May be sold" tag, new today) looked only at last_seen, so it ignored the sold-check's confirmed_live_at: 5 of 104 ads flagged in the last 12 h had been confirmed still listed in the last 6 h | uses the later of the two times |
| 2026-11-20 | starred_drops (new "Starred makers dropped" block in the 8 AM email) skipped the freshness check, so a Reverb ad not seen for days could still be listed as a drop | freshness.keep(live_only=True), same as price_drops.alert |
| 2026-11-20 | ad_edit: a starred Facebook ad saved as "Just listed, X" that is later re-seen as "X" (or the other way round) would show "Edited: title changed" | "Just listed" ignored in the comparison |

### Left for the owner (2026-11-20)
- "May be sold" is noisy: on a copy of the data about 45% of ads first seen in the last 24 h are flagged (mostly Reverb / eBay / Facebook). Sources only list their newest N ads per search, so an ad that scrolls off the list looks "vanished" though it is still for sale. On Home it is 8 of 96 cards (Home already requires a recent sighting). It's a tag only; consider limiting it to sources that re-scan every ad (e.g. Craigslist), or dropping it.
- "Below usual floor" for any maker (Nov 20) compares an ad with the 20th-percentile sold price of the maker's whole range (first title word), so a cheap model from a big maker (Shure SM57 vs the SM7B-heavy sales) will often be flagged. Tag only.
- Deals/Home "one card per model" puts the cheapest ad of a model on top; on Deals an ad in the "rough value" box that is cheaper can push a "trusted value" ad of the same model out of view (nothing deleted). Design choice, noted only.
- test_starred_drops.py uses a fake DB handle that the freshness check can't use (it fails open), so that test doesn't exercise the freshness rule.

### Left for the owner (2026-11-19)
- Deals "Steals band" counts an ad with no known age as fresh (age None → 0 days) in the band and the main list's age filter; ads always get a first-seen date so this should not happen in practice, and the shared freshness filter runs before the band is built. Noted only.
- Health "Near-miss shelf" judges with market_value.judge (used-value index), another deal calculation next to steals.find, as with the other finders. Read-only shelf, sends nothing.
- Deployed with scripts/safe_deploy.sh both (owner idle 12 h, no scrape running); results in the run note below.

### Left for the owner (2026-11-18)
- Cosmetic, left: price_check._reverb_page_price_unused is dead code (kept as a reference to the old page reader). The Reverb API check treats any state other than "live" as gone (marks the favorite sold) — correct for sold/ended, but a listing Reverb temporarily puts in another state would also be marked sold until the next sighting un-marks it.
- The new Second chance page (/second-chance) took 160 s on the first visit right after the restart (it builds every card's extras like Home does); later visits use warm caches. If it feels slow on a normal day, say so and I'll trim it.
- Deployed with scripts/safe_deploy.sh both (owner idle 12 h, no scrape running): /login 200, / 200, /health 200, no Traceback in either container.

### Left for the owner (2026-11-17)
- Home's new "same model shows once across New, Smokin' hot and Local" fold (home_new_filter.fold_across_strips) moves a later strip's ad into the earlier strip's collapsed "+N more" card without comparing prices: a 60%-off ad in Smokin' hot can end up collapsed behind a pricier ad of the same model in New. The function even has an unused `price_of` argument. Not changed (it's a design choice from the hourly build); suggest folding the other way when the later ad is cheaper than every kept card of that model.
- The Starred-new page (/starred-new) isn't in the sold-check list (SHOWN_FILES) the way Home / Deals are, so an ad that sold in the last day can still show there until the normal sweep notices. Only 24 hours of ads, freshness rule applied.
- Cosmetic, left: dashboard._verify_top_listings builds a Facebook list (`fb`) it never uses; _telex_matches imports parse_price twice; lazy_token reuses a saved "Show all" list by its ads' ids and comp %, so a "Show all" fold opened later in the same session can show a card's older price; emailer.py puts ad titles and descriptions into the email HTML without escaping.
- Page test on a copy: every GET page returned 200 except /offer (404 without an address, as always) and /learning, which I did NOT get a result for: the first run sat on it for 20+ minutes (the page after /jobs/active) while the container ran at 175% CPU, so I stopped that run to spare the live site and tested the rest separately. The learning code was not changed in this diff (earlier reviews saw it take 2+ minutes cold); worth a look if /learning ever feels stuck. Other cold-start times: /outboard 26 s, /flips 62 s, /shopping 31 s, /favorites 22-48 s.
- Deployed with scripts/safe_deploy.sh both (11:40 PST, owner idle 14 h, no scrape running): /login 200, / 200, no Traceback in either container, "Last manual scrape: 20d ago" live on /deals.

### Left for the owner (2026-11-14)
- "drone" is in the camera/aviation junk list, so a synth or pad called "Drone" would be hidden from Home strips (synths are mostly hidden there anyway). Not changed.
- The routine runner now sets aside unfinished code from a run as a git stash (never deleted). If you ever see "stash" in runner_deploys.log, `git stash list` shows what was set aside.
- The shop-ad tag reads "sale" in a title as a shop (unless private-seller words appear); a private seller who writes "Black Friday sale price" gets the tag. Tag only, nothing hidden.
- Both containers were restarted (~3 min before this review started) by another session; not by this run.

### Left for the owner (2026-11-12)
- Deals/Steals "Ships-only" line: on Deals the "N of M" count compares the ads shown (not counting the "rough" box) with a total that does count it, so the numbers can look off. Cosmetic.
- "Test in person" checklist skips any ad whose title says "rack mount"/"case"/"mount" unless it also says "with"/"incl", so e.g. "1176 compressor rack mount" gets no checklist. Cosmetic.
- savings._scouted_cache never expires while the dashboard runs (used prices for the Saved page can be a few days old until a restart). Cosmetic.
- Falling-market watch scans 120 days of ads in a background thread (~7 s, every 6 h); fine. "Hide more like this?" counts take ~3 s to appear on the prompt.
- Shopify rest file (/data/shopify_backoff.json) can lose a 429 mark if two shops hit 429 at the same moment (one extra request later). Harmless.

### Left for the owner (2026-11-09)
- Peak hours (main.run_watch_cycle): in quiet hours the whole 30-minute cycle is skipped every other time, not just saved searches. That cycle also runs the Telex List sweep and its push alerts, auction "ending soon" alerts, price-drop and sold-favorite alerts, so in quiet hours those can arrive up to ~30 minutes later (hourly instead of half-hourly). Fast lane (every 2 min) is unaffected. Not changed: looks like what was asked for ("saved searches"), but the wording understates it; say if only the saved searches should slow down.
- Home's strips now hide big consoles everywhere except "Preamps & consoles" (Nov 8 edit): a big console that is a real deal can no longer appear in Smokin' hot deals or Under-$500 gems. Deliberate; noted.
- Gear Flip photo check can hold one scheduler run for up to ~15 min (10 photos, 90 s apart). max_instances=1 stops overlap; noted only.
- Both containers were restarted by something else at ~19:30 PT during this review (not by this run).

### Left for the owner (2026-11-08)
- Funding page "Sellers open to trades" looks at the newest 2,000 stored ads of every kind, not just your Telex List, so it can show trade-friendly ads for gear you never asked about. Fresh and still-for-sale only. Say if it should be limited to the Telex List.
- Cards now fold "same model, price within 10%, different sites" into one card with "Also on …" links. Two different sellers' units of a common item (e.g. an SM7B on Reverb and eBay at similar prices) will share one card; the other link stays visible on it. Looks deliberate; noted only.
- Uncommitted edits by another session were in the working tree (home_new_filter.py: big consoles filtered from every Home strip but the preamp one; odd_gear.py: "Mixing console with case" still counts as a desk). Read; they look correct. Not committed by this review.

### Left for the owner (2026-11-07)
- Wasted eBay lookups: the market-price lookup (market.refresh_market_prices) still prices non-gear titles that is_not_audio doesn't catch (seen in the log: "crew blazer women", "lululemon size 10", a Topps basketball card, "marsala denim maxi skirt", Ridgid tool manual). They use the eBay "Price lookups" budget, which was used up (log lines "budget … used for now"). They are stored because some Wanted terms (short ones like "crew") match them on FB/Craigslist. Not changed: an enrich filter that is too broad could hide real gear; say if you want clothing/trading-card words added to _OFF_TOPIC.
- test_reverb_first.py builds its own temporary table without a `seller` column, so the freshness check inside it fails and passes everything through (the test still says ok, but it isn't testing freshness).
- saved_changes: a starred ad whose price or previous price can't be read as a number (e.g. "C$1,100") shows "Price dropped from …" even without a real drop. Cosmetic.
- The relist rule (same title + same seller, or same town when there's no seller name, seen longer ago than the limit) can hide a genuinely new Facebook ad that has the same title as an older one in the same town (two different sellers). Rare, by design.

### Third run, 2026-11-03 — left for the owner
- Design drift: the new Outboard page, Home's Quiet auctions / Motivated sellers / Mislabeled lists and the Flips page judge "deal" with market_value.judge (used-value index), not scrapers/steals.find, and the Outboard / Flips / Motivated finders are not limited to the Telex List. They look deliberate (owner-requested ideas), but they are extra deal calculations next to Deals/Steals.
- Price-range dimmer: the changelog says it dims on "Home and Mics", but _decorate only turns it on for the endpoints "index" (/dashboard) and "mics_page". Home is the "feed" endpoint, and the Feed cache is shared with the Telex page, so switching it on for "feed" would also dim cheap Telex items (cables) against a mic-priced star range. Left as is; say if Home should dim.
- Cold-start page times in a fresh process (test client, caches empty): / ~100 s, /mics ~100 s, /learning ~110 s, /fb-posts 34 s, /flips 33 s, /shopping 24 s. The running site pre-warms most of these; /learning, /fb-posts and /shopping are not in the warm-up list, so the first visit after a restart is slow.
- Real, binding offers: /reverb/offer and /ebay/offer need confirm=1 but, as with every POST route, there is no sign-in (gate is off) — anyone with the ngrok link could POST one. Noted before for Settings; this is the first route that spends money.
- Rare-find pushes still ignore the Telex List by design (owner's Nov 3 request); capped at 3 per half hour.
- Not read in full: scripts/status_server.py, status_push.sh, agent_status.py (new builder-status helpers); templates offers/sellers/pickup_route.

### Second run, 2026-11-02 (no code changes)
- Nothing new to diff (HEAD is still the earlier review commit). Rotation read: facebook_scraper.py (1,022 lines), enrich.py 1–600, feed.html, feed_all.html. No bugs; no deploy needed. Next in rotation: enrich.py 600–1194, dashboard.py chunks, static/style.css (never read), scripts not yet read this week.
- Noted only: facebook_scraper's sold regex (`,\s*sold\b`) would mark a card sold if a title contained ", sold separately"; no such title exists among stored ads today.

### Left for the owner (2026-11-02)
- Design drift to confirm: the new Home "Smokin' hot deals" / Best deals use market_value.judge (50–75% under a model's median asking price, 3+ listings), not scrapers/steals.find. It looks deliberate (Oct 31 request), but it is a second deal calculation next to Deals/Steals. Today it finds 0 Telex List deals (1,063 Wanted ads in the last 150 days: 595 have a value but none is 50%+ under, 466 have no value yet), so that section on Home is empty apart from mic deals.
- scripts/claude_job.sh `detect_limit` treats any run whose last 700 characters say "rate limit" / "limit reached" as out of usage (even with exit 0), then re-runs on the other account. A routine summary that mentions "eBay rate limit" could trigger it. Not seen in accounts_runs.log; not changed.
- Fast lane uses one eBay call every 2 minutes (~720/day of eBay's ~5,000). No daily-limit hits in the last 24 h.
- Reposts fold on same site + title + price + city + seller; Facebook Marketplace ads carry no seller, so two different sellers in one city with an identical title and price would fold into one card. Rare; noted only.
- Deploy: safe_deploy.sh both (normal build) at ~19:40 PT from the fix commit; it also shipped the earlier undeployed Shopping list and seller-name fix. /login and / return 200; no Traceback in either container. The changelog line for this review is committed after the build, so it appears with the next deploy.

### Left for the owner (2026-10-31)
- Nothing needing a decision. AudioKarma is still blocked (per the nightly's note).

### Left for the owner (2026-10-29)
- Routine watchdog pushes/emails when the nightly or code-review log is over 30 h old; it uses the log files' modified times, so any edit to those logs resets it. Fine as is.
- Deep Reverb read does one `UPDATE … LIKE '%…%'` per live mic it already knows (a table scan each, a few hundred every 2 h). Works; if it ever feels slow, index by Reverb id.
- Non-"pair" wording like "Stereo" alone ("EL8X Distressor … Stereo") counts as a single in the Distressor quantity check. Noted only.
- Deploy: safe_deploy.sh both at ~20:05 PT from ac1a8f7 (normal build worked); /login and / return 200, no tracebacks in either container.
- Read and fine: LooseTerm (only for one-term searches ending in "microphone"; survives run_sources untouched), mics_page `listed` sort key, Distressor classify (plugins, brochures, 'sold' titles out), scrapers/store.py, runner.py, savings_slides.py in full.

### Left for the owner (2026-10-28)
- With the new-brand fix, these now show in the brand sections too: AKG/Mojave/Soyuz/Telefunken **dynamic** mics (AKG D5/D7, Mojave MA-D packs, Soyuz V1, Telefunken D19, DD5 drum kit) and AKG boundary/paging mics (PCC160, PZM). Dynamics were kept on purpose because "telefunken m80" is one of your searches. Say if the big-brand sections should be studio condensers/ribbons only.
- Mic Focus Deals/Steals (steals.py) check a mic's own limit against the listing price; the Mics page checks price + shipping. Small difference, not changed.
- Uncommitted edits from another session were in the working tree (dashboard.py "newest ad first" sort on the Mics page, enrich.py Sound Storm car-amp filter, mics.html header text, docs/studio-wiring/). Not part of this review and not committed or deployed by it; read and they look fine.
- Reminder: the dashboard sign-in gate is switched off (dashboard.require_login returns early, per your earlier request), so anyone with the ngrok link can open Settings.
- Price Board trend: "a week / month ago" takes the last value in database order, not date order. It works because days are added in order; noted only.
- Deploy: this review built overlay images from 1c3c567, but other sessions committed (7d35c51…993cae1) and redeployed before they were used. Both running containers already have this fix (mic_focus.py identical to HEAD), so the older overlay was not deployed and `:latest` points at the running images. /login and / return 200, no tracebacks.

### Left for the owner (2026-10-27)
- The 4 daily full scrapes don't follow the 1–7 AM Facebook quiet hours (the hourly refresh does). With the schedule at 7 AM, noon, 5 PM, 9 PM none falls inside them, so nothing changed; only matters if the schedule moves.
- Kijiji listings don't record a country (they're all Canadian). Noted only.
- Deploy: the nightly task rebuilt scout at 14:10 PT after this review's commit, so scout already had these fixes. The dashboard was deployed by this review with safe_deploy.sh (it also carries the nightly's sold_check change in 073a4c8, read and fine). Rollback images: gear-scout-{scout,dashboard}:pre-review-1027.

### Left for the owner (2026-10-25)
- In Mic Focus, the scheduled full scrape still sends the digest email, favorite price-drop pushes still go out, and the background Facebook post search (fb_posts_background) still walks the Telex List (its roundup email is off). The Mics page lists what's paused (Telex matches, steals, price drops, auctions, AI briefing) and these aren't on it, so left as they are — say if they should pause too, or if the post search should use the mic terms.
- Mics page "In your price range — $300 and up" header: Warm's own minimum is $150, so a $200 Warm can be listed there. Text only.
- Sign-in: the email check uses secrets.compare_digest on text, which errors (500) on a non-ASCII character typed in the email box. Harmless; not changed.

### Left for the owner (2026-10-20)
- Price-drop alerts and auction alerts judge "deal" with comps.evaluate (15%/40% thresholds), not steals.find. That's separate from the one-deal-calculation rule; it looks deliberate (different thresholds, bids), so left alone — say if they should use the same numbers as Deals.
- Analytics "for sale now" = seen in the last 3 days and not sold (not confirmed_live_at). Fine for counts; noted only.
- A live search you start yourself while Facebook has paused the account now skips Facebook (it used to search it anyway).

### Left for the owner (2026-10-18)
- Steals threshold: steals.MIN_PCT = 50 (your Oct 11 choice). The review checklist still says 60% — tell me if 50 stands so the checklist can be updated.
- Price Board "still for sale" check (board.verify_cheapest, every 30 min) opens every unconfirmed cheapest Facebook ad (~70 of the ~300 it watches) in the Facebook browser every ~3 h. That's extra Facebook load; it could be limited to each term's overall cheapest if you want it gentler.
- Deployed 2026-10-18 ~06:40 as code-only overlay images built from d6428ea, which also includes the nightly fixes (8d22518) and the merged "inbox front page" branch (451a7a3). Those two weren't part of this review; the next run's diff from 795fb94 covers them. Rollback images: gear-scout-{scout,dashboard}:pre-review-1018.
- Ran in parallel with the nightly accuracy task, which had its own uncommitted edits (cable terms, forestry filter, email status on Health). This review committed only its own changes.
- Small, not changed: steals.MIN_REF comment still says "60% off"; Saved slides "PIECES OF GEAR" counts rows, not pieces; Saved running-total chart assumes the total stays positive.

### 2026-10-20 follow-ups (owner said "fix")
- Price Board verify_cheapest: Facebook only for each term's overall cheapest, 6 h window, skipped in marketplace_quiet_hours (tested: 20 of 72 FB ads opened when all were due).
- Trek bike / Rackshelf junk under "ssl" filtered; MIN_REF comment; slide cover counts pieces; running chart scaled with a $0 line.
- Email: working again (digest sent Oct 20); steals threshold 50% kept per owner's Oct 11 choice.
