# Verificação e recalibração da Tabela de calibração dos métodos do detector

Reprocessamento **100 % offline** da tabela "Calibração dos métodos do detector
estatístico" (hoje Tab. 4.1). Nada foi re-simulado; `EntCusumZV3.py`, os dados
originais e os `.tex` da monografia **não** foram alterados. Script único:
`tcc_v2/calibracao/build_calibracao.py`. Quando um número diverge do texto da
monografia, ele é **reportado**, não "corrigido" para bater.

Saídas nesta pasta: `calibracao_execucoes.csv`, `calibracao_janelas.csv`,
`tabela_calibracao_execucoes.tex`, `tabela_calibracao_janelas.tex`,
`fp_metodos_tcc_v2.csv`.

---

## Tarefa 1 — Localização dos dados e do script

| Item | Valor |
|---|---|
| Pasta | `experiment_results/deteccao_pos_lb/` |
| Tamanho | **18 MB** |
| Endpoint | **único** (bateria anterior à multi-endpoint) |
| Balanceador | **já com LB** (pasta `*_pos_lb`; execuções de 30/09–08/10, após a entrada do LB) |
| Execuções catalogadas (`runs.csv`) | **1518** (1163 com ataque / 355 sem ataque) |
| Arquivos de janela já extraídos | `windows.csv.gz` (29 770 janelas), `resultados/T20_janelas_z_entropia.csv.gz` |
| Tabelas de calibração originais | `resultados/T18b_parametros_escolhidos.csv` (filtro, Z clássico, CUSUM‑h, ΔH) e `resultados/T20b_escolhidos_z_entropia.csv` (Z robusto, JS) |
| Script que **reproduz** a tabela | `auditoria/calibracao_regra_final.py` (regra final) + este novo `build_calibracao.py` (10 métodos) |

**Universo de calibração** (após a classificação do pipeline original):

| População | Definição | Total | Seleção (reps ímpares) | Avaliação (reps pares) |
|---|---|---:|---:|---:|
| NEG | sem ataque, WU_normal=10, carga ≤640 rps, sem captura | 331 | 190 | **141** |
| POS | com ataque, intervalo [20,160) s, sem captura, GIL excluído | 892 | 565 | **327** |
| POS_D | POS que escalaram no ataque (*scale‑up*) | 300 | 193 | **107** |

Distribuições (POS, avaliação+seleção): intensidade `pct` ∈ {0,5; 1; 5; 10; 15;
20; 25}%; carga de ataque `atk_wu` ∈ {100 000 … 500 000} (concentrada em 200 000 e
500 000); taxa normal (NEG) de 16 a 640 rps; reps 1–13. Excluídos do universo:
270 execuções marcadas **GIL**, 12 candidatas NEG com WU_normal≠10 (captura=0 em
toda a bateria).

**Está no repositório público?** Sim. `runs.csv`, `windows.csv.gz`,
`T20_janelas_z_entropia.csv.gz` e `execucoes_avaliadas.csv` estão **versionados no
git** (53 arquivos de `deteccao_pos_lb/` rastreados), assim como as 570 entradas da
bateria multi‑endpoint (`edos_multi_endpoint_iso2/`). **A pasta `tcc_v2/` ainda
não foi commitada** (`git status` = `?? tcc_v2/`) — inclui esta calibração e as 120
execuções reprocessadas; precisa de `git add tcc_v2/` para ir ao GitHub.

---

## Tarefa 2 — Reprodução de cada linha (por execução)

A tabela da monografia vem **somente da metade de avaliação (reps pares)**;
alarme por execução = **≥ 1 das 13 janelas** (t₀ = 20…140 s) dispara.
Denominadores: FP → N=141; Detecção → N=327; Com escalonamento → N=107.

