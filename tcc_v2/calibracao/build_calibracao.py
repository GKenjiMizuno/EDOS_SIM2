"""build_calibracao.py — verificacao e recalibracao da "Tabela de calibracao dos
metodos do detector estatistico" (Tab. 4.1 da monografia), 100%% offline.

NAO altera EntCusumZV3.py, nem os dados originais, nem os .tex da monografia.
Le apenas janelas ja extraidas da bateria de calibracao (deteccao_pos_lb) e o
perrun_v2.csv da bateria multi-endpoint (tcc_v2). Se um numero divergir do texto
da monografia, o script REPORTA a divergencia; nao "corrige" para bater.

Populacoes (identicas ao script de calibracao original, auditoria/calibracao_
regra_final.py e aos arquivos T18b/T20b):
  NEG   = sem ataque, WU_normal=10, carga normal <=640 rps, sem captura
  POS   = com ataque, intervalo de ataque [20,160) s (atk_ini~20, atk_fim~160),
          sem captura, GIL excluido
  POS_D = POS que escalaram durante o ataque (escalou_no_ataque / SCALE_UP)
Divisao: reps IMPARES = selecao (escolha de parametro); reps PARES = AVALIACAO.
A tabela da monografia usa a metade de AVALIACAO (reps pares).

Janela: 20 s, passo 10 s. Janelas de ataque desta bateria = t0 in {20..140}
(janela [t0,t0+20) totalmente dentro de [20,160)). OBS: o recorte [300,600) s
citado na tarefa e o da bateria MULTI-ENDPOINT (ataque 300-600 s); nesta bateria
de calibracao o ataque ocorre em [20,160) s, entao o recorte equivalente e esse.

Saidas (tcc_v2/calibracao/): calibracao_execucoes.csv, calibracao_janelas.csv,
tabela_calibracao_execucoes.tex, tabela_calibracao_janelas.tex, fp_metodos_tcc_v2.csv
"""
import os
import numpy as np
import pandas as pd

D = "experiment_results/deteccao_pos_lb"
OUT = os.path.join(D, "resultados")
DEST = "tcc_v2/calibracao"
os.makedirs(DEST, exist_ok=True)
POS_T0 = list(range(20, 141, 10))            # 20,30,...,140  -> [20,160)
RATIO, ZFRAC, H1000 = 1.8, 0.019, 1000.0

# ---------------------------------------------------------------- carga
t = pd.read_csv(os.path.join(OUT, "execucoes_avaliadas.csv"))
w = pd.read_csv(os.path.join(D, "windows.csv.gz"))
z = pd.read_csv(os.path.join(OUT, "T20_janelas_z_entropia.csv.gz"))

gil = t.gil.fillna(False).astype(bool) if "gil" in t else pd.Series(False, index=t.index)
ok_int = (t.atk_ini.sub(20).abs() < 1) & (t.atk_fim.sub(160).abs() < 2)
cap = t.captura.astype(bool)
t["POS"] = t.ataque & ~gil & ok_int & ~cap
t["POS_D"] = t.POS & t.escalou_no_ataque.astype(bool)
t["NEG"] = ~t.ataque & (t.normal_nom <= 640) & (t.normal_wu == 10) & ~cap
t = t[t.POS | t.NEG].copy()

# janelas avaliadas no recorte de ataque, so execucoes do universo
w = w[w.avaliada.astype(bool) & w.t0.isin(POS_T0)]
j = w.merge(z[["run_id", "t0", "fz_15", "js_10"]], on=["run_id", "t0"], how="inner")
j = j[j.run_id.isin(t.run_id)].copy()

# ---- flags por janela (mesmos parametros do detector) ----
j["f_ent"] = j.dH > 0.2
j["f_zclass"] = j.max_z > 30.0           # Z CLASSICO = limiar absoluto 30 (T18b)
j["f_zrob"] = j.fz_15 > ZFRAC            # Z robusto k=15, fracao>1,9%
j["f_js"] = j.js_10 > 0.078
j["f_cusum5"] = j.cusum_sd > 5.0
j["f_cusum1000"] = j.cusum_sd > H1000
j["f_r13"] = j.ratio > 1.3
j["f_r15"] = j.ratio > 1.5
j["f_r18"] = j.ratio > RATIO
j["f_r35"] = j.ratio > 3.5
j["f_regra"] = j.f_r18 & (j.f_zrob | j.f_cusum1000)

