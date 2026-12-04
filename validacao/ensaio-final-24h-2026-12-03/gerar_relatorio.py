"""Relatório do ensaio final (03 e 04/12/2026) da rede de telemetria, com os nós do projeto `teste`.

Lê os CSV de dados/ (gravados por exportar_dados.py) e os arquivos do verificador de
disponibilidade, desenha os gráficos em figuras/ e escreve relatorio.html. O PDF sai com:

    weasyprint relatorio.html relatorio-ensaio-final-2026-12-03.pdf

Os números de perda e de disponibilidade são os de relatorio-validacao.md, gerado por
`npm run relatorio`; este programa refaz as contas a partir dos CSV e para se não baterem.
Precisa de pandas e matplotlib (por exemplo, o ambiente uv de claudin-rob/python-dados).
"""
import json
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
INICIO, FIM = pd.Timestamp("2026-12-03 15:30"), pd.Timestamp("2026-12-04 13:37")
AGUA = pd.Timestamp("2026-12-04 11:41")          # 1 L de água no balde (hora lida nos dados)
NO8_VOLTA = pd.Timestamp("2026-12-04 13:21:32")  # primeira leitura do DHT22 religado
AZUL, LARANJA = "#257de0", "#f47230"
TEXTO, TEXTO2, GRADE = "#191919", "#666666", "#e3e3e3"
plt.rcParams.update({
    "font.family": ["Carlito", "DejaVu Sans"], "font.size": 9, "text.color": TEXTO,
    "axes.edgecolor": GRADE, "axes.labelcolor": TEXTO2, "axes.grid": True,
    "grid.color": GRADE, "grid.linewidth": 0.6, "xtick.color": TEXTO2, "ytick.color": TEXTO2,
    "axes.spines.top": False, "axes.spines.right": False,
    "figure.dpi": 200, "savefig.bbox": "tight", "axes.axisbelow": True,
})


def br(x, casas=1):
    """Número no padrão brasileiro: ponto no milhar, vírgula decimal."""
    return f"{x:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def hm(t):
    return f"{t:%Hh%M}"


def duracao(td):
    minutos = int(round(td.total_seconds() / 60))
    return f"{minutos // 60} h {minutos % 60:02d} min"


# ------------------------------------------------------------------ dados
d = pd.concat(pd.read_csv(f, parse_dates=["data_hora"]) for f in sorted((AQUI / "dados").glob("leituras-*.csv")))
d = d[(d.data_hora >= INICIO) & (d.data_hora < FIM)]
d["serie"] = d.no + "/" + d.grandeza
m1 = d.pivot_table(index=pd.Grouper(key="data_hora", freq="1min"), columns="serie", values="valor")
m10 = d.pivot_table(index=pd.Grouper(key="data_hora", freq="10min"), columns="serie", values="valor")
PH, CE, RUIDO, TSOL = "no12/ph", "no13/condutividade", "no12/ruido", "no11/temperatura"
CO2, MQ2 = "no7/co2", "no6/mq2"

# Perda: em cada boot, o que falta entre o menor e o maior seq.
por_no = d.groupby(["no", "boot"]).agg(recebidas=("seq", "size"), menor=("seq", "min"), maior=("seq", "max"))
por_no["esperadas"] = por_no.maior - por_no.menor + 1     # o seq conta cada leitura do nó, de qualquer grandeza
total, perdidas = int(por_no.recebidas.sum()), int((por_no.esperadas - por_no.recebidas).sum())
assert (total, perdidas) == (72673, 0), (total, perdidas)   # os números de relatorio-validacao.md
assert all(len(b) == 1 for b in d.groupby("no").boot.unique()), "algum nó reiniciou"

# Latência medida pelo painel.
lat = pd.read_csv(AQUI / "dados" / "latencia-painel.csv")
lat["t"] = pd.to_datetime(lat.t_utc, format="ISO8601").dt.tz_convert("America/Recife").dt.tz_localize(None)
lat = lat[(lat.t >= INICIO) & (lat.t < FIM)].set_index("t").sort_index()
FIM_LAT = lat.index.max()
vivas_ate_fim_lat = int((d.data_hora <= FIM_LAT).sum())
p50, p95, p99 = (lat.ms.quantile(q) for q in (0.5, 0.95, 0.99))
acima_2s = int((lat.ms > 2000).sum())
lat10 = lat.ms.resample("10min").agg(mediana="median", p95=lambda x: x.quantile(0.95), n="size")
maior = lat.ms.idxmax()

# Verificador de disponibilidade.
consultas = []
for arq in sorted((AQUI.parent / "dados").glob("disponibilidade-*.jsonl")):
    for linha in arq.read_text().splitlines():
        try:
            consultas.append(json.loads(linha))
        except json.JSONDecodeError:
            pass
