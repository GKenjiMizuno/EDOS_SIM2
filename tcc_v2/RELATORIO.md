# TCC v2 — Relatório de reprocessamento offline

Reorganização do capítulo de resultados por questões de pesquisa, **a partir dos
dados já existentes**. Nenhuma simulação nova; nenhum parâmetro de detector ou do
simulador foi alterado. Todo número abaixo vem de reprocessamento offline dos CSVs
em `experiment_results/`.

Convenção de classificação: **[MED]** medido, **[COD]** do código, **[INF]** inferido, **[INC]** incerto.

---

## 0. Definições fixas usadas em tudo

- **Detectores estatísticos (EntCusumZV3):** janelas de 20 s com passo de 10 s;
  referência (baseline) = RTT em t∈[60,300) s; Z robusto `z>15` em `>1,9%` das
  amostras; CUSUM `κ=0,5σ`, `h=1000σ` com reinício; JS `>0,078` (reportada, fora
  da regra); **regra final** = RTT médio da janela `> 1,8×` a média da referência
  **E** (Z **OU** CUSUM). **[COD]**
- **Detector de infraestrutura:** `X = nº instâncias × CPU média por instância`;
  janela anômala se a **média de X na janela** `> μ+3σ` da referência [60,300) da
  própria execução (mesmas janelas 20 s/10 s). **[COD]**
- **EDiSON (fiel ao paper):** fusão CPU + entropia de Rényi do RTT via DES/Holt +
  intervalo de previsão; alerta quando **ambas** são inesperadas no mesmo instante
  (ver §5). **[COD]**
- **Janela de ataque (definição única, aplicada a TUDO):** janelas de 20 s
  **totalmente dentro** de [300,600) s, isto é `fim−20 ≥ 300` e `fim ≤ 600` →
  **29 janelas** (t0 = 300,310,…,580). **Para execuções sem ataque usa-se a mesma
  regra** (região [300,600)), de modo que os falsos positivos são comparáveis janela
  a janela com a detecção. **[COD/decisão]**

> **Decisão e divergência registrada:** o script canônico do TCC (`auditoria/audit_core.py`,
> que gera `auditoria/_perrun.csv`) mede os falsos positivos das execuções sem ataque
> sobre **todas** as janelas pós-referência [300,780) (**48 janelas**), não sobre
> [300,600). Nos cenários **com ataque** as duas regras coincidem exatamente (verificado:
> divergência 0). Só mudam os **falsos positivos** das execuções 0%. Aqui adotei a regra
> única [300,600) e **reporto a diferença** em vez de "corrigir" (ver §8, FP).

---

## 1. Tabela-síntese (resultado central) — Tarefa 1

Script: `tcc_v2/build_core.py` (base por execução) + `tcc_v2/build_tabelas.py`.
Fonte: `experiment_results/edos_multi_endpoint_iso2/` + `auditoria/_perrun.csv`.
Saídas: `tcc_v2/tabela1_sintese.csv`, `tcc_v2/tabela1_sintese.tex`,
`tcc_v2/tabela1_fp_sem_ataque.csv`.

Uma linha por cenário (3 cargas × 6 intensidades + 1 linha 0% por carga). Todas as
métricas são **mediana das 5 repetições**; IQR (Q1–Q3) entre parênteses nas colunas
contínuas. Colunas de detecção = % das 29 janelas de ataque com alarme (na linha 0%
são **falsos positivos**, mesma regra de janela).

Colunas: `inst. ataque` (média de instâncias em [300,600)); `Δcusto%` (custo em
[300,600) vs mediana das execuções 0% da mesma carga); `ΔX (pp)` (carga total média
no ataque − média da referência, pontos percentuais); `razão RTT` (RTT do cliente
legítimo ataque/ref, rótulo `normal` do `rtt_log`); `Z/CUSUM/JS/1,8×/Final/Infra/EDiSON`
(% janelas com alarme); `Esc. ref.` (nº de reps que escalaram antes do ataque).

**Resumo dos valores medianos** (tabela completa nos CSV/TeX):

