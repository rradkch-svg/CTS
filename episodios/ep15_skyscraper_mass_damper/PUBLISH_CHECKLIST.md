# Publishing Checklist — `ep15_skyscraper_mass_damper` (FailSafe Lab)

## YouTube Shorts (Automated Buffer / Direct API + Studio Polish)
- **Title (40 / 50 chars, 1 ALL-CAPS, 0 `#`):** `The 730-Ton Steel Ball SAVING This Tower`
- **Mobile Shelf Front-Load (35 chars):** CHECK (`The 730-Ton Steel Ball SAVING This ` — Emphasis word 'SAVING' sits at word #5 (recommend words 1..4 for mobile Shorts shelf legibility).)
- **Category ID:** `28` (`Science & Technology`)
- **Description (216 chars, natural prose, 0 `#`, no keyword-stuffing lists):**
  > How does a 730-ton gold steel pendulum stop Taipei 101 from swaying in a 130 mph typhoon? This 3D structural cutaway explains tuned mass dampers, hydraulic shock absorbers, and skyscraper engineering on FailSafe Lab.
- **YouTube Video Tags (9 tags, 250 / 500 YouTube chars — copy-paste in Studio when using Buffer Free):**
  > `taipei 101 mass damper, tuned mass damper explained, how skyscrapers resist wind, 730 ton pendulum skyscraper, structural engineering shorts, civil engineering cutaway, earthquake damper physics, typhoon skyscraper engineering, FailSafe Lab`
- **Thumbnail / Cover:** Upload `cover.jpg` (`1080x1920`, verified against `cover_grid_preview.png`) in Desktop Studio (Nov 2026 native Shorts thumbnail)
- **AI Disclosure Checkbox:** `Unchecked (stylized 3D/2.5D CAD vector animation)`
- **Automated Rolling Cadence:** **`14:17` & `19:17 America/Sao_Paulo`** (`12:17 PM` & `5:17 PM EST` / `09:17 AM` & `2:17 PM PST` — Buffer `customScheduled` 6-slot rolling horizon; legacy config slot `12:00`)
- **Direct API HD Warmup (when using `direct` provider):** Upload `private` with `publishAt >= 30 min` lead time so 1080p HD + `thumbnails.set` finish before public release.
- **First-Minute Pinned Comment:**
  > Would you stand on the 88th floor next to a swinging 730-ton steel ball during a 130 mph typhoon? Comment YES or NO

## YouTube Studio Manual-Only Verification (Not Exposed by Buffer or YouTube Data API v3)
- [ ] **Related Video:** Link to `ep11_cordless_drill_planetary_gear`
- [ ] **Custom Shorts Thumbnail (Buffer uploads only):** Upload `cover.jpg` in Desktop Studio (or scrub to peak frame in YouTube app)
- [ ] **Video Tags (Buffer uploads only):** Paste tags above under **Show more → Tags** (Buffer GraphQL API cannot send YouTube tags)
- [ ] **Shorts Remixing:** Confirm **Allow video and audio remixing** stays ON (YouTube default during early growth)
- [ ] **Comments & Paid Promo:** Confirm **Comments = On** and **Paid promotion = Unchecked**
- [ ] **Early-Channel Like Count:** Optional `<1k`-sub A/B test: uncheck **Show how many viewers liked this video** in Studio (re-enable once likes > 50). *(Note: NO API supports this — `publicStatsViewable` does NOT hide likes.)*

## TikTok (>61s Creator Rewards) & Instagram Reels
- **Caption:**
  > Suspended 1,000 feet in the sky inside Taipei 101 hangs a 730-ton gold steel sphere built from 41 welded plates. When a 130 mph typhoon pushes the skyscraper sideways, the pendulum swings the opposite way and cuts sway by 40% using zero electricity. Would you stand next to it in a typhoon? Comment YES or NO.
- **Hashtags:** `#engineering #skyscraper #civilengineering #taipei101 #physics #failsafelab`

## 48-Hour Post-Publish Iteration Loop
- **Rule:** NEVER delete or re-upload a stalled Short.
- **Check at T+48h:**
  1. **Stayed to watch (%):** Target **`>= 75%`** (if lower, strengthen Frame 0 sharpness + first 2s on next episode).
  2. **Average view duration:** Target near **`100%`** of video length.
  3. **Retention curve drop-off second:** Identify the exact beat where viewers swipe away and tighten that beat structure on the next episode.
