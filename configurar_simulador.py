"""
configurar_simulador.py — assistente interativo para customizar o tráfego normal
multi-endpoint do simulador (modelo Sotelo Monge 2017 / EDiSON).

Facilita o que hoje exige editar config.py ou montar na mão a string de
--normal-work-dist: pergunta quantos endpoints, quais cargas e quais
porcentagens, qual endpoint o ataque mira, valida tudo, e então:

  1. MOSTRA o comando de bash equivalente (copiar/colar), e
  2. opcionalmente SALVA como perfil nomeado (perfis_endpoints.json), e
  3. opcionalmente RODA a simulação na hora.

A opção de bash (--normal-work-dist / --perfil) continua existindo para testes
automatizados; este assistente é só a via "fácil", não a única.

Uso:  python configurar_simulador.py
"""
import subprocess
import sys

import config
import perfis_endpoints as pe


# --------------------------------------------------------------------------- #
# Helpers de entrada (com validação e repetição até acertar)
# --------------------------------------------------------------------------- #
def _ler_int(msg, minimo=None, padrao=None):
    while True:
        sfx = f" [{padrao}]" if padrao is not None else ""
        txt = input(f"{msg}{sfx}: ").strip()
        if txt == "" and padrao is not None:
            return padrao
        try:
            v = int(txt)
        except ValueError:
            print("  -> digite um número inteiro.")
            continue
        if minimo is not None and v < minimo:
            print(f"  -> deve ser >= {minimo}.")
            continue
        return v


def _ler_float(msg, minimo=None, padrao=None):
    while True:
        sfx = f" [{padrao}]" if padrao is not None else ""
        txt = input(f"{msg}{sfx}: ").strip().replace(",", ".")
        if txt == "" and padrao is not None:
            return padrao
        try:
            v = float(txt)
        except ValueError:
            print("  -> digite um número.")
            continue
        if minimo is not None and v < minimo:
            print(f"  -> deve ser >= {minimo}.")
            continue
        return v


def _sim_nao(msg, padrao=False):
    d = "S/n" if padrao else "s/N"
    txt = input(f"{msg} [{d}]: ").strip().lower()
    if txt == "":
        return padrao
    return txt in ("s", "sim", "y", "yes")


# --------------------------------------------------------------------------- #
# Coleta do menu de endpoints
# --------------------------------------------------------------------------- #
def coletar_endpoints():
    print("\n--- Menu de endpoints do tráfego normal ---")
    n = _ler_int("Quantos endpoints (cargas distintas) o tráfego normal terá?", minimo=1)
    endpoints = []
    works_usados = set()
    for i in range(1, n + 1):
        print(f"\nEndpoint {i} de {n}:")
        while True:
            w = _ler_int(f"  carga (work units, inteiro > 0)", minimo=1)
            if w in works_usados:
                print(f"  -> carga {w} já usada em outro endpoint; escolha outra.")
                continue
            break
        works_usados.add(w)
        p = _ler_float(f"  porcentagem do tráfego (%)", minimo=0.0001)
        endpoints.append({"work": w, "pct": p})

    soma = sum(ep["pct"] for ep in endpoints)
    if abs(soma - 100) > 1e-6:
        print(f"\n  Atenção: as porcentagens somam {soma:g}%, não 100%.")
        if _sim_nao("  Normalizar automaticamente para somar 100%?", padrao=True):
            for ep in endpoints:
                ep["pct"] = round(100 * ep["pct"] / soma, 4)
            print("  -> normalizado.")
        else:
            print("  -> mantido como está (random.choices normaliza os pesos de qualquer forma).")
    return endpoints


def escolher_ataque(endpoints):
    print("\n--- Alvo do ataque ---")
    works = sorted(ep["work"] for ep in endpoints)
    maior = works[-1]
    print("  Cargas disponíveis no menu:", ", ".join(str(w) for w in works))
    print(f"  (o maior endpoint, {maior}, é o alvo típico de um EDoS/W-EDoS)")
    if _sim_nao(f"  Ataque mira o maior endpoint ({maior})?", padrao=True):
        return maior
    print("  Digite a carga que o ataque deve mirar (pode ser uma do menu ou uma carga nova):")
    return _ler_int("  carga do ataque (work units)", minimo=1, padrao=maior)


def coletar_trafego():
    """Volume de tráfego: RPS por cliente/atacante e nº de clientes/atacantes.
    Mostra o AGREGADO (RPS/cliente × nº) dos dois lados. Defaults vêm de config.py
    (Enter mantém o valor atual)."""
    ex = {}
    print("\n--- Tráfego NORMAL (clientes legítimos) ---")
    clients = _ler_int("  Nº de clientes normais (--normal-clients)",
                       minimo=1, padrao=config.HTTP_NORMAL_NUM_CLIENTS)
    rps_cli = _ler_float("  RPS POR CLIENTE (--normal-rps)",
                         minimo=0.0, padrao=float(config.HTTP_NORMAL_RPS_PER_CLIENT))
    agg_normal = rps_cli * clients
    print(f"  => agregado normal = {rps_cli:g} RPS/cliente × {clients} clientes "
          f"= {agg_normal:g} RPS totais")
    ex["normal_clients"] = clients
    ex["normal_rps"] = rps_cli

    print("\n--- Tráfego de ATAQUE ---")
    attackers = _ler_int("  Nº de atacantes (--attackers)",
                         minimo=0, padrao=config.HTTP_ATTACK_NUM_ATTACKERS)
    rps_atk = _ler_float("  RPS POR ATACANTE (--rps)",
                         minimo=0.0, padrao=float(config.HTTP_ATTACK_REQUESTS_PER_SECOND_PER_ATTACKER))
    agg_atk = rps_atk * attackers
    print(f"  => agregado do ataque = {rps_atk:g} RPS/atacante × {attackers} atacantes "
          f"= {agg_atk:g} RPS totais")
    if agg_normal > 0:
        print(f"  => intensidade do ataque ≈ {100 * agg_atk / agg_normal:.1f}% do tráfego normal agregado")
    ex["attackers"] = attackers
    ex["rps"] = rps_atk
    return ex


