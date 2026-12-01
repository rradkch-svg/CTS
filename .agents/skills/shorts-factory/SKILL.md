---
name: shorts-factory
version: 2.1.0
description: End-to-end production, 3D constitution, packaging, and QA pipeline for original 3D/2.5D animated Shorts/Reels/TikToks (65–80s, 9:16, 30fps) designed for high retention and monetization. Use whenever planning, scripting, rendering, auditing, or packaging a short-form animated video in this repository.
---

# Shorts Factory — Playbook de Produção & Qualidade (`v2.2.0`)

Playbook operacional do canal **FailSafe Lab (`@FAILSAFELAB`)** para produzir episódios originais 3D/2.5D (`1080×1920`, `9:16`, `30 fps`, `en-US`, `65–80 s`) para **YouTube Shorts**, **TikTok (>61 s Creator Rewards)** e **Instagram Reels** (ver também [`QUALITY_STANDARDS.md`](../../../QUALITY_STANDARDS.md)).

As regras estão estritamente divididas em:
- **Regras Duras (`H-01`–`H-14`):** piso obrigatório travado por testes automatizados em [`tests/test_visual_standards.py`](../../../tests/test_visual_standards.py), [`tests/test_config.py`](../../../tests/test_config.py) e [`qa/validator.py`](../../../src/cts_factory/qa/validator.py).
- **Diretrizes (`D-01`–`D-06`):** direção de arte, performance e processo de revisão sem gate automático por pixel.

---

## 1. Contrato de Pré-Produção (Antes de Codar ou Gerar Áudio)

1. **Identidade Única (defesa contra *Inauthentic Content*):** usar sempre o rig do **BOLT (`UNIT-01`)**, paleta, voz e tipografia de [`brand.json`](../../../brand.json) com roteiro original autônomo (nunca esperar votação para produzir o próximo episódio). *(v1.0 — `test_live_brand_json_is_valid`)*
2. **Duração Alvo:** **`65–80 s`** (piso rígido `>= 62 s` para monetização TikTok; ritmo ágil no Shorts/Reels). *(v1.0 — `qa/validator.py`)*
3. **Frame 0 (`0.0 s`) = Capa de Feed:** abrir direto no clímax mecânico 3D + hook de 2 tons no topo (`x = 215..865`, `y = 305..485`, livre do ícone `[▶]` da grade do Reels) + primeira frase falada em `t = 0.0 s` (zero fade-in, zero cena vazia). *(v1.0 — `test_top_hook_clears_instagram_reels_grid_play_badge`)*
4. **Zero "Like & Subscribe" no meio do vídeo:** nunca quebrar a retenção com pedido de inscrição; usar interações curtas entre narrador e BOLT ligadas ao mecanismo. *(v1.0)*
5. **CTA Final Cross-Platform (`ep11+`):** nos últimos ~2 s (BOLT acenando ao lado de `draw_diegetic_follow_sign` + `draw_comment_prompt_card`), nunca dizer *"Subscribe"* — encerrar com a fórmula canônica + pergunta de 1 palavra:
   > `"Follow FailSafe Lab before the next machine breaks — and comment YES or NO."` *(v2.1 — `test_live_deliverables_en_us_purity_cta_sync_and_reels_hygiene`)*

---

## 2. Regras Duras (Piso Obrigatório — Enforced by Automated Tests)

