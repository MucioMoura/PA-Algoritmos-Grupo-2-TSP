"""
PESSOA 4 - Testes e analise de desempenho (TSP: Backtracking x Branch and Bound)

Como rodar (a partir da raiz do projeto):
    pip install matplotlib
    python pessoa4_testes/benchmark.py            # roda tudo (n = 5..12)
    python pessoa4_testes/benchmark.py --max-n 10 # mais rapido

O que faz:
  1. Gera os conjuntos de dados (pequeno e medio) em pessoa4_testes/datasets/
     (formato JSON igual ao de data/matriz_base.json, entao o main.py tambem le).
  2. Executa os DOIS executaveis C++ diretamente com a mesma entrada, medindo o
     tempo interno de cada um (justo: sem o custo de abrir processo do main.py).
  3. Valida: rota valida, custo da rota == custo informado, os dois algoritmos
     acham o mesmo custo e (para n <= 9) esse custo bate com forca bruta independente.
  4. Salva resultados em CSV/JSON, graficos PNG e o relatorio relatorio_testes.md.
"""
import argparse
import csv
import itertools
import json
import os
import platform
import random
import shutil
import statistics
import subprocess
import sys

PASTA = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.abspath(os.path.join(PASTA, ".."))
DATASETS = os.path.join(PASTA, "datasets")
GRAFICOS = os.path.join(PASTA, "graficos")

ALGORITMOS = {
    "backtracking": os.path.join(RAIZ, "pessoa1_backtracking", "backtracking"),
    "branch_and_bound": os.path.join(RAIZ, "pessoa2_branch_and_bound", "branch_and_bound"),
}
FONTES = {
    "backtracking": os.path.join(RAIZ, "pessoa1_backtracking", "backtracking.cpp"),
    "branch_and_bound": os.path.join(RAIZ, "pessoa2_branch_and_bound", "branch_and_bound.cpp"),
}
EXT = ".exe" if platform.system() == "Windows" else ""

SEMENTE = 2026
INSTANCIAS_POR_TAMANHO = 5     # matrizes aleatorias diferentes por tamanho
REPETICOES_TEMPO = 5           # execucoes por instancia; usa a mediana do tempo
LIMITE_FORCA_BRUTA = 9         # n maximo conferido com forca bruta (8! = 40320 rotas)
TAMANHOS_PEQUENO = [5, 6, 7, 8]
TAMANHOS_MEDIO = [9, 10, 11, 12]

# coordenadas aproximadas so para desenhar a rota (os custos do trabalho sao sinteticos)
COORDS = {
    "A": (-48.95, -16.33), "B": (-47.88, -15.79), "G": (-49.25, -16.68),
    "C": (-56.10, -15.60), "M": (-54.62, -20.47), "D": (-54.81, -22.22),
}
NOMES = {"A": "Anápolis", "B": "Brasília", "G": "Goiânia",
         "C": "Cuiabá", "M": "Campo Grande", "D": "Dourados"}


# ----------------------------------------------------------------- compilacao
def achar_gpp():
    for c in [shutil.which("g++"), r"C:\msys64\ucrt64\bin\g++.exe",
              r"C:\msys64\mingw64\bin\g++.exe", r"C:\mingw64\bin\g++.exe",
              r"C:\MinGW\bin\g++.exe"]:
        if c and os.path.exists(c):
            return c
    sys.exit("g++ nao encontrado. Instale o MSYS2/MinGW (Windows) ou build-essential (Linux).")


def garantir_executaveis():
    env = os.environ.copy()
    if platform.system() == "Windows":
        env["PATH"] = r"C:\msys64\ucrt64\bin;C:\msys64\mingw64\bin;" + env.get("PATH", "")
    for nome, exe in ALGORITMOS.items():
        exe_ext = exe + EXT
        ALGORITMOS[nome] = exe_ext
        if os.path.exists(exe_ext) and os.path.getmtime(exe_ext) >= os.path.getmtime(FONTES[nome]):
            continue
        print(f"Compilando {nome}...")
        cmd = [achar_gpp(), "-std=c++11", "-O3", FONTES[nome], "-o", exe_ext]
        if platform.system() == "Windows":
            cmd += ["-static-libgcc", "-static-libstdc++"]
        r = subprocess.run(cmd, env=env, text=True, capture_output=True)
        if r.returncode != 0:
            sys.exit(f"Erro compilando {nome}:\n{r.stderr}")


