"""
Auditoria dos resultados multi-endpoint (TCC EDoS/W-EDoS) — SÓ LEITURA/ANÁLISE.
Não altera simulador/detectores/config. Reusa o detector RTT canônico
(plot_multi_endpoint_iso2.carrega/detectores) e replica a infra de
plot_fusao_edison_stats (X_infra = nº inst × CPU, limiar μ+3σ, baseline [60,300)).

Saídas:
  auditoria/_perrun.csv                  (1 linha por run)
  auditoria/tabela_auditoria_cenarios.csv (1 linha por cenário: mediana + min/max)
E imprime um resumo de achados para o relatório.
"""
import os
import sys
import warnings
warnings.filterwarnings("ignore")

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config
import plot_multi_endpoint_iso2 as mep   # detector RTT canônico (carrega, detectores)

D = mep.D
A0, A1, DUR = mep.A0, mep.A1, mep.DUR          # 300, 600, 780
BI, BF = mep.BASE_INI, mep.BASE_FIM            # 60, 300
RAZAO = mep.RAZAO                               # 1.8
ETA = 3.0                                       # faixa infra μ+3σ (plot_fusao_edison_stats.py:44)
MAXINST = config.MAX_INSTANCES                  # 4
TICK = config.MONITOR_INTERVAL_SECONDS          # 5
CUSTO_H = 1.0                                   # custo_total em INSTÂNCIAS-HORA (unidade física); o orientador rejeitou o valor fictício 0,02

RPS_ATK = [160, 240, 320]
RPS_BASE = [120, 160, 200, 240, 280, 320]
INTENS = [1, 5, 10, 15, 20, 25]
REPS = [1, 2, 3, 4, 5]


def xinfra_series(m):
    return (m.num_instances * m.average_cpu_percent).values, m.elapsed_time_s.values


def ratio(sub_r):
    """razões ataque/baseline de média, mediana e p95 do RTT (usando t corrigido)."""
    t = sub_r.t.values
    v = sub_r.rtt.values
    b = v[(t >= BI) & (t < BF)]
    a = v[(t >= A0) & (t < A1)]
    if len(b) < 5 or len(a) < 5:
        return (np.nan, np.nan, np.nan)
    return (a.mean() / b.mean(),
            np.median(a) / np.median(b) if np.median(b) > 0 else np.nan,
            np.percentile(a, 95) / np.percentile(b, 95) if np.percentile(b, 95) > 0 else np.nan)


def custo(m):
    """custo_total em INSTÂNCIAS-HORA (unidade física): Σ nº_inst × (TICK/3600).
    Com CUSTO_H = 1.0 o valor é o número de instâncias integrado no tempo, em horas.
    Só razões/variações relativas de custo entram na monografia (ΔC)."""
    return float((m.num_instances * CUSTO_H * (TICK / 3600.0)).sum())


def inst_segundos(m):
    return float(m.num_instances.sum() * TICK)


