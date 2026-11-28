# Relatório Fase 0‑A — Levantamento (somente leitura)

Levantamento factual do simulador EDoS/W‑EDoS para fundamentar o Cap. 5 do TCC.
**Nada foi alterado, nenhum commit, nenhuma simulação.** Cada resposta cita arquivo
e linha. Data: 2026‑11‑26.

---

## 1. Semente aleatória

**Não existe semente fixa no caminho vivo da simulação.** Os componentes
estocásticos rodam com o estado global do módulo `random` do Python, semeado pelo
SO (entropia) a cada processo — ou seja, **cada execução é independente e não
reproduzível bit a bit**. É por isso que as 5 repetições de cada cenário diferem.

Onde há sorteio (sem semente):
- **Tráfego normal** — tempos de chegada Poisson: `random.expovariate(rps_per_worker)` em `normal_traffic.py:116`; mix de work‑units: `random.choices(valores, weights=pesos, k=1)` em `normal_traffic.py:41`. Import em `normal_traffic.py:5` (`import random`), sem `seed`.
- **Atacantes** — tempos de chegada Poisson: `random.expovariate(rps_per_worker)` em `traffic_injectorV0.py:96`. Import em `traffic_injectorV0.py:5`, sem `seed`.
- **Escolha de endpoints / balanceador** — **não é aleatório**: é **round‑robin determinístico** (`load_balancer.py:55` `url = self._targets[self._next_idx % len(self._targets)]`, `:56` `self._next_idx += 1`). Nenhum `random` em `load_balancer.py`.
- **Lançador da bateria** — `run_edos_multi_endpoint_iso2.py`: nenhum `seed`/`random` (grep vazio).

**É configurável (CLI/perfil)?** Não. Não há parâmetro de semente em `config.py`
nem nos CLIs. Os únicos `random.seed(0)` do repositório estão em scripts **de
plotagem offline** (ex.: `plot_graph4_pow2_base20.py:77`, `plot_multi_graficos.py:290`),
que **não** fazem parte do simulador nem da bateria.

**Valor usado na bateria principal (160/240/320, 780 s, 5 reps):** nenhum — sem
semente. A variabilidade entre repetições é intrínseca (Poisson + mix não semeados).

> Implicação p/ o texto: a reprodutibilidade é **estatística** (medida pela
> dispersão entre as 5 reps, Tab. 4 do tcc_v2), não determinística. Vale declarar
> explicitamente que não há semente fixa.

---

## 2. Memória e CPU

### Memória
- **Como é obtida:** do payload do `docker stats` (SDK). `mem_usage = memory_stats.usage` e `cache_mem = memory_stats.stats.cache`; a memória da aplicação desconta o cache de página: `app_mem = max(mem_usage - cache_mem, 0)` — `stats_collector.py:149‑151`.
- **Unidade:** **MiB** (bytes ÷ 1024²): `"mem_app_mb": app_mem / (1024 * 1024)` — `stats_collector.py:156`.
- **Coluna gravada (`mem_usage` no CSV):** é a **MÉDIA por instância**, não a soma. `get_averages` faz `sum(mem)/len(mem)` — `stats_collector.py:80` (e `:108`); o orquestrador grava esse `avg_mem_app_mb` na coluna `mem_usage` — `main_orchestrator.py:207,413`. (O nome da coluna `mem_usage` é enganoso: é média de memória **da aplicação** por instância, em MiB.)

### CPU
- **Como é obtida:** fórmula oficial do Docker em `stats_collector._calc_cpu_percent` — `stats_collector.py:165‑182`: `(cpu_delta / system_delta) * online_cpus * 100` (`:182`).
- **Convenção:** **100 % = 1 núcleo** (padrão `docker stats`); o teto por contêiner é `online_cpus × 100 %`.
- **Coluna gravada (`average_cpu_percent`):** **MÉDIA por instância** (`sum(cpu)/len(cpu)`, `stats_collector.py:80`), gravada em `main_orchestrator.py:57,207,413`.

### Escritor do CSV
`main_orchestrator.log_metrics_to_csv` — cabeçalho em `main_orchestrator.py:53` e
`:153`; linha escrita em `:54‑57`.

### Amostra real (`metrics_agg120_mix_atk0pct_rep1.csv`, bateria principal)
```
elapsed_time_s,num_instances,average_cpu_percent,mem_usage,avg_rtt_ms,decision,active_containers_names,label,host_cpu_percent
0.0,1,0.0,0.0,0.0,NO_ACTION,,normal,0.0
5.0,1,24.06,13.59,3.18,NO_ACTION,target_instance_1,normal,4.46
10.0,1,19.05,13.55,3.57,NO_ACTION,target_instance_1,normal,9.66
```
Leitura: `num_instances`=contagem de contêineres ativos; `average_cpu_percent`=24,06 %
(média por instância, 100 %=1 núcleo); `mem_usage`=13,59 MiB (média de memória da
app por instância); `avg_rtt_ms`=RTT médio; `host_cpu_percent`=CPU do host.

