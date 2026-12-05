# Publishing Checklist — `ep25_carrier_arresting_cable` (FailSafe Lab)

## YouTube Shorts (Automated Buffer / Direct API + Studio Polish)
- **Title (32 / 50 chars, 1 ALL-CAPS, 0 `#`):** `How One Cable STOPS a 30-Ton Jet`
- **Mobile Shelf Front-Load (35 chars):** PASS (`How One Cable STOPS a 30-Ton Jet`)
- **Category ID:** `28` (`Science & Technology`)
- **Description (247 chars, natural prose, 0 `#`, no keyword-stuffing lists):**
  > How does a single steel cable on an aircraft carrier stop a 30-ton fighter jet slamming down at 150 mph in just two seconds? This 3D mechanical cutaway explains the tailhook, deck sheaves, and below-deck hydraulic arresting engine on FailSafe Lab.
- **YouTube Video Tags (9 tags, 305 / 500 YouTube chars — copy-paste in Studio when using Buffer Free):**
  > `aircraft carrier arresting cable explained, how carrier tailhook stops jet, hydraulic arresting gear cutaway, why carrier jets land full throttle, 30 ton fighter jet carrier landing, aviation engineering 3d animation, navy flight deck arresting wire, hydraulic cylinder ram physics, FailSafe Lab`
- **Thumbnail / Cover:** Upload `cover.jpg` (`1080x1920`, verified against `cover_grid_preview.png`) in Desktop Studio (Nov 2026 native Shorts thumbnail)
- **AI Disclosure Checkbox:** `Unchecked (stylized 3D/2.5D CAD vector animation)`
- **Automated Rolling Cadence:** **`14:17` & `19:17 America/Sao_Paulo`** (`12:17 PM` & `5:17 PM EST` / `09:17 AM` & `2:17 PM PST` — Buffer `customScheduled` 6-slot rolling horizon; legacy config slot `12:00`)
- **Direct API HD Warmup (when using `direct` provider):** Upload `private` with `publishAt >= 30 min` lead time so 1080p HD + `thumbnails.set` finish before public release.
- **First-Minute Pinned Comment:**
  > Be honest — would you have the nerve to land a fighter jet on a pitching carrier deck? Comment YES or NO

## YouTube Studio Manual-Only Verification (Not Exposed by Buffer or YouTube Data API v3)
- [ ] **Related Video:** Link to `ep18_jet_thrust_reverser`
- [ ] **Custom Shorts Thumbnail (Buffer uploads only):** Upload `cover.jpg` in Desktop Studio (or scrub to peak frame in YouTube app)
- [ ] **Video Tags (Buffer uploads only):** Paste tags above under **Show more → Tags** (Buffer GraphQL API cannot send YouTube tags)
- [ ] **Shorts Remixing:** Confirm **Allow video and audio remixing** stays ON (YouTube default during early growth)
- [ ] **Comments & Paid Promo:** Confirm **Comments = On** and **Paid promotion = Unchecked**
- [ ] **Early-Channel Like Count:** Optional `<1k`-sub A/B test: uncheck **Show how many viewers liked this video** in Studio (re-enable once likes > 50). *(Note: NO API supports this — `publicStatsViewable` does NOT hide likes.)*

## TikTok (>61s Creator Rewards) & Instagram Reels
- **Caption:**
  > A 30-ton fighter jet slams onto an aircraft carrier at 150 mph at FULL throttle — and one braided steel cable stops it dead in just 300 feet and 2 seconds! The secret is hidden below deck: a giant hydraulic ram forcing fluid through a precision valve calibrated to the jet's exact weight. Would you land a jet on that deck? Comment YES or NO.
- **Hashtags:** `#engineering #howitworks #aviation #aircraftcarrier #fighterjet #failsafelab`

## 48-Hour Post-Publish Iteration Loop
- **Rule:** NEVER delete or re-upload a stalled Short.
- **Check at T+48h:**
  1. **Stayed to watch (%):** Target **`>= 75%`** (if lower, strengthen Frame 0 sharpness + first 2s on next episode).
  2. **Average view duration:** Target near **`100%`** of video length.
  3. **Retention curve drop-off second:** Identify the exact beat where viewers swipe away and tighten that beat structure on the next episode.
