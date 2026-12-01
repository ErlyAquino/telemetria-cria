"""Coleta 2 min de leituras de uma etapa do teste de calibração da condutividade.

    python3 coletar.py <etapa>

Lê /api/nos do servidor a cada 2 s e guarda as leituras novas de condutividade do
teste/no13 e de temperatura e umidade do teste/no8 (DHT22) em etapa-<etapa>.csv.
"""
import csv, json, statistics, sys, time, urllib.request
from pathlib import Path

etapa = sys.argv[1]
DURACAO_S = 120
visto, linhas = set(), []
inicio = time.time()
primeira = True
while time.time() - inicio < DURACAO_S + 12:
    nos = json.load(urllib.request.urlopen("http://localhost:3000/api/nos", timeout=5))
    for n in nos:
        for no, grandezas in (("no13", ("condutividade", "tds", "tensao")), ("no8", ("temperatura", "umidade"))):
            if n["projeto"] == "teste" and n["no"] == no:
                for g in grandezas:
                    l = n["grandezas"].get(g)
                    if l and (no, g, l["t"]) not in visto:
                        visto.add((no, g, l["t"]))
                        # a primeira passada só marca o que já estava lá: é de antes do início
                        if not primeira and l["t"] / 1000 <= inicio + DURACAO_S:
                            linhas.append((l["t"], no, g, l["valor"], l["unidade"]))
    primeira = False
    time.sleep(2)
linhas.sort()
with open(Path(__file__).parent / f"etapa-{etapa}.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["t_ms", "no", "grandeza", "valor", "unidade"]); w.writerows(linhas)
for g in ("condutividade", "tensao", "temperatura", "umidade"):
    v = [l[3] for l in linhas if l[2] == g]
    if v:
        print(f"{g}: n={len(v)} media={statistics.mean(v):.2f} dp={statistics.pstdev(v) if len(v)<2 else statistics.stdev(v):.2f} min={min(v):.2f} max={max(v):.2f}")
    else:
        print(f"{g}: NENHUMA leitura")
