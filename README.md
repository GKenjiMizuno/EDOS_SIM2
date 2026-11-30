# Simulador de ataques W-EDoS com autoscaling

Simulador (Trabalho de Conclusão de Curso) que modela o comportamento de
autoescalonamento de uma aplicação em contêineres sob tráfego normal e sob ataques
W-EDoS (Economic Denial of Sustainability furtivo). Este README descreve como
reproduzir os experimentos.

## 1. Visão geral

O simulador sobe uma aplicação-alvo (`app/simple_server.py`) como contêineres Docker
e dirige tráfego HTTP contra ela. Um autoscaler próprio decide escalar com base na CPU
média da frota: sobe uma instância quando a média passa de 60% e desce quando cai
abaixo de 25% (`config.CPU_THRESHOLD_SCALE_UP` / `CPU_THRESHOLD_SCALE_DOWN`), com
cooldown de 20 segundos entre ações (`SCALE_COOLDOWN_SECONDS`) e limite de 1 a 4
instâncias (`MIN_INSTANCES` / `MAX_INSTANCES`). O tráfego é distribuído entre as
instâncias ativas por balanceamento Round-Robin do lado do cliente (`load_balancer.py`,
só no plano de controle, não afeta o RTT medido). Tanto o tráfego normal (chegadas de
Poisson por cliente, `random.expovariate`) quanto o ataque W-EDoS (carga de CPU por
unidades de trabalho) são configuráveis, e a cada iteração o loop registra métricas e
RTT para análise posterior.

## 2. Requisitos

- Python 3.12 (ambiente de referência: 3.12.3).
- Docker instalado e em execução (o simulador constrói a imagem `edos_target_app` a
  partir do `dockerfile` e gerencia os contêineres via `docker_manager.py`).
- Dependências de execução (em `requirements.txt`, sem versão fixada): `docker`,
  `requests`.
- Dependências da análise offline (não listadas em `requirements.txt`, importadas pelos
  scripts `tcc_v2/build_*.py`, `EntCusumZV3.py` e `plot_*.py`): `pandas`, `numpy`,
  `matplotlib`, `openpyxl`.
- `tcpdump` instalado: o `tcpdump_sniffer.py` lança um processo `tcpdump` no início da
  simulação, então o binário precisa existir (sem ele, o `tcpdump_sniffer.py` quebra o
  startup com `FileNotFoundError`).
- (Opcional) Permissão de captura: `sudo setcap cap_net_raw,cap_net_admin=eip $(which
  tcpdump)` (passo de host, uma única vez). Sem essa permissão a simulação roda
  normalmente; apenas o `traffic_capture.csv` fica sem linhas de pacote (e essa captura
  não é usada nesta versão).
- Sistema testado: Windows com WSL 2, Ubuntu 24.04.4 LTS, núcleo
  5.15.167.4-microsoft-standard-WSL2, Docker Engine 29.4.1, Intel Core i5-12400F.

## 3. Instalação

```bash
# 1. Clonar o repositório e entrar na pasta
git clone https://github.com/GKenjiMizuno/EDOS_SIM2.git
cd EDOS_SIM2

# 2. (opcional) criar um ambiente virtual
python3 -m venv .venv && source .venv/bin/activate

# 3. Instalar dependências de execução
pip install -r requirements.txt

# 4. Instalar dependências da análise offline
pip install pandas numpy matplotlib openpyxl

# 5. Garantir que o Docker está rodando
docker info
```

A imagem `edos_target_app:latest` é construída automaticamente pelo simulador na
primeira execução (via `docker_manager.py`), a partir do `dockerfile` da raiz.

## 4. Como executar

### Execução única (linha de comando)

`main_orchestrator.py` é o único ponto de entrada. Exemplo real de uma célula da
bateria (carga agregada de 160 req/s com 4 clientes, ataque de 10% de intensidade com 4
atacantes, janela de ataque em [300, 600) dentro de uma execução de 780 s):

