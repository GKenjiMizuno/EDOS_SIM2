"""build_figuras.py — Tarefa 7: 4 figuras novas para o TCC v2.
A4 ~16 cm de largura, fonte >=9 pt, rotulos PT, virgula decimal, SEM titulo
geral dentro da figura, export PDF (vetorial) + PNG 300 dpi.
Fontes: auditoria/capacidade_multi_mix.csv, tcc_v2/perrun_v2.csv e a bateria
multi-endpoint (plot_multi_endpoint_iso2). Nao altera nada."""
import os, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
from matplotlib.lines import Line2D
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import plot_multi_endpoint_iso2 as mep

OUT = "tcc_v2/figuras"
os.makedirs(OUT, exist_ok=True)
plt.rcParams.update({"font.size": 9.5, "font.family": "DejaVu Sans", "axes.titlesize": 9.5,
                     "axes.labelsize": 9.5, "legend.fontsize": 8.5, "xtick.labelsize": 9,
                     "ytick.labelsize": 9})
VIRG = FuncFormatter(lambda v, _: (f"{v:g}").replace(".", ","))
A0, A1, BI, BF, DUR = mep.A0, mep.A1, mep.BASE_INI, mep.BASE_FIM, mep.DUR
REF_SH, ATK_SH = "#d9d9d9", "#f3c6c6"
O = pd.read_csv("tcc_v2/perrun_v2.csv")


def salvar(fig, nome):
    fig.savefig(f"{OUT}/{nome}.pdf", bbox_inches="tight")
    fig.savefig(f"{OUT}/{nome}.png", dpi=300, bbox_inches="tight")
    plt.close(fig)
    print("  salvo:", nome)


# ===================== (a) capacidade multi-endpoint (2x2) =====================
def fig_a():
    d = pd.read_csv("auditoria/capacidade_multi_mix.csv").sort_values("agg")
    x = d["agg"].values
    fig, axs = plt.subplots(2, 2, figsize=(6.3, 5.0))
    axs = axs.ravel()
    axs[0].plot(x, d.real_rps, "o-", color="#2a78d6"); axs[0].plot(x, x, ":", color="#999")
    axs[0].set_ylabel("Taxa alcançada (RPS)"); axs[0].set_title("(a) Alcançada × configurada")
    axs[1].plot(x, d.inst_media, "s-", color="#555"); axs[1].axhline(4, color="#c0392b", ls="--", lw=1)
    axs[1].set_ylabel("Nº médio de instâncias"); axs[1].set_title("(b) Instâncias")
    axs[2].plot(x, d.cpu_inst, "D-", color="#e8743b")
    axs[2].axhline(60, color="#c0392b", ls="--", lw=1); axs[2].axhline(25, color="#2a9d8f", ls="--", lw=1)
    axs[2].set_ylabel("CPU por instância (%)"); axs[2].set_title("(c) CPU por instância")
    axs[3].plot(x, d.xinfra, "^-", color="#7a3fd6")
    axs[3].set_ylabel("Carga total X (%)"); axs[3].set_title("(d) Carga total")
    for a in axs:
        a.set_xscale("log", base=2); a.set_xticks(x)
        a.set_xticklabels([str(int(v)) for v in x], rotation=45, fontsize=8)
        a.set_xlabel("Taxa agregada configurada (RPS)"); a.grid(alpha=.3)
        a.yaxis.set_major_formatter(VIRG)
    fig.tight_layout()
    salvar(fig, "fig_a_capacidade_multi")


# ===================== (b) efeito do ataque: instancias + custo (1x2) =====================
def mi(s):
    s = pd.Series(s).dropna().values
    return (np.median(s), np.percentile(s, 25), np.percentile(s, 75))

def fig_b():
    RPS = [160, 240, 320]; INT = np.array([1, 5, 10, 15, 20, 25])
    C = {160: "#2a78d6", 240: "#c0392b", 320: "#7a3fd6"}
    OFF = {160: -0.4, 240: 0.0, 320: 0.4}
    fig, axs = plt.subplots(1, 2, figsize=(6.3, 3.0))
    for rps in RPS:
        im = [mi(O[(O.rps == rps) & (O.pct == p)].inst_ataque_media) for p in INT]
        m = np.array([a for a, _, _ in im]); e = [m - [b for _, b, _ in im], [c for _, _, c in im] - m]
        axs[0].errorbar(INT + OFF[rps], m, yerr=e, fmt="o-", color=C[rps], ms=3, capsize=2, lw=1.2, label=f"{rps} RPS")
        cm = [mi(O[(O.rps == rps) & (O.pct == p)].custo_incr_pct) for p in INT]
        m2 = np.array([a for a, _, _ in cm]); e2 = [m2 - [b for _, b, _ in cm], [c for _, _, c in cm] - m2]
        axs[1].errorbar(INT + OFF[rps], m2, yerr=e2, fmt="o-", color=C[rps], ms=3, capsize=2, lw=1.2)
    axs[0].set_ylabel("Nº médio de instâncias no ataque"); axs[0].set_title("(a) Instâncias")
    axs[0].axhline(4, color="#555", ls=":", lw=.8)
    axs[1].set_ylabel("Aumento de custo no ataque (%)"); axs[1].set_title("(b) Custo")
    axs[1].axhline(0, color="#999", ls=":", lw=.8)
    for a in axs:
        a.set_xlabel("Intensidade do ataque (%)"); a.set_xticks(INT); a.grid(alpha=.3)
        a.yaxis.set_major_formatter(VIRG)
    fig.legend(loc="lower center", ncol=3, bbox_to_anchor=(0.5, -0.03), frameon=False)
    fig.tight_layout(rect=[0, 0.05, 1, 1])
    salvar(fig, "fig_b_efeito_ataque")


