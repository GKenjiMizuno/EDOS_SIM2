"""build_custo.py — Fase 1 (E2): análise dos dois modelos de custo (alocação x
consumo) sobre as 120 execuções, 100%% offline.

REUTILIZA por import:
  - cost_calculator.calcular_custos  (novo modelo de custo; inst_s, core_h, mem_gib_h)
  - build_core (bc): janelas_ataque, infra_flags, edison_flags, A0/A1/BI/BF/DUR + mep
  - plot_multi_endpoint_iso2 (mep): carrega, suf_de, detectores
  - tcc_v2/perrun_v2.csv (colunas de detecção *_rc, 29 janelas [300,600))
  - tcc_v2/fase0/fase0_perrun_custo.csv e fase0_ruido.csv (conferência)
Obs.: calc_fase0.py executa tudo no corpo do módulo (reescreveria os CSV da fase0
ao ser importado); por isso reaproveitamos seus RESULTADOS (fase0_*.csv) e as mesmas
fórmulas via cost_calculator/build_core, sem reexecutá-lo. mi()/cv() são idênticos
aos de calc_fase0.py.

Saídas em tcc_v2/fase1/. Não altera nada existente.
"""
import os, sys
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
from matplotlib.lines import Line2D

sys.path.insert(0, os.path.abspath("."))
sys.path.insert(0, os.path.abspath("tcc_v2"))
import cost_calculator as cc
import build_core as bc
import plot_multi_endpoint_iso2 as mep

A0, A1, BI, BF, DUR = bc.A0, bc.A1, bc.BI, bc.BF, bc.DUR
D = mep.D
OUT = "tcc_v2/fase1"
RPS_ATK = [160, 240, 320]
RPS_ALL = [120, 160, 200, 240, 280, 320]
INTENS = [1, 5, 10, 15, 20, 25]
REPS = [1, 2, 3, 4, 5]
O = pd.read_csv("tcc_v2/perrun_v2.csv")


def mi(s):
    s = pd.Series(s).dropna().values
    if len(s) == 0:
        return (np.nan, np.nan, np.nan)
    return (float(np.median(s)), float(np.percentile(s, 25)), float(np.percentile(s, 75)))


def cv(s):
    s = pd.Series(s).dropna().values
    if len(s) < 2 or np.mean(s) == 0:
        return np.nan
    return 100.0 * float(np.std(s, ddof=1)) / abs(float(np.mean(s)))   # amostral (ddof=1), Allen (1990) Eq. 7.55


# -------- formatação LaTeX (vírgula decimal, negativo como $-$) --------
def vg(x, d=0):
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return "--"
    s = f"{x:.{d}f}".replace(".", ",")
    if s.startswith("-"):
        s = "$-$" + s[1:]
    return s


def cel_iqr(med, q1, q3, d=0):
    return f"{vg(med,d)} ({vg(q1,d)}--{vg(q3,d)})"


# ============================================================ 1) custos por execução
linhas = []
for rps in RPS_ATK:
    for pct in INTENS:
        for rep in REPS:
            path = f"{D}/metrics_{mep.suf_de(rps, pct, rep)}.csv"
            c = cc.calcular_custos(path, t0=A0, t1=A1)
            linhas.append(dict(rps=rps, pct=pct, rep=rep, inst_s=c["inst_s"], vcpu_h=c["aloc_vcpu_h"],
                               gib_h=c["aloc_gib_h"], core_h=c["cons_core_h"], mem_gib_h=c["cons_mem_gib_h"]))
for rps in RPS_ALL:
    for rep in REPS:
        path = f"{D}/metrics_{mep.suf_de(rps, 0, rep)}.csv"
        c = cc.calcular_custos(path, t0=A0, t1=A1)
        linhas.append(dict(rps=rps, pct=0, rep=rep, inst_s=c["inst_s"], vcpu_h=c["aloc_vcpu_h"],
                           gib_h=c["aloc_gib_h"], core_h=c["cons_core_h"], mem_gib_h=c["cons_mem_gib_h"]))
C = pd.DataFrame(linhas)

# ΔC relativo vs mediana das execuções só-normais da mesma carga
refm = C[C.pct == 0].groupby("rps")[["inst_s", "core_h", "mem_gib_h"]].median()
for col, dc in [("inst_s", "dC_aloc"), ("core_h", "dC_cpu"), ("mem_gib_h", "dC_mem")]:
    base = C.rps.map(refm[col])
    C[dc] = 100.0 * (C[col] - base) / base