| Método | FP texto | FP repro | Det. texto | Det. repro | Escal. texto | Escal. repro | Δmáx |
|---|---:|---:|---:|---:|---:|---:|---:|
| Entropia (ΔH > 0,2) | 8,5 | **8,51** | 40,4 | **40,37** | 75,7 | **75,70** | 0,03 |
| Z‑score clássico (z > 30) | 13,5 | **13,48** | 45,6 | **45,57** | 62,6 | **62,62** | 0,03 |
| Z‑score robusto (z > 15 em 1,9 %) | 0,7 | **0,71** | 99,4 | **99,39** | 100 | **100** | 0,01 |
| Jensen‑Shannon (> 0,078) | 2,1 | **2,13** | 71,0 | **70,95** | 100 | **100** | 0,05 |
| CUSUM (5σ) | 74,5 | **74,47** | 100 | **100** | 100 | **100** | 0,03 |
| CUSUM (1000σ) | 5,0 | **4,96** | 95,7 | **95,72** | 100 | **100** | 0,04 |
| Filtro de magnitude (1,5×) | 5,7 | **5,67** | 95,7 | **95,72** | 100 | **100** | 0,03 |
| Filtro de magnitude (1,8×) | 4,3 | **4,26** | 91,1 | **91,13** | 100 | **100** | 0,04 |
| Filtro de magnitude (3,5×) | 2,1 | **2,13** | 75,2 | **75,23** | 100 | **100** | 0,03 |
| Regra final (1,8× E (Zrob OU CUSUM)) | 4,3 | **4,26** | 91,1 | **91,13** | 100 | **100** | 0,04 |

**Divergências:** nenhuma de conteúdo. A diferença máxima é **0,05 pp**, pura
diferença de arredondamento (ex.: 4,26 → 4,3; 4,96 → 5,0). A tabela da monografia
é **reproduzível**.

Respostas diretas às perguntas da tarefa 2:

- **Os percentuais vêm só da metade de avaliação ou de todas as execuções?**
  Só da **avaliação (reps pares)**. Para comparação, calculando sobre **todas** as
  reps os números ficam muito próximos (ex.: regra final 3,93 % / 91,70 %;
  Z robusto 0,60 % / 99,78 %), mas a tabela publicada é a de avaliação.
- **Quais reps são calibração e quais avaliação?** Reps **ímpares (1,3,…,13) =
  seleção** do parâmetro; reps **pares (2,4,…,12) = avaliação**. Confirma-se nos
  próprios arquivos `T18b`/`T20b`, que trazem colunas `sel_*` e `aval_*`.
- **Como "com escalonamento" é definido no código?** É a população **POS_D** =
  execuções POS com `escalou_no_ataque = True` (houve pelo menos um `SCALE_UP`
  durante a janela de ataque). Não é um método diferente — é o mesmo método
  avaliado só nesse subconjunto.
- **Quantas execuções em cada denominador?** FP: 141 · Detecção: 327 · Com
  escalonamento: 107 (metade de avaliação).

---

## Tarefa 3 — Confirmação das afirmações (a)–(g)

| | Afirmação | Veredito | Evidência |
|---|---|---|---|
| **a** | Calibração na `deteccao_pos_lb`, com LB, 1 endpoint, taxas normais variadas, intensidades 0,5–25 %, cargas 100 000–500 000 | **CONFIRMADA** | `runs.csv`: `pct`∈[0,5;25], `atk_wu`∈[100 000;500 000], `normal_nom` 16–640, pasta `*_pos_lb` |
| **b** | Critério FP ≤ 5 % e detecção ≥ 95 % das execuções com escalonamento; parâmetro escolhido em metade das reps e avaliado na outra | **CONFIRMADA** | seleção = reps ímpares, avaliação = reps pares; colunas `sel_*`/`aval_*` em `T18b`/`T20b` |
| **c** | Z clássico compara cada janela com a anterior | **CONFIRMADA (código)** | `EntCusumZV3.py:79-80,243-244`, `z_modo='janela_anterior'`: `zs = |x − média_ant| / desvio_ant` |
| **d** | Regra final = exatamente o filtro de 1,8× isolado | **CONFIRMADA** | idênticas (4,26 / 91,13 / 100); **0 execuções** em que gate1,8× e regra final discordam. Ver nota abaixo |
| **e** | Todos os fatores entre ~1,3× e 10× atenderam aos critérios | **PARCIAL / divergência** | só vale na metade de **seleção**; na **avaliação**, 1,3× e 1,5× já estouram 5 % de FP. Ver abaixo |
| **f** | A tolerância κ = 0,5σ do CUSUM não foi calibrada | **CONFIRMADA (código)** | `EntCusumZV3.py:152` `kappa = 0.5*global_std` fixo; o sweep (`T18b`) varre só `h` (CUSUM‑h), nunca κ |
| **g** | Filtro sozinho até 12,5 % das janelas sem ataque (tcc_v2), mas regra final sem alarme em 160 e 240 RPS | **CONFIRMADA com ressalva de recorte** | ver tarefa 5 |

