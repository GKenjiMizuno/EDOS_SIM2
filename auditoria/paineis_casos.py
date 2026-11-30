"""Painéis temporais dos estudos de caso do Capítulo 5 (bateria
edos_multi_endpoint_iso2). Reaproveita plot_multi_endpoint_iso2 (carga +
detectores de RTT) sem alterá-lo; a lógica de infra é copiada de
plot_fusao_edison_stats.py (não importada, para não depender dele).

Cada painel = 4 sub-painéis empilhados, eixo x comum 0–780 s (~10×7 pol):
  1) CPU média por instância (%) + 60%/25% + nº de instâncias (degraus, eixo dir.)
  2) Carga total do serviço (nº inst × CPU média) + média da referência + limiar (μ+3σ)
  3) Tempo de resposta médio por janela (todas as req.) + média da ref. + 1,8× média
  4) Faixa de alarmes por janela: Infraestrutura, Z-score robusto, CUSUM,
     Jensen-Shannon, Filtro de magnitude, Regra final.
Referência 60–300 s em cinza claro; ataque 300–600 s em vermelho claro.
Saída: graficos_apresentacao/capitulo5/casos/ (PNG+PDF, dpi=200). Não sobrescreve.

Uso:
  python3 auditoria/paineis_casos.py caso_fraco_160_5pct_rep2   # um caso
  python3 auditoria/paineis_casos.py                           # todos
"""
import os
import sys
import warnings
warnings.filterwarnings("ignore")
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
from matplotlib.lines import Line2D
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import plot_multi_endpoint_iso2 as mep

OUT = "graficos_apresentacao/capitulo5/casos"
os.makedirs(OUT, exist_ok=True)
plt.rcParams.update({"font.size": 9.5, "font.family": "DejaVu Sans", "axes.titlesize": 10,
                     "axes.labelsize": 9.5, "legend.fontsize": 7.5, "figure.dpi": 200})
VIRG = FuncFormatter(lambda v, _: (f"{v:g}").replace(".", ","))

A0, A1, DUR = mep.A0, mep.A1, mep.DUR          # 300, 600, 780
BI, BF = mep.BASE_INI, mep.BASE_FIM            # 60, 300
RAZAO = mep.RAZAO                              # 1,8
ETA = 3.0
ATK, OK, INST, MUTED, INK = mep.ATK, mep.OK, mep.INST, mep.MUTED, mep.INK
REF_SHADE, ATK_SHADE = "#d9d9d9", "#f3c6c6"
CPU_COR, XINF_COR, RTT_COR = "#e8743b", "#2a78d6", "#1f2937"
PR = pd.read_csv("auditoria/_perrun.csv")

# nome do caso -> (rps, pct, rep, para_texto)
CASOS = {
    "caso_fraco_160_5pct_rep2":    (160, 5, 2, True),
    "caso_rtt_160_20pct_rep3":     (160, 20, 3, True),
    "caso_furtivo_240_10pct_rep5": (240, 10, 5, True),
    "caso_320_25pct_rep2":         (320, 25, 2, True),
    "caso_320_25pct_rep4":         (320, 25, 4, False),
    "caso_240_25pct_rep5":         (240, 25, 5, False),
}


def xinfra_ref(m):
    ag = (m.num_instances * m.average_cpu_percent).values
    t = m.elapsed_time_s.values
    b = ag[(t >= BI) & (t < BF)]
    mu = b.mean() if len(b) else ag.mean()
    sd = b.std() if len(b) else ag.std()
    return ag, t, mu, sd, mu + ETA * sd


def dentro_atk(jan):
    return jan[(jan.fim - 20 >= A0) & (jan.fim <= A1)]


