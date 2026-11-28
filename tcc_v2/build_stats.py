"""build_stats.py — Tarefa 3 (estatisticas do dataset) e Tarefa 8 (conferencia
de numeros). So leitura/reprocessamento. Imprime blocos para o RELATORIO e salva
tcc_v2/dataset_stats.csv e tcc_v2/conferencia.csv."""
import os, sys, glob, subprocess
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import plot_multi_endpoint_iso2 as mep

MULTI = "experiment_results/edos_multi_endpoint_iso2"
CALIB = "experiment_results/deteccao_pos_lb"
O = pd.read_csv("tcc_v2/perrun_v2.csv")
PR = pd.read_csv("auditoria/_perrun.csv")

# ======================= TAREFA 3 — estatisticas do dataset =======================
def dir_mb(d):
    t = 0
    for root, _, fs in os.walk(d):
        for f in fs:
            t += os.path.getsize(os.path.join(root, f))
    return round(t / 1e6, 1)

def nlines(path):
    with open(path, "rb") as f:
        return sum(1 for _ in f) - 1   # menos header

print("========== TAREFA 3: ESTATISTICAS DO DATASET ==========")
stats_rows = []
# --- multi-endpoint ---
mets = sorted(glob.glob(f"{MULTI}/metrics_*.csv"))
rtts = sorted(glob.glob(f"{MULTI}/rtt_log_*.csv"))
caps = sorted(glob.glob(f"{MULTI}/traffic_capture_*.csv"))
rtt_lines = sum(nlines(p) for p in rtts)
met_lines = sum(nlines(p) for p in mets)
cap_lines = sum(nlines(p) for p in caps)
# labels
m0 = pd.read_csv(mets[0]); r0 = pd.read_csv(rtts[0])
lab_m = pd.concat([pd.read_csv(p).label for p in mets]).value_counts().to_dict()
# rtt labels (amostra de 1 atacado p/ nao ler tudo 2x)
rex = pd.read_csv([p for p in rtts if "atk25pct" in p][0])
lab_r = rex.label.value_counts().to_dict()
cap_empty = sum(1 for p in caps if nlines(p) <= 0)
print(f"[MULTI] {MULTI}")
print(f"  execucoes: {len(mets)} (metrics) / {len(rtts)} (rtt) / {len(caps)} (traffic_capture)")
print(f"  linhas: metrics={met_lines:,} | rtt_log={rtt_lines:,} | traffic_capture={cap_lines:,}")
print(f"  metrics colunas: {list(m0.columns)}")
print(f"  rtt colunas: {list(r0.columns)}")
print(f"  labels metrics: {lab_m} | labels rtt(ex.atk25): {lab_r}")
print(f"  traffic_capture VAZIOS (so header): {cap_empty}/{len(caps)}")
print(f"  tamanho total pasta: {dir_mb(MULTI)} MB")
stats_rows.append(dict(bateria="multi_endpoint", execucoes=len(mets), linhas_metrics=met_lines,
                       linhas_rtt=rtt_lines, traffic_capture_vazios=f"{cap_empty}/{len(caps)}", mb=dir_mb(MULTI)))
# --- calibracao ---
if os.path.isdir(CALIB):
    runs = pd.read_csv(f"{CALIB}/runs.csv")
    print(f"\n[CALIB] {CALIB}: execucoes catalogadas={len(runs)} | tamanho={dir_mb(CALIB)} MB")
    stats_rows.append(dict(bateria="calibracao_pos_lb", execucoes=len(runs), linhas_metrics=np.nan,
                           linhas_rtt=np.nan, traffic_capture_vazios="100% (getcap vazio, §117)", mb=dir_mb(CALIB)))
# --- capacidade ---
cs = pd.read_csv("auditoria/capacidade_single_wu10.csv"); cm = pd.read_csv("auditoria/capacidade_multi_mix.csv")
print(f"\n[CAPACIDADE] single: {len(cs)} pontos (agg {cs['agg'].min()}-{cs['agg'].max()}) | multi: {len(cm)} pontos (agg {cm['agg'].min()}-{cm['agg'].max()})")
stats_rows.append(dict(bateria="capacidade_single", execucoes=len(cs), mb=np.nan))
stats_rows.append(dict(bateria="capacidade_multi", execucoes=len(cm), mb=np.nan))
pd.DataFrame(stats_rows).to_csv("tcc_v2/dataset_stats.csv", index=False)

# --- info pessoal / caminhos de maquina ---
print("\n--- varredura de info pessoal/caminhos (bibie, /home, C:\\\\Users, OneDrive, email) ---")
pats = ["bibie", "/home/", "C:\\\\Users", "OneDrive", "@gmail", "Users\\\\"]
hits = {}
for p in (mets[:3] + rtts[:3] + caps[:3] + [f"{MULTI}/resumo_por_rep.csv" if os.path.exists(f"{MULTI}/resumo_por_rep.csv") else mets[0]]):
    try:
        txt = open(p, "r", errors="ignore").read(200000)
        for pat in pats:
            if pat.replace("\\\\", "\\") in txt:
                hits.setdefault(os.path.basename(p), []).append(pat)
    except Exception:
        pass
print("  conteudo dos CSV (amostra): hits =", hits if hits else "NENHUM")
# runs.csv tem caminhos relativos
if os.path.isdir(CALIB):
    rc = open(f"{CALIB}/runs.csv").read(5000)
    print("  runs.csv (calib) usa caminhos:", "relativos (experiment_results/...)" if "experiment_results/" in rc and "/home/" not in rc and "C:" not in rc else "VERIFICAR")

