"""build_sintese.py - gera tcc_v2/fase1/tab_sintese.tex (Tab. 6.2 da monografia) SEM ler
nenhum arquivo fora do repositorio. Calcula TODAS as colunas a partir de
tcc_v2/perrun_v2.csv e tcc_v2/fase1/perrun_custo.csv (tempo do rtt ja corrigido por
relogio.py via mep). Mediana das 5 repeticoes; IQR entre parenteses nas colunas de
instancias e de DeltaC_aloc. Nao roda simulacao."""
import os
import numpy as np
import pandas as pd

OUT = "tcc_v2/fase1/tab_sintese.tex"
RPS = [160, 240, 320]
INT = [0, 1, 5, 10, 15, 20, 25]

V = pd.read_csv("tcc_v2/perrun_v2.csv")
C = pd.read_csv("tcc_v2/fase1/perrun_custo.csv")


def vg(x, d=0):
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return "--"
    x = float(x)
    if round(x, d) == 0:
        x = 0.0                     # evita "-0"
    s = f"{x:.{d}f}".replace(".", ",")
    return ("$-$" + s[1:]) if s.startswith("-") else s


def iqr(s, d=0):
    s = pd.Series(s).dropna().values
    if len(s) == 0:
        return "--"
    return f"{vg(np.median(s), d)} ({vg(np.percentile(s, 25), d)}--{vg(np.percentile(s, 75), d)})"


def med(s, d=0):
    s = pd.Series(s).dropna().values
    return "--" if len(s) == 0 else vg(float(np.median(s)), d)


def linha(rps, pct, primeira):
    v = V[(V.rps == rps) & (V.pct == pct)]
    c = C[(C.rps == rps) & (C.pct == pct)]
    inst = iqr(v.inst_ataque_media, 2)   # media em [300,600) em todas as linhas (inclusive 0%)
    dca = "--" if pct == 0 else iqr(c.dC_aloc, 0)
    dccpu = "--" if pct == 0 else med(c.dC_cpu, 0)
    dx = med(v.dxinfra_mean, 0)
    rtt = med(v.rtt_ratio_media_normal, 2)
    z = med(v.z_pct_rc, 0)
    final = med(v.comb_pct_rc, 0)
    infra = med(v.infra_pct_rc, 0)
    edi = med(v.edison_pct, 0)
    carga = str(rps) if primeira else ""
    cols = [carga, str(pct), inst, dca, dccpu, dx, rtt, z, final, infra, edi]
    return "\t\t" + " & ".join(cols) + r" \\"


def main():
    L = [r"\begin{table}[H]", "\t" + r"\centering",
         "\t" + r"\caption{S\'intese dos resultados por cen\'ario.}", "\t" + r"\label{tab:sintese}",
         "\t" + r"\footnotesize", "\t" + r"\setlength{\tabcolsep}{2.4pt}",
         "\t" + r"\begin{tabular}{rrcccrcrrrr}", "\t\t" + r"\hline",
         "\t\t" + r"\textbf{Carga} & \textbf{Int.} & \textbf{Inst\^ancias} & \textbf{$\Delta C_{aloc}$ (\%)} & \textbf{$\Delta C_{CPU}$ (\%)} & \textbf{$\Delta X$} & \textbf{RTT} & \textbf{Z rob.} & \textbf{Final} & \textbf{Infra.} & \textbf{EDiSON} \\",
         "\t\t" + r"\hline"]
    for rps in RPS:
        for i, pct in enumerate(INT):
            L.append(linha(rps, pct, i == 0))
        L.append("\t\t" + r"\hline")
    L += ["\t" + r"\end{tabular}", r"\end{table}", ""]
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    open(OUT, "w", encoding="utf-8").write("\n".join(L))
    print("ok", OUT)


if __name__ == "__main__":
    main()
