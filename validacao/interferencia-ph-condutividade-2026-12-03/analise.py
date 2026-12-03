"""Ensaios de 03/12/2026 com a sonda de pH (nó teste/no12) e a de condutividade (teste/no13).

Lê as leituras exportadas do servidor (pasta dados/), mede cada condição dos
ensaios e desenha as figuras em figuras/. É importado por gerar_caderno.py,
que escreve o caderno de laboratório com os números daqui.

Precisa de pandas e matplotlib (por exemplo, o ambiente uv de
claudin-rob/python-dados, na máquina do servidor).
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.ticker import FuncFormatter

AQUI = Path(__file__).parent
DADOS = AQUI / "dados"
FIG = AQUI / "figuras"
FIG.mkdir(exist_ok=True)
FUSO = "America/Recife"
DIA = "2026-12-03 "

# As cores da aba do painel: leituras em âmbar, estimativa do filtro em azul.
AZUL, AMBAR, ROXO, CINZA = "#1f6fb2", "#b86e00", "#7a4fb5", "#777777"
TEXTO, TEXTO2, GRADE = "#191919", "#666666", "#e3e3e3"
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": "#bbbbbb",
    "axes.labelcolor": TEXTO2, "xtick.color": TEXTO2, "ytick.color": TEXTO2,
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
    "grid.color": GRADE, "grid.linewidth": 0.6, "axes.titlesize": 9.5,
    "axes.titleweight": "bold", "axes.titlecolor": TEXTO, "axes.titlelocation": "left",
    "figure.dpi": 200, "savefig.bbox": "tight", "axes.axisbelow": True,
})


# ----------------------------------------------------------------------------
# Leituras

def ler(no):
    d = pd.read_csv(DADOS / f"leituras-{no}.csv")
    d["t"] = pd.to_datetime(d.t_ms, unit="ms", utc=True).dt.tz_convert(FUSO)
    return d.set_index("t").sort_index()


def grandeza(d, nome):
    return d[d.grandeza == nome].valor.rename(nome)


no11, no12, no13 = ler("no11"), ler("no12"), ler("no13")
ph = grandeza(no12, "ph")[DIA + "00:00":]
tensao_ph = grandeza(no12, "tensao")[DIA + "00:00":]
espalhamento = grandeza(no12, "ruido")[DIA + "00:00":]
tensao_cond = grandeza(no13, "tensao")[DIA + "00:00":]
condutividade = grandeza(no13, "condutividade")[DIA + "00:00":]
temperatura = grandeza(no11, "temperatura")[DIA + "00:00":]
FIM = ph.index[-1]
REINICIOS = {no: int(d[DIA + "00:00":].boot.nunique()) - 1 for no, d in (("no12", no12), ("no13", no13))}

# pH e espalhamento saem da mesma medida, publicados com milissegundos de diferença.
par = pd.merge_asof(
    ph.to_frame(), espalhamento.rename("esp").to_frame(),
    left_index=True, right_index=True, tolerance=pd.Timedelta("2s"), direction="nearest",
).dropna()

filtrado = pd.read_csv(DADOS / "filtrado-no12-ph.csv")
filtrado["t"] = pd.to_datetime(filtrado.t_ms, unit="ms", utc=True).dt.tz_convert(FUSO)
filtrado = filtrado.set_index("t").sort_index()[DIA + "00:00":]


def ruido_de_uma_leitura(valores):
    """Desvio-padrão do ruído pelas diferenças sucessivas (não se engana com deriva lenta)."""
    d = np.diff(np.asarray(valores))
    return 1.4826 * np.median(np.abs(d - np.median(d))) / np.sqrt(2)


# ----------------------------------------------------------------------------
# As manobras do dia. As horas vêm das leituras do servidor (primeira leitura
# depois da manobra); as marcadas com "inferida" não foram anotadas na hora.

MANOBRAS = [
    ("1", "12:55:50", "sonda de pH sai do balde e vai para um copo de água mineral"),
    ("2", "13:10:00", "sonda de pH volta ao balde, com a de condutividade ainda lá"),
    ("3", "13:11:05", "sonda de condutividade sai do balde e vai para o copo"),
    ("4", "13:15:15", "sonda de pH presa, longe da queda de água (hora aproximada)"),
    ("5", "13:17:10", "bomba desligada (hora inferida das leituras)"),
    ("6", "13:21:10", "bomba ligada de novo (hora inferida das leituras)"),
    ("7", "13:42:30", "sonda de condutividade volta ao balde, com a de pH presa"),
    ("8", "14:05:40", "sonda de condutividade sai do balde de novo e volta para o copo"),
]

# Condições medidas: trechos sem as leituras de transição logo depois de cada manobra.
# (chave, depois de qual manobra, onde, sonda de pH, bomba, início, fim)
CONDICOES = [
    ("antes", "–", "Balde, as duas sondas juntas", "solta", "ligada", "10:00:00", "12:55:40"),
    ("copo", "1", "Copo de água mineral, pH sozinho", "parada", "–", "12:59:00", "13:09:55"),
    ("juntas", "2", "Balde, as duas sondas juntas", "solta", "ligada", "13:10:05", "13:10:58"),
    ("solta", "3", "Balde, pH sozinho", "solta", "ligada", "13:11:08", "13:14:58"),
    ("presa", "4", "Balde, pH sozinho", "presa", "ligada", "13:15:18", "13:17:00"),
    ("desligada", "5", "Balde, pH sozinho", "presa", "desligada", "13:17:40", "13:21:08"),
    ("religada", "6", "Balde, pH sozinho", "presa", "religada", "13:22:10", "13:42:25"),
    ("volta", "7", "Balde, as duas sondas juntas", "presa", "ligada", "13:43:00", "14:05:35"),
    ("saida", "8", "Balde, pH sozinho", "presa", "ligada", "14:06:00", None),
]


def medir(inicio, fim):
    a = pd.Timestamp(DIA + inicio, tz=FUSO)
    b = pd.Timestamp(DIA + fim, tz=FUSO) if fim else FIM
    p, e = ph[a:b], espalhamento[a:b]
    return {
        "inicio": p.index[0], "fim": p.index[-1], "n": len(p),
        "ph": p.median(), "ph_min": p.min(), "ph_max": p.max(),
        "ph_inicio": p.iloc[:6].median(), "ph_fim": p.iloc[-6:].median(),
        "esp": e.median(), "esp_q1": e.quantile(0.25), "esp_q3": e.quantile(0.75),
        "ruido": ruido_de_uma_leitura(p) if len(p) >= 12 else None,
        "tensao": tensao_ph[a:b].median(),
    }


cond = {
    chave: {"manobra": manobra, "nome": nome, "sonda": sonda, "bomba": bomba, **medir(i, f)}
    for chave, manobra, nome, sonda, bomba, i, f in CONDICOES
}

# ----------------------------------------------------------------------------
# O filtro desloca a leitura? (manhã com as duas sondas no balde)

manha = filtrado[DIA + "06:00":DIA + "12:54"]
filtro = {
    "bruto": manha.bruto.mean(), "filtrado": manha.filtrado.mean(),
    "diferenca": (manha.filtrado - manha.bruto).mean(), "n": len(manha),
    "degraus_ensaios": int(filtrado[DIA + "12:50":].degrau.sum()),
    "antes_da_volta": filtrado[:DIA + "13:42:25"].iloc[-1],
    "fim_da_volta": filtrado[:DIA + "14:05:35"].iloc[-1],
    "ultimo": filtrado.iloc[-1],
}

# ----------------------------------------------------------------------------
# O salto das 5h45 (sem manobra)

antes_salto = slice(DIA + "05:35:00", DIA + "05:45:25")
depois_salto = slice(DIA + "05:45:35", DIA + "05:56:00")
salto = {
    "ph_antes": ph[antes_salto].median(), "ph_depois": ph[depois_salto].median(),
    "vph_antes": tensao_ph[antes_salto].median(), "vph_depois": tensao_ph[depois_salto].median(),
    "vc_antes": tensao_cond[antes_salto].median(), "vc_depois": tensao_cond[depois_salto].median(),
    "temp_antes": temperatura[antes_salto].median(), "temp_depois": temperatura[depois_salto].median(),
    "ph_9h": ph[DIA + "09:00":DIA + "09:30"].median(),
}

# ----------------------------------------------------------------------------
# A madrugada: leituras calmas em dois patamares

madrugada = par[DIA + "01:30":DIA + "05:00"]
calmas = madrugada.ph[madrugada.esp < 60]
agitadas = madrugada.ph[madrugada.esp >= 100]
patamares = {
    "n": len(madrugada), "calmas": len(calmas), "agitadas": len(agitadas),
    "baixo": int(((calmas >= 7.10) & (calmas < 7.35)).sum()), "baixo_med": calmas[calmas < 7.5].median(),
    "meio": int(((calmas >= 7.35) & (calmas < 7.80)).sum()),
    "alto": int(((calmas >= 7.80) & (calmas < 8.05)).sum()), "alto_med": calmas[calmas > 7.5].median(),
    "agitadas_med": agitadas.median(),
    "calmas_resto_do_dia": int((par[DIA + "06:00":DIA + "12:55"].esp < 60).sum()),
    "n_resto_do_dia": len(par[DIA + "06:00":DIA + "12:55"]),
}
patamares["distancia_mv"] = (patamares["alto_med"] - patamares["baixo_med"]) * 0.118 * 1.5 * 1000

# ----------------------------------------------------------------------------
# A leitura de condutividade durante as manobras

cond_no13 = {
    "antes": condutividade[DIA + "12:50:00":DIA + "12:55:45"].median(),
    "pico": condutividade[DIA + "12:55:50":DIA + "12:56:20"].max(),
    "fim": condutividade[DIA + "13:09:00":DIA + "13:09:55"].median(),
    "copo": condutividade[DIA + "13:12:30":DIA + "13:42:00"].median(),
    "volta_inicio": condutividade[DIA + "13:42:25":DIA + "13:43:30"].iloc[0],
    "volta_fim": condutividade[DIA + "14:03:00":DIA + "14:05:35"].median(),
    "manha_inicio": condutividade[DIA + "06:00":DIA + "06:10"].median(),
    "temp_manha_inicio": temperatura[DIA + "06:00":DIA + "06:10"].median(),
    "temp_ensaios": temperatura[DIA + "12:55":].median(),
}

# Leituras de transição (fora de escala nas figuras)
TETO = 11.2
transicoes = ph[DIA + "12:55":][(ph[DIA + "12:55":] < 6.0) | (ph[DIA + "12:55":] > TETO)]


# ----------------------------------------------------------------------------
# Figuras

def virgula(*eixos, casas=1):
    for ax in eixos:
        ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.{casas}f}".replace(".", ",")))


def eixo_do_tempo(ax, formato, localizador):
    ax.xaxis.set_major_locator(localizador)
    ax.xaxis.set_major_formatter(mdates.DateFormatter(formato, tz=FUSO))


def hora(texto):
    return pd.Timestamp(DIA + texto, tz=FUSO)


def marcar(eixos, quando, rotulo, cor=TEXTO2):
    """Linha vertical em todos os painéis, com o rótulo acima do primeiro."""
    for ax in eixos:
        ax.axvline(quando, color=cor, linewidth=0.8, linestyle=(0, (3, 2)), zorder=1)
    eixos[0].annotate(
        rotulo, xy=(quando, 1), xycoords=("data", "axes fraction"), xytext=(0, 3),
        textcoords="offset points", ha="center", va="bottom", fontsize=8, color=TEXTO, fontweight="bold",
    )


# Figura 1: o dia inteiro
fig, (a1, a2, a3) = plt.subplots(3, 1, figsize=(7.4, 5.9), sharex=True, height_ratios=[1.5, 1, 1])
a1.scatter(ph.index, ph.clip(6.0, TETO), s=1.3, color=AMBAR, alpha=0.55, linewidths=0)
a1.set_ylim(6.0, TETO)
a1.set_title("pH lido pelo nó (uma leitura a cada 10 s)", pad=14)
a2.scatter(espalhamento.index, espalhamento.clip(0, 400), s=1.3, color=CINZA, alpha=0.55, linewidths=0)
a2.set_ylim(0, 400)
a2.set_title("Espalhamento dentro de cada leitura do pH (mV)")
a3.plot(tensao_cond.index, tensao_cond, color=ROXO, linewidth=1.1)
a3.set_ylim(0, 2.6)
a3.set_title("Tensão lida pelo nó da condutividade (V)")
marcar((a1, a2, a3), hora("05:45:30"), "5h45: salto sem manobra")
marcar((a1, a2, a3), hora("12:55:50"), "12h56: ensaios")
eixo_do_tempo(a3, "%Hh", mdates.HourLocator(interval=2, tz=FUSO))
a3.set_xlim(hora("00:00:00"), FIM + pd.Timedelta("20min"))
virgula(a1, a3)
fig.tight_layout(h_pad=1.2)
fig.savefig(FIG / "f1-o-dia.png")
plt.close(fig)

# Figura 2: o salto das 5h45
fig, (a1, a2) = plt.subplots(2, 1, figsize=(7.4, 3.2), sharex=True)
j = slice(DIA + "05:42:00", DIA + "05:50:00")
a1.plot(ph[j].index, ph[j], color=AMBAR, linewidth=1, marker="o", markersize=3.2)
a1.set_title("pH lido pelo nó", pad=14)
a2.plot(tensao_cond[j].index, tensao_cond[j], color=ROXO, linewidth=1, marker="o", markersize=3.2)
a2.set_title("Tensão lida pelo nó da condutividade (V)")
marcar((a1, a2), hora("05:45:30"), "5h45min30")
eixo_do_tempo(a2, "%Hh%M", mdates.MinuteLocator(interval=1, tz=FUSO))
virgula(a1, a2)
fig.tight_layout(h_pad=1.2)
fig.savefig(FIG / "f2-salto-5h45.png")
plt.close(fig)

# Figura 3: os dois patamares da madrugada
fig, ax = plt.subplots(figsize=(7.4, 2.5))
caixas = np.arange(7.0, 8.201, 0.05)
ax.hist(calmas, bins=caixas, color=AMBAR, edgecolor="white", linewidth=1.2)
ax.hist(agitadas, bins=caixas, histtype="step", color=CINZA, linewidth=1.4)
ax.set_xlabel("pH lido")
ax.set_ylabel("leituras")
ax.set_title("Leituras de 1h30 a 5h, separadas pelo espalhamento")
ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.1f}".replace(".", ",")))
ax.legend(
    handles=[
        plt.Rectangle((0, 0), 1, 1, color=AMBAR, label=f"calmas, espalhamento abaixo de 60 mV ({len(calmas)})"),
        Line2D([], [], color=CINZA, linewidth=1.4, label=f"agitadas, 100 mV ou mais ({len(agitadas)})"),
    ],
    loc="upper center", bbox_to_anchor=(0.5, -0.28), ncols=2, frameon=False, fontsize=8.5,
)
ax.grid(axis="x", visible=False)
fig.savefig(FIG / "f3-patamares-da-madrugada.png")
plt.close(fig)

# Figura 4: os ensaios
fig, (a1, a2, a3) = plt.subplots(3, 1, figsize=(7.4, 7.2), sharex=True, height_ratios=[1.7, 1, 1])
e0 = DIA + "12:50:00"
p, f = ph[e0:], filtrado[e0:]
a1.plot(f.index, f.filtrado.clip(6.0, TETO), color=AZUL, linewidth=1.6, zorder=3)
dentro = (p >= 6.0) & (p <= TETO)
a1.scatter(p.index[dentro], p[dentro], s=6, color=AMBAR, edgecolors="white", linewidths=0.3, zorder=4)
for quando, valor in p[~dentro].items():  # leituras de transição, fora da escala
    acima = valor > TETO
    a1.scatter([quando], [TETO - 0.1 if acima else 6.1], marker="^" if acima else "v", s=26, color=AMBAR, zorder=5)
    a1.annotate(
        f"{valor:.1f}".replace(".", ","), xy=(quando, TETO - 0.1 if acima else 6.1), xytext=(5, -3 if acima else 1),
        textcoords="offset points", fontsize=7.5, color=TEXTO2,
    )
# O que o medidor manual marcou em cada líquido
for inicio, fim, valor, onde in (("12:50:00", "12:55:40", 7.4, "balde"), ("12:56:10", "13:09:50", 7.0, "copo"), ("13:10:10", None, 7.4, "balde")):
    b = hora(fim) if fim else FIM
    a1.hlines(valor, hora(inicio), b, color=TEXTO, linewidth=1, linestyle=(0, (1, 2)), zorder=2)
a1.annotate("7,0 no copo", xy=(hora("12:57:40"), 7.0), xytext=(0, 4), textcoords="offset points", fontsize=7.8, color=TEXTO)
a1.annotate("7,4 no balde", xy=(hora("13:26:00"), 7.4), xytext=(0, 5), textcoords="offset points", fontsize=7.8, color=TEXTO)
a1.set_ylim(6.0, TETO)
a1.set_title("pH", pad=14)
a1.legend(
    handles=[
        Line2D([], [], marker="o", linestyle="", color=AMBAR, markersize=4.5, label="leituras do nó"),
        Line2D([], [], color=AZUL, linewidth=1.6, label="estimativa do filtro"),
        Line2D([], [], color=TEXTO, linewidth=1, linestyle=(0, (1, 2)), label="medidor manual"),
    ],
    loc="upper left", ncols=1, frameon=False, fontsize=8, bbox_to_anchor=(0.41, 0.98), borderaxespad=0,
)
e = espalhamento[e0:]
a2.scatter(e.index, e, s=6, color=CINZA, edgecolors="white", linewidths=0.3)
a2.set_ylim(0, 700)
a2.set_title("Espalhamento dentro de cada leitura do pH (mV)")
a3.plot(tensao_cond[e0:].index, tensao_cond[e0:], color=ROXO, linewidth=1, marker="o", markersize=1.8)
a3.set_ylim(0, 2.3)
a3.set_title("Tensão lida pelo nó da condutividade (V)")
for numero, quando, _ in MANOBRAS:
    marcar((a1, a2, a3), hora(quando), numero)
eixo_do_tempo(a3, "%Hh%M", mdates.MinuteLocator(byminute=range(0, 60, 10), tz=FUSO))
a3.set_xlim(hora("12:50:00"), FIM + pd.Timedelta("60s"))
virgula(a1, a3)
fig.tight_layout(h_pad=1.2)
fig.savefig(FIG / "f4-ensaios.png")
plt.close(fig)

if __name__ == "__main__":
    for chave, c in cond.items():
        print(f"{chave:10} {c['inicio']:%H:%M:%S}-{c['fim']:%H:%M:%S} n={c['n']:4} pH {c['ph']:.2f} ({c['ph_min']:.2f}-{c['ph_max']:.2f}) "
              f"esp {c['esp']:.0f} ({c['esp_q1']:.0f}-{c['esp_q3']:.0f}) ruido {c['ruido'] if c['ruido'] is None else round(c['ruido'], 3)} Po {c['tensao']:.3f}")
    print("filtro", {k: round(float(v), 4) for k, v in filtro.items() if not isinstance(v, pd.Series)})
    for nome, a, b in (("religada 1a metade", "13:22:10", "13:32:15"), ("religada 2a metade", "13:32:15", "13:42:25"), ("volta 1a metade", "13:43:00", "13:54:15"), ("volta 2a metade", "13:54:15", "14:05:35")):
        v = ph[hora(a):hora(b)]
        print(f"  {nome}: n={len(v)} ruido {ruido_de_uma_leitura(v):.3f} dp das diferencas/raiz2 {np.diff(v.values).std() / np.sqrt(2):.3f} esp {espalhamento[hora(a):hora(b)].median():.0f}")
    print("salto", {k: round(float(v), 3) for k, v in salto.items()})
    print("patamares", {k: round(float(v), 3) for k, v in patamares.items()})
    print("cond_no13", {k: round(float(v), 1) for k, v in cond_no13.items()})
    print("transicoes", [(t.strftime("%H:%M:%S"), round(v, 2)) for t, v in transicoes.items()])
    print("reinicios", REINICIOS, "fim", FIM)
