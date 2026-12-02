---
name: shorts-factory
version: 2.4.0
description: End-to-end production, 3D constitution, packaging, YouTube Search SEO, and QA pipeline for original 3D/2.5D animated Shorts/Reels/TikToks (65–80s, 9:16, 30fps) designed for high retention and monetization. Use whenever planning, scripting, rendering, auditing, or packaging a short-form animated video in this repository.
---

# Shorts Factory — Playbook de Produção & Qualidade (`v2.4.0`)

Playbook operacional do canal **FailSafe Lab (`@FAILSAFELAB`)** — estruturado para ser facilmente replicável em novos canais (ver Seção 6) — para produzir episódios originais 3D/2.5D (`1080×1920`, `9:16`, `30 fps`, `en-US`, `65–80 s`) para **YouTube Shorts**, **TikTok (>61 s Creator Rewards)** e **Instagram Reels** (ver também [`QUALITY_STANDARDS.md`](../../../QUALITY_STANDARDS.md)).

As regras estão estritamente divididas em:
- **Regras Duras (`H-01`–`H-14`):** piso obrigatório travado por testes automatizados em [`tests/test_visual_standards.py`](../../../tests/test_visual_standards.py), [`tests/test_config.py`](../../../tests/test_config.py) e [`qa/validator.py`](../../../src/cts_factory/qa/validator.py).
- **Diretrizes (`D-01`–`D-08`):** direção de arte, performance, Rack Focus cinema, nitidez de Frame 0, SEO YouTube Search e processo de revisão sem gate automático por pixel.

---

## 1. Contrato de Pré-Produção (Antes de Codar ou Gerar Áudio)

1. **Identidade Única (defesa contra *Inauthentic Content*):** usar sempre o rig do mascote/apresentador (**BOLT `UNIT-01`** neste canal), paleta, voz e tipografia de [`brand.json`](../../../brand.json) com roteiro original autônomo (nunca esperar votação para produzir o próximo episódio). *(v1.0 — `test_live_brand_json_is_valid`)*
2. **Duração Alvo & Contrato de Roteiro:** **`65–80 s`** (piso rígido `>= 62 s` para monetização TikTok; ritmo ágil no Shorts/Reels). Em roteiros de 10 beats (`~1.06x`), mirar **`195–208` palavras faladas** (estritamente dentro de `[155, 215]`) e progressão **estritamente monotônica** de `act` em `('hook', 'mechanism', 'escalation', 'climax', 'cta')` — nunca usar `'resolution'`. *(v2.3 — `validate_script`, `qa/validator.py`)*
3. **Frame 0 (`0.0 s`) = Capa de Feed + Nitidez de Prateleira:** abrir direto no clímax mecânico 3D + hook de 2 tons no topo (`x = 215..865`, `y = 305..485`, livre do ícone `[▶]` da grade do Reels) + primeira frase falada em `t = 0.0 s` (zero fade-in, zero cena vazia). Para **`ep22+`** sob Rack Focus, manter o sujeito principal **nítido em `t = 0.0 s` (`dof_strength <= 0.45`)** e acelerar suavemente o *bokeh* a partir de `t >= 0.15 s` para garantir miniatura afiada quando o Buffer/YouTube escolher o Frame 0. *(v1.0/v2.4 — `test_top_hook_clears_instagram_reels_grid_play_badge`, `qa/validator.py`)*
4. **Briefing de Busca (`en-US` YouTube Search SEO) & Continuidade Título → Frame 0 → 3 s:** antes de fechar `script.json`, validar a busca natural em inglês do mecanismo e preencher em `publish_meta`:
   - `youtube_title`: `<= 50` chars, exatamente `1` palavra em `UPPERCASE`, `0` `#`, com sujeito + verbo/tensão **front-loaded nas primeiras 4 palavras (`<= 35` chars)** sem prefixos vagos (`"The Hidden..."`, `"The Genius..."`).
   - `youtube_description`: **1–2 frases naturais em inglês (`120–320` chars, máx `450`, `0` `#`)** integrando os termos técnicos pesquisados — **NUNCA** colar listas cruas de palavras-chave separadas por vírgula (violação da política oficial de Spam do YouTube, bloqueada por [`seo.py`](../../../src/cts_factory/seo.py)).
   - `youtube_tags`: **8–10 frases multi-palavra em `en-US`** (incluindo variantes/erros comuns de grafia, dentro do teto oficial de `500` chars com `+2` por tag com espaço). *(v2.4 — `cts_factory/seo.py`)*