METODOS = [
    ("Entropia ($\\Delta$H > 0,2)", "f_ent"),
    ("Z-score cl\\'assico ($z$ > 30)", "f_zclass"),
    ("Z-score robusto ($z$ > 15 em 1,9\\%)", "f_zrob"),
    ("Jensen-Shannon (> 0,078)", "f_js"),
    ("CUSUM (5$\\sigma$)", "f_cusum5"),
    ("CUSUM (1000$\\sigma$)", "f_cusum1000"),
    ("Filtro de magnitude (1,3$\\times$)", "f_r13"),
    ("Filtro de magnitude (1,5$\\times$)", "f_r15"),
    ("Filtro de magnitude (1,8$\\times$)", "f_r18"),
    ("Filtro de magnitude (3,5$\\times$)", "f_r35"),
    ("Regra final (1,8$\\times$ E (Z rob. OU CUSUM))", "f_regra"),
]
# rotulo "texto" (monografia) para reportar divergencias
MONO = {
    "f_ent": (8.5, 40.4, 75.7), "f_zclass": (13.5, 45.6, 62.6),
    "f_zrob": (0.7, 99.4, 100.0), "f_js": (2.1, 71.0, 100.0),
    "f_cusum5": (74.5, 100.0, 100.0), "f_cusum1000": (5.0, 95.7, 100.0),
    "f_r13": (np.nan, np.nan, np.nan),
    "f_r15": (5.7, 95.7, 100.0), "f_r18": (4.3, 91.1, 100.0),
    "f_r35": (2.1, 75.2, 100.0), "f_regra": (4.3, 91.1, 100.0),
}

# ================================================================ TAREFA 2 e 3
# ---- tabela POR EXECUCAO (alarme = >=1 janela), avaliacao (pares) e todas ----
def por_execucao(reps_mask, idx):
    sub = t[reps_mask].set_index("run_id")
    rows = []
    for nome, col in METODOS:
        det = j.groupby("run_id")[col].any().reindex(sub.index).fillna(False)
        r = {"metodo": nome}
        for pop in ("NEG", "POS", "POS_D"):
            m = sub[pop]
            n = int(m.sum()); k = int(det[m].sum())
            r[f"{pop}_pct"] = round(100 * k / n, 2) if n else np.nan
            r[f"{pop}_k"] = k
            r[f"{pop}_n"] = n
        rows.append(r)
    return pd.DataFrame(rows)

ex_aval = por_execucao(t.rep % 2 == 0, "aval")   # AVALIACAO (monografia)
ex_todas = por_execucao(t.index == t.index, "todas")

# monta CSV por execucao: colunas da monografia (aval) + divergencia + todas
exc = ex_aval.rename(columns={
    "NEG_pct": "FP_pct", "NEG_k": "FP_k", "NEG_n": "FP_n",
    "POS_pct": "Det_pct", "POS_k": "Det_k", "POS_n": "Det_n",
    "POS_D_pct": "DetDano_pct", "POS_D_k": "DetDano_k", "POS_D_n": "DetDano_n"}).copy()
exc["FP_texto"] = [MONO[c][0] for _, c in METODOS]
exc["Det_texto"] = [MONO[c][1] for _, c in METODOS]
exc["DetDano_texto"] = [MONO[c][2] for _, c in METODOS]
exc["FP_pct_todas_reps"] = ex_todas.NEG_pct.values
exc["Det_pct_todas_reps"] = ex_todas.POS_pct.values
exc["DetDano_pct_todas_reps"] = ex_todas.POS_D_pct.values
exc["divergencia_abs_max"] = exc.apply(
    lambda r: round(max(abs(r.FP_pct - r.FP_texto), abs(r.Det_pct - r.Det_texto),
                        abs(r.DetDano_pct - r.DetDano_texto)), 2), axis=1)
