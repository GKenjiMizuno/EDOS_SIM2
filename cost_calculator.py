# edos_docker_simulation/cost_calculator.py
"""Modelo de custo PARAMETRIZÁVEL do simulador EDoS/W-EDoS (Fase 1).

Calcula DOIS modelos de cobrança a partir de um simulation_metrics.csv (caminho)
ou de um DataFrame com as colunas elapsed_time_s, num_instances,
average_cpu_percent e mem_usage, num intervalo [t0, t1) opcional (padrão: a
execução inteira).

  MODELO DE ALOCAÇÃO (recurso reservado):
    Cobra o recurso DECLARADO por instância durante o tempo em que ela esteve
    ativa -- é o modelo de VMs/contêineres provisionados: você paga pela
    instância reservada, usando-a ou não. Depende de FOOTPRINT_VCPU e
    FOOTPRINT_MEM_MIB (quanto cada instância "reserva").

  MODELO DE CONSUMO (recurso usado):
    Cobra o recurso EFETIVAMENTE consumido -- é o modelo serverless/pay-per-use:
    você paga núcleo-segundo e memória-segundo realmente usados. Usa as colunas
    do simulation_metrics.csv: average_cpu_percent (MÉDIA por instância, 100% = 1
    núcleo) e mem_usage (MÉDIA por instância, em MiB; já sem page cache).
    A memória total da frota = num_instances × mem_usage.

Integração no tempo = np.trapz(série, tempo) no intervalo, o MESMO método de
build_core.custo_janela (instância-segundos = ∫ N(t) dt).

Preços (config.PRICE_*): se forem None, o custo em dinheiro não é calculado e
apenas as unidades físicas são reportadas.
"""
import numpy as np
import pandas as pd
import config


def _trapz(te, y, t0, t1):
    """Integral no tempo de `y` em [t0, t1), idêntica a build_core.custo_janela."""
    msk = (te >= t0) & (te < t1)
    if msk.sum() < 2:
        return float("nan")
    return float(np.trapz(y[msk], te[msk]))


def calcular_custos(metrics, t0=None, t1=None):
    """Calcula os dois modelos de custo (alocação e consumo).

    Args:
        metrics: caminho de um simulation_metrics.csv OU um pandas.DataFrame com
            as colunas elapsed_time_s, num_instances, average_cpu_percent, mem_usage.
        t0, t1: início/fim do intervalo [t0, t1) em segundos. Se None, usa a
            execução inteira.

    Returns:
        dict com o intervalo, os parâmetros usados (footprint e preços), as
        unidades físicas integradas e, se houver preços, os custos em dinheiro.
    """
    m = pd.read_csv(metrics) if isinstance(metrics, str) else metrics
    te = m["elapsed_time_s"].values.astype(float)
    ni = m["num_instances"].values.astype(float)
    cpu = m["average_cpu_percent"].values.astype(float)   # média/inst, 100% = 1 núcleo
    mem = m["mem_usage"].values.astype(float)             # média/inst, MiB (sem cache)
    if t0 is None:
        t0 = float(te.min())
    if t1 is None:
        t1 = float(te.max()) + 1e-9        # inclui o último tick

    # ---- unidades físicas integradas no tempo (frota = N × média/inst) ----
    inst_s = _trapz(te, ni, t0, t1)                         # instância-segundos (== custo atual)
    core_s = _trapz(te, ni * cpu / 100.0, t0, t1)          # núcleo-segundos efetivamente usados
    mem_gib_s = _trapz(te, ni * mem / 1024.0, t0, t1)      # GiB-segundos usados (base binária)

    # ---- MODELO DE ALOCAÇÃO (recurso declarado por instância) ----
    vcpu_h = config.FOOTPRINT_VCPU * inst_s / 3600.0
    gib_h = (config.FOOTPRINT_MEM_MIB / 1024.0) * inst_s / 3600.0
    # ---- MODELO DE CONSUMO (recurso efetivamente usado) ----
    core_h = core_s / 3600.0
    mem_gib_h = mem_gib_s / 3600.0

    pav, pag = config.PRICE_ALOC_VCPU_HOUR, config.PRICE_ALOC_GIB_HOUR
    pcc, pcg = config.PRICE_CONS_CORE_HOUR, config.PRICE_CONS_GIB_HOUR
    custo_aloc = (pav * vcpu_h + pag * gib_h) if (pav is not None and pag is not None) else None
    custo_cons = (pcc * core_h + pcg * mem_gib_h) if (pcc is not None and pcg is not None) else None

    return dict(
        t0=t0, t1=t1,
        # parâmetros usados
        footprint_vcpu=config.FOOTPRINT_VCPU, footprint_mem_mib=config.FOOTPRINT_MEM_MIB,
        price_aloc_vcpu_hour=pav, price_aloc_gib_hour=pag,
        price_cons_core_hour=pcc, price_cons_gib_hour=pcg,
        # físico
        inst_s=inst_s, core_s=core_s, mem_gib_s=mem_gib_s,
        # alocação
        aloc_vcpu_h=vcpu_h, aloc_gib_h=gib_h,
        # consumo
        cons_core_h=core_h, cons_mem_gib_h=mem_gib_h,
        # dinheiro (None se sem preços)
        custo_aloc=custo_aloc, custo_cons=custo_cons,
    )


