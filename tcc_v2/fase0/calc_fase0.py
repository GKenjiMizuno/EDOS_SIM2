"""calc_fase0.py — Fase 0-B: cálculos de custo/consumo e alarmes, 100% offline.

NÃO altera nada. Reutiliza por import:
  - plot_multi_endpoint_iso2 (mep): carrega, suf_de, detectores (detector RTT canônico)
  - build_core (bc): custo_janela, infra_flags, edison_flags, A0/A1/BI/BF/DUR, listas
  - edison.detectar (via bc.edison_flags)
  - tcc_v2/perrun_v2.csv para as colunas já calculadas (z/comb/infra/edison/cusum/js_pct_rc,
    inst_ataque_media, rtt_ratio_media_normal, limiar_infra_rc, xinfra_base_media_rc,
    dxinfra_mean, rps_normal_real, rps_ataque_real, custo_atk_janela).

Convenções (ver RELATORIO_FASE0_A.md):
  - average_cpu_percent = MÉDIA por instância, 100% = 1 núcleo.
  - mem_usage = MÉDIA da memória da app (usage-cache) por instância, em MiB.
    => memória total da frota = num_instances * mem_usage (MiB).
  - Integração no tempo = np.trapz(serie, tempo) na mesma janela (igual a bc.custo_janela).
Janela de ataque = 20 s / passo 10 s totalmente em [300,600) (mesma regra do build_core).
Uso: a partir da raiz do repo -> python3 tcc_v2/fase0/calc_fase0.py
"""
import os, sys
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.abspath("."))
sys.path.insert(0, os.path.abspath("tcc_v2"))
import plot_multi_endpoint_iso2 as mep
import build_core as bc

A0, A1, BI, BF, DUR = bc.A0, bc.A1, bc.BI, bc.BF, bc.DUR
CUSTO_H = 0.02                       # config.COST_PER_INSTANCE_PER_HOUR
RPS_ATK = [160, 240, 320]
RPS_ALL = [120, 160, 200, 240, 280, 320]
INTENS = [1, 5, 10, 15, 20, 25]
REPS = [1, 2, 3, 4, 5]
OUT = "tcc_v2/fase0"
O = pd.read_csv("tcc_v2/perrun_v2.csv")


def trapz_jan(te, y, t0, t1):
    """Integral no tempo na janela [t0,t1), idêntica a bc.custo_janela (trapézio)."""
    msk = (te >= t0) & (te < t1)
    if msk.sum() < 2:
        return np.nan
    return float(np.trapz(y[msk], te[msk]))


def mi(s):
    s = pd.Series(s).dropna().values
    if len(s) == 0:
        return (np.nan, np.nan, np.nan)
    return (float(np.median(s)), float(np.percentile(s, 25)), float(np.percentile(s, 75)))


def cv(s):
    s = pd.Series(s).dropna().values
    if len(s) < 2 or np.mean(s) == 0:
        return np.nan
    return 100.0 * float(np.std(s)) / abs(float(np.mean(s)))   # populacional (ddof=0)


# ============================================================= ITEM 1 (todas as 120)
def integrais(rps, pct, rep):
    c = mep.carrega(mep.suf_de(rps, pct, rep))
    if c is None:
        return None
    m, r = c
    te = m.elapsed_time_s.values
    ni = m.num_instances.values
    cpu = m.average_cpu_percent.values           # média por instância, 100%=1 núcleo
    mem = m.mem_usage.values                      # média por instância, MiB
    am = (te >= A0) & (te < A1)
    inst_s = bc.custo_janela(m, A0, A1)           # instâncias-segundo (== custo atual)
    cpu_core_s = trapz_jan(te, ni * cpu / 100.0, A0, A1)           # núcleo-segundos da frota
    mem_gib_s = trapz_jan(te, ni * mem / 1024.0, A0, A1)           # GiB·s (frota = ni*mem)
    pico_mem = float(mem[am].max()) if am.any() else np.nan        # MiB (pico da média/inst)
    pico_cpu = float(cpu[am].max()) if am.any() else np.nan        # % (pico por instância)
    custo = inst_s * CUSTO_H / 3600.0 if inst_s == inst_s else np.nan
    return dict(rps=rps, pct=pct, rep=rep, inst_s=inst_s, cpu_core_s=cpu_core_s,
                mem_GB_s=mem_gib_s, pico_mem_MiB=pico_mem, pico_cpu_inst=pico_cpu, custo=custo)


