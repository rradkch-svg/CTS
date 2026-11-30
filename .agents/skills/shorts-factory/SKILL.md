---
name: shorts-factory
version: 2.0.0
description: End-to-end production, packaging, and QA pipeline for original 3D/2.5D animated Shorts/Reels/TikToks (65–80s, 9:16, 30fps) designed for high retention and monetization. Use whenever planning, scripting, rendering, auditing, or packaging a short-form animated video in this repository.
---

# Shorts Factory — Production & Minimum Quality Playbook (`v2.0.0`)

This skill encodes the battle-tested rules and **mandatory minimum quality floor** (see also [`QUALITY_STANDARDS.md`](../../../QUALITY_STANDARDS.md)) for producing original, high-retention 3D/2.5D animated short-form videos (`9:16`, `1080x1920`, `30 fps`) for **YouTube Shorts**, **TikTok (>61s Creator Rewards eligible)**, and **Instagram Reels**.

Rules are strictly separated into:
- **Regras Duras (Hard Rules):** Mandatory floor enforced by automated tests in [`tests/test_visual_standards.py`](../../../tests/test_visual_standards.py), [`tests/test_config.py`](../../../tests/test_config.py), and [`cts_factory/qa/validator.py`](../../../src/cts_factory/qa/validator.py).
- **Diretrizes (Guidelines):** Aesthetic, framing, and workflow preferences without automated pixel gates.

---

## 1. Pre-Production Rules (Before Generating Anything)

1. **Uniqueness Test (YouTube "Inauthentic Content" defense):**
   - Always use this channel's distinct character rig (**BOLT / `UNIT-01`**), palette, voice (`brand.json`), and original scripts. Never recycle identical art/voice across different channels. *(v1.0 — enforced by `test_live_brand_json_is_valid`)*
2. **Autonomous Episodes for Daily Consistency:**
   - Every episode must stand on its own (no waiting on viewer comments before producing the next video). *(v1.0)*
3. **Target Duration:**
   - **`65–80 seconds`** (hard floor `>= 62s` for TikTok Creator Rewards eligibility while staying punchy on Shorts & Reels). *(v1.0 — enforced by `qa/validator.py`)*
4. **Frame 0 (`0.0s`) = Feed Cover (Most Important Retention Lever):**
   - Never open on an empty wide shot or slow fade-in.
   - Open at `t = 0.0s` on peak-tension 3D action + short high-contrast two-tone hook text across the top (`x = 215..865`, `y = 305..485`, clearing the Instagram Reels grid `[▶]` badge), immediately paired with a sharp spoken hook. *(v1.0 — enforced by `test_top_hook_clears_instagram_reels_grid_play_badge`)*
5. **Interactive BOLT Beats & Zero Mid-Video Subscribe Prompts:**
   - Never ask viewers to "like and subscribe" mid-video.
   - Include playful narrator-to-BOLT interaction beats tied directly to the mechanism. *(v1.0)*
6. **Cross-Platform Ending Follow + 1-Word Comment CTA (`ep11+`):**
   - Never say `"Subscribe"` (breaks native feel on TikTok & Instagram).
   - Close seamlessly in the final ~2 seconds (while BOLT waves beside `draw_diegetic_follow_sign` + `draw_comment_prompt_card`) with our canonical cross-platform line + 1-word prompt:
     > `"Follow FailSafe Lab before the next machine breaks — and comment YES or NO."` *(enforced by `test_live_deliverables_en_us_purity_cta_sync_and_reels_hygiene`)*

---

## 2. Regras Duras (Mandatory Floor — Enforced by Automated Tests)

Every episode (`ep11+` and all new episodes; legacy `ep01–ep10` invariants preserved) MUST satisfy every rule below. Each rule records its **Rubric Code**, **Origin Episode(s) & Rationale**, and **Automated Test**.

### Safe Zones & Typography (`1080x1920`, 9:16)
- **H-01 — Right UI Dead Zone (`x <= 855` / `<= 870`):** ALL telemetry bars, chapter plaques, comparison bars (`draw_comparison_bars`), gauges (`draw_pressure_gauge`), comment prompt cards (`draw_comment_prompt_card`), diegetic follow signs, and anchored 2D labels (`draw_anchored_label`) MUST stay strictly inside **`x <= 855`** (clearing TikTok/Reels/Shorts right-edge icons).
  - *Origin:* v1.0 + reinforced in `ep11–ep15` (`G9`, 5/5 eps).
  - *Automated tests:* `test_ui_primitives_respect_right_safe_zone`, `test_new_telemetry_and_follow_primitives_respect_right_safe_zone`, `test_v2_hud_invariants_cyan_progress_zero_track_and_anchored_label_safe_zone`.
