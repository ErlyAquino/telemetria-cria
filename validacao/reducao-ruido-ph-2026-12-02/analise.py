"""Análise do ruído do pH e comparação dos métodos de redução de ruído (nó teste/no12).

Lê dados/leituras-no12.csv (exportado do servidor), mede o ruído, compara os
filtros num ensaio com sinal conhecido e desenha as figuras em figuras/.
O filtro adotado é o do servidor: a análise chama o mesmo código, por filtrar.mjs.

É importado por gerar_relatorio.py, que escreve o relatório com os números daqui.
Precisa de pandas, matplotlib e do Node.js (o do servidor).
"""
import json
import subprocess
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

AQUI = Path(__file__).parent
FIG = AQUI / "figuras"
FIG.mkdir(exist_ok=True)
FUSO = "America/Recife"

# As mesmas cores da aba do painel: leituras em âmbar, estimativa em azul.
AZUL, AMBAR, VERDE, ROXO = "#1f6fb2", "#b86e00", "#1a7f37", "#7a4fb5"
TEXTO, TEXTO2, GRADE = "#191919", "#666666", "#e3e3e3"
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": "#bbbbbb",
    "axes.labelcolor": TEXTO2, "xtick.color": TEXTO2, "ytick.color": TEXTO2,
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
    "grid.color": GRADE, "grid.linewidth": 0.6, "axes.titlesize": 10,
    "axes.titleweight": "bold", "axes.titlecolor": TEXTO, "axes.titlelocation": "left",
    "figure.dpi": 200, "savefig.bbox": "tight", "axes.axisbelow": True,
})


# ----------------------------------------------------------------------------
# Leituras e filtros

def ler_ph():
    d = pd.read_csv(AQUI / "dados" / "leituras-no12.csv")
    d = d[d.grandeza == "ph"].sort_values("t_ms")
    d["t"] = pd.to_datetime(d.t_ms, unit="ms", utc=True).dt.tz_convert(FUSO)
    return d.set_index("t")[["valor", "t_ms"]]


def filtro_do_servidor(t_ms, valores, **parametros):
    """O filtro de servidor/src/filtro.js, chamado pelo Node. Devolve um DataFrame."""
    entrada = "\n".join(f"{int(t)},{float(v)!r}" for t, v in zip(t_ms, valores)) + "\n"
    saida = subprocess.run(
        ["node", str(AQUI / "filtrar.mjs"), json.dumps(parametros)],
        input=entrada, capture_output=True, text=True, check=True,
    ).stdout
    from io import StringIO
    return pd.read_csv(StringIO(saida))


def media_movel(z, n):
    return pd.Series(z).rolling(n, min_periods=1).mean().values


def mediana_movel(z, n):
    return pd.Series(z).rolling(n, min_periods=1).median().values


def exponencial(z, alfa):
    y = np.empty(len(z))
    y[0] = z[0]
    for i in range(1, len(z)):
        y[i] = y[i - 1] + alfa * (z[i] - y[i - 1])
    return y


# Kalman sem os acréscimos: ruído fixo, sem corte de picos e sem detector de degrau.
SEM_ACRESCIMOS = dict(minimoParaMedirRuido=10**9, corte=10**9, limiar=10**9)

# ----------------------------------------------------------------------------
# 1. O ruído

ph = ler_ph()
serie = ph.valor
INICIO, FIM = serie.index[0], serie.index[-1]
HORAS = (FIM - INICIO).total_seconds() / 3600

