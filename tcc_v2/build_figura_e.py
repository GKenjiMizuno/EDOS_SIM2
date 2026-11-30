"""build_figura_e.py - Fig. 6.3: taxa de deteccao por intensidade (mediana das 5 reps;
IQR fica na tabela-sintese), um painel por carga. Intensidade 0 = execucoes so com
trafego normal (alarmes falsos). Fonte: tcc_v2/perrun_v2.csv (mesmas colunas *_rc da
tabela-sintese; tempo ja corrigido por relogio.py via mep.carrega). Nao altera nada."""
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, numpy as np, pandas as pd
from matplotlib.ticker import FuncFormatter
plt.rcParams.update({"font.size": 9.5, "font.family": "DejaVu Sans", "axes.titlesize": 9.5,
                     "axes.labelsize": 9.5, "legend.fontsize": 8.5, "xtick.labelsize": 9, "ytick.labelsize": 9})
O = pd.read_csv("tcc_v2/perrun_v2.csv")
INT = [0, 1, 5, 10, 15, 20, 25]
SER = [("infra_pct_rc", "Infraestrutura", "#2a78d6", "-", "o"),
       ("comb_pct_rc", "Regra final", "#c0392b", "-", "s"),
       ("z_pct_rc", "Z-score robusto isolado", "#7a3fd6", "--", "^"),
       ("edison_pct", "EDiSON completo", "#555555", ":", "D")]
fig, axs = plt.subplots(1, 3, figsize=(6.3, 2.9), sharey=True)
for ax, rps in zip(axs, [160, 240, 320]):
    for col, nome, cor, ls, mk in SER:
        m, q1, q3 = [], [], []
        for p in INT:
            s = O[(O.rps == rps) & (O.pct == p)][col].dropna()
            m.append(s.median()); q1.append(s.quantile(.25)); q3.append(s.quantile(.75))
        ax.plot(range(len(INT)), m, ls=ls, marker=mk, ms=3.2, lw=1.3, color=cor, label=nome)
    ax.set_title(f"{rps} RPS"); ax.set_xticks(range(len(INT))); ax.set_xticklabels([str(i) for i in INT]); ax.set_xlim(-0.4, len(INT)-0.6); ax.set_ylim(-4, 104)
    ax.set_xlabel("Intensidade do ataque (%)"); ax.grid(alpha=.3)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}"))
axs[0].set_ylabel("Janelas de ataque com alarme (%)")
h, l = axs[0].get_legend_handles_labels()
fig.legend(h, l, loc="lower center", ncol=4, frameon=False, bbox_to_anchor=(0.5, -0.04))
fig.tight_layout(rect=[0, 0.07, 1, 1])
for ext in ("png", "pdf"):
    fig.savefig(f"tcc_v2/figuras/fig_e_deteccao.{ext}", dpi=300, bbox_inches="tight")
print("ok fig_e_deteccao")
