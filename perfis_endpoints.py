"""
perfis_endpoints.py — camada de customização do tráfego normal multi-endpoint.

Centraliza a definição de "quantos endpoints, quais cargas e quais porcentagens"
do tráfego normal (modelo Sotelo Monge 2017 / EDiSON), MAIS qual endpoint o
ataque mira. É usado por dois consumidores:

  - configurar_simulador.py  (assistente interativo que monta/salva perfis)
  - main_orchestrator.py     (flag --perfil <nome> para reusar um perfil salvo)

O parâmetro de bash --normal-work-dist continua existindo e inalterado: perfis
são só uma forma mais fácil/reprodutível de chegar na mesma configuração.

Formato de um perfil (em perfis_endpoints.json):
  {
    "sotelo_4ep": {
      "descricao": "texto livre",
      "endpoints": [ {"work": 1000, "pct": 40}, ... ],   # pct em % (somam ~100)
      "ataque_endpoint": 50000,                           # carga que o ataque mira
      "execucao": { ... }   # OPCIONAL: parâmetros de execução (ver EXEC_KEYS)
    }
  }

Nenhuma dependência pesada: só json/os, para poder ser importado tanto pelo
assistente quanto pelo orquestrador sem puxar pandas/docker.
"""
import json
import os

ARQUIVO_PERFIS = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                              "perfis_endpoints.json")

# Parâmetros de execução que um perfil pode fixar (além do menu de endpoints).
# Mapeiam 1:1 para as flags de bash do main_orchestrator; chave -> flag.
EXEC_KEYS = {
    "normal_rps": "--normal-rps",
    "normal_clients": "--normal-clients",
    "attackers": "--attackers",
    "rps": "--rps",
    "duration": "--duration",
    "attack_start": "--attack-start",
    "pulse_duration": "--pulse-duration",
    # Modelo de custo (Fase 1): footprint declarado e preços (None = sem preço).
    "footprint_vcpu": "--footprint-vcpu",
    "footprint_mem_mib": "--footprint-mem-mib",
    "price_aloc_vcpu_hour": "--price-aloc-vcpu-hour",
    "price_aloc_gib_hour": "--price-aloc-gib-hour",
    "price_cons_core_hour": "--price-cons-core-hour",
    "price_cons_gib_hour": "--price-cons-gib-hour",
}


# --------------------------------------------------------------------------- #
# Validação
# --------------------------------------------------------------------------- #
def validar_endpoints(endpoints):
    """Valida a lista de endpoints. Lança ValueError com mensagem clara se algo
    estiver errado. Retorna a soma das porcentagens (para o chamador avisar/normalizar)."""
    if not endpoints:
        raise ValueError("É preciso ao menos 1 endpoint.")
    works = []
    for i, ep in enumerate(endpoints, 1):
        if "work" not in ep or "pct" not in ep:
            raise ValueError(f"Endpoint {i} precisa ter 'work' e 'pct'.")
        w, p = ep["work"], ep["pct"]
        if not isinstance(w, int) or w <= 0:
            raise ValueError(f"Endpoint {i}: carga (work) deve ser inteiro > 0, veio {w!r}.")
        if not (isinstance(p, (int, float)) and p > 0):
            raise ValueError(f"Endpoint {i}: porcentagem deve ser > 0, veio {p!r}.")
        if w in works:
            raise ValueError(f"Endpoint {i}: carga {w} repetida (cada endpoint deve ter carga única).")
        works.append(w)
    return sum(ep["pct"] for ep in endpoints)


