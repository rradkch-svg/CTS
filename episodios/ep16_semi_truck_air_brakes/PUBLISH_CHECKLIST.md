# Publishing Checklist — `ep16_semi_truck_air_brakes` (FailSafe Lab)

## YouTube Shorts (Automated Buffer / Direct API + Studio Polish)
- **Title (43 / 50 chars, 1 ALL-CAPS, 0 `#`):** `Why Semi-Trucks LOCK Up If Brake Lines Snap`
- **Mobile Shelf Front-Load (35 chars):** PASS (`Why Semi-Trucks LOCK Up If Brake Li`)
- **Category ID:** `28` (`Science & Technology`)
- **Description (215 chars, natural prose, 0 `#`, no keyword-stuffing lists):**
  > Why do semi-truck air brakes slam locked automatically when a brake line snaps? This 3D mechanical cutaway explains spring-brake chambers, 120 PSI air pressure, and fail-safe heavy truck engineering on FailSafe Lab.
- **YouTube Video Tags (9 tags, 228 / 500 YouTube chars — copy-paste in Studio when using Buffer Free):**
  > `how semi truck air brakes work, air brake chamber explained, spring brake fail safe, semi truck braking system, 120 psi air brakes, heavy truck engineering, 3d mechanical cutaway, how it works engineering, FailSafe Lab`
- **Thumbnail / Cover:** Upload `cover.jpg` (`1080x1920`, verified against `cover_grid_preview.png`) in Desktop Studio (Nov 2026 native Shorts thumbnail)
- **AI Disclosure Checkbox:** `Unchecked (stylized 3D/2.5D CAD vector animation)`
- **Automated Rolling Cadence:** **`14:17` & `19:17 America/Sao_Paulo`** (`12:17 PM` & `5:17 PM EST` / `09:17 AM` & `2:17 PM PST` — Buffer `customScheduled` 6-slot rolling horizon; legacy config slot `12:00`)
- **Direct API HD Warmup (when using `direct` provider):** Upload `private` with `publishAt >= 30 min` lead time so 1080p HD + `thumbnails.set` finish before public release.
- **First-Minute Pinned Comment:**
  > Be honest — would you trust an 80,000 lb semi-truck running normal hydraulic car brakes instead of air brakes? Comment YES or NO

## YouTube Studio Manual-Only Verification (Not Exposed by Buffer or YouTube Data API v3)
- [ ] **Related Video:** Link to `ep17_impact_wrench_hammer`
- [ ] **Custom Shorts Thumbnail (Buffer uploads only):** Upload `cover.jpg` in Desktop Studio (or scrub to peak frame in YouTube app)
- [ ] **Video Tags (Buffer uploads only):** Paste tags above under **Show more → Tags** (Buffer GraphQL API cannot send YouTube tags)
- [ ] **Shorts Remixing:** Confirm **Allow video and audio remixing** stays ON (YouTube default during early growth)
- [ ] **Comments & Paid Promo:** Confirm **Comments = On** and **Paid promotion = Unchecked**
- [ ] **Early-Channel Like Count:** Optional `<1k`-sub A/B test: uncheck **Show how many viewers liked this video** in Studio (re-enable once likes > 50). *(Note: NO API supports this — `publicStatsViewable` does NOT hide likes.)*

## TikTok (>61s Creator Rewards) & Instagram Reels
- **Caption:**
  > Cut a normal car's brake line and you lose your brakes. Snap an 80,000-pound semi-truck's air line and every wheel SLAMS shut instantly! Inside each brake chamber sits a 2,500-pound steel spring held back by 120 PSI of air. Lose pressure and pure physics locks the rig dead. Would you trust a semi with hydraulic brakes? Comment YES or NO.
- **Hashtags:** `#engineering #howitworks #trucks #mechanicalengineering #physics #failsafelab`

## 48-Hour Post-Publish Iteration Loop
- **Rule:** NEVER delete or re-upload a stalled Short.
- **Check at T+48h:**
  1. **Stayed to watch (%):** Target **`>= 75%`** (if lower, strengthen Frame 0 sharpness + first 2s on next episode).
  2. **Average view duration:** Target near **`100%`** of video length.
  3. **Retention curve drop-off second:** Identify the exact beat where viewers swipe away and tighten that beat structure on the next episode.
