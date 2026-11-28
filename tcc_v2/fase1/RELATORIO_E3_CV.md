# Relatório E3 — Coeficiente de variação com desvio‑padrão amostral (Allen, 1990)

Troca do coeficiente de variação para o **desvio‑padrão da amostra (n−1)**, conforme
Allen (1990), Eq. 7.55: `CV = s / |x̄| × 100`, com `s = \sqrt{\frac{1}{n-1}\sum (x_i-x̄)^2}`.
**100 % offline, sem simular, sem commit.**

- Única alteração de código: em `tcc_v2/build_custo.py`, a função `cv()` passou de `np.std(ddof=0)` para **`np.std(ddof=1)`** (comentário citando Allen, 1990, Eq. 7.55). Nada mais no script foi alterado.
- Regenerados **apenas** `tcc_v2/fase1/tab_reprodutibilidade_v3.tex` e o CSV correspondente `tcc_v2/fase1/tab_reprodutibilidade_v3.csv` (a partir do `perrun_custo.csv` já existente). As demais tabelas e a figura **não** foram regeneradas.

## Conferência do fator √(5/4)

Como `n = 5` em **todos** os cenários e grandezas (conferido: todos com 5 repetições),
cada CV novo é exatamente o antigo multiplicado por `\sqrt{5/4} ≈ 1,1180`
(pois `s_{amostral}/s_{populacional} = \sqrt{n/(n-1)}`). A varredura de todos os
cenários × grandezas **não encontrou nenhuma exceção** (todas as razões = 1,1180,
diferenças só de arredondamento).

## Tabela nova (CV amostral, mínimo–máximo por carga, incluindo o cenário só‑normal)

| Carga | Taxa normal | Taxa do ataque | CPU na ref. | Alocação | Consumo de CPU | Razão RTT |
|---:|---|---|---|---|---|---|
| 160 | 0,0–0,5 | 0,8–8,9 | 2,0–5,3 | 0,0–26,7 | 2,8–6,9 | 1,5–27,6 |
| 240 | 0,2–1,2 | 0,3–3,6 | 2,3–12,6 | 6,6–32,4 | 9,6–33,0 | 9,1–29,2 |
| 320 | 0,2–0,5 | 0,4–4,9 | 13,4–27,4 | 0,2–22,5 | 3,8–11,4 | 13,3–47,0 |

(Colunas "Alocação" = CV de `inst_s`; "Consumo de CPU" = CV de `core_h`.)

## Valores para atualizar o texto (CV amostral)

| Grandeza | Antes (populacional) | Agora (amostral) |
|---|---|---|
| Maior CV da taxa real do tráfego normal | 1,1 % | **1,2 %** |
| Maior CV da taxa do ataque (excl. 160 RPS/1 %) | 4,4 % | **4,9 %** |
| CV da taxa do ataque em 160 RPS/1 % | até 8,0 % | **8,9 %** |
| Maior CV do custo de alocação | 29,0 % (240 RPS) | **32,4 % (240 RPS)** |
| Maior CV do consumo de CPU | 29,5 % (240 RPS) | **33,0 % (240 RPS)** |
| Maior CV da razão do RTT | 42,1 % (320 RPS) | **47,0 % (320 RPS)** |
| Maior CV da CPU na referência com 320 RPS | ~25 % | **27,4 %** |

Todos batem com o antigo × 1,1180 (ex.: 29,0 × 1,118 = 32,4; 42,1 × 1,118 = 47,0;
24,5 × 1,118 = 27,4). O maior CV do custo de alocação e do consumo de CPU ocorre em
240 RPS/25 %; o da razão do RTT, em 320 RPS/5 %.

## Arquivos
- `tcc_v2/fase1/tab_reprodutibilidade_v3.tex` (atualizado)
- `tcc_v2/fase1/tab_reprodutibilidade_v3.csv` (novo; CV mínimo/máximo por carga e grandeza)
- Copiados para `TCC_LATEX/fase1/`.

Referência: ALLEN, A. O. *Probability, Statistics, and Queueing Theory with Computer
Science Applications*. 2. ed. Academic Press, 1990. (Eq. 7.55: coeficiente de variação.)