5. **Zero "Like & Subscribe" no meio do vídeo:** nunca quebrar a retenção com pedido de inscrição; usar interações curtas entre narrador e mascote ligadas ao mecanismo. *(v1.0)*
6. **CTA Final Cross-Platform (`ep11+`):** nos últimos ~2 s (mascote acenando ao lado de `draw_diegetic_follow_sign` + `draw_comment_prompt_card`), nunca dizer *"Subscribe"* — encerrar com a fórmula canônica + pergunta de 1 palavra (e manter a pergunta do card `<= 27 caracteres` para margem interna limpa):
   > `"Follow FailSafe Lab before the next machine breaks — and comment YES or NO."` *(v2.1/v2.3 — `test_live_deliverables_en_us_purity_cta_sync_and_reels_hygiene`)*

---

## 2. Regras Duras (Piso Obrigatório — Enforced by Automated Tests)

| ID | Regra | Rubrica / Origem | Teste Automatizado |
|---|---|---|---|
| **H-01** | **Zona Morta Direita (`x <= 855` / `< 870`):** toda barra de telemetria, placa de capítulo, barras comparativas, medidores, cartões de CTA/Follow e rótulos `draw_anchored_label` ficam estritamente dentro de `x <= 855`. | `G9` · v1.0 + `ep11–ep21` | `test_ui_primitives_respect_right_safe_zone`, `test_new_telemetry_and_follow_primitives_respect_right_safe_zone`, `test_v2_hud_invariants_...` |
| **H-02** | **Hook & Piso Tipográfico Mobile:** hook em `x = 195..870, y >= 300`; barra de telemetria `>= 30 px`; placas de capítulo e `@HANDLE` `>= 40 px`. | `G5/G9` · v1.0 + `ep11` | `test_top_hook_clears_instagram_reels_grid_play_badge`, `test_sprint1_semantic_tokens_progress_and_end_card_lints` |
| **H-03** | **Legendas Inferiores (`y = 1380..1455`, `x <= 895`):** sincronizadas via `faster-whisper`, 2–4 palavras/bloco, contorno forte, espaçamento `>= 0.34 * font_size`, zero caixa opaca atrás (nunca pílula vermelha opaca). | `G9` · v1.0 | `test_captions_respect_safe_zones` |
| **H-04** | **Capa 1:1 (`y = 420..1500`):** `render_cover_hero(..., is_cover=True)` dedicado, `_apply_cover_scrims`, `cover.png` + `cover.jpg` + `cover_grid_preview.png` (`1080×1920`, `std > 12.0`). | `G12` · v1.0 + `ep11–ep21` | `test_all_registered_episodes_cover_and_script_hygiene`, `test_episode_sources_enforce_minimum_quality_standards` |
| **H-05** | **Zero Callout Duplicado (`ep11+`):** `callout: null` em todos os beats de `script.json` quando houver barra de telemetria + placa de capítulo (uma mensagem por fato). | `G1` · `ep11–ep21` | `test_ep11_plus_zero_duplicate_callouts_honest_cta_and_no_exploded_view_plaque` |
| **H-06** | **End-Card Honesta & Zero HUD Residual (`ep11+`):** proibido `draw_cta_buttons` (botões falsos não clicáveis) e proibido chamar `draw_telemetry_speed_bar` na `verdict_cta_card`. Usar `draw_comment_prompt_card` fora do corpo do mascote. *(Legado `ep01–ep10` preservado; ver Changelog.)* | `G8/G3` · `ep11–ep21` | `test_ep11_plus_zero_duplicate_callouts_honest_cta_and_no_exploded_view_plaque`, `test_ep11_plus_verdict_cta_card_zero_residual_telemetry_hud` |
| **H-07** | **Toda Seta 3D Exige Rótulo Ancorado:** todo módulo que chama `add_arrow_3d(...)` deve ancorar rótulo via `draw_anchored_label` (`x = 48..852`) explicando a força/fluxo/movimento. | `G2` · `ep11–ep21` | `test_ep11_plus_zero_duplicate_callouts_honest_cta_and_no_exploded_view_plaque`, `test_v2_hud_invariants_...` |
| **H-08** | **Uma Cor, Um Significado:** segmentos de progresso (`1/4..4/4`) e números neutros são **sempre ciano** (`SEMANTIC_TOKENS["info"]`), mesmo em beats `danger`. Vermelho = risco/falha; verde = seguro/resolvido. | `G6` · `ep11–ep21` | `test_semantic_callout_badge_coloring`, `test_v2_hud_invariants_cyan_progress_zero_track_and_anchored_label_safe_zone` |
| **H-09** | **Vista Explodida → Close-Up Animado (NUNCA escrever `"EXPLODED VIEW"`):** abrir explicações de mecanismos internos com vista explodida (eixo tracejado + tags ancoradas, placa natural tipo `"WHAT'S INSIDE?"`), seguida de close-ups em corte animado parte por parte mostrando causa e efeito real (peça ativa em destaque, demais esmaecidas). | `L2/G4` · `ep11–ep21` + diretriz direta do usuário | `test_ep11_plus_zero_duplicate_callouts_honest_cta_and_no_exploded_view_plaque` (bloqueia `"EXPLODED VIEW"`) + rubrica `L2/G4` |
| **H-10** | **Fidelidade Numérica, Contagem & Escala (`0.0` = Trilha Vazia):** contagem 3D igual à narração (`41` chapas = `41` no 3D); barras comparativas proporcionais na mesma escala; `0` / `0%` / `0 WATTS` passa `0.0` (trilha estritamente vazia); curvas com `yaw = +a`; movimento trig contínuo (sem flip `1.0 if sin >= 0`); símbolos reais `°F`/`°`. | `L1/L4/L5` · `ep11–ep21` | `test_v2_hud_invariants_cyan_progress_zero_track_and_anchored_label_safe_zone`, `test_episode_sources_enforce_minimum_quality_standards`, `test_all_registered_episodes_cover_and_script_hygiene` |
| **H-11** | **Keep-Out de Painéis & Gauges (`y = 1020..1350`, Atraso `>= 0.20`):** barras comparativas, gráficos e medidores nunca cobrem o sujeito 3D, o mascote nem as legendas (`y >= 1380`). Gauges grandes (`r=130`) ficam com **`cy <= 1215`** (`y = 1085..1345`); reenquadrar o 3D nos 2/3 superiores e revelar barras com atraso Q→A (`beat_progress >= 0.20`). | `G3` · `ep11–ep21` | `test_pressure_gauge_text_strictly_inside_dial`, `test_ui_primitives_respect_right_safe_zone` |
| **H-12** | **Constituição Física do Mascote (`BOLT UNIT-01`):** **(a) Cortes abertos / interiores visíveis:** **NUNCA** usar `show_legs=False` (faz o personagem parecer amputado/flutuando). Para sentado em corte lateral aberto, usar `pose="drive_car" \| "drive_car_relief" \| "drive_car_shock"` com **`show_legs=True`** (pernas dobradas apoiadas). Para câmara/convés aberto, modelar piso real e personagem de pé (`show_legs=True`). **(b) `show_legs=False` SOMENTE** quando uma escotilha/parede opaca esconde fisicamente a metade inferior do corpo. Zero clonagem no mesmo quadro. | `G11` · v1.0 + `ep12–ep21` | `test_bolt_seated_show_legs_false_and_camera_auto_sync`, `test_bolt_drive_car_poses_include_bent_legs_and_stay_above_floor` |
| **H-13** | **Constituição Física do Objeto-Herói (Zero "Carro Sem Carro"):** o objeto principal deve possuir seus elementos estruturais icônicos antes dos detalhes internos (carroceria/rodas/teto/para-brisa em carros; asa + pilone em turbinas; casco + ponte + contêineres em navios; carcaça + alavanca em câmbios; esferas em proporção `1:1`). | `G4/L2` · `ep12–ep21` | Gate obrigatório de **Pre-Render Visual Audit** (`scripts/preview_episode.py`) + rubrica `G4/L2` |
| **H-14** | **Áudio Masterizado & Limiter Seguro (`-14.5 LUFS`, `<= -1.0 dBTP`):** TTS `gemini-3.8-flash-tts` com cache SHA-256 (chaves só em `.env`, nunca no Git), cama ambiente contínua, 2-pass `loudnorm` para `-14.5 LUFS` (`LRA <= 4.0 LU`, `0` lacunas de silêncio). Ao limitar True Peak com `ffmpeg`, passar **sempre** `alimiter=limit=-1.6dB:level=disabled:attack=5:release=50` (sem `level=disabled` o filtro dá auto-boost e estoura `-13 LUFS / +0.3 dBTP`). **Nunca anexar música comercial mutada a 0%** (corta em 50% o Creator Pool de Shorts). | `A1` · v1.0 + `ep11–ep21` | `cts_factory.cli qa` (`qa/validator.py`) |

