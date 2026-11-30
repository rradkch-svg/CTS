# MDA_11 — ep11

## Resumo
- Versão **v3 → v4** (v3 preservada em `episodios/ep11_cordless_drill_planetary_gear/ep11_cordless_drill_planetary_gear_v3.mp4`; v4 em `..._v4.mp4`; o `.mp4` sem sufixo = v4).
- Modo do reel-watch: **gemini** nas duas fases (v3: `gemini-3.7-flash`; v4: `gemini-3.5-flash`, rodada independente do zero). **Os modelos são diferentes**, então a comparação de texto entre as duas análises tem ressalva. Os veredictos abaixo vêm dos **frames que eu li**, não só do texto do modelo.
- Achados (itens ainda não resolvidos / total de 15):

| Gravidade | Antes (v3) | Depois (v4) |
|---|---|---|
| grave | 4 | 4 (2 PARCIAL, 2 ABERTO) |
| médio | 5 | 3 (1 PARCIAL, 2 ABERTO) |
| menor | 6 | 4 (1 PARCIAL, 2 ABERTO, 1 NÃO VERIFICADO) + 1 não aplicável (F14) |
| **Resolvidos por completo** | – | **3** (F05, F06, F11) |
| **Regressões novas** | – | **3** (ver abaixo) |

> Resultado honesto: nenhum achado **grave** foi resolvido por completo; 3 dos 4 graves dependem de decisão sua ou de modelagem 3D que não fiz.

## Melhores ganhos (máx. 5)
| Ganho | Antes | Depois | Evidência |
|---|---|---|---|
| F01 — "numbered rings" agora tem números visíveis (1 2 3 **4** 5, o 4 destacado = `DIAL SETTING 4`) | Colar sem número algum | Placa com 1–5 ligada ao colar por leader line | `VISTO`: [contact sheet](contact_sheet_ep11_v3_v4.png), coluna 3. Ressalva: os números estão numa placa ligada ao colar, **não gravados no colar** → PARCIAL |
| F02 — anel externo contínuo e dentado | 14 blocos soltos | 36 segmentos contíguos + 24 dentes internos | `VISTO` frame 005 da v4 (reel `…_v4_96dd/frames/005.jpg`). Ressalva: planetas e dentes do anel ainda não se encaixam visivelmente → PARCIAL |
| F05 — uma cor, um significado | Progresso "2/3" **vermelho** num beat de risco; `BIT 960 RPM` em verde | Progresso sempre ciano; números sempre ciano | `VISTO` contact sheet colunas 2 e 4. Alteração em `primitives.py` (`prog_col`) |
| F06 — seta de kickback sem legenda | Seta vermelha solta | Rótulo "KICKBACK" ancorado | `VISTO` contact sheet colunas 1 e 2; OCR da v4 lê `KICKBACK` nos frames 001 e 008 |
| F11 — dupla chamada de comentário | Legenda e cartão com o **mesmo texto** | Cartão agora diz "ANSWER IN THE COMMENTS" | `VISTO` frame 012 da v4. Ressalva: a *ideia* ainda aparece duas vezes (legenda + cartão) |

## O que ainda falta
| ID | Status | Por que não foi resolvido | Próximo passo |
|---|---|---|---|
| F03 (L2/L3, "two stages", só 1 desenhado) | ABERTO | Depende da **Q2** (razão de cada estágio) | Você responder Q2 |
| F04 (L5, "15,360 RPM **drill**" vs "motor") | ABERTO | **Q1**: exige regenerar o áudio (TTS) | Você decidir |
| F01 | PARCIAL | Números numa placa, não no colar | Gravar números na geometria do colar |
| F02 | PARCIAL | Dentes do anel não engrenam visivelmente com os planetas | Aumentar raio dos planetas / reduzir o anel |
| F07 (G9/G4, peças na borda direita) | PARCIAL | Mandril e madeira agora **cabem no quadro**, mas a madeira ainda passa de x=855 (zona da UI do app); medição por pixel **não feita** | Teste automático de bounding box por beat |
| F08 (G7, espaço vazio embaixo) | ABERTO — **piorou** | Ao encolher a cena para caber, o vazio inferior aumentou | Reenquadrar com a peça maior e deslocada para baixo, sem colidir com a legenda (y≈1410) |
| F09 (G11, BOLT cortado) | PARCIAL | Hook corrigido (mão dentro da margem); no beat 8 o braço esquerdo encosta em x=0 | Mover BOLT +0,2 no `clutch_slip_click` |
| F10 (bobinas de cobre lisas) | ABERTO | Custo de modelagem alto | Bobina enrolada via `add_coil_spring` ao redor do rotor |
| F12 (L1, "a thousand" vs 1024X) | ABERTO | **Q4** | Você decidir |
| F13 (L4, "faster than Formula One" / 16× ideal) | ABERTO | **Q3**, sem fonte aprovada | Você decidir |
| F15 (R2, ritmo de 0:08–0:21) | NÃO VERIFICADO | Só o movimento real confirma | Você assistir no celular |