v = pd.DataFrame(consultas)
v["quando"] = pd.to_datetime(v.t, unit="ms", utc=True).dt.tz_convert("America/Recife").dt.tz_localize(None)
v = v[(v.quando >= INICIO) & (v.quando < FIM)]
janelas = int((FIM - INICIO).total_seconds() // 30)
com_consulta = v.quando.dt.floor("30s").nunique()
assert (len(v), janelas, com_consulta, int(v.ok.sum())) == (2652, 2654, 2652, 2652), (len(v), janelas, com_consulta)
disponibilidade = 100 * com_consulta / janelas

# Câmera: trechos de mais de 11 min sem publicar.
cam = d[d.serie == "no10/fotos"].sort_values("data_hora")
vao = cam.data_hora.diff()
silencios = cam[vao > pd.Timedelta("11min")]
fotos = int(cam.valor.iloc[-1] - cam.valor.iloc[0])

# pH filtrado no servidor e as leituras descartadas pelo aviso do sensor de condutividade.
f = pd.read_csv(AQUI / "dados" / "filtrado-no12-ph.csv", parse_dates=["data_hora"])
f = f[(f.data_hora >= INICIO) & (f.data_hora < FIM)].reset_index(drop=True)
desc = f.descartada.to_numpy()
seguidas = int(((desc[1:] == 1) & (desc[:-1] == 1)).sum())
avisos = np.sort(d[d.serie == "no13/tds-ligado"].t_ms.to_numpy().copy())
k = np.searchsorted(avisos, f.t_ms.to_numpy() + 300) - 1      # aviso em vigor (ou o que chega em até 0,3 s)
f = f[k >= 0].copy()
f["fase"] = (f.t_ms.to_numpy() - avisos[k[k >= 0]]) / 1000     # segundos desde o aviso
f["desvio"] = f.bruto - f.bruto.rolling(61, center=True, min_periods=20).median()
FAIXAS = [-0.3, 1.0, 1.15, 1.85, 2.5, 3.5, 4.5, 6, 8, 10, 13.2]
f["faixa"] = pd.cut(f.fase, FAIXAS)
fase = f.groupby("faixa", observed=True).agg(n=("desvio", "size"), mediana=("desvio", "median"),
                                             dp=("desvio", "std"), descartadas=("descartada", "sum"))
fase["erro"] = 1.2533 * fase.dp / np.sqrt(fase.n)             # erro padrão da mediana
fora = f[f.desvio.abs() > 0.5]
logo_depois = fase.loc[pd.Interval(1.85, 2.5)]
no_fim_ligado = fase.loc[pd.Interval(1.0, 1.15)]

antes, depois = m10[:AGUA - pd.Timedelta("10min")], m10[AGUA + pd.Timedelta("10min"):]
ph10, ce10 = antes[PH], antes[CE]
correl = antes[[PH, CE]].corr().iloc[0, 1]
salto_ph, salto_ce = ph10.diff().abs().max(), 100 * ce10.pct_change().abs().max()
noite = m10.loc["2026-12-04 00:00":"2026-12-04 05:00"]
horas_acima_26 = (m1[TSOL] > 26).sum() / 60
queda = m1[CE].loc["2026-12-03 22:00":"2026-12-04 02:00"].idxmin()
dht = d[d.no == "no8"].pivot_table(index="data_hora", columns="grandeza", values="valor")


# ---------------------------------------------------------------- figuras
def eixo_das_horas(ax, texto="Hora (03/12 à esquerda, 04/12 à direita)"):
    ax.xaxis.set_major_locator(mdates.HourLocator(interval=2))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Hh"))
    ax.set_xlim(INICIO, FIM)
    ax.set_xlabel(texto)


def marcar(eixos, marcas):
    for quando, texto, i, lado in marcas:
        for ax in eixos:
            ax.axvline(quando, color=TEXTO2, lw=0.8, ls=":")
        base, topo = eixos[i].get_ylim()
        eixos[i].text(quando, base + 0.05 * (topo - base), f" {texto} " if lado == "left" else f"{texto} ",
                      color=TEXTO2, fontsize=8, va="bottom", ha=lado)


# Figura 1: o que o servidor recebeu e a latência, ao longo do ensaio.
fig, (a, b) = plt.subplots(2, 1, figsize=(7.4, 4.2), sharex=True)
rec10 = d.set_index("data_hora").valor.resample("10min").size()
rec10 = rec10[(rec10.index >= INICIO) & (rec10.index + pd.Timedelta("10min") <= FIM)]
a.plot(rec10.index + pd.Timedelta("5min"), rec10, color=AZUL, lw=1.6)
a.set_ylim(0, rec10.max() * 1.25)
a.set_title("Leituras recebidas e gravadas a cada 10 min", loc="left", fontsize=9, color=TEXTO2, pad=3)
medidas = lat10[lat10.n > 0]
b.plot(medidas.index + pd.Timedelta("5min"), medidas.p95, color=LARANJA, lw=1.6, label="percentil 95")
b.plot(medidas.index + pd.Timedelta("5min"), medidas.mediana, color=AZUL, lw=1.6, label="mediana")
b.set_ylim(0, 300)
b.axvspan(FIM_LAT, FIM, color=GRADE, alpha=0.6, lw=0)
b.text(FIM_LAT + (FIM - FIM_LAT) / 2, 150, "sem\nmedida", color=TEXTO2, fontsize=8, ha="center", va="center")
b.set_title("Latência da leitura até o ponto no painel, a cada 10 min (ms). Limite do projeto: 2.000 ms no percentil 95",
            loc="left", fontsize=9, color=TEXTO2, pad=3)
b.legend(loc="upper left", frameon=False, ncol=2, fontsize=8)
marcar([a], [(NO8_VOLTA, "DHT22 religado", 0, "right")])
eixo_das_horas(b)
fig.tight_layout(h_pad=0.8)
fig.savefig(FIG / "f1-servidor.png")
plt.close(fig)

# Figura 2: a solução da horta.
fig, eixos = plt.subplots(3, 1, figsize=(7.4, 5.4), sharex=True)
bruto1 = f.set_index("data_hora").bruto.resample("1min").mean()
eixos[0].plot(bruto1.index, bruto1, color=AZUL, lw=0.5, alpha=0.35, label="leitura do nó (média de 1 min)")
eixos[0].plot(f.data_hora, f.filtrado, color=AZUL, lw=1.6, label="depois do filtro do servidor")
eixos[0].set_ylim(6.6, 7.6)
eixos[0].legend(loc="upper left", frameon=False, ncol=2, fontsize=8)
eixos[0].set_title("pH", loc="left", fontsize=9, color=TEXTO2, pad=3)
for ax, col, rotulo in [(eixos[1], CE, "Condutividade (µS/cm)"), (eixos[2], TSOL, "Temperatura da solução (°C)")]:
    ax.plot(m1.index, m1[col], color=AZUL, lw=0.5, alpha=0.35)
    ax.plot(m10.index + pd.Timedelta("5min"), m10[col], color=AZUL, lw=1.6)
    ax.set_title(rotulo, loc="left", fontsize=9, color=TEXTO2, pad=3)
eixos[1].set_ylim(1700, 2050)
marcar(eixos, [(AGUA, "1 L de água", 1, "right")])
eixo_das_horas(eixos[-1], "Hora (03/12 à esquerda, 04/12 à direita). Linha grossa: média de 10 min; fina: média de 1 min")
fig.tight_layout(h_pad=0.8)
fig.savefig(FIG / "f2-horta.png")
plt.close(fig)

# Figura 3: desvio do pH conforme o tempo desde o aviso do sensor de condutividade.
fig, ax = plt.subplots(figsize=(6.2, 2.9))
ax.axvspan(-0.3, 1.85, color=GRADE, alpha=0.7, lw=0)
ax.text(2.0, 0.055, "faixa cinza: leituras descartadas pelo servidor", color=TEXTO2, fontsize=8, ha="left", va="center")
ax.axhline(0, color=TEXTO2, lw=0.8)
centros = [i.mid for i in fase.index]
meias = [i.length / 2 for i in fase.index]
ax.errorbar(centros, fase.mediana, xerr=meias, yerr=2 * fase.erro, fmt="o", ms=4, color=AZUL, lw=1, capsize=0)
ax.set_xlim(-0.6, 13.4)
ax.set_ylim(-0.16, 0.08)
ax.set_xlabel("Tempo desde o aviso de que o sensor de condutividade vai ligar (s)")
ax.set_ylabel("Desvio mediano do pH")
fig.savefig(FIG / "f3-ph-apos-o-aviso.png")
plt.close(fig)

# Figura 4: a sala.
fig, eixos = plt.subplots(2, 1, figsize=(7.4, 3.4), sharex=True)
for ax, col, rotulo in [(eixos[0], CO2, "CO₂ (ppm)"), (eixos[1], MQ2, "MQ-2 (Rs/R0)")]:
    ax.plot(m1.index, m1[col], color=AZUL, lw=0.5, alpha=0.35)
    ax.plot(m10.index + pd.Timedelta("5min"), m10[col], color=AZUL, lw=1.6)
    ax.set_title(rotulo, loc="left", fontsize=9, color=TEXTO2, pad=3)
eixo_das_horas(eixos[-1], "Hora (03/12 à esquerda, 04/12 à direita). Linha grossa: média de 10 min; fina: média de 1 min")
fig.tight_layout(h_pad=0.8)
fig.savefig(FIG / "f4-sala.png")
plt.close(fig)

# ------------------------------------------------------------------- html
NOS = [("no6", "MQ-2", "gases inflamáveis e fumaça (Rs/R0)", "10 s"),
       ("no7", "MH-Z19C", "CO₂ (ppm)", "10 s"),
       ("no8", "DHT22", "temperatura e umidade do ar", "10 s, só a partir de 13h21 de 04/12"),
       ("no10", "ESP32-CAM", "contagem de fotos da horta", "10 min"),
       ("no11", "DS18B20", "temperatura da solução", "10 s"),
       ("no12", "PH-4502C", "pH, tensão e ruído", "10 s"),
       ("no13", "TDS Meter", "condutividade, TDS, tensão e aviso de sensor ligado", "13 s")]
linhas_nos = "".join(
    f"<tr><td><code>teste/{no}</code></td><td>{sensor}</td><td>{grand}</td><td>{cada}</td>"
    f"<td class=n>{int(por_no.loc[no].index[0])}</td><td class=n>{br(por_no.loc[no].recebidas.sum(), 0)}</td><td class=n>0</td></tr>"
    for no, sensor, grand, cada in NOS)
linhas_silencio = "; ".join(f"{hm(q - dur)} a {hm(q)}" for q, dur in zip(silencios.data_hora, vao[silencios.index]))
linhas_fase = "".join(
    f"<tr><td>{br(i.left, 2).replace('-', '−')} a {br(i.right, 2)} s</td><td class=n>{br(r.n, 0)}</td>"
    f"<td class=n>{br(r.mediana + 0.0, 3).replace('-0,000', '0,000').replace('-', '−')}</td><td class=n>±{br(2 * r.erro, 3)}</td>"
    f"<td>{'todas descartadas' if r.descartadas == r.n else 'usadas pelo filtro'}</td></tr>"
    for i, r in fase.iterrows())

html = f"""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">
<title>Ensaio final da rede de telemetria</title><style>
@page {{ size: A4; margin: 18mm 17mm 18mm 17mm; @bottom-center {{ content: counter(page) " / " counter(pages); font-size: 8pt; color: #666; }} }}
body {{ font-family: "Carlito", "DejaVu Sans", sans-serif; font-size: 10.5pt; line-height: 1.42; color: #191919; }}
h1 {{ font-size: 18pt; margin: 0 0 2pt; }} h2 {{ font-size: 13pt; margin: 16pt 0 4pt; break-after: avoid; }}
h3 {{ font-size: 11pt; margin: 10pt 0 3pt; break-after: avoid; }}
.sub {{ color: #666; margin: 0 0 10pt; }} p {{ margin: 0 0 7pt; text-align: justify; }}
table {{ border-collapse: collapse; width: 100%; margin: 6pt 0 10pt; font-size: 9.5pt; break-inside: avoid; }}
th, td {{ border-bottom: 0.6pt solid #d0d0d0; padding: 3pt 5pt; text-align: left; vertical-align: top; }}
th {{ border-bottom: 1pt solid #191919; }} td.n, th.n {{ text-align: right; white-space: nowrap; }}
figure {{ margin: 8pt 0 10pt; break-inside: avoid; text-align: center; }} figure img {{ max-width: 100%; }}
figcaption {{ font-size: 9pt; color: #444; text-align: left; margin-top: 3pt; }}
code {{ font-family: "Liberation Mono", monospace; font-size: 9pt; }} td code {{ white-space: nowrap; }} li {{ margin-bottom: 3pt; }}
</style></head><body>
<h1>Ensaio final da rede de telemetria</h1>
<p class="sub">Espaço CRIA, ETE Epitácio Pessoa · de 03/12/2026, 15h30, a 04/12/2026, 13h37 ({duracao(FIM - INICIO)}) ·
nós do projeto <code>teste</code></p>

<h2>1. Resumo</h2>
<p>O ensaio pergunta se o servidor da telemetria funciona sozinho, sem intervenção. Em {duracao(FIM - INICIO)}, o
servidor recebeu e gravou as {br(total, 0)} leituras publicadas pelos nós, sem nenhuma lacuna na numeração de
sequência. O programa do servidor não reiniciou, não registrou erro e não falhou em nenhuma gravação no banco.
Respondeu a todas as {br(len(v), 0)} consultas de disponibilidade. Nenhum nó reiniciou.</p>
<p>A latência foi medida em todas as {br(len(lat), 0)} leituras das primeiras {duracao(FIM_LAT - INICIO)}: percentil 95
de {br(p95, 0)} ms, contra o limite de 2.000 ms. A medição parou às {hm(FIM_LAT)} de 04/12, quando a janela que media
foi usada para navegar no painel; as últimas {duracao(FIM - FIM_LAT)} ficaram sem medida de latência.</p>
<p>O ensaio foi encerrado às 13h37, antes das 24 h previstas, por decisão da coordenação, para a troca da solução
do reservatório. Por isso vale como ensaio de {duracao(FIM - INICIO)}, e não como o teste de aceitação de 24 h. A
exatidão do pH e da condutividade e o tempo de reuso não foram medidos, também por decisão da coordenação.</p>
<p>O ensaio serviu ainda para acompanhar por quase um dia a correção feita em 03/12 no nó da condutividade. Com o
sensor ligado só durante a medida, o pH ficou entre {br(f.filtrado.min(), 2)} e {br(f.filtrado.max(), 2)} durante todo
o período, sem os degraus do ensaio de 01/12.</p>

<h2>2. Como foi o ensaio</h2>
<p>O servidor (Mosquitto, InfluxDB e o programa em Node.js que grava as leituras e serve o painel) roda no computador
do Espaço CRIA. Às 15h22 de 03/12 o programa passou a rodar como serviço do sistema
(<code>telemetria-servidor.service</code>), que o religa sozinho se ele cair, e o ensaio começou às 15h30. As sondas de
pH e de condutividade ficaram juntas no balde da horta, com a bomba ligada. O estado de cada nó e do servidor no
início e no fim está nos arquivos <code>estado-dos-nos-*.json</code> e <code>saude-*.json</code>.</p>
<table><tr><th>Nó</th><th>Sensor</th><th>O que publica</th><th>Intervalo</th><th class=n>Boot</th><th class=n>Leituras recebidas</th><th class=n>Perdidas</th></tr>
{linhas_nos}
<tr><th colspan=5>Total</th><th class=n>{br(total, 0)}</th><th class=n>0</th></tr></table>
<p>"Boot" é o número de vezes que o nó já ligou. Cada nó teve um único boot no período, ou seja, nenhum reiniciou.</p>
<h3>Intervenções durante o ensaio</h3>
<table><tr><th>Hora</th><th>O que aconteceu</th><th>Efeito</th></tr>
<tr><td>04/12, 11h30 e 11h40</td><td>A janela do painel que media a latência foi usada para abrir a página da câmera e a
aba do pH</td><td>Ao voltar para o painel, o endereço perdeu o <code>?medir=1</code> e a medição da latência parou às
{FIM_LAT:%Hh%Mmin%S}. Nenhuma leitura deixou de ser recebida</td></tr>
<tr><td>04/12, 11h41</td><td>1 L de água adicionado ao balde</td><td>Condutividade de {br(antes[CE].iloc[-3:].mean(), 0)} para
{br(depois[CE].mean(), 0)} µS/cm; temperatura da solução de {br(antes[TSOL].iloc[-1])} para {br(depois[TSOL].iloc[0])} °C</td></tr>
<tr><td>04/12, 13h21</td><td>Nó do DHT22 (<code>no8</code>) religado</td><td>Voltou a publicar; estava desligado desde a
madrugada de 03/12 e não fazia parte do ensaio</td></tr>
<tr><td>04/12, 13h37</td><td>Ensaio encerrado para a troca da solução</td><td>Período de {duracao(FIM - INICIO)}</td></tr></table>

<h2>3. Servidor: perda, latência e disponibilidade</h2>
<table><tr><th>Critério do plano de trabalho</th><th>Exigido</th><th>Medido</th><th>Situação</th></tr>
<tr><td>1. Perda de pacotes</td><td>menos de 1% em 24 h</td><td>0,00% (0 de {br(total, 0)})</td>
<td>Dentro do limite, em {duracao(FIM - INICIO)}</td></tr>
<tr><td>2. Latência</td><td>menos de 2 s no percentil 95</td><td>{br(p95, 0)} ms; mediana de {br(p50, 0)} ms;
máxima de {br(lat.ms.max() / 1000, 2)} s</td><td>Dentro do limite, em {duracao(FIM_LAT - INICIO)}; sem medida no restante</td></tr>
<tr><td>5. Disponibilidade</td><td>pelo menos 95%</td><td>{br(disponibilidade, 2)}% ({br(com_consulta, 0)} de {br(janelas, 0)}
janelas de 30 s)</td><td>Dentro do limite, com o verificador no próprio servidor</td></tr>
<tr><td>3, 4 e 6. Exatidão do pH, exatidão da condutividade e reuso</td><td>±0,2; ±5%; até 30 min</td><td>não medidos</td>
<td>Fora deste ensaio</td></tr></table>
<figure><img src="figuras/f1-servidor.png" style="width:100%"><figcaption>Figura 1. Em cima, as leituras que o servidor
recebeu e gravou a cada 10 min; o pequeno aumento no fim é o nó do DHT22, religado às 13h21. Embaixo, a latência: a faixa
cinza é o trecho final, em que a janela de medição deixou de medir.</figcaption></figure>
<p><b>Perda.</b> A perda é contada pela numeração <code>seq</code> de cada nó: toda leitura que falta entre a primeira e a
última recebida conta como perdida. Não faltou nenhuma. O relatório automático (<code>relatorio-validacao.md</code>) marca o
critério como "verificar" por causa de quatro avisos, e nenhum deles indica perda: o DHT22 só começou a publicar às 13h21,
e a câmera publica a cada 10 min e passou trechos da noite sem publicar (seção 4).</p>
<p><b>Latência.</b> É o tempo entre o instante da leitura no nó e o instante em que o ponto aparece no gráfico do painel.
Enquanto a janela mediu, mediu todas as leituras: {br(len(lat), 0)} de {br(vivas_ate_fim_lat, 0)}. O percentil 95 foi de
{br(p95, 0)} ms e o percentil 99, de {br(p99, 0)} ms. {"Uma única medida passou" if acima_2s == 1 else f"{acima_2s} medidas passaram"}
de 2 s: {br(lat.ms.max() / 1000, 2)} s, às {maior:%Hh%M} de 04/12. O relatório automático marca o critério como "pendente",
porque exige medida em todas as horas do período e a última hora não tem nenhuma. A causa foi verificada no histórico da
janela: às 11h40 ela foi levada à aba do pH e de volta ao painel, e a volta abre o painel sem o <code>?medir=1</code>
que liga a medição. É uma fragilidade do painel, e não do servidor.</p>
<p><b>Disponibilidade.</b> O verificador consultou o endereço <code>/saude</code> a cada 30 s e recebeu resposta correta nas
{br(len(v), 0)} consultas do período; a resposta mais demorada levou {int(v.ms.max())} ms. As duas janelas de 30 s que
contam como falha (19h02 de 03/12 e 10h17 de 04/12) não tiveram consulta dentro delas: as consultas vizinhas caíram
milésimos antes do início e milésimos depois do fim da janela. É um efeito da conta, e não uma queda. O verificador roda
no mesmo computador do servidor, e não em outro, como o roteiro recomenda: se o computador desligasse, os dois parariam
juntos, e as janelas sem consulta apareceriam como falha.</p>

<h2>4. Funcionamento contínuo</h2>
<table><tr><th>O que foi conferido no fim do ensaio</th><th>Resultado</th></tr>
<tr><td>Serviço <code>telemetria-servidor.service</code></td><td>Ativo desde 03/12, 15h22min02, com o mesmo processo; nenhum reinício</td></tr>
<tr><td>Registro do serviço desde as 15h30 de 03/12</td><td>Nenhuma mensagem de erro (registro vazio)</td></tr>
<tr><td>Leituras recebidas desde que o serviço subiu</td><td>73.123, nenhuma inválida</td></tr>
<tr><td>Gravação no InfluxDB</td><td>139.642 linhas gravadas, nenhuma descartada, nenhuma tentativa com falha</td></tr>
<tr><td>Conexão com o broker MQTT</td><td>Ligada nas três conferências (início, 13h22 de 04/12 e fim); nenhuma lacuna nas leituras</td></tr>
<tr><td>Reinício de nós</td><td>Nenhum: os números de boot do fim são os do início</td></tr>
<tr><td>Disco do sistema</td><td>98% cheio, com 1,6 GB livres (97% e 2,1 GB no início)</td></tr></table>
<p><b>Câmera.</b> O nó da câmera publicou {br(len(cam), 0)} vezes e tirou {fotos} fotos, sem lacuna na numeração. Em
{len(silencios)} trechos, entre {hm(silencios.data_hora.iloc[0] - vao[silencios.index[0]])} de 03/12 e
{hm(silencios.data_hora.iloc[-1])} de 04/12, ele ficou de 20 a {int(vao.max().total_seconds() // 60)} min sem publicar, e
o contador de fotos avançou só 1 em cada trecho ({linhas_silencio}). Como a numeração não tem lacuna, a câmera não chegou
a publicar nesses momentos; o servidor não perdeu nada. A causa não foi investigada.</p>
<p><b>Disco.</b> O disco do sistema perdeu 0,5 GB em 22 h e está quase cheio. Se encher, o banco para de gravar. É o
risco mais concreto para a operação contínua e precisa ser resolvido antes de um período longo de uso.</p>

<h2>5. Horta: pH e condutividade na mesma solução</h2>
<figure><img src="figuras/f2-horta.png" style="width:100%"><figcaption>Figura 2. Medidas da solução nutritiva no
reservatório. A linha vertical marca a adição de 1 L de água, às 11h41 de 04/12.</figcaption></figure>
<p>No ensaio de 01/12 o pH e a condutividade davam degraus simultâneos e opostos, de 0,25 unidade de pH e de 20% da
condutividade em 10 min. Em 03/12 a causa foi encontrada (o sensor de condutividade ligado o tempo todo desloca a leitura
do pH) e o nó passou a ligar o sensor só durante a medida, avisando o servidor antes. Este ensaio é o primeiro período
longo com a correção.</p>
<table><tr><th>Medida, até a adição de água</th><th>Valor</th></tr>
<tr><td>pH depois do filtro do servidor</td><td>de {br(f[f.data_hora < AGUA].filtrado.min(), 2)} a {br(f[f.data_hora < AGUA].filtrado.max(), 2)}</td></tr>
<tr><td>Maior mudança do pH entre duas médias de 10 min seguidas</td><td>{br(salto_ph, 2)}</td></tr>
<tr><td>Condutividade (médias de 10 min)</td><td>de {br(ce10.min(), 0)} a {br(ce10.max(), 0)} µS/cm</td></tr>
<tr><td>Maior mudança da condutividade entre duas médias de 10 min seguidas</td><td>{br(salto_ce, 1)}%</td></tr>
<tr><td>Correlação entre pH e condutividade (médias de 10 min)</td><td>{br(correl, 2).replace('-', '−')}</td></tr>
<tr><td>Leituras de pH descartadas pelo aviso do sensor de condutividade</td><td>{br(desc.sum(), 0)} de {br(len(desc), 0)} ({br(100 * desc.mean(), 1)}%); nunca duas seguidas</td></tr></table>
<p>Os degraus não voltaram. A condutividade variou devagar, {br(100 * (ce10.max() / ce10.min() - 1), 1)}% em 20 h, e a única
mudança duradoura foi a da água adicionada. Às {hm(queda)} de 03/12 houve uma queda isolada, a {br(m1[CE][queda], 0)} µS/cm
na média de 1 min, que se desfez em seguida; a causa não foi identificada. O valor do pH não foi conferido com medidor manual neste ensaio, e o nó usa a
reta de referência do módulo, sem calibração com tampões: o que o ensaio mostra é a estabilidade da leitura, e não a sua
exatidão.</p>
<figure><img src="figuras/f3-ph-apos-o-aviso.png" style="width:78%"><figcaption>Figura 3. Quanto a leitura de pH se afasta
da mediana das leituras vizinhas, conforme o tempo passado desde o aviso do nó da condutividade. As barras verticais são
dois erros padrão. A faixa cinza é o trecho que o servidor descarta.</figcaption></figure>
<table><tr><th>Tempo desde o aviso</th><th class=n>Leituras de pH</th><th class=n>Desvio mediano</th><th class=n>Incerteza</th><th>Destino</th></tr>
{linhas_fase}</table>
<p>Ficou em aberto, em 03/12, se o sensor de condutividade ainda atrapalha o pH nos segundos seguintes ao desligamento,
o que pediria um descarte mais longo. Com {br(len(f), 0)} leituras, a resposta é que o efeito existe e é pequeno. No fim
do tempo em que o sensor fica ligado, o pH sai {br(abs(no_fim_ligado.mediana), 2)} abaixo do normal, e essas leituras já
são descartadas. Nas primeiras leituras aceitas depois do descarte, o desvio é de {br(abs(logo_depois.mediana), 2)}, dez
vezes menor que a tolerância de ±0,2 do projeto, e some em seguida. As {len(fora)} leituras que se afastaram mais de
0,5 unidade (em {br(len(f), 0)}) estão espalhadas por todo o ciclo, e não concentradas depois do desligamento: não há
sinal de que venham do sensor de condutividade. A folga de descarte não precisa aumentar.</p>
<p><b>Temperatura da solução.</b> Ficou entre {br(m10[TSOL].min())} e {br(m10[TSOL].max())} °C, com
{br(noite[TSOL].mean())} °C durante a madrugada, e passou {br(horas_acima_26, 0)} das 22 h acima de 26 °C, valor usualmente
citado como teto para alface em hidroponia.</p>

<h2>6. Sala: CO₂ e MQ-2</h2>
<figure><img src="figuras/f4-sala.png" style="width:100%"><figcaption>Figura 4. Medidas do ar da sala.</figcaption></figure>
<p>O CO₂ ficou entre {br(m10[CO2].min(), 0)} e {br(m10[CO2].max(), 0)} ppm (médias de 10 min), sem passar de 1.000 ppm, e a
razão Rs/R0 do MQ-2, entre {br(m10[MQ2].min(), 2)} e {br(m10[MQ2].max(), 2)}. A ocupação da sala e o ar-condicionado não
foram anotados. A razão do MQ-2 caiu depois das 11h e de novo perto das 13h de 04/12, horários com gente na sala; como
no ensaio de 01/12, sem compensação de umidade e de temperatura essas quedas não podem ser atribuídas a um gás. O DHT22
só publicou nos últimos {int((FIM - NO8_VOLTA).total_seconds() // 60)} min: {br(dht.temperatura.mean())} °C
e {br(dht.umidade.mean(), 0)}% de umidade.</p>

<h2>7. Comparação com os ensaios anteriores</h2>
<table><tr><th>Ensaio</th><th>Duração</th><th>Nós</th><th>Perda</th><th>Latência (percentil 95)</th><th>Disponibilidade</th></tr>
<tr><td>25 e 26/11</td><td>24 h</td><td>4</td><td>0,20% (70 de 34.843)</td><td>207 ms, medida em 99,9% das leituras</td><td>99,93%</td></tr>
<tr><td>01 e 02/12</td><td>20 h</td><td>7</td><td>0,00% (0 de 78.745)</td><td>161 ms, medida só na primeira hora</td><td>99,92%</td></tr>
<tr><td>03 e 04/12 (este)</td><td>{duracao(FIM - INICIO)}</td><td>6, e 7 nos últimos 15 min</td><td>0,00% (0 de {br(total, 0)})</td>
<td>{br(p95, 0)} ms, medida em todas as leituras de {duracao(FIM_LAT - INICIO)}</td><td>{br(disponibilidade, 2)}%</td></tr></table>
<p>Os três ensaios somam 66 h de operação entre 25/11 e 04/12, com perda abaixo do limite e disponibilidade acima de
99,9% em todos, e latência cerca de dez vezes menor que o limite sempre que foi medida. O único com 24 h completas é o
de 25/11, com quatro nós.</p>

<h2>8. Limitações</h2>
<ul>
<li><b>Duração.</b> {duracao(FIM - INICIO)}, e não 24 h. O relatório automático trata o resultado como preliminar.</li>
<li><b>Latência sem medida no fim.</b> As últimas {duracao(FIM - FIM_LAT)} não têm medida de latência.</li>
<li><b>Instrumentos no mesmo computador.</b> O verificador de disponibilidade e a janela que mede a latência rodam no
computador do servidor. A latência medida não inclui a rede entre o servidor e outro aparelho, e uma queda do computador
só apareceria como janelas sem consulta.</li>
<li><b>Seis nós, todos do projeto <code>teste</code>.</b> O plano de trabalho fala em dez nós e oito grandezas.</li>
<li><b>Sem medidas manuais.</b> A exatidão do pH e da condutividade e o tempo de reuso não foram avaliados.</li>
</ul>

<h2>9. Conclusões</h2>
<ul>
<li><b>O servidor funcionou sem intervenção por {duracao(FIM - INICIO)}.</b> Recebeu e gravou {br(total, 0)} leituras sem
perder nenhuma, sem reiniciar e sem erro, e respondeu a todas as consultas de disponibilidade.</li>
<li><b>A latência ficou muito abaixo do limite</b> enquanto foi medida: percentil 95 de {br(p95, 0)} ms, em {br(len(lat), 0)} leituras.</li>
<li><b>A correção do nó da condutividade se sustentou por quase um dia.</b> O pH ficou estável, sem degraus, e o descarte
no servidor não precisa de ajuste.</li>
<li><b>Dois pontos do sistema precisam de correção:</b> o painel perde a medição de latência quando se navega na janela
que mede, e o disco do servidor está quase cheio.</li>
<li><b>Fica para os próximos projetos:</b> calibrar o pH com tampões e conferir pH e condutividade com medidores manuais,
medir o reuso, pôr o verificador em outro computador e descobrir por que a câmera deixa de publicar à noite.</li>
</ul>
<p class="sub">Dados: <code>dados/</code> (gravados por <code>exportar_dados.py</code>), <code>relatorio-validacao.md</code>
(<code>npm run relatorio</code>) e <code>../dados/disponibilidade-*.jsonl</code> (verificador). Gráficos e números deste
documento: <code>gerar_relatorio.py</code>. Registro do ensaio: <code>caderno.md</code>.</p>
</body></html>"""
(AQUI / "relatorio.html").write_text(html, encoding="utf-8")
print(f"total {total} | lat {len(lat)} de {vivas_ate_fim_lat}, p95 {p95:.0f}, fim {FIM_LAT} | disp {disponibilidade:.2f}% | "
      f"descartadas {desc.sum()} de {len(desc)}, seguidas {seguidas} | fora {len(fora)} | silencios {len(silencios)}, fotos {fotos}")
print(fase.round(3).to_string())
