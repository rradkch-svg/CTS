# Publishing Checklist — `ep21_manual_gearbox_synchro` (FailSafe Lab)

## YouTube Shorts (Automated Buffer / Direct API + Studio Polish)
- **Title (45 / 50 chars, 1 ALL-CAPS, 0 `#`):** `Why Manual Gears STOP Grinding When You Shift`
- **Mobile Shelf Front-Load (35 chars):** PASS (`Why Manual Gears STOP Grinding When`)
- **Category ID:** `28` (`Science & Technology`)
- **Description (221 chars, natural prose, 0 `#`, no keyword-stuffing lists):**
  > How does a manual transmission shift smoothly without grinding spinning steel gears? This 3D automotive cutaway explains the brass synchronizer ring, friction cone, and dog-clutch locking collar mechanics on FailSafe Lab.
- **YouTube Video Tags (10 tags, 280 / 500 YouTube chars — copy-paste in Studio when using Buffer Free):**
  > `how manual transmission works, gearbox synchronizer explained, synchromesh brass cone ring, why manual gears dont grind, stick shift gearbox cutaway, dog clutch locking collar, automotive engineering shorts, 3d transmission animation, synchro ring physics, FailSafe Lab`
- **Thumbnail / Cover:** Upload `cover.jpg` (`1080x1920`, verified against `cover_grid_preview.png`) in Desktop Studio (Nov 2026 native Shorts thumbnail)
- **AI Disclosure Checkbox:** `Unchecked (stylized 3D/2.5D CAD vector animation)`
- **Automated Rolling Cadence:** **`14:17` & `19:17 America/Sao_Paulo`** (`12:17 PM` & `5:17 PM EST` / `09:17 AM` & `2:17 PM PST` — Buffer `customScheduled` 6-slot rolling horizon; legacy config slot `12:00`)
- **Direct API HD Warmup (when using `direct` provider):** Upload `private` with `publishAt >= 30 min` lead time so 1080p HD + `thumbnails.set` finish before public release.
- **First-Minute Pinned Comment:**
  > Be honest — can you actually drive a manual stick shift smoothly without grinding gears? Comment YES or NO

## YouTube Studio Manual-Only Verification (Not Exposed by Buffer or YouTube Data API v3)
- [ ] **Related Video:** Link to `ep16_semi_truck_air_brakes`
- [ ] **Custom Shorts Thumbnail (Buffer uploads only):** Upload `cover.jpg` in Desktop Studio (or scrub to peak frame in YouTube app)
- [ ] **Video Tags (Buffer uploads only):** Paste tags above under **Show more → Tags** (Buffer GraphQL API cannot send YouTube tags)
- [ ] **Shorts Remixing:** Confirm **Allow video and audio remixing** stays ON (YouTube default during early growth)
- [ ] **Comments & Paid Promo:** Confirm **Comments = On** and **Paid promotion = Unchecked**
- [ ] **Early-Channel Like Count:** Optional `<1k`-sub A/B test: uncheck **Show how many viewers liked this video** in Studio (re-enable once likes > 50). *(Note: NO API supports this — `publicStatsViewable` does NOT hide likes.)*

## TikTok (>61s Creator Rewards) & Instagram Reels
- **Caption:**
  > Ever wondered why shifting a manual car from 2nd to 3rd feels silky smooth instead of shredding steel teeth? Inside the gearbox sits a tiny brass friction cone — the synchronizer ring! Before the locking collar can engage, that brass cone acts like a mini clutch, matching both shafts to the exact same RPM in 100 milliseconds. Can you drive a stick shift? Comment YES or NO.
- **Hashtags:** `#engineering #howitworks #cars #manualtransmission #mechanicalengineering #failsafelab`

## 48-Hour Post-Publish Iteration Loop
- **Rule:** NEVER delete or re-upload a stalled Short.
- **Check at T+48h:**
  1. **Stayed to watch (%):** Target **`>= 75%`** (if lower, strengthen Frame 0 sharpness + first 2s on next episode).
  2. **Average view duration:** Target near **`100%`** of video length.
  3. **Retention curve drop-off second:** Identify the exact beat where viewers swipe away and tighten that beat structure on the next episode.
