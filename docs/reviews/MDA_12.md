# MDA_12 — ep12 (An Airbag EXPLODES Faster Than You Blink)

## Resumo
- Versão **v1 → v2** (v1 preservada em `episodios/ep12_car_airbag_explosion/ep12_car_airbag_explosion_v1.mp4` + `cover_v1.png`; v2 em `..._v2.mp4` + `cover_v2.png`; `.mp4` sem sufixo = v2).
- Modo do reel-watch: **gemini** (`gemini-3.5-flash` fixado via `REEL_GEMINI_MODEL` nas duas fases — **mesmo modelo** na Fase 1 e Fase 3; v2 em `reels/20261130-125901_ep12_car_airbag_explosion_v2_02fe`).
- Achados (itens ainda abertos/parciais / total de 12):

| Gravidade | Antes (v1) | Depois (v2) |
|---|---|---|
| grave | 5 | 0 (F01, F02, F03, F04, F05 **RESOLVIDOS**) |
| médio | 5 | 1 PARCIAL (F09: narração ainda omite "Step three"; HUD visual corrigido) |
| menor | 2 | 1 informativo (F12: ordens de grandeza ilustrativas; F11 **RESOLVIDO**) |
| **Resolvidos por completo** | – | **10** (F01–F08, F10, F11) |
| **Regressões novas** | – | **2 menores** (R1, R2 abaixo) |

## Melhores ganhos (máx. 5)
| Ganho | Antes (v1) | Depois (v2) | Evidência |
|---|---|---|---|
| F01 & F02 — mecanismos reais em close-up (tampa rasgando + furos traseiros) | Cockpit lateral repetido; esfera branca lisa sem furos nem tampa | Close-up frontal do volante com abas da buzina se abrindo (`200 MPH TEAR SEAM`) + close-up em corte com 2 furos traseiros escuros e jatos de nitrogênio (`HIDDEN REAR VENTS`) | `VISTO`: [contact sheet v1×v2](contact_sheet_ep12_v1_v2.png) colunas 4 e 5; frames `007` e `009` v2 |
| F10 — vista explodida vertical sem rotular a técnica | Cockpit estático repetido no beat 2 | Vista explodida vertical (`HORN COVER`, `NYLON CUSHION`, `COOLING MESH`, `PROPELLANT`, `MEMS SENSOR`) com placa `WHAT'S INSIDE?` | `VISTO`: [contact sheet v1×v2](contact_sheet_ep12_v1_v2.png) coluna 1; frame `002` v2 |
| F03 & F07 — inflador com malha real + painel `POTHOLE vs CRASH` + barras fora do objeto | Pastilhas soltas; gauge tampando a mola do MEMS; barras tampando BOLT e cockpit | Malha perfurada multicamadas + ignitor + curva `POTHOLE 4G: IGNORED` vs `CRASH 25G+: FIRE!` em keep-out inferior; barras `100%` vs `20% (-80%)` abaixo do cockpit com atraso | `VISTO`: [contact sheet v1×v2](contact_sheet_ep12_v1_v2.png) colunas 2–3; frames `003`, `004`, `006`, `010` v2 |
| F04 & F11 — bolsa sem engolir BOLT e capa dentro da safe zone | Esfera atravessava o volante e engolia o rosto do BOLT; parede cortada em `x=1080` | Bolsa posicionada à frente do cubo do volante, BOLT assentado com cinto, parede fosca dentro da margem e `cover_v2.png` limpa | `VISTO`: `cover_v2.png`, frames `001`, `008`, `010`, `011` v2 |
| F05, F06 & F09 — end-card limpa e semântica Sprint 1 | HUD residual, botões falsos `YES`/`NO` sobre BOLT, callouts duplicados em 12 beats, números verdes | Zero HUD na end-card, `draw_comment_prompt_card` ao lado do BOLT, `callout: null` nos 12 beats, progresso 4/4 ciano e números ciano | `VISTO`: [contact sheet v1×v2](contact_sheet_ep12_v1_v2.png) coluna 6; frame `012` v2 |