---

## 3. Custo

- **Fórmula:** `cost = num_instances × COST_PER_INSTANCE_PER_HOUR × (active_duration_seconds / 3600)` — `cost_calculator.py:35` (função `calculate_instance_cost`, `:16‑36`). O total da execução soma intervalos `(nº_instâncias, duração)`: `calculate_total_cost_from_intervals` — `cost_calculator.py:56‑70`.
- **Parâmetros:** apenas `num_instances`, `active_duration_seconds` e a constante de preço.
- **Onde o 0,02 é definido:** `config.py:47` `COST_PER_INSTANCE_PER_HOUR = 0.02`. **Hardcoded no config** — não é CLI nem perfil.
- **Onde o custo é gravado/produzido:** o orquestrador acumula os intervalos em `instance_intervals_for_cost` (`main_orchestrator.py:134,416`) e calcula o total no fim: `main_orchestrator.py:461‑463` — o valor é **impresso no console** (`Total Fictional Cost: $...`), **não** há coluna de custo no `simulation_metrics.csv`. (Nas análises do tcc_v2 o custo é **recalculado** a partir de `num_instances` do CSV — por isso a Fase 0 não depende dessa impressão.)

---

## 4. Bateria de capacidade

Taxas da varredura: **20, 40, 80, 160, 320, 640, 1280, 2560** req/s agregados —
**confirmado: dobra a cada passo** (potências de 2). Varredura derivada dos nomes
`metrics_agg<N>_*.csv` em `auditoria/audit_capacity.py:31‑35` (regex `agg(\d+)`).

**Vazão real medida** (`auditoria/capacidade_single_wu10.csv` e `capacidade_multi_mix.csv`):

| agg configurado | single real_rps | razão | multi real_rps | razão |
|---:|---:|---:|---:|---:|
| 20 | 20,0 | 1,00 | 20,0 | 1,00 |
| 40 | 39,9 | 1,00 | 39,7 | 0,99 |
| 80 | 79,6 | 1,00 | 79,6 | 0,99 |
| 160 | 158,0 | 0,99 | 158,9 | 0,99 |
| 320 | 316,1 | 0,99 | 314,9 | 0,98 |
| 640 | 611,4 | 0,96 | 609,7 | 0,95 |
| 1280 | **851,9** | 0,67 | **801,4** | 0,63 |
| 2560 | **871,0** | 0,34 | **800,6** | 0,31 |

Leitura: ambos acompanham a demanda até ~640 (razão ≥ 0,95) e **saturam**: single
em ~850–870 req/s, multi em ~800 req/s. Acima de 640 a razão desaba (o sistema não
acompanha mais). Ver nota do relatório anterior: "850" é teto de **vazão/saturação**,
não de operação estável (~640).

---

## 5. Autoscaler

Todos os parâmetros em `config.py`; a lógica em `autoscaler_logic.py`:

| Parâmetro | Valor | Local |
|---|---|---|
| Limiar SCALE_UP | **60,0 %** CPU | `config.py:31` (`CPU_THRESHOLD_SCALE_UP = 60.0`) |
| Limiar SCALE_DOWN | **25,0 %** CPU | `config.py:32` (`CPU_THRESHOLD_SCALE_DOWN = 25.0`) |
| Cooldown | **20 s** | `config.py:33` (`SCALE_COOLDOWN_SECONDS = 20`) |
| Mínimo de instâncias | **1** | `config.py:28` (`MIN_INSTANCES = 1`) |
| Máximo de instâncias | **4** | `config.py:29` (`MAX_INSTANCES = 4`) |
| Intervalo de monitoração | 5 s | `config.py:34` (`MONITOR_INTERVAL_SECONDS = 5`) |

Decisão: sobe se `avg_cpu > 60` (`autoscaler_logic.py:49`), desce se `avg_cpu < 25`
(`:57`), senão `NO_ACTION`; o cooldown é armado após qualquer ação (`:70`).

**Histerese:** **não há comentário nem referência usando a palavra "histerese"**
no código (grep vazio em todo o repositório). Porém a **banda morta implícita**
entre 25 % e 60 % (zona `NO_ACTION`, `autoscaler_logic.py:64‑66`) **funciona como
histerese** — evita oscilação entre subir/descer. Somada ao cooldown de 20 s, é o
que estabiliza o nº de instâncias. Vale descrever no texto como "banda morta
(25–60 %) + cooldown" em vez de "histerese", já que o código não nomeia assim.

---

## 6. Keep‑alive / TIME_WAIT

