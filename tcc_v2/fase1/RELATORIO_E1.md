# Relatório E1 — Modelo de custo parametrizável (alocação × consumo)

Substituição do custo fixo (`num_instances × 0,02 × duração`, impresso só no
console) por **dois modelos de custo parametrizáveis** calculados do
`simulation_metrics.csv`. **Nenhuma simulação foi executada; nenhum commit.**
Backups dos arquivos alterados em `backups/fase1_custo/`.

Os dois modelos:
- **Alocação (reservado):** cobra o recurso **declarado** por instância durante o
  tempo ativo — estilo VM/contêiner provisionado (paga-se o reservado).
- **Consumo (usado):** cobra o recurso **efetivamente usado** — estilo
  serverless/pay-per-use (núcleo·h e GiB·h realmente consumidos).

---

## Arquivos e linhas alterados

| Arquivo | O que mudou |
|---|---|
| `config.py` | **Removido** `COST_PER_INSTANCE_PER_HOUR`. **Adicionados** `FOOTPRINT_VCPU=2`, `FOOTPRINT_MEM_MIB=32`, `PRICE_ALOC_VCPU_HOUR=None`, `PRICE_ALOC_GIB_HOUR=None`, `PRICE_CONS_CORE_HOUR=None`, `PRICE_CONS_GIB_HOUR=None` (comentados) e `COST_SUMMARY_LOG_FILE="cost_summary.csv"`. |
| `cost_calculator.py` | **Reescrito.** `calcular_custos(metrics, t0=None, t1=None)` (caminho CSV ou DataFrame), `resumo_texto(c)`, `gravar_resumo_csv(caminho, c)` e self-test sintético. Integração no tempo por `np.trapz` no intervalo (igual a `build_core.custo_janela`). **Removidas** `calculate_instance_cost` e `calculate_total_cost_from_intervals` (dependiam da constante removida). |
| `main_orchestrator.py` | **argparse:** 6 flags novas (`--footprint-vcpu`, `--footprint-mem-mib`, `--price-aloc-vcpu-hour`, `--price-aloc-gib-hour`, `--price-cons-core-hour`, `--price-cons-gib-hour`). **Bloco de aplicação:** seta os `config.*` correspondentes (depois do `--perfil`, sobrescrevendo-o). **Fim da execução:** troca a impressão de "Total Fictional Cost" pelo resumo dos dois modelos e grava `cost_summary.csv`. |
| `perfis_endpoints.py` | As 6 chaves entraram em `EXEC_KEYS` e no `mapa` de `aplicar_no_config`; `perfil_para_comando` **pula preços `None`** (não emite a flag). |
| `configurar_simulador.py` | Nova seção `coletar_custo()` (opcional) + `execucao.update(coletar_custo())` no fluxo. |
| `run_scaling_affected_rerun.py` | `run_and_collect` agora move `cost_summary.csv` → `cost_summary_<suffix>.csv` junto dos demais. |
| `changes.txt` | Entrada **§157** no mesmo formato das anteriores. |

### Fórmulas (cost_calculator.py)
Com `N(t)=num_instances`, `cpu(t)=average_cpu_percent` (média/inst, 100 %=1 núcleo),
`mem(t)=mem_usage` (média/inst, MiB; sem cache), integrando em `[t0,t1)` por trapézio:
- **Físico:** `inst_s=∫N dt`; `core_s=∫N·cpu/100 dt`; `mem_gib_s=∫N·mem/1024 dt` (frota = N × média/inst).
- **Alocação:** `aloc_vcpu_h = FOOTPRINT_VCPU·inst_s/3600`; `aloc_gib_h = (FOOTPRINT_MEM_MIB/1024)·inst_s/3600`.
- **Consumo:** `cons_core_h = core_s/3600`; `cons_mem_gib_h = mem_gib_s/3600`.
- **Dinheiro (só se preços ≠ None):** `custo_aloc = PRICE_ALOC_VCPU_HOUR·aloc_vcpu_h + PRICE_ALOC_GIB_HOUR·aloc_gib_h`; `custo_cons = PRICE_CONS_CORE_HOUR·cons_core_h + PRICE_CONS_GIB_HOUR·cons_mem_gib_h`.

---

## Como passar os parâmetros (CLI / perfil / assistente)

**1) Linha de comando** (sobrescreve o perfil):
```
python main_orchestrator.py --footprint-vcpu 2 --footprint-mem-mib 32 \
    --price-aloc-vcpu-hour 0.03 --price-aloc-gib-hour 0.004 \
    --price-cons-core-hour 0.05 --price-cons-gib-hour 0.006
```
Sem as flags → usa os defaults de `config.py` (preços `None` → só unidades físicas).

