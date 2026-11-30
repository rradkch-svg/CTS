# MDA_14 — ep14 (Why Bullet Trains COPY a Bird's Beak)

## Resumo
- Versão **v1 → v2** (v1 preservada em `episodios/ep14_bullet_train_nose_boom/ep14_bullet_train_nose_boom_v1.mp4` + `cover_v1.png`; v2 em `..._v2.mp4` + `cover_v2.png`; `.mp4` sem sufixo = v2).
- Modo do reel-watch: Fase 1 = **gemini** (`gemini-3.5-flash`); Fase 3 = **local** (`whisper small + rapidocr`, fallback automático após timeout de 130 s no Gemini — `reels/20261130-133508_ep14_bullet_train_nose_boom_v2_c11b`). Movimento e qualidade subjetiva do áudio estão marcados como `NÃO VERIFICADO`.
- Achados (itens ainda abertos/parciais / total de 9):

| Gravidade | Antes (v1) | Depois (v2) |
|---|---|---|
| grave | 4 | 0 (F01, F02, F03, F04 **RESOLVIDOS**) |
| médio | 4 | 0 (F05, F06, F07, F08 **RESOLVIDOS**) |
| menor | 1 | 1 informativo (F09: valores clássicos do Shinkansen 500-Series) |
| **Resolvidos por completo** | – | **8** (F01–F08) |
| **Regressões novas** | – | **0 detectadas nos frames** (`VISTO`, 12 frames + contact sheet) |

## Melhores ganhos (máx. 5)
| Ganho | Antes (v1) | Depois (v2) | Evidência |
|---|---|---|---|
| F01 — mergulho nítido do martim-pescador sem bloco ciano ofuscante | Faixa ciano emissiva gigante obliterava cabeça e bico do pássaro | Água translúcida profunda + linha fina de superfície + pássaro e bico em cunha escuros nítidos com linhas de fluxo `PARTS WATER SMOOTHLY` | `VISTO`: [contact sheet v1×v2](contact_sheet_ep14_v1_v2.png) col. 2 |
| F02 — barras proporcionais corretas e abaixo do trem | Barras cobriam o nariz de 50 pés e tinham larguras invertidas (`+10%` era 6× maior que `-15%`) | Trem reenquadrado acima; barras abaixo (`y0=1025`, atraso `>=0.20`) na mesma escala 0–35% (`-30%` = 0.86, `-15%` = 0.43, `+10%` = 0.29) | `VISTO`: [contact sheet v1×v2](contact_sheet_ep14_v1_v2.png) col. 5 |
| F04 — BOLT fora da parede do túnel + medidores 70 dB em keep-out | Gauge sobrepunha perna do BOLT dentro da parede de vidro do túnel | BOLT fora do portal na plataforma; cartões limpos de 92 dB vs 70 dB max (beat 5) e 68 dB < 70 dB (beat 11) abaixo da via | `VISTO`: [contact sheet v1×v2](contact_sheet_ep14_v1_v2.png) col. 1; frame `011` v2 |
| F08 — nariz curvo de 10 segmentos + vista explodida do 500-Series | Nariz facetado em 4 blocos sem decomposição das peças | Nariz suave em 10 segmentos + vista explodida no beat 8 (`50-FT KINGFISHER NOSE`, `AERODYNAMIC CANOPY`, `STEEL BOGIES`) sem rotular "EXPLODED VIEW" | `VISTO`: [contact sheet v1×v2](contact_sheet_ep14_v1_v2.png) col. 3; `cover_v2.png` |
| F03, F05, F06 & F07 — end-card limpa, setas rotuladas e semântica 3/3 | HUD residual, botões falsos `YES`/`NO`, callouts duplicados, setas sem rótulo e progresso de 8 barras | Zero HUD na end-card, `draw_comment_prompt_card`, `callout: null`, setas rotuladas (`COMPRESSED AIR PISTON`, `BLUNT NOSE = PLUNGER`), progresso 3/3 ciano | `VISTO`: [contact sheet v1×v2](contact_sheet_ep14_v1_v2.png) col. 6; frame `003` v2 |

## O que ainda falta
| ID | Status | Por que não foi resolvido | Próximo passo |
|---|---|---|---|
| F09 (L4) | INFORMATIVO | Números clássicos do Shinkansen 500-Series (15 m ≈ 50 pés, 70 dB, −30% pressão, −15% energia, +10% velocidade) | Nenhuma ação |

## Regressões novas
- Nenhuma regressão detectada nos 12 frames extraídos nem na contact sheet (`VISTO`).

## Evidência técnica (saída crua anexada)
`pytest tests/test_config.py tests/test_visual_standards.py tests/test_publish.py -v` ([`evidence_ep14_pytest_v2.txt`](evidence_ep14_pytest_v2.txt)):
```
=================== 50 passed, 37 subtests passed in 27.68s ====================
```
QA ([`evidence_ep14_qa_v2.json`](evidence_ep14_qa_v2.json), gerado por `cts_factory.cli qa`):
```
passed: true · violations: [] · 1080x1920 · 30 fps · h264/aac 48 kHz stereo · 16,837,781 bytes
duration_s: 77.533 · integrated_lufs: -14.8 · lra_lu: 2.8 · true_peak_dbtp: -1.4 · silence_gap_count: 0
cover_size: [1080, 1920] · cover_1x1_std: 70.41 · script_format_clean: true
```
Performance do render (`MEDIDO`): `2326 frames · 430.33 s · 5.41 fps`.

## Não verificado
- **Modo local na Fase 3:** movimento real do morph do nariz, mergulho do martim-pescador, propagação da onda de pistão e qualidade subjetiva do áudio/sincronia em celular real não foram avaliados.

## Candidatos a regra para a skill
| Regra proposta (frase imperativa) | Tipo | Código | Evidência neste episódio | Nº de eps |
|---|---|---|---|---|
| Barras em `draw_comparison_bars` devem usar escala proporcional consistente com os valores exibidos (nunca barra menor para número maior). | DURA (teste de monotonicidade/proporção) | L1 | F02 | 1 (L1 = promoção obrigatória) |
| Superfícies de água/vidro translúcido nunca podem usar bloco emissivo espesso que apague o objeto principal; usar linha fina (`<= 0.03`) e alpha suave. | DURA | G4/L2 | F01 | 1 (reforça regra de água translúcida) |
| Zerar `callout` em `script.json` quando houver barra de telemetria + placa de capítulo. | DURA | G1 | F05 | 4 (ep11–ep14) |
| Remover HUD e botões falsos (`draw_cta_buttons`) da end-card; usar `draw_comment_prompt_card` fora do BOLT. | DURA | G8/G3 | F03 | 4 (ep11–ep14) |
| Toda seta 3D (`add_arrow_3d`) deve ter rótulo ancorado dentro de `x <= 852`. | DURA | G2 | F06 | 4 (ep11–ep14) |
| Colocar painéis de medidores e barras comparativas na zona inferior livre (`y >= 1020`), reenquadrando o 3D acima e revelando com atraso `>= 0.20`. | DURA | G3 | F02, F04 | 3 (ep11, ep12, ep14) |
| Abrir explicações de mecanismo/estrutura com vista explodida (sem escrever "EXPLODED VIEW") e close-ups nítidos parte por parte. | DURA | L2/G4 | F08 | 4 (ep11–ep14) |