NOITES = {
    "A": ("30/11 20h a 01/12 07h", "2026-11-30 20:00", "2026-12-01 07:00"),
    "B": ("02/12 00h a 06h", "2026-12-02 00:00", "2026-12-02 06:00"),
}
BLOCOS = (1, 3, 6, 12, 30, 60, 180)
noites = {}
for chave, (rotulo, a, b) in NOITES.items():
    s = serie[a:b]
    # Resíduo: a leitura menos a média de 30 minutos em volta dela.
    res = (s - s.rolling(181, center=True, min_periods=60).mean()).dropna()
    curva = []
    for m in BLOCOS:
        medias = s.values[: len(s) // m * m].reshape(-1, m).mean(axis=1)
        # Desvio entre blocos vizinhos (variância de Allan): não conta a deriva lenta.
        curva.append(np.sqrt(0.5 * np.mean(np.diff(medias) ** 2)))
    noites[chave] = dict(
        rotulo=rotulo, n=len(s), media=s.mean(), residuo=res, sd=res.std(),
        acf1=res.autocorr(1), curtose=res.kurt(), curva=curva,
        fora3=(res.abs() > 3 * res.std()).mean(),
    )

extremos = serie[(serie < 6.8) | (serie > 8.8)]

# ----------------------------------------------------------------------------
# 2. Ensaio com sinal conhecido: nível inventado + ruído real das duas noites

def cenario(ruido, semente=1):
    n = len(ruido)
    v = np.full(n, 7.70)
    i1 = int(n * 0.20)
    v[i1:] += 0.25                                       # degrau de +0,25
    i2, i3 = int(n * 0.40), int(n * 0.60)
    v[i2:i3] += np.linspace(0, -0.20, i3 - i2)           # rampa de -0,20
    v[i3:] -= 0.20
    i4 = int(n * 0.80)
    v[i4:] -= 0.10                                       # degrau pequeno de -0,10
    z = v + ruido
    rng = np.random.default_rng(semente)
    picos = rng.choice(np.arange(60, n - 60), 6, replace=False)
    z[picos] += rng.choice([-1.5, 1.5], 6)               # seis picos de 1,5
    return v, z, (i1, i4), picos


def medir(v, y, degraus, picos, incerteza=None):
    plano = np.ones(len(v), bool)
    for i in degraus:
        plano[i : i + 90] = False                        # 15 min depois de cada degrau
    plano[:60] = False
    i1 = degraus[0]
    alvo = v[i1 - 1] + 0.9 * 0.25
    t90 = next((j for j in range(600) if np.all(y[i1 + j : i1 + j + 6] >= alvo)), None)
    r = dict(
        rmse=np.sqrt(np.mean((y - v) ** 2)),
        plano=np.sqrt(np.mean((y[plano] - v[plano]) ** 2)),
        t90=None if t90 is None else t90 * 10,
        pico=max(abs(y[p] - v[p]) for p in picos),
    )
    if incerteza is not None:
        r["cobertura"] = np.mean(np.abs(y - v)[plano] <= 2 * incerteza[plano])
    return r


METODOS = [
    "Leitura bruta", "Média móvel de 1 min (6)", "Média móvel de 10 min (60)",
    "Mediana móvel de 10 min (61)", "Média exponencial (α = 0,03)",
    "Kalman simples", "Filtro adotado",
]
ensaio = {}        # noite -> { método -> métricas }
tracos = {}        # noite -> séries para a figura
falsos = {}        # noite -> degraus marcados em nível constante
for chave, n in noites.items():
    ruido = n["residuo"].values
    v, z, degraus, picos = cenario(ruido)
    t = np.arange(len(z)) * 10_000 + 1_800_000_000_000
    simples = filtro_do_servidor(t, z, **SEM_ACRESCIMOS)
    adotado = filtro_do_servidor(t, z)
    saidas = {
        "Leitura bruta": (z, None),
        "Média móvel de 1 min (6)": (media_movel(z, 6), None),
        "Média móvel de 10 min (60)": (media_movel(z, 60), None),
        "Mediana móvel de 10 min (61)": (mediana_movel(z, 61), None),
        "Média exponencial (α = 0,03)": (exponencial(z, 0.03), None),
        "Kalman simples": (simples.filtrado.values, simples.incerteza.values),
        "Filtro adotado": (adotado.filtrado.values, adotado.incerteza.values),
    }
    ensaio[chave] = {nome: medir(v, y, degraus, picos, inc) for nome, (y, inc) in saidas.items()}
    ensaio[chave]["Filtro adotado"]["degraus"] = int(adotado.degrau.sum())
    tracos[chave] = dict(v=v, z=z, degraus=degraus, picos=picos, saidas=saidas, marcados=np.flatnonzero(adotado.degrau.values))
    constante = filtro_do_servidor(t, 7.7 + ruido)
    falsos[chave] = dict(n=int(constante.degrau.sum()), horas=len(ruido) / 360, sd=constante.filtrado.values[60:].std())

# ----------------------------------------------------------------------------
# 3. O filtro nas leituras reais

real = filtro_do_servidor(ph.t_ms.values, serie.values)
real.index = serie.index
for chave, (rotulo, a, b) in NOITES.items():
    r = real[a:b]
    ref = r.bruto.rolling(181, center=True, min_periods=60).mean()
    noites[chave].update(
        sd_filtrado=(r.filtrado - ref).dropna().std(),
        incerteza=r.incerteza.mean(), ruido_medido=r.ruido.mean(),
        degraus=int(r.degrau.sum()),
    )
degraus_reais = real[real.degrau == 1]

# ----------------------------------------------------------------------------
# Figuras

def eixo_horas(ax, intervalo=6, dia=False):
    ax.xaxis.set_major_locator(mdates.HourLocator(byhour=range(0, 24, intervalo), tz=FUSO))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%d/%m %Hh" if dia else "%Hh", tz=FUSO))


def eixo_minutos(ax, intervalo=10):
    ax.xaxis.set_major_locator(mdates.MinuteLocator(byminute=range(0, 60, intervalo), tz=FUSO))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M", tz=FUSO))


def desenhar_real(ax, r, titulo, faixa=True, tamanho=1.2):
    ax.plot(r.index, r.bruto, ".", color=AMBAR, ms=tamanho, alpha=0.55, label="leituras do nó", rasterized=True)
    if faixa:
        ax.fill_between(r.index, r.filtrado - 2 * r.incerteza, r.filtrado + 2 * r.incerteza, color=AZUL, alpha=0.22, lw=0, label="faixa de 95%")
    ax.plot(r.index, r.filtrado, color=AZUL, lw=1.3, label="estimativa do filtro")
    d = r[r.degrau == 1]
    if len(d):
        ax.plot(d.index, d.filtrado, "^", color=TEXTO, ms=4, label="degrau detectado")
    ax.set_title(titulo)
    ax.set_ylabel("pH")


def virgula(*eixos):
    """Vírgula decimal nos números do eixo vertical."""
    from matplotlib.ticker import FuncFormatter
    for ax in eixos:
        ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.2f}".rstrip("0").rstrip(".").replace(".", ",") if v % 1 else f"{v:.0f}"))


