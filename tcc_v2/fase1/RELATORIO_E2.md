# Relatório E2 — Dois modelos de custo (alocação × consumo)

Análise **100 % offline** das 120 execuções, **sem alterar arquivos existentes e sem
commit**. Script: `tcc_v2/build_custo.py`, que **reutiliza por import**
`cost_calculator.calcular_custos` (custos), `build_core` (janelas/infra/edison + `mep`)
e as colunas `*_rc` do `perrun_v2.csv`; os resultados da Fase 0 (`fase0_*.csv`) são
lidos só para conferência. *(Obs.: `calc_fase0.py` executa tudo no corpo do módulo,
então importá-lo reexecutaria e reescreveria os CSV da Fase 0; por isso reaproveitei
as mesmas fórmulas via `cost_calculator`/`build_core` — as funções `mi`/`cv` são
idênticas às dele. A conferência deu `max|dif| ≈ 1e‑14` em `inst_s`, `core_h` e
`mem_gib_h`.)*

Saídas em `tcc_v2/fase1/`: `perrun_custo.csv`, `tab_sintese_v3.tex`,
`tab_recorte_custo_v3.tex`, `tab_sensibilidade.tex`, `tab_alarmes_fora.tex`,
`tab_reprodutibilidade_v3.tex`, `fig_b_efeito_ataque_v3.png` (+`.pdf`).

---

## 1. Limiares "com custo" por carga (ruído de cada carga)

Para cada carga, o maior `|ΔC|` entre as 5 execuções só‑normais (vs a mediana dela):

| Carga | L_aloc (alocação) | L_cpu (consumo CPU) | L_mem |
|---:|---:|---:|---:|
| 160 | **0,0 %** | 4,5 % | 10,5 % |
| 240 | **35,6 %** | 26,6 % | 34,2 % |
| 320 | **34,2 %** | 10,2 % | 32,8 % |

Recalculados e **conferem** com `fase0_ruido.csv`. Em 160 a alocação nunca varia (fica
sempre em 1 instância sem ataque); em 240/320 o ruído de alocação é alto porque a
referência escala sozinha para 2 instâncias em algumas reps.

---

## 2. Composição de cada grupo (limiar = ruído da carga)

Grupos: **(a)** custo de alocação (`ΔC_aloc > L_aloc`); **(b)** só custo de consumo
(não‑(a) e `ΔC_cpu > L_cpu`); **(c)** sem custo. Contagem de reps por cenário:

| Carga | 1% | 5% | 10% | 15% | 20% | 25% |
|---:|---|---|---|---|---|---|
| **160** | (b)3 (c)2 | (b)5 | (b)5 | (b)5 | (a)1 (b)4 | (a)4 (b)1 |
| **240** | (b)1 (c)4 | (a)2 (c)3 | (a)5 | (a)5 | (a)5 | (a)5 |
| **320** | (c)5 | (b)5 | (a)1 (b)4 | (a)2 (b)3 | (a)4 (b)1 | (a)5 |

Totais: **(a) = 39, (b) = 37, (c) = 14** (90 execuções com ataque). Leitura: em
**160** o ataque quase nunca gera alocação (só em 25 %, e parcialmente em 20 %) — fica
quase tudo em (b) "só consumo"; em **240** migra cedo para (a) (a partir de 10 %, 5/5);
em **320**, como o limiar de alocação é alto (34,2 %), só vira (a) nas intensidades
fortes (20–25 %), apesar de escalar — porque já partia de ~2 instâncias.

---

## 3. Medianas dos detectores por grupo — `tab_recorte_custo_v3.tex`

| Grupo | Qtd. | Z rob. | Regra final | Infraestrutura | EDiSON |
|---|---:|---:|---:|---:|---:|
| Com custo de alocação | 39 | 7 (3–81) | 3 (0–22) | **100 (97–100)** | 3 (0–7) |
| Só com custo de consumo | 37 | 14 (0–97) | 3 (0–28) | 69 (0–100) | 0 (0–7) |
| Sem custo | 14 | 0 (0–0) | 0 (0–0) | 0 (0–3) | 0 (0–0) |
| Todas com ataque | 90 | 3 (0–79) | 3 (0–16) | 95 (1–100) | 2 (0–7) |

No grupo **com custo de alocação**, a **infraestrutura alarma em 100 % das janelas na
mediana** (IQR 97–100), contra 3 % da regra final, 7 % do Z robusto e 3 % do EDiSON.
No grupo **só consumo**, a infraestrutura cai a 69 % (já capta o consumo, não o custo);
no grupo **sem custo**, todos ≈ 0.

---

## 4. Sensibilidade ao limiar — `tab_sensibilidade.tex`

| Limiar | (a) | (b) | (c) | Infra. (a) | Final (a) | Infra. (b) | Final (b) |
|---|---:|---:|---:|---:|---:|---:|---:|
| 0 % | 57 | 31 | 2 | **100** | 3 | 69 | 0 |
| 5 % | 43 | 40 | 7 | **100** | 3 | 36 | 0 |
| Ruído | 39 | 37 | 14 | **100** | 3 | 69 | 3 |
| 20 % | 40 | 31 | 19 | **100** | 3 | 100 | 3 |