linhas = []
for rps in RPS_ATK:
    for pct in INTENS:
        for rep in REPS:
            d = integrais(rps, pct, rep)
            if d:
                linhas.append(d)
for rps in RPS_ALL:
    for rep in REPS:
        d = integrais(rps, 0, rep)
        if d:
            linhas.append(d)
F = pd.DataFrame(linhas)

# medianas das execuções SÓ NORMAIS da mesma carga (referência do ΔC)
ref = F[F.pct == 0].groupby("rps")[["inst_s", "cpu_core_s", "mem_GB_s"]].median()
for col, dcol in [("inst_s", "delta_aloc"), ("cpu_core_s", "delta_cpu"), ("mem_GB_s", "delta_mem")]:
    base = F.rps.map(ref[col])
    F[dcol] = 100.0 * (F[col] - base) / base

# junta colunas de perrun_v2 (detectores e demais já calculados)
cols_pr = ["rps", "pct", "rep", "z_pct_rc", "comb_pct_rc", "infra_pct_rc", "edison_pct",
           "cusum_pct_rc", "jsd_pct_rc", "inst_ataque_media", "rtt_ratio_media_normal",
           "limiar_infra_rc", "xinfra_base_media_rc", "dxinfra_mean",
           "rps_normal_real", "rps_ataque_real", "custo_atk_janela"]
F = F.merge(O[cols_pr], on=["rps", "pct", "rep"], how="left")
# confere inst_s vs custo atual (custo_atk_janela de perrun_v2)
F["dif_inst_s_vs_perrun"] = (F.inst_s - F.custo_atk_janela).abs()
F.to_csv(f"{OUT}/fase0_perrun_custo.csv", index=False)
DIV_INSTS = float(F.dif_inst_s_vs_perrun.max())

# ============================================================= ITEM 2 (ruído, só normais 160/240/320)
ru = F[(F.pct == 0) & (F.rps.isin(RPS_ATK))].copy()
ruido_rows = []
for rps in RPS_ATK:
    c = ru[ru.rps == rps]
    ruido_rows.append(dict(rps=rps, max_abs_aloc=float(c.delta_aloc.abs().max()),
                           max_abs_cpu=float(c.delta_cpu.abs().max()),
                           max_abs_mem=float(c.delta_mem.abs().max())))
RU = pd.DataFrame(ruido_rows)
THR_ALOC = float(ru.delta_aloc.abs().max())
THR_CPU = float(ru.delta_cpu.abs().max())
THR_MEM = float(ru.delta_mem.abs().max())
RU.loc[len(RU)] = dict(rps="GERAL", max_abs_aloc=THR_ALOC, max_abs_cpu=THR_CPU, max_abs_mem=THR_MEM)
RU.to_csv(f"{OUT}/fase0_ruido.csv", index=False)

# ============================================================= ITEM 3 (agrupamento por limiar)
ATK = F[F.pct > 0].copy()


def classifica(row, La, Lc):
    if row.delta_aloc > La:
        return "a_custo_alocacao"
    if row.delta_cpu > Lc:
        return "b_so_consumo"
    return "c_sem_custo"


LIMIARES = [("0pct_atual", 0.0, 0.0), ("ruido", THR_ALOC, THR_CPU),
            ("5pct", 5.0, 5.0), ("10pct", 10.0, 10.0), ("20pct", 20.0, 20.0)]
ag_rows, dist_rows = [], []
for nome, La, Lc in LIMIARES:
    g = ATK.apply(lambda r: classifica(r, La, Lc), axis=1)
    for grupo in ["a_custo_alocacao", "b_so_consumo", "c_sem_custo"]:
        sub = ATK[g == grupo]
        zm = mi(sub.z_pct_rc); cm = mi(sub.comb_pct_rc)
        im = mi(sub.infra_pct_rc); em = mi(sub.edison_pct)
        ag_rows.append(dict(limiar=nome, La=round(La, 2), Lc=round(Lc, 2), grupo=grupo, n=len(sub),
                            z_med=zm[0], z_q1=zm[1], z_q3=zm[2],
                            comb_med=cm[0], comb_q1=cm[1], comb_q3=cm[2],
                            infra_med=im[0], infra_q1=im[1], infra_q3=im[2],
                            edison_med=em[0], edison_q1=em[1], edison_q3=em[2],
                            infra_mediana_100=bool(im[0] >= 95) if len(sub) else None,
                            rtt_mediana_baixa=bool(cm[0] < 50) if len(sub) else None))
        for (rps, pct), cc in sub.groupby(["rps", "pct"]):
            dist_rows.append(dict(limiar=nome, grupo=grupo, rps=rps, pct=pct, n=len(cc)))