exc.to_csv(os.path.join(DEST, "calibracao_execucoes.csv"), index=False)

# ================================================================ TAREFA 4
# ---- tabela POR JANELA (unidade = janela), avaliacao (pares) ----
jpar = j[j.run_id.isin(t[(t.rep % 2 == 0)].run_id)]
# rotulo de cada janela: ataque (se run POS) ou negativa (run NEG)
pos_ids = set(t[t.POS & (t.rep % 2 == 0)].run_id)
posd_ids = set(t[t.POS_D & (t.rep % 2 == 0)].run_id)
neg_ids = set(t[t.NEG & (t.rep % 2 == 0)].run_id)
jan_atk = jpar[jpar.run_id.isin(pos_ids)]
jan_atk_d = jpar[jpar.run_id.isin(posd_ids)]
jan_neg = jpar[jpar.run_id.isin(neg_ids)]

rows = []
for nome, col in METODOS:
    r = {"metodo": nome,
         "FP_jan_pct": round(100 * jan_neg[col].mean(), 2),
         "FP_jan_k": int(jan_neg[col].sum()), "FP_jan_n": len(jan_neg),
         "Det_jan_pct": round(100 * jan_atk[col].mean(), 2),
         "Det_jan_k": int(jan_atk[col].sum()), "Det_jan_n": len(jan_atk),
         "DetDano_jan_pct": round(100 * jan_atk_d[col].mean(), 2),
         "DetDano_jan_k": int(jan_atk_d[col].sum()), "DetDano_jan_n": len(jan_atk_d)}
    rows.append(r)
jan = pd.DataFrame(rows)
jan.to_csv(os.path.join(DEST, "calibracao_janelas.csv"), index=False)

# ================================================================ .tex
def virg(x, d=1):
    return "--" if (x is None or (isinstance(x, float) and np.isnan(x))) else (f"{x:.{d}f}").replace(".", ",")

def tex_exec():
    L = ["% Tabela de calibracao POR EXECUCAO (reproducao da Tab. 4.1).",
         "% Gerado por tcc_v2/calibracao/build_calibracao.py. NAO editar a mao.",
         "\\begin{table}[htbp]\\centering\\small",
         "\\caption{Calibra\\c{c}\\~ao dos m\\'etodos do detector estat\\'istico --- por execu\\c{c}\\~ao "
         "(metade de avalia\\c{c}\\~ao, reps pares). FP sobre $N_{\\mathrm{NEG}}$ execu\\c{c}\\~oes sem "
         "ataque; Detec\\c{c}\\~ao sobre $N_{\\mathrm{POS}}$ com ataque; Com escalonamento sobre "
         "$N_{\\mathrm{POS\\_D}}$ (ataque que provocou \\textit{scale-up}).}",
         "\\begin{tabular}{lrrr}", "\\hline",
         f"M\\'etodo & FP (\\%) & Detec\\c{{c}}\\~ao (\\%) & Com escal. (\\%) \\\\",
         f" & $N{{=}}{int(exc.FP_n[0])}$ & $N{{=}}{int(exc.Det_n[0])}$ & $N{{=}}{int(exc.DetDano_n[0])}$ \\\\",
         "\\hline"]
    for _, r in exc.iterrows():
        L.append(f"{r.metodo} & {virg(r.FP_pct)} & {virg(r.Det_pct)} & {virg(r.DetDano_pct)} \\\\")
    L += ["\\hline", "\\end{tabular}", "\\end{table}"]
    return "\n".join(L)