**Nota (d).** A identidade não é coincidência: nesta bateria, **sempre que o filtro
de 1,8× dispara, Z robusto ou CUSUM‑1000σ também dispara** (estão saturados nas
janelas de ataque). Logo o `E (Zrob OU CUSUM)` não remove nenhum caso, e a regra
final colapsa no filtro. Isso **não** significa que os outros ramos são inúteis —
eles é que **derrubam o FP** em cenários sem ataque (onde o filtro sozinho ainda
marca algumas janelas), como se vê na bateria multi‑endpoint (tarefa 5).

**Nota (e) — divergência real.** O "≈1,3× a 10×" é a faixa `faixa_aceitavel`
do arquivo `T18b` (1,323 – 10), mas ela foi medida na **metade de seleção**.
Refazendo o sweep por execução:

| Fator | FP (seleção, ímpares) | FP (avaliação, pares) | Det. dano |
|---:|---:|---:|---:|
| 1,30× | 4,74 % ✓ | **6,38 % ✗** | 100 % |
| 1,323× | 4,74 % ✓ | **6,38 % ✗** | 100 % |
| 1,50× | 3,68 % ✓ | **5,67 % ✗** | 100 % |
| 1,80× | 3,68 % ✓ | 4,26 % ✓ | 100 % |
| 3,534× | — | 2,13 % ✓ | 100 % |
| 5–10× | 0 % ✓ | 0 % ✓ | 100 % |

Ou seja: na **seleção** toda a faixa 1,3–10× cumpre FP ≤ 5 % (a afirmação é
verdadeira **como foi escrita, pois a escolha é feita na seleção**); na
**avaliação** o limite inferior sobe para ~**1,8×** (1,3× e 1,5× passam de 5 %).
A detecção com dano é 100 % em toda a faixa. Recomendo o texto dizer "faixa
aceitável **determinada na seleção**" ou citar a faixa efetiva de avaliação
(≈1,8×–10×).

---

## Tarefa 4 — Recalibração pelo critério novo (por janela)

Unidade = **janela de 20 s (passo 10 s)**; acerto = alarme em janela rotulada
como ataque; FP = % de janelas com alarme nas execuções sem ataque, mesmo recorte
temporal. **Ajuste de recorte reportado:** a tarefa cita `[300,600) s`, que é o
recorte da bateria **multi‑endpoint**; nesta bateria de calibração o ataque ocorre
em **[20,160) s** (atk_ini≈20, atk_fim≈160), então as janelas de ataque são
t₀ ∈ {20…140} (janela inteiramente dentro de [20,160)). Mantida a metade de
avaliação (reps pares). Denominadores: **FP = 1833** janelas (NEG), **Detecção =
4251** janelas de ataque, **Com escal. = 1391** janelas de ataque em runs POS_D.

| Método | FP jan. (%) | Detecção jan. (%) | Com escal. jan. (%) |
|---|---:|---:|---:|
| Entropia (ΔH > 0,2) | 0,82 | 5,65 | 12,72 |
| Z‑score clássico (z > 30) | 1,25 | 9,08 | 11,21 |
| Z‑score robusto (z > 15 em 1,9 %) | **0,05** | **97,67** | 100,0 |
| Jensen‑Shannon (> 0,078) | 0,38 | 66,10 | 100,0 |
| CUSUM (5σ) | 17,02 | 97,84 | 100,0 |
| CUSUM (1000σ) | 3,06 | 94,02 | 100,0 |
| Filtro de magnitude (1,5×) | 0,76 | 88,69 | 100,0 |
| Filtro de magnitude (1,8×) | 0,65 | 82,66 | 100,0 |
| Filtro de magnitude (3,5×) | 0,27 | 65,96 | 97,63 |
| **Regra final (1,8× E (Zrob OU CUSUM))** | **0,65** | **82,66** | **100,0** |