---

## 3. Diretrizes (Direção de Arte, Performance, SEO & Revisão — Sem Teste Automatizado)

1. **D-01 — Polimento Cinema & Rack Focus Rápido (`renderer3d.py` + Disciplina de CPU):** manter `_polish_frame` uint8 SIMD, shading escalar (`_shade_color_bgr_xyz`), `add_cylinder` em lote com *backface culling*, pirâmide óptica de 4 estágios com **pesos Hermite em 1/4 de resolução** (`_apply_rack_focus_dof`) e descarte de *warp* de textura em microfacetas (`< 32 px` ou `< 600 px²`) → **`4.1–4.8 fps`** (~`7 min`/episódio). **Nunca** rodar renders finais em paralelo com Whisper/OCR/outros renders numa VM de 2 vCPUs (estoura timeout de 10 min) e **nunca** usar `multiprocessing` com `fork()` depois de `cv2`.
2. **D-02 — Materiais Reais & Primitivas Industriais (`ep14+`):** `texture="concrete"`/`"matte"` para concreto/asfalto; `texture="painted_metal"` para carrocerias planas; `texture="cast_iron"` / `"rubber_tread"` para tambores/pneus/carcaças (em cilindros curvos lisos de >=20 segmentos, preferir shading especular limpo sem *warp* por faceta); `add_coil_spring` (14 passos/volta), `add_torus`, `add_tube_3d`, `add_bolt_ring`, `add_volumetric_mist` e `add_spark_burst`; cortes abertos 180°/210°. Em superfícies de água/vidro, **nunca** usar faixas emissivas grossas que apaguem o objeto principal — usar linha fina (`<= 0.03`) + volume translúcido suave (`alpha <= 0.55`).
3. **D-03 — Enquadramento Sem Encolher o Herói & Gauges Legíveis no Celular (`ep16+`):** extremidades 3D dentro de `x = 40..1040` (UI/labels em `x <= 852`), mantendo o mecanismo principal com `>= 55%` da largura útil. Sempre que um gauge circular (`draw_pressure_gauge`) aparecer, usar **`radius >= 128` (`r = 130` → `260 px` de diâmetro)** com **`cy <= 1215`** para leitura confortável no celular e zero colisão com legendas (`y >= 1380`).
4. **D-04 — Faixas Fixas para Labels Dinâmicos & Zero Pílulas Supérfluas:** ao rotular peças 3D que giram ou se movem, travar as placas em faixas Y/X separadas; manter setas e mascote acima das legendas (`y <= 1340`) e abaixo do hook (`y >= 490`). **Não adicionar pílula superior de foco (`RACK FOCUS / FOCUS LOCK`)** por padrão — só usar HUD extra quando narrativamente indispensável.
5. **D-05 — Honestidade de Evidência & Revisão Independente (`ep11+`):** marcar afirmações como `MEDIDO` (saída anexada), `CONTA`, `VISTO` ou `NÃO VERIFICADO` (movimento/áudio em celular real). Rodar `/reel-watch` com `timeout 130 env REEL_GEMINI_MODEL=gemini-3.5-flash ... || --engine local --max-frames 8 --llm off`, declarar sempre o modo usado (`gemini` vs `local`) e nunca afirmar "impecável".
6. **D-06 — Preservação de Versões & Contact Sheet:** nunca sobrescrever versões anteriores (`_v1`, `_v2`, ...) em iterações e gerar contact sheet a partir dos `.mp4` reais.
7. **D-07 — Rack Focus Cinema + Câmera Acompanhando o Foco + Mascote Fluido sem Colisão (`ep16+`):**
   - **Rack Focus Suave:** usar [`smootherstep`](../../../src/cts_factory/engine/renderer3d.py) / [`rack_focus_depth`](../../../src/cts_factory/engine/renderer3d.py) (`1.0–1.25 s`) com `dof_strength ≈ 0.90–0.96`, `dof_range ≈ 1.12–1.30`, `dof_bokeh_boost ≈ 0.38–0.44`, `vignette ≈ 0.20–0.24`, `depth_haze ≈ 0.12–0.15` nos planos com profundidade real (gancho, vista explodida 3-planos e clímax de causa→efeito). Em **`ep22+`**, iniciar Beat 1 (`t = 0.0 s`) com o herói nítido (`dof_strength <= 0.45`) e abrir o *bokeh* suavemente após `0.15 s` para proteger o CTR da miniatura automática.
   - **Lei da Câmera Acompanhando o Objeto Analisado (Zero Oclusão):** sempre que o foco migrar de uma peça `A` para uma peça `B`, a câmera deve **deslizar/orbitar NA MESMA DIREÇÃO de `B`** (empurrando `A` para o *bokeh* periférico) — **nunca** orbitar no sentido contrário colocando `A` na frente de `B`.
   - **Mascote Fluido & Zero Atravessamento:** usar poses expressivas (`inspect_lean`, `startle_recoil`, etc.) com transição em camadas (`pose_to` + `pose_blend`), respiração/joelhos apoiados e rastreamento de olhar (`look_yaw`, `look_pitch`), garantindo **folga 3D real (`>= 0.25` unid.)** entre o corpo e mangueiras/ferramentas/peças próximas.
