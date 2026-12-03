# Pessoa 2: Branch and Bound

| Arquivo | Função |
|---|---|
| `branch_and_bound.cpp` | Versão principal do algoritmo, em C++. |
| `branch_and_bound.py` | Faz a integração: o `main.py` chama `resolver_branch_and_bound`, que executa o C++. Também tem o mesmo algoritmo em Python, usado se o C++ falhar. |

## 1. Como funciona

O algoritmo monta a rota cidade por cidade, como o Backtracking. A diferença é que,
antes de entrar em um caminho, ele calcula **o mínimo que esse caminho ainda pode
custar**. Se esse mínimo já não for melhor que a melhor rota conhecida, o caminho
é descartado.

1. **Início:** a rota contém só a origem, e o melhor custo é infinito.
2. **Ramificação (branch):** cada cidade não visitada gera um filho.
3. **Limite (bound):** calcula-se o limite inferior (LI) de cada filho.
4. **Ordenação:** os filhos com menor LI vêm primeiro. Assim, uma boa rota tende a
   aparecer cedo, o que aumenta as podas. Em empates, vale a ordem da matriz.
5. **Poda:** se `LI >= melhor custo`, o filho é descartado. Como estão em ordem, os
   filhos seguintes também são.
6. **Rota completa:** soma-se a volta à origem. Se o total for menor, ele passa a
   ser o melhor custo.
7. **Retorno:** a cidade é desmarcada, e a busca segue para o próximo filho. O teste
   de poda é refeito, pois o melhor custo pode ter diminuído.

A busca é **em profundidade** e usa pouca memória.

## 2. Limite inferior

Usamos a **redução de linhas e colunas**, a ideia de limite usada no algoritmo de
Little et al. para o TSP. Em uma rota parcial, ainda é preciso:

- **sair** uma vez da cidade atual e de cada não visitada: são as **linhas**;
- **chegar** uma vez a cada não visitada e à origem: são as **colunas**.

São proibidos os trechos de uma cidade para ela mesma e, enquanto houver cidade não
visitada, a volta da cidade atual direto à origem.

```
u[i] = menor custo permitido na linha i
v[j] = menor valor de (custo[i][j] - u[i]) permitido na coluna j

LI = custo acumulado + soma de u + soma de v
```

Se todas as cidades já foram visitadas, o LI é o custo exato da rota:
`custo acumulado + custo da volta`.

### Por que ele é válido

Qualquer forma de completar a rota usa exatamente um trecho de cada linha e um de
cada coluna. Pela definição de `v[j]`, todo trecho permitido satisfaz:

```
v[j] <= custo[i][j] - u[i]     ou seja,     custo[i][j] >= u[i] + v[j]
```

Somando os trechos usados, cada `u[i]` e cada `v[j]` aparece uma única vez. Logo,
o custo restante é pelo menos `soma de u + soma de v`, e
**o LI nunca passa do custo da melhor rota daquele ramo**.

A prova não exige matriz simétrica nem desigualdade triangular. Isso importa aqui:
na nossa matriz, B → M custa 1130, mas B → A → M custa 150 + 835 = 985.

O LI de um filho pode ser menor que o do pai (no exemplo abaixo, A-M-D tem 2695 e
A-M-D-C tem 2675). Isso não invalida as podas, porque cada LI é válido sozinho.

### Exemplo: rota parcial A → B (custo 150)

Linhas: B, G, C, M, D. Colunas: A, G, C, M, D. O trecho B → A é proibido.

| Linha | B | G | C | M | D | Soma |
|---|---|---|---|---|---|---|
| `u` (menor saída) | 210 (→ G) | 55 (→ A) | 430 (→ D) | 225 (→ D) | 225 (→ M) | **1145** |

Depois da redução das linhas, só a coluna C não tem nenhum zero. Suas sobras são:

- B: 980 − 210 = 770
- G: 910 − 55 = 855
- M: 700 − 225 = 475
- D: 430 − 225 = **205** (a menor)

```
LI(A → B) = 150 + 1145 + 205 = 1500
```

## 3. Podas

A regra é descartar o filho quando **`LI >= melhor custo`**.

- **A poda não perde o custo ótimo.** Toda rota do ramo custa pelo menos o LI. Se
  `LI >= melhor custo`, nenhuma delas consegue *melhorar* a solução.
- **O empate (`=`) também é podado.** O ramo poderia, no máximo, igualar o custo. Por
  isso, se houver várias rotas ótimas, o algoritmo devolve apenas uma. Ela pode ser
  diferente da rota do Backtracking, mas o custo é o mesmo.
- **Antes da primeira rota completa não há poda**, pois o melhor custo é infinito.

### Execução na matriz do grupo

1. Na origem, os limites são B = 1500, G = 1500, C = 2190, M = 2340 e D = 3025.
   B e G empatam, e B vem antes na matriz.
2. A busca segue o menor LI e, no 6º estado, completa
   **A → B → C → D → M → G → A = 2700**.
3. Com esse custo, por exemplo, A-B-M (2900) e A-B-D (3260) são podados, assim como
   todo o ramo A → D (3025).
4. Os ramos A-G, A-C e A-M têm LI menor que 2700, então a busca entra neles. Todos
   acabam podados mais adiante, o que **prova que 2700 é o custo ótimo**.

## 4. Contagem de estados

| Contador no C++ | O que conta |
|---|---|
| `estados` | Nós em que a busca entrou (chamadas de `explorar`), **incluindo a origem**. |
| `limites_calculados` | Filhos gerados que tiveram o LI calculado. |
| `podas` | Filhos descartados sem serem explorados. Cada um pode eliminar vários descendentes. |
| `rotas_avaliadas` | Rotas completas alcançadas. |

