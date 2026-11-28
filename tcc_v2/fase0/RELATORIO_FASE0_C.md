# Relatório Fase 0‑C — Varredura do fator do filtro de magnitude (calibração)

Reprocessamento **100 % offline** da calibração, **sem alterar nada e sem commit**.

- **Script que gerou a tabela por janela:** `tcc_v2/calibracao/build_calibracao.py` (confirmado: produz N = 1833/4251/1391 e filtro 1,5× = 0,76/88,69/100; filtro 1,8× = 0,65/82,66/100).
- **Novo script (lógica copiada, original intacto):** `tcc_v2/fase0/calib_fase0.py`. Reprocessa apenas janelas já extraídas da bateria `deteccao_pos_lb` (`windows.csv.gz`: `ratio`, `cusum_sd`; `T20_janelas_z_entropia.csv.gz`: `fz_15`). Não re‑executa o `EntCusumZV3.py`.
- **Universo (metade de avaliação = reps pares):** janelas de 20 s, t0 ∈ {20…140} s ([20,160)). **N = 1833** janelas sem ataque (NEG), **4251** de ataque (POS), **1391** de ataque em execuções com escalonamento (POS_D). Por execução: NEG = 141, POS = 327, POS_D = 107.
- **Critério:** alarmes falsos ≤ 5 % **e** detecção com escalonamento ≥ 95 %.

Saída: `tcc_v2/fase0/calib_fase0_varredura.csv`.

---

## 1. Filtro de magnitude isolado — POR JANELA (avaliação)

| Fator | Alarmes falsos | Detecção | Detecção c/ escalon. | Atende? |
|---:|---:|---:|---:|:--:|
| 1,3× | 0,87 % | 92,50 % | 100,00 % | **SIM** |
| 1,5× | **0,76 %** | **88,69 %** | **100,00 %** | **SIM** |
| 1,8× | **0,65 %** | **82,66 %** | **100,00 %** | **SIM** |
| 3,5× | 0,27 % | 65,96 % | 97,63 % | **SIM** |

**Confere com a tabela atual:** 1,5× (0,76 / 88,69 / 100), 1,8× (0,65 / 82,66 / 100)
e 3,5× (0,27 / 65,96 / 97,63) **batem exatamente**. **Todos os quatro fatores
atendem ao critério por janela** — inclusive 1,3× (FP 0,87 %, det. c/ escalon. 100 %).
O FP por janela é sempre < 1 %; o que varia é a sensibilidade (detecção cai de 92,5 %
em 1,3× para 66 % em 3,5×).

## 2. Regra final — filtro E (Z robusto OU CUSUM) — POR JANELA (avaliação)

| Fator | Alarmes falsos | Detecção | Detecção c/ escalon. | Atende? |
|---:|---:|---:|---:|:--:|
| 1,3× | 0,76 % | 92,50 % | 100,00 % | **SIM** |
| 1,5× | 0,76 % | 88,69 % | 100,00 % | **SIM** |
| 1,8× | 0,65 % | 82,66 % | 100,00 % | **SIM** |

A regra final só muda o FP do 1,3× (0,76 % vs 0,87 % do filtro isolado — o `E (Zrob
OU CUSUM)` remove as poucas janelas falsas em que nem Z nem CUSUM dispararam). Em
1,5× e 1,8× a regra final é **idêntica** ao filtro isolado (o AND não remove nada
nessas janelas). Os três fatores atendem ao critério.

---

## Comparação — POR EXECUÇÃO (avaliação; execução detectada se ≥ 1 janela alarma)

**Filtro isolado:**

| Fator | Alarmes falsos | Detecção | Det. c/ escalon. | Atende? |
|---:|---:|---:|---:|:--:|
| 1,3× | **6,38 %** | 97,86 % | 100,00 % | **NÃO** |
| 1,5× | **5,67 %** | 95,72 % | 100,00 % | **NÃO** |
| 1,8× | 4,26 % | 91,13 % | 100,00 % | **SIM** |
| 3,5× | 2,13 % | 75,23 % | 100,00 % | **SIM** |

**Regra final:**

| Fator | Alarmes falsos | Detecção | Det. c/ escalon. | Atende? |
|---:|---:|---:|---:|:--:|
| 1,3× | 5,67 % | 97,86 % | 100,00 % | **NÃO** |
| 1,5× | 5,67 % | 95,72 % | 100,00 % | **NÃO** |
| 1,8× | 4,26 % | 91,13 % | 100,00 % | **SIM** |

**Confirmado:** filtro **1,3× = 6,38 %** e **1,5× = 5,67 %** de alarmes falsos por
execução — ambos **acima de 5 %**, logo **não atendem** ao critério por execução.

---

## Conclusão

- **Por janela**, o critério (FP ≤ 5 % e det. c/ escalon. ≥ 95 %) é **folgado**: o FP
  fica sempre < 1 %, então **1,3×, 1,5×, 1,8× e 3,5× passam todos**, tanto no filtro
  isolado quanto na regra final. O piso inferior do fator **não** é imposto pela
  régua por janela.
- **Por execução**, o critério é **apertado**: o FP sobe (OR sobre 13 janelas) e
  **1,3× (6,38 %) e 1,5× (5,67 %) falham**; só a partir de **1,8× (4,26 %)** atende.
- **Implicação para o texto:** a escolha de **1,8×** é justificada **pela contagem
  por execução**, não pela contagem por janela. Se o Cap. 5 adotar a métrica por
  janela (recomendada em `RELATORIO_CALIBRACAO.md`), fatores menores (1,3×–1,5×)
  também seriam admissíveis e teriam **mais detecção** (92,5 %/88,7 % vs 82,7 % por
  janela) com FP ainda < 1 %. O 1,8× é, portanto, uma escolha **conservadora**:
  mantém FP baixíssimo e detecção alta nas duas réguas, e é o menor fator que
  sobrevive também à régua por execução.
