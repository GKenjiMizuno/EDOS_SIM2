# Índice — Capítulo 5 (figuras e tabelas finais)

Ordem de leitura por seção. `_com320`/`_v2` incluem 320 rps como referência instável; 160/240 usam só execuções válidas.

| Arquivo | Seção | Origem | O que mostra | Números principais |
|---|---|---|---|---|
| fig01_cpu_rps_agregado.(png|pdf) | 5.2.1 | auditoria/fig01_grid_cpu.py (regenerada da fig.17) | Grid clientes×RPS: CPU média por instância (endpoint único, WU=10, pós-load balancer). | CPU depende do RPS agregado, não da divisão em clientes (variação ≤3 pp por linha) · 512 rps ≈30%. |
| tab01_parametros.(csv|tex) | 5.1 | tabela C1 | Parâmetros de todos os testes (endpoints, RPS, intensidades, repetições, limiares). | 160 e 240 rps apresentados · intensidades 1–25% · 5 reps · scale-up 60% / scale-down 25%. |
| fig02_capacidade.(png|pdf) | 5.2.1 | B1_capacidade_multi | Capacidade do simulador multi-endpoint: RPS real × planejado, nº de instâncias e X_infra. | RPS real satura em ~800 · instâncias chegam ao máximo (4) a partir de 1280 rps · X_infra até ~176%. |
| fig03_comportamento_temporal.(png|pdf) | 5.2.1 | B6_comportamento_temporal | Séries de CPU, nº de instâncias e RTT para normal, ataque 1% e 10% (240 rps). | 10% ultrapassa 60% de CPU, escala para 2 instâncias e volta; 1% não escala. |
| tab02_custo_arquetipos.(csv|tex) | 5.2.1 | tabela C3 | Custo e escalonamento dos cenários selecionados (mediana das execuções válidas). | 240/10–25%: custo extra ~+38% (2 instâncias) · 160/25%: +15% · 240/1% e 160/20%: 0%. |
| tab03_falso_positivo.(csv|tex) | 5.2.2 | tabela C2 | Falso positivo nas execuções só-normal válidas (máximo entre repetições). | Detector completo e Z/CUSUM/JSD = 0% em 120–280 rps · infra máx 4,2% (1 janela isolada). |
| fig04_deteccao_por_metodo.(png|pdf) | 5.2.2 | B2_deteccao_por_metodo_com320 | Alarme por método estatístico em 160, 240 e 320 rps (320 = referência instável). | 160 rps: completo chega a ~100% em 20% · 240 rps: ~0% · 320: Z sobe mas o completo fica baixo. |
| fig05_razao_rtt_cliente.(png|pdf) | 5.2.2 | B5_razao_rtt_cliente_com320 | Razão do RTT do cliente legítimo (ataque/referência) por intensidade, com 320 rps. | 160 cruza o 1,8× por volta de 15% · 240 fica ≤1,0 em 10–15% · 320 nunca cruza o portão. |
| fig06_deteccao_infraestrutura.(png|pdf) | 5.2.3 | B3_deteccao_infraestrutura_com320 | Anomalia de infraestrutura e nº de execuções que escalaram, em 160, 240 e 320 rps. | 240 rps: infra ~90–100% e escala (2–5/5) · 160 rps: infra alta mas raramente escala. |
| fig07_painel_sem_ataque_240.(png|pdf) | 5.2.3 | fusao_agg240_atk0pct_rep4_neutro | Painel de fusão de uma execução só-normal a 240 rps (controle de falso positivo). | X_infra dentro da faixa, RTT estável, nenhum detector dispara (0 FP). |
| fig08_heatmap_cenarios.(png|pdf) | 5.2.4 | B4_heatmap_cenarios_v2 | Classificação 2×2 (custo × detecção pelo RTT) por cenário, com coluna 320 sem classe. | Coluna 240 inteira furtiva (com custo, RTT não detecta) · 160 transita · 320 sem classe. |
| fig09_caso_fraco_240_1pct.(png|pdf) | 5.2.4 | fusao_agg240_atk1pct_rep2_neutro | Estudo de caso: ataque fraco (240/1%) — sem efeito mensurável. | X_infra não sobe, RTT normal, nenhum detector dispara. |
| fig10_caso_rtt_sem_custo_160_20pct.(png|pdf) | 5.2.4 | fusao_agg160_atk20pct_rep3_neutro | Estudo de caso: degradação detectável pelo RTT sem custo (160/20%). | RTT e infra cruzam os limiares, mas o sistema fica em 1 instância (sem custo extra). |
| fig11_caso_furtivo_240_10pct.(png|pdf) | 5.2.4 | fusao_agg240_atk10pct_rep5_neutro | Estudo de caso: ataque furtivo (240/10%) — custo sem sinal de RTT (W-EDoS). | X_infra estoura a faixa e escala para 2 instâncias, mas o RTT fica abaixo de 1,8× (só infra). |
| fig12_320_por_execucao.(png|pdf) | 5.2.4 | B7_320_por_execucao | Detecção pelo RTT por execução de 320 rps em função do nº de instâncias na referência. | Alarmes do completo só aparecem em execuções já com ~2 instâncias e alta intensidade. |
| tab04_resultados_320.(csv|tex) | 5.2.4 | tabela C5 | Cenário 320 rps (referência instável), todas as 5 reps: infra, RTT, razão, escalonamento. | Infra 100% a partir de 15% · RTT do completo ≤7% (mediana) · 33/35 execuções escalam antes do ataque. |
| dados_perrun.csv | apoio | auditoria/_perrun.csv | Métricas por execução (120 runs) que alimentam figuras e tabelas — não vai para o texto. | rps, pct, rep e todas as métricas de detecção/custo/escalonamento. |
| B7b_320_razao_rtt.(png|pdf) | apoio | B7b | Variante de apoio da fig12 com a razão do RTT do cliente no eixo y — não vai para o texto. | Confirma que a razão do RTT raramente cruza 1,8× mesmo a 320 rps. |

## Observações

- **fig01_cpu_rps_agregado foi REGERADA** (não é a figura 17 original). Os dados da figura 17 são válidos (pós-load balancer de 2026-09-25, endpoint único WU=10, grade completa 6×5 com 5 reps), mas o título original era uma nota de desenvolvedor ("cada LINHA deveria ficar com cor uniforme", changes.txt §102-104). A nova versão (`auditoria/fig01_grid_cpu.py`) usa título neutro, vírgula decimal, janela estável [60,300) s (como `capacidade_single_wu10.csv`) e estilo das B1-B6.