```bash
python3 main_orchestrator.py \
    --normal-rps 40 --normal-clients 4 \
    --normal-work-dist 1000:0.40,5000:0.30,10000:0.20,50000:0.10 \
    --rps 4 --attackers 4 --work-units 50000 \
    --attack-start 300 --pulse-duration 300 --duration 780
```

Observações sobre a semântica (conferida em `run_multi_endpoint_definitivo.py`):

- `--normal-rps` é a taxa **por cliente**; a carga agregada normal é
  `--normal-rps` multiplicado por `--normal-clients` (no exemplo, 40 x 4 = 160 req/s).
- `--rps` é a taxa de ataque **por atacante**; a taxa agregada de ataque é
  `--rps` multiplicado por `--attackers` (no exemplo, 4 x 4 = 16 req/s, ou seja 10% dos
  160 req/s normais).
- Uma execução de baseline (só tráfego normal, sem ataque) usa `--attack-duration 0` no
  lugar dos parâmetros de ataque.

### Perfis e wizard

- Perfis salvos (`perfis_endpoints.py` / `perfis_endpoints.json`): reusar um conjunto de
  parâmetros com `--perfil <nome>`. Flags passadas na linha de comando sobrescrevem o
  perfil.
- Assistente interativo: `python3 configurar_simulador.py` coleta os parâmetros
  (inclusive footprint e preços opcionais do modelo de custo) e gera o comando
  equivalente e o perfil.

### Principais parâmetros

| Parâmetro (flag) | Significado | Valor na bateria |
|---|---|---|
| `--normal-rps` | taxa de tráfego normal por cliente (req/s) | carga agregada / `--normal-clients` |
| `--normal-clients` | número de clientes de tráfego normal | 4 |
| `--normal-work-dist` | mistura de endpoints (unidades de trabalho : peso) | `1000:0.40,5000:0.30,10000:0.20,50000:0.10` |
| `--normal-work-units` | unidades de trabalho do normal (modo "single", sem mistura) | 10 (padrão de `config.py`) |
| `--rps` | taxa de ataque por atacante (req/s) | carga x intensidade / 100 / `--attackers` |
| `--attackers` | número de atacantes | 4 |
| `--work-units` | unidades de trabalho do ataque (intensidade de CPU por requisição) | 50000 |
| `--attack-start` | início da janela de ataque (s) | 300 |
| `--pulse-duration` | duração da janela de ataque (s) | 300 |
| `--attack-duration` | 0 desliga o ataque (baseline); qualquer valor > 0 liga | 0 nos baselines |
| `--duration` | duração total da execução (s) | 780 |
| `--footprint-vcpu` | vCPU declarados por instância (modelo de alocação) | 2 (`FOOTPRINT_VCPU`) |
| `--footprint-mem-mib` | memória declarada por instância, MiB | 512 (`FOOTPRINT_MEM_MIB`) |
| `--price-aloc-vcpu-hour` | preço por vCPU-hora alocado (opcional) | None (só unidades físicas) |
| `--price-aloc-gib-hour` | preço por GiB-hora alocado (opcional) | None |
| `--price-cons-core-hour` | preço por núcleo-hora consumido (opcional) | None |
| `--price-cons-gib-hour` | preço por GiB-hora consumido (opcional) | None |

As cargas (160, 240 e 320 req/s agregados), as intensidades (0 a 25%) e as 5
repetições da bateria são orquestradas pelo script da Seção 7; a tabela acima é para
execuções manuais.

## 5. Arquivos de saída

Cada execução escreve na raiz (depois os runners movem para `experiment_results/` com um
sufixo por cenário, por exemplo `metrics_agg160_mix_atk10pct_awu50000_rep1.csv`):

- `simulation_metrics.csv`: uma linha por iteração (tempo, nº de instâncias, CPU/memória
  médias por instância, RTT médio, decisão de escalonamento, contêineres ativos, rótulo
  normal/ataque).