| Carga | Int% | Inst.atq | Δcusto% | ΔX(pp) | razão RTT | Final% | Infra% | EDiSON% |
|---|---|---|---|---|---|---|---|---|
| 160 | 0 | 1,0 | — | ~0 | 1,0 | 0 | 0 | 0 |
| 160 | 10 | 1,0 | 0 | 11 | 1,42 | 7 | 100 | 7 |
| 160 | 20 | 1,0 | 0 | 22 | 2,14 | 100 | 100 | 10 |
| 160 | 25 | 1,4 | 41 | 29 | 2,09 | 59 | 100 | 17 |
| 240 | 10 | 1,97 | 97 | 21 | 0,95 | 0 | 90 | 0 |
| 240 | 25 | 1,98 | 99 | 50 | 1,33 | 7 | 100 | 3 |
| 320 | 10 | 2,0 | 2 | 26 | 1,11 | 0 | 3 | 0 |
| 320 | 25 | 2,98 | 53 | 73 | 1,34 | 7 | 100 | 3 |

**Falsos positivos sem ataque (0%), regra única [300,600)** — `tabela1_fp_sem_ataque.csv`:
todos os métodos **0%** em 120/160/200/240/280 rps; em **320 rps** só o filtro 1,8×
isolado dá 6,9% (mediana). Z, CUSUM, JS, regra final, infra e EDiSON = 0%.

Leitura central: em **240 rps** a infra crava 90–100% enquanto a regra final fica em
0–7% — o quadrante "infra vê / RTT não vê" é a assinatura do W-EDoS furtivo. Em
**320 rps** a referência já está escalada (≈1,9 instâncias) e o ataque fraco (≤10%)
mal aparece; de 15% em diante a infra satura.

---

## 2. Recorte por custo — Tarefa 2

Script: `build_tabelas.py`. Classificação **por execução** (90 execuções com ataque)
pelo próprio aumento de custo em [300,600) vs referência da carga. Saída:
`tcc_v2/tabela2_recorte_custo.csv`/`.tex`.

| Grupo | N | Regra final % (med, IQR) | Infraestrutura % (med, IQR) |
|---|---|---|---|
| (a) todos com ataque | 90 | 3,4 (0–16) | 94,8 (1–100) |
| (b) com aumento de custo (>0) | 57 | 3,4 (0–17) | **100,0** (14–100) |
| (c) sem aumento de custo | 33 | 0,0 (0–14) | 58,6 (0–100) |

Interpretação: **onde há dano econômico real (b), a infraestrutura detecta 100%** das
janelas (mediana) e a regra final continua em 3,4% — exatamente a lacuna que motiva a
fusão infra+RTT. Nos cenários sem custo (c) a infra cai para 58,6% (ataque pequeno,
absorvido sem escalar).

---

## 3. Estatísticas do dataset — Tarefa 3

Script: `tcc_v2/build_stats.py`. Saída: `tcc_v2/dataset_stats.csv`.

| Bateria | Pasta | Execuções | Linhas | traffic_capture | Tamanho |
|---|---|---|---|---|---|
| Multi-endpoint | `experiment_results/edos_multi_endpoint_iso2` | 120 | metrics 18.720 · rtt_log **22.532.160** | **120/120 VAZIOS** | 1.139,6 MB |
| Calibração | `experiment_results/deteccao_pos_lb` | 1.518 catalogadas | janelas pré-extraídas | 100% vazios (§117) | 18,8 MB |
| Capacidade multi | `auditoria/capacidade_multi_mix.csv` | 8 pontos (20–2560) | — | — | — |
| Capacidade single | `auditoria/capacidade_single_wu10.csv` | 8 pontos (20–2560) | — | — | — |

**Colunas por arquivo** (multi-endpoint):
- `metrics_*.csv`: `elapsed_time_s` (s, tick de 5 s), `num_instances`, `average_cpu_percent`
  (CPU média por instância), `mem_usage`, `avg_rtt_ms`, `decision` (SCALE_UP/DOWN/NO_ACTION),
  `active_containers_names`, `label` (normal/attack), `host_cpu_percent`.
- `rtt_log_*.csv`: `timestamp` (epoch s), `rtt` (ms), `label` (normal/attack), `work`
  (unidades de trabalho da requisição — permite separar endpoints).
- `traffic_capture_*.csv`: **vazios** (só cabeçalho) em todo o dataset — `tcpdump` sem
  capability no host (`getcap` vazio, §117). **Afeta apenas features de pacote da ML;
  a detecção por RTT/infra não usa esse arquivo.**

**Rótulos e contagens** [MED]: em `metrics` — normal 13.320 linhas, attack 5.400.
Em `rtt_log` (ex. execução de 25%) — normal ~123.827, attack ~12.105; o ataque é uma
pequena fração das requisições (coerente com intensidade ≤25%).

