# Trabalho Integrador — Projeto e Análise de Algoritmos

**Estudo de Caso:** MidWest Logistics S/A — Otimização de Operações Logísticas  
**Grupo 2:** Ana Shara e Outros  
**Tema:** Planejamento de rotas entre centros de distribuição (Caixeiro Viajante com Backtracking e Branch and Bound)

---

## 🎥 Vídeo de Apresentação

> **[Link do vídeo no YouTube](https://youtu.be/anH7cAPo1do)**

---

## 1. Contextualização do Problema

A **MidWest Logistics S/A** é uma operadora logística que atua na região Centro-Oeste do Brasil, com Centro de Distribuição (CD) central em **Anápolis-GO** e hubs regionais em **Brasília-DF**, **Goiânia-GO**, **Cuiabá-MT**, **Campo Grande-MS** e **Dourados-MS**.

A empresa precisa planejar uma viagem que parta do CD em Anápolis, visite cada hub regional selecionado exatamente uma vez e retorne ao ponto de origem com o **menor custo operacional total**. Esse desafio corresponde ao clássico **Problema do Caixeiro Viajante** (*Traveling Salesman Problem* — TSP).

Neste projeto, implementamos e comparamos duas abordagens exatas para resolver o problema:
1. **Backtracking:** exploração sistemática das rotas possíveis com retrocesso.
2. **Branch and Bound:** exploração orientada por limites inferiores (*lower bounds*) para podar subárvores que não podem melhorar a melhor solução já encontrada.

---

## 2. Modelagem Formal

* **Entrada:** Um grafo completo, não direcionado e ponderado $G = (V, E)$, representado por uma matriz de custos $C$ de dimensão $n \times n$, onde:
  * $V = \{0, 1, \dots, n-1\}$ representa o conjunto de cidades (sendo $0$ a cidade de origem, Anápolis);
  * $C[i][j] \ge 0$ indica o custo de deslocamento entre a cidade $i$ e a cidade $j$, com $C[i][i] = 0$.
* **Saída:** Uma permutação cíclica (rota) $\pi = (v_0, v_1, \dots, v_{n-1}, v_0)$ com $v_0 = 0$ e seu custo total mínimo $Z^*$.
* **Restrições:**
  * A rota deve iniciar e terminar na cidade de origem ($v_0 = 0$).
  * Cada cidade $v \in V \setminus \{0\}$ deve ser visitada **exatamente uma vez**.
* **Função Objetivo:** Minimizar o custo total do ciclo hamiltoniano:
  $$\min Z(\pi) = \sum_{k=0}^{n-2} C[v_k][v_{k+1}] + C[v_{n-1}][v_0]$$

---

## 3. Algoritmos Implementados e Pseudocódigo

### 3.1. Backtracking

O algoritmo de Backtracking constrói a rota incrementalmente, cidade por cidade. A cada passo, tenta visitar uma cidade ainda não visitada. Quando todas as $n$ cidades são visitadas, soma-se o custo de retorno à origem e verifica-se se o custo total é menor que o melhor custo registrado até o momento (`melhor_custo`). Caso o custo parcial já ultrapasse ou iguale `melhor_custo`, o ramo é interrompido antecipadamente (poda simples por custo acumulado).

```text
PROCEDIMENTO Backtracking(cidade_atual, nivel, custo_atual, rota_atual)
    estados_explorados <- estados_explorados + 1

    SE custo_atual >= melhor_custo ENTÃO
        RETORNE  // Poda simples

    SE nivel == n ENTÃO
        custo_total <- custo_atual + C[cidade_atual][origem]
        SE custo_total < melhor_custo ENTÃO
            melhor_custo <- custo_total
            melhor_rota <- rota_atual + [origem]
        RETORNE

    PARA cada cidade v DE 0 ATÉ n - 1 FAÇA
        SE v não foi visitada E C[cidade_atual][v] > 0 ENTÃO
            marcar v como visitada
            Backtracking(v, nivel + 1, custo_atual + C[cidade_atual][v], rota_atual + [v])
            desmarcar v como visitada
```

### 3.2. Branch and Bound

O Branch and Bound aprimora a busca calculando um **limite inferior (*lower bound*)** admissível para cada nó da árvore de busca. Esse limite estima o menor custo possível para completar a rota a partir do estado atual (por exemplo, somando ao custo parcial o menor custo de saída de cada cidade ainda não visitada ou utilizando redução de matriz de custos).

* **Funcionamento das podas:** Sempre que `custo_atual + limite_inferior >= melhor_custo`, toda a subárvore abaixo daquele nó é **podada**, pois é matematicamente impossível que qualquer solução derivada dela seja melhor do que a já conhecida.

```text
PROCEDIMENTO BranchAndBound(C)
    melhor_custo <- +infinito
    melhor_rota <- []
    fila_prioridade <- criar_min_heap()

    no_inicial <- (limite_inferior_inicial, custo=0, rota=[origem], visitadas={origem})
    inserir no_inicial em fila_prioridade

    ENQUANTO fila_prioridade não estiver vazia FAÇA
        (lb, custo_atual, rota, visitadas) <- remover_menor(fila_prioridade)
        estados_explorados <- estados_explorados + 1

        SE lb >= melhor_custo ENTÃO
            CONTINUE  // Poda por limite inferior

        SE |rota| == n ENTÃO
            custo_total <- custo_atual + C[rota[-1]][origem]
            SE custo_total < melhor_custo ENTÃO
                melhor_custo <- custo_total
                melhor_rota <- rota + [origem]
            CONTINUE

        PARA cada cidade v não pertencente a visitadas FAÇA
            novo_custo <- custo_atual + C[rota[-1]][v]
            novo_lb <- calcular_limite_inferior(novo_custo, visitadas U {v}, C)
            SE novo_lb < melhor_custo ENTÃO
                inserir (novo_lb, novo_custo, rota + [v], visitadas U {v}) em fila_prioridade

    RETORNE melhor_rota, melhor_custo
```

---

## 4. Correção dos Algoritmos

* **Backtracking:** Como a busca percorre o espaço completo de permutações válidas partindo da origem e só descarta caminhos cujo custo parcial já é maior ou igual ao melhor custo encontrado (com pesos não negativos), nenhuma solução ótima pode ser descartada. Portanto, o algoritmo sempre retorna um ciclo hamiltoniano de custo mínimo.
* **Branch and Bound:** A otimalidade é garantida desde que o limite inferior (*lower bound*) seja **admissível**, isto é, nunca superestime o custo real restante para completar o ciclo. Assim, sempre que $\text{LB} \ge Z_{\text{atual}}$, nenhuma extensão daquele estado pode produzir uma solução com custo menor que $Z_{\text{atual}}$, tornando a poda segura e preservando a garantia de solução ótima.

---

## 5. Análise de Complexidade

Considere $n$ como o número de cidades na instância:

| Algoritmo | Complexidade de Tempo (Pior Caso) | Complexidade de Espaço | Observações |
| :--- | :---: | :---: | :--- |
| **Backtracking** | $O(n!)$ | $O(n)$ | Explora até $(n-1)!$ permutações no pior caso; utiliza apenas a pilha de recursão de profundidade $n$. |
| **Branch and Bound** | $O(n!)$ | $O(n!)$ no pior caso | No pior caso teórico é exponencial/fatorial, mas na prática as podas reduzem drasticamente a quantidade de estados explorados. A fila de prioridade pode armazenar múltiplos estados ativos simultaneamente. |

---

## 6. Limitações

* O Problema do Caixeiro Viajante é **NP-difícil**. Mesmo com as podas eficientes do Branch and Bound, o tempo de execução cresce rapidamente à medida que $n$ aumenta (tipicamente tornando-se inviável para instâncias exatas com dezenas de cidades sem heurísticas ou técnicas avançadas como *Branch and Cut*).
* Para instâncias muito grandes, recomenda-se o uso de algoritmos aproximativos ou meta-heurísticas (como Vizinho Mais Próximo, 2-opt, Algoritmos Genéticos ou *Simulated Annealing*).

---

## 7. Estrutura do Repositório

```text
.
├── data/
│   ├── matriz_base.csv                 # Matriz de custos base em formato CSV
│   └── matriz_base.json                # Matriz de custos base em formato JSON
├── pessoa1_backtracking/
│   ├── backtracking.py                 # Implementação do Backtracking em Python
│   └── backtracking.cpp                # Implementação do Backtracking em C++
├── pessoa2_branch_and_bound/
│   ├── branch_and_bound.py             # Implementação do Branch and Bound em Python
│   ├── branch_and_bound.cpp            # Implementação do Branch and Bound em C++
│   └── README.md                       # Documentação detalhada do módulo B&B
├── pessoa3_integracao/
│   └── main.py                         # Aplicação principal integrada com menu interativo
├── pessoa4_testes/
│   ├── benchmark.py                    # Script de benchmark comparativo
│   ├── datasets/                       # Instâncias pequenas (n=5..8) e médias (n=9..12)
│   ├── graficos/                       # Gráficos comparativos e rota ótima em PNG
│   ├── relatorio_testes.md             # Relatório completo dos testes realizados
│   ├── resultado_matriz_base.json      # Resultado da matriz base
│   ├── resultados_testes.csv           # Resultados consolidados em CSV
│   └── resultados_testes.json          # Resultados consolidados em JSON
├── requirements.txt                    # Dependências do projeto
└── README.md                           # Documentação principal
```

---

## 8. Instalação e Execução

### Pré-requisitos
* Python 3.10 ou superior instalado.

### Passo a passo para rodar o programa principal

1. Clone o repositório e acesse a pasta do projeto:
   ```bash
   git clone https://github.com/MucioMoura/PA-Algoritmos-Grupo-2-TSP
   cd PA-Algoritmos-Grupo-2-TSP
   ```

2. Instale a biblioteca necessária para a interface no terminal:
   ```bash
   pip install rich
   ```

3. Execute a aplicação principal:
   ```bash
   python pessoa3_integracao/main.py
   ```

Ao executar, o programa abrirá um **menu interativo direto no terminal** com as seguintes opções:
* **Opção 1:** Carregar e executar a matriz base em formato **JSON** (`data/matriz_base.json`).
* **Opção 2:** Carregar e executar a matriz base em formato **CSV** (`data/matriz_base.csv`).
* **Opção 3:** Testar **outro arquivo** de entrada (por exemplo, qualquer instância pequena ou média localizada em `pessoa4_testes/datasets/`).

---

## 9. Exemplos de Entrada e Saída

### Entrada (Matriz Base — 6 cidades)
Cidades: **A** (Anápolis), **B** (Brasília), **G** (Goiânia), **C** (Cuiabá), **M** (Campo Grande), **D** (Dourados).

| Cidade | A | B | G | C | M | D |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **A** | 0 | 150 | 55 | 890 | 835 | 980 |
| **B** | 150 | 0 | 210 | 980 | 1130 | 1270 |
| **G** | 55 | 210 | 0 | 860 | 910 | 1010 |
| **C** | 890 | 980 | 910 | 0 | 700 | 430 |
| **M** | 835 | 1130 | 860 | 700 | 0 | 225 |
| **D** | 980 | 1270 | 1010 | 430 | 225 | 0 |

### Resultados e Visualizações
Ao executar os algoritmos, o sistema exibe:
* A **sequência ótima de cidades** partindo e retornando a Anápolis;
* O **custo total mínimo** da rota;
* A **quantidade de estados explorados** e o **tempo de execução** de cada abordagem;
* A **comparação direta** entre Backtracking e Branch and Bound.

Os resultados completos dos experimentos com instâncias pequenas ($n=5$ a $n=8$) e médias ($n=9$ a $n=12$) estão disponíveis em:
* [`pessoa4_testes/relatorio_testes.md`](pessoa4_testes/relatorio_testes.md)
* [`pessoa4_testes/resultados_testes.csv`](pessoa4_testes/resultados_testes.csv)
* [`pessoa4_testes/resultados_testes.json`](pessoa4_testes/resultados_testes.json)
* Gráficos em [`pessoa4_testes/graficos/`](pessoa4_testes/graficos/):
  * `rota_otima_matriz_base.png`
  * `estados_explorados.png`
  * `reducao_estados.png`
  * `tempo_execucao.png`

---

## 10. Referências

* CORMEN, Thomas H.; LEISERSON, Charles E.; RIVEST, Ronald L.; STEIN, Clifford. *Introduction to Algorithms*. 3. ed. Cambridge: MIT Press, 2009.
* KLEINBERG, Jon; TARDOS, Éva. *Algorithm Design*. Boston: Pearson, 2005.
* LAWLER, Eugene L. *Combinatorial Optimization: Networks and Matroids*. New York: Dover Publications, 2001.
* SEDGEWICK, Robert; WAYNE, Kevin. *Algorithms*. 4. ed. Boston: Addison-Wesley, 2011.
