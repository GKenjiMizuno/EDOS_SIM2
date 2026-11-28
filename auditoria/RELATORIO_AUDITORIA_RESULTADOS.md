# Relatório de Auditoria — Testes e Resultados (TCC EDoS/W-EDoS)

> Gerado em 2026-11-14. Auditoria **só de leitura/análise** — nenhum módulo do
> simulador/detector/config foi alterado; nenhuma bateria nova foi executada.
> Scripts de análise: `auditoria/audit_core.py`, `auditoria/audit_capacity.py`,
> `auditoria/audit_figuras.py`. Dados por cenário: `auditoria/tabela_auditoria_cenarios.csv`
> (mediana + min/max de 5 reps) e `auditoria/_perrun.csv` (1 linha por run).
> Figuras: `graficos_apresentacao/auditoria/`.
>
> Detector RTT reusado do código canônico (`plot_multi_endpoint_iso2.py:detectores`,
> janelas 20 s/passo 10 s, baseline [60,300), regra `RTT_médio > 1,8·μ E (Z OU CUSUM)`).
> Infra replicado de `plot_fusao_edison_stats.py:infra_por_janela` (X_infra = nº inst ×
> CPU, limiar μ+3σ, baseline [60,300)). Classificação: **MEDIDO / CÓDIGO / INFERIDO / INCERTO**.

---

## Resumo executivo (o que muda)

1. **O "furtivo" é real em 240/10-15** (RTT do cliente legítimo com razão ≈ 1: 0,91-0,95)
   e é **insensibilidade do portão em 320/15-25** (RTT sobe para 1,3-1,4× e o Z dispara em
   79-96% das janelas, mas o portão de 1,8× bloqueia). **Não é circular** — mas os dois casos
   precisam ser distinguidos no texto. **[MEDIDO]**
2. **Descoberta central:** o autoscaling cria o ponto cego. Onde há **dano econômico**
   (escalou), o **RTT fica normal** (não detecta); onde o **RTT degrada** (detecta), **não houve
   escalonamento** (sem custo). Os dois sinais são quase mutuamente exclusivos. **[MEDIDO]**
3. O limite **"~205-210 req/s"** (endpoint único) **não se reproduz no código atual**: o gerador
   satura em **~800-850 req/s**, com **0 erros**. É um número desatualizado (pré-load-balancer). **[MEDIDO]**
4. A grade real é **3 agregados de ataque × 6 intensidades × 5 reps (90) + 6 baselines × 5 (30) = 120**,
   não "6×6×5=180". **[MEDIDO]**
5. A coluna **ΔCPUagg** da tabela atual **não reproduz com nenhuma definição consistente** —
   não é calculada por nenhum script. Substituir por coluna documentada. **[MEDIDO/CÓDIGO]**