# limiar "com custo" = ruído de cada carga (max |ΔC| entre normais da carga)
LIM = {}
for rps in RPS_ATK:
    n = C[(C.pct == 0) & (C.rps == rps)]
    LIM[rps] = dict(aloc=float(n.dC_aloc.abs().max()), cpu=float(n.dC_cpu.abs().max()),
                    mem=float(n.dC_mem.abs().max()))

# grupos das 90 com ataque (limiar por carga)
def classifica(row, La, Lc):
    if row.dC_aloc > La:
        return "a_aloc"
    if row.dC_cpu > Lc:
        return "b_consumo"
    return "c_sem"

C["grupo"] = ""
atk_mask = C.pct > 0
C.loc[atk_mask, "grupo"] = C[atk_mask].apply(
    lambda r: classifica(r, LIM[r.rps]["aloc"], LIM[r.rps]["cpu"]), axis=1)
C.loc[~atk_mask, "grupo"] = "normal"

# merge perrun_v2 + grava perrun_custo.csv
F = C.merge(O, on=["rps", "pct", "rep"], how="left", suffixes=("", "_pr"))
F.to_csv(f"{OUT}/perrun_custo.csv", index=False)

# conferência vs fase0
f0 = pd.read_csv("tcc_v2/fase0/fase0_perrun_custo.csv")
chk = C.merge(f0[["rps", "pct", "rep", "inst_s", "cpu_core_s", "mem_GB_s"]], on=["rps", "pct", "rep"],
              suffixes=("", "_f0"))
dif_inst = (chk.inst_s - chk.inst_s_f0).abs().max()
dif_core = (chk.core_h * 3600 - chk.cpu_core_s).abs().max()
dif_mem = (chk.mem_gib_h * 3600 - chk.mem_GB_s).abs().max()

ATK = F[F.pct > 0].copy()

print("===== LIMIARES de ruído por carga (|ΔC| máx entre normais) =====")
for rps in RPS_ATK:
    print(f"  {rps}: aloc={LIM[rps]['aloc']:.2f}%  cpu={LIM[rps]['cpu']:.2f}%  mem={LIM[rps]['mem']:.2f}%")
print(f"conferência vs fase0: max|dif| inst_s={dif_inst:.2e} core_h*3600={dif_core:.2e} mem_gib_h*3600={dif_mem:.2e}")
print("\ngrupos (ruído por carga):", ATK.grupo.value_counts().to_dict())


# ============================================================ 2) tab_sintese_v3.tex
# ΔC_CPU (mediana, inteiro) por (carga, intensidade)
dccpu = {}
for rps in RPS_ATK:
    for pct in INTENS:
        v = ATK[(ATK.rps == rps) & (ATK.pct == pct)].dC_cpu
        dccpu[(rps, pct)] = mi(v)[0]

REF_SINT = ("/mnt/c/Users/bibie/OneDrive/Área de Trabalho/TCC_LATEX/"
            "TCC___Gabriel_Mizuno___202006386/img/tabelas/tab_sintese.tex")
with open(REF_SINT, encoding="utf-8") as f:
    ref_lines = f.read().split("\n")

out_lines, carga_atual = [], None
for ln in ref_lines:
    s = ln.strip()
    if s.startswith("\\setlength{\\tabcolsep}"):
        out_lines.append("\t\\setlength{\\tabcolsep}{3pt}")
        continue
    if s.startswith("\\begin{tabular}"):
        out_lines.append("\t\\begin{tabular}{rrcccrcrrrr}")   # insere 1 'c' após a 4a coluna
        continue
    if "\\textbf{$\\Delta C$ (\\%)}" in ln:
        ln = ln.replace("\\textbf{$\\Delta C$ (\\%)}",
                        "\\textbf{$\\Delta C_{aloc}$ (\\%)} & \\textbf{$\\Delta C_{CPU}$ (\\%)}")
        out_lines.append(ln)
        continue
    if " & " in ln and ln.rstrip().endswith("\\\\"):
        indent = ln[:len(ln) - len(ln.lstrip())]
        body = ln.strip()[:-2].strip()            # sem o \\
        cells = [c.strip() for c in body.split("&")]
        carga = cells[0] if cells[0] else carga_atual
        carga_atual = carga
        try:
            pct = int(cells[1])
        except ValueError:
            pct = None
        novo = "--" if (pct in (0, None)) else vg(dccpu.get((int(carga), pct)), 0)
        cells = cells[:4] + [novo] + cells[4:]
        out_lines.append(indent + " & ".join(cells) + " \\\\")
        continue
    out_lines.append(ln)