- `rtt_log.csv`: uma linha por requisição, com `timestamp` (instante de conclusão),
  `rtt` (tempo de ida e volta, em ms), `label` (normal/attack) e `work` (unidades de
  trabalho da requisição). Datasets históricos podem trazer só `timestamp,rtt`; a
  bateria definitiva traz as quatro colunas. Nas execuções da monografia o campo
  `timestamp` foi gravado com `time.time()` (relógio de parede, sujeito a saltos no WSL)
  e é corrigido na análise por `relogio.py` (`corrigir_relogio`, a partir do instante de
  envio); as versões novas do simulador gravam `time.monotonic()`, na mesma base do
  `simulation_metrics.csv`.
- `attack_summary_log.csv`: contadores de requisições e erros por worker de ataque
  (gravado só quando há ataque).
- `normal_traffic_summary_log.csv`: contadores de requisições e erros por worker de
  tráfego normal.
- `cost_summary_<sufixo>.csv`: resumo dos dois modelos de custo para a execução (uma
  linha; gerado a partir de `cost_summary.csv`).
- `traffic_capture.csv`: captura de pacotes do `tcpdump_sniffer.py`. Nesta versão o
  arquivo sai só com o cabeçalho (sem linhas de pacote).

## 6. Modelo de custo

Calculado offline em `cost_calculator.py` a partir de `simulation_metrics.csv`,
integrando no tempo por trapézio (`np.trapz`) no intervalo desejado. Com `N(t)` o número
de instâncias e `u(t)` a CPU média por instância em porcentagem:

- Custo de **alocação** (cobrança pelos recursos reservados):
  footprint multiplicado pela integral de `N(t)`. Em unidades físicas, a base é
  `inst_s` = integral de `N(t) dt` (instâncias-segundo); daí `vcpu_h = FOOTPRINT_VCPU *
  inst_s / 3600` e `gib_h = (FOOTPRINT_MEM_MIB / 1024) * inst_s / 3600`.
- Custo de **consumo** (cobrança pelo processamento efetivamente utilizado):
  integral de `N(t) * u(t) / 100`. Em unidades físicas, `core_s` = integral de
  `N(t) * u(t) / 100 dt` (núcleos-segundo); daí `core_h = core_s / 3600` e, para
  memória, `mem_gib_h = mem_gib_s / 3600`.

Os preços (`PRICE_*`) são opcionais: com `None`, o relatório traz apenas as unidades
físicas (instâncias-segundo, núcleos-segundo, vCPU-hora, núcleo-hora, GiB-hora); com
preços definidos, soma também o custo em dinheiro.

## 7. Reproduzindo os resultados do TCC

### Bateria principal

O script `run_multi_endpoint_definitivo.py` roda a bateria definitiva (780 s por
execução, ataque em [300, 600)):

```bash
python3 run_multi_endpoint_definitivo.py --dry-run   # lista os jobs sem rodar
python3 run_multi_endpoint_definitivo.py             # executa (reaproveita runs já feitos)
```

- Varredura de baseline (só tráfego normal): RPS agregado {120, 160, 200, 240, 280, 320}
  x 5 repetições.
- Grid de ataque (normal mais ataque no endpoint de maior demanda, unidades de trabalho
  do ataque = 50000): RPS {160, 240, 320} x intensidade {1, 5, 10, 15, 20, 25}% x 5
  repetições.
- O tráfego normal usa a mistura de endpoints por peso
  `1000:0.40, 5000:0.30, 10000:0.20, 50000:0.10` (modelo Sotelo Monge). Cooldown de 60 s
  entre execuções. Saídas em `experiment_results/edos_multi_endpoint_iso2/`.

### Baterias complementares

- Capacidade (só tráfego normal): `run_multi_endpoint_graficos.py`, fonte B (varredura
  RPS em escala log2, 4 clientes, mistura de endpoints), RPS agregado
  {20, 40, 80, 160, 320, 640, 1280, 2560} x 3 repetições. Saídas em
  `experiment_results/multi_normal_log2/`.