def coletar_timing():
    """Duração e janela do ataque (opcional)."""
    ex = {}
    print("\n--- Duração e timing (opcional) ---")
    if not _sim_nao("Definir duração/timing do ataque?", padrao=False):
        print("  -> usando os valores atuais de config.py (duração, início e janela do ataque).")
        return ex
    ex["duration"] = _ler_int("  Duração total da simulação em s (--duration)",
                              minimo=1, padrao=config.SIMULATION_DURATION_SECONDS)
    ex["attack_start"] = _ler_int("  Início do ataque em s (--attack-start)",
                                  minimo=0, padrao=config.ATTACK_START_TIME_SECONDS)
    ex["pulse_duration"] = _ler_int("  Duração da janela de ataque em s (--pulse-duration)",
                                    minimo=0, padrao=config.PULSE_DURATION)
    return ex


def coletar_custo():
    """Modelo de custo (Fase 1): footprint declarado por instância e preços
    opcionais (alocação x consumo). Tudo opcional."""
    ex = {}
    print("\n--- Modelo de custo (opcional) ---")
    if not _sim_nao("Personalizar footprint/preços do modelo de custo?", padrao=False):
        print("  -> usando os valores atuais de config.py (footprint declarado; preços).")
        return ex
    ex["footprint_vcpu"] = _ler_float("  vCPU declarados por instância (--footprint-vcpu)",
                                      minimo=0.0, padrao=float(config.FOOTPRINT_VCPU))
    ex["footprint_mem_mib"] = _ler_float("  Memória declarada por instância em MiB (--footprint-mem-mib)",
                                         minimo=0.0, padrao=float(config.FOOTPRINT_MEM_MIB))
    if _sim_nao("  Definir preços (para custo em dinheiro)?", padrao=False):
        ex["price_aloc_vcpu_hour"] = _ler_float("    preço por vCPU·h alocado (--price-aloc-vcpu-hour)", minimo=0.0)
        ex["price_aloc_gib_hour"] = _ler_float("    preço por GiB·h alocado (--price-aloc-gib-hour)", minimo=0.0)
        ex["price_cons_core_hour"] = _ler_float("    preço por núcleo·h usado (--price-cons-core-hour)", minimo=0.0)
        ex["price_cons_gib_hour"] = _ler_float("    preço por GiB·h usado (--price-cons-gib-hour)", minimo=0.0)
    return ex


# --------------------------------------------------------------------------- #
# Fluxo principal
# --------------------------------------------------------------------------- #
def main():
    print("=" * 64)
    print(" Assistente de customização do simulador EDoS (multi-endpoint)")
    print("=" * 64)

    existentes = pe.listar_perfis()
    if existentes:
        print("\nPerfis já salvos:", ", ".join(existentes))

    endpoints = coletar_endpoints()
    ataque = escolher_ataque(endpoints)
    execucao = coletar_trafego()
    execucao.update(coletar_timing())
    execucao.update(coletar_custo())

    perfil = {"endpoints": endpoints, "ataque_endpoint": ataque}
    if execucao:
        perfil["execucao"] = execucao

    # valida antes de mostrar nada
    try:
        pe.validar_perfil(perfil)
    except ValueError as e:
        print(f"\nConfiguração inválida: {e}")
        sys.exit(1)

    print("\n" + "=" * 64)
    print("Resumo da configuração:")
    print(pe.resumo_perfil(perfil))
    print("=" * 64)

    comando = pe.perfil_para_comando(perfil)
    print("\nComando de bash equivalente (copiar/colar):\n")
    print("  " + " ".join(comando))

    # salvar perfil?
    print()
    if _sim_nao("Salvar como perfil nomeado (para reusar com --perfil)?", padrao=False):
        nome = input("  Nome do perfil (kebab-case, ex.: sotelo_4ep): ").strip()
        if nome:
            if execucao == {} or not _sim_nao("  Adicionar uma descrição?", padrao=False):
                pass
            else:
                perfil["descricao"] = input("  Descrição: ").strip()
            caminho = pe.salvar_perfil(nome, perfil)
            print(f"  -> salvo em {caminho} como '{nome}'.")
            print(f"     Reusar depois com:  python main_orchestrator.py --perfil {nome}")

    # rodar agora?
    print()
    if _sim_nao("Rodar a simulação agora com esta configuração?", padrao=False):
        print("\nExecutando:\n  " + " ".join(comando) + "\n")
        try:
            subprocess.run([sys.executable] + comando[1:], check=False)
        except KeyboardInterrupt:
            print("\nInterrompido pelo usuário.")
    else:
        print("\nOK. Use o comando acima quando quiser rodar.")


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\nCancelado.")