with open(f"{OUT}/tab_sintese_v3.tex", "w", encoding="utf-8") as f:
    f.write("\n".join(out_lines))

# confere ΔC_aloc reconstruído vs o da tabela de referência (coluna 4)
dcaloc_ref = {}
carga_atual = None
for ln in ref_lines:
    s = ln.strip()
    if " & " in ln and ln.rstrip().endswith("\\\\") and "textbf" not in ln:
        cells = [c.strip() for c in ln.strip()[:-2].split("&")]
        carga = cells[0] if cells[0] else carga_atual
        carga_atual = carga
        try:
            pct = int(cells[1])
        except ValueError:
            continue
        dcaloc_ref[(int(carga), pct)] = cells[3]
div_sint = []
for rps in RPS_ATK:
    for pct in INTENS:
        meu = vg(mi(ATK[(ATK.rps == rps) & (ATK.pct == pct)].dC_aloc)[0], 0)
        ref = dcaloc_ref.get((rps, pct))
        if meu != ref:
            div_sint.append((rps, pct, "meu", meu, "ref", ref))


# ============================================================ helpers detecção por grupo
DET = [("z_pct_rc", "Z"), ("comb_pct_rc", "Final"), ("infra_pct_rc", "Infra"), ("edison_pct", "EDiSON")]

def med_grupo(df):
    d = {}
    for col, k in DET:
        d[k] = mi(df[col])
    return d


# ============================================================ 3) tab_recorte_custo_v3.tex
GRUPOS = [("Com custo de alocação", ATK[ATK.grupo == "a_aloc"]),
          ("Só com custo de consumo", ATK[ATK.grupo == "b_consumo"]),
          ("Sem custo", ATK[ATK.grupo == "c_sem"]),
          ("Todas com ataque", ATK)]
L = [r"\begin{table}[H]", "\t\\centering",
     "\t\\caption{Taxa de detecção por grupo de custo.}", "\t\\label{tab:recorte_custo}",
     "\t\\footnotesize", "\t\\setlength{\\tabcolsep}{4pt}", "\t\\begin{tabular}{lccccc}", "\t\t\\hline",
     "\t\t& & \\multicolumn{4}{c}{\\textbf{Janelas de ataque com alarme (\\%)}} \\\\",
     "\t\t\\cline{3-6}",
     "\t\t\\textbf{Execuções} & \\textbf{Qtd.} & \\textbf{\\textit{Z-score} robusto} & "
     "\\textbf{Regra final} & \\textbf{Infraestrutura} & \\textbf{EDiSON} \\\\", "\t\t\\hline"]
for nome, g in GRUPOS:
    if nome == "Todas com ataque":
        L.append("\t\t\\hline")
    d = med_grupo(g)
    L.append("\t\t" + " & ".join([nome, str(len(g)),
             cel_iqr(*d["Z"]), cel_iqr(*d["Final"]), cel_iqr(*d["Infra"]), cel_iqr(*d["EDiSON"])]) + " \\\\")
L += ["\t\t\\hline", "\t\\end{tabular}", "", "\t\\vspace{2pt}",
      "\t{\\footnotesize Valores: mediana (primeiro quartil--terceiro quartil) entre as execuções de cada grupo.}",
      r"\end{table}"]
with open(f"{OUT}/tab_recorte_custo_v3.tex", "w", encoding="utf-8") as f:
    f.write("\n".join(L))


# ============================================================ 4) tab_sensibilidade.tex
def grupos_por_limiar(La_func, Lc_func):
    g = ATK.apply(lambda r: classifica(r, La_func(r.rps), Lc_func(r.rps)), axis=1)
    return g

LIMS = [("0\\%", lambda rps: 0.0, lambda rps: 0.0),
        ("5\\%", lambda rps: 5.0, lambda rps: 5.0),
        ("Ruído", lambda rps: LIM[rps]["aloc"], lambda rps: LIM[rps]["cpu"]),
        ("20\\%", lambda rps: 20.0, lambda rps: 20.0)]