| ID | Regra | Rubrica / Origem | Teste Automatizado |
|---|---|---|---|
| **H-01** | **Zona Morta Direita (`x <= 855` / `< 870`):** toda barra de telemetria, placa de capítulo, barras comparativas, medidores, cartões de CTA/Follow e rótulos `draw_anchored_label` ficam estritamente dentro de `x <= 855`. | `G9` · v1.0 + `ep11–ep15` (5/5) | `test_ui_primitives_respect_right_safe_zone`, `test_new_telemetry_and_follow_primitives_respect_right_safe_zone`, `test_v2_hud_invariants_...` |
| **H-02** | **Hook & Piso Tipográfico Mobile:** hook em `x = 195..870, y >= 300`; barra de telemetria `>= 30 px`; placas de capítulo e `@FAILSAFELAB` `>= 40 px`. | `G5/G9` · v1.0 + `ep11` | `test_top_hook_clears_instagram_reels_grid_play_badge`, `test_sprint1_semantic_tokens_progress_and_end_card_lints` |
| **H-03** | **Legendas Inferiores (`y <= 1455`, `x <= 895`):** sincronizadas via `faster-whisper`, 2–4 palavras/bloco, contorno forte, espaçamento `>= 0.34 * font_size`, zero caixa opaca atrás. | `G9` · v1.0 | `test_captions_respect_safe_zones` |
| **H-04** | **Capa 1:1 (`y = 420..1500`):** `render_cover_hero(..., is_cover=True)` dedicado, `_apply_cover_scrims`, `cover.png` + `cover.jpg` + `cover_grid_preview.png` (`1080×1920`, `std > 12.0`). | `G12` · v1.0 + `ep11–ep15` | `test_all_registered_episodes_cover_and_script_hygiene`, `test_episode_sources_enforce_minimum_quality_standards` |
| **H-05** | **Zero Callout Duplicado (`ep11+`):** `callout: null` em todos os beats de `script.json` quando houver barra de telemetria + placa de capítulo (uma mensagem por fato). | `G1` · `ep11–ep15` (5/5) | `test_ep11_plus_zero_duplicate_callouts_honest_cta_and_no_exploded_view_plaque` |
| **H-06** | **End-Card Honesta & Zero HUD Residual (`ep11+`):** proibido `draw_cta_buttons` (botões falsos não clicáveis) e proibido chamar `draw_telemetry_speed_bar` na `verdict_cta_card`. Usar `draw_comment_prompt_card` fora do corpo do BOLT. *(Legado `ep01–ep10` preservado; ver Changelog.)* | `G8/G3` · `ep11–ep15` (5/5) | `test_ep11_plus_zero_duplicate_callouts_honest_cta_and_no_exploded_view_plaque`, `test_ep11_plus_verdict_cta_card_zero_residual_telemetry_hud` |
| **H-07** | **Toda Seta 3D Exige Rótulo Ancorado:** todo módulo que chama `add_arrow_3d(...)` deve ancorar rótulo via `draw_anchored_label` (`x = 48..852`) explicando a força/fluxo/movimento. | `G2` · `ep11–ep15` (5/5) | `test_ep11_plus_zero_duplicate_callouts_honest_cta_and_no_exploded_view_plaque`, `test_v2_hud_invariants_...` |
| **H-08** | **Uma Cor, Um Significado:** segmentos de progresso (`1/4..4/4`) e números neutros são **sempre ciano** (`SEMANTIC_TOKENS["info"]`), mesmo em beats `danger`. Vermelho = risco/falha; verde = seguro/resolvido. | `G6` · `ep11–ep15` (5/5) | `test_semantic_callout_badge_coloring`, `test_v2_hud_invariants_cyan_progress_zero_track_and_anchored_label_safe_zone` |
| **H-09** | **Vista Explodida → Close-Up Animado (NUNCA escrever `"EXPLODED VIEW"`):** abrir explicações de mecanismos internos com vista explodida (eixo tracejado + tags ancoradas, placa natural tipo `"WHAT'S INSIDE?"`), seguida de close-ups em corte animado parte por parte mostrando causa e efeito real (peça ativa em destaque, demais esmaecidas). | `L2/G4` · `ep11–ep15` (5/5) + diretriz direta do usuário | `test_ep11_plus_zero_duplicate_callouts_honest_cta_and_no_exploded_view_plaque` (bloqueia `"EXPLODED VIEW"`) + rubrica `L2/G4` |
| **H-10** | **Fidelidade Numérica, Contagem & Escala (`0.0` = Trilha Vazia):** contagem 3D igual à narração (`41` chapas = `41` no 3D); barras comparativas proporcionais na mesma escala; `0` / `0%` / `0 WATTS` passa `0.0` (trilha estritamente vazia); curvas com `yaw = +a`; movimento trig contínuo (sem flip `1.0 if sin >= 0`); símbolos reais `°F`/`°`. | `L1/L4/L5` · `ep11, ep14, ep15` (promoção obrigatória) | `test_v2_hud_invariants_cyan_progress_zero_track_and_anchored_label_safe_zone`, `test_episode_sources_enforce_minimum_quality_standards`, `test_all_registered_episodes_cover_and_script_hygiene` |
| **H-11** | **Keep-Out de Painéis & Gauges (`y >= 1020`, Atraso `>= 0.20`):** barras comparativas, gráficos e medidores nunca cobrem o sujeito 3D nem o BOLT; reenquadrar o 3D acima e revelar com atraso Q→A (`beat_progress >= 0.20`); texto do dial auto-ajustado dentro do círculo. | `G3` · `ep11, ep12, ep14, ep15` (4/5) | `test_pressure_gauge_text_strictly_inside_dial`, `test_ui_primitives_respect_right_safe_zone` |
| **H-12** | **Constituição Física do BOLT (`UNIT-01`):** **(a) Cortes abertos / interiores visíveis:** **NUNCA** usar `show_legs=False` (faz o BOLT parecer amputado/flutuando). Para motorista sentado em corte lateral aberto, usar `pose="drive_car" \| "drive_car_relief" \| "drive_car_shock"` com **`show_legs=True`** (pernas dobradas apoiadas nos pedais) e cabeça alinhada ao encosto/airbag. Para câmara aberta (ex.: casco de pressão), modelar piso/deck real e BOLT de pé (`show_legs=True`). **(b) `show_legs=False` SOMENTE** quando uma escotilha/parede opaca esconde fisicamente a metade inferior do corpo. Zero clonagem de BOLT no mesmo quadro. | `G11` · v1.0 + **`ep12 v3` & `ep13 v3`** | `test_bolt_seated_show_legs_false_and_camera_auto_sync`, `test_bolt_drive_car_poses_include_bent_legs_and_stay_above_floor` |
| **H-13** | **Constituição Física do Objeto-Herói (Zero "Carro Sem Carro"):** o objeto principal deve possuir seus elementos estruturais icônicos antes dos detalhes internos: carros têm carroceria pintada, rodas/pneus/aros, teto/colunas/para-brisa translúcido, capô/farol, traseira/lanterna e pedais; esferas montadas por chapas mantêm proporção `1:1` (nunca ovo vertical); canopies/peças explodidas têm forma aerodinâmica real com guia de encaixe (nunca esferas soltas abstratas). | `G4/L2` · **`ep12–ep15 v3`** | Gate obrigatório de **Pre-Render Preview Audit** (`preview_ep.py`) + rubrica `G4/L2` |
| **H-14** | **Áudio Masterizado & Limiter Seguro (`-14.5 LUFS`, `<= -1.0 dBTP`):** TTS `gemini-3.8-flash-tts` com cache SHA-256 (chaves só em `.env`, nunca no Git), cama ambiente contínua, 2-pass `loudnorm` para `-14.5 LUFS` (`LRA <= 4.0 LU`, `0` lacunas de silêncio). Ao limitar True Peak com `ffmpeg`, passar **sempre** `alimiter=limit=-1.6dB:level=disabled:attack=5:release=50` (sem `level=disabled` o filtro dá auto-boost e estoura `-13 LUFS / +0.3 dBTP`). | `A1` · v1.0 + `ep11 v6` + `ep12–ep15 v3` | `cts_factory.cli qa` (`qa/validator.py`) |