## Regressões novas
- **R1 (G4/G7, `VISTO` + `CONTA`):** a cena ficou menor. Beat do colar: escala 1,06→0,98 e câmera z 5,8→6,6 ⇒ objeto ≈ (0,98/1,06)·(5,8/6,6) ≈ **0,81×** (−19 %, `CONTA`). Hook/no-clutch/final: z 7,6→8,0 (−5 %).
- **R2 (G11, `VISTO` frame 010 da v4):** no `clutch_slip_click` o braço esquerdo do BOLT encosta na borda esquerda (BOLT em x=−1,55 com câmera z=7,2).
- **R3 (G3, `VISTO`):** o cartão "USE A DRILL WITH NO CLUTCH?" cobre o tronco/pernas do BOLT na end-card (já existia na v3; **não** foi corrigido).

## Evidência técnica (saída crua anexada)
`pytest tests/test_config.py tests/test_visual_standards.py tests/test_publish.py -q` (arquivo: `docs/reviews/evidence_ep11_pytest.txt`):
```
................................... [ 70%]
...............                                                          [100%]
50 passed, 37 subtests passed in 27.99s
```
QA (`docs/reviews/evidence_ep11_qa_v4.json`, gerado por `cts_factory.cli qa`):
```
passed: true · violations: [] · 1080x1920 · 30 fps · h264/aac 48 kHz stereo
duration_s: 68.767 · integrated_lufs: -14.5 · lra_lu: 2.2 · true_peak_dbtp: -1.3 · silence_gap_count: 0
```
Notas: (a) os 50 testes **não cobrem** os achados F01, F02, F06 nem sobreposição/clipping por pixel — esses itens são `VISTO`; (b) o limitador de pico (`alimiter -1.6 dB`) foi aplicado ao áudio após o render (ver commit); (c) o QA desta v4 foi rodado **sem** `--with-reel-watch`; o reel-watch independente foi rodado separadamente (Gemini).

## Não verificado
- Movimento (easing, kickback, rotação dos planetas, giro do rotor), sincronia legenda/voz e qualidade do áudio além da transcrição.
- Legibilidade real no celular (os testes de tamanho de fonte são **proxy** por largura da caixa, não medem px).
- Frames 002/003/004/006/007 da v4 só por OCR.

## Candidatos a regra para a skill
| Regra proposta (frase imperativa) | Tipo | Código | Evidência neste episódio | Nº de eps |
|---|---|---|---|---|
| Cada afirmação verbal sobre a peça ("numbered", "toothed ring", "two stages") deve ter a feature **visível** no modelo 3D. | DURA (precisa de checklist por beat; teste = lista narração→feature) | L2 | F01, F02, F03 | 1 |
| Todo número do HUD deve declarar a grandeza (MOTOR/BIT) e coincidir com o texto falado; hook não pode chamar de "drill" o valor do motor. | DURA (teste de consistência `script.json` × HUD) | L1/L5 | F04, F12 | 1 |
| Toda seta/vetor 3D leva rótulo ancorado. | DURA (teste: `add_arrow_3d` exige label) | G2 | F06 | 1 |
| A barra de progresso nunca herda a cor de status (sempre ciano). | DURA (teste de cor dos segmentos) | G6 | F05 | 1 |
| Números em verde/vermelho só quando o *significado* é seguro/risco; leitura numérica sempre ciano. | DURA | G6 | F05 | 1 |
| Nenhuma peça-chave ou cenário cortado pela borda do quadro nem além de x=855 (exceto fundo). | DURA (bounding box por beat) | G9/G4 | F07, R1 | 1 |
| Ao reenquadrar para caber peças, manter a peça-chave ≥ 55 % da largura útil e preencher o terço inferior. | PREFERÊNCIA | G4/G7 | F08, R1 | 1 |
| Rodar o reel-watch fixando o **mesmo modelo** Gemini nas fases 1 e 3 (ou declarar a troca). | PREFERÊNCIA | processo | modelos 3.7 vs 3.5 | 1 |
| Em qualquer explicação de mecanismo interno, abrir com vista explodida (peças separadas no eixo com tags ancoradas, **sem** escrever "EXPLODED VIEW" na tela) e depois explicar parte por parte destacando a peça ativa e apagando as demais. | DURA (diretriz direta do usuário) | L2/G4 | ep11 v5 (beats 2–3) | 1 |
| Todo mecanismo chave (ex.: embreagem/clutch, trava, válvula) deve ter close-up animado mostrando causa e efeito entre as peças (ex.: esferas saindo dos encaixes e comprimindo molas), nunca só um disco/silhueta distante. | DURA (diretriz direta do usuário) | L2/G4 | ep11 v5 (beats 7–8) | 1 |
| Etiquetas 2D ancoradas em peças 3D que giram não podem colidir entre si nem cruzar o tronco do BOLT (usar faixas Y fixas ou separação garantida). | DURA (teste de bounding box de labels) | G3/G2 | ep11 v5 (R4, R5) | 1 |