def legenda(fig, ax, colunas, y=-0.02):
    """Legenda abaixo da figura, com os pontos das leituras em tamanho visível."""
    from matplotlib.lines import Line2D
    marcas, rotulos = ax.get_legend_handles_labels()
    marcas = [Line2D([], [], marker=".", ls="", color=AMBAR, ms=7) if r.startswith("leituras") else m for m, r in zip(marcas, rotulos)]
    fig.legend(marcas, rotulos, loc="upper center", bbox_to_anchor=(0.5, y), ncol=colunas, frameon=False, fontsize=8)


# F1: todas as leituras e a estimativa
fig, ax = plt.subplots(figsize=(7.4, 3.0))
desenhar_real(ax, real, f"As {len(real):,} leituras de pH e a estimativa do filtro".replace(",", "."), faixa=False, tamanho=0.9)
ax.set_ylim(6.9, 8.75)
ax.xaxis.set_major_locator(mdates.HourLocator(byhour=(0, 12), tz=FUSO))
ax.xaxis.set_minor_locator(mdates.HourLocator(byhour=(6, 18), tz=FUSO))
ax.xaxis.set_major_formatter(mdates.DateFormatter("%d/%m %Hh", tz=FUSO))
legenda(fig, ax, 3)
virgula(ax)
fig.savefig(FIG / "f1-leituras-e-estimativa.png")
plt.close(fig)

# F2: o ruído — distribuição e queda com a média
fig, (a1, a2) = plt.subplots(1, 2, figsize=(7.4, 2.9), gridspec_kw={"wspace": 0.28})
caixas = np.linspace(-0.5, 0.5, 51)
for chave, cor in (("A", AMBAR), ("B", AZUL)):
    n = noites[chave]
    a1.hist(n["residuo"], bins=caixas, density=True, histtype="stepfilled", color=cor, alpha=0.35, lw=0)
    x = np.linspace(-0.5, 0.5, 300)
    a1.plot(x, np.exp(-0.5 * (x / n["sd"]) ** 2) / (n["sd"] * np.sqrt(2 * np.pi)), color=cor, lw=1.2)
a1.text(0.49, 2.2, f"noite A\ndesvio-padrão\n{noites['A']['sd']:.3f}".replace(".", ","), color=AMBAR, fontsize=8, ha="right")
a1.text(-0.49, 4.6, f"noite B\ndesvio-padrão\n{noites['B']['sd']:.3f}".replace(".", ","), color=AZUL, fontsize=8)
a1.set_title("Desvio de cada leitura")
a1.set_xlabel("leitura menos a média de 30 min em volta (pH)")
a1.set_yticks([])
a1.grid(False)
m = np.array(BLOCOS)
for chave, cor in (("A", AMBAR), ("B", AZUL)):
    n = noites[chave]
    a2.plot(m * 10 / 60, n["curva"], "o", color=cor, ms=4, label=f"noite {chave}: medido")
    a2.plot(m * 10 / 60, n["curva"][0] / np.sqrt(m), color=cor, lw=1, label="ruído ÷ raiz do nº de leituras")