---

## 3. Diretrizes (Direção de Arte, Performance & Revisão — Sem Teste Automatizado)

1. **D-01 — Polimento de Estúdio Sem Raytracing & Rack Focus Rápido (`renderer3d.py`):** manter `_polish_frame` uint8 SIMD, shading escalar (`_shade_color_bgr_xyz`), `add_cylinder` em lote com *backface culling*, e pirâmide óptica de 4 estágios (`_apply_rack_focus_dof` half/quarter-res) → qualidade cinema com Rack Focus real sem ultrapassar ~7–8 min/episódio. **Nunca** usar `multiprocessing` com `fork()` depois de `cv2` inicializar threads (causa deadlock no OpenCV/OpenMP — manter `renderer.py` single-process).
2. **D-02 — Materiais Reais & Primitivas Industriais (`ep14+`):** `texture="concrete"`/`"matte"` para concreto/asfalto; `texture="painted_metal"` para carrocerias; `texture="cast_iron"` / `"rubber_tread"` para tambores/pneus/carcaças; `add_coil_spring` (14 passos/volta), `add_torus`, `add_tube_3d`, `add_bolt_ring`, `add_volumetric_mist` e `add_spark_burst`; cortes abertos 180°/210°. Em superfícies de água/vidro, **nunca** usar faixas emissivas grossas que apaguem o objeto principal — usar linha fina (`<= 0.03`) + volume translúcido suave (`alpha <= 0.55`).
3. **D-03 — Enquadramento Sem Encolher o Herói & Gauges Legíveis no Celular (`ep16+`):** extremidades 3D dentro de `x = 40..1040` (UI/labels em `x <= 852`), mantendo o mecanismo principal com `>= 55%` da largura útil. Sempre que um gauge circular (`draw_pressure_gauge`) aparecer, usar **`radius >= 124` (`~250–272 px` de diâmetro)** para leitura confortável na tela do celular, sem cobrir o herói 3D.
4. **D-04 — Faixas Fixas para Labels Dinâmicos & Zero Pílulas Supérfluas:** ao rotular peças 3D que giram ou se movem, travar as placas em faixas Y/X separadas; manter setas e BOLT acima das legendas (`y <= 1340`) e abaixo do hook (`y >= 490`). **Não adicionar pílula superior de foco (`RACK FOCUS / FOCUS LOCK`)** por padrão — só usar HUD extra quando narrativamente indispensável.
5. **D-05 — Honestidade de Evidência & Revisão Independente (`ep11–ep15`):** marcar afirmações como `MEDIDO` (saída anexada), `CONTA`, `VISTO` ou `NÃO VERIFICADO` (movimento/áudio em celular real). Rodar `/reel-watch` com `timeout 130 env REEL_GEMINI_MODEL=gemini-3.5-flash ... || --engine local --max-frames 12 --llm off`, declarar sempre o modo usado (`gemini` vs `local`) e nunca afirmar "impecável".
6. **D-06 — Preservação de Versões & Contact Sheet:** nunca sobrescrever versões anteriores (`_v1`, `_v2`, ... permanecem preservadas) e gerar contact sheet antes/depois a partir dos `.mp4` reais.
7. **D-07 — Rack Focus Cinema + Câmera Acompanhando o Foco + BOLT Fluido sem Colisão (`ep16+`):**
   - **Rack Focus Suave:** usar [`smootherstep`](../../../src/cts_factory/engine/renderer3d.py) / [`rack_focus_depth`](../../../src/cts_factory/engine/renderer3d.py) (`1.0–1.25 s`) com `dof_strength ≈ 0.90–0.98`, `dof_range ≈ 1.12–1.30`, `dof_bokeh_boost ≈ 0.38–0.44`, `vignette ≈ 0.20–0.24`, `depth_haze ≈ 0.12–0.15` nos planos com profundidade real (gancho, vista explodida 3-planos e clímax de causa→efeito).
   - **Lei da Câmera Acompanhando o Objeto Analisado (Zero Oclusão):** sempre que o foco migrar de uma peça `A` para uma peça `B`, a câmera deve **deslizar/orbitar NA MESMA DIREÇÃO de `B`** (empurrando `A` para o *bokeh* periférico) — **nunca** orbitar no sentido contrário colocando `A` na frente de `B`.
   - **BOLT v3 Fluido & Zero Atravessamento:** usar poses expressivas (`inspect_lean`, `startle_recoil`, etc.) com transição em camadas (`pose_to` + `pose_blend`), respiração/joelhos apoiados e rastreamento de olhar (`look_yaw`, `look_pitch`), garantindo **folga 3D real (`>= 0.25` unid.)** entre o corpo do BOLT e mangueiras/ferramentas/peças próximas.

