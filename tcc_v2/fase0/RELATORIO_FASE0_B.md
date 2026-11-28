# Relatório Fase 0‑B — Custo, consumo e alarmes (cálculo, somente leitura)

Reprocessamento **100 % offline** das 120 execuções do `perrun_v2.csv`, reutilizando
por import `plot_multi_endpoint_iso2` (mep), `build_core` (bc: `custo_janela`,
`infra_flags`, `edison_flags`), `edison.detectar` e as colunas já calculadas do
`perrun_v2.csv`. **Nada foi alterado, nenhum commit, nenhuma simulação.** Script:
`tcc_v2/fase0/calc_fase0.py`. Integração no tempo = `np.trapz(série, tempo)` na
janela, idêntica a `bc.custo_janela`. Janela = 20 s / passo 10 s totalmente em
[300,600) (mesma regra do `build_core`). Convenções de memória/CPU conforme
`RELATORIO_FASE0_A.md`.

**Convenções (Fase 0‑A):** `average_cpu_percent` = média por instância, 100 % = 1
núcleo; `mem_usage` = memória da app (usage − cache) **média por instância**, em
**MiB** → memória total da frota = `num_instances × mem_usage`. `mem_GB_s` é
reportado em **GiB·s** (base binária: MiB_total ÷ 1024, integrado no tempo); para
GB decimal multiplicar por 1,074.

Saídas em `tcc_v2/fase0/`: `fase0_perrun_custo.csv`, `fase0_ruido.csv`,
`fase0_agrupamento.csv` (+`_dist`), `fase0_sintese_cenario.csv`,
`fase0_reprodutibilidade.csv` (+`_resumo`), `fase0_alarmes_fora_ataque.csv`
(+`_resumo`), `fase0_margem_infra.csv`, `fase0_cusum_js.csv`.

---

## 1. Por execução, período de ataque [300,600) — `fase0_perrun_custo.csv`

- **`inst_s`** (instâncias‑segundo) = `bc.custo_janela(m,300,600)`. **Confere com o custo atual: `max|inst_s − custo_atk_janela| = 0,0000`** (idêntico — mesma função). O custo monetário é `inst_s × 0,02/3600`.
- **`cpu_core_s`** = ∫ `num_instances × average_cpu_percent/100` dt — núcleo‑segundos efetivamente usados pela frota.
- **`mem_GB_s`** = ∫ `num_instances × mem_usage/1024` dt (GiB·s). Multipliquei a média‑por‑instância pelo nº de instâncias para obter a memória **total da frota**, como manda a convenção da Fase 0‑A.
- **Picos (footprint):** `pico_mem_MiB` e `pico_cpu_inst` no [300,600).

**Achado de footprint (importante):** a **memória por contêiner é praticamente
constante (~13,3 MiB)** em todas as cargas e intensidades — iguais às execuções só
normais (mediana 13,3 MiB; faixa 11–17,5). **O ataque NÃO infla a memória por
contêiner**; o custo de memória vem inteiramente de **mais instâncias**. Já a **CPU
por instância sobe** (pico mediano 49 % em 160, 67 % em 240, 62 % em 320; máximos
~100 %), que é o que cruza o limiar de 60 % e dispara o escalonamento.

Faixas no ataque: `inst_s` 295–1130 (med 585); `cpu_core_s` 75–532 (med 185);
`mem_GB_s` 3,2–13,1 GiB·s (med 6,5).

**ΔC (delta_aloc/cpu/mem, %):** valor da execução vs **mediana das execuções só
normais da mesma carga** (mesma lógica da Equação de ΔC atual).

---

## 2. Ruído das execuções só normais — `fase0_ruido.csv`

`delta` de cada execução só normal vs mediana da sua carga; `máx|delta|`:

| Carga | máx\|Δaloc\| | máx\|Δcpu\| | máx\|Δmem\| |
|---:|---:|---:|---:|
| 160 | **0,0 %** | 4,5 % | 10,5 % |
| 240 | 35,6 % | 26,6 % | 34,2 % |
| 320 | 34,2 % | 10,2 % | 32,8 % |
| **GERAL (limiar “ruído”)** | **35,6 %** | **26,6 %** | **34,2 %** |