8. **D-08 — Anti-Padrões Permanentemente Rejeitados (`v2.4.0`):** nunca voltar a upload manual só por celular, nunca usar música comercial mutada a 0% (corte de 50% no Creator Pool + Content ID + inviabiliza compilações de 10 min), nunca colocar `#shorts` no título, nunca fazer *keyword stuffing* de vírgulas na descrição, nunca usar pílula vermelha opaca nas legendas nem tela dividida estilo ASMR/cartoon, e nunca postar às `07:00 BRT` (`02:00 PST` — público `en-US` dormindo).

---

## 4. Fluxo Padrão de Produção & Gate de QA (Ordem Obrigatória)

1. **Preview Visual Pré-Render (Obrigatório — ~15 s):** rodar [`scripts/preview_episode.py`](../../../scripts/preview_episode.py) `<slug>` (gera grade de 12 painéis + **faixa de simulação da prateleira mobile `180×320` do YouTube Shorts** com truncamento de 35 chars e telemetria `Lap` de nitidez, além das guias `y=1380` e `x=870`) e inspecionar visualmente **constituição do objeto (`H-13`), pernas/folga do mascote (`H-12`), direção da câmera no Rack Focus (`D-07`), gauges `r=130` (`D-03`), nitidez de Frame 0 e texto do card de CTA** antes de gastar CPU no render final.
2. **Áudio + Legendas (`build-audio` → `align-captions`):** confirmar `duration_s` em `65–78 s` antes de renderizar.
3. **Render Sequencial + Package + Limiter + QA (1 episódio por vez, CPU exclusiva):**
   ```bash
   PYTHONPATH=src uv run --offline --with pillow --with numpy --with opencv-python-headless --with google-genai --with faster-whisper --with rapidocr --with onnxruntime --with imageio-ffmpeg \
     python -m cts_factory.cli render --episode <slug> --final && \
   PYTHONPATH=src uv run --offline --with pillow --with numpy --with opencv-python-headless --with google-genai --with faster-whisper --with rapidocr --with onnxruntime --with imageio-ffmpeg \
     python -m cts_factory.cli package --episode <slug> && \
   ffmpeg -y -i episodios/<slug>/<slug>.mp4 -i episodios/<slug>/audio_master.wav -map 0:v:0 -map 1:a:0 -c:v copy \
     -af "alimiter=limit=-1.6dB:level=disabled:attack=5:release=50" \
     -c:a aac -b:a 192k -ar 48000 -ac 2 -shortest -movflags +faststart episodios/<slug>/<slug>_lim.mp4 && \
     mv episodios/<slug>/<slug>_lim.mp4 episodios/<slug>/<slug>.mp4 && \
   PYTHONPATH=src uv run --offline --with pillow --with numpy --with opencv-python-headless --with google-genai --with faster-whisper --with rapidocr --with onnxruntime --with imageio-ffmpeg \
     python -m cts_factory.cli qa --episode <slug>
   ```
   *(O `qa` valida também codec `h264`, átomo `faststart`, nitidez/contraste de Frame 0 + `best_thumbnail_frame_sec`, e SEO de `publish_meta.json`.)*