- **H-02 — Top Hook & Mobile-Legible Font Floor:** Frame 0 hook headline stays strictly inside `x = 195..870, y >= 300`; telemetry bar text `>= 30 px`; chapter plaques and `@FAILSAFELAB` handle `>= 40 px`.
  - *Origin:* v1.0 + Sprint 1 (`G5/G9`, `ep11`).
  - *Automated tests:* `test_top_hook_clears_instagram_reels_grid_play_badge`, `test_sprint1_semantic_tokens_progress_and_end_card_lints`.
- **H-03 — Lower Captions (`y <= 1455`, `x <= 895`):** Synced to word-level `faster-whisper` timestamps, 2–4 words per block, bold outlined white + yellow accent, generous word spacing (`>= 0.34 * font_size`), zero opaque backing boxes.
  - *Origin:* v1.0 (`G9`).
  - *Automated test:* `test_captions_respect_safe_zones`.
- **H-04 — Cover 1:1 Center Crop (`y = 420..1500`):** Dedicated `is_cover=True` framing in `render_cover_hero`, dark vignette scrims (`_apply_cover_scrims`), valid `1080x1920` cover + `cover_grid_preview.png`, contrast `std > 12.0`.
  - *Origin:* v1.0 + reinforced in `ep11–ep15` (`G12`).
  - *Automated tests:* `test_all_registered_episodes_cover_and_script_hygiene`, `test_episode_sources_enforce_minimum_quality_standards`.

### De-Duplication, Honest End-Card & Semantic Color (`v2.0` Promoted from `MDA_11–MDA_15`)
- **H-05 — Zero Duplicate Floating Callouts (`callout: null`):** In all `ep11+` episodes that display the persistent telemetry bar + chapter plaque, set `callout: null` on every beat in `script.json` (one message per fact — never repeat telemetry/plaque info in a third floating box).
  - *Origin:* `G1` — **5/5 episodes** (`ep11` F05/Sprint 1, `ep12` F06, `ep13` F06, `ep14` F05, `ep15` F06).
  - *Automated test:* `test_ep11_plus_zero_duplicate_callouts_honest_cta_and_no_exploded_view_plaque`.
- **H-06 — Honest Non-Clickable End-Card & Zero Residual Telemetry HUD:** In all `ep11+` episodes, NEVER draw fake clickable `YES`/`NO` buttons (`draw_cta_buttons`) and NEVER leave the persistent telemetry speed bar on `verdict_cta_card`. Use `draw_comment_prompt_card(...)` positioned clear of BOLT's torso/legs. *(Legacy `draw_cta_buttons` remains allowed ONLY for already-shipped `ep01–ep10` to avoid breaking historical tests; see Changelog.)*
  - *Origin:* `G8/G3` — **5/5 episodes** (`ep11` R3/E6, `ep12` F05, `ep13` F03, `ep14` F03, `ep15` F04).
  - *Automated tests:* `test_ep11_plus_zero_duplicate_callouts_honest_cta_and_no_exploded_view_plaque`, `test_ep11_plus_verdict_cta_card_zero_residual_telemetry_hud`.
- **H-07 — Every 3D Force/Flow Arrow Requires an Anchored Label:** Whenever an episode calls `add_arrow_3d(...)`, every visible arrow MUST have an anchored 2D label (`draw_anchored_label` clamped inside `x = 48..852`, or anchored `_draw_tag`) explaining what force, flow, or motion the vector represents. Never leave unlabeled floating arrows.
  - *Origin:* `G2` — **5/5 episodes** (`ep11` F06, `ep12` F08, `ep13` F07, `ep14` F06, `ep15` F07).
  - *Automated tests:* `test_ep11_plus_zero_duplicate_callouts_honest_cta_and_no_exploded_view_plaque`, `test_v2_hud_invariants_cyan_progress_zero_track_and_anchored_label_safe_zone`.
