"""Relatório do ensaio de pH sem o ADS1115 (nó teste/no12).

Lê os CSV exportados do servidor (nesta pasta), desenha os gráficos em figuras/
e escreve relatorio.html. O PDF sai com:

    weasyprint relatorio.html relatorio-ph-sem-ads-2026-12-01.pdf

Precisa de pandas e matplotlib (por exemplo, o ambiente uv de claudin-rob/python-dados).
"""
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

AZUL, LARANJA, VERDE = "#257de0", "#f47230", "#00b894"
TEXTO, TEXTO2, GRADE = "#191919", "#666666", "#e3e3e3"
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": "#bbbbbb",
    "axes.labelcolor": TEXTO2, "xtick.color": TEXTO2, "ytick.color": TEXTO2,
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
    "grid.color": GRADE, "grid.linewidth": 0.6, "axes.titlesize": 10,
    "axes.titleweight": "bold", "axes.titlecolor": TEXTO, "axes.titlelocation": "left",
    "figure.dpi": 200, "savefig.bbox": "tight", "axes.axisbelow": True,
})


def br(x, casas=2):
    return f"{x:.{casas}f}".replace(".", ",")


def mil(n):
    return f"{n:,}".replace(",", ".")


def ler(arquivo):
    d = pd.read_csv(AQUI / arquivo)
    d["t"] = pd.to_datetime(d.t_ms, unit="ms", utc=True).dt.tz_convert(FUSO)
    return d


def eixo_horas(ax, intervalo=2):
    ax.xaxis.set_major_locator(mdates.HourLocator(interval=intervalo, tz=FUSO))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Hh", tz=FUSO))


def eixo_minutos(ax, intervalo=5):
    ax.xaxis.set_major_locator(mdates.MinuteLocator(interval=intervalo, tz=FUSO))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M", tz=FUSO))


# ----------------------------------------------------------------- dados
bruto = ler("leituras-no12.csv")
bruto["t"] = bruto["t"].dt.round("10s")
w = bruto.pivot_table(index="t", columns="grandeza", values="valor", aggfunc="first").sort_index()
ph = w.ph.dropna()
inicio, fim = ph.index[0], ph.index[-1]
ensaio = w[w.index >= pd.Timestamp("2026-11-30 17:08:10", tz=FUSO)]  # último reinício do nó
esperadas = len(pd.date_range(ensaio.index[0], ensaio.index[-1], freq="10s"))
boot_final = bruto[bruto.boot == bruto.boot.max()]

NOITE = slice("2026-11-30 19:00", "2026-12-01 07:59:59")
EVENTO = slice("2026-12-01 11:12:30", "2026-12-01 11:17:50")
noite = w[NOITE]
evento = w[EVENTO]
sem_evento = w.drop(evento.index)

no8 = ler("leituras-no8.csv").pivot_table(index="t", columns="grandeza", values="valor")
no11 = ler("leituras-no11.csv").set_index("t").valor
t_ini = inicio - pd.Timedelta(minutes=10)
no8, no11 = no8[no8.index >= t_ini], no11[no11.index >= t_ini]

INCL_PO = 0.177  # V por pH no Po (0,118 V/pH no pino x 1,5)

# ----------------------------------------------------------------- figura 1: pH no período todo
fig, ax = plt.subplots(figsize=(7.4, 3.3))
ax.scatter(ph.index, ph.values, s=1.5, color=AZUL, alpha=0.22, linewidths=0, label="cada leitura (10 s)")
m10 = sem_evento.ph.resample("10min").mean()
ax.plot(m10.index + pd.Timedelta(minutes=5), m10.values, color=TEXTO, lw=1.6, label="média de 10 min")
ax.axvspan(evento.index[0], evento.index[-1], color=LARANJA, alpha=0.18, lw=0)
ax.annotate("11h12 a 11h18: perturbação\n(pH lido caiu até 2,4; fora da escala)",
            xy=(evento.index[0], 6.72), xytext=(-150, 4), textcoords="offset points",
            fontsize=8, color=TEXTO2, arrowprops=dict(arrowstyle="-", color=TEXTO2, lw=0.7))
