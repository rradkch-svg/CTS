# FailSafe Lab (`rradkch-svg/CTS`) — Fábrica 3D de Shorts, Reels & TikTok

Pipeline automatizado de ponta a ponta para produzir, auditar visualmente, empacotar e publicar vídeos verticais animados 3D/2.5D de engenharia para o canal **FailSafe Lab** (`@FAILSAFELAB`), protagonizado pelo mascote **BOLT (`UNIT-01`)**.

- **Formato otimizado para monetização (`en-US`):** `1080×1920` (9:16), `30 fps`, **`66–79 s`** (>61 s elegível ao *TikTok Creator Rewards*), áudio masterizado em `-14.5 LUFS` (`True Peak <= -1.0 dBTP`, `0` lacunas de silêncio), legendas palavra por palavra sincronizadas via `faster-whisper`, capas `cover.png` + `cover.jpg` validadas para recorte `1:1` e grade `3:4`.
- **Engine 3D polida e rápida (`~4–5.4 fps`, ~7 min/episódio):** pós-processamento uint8 SIMD (`_polish_frame` com sombra/AO suave, curva S, unsharp e grão estático), piscina de luz 1/8-res no piso, vistas explodidas verticais e close-ups animados em corte lateral de cada mecanismo interno.
- **Padrão de qualidade travado por código (`shorts-factory` v2.1.0 + `54` testes):** todo episódio passa pelo gate obrigatório de [`QUALITY_STANDARDS.md`](QUALITY_STANDARDS.md), [`.agents/skills/shorts-factory/SKILL.md`](.agents/skills/shorts-factory/SKILL.md) e pela suíte `pytest` (`54 passed`, cobrindo safe zones, HUD ciano, end-card honesta sem botões falsos, rótulos ancorados em setas 3D, trilha `0.0` vazia, pernas articuladas do BOLT em cortes abertos, capas e conectores).
- **Publicação 100% na nuvem e gratuita:** GitHub Actions (`.github/workflows/auto-publish.yml`) publica **2× por dia** em horários espaçados (**14:17 BRT** e **19:17 BRT** — respeitando o teto diário de 2 posts/dia do Buffer no YouTube), com zero dependências externas (`Python 3.12 stdlib`), fila idempotente ([`publish_queue.json`](publish_queue.json)) e conectores plugáveis (**Buffer Free GraphQL API**, **Make.com Webhook**, **YouTube/Instagram Direct API**, **Upload-Post**, **Postiz** e **Ayrshare**).

---

## Catálogo de Episódios (`ep01`–`ep15`)

### Lote 1 (`ep01`–`ep10`)
| # | Slug | Título (YouTube Shorts) | Duração | QA Gate |
|---|---|---|---|---|
| `ep01` | [`ep01_elevator_safety_brake`](episodios/ep01_elevator_safety_brake) | How Elevators STOP When Every Cable Snaps | 76.0 s | ✅ Passed |
| `ep02` | [`ep02_submersible_implosion_physics`](episodios/ep02_submersible_implosion_physics) | Why Deep-Sea Hulls IMPLODE in Milliseconds | 77.6 s | ✅ Passed |
| `ep03` | [`ep03_bank_vault_lock`](episodios/ep03_bank_vault_lock) | Inside a Bank Vault Door Built to NEVER Open | 67.5 s | ✅ Passed |
| `ep04` | [`ep04_tacoma_bridge_flutter`](episodios/ep04_tacoma_bridge_flutter) | Why Light Wind RIPPED This Steel Bridge Apart | 77.6 s | ✅ Passed |
| `ep05` | [`ep05_car_differential_gear`](episodios/ep05_car_differential_gear) | The Genius Gear That Lets Cars TURN Smoothly | 66.5 s | ✅ Passed |
| `ep06` | [`ep06_skywalk_bolt_load`](episodios/ep06_skywalk_bolt_load) | How One Tiny Bolt Change DOUBLED Steel Stress | 66.5 s | ✅ Passed |
| `ep07` | [`ep07_jet_engine_bird_strike`](episodios/ep07_jet_engine_bird_strike) | How a Jet Engine SURVIVES Swallowing a Bird | 66.5 s | ✅ Passed |
| `ep08` | [`ep08_dam_spillway_cavitation`](episodios/ep08_dam_spillway_cavitation) | How Tiny Water Bubbles EAT Solid Concrete | 76.6 s | ✅ Passed |
| `ep09` | [`ep09_spacecraft_heat_shield`](episodios/ep09_spacecraft_heat_shield) | How a 3-Inch Shield Survives 5,000°F Reentry | 68.5 s | ✅ Passed |
| `ep10` | [`ep10_roller_coaster_rollback`](episodios/ep10_roller_coaster_rollback) | Why Roller Coasters NEVER Roll Backwards | 66.5 s | ✅ Passed |