AG = pd.DataFrame(ag_rows)
AG.to_csv(f"{OUT}/fase0_agrupamento.csv", index=False)
pd.DataFrame(dist_rows).to_csv(f"{OUT}/fase0_agrupamento_dist.csv", index=False)

# ============================================================= ITEM 4 (síntese por cenário)
sint = []
for rps in RPS_ATK:
    for pct in INTENS:
        c = ATK[(ATK.rps == rps) & (ATK.pct == pct)]
        if len(c) == 0:
            continue
        sint.append(dict(rps=rps, pct=pct, n=len(c),
                         delta_aloc_med=mi(c.delta_aloc)[0], delta_cpu_med=mi(c.delta_cpu)[0],
                         delta_mem_med=mi(c.delta_mem)[0], inst_ataque_med=mi(c.inst_ataque_media)[0],
                         rtt_ratio_med=mi(c.rtt_ratio_media_normal)[0]))
SINT = pd.DataFrame(sint)
SINT.to_csv(f"{OUT}/fase0_sintese_cenario.csv", index=False)

# ============================================================= ITEM 5 (reprodutibilidade CV)
cv_rows = []
for rps in RPS_ATK:
    for pct in INTENS:
        c = F[(F.rps == rps) & (F.pct == pct)]
        if len(c) == 0:
            continue
        cv_rows.append(dict(rps=rps, pct=pct,
                            cv_rps_normal=cv(c.rps_normal_real), cv_rps_ataque=cv(c.rps_ataque_real),
                            cv_inst_s=cv(c.inst_s), cv_cpu_core_s=cv(c.cpu_core_s),
                            cv_mem_GB_s=cv(c.mem_GB_s), cv_custo=cv(c.custo),
                            cv_rtt=cv(c.rtt_ratio_media_normal)))
CVt = pd.DataFrame(cv_rows)
CVt.to_csv(f"{OUT}/fase0_reprodutibilidade.csv", index=False)
cvcols = [c for c in CVt.columns if c.startswith("cv_")]
cv_resumo = []
for rps in RPS_ATK:
    c = CVt[CVt.rps == rps]
    for col in cvcols:
        cv_resumo.append(dict(rps=rps, metrica=col, min=round(float(c[col].min()), 1),
                              max=round(float(c[col].max()), 1)))
pd.DataFrame(cv_resumo).to_csv(f"{OUT}/fase0_reprodutibilidade_resumo.csv", index=False)

# ============================================================= ITEM 6 (alarmes fora do ataque)
def region_stats(m, r, msj, t0, t1):
    mu, sd, jan = msj
    sel = jan[(jan.fim - 20 >= t0) & (jan.fim <= t1)]
    if len(sel) == 0:
        return None
    inf, _, _, _ = bc.infra_flags(m, sel)          # reuso build_core (μ+3σ do baseline)
    edi = bc.edison_flags(m, r, sel)               # reuso build_core (edison.detectar)
    return dict(n=len(sel), z=100 * sel.z.mean(), comb=100 * sel.comb.mean(),
                infra=100 * inf.mean(), edison=100 * edi.mean())


rows6 = []
for rps in RPS_ATK:
    for pct in INTENS:
        for rep in REPS:
            c = mep.carrega(mep.suf_de(rps, pct, rep))
            if c is None:
                continue
            m, r = c
            msj = mep.detectores(r)
            te = m.elapsed_time_s.values; ni = m.num_instances.values
            pos = (te >= A1) & (te < DUR)
            inst_pos = float(ni[pos].mean()) if pos.any() else np.nan
            pi = region_stats(m, r, msj, A1, DUR)     # (i) [600,780) com ataque
            re = region_stats(m, r, msj, BI, BF)      # (iii) [60,300) referência
            if pi:
                rows6.append(dict(regiao="i_pos_ataque_600_780", rps=rps, pct=pct, rep=rep,
                                  inst_pos_media=inst_pos, **pi))
            if re:
                rows6.append(dict(regiao="iii_ref_60_300", rps=rps, pct=pct, rep=rep,
                                  inst_pos_media=np.nan, **re))
