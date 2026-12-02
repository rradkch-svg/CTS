# Publishing Checklist — `ep18_jet_thrust_reverser` (FailSafe Lab)

## YouTube Shorts (Automated Buffer / Direct API + Studio Polish)
- **Title (39 / 50 chars, 1 ALL-CAPS, 0 `#`):** `How a 400-Ton Jet STOPS on a Wet Runway`
- **Mobile Shelf Front-Load (35 chars):** CHECK (`How a 400-Ton Jet STOPS on a Wet Ru` — Emphasis word 'STOPS' sits at word #5 (recommend words 1..4 for mobile Shorts shelf legibility).)
- **Category ID:** `28` (`Science & Technology`)
- **Description (217 chars, natural prose, 0 `#`, no keyword-stuffing lists):**
  > How does a 400-ton jumbo jet stop on a rain-slick runway without reversing its spinning turbine? This 3D aviation cutaway explains thrust reverser blocker doors, cascade vanes, and turbofan bypass air on FailSafe Lab.
- **YouTube Video Tags (9 tags, 253 / 500 YouTube chars — copy-paste in Studio when using Buffer Free):**
  > `how jet thrust reversers work, jet engine thrust reverser, cascade vanes blocker doors, turbofan bypass air explained, how airplanes stop on landing, aviation engineering cutaway, aircraft braking physics, jet engine animation 3d, FailSafe Lab`
- **Thumbnail / Cover:** Upload `cover.jpg` (`1080x1920`, verified against `cover_grid_preview.png`) in Desktop Studio (Nov 2026 native Shorts thumbnail)
- **AI Disclosure Checkbox:** `Unchecked (stylized 3D/2.5D CAD vector animation)`
- **Automated Rolling Cadence:** **`14:17` & `19:17 America/Sao_Paulo`** (`12:17 PM` & `5:17 PM EST` / `09:17 AM` & `2:17 PM PST` — Buffer `customScheduled` 6-slot rolling horizon; legacy config slot `12:00`)
- **Direct API HD Warmup (when using `direct` provider):** Upload `private` with `publishAt >= 30 min` lead time so 1080p HD + `thumbnails.set` finish before public release.
- **First-Minute Pinned Comment:**
  > Be honest — do you love or hate that roaring engine blast the second a jet hits a rainy runway? Would you sit by the wing? Comment YES or NO

## YouTube Studio Manual-Only Verification (Not Exposed by Buffer or YouTube Data API v3)
- [ ] **Related Video:** Link to `ep19_comet_square_windows`
- [ ] **Custom Shorts Thumbnail (Buffer uploads only):** Upload `cover.jpg` in Desktop Studio (or scrub to peak frame in YouTube app)
- [ ] **Video Tags (Buffer uploads only):** Paste tags above under **Show more → Tags** (Buffer GraphQL API cannot send YouTube tags)
- [ ] **Shorts Remixing:** Confirm **Allow video and audio remixing** stays ON (YouTube default during early growth)
- [ ] **Comments & Paid Promo:** Confirm **Comments = On** and **Paid promotion = Unchecked**
- [ ] **Early-Channel Like Count:** Optional `<1k`-sub A/B test: uncheck **Show how many viewers liked this video** in Studio (re-enable once likes > 50). *(Note: NO API supports this — `publicStatsViewable` does NOT hide likes.)*

## TikTok (>61s Creator Rewards) & Instagram Reels
- **Caption:**
  > When a 400-ton jumbo jet touches down at 170 MPH on a rain-slick runway, wheel brakes alone can hydroplane straight off the tarmac! Watch the engine cowling slide open: folding blocker doors slam shut inside the bypass duct and cascade vanes hurl freezing air FORWARD without ever reversing the spinning turbine! Would you fly in a thunderstorm landing? Comment YES or NO.
- **Hashtags:** `#engineering #aviation #howitworks #jetengine #physics #failsafelab`

## 48-Hour Post-Publish Iteration Loop
- **Rule:** NEVER delete or re-upload a stalled Short.
- **Check at T+48h:**
  1. **Stayed to watch (%):** Target **`>= 75%`** (if lower, strengthen Frame 0 sharpness + first 2s on next episode).
  2. **Average view duration:** Target near **`100%`** of video length.
  3. **Retention curve drop-off second:** Identify the exact beat where viewers swipe away and tighten that beat structure on the next episode.