# ------------------------------------------------------------------- datasets
def gerar_matriz(n, rng):
    """Matriz simetrica de inteiros 50..1000 (custos sinteticos, como no enunciado)."""
    m = [[0] * n for _ in range(n)]
    for i in range(n):
        for j in range(i):
            m[i][j] = m[j][i] = rng.randint(50, 1000)
    return m


def salvar_dataset(caminho, matriz):
    n = len(matriz)
    codigos = [chr(ord("A") + i) for i in range(n)]
    dados = {"origem": codigos[0],
             "cidades": {c: f"Hub {c}" for c in codigos},
             "codigos": codigos, "matriz": matriz}
    with open(caminho, "w", encoding="utf-8") as f:
        json.dump(dados, f, ensure_ascii=False)
        f.write("\n")


def montar_instancias():
    """Devolve lista de dicts: nome, categoria, n, matriz."""
    os.makedirs(DATASETS, exist_ok=True)
    rng = random.Random(SEMENTE)
    instancias = []

    with open(os.path.join(RAIZ, "data", "matriz_base.json"), encoding="utf-8") as f:
        base = json.load(f)
    instancias.append({"nome": "matriz_base", "categoria": "pequeno",
                       "n": len(base["matriz"]), "matriz": base["matriz"],
                       "codigos": base["codigos"]})

    for categoria, tamanhos in (("pequeno", TAMANHOS_PEQUENO), ("medio", TAMANHOS_MEDIO)):
        for n in tamanhos:
            for k in range(1, INSTANCIAS_POR_TAMANHO + 1):
                nome = f"{categoria}_n{n:02d}_{k}"
                m = gerar_matriz(n, rng)
                salvar_dataset(os.path.join(DATASETS, nome + ".json"), m)
                instancias.append({"nome": nome, "categoria": categoria, "n": n, "matriz": m,
                                   "codigos": [chr(ord("A") + i) for i in range(n)]})
    return instancias


# ------------------------------------------------------------------ execucao
def executar(nome_alg, matriz, origem=0):
    entrada = f"{len(matriz)} {origem}\n" + "\n".join(" ".join(map(str, l)) for l in matriz) + "\n"
    r = subprocess.run([ALGORITMOS[nome_alg]], input=entrada, text=True,
                       capture_output=True, check=True)
    return json.loads(r.stdout)


def forca_bruta(m, origem=0):
    n = len(m)
    if n == 1:
        return 0
    outros = [i for i in range(n) if i != origem]
    melhor = None
    for p in itertools.permutations(outros):
        c = m[origem][p[0]] + sum(m[p[i]][p[i + 1]] for i in range(len(p) - 1)) + m[p[-1]][origem]
        melhor = c if melhor is None or c < melhor else melhor
    return melhor


def validar_rota(rota, matriz, custo, origem=0):
    n = len(matriz)
    if rota[0] != origem or rota[-1] != origem or len(rota) != n + 1:
        return False
    if sorted(rota[:-1]) != list(range(n)):
        return False
    return sum(matriz[rota[i]][rota[i + 1]] for i in range(n)) == custo


def testar_instancia(inst):
    m, n = inst["matriz"], inst["n"]
    saida = {}
    for alg in ALGORITMOS:
        tempos = []
        for _ in range(REPETICOES_TEMPO):
            r = executar(alg, m)
            tempos.append(r["tempo_ms"])
        r["tempo_ms"] = statistics.median(tempos)
        saida[alg] = r

    bt, bb = saida["backtracking"], saida["branch_and_bound"]
    ref = forca_bruta(m) if n <= LIMITE_FORCA_BRUTA else None
    checks = {
        "rotas_validas": validar_rota(bt["rota"], m, bt["custo"]) and validar_rota(bb["rota"], m, bb["custo"]),
        "mesmo_custo": bt["custo"] == bb["custo"],
        "bate_forca_bruta": None if ref is None else (ref == bt["custo"] == bb["custo"]),
        "mesma_rota": bt["rota"] == bb["rota"],
    }
    return saida, checks


# --------------------------------------------------------------------- saida
def codigos_rota(rota, codigos):
    return "-".join(codigos[i] for i in rota)