- **H-08 — One Color, One Meaning (Cyan Progress & Neutral Numerics):** In `draw_telemetry_speed_bar`, step-progress segments (`1/4..4/4`) MUST ALWAYS render in `info` cyan `(45, 212, 255)` — NEVER inheriting `danger` red or `safe` green. Neutral numeric readings stay cyan; `danger` red and `safe` emerald are reserved strictly for failure/risk vs resolved/safe semantic states (`resolve_callout_accent` & `SEMANTIC_TOKENS`).
  - *Origin:* `G6` — **5/5 episodes** (`ep11` F05, `ep12` F09, `ep13` F08, `ep14` F07, `ep15` F08).
  - *Automated tests:* `test_semantic_callout_badge_coloring`, `test_sprint1_semantic_tokens_progress_and_end_card_lints`, `test_v2_hud_invariants_cyan_progress_zero_track_and_anchored_label_safe_zone`.

### Mechanical Explanations, Exploded Views & Numerical Honesty (`v2.0` Promoted from `MDA_11–MDA_15`)
- **H-09 — Exploded View Before Part-by-Part Close-Ups (NEVER Label "EXPLODED VIEW"):** Whenever an episode explains an internal mechanism, open the explanation with a clean **exploded view** (parts separated along a dashed centerline with leader-lined tags inside `x <= 852`) titled naturally (e.g., `"WHAT'S INSIDE?"` or the chapter question — **NEVER** write `"EXPLODED VIEW"` on screen), followed by **part-by-part animated close-ups** where the active sub-mechanism is highlighted/cutaway and shows real cause-and-effect motion (e.g., clutch balls popping out of detents, horn tear-seam flaps peeling open, dual-hull ballast flooding, hydraulic oil piston squeezing oil through orifices) while inactive parts are ghosted/dimmed.
  - *Origin:* `L2/G4` — **5/5 episodes** + explicit user directive (`ep11` v5 clutch & exploded drill, `ep12` F01/F02/F03/F10, `ep13` F02/F05, `ep14` F08, `ep15` F02/F05).
  - *Automated test:* `test_ep11_plus_zero_duplicate_callouts_honest_cta_and_no_exploded_view_plaque` (forbids `"EXPLODED VIEW"` string on screen) + mandatory Phase 1/3 visual rubric check `L2/G4`.
- **H-10 — Exact Numerical, Count & Scale Fidelity (`0.0` = Empty Track):**
  - Part counts spoken in narration or shown in HUD MUST match the exact 3D model count (`24` bolts = `24`, `41` steel plates = `41`).
  - Bars in `draw_comparison_bars` MUST share a consistent proportional scale (never draw a shorter bar for a larger magnitude), and `0` / `0%` / `0 WATTS` MUST pass `0.0` so the track renders **strictly empty** (never `0.02`).
  - Curved-path vehicles on `(R*sin(a), y, z0 + R*cos(a))` use `yaw = +a`; continuous trig motion only (never `1.0 if math.sin(...)` teleport flips); proper `°F`/`°` symbols (never `DEG F`).
  - *Origin:* `L1/L4/L5` — mandatory promotion (`ep11` F04/F12, `ep14` F02 inverted bar widths, `ep15` F01 `11` vs `41` plates & F03 `0.02` bar for `0 WATTS`).
  - *Automated tests:* `test_v2_hud_invariants_cyan_progress_zero_track_and_anchored_label_safe_zone`, `test_episode_sources_enforce_minimum_quality_standards`, `test_all_registered_episodes_cover_and_script_hygiene`.
- **H-11 — Keep-Out Panels & Gauges (`y >= 1020`, Delayed Reveal `>= 0.20`, Auto-Fit Dial):** Comparison bars, decibel/crash curve panels, and gauges MUST NOT cover the 3D hero mechanism or BOLT; reframe the 3D hero into the upper/middle frame and place charts in the lower keep-out band (`y >= 1020`, revealed at `beat_progress >= 0.20` for Q→A anticipation). Dial text in `draw_pressure_gauge` auto-fits strictly inside the circle behind the needle.
  - *Origin:* `G3` — **4/5 episodes** (`ep11` R5, `ep12` F07, `ep14` F02/F04, `ep15` F03).
  - *Automated tests:* `test_pressure_gauge_text_strictly_inside_dial`, `test_ui_primitives_respect_right_safe_zone`.