**Informação pessoal / caminhos de máquina** [MED]: varredura por `bibie`, `/home/`,
`C:\Users`, `OneDrive`, `@gmail` no **conteúdo** dos CSV → **nenhum hit**. `runs.csv`
da calibração usa caminhos **relativos** (`experiment_results/...`). ⚠️ O único dado
sensível não está nos arquivos, mas no **caminho do diretório de trabalho** do repositório
(`/mnt/c/Users/bibie/OneDrive/...`), que contém o nome de usuário — irrelevante para os
CSV publicados, mas convém publicar a partir de um clone em caminho neutro. As colunas
`active_containers_names` (`target_instance_N`) não são sensíveis.

---

## 4. Reprodutibilidade — Tarefa 4

Script: `build_tabelas.py`. Saída: `tcc_v2/tabela4_reprodutibilidade.csv` (desvio-padrão
e CV% das 5 reps de: RPS normal/ataque alcançado, CPU da referência, instâncias no
ataque, custo e razão RTT).

**Estável:** RPS alcançado (normal e ataque) tem CV < 2% em quase todos os cenários —
a geração de tráfego é reprodutível. CPU da referência CV ~3–15%.

**Maior variação** [MED] (CV% de custo / instâncias no ataque):

| Cenário | CV custo | CV inst | CV RTT | Causa provável |
|---|---|---|---|---|
| 240/25 | 29% | 29% | 26% | **240 rps é o fio da navalha do autoscaler**: algumas reps escalam no ataque, outras não → nº de instâncias bimodal |
| 240/5 | 26% | 26% | 25% | idem (intensidade baixa, decisão de escalar no limite) |
| 160/25 | 24% | 24% | 25% | única carga/intensidade em que 160 rps às vezes escala |
| 320/1 | 20% | 20% | 28% | referência de 320 já instável (1–2 instâncias) → custo e RTT oscilam entre reps |
| 320/15 | 19% | 19% | 30% | referência instável + ataque no limiar |

Conclusão: a variabilidade **não é ruído de medição**; concentra-se onde a decisão de
escalonamento é binária e sensível (240 rps) ou onde a própria referência oscila
(320 rps). É exatamente o que a tabela-síntese resume com o IQR.

---

## 5. EDiSON completo — Tarefa 5

Script: `edison.py` (não alterado), orquestrado por `build_core.py`. **Rodou sobre as
120 execuções (com e sem ataque) sem erro e sem exigir nenhuma decisão de parâmetro** —
portanto não precisei parar aqui.

**Parâmetros atuais do módulo (documentados no próprio `edison.py`)** [COD]:
`A=0,3` (nível), `γ=0,05` (tendência), `η=2,5` (largura do PI), ordem de Rényi `α=1`
(⇒ Shannon), janela de entropia 20 s, 10 faixas log, referência [60,300), passo da
grade 5 s. Fusão: alerta quando **CPU inesperada (só acima)** E **entropia do RTT
inesperada (qualquer lado)** no mesmo instante.

**Detecção (mediana das 5 reps, % janelas de ataque)** e **FP** [MED]:

| Carga | 5% | 10% | 15% | 20% | 25% | FP(0%) |
|---|---|---|---|---|---|---|
| 160 | 0 | 7 | 7 | 10 | 17 | 0 |
| 240 | 7 | 0 | 3 | 3 | 3 | 0 |
| 320 | 0 | 0 | 3 | 3 | 3 | 0 |

**Resultado (importante para o texto):** o EDiSON fiel ao paper é **muito menos sensível
que o detector de infraestrutura isolado**. No caso central 240/10% a infra dá 90% e o
EDiSON dá **0%**. Causa [INF]: a fusão exige que a **entropia do RTT** também fique fora
do intervalo de previsão, e no W-EDoS furtivo o RTT do cliente quase não se altera — então
a condição de entropia raramente dispara, "desarmando" a fusão. FP = 0% em todas as cargas.
Não é falha do módulo; é consequência direta do critério de fusão do paper. O detector de
infraestrutura usado no TCC (só `X > μ+3σ`, sem exigir a entropia) é a simplificação que
recupera a sensibilidade perdida.

---

## 6. Tabela de parâmetros do simulador — Tarefa 6