# ===================== helpers caso =====================
def carrega_caso(rps, pct, rep):
    m, r = mep.carrega(mep.suf_de(rps, pct, rep))
    mu, sd, jan = mep.detectores(r)
    xi = (m.num_instances * m.average_cpu_percent).values; te = m.elapsed_time_s.values
    b = xi[(te >= BI) & (te < BF)]; xmu, xsd = b.mean(), b.std(); thr = xmu + 3 * xsd
    atk = jan[(jan.fim - 20 >= A0) & (jan.fim <= A1)]
    inf = []
    for f in jan.fim.values:
        w = xi[(te >= f - 20) & (te < f)]; inf.append(bool(len(w) and w.mean() > thr))
    jan = jan.assign(infra=inf)
    return m, r, mu, jan, xi, te, xmu, thr


def sombra(ax):
    ax.axvspan(BI, BF, color=REF_SH, alpha=.55, lw=0); ax.axvspan(A0, A1, color=ATK_SH, alpha=.6, lw=0)


def strip(ax, jan, cols):
    for k, (col, nome) in enumerate(cols):
        y = len(cols) - 1 - k
        for _, row in jan.iterrows():
            ax.barh(y, 10, left=row.fim - 10, height=.7, color="#d03b3b" if row[col] else "#1baf7a",
                    edgecolor="white", lw=.3)
    ax.set_yticks(range(len(cols))); ax.set_yticklabels([n for _, n in cols][::-1], fontsize=8.5)
    ax.set_ylim(-.5, len(cols) - .5)
    for sp in ("top", "right", "left"):
        ax.spines[sp].set_visible(False)
    ax.tick_params(axis="y", length=0)


# ===================== (c) estudo de caso 240/25/rep5 (4 paineis) =====================
def fig_c():
    m, r, mu, jan, xi, te, xmu, thr = carrega_caso(240, 25, 5)
    fig, axs = plt.subplots(4, 1, figsize=(6.3, 6.6), sharex=True,
                            gridspec_kw={"height_ratios": [1.1, 1.1, 1.1, .9], "hspace": .42})
    ax = axs[0]; sombra(ax)
    ax.plot(m.elapsed_time_s, m.average_cpu_percent, color="#e8743b", lw=1.4)
    ax.axhline(60, color="#c0392b", ls=":", lw=1); ax.axhline(25, color="#2a9d8f", ls=":", lw=1)
    ax2 = ax.twinx(); ax2.step(m.elapsed_time_s, m.num_instances, where="post", color="#555", ls="--", lw=1.1)
    ax2.set_ylim(0, 5); ax2.set_yticks([1, 2, 3, 4]); ax2.set_ylabel("Instâncias", color="#555")
    ax.set_ylabel("CPU/inst (%)"); ax.set_ylim(0, max(100, m.average_cpu_percent.max() * 1.1))
    ax.set_title("(a) CPU média e instâncias")
    ax = axs[1]; sombra(ax)
    ax.plot(te, xi, color="#2a78d6", lw=1.3); ax.axhline(xmu, color="#555", lw=1)
    ax.axhline(thr, color="#c0392b", ls="--", lw=1.1)
    ax.set_ylabel("Carga total X (%)"); ax.set_title("(b) Carga total com limiar μ+3σ")
    ax = axs[2]; sombra(ax)
    ax.plot(jan.fim - 10, jan.media, "-o", color="#1f2937", lw=1, ms=2.6)
    ax.axhline(mu, color="#555", lw=1); ax.axhline(1.8 * mu, color="#7a3fd6", ls="--", lw=1.1)
    ax.set_ylabel("RTT/janela (ms)"); ax.set_title("(c) RTT por janela (média ref. e 1,8×)")
    ax = axs[3]; sombra(ax)
    strip(ax, jan, [("comb", "Regra final"), ("infra", "Infraestrutura")])
    ax.set_title("(d) Alarmes por janela")
    for a in axs:
        a.set_xlim(0, DUR)
    for a in (axs[1], axs[2]):          # formatter so nos paineis numericos (nao na tira)
        a.yaxis.set_major_formatter(VIRG)
    axs[3].set_xlabel("Tempo (s)"); axs[3].set_xticks(range(0, DUR + 1, 60))
    salvar(fig, "fig_c_caso_240_25_rep5")