4. **Sincronização Segura da Fila (`publish-sync`) & Testes:** antes de rodar `publish-sync`, sempre sincronizar `publish_queue.json` com `origin/main` (`git fetch origin +refs/heads/main:refs/remotes/origin/main && git checkout origin/main -- publish_queue.json`) para nunca sobrescrever status `published`/`scheduled` de envios automáticos recentes. Depois rodar `pytest tests/test_config.py tests/test_visual_standards.py tests/test_publish.py tests/test_seo_and_qa.py tests/test_pipeline.py -v` (100% verde, nunca em paralelo com `package`).
5. **Auditoria Visual Final & Higiene Git:** rodar `/reel-watch` nos `.mp4` finais, gerar contact sheet real dos `.mp4`, inspecionar `cover_grid_preview.png`, rodar secret guard (`rg`), nunca `git add -A` e nunca commitar `.env`, `reels/` ou `episodios/*/cache/`.

---

## 5. Empacotamento, Publicação Rolling (2×/dia) & Loop de 48h

- **Cadência em Produção (`.github/workflows/auto-publish.yml`):** watchdog idempotente a cada 6 h (`23 1,7,13,19 * * *` UTC) executando `--refill-schedule` — preenche horizonte móvel de **6 slots (3 dias)** no Buffer via **`mode: "customScheduled"` + `dueAt`** exatamente às **`14:17 BRT`** (`12:17 PM EST` / `09:17 AM PST` / `17:17Z`) e **`19:17 BRT`** (`5:17 PM EST` / `2:17 PM PST` / `22:17Z`), com trava dupla de `<= 2 posts/dia` em UTC e `America/Sao_Paulo`. Mesmo atrasos de 24–48 h no cron do GitHub Actions resultam em zero posts atrasados!
- **YouTube Search SEO & Metadados:** título `<= 50` chars (front-loaded `<= 35` chars, `1` palavra `UPPERCASE`, `0` `#`), descrição natural em prosa `120–320` chars (`0` `#`, sem lista de vírgulas), `8–10` tags multi-palavra `<= 500` chars (`+2` por tag com espaço), categoria `28` (`Science & Technology`).
- **Limites API vs. Polimento Manual no YouTube Studio (`PUBLISH_CHECKLIST.md`):** o Buffer Free envia título, descrição, categoria `28` e `madeForKids=false`, mas **não** suporta tags, thumbnail customizada de Shorts nem `Related Video`. No provedor `direct` (YouTube Data API v3, Nov 2026), `private` + `publishAt >= 30 min` faz pré-processamento 1080p HD automático + `thumbnails.set` pós-processamento (`<= 50 MB`) + `paidProductPlacementDetails=false`. Configurações exclusivas do Studio UI (nenhuma API possui): `Related Video`, verificação de `Allow video and audio remixing` (padrão ON), `Comments = On`, e teste opcional `<1k` subs de ocultar contagem de likes (`publicStatsViewable` **não** oculta likes).
- **Banner do Canal (`2560×1440`, `< 6 MB`):** faixa desktop `2560×423` (`y = 508..931`), zona segura mobile `1546×423` (`x = 507..2053, y = 508..931`).
- **Loop de 48h:** nunca apagar/re-subir Shorts estagnados; acompanhar *Stayed to watch (`>= 75%`)*, *AVD (`~100%`)* e segundo exato de queda para iterar no próximo episódio.