### Lote 2 — Padrão CAD Telemetry + Vista Explodida + Auditoria `REVIEW`/`MDA` (`ep11`–`ep15`)
| # | Slug | Título (YouTube Shorts) | Versão Atual | Duração | QA Gate | Relatórios & Antes/Depois |
|---|---|---|---|---|---|---|
| `ep11` | [`ep11_cordless_drill_planetary_gear`](episodios/ep11_cordless_drill_planetary_gear) | Why a 15,360 RPM Drill Doesn't Snap Your Wrist | `v6` (`v3–v5` preservadas) | 68.8 s | ✅ Passed (`-14.5 LUFS`) | [REVIEW](docs/reviews/REVIEW_ep11.md) · [MDA_11](docs/reviews/MDA_11.md) · [Aceitação v2](docs/reviews/ACCEPTANCE_TEST_skill_v2.md) |
| `ep12` | [`ep12_car_airbag_explosion`](episodios/ep12_car_airbag_explosion) | An Airbag EXPLODES Faster Than You Blink | `v3` (`v1–v2` preservadas) | 78.8 s | ✅ Passed (`-14.7 LUFS`) | [REVIEW](docs/reviews/REVIEW_ep12.md) · [MDA_12](docs/reviews/MDA_12.md) · [v2×v3](docs/reviews/contact_sheet_ep12_v2_v3.png) |
| `ep13` | [`ep13_nuclear_submarine_ballast`](episodios/ep13_nuclear_submarine_ballast) | How a 20,000-Ton Sub SINKS On Command | `v3` (`v1–v2` preservadas) | 77.5 s | ✅ Passed (`-14.6 LUFS`) | [REVIEW](docs/reviews/REVIEW_ep13.md) · [MDA_13](docs/reviews/MDA_13.md) · [v2×v3](docs/reviews/contact_sheet_ep13_v2_v3.png) |
| `ep14` | [`ep14_bullet_train_nose_boom`](episodios/ep14_bullet_train_nose_boom) | Why Bullet Trains COPY a Bird's Beak | `v3` (`v1–v2` preservadas) | 77.5 s | ✅ Passed (`-14.8 LUFS`) | [REVIEW](docs/reviews/REVIEW_ep14.md) · [MDA_14](docs/reviews/MDA_14.md) · [v2×v3](docs/reviews/contact_sheet_ep14_v2_v3.png) |
| `ep15` | [`ep15_skyscraper_mass_damper`](episodios/ep15_skyscraper_mass_damper) | The 730-Ton Steel Ball SAVING This Tower | `v3` (`v1–v2` preservadas) | 77.5 s | ✅ Passed (`-14.5 LUFS`) | [REVIEW](docs/reviews/REVIEW_ep15.md) · [MDA_15](docs/reviews/MDA_15.md) · [v2×v3](docs/reviews/contact_sheet_ep15_v2_v3.png) |

> O status ao vivo de publicação (`pending` / `scheduled` / `published`) é mantido automaticamente em [`publish_queue.json`](publish_queue.json).

---

## Arquitetura do Repositório