ax.set_ylim(6.6, 8.5)
ax.set_xlim(inicio - pd.Timedelta(minutes=20), fim + pd.Timedelta(minutes=20))
ax.set_ylabel("pH")
ax.set_title("pH do nó teste/no12, de 30/11 17h07 a 01/12 13h19")
eixo_horas(ax)
ax.legend(loc="upper right", frameon=False, fontsize=8, markerscale=5)
fig.savefig(FIG / "f1-ph-periodo.png")
plt.close(fig)

# ----------------------------------------------------------------- figura 2: painéis com o ambiente
fig, eixos = plt.subplots(4, 1, figsize=(7.4, 7.6), sharex=True, gridspec_kw={"hspace": 0.32})
desloc = pd.Timedelta(minutes=5)
a = eixos[0]
a.plot(m10.index + desloc, m10.values, color=AZUL, lw=1.6)
a.set_title("pH (média de 10 min)"); a.set_ylabel("pH")
a = eixos[1]
v10 = sem_evento.tensao.resample("10min").mean()
a.plot(v10.index + desloc, v10.values, color=AZUL, lw=1.6)
a.set_title("Tensão na saída Po da placa PH-4502C (média de 10 min)"); a.set_ylabel("V")
a = eixos[2]
r10 = sem_evento.ruido.resample("10min").median()
a.plot(r10.index + desloc, r10.values, color=AZUL, lw=1.6)
a.set_title("Ruído: espalhamento das amostras dentro de cada leitura (mediana de 10 min)"); a.set_ylabel("mV no Po")
a.set_ylim(0, None)
a = eixos[3]
t8 = no8.temperatura.resample("10min").mean()
t11 = no11.resample("10min").mean()
a.plot(t8.index + desloc, t8.values, color=LARANJA, lw=1.6, label="ar, DHT22 (teste/no8)")
a.plot(t11.index + desloc, t11.values, color=VERDE, lw=1.6, label="DS18B20 (teste/no11)")
a.set_title("Temperatura medida pelos outros nós da bancada"); a.set_ylabel("°C")
a.legend(frameon=False, fontsize=8, ncol=2, loc="lower center")
for a in eixos:
    a.axvspan(evento.index[0], evento.index[-1], color=LARANJA, alpha=0.18, lw=0)
    a.axvspan(pd.Timestamp("2026-11-30 19:00", tz=FUSO), pd.Timestamp("2026-12-01 08:00", tz=FUSO),
              color="#000000", alpha=0.035, lw=0)
eixo_horas(eixos[3])
eixos[0].text(pd.Timestamp("2026-11-30 19:10", tz=FUSO), eixos[0].get_ylim()[0], " período estável (19h a 8h)",
              fontsize=7.5, color=TEXTO2, va="bottom")
fig.savefig(FIG / "f2-paineis.png")
plt.close(fig)

# ----------------------------------------------------------------- figura 3: histograma no período estável
fig, ax = plt.subplots(figsize=(7.4, 3.0))
n_ph = noite.ph.dropna()
mu, sigma = n_ph.mean(), n_ph.std()
ax.hist(n_ph, bins=np.arange(6.95, 8.45, 0.025), color=AZUL, alpha=0.85, edgecolor="white", linewidth=0.5)
x = np.linspace(6.95, 8.45, 300)
ax.plot(x, len(n_ph) * 0.025 * np.exp(-((x - mu) ** 2) / (2 * sigma**2)) / (sigma * np.sqrt(2 * np.pi)),
        color=TEXTO, lw=1.3, label=f"curva normal: média {br(mu)}, desvio-padrão {br(sigma)}")
ax.set_xlabel("pH de cada leitura"); ax.set_ylabel("número de leituras")
ax.set_title(f"Distribuição das {len(n_ph)} leituras do período estável (19h a 8h)".replace(",", "."))
ax.legend(frameon=False, fontsize=8)
ax.grid(axis="x", visible=False)
fig.savefig(FIG / "f3-histograma.png")
plt.close(fig)

