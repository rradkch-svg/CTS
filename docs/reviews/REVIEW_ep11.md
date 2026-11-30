# REVIEW ep11 — Why a 15,360 RPM Drill Doesn't Snap Your Wrist
- Versão revisada: **v3** (commit `85d2f0b`, Sprint 1) · 68.77 s · 1080×1920 · 30 fps · Modo do reel-watch: **gemini** (`gemini-3.7-flash`; o 3.8 falhou e o fallback usou o 3.7) — vê áudio e movimento, mas é um modelo, não uma medição.
- Evidência usada: análise Gemini do vídeo inteiro, transcrição Gemini, 12 frames de checagem (frames 001, 003, 004, 008, 009, 011 lidos por mim em alta; 008/013/016 da rodada anterior), `script.json`, código `ep11_*.py`, `qa_report.json` (ffprobe/ebur128).
- Não avaliado nesta revisão: movimento fino (easing, serrilhado, sincronia boca/legenda), qualidade do áudio além da transcrição, frames 002/005/006/007/010/012 (só OCR), legibilidade em celular real.

## Achados
| ID | Código | Tempo | Gravidade | Verificação | Evidência | Correção proposta |
|---|---|---|---|---|---|---|
| F01 | L2 | 0:44–0:56 | grave | VISTO | Narração: "those **numbered** rings". Frame 009: o colar não tem número nenhum; só o chip "DIAL SETTING 4" no HUD. | Marcar números (1…N) no colar, ancorados na peça (projeção 3D→2D). |
| F02 | L2 | 0:21–0:37 | grave | VISTO + código (`_add_planetary_closeup`, 14 caixas soltas) | Narração: "toothed outer **ring**". O anel aparece como 14 blocos escuros separados ao redor, sem dentes internos. | Anel contínuo (segmentos encostados) com dentes internos engrenando nos planetas. |
| F03 | L2/L3 | 0:27–0:37 | grave | VISTO + código | Narração: "**Two stages**… sixteen times". Só um estágio é desenhado. | **ABERTO — depende de pergunta Q2** (razão de cada estágio). Não inventar 4:1×4:1. |
| F04 | L5 | 0:00–0:08 | grave | VISTO | Hook falado/legenda: "A 15,360 RPM **drill**"; depois "15,360 **motor** RPM → 960 **bit** RPM". O mesmo número é "da furadeira" no início e "do motor" depois. | **ABERTO — pergunta Q1** (decisão do humano). |
| F05 | G6 | 0:37–0:44 e 0:56–1:02 | médio | VISTO | Frame 008: barra de progresso "2/3" pintada de **vermelho** (progresso ≠ falha). Frame 011: "BIT 960 RPM" e "MOTOR 15K -> BIT 960" em **verde** — leitura numérica fora do ciano definido na regra E3 do Sprint 1. | Progresso sempre ciano; números sempre ciano. |
| F06 | G2 | 0:00–0:08, 0:37–0:44 | médio | VISTO | Frames 001/008: seta vermelha grande sem legenda. | Rótulo "KICKBACK" ancorado na seta. |
| F07 | G9/G4 | 0:08–0:21, 0:44–0:50, 0:00, 0:37 | médio | VISTO | Frames 003/004/009: mandril e garras cortados na borda direita; frames 001/008: bloco de madeira colado/cortado na borda direita. | Recentralizar a câmera/peça nesses planos. |
| F08 | G7 | 0:08–0:21, 0:44–0:50 | médio | VISTO | Frames 003/004/009: ~30–35 % inferior da tela vazio. | **Possível PARCIAL**: dependente de legenda (y≈1410). |
| F09 | G11 | 0:00, 0:37 | menor | VISTO | Frames 001/008: mão esquerda do BOLT encostada/cortada em x=0. BOLT ausente nos passos 1, 2 e 3a. | Deslocar o BOLT para dentro da margem. |
| F10 | G4/L2 | 0:14–0:21 | menor | VISTO | Frame 004: "copper coils" são dois cilindros laranja lisos, sem enrolamento. | Não corrigido nesta rodada (custo alto); registrar. |
| F11 | G1 | 1:02–1:08 | menor | VISTO | Frame 016: legenda "COMMENT YES OR NO" **e** cartão "COMMENT "YES" OR "NO" BELOW" dizem o mesmo. | Suprimir uma das duas na end-card. |
| F12 | L1 | 0:08 | menor | CONTA | Falado "a thousand times"; HUD "1024X". 1024 ≠ 1000. | **ABERTO — pergunta Q4.** |
| F13 | L4 | 0:14, 0:27 | médio | NÃO VERIFICADO | "faster than Formula One": sem fonte escrita no repositório. "16× torque": é o valor **ideal** (sem perdas de engrenagem; CONTA: 960×16 = 15 360 ✔). | **ABERTO — pergunta Q3.** |
| F14 | A1 | 0:56 | menor | MEDIDO (script) | O `reel-watch` **local** (Whisper) transcreveu "18,360"; o Gemini transcreveu "15,360"; `script.json` b09 diz "15,360". Divergência da ferramenta, não do vídeo. | Nenhuma; anotar. |
| F15 | R2 | 0:08–0:21 | menor | NÃO VERIFICADO | Dois planos longos parecidos; só movimento real confirma. | Revisão no celular. |

## O que está bom (manter)
- Hook em 0 s: pergunta + BOLT em tensão + seta de risco (frame 001).
- Pergunta → resposta com atraso nas barras 16:1 (frame 008 da rodada anterior) e **uma mensagem por fato** (sem callouts flutuantes).
- Progresso 1/3·2/3·3/3 mapeia os 3 passos narrados ("Step one/two/three" no áudio, transcrição Gemini).
- Contraste claro entre cena de risco (vermelho/roxo) e cena segura (verde).
- Áudio: QA `-14.5 LUFS`, `-1.3 dBTP`, 0 lacunas de silêncio (MEDIDO, `qa_report.json`).

## Pendências do ep11 vindas do Sprint 1 (checadas, sem presumir)
- **Limiares de texto:** o teste `test_sprint1_semantic_tokens_progress_and_end_card_lints` verifica se o texto cabe numa caixa (`bb[2]-bb[0] <= 670/186/346/430`). É um **proxy** de tamanho de fonte, **não** mede px de fonte diretamente. Rebaixado de "medido" para **proxy**.
- **"0 sobreposição / 0 dentes tampados":** **não existe teste automático** para isso. Era `VISTO`, não `MEDIDO`.
- **Cor "16X TORQUE":** nas barras agora é ciano (VISTO frame 008 da rodada anterior); o vermelho só aparece no risco. Mas F05 mostra que a regra ainda vaza (verde em número; progresso vermelho).
- **Barra 3 segmentos:** representa os 3 passos narrados (ver acima).

## Perguntas para o humano
- **Q1.** O hook deve dizer "motor" em vez de "drill" (ex.: "A 15,360 RPM **motor** can snap your wrist")? Isso exige regenerar o áudio (TTS). Hoje o 15,360 só é rotulado **MOTOR** no HUD/capa.
- **Q2.** Qual a razão de cada estágio planetário (4:1 × 4:1)? Posso mostrar 2 estágios se você confirmar.
- **Q3.** Manter "faster than Formula One"? Há fonte que você aceita (limite 15 000 rpm da F1 vs 15 360 rpm)?
- **Q4.** "a thousand times" vs "1024X": trocar o HUD para "~1000X" ou manter?