`estados` usa **o mesmo critério da Pessoa 1**, então os números são comparáveis.
Filhos podados não entram nessa conta, mas o cálculo do LI deles tem custo e aparece
em `limites_calculados`. Vale sempre:

```
limites_calculados = (estados - 1) + podas
```

Na matriz do grupo: `47 = (16 - 1) + 32`.

O `main.py` mostra apenas `estados`. Os outros contadores estão no JSON que o
executável escreve na saída.

| Matriz do grupo (6 cidades) | Backtracking | Branch and Bound |
|---|---:|---:|
| Custo | 2700 | 2700 |
| Estados explorados | 326 | **16** (−95,09%) |
| Rotas completas avaliadas | 120 | **1** |

Crescimento em uma matriz simétrica aleatória por tamanho, com custos de 1 a 1000:

| Cidades | Estados no Backtracking | Estados no B&B | Podas no B&B |
|---:|---:|---:|---:|
| 8 | 13.700 | 38 | 106 |
| 9 | 109.601 | 63 | 226 |
| 10 | 986.410 | 67 | 192 |
| 11 | 9.864.101 | 103 | 473 |
| 12 | 108.505.112 | 401 | 1.805 |

É só uma amostra por tamanho: ela mostra a tendência, não uma média. A quantidade
de podas depende da matriz.

## 5. Complexidade

Considere `n` cidades e `k` cidades ainda não visitadas em um nó.

**Estados no pior caso (nenhuma poda útil).** Há `(n-1)!/k!` nós com `k` cidades
restantes. Somando para `k` de 0 a `n-1`:

```
(n-1)! * (1/0! + 1/1! + ... + 1/(n-1)!)  <=  e * (n-1)!   =>   Θ((n-1)!) estados
```

Para `n = 6`, são 1 + 5 + 20 + 60 + 120 + 120 = **326**, o total do Backtracking.

**Trabalho por nó.** Cada nó gera `k` filhos. O LI de cada filho custa `O(n + k²)`:
`O(n)` para achar as cidades restantes e `O(k²)` para reduzir linhas e colunas. O nó
também percorre as `n` cidades, e ordenar os filhos custa `O(k log k)`. O total por
nó é `O(n + k*n + k³)`.

**Tempo no pior caso.** Multiplicando pelo número de nós:

```
soma em k de (n-1)!/k! * O(n + k*n + k³)  =  O(n * (n-1)!)  =  O(n!)
```

As somas de `1/k!`, `k/k!` e `k³/k!` são limitadas por constantes: há muitos nós no
fundo da árvore, mas neles `k` é pequeno. Copiar uma rota melhor custa `O(n)` e ocorre
no máximo uma vez para cada uma das `(n-1)!` rotas, o que também cabe em `O(n!)`.

| | Complexidade |
|---|---|
| Estados, pior caso | `Θ((n-1)!)` |
| Tempo, pior caso | `O(n!)` |
| Tempo, melhor caso (desce direto à solução e poda o resto) | `O(n⁴)` |
| Memória | `O(n²)` |

A memória inclui a matriz e as listas de filhos dos até `n` níveis da recursão.

**Conclusão:** o Branch and Bound é exato e, em geral, explora muito menos estados,
mas seu pior caso **continua fatorial**. Cada nó também custa mais que no Backtracking,
por causa do LI. Por isso, em instâncias pequenas, ele pode ser mais lento mesmo com
menos estados. A vantagem tende a aparecer conforme `n` cresce.

## 6. Como executar

Pelo sistema completo, na raiz do projeto:

```
pip install -r requirements.txt
python pessoa3_integracao/main.py data/matriz_base.json
```

Para compilar só o Branch and Bound no Windows, também na raiz:

```
g++ -std=c++11 -O3 pessoa2_branch_and_bound/branch_and_bound.cpp -o pessoa2_branch_and_bound/branch_and_bound.exe -static-libgcc -static-libstdc++
```

Isso é opcional: `branch_and_bound.py` compila o C++ ao ser importado, se ainda não
houver executável ou se o `.cpp` for mais novo que ele.

O executável lê da entrada padrão `n origem`, seguido da matriz, e devolve um JSON.

**Requisitos da entrada:** a matriz deve ser completa. Como no Backtracking, um `0`
fora da diagonal é um trecho de custo zero, **não** a falta de estrada. O C++ aceita
apenas inteiros e recusa decimais. Nesse caso, `branch_and_bound.py` usa a versão em
Python. O C++ do Backtracking não faz essa verificação, então **use apenas
custos inteiros** ao comparar os dois.

**Sobre a tabela do `main.py`:**

- **A coluna aparece como `[Py]`** porque esse texto é fixo no `main.py`. O algoritmo
  executado é o C++. Se a versão em Python for usada, aparece a mensagem
  `[AVISO] Branch and Bound em Python, sem o C++`.
- **Os tempos não são comparáveis.** No Backtracking, o `main.py` mostra o tempo medido
  dentro do C++. No Branch and Bound, ele mede a chamada inteira, incluindo abrir o
  executável e trocar os dados, o que leva vários milissegundos. A compilação fica fora
  da medição, pois ocorre na importação.
- **Para comparar os tempos**, execute os dois programas C++ diretamente, com a mesma
  entrada, e compare o `tempo_ms` de cada JSON. Em versões antigas do MinGW (como o
  g++ 6.3), o relógio avança em passos de cerca de 1 ms. Use um g++ mais recente (como
  o do MSYS2) ou instâncias maiores.

Nada disso afeta o custo, a rota ou a contagem de estados.
