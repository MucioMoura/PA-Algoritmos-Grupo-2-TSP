def resolver_backtracking_py(matriz, origem=0):
    n = len(matriz)
    visitadas = [False] * n
    visitadas[origem] = True

    melhor_custo = float('inf')
    melhor_rota = []
    estados_explorados = 0

    def explorar(atual, custo, rota):
        nonlocal melhor_custo, melhor_rota, estados_explorados
        estados_explorados += 1

        if len(rota) == n:
            total = custo + matriz[atual][origem]
            if total < melhor_custo:
                melhor_custo = total
                melhor_rota = rota + [origem]
            return

        for proxima in range(n):
            if not visitadas[proxima]:
                visitadas[proxima] = True
                rota.append(proxima)
                explorar(proxima, custo + matriz[atual][proxima], rota)
                rota.pop()
                visitadas[proxima] = False

    explorar(origem, 0, [origem])
    return melhor_rota, melhor_custo, estados_explorados