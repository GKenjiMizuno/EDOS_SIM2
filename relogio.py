"""relogio.py - correcao do relogio do rtt_log.

No WSL o time.time() (relogio de parede) sofre saltos periodicos, e o rtt_log grava
esse valor no campo "timestamp". corrigir_relogio() reconstroi um tempo monotonico
por execucao a partir do instante de ENVIO (timestamp - rtt/1000), ordenando por
envio e removendo os saltos acima de `limiar` segundos (default 0,2 s).

Substitui a correcao antiga que ficava embutida na carrega() dos scripts plot_*
(que usava o timestamp de CONCLUSAO e so removia saltos maiores que 2 s, deixando
os menores se acumularem e deslocando a janela de ataque). Ver tcc_v2/fase2/ e a
entrada correspondente no changes.txt.

Funcao fornecida pelo orientador; nao alterar a logica sem combinar.
"""
import numpy as np


def corrigir_relogio(r, limiar=0.2):
    r = r.copy()
    envio = (r.timestamp - r.rtt / 1000).values
    ordem = np.argsort(envio)
    e = envio[ordem]
    lac = np.diff(e, prepend=e[0])
    e_corr = e - np.cumsum(np.where(lac > limiar, lac, 0.0))
    envio_corr = np.empty_like(envio)
    envio_corr[ordem] = e_corr
    r["t"] = envio_corr + r.rtt.values / 1000 - envio_corr.min()
    return r.sort_values("t")