# ----------------------------------------------------------------- figura 4: efeito da média
janelas = [("10 s", None, 1), ("1 min", "1min", 6), ("5 min", "5min", 30), ("10 min", "10min", 60),
           ("30 min", "30min", 180), ("1 h", "1h", 360)]
medido = [sigma if j is None else n_ph.resample(j).mean().std() for _, j, _ in janelas]
teorico = [sigma / np.sqrt(k) for _, _, k in janelas]
fig, ax = plt.subplots(figsize=(7.4, 3.0))
pos = np.arange(len(janelas))
ax.bar(pos, medido, width=0.5, color=AZUL, label="medido")
ax.plot(pos, teorico, "o", color=TEXTO, ms=5, label="esperado se o ruído fosse só aleatório (σ/√N)")
for p, m in zip(pos, medido):
    ax.text(p, m + 0.003, br(m, 3), ha="center", fontsize=8, color=TEXTO)
ax.set_xticks(pos, [j[0] for j in janelas])
ax.set_xlabel("duração da média"); ax.set_ylabel("desvio-padrão (pH)")
ax.set_title("Quanto a média reduz a oscilação do pH (período estável)")
ax.legend(frameon=False, fontsize=8)
ax.grid(axis="x", visible=False)
fig.savefig(FIG / "f4-media.png")
plt.close(fig)

# ----------------------------------------------------------------- figura 5: a perturbação das 11h14
z = w["2026-12-01 10:55":"2026-12-01 11:35"]
fig, eixos = plt.subplots(2, 1, figsize=(7.4, 4.2), sharex=True, gridspec_kw={"hspace": 0.3})
eixos[0].plot(z.index, z.ph, color=AZUL, lw=1.2, marker="o", ms=2)
eixos[0].set_title("pH lido, leitura a leitura"); eixos[0].set_ylabel("pH")
eixos[1].plot(z.index, z.tensao, color=AZUL, lw=1.2, marker="o", ms=2)
eixos[1].set_title("Tensão no Po"); eixos[1].set_ylabel("V")
for a in eixos:
    a.axvspan(evento.index[0], evento.index[-1], color=LARANJA, alpha=0.18, lw=0)
eixo_minutos(eixos[1])
fig.savefig(FIG / "f5-evento.png")
plt.close(fig)

# ----------------------------------------------------------------- figura 6: o começo do ensaio
z = w["2026-11-30 17:02":"2026-11-30 17:45"]
salto = pd.Timestamp("2026-11-30 17:11", tz=FUSO)
fig, eixos = plt.subplots(2, 1, figsize=(7.4, 4.2), sharex=True, gridspec_kw={"hspace": 0.3})
eixos[0].plot(z.index, z.tensao, color=AZUL, lw=1.2, marker="o", ms=2)
eixos[0].set_title("Tensão no Po, leitura a leitura"); eixos[0].set_ylabel("V")
eixos[1].plot(z.index, z.ruido, color=AZUL, lw=1.2, marker="o", ms=2)
eixos[1].set_title("Ruído dentro de cada leitura"); eixos[1].set_ylabel("mV no Po")
for a in eixos:
    a.axvline(salto, color=LARANJA, lw=1.2)
eixos[1].text(salto, eixos[1].get_ylim()[1] * 0.92, "  17h11: o ruído sobe de ~20 para ~170 mV", fontsize=8, color=TEXTO2)
eixo_minutos(eixos[1])
fig.savefig(FIG / "f6-inicio.png")
plt.close(fig)