```text
.
├── .agents/skills/
│   ├── shorts-factory/SKILL.md    # Playbook v2.0.0 (Regras Duras + Diretrizes + Changelog)
│   └── reel-watch/                # Auditoria independente por vídeo/frames (Gemini + fallback local)
├── .github/workflows/
│   └── auto-publish.yml           # Cron na nuvem (2×/dia: 14:17 e 19:17 BRT) + disparo manual
├── src/cts_factory/
│   ├── cli.py                     # CLI principal (build-all, render, package, qa, publish)
│   ├── engine/                    # Renderizador 3D/2.5D polido, câmera, BOLT, HUD & primitives
│   ├── audio/                     # Narração TTS (Gemini + cache SHA-256), SFX e loudnorm -14.5 LUFS
│   ├── captions/                  # Alinhamento palavra por palavra (faster-whisper)
│   ├── packaging/                 # Capas 1080×1920 (cover.png + cover.jpg), grid preview e banner
│   ├── qa/                        # Validador técnico (ffprobe, ebur128, RMS, cover) + /reel-watch
│   ├── episodes/                  # Cenas 3D/2.5D de cada episódio (ep01..ep15)
│   └── publish/                   # Auto-publicador zero-dependência (stdlib Python 3.12)
│       ├── buffer.py              # Buffer Public GraphQL API (Grátis: YouTube + TikTok + Reels)
│       ├── direct.py              # YouTube Data API v3 + Meta Instagram Graph API diretos
│       ├── connectors.py          # Upload-Post, Postiz, Ayrshare, Webhook (Make.com/n8n)
│       ├── queue.py               # Fila idempotente + bloqueio obrigatório se QA falhar
│       └── runner.py              # Orquestrador de lotes com persistência por episódio
├── docs/reviews/                  # REVIEW_ep11..15, MDA_11..15, contact sheets, evidências QA/pytest e aceitação v2
├── episodios/ep01..ep15/          # MP4 final (+ versões anteriores preservadas), capas, scripts e qa_report.json
├── automation/                    # Blueprint e guia do Make.com
├── scripts/                       # Utilitários (ex.: get_youtube_refresh_token.py)
├── marca/                         # Banner 2560×1440 do canal YouTube
├── tests/                         # 53 testes (config, visual standards v2.0, publish)
├── brand.json                     # Identidade visual, paleta, tipografia, voz, CTA canônica e safe zones
├── publish_queue.json             # Estado persistente e idempotente da fila de publicação
├── QUALITY_STANDARDS.md           # Contrato mínimo obrigatório de qualidade visual e QA
├── PUBLISH_AUTOMATION.md          # Guia completo de configuração dos conectores na nuvem
└── setup_vm.sh                    # Provisionamento da VM Linux (ffmpeg, fontes, uv)
```

---

## Publicação Automática na Nuvem (`YouTube Shorts` + `TikTok` + `Instagram Reels`)

O workflow [`.github/workflows/auto-publish.yml`](.github/workflows/auto-publish.yml) roda um **watchdog idempotente a cada 6 horas** (`23 1,7,13,19 * * *` UTC) sem instalar nenhum pacote `pip`, mantendo um **horizonte rolante de 6 slots (3 dias × 2 vídeos/dia)** já pré-agendados nativamente no **Buffer (`customScheduled`)** para os horários exatos **14:17 BRT (`17:17:00Z`)** e **19:17 BRT (`22:17:00Z`)** — imune a atrasos/quedas do cron do GitHub Actions e respeitando o teto de 2 posts/dia nas datas UTC e BRT:

1. **Recomendado (100% grátis nos 3 canais):** `PUBLISH_PROVIDER = buffer` + `PUBLISH_API_KEY` (Buffer Free inclui 3 canais — YouTube Shorts, TikTok e Instagram Reels — com até 10 posts agendados/canal via API GraphQL oficial).
2. **Recuperação segura:** falhas parciais são registradas como `status = "partial"` (com `succeeded_platforms` e `failed_platforms`) e recuperáveis via `mode = retry_partial` sem duplicar plataformas já publicadas; a persistência de `publish_queue.json` usa `--merge-queue` seguro contra conflitos de `git push`.
3. **Alternativas suportadas:** `webhook` (Make.com/n8n), `direct` (YouTube Data API v3 + Instagram Graph API), `upload_post`, `postiz` e `ayrshare`.

