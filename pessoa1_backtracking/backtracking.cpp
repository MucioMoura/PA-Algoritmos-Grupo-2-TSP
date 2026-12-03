#include <iostream>
#include <vector>
#include <limits>
#include <chrono>

using namespace std;

// Estrutura para armazenar os resultados (Codigo da Pessoa 1)
struct Resultado {
    vector<int> rota;
    long long custo = numeric_limits<long long>::max();
    unsigned long long estadosExplorados = 0;
    unsigned long long rotasAvaliadas = 0;
    double tempoMs = 0;
};

// Funcao recursiva de exploracao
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

    for (int proxima = 0; proxima < static_cast<int>(matriz.size()); proxima++) {
        if (!visitadas[proxima]) {
            visitadas[proxima] = true;
            rota.push_back(proxima);

            explorar(matriz, origem, proxima, custo + matriz[atual][proxima], rota, visitadas, resultado);

            rota.pop_back();
            visitadas[proxima] = false;
        }
    }
}

// Funcao principal do algoritmo Backtracking
Resultado backtracking(const vector<vector<int>>& matriz, int origem = 0) {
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

// Entrada via stdin e saida JSON para integracao com o main.py
int main() {
    int n, origem;
    if (!(cin >> n >> origem)) return 1;

    vector<vector<int>> matriz(n, vector<int>(n));
    for (int i = 0; i < n; i++) {
        for (int j = 0; j < n; j++) {
            cin >> matriz[i][j];
        }
    }

    Resultado res = backtracking(matriz, origem);

    cout << "{\"rota\":[";
    for (size_t i = 0; i < res.rota.size(); i++) {
        if (i > 0) cout << ",";
        cout << res.rota[i];
    }
    cout << "],\"custo\":" << res.custo
         << ",\"estados\":" << res.estadosExplorados
         << ",\"rotas_avaliadas\":" << res.rotasAvaliadas
         << ",\"tempo_ms\":" << res.tempoMs << "}" << endl;

    return 0;
}