def painel(nome):
    rps, pct, rep, _ = CASOS[nome]
    suf = mep.suf_de(rps, pct, rep)
    carga = mep.carrega(suf)
    if carga is None:
        print("[faltando]", suf)
        return None
    m, r = carga
    mu_rtt, sd_rtt, jan = mep.detectores(r)
    ag, tg, mu_i, sd_i, thr_i = xinfra_ref(m)
    # infra por janela
    infra_fire = []
    for fim in jan.fim.values:
        w = ag[(tg >= fim - 20) & (tg < fim)]
        infra_fire.append(bool(len(w) and w.mean() > thr_i))
    jan = jan.assign(infra=infra_fire, gate=(jan.media > RAZAO * mu_rtt))

    fig, axs = plt.subplots(4, 1, figsize=(10, 7), sharex=True,
                            gridspec_kw={"height_ratios": [1.15, 1.15, 1.15, 1.1], "hspace": 0.18})

    def sombra(ax):
        ax.axvspan(BI, BF, color=REF_SHADE, alpha=0.55, lw=0, zorder=0)
        ax.axvspan(A0, A1, color=ATK_SHADE, alpha=0.6, lw=0, zorder=0)

    # ---- (1) CPU média/instância + nº de instâncias ----
    ax = axs[0]; sombra(ax)
    ax.plot(m.elapsed_time_s, m.average_cpu_percent, color=CPU_COR, lw=1.5, zorder=3)
    ax.axhline(60, color=ATK, ls=":", lw=1.0, alpha=0.8)
    ax.axhline(25, color="#2a9d8f", ls=":", lw=1.0, alpha=0.9)
    ax.text(DUR - 3, 62, "60%", ha="right", fontsize=7, color=ATK)
    ax.text(DUR - 3, 27, "25%", ha="right", fontsize=7, color="#2a9d8f")
    ax2 = ax.twinx()
    ax2.step(m.elapsed_time_s, m.num_instances, where="post", color=INST, lw=1.2, ls="--", alpha=0.85)
    ax2.set_ylim(0, 5); ax2.set_yticks([1, 2, 3, 4])
    ax2.set_ylabel("Nº de instâncias", color=INST, fontsize=8.5)
    ax2.tick_params(colors=INST)
    ax.set_ylim(0, max(100, m.average_cpu_percent.max() * 1.12))
    ax.set_ylabel("CPU média/inst (%)")
    ax.grid(True, axis="y", alpha=0.2)
    ax.yaxis.set_major_formatter(VIRG)

    # ---- (2) Carga total do serviço (X_infra) ----
    ax = axs[1]; sombra(ax)
    ax.plot(tg, ag, color=XINF_COR, lw=1.6, zorder=3)
    ax.axhline(mu_i, color=MUTED, ls="-", lw=1.0)
    ax.axhline(thr_i, color=ATK, ls="--", lw=1.1)
    ax.text(DUR - 3, mu_i + 2, "média da referência", ha="right", fontsize=7, color=MUTED)
    ax.text(DUR - 3, thr_i + 2, "média + 3 desvios", ha="right", fontsize=7, color=ATK)
    ax.set_ylim(0, max(thr_i * 1.2, ag.max() * 1.12))
    ax.set_ylabel("Carga total (%)\nnº inst × CPU")
    ax.grid(True, axis="y", alpha=0.2)
    ax.yaxis.set_major_formatter(VIRG)

    # ---- (3) RTT médio por janela (o que o detector usa) ----
    ax = axs[2]; sombra(ax)
    ax.plot(jan.fim - 10, jan.media, "-o", color=RTT_COR, lw=1.1, ms=2.8, zorder=3)
    ax.axhline(mu_rtt, color=MUTED, ls="-", lw=1.0)
    ax.axhline(RAZAO * mu_rtt, color="#7a3fd6", ls="--", lw=1.1)
    ax.text(DUR - 3, mu_rtt * 1.05, "média da referência", ha="right", fontsize=7, color=MUTED)
    ax.text(DUR - 3, RAZAO * mu_rtt * 1.03, "1,8× a média", ha="right", fontsize=7, color="#7a3fd6")
    ax.set_ylim(0, max(RAZAO * mu_rtt * 1.3, jan.media.max() * 1.12))
    ax.set_ylabel("RTT médio/janela\n(ms)")
    ax.grid(True, axis="y", alpha=0.2)
    ax.yaxis.set_major_formatter(VIRG)

    # ---- (4) Faixa de alarmes por janela ----
    ax = axs[3]; sombra(ax)
    LINHAS = [("infra", "Infraestrutura"), ("z", "Z-score robusto"), ("cusum", "CUSUM"),
              ("ent", "Jensen-Shannon"), ("gate", "Filtro de magnitude"), ("comb", "Regra final")]
    for k, (col, _) in enumerate(LINHAS):
        y = len(LINHAS) - 1 - k
        for _, row in jan.iterrows():
            ax.barh(y, 10, left=row.fim - 10, height=0.72,
                    color=ATK if row[col] else OK, edgecolor="white", linewidth=0.4)
    ax.set_yticks(range(len(LINHAS)))
    ax.set_yticklabels([n for _, n in LINHAS][::-1], fontsize=8)
    ax.set_ylim(-0.5, len(LINHAS) - 0.5)
    ax.set_ylabel("")
    ax.tick_params(axis="y", length=0)
    for sp in ("top", "right", "left"):
        ax.spines[sp].set_visible(False)

    for a in axs:
        a.set_xlim(0, DUR)
    axs[3].set_xlabel("Tempo (s)")
    axs[3].set_xticks(range(0, DUR + 1, 60))

    leg = [Line2D([0], [0], color=CPU_COR, lw=1.5, label="CPU média/inst"),
           Line2D([0], [0], color=INST, lw=1.2, ls="--", label="nº de instâncias"),
           Line2D([0], [0], color=XINF_COR, lw=1.5, label="carga total"),
           Line2D([0], [0], color=RTT_COR, lw=1.2, marker="o", ms=3, label="RTT médio/janela"),
           Line2D([0], [0], color=REF_SHADE, lw=6, label="referência (60–300 s)"),
           Line2D([0], [0], color=ATK_SHADE, lw=6, label="ataque (300–600 s)"),
           Line2D([0], [0], color=OK, lw=6, label="sem alarme"),
           Line2D([0], [0], color=ATK, lw=6, label="alarme")]
    fig.legend(handles=leg, loc="lower center", ncol=4, fontsize=7.5,
               bbox_to_anchor=(0.5, -0.01), frameon=False)

    fig.suptitle(f"{rps} RPS, ataque de {pct}% (repetição {rep})", fontsize=11, y=0.98)
    fig.subplots_adjust(left=0.1, right=0.9, top=0.93, bottom=0.11)
    fig.savefig(f"{OUT}/{nome}.png", dpi=200, bbox_inches="tight")
    fig.savefig(f"{OUT}/{nome}.pdf", bbox_inches="tight")
    plt.close(fig)

    # ------- conferência com _perrun -------
    d = dentro_atk(jan)
    n = len(d)
    calc = dict(
        comb_pct=100 * d.comb.sum() / n, z_pct=100 * d.z.sum() / n,
        gate18_pct=100 * d.gate.sum() / n, jsd_pct=100 * d.ent.sum() / n,
        infra_pct=100 * d.infra.sum() / n,
        inst_baseline_media=m.num_instances[(m.elapsed_time_s >= BI) & (m.elapsed_time_s < BF)].mean(),
        inst_ataque_max=int(m.num_instances[(m.elapsed_time_s >= A0) & (m.elapsed_time_s <= A1)].max()),
        xinfra_base_media=mu_i, limiar_infra=thr_i,
        dxinfra_mean=ag[(tg >= A0) & (tg < A1)].mean() - mu_i,
        rtt_ratio_media_todas=(r.rtt[(r.t >= A0) & (r.t < A1)].mean() /
                               r.rtt[(r.t >= BI) & (r.t < BF)].mean()),
    )
    ref = PR[(PR.rps == rps) & (PR.pct == pct) & (PR.rep == rep)].iloc[0]
    print(f"\n=== {nome}  ({suf}) — janelas de ataque: {n} ===")
    print(f"{'coluna':<22}{'calculado':>12}{'_perrun':>12}{'Δ':>10}")
    for k in ["comb_pct", "z_pct", "gate18_pct", "jsd_pct", "infra_pct",
              "inst_baseline_media", "inst_ataque_max", "rtt_ratio_media_todas",
              "xinfra_base_media", "limiar_infra", "dxinfra_mean"]:
        cv, rv = float(calc[k]), float(ref[k])
        flag = "  <-- DIVERGE" if abs(cv - rv) > max(0.5, 0.02 * abs(rv)) else ""
        print(f"{k:<22}{cv:>12.3f}{rv:>12.3f}{cv-rv:>10.3f}{flag}")
    return f"{OUT}/{nome}.png"


if __name__ == "__main__":
    alvos = [a for a in sys.argv[1:] if a in CASOS] or list(CASOS)
    for nm in alvos:
        o = painel(nm)
        if o:
            print("Salvo:", o)