---

## 4. Fluxo Padrão de Produção & Gate de QA (Ordem Obrigatória)

1. **Preview Visual Pré-Render (Obrigatório — ~15 s):** gerar folha de preview de todos os beats (`preview_ep.py`) + `cover.png` e inspecionar visualmente **constituição do objeto (`H-13`), constituição/pernas do BOLT (`H-12`), zero colisões 3D, direção da câmera no Rack Focus (`D-07`), tamanho legível de gauges (`D-03`) e safe zones** antes de gastar CPU no render final.
2. **Render Sequencial + Package + Limiter (1 episódio por comando para folga de timeout):**
   ```bash
   # 1) Render (sozinho, ~7 min)
   PYTHONPATH=src uv run --offline --with pillow --with numpy --with opencv-python-headless --with google-genai --with faster-whisper --with rapidocr --with onnxruntime --with imageio-ffmpeg \
     python -m cts_factory.cli render --episode <slug> --final

   # 2) Package (NUNCA rodar pytest em paralelo com package!)
   PYTHONPATH=src uv run --offline --with pillow --with numpy --with opencv-python-headless --with google-genai --with faster-whisper --with rapidocr --with onnxruntime --with imageio-ffmpeg \
     python -m cts_factory.cli package --episode <slug>

   # 3) True-Peak Limiter seguro (OBRIGATÓRIO level=disabled!)
   ffmpeg -y -i episodios/<slug>/<slug>.mp4 -i episodios/<slug>/audio_master.wav -map 0:v:0 -map 1:a:0 -c:v copy \
     -af "alimiter=limit=-1.6dB:level=disabled:attack=5:release=50" \
     -c:a aac -b:a 192k -ar 48000 -ac 2 -shortest -movflags +faststart episodios/<slug>/<slug>_lim.mp4 && \
     mv episodios/<slug>/<slug>_lim.mp4 episodios/<slug>/<slug>.mp4
   ```