Leitura: em **160 RPS** o ruído de alocação é **zero** (fica sempre em 1 instância
sem ataque). Em **240 e 320** o ruído de alocação é alto (~35 %) porque a referência
**escala sozinha** para 2 instâncias em algumas reps (referência instável). Logo o
limiar “ruído” (35,6 % alocação / 26,6 % consumo) é dominado pela variabilidade de
baseline de 240/320.

---

## 3. Agrupamento por limiar — `fase0_agrupamento.csv`

90 execuções com ataque. (a) Δaloc > L; (b) Δaloc ≤ L **e** Δcpu > L; (c) resto.
Mediana (Q1–Q3) nos CSVs; abaixo n + medianas dos detectores:

| Limiar | grupo | n | infra med | final (comb) med | Z med | EDiSON med | infra ~100 %? |
|---|---|---:|---:|---:|---:|---:|:--:|
| **0 % (atual)** | a custo alocação | **57** | **100** | 3,4 | 6,9 | 3,4 | **sim** |
| | b só consumo | 31 | 69,0 | 0,0 | 0,0 | 0,0 | não |
| | c sem custo | 2 | 3,4 | 1,7 | 1,7 | 5,2 | não |
| **ruído (35,6/26,6)** | a custo alocação | 37 | **100** | 3,4 | 6,9 | 3,4 | **sim** |
| | b só consumo | 27 | **100** | 13,8 | **79,3** | 6,9 | **sim** |
| | c sem custo | 26 | 0,0 | 0,0 | 0,0 | 0,0 | não |
| **5 %** | a | 43 | **100** | 3,4 | 6,9 | 3,4 | **sim** |
| | b | 40 | 36,2 | 0,0 | 3,4 | 0,0 | não |
| | c | 7 | 0,0 | 0,0 | 0,0 | 0,0 | não |
| **10 %** | a | 42 | **100** | 3,4 | 27,6 | 0,0 | **sim** |
| | b | 33 | 96,6 | 3,4 | 27,6 | 0,0 | **sim** |
| | c | 15 | 0,0 | 0,0 | 0,0 | 0,0 | não |
| **20 %** | a | 40 | **100** | 3,4 | 6,9 | 3,4 | **sim** |
| | b | 31 | **100** | 3,4 | 31,0 | 6,9 | **sim** |
| | c | 19 | 0,0 | 0,0 | 0,0 | 0,0 | não |

**O 0 % reproduz a `tabela2` atual:** 57 "com custo de alocação" (= os 57 com
`custo_incr>0`); os 33 restantes dividem‑se em 31 "só consumo" + 2 "sem custo".

**Conclusão "infra alarma na mediana ~100 % nas com custo; RTT não":**
- **Grupo (a) custo de alocação — mantém‑se em TODOS os limiares**: infra mediana = 100 %, enquanto a regra final (comb) fica em 3,4 % e o Z em ≤ 27,6 %. Infra crava, RTT não.
- **Grupo (b) só consumo — depende do limiar**: infra mediana sobe para ~100 % nos limiares "ruído", 10 % e 20 % (porque passam a cair ali os casos de 240/320 com 2 instâncias, que a infra marca), mas a **regra final continua baixa** (≤ 13,8 %). Nos limiares 0 % e 5 % a infra do grupo (b) fica em 69 %/36 %. Ou seja: a frase vale **sempre para o custo de alocação**; para "só consumo" a infra só chega a ~100 % quando o limiar separa bem os casos que já escalaram.

---

## 4. Síntese por cenário (mediana das 5 reps) — `fase0_sintese_cenario.csv`