- Calibração do detector estatístico (único endpoint): `calibracao_parametros_detectores.py`
  calibra os limiares do `EntCusumZV3.py` sobre as janelas já extraídas (sem Docker);
  as tabelas do TCC vêm de `tcc_v2/calibracao/build_calibracao.py`.

### Análise offline

- Detectores estatísticos de RTT (divergência de Jensen-Shannon, Z robusto, CUSUM):
  `EntCusumZV3.py` e `run_burst_analysis.py`.
- Detector baseado em infraestrutura: `tcc_v2/build_core.py` (`infra_flags`), que usa a
  carga total `X = N * u` (número de instâncias vezes CPU média) e dispara quando a média
  da janela passa de `mu + 3*sigma`, com `mu` e `sigma` estimados na referência
  [60, 300) s (`ETA_INFRA = 3.0`).
- EDiSON (fusão infraestrutura mais RTT): `edison.py` decide o alerta quando, no mesmo
  instante, tanto o consumo de CPU (`X_cpu`) quanto a entropia de Rényi do RTT estão fora
  do intervalo previsto. Reprodução via `run_edos_multi_endpoint_iso2.py` (coleta) e
  `plot_edison_iso2.py` / `plot_fusao_edison_stats_v2.py` (gráficos); o cálculo por
  execução está em `tcc_v2/build_core.py` (`edison_flags`).
- Consolidação por execução e análise de custo: `tcc_v2/build_core.py` (lê os números
  canônicos de `auditoria/_perrun.csv` e gera `tcc_v2/perrun_v2.csv`),
  `tcc_v2/build_custo.py` (modelo de custo, Fase 1), `tcc_v2/build_stats.py`,
  `tcc_v2/build_tabelas.py` e `tcc_v2/build_figuras*.py`.
- Ordem do pipeline para regenerar as tabelas e figuras da monografia (todo o tempo do
  RTT passa por `relogio.py`): `auditoria/audit_core.py` (gera `auditoria/_perrun.csv`)
  -> `tcc_v2/build_core.py` (`tcc_v2/perrun_v2.csv`) -> `tcc_v2/build_custo.py` (tabelas de
  custo e detecção) -> `tcc_v2/build_sintese.py` (`tab_sintese.tex` com as colunas de
  detecção e RTT recalculadas) -> `tcc_v2/build_figuras_v2.py` e `tcc_v2/build_figura_e.py`
  (figuras, incluindo `fig_e_deteccao`) -> `tcc_v2/build_validacao.py` (validação do
  tráfego de Poisson e Lei de Little) -> `auditoria/paineis_casos.py` (estudos de caso).
  Calibração (Tab. 5.2): `deteccao_pos_lb_extract.py` e `calibracao_z_entropia.py`
  extraem as janelas (com `relogio.corrigir_relogio`) e `tcc_v2/calibracao/build_calibracao.py`
  monta a tabela.
- Onde estão os dados e resultados prontos: `experiment_results/` (saídas brutas das
  baterias), `tcc_v2/fase0/` (caracterização: relatórios Fase 0 A/B/C, `calc_fase0.py` e
  CSVs) e `tcc_v2/fase1/` (modelo de custo: relatórios E1/E2/E3, tabelas `*_v3.tex`,
  figura `fig_b_efeito_ataque_v3`).

### Sobre reprodutibilidade

A simulação **não usa semente fixa**: o tráfego normal e o ataque usam
`random.expovariate` (chegadas) e `random.choices` (sorteio de endpoint) sem
`random.seed` em `normal_traffic.py`, `traffic_injectorV0.py` nem `main_orchestrator.py`
(os `random.seed(0)` que existem no repositório estão apenas em scripts de plotagem, para
jitter visual, não na simulação). Portanto a reprodutibilidade é **estatística**: repetir
os mesmos cenários gera resultados com a mesma distribuição, não valores idênticos. Por
isso a bateria usa 5 repetições por célula e as análises reportam medianas, dispersão e
coeficiente de variação.

## 8. Dados