def processa(rps, pct, rep):
    suf = mep.suf_de(rps, pct, rep)
    carga = mep.carrega(suf)
    if carga is None:
        return None
    m, r = carga
    atacado = pct > 0
    mu, sd, jan = mep.detectores(r)                       # detector RTT canônico
    dentro = jan[(jan.fim - 20 >= A0) & (jan.fim <= A1)]   # janelas de ataque
    pos = jan[jan.fim > BF]                                # pós-baseline (p/ FP em só-normal)
    alvo = dentro if atacado else pos
    nj = len(alvo)

    # ---- RTT (detector) por janela ----
    gate = (alvo.media.values > RAZAO * mu)
    d = dict(rps=rps, pct=pct, rep=rep, n_jan=nj,
             gate18_pct=100 * gate.mean() if nj else np.nan,
             z_pct=100 * alvo.z.mean() if nj else np.nan,
             cusum_pct=100 * alvo.cusum.mean() if nj else np.nan,
             comb_pct=100 * alvo.comb.mean() if nj else np.nan,
             jsd_pct=100 * alvo.ent.mean() if nj else np.nan)

    # ---- INFRA por janela (X_infra > μ+3σ do baseline) ----
    xi, te = xinfra_series(m)
    xb = xi[(te >= BI) & (te < BF)]
    xmu, xsd = (xb.mean(), xb.std()) if len(xb) else (xi.mean(), xi.std())
    thr = xmu + ETA * xsd
    flags = []
    for fim in alvo.fim.values:
        w = xi[(te >= fim - 20) & (te < fim)]
        flags.append(bool(len(w) and w.mean() > thr))
    d["infra_pct"] = 100 * np.mean(flags) if flags else np.nan
    d["xinfra_base_media"] = xmu
    d["xinfra_base_std"] = xsd
    d["limiar_infra"] = thr

    # ---- ΔCPUagg (duas definições documentadas; não existe no código) ----
    am = (te >= A0) & (te < A1)
    bm = (te >= BI) & (te < BF)
    d["dxinfra_mean"] = xi[am].mean() - xmu          # média X_infra ataque − média baseline
    d["dxinfra_atkmax"] = xi[am].max() - xmu         # pico X_infra ataque − média baseline

    # ---- RTT ratios (cliente legítimo e todas) ----
    rn = r[r.label == "normal"]
    rr = ratio(rn)
    ra = ratio(r)
    d.update(rtt_ratio_media_normal=rr[0], rtt_ratio_mediana_normal=rr[1], rtt_ratio_p95_normal=rr[2],
             rtt_ratio_media_todas=ra[0])

    # ---- instâncias / scale-ups ----
    bmask = (m.elapsed_time_s >= BI) & (m.elapsed_time_s < BF)
    amask = (m.elapsed_time_s >= A0) & (m.elapsed_time_s <= A1)
    d["inst_baseline_media"] = float(m.num_instances[bmask].mean())
    d["inst_ataque_max"] = int(m.num_instances[amask].max()) if amask.any() else 0
    d["tempo_em_max_inst_s"] = int(((m.num_instances == MAXINST) & amask).sum() * TICK)
    d["n_scaleup_baseline"] = int(((m.decision == "SCALE_UP") & (m.elapsed_time_s < A0)).sum())
    d["n_scaleup_ataque"] = int(((m.decision == "SCALE_UP") & (m.elapsed_time_s > A0) & (m.elapsed_time_s <= A1)).sum())
    su = m.elapsed_time_s[(m.decision == "SCALE_UP") & (m.elapsed_time_s > A0)]
    d["t_primeiro_scaleup_s"] = float(su.min() - A0) if len(su) else np.nan
    # retorno ao baseline após o ataque (primeira vez que volta ao nº de inst do baseline)
    base_inst = int(round(m.num_instances[bmask].mean())) if bmask.any() else 1
    pos_atk = m[(m.elapsed_time_s > A1)]
    volta = pos_atk.elapsed_time_s[pos_atk.num_instances <= base_inst]
    d["t_retorno_baseline_s"] = float(volta.min() - A1) if len(volta) else np.nan

    # ---- custo ----
    d["custo_total"] = custo(m)
    d["inst_seg"] = inst_segundos(m)
    d["cpu_base_media"] = float(m.average_cpu_percent[bmask].mean())
    d["cpu_base_max"] = float(m.average_cpu_percent[bmask].max())
    d["cpu_base_pct_acima60"] = 100 * float((m.average_cpu_percent[bmask] > 60).mean()) if bmask.any() else np.nan
    d["host_cpu_atk_media"] = float(m.host_cpu_percent[amask].mean()) if "host_cpu_percent" in m else np.nan

    # ---- summary logs: real_rps e erros ----
    def soma_summary(nome, campo):
        f = f"{D}/{nome}_{suf}.csv"
        if not os.path.exists(f):
            return np.nan
        s = pd.read_csv(f)
        s = s[s.total_requests.notna()]
        return float(s[campo].sum()) if len(s) else np.nan
    d["rps_normal_real"] = soma_summary("normal_traffic_summary_log", "real_rps")
    d["err_normal"] = soma_summary("normal_traffic_summary_log", "errors")
    d["rps_ataque_real"] = soma_summary("attack_summary_log", "real_rps") if atacado else 0.0
    d["err_ataque"] = soma_summary("attack_summary_log", "errors") if atacado else 0.0
    d["rps_ataque_planejado"] = (rps * pct / 100.0) if atacado else 0.0
    d["erros"] = np.nansum([d["err_normal"], d["err_ataque"]])
    return d


