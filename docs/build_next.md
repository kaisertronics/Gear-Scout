# Build next

The hourly routine takes the first item without a ✓ or a skip reason. To skip an item, write the specific reason on its line (like "overlaps scrapers/x.py, which already does Y"), then take the next one. When an item ships, mark it ✓ here and built in the proposal store. The block routine adds new items at the end.

1. ✓ (first slice Nov 6: "What changed on your saved ads" panel on Saved; "edited" not tracked, nothing stored for it) **Long-hold ad refresher** (proposal 99da1e2a): for each starred ad, show on Saved whether it was relisted cheaper (scrapers/relisted_cheaper.py), edited, or sold, from data already stored. No new site visits.
2. ✓ (Nov 6, scrapers/serial_plate.py) **Serial plate reader** (ae0aaf23): for starred vintage or boutique outboard only, ask the free Gemini key to read a serial from the ad photo, then run it through scrapers/serial_check.py. Show the result on the card, and show nothing when unsure.
3. ✓ (Nov 6, offer_log.followups on /offers) **Follow-up draft** (f21eb130): when an offer in scrapers/offer_log.py has had no reply for 48 hours, show a polite message and a slightly higher amount to copy. Draft only, nothing is sent.
4. ✓ (Nov 6, /wanted, scrapers/wanted_ad.py) **Wanted-ad draft** (27f2c4c3): a page or panel that writes a "looking to buy" ad for a U87, Distressor or LA-2A with the budget, ready to copy. Draft only, nothing is posted.
5. ✓ (Nov 6, /funding, scrapers/funding.py) **Gear-funding step 1** (595d4b12): read docs/owner_purchases.md and list each item with its current used value from scrapers/market_value.py, on a simple panel.
6. ✓ (Nov 6, net after fees + sell speed on /funding) **Gear-funding step 2** (863b20a0): add what each item would net after selling fees and shipping (scrapers/resale_profit.py) and how fast that model usually sells.
7. ✓ (Nov 6, funding.cover_plan on /funding) **Gear-funding step 3** (420a05fa): next to a starred target, show which owned items could pay for it and how soon.
8. ✓ (Nov 6, scrapers/overseas_search.py, /overseas, 6-hourly job; not yet run on live eBay) **Overseas step 3** (c3d07b39): search eBay UK and Germany through the official eBay API (marketplace ids in scrapers/overseas.py), starred boutique mics, ribbons and outboard only, within the daily API limit. No new scraper.