---

## 6. Replicação para Outro Canal (Multi-Channel Blueprint)

Ao criar um **novo canal** usando este mesmo motor e padrão de qualidade (`v2.4.0`), **manter intactas todas as Regras Duras (`H-01`–`H-14`) e Diretrizes (`D-01`–`D-08`)** e trocar apenas a camada de marca:
1. **`brand.json`:** novo `channel_name`, `handle`, `language` (ex.: `en-US` ou `pt-BR`), voz TTS (`narration.voice`), paleta de cores (`primary_accent`, `secondary_accent`, `bg_dark`), `niche` e `youtube_category_id`.
2. **Mascote / Apresentador 3D (`engine/dummy.py` ou novo rig):** criar identidade visual própria (cor, capacete/visor, silhueta) preservando articulação fluida, `show_legs=True` em cenários abertos (`H-12`) e folga espacial `>= 0.25` (`D-07`).
3. **Fórmula de CTA Cross-Platform:** adaptar a frase final ao nicho do novo canal mantendo `"Follow <CANAL> ... — and comment <TOKEN_1> or <TOKEN_2>."` (zero *"Subscribe"*).
4. **Automação & Secret Isolation:** usar repositório, secrets (`BUFFER_API_KEY`, `GEMINI_API_KEY`, etc.), horários compatíveis com o fuso da audiência do novo canal (`--daily-slots`) e `publish_queue.json` independentes.

