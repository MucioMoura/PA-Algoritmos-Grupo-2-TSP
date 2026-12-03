#include <algorithm>
#include <chrono>
#include <iostream>
#include <limits>
#include <vector>

using namespace std;

const long long INFINITO = numeric_limits<long long>::max();

struct Resultado {
    vector<int> rota;
    long long custo = INFINITO;
    unsigned long long estadosExplorados = 0;
    unsigned long long limitesCalculados = 0;
    unsigned long long podas = 0;
    unsigned long long rotasAvaliadas = 0;
    double tempoMs = 0;
};

struct Filho {
    int cidade;
    long long custo;
    long long limite;
};

// calcula o limite inferior reduzindo as linhas e as colunas
long long calcularLimiteInferior(
    const vector<vector<int>>& matriz,
    int origem,
    int atual,
    long long custo,
    const vector<bool>& visitadas
) {
    vector<int> linhas = {atual};
    vector<int> colunas = {origem};
    for (int c = 0; c < static_cast<int>(matriz.size()); c++) {
        if (!visitadas[c]) {
            linhas.push_back(c);
            colunas.push_back(c);
        }
    }

    // so falta voltar pra origem
    if (linhas.size() == 1) return custo + matriz[atual][origem];

    auto permitida = [&](int de, int para) {
        return de != para && !(de == atual && para == origem);
    };

    long long limite = custo;

    // reduz as linhas
    vector<long long> menorSaida(linhas.size(), INFINITO);
    for (size_t i = 0; i < linhas.size(); i++) {
        for (int para : colunas) {
            if (permitida(linhas[i], para)) {
                menorSaida[i] = min<long long>(menorSaida[i], matriz[linhas[i]][para]);
            }
        }
        limite += menorSaida[i];
    }

    // reduz as colunas
    for (int para : colunas) {
        long long menorSobra = INFINITO;
        for (size_t i = 0; i < linhas.size(); i++) {
            if (permitida(linhas[i], para)) {
                menorSobra = min(menorSobra, matriz[linhas[i]][para] - menorSaida[i]);
            }
        }
        limite += menorSobra;
    }

    return limite;
}

void explorar(
    const vector<vector<int>>& matriz,
    int origem,
    int atual,
    long long custo,
    vector<int>& rota,
    vector<bool>& visitadas,
    Resultado& resultado
) {
    resultado.estadosExplorados++;

    if (rota.size() == matriz.size()) {
        resultado.rotasAvaliadas++;
        long long total = custo + matriz[atual][origem];

        if (total < resultado.custo) {
            resultado.custo = total;
            resultado.rota = rota;
            resultado.rota.push_back(origem);
        }
        return;
    }

    vector<Filho> filhos;
    for (int proxima = 0; proxima < static_cast<int>(matriz.size()); proxima++) {
        if (!visitadas[proxima]) {
            long long novoCusto = custo + matriz[atual][proxima];

            visitadas[proxima] = true;
            long long limite = calcularLimiteInferior(matriz, origem, proxima, novoCusto, visitadas);
            visitadas[proxima] = false;

            resultado.limitesCalculados++;
            filhos.push_back({proxima, novoCusto, limite});
        }
    }

    // ordena pelo menor limite
    stable_sort(filhos.begin(), filhos.end(), [](const Filho& a, const Filho& b) {
        return a.limite < b.limite;
    });

    for (size_t i = 0; i < filhos.size(); i++) {
        // poda: nao tem como melhorar a melhor rota
        if (filhos[i].limite >= resultado.custo) {
            resultado.podas += filhos.size() - i;
            break;
        }

        int proxima = filhos[i].cidade;
        visitadas[proxima] = true;
        rota.push_back(proxima);

        explorar(matriz, origem, proxima, filhos[i].custo, rota, visitadas, resultado);

        rota.pop_back();
        visitadas[proxima] = false;
    }
}

Resultado branchAndBound(const vector<vector<int>>& matriz, int origem = 0) {
    int n = matriz.size();
    Resultado resultado;
    vector<bool> visitadas(n, false);
    vector<int> rota = {origem};
    visitadas[origem] = true;

    auto inicio = chrono::steady_clock::now();
    explorar(matriz, origem, origem, 0, rota, visitadas, resultado);
    auto fim = chrono::steady_clock::now();

    resultado.tempoMs = chrono::duration<double, milli>(fim - inicio).count();
    return resultado;
}

// le a matriz e imprime o resultado em JSON
int main() {
    int n, origem;
    if (!(cin >> n >> origem) || n < 1 || origem < 0 || origem >= n) {
        cerr << "Entrada invalida: informe n >= 1 e 0 <= origem < n." << endl;
        return 1;
    }

    vector<vector<int>> matriz(n, vector<int>(n));
    for (int i = 0; i < n; i++) {
        for (int j = 0; j < n; j++) {
            if (!(cin >> matriz[i][j])) {
                cerr << "Entrada invalida: a matriz deve ter n x n numeros inteiros." << endl;
                return 1;
            }
        }
    }

    // verifica se sobrou algo na entrada
    char sobra;
    if (cin >> sobra) {
        cerr << "Entrada invalida: ha dados alem da matriz n x n de inteiros." << endl;
        return 1;
    }

    Resultado res = branchAndBound(matriz, origem);

    cout << "{\"rota\":[";
    for (size_t i = 0; i < res.rota.size(); i++) {
        if (i > 0) cout << ",";
        cout << res.rota[i];
    }
    cout << "],\"custo\":" << res.custo
         << ",\"estados\":" << res.estadosExplorados
         << ",\"limites_calculados\":" << res.limitesCalculados
         << ",\"podas\":" << res.podas
         << ",\"rotas_avaliadas\":" << res.rotasAvaliadas
         << ",\"tempo_ms\":" << res.tempoMs << "}" << endl;

    return 0;
}
