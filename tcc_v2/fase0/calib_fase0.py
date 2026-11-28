"""calib_fase0.py — Fase 0-C: varredura do fator do filtro de magnitude na
calibração POR JANELA (e POR EXECUÇÃO), metade de avaliação (reps pares).

Lógica COPIADA de tcc_v2/calibracao/build_calibracao.py (que gerou a tabela por
janela: N=1833/4251/1391; filtro 1,5x=0,76/88,69/100; filtro 1,8x=0,65/82,66/100).
NÃO altera o original, NÃO roda simulação, NÃO faz commit. Reprocessa apenas janelas
já extraídas (windows.csv.gz: ratio, cusum_sd; T20: fz_15 = fração z-robusto>15).

Bateria de calibração deteccao_pos_lb (endpoint único, pós-LB). Ataque em [20,160) s
=> janelas de ataque t0 ∈ {20..140}. Metade de avaliação = reps PARES.
  NEG   = sem ataque, WU_normal=10, carga <=640, sem captura
  POS   = com ataque, intervalo [20,160), sem captura, GIL excluído
  POS_D = POS com escalonamento (escalou_no_ataque)
Regra final = filtro>fator E (Z robusto>1,9% OU CUSUM>1000σ).
Critério: alarmes falsos <= 5% E detecção com escalonamento >= 95%.
Uso: a partir da raiz do repo -> python3 tcc_v2/fase0/calib_fase0.py
"""
import os
import numpy as np
import pandas as pd

D = "experiment_results/deteccao_pos_lb"
OUT_RES = os.path.join(D, "resultados")
DEST = "tcc_v2/fase0"
POS_T0 = list(range(20, 141, 10))          # [20,160)
ZFRAC, H1000 = 0.019, 1000.0

# ---- carga (idêntica a build_calibracao.py) ----
t = pd.read_csv(os.path.join(OUT_RES, "execucoes_avaliadas.csv"))
w = pd.read_csv(os.path.join(D, "windows.csv.gz"))
z = pd.read_csv(os.path.join(OUT_RES, "T20_janelas_z_entropia.csv.gz"))

gil = t.gil.fillna(False).astype(bool) if "gil" in t else pd.Series(False, index=t.index)
ok_int = (t.atk_ini.sub(20).abs() < 1) & (t.atk_fim.sub(160).abs() < 2)
cap = t.captura.astype(bool)
t["POS"] = t.ataque & ~gil & ok_int & ~cap
t["POS_D"] = t.POS & t.escalou_no_ataque.astype(bool)
t["NEG"] = ~t.ataque & (t.normal_nom <= 640) & (t.normal_wu == 10) & ~cap
t = t[t.POS | t.NEG].copy()

w = w[w.avaliada.astype(bool) & w.t0.isin(POS_T0)]
j = w.merge(z[["run_id", "t0", "fz_15"]], on=["run_id", "t0"], how="inner")
j = j[j.run_id.isin(t.run_id)].copy()
j["f_zrob"] = j.fz_15 > ZFRAC
j["f_cusum1000"] = j.cusum_sd > H1000

# populações da metade de AVALIAÇÃO (reps pares)
ev = t[t.rep % 2 == 0]
pos_ids = set(ev[ev.POS].run_id); posd_ids = set(ev[ev.POS_D].run_id); neg_ids = set(ev[ev.NEG].run_id)
jpar = j[j.run_id.isin(ev.run_id)]
jan_neg = jpar[jpar.run_id.isin(neg_ids)]
jan_atk = jpar[jpar.run_id.isin(pos_ids)]
jan_atk_d = jpar[jpar.run_id.isin(posd_ids)]
N_NEG, N_ATK, N_ATKD = len(jan_neg), len(jan_atk), len(jan_atk_d)

# denominadores POR EXECUÇÃO
ev_idx = ev.set_index("run_id")
n_neg_ex = int(ev.NEG.sum()); n_pos_ex = int(ev.POS.sum()); n_posd_ex = int(ev.POS_D.sum())


def flag(fator, final):
    """máscara de alarme por janela: filtro isolado ou regra final."""
    gate = j.ratio > fator
    return gate & (j.f_zrob | j.f_cusum1000) if final else gate


def por_janela(mask):
    mneg = mask.loc[jan_neg.index]; matk = mask.loc[jan_atk.index]; matkd = mask.loc[jan_atk_d.index]
    return (100 * mneg.mean(), 100 * matk.mean(), 100 * matkd.mean())


