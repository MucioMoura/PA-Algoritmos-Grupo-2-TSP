import csv
import json
import os
import platform
import shutil
import subprocess
import sys
import time

RAIZ_PROJETO = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if RAIZ_PROJETO not in sys.path:
    sys.path.insert(0, RAIZ_PROJETO)

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.prompt import Prompt
from rich import box

from pessoa2_branch_and_bound.branch_and_bound import resolver_branch_and_bound

console = Console()

NOMES_PADRAO = {
    "A": "Anápolis",
    "B": "Brasília",
    "G": "Goiânia",
    "C": "Cuiabá",
    "M": "Campo Grande",
    "D": "Dourados"
}


def carregar_json(caminho):
    with open(caminho, 'r', encoding='utf-8') as f:
        dados = json.load(f)
    codigos = dados['codigos']
    nomes = dados.get('cidades', {c: NOMES_PADRAO.get(c, c) for c in codigos})
    matriz = dados['matriz']
    origem_sigla = dados.get('origem', codigos[0])
    origem_idx = codigos.index(origem_sigla) if origem_sigla in codigos else 0
    return codigos, nomes, matriz, origem_idx


def carregar_csv(caminho):
    codigos = []
    matriz = []
    with open(caminho, 'r', encoding='utf-8') as f:
        leitor = csv.reader(f)
        cabecalho = next(leitor)
        codigos = [c.strip() for c in cabecalho[1:] if c.strip()]
        for linha in leitor:
            if linha:
                matriz.append([int(float(v.strip())) for v in linha[1:len(codigos)+1]])

    nomes = {c: NOMES_PADRAO.get(c, f"Hub {c}") for c in codigos}
    origem_idx = codigos.index("A") if "A" in codigos else 0
    return codigos, nomes, matriz, origem_idx


def validar_matriz(matriz, codigos):
    n = len(codigos)
    if len(matriz) != n or any(len(linha) != n for linha in matriz):
        raise ValueError("A matriz de custos precisa ser quadrada e corresponder ao número de cidades.")


def encontrar_compilador_gpp():
    """Procura o g++ no PATH ou nos caminhos padrão do MSYS2/MinGW no Windows."""
    gpp_path = shutil.which("g++")
    if gpp_path:
        return gpp_path

    caminhos_windows = [
        r"C:\msys64\ucrt64\bin\g++.exe",
        r"C:\msys64\mingw64\bin\g++.exe",
        r"C:\mingw64\bin\g++.exe",
        r"C:\MinGW\bin\g++.exe"
    ]
    for caminho in caminhos_windows:
        if os.path.exists(caminho):
            return caminho

    raise FileNotFoundError("Compilador g++ não encontrado.")


def resolver_backtracking_cpp(matriz, origem=0):
    """Compila (se necessário) e executa o código C++ da Pessoa 1."""
    pasta_p1 = os.path.join(RAIZ_PROJETO, "pessoa1_backtracking")
    codigo_cpp = os.path.join(pasta_p1, "backtracking.cpp")
    extensao = ".exe" if platform.system() == "Windows" else ""
    executavel = os.path.join(pasta_p1, f"backtracking{extensao}")

    env = os.environ.copy()
    if platform.system() == "Windows":
        env["PATH"] = r"C:\msys64\ucrt64\bin;C:\msys64\mingw64\bin;" + env.get("PATH", "")

    if not os.path.exists(executavel):
        gpp = encontrar_compilador_gpp()
        console.print("[dim]Compilando algoritmo C++ da Pessoa 1...[/dim]")
        cmd = [gpp, "-O3", codigo_cpp, "-o", executavel]
        if platform.system() == "Windows":
            cmd.extend(["-static-libgcc", "-static-libstdc++"])
        comp = subprocess.run(cmd, env=env, text=True, capture_output=True)
        if comp.returncode != 0:
            raise RuntimeError(f"Erro na compilação C++:\n{comp.stderr}")

    n = len(matriz)
    linhas_entrada = [f"{n} {origem}"]
    for linha in matriz:
        linhas_entrada.append(" ".join(map(str, linha)))
    entrada_str = "\n".join(linhas_entrada) + "\n"

    processo = subprocess.run(
        [executavel],
        input=entrada_str,
        env=env,
        text=True,
        capture_output=True,
        check=True
    )
    dados = json.loads(processo.stdout.strip())
    return dados["rota"], dados["custo"], dados["estados"], dados["tempo_ms"]