| Carga | Int.% | Δaloc | Δcpu | Δmem | Inst. ataque | **razão RTT** |
|---:|---:|---:|---:|---:|---:|---:|
| 160 | 1 | 0,0 | 5,7 | 2,8 | 1,0 | 1,1 |
| 160 | 5 | 0,0 | 20,2 | 8,5 | 1,0 | 1,1 |
| 160 | 10 | 0,0 | 38,7 | 10,8 | 1,0 | 1,4 |
| 160 | 15 | 0,0 | 57,9 | 5,5 | 1,0 | 1,7 |
| 160 | 20 | 0,0 | 79,4 | 4,4 | 1,0 | 2,1 |
| **160** | **25** | 40,7 | 105,4 | 47,1 | 1,4 | **2,1** |
| 240 | 1 | 0,0 | 4,2 | 3,5 | 1,0 | 1,2 |
| 240 | 5 | 21,2 | 24,8 | 23,8 | 1,2 | 1,5 |
| **240** | 10 | 97,5 | 45,4 | 93,9 | 2,0 | **0,9** |
| **240** | 15 | 100,0 | 106,8 | 108,0 | 2,0 | **0,9** |
| **240** | 20 | 99,2 | 98,8 | 96,3 | 2,0 | **1,1** |
| **240** | 25 | 99,2 | 115,7 | 108,6 | 2,0 | **1,3** |
| **320** | 1 | −1,3 | 5,2 | −2,5 | 1,9 | **0,9** |
| **320** | 5 | 2,2 | 24,3 | 13,1 | 2,0 | **0,9** |
| **320** | 10 | 2,2 | 45,8 | 10,6 | 2,0 | 1,1 |
| **320** | 15 | 2,2 | 71,7 | 6,9 | 2,0 | 1,3 |
| **320** | 20 | 51,9 | 100,7 | 62,5 | 3,0 | 1,4 |
| **320** | 25 | 52,8 | 130,7 | 56,0 | 3,0 | 1,3 |

**Razão do RTT (destaques):**
- **160 RPS/25 %:** razão **2,1** — único ponto de 160 com RTT claramente elevado (e único de 160 com custo de alocação). Abaixo de 25 %, 160 paga só consumo (Δaloc=0), mas o RTT ainda sobe (até 2,1 em 20 %) porque fica com 1 instância saturando.
- **240 RPS:** razão oscila **0,9–1,5**, com **0,9 em 10 % e 15 %** — o RTT durante o ataque fica **igual ou MENOR** que o normal (a frota escalou para 2 e sobra capacidade). Furtividade clássica.
- **320 RPS:** razão **0,9–1,4**, começa **abaixo de 1** (0,9 em 1 % e 5 %) — já roda ~1,9 instâncias no baseline, absorve o ataque sem degradar RTT. Δmem acompanha Δaloc (memória por contêiner é fixa), confirmando que o custo é alocação, não footprint.

---

## 5. Reprodutibilidade (CV entre 5 reps, %) — `fase0_reprodutibilidade.csv`

Máximo do CV por carga (desvio populacional/média):

| Carga | inst_s/custo | cpu_core_s | mem_GB_s | rps_ataque | rps_normal | **RTT** |
|---:|---:|---:|---:|---:|---:|---:|
| 160 | 23,9 | 6,2 | 25,6 | 8,0 | 0,5 | 24,7 |
| 240 | **29,0** | 29,5 | 28,8 | 3,3 | 1,1 | 26,1 |
| 320 | 20,1 | 10,2 | 26,4 | 4,4 | 0,4 | **42,1** |

- **"Até 29 % no custo": CONFIRMADO** — CV do custo/`inst_s` chega a **29,0 %** (240 RPS). (CV de `custo` = CV de `inst_s`, pois são proporcionais.)
- **"Até 42 % no tempo de resposta": CONFIRMADO** — CV da razão do RTT chega a **42,1 %** (320 RPS).
- Consumo também é instável: `cpu_core_s` até 29,5 % (240), `mem_GB_s` até 28,8 % (240). O tráfego em si é estável (rps_normal CV ≤ 1,1 %).

---

## 6. Alarmes fora do ataque — `fase0_alarmes_fora_ataque.csv`

Mesmos detectores e mesma regra de janelas. Mediana (Q1–Q3) ≈ 0 em quase tudo;
reporto mediana e **máximo** (o que importa para resíduo/FP):

**(i) Pós‑ataque [600,780), execuções COM ataque** — mediana 0 %; máximos e nº médio de instâncias no pós‑ataque:

| Carga | Z máx | final máx | infra máx | EDiSON máx | inst. pós‑ataque (média) |
|---:|---:|---:|---:|---:|---:|
| 160 | 17,6 | 17,6 | 5,9 | 11,8 | **1,00** |
| 240 | 64,7 | 11,8 | **100,0** | 41,2 | **1,29** |
| 320 | 52,9 | 17,6 | 23,5 | 17,6 | **1,90** |

