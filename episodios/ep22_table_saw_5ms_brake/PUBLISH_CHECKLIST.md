# Publishing Checklist — `ep22_table_saw_5ms_brake` (FailSafe Lab)

## YouTube Shorts (Automated Buffer / Direct API + Studio Polish)
- **Title (39 / 50 chars, 1 ALL-CAPS, 0 `#`):** `How Table Saws STOP Before Cutting Skin`
- **Mobile Shelf Front-Load (35 chars):** PASS (`How Table Saws STOP Before Cutting `)
- **Category ID:** `28` (`Science & Technology`)
- **Description (256 chars, natural prose, 0 `#`, no keyword-stuffing lists):**
  > How does a SawStop table saw detect human skin and stop a 4,000 RPM carbide blade in 5 milliseconds without cutting it? This 3D mechanical cutaway explains the 3-volt capacitive sensor, fuse wire, 198-pound spring, and aluminum brake block on FailSafe Lab.
- **YouTube Video Tags (10 tags, 307 / 500 YouTube chars — copy-paste in Studio when using Buffer Free):**
  > `how sawstop table saw works, table saw brake 5 milliseconds, sawstop capacitive sensor explained, aluminum brake pawl table saw, how table saw detects skin, sawstop hot dog test physics, woodworking safety engineering, 3d mechanical cutaway animation, carbide blade angular momentum, FailSafe Lab`
- **Thumbnail / Cover:** Upload `cover.jpg` (`1080x1920`, verified against `cover_grid_preview.png`) in Desktop Studio (Nov 2026 native Shorts thumbnail)
- **AI Disclosure Checkbox:** `Unchecked (stylized 3D/2.5D CAD vector animation)`
- **Automated Rolling Cadence:** **`14:17` & `19:17 America/Sao_Paulo`** (`12:17 PM` & `5:17 PM EST` / `09:17 AM` & `2:17 PM PST` — Buffer `customScheduled` 6-slot rolling horizon; legacy config slot `12:00`)
- **Direct API HD Warmup (when using `direct` provider):** Upload `private` with `publishAt >= 30 min` lead time so 1080p HD + `thumbnails.set` finish before public release.
- **First-Minute Pinned Comment:**
  > Be honest — would you trust your own finger to test this 5-millisecond saw brake? Comment YES or NO

## YouTube Studio Manual-Only Verification (Not Exposed by Buffer or YouTube Data API v3)
- [ ] **Related Video:** Link to `ep21_manual_gearbox_synchro`
- [ ] **Custom Shorts Thumbnail (Buffer uploads only):** Upload `cover.jpg` in Desktop Studio (or scrub to peak frame in YouTube app)
- [ ] **Video Tags (Buffer uploads only):** Paste tags above under **Show more → Tags** (Buffer GraphQL API cannot send YouTube tags)
- [ ] **Shorts Remixing:** Confirm **Allow video and audio remixing** stays ON (YouTube default during early growth)
- [ ] **Comments & Paid Promo:** Confirm **Comments = On** and **Paid promotion = Unchecked**
- [ ] **Early-Channel Like Count:** Optional `<1k`-sub A/B test: uncheck **Show how many viewers liked this video** in Studio (re-enable once likes > 50). *(Note: NO API supports this — `publicStatsViewable` does NOT hide likes.)*

## TikTok (>61s Creator Rewards) & Instagram Reels
- **Caption:**
  > Push a conductive test probe into a spinning 4,000 RPM carbide table saw — and it vanishes beneath the table in just 5 milliseconds with ZERO cut! Inside sits a tiny 3-volt capacitive signal, a hair-thin fuse wire, a 198-pound spring, and an aluminum brake block that uses the blade's own spin to yank it downward. Would you trust your finger to this? Comment YES or NO.
- **Hashtags:** `#engineering #howitworks #sawstop #woodworking #mechanicalengineering #failsafelab`

## 48-Hour Post-Publish Iteration Loop
- **Rule:** NEVER delete or re-upload a stalled Short.
- **Check at T+48h:**
  1. **Stayed to watch (%):** Target **`>= 75%`** (if lower, strengthen Frame 0 sharpness + first 2s on next episode).
  2. **Average view duration:** Target near **`100%`** of video length.
  3. **Retention curve drop-off second:** Identify the exact beat where viewers swipe away and tighten that beat structure on the next episode.
