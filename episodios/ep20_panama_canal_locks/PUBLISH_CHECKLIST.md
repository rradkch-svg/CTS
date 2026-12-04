# Publishing Checklist — `ep20_panama_canal_locks` (FailSafe Lab)

## YouTube Shorts (Automated Buffer / Direct API + Studio Polish)
- **Title (48 / 50 chars, 1 ALL-CAPS, 0 `#`):** `How the Panama Canal LIFTS Ships With Zero Pumps`
- **Mobile Shelf Front-Load (35 chars):** CHECK (`How the Panama Canal LIFTS Ships Wi` — Emphasis word 'LIFTS' sits at word #5 (recommend words 1..4 for mobile Shorts shelf legibility).)
- **Category ID:** `28` (`Science & Technology`)
- **Description (219 chars, natural prose, 0 `#`, no keyword-stuffing lists):**
  > How does the Panama Canal lift 100,000-ton container ships 85 feet above sea level using zero water pumps? This 3D civil-engineering cutaway explains Gatun Lake gravity culverts and V-shaped miter gates on FailSafe Lab.
- **YouTube Video Tags (9 tags, 239 / 500 YouTube chars — copy-paste in Studio when using Buffer Free):**
  > `how panama canal locks work, panama canal zero pumps, gatun lake gravity locks, panama canal miter gates, how ships cross panama canal, civil engineering cutaway, hydrostatic lock physics, mega engineering explained, FailSafe Lab`
- **Thumbnail / Cover:** Upload `cover.jpg` (`1080x1920`, verified against `cover_grid_preview.png`) in Desktop Studio (Nov 2026 native Shorts thumbnail)
- **AI Disclosure Checkbox:** `Unchecked (stylized 3D/2.5D CAD vector animation)`
- **Automated Rolling Cadence:** **`14:17` & `19:17 America/Sao_Paulo`** (`12:17 PM` & `5:17 PM EST` / `09:17 AM` & `2:17 PM PST` — Buffer `customScheduled` 6-slot rolling horizon; legacy config slot `12:00`)
- **Direct API HD Warmup (when using `direct` provider):** Upload `private` with `publishAt >= 30 min` lead time so 1080p HD + `thumbnails.set` finish before public release.
- **First-Minute Pinned Comment:**
  > Be honest — would you want to stand on the bow of a 100,000-ton cargo ship squeezing with only 2 feet of clearance inside the Panama Canal? Comment YES or NO

## YouTube Studio Manual-Only Verification (Not Exposed by Buffer or YouTube Data API v3)
- [ ] **Related Video:** Link to `ep21_manual_gearbox_synchro`
- [ ] **Custom Shorts Thumbnail (Buffer uploads only):** Upload `cover.jpg` in Desktop Studio (or scrub to peak frame in YouTube app)
- [ ] **Video Tags (Buffer uploads only):** Paste tags above under **Show more → Tags** (Buffer GraphQL API cannot send YouTube tags)
- [ ] **Shorts Remixing:** Confirm **Allow video and audio remixing** stays ON (YouTube default during early growth)
- [ ] **Comments & Paid Promo:** Confirm **Comments = On** and **Paid promotion = Unchecked**
- [ ] **Early-Channel Like Count:** Optional `<1k`-sub A/B test: uncheck **Show how many viewers liked this video** in Studio (re-enable once likes > 50). *(Note: NO API supports this — `publicStatsViewable` does NOT hide likes.)*

## TikTok (>61s Creator Rewards) & Instagram Reels
- **Caption:**
  > Every single day, the Panama Canal lifts 100,000-ton container ships 85 feet above sea level using ZERO electric water pumps! How? A massive rainwater lake sits on top of the mountain — open giant underground gravity culverts and 52 million gallons rush in naturally, while V-shaped miter gates actually seal tighter the harder water pushes! Would you cross the canal on deck? Comment YES or NO.
- **Hashtags:** `#engineering #howitworks #panamacanal #civilengineering #physics #failsafelab`

## 48-Hour Post-Publish Iteration Loop
- **Rule:** NEVER delete or re-upload a stalled Short.
- **Check at T+48h:**
  1. **Stayed to watch (%):** Target **`>= 75%`** (if lower, strengthen Frame 0 sharpness + first 2s on next episode).
  2. **Average view duration:** Target near **`100%`** of video length.
  3. **Retention curve drop-off second:** Identify the exact beat where viewers swipe away and tighten that beat structure on the next episode.