## O que ainda falta
| ID | Status | Por que não foi resolvido | Próximo passo |
|---|---|---|---|
| F09 (parte verbal L3) | PARCIAL | A narração gravada pula a frase "Step three" (diz Step 1 → Step 2 → tear seam → Step 4); preservar o áudio manteve a sincronia das legendas | Se regravar TTS no futuro, inserir "Step three:" no beat 7 |
| F12 (L4) | INFORMATIVO | Valores ilustrativos de engenharia automotiva (30 ms, 150 ms, 200 mph, 60 L, 25 G, −80%) | Nenhuma ação necessária |

## Regressões novas
- **R1 (G3, menor, `VISTO` contact sheet col. 1, t=10.0s):** na vista explodida (beat 2), a legenda `LET US SLOW TIME` passa na altura dos joelhos do BOLT no canto inferior esquerdo.
- **R2 (G4, menor, `VISTO` `cover_v2.png` e frame `010`):** o cilindro central que representa a costura da bolsa branca parece um pequeno disco cinza chapado no meio da esfera (acabamento estético).

## Evidência técnica (saída crua anexada)
`pytest tests/test_config.py tests/test_visual_standards.py tests/test_publish.py -v` ([`evidence_ep12_pytest_v2.txt`](evidence_ep12_pytest_v2.txt)):
```
=================== 50 passed, 37 subtests passed in 28.79s ====================
```
QA ([`evidence_ep12_qa_v2.json`](evidence_ep12_qa_v2.json), gerado por `cts_factory.cli qa`):
```
passed: true · violations: [] · 1080x1920 · 30 fps · h264/aac 48 kHz stereo · 18,363,110 bytes
duration_s: 78.8 · integrated_lufs: -14.7 · lra_lu: 2.7 · true_peak_dbtp: -1.4 · silence_gap_count: 0
cover_size: [1080, 1920] · cover_1x1_std: 54.55 · script_format_clean: true
```
Performance do render (`MEDIDO`, `/tmp/pv/render_ep12_v2.log`): `2364 frames · 471.46 s · 5.01 fps` (após otimizar `_polish_frame` e `_pool` em `renderer3d.py`).

## Não verificado
- Movimento real da abertura das abas do volante (`0:40–0:46`), pulso das plumas de nitrogênio nos furos traseiros (`0:51–0:57`), suavidade da curva de desaceleração e qualidade subjetiva do áudio/legenda em celular real.

## Candidatos a regra para a skill
| Regra proposta (frase imperativa) | Tipo | Código | Evidência neste episódio | Nº de eps |
|---|---|---|---|---|
| Zerar `callout` em `script.json` quando já houver barra de telemetria + placa de capítulo (uma mensagem por fato). | DURA (teste estático em `script.json`) | G1 | F06 | 2 (ep11, ep12) |
| Remover barra de telemetria e botões falsos (`draw_cta_buttons`) da end-card; usar `draw_comment_prompt_card` fora do corpo do BOLT. | DURA (teste estático + render) | G8/G3 | F05 | 2 (ep11, ep12) |
| Toda seta 3D (`add_arrow_3d`) deve ter rótulo ancorado dentro de `x <= 852`. | DURA (lint estático/AST) | G2 | F08 | 2 (ep11, ep12) |
| Abrir explicações de mecanismo interno com vista explodida (sem escrever "EXPLODED VIEW" na tela) seguida de close-ups animados de cada sub-mecanismo. | DURA (diretriz do usuário + checklist) | L2/G4 | F01, F02, F03, F10 | 2 (ep11, ep12) |
| Colocar painéis de gráfico/barras/gauges estritamente na zona inferior livre (`y >= 1050`) e reenquadrar a cena 3D acima deles, com atraso Q→A (`>= 0.20`). | DURA (teste de keep-out) | G3 | F07 | 2 (ep11, ep12) |
| Progresso em segmentos sempre ciano e números neutros sempre ciano; verde/vermelho só para status seguro/risco. | DURA (teste em `primitives.py`) | G6 | F09 | 2 (ep11, ep12) |
| Fixar `REEL_GEMINI_MODEL=gemini-3.5-flash` nas revisões Fase 1 e Fase 3 para manter comparabilidade. | PREFERÊNCIA | processo | Fase 1 e 3 ep12 | 2 (ep11, ep12) |