Ls = [r"\begin{table}[H]", "\t\\centering",
      "\t\\caption{Sensibilidade dos grupos de custo ao limiar.}", "\t\\label{tab:sensibilidade_custo}",
      "\t\\footnotesize", "\t\\setlength{\\tabcolsep}{4pt}", "\t\\begin{tabular}{lrrrrrrr}", "\t\t\\hline",
      "\t\t& \\multicolumn{3}{c}{\\textbf{Qtd. execuções}} & \\multicolumn{2}{c}{\\textbf{Grupo (a)}} & "
      "\\multicolumn{2}{c}{\\textbf{Grupo (b)}} \\\\",
      "\t\t\\cline{2-4} \\cline{5-6} \\cline{7-8}",
      "\t\t\\textbf{Limiar} & \\textbf{(a)} & \\textbf{(b)} & \\textbf{(c)} & "
      "\\textbf{Infra.} & \\textbf{Final} & \\textbf{Infra.} & \\textbf{Final} \\\\", "\t\t\\hline"]
sens_rows = []
for nome, La, Lc in LIMS:
    g = grupos_por_limiar(La, Lc)
    a = ATK[g == "a_aloc"]; b = ATK[g == "b_consumo"]; c = ATK[g == "c_sem"]
    ia, fa = mi(a.infra_pct_rc)[0], mi(a.comb_pct_rc)[0]
    ib, fb = mi(b.infra_pct_rc)[0], mi(b.comb_pct_rc)[0]
    Ls.append("\t\t" + " & ".join([nome, str(len(a)), str(len(b)), str(len(c)),
              vg(ia), vg(fa), vg(ib), vg(fb)]) + " \\\\")
    sens_rows.append((nome, len(a), len(b), len(c), ia, fa, ib, fb))
Ls += ["\t\t\\hline", "\t\\end{tabular}", r"\end{table}"]
with open(f"{OUT}/tab_sensibilidade.tex", "w", encoding="utf-8") as f:
    f.write("\n".join(Ls))


# ============================================================ 5) tab_alarmes_fora.tex
# (i) sem ataque [300,600): colunas *_rc já em perrun_v2 (30 execuções normais)
# (ii) pós-ataque [600,780): recomputo detectores + gate18 nas 90 com ataque
def post_stats(m, r, msj):
    mu, sd, jan = msj
    sel = jan[(jan.fim - 20 >= A1) & (jan.fim <= DUR)]
    n = len(sel)
    if n == 0:
        return None
    inf, _, _, _ = bc.infra_flags(m, sel)
    edi = bc.edison_flags(m, r, sel)
    te = m.elapsed_time_s.values; ni = m.num_instances.values
    pos = (te >= A1) & (te < DUR)
    return dict(z=100 * sel.z.mean(), gate18=100 * (sel.media.values > mep.RAZAO * mu).mean(),
                comb=100 * sel.comb.mean(), infra=100 * inf.mean(), edison=100 * edi.mean(),
                inst=float(ni[pos].mean()) if pos.any() else np.nan)

post = []
for rps in RPS_ATK:
    for pct in INTENS:
        for rep in REPS:
            m, r = mep.carrega(mep.suf_de(rps, pct, rep))
            d = post_stats(m, r, mep.detectores(r))
            if d:
                post.append(dict(rps=rps, **d))
P = pd.DataFrame(post)

def mm(s):   # "mediana (máximo)" inteiro
    s = pd.Series(s).dropna().values
    return f"{vg(np.median(s),0)} ({vg(np.max(s),0)})"

La = [r"\begin{table}[H]", "\t\\centering",
      "\t\\caption{Alarmes fora do período de ataque.}", "\t\\label{tab:alarmes_fora}",
      "\t\\footnotesize", "\t\\setlength{\\tabcolsep}{4pt}", "\t\\begin{tabular}{rcccccc}", "\t\t\\hline",
      "\t\t\\textbf{Carga} & \\textbf{Z rob.} & \\textbf{Filtro 1,8$\\times$} & \\textbf{Final} & "
      "\\textbf{Infra.} & \\textbf{EDiSON} & \\textbf{Inst.} \\\\", "\t\t\\hline",
      "\t\t\\multicolumn{7}{l}{\\textit{(i) Sem ataque, janelas em [300, 600) s}} \\\\"]