- **Onde é configurado:** `app/simple_server.py:32` — `protocol_version = "HTTP/1.1"` (habilita keep‑alive nativo do `BaseHTTPRequestHandler`). Comentário explicativo em `app/simple_server.py:28‑31`. Foi necessário também emitir `Content-Length` para o keep‑alive não quebrar o enquadramento das respostas.
- **Registro do esgotamento de portas observado no desenvolvimento:** sim, documentado em `changes.txt §19` (linhas 540‑585). Observação direta reproduzida (rps=100, WU=5000, 30 s): **"TIME_WAIT subiu de 2 para 2694 em 30 s, e o CPU do container caiu de ~56 % para 3,3 %"** (`changes.txt:556‑558`). Causa: HTTP/1.0 fechava cada conexão → ~100 conexões TCP novas/s, cada uma em TIME_WAIT por 60 s (`tcp_fin_timeout`). `nf_conntrack_max` (65536) e faixa de portas efêmeras (28232) foram descartados como limite direto. Após a correção, TIME_WAIT ficou estável em ~4 e a CPU entre 15‑48 % (`changes.txt:576‑583`).
- Nota de projeto (`changes.txt:583‑585`): como cada worker usa uma única `requests.Session()`, o keep‑alive limita implicitamente a ~10 conexões concorrentes por worker (`pool_maxsize` padrão).

---

## 7. Repositório

| Item | Valor |
|---|---|
| `git remote -v` | `origin https://github.com/GKenjiMizuno/EDOS_SIM2` (fetch e push) |
| Branch atual | `develop_ml_deteccao` |
| `git status` (resumo) | **1 linha**: `?? tcc_v2/` (apenas a pasta `tcc_v2/` não rastreada; resto limpo) |
| `git tag` | `tcc-dados-definitivos` |
| `gh repo view` | **`gh` não está instalado** → visibilidade (pública/privada) não verificável nesta máquina |
| **`tcc_v2/` commitado?** | **Não** — `git ls-files tcc_v2/` = 0. Todo o trabalho do tcc_v2 (perrun_v2, tabelas, figuras, calibração, fase0) está **fora do controle de versão**; precisa de `git add tcc_v2/` para ir ao GitHub. |
| README | **Sem README na raiz.** Existe `Versions/Readme_SIM02.md` (rastreado, 68 linhas): descreve o simulador — autoscaling por CPU (SCALE_UP >60 %, SCALE_DOWN <25 %, cooldown), injeção de tráfego, balanceamento dinâmico, gestão de contêineres Docker, log de métricas em `simulation_metrics.csv` e cálculo de custo fictício. |
| `.gitignore` (dados) | Só ignora `__pycache__/`, `*.pyc` e `.venv_ml/`. **Os dados NÃO são ignorados**: `experiment_results/` está **versionado** (18 344 arquivos rastreados), incluindo as 120 execuções da bateria principal. |

---

## 8. Dados

- **Pasta da bateria principal:** `experiment_results/edos_multi_endpoint_iso2/`.
- **Tamanho (`du -sh`):** **1,1 GB** (a pasta `experiment_results/` inteira = 9,6 GB).
- **Nº de execuções:** **120** (120 `metrics_*.csv` + 120 `rtt_log_*.csv` + 120 `traffic_capture_*.csv`). Composição: 3 cargas de ataque (160/240/320) × 6 intensidades (1/5/10/15/20/25 %) × 5 reps = **90** com ataque; 6 cargas (120/160/200/240/280/320) × 5 reps = **30** só‑normais → 120.
- **Arquivos > 100 MB (`find -size +100M`):** **nenhum arquivo de dados**. Os únicos >100 MB são internos do git e do venv (fora dos dados):
  - `.git/objects/pack/*.pack` — 918 MB, 313 MB, 183 MB, 146 MB (histórico do git);
  - `.venv_ml/.../libnccl.so.2` — 328 MB (ambiente ML, ignorado pelo git).

> Observação: o histórico do git já passa de ~1,5 GB em packs (dados binários
> commitados). Se a visibilidade do repositório for pública, as 120 execuções e
> todo o `experiment_results/` (9,6 GB rastreados, mas a maior parte já em packs)
> estão expostos — algo a decidir antes de publicar o `tcc_v2/`.

---

### Resumo dos pontos que pedem decisão/redação no TCC
1. **Sem semente** → declarar reprodutibilidade estatística (não determinística).
2. **`mem_usage`/`average_cpu_percent` são MÉDIA por instância** (não soma); CPU 100 %=1 núcleo; memória em MiB, já descontado cache.
3. **Custo** sai só no console (0,02 $/inst·h hardcoded em `config.py:47`); nas análises é recalculado do CSV.
4. **Histerese** não é nomeada no código — é banda morta 25–60 % + cooldown 20 s.
5. **`tcc_v2/` não está commitado**; sem README na raiz; dados versionados (não ignorados).