for rps in RPS_ALL:
    for rep in REPS:
        c = mep.carrega(mep.suf_de(rps, 0, rep))
        if c is None:
            continue
        m, r = c
        msj = mep.detectores(r)
        pii = region_stats(m, r, msj, A1, DUR)        # (ii) [600,780) só normal
        if pii:
            rows6.append(dict(regiao="ii_pos_600_780_normal", rps=rps, pct=0, rep=rep,
                              inst_pos_media=np.nan, **pii))
R6 = pd.DataFrame(rows6)
R6.to_csv(f"{OUT}/fase0_alarmes_fora_ataque.csv", index=False)
# resumo por região × carga
res6 = []
for reg in R6.regiao.unique():
    sub = R6[R6.regiao == reg]
    for rps in sorted(sub.rps.unique()):
        cc = sub[sub.rps == rps]
        d = dict(regiao=reg, rps=int(rps), n=len(cc))
        for det in ["z", "comb", "infra", "edison"]:
            m_, q1, q3 = mi(cc[det])
            d[f"{det}_med"] = round(m_, 1); d[f"{det}_q1"] = round(q1, 1)
            d[f"{det}_q3"] = round(q3, 1); d[f"{det}_max"] = round(float(cc[det].max()), 1)
        if reg.startswith("i_"):
            d["inst_pos_media"] = round(float(cc.inst_pos_media.mean()), 2)
        res6.append(d)
pd.DataFrame(res6).to_csv(f"{OUT}/fase0_alarmes_fora_ataque_resumo.csv", index=False)

# ============================================================= ITEM 7 (margem infra)
F["margem_infra"] = F.limiar_infra_rc - F.xinfra_base_media_rc     # = 3σ do X baseline
m7 = []
for rps in RPS_ATK:
    for pct in INTENS:
        c = F[(F.rps == rps) & (F.pct == pct)]
        if len(c) == 0:
            continue
        m7.append(dict(rps=rps, pct=pct, margem_infra_med=round(mi(c.margem_infra)[0], 1),
                       dxinfra_mean_med=round(mi(c.dxinfra_mean)[0], 1)))
# margem também para as execuções só-normais (independe de pct)
for rps in RPS_ATK:
    c = F[(F.rps == rps) & (F.pct == 0)]
    m7.append(dict(rps=rps, pct=0, margem_infra_med=round(mi(c.margem_infra)[0], 1),
                   dxinfra_mean_med=np.nan))
M7 = pd.DataFrame(m7).sort_values(["rps", "pct"])
M7.to_csv(f"{OUT}/fase0_margem_infra.csv", index=False)

# ============================================================= ITEM 8 (cusum/js medianas)
m8 = []
for rps in RPS_ATK:
    for pct in INTENS:
        c = ATK[(ATK.rps == rps) & (ATK.pct == pct)]
        if len(c) == 0:
            continue
        m8.append(dict(rps=rps, pct=pct, cusum_med=round(mi(c.cusum_pct_rc)[0], 1),
                       js_med=round(mi(c.jsd_pct_rc)[0], 1)))
M8 = pd.DataFrame(m8)
M8.to_csv(f"{OUT}/fase0_cusum_js.csv", index=False)

# ============================================================= console
pd.set_option("display.width", 240)
print(f"inst_s == custo_atk_janela (perrun)? max|dif| = {DIV_INSTS:.4f}")
print("\n--- ITEM 2 ruído (max|delta| por carga, %) ---"); print(RU.to_string(index=False))
print(f"\nLimiares 'ruído': aloc={THR_ALOC:.2f}%  cpu={THR_CPU:.2f}%  mem={THR_MEM:.2f}%")
print("\n--- ITEM 3 agrupamento (n por limiar×grupo + infra/RTT medianas) ---")
print(AG[["limiar", "grupo", "n", "infra_med", "comb_med", "z_med", "edison_med", "infra_mediana_100"]].to_string(index=False))
print("\n--- ITEM 4 síntese por cenário ---"); print(SINT.round(1).to_string(index=False))
print("\n--- ITEM 5 CV resumo (min–max por carga) ---")
print(pd.DataFrame(cv_resumo).pivot(index="rps", columns="metrica", values="max").round(1).to_string())
print("\n--- ITEM 6 alarmes fora do ataque (resumo) ---"); print(pd.DataFrame(res6).to_string(index=False))
print("\n--- ITEM 7 margem infra (mediana por carga×intensidade) ---"); print(M7.to_string(index=False))
print("\n--- ITEM 8 cusum/js medianas ---"); print(M8.to_string(index=False))
print("\nOK: CSVs gravados em", OUT)
