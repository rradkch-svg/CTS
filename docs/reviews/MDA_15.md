# MDA_15 — ep15 (The 730-Ton Steel Ball SAVING This Tower)

## Resumo
- Versão **v1 → v2** (v1 preservada em `episodios/ep15_skyscraper_mass_damper/ep15_skyscraper_mass_damper_v1.mp4` + `cover_v1.png`; v2 em `..._v2.mp4` + `cover_v2.png`; `.mp4` sem sufixo = v2).
- Modo do reel-watch: Fase 1 = **gemini** (`gemini-3.5-flash`); Fase 3 = **local** (`whisper small + rapidocr`, fallback automático após timeout de 130 s no Gemini — `reels/20261130-135211_ep15_skyscraper_mass_damper_v2_daf4`). Movimento e qualidade subjetiva do áudio estão marcados como `NÃO VERIFICADO`.
- Achados (itens ainda abertos/parciais / total de 10):

| Gravidade | Antes (v1) | Depois (v2) |
|---|---|---|
| grave | 4 | 0 (F01, F02, F03, F04 **RESOLVIDOS**) |
| médio | 4 | 0 (F05, F06, F07, F08 **RESOLVIDOS**) |
| menor | 2 | 1 parcial (F09: `STOPS A TYPHOON.` ainda tangencia a borda superior da viga escura na capa `cover_v2.png`), 1 informativo (F10: números clássicos do Taipei 101 TMD) |
| **Resolvidos por completo** | – | **8** (F01–F08) |
| **Regressões novas** | – | **0 detectadas nos frames** (`VISTO`, 12 frames + contact sheet; F09 permanece menor na capa) |

## Melhores ganhos (máx. 5)
| Ganho | Antes (v1) | Depois (v2) | Evidência |
|---|---|---|---|
| F01 — contagem exata de 41 chapas de aço soldadas | Modelo 3D desenhava apenas 11 discos soltos enquanto a narração dizia "41 thick circular steel plates" | Exatamente 41 chapas circulares douradas empilhadas e soldadas formando a esfera de 18 pés, com anéis de solda visíveis | `VISTO`: [contact sheet v1×v2](contact_sheet_ep15_v1_v2.png) col. 1; código (`n_plates = 41`) |
| F02 — corte animado do pistão hidráulico de óleo | Apenas 4 tubos laranja externos sem corte, sem óleo e sem explicação da dissipação em calor | Close-up em corte lateral (`_add_hydraulic_piston_closeup`) com cilindro translúcido, cabeça do pistão perfurada, óleo hidráulico forçado pelos orifícios aquecendo de âmbar para vermelho-calor (`OIL SQUEEZED THROUGH ORIFICES`, `KINETIC ENERGY -> HARMLESS HEAT`) | `VISTO`: [contact sheet v1×v2](contact_sheet_ep15_v1_v2.png) col. 4; frame `008` v2 |
| F03 — barras comparativas abaixo do TMD e barra vazia exata para `0 WATTS` | Barras cobriam a esfera dourada e `ELECTRICITY USED: 0 WATTS` desenhava uma barrinha azul (`0.02`) | Câmara do TMD reenquadrada acima; barras abaixo (`y0=1025`, atraso `>=0.20`) com trilha estritamente vazia (`0.0`) para `0 WATTS` | `VISTO`: [contact sheet v1×v2](contact_sheet_ep15_v1_v2.png) col. 5 |
| F05 — cabos ancorados no colar do andar 92 + vista explodida vertical | 8 cabos flutuando abaixo do teto sem ancoragem e sem visão de conjunto das peças | 8 cabos firmemente ancorados no colar estrutural do andar 92, cinta equatorial suave e vista explodida no beat 5 (`WHAT'S INSIDE?`: `UPPER ANCHOR`, `8 STEEL CABLES`, `730-TON SPHERE`, `CRADLE RING`, `8 OIL PISTONS`) sem rotular "EXPLODED VIEW" | `VISTO`: [contact sheet v1×v2](contact_sheet_ep15_v1_v2.png) col. 2–3; frame `011` v2 |
| F04, F06, F07 & F08 — end-card limpa, setas rotuladas e semântica 4/4 | HUD residual, botões falsos `YES`/`NO`, callouts duplicados, setas sem legenda, 8 barras antigas e corte de texto `OPITE` | Zero HUD na end-card, `draw_comment_prompt_card` limpo ao lado do BOLT, `callout: null`, setas rotuladas com `draw_anchored_label`, progresso 4/4 ciano e rótulo `COUNTER` nítido | `VISTO`: [contact sheet v1×v2](contact_sheet_ep15_v1_v2.png) col. 6 |