a2.set_xscale("log")
a2.set_yscale("log")
a2.set_xticks([1 / 6, 1, 5, 30], ["10 s", "1 min", "5 min", "30 min"])
a2.set_yticks([0.005, 0.01, 0.02, 0.05, 0.1], ["0,005", "0,01", "0,02", "0,05", "0,1"])
a2.minorticks_off()
a2.set_title("Ruído da média")
a2.set_xlabel("tempo de média")
a2.set_ylabel("desvio-padrão (pH)")
a2.legend(frameon=False, fontsize=7.5)
fig.savefig(FIG / "f2-ruido.png")
plt.close(fig)

# F3: resposta dos métodos ao degrau e a um pico (ensaio com sinal conhecido, noite A)
tr = tracos["A"]
i1 = tr["degraus"][0]
pico = int(tr["picos"][np.argmin(np.abs(tr["picos"] - len(tr["v"]) * 0.7))])
fig, (a1, a2) = plt.subplots(1, 2, figsize=(7.4, 3.0), gridspec_kw={"wspace": 0.22})
ESTILOS = {
    "Média móvel de 10 min (60)": (VERDE, "média móvel de 10 min"),
    "Kalman simples": (ROXO, "Kalman simples"),
    "Filtro adotado": (AZUL, "filtro adotado"),
}
for ax, centro, antes, depois, titulo in (
    (a1, i1, 30, 110, "Degrau de 0,25 pH"),
    (a2, pico, 20, 60, "Pico isolado de 1,5 pH"),
):
    trecho = slice(centro - antes, centro + depois)
    minutos = (np.arange(centro - antes, centro + depois) - centro) / 6
    ax.plot(minutos, tr["z"][trecho], ".", color=AMBAR, ms=2.5, alpha=0.6, label="leituras")
    ax.plot(minutos, tr["v"][trecho], color=TEXTO, lw=1, ls="--", label="valor verdadeiro")
    for nome, (cor, rotulo) in ESTILOS.items():
        ax.plot(minutos, tr["saidas"][nome][0][trecho], color=cor, lw=1.4, label=rotulo)
    ax.set_title(titulo)
    ax.set_xlabel("minutos depois do evento")
    ax.set_ylim(7.38, 8.22)
a1.set_ylabel("pH")
fora = tr["z"][pico]
a2.annotate(f"leitura de {fora:.1f}".replace(".", ",") + "\n(fora do gráfico)", xy=(0, 8.21 if fora > 8 else 7.39),
            xytext=(1.2, 8.1 if fora > 8 else 7.47), fontsize=8, color=AMBAR, arrowprops=dict(arrowstyle="->", color=AMBAR, lw=0.8))
legenda(fig, a1, 5, y=-0.04)
a2.set_xticks(range(-2, 11, 2))
virgula(a1, a2)
fig.savefig(FIG / "f3-degrau-e-pico.png")
plt.close(fig)

# F4: dois trechos reais — uma madrugada estável e os degraus da tarde de 02/12
fig, (a1, a2) = plt.subplots(1, 2, figsize=(7.4, 3.0), gridspec_kw={"wspace": 0.22})
desenhar_real(a1, real["2026-12-02 01:00":"2026-12-02 04:00"], "Madrugada de 02/12: solução parada", tamanho=2)
eixo_horas(a1, 1)
a1.set_ylim(7.45, 7.98)
desenhar_real(a2, real["2026-12-02 13:50":"2026-12-02 14:52"], "Tarde de 02/12: dois degraus", tamanho=2.5)
eixo_minutos(a2, 20)
a2.set_ylabel("")
legenda(fig, a2, 4)
virgula(a1, a2)
fig.savefig(FIG / "f4-trechos-reais.png")
plt.close(fig)

if __name__ == "__main__":
    print(f"{len(serie)} leituras, {HORAS:.1f} h, de {INICIO} a {FIM}; extremos: {len(extremos)}")
    for chave, n in noites.items():
        print(chave, {k: (round(float(v), 4) if isinstance(v, (float, np.floating)) else v) for k, v in n.items() if k not in ("residuo", "curva", "rotulo")})
        print("   curva", [round(float(c), 4) for c in n["curva"]])
        for nome in METODOS:
            print(f"   {nome:32s}", {k: (round(float(v), 4) if isinstance(v, (float, np.floating)) else v) for k, v in ensaio[chave][nome].items()})
        print("   nível constante:", falsos[chave])
    print("degraus nas leituras reais:", len(degraus_reais))
    print(degraus_reais.groupby(degraus_reais.index.floor("1h")).size().to_string())
