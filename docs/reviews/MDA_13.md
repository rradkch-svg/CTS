# MDA_13 — ep13 (How a 20,000-Ton Sub SINKS On Command)

## Resumo
- Versão **v1 → v2** (v1 preservada em `episodios/ep13_nuclear_submarine_ballast/ep13_nuclear_submarine_ballast_v1.mp4` + `cover_v1.png`; v2 em `..._v2.mp4` + `cover_v2.png`; `.mp4` sem sufixo = v2).
- Modo do reel-watch: Fase 1 = **gemini** (`gemini-3.5-flash`); Fase 3 = **local** (`whisper small + rapidocr`, fallback automático após timeout de 130 s no Gemini — ver `reels/20261130-131810_ep13_nuclear_submarine_ballast_v2_cfa0`). Como o modo da Fase 3 foi `local`, movimento e qualidade subjetiva do áudio estão marcados como `NÃO VERIFICADO`.
- Achados (itens ainda abertos/parciais / total de 10):

| Gravidade | Antes (v1) | Depois (v2) |
|---|---|---|
| grave | 4 | 0 (F01, F02, F03, F04 **RESOLVIDOS**) |
| médio | 5 | 0 (F05, F06, F07, F08, F09 **RESOLVIDOS**) |
| menor | 1 | 1 informativo (F10: valores compatíveis com classe Ohio / 4.500 PSI) |
| **Resolvidos por completo** | – | **9** (F01–F09) |
| **Regressões novas** | – | **1 menor** (R1 abaixo) |

## Melhores ganhos (máx. 5)
| Ganho | Antes (v1) | Depois (v2) | Evidência |
|---|---|---|---|
| F02 & F04 — corte transversal animado do casco duplo + sopro de 4.500 PSI sem gauge sobreposto | Mesmo submarino lateral distante em 10 beats; caixinhas azuis; gauge tampava o tanque dianteiro | Anel transversal completo com casco externo, tanques crescentes, casco de pressão com BOLT dentro, válvula superior abrindo + ar subindo + água inundando por baixo, e cilindros 4.500 PSI expulsando água sem sobreposição | `VISTO`: [contact sheet v1×v2](contact_sheet_ep13_v1_v2.png) colunas 3–5; frame `010` v2 |
| F05 — vista explodida vertical sem rotular a técnica | Submarino inteiro repetido no beat 2 | Vista explodida vertical com 6 camadas (`DIVING PLANES`, `TOP VENT VALVES`, `OUTER HULL`, `BALLAST TANKS`, `PRESSURE HULL`, `4,500 PSI FLASKS`) e placa `WHAT'S INSIDE?` | `VISTO`: [contact sheet v1×v2](contact_sheet_ep13_v1_v2.png) coluna 2 |
| F01 & F09 — hook, capa e lemes sem cortes nem colisão no capacete | Título `SINKS IN SECONDS.` cobria o capacete do BOLT; hélice cortada em `x=0` em todos os planos | BOLT e hélice 100% dentro da margem; onda oceânica contínua; lemes de profundidade inclináveis com linhas de fluxo `WATER FLOW` no beat 7; `cover_v2.png` centralizada | `VISTO`: [contact sheet v1×v2](contact_sheet_ep13_v1_v2.png) col. 1; `cover_v2.png`; frames `007`, `011` v2 |
| F03, F06 & F08 — end-card limpa e semântica Sprint 1 | HUD residual, botões falsos `YES`/`NO` sobre BOLT, callouts duplicados, números verdes | Zero HUD na end-card, `draw_comment_prompt_card` ao lado do BOLT, `callout: null`, progresso 4/4 ciano e números ciano | `VISTO`: [contact sheet v1×v2](contact_sheet_ep13_v1_v2.png) col. 6 |
| F07 — todas as setas 3D rotuladas | Setas soltas sem legenda | Rótulos ancorados (`AIR ESCAPES UP`, `SEAWATER FLOODS IN`, `BUOYANCY (UP)`, `WEIGHT (DOWN)`, `4,500 PSI AIR FLASKS`, `WATER BLASTED OUT`, `WATER FLOW`) dentro de `x <= 852` | `VISTO`: frames `003`–`010` v2 |

## O que ainda falta
| ID | Status | Por que não foi resolvido | Próximo passo |
|---|---|---|---|
| F10 (L4) | INFORMATIVO | Ordem de grandeza compatível com submarinos nucleares modernos | Nenhuma ação |

## Regressões novas
- **R1 (G3, menor, `VISTO` contact sheet col. 5 e frame `010` v2):** nos beats 9 e 10 (`0:55` e `1:01`), a legenda inferior (`FOUR THOUSAND FIVE HUNDRED` / `SEAWATER OUT THE BOTTOM`) cruza a ponta inferior da seta azul de purga de água em `y ≈ 1410`.

## Evidência técnica (saída crua anexada)
`pytest tests/test_config.py tests/test_visual_standards.py tests/test_publish.py -v` ([`evidence_ep13_pytest_v2.txt`](evidence_ep13_pytest_v2.txt)):
```
=================== 50 passed, 37 subtests passed in 27.60s ====================
```
QA ([`evidence_ep13_qa_v2.json`](evidence_ep13_qa_v2.json), gerado por `cts_factory.cli qa`):
```
passed: true · violations: [] · 1080x1920 · 30 fps · h264/aac 48 kHz stereo · 15,371,046 bytes
duration_s: 77.562 · integrated_lufs: -14.6 · lra_lu: 3.0 · true_peak_dbtp: -1.4 · silence_gap_count: 0
cover_size: [1080, 1920] · cover_1x1_std: 50.87 · script_format_clean: true
```
Performance do render (`MEDIDO`): `2327 frames · 468.92 s · 4.96 fps`.

## Não verificado
- **Modo local na Fase 3:** movimento real da subida/descida do nível de água nos tanques, bolhas saindo da válvula superior, inclinação dos lemes, emergência/emersionamento nas ondas e qualidade subjetiva do áudio/sincronia em celular real não foram avaliados pela ferramenta.

## Candidatos a regra para a skill
| Regra proposta (frase imperativa) | Tipo | Código | Evidência neste episódio | Nº de eps |
|---|---|---|---|---|
| Zerar `callout` em `script.json` quando já houver barra de telemetria + placa de capítulo. | DURA | G1 | F06 | 3 (ep11–ep13) |
| Remover barra de telemetria e botões falsos (`draw_cta_buttons`) da end-card; usar `draw_comment_prompt_card` fora do BOLT. | DURA | G8/G3 | F03 | 3 (ep11–ep13) |
| Toda seta 3D (`add_arrow_3d`) deve ter rótulo ancorado dentro de `x <= 852`. | DURA | G2 | F07 | 3 (ep11–ep13) |
| Abrir explicações de mecanismo interno com vista explodida (sem escrever "EXPLODED VIEW") seguida de close-ups em corte animado mostrando causa e efeito. | DURA | L2/G4 | F02, F05 | 3 (ep11–ep13) |
| Progresso em segmentos sempre ciano e números neutros sempre ciano. | DURA | G6 | F08 | 3 (ep11–ep13) |
| Nunca deixar o título do hook (`y = 300..520`) nem a legenda inferior (`y ≈ 1380..1440`) sobrepor capacete do BOLT ou pontas de setas verticais. | DURA (keep-out vertical) | G3/G11 | F01, R1 | 3 (ep11–ep13) |
| Nenhuma extremidade do objeto principal (ex.: hélice, mandril, parede) pode ser cortada em `x = 0` ou `x = 1080`. | DURA | G9 | F01, F09 | 3 (ep11–ep13) |
