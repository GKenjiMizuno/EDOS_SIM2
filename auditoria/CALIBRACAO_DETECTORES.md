# Calibração dos detectores estatísticos (EntCusumZV3)

Documento de auditoria. Reúne a proveniência da bateria, as definições de
população, a varredura do fator de magnitude (`baseline_ratio`) e a tabela por
método, no formato "FPR / TPR_todos / TPR_dano" da avaliação em reps pares.
Classificação de cada afirmação: **[MED]** medido, **[COD]** do código,
**[INF]** inferido, **[INC]** incerto.

Fontes: `calibracao_parametros_detectores.py` (§129), `calibracao_z_entropia.py`
(§138), `auditoria/calibracao_regra_final.py` (este trabalho); tabelas
`experiment_results/deteccao_pos_lb/resultados/T18*.csv`, `T20*.csv`.

---

## 1. Proveniência: a bateria é PÓS load balancer

- `load_balancer.py` entrou em **2026-09-25** (git `32e9bc4`). **[MED]**
- A pasta `experiment_results/deteccao_pos_lb` é a **reavaliação da detecção
  "pós load balancer"** (§117, título); o catálogo foi montado em 2026-09-30. **[COD]**
- Todos os arquivos das execuções usadas na calibração têm data de modificação
  entre **2026-09-25 e 2026-10-19** (0 execuções antes de 25/09). **[MED]**
- Logo, os dados de calibração são **posteriores à entrada do load balancer**
  (endpoint único, com o LB client-side ativo). **[INF]**
- Ressalva: a data de modificação não é prova absoluta da data de coleta
  original, e o catálogo reúne famílias cujos *desenhos* nasceram em sessões
  anteriores; mas os arquivos fisicamente usados são todos datados ≥ 25/09. **[INC]**

> Correção: a calibração NÃO é pré-load-balancer. É pós-LB, endpoint único.

---

## 2. Definições de população (contam EXECUÇÕES, não janelas)

`calibracao_parametros_detectores.py`: **[COD]**

- **NEG** (linha 48): execução **sem ataque**, `normal_wu == 10`, `normal_nom ≤ 640`
  rps, sem captura de pacote. → 331 execuções (141 na avaliação).
- **POS** (linha 46): execução **com ataque**, janela de ataque 20–160 s
  (`|atk_ini−20|<1` e `|atk_fim−160|<2`), sem captura, excluídas S9–S11 (teto de
  GIL do gerador). → 892 execuções (327 na avaliação).
- **POS_D** (linha 47): POS que **escalou no ataque** (`escalou_no_ataque`, i.e.
  houve `SCALE_UP` na janela de ataque). → 300 execuções (107 na avaliação).
  Definição de "dano" = **SCALE_UP durante o ataque** (não é aumento de RTT nem
  erro). **[COD]**
- **Alarme por execução**: a função `taxas` agrupa as janelas por `run_id` e usa
  `.any()` — a execução é "detectada" se **≥ 1 das 13 janelas** (t0 = 20..140 s,
  20 s cada) alarmar (linhas 64–73). **[COD]**
- **Seleção/avaliação**: seleção = reps **ímpares**; avaliação = reps **pares**
  (hold-out; linha 49). **[COD]**

Taxas: FPR = detectadas entre as NEG; TPR_todos = detectadas entre as POS;
TPR_dano = detectadas entre as POS_D.

---

## 3. Bateria de calibração (endpoint único, pós-LB)

Agregado das execuções POS/NEG (de `runs.csv`): **[MED]**

| Eixo | Valores |
|---|---|
| RPS normal (agregado) | 20, 40, 80, 100, 160, 200, 300, 320, 640, 1280, 2560 |
| WU do tráfego normal | 10 (fixo) |
| WU do ataque | 100 000 a 500 000 (passos de 25 000; + 300 000) |
| Nº de atacantes | 1, 2, 4 |
| Intensidades do ataque | 0,5%, 1%, 5%, 10%, 15%, 20%, 25% |
| Timing do ataque | janela única 20–160 s (140 s) |
| Repetições | 5 (ímpares→seleção, pares→avaliação) |
| Famílias POS | atacantes_intensidade_grid, wedos_grid, combined_sweep, desempate_combinado_isolado |
| Famílias NEG | normal_baseline, clients_rps_grid, normal_isolado_pos_lb |
| Janelas por execução | 13 (t0 = 20,30,…,140 s; 20 s, passo 10 s) |

