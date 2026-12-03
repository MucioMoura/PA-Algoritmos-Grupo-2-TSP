# Relatório de Testes e Análise de Desempenho – TSP (Backtracking × Branch and Bound)

Responsável: Pessoa 4. Gerado automaticamente por `pessoa4_testes/benchmark.py` (os números abaixo vêm de `resultados_testes.csv`).

## 1. Metodologia

- **Conjuntos de dados:** a matriz base do enunciado (6 cidades) + matrizes aleatórias simétricas com custos inteiros de 50 a 1000, sementes fixas (`2026`), 5 instâncias por tamanho. **Pequeno:** n = 5 a 8. **Médio:** n = 9 a 12. Os arquivos estão em `pessoa4_testes/datasets/` (mesmo formato JSON do `main.py`).
- **Mesmos dados nos dois algoritmos**, cidade de origem = índice 0 (A).
- **Tempo:** lido do campo `tempo_ms` que cada executável C++ mede por dentro (`steady_clock`), mediana de 5 execuções por instância. Isso exclui o custo de abrir o processo, que no `main.py` só é incluído no Branch and Bound (ver seção 5).
- **Estados explorados:** número de chamadas recursivas, incluindo a origem, com o mesmo critério nos dois algoritmos.
- **Validações automáticas:** (a) a rota começa e termina na origem e visita todas as cidades uma vez; (b) a soma dos custos da rota é igual ao custo informado; (c) os dois algoritmos encontram o mesmo custo; (d) para n ≤ 9, o custo também é igual ao de uma força bruta independente em Python.

## 2. Matriz base do enunciado (6 cidades)

| | Backtracking | Branch and Bound |
|---|---:|---:|
| Rota | A-B-C-D-M-G-A | A-B-C-D-M-G-A |
| Custo | 2700 | 2700 |
| Estados explorados | 326 | 16 |
| Rotas completas avaliadas | 120 | 1 |
| Tempo (ms) | 0.0137 | 0.0284 |

Redução de estados do B&B: **95.09%**. Rota ótima: Anápolis → Brasília → Cuiabá → Dourados → Campo Grande → Goiânia → Anápolis.

![Rota ótima](graficos/rota_otima_matriz_base.png)

## 3. Resultados por tamanho (média das instâncias aleatórias)

| n | Categoria | Estados BT | Estados B&B (média) | B&B mín–máx | Redução | Tempo BT (ms) | Tempo B&B (ms) |
|---:|---|---:|---:|---:|---:|---:|---:|
| 5 | pequeno | 65 | 8 | 7–10 | 87.076% | 0.0046 | 0.0181 |
| 6 | pequeno | 326 | 11 | 6–18 | 96.504% | 0.0173 | 0.0248 |
| 7 | pequeno | 1.957 | 31 | 21–51 | 98.396% | 0.0713 | 0.0655 |
| 8 | pequeno | 13.700 | 54 | 19–74 | 99.608% | 0.5836 | 0.1379 |
| 9 | medio | 109.601 | 124 | 50–274 | 99.886% | 5.5473 | 0.3749 |
| 10 | medio | 986.410 | 258 | 127–403 | 99.976% | 42.9692 | 1.1138 |
| 11 | medio | 9.864.101 | 238 | 33–590 | 99.998% | 501.1298 | 0.9164 |
| 12 | medio | 108.505.112 | 383 | 263–566 | 100.000% | 5085.0700 | 1.6363 |

![Estados](graficos/estados_explorados.png)

![Tempo](graficos/tempo_execucao.png)

![Redução](graficos/reducao_estados.png)

## 4. Verificação de corretude

- Instâncias testadas: **41**. Rotas válidas e custo da rota = custo informado em todas: **sim**.
- Os dois algoritmos encontraram o **mesmo custo ótimo** em todas: **sim**.
- Conferência com força bruta independente (26 instâncias com n ≤ 9): **todas batem**.
- A **rota** (sequência de cidades) foi idêntica nos dois em 24 de 41 instâncias. Quando há empate de custo, o Branch and Bound descarta o empate (`LI >= melhor`) e pode devolver outra rota de mesmo custo; isso não é erro.

## 5. Análise comparativa

**Estados explorados.** O Backtracking varre todas as permutações, então cresce como (n−1)!: 65 estados com n = 5 e 108.505.112 com n = 12. O Branch and Bound explorou em média 383 estados com n = 12 (redução de 99.999%, arredondado). O ganho aumenta com n porque cada poda elimina uma subárvore inteira, e as subárvores ficam maiores quanto mais cedo a poda acontece.

**Tempo.** Nas instâncias pequenas os dois terminam em microssegundos, e o Backtracking pode até ser mais rápido: cada nó do B&B custa mais, pois calcula o limite inferior (redução de linhas e colunas) de todos os filhos. A partir de n = 7 o B&B passou a ser mais rápido que o Backtracking nesta máquina: a poda compensa esse custo e a diferença cresce até ordens de grandeza (com n = 12: 5085.07 ms contra 1.636 ms).

**Variação do B&B.** A quantidade de podas depende da matriz: a faixa mín–máx da tabela mostra que instâncias do mesmo tamanho podem diferir bastante. O Backtracking, ao contrário, explora sempre exatamente o mesmo número de estados para um dado n. Por isso o B&B tem pior caso ainda fatorial, O(n!), mas na prática costuma ficar muito abaixo.

**Cuidado ao comparar tempos no `main.py`.** O Backtracking mostra o tempo medido dentro do C++, enquanto o B&B mostra o tempo da chamada inteira (abrir o executável, enviar a matriz, ler o JSON), alguns milissegundos. Por isso, na tela do `main.py`, o B&B aparece mais lento mesmo com muito menos estados. Neste relatório os dois tempos são medidos do mesmo jeito.

**Limitações.** Só testamos matrizes simétricas aleatórias com n ≤ 12; para n maior o Backtracking fica inviável (n = 13 já passa de 1 bilhão de estados). Em um Windows com g++ antigo o relógio avança em passos de ~1 ms, o que distorce os tempos muito pequenos.

## 6. Conclusão

Os dois algoritmos são **exatos** e produziram o mesmo custo ótimo em todos os testes (conferido com força bruta). O Branch and Bound reduz drasticamente os estados explorados e vence em tempo assim que o problema deixa de ser trivial, mas seu pior caso continua fatorial; já o Backtracking é mais simples e só serve para instâncias pequenas.

## 7. Arquivos gerados

- `resultados_testes.csv` / `resultados_testes.json`: uma linha por instância.
- `graficos/*.png`: estados, tempo, redução e rota ótima.
- `datasets/*.json`: conjuntos de teste (reutilizáveis no `main.py`: `python pessoa3_integracao/main.py pessoa4_testes/datasets/medio_n10_1.json`).
- Para reproduzir: `python pessoa4_testes/benchmark.py`.
