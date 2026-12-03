"""Relatório do ensaio de 20 h (01 e 02/12/2026) com os sete nós do projeto `teste`.

Lê os CSV de dados/ (exportados do painel, formato internacional), desenha os
gráficos em figuras/ e escreve relatorio.html. O PDF sai com:

    weasyprint relatorio.html relatorio-ensaio-20h-2026-12-01.pdf

Os números de perda, latência e disponibilidade vêm de
../relatorio-ensaio-20h-2026-12-01.md, gerado por `npm run relatorio`.
Precisa de pandas e matplotlib (por exemplo, o ambiente uv de claudin-rob/python-dados).
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd

AQUI = Path(__file__).parent
FIG = AQUI / "figuras"
FIG.mkdir(exist_ok=True)
INICIO, FIM = pd.Timestamp("2026-12-01 15:34"), pd.Timestamp("2026-12-02 11:34")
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


# ------------------------------------------------------------------ dados
d = pd.concat(pd.read_csv(f, parse_dates=["data_hora"]) for f in sorted((AQUI / "dados").glob("*.csv")))
d = d[(d.data_hora >= INICIO) & (d.data_hora < FIM)]
d["serie"] = d.no + "/" + d.grandeza
m1 = d.pivot_table(index=pd.Grouper(key="data_hora", freq="1min"), columns="serie", values="valor")
m10 = d.pivot_table(index=pd.Grouper(key="data_hora", freq="10min"), columns="serie", values="valor")

PH, CE, RUIDO, TSOL = "no12/ph", "no13/condutividade", "no12/ruido", "no11/temperatura"
TAR, UR, CO2, MQ2 = "no8/temperatura", "no8/umidade", "no7/co2", "no6/mq2"

# Eventos lidos das séries (a ocupação e o ar-condicionado não foram anotados).
AR_DESLIGA, AR_LIGA = pd.Timestamp("2026-12-01 16:00"), pd.Timestamp("2026-12-02 08:00")
SONDA_FORA = (pd.Timestamp("2026-12-02 06:50"), pd.Timestamp("2026-12-02 07:00"))
noite = m10.loc["2026-12-02 00:00":"2026-12-02 05:00"]
manha = m10.loc["2026-12-02 08:10":]
co2_1000 = m10[CO2][m10[CO2] > 1000].index.min()

# Dois patamares da horta, entre 17h e 8h, fora dos 10 min em que a sonda ficou sem solução.
jan = m10.loc["2026-12-01 17:00":"2026-12-02 07:59"].drop(pd.Timestamp("2026-12-02 06:50"))
alto, baixo = jan[jan[CE] >= 1950], jan[jan[CE] < 1950]
correl = m10[[PH, CE]].corr().iloc[0, 1]
sem_ce = int(d[d.serie == "no13/tensao"].shape[0] - d[d.serie == CE].shape[0])


# ---------------------------------------------------------------- figuras
def paineis(series, arquivo, marcas):
    fig, eixos = plt.subplots(len(series), 1, figsize=(7.4, 1.75 * len(series)), sharex=True)
    for ax, (col, rotulo, ref) in zip(eixos, series):
        ax.plot(m1.index, m1[col], color=AZUL, lw=0.5, alpha=0.35)
        ax.plot(m10.index + pd.Timedelta("5min"), m10[col], color=AZUL, lw=1.6)
        ax.set_title(rotulo, loc="left", fontsize=9, color=TEXTO2, pad=3)
        if ref:
            ax.axhline(ref[0], color=LARANJA, lw=1, ls="--")
            ax.text(m1.index[2], ref[0], " " + ref[1], color=LARANJA, va="bottom", fontsize=8)
        for quando, _, _ in marcas:
            ax.axvline(quando, color=TEXTO2, lw=0.8, ls=":")
    for quando, texto, k in marcas:
        base, topo = eixos[k].get_ylim()
        eixos[k].text(quando, base + 0.04 * (topo - base), " " + texto, color=TEXTO2, fontsize=8, va="bottom")
    eixos[-1].xaxis.set_major_locator(mdates.HourLocator(interval=2))
    eixos[-1].xaxis.set_major_formatter(mdates.DateFormatter("%Hh"))
    eixos[-1].set_xlabel("Hora (01/12 à esquerda, 02/12 à direita). Linha grossa: média de 10 min; fina: média de 1 min")
    fig.tight_layout(h_pad=0.8)
    fig.savefig(FIG / arquivo)
    plt.close(fig)


paineis([(TAR, "Temperatura do ar (°C)", None), (UR, "Umidade do ar (%)", None),
         (CO2, "CO₂ (ppm)", (1000, "1.000 ppm")), (MQ2, "MQ-2 (Rs/R0)", None)],
        "f1-sala.png", [(AR_DESLIGA, "ar desligado", 1), (AR_LIGA, "ar ligado", 1)])
paineis([(PH, "pH", None), (CE, "Condutividade (µS/cm)", None),
         (TSOL, "Temperatura da solução (°C)", None), (RUIDO, "Ruído do pH (mV)", None)],
        "f2-horta.png", [(AR_DESLIGA, "ar desligado", 2), (SONDA_FORA[0], "sonda fora", 1), (AR_LIGA, "ar ligado", 2)])

fig, ax = plt.subplots(figsize=(4.6, 3.3))
ax.scatter(m10[CE], m10[PH], s=14, color=AZUL, alpha=0.7, linewidths=0)
ax.set_xlabel("Condutividade (µS/cm), médias de 10 min")
ax.set_ylabel("pH, médias de 10 min")
ax.set_xlim(1400, 2400)
fig.savefig(FIG / "f3-ph-condutividade.png")
plt.close(fig)

# ------------------------------------------------------------------- html
linhas_nos = "".join(
    f"<tr><td><code>teste/{no}</code></td><td>{sensor}</td><td>{grand}</td><td class=n>{rec}</td><td class=n>0</td></tr>"
    for no, sensor, grand, rec in [
        ("no6", "MQ-2", "gases inflamáveis e fumaça (Rs/R0)", "7.200"),
        ("no7", "MH-Z19C", "CO₂ (ppm)", "7.200"),
        ("no8", "DHT22", "temperatura e umidade do ar", "14.076"),
        ("no10", "ESP32-CAM", "fotos da horta a cada 10 min", "240"),
        ("no11", "DS18B20", "temperatura da solução", "7.195"),
        ("no12", "PH-4502C", "pH, tensão e ruído", "21.600"),
        ("no13", "TDS Meter", "condutividade, TDS e tensão", "21.234"),
    ])

html = f"""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">
<title>Ensaio de 20 h da rede de telemetria</title><style>
@page {{ size: A4; margin: 18mm 17mm 18mm 17mm; @bottom-center {{ content: counter(page) " / " counter(pages); font-size: 8pt; color: #666; }} }}
body {{ font-family: "Carlito", "DejaVu Sans", sans-serif; font-size: 10.5pt; line-height: 1.42; color: #191919; }}
h1 {{ font-size: 18pt; margin: 0 0 2pt; }} h2 {{ font-size: 13pt; margin: 16pt 0 4pt; break-after: avoid; }}
.sub {{ color: #666; margin: 0 0 10pt; }} p {{ margin: 0 0 7pt; text-align: justify; }}
table {{ border-collapse: collapse; width: 100%; margin: 6pt 0 10pt; font-size: 9.5pt; break-inside: avoid; }}
th, td {{ border-bottom: 0.6pt solid #d0d0d0; padding: 3pt 5pt; text-align: left; vertical-align: top; }}
th {{ border-bottom: 1pt solid #191919; }} td.n, th.n {{ text-align: right; }}
figure {{ margin: 8pt 0 10pt; break-inside: avoid; text-align: center; }} figure img {{ max-width: 100%; }}
figcaption {{ font-size: 9pt; color: #444; text-align: left; margin-top: 3pt; }}
code {{ font-family: "Liberation Mono", monospace; font-size: 9pt; }} li {{ margin-bottom: 3pt; }}
</style></head><body>
<h1>Ensaio de 20 h da rede de telemetria</h1>
<p class="sub">Espaço CRIA, ETE Epitácio Pessoa · de 01/12/2026, 15h34, a 02/12/2026, 11h34 · sete nós do projeto <code>teste</code></p>

<h2>1. Resumo</h2>
<p>O servidor recebeu e gravou as 78.745 leituras que os sete nós publicaram em 20 h, sem nenhuma lacuna na
numeração de sequência, e respondeu a 2.398 das 2.400 consultas de disponibilidade (99,92%). A latência só foi
medida na primeira hora, porque a aba do painel que faz a medição deixou de desenhar; nesse trecho, o percentil 95
foi de 161 ms. O ensaio é preliminar: tem 20 h, e não as 24 h do teste de aceitação.</p>
<p>As medidas da sala seguem o uso do ambiente. A umidade e a temperatura acompanham o ar-condicionado, e o
CO₂ acompanha a presença de pessoas: caiu a {br(m10[CO2].loc["2026-12-01 19:00":"2026-12-01 21:30"].mean(), 0)} ppm
com a sala vazia e passou de 1.000 ppm às {co2_1000:%Hh%M} do dia 02, com a sala ocupada e fechada. Na horta, a
temperatura da solução acompanha a da sala e ficou em {br(noite[TSOL].mean())} °C durante a madrugada. O pH e a
condutividade mostraram degraus simultâneos e opostos, que não correspondem a uma mudança real da solução e
indicam que uma sonda interfere na outra. Esse ponto precisa ser resolvido antes da verificação dos critérios de
pH e de condutividade.</p>

<h2>2. Como foi o ensaio</h2>
<p>O servidor (Mosquitto, InfluxDB e o painel em Node.js) rodava desde 30/11 no computador do Espaço CRIA. Os nós
ficaram como estavam, sem intervenção durante as 20 h. O verificador de disponibilidade consultou o endereço
<code>/saude</code> a cada 30 s, no próprio servidor, e não em outro computador, como o roteiro recomenda: uma
queda do computador derrubaria os dois juntos, e o número de disponibilidade deve ser lido com essa ressalva.
Um litro de água mineral foi posto no reservatório às 15h16, antes do início. A ocupação da sala e o
funcionamento do ar-condicionado e da bomba não foram anotados; os horários citados abaixo foram lidos nas
próprias séries.</p>
<table><tr><th>Nó</th><th>Sensor</th><th>O que publica</th><th class=n>Leituras recebidas</th><th class=n>Perdidas</th></tr>
{linhas_nos}
<tr><th colspan=3>Total</th><th class=n>78.745</th><th class=n>0</th></tr></table>

<h2>3. Servidor: perda, latência e disponibilidade</h2>
<table><tr><th>Critério</th><th>Exigido</th><th>Medido em 20 h</th><th>Situação</th></tr>
<tr><td>Perda de pacotes</td><td>menos de 1% em 24 h</td><td>0,00% (0 de 78.745)</td><td>Dentro do limite; período de 20 h</td></tr>
<tr><td>Latência</td><td>menos de 2 s (percentil 95)</td><td>161 ms, em 485 leituras da primeira hora</td><td>Medidas insuficientes</td></tr>
<tr><td>Disponibilidade</td><td>pelo menos 95%</td><td>99,92% (2.398 de 2.400 janelas de 30 s)</td><td>Dentro do limite, com o verificador no próprio servidor</td></tr></table>
<p>A perda é contada pela numeração <code>seq</code> de cada nó: toda leitura que falta entre a primeira e a
última recebida conta como perdida. Nenhum nó reiniciou no período. O único aviso do relatório automático é o do
nó da câmera, que publica a cada 10 min e por isso passa 10 min sem leitura; não é falha. As duas janelas sem
consulta de disponibilidade (15h34 e 23h18) são atrasos do verificador, não respostas de erro: todas as consultas
feitas receberam HTTP 200. No ensaio de 24 h de 25/11, com quatro nós, a perda foi de 0,20% e a latência, medida
em 99,9% das leituras, teve percentil 95 de 207 ms.</p>

<h2>4. Sala: temperatura, umidade, CO₂ e MQ-2</h2>
<figure><img src="figuras/f1-sala.png" style="width:100%"><figcaption>Figura 1. Medidas do ambiente da sala.
As linhas verticais marcam os horários em que o ar-condicionado foi desligado e ligado, inferidos da umidade.</figcaption></figure>
<table><tr><th>Trecho</th><th>Temperatura</th><th>Umidade</th><th>CO₂</th><th>Leitura</th></tr>
<tr><td>01/12, 15h34 a 16h</td><td>{br(m10[TAR].iloc[:3].mean())} °C</td><td>{br(m10[UR].iloc[:3].mean(), 0)}%</td><td>{br(m10[CO2].iloc[:3].mean(), 0)} ppm</td><td>Sala em uso, com ar-condicionado</td></tr>
<tr><td>16h a 19h</td><td>sobe a 29,1 °C</td><td>sobe de 44% a 70%</td><td>cai de 661 a 504 ppm</td><td>Ar desligado e sala esvaziando</td></tr>
<tr><td>02/12, 0h a 5h</td><td>{br(noite[TAR].mean())} °C</td><td>{br(noite[UR].mean(), 0)}%</td><td>{br(noite[CO2].mean(), 0)} ppm</td><td>Sala fechada e vazia</td></tr>
<tr><td>8h a 11h34</td><td>cai de 30,6 a 28,0 °C</td><td>cai de 72% a 45%</td><td>sobe de 539 a {br(m10[CO2].max(), 0)} ppm</td><td>Ar ligado e sala ocupada</td></tr></table>
<p><b>Ar-condicionado.</b> A umidade é o sinal mais claro: fica perto de 45% com o aparelho ligado e sobe até
{br(m10[UR].max(), 0)}% durante a noite. A temperatura varia menos (de {br(m10[TAR].min())} a {br(m10[TAR].max())} °C) e
tem um pico às 7h50, antes de o aparelho ser ligado, coerente com o aquecimento da sala fechada pela manhã.</p>
<p><b>Ocupação.</b> O CO₂ cai de forma contínua depois das 16h e estabiliza perto de 490 ppm por volta das 19h, o
que é o esperado para uma sala que esvazia e troca ar devagar com o exterior. Na manhã do dia 02 ele sobe a
partir das 8h e acelera depois das 9h30, a cerca de 300 ppm por hora, até {br(m10[CO2].max(), 0)} ppm às 11h10. Acima de
1.000 ppm, valor de referência da Resolução RE nº 9/2003 da Anvisa para ambientes climatizados, a renovação de
ar é considerada insuficiente: com o ar-condicionado ligado e portas e janelas fechadas, a sala precisa ser
ventilada nos intervalos. O degrau de cerca de 35 ppm às 22h40, que se mantém até a manhã, não tem causa
identificada; no mesmo horário há uma queda no ruído do pH.</p>
<p><b>MQ-2.</b> A razão Rs/R0 ficou em 0,60 durante toda a noite, sem evento. As duas quedas, para 0,49 às 16h e
para 0,39 às 8h10, coincidem com momentos de pessoas na sala e de mudança rápida da umidade. O sensor responde a
vapores de álcool e a outros gases combustíveis, mas também à umidade e à temperatura; sem compensação, essas
quedas não podem ser atribuídas a um gás.</p>

<h2>5. Horta: pH, condutividade e temperatura da solução</h2>
<figure><img src="figuras/f2-horta.png" style="width:100%"><figcaption>Figura 2. Medidas da solução nutritiva no
reservatório. "Sonda fora" marca os 10 min em que a sonda de condutividade leu perto de zero.</figcaption></figure>
<p><b>Temperatura da solução.</b> Acompanha a temperatura da sala com atraso de cerca de uma hora: {br(m10[TSOL].min())} °C
com o ar-condicionado ligado, {br(noite[TSOL].mean())} °C durante a madrugada e {br(m10[TSOL].max())} °C às 7h50. A faixa
usualmente recomendada para alface em hidroponia fica abaixo de 26 °C; acima disso a solução retém menos
oxigênio. A solução passou {br((m1[TSOL] > 26).sum() / 60, 0)} das 20 h acima desse valor, e esse é o dado do ensaio com consequência
mais direta para as plantas.</p>
<p><b>pH.</b> O nó usa a reta da folha de dados do módulo com uma correção de +0,3, sem calibração com soluções-tampão.
As leituras ficaram entre {br(m10[PH].min(), 2)} e {br(m10[PH].max(), 2)} (médias de 10 min), acima da faixa de 5,5 a 6,5
recomendada para o cultivo. Enquanto o sensor não for calibrado, o valor absoluto não permite decidir pela
correção da solução; uma conferência com fita ou medidor de bolso resolve a dúvida.</p>
<p><b>Condutividade.</b> As leituras ficaram entre {br(m10[CE].loc["2026-12-01 17:00":].drop(pd.Timestamp("2026-12-02 06:50")).min(), 0)}
e {br(m10[CE].max(), 0)} µS/cm. A faixa é a esperada para alface, mas a variação não é: a condutividade de um
reservatório muda poucos por cento ao dia, por consumo das plantas e evaporação, e a série tem degraus de 20% em
10 min. Em {sem_ce} leituras, entre 16h35 e 16h50, a tensão da sonda passou do limite de validade da curva (2,25 V)
e o nó deixou de publicar a condutividade, como programado. Das 6h50 às 7h a sonda leu cerca de 165 µS/cm, valor
de sonda fora da solução ou com bolha entre os eletrodos.</p>

<h2>6. Degraus simultâneos no pH e na condutividade</h2>
<figure><img src="figuras/f3-ph-condutividade.png" style="width:62%"><figcaption>Figura 3. Cada ponto é a média de
10 min das duas grandezas. Há um grupo compacto perto de 2.100 µS/cm e pH 7,7 e uma faixa de
condutividade menor com pH maior; quando uma grandeza sobe, a outra desce.</figcaption></figure>
<p>Entre as 17h e as 8h a horta alternou entre dois patamares. Em um, a condutividade média foi de
{br(alto[CE].mean(), 0)} µS/cm e o pH, de {br(alto[PH].mean(), 2)}; no outro, {br(baixo[CE].mean(), 0)} µS/cm e
{br(baixo[PH].mean(), 2)}. As trocas aconteceram às 16h55, 18h45, 20h, 21h50 e 8h05, sempre nas duas grandezas ao mesmo
tempo e em sentidos opostos (correlação de {br(correl, 2)} entre as médias de 10 min). No patamar de condutividade
baixa, ela ainda cai devagar e o pH sobe; no outro, as duas ficam estáveis, como durante toda a madrugada.</p>
<p>Uma solução não muda 0,25 unidade de pH e 20% de condutividade em 10 min sem que alguém adicione algo, e nada
foi adicionado. A explicação mais provável é elétrica: as duas sondas ficam na mesma solução, alimentadas por
placas ligadas ao mesmo computador, e a sonda de condutividade faz passar corrente pela solução. Um indício de que
uma sonda enxerga a outra é o ruído do pH, que cai de 150 mV para cerca de 55 mV nos 10 min em que a sonda de
condutividade leu perto de zero. O indício não é conclusivo: o ruído também caiu às 16h30, às 22h40 e das 7h20
às 7h50, sem mudança na condutividade. O que faz o sistema trocar de patamar não foi identificado; a bomba, o
painel de LED e a posição das sondas são os candidatos, e nenhum deles foi anotado.</p>
<p>Essa hipótese não foi testada. O teste é simples: com a bomba em estado conhecido, retirar a sonda de
condutividade por 10 min e observar o pH e o ruído; depois, o inverso. Se a interferência se confirmar, a solução
usual é isolar as sondas (módulo isolador no sinal do pH) ou alimentar a sonda de condutividade só no instante
da leitura, alternando com o pH.</p>

<h2>7. Conclusões</h2>
<ul>
<li><b>O servidor funciona de forma contínua com os sete nós.</b> Nenhuma leitura perdida em 78.745 e
disponibilidade de 99,92% em 20 h.</li>
<li><b>A latência precisa ser medida de novo.</b> A aba do painel tem de ficar visível, sem bloqueio de tela,
durante todo o período.</li>
<li><b>As medidas da sala são coerentes com o uso do ambiente</b> e mostram um resultado prático: CO₂ acima de
1.000 ppm depois de duas horas e meia de sala ocupada e fechada.</li>
<li><b>A solução da horta passa a noite a {br(noite[TSOL].mean())} °C,</b> acima do recomendado para alface.</li>
<li><b>O pH e a condutividade não podem ser verificados contra os critérios de aceitação neste arranjo.</b> Falta
calibrar o pH com tampões e eliminar a interferência entre as sondas.</li>
<li><b>Para o teste de 24 h:</b> verificador em outro computador, registro da ocupação da sala e do estado da
bomba e do ar-condicionado no caderno, e nós nos projetos <code>ar</code> e <code>horta</code>.</li>
</ul>
<p class="sub">Dados: <code>dados/leituras-no*.csv</code> (exportação do painel) e
<code>../relatorio-ensaio-20h-2026-12-01.md</code> (<code>npm run relatorio</code>). Gráficos e números deste
documento: <code>gerar_relatorio.py</code>.</p>
</body></html>"""
(AQUI / "relatorio.html").write_text(html, encoding="utf-8")
print("patamar alto:", len(alto), "baixo:", len(baixo), "| correl:", round(correl, 2), "| sem CE:", sem_ce,
      "| CO2>1000:", co2_1000)
