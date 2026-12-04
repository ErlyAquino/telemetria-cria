"""Exporta para dados/ o que o relatório do ensaio final usa.

    python3 exportar_dados.py

- dados/leituras-noN.csv       leituras brutas de cada nó (exportação do painel, formato internacional)
- dados/filtrado-no12-ph.csv   pH depois do filtro do servidor, com a coluna `descartada`
- dados/latencia-painel.csv    cada medida de latência feita pelo painel aberto com ?medir=1

As duas primeiras vêm das rotas do painel (`/api/exportar.csv` e `/api/filtrado.csv`), que
entregam as últimas N horas: o corte no período do ensaio é feito em gerar_relatorio.py.
A latência vem direto do InfluxDB (medida `latencia_painel`), com o INFLUX_* do .env da raiz.
Só usa a biblioteca padrão do Python.
"""
import csv
import io
import urllib.request
from pathlib import Path

AQUI = Path(__file__).parent
RAIZ = AQUI.parent.parent
DADOS = AQUI / "dados"
DADOS.mkdir(exist_ok=True)
PAINEL = "http://localhost:3000"
NOS = ["no6", "no7", "no8", "no10", "no11", "no12", "no13"]
INICIO, FIM = "2026-12-03T15:30:00-03:00", "2026-12-04T13:37:00-03:00"


def baixar(url, destino):
    with urllib.request.urlopen(url, timeout=300) as r:
        destino.write_bytes(r.read())
    print(f"{destino.name}: {sum(1 for _ in destino.open()) - 1} linhas")


for no in NOS:
    baixar(f"{PAINEL}/api/exportar.csv?projeto=teste&no={no}&horas=24&formato=internacional",
           DADOS / f"leituras-{no}.csv")
baixar(f"{PAINEL}/api/filtrado.csv?projeto=teste&no=no12&grandeza=ph&minutos=1440&formato=internacional",
       DADOS / "filtrado-no12-ph.csv")

# ---------------------------------------------------------------- latência
env = dict(l.strip().split("=", 1) for l in (RAIZ / ".env").read_text().splitlines()
           if "=" in l and not l.lstrip().startswith("#"))
url = env.get("INFLUX_URL", "http://localhost:8086").strip('"')
org = env.get("INFLUX_ORG", "cria").strip('"')
bucket = env.get("INFLUX_BUCKET", "telemetria").strip('"')
consulta = f'''from(bucket: "{bucket}")
  |> range(start: {INICIO}, stop: {FIM})
  |> filter(fn: (r) => r._measurement == "latencia_painel" and r._field == "ms" and r.projeto == "teste")
  |> keep(columns: ["_time", "no", "grandeza", "_value"])'''
pedido = urllib.request.Request(
    f"{url}/api/v2/query?org={org}", data=consulta.encode(),
    headers={"Authorization": "Token " + env["INFLUX_TOKEN"].strip('"'),
             "Content-Type": "application/vnd.flux", "Accept": "application/csv"})
with urllib.request.urlopen(pedido, timeout=300) as r:
    texto = r.read().decode()
linhas = [l for l in csv.DictReader(io.StringIO(texto)) if l.get("_time") and l["_time"] != "_time"]
linhas.sort(key=lambda l: l["_time"])
with (DADOS / "latencia-painel.csv").open("w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["t_utc", "no", "grandeza", "ms"])
    for l in linhas:
        w.writerow([l["_time"], l["no"], l["grandeza"], l["_value"]])
print(f"latencia-painel.csv: {len(linhas)} linhas, de {linhas[0]['_time']} a {linhas[-1]['_time']}")