for rps in RPS_ALL:
    c = O[(O.pct == 0) & (O.rps == rps)]
    La.append("\t\t" + " & ".join([str(rps), mm(c.z_pct_rc), mm(c.gate18_pct_rc), mm(c.comb_pct_rc),
              mm(c.infra_pct_rc), mm(c.edison_pct), "--"]) + " \\\\")
La.append("\t\t\\hline")
La.append("\t\t\\multicolumn{7}{l}{\\textit{(ii) Pós-ataque, janelas em [600, 780) s}} \\\\")
for rps in RPS_ATK:
    c = P[P.rps == rps]
    La.append("\t\t" + " & ".join([str(rps), mm(c.z), mm(c.gate18), mm(c.comb),
              mm(c.infra), mm(c.edison), vg(c.inst.mean(), 2)]) + " \\\\")
La += ["\t\t\\hline", "\t\\end{tabular}", "", "\t\\vspace{2pt}",
       "\t{\\footnotesize Valores: mediana (máximo) da \\% de janelas com alarme por carga. "
       "Inst.: número médio de instâncias em [600, 780) s.}", r"\end{table}"]
with open(f"{OUT}/tab_alarmes_fora.tex", "w", encoding="utf-8") as f:
    f.write("\n".join(La))


# ============================================================ 6) tab_reprodutibilidade_v3.tex
GRAND = [("rps_normal_real", "normal"), ("rps_ataque_real", "ataque"), ("cpu_base_media", "cpu"),
         ("inst_s", "aloc"), ("core_h", "cpu_cons"), ("rtt_ratio_media_normal", "rtt")]
cvtab = {}
for rps in RPS_ATK:
    for key, nm in GRAND:
        vals = []
        for pct in [0] + INTENS:          # inclui o cenário só-normal (0%) da carga
            sub = F[(F.rps == rps) & (F.pct == pct)][key]
            v = cv(sub)
            if not np.isnan(v):
                vals.append(v)
        cvtab[(rps, nm)] = (min(vals), max(vals)) if vals else (np.nan, np.nan)

def rng(rps, nm):
    lo, hi = cvtab[(rps, nm)]
    return f"{vg(lo,1)}--{vg(hi,1)}"

Lr = [r"\begin{table}[H]", "\t\\centering",
      "\t\\caption{Coeficiente de variação entre as repetições, em porcentagem.}",
      "\t\\label{tab:reprodutibilidade}", "\t\\footnotesize", "\t\\setlength{\\tabcolsep}{4pt}",
      "\t\\begin{tabular}{rcccccc}", "\t\t\\hline",
      "\t\t\\textbf{Carga} & \\textbf{Taxa normal} & \\textbf{Taxa do ataque} & \\textbf{CPU na ref.} & "
      "\\textbf{Alocação} & \\textbf{Consumo de CPU} & \\textbf{Razão RTT} \\\\", "\t\t\\hline"]
for rps in RPS_ATK:
    Lr.append("\t\t" + " & ".join([str(rps), rng(rps, "normal"), rng(rps, "ataque"), rng(rps, "cpu"),
              rng(rps, "aloc"), rng(rps, "cpu_cons"), rng(rps, "rtt")]) + " \\\\")
Lr += ["\t\t\\hline", "\t\\end{tabular}", r"\end{table}"]
with open(f"{OUT}/tab_reprodutibilidade_v3.tex", "w", encoding="utf-8") as f:
    f.write("\n".join(Lr))


# ============================================================ 7) fig_b_efeito_ataque_v3.png
plt.rcParams.update({"font.size": 9.5, "font.family": "DejaVu Sans", "axes.titlesize": 9.5,
                     "axes.labelsize": 9.5, "legend.fontsize": 8.5, "xtick.labelsize": 9, "ytick.labelsize": 9})
VIRG = FuncFormatter(lambda v, _: (f"{v:g}").replace(".", ","))
INT = np.array(INTENS)
Ccor = {160: "#2a78d6", 240: "#c0392b", 320: "#7a3fd6"}
OFF = {160: -0.4, 240: 0.0, 320: 0.4}