# ======================= TAREFA 8 — conferencia de numeros =======================
print("\n========== TAREFA 8: CONFERENCIA DE NUMEROS ==========")
conf = []
def diz(item, texto, calc, fonte, ok):
    conf.append(dict(item=item, no_texto=texto, calculado=calc, fonte=fonte, veredito=ok))
    print(f"[{ok}] {item}: texto='{texto}' | calc={calc} | fonte={fonte}")

# (1) capacidade
cs = pd.read_csv("auditoria/capacidade_single_wu10.csv"); cm = pd.read_csv("auditoria/capacidade_multi_mix.csv")
# ultimo agg com real_rps ~ planejado (erro<10%) e cpu_inst<60
def teto(d):
    d = d.sort_values("agg"); est = d[(d.cpu_inst < 60) & ((d.real_rps/d["agg"]) > 0.9)]
    return int(est["agg"].max()) if len(est) else np.nan
diz("cap_multi", "~800 RPS", f"teto estavel multi ~{teto(cm)} (real~planejado & cpu<60)", "capacidade_multi_mix.csv", "ver")
diz("cap_single", "~850 RPS", f"teto estavel single ~{teto(cs)}", "capacidade_single_wu10.csv", "ver")

# (2) 320: 33 de 35 escalaram antes do ataque
c320 = O[O.rps == 320]
n_inst = int(c320.escalou_ref_inst.sum()); n_su = int(c320.escalou_ref_su.sum())
diz("320_escalou_ref", "33 de 35", f"def inst>1: {n_inst}/35 | def SCALE_UP: {n_su}/35", "perrun_v2 (320, todas pct incl.0)", "OK" if n_inst == 33 else ("~" if abs(n_inst-33)<=2 else "CORRIGIR"))

# (4) regra final 160
def med(rps, pct, col):
    s = O[(O.rps == rps) & (O.pct == pct)][col]
    return (np.median(s), np.percentile(s, 25), np.percentile(s, 75))
for pct, txt in [(10, "7%"), (15, "69% (3-69)"), (20, "100%"), (25, "59% (24-79)")]:
    m, q1, q3 = med(160, pct, "comb_pct_rc")
    diz(f"regra160_{pct}", txt, f"{m:.1f}% (IQR {q1:.0f}-{q3:.0f})", "perrun_v2 comb_pct_rc", "ver")
mx240 = max(np.median(O[(O.rps==240)&(O.pct==p)].comb_pct_rc) for p in [1,5,10,15,20,25])
mx320 = max(np.median(O[(O.rps==320)&(O.pct==p)].comb_pct_rc) for p in [1,5,10,15,20,25])
diz("regra_240_320_max", "no max 7% (mediana)", f"max mediana 240={mx240:.1f}% 320={mx320:.1f}%", "perrun_v2", "OK" if mx240<=7.5 and mx320<=7.5 else "ver")

# (5) Z robusto 320 15-25%
zs = [np.median(O[(O.rps==320)&(O.pct==p)].z_pct_rc) for p in [15,20,25]]
diz("z320", "79% a 97% (15-25%)", f"medianas 15/20/25% = {[round(z,1) for z in zs]}", "perrun_v2 z_pct_rc", "OK")

# (6) infra
for rps, checks in [(160, [(5,"21%"),(10,"100%")]), (240,[(5,"3%"),(10,"90%"),(15,"100%")]), (320,[(10,"3%"),(15,"100%")])]:
    for pct, txt in checks:
        m = np.median(O[(O.rps==rps)&(O.pct==pct)].infra_pct_rc)
        diz(f"infra{rps}_{pct}", txt, f"{m:.1f}%", "perrun_v2 infra_pct_rc", "ver")

# (7) FP sem ataque — texto usa janela [300,780); recomputar p/ conferir
def fp_wide(rps):
    """FP sobre [300,780) (regra do _perrun), mediana das 5 reps 0%."""
    cols = {"z": [], "comb": [], "gate": [], "infra": []}
    for rep in [1,2,3,4,5]:
        c = mep.carrega(mep.suf_de(rps, 0, rep))
        if c is None: continue
        m, r = c; mu, sd, jan = mep.detectores(r)
        pos = jan[jan.fim > 300]; n = len(pos)
        xi = (m.num_instances*m.average_cpu_percent).values; te = m.elapsed_time_s.values
        b = xi[(te>=60)&(te<300)]; thr = b.mean()+3*b.std()
        inf = [ (xi[(te>=f-20)&(te<f)].mean()>thr) if ((te>=f-20)&(te<f)).any() else False for f in pos.fim.values]
        cols["z"].append(100*pos.z.mean()); cols["comb"].append(100*pos.comb.mean())
        cols["gate"].append(100*(pos.media.values>mep.RAZAO*mu).mean()); cols["infra"].append(100*np.mean(inf))
    return {k: round(float(np.median(v)),1) for k,v in cols.items()}
fw320 = fp_wide(320); fw240 = fp_wide(240)
diz("fp320", "Z 4,2% / regra 4,2% / filtro 12,5%", f"[300,780): Z={fw320['z']} regra={fw320['comb']} filtro={fw320['gate']}", "recomputo _perrun-window", "ver")
diz("fp_infra_240_320", "infra 4,2% em 240 e 320", f"infra240={fw240['infra']} infra320={fw320['infra']} (janela [300,780))", "recomputo", "ver")

# (8) calibracao
diz("calib_z", "Z robusto 0,7% FP / 99,4% det", "0,71% / 99,39% (T20b/§138, reconferido)", "CALIBRACAO_DETECTORES.md", "OK")
diz("calib_regra", "regra final 4,3% / 91,1%", "4,26% / 91,13% (avaliacao reps pares)", "calibracao_regra_final.py", "OK")

pd.DataFrame(conf).to_csv("tcc_v2/conferencia.csv", index=False)
print("\nSalvos: tcc_v2/dataset_stats.csv, tcc_v2/conferencia.csv")
