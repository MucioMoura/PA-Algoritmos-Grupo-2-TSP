# ==============================================================================
# ARQUIVO DA PESSOA 2 - BRANCH AND BOUND
# ==============================================================================
# INSTRUÇÕES PARA A PESSOA 2:
# 1. NÃO altere o nome da função 'resolver_branch_and_bound(matriz, origem=0)'.
# 2. NÃO altere a linha final do 'return'.
# 3. Apague o código provisório entre as linhas pontilhadas e cole a sua lógica.
# ==============================================================================

import json
import os
import shutil
import subprocess
import sys

_PASTA = os.path.dirname(os.path.abspath(__file__))
_CODIGO_CPP = os.path.join(_PASTA, "branch_and_bound.cpp")
_EXECUTAVEL = os.path.join(_PASTA, "branch_and_bound" + (".exe" if os.name == "nt" else ""))

_AMBIENTE = os.environ.copy()
if os.name == "nt":
    _AMBIENTE["PATH"] = r"C:\msys64\ucrt64\bin;C:\msys64\mingw64\bin;" + _AMBIENTE.get("PATH", "")


def _compilar_cpp():
    if os.path.exists(_EXECUTAVEL) and os.path.getmtime(_EXECUTAVEL) >= os.path.getmtime(_CODIGO_CPP):
        return

    candidatos = [
        shutil.which("g++"),
        r"C:\msys64\ucrt64\bin\g++.exe",
        r"C:\msys64\mingw64\bin\g++.exe",
        r"C:\mingw64\bin\g++.exe",
        r"C:\MinGW\bin\g++.exe",
    ]
    gpp = next((c for c in candidatos if c and os.path.exists(c)), None)
    if gpp is None:
        raise FileNotFoundError("compilador g++ não encontrado")

    comando = [gpp, "-std=c++11", "-O3", _CODIGO_CPP, "-o", _EXECUTAVEL]
    if os.name == "nt":
        comando += ["-static-libgcc", "-static-libstdc++"]
    processo = subprocess.run(comando, env=_AMBIENTE, text=True, capture_output=True)
    if processo.returncode != 0:
        raise RuntimeError(f"erro na compilação: {processo.stderr.strip()}")


# compila aqui pra não contar no tempo do main.py
_erro_compilacao = None
try:
    _compilar_cpp()
except Exception as erro:
    _erro_compilacao = erro


def _resolver_em_cpp(matriz, origem):
    if _erro_compilacao is not None:
        raise _erro_compilacao

    linhas = [f"{len(matriz)} {origem}"] + [" ".join(map(str, linha)) for linha in matriz]
    processo = subprocess.run(
        [_EXECUTAVEL], input="\n".join(linhas) + "\n",
        env=_AMBIENTE, text=True, capture_output=True
    )
    if processo.returncode != 0:
        raise RuntimeError(processo.stderr.strip() or f"código de saída {processo.returncode}")

    dados = json.loads(processo.stdout)
    return dados["rota"], dados["custo"], dados["estados"]


def _resolver_em_python(matriz, origem):
    # usado se o C++ não funcionar
    n = len(matriz)
    visitados = [False] * n
    visitados[origem] = True

    melhor_custo = float('inf')
    melhor_rota = []
    estados_explorados = 0

    def calcular_limite_inferior(atual, custo):
        restantes = [c for c in range(n) if not visitados[c]]
        if not restantes:
            return custo + matriz[atual][origem]

        linhas = [atual] + restantes
        colunas = [origem] + restantes

        def permitida(de, para):
            return de != para and not (de == atual and para == origem)

        menor_saida = {
            de: min(matriz[de][para] for para in colunas if permitida(de, para))
            for de in linhas
        }
        menores_sobras = [
            min(matriz[de][para] - menor_saida[de] for de in linhas if permitida(de, para))
            for para in colunas
        ]
        return custo + sum(menor_saida.values()) + sum(menores_sobras)

    def explorar(atual, custo, rota):
        nonlocal melhor_custo, melhor_rota, estados_explorados
        estados_explorados += 1

        if len(rota) == n:
            total = custo + matriz[atual][origem]
            if total < melhor_custo:
                melhor_custo = total
                melhor_rota = rota + [origem]
            return

        filhos = []
        for prox in range(n):
            if not visitados[prox]:
                novo_custo = custo + matriz[atual][prox]
                visitados[prox] = True
                filhos.append((calcular_limite_inferior(prox, novo_custo), prox, novo_custo))
                visitados[prox] = False
        filhos.sort()

        # poda
        for limite, prox, novo_custo in filhos:
            if limite >= melhor_custo:
                break
            visitados[prox] = True
            explorar(prox, novo_custo, rota + [prox])
            visitados[prox] = False

    explorar(origem, 0, [origem])

    return melhor_rota, melhor_custo, estados_explorados


# <--- NÃO MEXA NESTA LINHA
def resolver_branch_and_bound(matriz, origem=0):
    """
    Entrada recebida automaticamente do sistema:
      - matriz: lista de listas com as distâncias (ex: [[0, 120, ...], ...])
      - origem: índice inteiro da cidade inicial (ex: 0)

    Saída obrigatória (3 valores nessa exata ordem):
      - melhor_rota: lista de índices da rota completa (ex: [0, 1, 2, 5, 4, 3, 0])
      - melhor_custo: número (int ou float) com a soma das distâncias (ex: 2700)
      - estados_explorados: número inteiro de nós avaliados (ex: 85)
    """

    # vvvvvvvv APAGUE DAQUI PARA BAIXO E COLE O SEU CÓDIGO AQUI vvvvvvvv

    # tenta rodar em C++, se der erro usa o Python
    try:
        melhor_rota, melhor_custo, estados_explorados = _resolver_em_cpp(matriz, origem)
    except Exception as erro:
        print(f"[AVISO] Branch and Bound em Python, sem o C++ ({erro})", file=sys.stderr)
        melhor_rota, melhor_custo, estados_explorados = _resolver_em_python(matriz, origem)

    # ^^^^^^^^ APAGUE ATÉ AQUI (MANTENHA O RETURN ABAIXO INTACTO) ^^^^^^^^

    # <--- NÃO MEXA NESTA LINHA (apenas garanta que suas variáveis têm esses 3 nomes)
    return melhor_rota, melhor_custo, estados_explorados