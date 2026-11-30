# REVIEW ep13 — How a 20,000-Ton Sub SINKS On Command
- Versão revisada: **v1** (commit `ca9e033`, pré-Sprint 1) · `77.56 s` · `1080×1920` · `30 fps` · Modo do reel-watch: **gemini** (`gemini-3.5-flash`, fixado via `REEL_GEMINI_MODEL`) — vê áudio e movimento, mas é um modelo, não uma medição.
- Evidência usada: análise Gemini do vídeo inteiro (`reels/20261130-123807_ep13_nuclear_submarine_ballast_e3e8`), frames em alta (`001`, `003`, `005`, `007`, `009`, `012`), `script.json`, código `ep13_nuclear_submarine_ballast.py`, `qa_report.json`.
- Não avaliado nesta revisão: suavidade fina de movimento, qualidade subjetiva do áudio além da transcrição e legibilidade em celular real.

## Achados
| ID | Código | Tempo | Gravidade | Verificação | Evidência | Correção proposta |
|---|---|---|---|---|---|---|
| F01 | G3/G11 | 0:00–0:06 | grave | VISTO (frame 001) | O título do hook `SINKS IN SECONDS.` sobrepõe o topo do capacete do BOLT na torre; a hélice traseira está cortada em `x = 0`. | Baixar o enquadramento do submarino no hook e afastar câmera para que hélice e BOLT fiquem 100% dentro da margem e abaixo de `y = 600`. |
| F02 | L2/G4 | 0:13–0:35, 0:51–1:05 | grave | VISTO (frames 003, 005, 009) + código | O vídeo reutiliza o mesmo plano lateral distante em quase todos os beats; tanques de lastro parecem caixinhas azuis soltas, não há corte transversal do casco duplo mostrando válvulas de topo, aberturas de fundo nem os cilindros de 4.500 PSI expulsando a água. | Criar close-up animado em **corte transversal** do casco duplo (`_add_ballast_cross_section`) mostrando: (a) anel de lastro ao redor do casco de pressão; (b) válvulas superiores abrindo + ar saindo + água entrando por baixo; (c) cilindros de 4.500 PSI soprando ar dourado no topo e expulsando água pelo fundo. |
| F03 | G8/G1 | 1:10–1:17 | grave | VISTO (frame 012) | End-card mantém HUD residual (`SURFACE / DEPTH 000 FT`), botões falsos `YES`/`NO` sobre o BOLT e callout duplicado `YOUR CALL / YES OR NO`. | Suprimir HUD na end-card, trocar `draw_cta_buttons` por `draw_comment_prompt_card` ao lado do BOLT e zerar `callout` em `script.json`. |
| F04 | G3 | 0:51–0:59 | grave | VISTO (frame 009) | Gauge `AIR FLASKS 4,500 PSI` cobre totalmente o tanque de lastro dianteiro e a seta de purga direita. | Remover gauge sobreposto e mostrar leitura/rotulagem ancorada fora das peças no close-up do sopro de 4.500 PSI. |
| F05 | L2/G4 | 0:06–0:13 | médio | VISTO (frame 002) + diretriz do usuário | Sem vista explodida do casco duplo antes da explicação parte por parte. | Substituir beat 2 por **vista explodida vertical** das camadas do submarino (`CONNING SAIL`, `TOP VENT VALVES`, `OUTER HULL`, `BALLAST TANKS`, `PRESSURE HULL`, `4,500 PSI FLASKS`) com placa `WHAT'S INSIDE?` (sem rotular "EXPLODED VIEW"). |
| F06 | G1 | 0:06–1:10 | médio | VISTO (frames 003–012) + `script.json` | Caixas `callout` flutuantes duplicam a barra de telemetria e a placa de capítulo em todos os beats. | Definir `callout: null` em todos os 12 beats de `script.json`. |
| F07 | G2 | 0:20–0:35, 0:51–1:05 | médio | VISTO (frames 005, 009) | Setas 3D de ar, água, empuxo e purga completamente sem rótulos. | Ancorar rótulos com `draw_anchored_label` em todas as setas de fluxo e força. |
| F08 | G6/L3 | 0:06–1:10 | médio | VISTO (frames 003–012) | Barra de progresso antiga (8 barras), círculo de passo vermelho e números neutros (`180 FT`, `620 FT`, `4,500 PSI`) em verde. | Migrar para barra de 4 passos sempre ciano e tokens semânticos Sprint 1 (números em ciano; alerta/seguro só em placas/status). |
| F09 | G9/G4 | 0:00–1:10 | médio | VISTO (frames 001, 003, 005, 007, 009) | Hélice cortada na borda esquerda `x = 0`; torre é um cubo liso e os lemes de profundidade (beat 7) são um retângulo branco minúsculo sem fluxo hidrodinâmico visível. | Recuar câmera/recentralizar submarino, melhorar geometria da torre/leme de cauda e criar close-up dos lemes de profundidade com linhas de fluxo de água no beat 7. |
| F10 | L4 | 0:00–1:10 | menor | CONTA / referência | 20.000 toneladas (classe Ohio submersa ~18.750 t), 800 pés profundidade operacional (~240 m) e ar de alta pressão 4.500 PSI (~310 bar) são compatíveis com submarinos nucleares modernos. | Manter valores. |

## O que está bom (manter)
- Gradiente oceânico limpo (sem grade preta flutuando no fundo do mar).
- Narrativa clara em 4 passos (tanques → válvulas de topo → lemes → sopro de emergência 4.500 PSI sem eletricidade).
- Áudio dentro do padrão (`MEDIDO`, `qa_report.json`): `-14.5 LUFS`, `LRA 2.9 LU`, `-1.0 dBTP`, `0` lacunas de silêncio, `77.56 s`.