def serie(col, rps):
    im = [mi(ATK[(ATK.rps == rps) & (ATK.pct == p)][col]) for p in INTENS]
    m = np.array([a for a, _, _ in im])
    e = [m - [b for _, b, _ in im], [c for _, _, c in im] - m]
    return m, e

fig, axs = plt.subplots(1, 3, figsize=(7.0, 2.8))
for rps in RPS_ATK:
    m, e = serie("inst_ataque_media", rps)
    axs[0].errorbar(INT + OFF[rps], m, yerr=e, fmt="o-", color=Ccor[rps], ms=3, capsize=2, lw=1.2, label=f"{rps} RPS")
    m, e = serie("dC_aloc", rps)
    axs[1].errorbar(INT + OFF[rps], m, yerr=e, fmt="o-", color=Ccor[rps], ms=3, capsize=2, lw=1.2)
    m, e = serie("dC_cpu", rps)
    axs[2].errorbar(INT + OFF[rps], m, yerr=e, fmt="o-", color=Ccor[rps], ms=3, capsize=2, lw=1.2)
axs[0].set_ylabel("Instâncias"); axs[0].set_title("(a) Instâncias")
axs[0].axhline(4, color="#555", ls=":", lw=.8)
axs[1].set_ylabel("Aumento (%)"); axs[1].set_title("(b) Custo de alocação")
axs[1].axhline(0, color="#999", ls=":", lw=.8)
axs[2].set_ylabel("Aumento (%)"); axs[2].set_title("(c) Consumo de CPU")
axs[2].axhline(0, color="#999", ls=":", lw=.8)
for a in axs:
    a.set_xlabel("Intensidade do ataque (%)"); a.set_xticks(INT); a.grid(alpha=.3)
    a.yaxis.set_major_formatter(VIRG)
fig.legend(loc="lower center", ncol=3, bbox_to_anchor=(0.5, -0.04), frameon=False)
fig.tight_layout(rect=[0, 0.06, 1, 1], w_pad=2.5)
fig.savefig(f"{OUT}/fig_b_efeito_ataque_v3.png", dpi=300, bbox_inches="tight", pad_inches=0.15)
fig.savefig(f"{OUT}/fig_b_efeito_ataque_v3.pdf", bbox_inches="tight", pad_inches=0.15)
plt.close(fig)

# ============================================================ relatório console
print("\n===== item2 tab_sintese: divergências ΔC_aloc vs ref =====")
print("  nenhuma" if not div_sint else div_sint)
print("\n===== item3 recorte (grupos ruído por carga) — medianas =====")
for nome, g in GRUPOS:
    d = med_grupo(g)
    print(f"  {nome:26s} n={len(g):2d} | Z {d['Z'][0]:.0f} Final {d['Final'][0]:.0f} "
          f"Infra {d['Infra'][0]:.0f} EDiSON {d['EDiSON'][0]:.0f}")
print("\n===== item4 sensibilidade =====")
for nome, na, nb, nc, ia, fa, ib, fb in sens_rows:
    print(f"  {nome:7s}: (a)={na} (b)={nb} (c)={nc} | grupoA Infra={ia:.0f} Final={fa:.0f} | grupoB Infra={ib:.0f} Final={fb:.0f}")
print("\n===== item5 (i) sem ataque [300,600) máximos =====")
for rps in RPS_ATK:
    c = O[(O.pct == 0) & (O.rps == rps)]
    print(f"  {rps}: Final máx {c.comb_pct_rc.max():.1f} | filtro máx {c.gate18_pct_rc.max():.1f} "
          f"| infra máx {c.infra_pct_rc.max():.1f} | EDiSON máx {c.edison_pct.max():.1f}")
print("\n===== item5 (ii) pós-ataque [600,780) =====")
for rps in RPS_ATK:
    c = P[P.rps == rps]
    print(f"  {rps}: Z {np.median(c.z):.0f}({c.z.max():.0f}) gate18 {np.median(c.gate18):.0f}({c.gate18.max():.0f}) "
          f"Final {np.median(c.comb):.0f}({c.comb.max():.0f}) Infra {np.median(c.infra):.0f}({c.infra.max():.0f}) "
          f"EDiSON {np.median(c.edison):.0f}({c.edison.max():.0f}) inst {c.inst.mean():.2f}")
print("\nSaídas em", OUT)
