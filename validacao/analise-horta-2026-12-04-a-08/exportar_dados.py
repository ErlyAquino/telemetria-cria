"""Exporta para dados/ o que a análise da horta de 04 a 08/12/2026 usa.

    python3 exportar_dados.py        (só a biblioteca padrão)
    uv run python exportar_dados.py  (com o Pillow instalado, mede também o brilho das fotos)

- dados/medianas-1min.csv   mediana de cada minuto de cada grandeza, de 01/12 00h00 a 08/12 08h00
                            (os dias 01 a 03/12 entram só como contexto)
- dados/medianas-1min-crescimento.csv   o mesmo, de 26/11 00h00 a 03/12 00h00: os dias em que as mudas
                            cresceram, para o segundo vídeo de gerar_timelapse.py
- dados/sala-10min.csv      temperatura e umidade da sala (no8), mediana de 10 min, de 24/11 a 04/12
- dados/brilho-fotos.csv    brilho médio (0 a 255) e ruído de cada foto da câmera, de 25/11 a 08/12, 08h00.
                            O ruído é a diferença média entre a foto e ela mesma passada por um filtro
                            de mediana: fica perto de 1 com luz boa e passa de 2 quando a câmera força o ganho

Tudo vem do InfluxDB do servidor (medida `leitura`), com o INFLUX_* do .env da raiz, e das fotos
em servidor/imagens/. As horas saem no horário de Recife (UTC−3).
"""
import csv
import datetime as dt
import io
import urllib.request
from pathlib import Path

AQUI = Path(__file__).parent
RAIZ = AQUI.parent.parent
DADOS = AQUI / "dados"
DADOS.mkdir(exist_ok=True)
RECIFE = dt.timezone(dt.timedelta(hours=-3))

env = dict(l.strip().split("=", 1) for l in (RAIZ / ".env").read_text().splitlines()
           if "=" in l and not l.lstrip().startswith("#"))
URL = env.get("INFLUX_URL", "http://localhost:8086").strip('"')
ORG = env.get("INFLUX_ORG", "cria").strip('"')
BUCKET = env.get("INFLUX_BUCKET", "telemetria").strip('"')


def consultar(flux):
    pedido = urllib.request.Request(
        f"{URL}/api/v2/query?org={ORG}", data=flux.encode(),
        headers={"Authorization": "Token " + env["INFLUX_TOKEN"].strip('"'),
                 "Content-Type": "application/vnd.flux", "Accept": "application/csv"})
    with urllib.request.urlopen(pedido, timeout=600) as r:
        texto = r.read().decode()
    return [l for l in csv.DictReader(io.StringIO(texto)) if l.get("_time") and l["_time"] != "_time"]


def gravar(nome, linhas):
    linhas.sort(key=lambda l: (l["no"], l["grandeza"], l["_time"]))
    with (DADOS / nome).open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["hora", "no", "grandeza", "valor"])
        for l in linhas:
            t = dt.datetime.fromisoformat(l["_time"][:19] + "+00:00").astimezone(RECIFE)
            w.writerow([t.strftime("%Y-%m-%d %H:%M:%S"), l["no"], l["grandeza"], f"{float(l['_value']):.6g}"])
    print(f"{nome}: {len(linhas)} linhas")


# timeSrc "_start": cada linha leva a hora do INÍCIO da janela.
gravar("medianas-1min.csv", consultar(f'''from(bucket: "{BUCKET}")
  |> range(start: 2026-12-01T00:00:00-03:00, stop: 2026-12-08T08:00:00-03:00)
  |> filter(fn: (r) => r._measurement == "leitura" and r._field == "valor" and r.projeto == "teste")
  |> filter(fn: (r) => r.grandeza != "tds-ligado" and r.grandeza != "tds" and r.grandeza != "fotos" and r.grandeza != "pendentes")
  |> aggregateWindow(every: 1m, fn: median, createEmpty: false, timeSrc: "_start")
  |> keep(columns: ["_time", "no", "grandeza", "_value"])'''))

gravar("medianas-1min-crescimento.csv", consultar(f'''from(bucket: "{BUCKET}")
  |> range(start: 2026-11-26T00:00:00-03:00, stop: 2026-12-03T00:00:00-03:00)
  |> filter(fn: (r) => r._measurement == "leitura" and r._field == "valor" and r.projeto == "teste")
  |> filter(fn: (r) => r.grandeza != "tds-ligado" and r.grandeza != "tds" and r.grandeza != "fotos" and r.grandeza != "pendentes")
  |> aggregateWindow(every: 1m, fn: median, createEmpty: false, timeSrc: "_start")
  |> keep(columns: ["_time", "no", "grandeza", "_value"])'''))

gravar("sala-10min.csv", consultar(f'''from(bucket: "{BUCKET}")
  |> range(start: 2026-11-24T00:00:00-03:00, stop: 2026-12-08T08:00:00-03:00)
  |> filter(fn: (r) => r._measurement == "leitura" and r._field == "valor" and r.projeto == "teste" and r.no == "no8")
  |> aggregateWindow(every: 10m, fn: median, createEmpty: false, timeSrc: "_start")
  |> keep(columns: ["_time", "no", "grandeza", "_value"])'''))

# ------------------------------------------------------------------ fotos
try:
    from PIL import Image, ImageChops, ImageFilter, ImageStat
except ImportError:
    print("brilho-fotos.csv: não gerado (falta o Pillow)")
else:
    linhas = []
    for dia in sorted((RAIZ / "servidor/imagens/teste/no10").iterdir()):
        if not ("2026-11-25" <= dia.name <= "2026-12-08"):
            continue
        for foto in sorted(dia.glob("*.jpg")):
            hora = f"{dia.name} {foto.stem.replace('-', ':')}"
            if hora >= "2026-12-08 08:00:00":
                continue
            with Image.open(foto) as im:
                cinza = im.convert("L")
                brilho = ImageStat.Stat(cinza.resize((160, 120))).mean[0]
                pequena = cinza.resize((400, 300))
                ruido = ImageStat.Stat(ImageChops.difference(pequena, pequena.filter(ImageFilter.MedianFilter(3)))).mean[0]
            linhas.append((hora, f"{brilho:.1f}", f"{ruido:.2f}"))
    with (DADOS / "brilho-fotos.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["hora", "brilho", "ruido"])
        w.writerows(linhas)
    print(f"brilho-fotos.csv: {len(linhas)} fotos")
