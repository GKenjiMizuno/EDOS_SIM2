"""build_tabelas.py — Tarefas 1, 2, 4 e colunas do EDiSON (5) a partir de
tcc_v2/perrun_v2.csv. Mediana e IQR das 5 reps. Janela de ataque = [300,600),
29 janelas de 20 s/passo 10 s totalmente dentro do intervalo; MESMA regra para
falsos positivos (execucoes 0%). Detector pct = colunas *_rc (regra unica de
janela); iguais ao _perrun nas execucoes COM ataque, diferem so no FP (0%),
onde o _perrun usou [300,780). Saidas: CSV + LaTeX (\\hline, virgula decimal)."""
import numpy as np, pandas as pd

O = pd.read_csv("tcc_v2/perrun_v2.csv")
RPS = [160, 240, 320]
INT = [1, 5, 10, 15, 20, 25]
DET = [("z_pct_rc", "Z"), ("cusum_pct_rc", "CUSUM"), ("jsd_pct_rc", "JS"),
       ("gate18_pct_rc", "filtro1,8x"), ("comb_pct_rc", "regra final"),
       ("infra_pct_rc", "infra"), ("edison_pct", "EDiSON")]


def cen(rps, pct):
    return O[(O.rps == rps) & (O.pct == pct)]


def mi(s):
    s = pd.Series(s).dropna().values
    if len(s) == 0:
        return (np.nan, np.nan, np.nan)
    return (float(np.median(s)), float(np.percentile(s, 25)), float(np.percentile(s, 75)))


def vg(x, d=1):
    return "--" if (x is None or (isinstance(x, float) and np.isnan(x))) else (f"{x:.{d}f}").replace(".", ",")


def cell(s, d=1):
    m, q1, q3 = mi(s)
    return f"{vg(m,d)} ({vg(q1,d)}-{vg(q3,d)})"


# ================= TABELA 1 =================
rows = []
for rps in RPS:
    for pct in [0] + INT:
        c = cen(rps, pct)
        if len(c) == 0:
            continue
        r = dict(rps=rps, pct=pct, n_reps=len(c))
        r["inst_atk_med"], r["inst_atk_q1"], r["inst_atk_q3"] = mi(c.inst_ataque_media)
        if pct == 0:
            r["custo_incr_med"] = 0.0; r["custo_incr_q1"] = 0.0; r["custo_incr_q3"] = 0.0
        else:
            r["custo_incr_med"], r["custo_incr_q1"], r["custo_incr_q3"] = mi(c.custo_incr_pct)
        r["dxinfra_med"], r["dxinfra_q1"], r["dxinfra_q3"] = mi(c.dxinfra_mean)
        r["rtt_med"], r["rtt_q1"], r["rtt_q3"] = mi(c.rtt_ratio_media_normal)
        for col, _ in DET:
            r[col + "_med"] = mi(c[col])[0]
        r["reps_escalou_ref"] = int(c.escalou_ref_inst.sum())
        rows.append(r)
T1 = pd.DataFrame(rows)
T1.to_csv("tcc_v2/tabela1_sintese.csv", index=False)

# ---- LaTeX tabela 1 (compacta; med (q1-q3) onde faz sentido; pct = mediana) ----
def tex1():
    head = ["Carga", "Int.\\%", "Inst.\\ ataque", "$\\Delta$Custo\\%", "$\\Delta$X (pp)", "Raz\\~ao RTT",
            "Z\\%", "CU\\%", "JS\\%", "1,8x\\%", "Final\\%", "Infra\\%", "EDiSON\\%", "Esc.\\ ref."]
    L = ["% Tabela 1 - sintese (tcc_v2/build_tabelas.py). Janela ataque [300,600), 29 jan. Mediana (Q1-Q3) de 5 reps.",
         "\\begin{table}[htbp]\\centering\\scriptsize",
         "\\caption{Tabela-sintese: efeito e deteccao por cenario (mediana de 5 reps; IQR entre parenteses). "
         "Linha 0\\% = execucoes sem ataque (as colunas de deteccao sao falsos positivos). "
         "Janela de ataque = janelas de 20\\,s totalmente dentro de [300,600)\\,s.}",
         "\\begin{tabular}{rr r r r r rrrrrrr r}", "\\hline", " & ".join(head) + " \\\\", "\\hline"]
    for _, r in T1.iterrows():
        cells = [
            f"{int(r.rps)}", f"{int(r.pct)}",
            f"{vg(r.inst_atk_med,2)} ({vg(r.inst_atk_q1,2)}-{vg(r.inst_atk_q3,2)})",
            ("--" if r.pct == 0 else f"{vg(r.custo_incr_med,0)} ({vg(r.custo_incr_q1,0)}-{vg(r.custo_incr_q3,0)})"),
            f"{vg(r.dxinfra_med,0)} ({vg(r.dxinfra_q1,0)}-{vg(r.dxinfra_q3,0)})",
            f"{vg(r.rtt_med,2)} ({vg(r.rtt_q1,2)}-{vg(r.rtt_q3,2)})",
            vg(r.z_pct_rc_med, 0), vg(r.cusum_pct_rc_med, 0), vg(r.jsd_pct_rc_med, 0),
            vg(r.gate18_pct_rc_med, 0), vg(r.comb_pct_rc_med, 0), vg(r.infra_pct_rc_med, 0),
            vg(r.edison_pct_med, 0), f"{int(r.reps_escalou_ref)}/5"]
        L.append(" & ".join(cells) + " \\\\")
        if r.pct == 25:
            L.append("\\hline")
    L += ["\\end{tabular}\\end{table}"]
    return "\n".join(L)