Fontes: `config.py`, parser de CLI em `main_orchestrator.py`, formato de
`perfis_endpoints.json`. Coluna "valor na bateria" = o usado na multi-endpoint
(perfil `sotelo_4ep` + overrides dos scripts de sweep).

**(a) Configurações gerais**

| Parâmetro | Descrição | Padrão (config.py) | Flag CLI | Chave no perfil | Bateria |
|---|---|---|---|---|---|
| Duração | duração total da simulação | `SIMULATION_DURATION_SECONDS=180` | `--duration` | `execucao.duration` | **780 s** |
| Início do ataque | quando o ataque começa | `ATTACK_START_TIME_SECONDS=20` | `--attack-start` | `execucao.attack_start` | **300 s** |
| Duração do ataque | janela única do ataque | `PULSE_DURATION=140` | `--pulse-duration` | `execucao.pulse_duration` | **300 s** (300–600) |
| Intervalo do laço | período de monitor/scaling | `MONITOR_INTERVAL_SECONDS=5` | — | — | 5 s |
| Timeout HTTP | timeout por requisição | **2 s fixo (hardcoded nos injetores vivos)** | — | — | **2 s** |

> **Correção (timeout):** `config.HTTP_REQUEST_TIMEOUT_SECONDS=10` **não vale na bateria** —
> ele só é lido pelo módulo morto `traffic_injector.py` (não importado). Os injetores vivos
> `traffic_injectorV0.py:35` e `normal_traffic.py:52` usam `timeout=2` fixo (margem
> `f.result(timeout=3)`). Portanto o **Cap. 4 (2 s) está certo**; o config 10 s é código morto.

**(b) Aplicação alvo**

| Parâmetro | Descrição | Padrão | Flag | Perfil | Bateria |
|---|---|---|---|---|---|
| Work normal | custo de CPU por req. normal | `NORMAL_WORK_UNITS=10` | `--normal-work-units` | `endpoints[].work` | mix 1000/5000/10000/50000 |
| Modo do work normal | único ou distribuição | `NORMAL_WORK_UNITS_MODE="single"` | `--normal-work-dist` | `endpoints[].pct` | **multi** (40/30/20/10%) |
| Work ataque | custo por req. de ataque | `ATTACK_WORK_UNITS=5000` | `--work-units` | `ataque_endpoint` | **50000** |
| Concorrência por instância | workers do ProcessPool | `INSTANCE_MAX_CONCURRENT_REQUESTS=2` | — | — | 2 |
| Porta inicial | 1ª porta de host publicada | `STARTING_HOST_PORT=8080` | — | — | 8080+ |

**(c) Autoscaler**

| Parâmetro | Descrição | Padrão | Flag | Perfil | Bateria |
|---|---|---|---|---|---|
| Limiar scale-up | %CPU p/ subir | `CPU_THRESHOLD_SCALE_UP=60` | — | — | 60% |
| Limiar scale-down | %CPU p/ descer | `CPU_THRESHOLD_SCALE_DOWN=25` | — | — | 25% |
| Cooldown | intervalo entre ações | `SCALE_COOLDOWN_SECONDS=20` | — | — | 20 s |
| Mín. instâncias | — | `MIN_INSTANCES=1` | — | — | 1 |
| Máx. instâncias | — | `MAX_INSTANCES=4` | — | — | 4 |

**(d) Tráfego normal**

| Parâmetro | Descrição | Padrão | Flag | Perfil | Bateria |
|---|---|---|---|---|---|
| RPS normal **por cliente** | taxa de cada cliente (×nº clientes = agregada) | `HTTP_NORMAL_RPS_PER_CLIENT=10` | `--normal-rps` | `execucao.normal_rps` | **40/60/80** (agg. 160/240/320) |
| Nº de clientes | clientes normais concorrentes | `HTTP_NORMAL_NUM_CLIENTS=4` | `--normal-clients` | `execucao.normal_clients` | 4 |

> **Correção (--normal-rps):** a flag é **RPS por cliente**, não agregada (`main_orchestrator.py:513`
> faz `HTTP_NORMAL_RPS_PER_CLIENT = args.normal_rps`). O lançador `run_edos_multi_endpoint_iso2.py:72`
> passa `--normal-rps = agregado/4` com `--normal-clients 4`, logo **40/60/80 por cliente × 4 = 160/240/320
> agregado** (o sufixo `agg160` é o agregado). A Tab. 5.1 (40/60/80 por cliente) está certa; a coluna
> "Bateria" da §1 refere-se ao agregado. O ataque é análogo: `--rps = agregado·pct/100/4` por atacante × 4.
| Distribuição de endpoints | mistura work:% | `NORMAL_WORK_UNITS_DIST` | `--normal-work-dist` | `endpoints[]` | 1000:40 5000:30 10000:20 50000:10 |