def tex_jan():
    L = ["% Tabela de calibracao POR JANELA (criterio de avaliacao do TCC).",
         "% Gerado por tcc_v2/calibracao/build_calibracao.py. NAO editar a mao.",
         "\\begin{table}[htbp]\\centering\\small",
         "\\caption{Calibra\\c{c}\\~ao dos m\\'etodos --- por janela de 20\\,s (passo 10\\,s), metade "
         "de avalia\\c{c}\\~ao. FP = \\%% de janelas com alarme nas execu\\c{c}\\~oes sem ataque; "
         "Detec\\c{c}\\~ao = \\%% de janelas de ataque ($t_0\\in[20,140]$\\,s) com alarme.}",
         "\\begin{tabular}{lrrr}", "\\hline",
         f"M\\'etodo & FP jan. (\\%) & Detec\\c{{c}}\\~ao jan. (\\%) & Com escal. jan. (\\%) \\\\",
         f" & $N{{=}}{int(jan.FP_jan_n[0])}$ & $N{{=}}{int(jan.Det_jan_n[0])}$ & $N{{=}}{int(jan.DetDano_jan_n[0])}$ \\\\",
         "\\hline"]
    for _, r in jan.iterrows():
        L.append(f"{r.metodo} & {virg(r.FP_jan_pct)} & {virg(r.Det_jan_pct)} & {virg(r.DetDano_jan_pct)} \\\\")
    L += ["\\hline", "\\end{tabular}", "\\end{table}"]
    return "\n".join(L)

open(os.path.join(DEST, "tabela_calibracao_execucoes.tex"), "w").write(tex_exec())
open(os.path.join(DEST, "tabela_calibracao_janelas.tex"), "w").write(tex_jan())

# ================================================================ TAREFA 5 (item g)
O = pd.read_csv("tcc_v2/perrun_v2.csv")
noatk = O[O.pct == 0].copy()
MET5 = [("filtro_1.8x", "gate18_pct_rc"), ("z_robusto", "z_pct_rc"),
        ("cusum_1000s", "cusum_pct_rc"), ("jensen_shannon", "jsd_pct_rc"),
        ("regra_final", "comb_pct_rc"), ("infra", "infra_pct_rc")]
rows = []
for rps in sorted(noatk.rps.unique()):
    c = noatk[noatk.rps == rps]
    r = {"rps": int(rps), "n_reps": len(c)}
    for nome, col in MET5:
        r[f"{nome}_mediana"] = round(float(c[col].median()), 2)
        r[f"{nome}_max"] = round(float(c[col].max()), 2)
    rows.append(r)
fp5 = pd.DataFrame(rows)
fp5.to_csv(os.path.join(DEST, "fp_metodos_tcc_v2.csv"), index=False)

# ================================================================ relatorio no console
pd.set_option("display.width", 240)
print("######## TAREFA 2/3 — POR EXECUCAO (avaliacao=reps pares) ########")
print(f"Denominadores avaliacao: NEG={int(exc.FP_n[0])}  POS={int(exc.Det_n[0])}  POS_D={int(exc.DetDano_n[0])}")
print(exc[["metodo", "FP_pct", "FP_texto", "Det_pct", "Det_texto",
           "DetDano_pct", "DetDano_texto", "divergencia_abs_max"]].to_string(index=False))
print("\n-- todas as reps (para comparar com 'so avaliacao') --")
print(exc[["metodo", "FP_pct", "FP_pct_todas_reps", "Det_pct", "Det_pct_todas_reps"]].to_string(index=False))

print("\n######## TAREFA 4 — POR JANELA (avaliacao) ########")
print(f"N janelas: FP(NEG)={int(jan.FP_jan_n[0])}  ATAQUE={int(jan.Det_jan_n[0])}  ATAQUE_D={int(jan.DetDano_jan_n[0])}")
print(jan[["metodo", "FP_jan_pct", "Det_jan_pct", "DetDano_jan_pct"]].to_string(index=False))

print("\n######## TAREFA 5 (item g) — FP por janela, multi-endpoint tcc_v2 ########")
print(fp5.to_string(index=False))

print("\nArquivos gravados em", DEST + "/ :")
for f in ["calibracao_execucoes.csv", "calibracao_janelas.csv",
          "tabela_calibracao_execucoes.tex", "tabela_calibracao_janelas.tex",
          "fp_metodos_tcc_v2.csv"]:
    print("  -", f)
