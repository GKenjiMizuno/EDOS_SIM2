"""build_core.py — base per-run do tcc_v2. Reusa plot_multi_endpoint_iso2 (carga +
detectores canonicos), edison.py (EDiSON W-EDoS) e os numeros canonicos do
auditoria/_perrun.csv. NAO roda simulacao, NAO altera parametros.

Janela de ataque (definicao unica, usada em tudo): janelas de 20 s com passo 10 s
TOTALMENTE dentro de [300,600) s, i.e. fim-20>=300 e fim<=600 (29 janelas, t0=300..580).
Para execucoes sem ataque usa-se a MESMA regra de janelas (regiao [300,600)).

Saida: tcc_v2/perrun_v2.csv (uma linha por execucao) + tcc_v2/_divergencias.csv.
"""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import plot_multi_endpoint_iso2 as mep
import edison

A0, A1, BI, BF, DUR = mep.A0, mep.A1, mep.BASE_INI, mep.BASE_FIM, mep.DUR
ETA_INFRA = 3.0
RPS_ATK = [160, 240, 320]
RPS_ALL = [120, 160, 200, 240, 280, 320]
INTENS = [1, 5, 10, 15, 20, 25]
REPS = [1, 2, 3, 4, 5]

PR = pd.read_csv("auditoria/_perrun.csv")          # numeros canonicos do TCC


def janelas_ataque(jan):
    return jan[(jan.fim - 20 >= A0) & (jan.fim <= A1)]


def infra_flags(m, jan_sel):
    xi = (m.num_instances * m.average_cpu_percent).values
    te = m.elapsed_time_s.values
    b = xi[(te >= BI) & (te < BF)]
    mu, sd = (b.mean(), b.std()) if len(b) else (xi.mean(), xi.std())
    thr = mu + ETA_INFRA * sd
    out = []
    for fim in jan_sel.fim.values:
        w = xi[(te >= fim - 20) & (te < fim)]
        out.append(bool(len(w) and w.mean() > thr))
    return np.array(out), mu, sd, thr


def edison_flags(m, r, jan_sel):
    res = edison.detectar(m, r)
    g, al = res["grid"], res["alerta"]
    out = []
    for fim in jan_sel.fim.values:
        msk = (g >= fim - 20) & (g < fim)
        out.append(bool(msk.any() and al[msk].any()))
    return np.array(out)


def custo_janela(m, t0, t1):
    """instancia-segundos integrados em [t0,t1) (ticks * dt)."""
    te = m.elapsed_time_s.values
    ni = m.num_instances.values
    msk = (te >= t0) & (te < t1)
    if msk.sum() < 2:
        return np.nan
    return float(np.trapz(ni[msk], te[msk]))


def processa(rps, pct, rep):
    suf = mep.suf_de(rps, pct, rep)
    carga = mep.carrega(suf)
    if carga is None:
        return None
    m, r = carga
    _, _, jan = mep.detectores(r)
    atk = janelas_ataque(jan)
    n = len(atk)
    murtt = _murtt(r)
    inf, xmu, xsd, thr = infra_flags(m, atk)
    edi = edison_flags(m, r, atk)
    te = m.elapsed_time_s.values
    ni = m.num_instances.values
    am = (te >= A0) & (te < A1)
    bm = (te >= BI) & (te < BF)
    d = dict(rps=rps, pct=pct, rep=rep, n_jan_atk=n,
             inst_ataque_media=float(ni[am].mean()) if am.any() else np.nan,
             inst_ref_media=float(ni[bm].mean()) if bm.any() else np.nan,
             inst_ref_max=int(ni[bm].max()) if bm.any() else 0,
             inst_ataque_max=int(ni[am].max()) if am.any() else 0,
             custo_atk_janela=custo_janela(m, A0, A1),
             # recomputo detector (cross-check) na mesma janela
             z_pct_rc=100 * atk.z.mean() if n else np.nan,
             cusum_pct_rc=100 * atk.cusum.mean() if n else np.nan,
             jsd_pct_rc=100 * atk.ent.mean() if n else np.nan,
             gate18_pct_rc=100 * (atk.media.values > mep.RAZAO * murtt).mean() if n else np.nan,
             comb_pct_rc=100 * atk.comb.mean() if n else np.nan,
             infra_pct_rc=100 * inf.mean() if n else np.nan,
             edison_pct=100 * edi.mean() if n else np.nan,
             xinfra_base_media_rc=xmu, limiar_infra_rc=thr,
             n_scaleup_baseline=int(((m.decision == "SCALE_UP") & (m.elapsed_time_s < A0)).sum()),
             escalou_ref_su=bool(((m.decision == "SCALE_UP") & (m.elapsed_time_s < A0)).any()),
             escalou_ref_inst=bool(ni[bm].max() > 1) if bm.any() else False)
    return d


def _murtt(r):
    v = r.rtt.values; tt = r.t.values
    b = v[(tt >= BI) & (tt < BF)]
    if len(b) < 10:
        b = v[tt < BF]
    return b.mean()


def main():
    linhas = []
    cen = [(rp, p) for rp in RPS_ATK for p in INTENS] + [(rp, 0) for rp in RPS_ALL]
    for rps, pct in cen:
        for rep in REPS:
            d = processa(rps, pct, rep)
            if d:
                linhas.append(d)
                print(f"  ok {mep.suf_de(rps,pct,rep)}")
    nv = pd.DataFrame(linhas)
    # junta colunas canonicas do _perrun
    keep = ["rps", "pct", "rep", "gate18_pct", "z_pct", "cusum_pct", "comb_pct", "jsd_pct",
            "infra_pct", "rtt_ratio_media_normal", "rtt_ratio_media_todas", "inst_baseline_media",
            "dxinfra_mean", "custo_total", "inst_seg", "n_scaleup_ataque",
            "rps_normal_real", "err_normal", "rps_ataque_real", "err_ataque", "rps_ataque_planejado",
            "cpu_base_media"]
    out = nv.merge(PR[keep], on=["rps", "pct", "rep"], how="left")

    # custo de referencia por carga (mediana das 5 execucoes 0% no mesmo [300,600))
    cref = out[out.pct == 0].groupby("rps").custo_atk_janela.median()
    out["custo_ref_carga"] = out.rps.map(cref)
    out["custo_incr_pct"] = 100 * (out.custo_atk_janela - out.custo_ref_carga) / out.custo_ref_carga

    out.to_csv("tcc_v2/perrun_v2.csv", index=False)

    # cross-check recomputo vs _perrun
    div = []
    for col, rc in [("z_pct", "z_pct_rc"), ("cusum_pct", "cusum_pct_rc"), ("jsd_pct", "jsd_pct_rc"),
                    ("comb_pct", "comb_pct_rc"), ("infra_pct", "infra_pct_rc"), ("gate18_pct", "gate18_pct_rc")]:
        dif = (out[col] - out[rc]).abs()
        mx = dif.max()
        div.append(dict(coluna=col, max_abs_dif=round(float(mx), 4),
                        n_divergentes=int((dif > 0.5).sum())))
    dv = pd.DataFrame(div)
    dv.to_csv("tcc_v2/_divergencias.csv", index=False)
    print("\n=== cross-check recomputo vs _perrun (max |dif| por coluna) ===")
    print(dv.to_string(index=False))
    print(f"\nperrun_v2.csv: {len(out)} execucoes")


if __name__ == "__main__":
    main()