Observação: é uma bateria **single-endpoint**. A bateria **multi-endpoint**
`edos_multi_endpoint_iso2` do Capítulo 5 (780 s, ataque 300–600 s) **não** entra
aqui — os limiares foram calibrados no single-endpoint e **aplicados** ao
multi-endpoint. **[COD/INF]**

---

## 4. Varredura do fator de magnitude `baseline_ratio` (T18a, seleção)

Critério de aceitação: **FPR ≤ 5% E TPR_dano ≥ 95%**. **[MED]**

| ratio | FPR (%) | TPR_dano (%) | TPR_todos (%) |
|---|---|---|---|
| 1,18 | 7,89 | 100 | 99,8 |
| 1,25 | 6,84 | 100 | 98,6 |
| **1,32** (início da faixa) | 4,74 | 100 | 97,0 |
| 1,48 | 3,68 | 100 | 95,6 |
| **1,77 (≈1,8 padrão)** | 3,68 | 100 | 93,1 |
| 1,98 | 3,68 | 100 | 90,1 |
| 2,50 | 2,11 | 100 | 82,7 |
| **3,53 (centro log da faixa)** | 1,05 | 100 | 73,5 |
| 5,00 | 0,00 | 100 | 64,8 |
| 8,41 | 0,00 | 99,5 | 52,9 |
| 10,0 | 0,00 | 99,5 | 48,9 |

- Faixa aceitável: **1,32× – 10×**. **[MED]**
- Centro log calculado = **3,53×** (valor que o script "escolheria"). **[MED]**
- O padrão **1,8× não é o centro**: foi herdado do §26 (substituiu o piso fixo
  de 50 ms) e **mantido** porque dá maior sensibilidade (TPR_todos 91% vs 75% em
  3,5×) ainda com FPR ≤ 5%. **[COD/INF]**

---

## 5. Tabela por método (avaliação = reps pares; NEG=141, POS=327, POS_D=107)

De T18d (§129), T20b (§138) e `auditoria/calibracao_regra_final.py`: **[MED]**

| Método | FPR (%) | TPR_todos (%) | TPR_dano (%) |
|---|---|---|---|
| Entropia ΔH clássico (>0,2) | 8,51 | 40,4 | 75,7 |
| **Jensen-Shannon (>0,078)** | **2,13** | **71,0** | **100** |
| Z clássico (>3,5 vs janela anterior) | 100 | 100 | 100 |
| **Z robusto (k=15, f=1,9%)** | **0,71** | **99,4** | **100** |
| CUSUM 5σ (padrão antigo) | 74,5 | 100 | 100 |
| **CUSUM 1000σ** | **4,96** | **95,7** | **100** |
| Filtro magnitude >1,5× | 5,67 | 95,7 | 100 |
| **Filtro magnitude >1,8×** | **4,26** | **91,1** | **100** |
| Filtro magnitude >3,5× | 2,13 | 75,2 | 100 |
| **REGRA FINAL: 1,8× E (Z robusto OU CUSUM 1000σ)** | **4,26** | **91,1** | **100** |

Notas: **[MED/INF]**
- Z robusto e JS confirmados idênticos à T20b (§138); filtro 1,8× e CUSUM 1000σ
  idênticos à T18d (§129).
- A **regra final = filtro 1,8×** nestas populações: sempre que a magnitude passa
  de 1,8×, o Z robusto ou o CUSUM 1000σ também disparam, então o "E (Z OU CUSUM)"
  não remove nenhuma execução. O filtro de magnitude é a trava que define
  sensibilidade e FPR; Z/CUSUM dão robustez de forma e cobrem casos onde o RTT
  sobe sem a magnitude média cruzar o piso (não presentes neste conjunto).
- Z clássico e CUSUM 5σ são inválidos em RTT por requisição (~3200 amostras/
  janela, cauda pesada) → FPR 100% e 74,5%. Por isso o Z passou a robusto e o h
  subiu para 1000σ. **[MED/§117]**

---

## 6. Reprodutibilidade

Tudo acima é reprodutível **sem novas simulações**, só reprocessando logs/janelas
já salvos: **[INF]**
- Itens 4 e 5 (T18/T20): leem `windows.csv.gz` e `T20_janelas_z_entropia.csv.gz`
  (janelas já extraídas) — segundos.
- A regra final: `auditoria/calibracao_regra_final.py` junta as duas e computa —
  segundos.
- Nenhuma dependência de Docker ou de coleta nova.
