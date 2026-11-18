# B-stock / demo / open-box watch list (build_next item 161, slice 1)

Research only. No scraping code exists yet and nothing is sent. Written Nov 18, 2026.

How this was made: the maker list came from build_next.md (AudioScape and Apollo/Universal Audio are the two the owner stars most, item 155) plus the boutique tube/ribbon mic and outboard makers the owner shops for. The live maker report (`scrapers.maker_sources`) printed nothing when run, and config.yaml has no maker list, so the rest are reasonable picks, not a star count. Each site was fetched at most once, no logins, no captcha or bot-wall workarounds. Guitar Center and Sweetwater are off limits and are not listed.

Key finding: most makers do NOT run their own B-stock page. The real B-stock lives at dealers (Vintage King, KMR, Thomann, and so on). Only Lauten has a confirmed maker-run page. So slice 2 should watch a few dealer pages that cover many favorite makers at once, plus the one or two maker pages that exist.

"Loads as plain HTML" means: yes = a normal fetch returned the real list; blocked = got a wall; unknown = not tested.

## A. Maker-run pages

| Priority | Maker | URL | What it sells | Plain HTML? | Check how often |
|---|---|---|---|---|---|
| High | AudioScape | Official site not verified (two guesses did not resolve). Per Reverb, new units sell in drops every Wednesday and Sunday evening, announced on Instagram. No used/demo page found. | New only, in drops. Used units show up on Reverb and sell almost at once. | unknown | Nothing to watch on their site. Best handled by the existing Reverb/eBay scrapers. Owner could be reminded Wed/Sun evenings. |
| Medium | Lauten Audio | https://shop.lautenaudio.com/collections/b-stock (old lautenaudio.com "factory certified" pages redirect here) | Factory B-stock mics (LA-320 V2, LS-208 and others), tested by their service team | yes (showed 1 item, LS-208 at $499) | Daily |
| Medium | Universal Audio (Apollo) | None found on uaudio.com. UA does sell certified refurb units, but only through dealers (Andertons, Thomann, Scan, PMT in the UK/EU). Help pages on buying used Apollo: help.uaudio.com | n/a | n/a | Do not watch. Use the dealer pages in section B. |
| Low | Warm Audio | none found | n/a (B-stock appears at dealers only) | n/a | Use dealers |
| Low | Aston, Slate Digital, Rode, Mojave, Peluso, Wunder, Royer, Manley, Chandler Limited, Telefunken, Neumann | none found on the makers' own sites | B-stock exists only at dealers (Thomann lists Chandler, Manley, Neumann, Slate, Rode, Warm B-stock) | n/a | Use dealers |

## B. Dealer B-stock / demo pages that cover the owner's makers

Heads up: these are shops, not makers, so slice 2 should check with the owner before adding them (US shops first, they ship and are in budget range).

| Priority | Dealer | URL | Covers | Plain HTML? | Check how often |
|---|---|---|---|---|---|
| High | Vintage King (US) Demo Deals | https://vintageking.com/sale/demo-deals | Neumann, Telefunken, Chandler Limited, Universal Audio, AEA, Soyuz, Burl, Empirical Labs, Pultec, SSL, Neve, API | yes (fetched fine) | Daily |
| High | Pro Audio Design (US) demo/used | https://www.proaudiodesign.com/collections/summer-clearout-24 (seasonal name, find the current demo collection) | Manley and others | unknown (search listed it) | Daily |
| Medium | KMR Audio (UK) B-stock and used | https://kmraudio.com/collections/b-stock-used | API, Neve, Universal Audio, Telefunken, 500 series | yes (38 items, filterable) | Daily (UK, shipping and import cost to the US) |
| Medium | Audio46 (US) B-stock | https://audio46.com/collections/b-stock | Authorized dealer open-box/returns, many brands | unknown | Daily |
| Low | Thomann B-stock (EU) | e.g. https://www.thomannmusic.com/warm_audio_wa73_b_stock.htm (one page per item, no single list found) | Warm Audio, Chandler, Manley, Neumann, Slate, Rode, UA | unknown | Skip for now: EU, one page per item |
| Low | Soundgas (UK) | https://soundgas.com/product/chandler-limited-tg2-500-b-stock | Chandler Limited ex-demo | unknown | Skip for now |
| Low | Chuck Levin's open box | https://chucklevins.com/products/warm-audio-wa73-1-channel-british-mic-pre-mint-open-box | Warm Audio open box | unknown | Optional |

## Suggested order for slice 2 (the actual watching)

1. Vintage King Demo Deals (works, US, matches the owner's makers and budget).
2. Lauten shop B-stock (works, tiny list, easy and cheap to check).
3. Pro Audio Design demo collection, then Audio46 (test they load first).
4. KMR Audio (works, but UK shipping and duties, so mark those ads "ships from UK").
5. AudioScape: no page to watch. Instead, give Reverb/eBay AudioScape ads a faster check on Wednesday and Sunday evenings, since those are drop days and resales appear soon after.
6. Skip Thomann/Soundgas until there is a reason.

Rules for slice 2: one page fetch per site per day at most, plain fetch only, stop on any captcha or block, and the results must still go through scrapers/freshness.py like every other strip.
