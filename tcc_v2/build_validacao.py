"""build_validacao.py - Validacao do trafego de Poisson (Tab. tab_validacao_poisson) e Lei
de Little (Tab. tab_little), com o tempo do rtt JA CORRIGIDO (instante de envio = t - rtt/1000,
via mep.carrega/relogio). Nao roda simulacao. Saidas em tcc_v2/fase1/."""
import os
import sys
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import plot_multi_endpoint_iso2 as mep

D = mep.D
OUT = "tcc_v2/fase1"
RPS_ALL = [120, 160, 200, 240, 280, 320]
RPS_ATK = [160, 240, 320]
REPS = [1, 2, 3, 4, 5]
AWU = 50000


def suf0(rps, rep):
    return f"agg{rps}_mix_atk0pct_rep{rep}"


def sufa(rps, rep):
    return f"agg{rps}_mix_atk25pct_awu{AWU}_rep{rep}"


def metr(send, t0, t1, dur):
    msk = (send >= t0) & (send < t1)
    s = np.sort(send[msk])
    n = len(s)
    if n < 3:
        return dict(n=n, rate=n / dur, cv=np.nan, disp=np.nan, ac1=np.nan)
    iv = np.diff(s)
    cv = float(np.std(iv) / np.mean(iv)) if np.mean(iv) > 0 else np.nan
    cnt, _ = np.histogram(s, bins=np.arange(t0, t1 + 1, 1.0))
    disp = float(np.var(cnt) / np.mean(cnt)) if np.mean(cnt) > 0 else np.nan
    ac1 = float(np.corrcoef(iv[:-1], iv[1:])[0, 1]) if len(iv) > 2 else np.nan
    return dict(n=n, rate=n / dur, cv=cv, disp=disp, ac1=ac1)


def erros(path):
    if not os.path.exists(path):
        return np.nan
    df = pd.read_csv(path)
    e = pd.to_numeric(df["errors"], errors="coerce").sum()
    return int(e) if not np.isnan(e) else np.nan


def agg(vals):
    v = [x for x in vals if not (isinstance(x, float) and np.isnan(x))]
    return (np.nan, np.nan, np.nan) if not v else (float(np.median(v)), float(np.min(v)), float(np.max(v)))


def vg(x, d=2):
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return "--"
    s = f"{x:.{d}f}".replace(".", ",")
    return ("$-$" + s[1:]) if s.startswith("-") else s


def mm(tr, d=2):
    return f"{vg(tr[0], d)} ({vg(tr[1], d)}; {vg(tr[2], d)})"