Leitura: a contagem por janela é **mais severa** e mais informativa que por
execução. Os métodos de **entropia** (ΔH e Z clássico) **desabam** (5–9 % de
detecção por janela) — o bom número por execução vinha do OR sobre 13 janelas, não
de sensibilidade real por janela. **Z robusto** continua o melhor isolado
(97,7 % det / 0,05 % FP). A **regra final** fica em **82,7 % det / 0,65 % FP** por
janela — ainda com FP baixíssimo, mas detecção por janela abaixo de 95 %, porque o
filtro de 1,8× só marca as janelas em que o RTT já subiu de fato (não as 13).

---

## Tarefa 5 — Item (g) recalculado sobre o tcc_v2 (multi‑endpoint)

Execuções **só normais** (pct=0) da bateria multi‑endpoint, recorte unificado do
tcc_v2 = janelas de 20 s totalmente dentro de **[300,600)** (29 janelas). Mediana e
máximo das 5 repetições, por carga (`fp_metodos_tcc_v2.csv`):

| RPS | Filtro 1,8× med/máx | Z rob. med/máx | CUSUM 1000σ med/máx | JS med/máx | **Regra final med/máx** | Infra med/máx |
|---:|---:|---:|---:|---:|---:|---:|
| 120 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | **0 / 0** | 0 / 0 |
| 160 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | **0 / 0** | 0 / 0 |
| 200 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | **0 / 0** | 0 / 0 |
| 240 | 0 / **13,8** | 0 / 0 | 0 / 0 | 0 / 0 | **0 / 0** | 0 / 6,9 |
| 280 | 0 / 10,3 | 0 / 0 | 0 / 0 | 0 / 0 | **0 / 0** | 0 / 6,9 |
| 320 | 6,9 / 6,9 | 0 / 3,45 | 0 / 0 | 0 / 0 | **0 / 3,45** | 0 / 6,9 |

Confirmações do item (g):

- **"Regra final não gerou alarmes com 160 e 240 RPS":** CONFIRMADO — `comb` = 0 %
  em **todas** as execuções sem ataque de 120, 160, 200, 240 e 280 RPS. Único
  resíduo: **3,45 %** (1 de 29 janelas) numa das 5 reps de 320 RPS.
- **"Filtro sozinho até 12,5 %":** o **valor** depende do recorte temporal —
  reportar:
  - recorte **[300,780)** (48 janelas, usado no `_perrun`): máx = **12,5 %**
    (6/48), em **320 RPS** — é desse recorte que vem o "12,5 %" do texto;
  - recorte **[300,600)** (29 janelas, unificado no tcc_v2): máx = **13,8 %**
    (4/29), em **240 RPS**.

  Ou seja, o número 12,5 % está correto **para o recorte [300,780)**; no recorte
  unificado do tcc_v2 o pico vai a 13,8 % e muda de carga. A mensagem (o filtro
  sozinho marca ~12–14 % das janelas sem ataque, a regra final não) vale nos dois.

---

## Recomendação: qual versão da tabela usar

**Use a tabela POR JANELA como a tabela de calibração do Cap. 5**, mantendo a por
execução apenas como referência histórica/apêndice. Motivos:

1. **Coerência com o critério de avaliação do TCC**, que é por janela de 20 s
   ([300,600) na multi‑endpoint). A tabela por execução usa um OR sobre 13 janelas,
   uma régua diferente da usada no capítulo de resultados.
2. A por execução **mascara** a fraqueza real da entropia: ΔH e Z clássico parecem
   razoáveis por execução (40–46 % det) e **desabam** por janela (6–9 %). A por
   janela conta a história honesta.
3. A por janela expõe o ponto central da tese: **a regra final tem FP ínfimo
   (0,65 %) mesmo na régua severa**, e o filtro de 1,8× isolado é que gera os
   falsos positivos residuais — justificando os ramos Z robusto/CUSUM.

Ressalva para o texto: ao migrar para a tabela por janela, a linha "detecção da
regra final" cai de 91 % (por execução) para **82,7 % (por janela)** — não é piora
do detector, é a régua por janela; vale explicitar isso para não parecer
contradição com os números antigos. E corrigir a afirmação (e): a faixa 1,3–10×
é da **seleção**; na avaliação o piso é ~1,8×.
