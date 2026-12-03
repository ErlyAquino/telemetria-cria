"""Parte 2 dos ensaios de 03/12/2026: a correção (sensor de condutividade ligado só na medida).

Lê as medidas do tempo de resposta do TDS Meter (sketch 06e, pela serial) e as
leituras do ensaio final no balde (pasta dados/), mede o resultado e desenha as
figuras f5 a f8 em figuras/. É importado por gerar_caderno.py.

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
FUSO = "America/Recife"
DIA = "2026-12-03 "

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

# As mesmas folgas do servidor (servidor/src/interferencia.js).
ANTES_MS, DEPOIS_MS = 300, 700


def hora(texto):
    return pd.Timestamp(DIA + texto, tz=FUSO)


def virgula(*eixos, casas=1):
    for ax in eixos:
        ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.{casas}f}".replace(".", ",")))


# ----------------------------------------------------------------------------
# 1. Tempo de resposta do sensor (sketch 06e): linhas "D,ciclo,ms,media,menor,maior"

def ler_resposta(nome):
    linhas = [l.strip().split(",") for l in (DADOS / nome).read_text().splitlines() if l.startswith("D,")]
    d = pd.DataFrame(linhas, columns=["tipo", "ciclo", "ms", "mv", "menor", "maior"]).drop(columns="tipo").astype(float)
    completos = d.groupby("ciclo").ms.count()
    return d[d.ciclo.isin(completos[completos >= 78].index)]


def resumo_da_resposta(d, ciclos):
    """Curva média dos ciclos escolhidos e o tempo para chegar a 99% do valor estável."""
    c = d[d.ciclo.isin(ciclos)].groupby("ms").mv.mean()
    estavel = c[(c.index > 2000) & (c.index <= 3000)].mean()
    piso = 142.0  # o conversor do ESP32 não lê abaixo disso
    fracao = (c - piso) / (estavel - piso)
    t99 = int(fracao[(fracao >= 0.99) & (fracao.index <= 3000)].index[0])
    return {"curva": c, "estavel": estavel, "t99": t99, "aos800": c[800], "aos200": c[200], "aos100": c[100], "aos50": c[50],
            "depois_100": c[3100], "depois_1000": c[4000]}


solucao = ler_resposta("resposta-tds-solucao-da-horta.txt")
mineral = ler_resposta("resposta-tds-agua-mineral.txt")
# Na solução, os três primeiros ciclos pegaram a sonda ainda se acomodando no copo.
resposta_solucao = resumo_da_resposta(solucao, sorted(solucao.ciclo.unique())[3:])
resposta_mineral = resumo_da_resposta(mineral, sorted(mineral.ciclo.unique()))
# Zumbido da rede dentro de cada janela de 50 ms (maior - menor), com o sensor estável.
zumbido_solucao = (solucao[(solucao.ms > 1000) & (solucao.ms <= 3000)].maior - solucao[(solucao.ms > 1000) & (solucao.ms <= 3000)].menor).median()

# ----------------------------------------------------------------------------
# 2. Alimentação pelo 3V3 e pelo GPIO 32: linhas "R,ciclo,desligado=..,aos800ms=..,estavel=.."

def ler_resumos(nome):
    r = []
    for l in (DADOS / nome).read_text().splitlines():
        if l.startswith("R,"):
            p = dict(x.split("=") for x in l.split(",")[2:])
            r.append({"ciclo": int(l.split(",")[1]), **{k: float(v) for k, v in p.items()}})
    return pd.DataFrame(r)


trocas = ler_resumos("resposta-tds-3v3-e-gpio32.txt")
# Com o + no 3V3 o programa não desliga o sensor: "desligado" lê o mesmo que "estavel".
trocas["no_3v3"] = trocas.desligado > 1000
trocas["transicao"] = (trocas.aos800ms < 1000) | (trocas.estavel < 1000) | (trocas.no_3v3 != trocas.no_3v3.shift(-1).fillna(trocas.no_3v3.iloc[-1]))
limpos = trocas[~((trocas.aos800ms < 1000) | (trocas.estavel < 1000))]
gpio = limpos[~limpos.no_3v3]
v3 = limpos[limpos.no_3v3]
# A leitura caía devagar durante todo o ensaio: a reta ajustada aos ciclos no
# GPIO 32 dá o valor que ele leria na hora dos ciclos no 3V3.
inclinacao, intercepto = np.polyfit(gpio.ciclo, gpio.estavel, 1)
alimentacao = {
    "gpio_antes": gpio[gpio.ciclo < v3.ciclo.min()].estavel, "v3": v3.estavel, "gpio_depois": gpio[gpio.ciclo > v3.ciclo.max()].estavel,
    "queda_por_ciclo": inclinacao,
    "diferenca_mv": float((v3.estavel - (inclinacao * v3.ciclo + intercepto)).mean()),
    "aos800_menos_estavel": float((gpio.aos800ms - gpio.estavel).abs().max()),
}
alimentacao["diferenca_pct"] = 100 * alimentacao["diferenca_mv"] / float(v3.estavel.mean())

# ----------------------------------------------------------------------------
# 3. Ensaio final no balde: as duas sondas juntas, com o sensor ligado só na medida

def ler(no):
    d = pd.read_csv(DADOS / f"correcao-leituras-{no}.csv")
    d["t"] = pd.to_datetime(d.t_ms, unit="ms", utc=True).dt.tz_convert(FUSO)
    return d.set_index("t").sort_index()


def grandeza(d, nome):
    return d[d.grandeza == nome].valor.rename(nome)


no12, no13 = ler("no12"), ler("no13")
ph, espalhamento = grandeza(no12, "ph"), grandeza(no12, "ruido")
tensao_cond, condutividade = grandeza(no13, "tensao"), grandeza(no13, "condutividade")
avisos = no13[no13.grandeza == "tds-ligado"]
filtrado = pd.read_csv(DADOS / "correcao-filtrado-no12-ph.csv")
filtrado["t"] = pd.to_datetime(filtrado.t_ms, unit="ms", utc=True).dt.tz_convert(FUSO)
filtrado = filtrado.set_index("t").sort_index()
FIM = ph.index[-1]

# O nó da condutividade foi religado junto ao balde (o último "boot" do arquivo):
# a sonda entrou na solução quando a tensão passou de 1 V.
no_balde = no13[(no13.grandeza == "tensao") & (no13.boot == no13.boot.max())].valor
ENTRADA = no_balde[no_balde > 1.0].index[0]
INICIO_JUNTAS = ENTRADA + pd.Timedelta("30s")   # sem as leituras da entrada da sonda
SOZINHA = (hora("14:10:00"), hora("14:42:00"))   # pH sozinho no balde, antes de mexer no nó da condutividade


def ruido_de_uma_leitura(valores):
    d = np.diff(np.asarray(valores))
    return 1.4826 * np.median(np.abs(d - np.median(d))) / np.sqrt(2)


juntas = filtrado[INICIO_JUNTAS:]
sozinha = filtrado[SOZINHA[0]:SOZINHA[1]]

# Fase de cada leitura de pH no ciclo do sensor de condutividade: tempo desde o
# aviso mais próximo (negativo: a leitura veio antes do aviso).
t_avisos = avisos.t_ms.to_numpy()
duracao = float(avisos.valor.median())


def fase_ms(t_ms):
    i = np.searchsorted(t_avisos, t_ms)
    candidatos = [t_ms - t_avisos[j] for j in (i - 1, i) if 0 <= j < len(t_avisos)]
    return min(candidatos, key=abs)


juntas = juntas.assign(fase=[fase_ms(t) for t in juntas.t_ms])
# A leitura de pH dura 0,15 s e a hora dela é a do fim: ela pegou o sensor ligado
# se terminou entre o aviso + 0,15 s (antecedência) e o desligar + 0,15 s.
LIGADO_DE, LIGADO_ATE = 150, 150 + 800 + 160 + 150
juntas = juntas.assign(com_sensor_ligado=(juntas.fase >= LIGADO_DE) & (juntas.fase <= LIGADO_ATE))
aceitas, descartadas = juntas[juntas.descartada == 0], juntas[juntas.descartada == 1]
referencia = aceitas.bruto.median()
pegou = juntas[juntas.com_sensor_ligado]
seguidas = int(((juntas.descartada == 1) & (juntas.descartada.shift() == 1)).sum())
# Depois do sensor desligado: as leituras aceitas dos 4 s seguintes ao trecho
# descartado, comparadas com as outras aceitas.
logo_depois = aceitas[(aceitas.fase > duracao + DEPOIS_MS) & (aceitas.fase <= duracao + DEPOIS_MS + 4000)]
restantes = aceitas.drop(logo_depois.index)
afastadas = aceitas[(aceitas.bruto - referencia).abs() > 0.5]

resultado = {
    "entrada": ENTRADA, "inicio": juntas.index[0], "fim": juntas.index[-1], "minutos": (juntas.index[-1] - juntas.index[0]).total_seconds() / 60,
    "n": len(juntas), "descartadas": len(descartadas), "fracao": len(descartadas) / len(juntas), "seguidas": seguidas,
    "ph_juntas": aceitas.bruto.median(), "ph_juntas_min": aceitas.bruto.min(), "ph_juntas_max": aceitas.bruto.max(),
    "ph_sozinha": sozinha.bruto.median(), "n_sozinha": len(sozinha),
    "estimativa_juntas": juntas.filtrado.median(), "estimativa_min": juntas.filtrado.min(), "estimativa_max": juntas.filtrado.max(),
    "estimativa_sozinha": sozinha.filtrado.median(),
    "ruido_juntas": ruido_de_uma_leitura(aceitas.bruto), "ruido_sozinha": ruido_de_uma_leitura(sozinha.bruto),
    "esp_juntas": espalhamento[INICIO_JUNTAS:].median(), "esp_sozinha": espalhamento[SOZINHA[0]:SOZINHA[1]].median(),
    "desvio_descartadas": (descartadas.bruto - referencia).median(), "maior_desvio_descartadas": (descartadas.bruto - referencia).abs().max(),
    "n_pegou": len(pegou), "desvio_pegou": (pegou.bruto - referencia).median() if len(pegou) else float("nan"),
    "pegou_e_aceita": int((pegou.descartada == 0).sum()),
    "degraus": int(juntas.degrau.sum()),
    "n_logo_depois": len(logo_depois), "ph_logo_depois": logo_depois.bruto.median(),
    "n_restantes": len(restantes), "ph_restantes": restantes.bruto.median(),
    "n_afastadas": len(afastadas),
    "afastada_ph": float(afastadas.bruto.iloc[0]) if len(afastadas) else float("nan"),
    "afastada_fase_s": float(afastadas.fase.iloc[0]) / 1000 if len(afastadas) else float("nan"),
    "afastada_hora": afastadas.index[0] if len(afastadas) else None,
    "afastada_esp": float(espalhamento[afastadas.index[0] - pd.Timedelta("1s"):afastadas.index[0] + pd.Timedelta("1s")].iloc[0]) if len(afastadas) else float("nan"),
    "afastada_estimativa": float(afastadas.filtrado.iloc[0]) if len(afastadas) else float("nan"),
    "avisos": len(avisos[INICIO_JUNTAS:]), "intervalo_s": float(np.median(np.diff(avisos[INICIO_JUNTAS:].t_ms)) / 1000),
    "duracao_avisada": duracao,
    "cond": condutividade[INICIO_JUNTAS:].median(), "cond_dp": condutividade[INICIO_JUNTAS:].std(), "cond_n": len(condutividade[INICIO_JUNTAS:]),
    "cond_min": condutividade[INICIO_JUNTAS:].min(), "cond_max": condutividade[INICIO_JUNTAS:].max(),
    "tensao_cond": tensao_cond[INICIO_JUNTAS:].median(),
}

# ----------------------------------------------------------------------------
# Figuras

# Figura 5: resposta do sensor ao ligar e ao desligar
fig, ax = plt.subplots(figsize=(7.4, 3.0))
for dados, r, cor, nome in ((solucao, resposta_solucao, ROXO, "solução da horta"), (mineral, resposta_mineral, CINZA, "água mineral")):
    c = r["curva"]
    ax.plot(np.r_[0, c.index] / 1000, np.r_[142, c.values] / 1000, color=cor, linewidth=1.8, marker="o", markersize=2.4)
    ax.annotate(nome, xy=(2.2, r["estavel"] / 1000), xytext=(0, 5), textcoords="offset points", fontsize=8.3, color=TEXTO)
ax.axvspan(0, 3, color="#000000", alpha=0.045, linewidth=0)
ax.annotate("sensor ligado pelo GPIO 32", xy=(1.5, 1.0), ha="center", fontsize=8.3, color=TEXTO2)
ax.axvline(0.8, color=TEXTO2, linewidth=0.8, linestyle=(0, (3, 2)))
ax.annotate("0,8 s: espera usada\nno programa", xy=(0.8, 0.55), xytext=(6, 0), textcoords="offset points", fontsize=8, color=TEXTO)
ax.set_xlabel("tempo desde que o sensor foi ligado (s)")
ax.set_title("Saída do sensor de condutividade (V), em médias de 50 ms")
ax.set_xlim(-0.05, 4.05)
ax.set_ylim(0, 2.2)
ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.1f}".replace(".", ",")))
virgula(ax)
fig.savefig(FIG / "f5-resposta-do-sensor.png")
plt.close(fig)

# Figura 6: 3V3 e GPIO 32
fig, ax = plt.subplots(figsize=(7.4, 2.6))
ax.plot(gpio.ciclo, gpio.estavel / 1000, linestyle="", marker="o", markersize=5, color=ROXO, label="+ no GPIO 32")
ax.plot(v3.ciclo, v3.estavel / 1000, linestyle="", marker="s", markersize=5, color=AMBAR, label="+ no 3V3")
x = np.array([limpos.ciclo.min(), limpos.ciclo.max()])
ax.plot(x, (inclinacao * x + intercepto) / 1000, color=TEXTO2, linewidth=0.9, linestyle=(0, (3, 2)), label="tendência dos ciclos no GPIO 32")
ax.set_xlabel("ciclo de medida (um a cada 8 s)")
ax.set_title("Saída estável do sensor na solução da horta (V)")
ax.legend(loc="upper right", frameon=False, fontsize=8.3)
virgula(ax, casas=2)
fig.savefig(FIG / "f6-3v3-e-gpio32.png")
plt.close(fig)

# Figura 7: o dia do pH, do problema à correção
todo = pd.read_csv(DADOS / "leituras-no12.csv")
todo["t"] = pd.to_datetime(todo.t_ms, unit="ms", utc=True).dt.tz_convert(FUSO)
ph_antes = todo[todo.grandeza == "ph"].set_index("t").valor[hora("13:20:00"):]
ph_tudo = pd.concat([ph_antes[:ph.index[0] - pd.Timedelta("1ms")], ph]).sort_index()
ph_tudo = ph_tudo[~ph_tudo.index.duplicated()]
cond_antes = pd.read_csv(DADOS / "leituras-no13.csv")
cond_antes["t"] = pd.to_datetime(cond_antes.t_ms, unit="ms", utc=True).dt.tz_convert(FUSO)
v_antes = cond_antes[cond_antes.grandeza == "tensao"].set_index("t").valor[hora("13:20:00"):]
v_tudo = pd.concat([v_antes[:tensao_cond.index[0] - pd.Timedelta("1ms")], tensao_cond]).sort_index()

fig, (a1, a2) = plt.subplots(2, 1, figsize=(7.4, 5.0), sharex=True, height_ratios=[1.8, 1])
TETO = 11.2
dentro = (ph_tudo >= 6.0) & (ph_tudo <= TETO)
desc_t = descartadas.index
normais = ph_tudo[dentro & ~ph_tudo.index.isin(desc_t)]
a1.scatter(normais.index, normais, s=5, color=AMBAR, edgecolors="white", linewidths=0.25, zorder=3)
a1.scatter(descartadas.index, descartadas.bruto.clip(6.0, TETO), s=22, marker="x", color=TEXTO, linewidths=1.0, zorder=4)
a1.hlines(7.4, ph_tudo.index[0], FIM, color=TEXTO, linewidth=1, linestyle=(0, (1, 2)), zorder=2)
a1.set_ylim(6.0, TETO)
a1.set_title("pH lido pelo nó", pad=14)
a1.legend(
    handles=[
        Line2D([], [], marker="o", linestyle="", color=AMBAR, markersize=4.5, label="leitura do nó"),
        Line2D([], [], marker="x", linestyle="", color=TEXTO, markersize=5.5, label="leitura descartada pelo servidor"),
        Line2D([], [], color=TEXTO, linewidth=1, linestyle=(0, (1, 2)), label="medidor manual (7,4)"),
    ],
    loc="upper right", frameon=False, fontsize=8, ncols=1, bbox_to_anchor=(1.0, 0.99), borderaxespad=0,
)
a2.plot(v_tudo.index, v_tudo, color=ROXO, linewidth=0.9, marker="o", markersize=1.6)
a2.set_ylim(0, 2.3)
a2.set_title("Tensão lida pelo nó da condutividade (V)")
trechos = [
    (hora("13:42:30"), hora("14:05:40"), "condutividade no balde,\nsensor sempre ligado"),
    (ENTRADA, FIM, "condutividade no balde,\nsensor ligado só na medida"),
]
for a, b, rotulo in trechos:
    for ax in (a1, a2):
        ax.axvspan(a, b, color="#000000", alpha=0.05, linewidth=0)
    a1.annotate(rotulo, xy=(a + (b - a) / 2, 1), xycoords=("data", "axes fraction"), xytext=(0, 3), textcoords="offset points",
                ha="center", va="bottom", fontsize=7.8, color=TEXTO)
a2.xaxis.set_major_locator(mdates.MinuteLocator(byminute=range(0, 60, 20), tz=FUSO))
a2.xaxis.set_major_formatter(mdates.DateFormatter("%Hh%M", tz=FUSO))
a2.set_xlim(hora("13:20:00"), FIM + pd.Timedelta("60s"))
virgula(a1, a2)
fig.tight_layout(h_pad=1.4)
fig.savefig(FIG / "f7-antes-e-depois-da-correcao.png")
plt.close(fig)

# Figura 8: cada leitura de pH conforme o instante em que caiu no ciclo do sensor
fig, ax = plt.subplots(figsize=(7.4, 3.0))
ax.axvspan(-ANTES_MS / 1000, (duracao + DEPOIS_MS) / 1000, color="#000000", alpha=0.06, linewidth=0)
ax.axvspan(LIGADO_DE / 1000, LIGADO_ATE / 1000, color=ROXO, alpha=0.16, linewidth=0)
ax.scatter(aceitas.fase / 1000, aceitas.bruto, s=9, color=AMBAR, edgecolors="white", linewidths=0.3, zorder=3)
ax.scatter(descartadas.fase / 1000, descartadas.bruto, s=24, marker="x", color=TEXTO, linewidths=1.0, zorder=4)
ax.axhline(referencia, color=AZUL, linewidth=1.2, zorder=2)
ax.set_xlabel("tempo entre o aviso do nó da condutividade e a leitura de pH (s)")
ax.set_title("pH lido, conforme o instante em que a leitura caiu no ciclo do sensor de condutividade")
ax.legend(
    handles=[
        Line2D([], [], marker="o", linestyle="", color=AMBAR, markersize=4.5, label="leitura aceita"),
        Line2D([], [], marker="x", linestyle="", color=TEXTO, markersize=5.5, label="leitura descartada"),
        Line2D([], [], color=AZUL, linewidth=1.2, label="mediana das aceitas"),
        plt.Rectangle((0, 0), 1, 1, color=ROXO, alpha=0.16, label="leitura feita com o sensor ligado"),
        plt.Rectangle((0, 0), 1, 1, color="#000000", alpha=0.06, label="trecho descartado pelo servidor"),
    ],
    loc="upper center", bbox_to_anchor=(0.5, -0.24), ncols=3, frameon=False, fontsize=8,
)
ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.0f}".replace(".", ",")))
virgula(ax)
fig.savefig(FIG / "f8-ph-por-fase.png")
plt.close(fig)

if __name__ == "__main__":
    for nome, r in (("solucao", resposta_solucao), ("mineral", resposta_mineral)):
        print(nome, {k: round(float(v), 1) for k, v in r.items() if k != "curva"})
    print("zumbido solucao (maior-menor em 50 ms):", zumbido_solucao)
    print("alimentacao", {k: (v.round(0).tolist() if hasattr(v, "tolist") else round(v, 2)) for k, v in alimentacao.items()})
    print("resultado")
    for k, v in resultado.items():
        print("  ", k, v if not isinstance(v, float) else round(v, 3))
    print(juntas.groupby(pd.cut(juntas.fase / 1000, [-7, -0.3, 0.15, 1.26, 1.85, 4, 7])).agg(n=("bruto", "size"), ph=("bruto", "median"), desc=("descartada", "sum")).to_string())