**(e) Ataque**

| Parâmetro | Descrição | Padrão | Flag | Perfil | Bateria |
|---|---|---|---|---|---|
| Endpoint/carga alvo | onde o ataque incide | — | `--work-units` | `ataque_endpoint` | work=50000 |
| Nº de atacantes | threads de ataque | `HTTP_ATTACK_NUM_ATTACKERS=4` | `--attackers` | `execucao.attackers` | 4 |
| RPS por atacante | taxa por atacante | `HTTP_ATTACK_REQUESTS_PER_SECOND_PER_ATTACKER=10` | `--rps` | — | definido pela intensidade (1–25% da carga) |

Perfil usado: `sotelo_4ep` em `perfis_endpoints.json` (flag `--perfil`).

---

## 7. Figuras novas — Tarefa 7

Script: `tcc_v2/build_figuras.py`. Todas em `tcc_v2/figuras/` como **PDF vetorial + PNG
300 dpi**, largura ~16 cm, fonte ≥ 9 pt, rótulos em português, vírgula decimal, sem
título geral dentro da figura.

- `fig_a_capacidade_multi` — capacidade multi-endpoint (2×2): taxa alcançada × configurada,
  instâncias, CPU/instância com limiares 60/25%, carga total X. Fonte `capacidade_multi_mix.csv`.
- `fig_b_efeito_ataque` — efeito do ataque (1×2): instâncias no ataque e aumento de custo,
  mediana + IQR, por carga e intensidade. Fonte `perrun_v2.csv`.
- `fig_c_caso_240_25_rep5` — estudo de caso furtivo (4 painéis ≤17 cm): CPU+instâncias;
  carga total com μ+3σ; RTT por janela com média da ref. e 1,8×; faixa de alarmes (regra
  final e infra). Mostra infra 100% vs regra final quase muda.
- `fig_d_caso_320_25_rep2_vs_rep4` — rep. 2 (referência **instável**, 1,8×=9,3 → regra final
  quase não dispara) vs rep. 4 (referência **estável**, 1,8×=7,6 → regra final dispara no
  ataque). Ilustra como a instabilidade da referência esconde o ataque do detector de RTT.

---

## 8. Conferência de números — Tarefa 8

Script: `tcc_v2/build_stats.py`. Saída: `tcc_v2/conferencia.csv`.

| Afirmação no texto | Calculado (fonte) | Veredito |
|---|---|---|
| Vazão ~800 (multi) / ~850 (single) | max `real_rps` = **801** (multi) / **871** (single); plateau em 1280–2560 planejado | **CONFIRMA** (é o teto de vazão alcançada) |
| 320 rps: 33 de 35 escalaram antes do ataque | 33/35 pelas duas definições (≥2 instâncias na ref. **e** houve SCALE_UP na ref.) | **CONFIRMA** |
| 160: +40% custo só com 25% | +41% @25%, 0% nas demais | **CONFIRMA** |
| 240: +20% @5% e +100% de 10–25% | +21% @5%; +97/100/99/99% @10/15/20/25% | **CONFIRMA** |
| 320: +50% @20% e 25% | +52% @20%, +53% @25% | **CONFIRMA** |
| Regra final 160: 7%(10),69%(15,IQR3–69),100%(20),59%(25,IQR24–79) | 6,9 / 69,0(3–69) / 100 / 58,6(24–79) | **CONFIRMA** |
| 240 e 320: regra final ≤7% (mediana) | max mediana 240=6,9% · 320=6,9% | **CONFIRMA** |
| Z robusto 320: 79%–97% (15–25%) | medianas 15/20/25% = 96,6 / 79,3 / 96,6 | **CONFIRMA** (limite inferior = **79**, não 80) |
| Infra 160: 21%(5), 100% a partir de 10% | 20,7% / 100% | **CONFIRMA** |
| Infra 240: 3%(5), 90%(10), 100% a partir de 15% | 3,4 / 89,7 / 100 | **CONFIRMA** |
| Infra 320: 3%(10), 100% a partir de 15% | 3,4 / 100 | **CONFIRMA** |
| FP sem ataque 320: Z 4,2% / regra 4,2% / filtro 12,5%; infra 4,2% em 240 e 320 | ver abaixo | **CORRIGIR** |
| Calibração: Z robusto 0,7% FP / 99,4% det | 0,71% / 99,39% | **CONFIRMA** |
| Calibração: regra final 4,3% / 91,1% | 4,26% / 91,13% | **CONFIRMA** |