## O que ainda falta
| ID | Status | Por que não foi resolvido | Próximo passo |
|---|---|---|---|
| F09 (G12) | PARCIAL (menor) | Em `cover_v2.png` a câmera recuou e removeu a sobreposição na pílula inferior, mas o descendente de `STOPS A TYPHOON.` ainda tangencia a borda escura da viga superior da câmara. | Afastar mais ~6% ou baixar o centro da câmara 0.15 u em `render_cover_hero` se houver re-render futuro. |
| F10 (L4) | INFORMATIVO | Números reais do Taipei 101 TMD (660 t métricas ≈ 730 short tons, 41 chapas de 125 mm, 5,5 m ≈ 18 pés, 8 cabos, 8 amortecedores, redução ~40%). | Nenhuma ação. |

## Regressões novas
- Nenhuma regressão nova detectada nos 12 frames extraídos nem na contact sheet (`VISTO`).

## Evidência técnica (saída crua anexada)
`pytest tests/test_config.py tests/test_visual_standards.py tests/test_publish.py -v` ([`evidence_ep15_pytest_v2.txt`](evidence_ep15_pytest_v2.txt)):
```
=================== 50 passed, 37 subtests passed in 27.17s ====================
```
QA ([`evidence_ep15_qa_v2.json`](evidence_ep15_qa_v2.json), gerado por `cts_factory.cli qa`):
```
passed: true · violations: [] · 1080x1920 · 30 fps · h264/aac 48 kHz stereo · 24,688,664 bytes
duration_s: 77.533 · integrated_lufs: -14.6 · lra_lu: 2.3 · true_peak_dbtp: -1.2 · silence_gap_count: 0
cover_size: [1080, 1920] · cover_1x1_std: 56.08 · script_format_clean: true
```
Performance do render (`MEDIDO`): `2326 frames · 441.33 s · 5.27 fps`.

## Não verificado
- **Modo local na Fase 3:** suavidade da oscilação contra-fase da esfera, animação contínua do fluxo de óleo no corte do pistão, áudio/sincronia e legibilidade em celular real não foram avaliados.

## Candidatos a regra para a skill
| Regra proposta (frase imperativa) | Tipo | Código | Evidência neste episódio | Nº de eps |
|---|---|---|---|---|
| Contagens de peças faladas na narração ou HUD devem bater exatamente com o modelo 3D (`41` chapas = `41` no 3D), e valores `0` (`0 WATTS`, `0%`) devem desenhar barra estritamente vazia (`0.0`). | DURA (teste automatizado de trilha vazia + checklist L1) | L1 | F01, F03 | 2 (ep14, ep15 — L1 = promoção obrigatória) |
| Zerar `callout` em `script.json` quando houver barra de telemetria + placa de capítulo. | DURA | G1 | F06 | 5 (ep11–ep15) |
| Remover HUD e botões falsos (`draw_cta_buttons`) da end-card; usar `draw_comment_prompt_card` fora do BOLT. | DURA | G8/G3 | F04 | 5 (ep11–ep15) |
| Toda seta 3D (`add_arrow_3d`) deve ter rótulo ancorado dentro de `x <= 852`. | DURA | G2 | F07 | 5 (ep11–ep15) |
| Abrir explicações de mecanismo interno com vista explodida (sem escrever "EXPLODED VIEW") seguida de close-ups animados parte por parte com a peça ativa destacada. | DURA | L2/G4 | F02, F05 | 5 (ep11–ep15) |
| Manter segmentos de progresso e leituras numéricas na barra de telemetria sempre em ciano; reservar vermelho/verde para placas semânticas ou status não-numéricos. | DURA | G6 | F08 | 5 (ep11–ep15) |
| Posicionar barras comparativas e medidores na zona inferior livre (`y >= 1020`), reenquadrando o sujeito 3D acima com atraso `>= 0.20`. | DURA | G3 | F03 | 4 (ep11, ep12, ep14, ep15) |