---

## 7. Changelog

### `v2.4.0` (2026-12-01) — YouTube Search SEO, Nitidez de Frame 0, API Nov 2026 & Watchdog Rolling Buffer
- **SEO YouTube Search (`src/cts_factory/seo.py`, `packaging/cover.py`, `config.py`):** eliminada a lacuna de `youtube_description: ""` (agora 1–2 frases naturais `120–320` chars com anti-*keyword-stuffing* spam), adicionados `youtube_tags` com cálculo exato do orçamento de `500` chars (`+2` por tag com espaço), diagnóstico de *title front-loading* (`<= 35` chars) e bloco de verificação manual exclusiva do YouTube Studio em `PUBLISH_CHECKLIST.md`.
- **QA de Frame 0 & Prateleira Mobile (`qa/validator.py`, `scripts/preview_episode.py`):** adicionada inspeção automática de Frame 0 (`luma`, `std`, `Laplacian` do herói, contraste `180×320`, `best_thumbnail_frame_sec`, codec `h264`, `faststart`), faixa `180×320` no `preview_episode.py` e diretriz `ep22+` de manter `dof_strength <= 0.45` em `t = 0.0 s`.
- **YouTube Data API v3 Nov 2026 (`publish/direct.py`) & Watchdog Rolling (`publish/schedule.py`, `auto-publish.yml`):** polling de `processingStatus == "succeeded"` antes de `thumbnails.set` (`<= 50 MB`), `paidProductPlacementDetails.hasPaidProductPlacement = False`, aviso de `>= 30 min` para pré-processamento HD em `publishAt`, e watchdog de 6 h preenchendo 6 slots futuros no Buffer (`customScheduled`) às `14:17` e `19:17 BRT`.