def main():
    os.makedirs(OUT, exist_ok=True)
    # ---- Parte 1 ----
    p1a = {}
    for rps in RPS_ALL:
        rows = []
        for rep in REPS:
            c = mep.carrega(suf0(rps, rep))
            if c is None:
                continue
            _, r = c
            send = r.t.values - r.rtt.values / 1000.0
            rows.append(metr(send, 60, 300, 240.0))
        p1a[rps] = dict(rate=agg([x["rate"] for x in rows]), pct=agg([100 * x["rate"] / rps for x in rows]),
                        cv=agg([x["cv"] for x in rows]), disp=agg([x["disp"] for x in rows]), ac1=agg([x["ac1"] for x in rows]))
    p1b = {}
    for rps in RPS_ATK:
        rows = []
        for rep in REPS:
            c = mep.carrega(sufa(rps, rep))
            if c is None:
                continue
            _, r = c
            ra = r[r.label == "attack"]
            send = ra.t.values - ra.rtt.values / 1000.0
            rows.append(metr(send, 300, 600, 300.0))
        conf = 0.25 * rps
        p1b[rps] = dict(conf=conf, rate=agg([x["rate"] for x in rows]), pct=agg([100 * x["rate"] / conf for x in rows]),
                        cv=agg([x["cv"] for x in rows]), disp=agg([x["disp"] for x in rows]), ac1=agg([x["ac1"] for x in rows]))
    L = [r"\begin{table}[H]", r"\centering",
         r"\caption{Valida\c{c}\~ao do tr\'afego de Poisson (instante de envio, tempo corrigido). Mediana das 5 repeti\c{c}\~oes (m\'inimo; m\'aximo).}",
         r"\label{tab:validacao_poisson}", r"\footnotesize", r"\setlength{\tabcolsep}{3pt}",
         r"\begin{tabular}{lrrrrrr}", r"\hline",
         r"\textbf{Fluxo} & \textbf{Config.} & \textbf{Real} & \textbf{Real (\%)} & \textbf{CV interv.} & \textbf{\'Indice disp.} & \textbf{Autocorr.} \\",
         r"\hline"]
    for rps in RPS_ALL:
        a = p1a[rps]
        L.append(f"Normal {rps} & {rps} & {vg(a['rate'][0],1)} & {mm(a['pct'],1)} & {mm(a['cv'],3)} & {mm(a['disp'],2)} & {mm(a['ac1'],3)} \\\\")
    L.append(r"\hline")
    for rps in RPS_ATK:
        a = p1b[rps]
        L.append(f"Ataque {rps}/25\\% & {vg(a['conf'],0)} & {vg(a['rate'][0],1)} & {mm(a['pct'],1)} & {mm(a['cv'],3)} & {mm(a['disp'],2)} & {mm(a['ac1'],3)} \\\\")
    L += [r"\hline", r"\end{tabular}", r"\end{table}", ""]
    open(f"{OUT}/tab_validacao_poisson.tex", "w", encoding="utf-8").write("\n".join(L))
    # ---- Parte 3 (Little) ----
    p3 = {}
    for rps in RPS_ATK:
        recs = []
        for rep in REPS:
            c = mep.carrega(sufa(rps, rep))
            if c is None:
                continue
            _, r = c
            per = r[(r.t >= 300) & (r.t < 600)]
            nn = per[per.label == "normal"]; aa = per[per.label == "attack"]
            rate_n = len(nn) / 300.0; rate_a = len(aa) / 300.0; lam = rate_n + rate_a
            mean_all = per.rtt.values.mean(); p99 = np.percentile(per.rtt.values, 99)
            recs.append(dict(lam=lam, rtt=mean_all, L=lam * mean_all / 1000.0, p99=p99, Lp=lam * p99 / 1000.0,
                             Ln=rate_n * nn.rtt.mean() / 1000.0, Lnp=rate_n * np.percentile(nn.rtt, 99) / 1000.0,
                             La=rate_a * aa.rtt.mean() / 1000.0, Lap=rate_a * np.percentile(aa.rtt, 99) / 1000.0))
        p3[rps] = {k: agg([x[k] for x in recs]) for k in recs[0]}
    L2 = [r"\begin{table}[H]", r"\centering",
          r"\caption{Lei de Little no per\'iodo de ataque [300, 600) s (ataque 25\%). Mediana das 5 repeti\c{c}\~oes.}",
          r"\label{tab:little}", r"\footnotesize", r"\setlength{\tabcolsep}{3.5pt}",
          r"\begin{tabular}{rrrrrrrrr}", r"\hline",
          r"\textbf{Carga} & \textbf{$\lambda$} & \textbf{RTT (ms)} & \textbf{$L$} & \textbf{RTT p99} & \textbf{$L$ pico} & \textbf{$L$ normal} & \textbf{$L$ ataque} & \textbf{$L$ pico ger.} \\",
          r"\hline"]
    for rps in RPS_ATK:
        a = p3[rps]
        lger = max(a['Lnp'][0], a['Lap'][0])
        L2.append(f"{rps} & {vg(a['lam'][0],1)} & {vg(a['rtt'][0],1)} & {vg(a['L'][0],2)} & {vg(a['p99'][0],1)} & {vg(a['Lp'][0],2)} & {vg(a['Ln'][0],2)} & {vg(a['La'][0],2)} & {vg(lger,2)} \\\\")
    L2 += [r"\hline", r"\end{tabular}", r"\end{table}", ""]
    open(f"{OUT}/tab_little.tex", "w", encoding="utf-8").write("\n".join(L2))
    print("ok tab_validacao_poisson.tex e tab_little.tex em", OUT)


if __name__ == "__main__":
    main()