3. **QA Técnico + Suíte Automatizada (`0` violações, 100% testes verdes):**
   ```bash
   PYTHONPATH=src uv run --offline --with pillow --with numpy --with opencv-python-headless --with google-genai --with faster-whisper --with rapidocr --with onnxruntime --with imageio-ffmpeg \
     python -m cts_factory.cli qa --episode <slug>

   PYTHONPATH=src:. uv run --offline --with pytest --with pillow --with numpy --with opencv-python-headless --with google-genai --with faster-whisper --with rapidocr --with onnxruntime --with imageio-ffmpeg \
     pytest tests/test_config.py tests/test_visual_standards.py tests/test_publish.py -v
   ```
4. **Auditoria Visual Final:** rodar `/reel-watch` independente no `.mp4` final, gerar contact sheet antes/depois (em iterações) e inspecionar `cover.png` + `cover_grid_preview.png`.
5. **Higiene Git:** nunca `git add -A`, nunca commitar `.env`, `reels/` ou chaves de API; validar secret guard antes de todo commit.

---

## 5. Empacotamento, Publicação (2×/dia) & Loop de 48h

- **Cadência em Produção (`.github/workflows/auto-publish.yml`):** **2×/dia** às **14:17 BRT** (`17 17 * * *` UTC) e **19:17 BRT** (`17 22 * * *` UTC) — respeitando o teto diário do Buffer para YouTube (`2 posts/dia`).
- **Título YouTube Shorts:** `<= 50 caracteres`, gancho forte no início, exatamente **1 palavra em `UPPERCASE`**, zero `#hashtags`.
- **Banner do Canal (`2560×1440`, `< 6 MB`):** faixa desktop `2560×423` (`y = 508..931`), zona segura mobile `1546×423` (`x = 507..2053, y = 508..931`).
- **Loop de 48h:** nunca apagar/re-subir Shorts estagnados; acompanhar *Stayed to watch (`>= 75%`)*, *AVD (`~100%`)* e segundo exato de queda para iterar no próximo episódio.