---

## Atualização v4 → v5 (polimento gráfico + vista explodida + clutch animado)

### Resumo (v4 → v5)
- Versão **v4 → v5** (v3 e v4 preservadas intactas em `episodios/ep11_cordless_drill_planetary_gear/`; v5 em `ep11_cordless_drill_planetary_gear_v5.mp4` + `cover_v5.png`; `.mp4` sem sufixo = v5).
- Modo do reel-watch: **gemini** (`gemini-3.5-flash`, **mesmo modelo** usado na v4; rodada independente do zero em `reels/20261130-121922_ep11_cordless_drill_planetary_gear_v5_f16a`).
- O que mudou em relação à v4:
  1. **Polimento de engine (`renderer3d.py`, vale para todos os episódios futuros):** sombra projetada suave + halo AO (`_polish_frame`), unsharp leve, curva S + saturação, grão estático de estúdio e piscina de luz no piso (`add_floor_grid`).
  2. **Detalhamento 3D da furadeira (`ep11_*.py`):** cabo cônico suave de 20 segmentos (removidas ranhuras serrilhadas), 3 LEDs emissivos na bateria, aletas de resfriamento no motor, mandril recartilhado.
  3. **Vista explodida + foco parte por parte (beats 2 e 3):** beat 2 (`0:08–0:14`) agora abre em vista explodida vertical com eixo ciano tracejado e tags `MOTOR`, `GEARBOX`, `CLUTCH`, `CHUCK` dentro de `x <= 855`, placa **`WHAT'S INSIDE?`** (sem rotular "EXPLODED VIEW"). Beat 3 (`0:14–0:21`) destaca só o motor (`focus="motor"`) e esmaece as demais peças.
  4. **Close-up animado do clutch (beats 7 e 8):** substituiu o disco distante com molas por um mecanismo funcional em corte lateral (`_add_clutch_closeup`): disco amarelo do motor com 3 esferas + disco azul-cinza do lado da broca com 3 encaixes + 3 molas helicoidais + anel de ajuste (1–5). No beat 7 os discos giram travados enquanto o dial anda de `1 → 4` comprimindo as molas (`TIGHTER SPRING = HARDER TO SLIP`). No beat 8 o lado do motor gira (`MOTOR SIDE: SPINS`), o lado da broca trava (`BIT SIDE: STOPS`), as esferas saem dos encaixes (ficam verdes), empurram o disco/comprimem as molas e clicam no próximo encaixe (`TOO MUCH TORQUE: BALLS POP OUT` + `CLICK!`).

### Melhores ganhos v4 → v5 (máx. 5)
| Ganho | Antes (v4) | Depois (v5) | Evidência |
|---|---|---|---|
| Mecanismo do clutch inteligível (beats 7–8) | Disco pequeno distante com molas estáticas | Close-up 3D animado com 2 discos, 3 esferas, encaixes, molas comprimindo e dial andando `1 → 4` | `VISTO`: [contact sheet v4×v5](contact_sheet_ep11_v4_v5.png) colunas 4–5; frames `009.jpg` e `010.jpg` do reel-watch v5 |
| Vista explodida sem nomear a técnica (beat 2) + foco no motor (beat 3) | Furadeira horizontal inteira repetida nos beats 2 e 3 | Vista explodida vertical com tags `MOTOR`/`GEARBOX`/`CLUTCH`/`CHUCK` + placa `WHAT'S INSIDE?`; beat 3 isola o motor | `VISTO`: [contact sheet v4×v5](contact_sheet_ep11_v4_v5.png) colunas 2–3; frames `003.jpg` e `004.jpg` |
| Acabamento gráfico geral | Superfícies chapadas sem sombra de contato nem grade | Sombra/AO suave, piscina de luz no piso, curva S, cabo liso, LEDs na bateria, aletas no motor | `VISTO`: [contact sheet v4×v5](contact_sheet_ep11_v4_v5.png) todas as colunas; `cover_v5.png` |
| R2 da v4 resolvido (BOLT cortado no beat 8) | Braço esquerdo do BOLT encostado em `x = 0` | BOLT inteiro dentro da margem esquerda | `VISTO`: frame `010.jpg` do reel-watch v5 |
| F08 melhorado nos beats 2, 7 e 8 | ~35 % inferior vazio | Preenchido pela vista explodida vertical e pelo close-up do clutch + legendas de ação | `VISTO`: frames `003.jpg`, `009.jpg`, `010.jpg` |