def salvar_relatorio_json(caminho_entrada, codigos, origem_idx, res_bt, res_bb):
    pasta_saida = os.path.join(RAIZ_PROJETO, "pessoa4_testes")
    os.makedirs(pasta_saida, exist_ok=True)
    nome_base = os.path.splitext(os.path.basename(caminho_entrada))[0]
    caminho_saida = os.path.join(pasta_saida, f"resultado_{nome_base}.json")

    caminho_limpo = os.path.relpath(caminho_entrada, RAIZ_PROJETO).replace("\\", "/")

    dados_saida = {
        "arquivo_entrada": caminho_limpo,
        "quantidade_cidades": len(codigos),
        "origem": codigos[origem_idx],
        "backtracking": res_bt,
        "branch_and_bound": res_bb
    }
    with open(caminho_saida, 'w', encoding='utf-8') as f:
        json.dump(dados_saida, f, indent=2, ensure_ascii=False)
    return caminho_saida


def executar(caminho_arquivo):
    if not os.path.exists(caminho_arquivo):
        console.print(f"[bold red][ERRO][/bold red] Arquivo não encontrado: {caminho_arquivo}")
        return

    try:
        if caminho_arquivo.lower().endswith('.json'):
            codigos, nomes, matriz, origem_idx = carregar_json(caminho_arquivo)
        elif caminho_arquivo.lower().endswith('.csv'):
            codigos, nomes, matriz, origem_idx = carregar_csv(caminho_arquivo)
        else:
            console.print("[bold red][ERRO][/bold red] Formato inválido. Utilize .json ou .csv.")
            return

        validar_matriz(matriz, codigos)
    except Exception as e:
        console.print(f"[bold red][ERRO][/bold red] Falha ao ler os dados: {e}")
        return

    console.print()
    console.print(Panel.fit(
        f"[bold cyan]PLANEJAMENTO DE ROTAS - CENTROS DE DISTRIBUIÇÃO (TSP)[/bold cyan]\n"
        f"[white]Arquivo:[/white] {os.path.basename(caminho_arquivo)}  |  "
        f"[white]Origem:[/white] [bold yellow]{nomes[codigos[origem_idx]]} ({codigos[origem_idx]})[/bold yellow]  |  "
        f"[white]Total de Hubs:[/white] {len(codigos)}",
        border_style="cyan"
    ))

    # 1. Execução Backtracking (tenta C++ da Pessoa 1; usa fallback Python se necessário)
    try:
        rota_bt, custo_bt, estados_bt, tempo_bt = resolver_backtracking_cpp(matriz, origem_idx)
        lang_bt = "C++"
    except Exception as e:
        console.print(f"[yellow][AVISO] Usando fallback Python para Backtracking ({e})[/yellow]")
        from pessoa1_backtracking.backtracking import resolver_backtracking_py
        t0 = time.perf_counter()
        rota_bt, custo_bt, estados_bt = resolver_backtracking_py(matriz, origem_idx)
        tempo_bt = (time.perf_counter() - t0) * 1000
        lang_bt = "Py"

    # 2. Execução Branch and Bound (Pessoa 2)
    t0 = time.perf_counter()
    rota_bb, custo_bb, estados_bb = resolver_branch_and_bound(matriz, origem_idx)
    tempo_bb = (time.perf_counter() - t0) * 1000

    # Tabela Comparativa
    tabela = Table(title="Comparação dos Algoritmos", box=box.ROUNDED, show_lines=True)
    tabela.add_column("Métrica", style="bold white", justify="left")
    tabela.add_column(f"Backtracking [{lang_bt}] (Pessoa 1)", style="yellow", justify="center")
    tabela.add_column("Branch and Bound [Py] (Pessoa 2)", style="green", justify="center")

    siglas_bt = " → ".join(codigos[i] for i in rota_bt)
    siglas_bb = " → ".join(codigos[i] for i in rota_bb)
    extenso_bb = " → ".join(nomes[codigos[i]] for i in rota_bb)

    tabela.add_row("Rota (Siglas)", siglas_bt, siglas_bb)
    tabela.add_row("Custo Total", str(custo_bt), f"[bold]{custo_bb}[/bold]")
    tabela.add_row("Estados Explorados", f"{estados_bt:,}".replace(",", "."), f"[bold]{estados_bb:,}[/bold]".replace(",", "."))
    tabela.add_row("Tempo de Execução", f"{tempo_bt:.4f} ms", f"{tempo_bb:.4f} ms")

    console.print(tabela)

    economia_estados = ((estados_bt - estados_bb) / estados_bt) * 100 if estados_bt > 0 else 0
    status_custo = (
        f"[bold green]✔ Consistência validada:[/bold green] ambos encontraram o custo ótimo de [bold]{custo_bb}[/bold]."
        if custo_bt == custo_bb else
        f"[bold red]✖ Divergência:[/bold red] BT={custo_bt} vs B&B={custo_bb}"
    )

    console.print(Panel(
        f"{status_custo}\n"
        f"[bold cyan]• Trajeto Ótimo:[/bold cyan] {extenso_bb}\n"
        f"[bold cyan]• Eficiência das Podas:[/bold cyan] Branch and Bound reduziu em [bold green]{economia_estados:.2f}%[/bold green] os estados explorados.",
        title="Resumo da Execução",
        border_style="green"
    ))

    res_bt_dict = {"rota": [codigos[i] for i in rota_bt], "custo": custo_bt, "estados_explorados": estados_bt, "tempo_ms": round(tempo_bt, 4)}
    res_bb_dict = {"rota": [codigos[i] for i in rota_bb], "custo": custo_bb, "estados_explorados": estados_bb, "tempo_ms": round(tempo_bb, 4)}
    arquivo_salvo = salvar_relatorio_json(caminho_arquivo, codigos, origem_idx, res_bt_dict, res_bb_dict)
    console.print(f"[dim]Relatório JSON salvo para análise em: pessoa4_testes/{os.path.basename(arquivo_salvo)}[/dim]\n")


def menu_interativo():
    while True:
        console.print("\n[bold cyan]=== MENU PRINCIPAL - TSP CENTROS DE DISTRIBUIÇÃO ===[/bold cyan]")
        console.print("1. Rodar dataset oficial [bold]JSON[/bold] (data/matriz_base.json)")
        console.print("2. Rodar dataset oficial [bold]CSV[/bold]  (data/matriz_base.csv)")
        console.print("3. Informar outro arquivo (.json ou .csv)")
        console.print("0. Sair")

        opcao = Prompt.ask("Escolha uma opção", choices=["1", "2", "3", "0"], default="1")

        if opcao == "1":
            executar(os.path.join(RAIZ_PROJETO, "data", "matriz_base.json"))
        elif opcao == "2":
            executar(os.path.join(RAIZ_PROJETO, "data", "matriz_base.csv"))
        elif opcao == "3":
            caminho = Prompt.ask("Digite o caminho do arquivo")
            executar(caminho)
        elif opcao == "0":
            console.print("[yellow]Encerrando...[/yellow]")
            break


if __name__ == "__main__":
    if len(sys.argv) > 1:
        executar(sys.argv[1])
    else:
        menu_interativo()