- **H-12 — BOLT (`UNIT-01`) Rig Integrity:**
  - Always pass `show_legs=False` to `add_crash_test_dummy(...)` when seated inside a car, submarine, capsule, or cockpit (zero legs poking through hulls/floors).
  - Standing BOLT boots rest flush on real geometry; never clone two BOLTs in one frame; never let BOLT clip into tunnel walls or frame edge `x=0`.
  - *Origin:* v1.0 + reinforced in `ep11` F09/R2, `ep12` F04, `ep13` F01, `ep14` F04 (`G11`).
  - *Automated test:* `test_bolt_seated_show_legs_false_and_camera_auto_sync`.
- **H-13 — Audio Mastering & Zero Silence Vacuums (`AAC 48 kHz stereo`, `-14.5 LUFS`, `<= -1.0 dBTP`):**
  - TTS via `gemini-3.8-flash-tts` (`v1beta`) with SHA-256 disk cache (`GEMINI_API_KEY` from `.env` only — NEVER hardcode or commit keys).
  - Continuous ambient bed + procedural SFX, 2-pass `ffmpeg loudnorm` to `-14.5 LUFS`, `LRA <= 4.0 LU`, `True Peak <= -1.0 dBTP` (apply `alimiter=limit=-1.6dB` when needed), `0` silence gaps.
  - *Origin:* v1.0 + reinforced in `ep11–ep15` (`A1`).
  - *Automated test:* `cts_factory.cli qa` (`qa/validator.py`).

---

## 3. Diretrizes (Aesthetic, Framing & Process Guidelines — No Automated Test)

1. **Studio Polish Without Raytracing (`ep11 v5`, `renderer3d.py`):** Use the optimized uint8 LUT `_polish_frame` (soft drop-shadow + AO halo, light S-curve, subtle unsharp, static grain) and 1/8-res floor light pool (`add_floor_grid`) — keeps render speed at `~5.0–5.5 fps` (`~7 min/episode`) while giving crisp studio contrast.
2. **Real Materials & Translucent Water (`ep14` F01, v1.0):** Use `texture="concrete"` / `"matte"` for concrete/asphalt/resin; `texture="painted_metal"` for vehicle shells; `add_coil_spring` for springs; open 180°/210° cutaways. For water/glass surfaces, NEVER use thick emissive cyan blocks that wash out the hero subject — use thin surface lines (`<= 0.03`) and subtle low-alpha translucent layers (`ep14` F01).
3. **Framing Balance Without Shrinking Hero (`ep11` F08/R1, `ep13` F01/F09):** Keep all key 3D extremities (propellers, drill chuck, walls, BOLT limbs) strictly inside `x = 40..1040` (and labels/UI inside `x <= 852`), while keeping the hero mechanism `>= 55%` of useful width and avoiding empty lower thirds by using vertical exploded stacks or close-up cutaways rather than zooming far away.
4. **Preventing Dynamic 2D Label Collisions (`ep11` v5 R4/R5, `ep13` R1):** When anchoring 2D tags to rotating 3D parts (springs, gears, pistons), lock tags to non-overlapping vertical/horizontal lanes so spinning parts never push one tag onto another, and keep vertical arrow tips + BOLT clear of lower captions (`y ≈ 1380..1440`) and top hooks (`y = 300..520`).
5. **Reproducible Independent Review Process (`ep11–ep15`):** Fix `REEL_GEMINI_MODEL=gemini-3.5-flash` across Phase 1 and Phase 3 reviews (wrapping with a timeout fallback to `--engine local` if the API stalls), always declare exact mode (`gemini` vs `local`) and `NÃO VERIFICADO` items (motion/audio on real phone), never overwrite previous `vN` exports, and generate a before/after contact sheet from the real `.mp4` files.

---

## 4. Mandatory QA Gate Before Approving Any Episode

Before marking any rendered episode final:

1. **Automated Standards & Test Suite:**
   ```bash
   PYTHONPATH=src:. uv run --offline --with pytest --with pillow --with numpy --with google-genai --with faster-whisper --with rapidocr --with onnxruntime --with imageio-ffmpeg pytest tests/test_config.py tests/test_visual_standards.py tests/test_publish.py -v
   ```
