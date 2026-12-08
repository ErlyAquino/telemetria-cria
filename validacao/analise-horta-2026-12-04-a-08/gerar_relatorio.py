"""Análise dos dados da horta de 04 a 08/12/2026: por que as mudas não se desenvolveram.

Lê os CSV de dados/ (gravados por exportar_dados.py) e quatro fotos da câmera, desenha os
gráficos em figuras/ e escreve relatorio.html. O PDF sai com:

    weasyprint relatorio.html analise-horta-2026-12-04-a-08.pdf

Precisa de pandas, matplotlib e Pillow (por exemplo, o ambiente uv de claudin-rob/python-dados).
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
import numpy as np
import pandas as pd
from PIL import Image

AQUI = Path(__file__).parent
RAIZ = AQUI.parent.parent
FIG = AQUI / "figuras"
FIG.mkdir(exist_ok=True)

INICIO, FIM = pd.Timestamp("2026-12-04 00:00"), pd.Timestamp("2026-12-08 08:00")
AGUA = pd.Timestamp("2026-12-04 11:41")                 # 1 L de água na solução antiga
TROCA_A, TROCA_B = pd.Timestamp("2026-12-04 13:42"), pd.Timestamp("2026-12-04 13:57")
LUZ_A, LUZ_B = pd.Timestamp("2026-12-08 07:47"), pd.Timestamp("2026-12-08 07:57")
NOVA_A, NOVA_B = pd.Timestamp("2026-12-04 14:00"), pd.Timestamp("2026-12-08 07:46")   # solução nova, sem a luz
ESTAVEL_A = pd.Timestamp("2026-12-05 06:00")            # o pH já tinha parado de subir

# Faixas de referência (seção 9 do relatório).
PH_OTIMO, PH_ALERTA = (5.5, 6.0), 7.0
CE_FAIXA = (1000, 1800)                                  # µS/cm
T_SOL_CONTROLE, T_SOL_LIMITE = 26.0, 30.0
T_AR_DIA = 24.0
DLI_MINIMO, DLI_OTIMO = (6.5, 9.7), (12, 17)

AZUL, LARANJA = "#257de0", "#f47230"
TEXTO, TEXTO2, GRADE, FAIXA = "#191919", "#666666", "#e3e3e3", "#dcebd9"
plt.rcParams.update({
    "font.family": ["Carlito", "DejaVu Sans"], "font.size": 9, "text.color": TEXTO,
    "axes.edgecolor": GRADE, "axes.labelcolor": TEXTO2, "axes.grid": True,
    "grid.color": GRADE, "grid.linewidth": 0.6, "xtick.color": TEXTO2, "ytick.color": TEXTO2,
    "axes.spines.top": False, "axes.spines.right": False,
    "figure.dpi": 200, "savefig.bbox": "tight", "axes.axisbelow": True,
})


def br(x, casas=1):
    """Número no padrão brasileiro: ponto no milhar, vírgula decimal."""
    return f"{x:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".").replace("-", "−")


def dh(t):
    return f"{t:%d/%m}, {t:%Hh%M}"


# ------------------------------------------------------------------ dados
m = pd.read_csv(AQUI / "dados" / "medianas-1min.csv", parse_dates=["hora"])
m["serie"] = m.no + "/" + m.grandeza
w = m.pivot(index="hora", columns="serie", values="valor")
T, CE, V, PH = w["no11/temperatura"], w["no13/condutividade"], w["no12/tensao"], w["no12/ph"]
RUIDO, CO2 = w["no12/ruido"], w["no7/co2"]
sala = pd.read_csv(AQUI / "dados" / "sala-10min.csv", parse_dates=["hora"]).pivot(
    index="hora", columns="grandeza", values="valor")
brilho = pd.read_csv(AQUI / "dados" / "brilho-fotos.csv", parse_dates=["hora"]).set_index("hora").brilho


def m10(s, a=INICIO, b=FIM):
    return s.loc[a:b].resample("10min").median().dropna()


# Cobertura: minutos com pelo menos uma leitura, no período da solução nova.
minutos = int((NOVA_B - NOVA_A) / pd.Timedelta("1min")) + 1
cobertura = {s: w[s].loc[NOVA_A:NOVA_B].count() / minutos for s in
             ["no11/temperatura", "no12/ph", "no13/condutividade", "no7/co2"]}

# Temperatura da solução.
t_nova = T.loc[NOVA_A:NOVA_B]
t_min, t_med, t_max = t_nova.min(), t_nova.median(), t_nova.max()
t_acima_28, t_acima_26 = (t_nova > 28).mean(), (t_nova > T_SOL_CONTROLE).mean()
horas = T.loc["2026-12-01":"2026-12-07"]
com_ar = horas[(horas.index.day <= 4) & (horas.index.hour >= 9) & (horas.index.hour < 16)]
sem_ar = horas[(horas.index.day >= 5) & (horas.index.hour >= 9) & (horas.index.hour < 16)]
t_com_ar, t_sem_ar = com_ar.median(), sem_ar.median()
t_min_com_ar = m10(T, pd.Timestamp("2026-12-01"), pd.Timestamp("2026-12-04 23:59")).min()

# pH lido (medianas de 10 min: a leitura isolada oscila ±0,1 pH por ruído elétrico).
ph10 = m10(PH, NOVA_A, NOVA_B)
ph_est = PH.loc[ESTAVEL_A:NOVA_B].resample("1h").median()      # 1 h: o ruído de 10 min não entra na faixa
ph_min, ph_med, ph_max = ph_est.min(), ph_est.median(), ph_est.max()
ph_fim = ph10.iloc[-6:].median()
ph_15h = ph10.loc[NOVA_A + pd.Timedelta("15h"):].iloc[:6].median()
horas_ate_7 = (ph10[ph10 >= PH_ALERTA].index[0] - NOVA_A) / pd.Timedelta("1h")
ph_no_otimo = (ph10 <= PH_OTIMO[1]).mean()
v10 = m10(V, NOVA_A, NOVA_B)
ph_inicio = ph10.iloc[:3].median()
ph_antiga = m10(PH, pd.Timestamp("2026-12-03 15:30"), pd.Timestamp("2026-12-04 11:30"))

# Condutividade.
ce10 = m10(CE, NOVA_A, NOVA_B)
ce_30 = CE.loc[NOVA_A:NOVA_B].resample("30min").median()
ce_inicio = ce10.loc[:"2026-12-04 18:00"].median()
ce_min, ce_min_quando = ce_30.min(), ce_30.idxmin()
ce_fim = ce10.iloc[-6:].median()
queda = 1 - ce_min / ce_inicio
subida = ce_fim / ce_min - 1
horas_queda = (ce_min_quando - NOVA_A) / pd.Timedelta("1h")
horas_subida = (NOVA_B - ce_min_quando) / pd.Timedelta("1h")
ce_antiga = m10(CE, pd.Timestamp("2026-12-03 15:30"), pd.Timestamp("2026-12-04 11:30"))
ce_noite_antiga = CE.loc["2026-12-03 18:00":"2026-12-04 06:00"].resample("1h").median()
var_noite_antiga = ce_noite_antiga.max() / ce_noite_antiga.min() - 1
volume_evap = 1 - ce_min / ce_fim           # fração de água que teria de sair para a subida ser só evaporação

# Condutividade × temperatura, sem a tendência (média móvel de 24 h), no trecho de subida.
d = pd.DataFrame({"T": T, "CE": CE, "V": V}).loc[ce_min_quando:NOVA_B].resample("10min").median().dropna()
tend = d.rolling(144, center=True, min_periods=72).mean()
res = (d - tend).dropna()
ce_por_grau = np.polyfit(res["T"], res.CE / tend.CE.loc[res.index] * 100, 1)[0]
corr_ce_t = res["T"].corr(res.CE)

# pH × condutividade, hora a hora.
h = pd.DataFrame({"PH": PH, "CE": CE, "V": V}).loc[NOVA_A:NOVA_B].resample("1h").median().dropna()
h_queda, h_subida = h.loc[:ce_min_quando], h.loc[ce_min_quando:]
corr_subida = h_subida.PH.corr(h_subida.CE)

# pH de dia e de noite (claridade da sala), sem a tendência.
vd = (V.loc[ESTAVEL_A:"2026-12-07 23:59"].resample("10min").median())
vres = (vd - vd.rolling(144, center=True, min_periods=72).mean()).dropna()
de_dia = (vres.index.hour >= 6) & (vres.index.hour < 18)
dif_dia_noite_ph = -(vres[de_dia].median() - vres[~de_dia].median()) / 0.177     # 0,177 V por pH
b_fds = brilho.loc["2026-12-05":"2026-12-07"]                 # sala sem uso: só a claridade natural
claro = b_fds.groupby(b_fds.index.hour).median()
claro = claro[claro > 100]
claro_de, claro_ate = claro.index.min(), claro.index.max() + 1

# A luz de cultivo em 08/12 (caderno de validacao/interferencia-luz-ph-2026-12-08).
luz_antes = V.loc["2026-12-08 07:20":"2026-12-08 07:46"].median()
luz_durante = V.loc["2026-12-08 07:48":"2026-12-08 07:56"].median()

# Sala (no8): só até 04/12, 21h26.
sala_fim = sala.dropna().index.max()
ar, ur = sala.temperatura.dropna(), sala.umidade.dropna()
ur_dia = ur[(ur.index.hour >= 9) & (ur.index.hour < 16)].median()
ur_noite = ur[(ur.index.hour >= 20) | (ur.index.hour < 6)].median()
j = pd.DataFrame({"sol": T.resample("10min").median(), "ar": sala.temperatura}).dropna()
corr_ar_sol, dif_ar_sol = j.sol.corr(j.ar.shift(3)), (j.ar - j.sol).median()
ar_acima_24 = (ar > T_AR_DIA).mean()

# CO2.
co2 = CO2.loc[NOVA_A:NOVA_B]
co2_fds = CO2.loc["2026-12-05":"2026-12-07"]
co2_uteis = CO2.loc["2026-12-01":"2026-12-04"]

print(f"cobertura {cobertura}")
print(f"T sol: {t_min:.2f} {t_med:.2f} {t_max:.2f}  >28: {t_acima_28:.3f}  >26: {t_acima_26:.3f}  com ar {t_com_ar:.2f} "
      f"(mín {t_min_com_ar:.2f})  sem ar {t_sem_ar:.2f}")
print(f"pH: 15 h {ph_15h:.2f} início {ph_inicio:.2f}  7,0 em {horas_ate_7:.1f} h  estável {ph_min:.2f} {ph_med:.2f} {ph_max:.2f}  fim {ph_fim:.2f}  "
      f"tempo no ótimo {ph_no_otimo:.4f}  antiga {ph_antiga.min():.2f}-{ph_antiga.max():.2f}")
print(f"CE: início {ce_inicio:.0f}  mín {ce_min:.0f} em {ce_min_quando} ({horas_queda:.0f} h, -{queda:.3f})  fim {ce_fim:.0f} "
      f"({horas_subida:.0f} h, +{subida:.3f})  evap {volume_evap:.3f}  antiga {ce_antiga.min():.0f}-{ce_antiga.max():.0f}")
print(f"CE x T: {ce_por_grau:.2f} %/°C corr {corr_ce_t:.2f}   pH x CE na subida: corr {corr_subida:.3f}")
print(f"pH dia - noite: {dif_dia_noite_ph:+.3f}   claridade {claro_de}h-{claro_ate}h   luz: {luz_antes:.3f} -> {luz_durante:.3f} V")
print(f"sala até {sala_fim}: ar {ar.min():.1f} {ar.median():.1f} {ar.max():.1f} (>24: {ar_acima_24:.3f})  UR {ur.min():.1f} {ur.median():.1f} "
      f"{ur.max():.1f}  dia {ur_dia:.1f} noite {ur_noite:.1f}  corr ar-sol {corr_ar_sol:.2f} dif {dif_ar_sol:.2f}")
print(f"CO2: nova {co2.min():.0f} {co2.median():.0f} {co2.max():.0f}  05-07/12 máx {co2_fds.max():.0f}  01-04/12 máx {co2_uteis.max():.0f}")


# ---------------------------------------------------------------- figuras
def eixo_dos_dias(ax, a, b):
    ax.set_xlim(a, b)
    ax.xaxis.set_major_locator(mdates.DayLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%d/%m"))
    ax.xaxis.set_minor_locator(mdates.HourLocator(byhour=[6, 12, 18]))
    ax.grid(True, which="minor", axis="x", color=GRADE, lw=0.3)
    ax.set_xlabel("Dia (a marca fica na meia-noite)")


def virgula(eixo, casas):
    eixo.set_major_formatter(FuncFormatter(lambda x, _: br(x, casas)))


def titulo(ax, texto):
    ax.set_title(texto, loc="left", fontsize=9, color=TEXTO2, pad=3)


# Figura 1: as três grandezas da solução contra as faixas de referência.
fig, (a, b, c) = plt.subplots(3, 1, figsize=(7.4, 6.6), sharex=True)
for ax in (a, b, c):
    ax.axvspan(TROCA_A, TROCA_B, color=GRADE, lw=0)
    ax.axvline(AGUA, color=TEXTO2, lw=0.8, ls=":")
    ax.axvline(LUZ_A, color=TEXTO2, lw=0.8, ls=":")
s = m10(T)
a.axhspan(18, T_SOL_CONTROLE, color=FAIXA, lw=0)
a.axhline(T_SOL_LIMITE, color=LARANJA, lw=1, ls="--")
a.plot(s.index, s, color=AZUL, lw=1.6)
a.set_ylim(24.5, 31)
a.text(pd.Timestamp("2026-12-06 12:00"), T_SOL_LIMITE + 0.12, "limite: 30 °C", color=LARANJA, fontsize=8, ha="center", va="bottom")
a.text(FIM, 25.0, "até 26 °C: faixa usada com resfriamento ", color="#3d6b35", fontsize=8, ha="right", va="center")
a.text(AGUA, 30.4, "1 L de água ", color=TEXTO2, fontsize=8, ha="right")
a.text(TROCA_B, 30.4, " solução nova", color=TEXTO2, fontsize=8, ha="left")
a.text(LUZ_A, 30.4, "luz de cultivo ", color=TEXTO2, fontsize=8, ha="right")
titulo(a, "Temperatura da solução (°C)")
s = m10(PH)
b.axhspan(*PH_OTIMO, color=FAIXA, lw=0)
b.axhline(PH_ALERTA, color=LARANJA, lw=1, ls="--")
b.plot(s.index, s, color=AZUL, lw=1.6)
b.set_ylim(5.3, 8.1)
b.text(FIM, 5.75, "faixa ótima: 5,5 a 6,0 ", color="#3d6b35", fontsize=8, ha="right", va="center")
b.text(pd.Timestamp("2026-12-06 12:00"), PH_ALERTA - 0.06, "acima de 7,0: interfere nos nutrientes", color=LARANJA, fontsize=8, ha="center", va="top")
virgula(b.yaxis, 1)
titulo(b, "pH lido pelo sensor, sem calibração com tampões (mediana de 10 min)")
s = m10(CE)
c.axhspan(*CE_FAIXA, color=FAIXA, lw=0)
c.plot(s.index, s, color=AZUL, lw=1.6)
c.set_ylim(900, 2100)
virgula(c.yaxis, 0)
c.text(FIM, 1060, "faixa de referência: 1.000 a 1.800 µS/cm ", color="#3d6b35", fontsize=8, ha="right", va="center")
titulo(c, "Condutividade elétrica (µS/cm)")
eixo_dos_dias(c, INICIO, FIM)
fig.tight_layout(h_pad=0.8)
fig.savefig(FIG / "f1-solucao.png")
plt.close(fig)

# Figura 2: a solução acompanha a sala; o ar-condicionado é o que a esfria.
A2, B2 = pd.Timestamp("2026-12-01"), FIM
fig, ax = plt.subplots(figsize=(7.4, 2.9))
ax.axvspan(pd.Timestamp("2026-12-05"), pd.Timestamp("2026-12-07"), color=GRADE, alpha=0.5, lw=0)
ax.text(pd.Timestamp("2026-12-06"), 23.5, "sábado e domingo", color=TEXTO2, fontsize=8, ha="center")
s_ar = sala.temperatura.loc[A2:B2].resample("30min").median()
s_sol = m10(T, A2, B2).resample("30min").median()
ax.plot(s_ar.index, s_ar, color=LARANJA, lw=1.4, label="Ar da sala")
ax.plot(s_sol.index, s_sol, color=AZUL, lw=1.6, label="Solução")
ax.axhline(T_SOL_CONTROLE, color=TEXTO2, lw=0.8, ls="--")
ax.text(B2, T_SOL_CONTROLE - 0.15, "26 °C ", color=TEXTO2, fontsize=8, ha="right", va="top")
ax.text(pd.Timestamp("2026-12-06"), 30.5, "ar da sala: sem dados depois de 04/12, 21h26", color=TEXTO2, fontsize=8, ha="center")
ax.set_ylim(23.1, 31.2)
ax.legend(loc="lower left", frameon=False, ncol=2, fontsize=8)
titulo(ax, "Temperatura do ar da sala e da solução (°C, mediana de 30 min)")
eixo_dos_dias(ax, A2, B2)
fig.savefig(FIG / "f2-sala-e-solucao.png")
plt.close(fig)

# Figura 3: pH e condutividade andam em sentidos opostos.
fig, ax = plt.subplots(figsize=(5.4, 3.5))
ax.plot(h_queda.PH, h_queda.CE, color=LARANJA, lw=1.2, marker="o", ms=3, label=f"Primeiras {horas_queda:.0f} h: a condutividade cai")
ax.plot(h_subida.PH, h_subida.CE, color=AZUL, lw=1.2, marker="o", ms=3, label=f"{horas_subida:.0f} h seguintes: a condutividade sobe")
ax.annotate(f"{dh(h.index[0])}", (h.PH.iloc[0], h.CE.iloc[0]), xytext=(6, 4), textcoords="offset points", fontsize=8, color=TEXTO2)
ax.annotate(f"{dh(ce_min_quando)}", (h_subida.PH.iloc[0], h_subida.CE.iloc[0]), xytext=(-4, -12), textcoords="offset points",
            fontsize=8, color=TEXTO2, ha="right")
ax.annotate(f"{dh(h.index[-1])}", (h.PH.iloc[-1], h.CE.iloc[-1]), xytext=(7, -2), textcoords="offset points", fontsize=8,
            color=TEXTO2, ha="left")
virgula(ax.xaxis, 1)
virgula(ax.yaxis, 0)
ax.set_xlabel("pH lido (mediana de 1 h)")
ax.set_ylabel("Condutividade (µS/cm)")
ax.legend(loc="lower left", frameon=False, fontsize=8)
titulo(ax, "Cada ponto é uma hora da solução nova")
fig.savefig(FIG / "f3-ph-e-condutividade.png")
plt.close(fig)

# Fotos: quatro dias, perto do meio-dia, sem pessoas no quadro.
FOTOS = [("2026-11-28", "11-59-28"), ("2026-12-01", "11-59-33"), ("2026-12-04", "11-59-38"), ("2026-12-07", "11-57-48")]
for dia, hora in FOTOS:
    with Image.open(RAIZ / "servidor/imagens/teste/no10" / dia / f"{hora}.jpg") as im:
        im.resize((800, 600)).save(FIG / f"foto-{dia}.jpg", quality=82)

# ------------------------------------------------------------------- html
fotos_html = "".join(
    f'<div><img src="figuras/foto-{dia}.jpg" alt="Foto da bancada em {dia[8:]}/{dia[5:7]}"><span>{dia[8:]}/{dia[5:7]}, {hora[:2]}h{hora[3:5]}</span></div>'
    for dia, hora in FOTOS)

html = f"""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">
<title>Análise dos dados da horta, 04 a 08/12/2026</title><style>
@page {{ size: A4; margin: 18mm 17mm 18mm 17mm; @bottom-center {{ content: counter(page) " / " counter(pages); font-size: 8pt; color: #666; }} }}
body {{ font-family: "Carlito", "DejaVu Sans", sans-serif; font-size: 10.5pt; line-height: 1.42; color: #191919; }}
h1 {{ font-size: 18pt; margin: 0 0 2pt; }} h2 {{ font-size: 13pt; margin: 16pt 0 4pt; break-after: avoid; }}
h3 {{ font-size: 11pt; margin: 10pt 0 3pt; break-after: avoid; }}
p {{ margin: 0 0 7pt; text-align: justify; }} .sub {{ color: #666; margin: 0 0 10pt; text-align: left; }}
table {{ border-collapse: collapse; width: 100%; margin: 6pt 0 10pt; font-size: 9.5pt; break-inside: avoid; }}
th, td {{ border-bottom: 0.6pt solid #d0d0d0; padding: 3pt 5pt; text-align: left; vertical-align: top; }}
th {{ border-bottom: 1pt solid #191919; }} td.n, th.n {{ text-align: right; white-space: nowrap; }}
figure {{ margin: 8pt 0 10pt; break-inside: avoid; text-align: center; }} figure img {{ max-width: 100%; }}
figcaption {{ font-size: 9pt; color: #444; text-align: left; margin-top: 3pt; }}
code {{ font-family: "Liberation Mono", monospace; font-size: 9pt; }} td code {{ white-space: nowrap; }} li {{ margin-bottom: 3pt; }}
.fotos {{ display: flex; gap: 4pt; }} .fotos div {{ flex: 1; }} .fotos img {{ width: 100%; display: block; }}
.fotos span {{ font-size: 8.5pt; color: #444; }}
.ref {{ font-size: 9.5pt; }} .ref li {{ margin-bottom: 4pt; }}
</style></head><body>
<h1>Por que as mudas da horta não se desenvolveram</h1>
<p class="sub">Espaço CRIA, ETE Epitácio Pessoa · análise dos dados da telemetria de 04/12/2026 a 08/12/2026, 08h00 ·
nós do projeto <code>teste</code></p>

<h2>1. Resumo</h2>
<p>Os dados não mostram falta de nutrientes na solução. Mostram que as plantas ficaram o tempo todo em três condições
desfavoráveis à absorção: pH acima de 7, solução e ar perto de 29 °C e, pelo que as fotos indicam, pouca luz. Nenhuma
delas começou em 04/12: as fotos mostram que as mudas não cresceram desde a primeira foto da bancada, em 26/11, e
murcharam entre 05 e 07/12.</p>
<ul>
<li><b>Nutrientes havia.</b> A condutividade da solução nova ficou entre {br(ce_min, 0)} e {br(ce10.max(), 0)} µS/cm,
dentro da faixa de referência para alface (1.000 a 1.800 µS/cm).</li>
<li><b>O pH lido ficou fora da faixa quase todo o tempo.</b> A solução nova foi lida em {br(ph_inicio, 1)} na primeira
meia hora, passou de 7,0 em {br(horas_ate_7, 0)} horas e ficou entre {br(ph_min, 1)} e {br(ph_max, 1)} de 05/12 em diante. A faixa ótima é de 5,5 a
6,0, e pH acima de 7,0 interfere na disponibilidade de nutrientes. O sensor não foi calibrado com tampões e pode
errar alguns décimos; mesmo descontando 0,5, o valor continua acima da faixa.</li>
<li><b>A solução ficou quente.</b> Esteve acima de 28 °C em {br(100 * t_acima_28, 0)}% do tempo (de {br(t_min, 1)} a
{br(t_max, 1)} °C), sem passar do limite de 30 °C citado na literatura, mas sempre acima dos 26 °C usados nos cultivos
com resfriamento.</li>
<li><b>A luz não é medida, e é a suspeita mais forte.</b> A bancada fica dentro da sala. Mudas alongadas, claras e sem
crescimento, como as das fotos, são o sinal típico de luz insuficiente. A luz de cultivo só aparece nos dados em 08/12,
por dez minutos.</li>
<li><b>Também não são medidos</b> a circulação da solução nas calhas, o contato das raízes com ela, o nível do balde e
o oxigênio dissolvido. Qualquer um deles pode matar mudas em poucos dias e nenhum pode ser descartado com estes dados.</li>
</ul>
<p>Minha avaliação, com o que há: luz insuficiente e pH alto são as duas causas mais prováveis de as plantas não se
nutrirem, e o calor agravou. A telemetria confirma o pH (com a ressalva da calibração) e o calor; a luz e as raízes
precisam ser conferidas na bancada. A seção 8 lista o que medir antes de replantar.</p>

<h2>2. O que foi analisado</h2>
<table>
<tr><th>Nó</th><th>Sensor</th><th>Grandeza</th><th>Dados no período</th></tr>
<tr><td><code>teste/no11</code></td><td>DS18B20</td><td>temperatura da solução</td><td>{br(100 * cobertura["no11/temperatura"], 1)}% dos minutos</td></tr>
<tr><td><code>teste/no12</code></td><td>PH-4502C</td><td>pH, tensão da sonda e ruído</td><td>{br(100 * cobertura["no12/ph"], 1)}% dos minutos; sem calibração com tampões</td></tr>
<tr><td><code>teste/no13</code></td><td>TDS Meter</td><td>condutividade</td><td>{br(100 * cobertura["no13/condutividade"], 1)}% dos minutos; calibrado em 01/12 contra medidor portátil; sem compensação de temperatura</td></tr>
<tr><td><code>teste/no8</code></td><td>DHT22</td><td>temperatura e umidade do ar da sala</td><td><b>só até {dh(sala_fim + pd.Timedelta("6min"))}</b>; de 05 a 08/12 não há dado</td></tr>
<tr><td><code>teste/no7</code></td><td>MH-Z19C</td><td>CO₂ da sala</td><td>{br(100 * cobertura["no7/co2"], 1)}% dos minutos</td></tr>
<tr><td><code>teste/no10</code></td><td>ESP32-CAM</td><td>foto da bancada a cada 10 min</td><td>{len(brilho.loc[INICIO:FIM])} fotos</td></tr>
</table>
<p>O período de interesse começa às 14h00 de 04/12, depois da troca completa da solução (das 13h42 às 13h57), e vai
até as 07h46 de 08/12, um minuto antes de a luz de cultivo ser ligada: {br((NOVA_B - NOVA_A) / pd.Timedelta("1h"), 0)}
horas sem intervenção registrada. A manhã de 04/12, ainda com a solução antiga, entra nos gráficos para comparação.
Os números são medianas de 1 minuto das leituras gravadas no servidor; para o pH uso a mediana de 10 minutos, porque
a leitura isolada oscila cerca de 0,1 pH por ruído elétrico.</p>
<p>A umidade da sala, pedida na análise, só existe até a noite de 04/12: o nó <code>no8</code> parou de publicar às
21h26 e não voltou. Para a sala uso o que ele gravou de 24/11 a 04/12, que cobre dias com a mesma rotina.</p>

<h2>3. O que as fotos mostram</h2>
<figure><div class="fotos">{fotos_html}</div>
<figcaption>Figura 1. A bancada perto do meio-dia em quatro dias. A câmera foi reposicionada entre as fotos, então o
enquadramento muda.</figcaption></figure>
<ul>
<li><b>26 a 28/11:</b> mudas pequenas e compactas nos furos das quatro calhas.</li>
<li><b>30/11 a 04/12:</b> as mudas não ganham folhas nem área. Ficam mais altas e finas, com folhas claras.</li>
<li><b>05 a 07/12:</b> várias tombam e encolhem; em 07/12 a maior parte está murcha.</li>
</ul>
<p>Duas conclusões saem só das fotos. Primeiro, o problema é anterior à solução nova: nos nove dias antes da
troca as plantas já não tinham crescido. Segundo, o que quer que as tenha impedido de se nutrir agiu desde o início,
e não como um acidente num dia.</p>

<h2>4. As condições medidas, contra as faixas de referência</h2>
<figure><img src="figuras/f1-solucao.png" alt="Temperatura, pH e condutividade da solução de 04 a 08/12">
<figcaption>Figura 2. A solução de 04/12 a 08/12. A faixa cinza estreita é a troca da solução; as linhas pontilhadas,
a adição de 1 L de água (04/12, 11h41) e a luz de cultivo (08/12, 07h47). As faixas verdes são as de referência
(seção 9).</figcaption></figure>
<table>
<tr><th>Grandeza</th><th>Medido com a solução nova</th><th>Referência para alface</th><th>Situação</th></tr>
<tr><td>Condutividade</td><td>{br(ce_min, 0)} a {br(ce10.max(), 0)} µS/cm</td><td>1.000 µS/cm para mudas e cerca de 1.500 na
receita de produção [1]; 1.600 a 1.800 em regiões quentes, ou 1.000 com muito calor e luz [3]</td><td>Dentro da faixa</td></tr>
<tr><td>pH (lido, sem calibração)</td><td>{br(ph_min, 1)} a {br(ph_max, 1)} de 05/12 em diante; {br(ph_inicio, 1)} na
primeira meia hora</td><td>5,5 a 6,0; pH acima de 7,0 interfere na disponibilidade de nutrientes [1]</td><td><b>Fora da faixa</b>, com
a ressalva da calibração</td></tr>
<tr><td>Temperatura da solução</td><td>{br(t_min, 1)} a {br(t_max, 1)} °C (mediana {br(t_med, 1)})</td><td>Não passar de
30 °C [2]; com resfriamento a 26 °C a alface cresceu mais [3]</td><td><b>Alta</b>: abaixo do limite, acima de 26 °C em
{br(100 * t_acima_26, 0)}% do tempo</td></tr>
<tr><td>Temperatura do ar (24/11 a 04/12)</td><td>{br(ar.min(), 1)} a {br(ar.max(), 1)} °C (mediana {br(ar.median(), 1)})</td>
<td>Até 24 °C de dia e 18 °C à noite [1]; máxima tolerável em torno de 30 °C [2]</td><td><b>Alta</b>: acima de 24 °C em
{br(100 * ar_acima_24, 0)}% do tempo</td></tr>
<tr><td>Umidade do ar (24/11 a 04/12)</td><td>{br(ur.min(), 0)} a {br(ur.max(), 0)}% (mediana {br(ur.median(), 0)}%)</td>
<td>Sem faixa nas referências consultadas para a fase de cultivo</td><td>Sem indício de problema</td></tr>
<tr><td>CO₂ da sala</td><td>{br(co2.min(), 0)} a {br(co2.max(), 0)} ppm (mediana {br(co2.median(), 0)})</td><td>O ar livre
tem cerca de 420 ppm</td><td>Não limita</td></tr>
<tr><td>Luz</td><td><b>não medida</b></td><td>Mínimo de 6,5 a 9,7 mol/m² por dia; ótimo de 12 a 17 [1]</td><td>Ver seção 6</td></tr>
</table>

<h3>Condutividade</h3>
<p>A solução nova entrou com cerca de 1.640 µS/cm e se firmou em {br(ce_inicio, 0)} µS/cm na primeira tarde. Não faltou
adubo na água. A solução antiga estava mais concentrada: de {br(ce_antiga.min(), 0)} a {br(ce_antiga.max(), 0)} µS/cm
no dia anterior à troca, acima do que se recomenda para mudas e para clima quente [3], mas longe de um valor que mate
plantas por salinidade.</p>

<h3>pH</h3>
<p>É o único valor da solução fora da faixa. A solução nova foi lida em {br(ph_inicio, 1)} na primeira meia
hora, subiu sem parar e cruzou 7,0 depois de {br(horas_ate_7, 0)} horas. De 05/12 às 06h até 08/12 ficou entre
{br(ph_min, 2)} e {br(ph_max, 2)}. Não esteve na faixa ótima em nenhum momento. A solução antiga tinha o mesmo
problema: de {br(ph_antiga.min(), 2)} a {br(ph_antiga.max(), 2)} no dia anterior à troca, e 7,7 no ensaio de 30/11 a
01/12.</p>
<p>Um pH que sobe {br(ph_15h - ph_inicio, 1)} em quinze horas, sem planta consumindo nada, sugere água de preparo
alcalina e nenhuma correção com ácido: a referência [1] descreve esse quadro para água de abastecimento com pH acima
de 7 e manda acidificar. É sabido que, com pH acima de 7, ferro, manganês e fósforo ficam pouco disponíveis mesmo
estando na solução. É a explicação mais direta, entre as
grandezas medidas, para plantas que "não se nutrem" numa solução com adubo.</p>
<p><b>Ressalva.</b> O nó converte a tensão da sonda em pH por uma reta genérica, corrigida em +0,3 a partir de medidas
de conferência, e nunca foi calibrado com tampões. O valor absoluto tem incerteza de alguns décimos. Se o erro fosse de
0,5 para mais, o pH real estaria entre {br(ph_min - 0.5, 1)} e {br(ph_max - 0.5, 1)}, ainda acima da faixa. Uma leitura
com o medidor manual resolve a dúvida em um minuto.</p>

<h3>Temperatura da solução</h3>
<p>A solução ficou entre {br(t_min, 1)} e {br(t_max, 1)} °C, acima de 28 °C em {br(100 * t_acima_28, 0)}% do tempo. Não
passou dos 30 °C que a literatura brasileira dá como limite [2], mas ficou sempre acima dos 26 °C que um estudo em
clima tropical usou como teto, com ganho de crescimento [3]. Esse estudo mediu 6,2 mg/L de oxigênio dissolvido na
solução sem resfriamento, contra 9,3 mg/L na resfriada, e cita morte de raízes como efeito de temperatura alta. Aqui
o oxigênio não é medido.</p>

<h2>5. Como as grandezas se relacionam</h2>
<h3>5.1 A solução acompanha a sala, e só o ar-condicionado a esfria</h3>
<figure><img src="figuras/f2-sala-e-solucao.png" alt="Temperatura do ar da sala e da solução de 01 a 08/12">
<figcaption>Figura 3. De 01 a 04/12 a solução esfria todo dia entre 9h e 16h. De 05 a 07/12 isso não acontece.</figcaption></figure>
<p>Nos dias 01 a 04/12 a solução caiu para cerca de {br(t_com_ar, 0)} °C entre 9h e 16h (mínima de {br(t_min_com_ar, 1)} °C)
e voltou a 28,5 °C à noite. A queda vem junto com a da umidade do ar, de {br(ur_noite, 0)}% à noite para {br(ur_dia, 0)}%
de dia, e com picos de CO₂ de até {br(co2_uteis.max(), 0)} ppm: é a sala em uso, com o ar-condicionado ligado. Em 05, 06
e 07/12 não há queda: a solução passou o dia a {br(t_sem_ar, 1)} °C, e o CO₂ não passou de {br(co2_fds.max(), 0)} ppm.
Tudo indica sala fechada, e a solução ficou {br(t_sem_ar - t_com_ar, 1)} °C mais quente durante o dia do que nos dias de aula.</p>
<p>No período em que os dois sensores funcionaram, o ar esteve em mediana {br(dif_ar_sol, 1)} °C acima da solução, e a
solução seguiu o ar com cerca de meia hora de atraso (correlação de {br(corr_ar_sol, 2)}). O balde não tem inércia
térmica nem isolamento que o protejam: a temperatura das raízes é a da sala.</p>

<h3>5.2 Condutividade e pH andam em sentidos opostos</h3>
<figure><img src="figuras/f3-ph-e-condutividade.png" alt="Condutividade contra pH, hora a hora, na solução nova" style="width: 72%">
<figcaption>Figura 4. Primeiro o pH sobe e a condutividade cai; depois o pH desce devagar e a condutividade volta.</figcaption></figure>
<p>Esta é a relação mais marcada dos dados, e não tem explicação fechada. Nas primeiras {br(horas_queda, 0)} horas a
condutividade caiu {br(100 * queda, 0)}%, de {br(ce_inicio, 0)} para {br(ce_min, 0)} µS/cm, enquanto o pH subia. Nas
{br(horas_subida, 0)} horas seguintes ela subiu {br(100 * subida, 0)}%, até {br(ce_fim, 0)} µS/cm, enquanto o pH descia
de {br(ph_max, 2)} para {br(ph_fim, 2)}. Nessa segunda fase as duas séries andam juntas, hora a hora (correlação de
{br(corr_subida, 2)}).</p>
<p>O que dá para afirmar:</p>
<ul>
<li><b>Não é consumo das plantas.</b> Algumas mudas murchas não tiram nem devolvem um quinto dos sais de um balde em
um dia.</li>
<li><b>Não é efeito da temperatura na leitura.</b> O nó não compensa a temperatura, mas a variação diária da solução
foi de 1 a 1,5 °C, e a condutividade respondeu com {br(ce_por_grau, 1)}% por grau: cerca de 1% de oscilação.</li>
<li><b>A subida não parece ser só evaporação.</b> Para concentrar a solução em {br(100 * subida, 0)}% seria preciso
perder {br(100 * volume_evap, 0)}% da água em dois dias e meio. Com a solução antiga, das 18h de 03/12 às 06h de 04/12, a
condutividade variou {br(100 * var_noite_antiga, 1)}% em doze horas.</li>
</ul>
<p>Hipóteses, todas minhas e sem verificação: sais precipitando quando o pH passou de 7 (o que tira nutrientes da
solução, em especial fósforo, cálcio e ferro); solução mal misturada num balde sem circulação; ou alguma deriva da
sonda de condutividade depois da troca. A condutividade voltou quase exatamente ao valor da primeira tarde
({br(ce_fim, 0)} contra {br(ce_inicio, 0)} µS/cm), o que sugere um transitório que se desfez. As próximas leituras
separam os casos: se a condutividade parar perto de 1.600 µS/cm, era transitório; se continuar subindo, é perda de
água.</p>

<h3>5.3 A luz e a leitura do pH</h3>
<p>Em 08/12, com a luz de cultivo acesa das 07h47 às 07h57, a tensão da sonda de pH subiu de {br(luz_antes, 2)} para
{br(luz_durante, 2)} V, e o pH lido caiu 1,2. É um erro de medida, não uma mudança da solução, e está registrado em
<code>validacao/interferencia-luz-ph-2026-12-08</code>. A claridade natural da sala não faz o mesmo: entre o dia e a
noite, o pH lido difere em menos de 0,01.</p>
<p>Isso dá uma informação indireta sobre a luz. De 04/12 às 14h até 08/12 às 07h47 não há nenhum outro degrau desse
tipo na tensão da sonda. Se a lâmpada sempre provoca o degrau, ela ficou apagada nesses quatro dias. A coordenação
pode confirmar.</p>

<h3>5.4 Umidade e CO₂</h3>
<p>A umidade do ar ficou em {br(ur_noite, 0)}% à noite e {br(ur_dia, 0)}% nas horas de ar-condicionado, entre 24/11 e
04/12. Não é uma umidade que explique a morte das plantas. O ar mais seco e quente do dia aumenta a perda de água
pelas folhas, o que só vira problema se as raízes não alcançam a solução. O CO₂ ficou entre {br(co2.min(), 0)} e
{br(co2.max(), 0)} ppm, igual ou acima do ar livre, e não limita a planta.</p>

<h2>6. A luz: não medida, e a suspeita mais forte</h2>
<p>A rede não tem sensor de luz na bancada. O que se sabe:</p>
<ul>
<li>A bancada fica dentro da sala de aula. No fim de semana, com a sala sem uso, a câmera registra
claridade das {claro_de}h às {claro_ate}h: é luz natural que entra na sala, não sol direto.</li>
<li>A alface precisa de um mínimo de 6,5 a 9,7 mol de luz por metro quadrado por dia, e de 12 a 17 para crescer bem;
mudas pedem de 200 a 300 µmol/m²/s, e é a luz forte que as mantém compactas [1].</li>
<li>Uma sala iluminada para leitura tem algumas centenas de lux. Pela conversão usual para luz branca, isso dá menos
de 10 µmol/m²/s, ou menos de 0,5 mol/m² em doze horas: mais de dez vezes abaixo do mínimo. Esta conta é uma
estimativa minha, não uma medida da sala.</li>
<li>As fotos mostram o que a referência [1] descreve para pouca luz: mudas que esticam em vez de abrir folhas.</li>
</ul>
<p>Sem luz suficiente a planta não faz fotossíntese nem transpira o bastante para puxar água e nutrientes pelas
raízes, qualquer que seja a qualidade da solução. Isso explica plantas que não crescem por mais de dez dias com
adubo disponível.</p>
<p style="text-align: left">A confirmação é simples: um BH1750 na altura das mudas. O sketch
<code>08c_bh1750_esp32_telemetria</code> já existe no repositório das aulas.</p>

<h2>7. Avaliação de cada causa possível</h2>
<table>
<tr><th>Causa</th><th>O que os dados dizem</th><th>Avaliação</th></tr>
<tr><td>Falta de adubo na solução</td><td>Condutividade de {br(ce_min, 0)} a {br(ce10.max(), 0)} µS/cm</td><td>Descartada</td></tr>
<tr><td>Excesso de sais</td><td>Solução nova na faixa; a antiga chegou perto de 2.000 µS/cm</td><td>Improvável como causa da
morte; a antiga estava forte para mudas no calor</td></tr>
<tr><td>pH alto, que bloqueia nutrientes</td><td>pH lido de {br(ph_min, 1)} a {br(ph_max, 1)}; nas duas soluções</td>
<td><b>Provável.</b> Falta confirmar com medidor manual</td></tr>
<tr><td>Luz insuficiente</td><td>Não medida; mudas alongadas e sem crescimento desde 26/11; lâmpada sem sinal de uso
entre 04 e 08/12</td><td><b>Provável, e a que melhor explica mais de dez dias sem crescimento</b></td></tr>
<tr><td>Calor na solução e no ar</td><td>Solução a {br(t_med, 1)} °C de mediana; ar a {br(ar.median(), 1)} °C</td>
<td><b>Agravante.</b> Dentro do tolerável isoladamente, pior no fim de semana sem ar-condicionado</td></tr>
<tr><td>Raízes sem contato com a solução, ou bomba parada</td><td>Não medido. A referência [1] diz que mudas secam rápido
no NFT se a raiz não toca a solução</td><td><b>Não dá para descartar.</b> O murchamento de 05 a 07/12, com a sala
fechada e quente, é compatível</td></tr>
<tr><td>Falta de oxigênio ou doença de raiz</td><td>Não medido; solução acima de 28 °C favorece</td><td>Possível</td></tr>
<tr><td>Umidade do ar ou CO₂</td><td>Umidade de {br(ur_dia, 0)} a {br(ur_noite, 0)}%; CO₂ de {br(co2.min(), 0)} ppm para cima</td><td>Sem
indício</td></tr>
</table>

<h2>8. O que medir e mudar antes de replantar</h2>
<ol>
<li><b>Medir o pH e a condutividade com os medidores manuais</b>, agora, na solução que está no balde, com a luz de
cultivo apagada. Comparar com o painel. Isso confirma ou derruba a leitura de pH 7,4.</li>
<li><b>Corrigir o pH para 5,5 a 6,0</b> com ácido próprio para hidroponia, depois de dissolver o adubo, e conferir de
novo no dia seguinte: a água daqui puxa o pH para cima em poucas horas.</li>
<li><b>Dar luz.</b> Ligar a luz de cultivo por 12 a 16 horas por dia, com temporizador, perto das plantas. Medir com
um BH1750 na altura das mudas.</li>
<li><b>Resolver a interferência da lâmpada no pH</b> antes de confiar no painel com a luz acesa (roteiro no caderno
de 08/12).</li>
<li><b>Olhar as raízes e a calha:</b> se a solução circula, se chega a todos os furos e se a raiz de cada muda toca
a lâmina de água. Anotar o horário da bomba.</li>
<li><b>Conferir o nível do balde</b> e marcar uma régua nele. Com o nível anotado, a subida da condutividade deixa de
ser dúvida.</li>
<li><b>Baixar a temperatura da solução:</b> balde claro, tampado e fora do sol; se possível, sala ventilada no fim de
semana. O alvo é ficar abaixo de 26 °C.</li>
<li><b>Calibrar o pH com tampões</b> e religar o <code>no8</code>, que está parado desde 04/12.</li>
<li><b>Começar com solução mais fraca</b>, perto de 1.000 µS/cm, enquanto as mudas forem pequenas [1][3].</li>
</ol>

<h2>9. Limitações</h2>
<ul>
<li><b>Sem luz, vazão, nível nem oxigênio.</b> As duas causas que mais matam mudas em NFT, falta de luz e raiz seca,
não são medidas. A análise só as alcança pelas fotos.</li>
<li><b>pH sem calibração.</b> Vale a tendência; o valor absoluto tem incerteza de alguns décimos.</li>
<li><b>Condutividade sem compensação de temperatura</b> e calibrada em dois pontos a cerca de 27,5 °C. A 29 °C lê
perto de 1% a 3% acima do valor a 25 °C.</li>
<li><b>Sala sem dados de 05 a 08/12.</b> A umidade e a temperatura do ar desses dias são inferidas da rotina
anterior e da temperatura da solução.</li>
<li><b>Fotos de baixa resolução</b>, com a câmera reposicionada entre os dias. O estado das plantas foi avaliado a
olho, não medido.</li>
<li><b>Sem registro do manejo:</b> data do transplante, variedade, receita das soluções, horário da bomba e uso da
lâmpada não estão anotados. Com eles a análise fica mais firme.</li>
<li><b>As faixas de referência</b> vêm de cultivo comercial em estufa. Servem de guia, não de limite exato para esta
bancada.</li>
</ul>

<h2>10. Referências</h2>
<ol class="ref">
<li>SHARMA, A.; LEONBERGER, K.; GAUTHIER, N.; YING, Q. <i>Hydroponic Lettuce Production in Controlled Environments</i>.
University of Kentucky, Center for Crop Diversification, CCD-CP-63. Faixas de pH, condutividade, temperatura do ar
e luz; cuidado com a raiz no transplante.</li>
<li>ANTONIO, I. C.; ARAÚJO, J. A. C. de. Perfil horizontal da temperatura diurna em cultivo de alface, no sistema de
hidroponia NFT, em Jaboticabal (SP). <i>Científica</i>, Jaboticabal, v. 32, n. 1, p. 30-34, 2004. Cita Bliska Junior
e Honório (1996) para o limite de 30 °C na solução e Sganzerla (1990) para a máxima do ar em torno de 30 °C.</li>
<li>COMETTI, N. N.; BREMENKAMP, D. M.; GALON, K.; HELL, L. R.; ZANOTELLI, M. F. Resfriamento e concentração da solução
nutritiva em cultivo hidropônico da alface. <i>Horticultura Brasileira</i>, v. 31, n. 2, 2013. Resfriamento a 26 °C,
oxigênio dissolvido e condutividade em clima quente.</li>
</ol>
<p class="sub" style="margin-top: 10pt">Dados e programas: <code>validacao/analise-horta-2026-12-04-a-08/</code>
(<code>exportar_dados.py</code>, <code>gerar_relatorio.py</code>, <code>dados/</code>).</p>
</body></html>
"""
(AQUI / "relatorio.html").write_text(html)
print("relatorio.html gravado")