Os dados brutos das execuções (CSVs de métricas, RTT e resumos por cenário) não são
versionados aqui; ficam disponíveis como anexos da **Release `v1.1-tcc`** deste
repositório, um arquivo por bateria:

- `dados_bateria_principal.zip`: bateria principal multi-endpoint (`edos_multi_endpoint_iso2/`), normal mais ataque, 780 s, RPS {160, 240, 320} x intensidade {0 a 25}% x 5 repetições.
- `dados_capacidade.zip`: baterias de capacidade (só tráfego normal), varredura log2 multi-endpoint (`multi_normal_log2/`) e os baselines de único endpoint (`normal_baseline/`).
- `dados_calibracao.zip`: dados da calibração dos detectores estatísticos (`deteccao_pos_lb/`). Na `v1.1-tcc` este arquivo traz as janelas da calibração já extraídas com o tempo corrigido (`relogio.corrigir_relogio`); os demais zips são os mesmos da `v1.0-tcc`.
- `dados_apendice.zip`: baterias de apoio das figuras de capacidade/CPU e da calibração (`clients_rps_grid/`, `normal_isolado_pos_lb/`, `desempate_combinado_isolado/` e as famílias brutas `wedos_grid/`, `combined_sweep/`, `atacantes_intensidade_grid/`).

As tabelas canônicas já versionadas (`tcc_v2/perrun_v2.csv`, `tcc_v2/fase1/perrun_custo.csv`,
`auditoria/_perrun.csv`) resumem essas execuções. Para reproduzir do zero, rode o pipeline
da Seção 7 (gera `experiment_results/`); os zips servem para reanalisar sem recoletar.

## 9. Estrutura do repositório

```
EDOS_SIM2/
  main_orchestrator.py              entrada única da simulação (loop principal)
  config.py                         todos os parâmetros (limiares, portas, footprint, logs)
  autoscaler_logic.py               autoscaler por CPU (classe Autoscaler)
  docker_manager.py                 ciclo de vida da imagem e dos contêineres
  stats_collector.py                coleta de CPU/memória por contêiner
  load_balancer.py                  Round-Robin client-side (plano de controle)
  normal_traffic.py                 tráfego normal (Poisson, mistura de endpoints)
  traffic_injectorV0.py             injetor do ataque W-EDoS (open-loop)
  cost_calculator.py                modelo de custo (alocação x consumo)
  tcpdump_sniffer.py                captura de pacotes (traffic_capture.csv)
  app/simple_server.py              aplicação-alvo (carga de CPU por ?work=&sleep=)
  dockerfile                        imagem edos_target_app
  requirements.txt                  dependências de execução (docker, requests)
  run_multi_endpoint_definitivo.py  bateria principal (780 s, 5 reps)
  run_scaling_affected_rerun.py     runner base (chama o orquestrador, move as saídas)
  EntCusumZV3.py                    detectores offline (divergência JS, Z robusto, CUSUM)
  edison.py                         detector EDiSON (fusão infraestrutura mais RTT)
  experiment_results/               saídas das baterias por cenário
  tcc_v2/                           análise final do TCC
    build_core.py, build_custo.py, build_stats.py, build_tabelas.py, build_figuras*.py
    fase0/                          caracterização (relatórios Fase 0, calc_fase0.py, CSVs)
    fase1/                          modelo de custo (relatórios E1/E2/E3, tabelas, figura)
    calibracao/  figuras/
  auditoria/                        _perrun.csv (números canônicos) e auditoria de figuras
```

## 10. Citação

> Mizuno, G. K. A. Um Ambiente de Simulação para Ataques de Negação de Sustentabilidade
> Econômica em Nuvens com Escalonamento Automático. Trabalho de Conclusão de Curso,
> Universidade de Brasília, 2026.

Versão do código usada na monografia: tag `v1.1-tcc`.

## 11. Licença

O código deste repositório está sob a licença MIT (ver `LICENSE`). Os dados estão sob a
licença CC BY 4.0.