def validar_perfil(perfil):
    """Valida um perfil inteiro (endpoints + ataque_endpoint + execucao). Lança ValueError."""
    validar_endpoints(perfil.get("endpoints", []))
    works = [ep["work"] for ep in perfil["endpoints"]]
    atk = perfil.get("ataque_endpoint")
    if atk is None:
        raise ValueError("Perfil precisa de 'ataque_endpoint' (a carga que o ataque mira).")
    if not isinstance(atk, int) or atk <= 0:
        raise ValueError(f"'ataque_endpoint' deve ser inteiro > 0, veio {atk!r}.")
    if atk not in works:
        # permitido (ataque pode mirar carga fora do menu normal), mas avisamos.
        pass
    exec_cfg = perfil.get("execucao", {})
    for k in exec_cfg:
        if k not in EXEC_KEYS:
            raise ValueError(f"Parâmetro de execução desconhecido: {k!r}. "
                             f"Válidos: {', '.join(EXEC_KEYS)}.")
    return True


# --------------------------------------------------------------------------- #
# Persistência (JSON)
# --------------------------------------------------------------------------- #
def carregar_todos():
    """Lê perfis_endpoints.json (dict nome->perfil). Retorna {} se não existir."""
    if not os.path.exists(ARQUIVO_PERFIS):
        return {}
    with open(ARQUIVO_PERFIS, "r", encoding="utf-8") as f:
        return json.load(f)


def listar_perfis():
    """Nomes dos perfis salvos."""
    return sorted(carregar_todos().keys())


def carregar_perfil(nome):
    """Retorna um perfil pelo nome. Lança KeyError (com lista de disponíveis) se não houver."""
    todos = carregar_todos()
    if nome not in todos:
        disp = ", ".join(sorted(todos)) or "(nenhum)"
        raise KeyError(f"Perfil '{nome}' não encontrado. Disponíveis: {disp}.")
    perfil = todos[nome]
    validar_perfil(perfil)
    return perfil


def salvar_perfil(nome, perfil):
    """Valida e grava/atualiza um perfil em perfis_endpoints.json."""
    validar_perfil(perfil)
    todos = carregar_todos()
    todos[nome] = perfil
    with open(ARQUIVO_PERFIS, "w", encoding="utf-8") as f:
        json.dump(todos, f, indent=2, ensure_ascii=False)
    return ARQUIVO_PERFIS


# --------------------------------------------------------------------------- #
# Conversões (perfil -> DIST / string de CLI / comando)
# --------------------------------------------------------------------------- #
def perfil_para_dist(perfil):
    """Perfil -> lista [(work, fracao), ...] no formato de config.NORMAL_WORK_UNITS_DIST.
    As porcentagens são convertidas para fração (40 -> 0.40). random.choices normaliza,
    então não precisam somar exatamente 1."""
    soma = sum(ep["pct"] for ep in perfil["endpoints"])
    return [(ep["work"], round(ep["pct"] / soma, 6)) for ep in perfil["endpoints"]]


def perfil_para_normal_work_dist(perfil):
    """Perfil -> string aceita por --normal-work-dist (ex.: '1000:0.4,5000:0.3,...')."""
    return ",".join(f"{w}:{frac}" for w, frac in perfil_para_dist(perfil))


def perfil_para_comando(perfil, python="python", script="main_orchestrator.py"):
    """Monta o comando de bash equivalente ao perfil (menu + ataque + execução)."""
    partes = [python, script,
              "--normal-work-dist", perfil_para_normal_work_dist(perfil),
              "--work-units", str(perfil["ataque_endpoint"])]
    for k, flag in EXEC_KEYS.items():
        if k in perfil.get("execucao", {}):
            v = perfil["execucao"][k]
            if v is None:        # preço não definido: não emite a flag (usa o default do config)
                continue
            partes += [flag, str(v)]
    return partes


