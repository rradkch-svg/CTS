# Teste de Aceitação — Skill `shorts-factory` v2.0.0 (`ep11 v6`)

> Conforme a Fase 5 do briefing: consolidação única de `MDA_11`–`MDA_15` na skill [`.agents/skills/shorts-factory/SKILL.md`](../../.agents/skills/shorts-factory/SKILL.md) (`v2.0.0`), criação dos testes automatizados correspondentes em [`tests/test_visual_standards.py`](../../tests/test_visual_standards.py) e re-renderização limpa de 1 episódio (**ep11 v5 → v6**, preservando `v3`, `v4`, `v5`) para validação.
>
> **Status:** `AGUARDANDO APROVAÇÃO HUMANA NO CELULAR` (a skill só é considerada validada após revisão humana no celular).

---

## 1. Consolidação das regras (`MDA_11`–`MDA_15` → `SKILL.md` v2.0.0)

Critério aplicado: promovidas **apenas** regras recorrentes em `>= 2` episódios ou erros lógicos/factuais (`L1, L2, L4, L5`) / interface enganosa (`G8`), separadas em **Regras Duras** (com teste automatizado) e **Diretrizes** (sem teste), sem apagar regras da v1.0 sem justificativa escrita.

| Regra v2.0 | Tipo | Código | Origem (`MDA`) | Teste automatizado correspondente |
|---|---|---|---|---|
| **H-05** — `callout: null` nos scripts `ep11+` (zero caixa flutuante duplicada) | DURA | `G1` | 5/5 eps (`ep11`–`ep15`) | `test_ep11_plus_zero_duplicate_callouts_honest_cta_and_no_exploded_view_plaque` |
| **H-06** — End-card honesta (`draw_comment_prompt_card`), zero `draw_cta_buttons` em `ep11+` e zero HUD residual na `verdict_cta_card` | DURA | `G8/G3` | 5/5 eps (`ep11`–`ep15`) | `test_ep11_plus_zero_duplicate_callouts_honest_cta_and_no_exploded_view_plaque` + `test_ep11_plus_verdict_cta_card_zero_residual_telemetry_hud` |
| **H-07** — Toda seta 3D (`add_arrow_3d`) com rótulo ancorado dentro de `x = 48..852` (`draw_anchored_label`) | DURA | `G2` | 5/5 eps (`ep11`–`ep15`) | `test_ep11_plus_zero_duplicate_callouts_honest_cta_and_no_exploded_view_plaque` + `test_v2_hud_invariants_cyan_progress_zero_track_and_anchored_label_safe_zone` |
| **H-08** — Progresso em segmentos sempre ciano (`info`) mesmo em beats `danger`; leitura numérica neutra em ciano | DURA | `G6` | 5/5 eps (`ep11`–`ep15`) | `test_v2_hud_invariants_cyan_progress_zero_track_and_anchored_label_safe_zone` |
| **H-09** — Vista explodida antes de close-ups animados parte por parte, **nunca** escrevendo `"EXPLODED VIEW"` na tela | DURA | `L2/G4` | 5/5 eps (`ep11`–`ep15`) + diretriz direta do usuário | `test_ep11_plus_zero_duplicate_callouts_honest_cta_and_no_exploded_view_plaque` (lint literal) + rubrica `L2/G4` |
| **H-10** — Contagens 3D exatas, barras proporcionais na mesma escala e trilha estritamente vazia (`0.0`) para valores zero | DURA | `L1` | `ep14` F02, `ep15` F01 & F03 (`L1` = promoção obrigatória) | `test_v2_hud_invariants_cyan_progress_zero_track_and_anchored_label_safe_zone` |
| **H-11** — Painéis comparativos/medidores na zona inferior livre (`y >= 1020`) com atraso `>= 0.20` | DURA | `G3` | 4/5 eps (`ep11, ep12, ep14, ep15`) | `test_ui_primitives_respect_right_safe_zone` + `test_pressure_gauge_text_strictly_inside_dial` |
| **Diretrizes** (polimento uint8 `_polish_frame`, água translúcida fina, enquadramento `>= 55%` sem encolher, faixas Y fixas em labels dinâmicos, `REEL_GEMINI_MODEL=gemini-3.5-flash` com fallback `local`) | DIRETRIZ | estética/processo | `ep11`–`ep15` | Sem teste automatizado (inspeção visual) |

> **Nota sobre regra preservada da v1.0:** `draw_cta_buttons` foi **mantida** exclusivamente para o legado já entregue `ep01–ep10` e **substituída** em `ep11+` por `draw_comment_prompt_card` (`H-06`) por conta de botões falsos não clicáveis (`G8`, 5/5 episódios), documentado no Changelog da `SKILL.md` v2.0.0.

---

## 2. Episódio de aceitação — `ep11 v5 → v6`

Versões preservadas intactas em `episodios/ep11_cordless_drill_planetary_gear/`: `_v3.mp4`, `_v4.mp4`, `_v5.mp4`, `_v6.mp4` (`cover_v3..v6.png`; arquivos sem sufixo = `v6`).