def main():
    linhas = []
    cenarios = [(r, p) for r in RPS_ATK for p in INTENS] + [(r, 0) for r in RPS_BASE]
    for rps, pct in cenarios:
        for rep in REPS:
            d = processa(rps, pct, rep)
            if d:
                linhas.append(d)
    pr = pd.DataFrame(linhas)
    pr.to_csv("auditoria/_perrun.csv", index=False)

    # custo baseline (só-normal) por agregado p/ custo extra
    base_custo = pr[pr.pct == 0].groupby("rps").custo_total.median().to_dict()
    base_iseg = pr[pr.pct == 0].groupby("rps").inst_seg.median().to_dict()

    cols_med = ["rps_ataque_planejado", "rps_ataque_real", "rps_normal_real",
                "dxinfra_mean", "dxinfra_atkmax", "infra_pct", "comb_pct", "gate18_pct",
                "z_pct", "cusum_pct", "jsd_pct", "rtt_ratio_media_normal",
                "rtt_ratio_mediana_normal", "rtt_ratio_p95_normal", "rtt_ratio_media_todas",
                "inst_baseline_media", "inst_ataque_max", "tempo_em_max_inst_s",
                "n_scaleup_baseline", "n_scaleup_ataque", "t_primeiro_scaleup_s",
                "t_retorno_baseline_s", "xinfra_base_media", "xinfra_base_std", "limiar_infra",
                "custo_total", "inst_seg", "cpu_base_media", "cpu_base_max",
                "cpu_base_pct_acima60", "host_cpu_atk_media", "erros", "n_jan"]
    g = pr.groupby(["rps", "pct"])
    med = g[cols_med].median().reset_index()
    # min/max de infra_pct e comb_pct
    for c in ["infra_pct", "comb_pct"]:
        med[c + "_min"] = g[c].min().values
        med[c + "_max"] = g[c].max().values
        med[c + "_iqr"] = (g[c].quantile(.75) - g[c].quantile(.25)).values

    # custo extra vs baseline do mesmo agregado
    med["custo_extra_abs"] = med.apply(lambda x: x.custo_total - base_custo.get(x.rps, np.nan)
                                       if x.pct > 0 else 0.0, axis=1)
    med["custo_extra_pct"] = med.apply(lambda x: 100 * x.custo_extra_abs / base_custo[x.rps]
                                       if x.pct > 0 and base_custo.get(x.rps) else 0.0, axis=1)
    med["inst_seg_extra"] = med.apply(lambda x: x.inst_seg - base_iseg.get(x.rps, np.nan)
                                      if x.pct > 0 else 0.0, axis=1)
    med["rps_total_real"] = med.rps_normal_real + med.rps_ataque_real

    # quadrante pela regra proposta (corte 50% das janelas de ataque)
    def quad(row):
        if row.pct == 0:
            return "baseline"
        inf, cmb = row.infra_pct >= 50, row.comb_pct >= 50
        if inf and cmb:
            return "classico"
        if inf and not cmb:
            return "furtivo"
        if (not inf) and cmb:
            return "ruido"
        return "normal"
    med["quadrante_regra"] = med.apply(quad, axis=1)

    med = med.round(2)
    med.to_csv("auditoria/tabela_auditoria_cenarios.csv", index=False)

    # ---------- RESUMO DE ACHADOS ----------
    print("=" * 78)
    print("GRADE REAL (Q5):")
    print("  cenarios de ataque:", pr[pr.pct > 0].groupby(["rps", "pct"]).ngroups,
          "| baselines:", pr[pr.pct == 0].groupby(["rps", "pct"]).ngroups,
          "| runs totais:", len(pr))
    print("  agregados de ataque:", sorted(pr[pr.pct > 0].rps.unique()),
          "| intensidades:", sorted(pr[pr.pct > 0].pct.unique()))

    print("\nQ1/Q3 — tabela por cenário (ataque), mediana das 5 reps:")
    show = med[med.pct > 0][["rps", "pct", "dxinfra_mean", "infra_pct", "comb_pct",
                             "gate18_pct", "z_pct", "cusum_pct",
                             "rtt_ratio_media_normal", "rtt_ratio_p95_normal",
                             "inst_ataque_max", "tempo_em_max_inst_s", "quadrante_regra"]]
    print(show.to_string(index=False))

    print("\nQ3 — baseline infra por agregado (média/σ/limiar de X_infra) e scale-up no baseline:")
    bb = med[med.pct == 0][["rps", "xinfra_base_media", "xinfra_base_std", "limiar_infra",
                            "cpu_base_media", "cpu_base_max", "cpu_base_pct_acima60"]]
    print(bb.to_string(index=False))
    print("  scale-ups no baseline [0,300) por cenário de ataque (mediana):")
    print(med[med.pct > 0][["rps", "pct", "n_scaleup_baseline"]].groupby("rps").n_scaleup_baseline.median())

    print("\nFP em só-normal (atk0pct) — % janelas pós-300 com alarme (mediana):")
    print(med[med.pct == 0][["rps", "infra_pct", "comb_pct", "jsd_pct", "z_pct", "cusum_pct"]].to_string(index=False))

    print("\nQ8 — custo (mediana) por cenário de ataque:")
    cc = med[med.pct > 0][["rps", "pct", "custo_total", "custo_extra_abs", "custo_extra_pct",
                           "n_scaleup_ataque", "t_primeiro_scaleup_s", "t_retorno_baseline_s"]]
    print(cc.to_string(index=False))

    print("\nSalvos: auditoria/_perrun.csv  e  auditoria/tabela_auditoria_cenarios.csv")


if __name__ == "__main__":
    main()