# ----------------------------------------------------------------- números do texto
antes = w[:"2026-11-30 17:10:50"].ruido
hora = sem_evento.resample("1h").agg({"ph": ["count", "mean", "std", "min", "max"], "tensao": "mean", "ruido": "median"})
t8h = no8.temperatura.resample("1h").mean()
linhas = ""
for t, l in hora.iterrows():
    linhas += (f"<tr><td>{t:%d/%m %Hh}</td><td>{int(l[('ph', 'count')])}</td><td>{br(l[('ph', 'mean')])}</td>"
               f"<td>{br(l[('ph', 'std')])}</td><td>{br(l[('ph', 'min')])}</td><td>{br(l[('ph', 'max')])}</td>"
               f"<td>{br(l[('tensao', 'mean')], 3)}</td><td>{l[('ruido', 'median')]:.0f}</td>"
               f"<td>{br(t8h.get(t, np.nan), 1)}</td></tr>\n")

j = pd.concat([m10, r10, t8], axis=1, keys=["ph", "ruido", "t8"], sort=True).dropna()
corr_t, corr_r = j.ph.corr(j.t8), j.ph.corr(j.ruido)
dia = sem_evento["2026-12-01 10:00":"2026-12-01 12:30"]
tarde = w["2026-11-30 17:12":"2026-11-30 17:59"]
q025, q975 = n_ph.quantile(0.025), n_ph.quantile(0.975)
v_noite = noite.tensao.mean()
ph_folha = 7 + (v_noite / 1.5 - 1.667) / -0.118
horas_total = (fim - inicio).total_seconds() / 3600
m1h = n_ph.resample("1h").mean()

