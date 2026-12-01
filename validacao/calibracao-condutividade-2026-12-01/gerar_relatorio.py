"""Relatório da calibração do sensor de condutividade (nó teste/no13).

Lê os CSV das etapas (coletar.py), desenha os gráficos em figuras/ e escreve
relatorio.html. O PDF sai com:

    weasyprint relatorio.html relatorio-calibracao-condutividade-2026-12-01.pdf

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
FUSO = "America/Recife"
AZUL, LARANJA, VERDE = "#257de0", "#f47230", "#00b894"
TEXTO, TEXTO2, GRADE = "#191919", "#666666", "#e3e3e3"
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": "#bbbbbb",
    "axes.labelcolor": TEXTO2, "xtick.color": TEXTO2, "ytick.color": TEXTO2,
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
    "grid.color": GRADE, "grid.linewidth": 0.6, "axes.titlesize": 9.5,
    "axes.titleweight": "bold", "axes.titlecolor": TEXTO, "axes.titlelocation": "left",
    "figure.dpi": 200, "savefig.bbox": "tight", "axes.axisbelow": True,
})

# Referências do medidor portátil TDS&EC, informadas por quem fez a medida.
REF_AGUA, REF_SOLUCAO = 300.0, 1980.0


def br(x, casas=2):
    return f"{x:,.{casas}f}".replace(",", "§").replace(".", ",").replace("§", ".")


def curva(v):  # curva do fabricante do TDS Meter V1.0, em uS/cm a 25 °C
    return 133.42 * v**3 - 255.86 * v**2 + 857.39 * v


def etapa(nome):
    d = pd.read_csv(AQUI / f"etapa-{nome}.csv")
    d["t"] = pd.to_datetime(d.t_ms, unit="ms", utc=True).dt.tz_convert(FUSO)
    return d


def resumo(d, grandeza):
    v = d[d.grandeza == grandeza].valor
    return (v.mean(), v.std(), v.min(), v.max(), len(v)) if len(v) else (np.nan,) * 4 + (0,)


e1, e2, e3 = etapa("1-agua-mineral"), etapa("2-solucao-hidroponia"), etapa("3-verificacao-solucao")
m1, dp1, mn1, mx1, n1 = resumo(e1, "condutividade")
m2, dp2, mn2, mx2, n2 = resumo(e2, "condutividade")
m3, dp3, mn3, mx3, n3 = resumo(e3, "condutividade")
v2 = resumo(e2, "tensao")[0]
v3 = resumo(e3, "tensao")[0]
# A etapa 1 foi medida antes de o nó publicar a tensão: ela sai da curva do fabricante, ao contrário.
vs = np.linspace(0.1, 2.3, 22001)
v1 = vs[np.argmin(abs(curva(vs) - m1))]
t1, t2, t3 = (resumo(e, "temperatura")[0] for e in (e1, e2, e3))
u1, u2, u3 = (resumo(e, "umidade")[0] for e in (e1, e2, e3))

# Reta pelos dois pontos: medida = a x (curva do fabricante) + b
a = (REF_SOLUCAO - REF_AGUA) / (m2 - m1)
b = REF_AGUA - a * m1
A_SKETCH, B_SKETCH = round(a, 4), round(b, 2)
k = (m1 * REF_AGUA + m2 * REF_SOLUCAO) / (m1**2 + m2**2)  # só um fator, passando pela origem
maximo = A_SKETCH * curva(2.25) + B_SKETCH
minimo = A_SKETCH * curva(0.16) + B_SKETCH
sens = (3 * 133.42 * v2**2 - 2 * 255.86 * v2 + 857.39) * A_SKETCH / 1000  # uS/cm por mV, perto de 2 V

# ----------------------------------------------------------------- figura 1: as três coletas
fig, eixos = plt.subplots(1, 3, figsize=(7.4, 2.9), gridspec_kw={"wspace": 0.42})
for ax, d, ref, titulo in (
    (eixos[0], e1, REF_AGUA, "1. Água mineral\n(antes da calibração)"),
    (eixos[1], e2, REF_SOLUCAO, "2. Solução da hidroponia\n(antes da calibração)"),
    (eixos[2], e3, REF_SOLUCAO, "3. Solução da hidroponia\n(depois da calibração)"),
):
    c = d[d.grandeza == "condutividade"]
    ax.plot(c.t, c.valor, color=AZUL, lw=1.4, marker="o", ms=3, label="sensor")
    ax.axhline(ref, color=LARANJA, lw=1.4, label="medidor portátil")
    centro, meia = (c.valor.mean() + ref) / 2, max(abs(c.valor - ref).max() * 1.5, 30)
    ax.set_ylim(min(centro - meia, c.valor.min() - 10), max(centro + meia, c.valor.max() + 10))
    ax.set_title(titulo)
    ax.xaxis.set_major_locator(mdates.MinuteLocator(interval=1, tz=FUSO))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M", tz=FUSO))
eixos[0].set_ylabel("condutividade (µS/cm)")
eixos[0].legend(frameon=False, fontsize=7.5, loc="upper left")
fig.savefig(FIG / "f1-coletas.png")
plt.close(fig)

# ----------------------------------------------------------------- figura 2: a reta de calibração
fig, ax = plt.subplots(figsize=(7.4, 3.6))
x = np.linspace(0, 2200, 50)
ax.plot(x, x, color="#999999", lw=1.0, ls=(0, (4, 3)), label="sensor = medidor (sem correção)")
ax.plot(x, a * x + b, color=AZUL, lw=1.6, label=f"reta de calibração: {br(a, 4)} × sensor − {br(-b, 1)}")
ax.plot([m1, m2], [REF_AGUA, REF_SOLUCAO], "o", color=TEXTO, ms=6, zorder=3, label="pontos medidos")
ax.annotate(f"água mineral\nsensor {br(m1, 0)} · medidor {br(REF_AGUA, 0)}", (m1, REF_AGUA), xytext=(14, -6),
            textcoords="offset points", fontsize=8, color=TEXTO2, va="top")
ax.annotate(f"solução da hidroponia\nsensor {br(m2, 0)} · medidor {br(REF_SOLUCAO, 0)}", (m2, REF_SOLUCAO),
            xytext=(-12, 6), textcoords="offset points", fontsize=8, color=TEXTO2, ha="right")
ax.set_xlim(0, 2200); ax.set_ylim(0, 2400)
ax.set_xlabel("sensor pela curva do fabricante (µS/cm)"); ax.set_ylabel("medidor portátil (µS/cm)")
ax.set_title("Reta de calibração pelos dois pontos")
ax.legend(frameon=False, fontsize=8, loc="upper left")
fig.savefig(FIG / "f2-reta.png")
plt.close(fig)


# ----------------------------------------------------------------- figura 3: a diluição no reservatório
# leituras-no13.csv: exportação do servidor (/api/exportar.csv) feita às 15h25, depois do ensaio.
d13 = pd.read_csv(AQUI / "leituras-no13.csv")
d13["t"] = pd.to_datetime(d13.t_ms, unit="ms", utc=True).dt.tz_convert(FUSO).dt.round("10s")
w13 = d13.pivot_table(index="t", columns="grandeza", values="valor", aggfunc="first").sort_index()
w13 = w13[pd.Timestamp("2026-12-01 14:55", tz=FUSO):pd.Timestamp("2026-12-01 15:25", tz=FUSO)]
w13 = w13.reindex(pd.date_range(w13.index[0], w13.index[-1], freq="10s"))  # lacunas viram buracos na linha
copo = w13["2026-12-01 14:58":"2026-12-01 15:00:35"].condutividade.mean()
antes = w13["2026-12-01 15:14:25":"2026-12-01 15:15:30"].condutividade.mean()
depois = w13["2026-12-01 15:22":"2026-12-01 15:25"].condutividade.mean()
n_depois = int(w13["2026-12-01 15:22":"2026-12-01 15:25"].condutividade.count())


def volume(c_antes, c_agua, c_depois):  # litros no reservatório antes de entrar 1 L de água
    return (c_depois - c_agua) / (c_antes - c_depois)


vol_a, vol_b = volume(antes, REF_AGUA, depois), volume(REF_SOLUCAO, REF_AGUA, depois)

fig, eixos = plt.subplots(2, 1, figsize=(7.4, 4.6), sharex=True, gridspec_kw={"hspace": 0.32})
eixos[0].plot(w13.index, w13.tensao, color=AZUL, lw=1.2, marker="o", ms=2)
eixos[0].axhspan(2.25, 2.4, color=LARANJA, alpha=0.15, lw=0)
eixos[0].axhspan(0.1, 0.16, color=LARANJA, alpha=0.15, lw=0)
eixos[0].set_ylim(0.1, 2.4)
eixos[0].set_title("Tensão na saída do sensor (as faixas laranja ficam fora do que o nó converte)")
eixos[0].set_ylabel("V")
eixos[1].plot(w13.index, w13.condutividade, color=AZUL, lw=1.2, marker="o", ms=2)
eixos[1].set_title("Condutividade publicada, já com a reta de calibração"); eixos[1].set_ylabel("µS/cm")
for ax in eixos:
    for h, rotulo in (("15:00:40", "nó desligado"), ("15:04:10", "sonda no ar"), ("15:06:55", "sonda no reservatório")):
        ax.axvline(pd.Timestamp(f"2026-12-01 {h}", tz=FUSO), color="#999999", lw=0.8, ls=(0, (3, 3)))
for h, rotulo in (("15:00:40", "nó\ndesligado"), ("15:04:10", "sonda\nno ar"), ("15:06:55", "sonda no reservatório")):
    eixos[1].text(pd.Timestamp(f"2026-12-01 {h}", tz=FUSO), 60, " " + rotulo, fontsize=7.5, color=TEXTO2, va="bottom")
eixos[1].set_ylim(0, 2450)
eixos[1].xaxis.set_major_locator(mdates.MinuteLocator(interval=5, tz=FUSO))
eixos[1].xaxis.set_major_formatter(mdates.DateFormatter("%H:%M", tz=FUSO))
fig.savefig(FIG / "f3-diluicao.png")
plt.close(fig)


def erro(medido, ref):
    return f"{medido - ref:+.0f} µS/cm ({(medido - ref) / ref * 100:+.1f}%)".replace(".", ",")


html = f"""<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8">
<title>Calibração do sensor de condutividade</title>
<style>
@page {{ size: A4; margin: 18mm 17mm 18mm 17mm; @bottom-center {{ content: counter(page) " / " counter(pages); font-size: 8pt; color: #666; }} }}
body {{ font-family: "Carlito", "DejaVu Sans", sans-serif; font-size: 10.5pt; line-height: 1.42; color: #191919; }}
h1 {{ font-size: 19pt; margin: 0 0 2pt; }}
h2 {{ font-size: 13.5pt; margin: 18pt 0 5pt; border-bottom: 1px solid #ccc; padding-bottom: 2pt; break-after: avoid; }}
p {{ margin: 0 0 7pt; }}
.sub {{ color: #666; margin-bottom: 12pt; }}
table {{ border-collapse: collapse; width: 100%; font-size: 9pt; margin: 6pt 0 10pt; break-inside: avoid; }}
th, td {{ border-bottom: 1px solid #ddd; padding: 2.5pt 5pt; text-align: right; }}
th {{ border-bottom: 1.2px solid #888; font-weight: bold; }}
th:first-child, td:first-child {{ text-align: left; }}
table.txt td, table.txt th {{ text-align: left; vertical-align: top; }}
figure {{ margin: 8pt 0 10pt; break-inside: avoid; }}
figure img {{ width: 100%; }}
figcaption {{ font-size: 8.8pt; color: #555; margin-top: 2pt; }}
.fotos {{ display: flex; gap: 10pt; break-inside: avoid; }}
.fotos figure {{ flex: 1; margin: 6pt 0; }}
.resumo {{ background: #f3f6fb; border-left: 3px solid {AZUL}; padding: 7pt 10pt; margin: 8pt 0 10pt; }}
.resumo p:last-child, li:last-child {{ margin-bottom: 0; }}
ul, ol {{ margin: 0 0 7pt; padding-left: 16pt; }}
li {{ margin-bottom: 3pt; }}
code {{ font-family: "Liberation Mono", monospace; font-size: 9pt; }}
</style></head><body>

<h1>Calibração do sensor de condutividade</h1>
<div class="sub">Rede de telemetria do Espaço CRIA · nó <code>teste/no13</code> (TDS Meter V1.0 no ESP32)<br>
Ensaio de 01/12/2026, das 14h19 às 14h55, e acompanhamento até 15h25 · referência: medidor portátil TDS&amp;EC já calibrado</div>

<div class="resumo">
<p><b>Resumo.</b> O sensor foi comparado com o medidor portátil em dois líquidos. Na água mineral ele já lia certo ({br(m1, 0)} contra {br(REF_AGUA, 0)} µS/cm);
na solução da hidroponia lia <b>{br((REF_SOLUCAO - m2) / REF_SOLUCAO * 100, 1)}% abaixo</b> ({br(m2, 0)} contra {br(REF_SOLUCAO, 0)} µS/cm).</p>
<p>A reta <b>medida = {br(A_SKETCH, 4)} × leitura − {br(-B_SKETCH, 2)}</b> foi gravada no programa do nó. Depois dela, a mesma solução passou a ler <b>{br(m3, 0)} µS/cm</b>, {br(abs(m3 - REF_SOLUCAO) / REF_SOLUCAO * 100, 1)}% acima do medidor.</p>
<p>A reta tem só dois pontos, então acerta os dois por construção: a linearidade entre eles ainda não foi conferida, e o ponto da água não foi medido de novo depois da calibração.</p>
</div>

<h2>1. Montagem e método</h2>
<table class="txt">
<tr><th>Item</th><th>Como está no ensaio</th></tr>
<tr><td>Sensor</td><td>TDS Meter V1.0, só a sonda no líquido: <code>−</code> no GND, <code>+</code> no 3V3, <code>A</code> no GPIO 34 do ESP32</td></tr>
<tr><td>Programa</td><td><code>claudin-rob/aula-agua/codigo/06d_tds_esp32_telemetria_so_tds</code>, com a biblioteca CriaTelemetria</td></tr>
<tr><td>Cada leitura</td><td>30 amostras do ADC; descarta as 5 maiores e as 5 menores e tira a média. Uma leitura a cada 10 s</td></tr>
<tr><td>Conversão</td><td>Curva do fabricante: CE = 133,42·V³ − 255,86·V² + 857,39·V (µS/cm), supondo a água a 25 °C. Não há termômetro no nó</td></tr>
<tr><td>Referência</td><td>Medidor portátil TDS&amp;EC, já calibrado: {br(REF_AGUA, 0)} µS/cm na água mineral e {br(REF_SOLUCAO, 0)} µS/cm na solução do balde da hidroponia</td></tr>
<tr><td>Coleta</td><td>2 minutos por etapa (12 leituras), lidas do servidor da telemetria; a média de cada etapa é o valor usado</td></tr>
<tr><td>Temperatura da sala</td><td>DHT22 do nó <code>teste/no8</code>, lido junto com cada etapa</td></tr>
</table>

<div class="fotos">
<figure><img src="fotos/medidor-portatil-solucao.jpeg">
<figcaption>Foto 1. O medidor portátil na solução da hidroponia. O visor mostra 1984; o valor informado para o ensaio foi 1980 µS/cm.</figcaption></figure>
<figure><img src="fotos/montagem-sensor-painel.jpeg">
<figcaption>Foto 2. A sonda do TDS Meter na mesma solução, com o ESP32 no protoboard e o painel da telemetria ao fundo, antes da calibração (1806 µS/cm e 2,03 V no cartão do nó).</figcaption></figure>
</div>

<p>O plano inicial previa um padrão de condutividade e uma mistura meio a meio. O padrão disponível era de 14,13 µS/cm, abaixo do que o sensor lê (seção 5), e foi trocado pela solução da hidroponia medida com o medidor portátil. A etapa da mistura não foi feita.</p>

<h2>2. Medidas</h2>
<figure><img src="figuras/f1-coletas.png">
<figcaption>Figura 1. As 12 leituras de cada etapa (azul) e o valor do medidor portátil (laranja). As escalas verticais são diferentes em cada quadro.</figcaption></figure>

<table>
<tr><th>Etapa</th><th>Hora</th><th>Leituras</th><th>Média (µS/cm)</th><th>Desvio-padrão</th><th>Mín. a máx.</th><th>Tensão (V)</th><th>Medidor (µS/cm)</th><th>Diferença</th></tr>
<tr><td>1. Água mineral, antes</td><td>14h19</td><td>{n1}</td><td>{br(m1)}</td><td>{br(dp1)}</td><td>{br(mn1, 0)} a {br(mx1, 0)}</td><td>{br(v1, 3)}*</td><td>{br(REF_AGUA, 0)}</td><td>{erro(m1, REF_AGUA)}</td></tr>
<tr><td>2. Solução, antes</td><td>14h49</td><td>{n2}</td><td>{br(m2)}</td><td>{br(dp2)}</td><td>{br(mn2, 0)} a {br(mx2, 0)}</td><td>{br(v2, 3)}</td><td>{br(REF_SOLUCAO, 0)}</td><td>{erro(m2, REF_SOLUCAO)}</td></tr>
<tr><td>3. Solução, depois</td><td>14h52</td><td>{n3}</td><td>{br(m3)}</td><td>{br(dp3)}</td><td>{br(mn3, 0)} a {br(mx3, 0)}</td><td>{br(v3, 3)}</td><td>{br(REF_SOLUCAO, 0)}</td><td>{erro(m3, REF_SOLUCAO)}</td></tr>
</table>
<p>* Na etapa 1 o nó ainda não publicava a tensão; o valor foi calculado a partir da condutividade, pela curva do fabricante ao contrário.</p>

<table>
<tr><th>Ambiente (DHT22, <code>teste/no8</code>)</th><th>Etapa 1</th><th>Etapa 2</th><th>Etapa 3</th></tr>
<tr><td>Temperatura do ar (°C)</td><td>{br(t1, 1)}</td><td>{br(t2, 1)}</td><td>{br(t3, 1)}</td></tr>
<tr><td>Umidade do ar (%)</td><td>{br(u1, 1)}</td><td>{br(u2, 1)}</td><td>{br(u3, 1)}</td></tr>
</table>
<p>A temperatura é a do ar da sala, não a do líquido. Os líquidos estavam em copos na bancada, então deviam estar perto dela, mas isso não foi medido.</p>

<h2>3. Ajuste</h2>
<figure><img src="figuras/f2-reta.png">
<figcaption>Figura 2. Leitura do sensor contra o medidor portátil. A linha tracejada é a igualdade; a azul, a reta gravada no nó.</figcaption></figure>
<p>A biblioteca CriaTelemetria corrige cada sensor com uma reta: medida = inclinação × bruto + deslocamento. O bruto aqui é a condutividade pela curva do fabricante. Pelos dois pontos:</p>
<ul>
<li>inclinação = ({br(REF_SOLUCAO, 0)} − {br(REF_AGUA, 0)}) / ({br(m2)} − {br(m1)}) = <b>{br(a, 4)}</b></li>
<li>deslocamento = {br(REF_AGUA, 0)} − {br(a, 4)} × {br(m1)} = <b>{br(b, 2)} µS/cm</b></li>
</ul>
<p>Também foi considerada a correção por um fator só, sem deslocamento ({br(k, 3)}). Ela acerta a solução ({br(k * m2, 0)} µS/cm), mas piora a água mineral, que passaria de {br(m1, 0)} para {br(k * m1, 0)} µS/cm, {br((k * m1 - REF_AGUA) / REF_AGUA * 100, 0)}% acima do medidor. Por isso ficou a reta com deslocamento.</p>

<h2>4. O que mudou no programa</h2>
<table class="txt">
<tr><th>Parâmetro do sketch <code>06d</code></th><th>Antes</th><th>Depois</th></tr>
<tr><td><code>CAL_INCLINACAO</code> (inclinação da reta)</td><td>1,0</td><td>{br(A_SKETCH, 4)}</td></tr>
<tr><td><code>CAL_DESLOCAMENTO</code> (µS/cm)</td><td>0,0</td><td>{br(B_SKETCH, 2)}</td></tr>
</table>
<p>A curva do fabricante e a temperatura fixa de 25 °C não mudaram. A placa foi regravada às 14h52 e a etapa 3 mediu a mesma solução, sem mexer na sonda: {br(m3, 0)} µS/cm, contra {br(REF_SOLUCAO, 0)} do medidor.
O ppm publicado (<code>tds</code>) é a condutividade já calibrada vezes 0,5, e mudou junto.</p>
<p>A reta vale para este sensor e esta placa. Uma calibração feita depois pela USB, com o <code>calibrar.py</code>, fica gravada no nó e passa a valer no lugar dela.</p>

<h2>5. Limites e cuidados</h2>
<ul>
<li><b>Dois pontos não testam a reta.</b> Qualquer reta passa por dois pontos. Falta um terceiro líquido de valor conhecido entre 300 e 1980 µS/cm, por exemplo a mistura meio a meio medida também com o medidor portátil, e reler a água mineral com a reta aplicada.</li>
<li><b>Temperatura.</b> A condutividade muda cerca de 2% por grau, e o nó não mede a temperatura do líquido. A reta absorveu a diferença que havia a cerca de {br(t2, 1)} °C de sala; com a solução mais fria ou mais quente, o erro volta na proporção de 2% por grau. No reservatório, o sketch com DS18B20 (<code>06c</code>) corrige isso.</li>
<li><b>A água mineral variou durante a tarde.</b> O mesmo copo deu de 254 a 269 µS/cm às 13h45 e {br(m1, 0)} µS/cm às 14h19, sem calibração nenhuma. O ponto de baixo da reta tem essa incerteza, da ordem de 15%. Posição da sonda no copo, bolhas e temperatura são as causas prováveis.</li>
<li><b>Fim da escala.</b> A solução deu {br(v2, 2)} V na saída do módulo, e o programa aceita até 2,25 V, o que corresponde a cerca de {br(maximo, 0)} µS/cm com a reta. Acima disso o nó não publica a condutividade. Nessa região cada milivolt vale cerca de {br(sens, 1)} µS/cm, então o ruído pesa mais.</li>
<li><b>Começo da escala.</b> Abaixo de 0,16 V o ADC do ESP32 não lê; com a reta, isso dá cerca de {br(minimo, 0)} µS/cm. Foi o que impediu o uso do padrão de 14,13 µS/cm: com a sonda nele, a tensão ficou no piso de 0,142 V.</li>
<li><b>Referência.</b> O medidor portátil foi tomado como certo. O visor da foto 1 mostra 1984 e o valor usado foi 1980 µS/cm, diferença de 0,2%.</li>
</ul>

<h2>6. Depois do ensaio: a sonda no reservatório e a diluição</h2>
<p>Terminada a calibração, a sonda saiu do copo e foi para o reservatório da hidroponia. Pouco depois, 1 litro da mesma água mineral foi colocado no reservatório, porque o nível estava perto do limite da bomba. A sequência abaixo vem das leituras gravadas no servidor (<code>leituras-no13.csv</code>); o que foi feito na bancada em cada momento é o que foi informado, e os horários dos gestos são deduzidos das leituras.</p>
<figure><img src="figuras/f3-diluicao.png">
<figcaption>Figura 3. O nó de 14h55 a 15h25. Entre 15h00 e 15h04 ele ficou desligado; até 15h07 a tensão ficou no piso de 0,142 V, com a sonda no ar.</figcaption></figure>
<table class="txt">
<tr><th>Hora</th><th>O que as leituras mostram</th></tr>
<tr><td>até 15h00</td><td>Sonda no copo com a solução: {br(copo, 0)} µS/cm, estável</td></tr>
<tr><td>15h00 a 15h04</td><td>Nenhuma leitura: o nó ficou desligado e voltou com outro número de boot</td></tr>
<tr><td>15h04 a 15h07</td><td>Tensão no piso (0,142 V): sonda fora do líquido. Nada de condutividade publicado</td></tr>
<tr><td>15h07 a 15h13</td><td>Sonda no reservatório, leitura instável, de 130 a mais de 2.300 µS/cm, com trechos acima de 2,25 V (fim de escala, não publicados)</td></tr>
<tr><td>15h14 a 15h16</td><td>Primeiro trecho estável no reservatório: {br(antes, 0)} µS/cm</td></tr>
<tr><td>15h16 a 15h21</td><td>Queda em degraus até cerca de 1.710 µS/cm</td></tr>
<tr><td>15h22 a 15h25</td><td>Estável em <b>{br(depois, 0)} µS/cm</b> (média de {n_depois} leituras)</td></tr>
</table>
<p><b>Conta da mistura.</b> Para soluções diluídas como estas, a condutividade da mistura é, com boa aproximação, a média ponderada pelos volumes. Com V litros de solução e 1 litro de água:</p>
<p style="margin-left: 16pt">CE<sub>final</sub> = (V × CE<sub>solução</sub> + 1 × CE<sub>água</sub>) / (V + 1), ou seja, V = (CE<sub>final</sub> − CE<sub>água</sub>) / (CE<sub>solução</sub> − CE<sub>final</sub>)</p>
<table>
<tr><th>Condutividade da solução antes da água</th><th>CE da água</th><th>CE final</th><th>Volume calculado antes da água</th></tr>
<tr><td>{br(antes, 0)} µS/cm (sensor no reservatório, 15h14 a 15h16)</td><td>{br(REF_AGUA, 0)}</td><td>{br(depois, 0)}</td><td>{br(vol_a, 1)} L</td></tr>
<tr><td>{br(REF_SOLUCAO, 0)} µS/cm (medidor portátil, amostra no copo)</td><td>{br(REF_AGUA, 0)}</td><td>{br(depois, 0)}</td><td>{br(vol_b, 1)} L</td></tr>
</table>
<p>A queda observada é a que se espera de 1 litro de água em cerca de <b>5 a 6 litros</b> de solução. O volume real do reservatório não foi medido, então isto mostra que o sensor respondeu no sentido e na ordem de grandeza certos, mas não confere a exatidão da reta. Pontos em aberto:</p>
<ul>
<li>o valor da solução antes da água é incerto: o sensor deu {br(copo, 0)} µS/cm no copo e {br(antes, 0)} no reservatório, e não se sabe em que instante a água entrou;</li>
<li>a conta supõe a água bem misturada e a sonda parada; os degraus entre 15h16 e 15h21 sugerem que a mistura ainda estava acontecendo;</li>
<li>nos primeiros minutos no reservatório a leitura chegou ao fim da escala (acima de 2,25 V), o que não aconteceu no copo. Pode ser a sonda perto da parede, da bomba ou de outro sensor, e vale observar.</li>
</ul>
<p>Uma medida do reservatório com o medidor portátil, feita agora, daria o terceiro ponto que falta: compará-la com os {br(depois, 0)} µS/cm do sensor é a primeira conferência da reta fora dos pontos do ajuste.</p>

<h2>7. Conclusão</h2>
<p>Com a reta gravada, o nó <code>teste/no13</code> concorda com o medidor portátil dentro de {br(abs(m3 - REF_SOLUCAO) / REF_SOLUCAO * 100, 1)}% na solução da hidroponia, que é a faixa de trabalho da horta. Na água mineral, a reta leva a leitura da etapa 1 exatamente aos {br(REF_AGUA, 0)} µS/cm, mas isso é conta, não medida.
Para fechar a calibração faltam o terceiro ponto e a medida da temperatura do líquido.</p>
<p>Arquivos desta pasta: <code>etapa-*.csv</code> (leituras das etapas), <code>leituras-no13.csv</code> (exportação do servidor, seção 6), <code>coletar.py</code>, <code>gerar_relatorio.py</code>, <code>figuras/</code> e <code>fotos/</code>.</p>

</body></html>
"""
(AQUI / "relatorio.html").write_text(html, encoding="utf-8")
print(a, b, k, v1, v2, maximo, minimo, sens, m3, copo, antes, depois, n_depois, vol_a, vol_b)