def por_execucao(mask):
    det = mask.groupby(j.run_id).any().reindex(ev_idx.index).fillna(False)
    fp = 100 * det[ev_idx.NEG].mean()
    dp = 100 * det[ev_idx.POS].mean()
    dd = 100 * det[ev_idx.POS_D].mean()
    return (fp, dp, dd)


def atende(fp, dd):
    return "SIM" if (fp <= 5.0 and dd >= 95.0) else "NAO"


# ---------- ITEM 1: filtro isolado ----------
FATORES_FILTRO = [1.3, 1.5, 1.8, 3.5]
rows_jan, rows_ex = [], []
print("N janelas (avaliação): NEG=%d  ATAQUE=%d  ATAQUE_D=%d" % (N_NEG, N_ATK, N_ATKD))
print("N execuções (avaliação): NEG=%d  POS=%d  POS_D=%d\n" % (n_neg_ex, n_pos_ex, n_posd_ex))
print("===== ITEM 1 — FILTRO DE MAGNITUDE ISOLADO (por janela) =====")
for fa in FATORES_FILTRO:
    m = flag(fa, final=False)
    fp, dp, dd = por_janela(m)
    rows_jan.append(dict(metodo="filtro", tipo="janela", fator=fa, final=False,
                         fp=round(fp, 2), det=round(dp, 2), det_dano=round(dd, 2),
                         N_fp=N_NEG, N_det=N_ATK, N_dano=N_ATKD, atende=atende(fp, dd)))
    print(f"  {fa}x: FP={fp:5.2f}%  Det={dp:6.2f}%  Det_dano={dd:6.2f}%  [{atende(fp,dd)}]")

# ---------- ITEM 2: regra final com fatores ----------
FATORES_REGRA = [1.3, 1.5, 1.8]
print("\n===== ITEM 2 — REGRA FINAL: filtro E (Zrob OU CUSUM) (por janela) =====")
for fa in FATORES_REGRA:
    m = flag(fa, final=True)
    fp, dp, dd = por_janela(m)
    rows_jan.append(dict(metodo="regra_final", tipo="janela", fator=fa, final=True,
                         fp=round(fp, 2), det=round(dp, 2), det_dano=round(dd, 2),
                         N_fp=N_NEG, N_det=N_ATK, N_dano=N_ATKD, atende=atende(fp, dd)))
    print(f"  {fa}x: FP={fp:5.2f}%  Det={dp:6.2f}%  Det_dano={dd:6.2f}%  [{atende(fp,dd)}]")

# ---------- POR EXECUÇÃO (comparação) ----------
print("\n===== COMPARAÇÃO — FILTRO ISOLADO (por execução, avaliação) =====")
for fa in FATORES_FILTRO:
    fp, dp, dd = por_execucao(flag(fa, final=False))
    rows_ex.append(dict(metodo="filtro", tipo="execucao", fator=fa, final=False,
                        fp=round(fp, 2), det=round(dp, 2), det_dano=round(dd, 2),
                        N_fp=n_neg_ex, N_det=n_pos_ex, N_dano=n_posd_ex, atende=atende(fp, dd)))
    print(f"  {fa}x: FP={fp:5.2f}%  Det={dp:6.2f}%  Det_dano={dd:6.2f}%  [{atende(fp,dd)}]")
print("\n===== COMPARAÇÃO — REGRA FINAL (por execução, avaliação) =====")
for fa in FATORES_REGRA:
    fp, dp, dd = por_execucao(flag(fa, final=True))
    rows_ex.append(dict(metodo="regra_final", tipo="execucao", fator=fa, final=True,
                        fp=round(fp, 2), det=round(dp, 2), det_dano=round(dd, 2),
                        N_fp=n_neg_ex, N_det=n_pos_ex, N_dano=n_posd_ex, atende=atende(fp, dd)))
    print(f"  {fa}x: FP={fp:5.2f}%  Det={dp:6.2f}%  Det_dano={dd:6.2f}%  [{atende(fp,dd)}]")

pd.DataFrame(rows_jan + rows_ex).to_csv(os.path.join(DEST, "calib_fase0_varredura.csv"), index=False)
print("\nOK: tcc_v2/fase0/calib_fase0_varredura.csv")