---

## 6. Changelog

### `v2.2.0` (2026-12-01) — Cinema Rack Focus, Câmera Coordenada, Gauges Mobile & BOLT v3 (`ep16+`)
- **Adicionada `D-07` (Rack Focus + Câmera Alinhada + BOLT v3):** padroniza Rack Focus real de 4 estágios (`smootherstep`/`rack_focus_depth`), câmera orbitando/deslizando **na mesma direção** do objeto em foco (zero oclusão), BOLT fluido com respiração/balanço/transição em camadas (`inspect_lean` → `startle_recoil`) e folga espacial 3D anti-colisão (`>= 0.25`).
- **Atualizada `D-03` e `D-04`:** gauges circulares de leitura mobile com **`radius >= 124` (`~250–272 px`)** e proibição de pílulas supérfluas de foco na HUD.
- **Otimização `D-01`:** shading escalar, `add_cylinder` em lote com *backface culling* e pirâmide DoF half/quarter-res mantendo qualidade idêntica com render muito mais rápido. Coberto por `test_rack_focus_depth_of_field_and_industrial_primitives` e `test_bolt_fluid_pose_blending_and_smootherstep_rack_focus`.

### `v2.1.0` (2026-11-30) — Refatoração Pós-Auditoria de Constituição (`ep12`–`ep15 v3`)
- **Refatorada `H-12` (Constituição do BOLT):** a regra v1.0/v2.0 que mandava usar `show_legs=False` em qualquer cena de carro/submarino foi **corrigida e escopada** com base nas revisões reais de `ep12 v2` e `ep13 v2` (onde o BOLT parecia amputado/flutuando em cortes abertos). Agora `show_legs=False` é restrito exclusivamente a escotilhas/cabines **opacas fechadas**; em cortes abertos é obrigatório usar `show_legs=True` (com novas poses `drive_car*` de pernas dobradas apoiadas nos pedais ou em pé sobre deck metálico real). Coberto pelo novo teste `test_bolt_drive_car_poses_include_bent_legs_and_stay_above_floor`.
- **Adicionada `H-13` (Constituição Física do Objeto-Herói):** exige peças estruturais icônicas reais (ex.: sedã completo com rodas/teto/para-brisa/faróis/pedais no `ep12 v3`; esfera `1:1` nas 41 chapas no `ep15 v3`; canopy aerodinâmico integrado e ave esculpida no `ep14 v3`).
- **Endurecida `H-14` (Limiter Seguro):** documentada flag obrigatória `level=disabled` no `alimiter` do `ffmpeg` (sem ela ocorre auto-boost quebrando `-14.5 LUFS / <= -1.0 dBTP`, observado em `ep11 v6`).
- **Adicionada nota de estabilidade em `D-01`:** proibido `fork()` após inicialização do OpenCV (evita deadlock OpenMP observado em `ep13 v3`).
- **Consolidada estrutura tabular** em Regras Duras (`H-01`–`H-14`) + Diretrizes (`D-01`–`D-06`) + cadência real de produção `2×/dia` (14:17 / 19:17 BRT).

### `v2.0.0` (2026-11-30) — Consolidação de `MDA_11`–`MDA_15`
- Promoveu `H-05` (`callout: null`), `H-06` (`draw_comment_prompt_card` + zero HUD residual em `ep11+`; `draw_cta_buttons` mantido apenas para o legado `ep01–ep10` por conta de `G8` 5/5), `H-07` (`draw_anchored_label` em setas 3D), `H-08` (progresso sempre ciano), `H-09` (vista explodida sem rótulo `"EXPLODED VIEW"` + close-ups animados), `H-10` (contagens exatas + `0.0` vazio) e `H-11` (keep-out `y >= 1020`, `>= 0.20`).

### `v1.0.0` — Playbook Inicial (`ep01`–`ep10`)
- Definiu piso mínimo visual, safe zones, fidelidade mecânica base, áudio `-14.5 LUFS` e loop de QA/publicação.