2. **Pre-Render Visual Preview:** Render key beats + `cover.png` and visually inspect before running full sequential MP4 renders (and NEVER run `pytest` concurrently with `cli package`).
3. **Technical QA + Independent `/reel-watch` (0 violations):**
   ```bash
   PYTHONPATH=src uv run --offline --with pillow --with numpy --with google-genai --with faster-whisper --with rapidocr --with onnxruntime --with imageio-ffmpeg \
     python -m cts_factory.cli qa --episode <slug>
   ```
   Run `/reel-watch` independently on the final `.mp4` (fixing `REEL_GEMINI_MODEL=gemini-3.5-flash` with `local` fallback) and attach raw outputs.
4. **Visual Frame & Cover Audit:** Inspect extracted frames, `cover.png`, and `cover_grid_preview.png` to verify zero spelling errors, zero clipping, zero safe-zone invasions, zero HUD/label collisions, and crisp Frame 0 readability.

---

## 5. Packaging, Publishing & 48-Hour Iteration Loop

- **YouTube Channel Banner (`2560x1440`, `< 6 MB`):** Desktop strip `2560x423` (`y = 508..931`), all-device mobile safe zone `1546x423` (`x = 507..2053, y = 508..931`).
- **Title:** `<= 50 characters`, strong hook first, 1 word in **UPPERCASE**, zero `#hashtags` in title.
- **Schedule & First-Minute Pinned Comment:** Schedule uploads ahead of time at a fixed daily hour and pin a 1-tap comment prompt at publish time.
- **48-Hour Loop:** Never delete/re-upload stalled Shorts. Track *Stayed to watch (`>= 75%`)*, *Average view duration (`~100%`)*, and exact drop-off second to iterate on the next episode.

---

## 6. Changelog

### `v2.0.0` (2026-11-30) — Consolidated from `MDA_11`–`MDA_15`
- **Restructured** playbook into explicit **Regras Duras** (each mapped to an automated test + origin episode/rationale) and **Diretrizes** (aesthetic/process preferences).
- **Promoted Hard Rules:**
  - `H-05` (`G1`, 5/5 eps): Zero duplicate floating `callout` boxes (`callout: null`) in `ep11+` scripts.
  - `H-06` (`G8/G3`, 5/5 eps): Honest non-clickable `draw_comment_prompt_card` + zero residual telemetry HUD on `verdict_cta_card` for `ep11+`.
  - `H-07` (`G2`, 5/5 eps): Every 3D arrow (`add_arrow_3d`) must have an anchored 2D label clamped inside `x <= 852`.
  - `H-08` (`G6`, 5/5 eps): Cyan-only telemetry step-progress segments and neutral numeric readings.
  - `H-09` (`L2/G4`, 5/5 eps + user directive): Mandatory exploded view (NEVER displaying `"EXPLODED VIEW"` text) followed by part-by-part animated close-ups for internal mechanisms.
  - `H-10` (`L1`, ep14–ep15): Exact 3D part counts, proportional bar scales, and exact empty track (`0.0`) for zero values.
  - `H-11` (`G3`, 4/5 eps): Lower keep-out band (`y >= 1020`, `beat_progress >= 0.20`) for comparison bars and curve/decibel panels.
- **Preserved / Scoped v1.0 Rules (no silent deletions):**
  - `draw_cta_buttons` (v1.0) is **retained** exclusively for legacy `ep01–ep10` (already published/verified) and **superseded** for `ep11+` by `draw_comment_prompt_card` (`H-06`) because `G8` reviews across all 5 episodes (`ep11–ep15`) confirmed non-clickable `YES`/`NO` pills mislead viewers on non-interactive video players.
- **Added Diretrizes:** Fast uint8 studio polish (`renderer3d.py`), translucent water line discipline (`ep14` F01), framing without shrinking hero (`ep11` R1), non-colliding dynamic label lanes (`ep11` R4/R5), and fixed-model independent `reel-watch` workflow.

### `v1.0.0` — Initial Production Playbook
- Established `ep01–ep10` minimum visual quality floor, safe zones, seated BOLT rule, mechanical fidelity baseline, audio `-14.5 LUFS` standard, and QA/publishing loop.