Efeito residual real: em **320** a frota **não volta a 1 instância** no pós‑ataque
(média 1,90) e em **240** fica em 1,29 — por isso a infra ainda dispara em até
100 % das janelas pós‑ataque em alguma rep de 240. A **mediana é 0** (a maioria
volta ao normal), mas há cauda de custo residual. Em 160 volta a 1,00 (sem resíduo).

**(ii) [600,780), execuções SÓ normais** — tudo 0 (mediana e máximo), exceto EDiSON
máx 11,8 % numa rep de 320. Limpo.

**(iii) Referência [60,300), execuções COM ataque** — mediana 0 %. Máximos: Z sobe a
**52,2 % em 320** (e 13 % em 240) — é a **referência instável** gerando FP do Z
robusto; a **regra final (comb) máx fica em 8,7 %** (o filtro 1,8× contém o FP), e
infra = 0. Confirma que o Z sozinho sofre com a referência de 320, mas a regra final
não.

---

## 7. Margem do detector de infraestrutura — `fase0_margem_infra.csv`

`margem = limiar_infra_rc − xinfra_base_media_rc` (= 3σ do X do baseline) e
`dxinfra_mean` (aumento médio de X no ataque). Medianas:

| Carga | margem (3σ), mediana | conferência texto |
|---:|---:|---|
| 160 | ~6,1 (pct 0: 6,6) | **"~6" ✓** |
| 240 | ~9,7–10,5 (pct 0: 9,7) | **"~10" ✓** |
| 320 | ~30–47 (pct 0: 41,2) | **"~37" ✓** (mediana varia 19,7–47 entre intensidades) |

`dxinfra_mean` (aumento de X) em **320**, ataques **≤ 10 %**: 320/1 = 4,1; 320/5 =
13,3; **320/10 = 25,9** → **"aumento de até 26 nos ataques de até 10 % em 320":
CONFIRMADO** (25,9 ≈ 26). Como a margem em 320 (~37) é muito maior que esse aumento
(~26), a infra **não** dispara nos ataques fracos de 320 — coerente com os baixos
infra_pct nessas células.

---

## 8. Conferência CUSUM / JS — `fase0_cusum_js.csv`

Mediana por carga × intensidade (pontos relevantes):

| Carga/Int. | CUSUM med | JS med |
|---|---:|---:|
| 160 / 15 | 6,9 | 0,0 |
| **160 / 20** | **72,4** | **96,6** |
| 160 / 25 | 41,4 | 58,6 |
| 240 / 25 | 6,9 | 3,4 |
| 320 / 25 | 0,0 | 96,6 |

**"72 % (CUSUM) e 97 % (JS) com 160 RPS a partir de 20 %": CONFIRMADO no ponto
160/20** (CUSUM 72,4 %, JS 96,6 %). **Ressalva:** não é monotônico "≥ 20 %" — em
160/25 os dois **caem** (CUSUM 41,4 %, JS 58,6 %), porque com intensidade 25 % o
160 começa a escalar (1→1,4 inst.) e muda a referência/variância. O par 72/97 é o
**pico, em 20 %**, não um patamar sustentado a partir de 20 %. Sugiro o texto dizer
"em 160 RPS/20 %" em vez de "a partir de 20 %".

---

## Resumo das conferências de texto
| Afirmação no texto | Resultado |
|---|---|
| inst_s bate com o custo atual | **✓ idêntico** (max\|dif\| = 0) |
| infra alarma ~100 % (mediana) nas com custo, RTT não | **✓ para custo de alocação**, em todos os limiares; "só consumo" depende do limiar |
| custo varia até 29 % entre reps | **✓** (29,0 % em 240) |
| RTT varia até 42 % entre reps | **✓** (42,1 % em 320) |
| margens ~6 (160), ~10 (240), ~37 (320) | **✓** |
| aumento de X até 26 nos ataques ≤10 % em 320 | **✓** (25,9) |
| CUSUM 72 % / JS 97 % em 160 a partir de 20 % | **✓ em 160/20**; cai em 25 % (é pico, não patamar) |

**Mensagem central reforçada:** o custo do W‑EDoS é de **alocação** (mais
instâncias) e de **consumo de CPU**, **não de footprint de memória** (fixo ~13 MiB/contêiner);
a infraestrutura (X = inst×CPU) crava o ataque na mediana das execuções com custo,
enquanto os detectores de RTT quase não veem — e o RTT ainda cai abaixo de 1 em
240/320, a furtividade.