### Regressões da v5 corrigidas na v6 (`VISTO` na [contact sheet v5×v6](contact_sheet_ep11_v5_v6.png) e `cover_v6.png`)
| Item (`MDA_11`) | Antes (v5) | Depois (v6) | Status / Evidência |
|---|---|---|---|
| **R3** (end-card sobre BOLT) | `USE A DRILL WITH NO CLUTCH?` atravessava o tronco/pernas do BOLT | BOLT livre à esquerda; `FOLLOW FAILSAFE LAB` + cartão de comentário empilhados à direita (`x=368..852`) | **RESOLVIDO** (`VISTO`: col. 6 contact sheet; `MEDIDO`: zero HUD residual) |
| **R4** (`SPRING` × `DIAL` no beat 7) | Tag `SPRING` girava e colidia sobre a tag `DIAL` | `BALL`, `SPRING` e `DIAL` em 3 faixas fixas separadas com leader lines limpas | **RESOLVIDO** (`VISTO`: col. 4 contact sheet + frame `009.jpg` v6) |
| **R5** (banner sobre BOLT no beat 8) | `TOO MUCH TORQUE: BALLS POP OUT` cruzava o peito do BOLT | BOLT acenando limpo à esquerda; `1 2 3 4 5`, `BALLS POP OUT & SLIP!` e `CLICK!` alinhados à direita sem toque | **RESOLVIDO** (`VISTO`: col. 5 contact sheet + frame `010.jpg` v6) |
| **R6** (legenda nos beats 2–3) | Legenda cruzava tronco do BOLT (beat 2) e base da bateria (beat 3) | Bateria acima da legenda (beat 3); BOLT elevado no beat 2 (legenda ainda tangencia de leve o tornozelo direito no t=11.5s) | **RESOLVIDO no beat 3 / PARCIAL menor no beat 2** (`VISTO`: cols. 1–2 contact sheet) |
| **R7** (capa `cover_v5.png`) | Mão esquerda do BOLT em `x=0`, eixo à direita e pílula cruzando bateria | BOLT, furadeira em corte e eixo 100% dentro das margens com folga do título e da pílula inferior | **RESOLVIDO** (`VISTO`: `cover_v6.png`; `MEDIDO`: `cover_1x1_std: 56.07`) |
| **H-07 / H-10** (padronização v2.0) | Helper privado `_draw_anchored_label`; barra 1× estava em `0.12` (2× acima da proporção 1:16) | Migrado para `draw_anchored_label` compartilhado; barra 1× vs 16× na proporção exata `0.0625` vs `1.0` e anel da engrenagem com folga acima do painel | **RESOLVIDO** (`MEDIDO`: `test_ep11_plus_...` + `VISTO`: col. 3 contact sheet) |

### Pendências de decisão humana mantidas intocadas (`Q1–Q4`)
- Conforme o briefing, nenhum item dependente de decisão humana (**Q1** `15,360 RPM drill` vs `motor`, **Q2** razão dos 2 estágios planetários, **Q3** fonte "faster than Formula One", **Q4** `a thousand` vs `1024X`) foi alterado sem sua resposta.

---

## 3. Evidência técnica (saída crua anexada)

`pytest tests/test_config.py tests/test_visual_standards.py tests/test_publish.py -v` ([`evidence_ep11_pytest_v6.txt`](evidence_ep11_pytest_v6.txt)):
```
tests/test_visual_standards.py::test_ep11_plus_zero_duplicate_callouts_honest_cta_and_no_exploded_view_plaque PASSED [ 66%]
tests/test_visual_standards.py::test_v2_hud_invariants_cyan_progress_zero_track_and_anchored_label_safe_zone PASSED [ 67%]
tests/test_visual_standards.py::test_ep11_plus_verdict_cta_card_zero_residual_telemetry_hud PASSED [ 69%]
=================== 53 passed, 37 subtests passed in 31.35s ====================
```

QA técnico ([`evidence_ep11_qa_v6.json`](evidence_ep11_qa_v6.json), gerado por `cts_factory.cli qa`):
```
passed: true · violations: [] · 1080x1920 · 30 fps · h264/aac 48 kHz stereo · 24,863,749 bytes
duration_s: 68.767 · integrated_lufs: -14.5 · lra_lu: 2.2 · true_peak_dbtp: -1.4 · silence_gap_count: 0
cover_size: [1080, 1920] · cover_1x1_std: 56.07 · script_format_clean: true
```

Performance do render (`MEDIDO`): `2063 frames · 497.81 s · 4.14 fps` (vs `28.7 min / 1.2 fps` na v5 antes da otimização do engine — **3,46× mais rápido**, `CONTA`).

Modo do `/reel-watch` independente na v6: **local** (`whisper small + rapidocr`, fallback automático após timeout de 130 s no Gemini — `reels/20261130-141737_ep11_cordless_drill_planetary_gear_v6_fca8`).

## 4. Não verificado (revisão no celular)
- Movimento contínuo da vista explodida, rotação do motor/planetas, clique das esferas no clutch, sincronia fina voz/legenda e qualidade subjetiva do áudio em celular real (`NÃO VERIFICADO` pelo modo local).