Veja o passo a passo completo em **[`PUBLISH_AUTOMATION.md`](PUBLISH_AUTOMATION.md)**.

---

## Comandos Principais (Desenvolvimento, QA e Publicação)

### 1. Setup inicial da VM Linux (uma única vez)
```bash
chmod +x setup_vm.sh
./setup_vm.sh
export GEMINI_API_KEY="SUA_CHAVE_AQUI"   # Nunca commitar chaves no Git!
```

### 2. Produzir, empacotar e auditar um episódio
```bash
# Pipeline completo: áudio + Whisper + render 1080x1920 30fps + capa PNG/JPG + QA
PYTHONPATH=src uv run --offline --with pillow --with numpy --with opencv-python-headless --with google-genai --with faster-whisper --with rapidocr --with onnxruntime --with imageio-ffmpeg \
  python -m cts_factory.cli build-all --episode ep16_meu_episodio --final

# Rodar somente o QA técnico obrigatório (0 violações exigido para liberar na fila)
PYTHONPATH=src uv run --offline --with pillow --with numpy --with opencv-python-headless --with google-genai --with faster-whisper --with rapidocr --with onnxruntime --with imageio-ffmpeg \
  python -m cts_factory.cli qa --episode ep16_meu_episodio
```

### 3. Gerenciar e testar a fila de publicação (zero dependências)
```bash
# Descobrir novos episódios aprovados no QA e adicionar em publish_queue.json
PYTHONPATH=src python3 -m cts_factory.publish --sync-only

# Verificar contas/canais conectados, filas pausadas e fila agendada (somente leitura)
PYTHONPATH=src python3 -m cts_factory.publish --check-account

# Simular o reabastecimento do horizonte rolante (6 slots: 14:17 & 19:17 BRT) sem alterar publish_queue.json
PYTHONPATH=src python3 -m cts_factory.publish --refill-schedule --dry-run

# Simular recuperação apenas das plataformas faltantes em episódios parciais
PYTHONPATH=src python3 -m cts_factory.publish --retry-partial --count 5 --dry-run
```

### 4. Rodar a suíte completa de testes (`53` testes)
```bash
# Testes zero-dependência da camada de publicação
PYTHONPATH=src python3 -m pytest tests/test_publish.py -v

# Suíte completa (config, padrões visuais v2.0.0 e publicação)
PYTHONPATH=src:. uv run --offline --with pytest --with pillow --with numpy --with opencv-python-headless --with google-genai --with faster-whisper --with rapidocr --with onnxruntime --with imageio-ffmpeg \
  pytest tests/test_config.py tests/test_visual_standards.py tests/test_publish.py -v
```

---

## Documentação Relacionada
- **[`.agents/skills/shorts-factory/SKILL.md`](.agents/skills/shorts-factory/SKILL.md):** manual operacional **v2.0.0** (Regras Duras `H-01`–`H-13`, Diretrizes e Changelog).
- **[`QUALITY_STANDARDS.md`](QUALITY_STANDARDS.md):** padrão mínimo obrigatório de qualidade visual, 3D, BOLT, tipografia, safe zones e QA.
- **[`docs/reviews/ACCEPTANCE_TEST_skill_v2.md`](docs/reviews/ACCEPTANCE_TEST_skill_v2.md):** consolidação de `MDA_11`–`MDA_15` e teste de aceitação (`ep11 v6`).
- **[`PUBLISH_AUTOMATION.md`](PUBLISH_AUTOMATION.md):** configuração dos Secrets e conectores de auto-publicação (Buffer, Make.com, Direct, Upload-Post, Postiz).
- **[`automation/MAKE_COM_SETUP.md`](automation/MAKE_COM_SETUP.md):** guia de importação do blueprint Make.com.