open("tcc_v2/tabela1_sintese.tex", "w").write(tex1())

# ---- FP dedicado (execucoes 0%) ----
fp = []
for rps in [120, 160, 200, 240, 280, 320]:
    c = cen(rps, 0)
    if len(c) == 0:
        continue
    row = dict(rps=rps)
    for col, nome in DET:
        row["FP_" + nome] = round(mi(c[col])[0], 1)
    fp.append(row)
pd.DataFrame(fp).to_csv("tcc_v2/tabela1_fp_sem_ataque.csv", index=False)

# ================= TABELA 2 — recorte por custo (por execucao) =================
atk = O[O.pct > 0].copy()
atk["com_custo"] = atk.custo_incr_pct > 0
grupos = [("(a) todos com ataque", atk),
          ("(b) com aumento de custo (>0)", atk[atk.com_custo]),
          ("(c) sem aumento de custo", atk[~atk.com_custo])]
t2 = []
for nome, g in grupos:
    t2.append(dict(grupo=nome, n_exec=len(g),
                   regra_final_med=round(mi(g.comb_pct_rc)[0], 1),
                   regra_final_q1=round(mi(g.comb_pct_rc)[1], 1), regra_final_q3=round(mi(g.comb_pct_rc)[2], 1),
                   infra_med=round(mi(g.infra_pct_rc)[0], 1),
                   infra_q1=round(mi(g.infra_pct_rc)[1], 1), infra_q3=round(mi(g.infra_pct_rc)[2], 1)))
T2 = pd.DataFrame(t2)
T2.to_csv("tcc_v2/tabela2_recorte_custo.csv", index=False)
def tex2():
    L = ["% Tabela 2 - recorte por custo (tcc_v2). Mediana (Q1-Q3) por execucao com ataque.",
         "\\begin{table}[htbp]\\centering\\small",
         "\\caption{Deteccao (mediana e IQR por execucao) separada por aumento de custo no ataque.}",
         "\\begin{tabular}{l r r r}", "\\hline",
         "Grupo & N & Regra final \\% & Infraestrutura \\% \\\\", "\\hline"]
    for _, r in T2.iterrows():
        L.append(f"{r.grupo} & {int(r.n_exec)} & {vg(r.regra_final_med,0)} ({vg(r.regra_final_q1,0)}-{vg(r.regra_final_q3,0)}) & "
                 f"{vg(r.infra_med,0)} ({vg(r.infra_q1,0)}-{vg(r.infra_q3,0)}) \\\\")
    L += ["\\hline\\end{tabular}\\end{table}"]
    return "\n".join(L)
open("tcc_v2/tabela2_recorte_custo.tex", "w").write(tex2())

# ================= TABELA 4 — reprodutibilidade =================
def cv(s):
    s = pd.Series(s).dropna().values
    if len(s) < 2 or np.mean(s) == 0:
        return (float(np.std(s)) if len(s) else np.nan, np.nan)
    return (float(np.std(s)), 100 * float(np.std(s)) / abs(np.mean(s)))
r4 = []
for rps in RPS:
    for pct in [0] + INT:
        c = cen(rps, pct)
        if len(c) == 0:
            continue
        row = dict(rps=rps, pct=pct)
        for nome, col in [("rps_norm", "rps_normal_real"), ("rps_atk", "rps_ataque_real"),
                          ("cpu_ref", "cpu_base_media"), ("inst_atk", "inst_ataque_media"),
                          ("custo", "custo_atk_janela"), ("rtt", "rtt_ratio_media_normal")]:
            sd, c_ = cv(c[col])
            row[nome + "_sd"] = round(sd, 3) if not np.isnan(sd) else np.nan
            row[nome + "_cv"] = round(c_, 1) if not np.isnan(c_) else np.nan
        r4.append(row)
T4 = pd.DataFrame(r4)
T4.to_csv("tcc_v2/tabela4_reprodutibilidade.csv", index=False)

print("Tabela 1:", len(T1), "linhas |", "Tabela 2:", len(T2), "| Tabela 4:", len(T4))
print("\n=== TABELA 2 (recorte por custo) ===")
print(T2.to_string(index=False))
print("\n=== FP sem ataque (0%), por carga (regra unica [300,600)) ===")
print(pd.DataFrame(fp).to_string(index=False))
print("\n=== Top variacao (CV%) custo e inst no ataque ===")
hi = T4[T4.pct > 0].copy()
print(hi.sort_values("custo_cv", ascending=False)[["rps", "pct", "custo_cv", "inst_atk_cv", "rtt_cv", "cpu_ref_cv"]].head(8).to_string(index=False))
