# Publishing Checklist — `ep23_seatbelt_inertia_lock` (FailSafe Lab)

## YouTube Shorts (Automated Buffer / Direct API + Studio Polish)
- **Title (40 / 50 chars, 1 ALL-CAPS, 0 `#`):** `How a Seatbelt LOCKS Without Any Sensors`
- **Mobile Shelf Front-Load (35 chars):** PASS (`How a Seatbelt LOCKS Without Any Se`)
- **Category ID:** `28` (`Science & Technology`)
- **Description (233 chars, natural prose, 0 `#`, no keyword-stuffing lists):**
  > How does a car seatbelt glide smoothly when you lean forward yet lock rock-solid in a crash using zero electricity? This 3D mechanical cutaway explains the inertia pendulum, steel ratchet pawl, and centrifugal clutch on FailSafe Lab.
- **YouTube Video Tags (9 tags, 283 / 500 YouTube chars — copy-paste in Studio when using Buffer Free):**
  > `how seatbelt lock works, seatbelt inertia pendulum explained, car seatbelt retractor cutaway, why seatbelts lock when pulled fast, mechanical ratchet pawl physics, automotive safety engineering, centrifugal clutch seatbelt lock, 3d mechanical animation shorts, FailSafe Lab`
- **Thumbnail / Cover:** Upload `cover.jpg` (`1080x1920`, verified against `cover_grid_preview.png`) in Desktop Studio (Nov 2026 native Shorts thumbnail)
- **AI Disclosure Checkbox:** `Unchecked (stylized 3D/2.5D CAD vector animation)`
- **Automated Rolling Cadence:** **`14:17` & `19:17 America/Sao_Paulo`** (`12:17 PM` & `5:17 PM EST` / `09:17 AM` & `2:17 PM PST` — Buffer `customScheduled` 6-slot rolling horizon; legacy config slot `12:00`)
- **Direct API HD Warmup (when using `direct` provider):** Upload `private` with `publishAt >= 30 min` lead time so 1080p HD + `thumbnails.set` finish before public release.
- **First-Minute Pinned Comment:**
  > Did you know your seatbelt locks using pure inertia and zero electricity? Comment YES or NO

## YouTube Studio Manual-Only Verification (Not Exposed by Buffer or YouTube Data API v3)
- [ ] **Related Video:** Link to `ep22_table_saw_5ms_brake`
- [ ] **Custom Shorts Thumbnail (Buffer uploads only):** Upload `cover.jpg` in Desktop Studio (or scrub to peak frame in YouTube app)
- [ ] **Video Tags (Buffer uploads only):** Paste tags above under **Show more → Tags** (Buffer GraphQL API cannot send YouTube tags)
- [ ] **Shorts Remixing:** Confirm **Allow video and audio remixing** stays ON (YouTube default during early growth)
- [ ] **Comments & Paid Promo:** Confirm **Comments = On** and **Paid promotion = Unchecked**
- [ ] **Early-Channel Like Count:** Optional `<1k`-sub A/B test: uncheck **Show how many viewers liked this video** in Studio (re-enable once likes > 50). *(Note: NO API supports this — `publicStatsViewable` does NOT hide likes.)*

## TikTok (>61s Creator Rewards) & Instagram Reels
- **Caption:**
  > Pull your seatbelt slowly and it glides out effortlessly. Slam the brakes and it locks rock-solid holding 5,000 pounds — using ZERO sensors or electricity! Inside the pillar sits a tiny weighted pendulum and steel ratchet pawl driven purely by inertia. Would you trust a seatbelt pendulum? Comment YES or NO.
- **Hashtags:** `#engineering #howitworks #cars #seatbelt #mechanicalengineering #failsafelab`

## 48-Hour Post-Publish Iteration Loop
- **Rule:** NEVER delete or re-upload a stalled Short.
- **Check at T+48h:**
  1. **Stayed to watch (%):** Target **`>= 75%`** (if lower, strengthen Frame 0 sharpness + first 2s on next episode).
  2. **Average view duration:** Target near **`100%`** of video length.
  3. **Retention curve drop-off second:** Identify the exact beat where viewers swipe away and tighten that beat structure on the next episode.