### `v2.3.0` (2026-12-01) — Validação em Escala (`ep16`–`ep21` ABBAAB), Otimização 4.5 fps & Blueprint Multi-Canal
- **Fluxo de Auditoria Pré-Render (`scripts/preview_episode.py`):** formalizada grade de 12 painéis com linhas-guia `y=1380` (legendas) e `x=870` (zona morta direita) antes de qualquer render final.
- **Refinamentos `H-11` / `D-03` e Contrato de Roteiro:** fixado **`cy <= 1215`** para gauges `r=130` (garantindo folga total acima de `y=1380`), faixa ideal de **`195–208` palavras** em 10 beats (`66.5–69.9 s` medidos), atos estritamente monotônicos em `('hook', 'mechanism', 'escalation', 'climax', 'cta')` e perguntas de card CTA `<= 27` chars.
- **Performance & Estabilidade (`D-01`):** pesos Hermite do Rack Focus em 1/4 de resolução + skip de *warp* em microfacetas (`< 32 px` / `< 600 px²`) + disciplina de 1 render dedicado por comando (`4.15–4.82 fps` medidos em `ep16`–`ep21`).
- **Segurança da Fila & Multi-Canal:** documentada sincronização prévia de `publish_queue.json` com `origin/main` e adicionada a **Seção 6 (Multi-Channel Blueprint)** para replicar a fábrica em novos canais.

### `v2.2.0` (2026-12-01) — Cinema Rack Focus, Câmera Coordenada, Gauges Mobile & BOLT v3 (`ep16+`)
- **Adicionada `D-07` (Rack Focus + Câmera Alinhada + BOLT v3):** padroniza Rack Focus real de 4 estágios (`smootherstep`/`rack_focus_depth`), câmera orbitando/deslizando **na mesma direção** do objeto em foco (zero oclusão), BOLT fluido com respiração/balanço/transição em camadas (`inspect_lean` → `startle_recoil`) e folga espacial 3D anti-colisão (`>= 0.25`).
- **Atualizada `D-03` e `D-04`:** gauges circulares de leitura mobile com **`radius >= 124` (`~250–272 px`)** e proibição de pílulas supérfluas de foco na HUD.
- **Otimização `D-01`:** shading escalar, `add_cylinder` em lote com *backface culling* e pirâmide DoF half/quarter-res mantendo qualidade idêntica com render muito mais rápido.

### `v2.1.0` (2026-11-30) — Refatoração Pós-Auditoria de Constituição (`ep12`–`ep15 v3`)
- Refatorou `H-12` (`show_legs=True` obrigatório em cortes abertos), adicionou `H-13` (constituição física do objeto-herói) e endureceu `H-14` (`level=disabled` obrigatório no `ffmpeg alimiter`).

### `v2.0.0` (2026-11-30) — Consolidação de `MDA_11`–`MDA_15`
- Promoveu `H-05` (`callout: null`), `H-06` (`draw_comment_prompt_card` + zero HUD residual em `ep11+`), `H-07` (`draw_anchored_label` em setas 3D), `H-08` (progresso sempre ciano), `H-09` (vista explodida sem `"EXPLODED VIEW"`), `H-10` (`0.0` vazio) e `H-11` (keep-out `y >= 1020`, `>= 0.20`).

### `v1.0.0` — Playbook Inicial (`ep01`–`ep10`)
- Definiu piso mínimo visual, safe zones, fidelidade mecânica base, áudio `-14.5 LUFS` e loop de QA/publicação.