**2) Perfil salvo** (`perfis_endpoints.json`): o bloco `execucao` aceita as chaves
`footprint_vcpu`, `footprint_mem_mib`, `price_aloc_vcpu_hour`, `price_aloc_gib_hour`,
`price_cons_core_hour`, `price_cons_gib_hour`. Reusar com `--perfil <nome>`. Preços
`null` no JSON são ignorados ao montar o comando. Ex.:
```json
"execucao": { "footprint_vcpu": 4, "footprint_mem_mib": 64,
              "price_aloc_vcpu_hour": 0.03, "price_aloc_gib_hour": null }
```

**3) Assistente interativo** (`python configurar_simulador.py`): nova pergunta
"Personalizar footprint/preços do modelo de custo?" coleta footprint e,
opcionalmente, os quatro preços; grava no perfil e no comando equivalente.

> Observação: os três mecanismos aceitaram os parâmetros **sem mudanças estruturais**
> — bastou seguir o padrão existente (flag → `config.*`; chave em `EXEC_KEYS`+`mapa`;
> prompt no assistente). Nada precisou ser forçado.

---

## Saída de custo (fim da execução)

No fim, o orquestrador imprime o resumo dos dois modelos e grava
`cost_summary.csv` (1 linha; colunas = chaves do dicionário **+** parâmetros usados):
`t0, t1, footprint_vcpu, footprint_mem_mib, price_aloc_vcpu_hour, price_aloc_gib_hour,
price_cons_core_hour, price_cons_gib_hour, inst_s, core_s, mem_gib_s, aloc_vcpu_h,
aloc_gib_h, cons_core_h, cons_mem_gib_h, custo_aloc, custo_cons`. O lançador
(`run_and_collect`) move esse arquivo para `cost_summary_<suffix>.csv` na pasta da
execução, como faz com `metrics_`, `rtt_log_` etc.

---

## Teste offline (sem simular)

Aplicado o novo `cost_calculator.calcular_custos(..., t0=300, t1=600)` a 3
`metrics_*.csv` da bateria principal e comparado com os valores de referência:

| Caso | inst_s | custo_atk_janela (perrun_v2) | core_h×3600 | cpu_core_s (fase0) | mem_gib_h×3600 | mem_GB_s (fase0) |
|---|---:|---:|---:|---:|---:|---:|
| 160/25 rep1 | 295,00 | **295,00** ✓ | 146,2593 | **146,2593** ✓ | 3,2524 | **3,2524** ✓ |
| 240/15 rep1 | 590,00 | **590,00** ✓ | 265,6175 | **265,6175** ✓ | 7,3204 | **7,3204** ✓ |
| 320/1 rep1 | 315,00 | **315,00** ✓ | 157,8723 | **157,8723** ✓ | 4,8994 | **4,8994** ✓ |

**Todos batem exatamente** (|dif| < 1e‑6). Confirma que:
- `inst_s` do modelo = o **custo atual** (`custo_atk_janela`), ou seja, o modelo de
  alocação é uma reparametrização consistente do custo antigo (custo antigo =
  `inst_s × 0,02/3600`; agora = `inst_s × FOOTPRINT_VCPU` em vCPU·h, mais a parcela
  de memória declarada);
- `cons_core_h×3600` e `cons_mem_gib_h×3600` reproduzem `cpu_core_s` e `mem_GB_s` da
  Fase 0‑B. O `cost_calculator.py` tem ainda um self-test sintético
  (`python cost_calculator.py`) que confere as fórmulas analiticamente.

---

## Notas / pendências
- `instance_intervals_for_cost` em `main_orchestrator.py` foi **removida** (init +
  trecho que só a alimentava), já que o custo agora vem do CSV.
- `main_orchestrator_back.py` (backup morto, que ainda usava a função antiga
  `calculate_total_cost_from_intervals`) foi **apagado** (`git rm`, sem commit);
  nada o importava. Obs.: `CLAUDE.md` e `CONTEXTO_TCC_COMPLETO.md` ainda o citam
  como "versão paralela" — menções agora desatualizadas (não editadas neste escopo).
- `mem_gib_*` está em **GiB** (base binária: MiB/1024). Para GB decimal, multiplicar
  por 1,074.
- `FOOTPRINT_MEM_MIB=32` é hipótese (~2× o pico observado de 17,5 MiB);
  `FOOTPRINT_VCPU=2` reflete o pool de 2 processos. Ambos ajustáveis pelos 3
  mecanismos acima.