**A conclusão "infraestrutura ~100 % na mediana e regra final baixa no grupo com custo
de alocação" MANTÉM‑SE em TODOS os limiares** (grupo (a): Infra = 100, Final = 3 em
0 %, 5 %, ruído e 20 %). O grupo (b) "só consumo" é que varia: a Infra sobe de 36–69 %
para 100 % à medida que o limiar aperta (porque passam a cair ali os casos de 240/320
que já tinham 2 instâncias). O limiar 0 % reproduz a divisão atual da monografia
(57 "com custo" / 33 "sem"): os 57 = grupo (a) a 0 %.

---

## 5. Alarmes fora do período de ataque — `tab_alarmes_fora.tex`

**(i) Sem ataque, [300,600), 30 execuções só‑normais** — "mediana (máximo)" por carga.
Conferência dos valores citados:

| Afirmação | Resultado |
|---|---|
| regra final máx 3,4 % em 320 | **✓** (320: Final 0 (3)) |
| filtro 1,8× máx 13,8 % em 240 | **✓** (240: 0 (14)) |
| infraestrutura até 6,9 % | **✓** (240 e 320: máx 7) |
| EDiSON até 17,2 % | **✓** (ocorre em **280 RPS**: 0 (17)) |

**(ii) Pós‑ataque, [600,780), 90 execuções com ataque** — mediana (máximo), mais a
média de instâncias no pós‑ataque (o filtro 1,8×, ausente na Fase 0, foi calculado):

| Carga | Z rob. | Filtro 1,8× | Final | Infra. | EDiSON | Inst. |
|---:|---:|---:|---:|---:|---:|---:|
| 160 | 0 (18) | 0 (18) | 0 (18) | 0 (6) | 0 (12) | 1,00 |
| 240 | 0 (65) | 0 (12) | 0 (12) | 0 (**100**) | 0 (41) | **1,29** |
| 320 | 0 (53) | 0 (18) | 0 (18) | 0 (24) | 0 (18) | **1,90** |

Mediana 0 em tudo (a maioria volta ao normal), mas há **efeito residual**: em 320 a
frota fica em 1,90 instâncias no pós‑ataque e em 240, 1,29 — e em 240 a infraestrutura
chega a 100 % das janelas pós‑ataque em alguma rep (a frota não desceu). Em 160 volta a
1,00 (sem resíduo).

---

## 6. Reprodutibilidade — `tab_reprodutibilidade_v3.tex`

CV (desvio populacional/média × 100), mínimo–máximo por carga, incluindo o cenário
só‑normal da carga (como na tabela atual):

| Carga | Taxa normal | Taxa ataque | CPU ref. | **Alocação** | **Consumo CPU** | Razão RTT |
|---:|---|---|---|---|---|---|
| 160 | 0,0–0,5 | 0,7–8,0 | 1,8–4,8 | 0,0–23,9 | 2,5–6,2 | 1,3–24,7 |
| 240 | 0,2–1,1 | 0,3–3,3 | 2,0–11,2 | 5,9–29,0 | 8,6–29,5 | 8,1–26,1 |
| 320 | 0,2–0,4 | 0,3–4,4 | 12,0–24,5 | 0,2–20,1 | 3,4–10,2 | 11,9–42,1 |

As colunas pré‑existentes (Taxa normal, Taxa ataque, CPU ref., Razão RTT) são
**idênticas** à `tab:reprodutibilidade` atual; a coluna **Alocação** reproduz a antiga
"Instâncias e custo" (0,0–23,9 / 5,9–29,0 / 0,2–20,1). A nova coluna **Consumo de CPU**
mostra que o consumo também varia muito (até 29,5 % em 240). (Confirma "até 29 % no
custo" e "até 42 % no RTT".)

---

## 7. Figura — `fig_b_efeito_ataque_v3.png`

Refeita em 1×3 no mesmo estilo/cores/fontes/tamanho da figura (b) do
`build_figuras_v2.py`: (a) Instâncias, (b) Aumento do custo de alocação (%), (c)
Aumento do consumo de CPU (%). Mediana com barras de IQR, uma linha por carga. A figura
original **não** foi sobrescrita.

---

## Divergências com os números atuais
- **`tab_sintese_v3`:** a coluna ΔC (renomeada `$\Delta C_{aloc}$`) e **todas** as
  demais colunas foram mantidas **verbatim** da `tab_sintese.tex` atual (nenhuma
  diferença); só acrescentei `$\Delta C_{CPU}$` (mediana) e `\tabcolsep` 3pt. Os
  medianos de ΔC_aloc que recalculei batem célula a célula com a tabela atual.
- **`tab_reprodutibilidade_v3`:** colunas pré‑existentes idênticas ao atual; "Alocação"
  = antiga "Instâncias e custo".
- **`tab_recorte_custo_v3`:** é uma tabela **nova** (3 grupos por ruído de carga, não os
  2 grupos por `custo_incr>0` da `tab:recorte_custo` atual). O grupo (a) a limiar 0 %
  reproduz os 57 "com aumento de custo" da tabela atual (Infra 100, Final 3, Z 7,
  EDiSON 3); ao usar o ruído por carga, (a) passa a 39 execuções mais "puras" (IQR da
  Infra sobe de 14–100 para 97–100).
- **Item 5:** todos os valores citados conferem (inclusive EDiSON 17,2 % em 280 RPS).