html = f"""<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8">
<title>Ensaio de pH sem o ADS1115</title>
<style>
@page {{ size: A4; margin: 18mm 17mm 18mm 17mm; @bottom-center {{ content: counter(page) " / " counter(pages); font-size: 8pt; color: #666; }} }}
body {{ font-family: "Carlito", "DejaVu Sans", sans-serif; font-size: 10.5pt; line-height: 1.42; color: #191919; }}
h1 {{ font-size: 19pt; margin: 0 0 2pt; }}
h2 {{ font-size: 13.5pt; margin: 18pt 0 5pt; border-bottom: 1px solid #ccc; padding-bottom: 2pt; break-after: avoid; }}
h3 {{ font-size: 11pt; margin: 12pt 0 3pt; break-after: avoid; }}
p {{ margin: 0 0 7pt; }}
.sub {{ color: #666; margin-bottom: 12pt; }}
table {{ border-collapse: collapse; width: 100%; font-size: 9pt; margin: 6pt 0 10pt; }}
th, td {{ border-bottom: 1px solid #ddd; padding: 2.5pt 5pt; text-align: right; }}
th {{ border-bottom: 1.2px solid #888; font-weight: bold; }}
th:first-child, td:first-child {{ text-align: left; }}
table.txt td, table.txt th {{ text-align: left; vertical-align: top; }}
figure {{ margin: 8pt 0 10pt; break-inside: avoid; }}
figure img {{ width: 100%; }}
figcaption {{ font-size: 8.8pt; color: #555; margin-top: 2pt; }}
.resumo {{ background: #f3f6fb; border-left: 3px solid {AZUL}; padding: 7pt 10pt; margin: 8pt 0 10pt; }}
.resumo p:last-child, li:last-child {{ margin-bottom: 0; }}
ul {{ margin: 0 0 7pt; padding-left: 16pt; }}
li {{ margin-bottom: 3pt; }}
code {{ font-family: "Liberation Mono", monospace; font-size: 9pt; }}
</style></head><body>

<h1>Ensaio de pH sem o ADS1115</h1>
<div class="sub">Rede de telemetria do Espaço CRIA · nó <code>teste/no12</code> (PH-4502C lido pelo conversor A/D do ESP32)<br>
Leituras de {inicio:%d/%m/%Y %Hh%M} a {fim:%d/%m/%Y %Hh%M} · relatório gerado em 01/12/2026</div>

<div class="resumo">
<p><b>Resumo.</b> Em {br(horas_total, 1)} horas o servidor gravou {mil(len(ph))} leituras de pH, uma a cada 10 s, sem nenhuma perda.
O pH médio foi <b>{br(sem_evento.ph.mean())}</b>; no período estável, das 19h às 8h, ficou em <b>{br(mu)}</b>.</p>
<p>Esse valor não é uma medida calibrada: ele vem da reta da folha de dados somada a 0,3 pH. O que o ensaio mede bem é o comportamento da leitura:</p>
<ul>
<li>cada leitura isolada oscila com desvio-padrão de {br(sigma)} pH (95% delas entre {br(q025)} e {br(q975)}), por causa do ruído elétrico na entrada do ESP32;</li>
<li>a média de 10 minutos oscila só {br(medido[3], 3)} pH, porque esse ruído é quase todo aleatório;</li>
<li>a média caiu cerca de {br(mu - dia.ph.mean(), 1)} pH durante o dia, junto com a temperatura da sala, e voltou a subir à noite;</li>
<li>houve uma perturbação de 6 minutos às 11h14 de 01/12, em que o pH lido chegou a {br(evento.ph.min(), 1)}.</li>
</ul>
</div>

<h2>1. O que foi medido</h2>
<table class="txt">
<tr><th>Item</th><th>Como está no ensaio</th></tr>
<tr><td>Sensor</td><td>Eletrodo de pH com a placa PH-4502C, alimentada em 5 V</td></tr>
<tr><td>Leitura</td><td>Saída Po → divisor 1 kΩ / 2 kΩ → GPIO 34 do ESP32 (ADC de 12 bits, atenuação de 11 dB), sem ADS1115</td></tr>
<tr><td>Programa</td><td><code>claudin-rob/aula-agua/codigo/01d_ph4502c_esp32_telemetria</code></td></tr>
<tr><td>Cada leitura</td><td>30 amostras em 150 ms; descarta as 5 mais altas e as 5 mais baixas e tira a média das 20 restantes</td></tr>
<tr><td>Conversão em pH</td><td>pH = 7 + (V<sub>pino</sub> − 1,702) / (−0,118): reta da folha de dados com +0,3 pH. Não houve calibração com tampões nesta montagem</td></tr>
<tr><td>Grandezas gravadas</td><td><code>ph</code>; <code>tensao</code> (tensão real do Po, em V); <code>ruido</code> (diferença entre a maior e a menor das 20 amostras aproveitadas, em mV no Po)</td></tr>
<tr><td>Intervalo</td><td>10 s</td></tr>
</table>
<p>Os dados vieram da exportação do servidor (<code>/api/exportar.csv</code>) e estão em <code>leituras-no12.csv</code>, nesta pasta.
A temperatura usada na comparação é a dos nós <code>teste/no8</code> (DHT22, ar da sala) e <code>teste/no11</code> (DS18B20).</p>

<h3>Integridade dos dados</h3>
<p>Desde o último reinício do nó (30/11, 17h08), eram esperadas {mil(esperadas)} leituras de pH e chegaram {mil(len(ensaio.ph.dropna()))}:
nenhuma lacuna maior que 10 s. O contador <code>seq</code> foi de 1 a {mil(boot_final.seq.max())} sem saltos ({mil(len(boot_final))} mensagens das três grandezas), ou seja, <b>perda de 0%</b>.
O nó não reiniciou durante o ensaio. Antes das 17h07 só havia tensão e ruído: o pH passou a ser publicado quando a reta de referência foi gravada.</p>

<h2>2. O pH ao longo do período</h2>
<figure><img src="figuras/f1-ph-periodo.png">
<figcaption>Figura 1. Cada ponto é uma leitura; a linha é a média de 10 minutos. A faixa laranja marca a perturbação das 11h14, tratada na seção 5 e deixada fora das médias.</figcaption></figure>

<table>
<tr><th>Trecho</th><th>Leituras</th><th>Média</th><th>Mediana</th><th>Desvio-padrão</th><th>Mínimo</th><th>Máximo</th></tr>
<tr><td>Período todo</td><td>{mil(len(ph))}</td><td>{br(ph.mean())}</td><td>{br(ph.median())}</td><td>{br(ph.std())}</td><td>{br(ph.min())}</td><td>{br(ph.max())}</td></tr>
<tr><td>Período todo, sem a perturbação</td><td>{mil(len(sem_evento.ph.dropna()))}</td><td>{br(sem_evento.ph.mean())}</td><td>{br(sem_evento.ph.median())}</td><td>{br(sem_evento.ph.std())}</td><td>{br(sem_evento.ph.min())}</td><td>{br(sem_evento.ph.max())}</td></tr>
<tr><td>Período estável (19h a 8h)</td><td>{mil(len(n_ph))}</td><td>{br(mu)}</td><td>{br(n_ph.median())}</td><td>{br(sigma)}</td><td>{br(n_ph.min())}</td><td>{br(n_ph.max())}</td></tr>
<tr><td>Perturbação (11h12 a 11h18)</td><td>{len(evento.ph.dropna())}</td><td>{br(evento.ph.mean())}</td><td>{br(evento.ph.median())}</td><td>{br(evento.ph.std())}</td><td>{br(evento.ph.min())}</td><td>{br(evento.ph.max())}</td></tr>
</table>

<figure><img src="figuras/f2-paineis.png">
<figcaption>Figura 2. As médias do pH, da tensão e do ruído, com a temperatura dos outros nós na mesma escala de tempo. O fundo cinza é o período estável; a faixa laranja, a perturbação.</figcaption></figure>

<h2>3. Por que o pH deu esse valor</h2>
<p>A tensão média no Po no período estável foi de <b>{br(v_noite, 3)} V</b>, o que dá {br(v_noite / 1.5, 3)} V no pino do ESP32 depois do divisor. Daí:</p>
<ul>
<li>pela reta da folha de dados (pH 7 em 2,50 V no Po e −0,177 V por pH), essa tensão corresponde a pH {br(ph_folha)};</li>
<li>com a correção de +0,3 pH pedida a partir das medidas de conferência, o valor publicado fica em {br(ph_folha + 0.3)}.</li>
</ul>
<p>Ou seja, o número do painel é a tensão do Po vista por uma reta genérica, deslocada em 0,3. Três coisas limitam a confiança no valor absoluto:</p>
<ul>
<li><b>O zero da placa.</b> A tensão do Po em pH 7 depende do trimpot de offset da PH-4502C. A correção de +0,3 acerta esse zero só nas condições em que as medidas de conferência foram feitas.</li>
<li><b>A inclinação.</b> A reta usa −0,177 V/pH, o valor teórico. Um eletrodo usado costuma ter inclinação menor; o erro cresce com a distância do pH 7. Em pH 7,7 o efeito é pequeno, de poucos centésimos.</li>
<li><b>O conversor do ESP32.</b> O erro absoluto do ADC do ESP32, mesmo com a calibração de fábrica, é de dezenas de milivolts. Cada 12 mV no pino valem 0,1 pH. Parte dos 0,3 pH de diferença nas medidas de conferência pode ser esse erro, e não a sonda.</li>
</ul>
<p>Sem uma calibração de dois pontos com tampões nesta mesma montagem, o valor absoluto tem incerteza da ordem de alguns décimos de pH. O relatório não tem como dizer qual é o pH verdadeiro do líquido: isso exige a leitura de um tampão ou de um medidor de referência no mesmo líquido.</p>

<h2>4. Por que o pH varia</h2>
<p>O ensaio mostra três variações diferentes, com causas diferentes.</p>

<h3>4.1 A oscilação rápida, de leitura para leitura</h3>
<p>De uma leitura para a seguinte, 10 s depois, o pH salta para cima e para baixo. No período estável o desvio-padrão é de {br(sigma)} pH, que corresponde a {br(noite.tensao.std() * 1000, 0)} mV no Po.
A distribuição segue de perto uma curva normal (figura 3), como se espera de ruído aleatório.</p>
<figure><img src="figuras/f3-histograma.png">
<figcaption>Figura 3. As leituras se espalham em torno da média como ruído aleatório, sem dois patamares nem cauda para um lado.</figcaption></figure>
<p>A origem não é o líquido: o pH de uma solução não muda 0,1 em 10 segundos e volta. É ruído elétrico na medida de tensão:</p>
<ul>
<li><b>O ruído dentro de cada leitura é grande.</b> Entre as 20 amostras aproveitadas de uma mesma leitura, tomadas em 150 ms, a diferença típica foi de {noite.ruido.median():.0f} mV no Po (mediana), o equivalente a {br(noite.ruido.median() / 1000 / INCL_PO, 1)} pH. A média das 20 amostras reduz isso, mas não elimina.</li>
<li><b>A resolução do ADC não é o limite.</b> Um passo do conversor de 12 bits vale cerca de 1,2 mV no Po, ou 0,007 pH. O ruído observado é mais de cem vezes maior que o passo.</li>
<li><b>O ruído mudou de patamar às 17h11 de 30/11.</b> Nos primeiros oito minutos ele ficou perto de {antes.median():.0f} mV; às 17h11 subiu de uma vez para cerca de 170 mV e não voltou mais (figura 4). Uma mudança brusca assim aponta para algo na montagem ou em volta dela, e não para o ESP32 em si, que era o mesmo antes e depois.</li>
</ul>
<figure><img src="figuras/f6-inicio.png">
<figcaption>Figura 4. O início do ensaio. A linha laranja marca as 17h11, quando o ruído dentro de cada leitura aumenta cerca de oito vezes.</figcaption></figure>
<p>Os dados não dizem o que aconteceu às 17h11. As causas mais prováveis, a conferir na bancada: a sonda ter sido movida ou mergulhada em outro recipiente, outro equipamento ligado no mesmo líquido ou na mesma fonte (bomba, sensor de condutividade, carregador), ou um fio do divisor ou do terra mexido.
Vale conferir isso antes do ensaio com o ADS1115, porque um ruído que entra pelo terra ou pelo líquido aparece nos dois conversores.</p>

<h3>4.2 O que a média resolve</h3>
<figure><img src="figuras/f4-media.png">
<figcaption>Figura 5. Desvio-padrão do pH conforme a duração da média. Os pontos pretos são o que se espera de ruído puramente aleatório.</figcaption></figure>
<p>Como o ruído é quase todo aleatório, a média o reduz na proporção da raiz do número de leituras. A média de 1 minuto já oscila {br(medido[1], 3)} pH e a de 10 minutos, {br(medido[3], 3)} pH.
Acima de 30 minutos a média medida fica acima do esperado: o que sobra ali já não é ruído, é a deriva lenta da seção seguinte.</p>

<h3>4.3 A variação lenta, ao longo do dia</h3>
<p>A média do pH não ficou parada (figura 2, primeiro painel):</p>
<ul>
<li>começou em {br(tarde.ph.mean())} na primeira hora (17h) e subiu até cerca de {br(m1h.max())} à noite;</li>
<li>entre 19h e 8h ficou estável: as médias horárias variaram só de {br(m1h.min())} a {br(m1h.max())};</li>
<li>a partir das 8h caiu, chegando a {br(dia.ph.mean())} entre 10h e 12h30, cerca de {br(mu - dia.ph.mean(), 1)} pH abaixo da noite.</li>
</ul>
<p>Essa curva acompanha a temperatura da sala. O DS18B20 marcou cerca de 25 °C às 17h, subiu para 28,5 °C à noite e voltou a cair depois das 8h, padrão de ar-condicionado ligado durante o dia.
A correlação entre a média de 10 minutos do pH e a temperatura do ar foi de {br(corr_t)}; com o ruído, de {br(corr_r)}. São correlações moderadas e não provam a causa. As explicações possíveis:</p>
<ul>
<li><b>Deriva da eletrônica com a temperatura.</b> O offset da placa PH-4502C e a referência do ADC do ESP32 mudam com a temperatura. Uma variação de 0,2 pH equivale a 35 mV no Po, compatível com esse tipo de deriva para 3 °C.</li>
<li><b>Mudança real no líquido.</b> Água pouco tamponada troca CO₂ com o ar, e o pH dela muda de verdade em horas. A subida lenta das primeiras horas também pode ser a acomodação do eletrodo depois de mergulhado.</li>
<li><b>Efeito do próprio ruído.</b> Durante o dia o ruído foi maior (mediana de {dia.ruido.median():.0f} mV, contra {noite.ruido.median():.0f} mV à noite). Se os picos não forem simétricos, a média de cada leitura se desloca um pouco.</li>
<li><b>Efeito da temperatura no eletrodo.</b> É real, mas pequeno aqui: perto de pH 7,7 e para 3 °C, fica abaixo de 0,01 pH. Sozinho, não explica os 0,2.</li>
</ul>
<p>Com um só canal de medida não dá para separar essas causas. O ensaio com o ADS1115 ajuda: se a variação diária sumir, ela vinha do conversor do ESP32; se continuar igual, vem da placa PH-4502C, do eletrodo ou do líquido.</p>

<h2>5. A perturbação das 11h14</h2>
<figure><img src="figuras/f5-evento.png">
<figcaption>Figura 6. Entre 11h12 e 11h18 de 01/12 a tensão do Po subiu de 2,5 V para até {br(evento.tensao.max())} V, e o pH lido caiu até {br(evento.ph.min(), 1)}.</figcaption></figure>
<p>Durante cerca de 6 minutos ({len(evento)} leituras) a tensão subiu, oscilou muito, com ruído de até {evento.ruido.max():.0f} mV dentro de uma leitura, e depois voltou sozinha ao patamar anterior.
Esse formato é típico de mexer na sonda: tirar o eletrodo do líquido, tocar no conector BNC ou nos fios, ou mergulhá-lo em outra solução por instantes. Não é o comportamento de um líquido cujo pH muda.</p>
<p>Os 20 minutos anteriores já mostravam leituras um pouco mais baixas e ruidosas, o que combina com atividade na bancada. Essas leituras estão gravadas no servidor como qualquer outra; neste relatório elas ficaram fora das médias.</p>

<h2>6. Conclusões e próximos passos</h2>
<ul>
<li><b>A rede e o nó funcionaram sem falha</b>: {br(horas_total, 1)} h, perda de 0%, nenhum reinício.</li>
<li><b>O valor absoluto (perto de {br(mu, 1)}) não está validado.</b> Ele depende da correção de 0,3 pH sobre a reta genérica. Uma calibração com dois tampões nesta montagem resolve.</li>
<li><b>A leitura isolada pelo ADC do ESP32 não atende ±0,2 pH</b>: 95% das leituras ficam em ±{br((q975 - q025) / 2)} em torno da média. A média de 1 minuto atende com folga.</li>
<li><b>O ruído de 170 a 180 mV não é o normal do ESP32</b>: nos primeiros minutos era de ~20 mV. Convém achar o que mudou às 17h11 antes de comparar com o ADS1115.</li>
<li><b>Para a comparação com o ADS1115</b>, repita o ensaio com a mesma sonda no mesmo líquido, pelo mesmo tempo e cobrindo o mesmo ciclo de ar-condicionado, publicando as mesmas três grandezas. Os números a comparar são o desvio-padrão da leitura isolada ({br(sigma)} pH aqui), o ruído dentro da leitura ({noite.ruido.median():.0f} mV) e a variação entre noite e dia ({br(mu - dia.ph.mean(), 1)} pH).</li>
</ul>

<h2 style="break-before: page">Anexo: médias por hora</h2>
<p>Sem as leituras da perturbação das 11h14. A temperatura é a do ar (DHT22, <code>teste/no8</code>).</p>
<table>
<tr><th>Hora</th><th>Leituras</th><th>pH médio</th><th>Desvio-padrão</th><th>Mínimo</th><th>Máximo</th><th>Po (V)</th><th>Ruído (mV)</th><th>Ar (°C)</th></tr>
{linhas}</table>

</body></html>
"""
(AQUI / "relatorio.html").write_text(html, encoding="utf-8")
print("ok", len(ph), br(mu), br(sigma), medido, corr_t, corr_r, dia.ph.mean(), tarde.ph.mean(), antes.median(), ph_folha)
