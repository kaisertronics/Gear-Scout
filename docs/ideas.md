# Ideas for you

Bigger ideas that need your go-ahead (they cost money, need an account, or
change how you use Gear Scout). Smaller improvements just get done.

## Needs your go-ahead (these would send or post for you)

You approved these, but the routines aren't allowed to message anyone, so they stay parked until you say how far they can go. The draft-only versions are queued.

- **Auto-offer outreach** — sends offers to sellers from your accounts, then on its own within limits you set.
- **Auto follow-up offers** — sends a nudge or slightly higher offer after 48 hours with no reply.
- **Wanted-ad poster** — posts "looking to buy" ads on sites that allow it.

- ~~Late-night auction alerts~~ — done 2026-10-03.
- ~~One-tap search links~~ — done 2026-10-03 (incl. HiBid, LiveAuctioneers, GovDeals, misspellings).
- **Price-drop watch** — ads that drop their price twice are usually motivated sellers; a "dropping" badge plus a push when a watched model drops below the comp.
- **Estate / auction houses** — checked 2026-10-03: HiBid blocks automated searches; LiveAuctioneers, AuctionZip and EstateSales.net disallow them; GovDeals' public sitemap has no item names. They're one-tap links on the Telex page instead. If you create free accounts and turn on their own saved-search email alerts, those emails could be forwarded into Gear Scout.

- **Offer helper for price-cut ads** — for ads whose price has been cut (or sat 3+ weeks), suggest an offer amount and a short message (the 🤖 deal check already drafts one; could be one tap from the card).
- **Sharper Telex terms** — broad terms (stam, ssl, drawmer, daking, link audio) match lots of unrelated gear; suggest specific models based on what you've starred.

- **Guitar Center / Sweetwater used gear** — both block automated visits (Akamai “Access Denied”, PerimeterX captcha). If you sign up for their own used-gear email alerts, those emails could be fed into Gear Scout.
- **Fewer, sharper Telex terms** — brand-only terms (stam, ssl, drawmer, daking, maag, phoenix audio, link audio) still match hundreds of listings; specific models would make the Price Board and New section sharper.
- ~~"SSL style" listings under the "ssl" term~~ — decided 2026-10-22: leave as is (owner doesn't mind them).

## Reverb watcher count (checked 2026-11-24)
Reverb's search results carry no `stats` block (watchers/views), so "Reverb watcher count on cards" would need one extra
API call per listing. Only worth it for starred models or the top Feed ads, fetched in the background and cached.

## Owner "Gone" reports (added Nov 22)
The 🚫 Gone button feeds the `reported_gone` table; Health shows "Reported gone by you". **Nightly job:** read
`store.gone_report(7)`; for any source with `lying` true (>=3 owner reports in 7 days where the ad had been seen live
within 72h), add a line to docs/quality_log.md and consider a tighter live window or an extra sold-check pass for that
source in scrapers/freshness.py / sold_check.py. Do not change the rules automatically; the owner must OK loosening or tightening Home/Deals/Steals freshness.