# --------------------------------------------------------------------------- #
# Aplicação no config (usado pelo orquestrador)
# --------------------------------------------------------------------------- #
def aplicar_no_config(perfil, config):
    """Aplica um perfil nos atributos de config (mix de endpoints + ataque +
    execução). Retorna um resumo em texto. Chamado ANTES das flags explícitas
    do CLI, para que uma flag passada à mão ainda sobrescreva o perfil."""
    validar_perfil(perfil)
    config.NORMAL_WORK_UNITS_DIST = perfil_para_dist(perfil)
    config.NORMAL_WORK_UNITS_MODE = "mix"
    config.ATTACK_WORK_UNITS = perfil["ataque_endpoint"]

    exec_cfg = perfil.get("execucao", {})
    mapa = {
        "normal_rps": "HTTP_NORMAL_RPS_PER_CLIENT",
        "normal_clients": "HTTP_NORMAL_NUM_CLIENTS",
        "attackers": "HTTP_ATTACK_NUM_ATTACKERS",
        "rps": "HTTP_ATTACK_REQUESTS_PER_SECOND_PER_ATTACKER",
        "duration": "SIMULATION_DURATION_SECONDS",
        "attack_start": "ATTACK_START_TIME_SECONDS",
        "pulse_duration": "PULSE_DURATION",
        # Modelo de custo (Fase 1):
        "footprint_vcpu": "FOOTPRINT_VCPU",
        "footprint_mem_mib": "FOOTPRINT_MEM_MIB",
        "price_aloc_vcpu_hour": "PRICE_ALOC_VCPU_HOUR",
        "price_aloc_gib_hour": "PRICE_ALOC_GIB_HOUR",
        "price_cons_core_hour": "PRICE_CONS_CORE_HOUR",
        "price_cons_gib_hour": "PRICE_CONS_GIB_HOUR",
    }
    for k, v in exec_cfg.items():
        setattr(config, mapa[k], v)

    return resumo_perfil(perfil)


# --------------------------------------------------------------------------- #
# Resumo legível
# --------------------------------------------------------------------------- #
def resumo_perfil(perfil):
    """Tabela-resumo em texto (para imprimir no console)."""
    soma = sum(ep["pct"] for ep in perfil["endpoints"])
    linhas = [f"[endpoints] modo MIX ({len(perfil['endpoints'])} endpoints)"]
    atk = perfil["ataque_endpoint"]
    for ep in perfil["endpoints"]:
        marca = "  <- alvo do ataque" if ep["work"] == atk else ""
        pct_norm = 100 * ep["pct"] / soma
        linhas.append(f"  work={ep['work']:<8} peso={pct_norm:5.1f}%{marca}")
    if atk not in [ep["work"] for ep in perfil["endpoints"]]:
        linhas.append(f"  (ataque mira work={atk}, carga FORA do menu normal)")
    linhas.append(f"  soma dos pesos informados = {soma:g}% "
                  + ("OK" if abs(soma - 100) < 1e-6 else "(normalizada automaticamente)"))
    ex = perfil.get("execucao", {})
    if ex:
        # Agregados de tráfego (RPS/cliente × nº), quando os parâmetros existem.
        if "normal_rps" in ex and "normal_clients" in ex:
            agg_n = ex["normal_rps"] * ex["normal_clients"]
            linhas.append(f"[tráfego normal] {ex['normal_rps']:g} RPS/cliente × "
                          f"{ex['normal_clients']} clientes = {agg_n:g} RPS agregado")
        if "rps" in ex and "attackers" in ex:
            agg_a = ex["rps"] * ex["attackers"]
            extra = ""
            if "normal_rps" in ex and "normal_clients" in ex:
                agg_n = ex["normal_rps"] * ex["normal_clients"]
                if agg_n > 0:
                    extra = f"  (≈ {100 * agg_a / agg_n:.1f}% do normal)"
            linhas.append(f"[tráfego ataque] {ex['rps']:g} RPS/atacante × "
                          f"{ex['attackers']} atacantes = {agg_a:g} RPS agregado{extra}")
        # Demais parâmetros (timing) em uma linha.
        outros = {k: v for k, v in ex.items()
                  if k not in ("normal_rps", "normal_clients", "rps", "attackers")}
        if outros:
            linhas.append("[timing] " + ", ".join(f"{k}={v}" for k, v in outros.items()))
    return "\n".join(linhas)