**Correções/divergências a declarar no texto:**

1. **Z robusto 320 rps: o correto é "79% a 97%"**, não "80%". A mediana em 20% é
   **79,31%** (arredonda para 79). O "80%" que aparece no Cap. 5 é arredondamento indevido;
   a Conclusão ("79–97%") está certa.

2. **Falsos positivos sem ataque — os valores 4,2% / 12,5% / 4,2% são MÁXIMOS entre as 5
   reps, não medianas.** A **mediana** do FP é ~0 em todos os métodos (sobre [300,780),
   regra do `_perrun`: Z=0, regra final=0, filtro 1,8×=6,2%, infra=0 em 320; tudo 0 em 240).
   Os números do texto correspondem à **pior repetição** (320: Z máx 4,2% = 2/48 janelas,
   filtro máx 12,5% = 6/48, infra máx 4,2%; 240: infra máx 4,2%). Recomendo no texto dizer
   "no máximo 4,2%/12,5% em uma das cinco repetições" ou reportar a mediana (~0). Sobre a
   janela única [300,600) os FP são ainda menores (0% exceto filtro 1,8× = 6,9% em 320).

3. **Definição de janela dos FP:** `_perrun` usa [300,780) (48 janelas) para as execuções
   0%; este reprocessamento usa [300,600) (29 janelas) para manter uma regra única. Nos
   cenários **com ataque** as duas regras dão resultados idênticos.

---

## 9. Arquivos gerados (`tcc_v2/`)

Scripts: `build_core.py`, `build_tabelas.py`, `build_stats.py`, `build_figuras.py`.
Dados: `perrun_v2.csv` (base por execução, 120 linhas), `tabela1_sintese.csv`/`.tex`,
`tabela1_fp_sem_ataque.csv`, `tabela2_recorte_custo.csv`/`.tex`,
`tabela4_reprodutibilidade.csv`, `dataset_stats.csv`, `conferencia.csv`,
`_divergencias.csv`. Figuras: `figuras/fig_{a,b,c,d}_*.{pdf,png}`.

---

## 10. Limitações / ameaças à validade (declarar no texto)

1. **`traffic_capture.csv` vazio em 100% do dataset** (tcpdump sem capability). Qualquer
   feature de pacote para ML é inexistente nestes dados; a detecção por RTT/infra não é
   afetada. **[MED]**
2. **Calibração em bateria diferente da de resultados.** Os limiares (1,8× / 1000σ / z_k=15
   / JS 0,078 / η=3 da infra) foram calibrados na bateria **single-endpoint pós-load-balancer**
   (`deteccao_pos_lb`) e **aplicados** à bateria multi-endpoint. Validade externa a declarar. **[MED]**
3. **Referência instável em 320 rps.** Em 320 rps o sistema já escala durante a própria
   referência (≈1,9 instâncias; 33/35 execuções), o que (a) torna a razão RTT e o custo
   mais variáveis entre reps e (b) eleva o limiar 1,8× o suficiente para esconder o ataque
   do detector de RTT em algumas reps (ver fig. d). **[MED/INF]**
4. **Autoscaler binário em 240 rps** produz variância alta (CV até 29%) por bimodalidade de
   escalonamento — as medianas resumem bem, mas as caudas importam (daí o IQR nas tabelas). **[MED]**
5. **5 repetições por célula** — amostra pequena para estimar caudas; IQR é mais honesto que
   desvio. **[INF]**
6. **EDiSON fiel ao paper é conservador** (0–17% de detecção) por exigir anomalia simultânea
   de entropia do RTT, ausente no furtivo; o detector de infra usado no TCC é a simplificação
   que recupera a sensibilidade. Declarar que o "EDiSON" do TCC é a versão de infra, não a
   fusão completa. **[MED/COD]**
7. **CUSUM autocalibrado** perde sensibilidade quando a referência é ruidosa (κ e h escalam
   com σ da própria execução) — fonte de variação entre reps no mesmo cenário. **[MED]**