### Regressões novas na v5 (honestas)
- **R4 (G3/G2, `VISTO` frame `009.jpg`, t=48.7s):** no beat 7 (`clutch_springs_balls`), a tag `SPRING` acompanha uma mola que gira (`spring_pts[0]`, `dy=-170`) e **colide/sobrepõe** a tag `DIAL` quando a mola passa pelo topo.
- **R5 (G3, `VISTO` frame `010.jpg`, t=54.4s):** no beat 8 (`clutch_slip_click`), a barra verde `TOO MUCH TORQUE: BALLS POP OUT` cruza sobre o peito/tronco do BOLT.
- **R6 (G3, `VISTO` contact sheet t=12.2s e frame `004.jpg` t=20.1s):** a legenda inferior (`y ≈ 1410`) cruza o tronco do BOLT no beat 2 (`0:12`) e a base da bateria no beat 3 (`0:18–0:20`, já existia na v4).
- **R7 (capa, `VISTO` `cover_v5.png`):** mão esquerda do BOLT encosta na borda `x = 0`, eixo vaza à direita e a pílula inferior cruza a base da bateria (já vinha da v4).
- **Regressão de performance (`MEDIDO`):** o tempo de render subiu de ~6 min (`~5.65 fps`) para `28.7 min` (`1722.8 s`, `1.2 fps` para 2063 frames) devido ao `_polish_frame` em resolução cheia. Otimizar antes de renderizar o ep12.

### Evidência técnica v5 (saída crua anexada)
`pytest tests/test_config.py tests/test_visual_standards.py tests/test_publish.py -v` ([`evidence_ep11_pytest_v5.txt`](evidence_ep11_pytest_v5.txt)):
```
=================== 50 passed, 37 subtests passed in 55.09s ====================
```
QA ([`evidence_ep11_qa_v5.json`](evidence_ep11_qa_v5.json), gerado por `cts_factory.cli qa`):
```
passed: true · violations: [] · 1080x1920 · 30 fps · h264/aac 48 kHz stereo · 25,005,322 bytes
duration_s: 68.767 · integrated_lufs: -14.5 · lra_lu: 2.2 · true_peak_dbtp: -1.3 · silence_gap_count: 0
cover_size: [1080, 1920] · cover_1x1_std: 60.1 · script_format_clean: true
```

### Não verificado na v5
- Movimento real da vista explodida (abertura vertical) e do novo clutch (giro travado → compressão do dial 1→4 → salto das esferas + pulso `CLICK!`), suavidade da animação, sincronia voz/legenda e qualidade subjetiva do áudio no celular.
- Os achados abertos de decisão humana (**Q1–Q4**: F03, F04, F12, F13) e R3 (end-card cobrindo o tronco do BOLT) seguem **ABERTOS** aguardando sua resposta.

**Checklist para você olhar no celular (checkpoint do ep11 v5):**
1. Movimento do novo **clutch** nos beats 7–8 (`0:44–0:56`): dá para entender na hora que o dial aperta as molas e que as esferas pulam dos encaixes dando `CLICK!`? (Notar as colisões R4 `SPRING`/`DIAL` e R5 barra sobre o BOLT para decidir se corrigimos numa v6 antes de ir pro ep12.)
2. **Vista explodida** (`0:08–0:14`, placa `WHAT'S INSIDE?`) e **foco no motor** (`0:14–0:21`): o nível de polimento gráfico agora agrada?
3. Movimento do kickback (`0:37–0:44`) e planetas girando (`0:21–0:37`).
4. **Responder Q1–Q4** em [`REVIEW_ep11.md`](REVIEW_ep11.md) e confirmar se quer uma **v6** rápida limpando R4/R5/R6/R7 (e eventual ajuste de Q1–Q4) ou se aprovamos o ep11 e seguimos para o **ep12**.