6. A justificativa de a **entropia/JSD ficar fora da decisão** ("o RTT varia naturalmente no
   normal") **não é sustentada**: FP da JSD no só-normal = **0%**. A razão real é a decisão de
   projeto em `EntCusumZV3.py:256-260`. **[MEDIDO/CÓDIGO]**
7. **A 320 o baseline é instável** (escala durante o baseline, pico de CPU 61%), o que **infla σ
   e o limiar de infra** — explica INFRA% baixo e FP baixo a 320. A afirmação "período sem ataque
   aproximadamente estável" **falha a 320**. **[MEDIDO]**

---

## Q1 — O "furtivo" é real ou é o detector de RTT que fica insensível?

**Resposta curta [MEDIDO]:** As duas coisas, em cenários diferentes. Em **240/10 e 240/15** o
ataque é **genuinamente furtivo** (RTT do cliente legítimo com razão ataque/baseline ≈ 0,91-0,95 —
não muda). Em **320/15-25** o RTT **sobe** (razão 1,3-1,4×) e o **Z-score dispara em 79-96%** das
janelas, mas o **portão de magnitude 1,8×** bloqueia o alarme combinado — aí é **insensibilidade
da regra**, não invisibilidade do ataque.

**Evidência (mediana de 5 reps; `auditoria/tabela_auditoria_cenarios.csv`):**

| cenário | razão RTT (cliente) média / p95 | gate 1,8× % | Z % | CUSUM % | RTTcomb % | INFRA % |
|---|---|---|---|---|---|---|
| 240/10 | **0,95** / 1,01 | 0 | 0 | 0 | 0 | 90 |
| 240/15 | **0,91** / 1,04 | 3 | 3 | 0 | 0 | 100 |
| 240/20 | 1,07 / 1,17 | 7 | 3 | 7 | 7 | 100 |
| 320/15 | 1,32 / 1,58 | 3 | **97** | 0 | 3 | 100 |
| 320/20 | 1,38 / 1,49 | 3 | **79** | 0 | 3 | 100 |
| 320/25 | 1,34 / 1,52 | 7 | **97** | 0 | 7 | 100 |
| 160/20 | **2,14** / 1,83 | 100 | 100 | 72 | 100 | 100 |

**(c) instâncias / tempo em MAX:** o sistema **nunca atinge MAX_INSTANCES=4** nestes cenários
(`tempo_em_max_inst_s = 0` em toda a grade; `inst_ataque_max` fica em 1-3). Logo "o RTT não sobe"
**não** é por atingir o teto de instâncias.

**(d) por que o portão é cruzado a 160/20 e não a 240/20 [MEDIDO]:** dois fatores combinados:
- **RTT-base diferente:** μ_RTT_baseline = **3,75 ms a 160** (portão 6,75 ms) vs **10,25 ms a 240**
  (portão 18,4 ms). A 240 o portão é quase 3× mais alto.
- **Resposta do autoscaler:** a **160/20 o sistema fica em 1 instância** (4/5 reps; `inst_seg=780`)
  → a instância única satura e o RTT sobe 2,14×, cruzando o portão. A **240/20 ele escala para 2-3
  instâncias** (`inst_seg` 1080-1960) → a carga é absorvida e o RTT fica em 1,07×.

**Implicação para o texto:** separar explicitamente **(i) furtivo verdadeiro** (240/10-15, RTT do
cliente ≈ 1) de **(ii) furtivo por insensibilidade do portão** (320/15-25, RTT sobe mas < 1,8× e o
Z já dispara). Não chamar tudo de "furtivo" sem essa distinção. A furtividade em 240 é **habilitada
pelo autoscaling** que absorve a carga.

---

## Q2 — Os limites de capacidade se contradizem?

**Resposta curta [MEDIDO]:** Resolvido. O "~205-210" **não se reproduz no código atual**; o teto é
do **gerador** em **~800-850 req/s** (cliente, máquina única), com **0 erros**, nos dois modelos. A
320 rps os dois modelos sustentam a carga tranquilamente (razão real/planejado 0,98-0,99).

**(a) endpoint único (WU=10), `experiment_results/normal_isolado_pos_lb/` [MEDIDO]:**

| agg | plan | real | real/plan | erros% | inst (méd/máx) | CPU/inst | X_infra | host CPU |
|---|---|---|---|---|---|---|---|---|
| 320 | 320 | 316 | 0,99 | 0 | 1/1 | 20,8 | 20,8 | 7,4 |
| 640 | 640 | 611 | 0,96 | 0 | 1/1 | 41,5 | 41,5 | 11,9 |
| 1280 | 1280 | **852** | **0,67** | 0 | 2/2 | 32,9 | 65,7 | 20,2 |
| 2560 | 2560 | **871** | **0,34** | 0 | 2/2 | 34,2 | 68,4 | 20,6 |

→ O **real_rps satura em ~850 req/s** (razão cai a partir de 1280), com **0 erros** e CPU baixa =
**limite do GERADOR** (threads de cliente na máquina única), não do servidor nem erros. O "instável
~205" é de **código antigo (pré-load-balancer)** e **não vale mais** — `arquivo:
experiment_results/normal_isolado_pos_lb/` (pós-LB).

**(b) multi-endpoint (mix), `experiment_results/multi_normal_log2/` [MEDIDO]:**

| agg | real | real/plan | erros% | inst (méd/máx) | CPU/inst | X_infra | host CPU |
|---|---|---|---|---|---|---|---|
| 320 | 315 | 0,98 | 0 | 1/1 | 46,8 | 46,8 | 9,6 |
| 640 | 610 | 0,95 | 0,01 | 2/2 | 50,7 | 105,1 | 17,3 |
| 1280 | 801 | 0,63 | 0,02 | **4/4** | 45,6 | 175,7 | 29,1 |
| 2560 | 801 | 0,31 | 0,01 | **4/4** | 47,1 | 176,3 | 29,6 |

→ Mesmo teto de gerador (~800 req/s), mas aqui o **autoscaler escala até MAX=4** (requisições
pesadas elevam a CPU). Isso **resolve a "contradição"**: ambos os modelos têm o mesmo teto de
gerador; a diferença é que o multi-endpoint usa mais CPU e escala. A 320 rps não há problema
(razão 0,98), então **operar a 320 é consistente** com o limite real (~800), não com "~205".

**(c) "a 320 o baseline está perto de 60%" vs 46,6% [MEDIDO]:** depende do estado. No
`multi_normal_log2` (1 instância) a CPU/inst é **46,8%**. Na bateria definitiva
(`edos_multi_endpoint_iso2`) o baseline a 320 **escala** (inst média 1,83, **pico de CPU 61,3%**,
4,2% do tempo acima de 60%), e a média por instância cai para **~34-36%**. Ou seja: o **pico cruza
60% e dispara um scale-up durante o baseline**; a média após escalar é ~34%. A frase "perto de 60%"
vale para o **pico**, não para a média.

---

## Q3 — O cenário 320/10% (carga alta, INFRA baixo)

**Resposta curta [MEDIDO]:** O INFRA% baixo a 320 vem de **σ do baseline inflado** porque **o
baseline a 320 é instável (escala)**. O limiar μ+3σ sobe de ~53 (240) para **97 (320)**, e o ataque
raramente o cruza.

**(a) baseline de X_infra por agregado [MEDIDO]:**

| agg | X_infra média | X_infra σ | limiar μ+3σ | CPU base méd/máx | % tempo > 60% |
|---|---|---|---|---|---|
| 240 | 41,8 | 3,2 | 53,3 | 41,8 / 51,9 | 0 |
| 280 | 48,9 | 3,1 | 58,0 | 48,9 / 57,4 | 0 |
| **320** | 58,5 | **13,7** | **97,4** | 36,2 / 61,5 | **4,2** |

**(b) scale-up no baseline [0,300) [MEDIDO]:** mediana de **1 scale-up** a 320 (0 a 160 e 240).
**(c) RPS real do ataque a 320/10 [MEDIDO]:** planejado 32, real 32,0 — o ataque atingiu o alvo.
**(d) INFRA% por rep em 320/10 [MEDIDO]:** `[0, 0, 3,4, 48,3, ...]` mediana 3,45 (a tabela atual diz 15).
**(e) conclusão [MEDIDO]:** sim — o σ inflado pelo baseline instável eleva o limiar e derruba o
INFRA%. O **FP baixo a 320 é, em parte, efeito do mesmo limiar inflado**. A afirmação "o período sem
ataque é aproximadamente estável" **NÃO vale para 320** (vale para 120-280).

---

## Q4 — Regra de classificação dos quadrantes

**Resposta curta [CÓDIGO/INFERIDO]:** No código **só existe a regra POR JANELA**
(`plot_fusao_edison_stats.py:80-87`, `quadrante(infra, rtt)`). **Não há regra por CENÁRIO** — os
rótulos "normal/furtivo/clássico" da tabela atual foram **atribuídos à mão**.

**(a)** `plot_fusao_edison_stats.py:80-87` classifica cada janela: `infra&rtt→clássico`,
`infra&¬rtt→furtivo`, `¬infra&rtt→ruído`, senão `normal`. Não há corte por % de janelas no código.
**Proposta aplicada nesta auditoria** (escrita na legenda da figura): cenário = furtivo se
`INFRA%≥50 e RTTcomb%<50`; clássico se ambos ≥50; ruído se `RTTcomb%≥50 e INFRA%<50`; normal se
ambos <50. Coluna `quadrante_regra` em `tabela_auditoria_cenarios.csv`; figura
`graficos_apresentacao/auditoria/b_heatmap_quadrantes.png`.

**(b) 240/5 e 320/10 (INFRA 15 na tabela, "normal") [MEDIDO]:** recalculados dão **INFRA 3,45%**.
Houve scale-up? **240/5:** 1 scale-up (mediana), custo extra **+9,6%**. **320/10:** custo extra
**+8,8%**. **Ou seja, há custo** → classificá-los como "normal" é discutível; pela regra proposta
ficam "normal" (INFRA<50), mas o custo extra mostra que o rótulo puramente por detecção esconde dano.

---

## Q5 — A grade real de experimentos

**Resposta curta [MEDIDO]:** 120 runs = **18 cenários de ataque (3 agregados {160,240,320} × 6
intensidades {1,5,10,15,20,25}) × 5 reps = 90** + **6 baselines (agg {120,160,200,240,280,320},
atk0) × 5 = 30**. 120 painéis (não 180).

**(a/b)** contagem por `ls experiment_results/edos_multi_endpoint_iso2/metrics_*.csv`: 120 arquivos,
grade acima. A frase "6 agregados × 6 intensidades × 5 reps = 180" **está errada**: os 6 agregados
só existem no **baseline**; o **ataque** só tem 3 agregados.
**(c) cenários "faltando" na tabela [MEDIDO]:** 160/5, 160/25, 320/1, 320/5, 320/20 **existem** e
estão calculados em `tabela_auditoria_cenarios.csv` (ex.: 160/5 INFRA 20,7% RTT 0; 320/20 INFRA 100%
RTT 3%). Nenhum cenário da grade 3×6 está ausente.

---

## Q6 — Metodologia

**(a) calibração × avaliação [CÓDIGO/INCERTO]:** os parâmetros do RTT (`z_k=15`, `z_frac=0,019`,
`h=1000σ`) foram calibrados em sessões anteriores com `calibracao_z_entropia.py` (ver docstrings
`EntCusumZV3.py:8-14`, §129/§138) e o `η=3` da infra em `EDISON_ADAPTADO_INFRA_E_ML.txt §4` —
**em dados de endpoint único / baterias anteriores**, não na bateria multi-endpoint. Logo os runs de
FP aqui (atk0pct multi-endpoint) **não são** o conjunto de calibração. **Não foi possível provar
ausência total de sobreposição** relendo todos os scripts de calibração → classifico **INCERTO**;
recomendo declarar no texto que calibração e avaliação usam conjuntos distintos (calibração anterior
em endpoint único).
**(b) dependência do início do ataque [CÓDIGO]:** confirmado — o baseline usa a janela fixa
[60,300) (`plot_multi_endpoint_iso2.py:44`) e o `EntCusumZV3.py:140` usa
`config.ATTACK_START_TIME_SECONDS`. O detector **conhece o instante do ataque**. É **limitação a
declarar**.
**(c) dispersão entre reps [MEDIDO]:** em `tabela_auditoria_cenarios.csv` (`infra_pct_min/max/iqr`,
`comb_pct_min/max/iqr`). Destaques: **240/10** INFRA por rep `[0, 48, 90, 90, 100]` (uma rep não
disparou!); **240/15** `[0, 76, 100, 100, 100]`; **320/20** RTTcomb `[0, 3, 3, 28, 48]` (transição);
**160/15** RTTcomb `[3, 3, 69, 69, 72]`. Os cenários de transição têm IQR grande — reportar min-max,
não só mediana.
**(d) ΔCPUagg [MEDIDO/CÓDIGO]:** **não é calculado por nenhum script** (não aparece em
`plot_multi_endpoint_iso2.py` nem em `plot_fusao_edison_stats.py`). Testei definições candidatas
contra a tabela atual: **nenhuma reproduz a coluna inteira** (240/25 e 320/10 batem com
`X_infra_pico − média_base`; 240/10 e 160/20 não batem com nada). **A coluna ΔCPUagg atual é não
reproduzível.** Recomendo substituir por `dxinfra_mean` (= média de X_infra no ataque − média no
baseline, em pontos de CPU×instância), que é consistente e está na tabela.

---

## Q7 — Por que a entropia/JSD fica fora da decisão?

**Resposta curta [MEDIDO/CÓDIGO]:** A justificativa atual ("o RTT varia naturalmente entre janelas no
normal") **não é sustentada pelos dados**: o FP da JSD no só-normal é **0%**. A razão real é a
**decisão de projeto** registrada em `EntCusumZV3.py:256-260`.

**(a)** `EntCusumZV3.py:256-260`: *"Entropia é reportada mas NÃO entra nesta decisão ... combinar os
3 sinais sem medir a taxa de falso-positivo de cada um isoladamente primeiro arriscaria piorar a
detecção"*. **[CÓDIGO]**
**(b) JSD medida [MEDIDO]:** FP no só-normal = **0%** (máx 0,0 em todas as reps/agregados). TPR:
dispara **só em intensidades altas** (160/20 = 96%, 160/25 = 59%, 320/20-25 = 24-96%), e **nunca**
nos furtivos de 240. Ou seja, a JSD se comporta como mais um detector de **magnitude**, não como
fonte de FP.
**(c)** os dados **NÃO sustentam** "a distribuição do RTT varia naturalmente mesmo sem ataque"
(a JSD não dá FP). **Justificativa correta a usar:** a entropia/JSD é mantida como medida
**complementar e não entra na regra** por decisão de projeto (evitar combinar os três sinais sem
antes medir o FP isolado de cada um — `EntCusumZV3.py:256-260`); além disso, nos dados ela só reage
aos ataques fortes (redundante com Z/CUSUM) e **não acrescenta detecção no furtivo**.

---

## Q8 — Custo e instâncias (dano econômico)

**Resposta curta [MEDIDO]:** O custo **absoluto é ínfimo** (runs de 780 s: baseline ≈ **\$0,0043**),
então a métrica relevante é o **custo extra em %** (ou instância-segundos extras). **Achado central:
o dano econômico e a detecção de RTT são quase mutuamente exclusivos.**

**Evidência (mediana de 5 reps; figura `a_custo_extra_pct.png`):**

| cenário | custo total | custo extra | % extra | inst-seg extra | RTTcomb% | leitura |
|---|---|---|---|---|---|---|
| 240/1 (fraco) | 0,00433 | 0 | 0% | 0 | 0 | não escala, não detecta |
| 160/15 | 0,00433 | 0 | ~0% | 0 | 69 | **detecta, NÃO custa** (1 instância) |
| 160/20 | 0,00433 | 0 | ~0% | 0 | 100 | **detecta, NÃO custa** (1 instância) |
| 240/10 (furtivo) | 0,00597 | 0,00164 | **+38%** | 295 | 0 | **custa, NÃO detecta** |
| 240/15 (furtivo) | 0,00697 | 0,00264 | **+61%** | 475 | 0 | **custa, NÃO detecta** |
| 320/25 | 0,01011 | 0,00253 | **+33%** | 455 | 7 | custa, quase não detecta |

**(b/c/d) [MEDIDO]:** nos furtivos de 240, `n_scaleup_ataque` ≈ 1; **tempo até o 1º scale-up após
300 s**: 240/10 ≈ **10 s**, 240/15 ≈ **5 s** (rápido). As instâncias **voltam ao baseline ~5-10 s
após o fim do ataque** (600 s). Em **160/15-20 o sistema fica em 1 instância** (4/5 reps,
`inst_seg=780` = baseline) → **sem custo extra**, apesar do RTT detectar.

**Implicação forte para o texto:** o quadrante "detecta **E** custa" (EDoS clássico com dano) é
**praticamente vazio** nesta grade — porque **escalar (o que gera custo) é justamente o que mantém o
RTT baixo**. O ataque economicamente danoso (240/10-15) é o que o RTT **não** vê; o ataque que o RTT
vê (160/15-20) é uma **degradação de serviço sem dano econômico** (não escala). Isso é o argumento
mais forte a favor do detector de infraestrutura.

---

## Q9 — Nomes dos arquétipos (números)

**[MEDIDO]** RPS absolutos (mediana):

| cenário | atk planejado | atk real | normal real | total |
|---|---|---|---|---|
| 240/1 (fraco) | 2 | 2,4 | 237 | 240 |
| 160/20 (forte/detectado) | 32 | 32,0 | 159 | 191 |
| 240/10 (furtivo) | 24 | 24,1 | 236 | 260 |
| 240/15 (furtivo) | 36 | 35,8 | 237 | 273 |

Tabela completa (18 cenários) em `auditoria/tabela_auditoria_cenarios.csv`
(`rps_ataque_planejado`, `rps_ataque_real`, `rps_normal_real`, `rps_total_real`). O ataque real bate
com o planejado em todos (gerador não ficou para trás nessas taxas baixas de ataque).

---

## AFIRMAÇÕES A CORRIGIR (seção 1 do prompt + Capítulo 4)

1. **"~205-210 req/s (endpoint único, instável)"** → **CORRIGIR.** No código atual o gerador satura
   em **~800-850 req/s** com **0 erros** (`normal_isolado_pos_lb`); o "205" é pré-load-balancer. O
   limite é do **gerador** (cliente, máquina única), não do servidor.
2. **"120 painéis = 6 agregados × 6 intensidades × 5 reps"** → **CORRIGIR** para **3 agregados de
   ataque × 6 intensidades × 5 + 6 baselines × 5 = 90 + 30 = 120**.
3. **Coluna ΔCPUagg da tabela** → **SUBSTITUIR**: não reproduz com definição consistente; usar
   `dxinfra_mean` (documentada) de `tabela_auditoria_cenarios.csv`.
4. **INFRA% de células pequenas** (ex.: 320/10 e 240/5 = "15") → **CORRIGIR** para os valores
   medidos (≈ 3,45%). Recompor a tabela a partir de `tabela_auditoria_cenarios.csv`.
5. **"FP 0-2%"** → **AJUSTAR**: FP **mediano 0%**, **máximo 4,2%** (1 janela numa rep).
6. **"a 320 o baseline ≈ 46,6% / perto de 60%"** → **ESCLARECER**: pico cruza **61%** e **escala
   durante o baseline**; média por instância após escalar ≈ **34%**; o "46,6%" é o estado de 1
   instância (`multi_normal_log2`). **O baseline a 320 é instável.**
7. **"o período sem ataque de cada execução é aproximadamente estável"** → **RESTRINGIR**: vale para
   agregados 120-280; **falha a 320** (escala no baseline, σ de X_infra 13,7 vs 2-3).
8. **Motivo de a entropia/JSD ficar fora da decisão** → **CORRIGIR**: não é "o RTT varia
   naturalmente no normal" (FP da JSD = 0%). É **decisão de projeto** (`EntCusumZV3.py:256-260`);
   além disso a JSD só reage a ataques fortes (redundante) e não ajuda no furtivo.
9. **"os parâmetros foram calibrados para não gerar alarmes no tráfego normal"** → **SUSTENTADO**
   (FP mediano 0%), mas **declarar** que a calibração foi feita em baterias anteriores (endpoint
   único), distinta da avaliação multi-endpoint (Q6a, INCERTO quanto a sobreposição total).
10. **"furtivo" (definição)** → **REFINAR**: furtivo **verdadeiro** = 240/10-15 (RTT cliente ≈ 1);
    em 320/15-25 é **insensibilidade do portão 1,8×** (RTT sobe 1,3-1,4×, Z dispara 79-96%). A
    furtividade a 240 é **habilitada pelo autoscaling** que absorve a carga.
11. **"forte = EDoS clássico detectado"** (160/20) → **REFRAMAR**: detecta via RTT mas **não gera
    custo** (fica em 1 instância). É **degradação de serviço**, não dano econômico. O quadrante
    "detecta E custa" é quase vazio nesta grade.
12. **Captura de pacotes "adiciona carga que interfere na CPU/RTT"** → **classificar como INFERIDO**:
    **não há nenhuma medição com captura ligada** (todos os `traffic_capture_*.csv` estão vazios —
    `tcpdump` sem capability). A afirmação é plausível mas **não medida**; redigir como justificativa
    de projeto, não como resultado.

---

## Itens que exigiriam novas execuções (NÃO rodados, conforme regra)

- **Q6a (prova de não-sobreposição calibração×avaliação):** exigiria reexecutar a calibração
  (`calibracao_z_entropia.py`) registrando os arquivos usados. Não roda bateria; é rastreio de
  proveniência — recomendo documentar a proveniência a partir de `changes.txt` §129/§138.
- **Nenhuma pergunta de resultado exigiu novas simulações** — todas foram respondidas com os dados
  existentes (120 runs da bateria definitiva + sweeps de capacidade).

---

### Arquivos gerados por esta auditoria
- `auditoria/tabela_auditoria_cenarios.csv` — 24 cenários (18 ataque + 6 baseline), mediana + min/max.
- `auditoria/_perrun.csv` — 120 runs, todas as colunas por run.
- `auditoria/capacidade_single_wu10.csv`, `auditoria/capacidade_multi_mix.csv`.
- `graficos_apresentacao/auditoria/`: `a_custo_extra_pct.png`, `b_heatmap_quadrantes.png`,
  `c_capacidade_xinfra.png`, `d_razao_rtt_cliente.png`.
- Scripts: `auditoria/audit_core.py`, `auditoria/audit_capacity.py`, `auditoria/audit_figuras.py`.