def gravar_resultados(instancias, resultados):
    linhas = []
    for inst, (saida, checks) in zip(instancias, resultados):
        bt, bb = saida["backtracking"], saida["branch_and_bound"]
        linhas.append({
            "instancia": inst["nome"], "categoria": inst["categoria"], "n": inst["n"],
            "custo_otimo": bb["custo"],
            "rota_bt": codigos_rota(bt["rota"], inst["codigos"]),
            "rota_bb": codigos_rota(bb["rota"], inst["codigos"]),
            "estados_bt": bt["estados"], "estados_bb": bb["estados"],
            "podas_bb": bb["podas"], "limites_calculados_bb": bb["limites_calculados"],
            "rotas_completas_bt": bt["rotas_avaliadas"], "rotas_completas_bb": bb["rotas_avaliadas"],
            "tempo_bt_ms": round(bt["tempo_ms"], 6), "tempo_bb_ms": round(bb["tempo_ms"], 6),
            "reducao_estados_pct": round(100 * (1 - bb["estados"] / bt["estados"]), 2),
            "rotas_validas": checks["rotas_validas"], "mesmo_custo": checks["mesmo_custo"],
            "bate_forca_bruta": checks["bate_forca_bruta"], "mesma_rota": checks["mesma_rota"],
        })
    campos = list(linhas[0].keys())
    with open(os.path.join(PASTA, "resultados_testes.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=campos)
        w.writeheader()
        w.writerows(linhas)
    with open(os.path.join(PASTA, "resultados_testes.json"), "w", encoding="utf-8") as f:
        json.dump(linhas, f, indent=2, ensure_ascii=False)
    return linhas


def agregar(linhas):
    """Medias por tamanho (so instancias aleatorias; a matriz_base fica separada)."""
    por_n = {}
    for l in linhas:
        if l["instancia"] == "matriz_base":
            continue
        por_n.setdefault(l["n"], []).append(l)
    agg = []
    for n in sorted(por_n):
        g = por_n[n]
        mean = lambda k: statistics.mean(x[k] for x in g)
        agg.append({
            "n": n, "categoria": g[0]["categoria"], "instancias": len(g),
            "estados_bt": mean("estados_bt"), "estados_bb": mean("estados_bb"),
            "estados_bb_min": min(x["estados_bb"] for x in g),
            "estados_bb_max": max(x["estados_bb"] for x in g),
            "tempo_bt_ms": mean("tempo_bt_ms"), "tempo_bb_ms": mean("tempo_bb_ms"),
            "reducao_pct": mean("reducao_estados_pct"),
        })
    return agg


def graficos(linhas, agg):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    os.makedirs(GRAFICOS, exist_ok=True)
    COR_BT, COR_BB = "#c0392b", "#1f77b4"
    ns = [a["n"] for a in agg]

    def estilo(ax, titulo, ylabel):
        ax.set_title(titulo, fontsize=12, fontweight="bold")
        ax.set_xlabel("Número de cidades (n)")
        ax.set_ylabel(ylabel)
        ax.set_xticks(ns)
        ax.grid(True, alpha=0.3)
        ax.legend()

    # 1) estados explorados (log)
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.plot(ns, [a["estados_bt"] for a in agg], "o-", color=COR_BT, label="Backtracking")
    ax.plot(ns, [a["estados_bb"] for a in agg], "s-", color=COR_BB, label="Branch and Bound")
    ax.fill_between(ns, [a["estados_bb_min"] for a in agg], [a["estados_bb_max"] for a in agg],
                    color=COR_BB, alpha=0.15, label="B&B (mín–máx das instâncias)")
    ax.set_yscale("log")
    estilo(ax, "Estados explorados por tamanho da instância (escala log)", "Estados explorados (média)")
    fig.tight_layout(); fig.savefig(os.path.join(GRAFICOS, "estados_explorados.png"), dpi=150); plt.close(fig)

    # 2) tempo (log)
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.plot(ns, [a["tempo_bt_ms"] for a in agg], "o-", color=COR_BT, label="Backtracking")
    ax.plot(ns, [a["tempo_bb_ms"] for a in agg], "s-", color=COR_BB, label="Branch and Bound")
    ax.set_yscale("log")
    estilo(ax, "Tempo de execução por tamanho da instância (escala log)", "Tempo interno do C++ (ms, média)")
    fig.tight_layout(); fig.savefig(os.path.join(GRAFICOS, "tempo_execucao.png"), dpi=150); plt.close(fig)

    # 3) reducao de estados
    fig, ax = plt.subplots(figsize=(8, 5))
    barras = ax.bar([str(n) for n in ns], [a["reducao_pct"] for a in agg], color=COR_BB)
    for b, a in zip(barras, agg):
        ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.3, f"{a['reducao_pct']:.2f}%",
                ha="center", fontsize=9)
    ax.set_ylim(0, 105)
    ax.set_title("Redução de estados do Branch and Bound em relação ao Backtracking", fontsize=12, fontweight="bold")
    ax.set_xlabel("Número de cidades (n)"); ax.set_ylabel("Redução (%)"); ax.grid(True, axis="y", alpha=0.3)
    fig.tight_layout(); fig.savefig(os.path.join(GRAFICOS, "reducao_estados.png"), dpi=150); plt.close(fig)

    # 4) rota otima da matriz base
    base = next(l for l in linhas if l["instancia"] == "matriz_base")
    rota = base["rota_bb"].split("-")
    fig, ax = plt.subplots(figsize=(7, 7))
    for cod, (x, y) in COORDS.items():
        ax.scatter(x, y, s=140, color="#2c3e50", zorder=3)
        ax.annotate(f"{cod} – {NOMES[cod]}", (x, y), textcoords="offset points", xytext=(8, 8), fontsize=10)
    for i in range(len(rota) - 1):
        x0, y0 = COORDS[rota[i]]; x1, y1 = COORDS[rota[i + 1]]
        ax.annotate("", xy=(x1, y1), xytext=(x0, y0),
                    arrowprops=dict(arrowstyle="->", color=COR_BB, lw=1.8, shrinkA=8, shrinkB=8))
    ax.set_title(f"Rota ótima – matriz base (custo {base['custo_otimo']})\n" + " → ".join(rota) +
                 "\n(posições aproximadas; custos do enunciado são sintéticos)", fontsize=11)
    ax.set_xlabel("Longitude"); ax.set_ylabel("Latitude"); ax.grid(True, alpha=0.3)
    ax.set_xlim(-58, -46); ax.set_ylim(-23.5, -14.5)
    fig.tight_layout(); fig.savefig(os.path.join(GRAFICOS, "rota_otima_matriz_base.png"), dpi=150); plt.close(fig)


def fmt(x):
    return f"{x:,.0f}".replace(",", ".")


def relatorio(linhas, agg, max_n):
    base = next(l for l in linhas if l["instancia"] == "matriz_base")
    todas_ok = all(l["rotas_validas"] and l["mesmo_custo"] for l in linhas)
    fb = [l for l in linhas if l["bate_forca_bruta"] is not None]
    fb_ok = all(l["bate_forca_bruta"] for l in fb)
    mesma_rota = sum(1 for l in linhas if l["mesma_rota"])
    ult = agg[-1]
    cruz = next((a["n"] for a in agg if a["tempo_bb_ms"] < a["tempo_bt_ms"]), None)
    txt_cruz = (f"A partir de n = {cruz} o B&B passou a ser mais rápido que o Backtracking nesta máquina"
                if cruz else "Nesta máquina o B&B não chegou a ser mais rápido nos tamanhos testados")

    L = []
    L.append("# Relatório de Testes e Análise de Desempenho – TSP (Backtracking × Branch and Bound)\n")
    L.append("Responsável: Pessoa 4. Gerado automaticamente por `pessoa4_testes/benchmark.py` "
             "(os números abaixo vêm de `resultados_testes.csv`).\n")
    L.append("## 1. Metodologia\n")
    L.append(f"- **Conjuntos de dados:** a matriz base do enunciado (6 cidades) + matrizes aleatórias simétricas "
             f"com custos inteiros de 50 a 1000, sementes fixas (`{SEMENTE}`), {INSTANCIAS_POR_TAMANHO} instâncias por tamanho. "
             f"**Pequeno:** n = {TAMANHOS_PEQUENO[0]} a {TAMANHOS_PEQUENO[-1]}. **Médio:** n = {TAMANHOS_MEDIO[0]} a {min(TAMANHOS_MEDIO[-1], max_n)}. "
             "Os arquivos estão em `pessoa4_testes/datasets/` (mesmo formato JSON do `main.py`).")
    L.append("- **Mesmos dados nos dois algoritmos**, cidade de origem = índice 0 (A).")
    L.append(f"- **Tempo:** lido do campo `tempo_ms` que cada executável C++ mede por dentro (`steady_clock`), "
             f"mediana de {REPETICOES_TEMPO} execuções por instância. Isso exclui o custo de abrir o processo, "
             "que no `main.py` só é incluído no Branch and Bound (ver seção 5).")
    L.append("- **Estados explorados:** número de chamadas recursivas, incluindo a origem, com o mesmo critério nos dois algoritmos.")
    L.append(f"- **Validações automáticas:** (a) a rota começa e termina na origem e visita todas as cidades uma vez; "
             f"(b) a soma dos custos da rota é igual ao custo informado; (c) os dois algoritmos encontram o mesmo custo; "
             f"(d) para n ≤ {LIMITE_FORCA_BRUTA}, o custo também é igual ao de uma força bruta independente em Python.\n")
    L.append("## 2. Matriz base do enunciado (6 cidades)\n")
    L.append("| | Backtracking | Branch and Bound |\n|---|---:|---:|")
    L.append(f"| Rota | {base['rota_bt']} | {base['rota_bb']} |")
    L.append(f"| Custo | {base['custo_otimo']} | {base['custo_otimo']} |")
    L.append(f"| Estados explorados | {fmt(base['estados_bt'])} | {fmt(base['estados_bb'])} |")
    L.append(f"| Rotas completas avaliadas | {base['rotas_completas_bt']} | {base['rotas_completas_bb']} |")
    L.append(f"| Tempo (ms) | {base['tempo_bt_ms']:.4f} | {base['tempo_bb_ms']:.4f} |")
    L.append(f"\nRedução de estados do B&B: **{base['reducao_estados_pct']:.2f}%**. "
             f"Rota ótima: " + " → ".join(NOMES[c] for c in base["rota_bb"].split("-")) + ".\n")
    L.append("![Rota ótima](graficos/rota_otima_matriz_base.png)\n")
    L.append("## 3. Resultados por tamanho (média das instâncias aleatórias)\n")
    L.append("| n | Categoria | Estados BT | Estados B&B (média) | B&B mín–máx | Redução | Tempo BT (ms) | Tempo B&B (ms) |\n|---:|---|---:|---:|---:|---:|---:|---:|")
    for a in agg:
        L.append(f"| {a['n']} | {a['categoria']} | {fmt(a['estados_bt'])} | {fmt(a['estados_bb'])} | "
                 f"{fmt(a['estados_bb_min'])}–{fmt(a['estados_bb_max'])} | {a['reducao_pct']:.3f}% | "
                 f"{a['tempo_bt_ms']:.4f} | {a['tempo_bb_ms']:.4f} |")
    L.append("\n![Estados](graficos/estados_explorados.png)\n")
    L.append("![Tempo](graficos/tempo_execucao.png)\n")
    L.append("![Redução](graficos/reducao_estados.png)\n")
    L.append("## 4. Verificação de corretude\n")
    L.append(f"- Instâncias testadas: **{len(linhas)}**. Rotas válidas e custo da rota = custo informado em todas: "
             f"**{'sim' if all(l['rotas_validas'] for l in linhas) else 'NÃO'}**.")
    L.append(f"- Os dois algoritmos encontraram o **mesmo custo ótimo** em todas: **{'sim' if all(l['mesmo_custo'] for l in linhas) else 'NÃO'}**.")
    L.append(f"- Conferência com força bruta independente ({len(fb)} instâncias com n ≤ {LIMITE_FORCA_BRUTA}): **{'todas batem' if fb_ok else 'HÁ DIVERGÊNCIA'}**.")
    L.append(f"- A **rota** (sequência de cidades) foi idêntica nos dois em {mesma_rota} de {len(linhas)} instâncias. "
             "Quando há empate de custo, o Branch and Bound descarta o empate (`LI >= melhor`) e pode devolver outra rota "
             "de mesmo custo; isso não é erro.\n")
    L.append("## 5. Análise comparativa\n")
    L.append(f"**Estados explorados.** O Backtracking varre todas as permutações, então cresce como (n−1)!: "
             f"{fmt(agg[0]['estados_bt'])} estados com n = {agg[0]['n']} e {fmt(ult['estados_bt'])} com n = {ult['n']}. "
             f"O Branch and Bound explorou em média {fmt(ult['estados_bb'])} estados com n = {ult['n']} "
             f"(redução de {min(ult['reducao_pct'], 99.999):.3f}%, arredondado). O ganho aumenta com n porque cada poda elimina uma subárvore inteira, "
             "e as subárvores ficam maiores quanto mais cedo a poda acontece.\n")
    L.append("**Tempo.** Nas instâncias pequenas os dois terminam em microssegundos, e o Backtracking pode até ser mais rápido: "
             "cada nó do B&B custa mais, pois calcula o limite inferior (redução de linhas e colunas) de todos os filhos. "
             f"{txt_cruz}: a poda compensa esse custo e a diferença cresce até ordens de grandeza "
             f"(com n = {ult['n']}: {ult['tempo_bt_ms']:.2f} ms contra {ult['tempo_bb_ms']:.3f} ms).\n")
    L.append("**Variação do B&B.** A quantidade de podas depende da matriz: a faixa mín–máx da tabela mostra que instâncias "
             "do mesmo tamanho podem diferir bastante. O Backtracking, ao contrário, explora sempre exatamente o mesmo número "
             "de estados para um dado n. Por isso o B&B tem pior caso ainda fatorial, O(n!), mas na prática costuma ficar muito abaixo.\n")
    L.append("**Cuidado ao comparar tempos no `main.py`.** O Backtracking mostra o tempo medido dentro do C++, enquanto o B&B "
             "mostra o tempo da chamada inteira (abrir o executável, enviar a matriz, ler o JSON), alguns milissegundos. "
             "Por isso, na tela do `main.py`, o B&B aparece mais lento mesmo com muito menos estados. "
             "Neste relatório os dois tempos são medidos do mesmo jeito.\n")
    L.append("**Limitações.** Só testamos matrizes simétricas aleatórias com n ≤ "
             f"{max_n}; para n maior o Backtracking fica inviável (n = 13 já passa de 1 bilhão de estados). "
             "Em um Windows com g++ antigo o relógio avança em passos de ~1 ms, o que distorce os tempos muito pequenos.\n")
    L.append("## 6. Conclusão\n")
    L.append("Os dois algoritmos são **exatos** e produziram o mesmo custo ótimo em todos os testes (conferido com força bruta). "
             "O Branch and Bound reduz drasticamente os estados explorados e vence em tempo assim que o problema deixa de ser trivial, "
             "mas seu pior caso continua fatorial; já o Backtracking é mais simples e só serve para instâncias pequenas.\n")
    L.append("## 7. Arquivos gerados\n")
    L.append("- `resultados_testes.csv` / `resultados_testes.json`: uma linha por instância.\n"
             "- `graficos/*.png`: estados, tempo, redução e rota ótima.\n"
             "- `datasets/*.json`: conjuntos de teste (reutilizáveis no `main.py`: `python pessoa3_integracao/main.py pessoa4_testes/datasets/medio_n10_1.json`).\n"
             "- Para reproduzir: `python pessoa4_testes/benchmark.py`.")
    with open(os.path.join(PASTA, "relatorio_testes.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")
    return todas_ok and fb_ok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-n", type=int, default=12, help="maior numero de cidades a testar (padrao 12)")
    args = ap.parse_args()
    global TAMANHOS_MEDIO
    TAMANHOS_MEDIO = [n for n in TAMANHOS_MEDIO if n <= args.max_n]

    garantir_executaveis()
    instancias = montar_instancias()
    resultados = []
    for i, inst in enumerate(instancias, 1):
        saida, checks = testar_instancia(inst)
        resultados.append((saida, checks))
        bt, bb = saida["backtracking"], saida["branch_and_bound"]
        ok = "OK " if checks["rotas_validas"] and checks["mesmo_custo"] and checks["bate_forca_bruta"] is not False else "ERRO"
        print(f"[{i:2d}/{len(instancias)}] {inst['nome']:<16} n={inst['n']:<2} custo={bb['custo']:<5} "
              f"estados BT={bt['estados']:<10} B&B={bb['estados']:<5} {ok}")
    linhas = gravar_resultados(instancias, resultados)
    agg = agregar(linhas)
    graficos(linhas, agg)
    tudo_ok = relatorio(linhas, agg, args.max_n)
    print("\nTudo validado." if tudo_ok else "\nATENCAO: houve divergencia, veja o CSV.")
    print("Arquivos em pessoa4_testes/: resultados_testes.csv/json, relatorio_testes.md, graficos/, datasets/")


if __name__ == "__main__":
    main()