# ===================== (d) 320/25 rep2 x rep4 (mesmo formato da fig_c, 2 colunas) ===========
def fig_d():
    dados = {rep: carrega_caso(320, 25, rep) for rep in (2, 4)}
    TIT = {0: "(a) Repetição 2 (referência instável)", 1: "(b) Repetição 4 (referência estável)"}
    # escala y compartilhada por linha (X e RTT) entre as duas colunas
    Xtop = max(np.nanmax(dados[r][4]) for r in (2, 4))
    Xtop = max(Xtop, dados[2][7], dados[4][7]) * 1.05
    Rtop = max(max(dados[r][3].media.max(), 1.8 * dados[r][2]) for r in (2, 4)) * 1.05

    fig, axs = plt.subplots(4, 2, figsize=(6.3, 8.4), sharex=True,
                            gridspec_kw={"height_ratios": [1.1, 1.1, 1.1, 0.8],
                                         "hspace": 0.45, "wspace": 0.30})
    for j, rep in enumerate((2, 4)):
        m, r, mu, jan, xi, te, xmu, thr = dados[rep]
        esq = (j == 0)
        # (1) CPU média por instância + instâncias (eixo gêmeo)
        ax = axs[0, j]; sombra(ax)
        ax.plot(m.elapsed_time_s, m.average_cpu_percent, color="#e8743b", lw=1.4)
        ax.axhline(60, color="#c0392b", ls=":", lw=1); ax.axhline(25, color="#2a9d8f", ls=":", lw=1)
        ax.set_ylim(0, 100); ax.set_title(TIT[j], fontsize=9)
        ax2 = ax.twinx(); ax2.step(m.elapsed_time_s, m.num_instances, where="post",
                                   color="#555", ls="--", lw=1.1)
        ax2.set_ylim(0, 5); ax2.set_yticks([1, 2, 3, 4])
        if esq:
            ax.set_ylabel("CPU/inst (%)"); ax2.set_yticklabels([])        # some números do gêmeo à esq.
        else:
            ax.set_yticklabels([]); ax2.set_ylabel("Instâncias", color="#555")
        # (2) Carga total X = instâncias × CPU
        ax = axs[1, j]; sombra(ax)
        ax.plot(te, xi, color="#2a78d6", lw=1.3)
        ax.axhline(xmu, color="#555", lw=1); ax.axhline(thr, color="#c0392b", ls="--", lw=1.1)
        ax.set_ylim(0, Xtop)
        if esq:
            ax.set_ylabel("Carga total X (%)"); ax.yaxis.set_major_formatter(VIRG)
        else:
            ax.set_yticklabels([])
        # (3) RTT médio por janela
        ax = axs[2, j]; sombra(ax)
        ax.plot(jan.fim - 10, jan.media, "-o", color="#1f2937", lw=1, ms=2.6)
        ax.axhline(mu, color="#555", lw=1); ax.axhline(1.8 * mu, color="#7a3fd6", ls="--", lw=1.1)
        ax.set_ylim(0, Rtop)
        if esq:
            ax.set_ylabel("RTT/janela (ms)"); ax.yaxis.set_major_formatter(VIRG)
        else:
            ax.set_yticklabels([])
        # (4) faixa de alarmes por janela
        axb = axs[3, j]; sombra(axb)
        strip(axb, jan, [("comb", "Regra final"), ("infra", "Infraestrutura")])
        if not esq:
            axb.set_yticklabels([])
        axb.set_xlim(0, DUR); axb.set_xlabel("Tempo (s)"); axb.set_xticks(range(0, DUR + 1, 120))
    leg = [Line2D([0], [0], color="#e8743b", lw=1.4, label="CPU por instância"),
           Line2D([0], [0], color="#555", ls="--", lw=1.1, label="Nº de instâncias"),
           Line2D([0], [0], color="#2a78d6", lw=1.3, label="Carga total X"),
           Line2D([0], [0], color="#555", lw=1, label="Média da referência"),
           Line2D([0], [0], color="#c0392b", ls="--", lw=1.1, label="Limiar μ+3σ"),
           Line2D([0], [0], color="#7a3fd6", ls="--", lw=1.1, label="Limiar 1,8× a média")]
    fig.subplots_adjust(bottom=0.10)
    fig.legend(handles=leg, loc="lower center", ncol=3, frameon=False, fontsize=8.5,
               bbox_to_anchor=(0.5, -0.005))
    salvar(fig, "fig_d_caso_320_25_rep2_vs_rep4")
    for rep in (2, 4):
        m, r, mu, jan, xi, te, xmu, thr = dados[rep]
        print(f"  rep.{rep}: X_ref média={xmu:.1f} μ+3σ={thr:.1f} | "
              f"RTT_ref média={mu:.1f} ms  1,8×={1.8*mu:.1f} ms")


if __name__ == "__main__":
    fig_a(); fig_b(); fig_c(); fig_d()
    print("Figuras em", OUT)