def resumo_texto(c):
    """Resumo legível dos dois modelos (unidades físicas; dinheiro só se houver preços)."""
    L = [f"[custo] intervalo [{c['t0']:.0f},{c['t1']:.0f}) s  "
         f"(footprint: {c['footprint_vcpu']} vCPU, {c['footprint_mem_mib']} MiB/inst)"]
    L.append(f"  ALOCAÇÃO (reservado): {c['aloc_vcpu_h']:.4f} vCPU·h | {c['aloc_gib_h']:.4f} GiB·h"
             f"   [inst_s={c['inst_s']:.1f}]")
    L.append(f"  CONSUMO  (usado):     {c['cons_core_h']:.4f} núcleo·h | {c['cons_mem_gib_h']:.4f} GiB·h"
             f"   [core_s={c['core_s']:.1f}, mem={c['mem_gib_s']:.1f} GiB·s]")
    if c["custo_aloc"] is not None or c["custo_cons"] is not None:
        ca = "--" if c["custo_aloc"] is None else f"{c['custo_aloc']:.4f}"
        cc = "--" if c["custo_cons"] is None else f"{c['custo_cons']:.4f}"
        L.append(f"  $ alocação = {ca} | $ consumo = {cc}")
    else:
        L.append("  (preços não definidos -> só unidades físicas)")
    return "\n".join(L)


def gravar_resumo_csv(caminho, c):
    """Grava o dict de custos como UMA linha CSV (colunas = chaves do dict,
    incluindo os parâmetros usados). Retorna o caminho."""
    pd.DataFrame([c]).to_csv(caminho, index=False)
    return caminho


# --- Self-test OFFLINE (sem Docker, sem simular): série sintética ----------
if __name__ == "__main__":
    print("--- cost_calculator.py self-test (DataFrame sintético) ---")
    # 2 instâncias constantes por 100 s, CPU 50%/inst, 16 MiB/inst.
    df = pd.DataFrame({
        "elapsed_time_s": np.arange(0, 101, 5.0),
        "num_instances": 2,
        "average_cpu_percent": 50.0,
        "mem_usage": 16.0,
    })
    c = calcular_custos(df)
    print(resumo_texto(c))
    # checagens analíticas: inst_s=2*100=200; core_s=2*0.5*100=100; mem=2*16/1024*100
    assert abs(c["inst_s"] - 200.0) < 1e-6, c["inst_s"]
    assert abs(c["core_s"] - 100.0) < 1e-6, c["core_s"]
    assert abs(c["mem_gib_s"] - (2 * 16 / 1024.0 * 100)) < 1e-6, c["mem_gib_s"]
    assert abs(c["aloc_vcpu_h"] - (config.FOOTPRINT_VCPU * 200.0 / 3600.0)) < 1e-9
    assert c["custo_aloc"] is None and c["custo_cons"] is None  # preços None por padrão
    print("OK: unidades físicas conferidas; custo em dinheiro None (sem preços).")
