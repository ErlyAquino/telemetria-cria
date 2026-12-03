"""Caderno de laboratório dos ensaios de 03/12/2026 (pH e condutividade no mesmo balde).

Roda a análise (analise.py), que desenha as figuras, e escreve caderno.html com
os números dela. O PDF sai com:

    weasyprint caderno.html caderno-laboratorio-ph-2026-12-03.pdf

Precisa de pandas e matplotlib (por exemplo, o ambiente uv de
claudin-rob/python-dados, na máquina do servidor).
"""
from pathlib import Path

import analise as A
import parte2

AQUI = Path(__file__).parent


def br(x, casas=2):
    return f"{x:.{casas}f}".replace(".", ",")


def mil(n):
    return f"{int(round(n)):,}".replace(",", ".")


def hm(t):
    return f"{t:%Hh%M}"


def minuto(texto):
    """Hora de uma manobra, arredondada para o minuto (12:55:50 vira 12h56)."""
    return hm(A.hora(texto).round("min"))


def hms(t):
    return f"{t:%Hh%Mmin%S}"


def entre(a, b):
    return A.ph[A.hora(a):A.hora(b)]


c = A.cond
S, P, F, K = A.salto, A.patamares, A.filtro, A.cond_no13
copo_inicio = entre("12:55:50", "12:56:05").iloc[0]
copo_fim = entre("13:08:00", "13:09:55").median()
queda = c["juntas"]["ph"] - entre("13:11:08", "13:11:20").iloc[0]
depois_da_troca = entre("13:11:08", "13:11:20").iloc[0]
sozinho = [c[k]["ph"] for k in ("solta", "presa", "desligada", "religada", "saida")]
volta_primeira = entre("13:42:35", "13:42:50").iloc[0]
volta_1min = entre("13:43:30", "13:44:00").median()
saida_antes = entre("14:05:25", "14:05:45").iloc[-1]
saida_depois = entre("14:05:46", "14:06:00").iloc[0]
inicio_dos_dados = A.no12.index[0]
assert A.REINICIOS == {"no12": 0, "no13": 0}, A.REINICIOS
ruido_sozinho = [c[k]["ruido"] for k in ("solta", "religada", "saida")]
curtos = [c[k]["n"] for k in ("juntas", "solta", "presa", "desligada", "saida")]
erro_balde = (7.4 - max(sozinho), 7.4 - min(sozinho))
erro_copo = 7.0 - copo_fim
transicao = {f"{t:%H:%M}": v for t, v in A.transicoes.items()}

# Quadro das condições
linhas_cond = ""
for chave, x in c.items():
    ruido = br(x["ruido"], 3) if x["ruido"] is not None else "–"
    linhas_cond += (
        f"<tr><td>{x['manobra']}</td><td>{x['nome']}</td><td>{x['sonda']}</td><td>{x['bomba']}</td>"
        f"<td>{x['inicio']:%H:%M:%S} a {x['fim']:%H:%M:%S}</td><td>{mil(x['n'])}</td>"
        f"<td>{br(x['ph'])}</td><td>{br(x['ph_min'])} a {br(x['ph_max'])}</td>"
        f"<td>{br(x['esp'], 0)}</td><td>{br(x['esp_q1'], 0)} a {br(x['esp_q3'], 0)}</td><td>{ruido}</td></tr>\n"
    )

manobras = "".join(f"<li><b>{n}</b> ({minuto(q)}): {texto}.</li>" for n, q, texto in A.MANOBRAS)

html = f"""<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8">
<title>Caderno de laboratório: pH e condutividade no mesmo balde</title>
<style>
@page {{ size: A4; margin: 18mm 17mm 18mm 17mm; @bottom-center {{ content: counter(page) " / " counter(pages); font-size: 8pt; color: #666; }} }}
body {{ font-family: "Carlito", "DejaVu Sans", sans-serif; font-size: 10.5pt; line-height: 1.42; color: #191919; }}
h1 {{ font-size: 19pt; margin: 0 0 2pt; }}
h2 {{ font-size: 13.5pt; margin: 18pt 0 5pt; border-bottom: 1px solid #ccc; padding-bottom: 2pt; break-after: avoid; }}
h3 {{ font-size: 11pt; margin: 12pt 0 3pt; break-after: avoid; }}
p {{ margin: 0 0 7pt; }}
.sub {{ color: #666; margin-bottom: 12pt; }}
table {{ border-collapse: collapse; width: 100%; font-size: 9pt; margin: 6pt 0 10pt; break-inside: avoid; }}
th, td {{ border-bottom: 1px solid #ddd; padding: 2.5pt 5pt; text-align: right; vertical-align: top; }}
th {{ border-bottom: 1.2px solid #888; font-weight: bold; vertical-align: bottom; }}
th:first-child, td:first-child {{ text-align: left; }}
table.txt td, table.txt th {{ text-align: left; }}
table.cond {{ font-size: 8.6pt; }}
table.cond td:nth-child(-n+4), table.cond th:nth-child(-n+4) {{ text-align: left; }}
table.cond td:nth-child(5), table.cond td:nth-child(8), table.cond td:nth-child(10) {{ white-space: nowrap; }}
table.cond th, table.cond td {{ padding-left: 3pt; padding-right: 3pt; }}
figure {{ margin: 8pt 0 10pt; break-inside: avoid; }}
figure img {{ width: 100%; }}
figcaption {{ font-size: 8.8pt; color: #555; margin-top: 2pt; }}
.resumo {{ background: #f3f6fb; border-left: 3px solid {A.AZUL}; padding: 7pt 10pt; margin: 8pt 0 10pt; }}
.resumo p:last-child, li:last-child {{ margin-bottom: 0; }}
ul, ol {{ margin: 0 0 7pt; padding-left: 16pt; }}
li {{ margin-bottom: 3pt; }}
code {{ font-family: "Liberation Mono", monospace; font-size: 8.8pt; }}
.entrada {{ border-left: 3px solid #bbb; padding: 1pt 0 1pt 10pt; margin: 10pt 0 12pt; break-inside: avoid; }}
.entrada h3 {{ margin-top: 0; }}
.entrada .hora {{ display: inline-block; background: #191919; color: #fff; font-size: 9pt; font-weight: bold; padding: 0 5pt; border-radius: 2pt; margin-right: 5pt; }}
.entrada p {{ margin-bottom: 4pt; }}
.entrada b.rot {{ color: #555; font-weight: bold; }}
ul.junto {{ break-inside: avoid; }}
h1.parte {{ break-before: page; margin-top: 0; }}
pre {{ font-family: "Liberation Mono", monospace; font-size: 7.6pt; line-height: 1.3; background: #f6f6f6; border: 1px solid #ddd; padding: 6pt 8pt; margin: 4pt 0 9pt; white-space: pre-wrap; }}
.formula {{ margin: 4pt 0 8pt 14pt; font-style: italic; }}
table.quebra {{ break-inside: auto; }}
table.quebra tr {{ break-inside: avoid; }}
.sim {{ font-weight: bold; color: #1a7f37; }}
.nao {{ font-weight: bold; color: #a3261b; }}
.aberta {{ font-weight: bold; color: #7a5a00; }}
</style></head><body>

<h1>Caderno de laboratório: sonda de pH e sonda de condutividade no mesmo balde</h1>
<div class="sub">Rede de telemetria do Espaço CRIA · ETE Epitácio Pessoa · nós <code>teste/no12</code> (pH) e <code>teste/no13</code> (condutividade)<br>
Parte 1, o diagnóstico: ensaios de 03/12/2026, das {minuto('12:55:50')} às {hm(A.FIM)} · leituras do servidor desde 0h do mesmo dia</div>

<div class="resumo">
<p><b>Resumo.</b> O nó de pH marcava cerca de {br(c['antes']['ph'], 1)} na solução da horta, e o medidor manual marcava 7,4. Oito manobras, feitas em pouco mais de uma hora, separaram as causas:</p>
<ul>
<li><b>O deslocamento vem da sonda de condutividade.</b> O efeito apareceu nas quatro vezes em que as duas sondas se juntaram ou se separaram no balde, sempre na leitura seguinte. Sozinha no balde, a sonda de pH leu entre {br(min(sozinho))} e {br(max(sozinho))}. Com a de condutividade junto, leu {br(c['juntas']['ph'])} às 13h10 e subiu de {br(c['volta']['ph_inicio'], 1)} para {br(c['volta']['ph_fim'], 1)} entre 13h43 e 14h05.</li>
<li><b>O filtro de redução de ruído não desloca a leitura.</b> Na manhã, a média da estimativa foi {br(F['filtrado'])} e a das leituras, {br(F['bruto'])}.</li>
<li><b>A calibração erra para baixo.</b> Sozinha, a sonda leu {br(erro_copo, 1)} pH abaixo do medidor manual num copo de água mineral e de {br(erro_balde[0])} a {br(erro_balde[1])} abaixo no balde.</li>
<li><b>O ruído não vem da sonda de condutividade, e a origem dele não foi identificada.</b> No balde a mediana do espalhamento ficou acima de 100 mV com ou sem a sonda de condutividade ({br(c['religada']['esp'], 0)} mV sem, {br(c['volta']['esp'], 0)} mV com), com a sonda de pH solta ou presa e com a bomba ligada ou desligada. No copo foi de {br(c['copo']['esp'], 0)} mV.</li>
<li><b>Causa provável do deslocamento:</b> o programa em uso no nó de condutividade (<code>06d</code>, de 01/12) deixa o sensor ligado o tempo todo. O outro programa do projeto para esse sensor (<code>06c</code>) o liga só durante a medida, justamente porque o sensor ligado atrapalha a sonda de pH (Seção 7).</li>
</ul>
<p>Até aqui nada foi alterado nos programas dos nós nem no servidor, e a sonda de condutividade ficou fora do balde. A correção, feita na tarde do mesmo dia, está na <b>Parte 2</b>: com o sensor de condutividade ligado só durante a medida, as duas sondas voltaram a conviver no balde.</p>
</div>

<h2>1. Motivo dos ensaios</h2>
<p>Na manhã de 03/12 o painel mostrava pH entre {br(c['antes']['ph_min'], 1)} e {br(c['antes']['ph_max'], 1)} para a solução da horta. O medidor manual, na mesma solução, marcava 7,4. As suspeitas iniciais eram a calibração do nó e o filtro de redução de ruído posto no servidor em 02/12.</p>

<h2>2. Material e condições</h2>
<table class="txt quebra">
<tr><th style="width:27%">Item</th><th>Descrição</th></tr>
<tr><td>Nó de pH (<code>teste/no12</code>)</td><td>Sonda de pH com a placa PH-4502C, lida pelo conversor interno do ESP32 (pino 34) por um divisor de 1 kΩ e 2 kΩ. Sem calibração gravada: o programa usa a reta da folha de dados somada a 0,3 pH.</td></tr>
<tr><td>Nó de condutividade (<code>teste/no13</code>)</td><td>Sensor TDS Meter V1.0 lido por outro ESP32, com o programa <code>06d</code>. Publica a tensão medida e a condutividade calculada. Pelo programa, o sensor fica alimentado o tempo todo pelo pino de 3,3 V; a montagem não foi conferida.</td></tr>
<tr><td>Temperatura</td><td>Nó <code>teste/no11</code> (DS18B20): {br(K['temp_ensaios'], 1)} °C durante os ensaios.</td></tr>
<tr><td>Medidor manual de pH</td><td>Referência dos ensaios. A calibração dele não foi conferida neste dia.</td></tr>
<tr><td>Líquidos</td><td>Solução do balde da horta, com bomba e queda de água; um copo de água mineral, parado.</td></tr>
<tr><td>Leitura do pH</td><td>A cada 10 s o nó mede a tensão 30 vezes, uma a cada 5 ms, descarta as 5 mais altas e as 5 mais baixas e publica a média das 20 restantes.</td></tr>
<tr><td>Espalhamento</td><td>Distância, em mV na saída da placa, entre a maior e a menor das 20 amostras usadas em cada leitura. É a medida de ruído usada neste caderno.</td></tr>
<tr><td>Horas</td><td>Tiradas das leituras gravadas no servidor. As manobras não foram anotadas na hora: valem a primeira leitura depois de cada uma. A hora da manobra 4 é aproximada e as das manobras 5 e 6 foram inferidas das leituras. As das manobras 7 e 8 são as do salto na tensão do nó da condutividade.</td></tr>
</table>

<h2>3. O que as leituras já mostravam antes dos ensaios</h2>
<figure><img src="figuras/f1-o-dia.png" alt="pH, espalhamento e tensão da sonda de condutividade ao longo do dia">
<figcaption>Figura 1. Leituras de 0h às {hm(A.FIM)} de 03/12. As duas sondas ficaram no mesmo balde até 12h56. Nenhum dos dois nós reiniciou no período.</figcaption></figure>

<div class="entrada">
<h3><span class="hora">1h30 a 5h</span>Leituras calmas em dois patamares</h3>
<p><b class="rot">Observado.</b> Das {mil(P['n'])} leituras do período, {P['calmas']} tiveram espalhamento abaixo de 60 mV. Elas caem em dois valores: {P['baixo']} entre 7,10 e 7,35 (mediana {br(P['baixo_med'])}) e {P['alto']} entre 7,80 e 8,05 (mediana {br(P['alto_med'])}). Nenhuma ficou entre 7,35 e 7,80. As {P['agitadas']} leituras com espalhamento de 100 mV ou mais ficam no meio, com mediana {br(P['agitadas_med'])} (Figura 2).</p>
<p><b class="rot">Leitura.</b> A distância entre os patamares, {br(P['alto_med'] - P['baixo_med'])} pH, equivale a {br(P['distancia_mv'], 0)} mV na saída da placa, próxima do espalhamento do resto do dia ({br(c['antes']['esp'], 0)} mV). A tensão parece alternar entre dois níveis: quando alterna dentro de uma leitura, aparece como espalhamento; quando alterna devagar, cada leitura cai inteira em um nível. No resto da manhã, só {P['calmas_resto_do_dia']} de {mil(P['n_resto_do_dia'])} leituras foi calma. A origem dos dois níveis não foi identificada.</p>
</div>
<figure><img src="figuras/f3-patamares-da-madrugada.png" alt="Histograma das leituras calmas e agitadas da madrugada">
<figcaption>Figura 2. As leituras calmas da madrugada ficam em 7,2 ou em 7,9; as agitadas, entre os dois.</figcaption></figure>

<div class="entrada">
<h3><span class="hora">5h45min30</span>Salto das duas medidas, sem manobra registrada</h3>
<p><b class="rot">Observado.</b> A tensão lida pelo nó da condutividade caiu de {br(S['vc_antes'])} para {br(S['vc_depois'])} V de uma leitura para a seguinte. Na leitura seguinte do pH, a tensão da placa caiu de {br(S['vph_antes'])} para {br(S['vph_depois'])} V, e o pH lido passou de {br(S['ph_antes'], 1)} para {br(S['ph_depois'], 1)} (Figura 3). A temperatura ficou em {br(S['temp_antes'], 1)} °C antes e depois. O pH lido continuou subindo e chegou a {br(S['ph_9h'], 1)} às 9h.</p>
<p><b class="rot">Leitura.</b> Uma mudança de {br(S['ph_depois'] - S['ph_antes'], 1)} pH em dez segundos, sem nada ser adicionado à solução, não é química. As duas medidas mudaram juntas, o que aponta para ligação elétrica entre as sondas. O que mudou na sonda de condutividade nessa hora não é conhecido.</p>
</div>
<figure><img src="figuras/f2-salto-5h45.png" alt="pH e tensão da sonda de condutividade em torno de 5h45">
<figcaption>Figura 3. O salto das 5h45, leitura a leitura.</figcaption></figure>

<div class="entrada">
<h3><span class="hora">6h a 12h54</span>O filtro acompanha as leituras</h3>
<p><b class="rot">Observado.</b> Em {mil(F['n'])} leituras, a média das leituras do nó foi {br(F['bruto'], 3)} e a da estimativa do filtro, {br(F['filtrado'], 3)}: diferença de {br(abs(F['diferenca']), 3)} pH.</p>
<p><b class="rot">Leitura.</b> O valor perto de 9 já está na tensão que o nó mede. O filtro não é a causa do deslocamento.</p>
</div>

<h2>4. Ensaios</h2>
<figure><img src="figuras/f4-ensaios.png" alt="pH, espalhamento e tensão da sonda de condutividade durante os ensaios">
<figcaption>Figura 4. Os ensaios, leitura a leitura. As linhas verticais são as manobras 1 a 8, descritas abaixo. Os triângulos são leituras de transição fora da escala, com o valor ao lado.</figcaption></figure>
<ul class="junto">{manobras}</ul>

<div class="entrada">
<h3><span class="hora">12h56</span>Manobra 1: sonda de pH sozinha num copo de água mineral</h3>
<p><b class="rot">Feito.</b> A sonda de pH saiu do balde e foi para um copo de água mineral, parado. A sonda de condutividade ficou no balde.</p>
<p><b class="rot">Observado.</b> A primeira leitura no copo foi {br(copo_inicio)}. A leitura desceu devagar e estava em {br(copo_fim)} entre 13h08 e 13h10, ainda sem estabilizar. O espalhamento caiu de {br(c['antes']['esp'], 0)} para {br(c['copo']['esp'], 0)} mV, e o ruído de uma leitura, de {br(c['antes']['ruido'], 3)} para {br(c['copo']['ruido'], 3)} pH. O medidor manual, no mesmo copo, marcou 7,0 (leitura informada entre 13h02 e 13h07).</p>
<p><b class="rot">Observado no outro nó.</b> Quando a sonda de pH saiu do balde, a condutividade lida subiu de {mil(K['antes'])} para {mil(K['pico'])} µS/cm e voltou a {mil(K['fim'])} em 14 minutos.</p>
<p><b class="rot">Leitura.</b> Sozinha, a sonda lê {br(erro_copo, 1)} pH abaixo do medidor manual. No balde ela lia {br(c['antes']['ph'] - 7.4, 1)} acima. Uma reta de calibração errada não dá erros de sinais opostos em dois líquidos de pH tão próximo, então o deslocamento do balde não é da calibração. O copo não separa as causas do ruído: nele a sonda estava parada e também longe da sonda de condutividade e da bomba.</p>
</div>

<div class="entrada">
<h3><span class="hora">13h10</span>Manobra 2: sonda de pH de volta ao balde, com a de condutividade</h3>
<p><b class="rot">Feito.</b> A sonda de pH voltou ao balde. A sonda de condutividade ainda estava lá.</p>
<p><b class="rot">Observado.</b> Depois de uma leitura de transição ({br(transicao.get('13:10', float('nan')), 1)}), o nó leu {br(c['juntas']['ph'])} (de {br(c['juntas']['ph_min'])} a {br(c['juntas']['ph_max'])}, em {c['juntas']['n']} leituras), com espalhamento de {br(c['juntas']['esp'], 0)} mV.</p>
<p><b class="rot">Leitura.</b> O deslocamento voltou assim que as duas sondas ficaram de novo no mesmo líquido.</p>
</div>

<div class="entrada">
<h3><span class="hora">13h11</span>Manobra 3: sonda de condutividade sai do balde</h3>
<p><b class="rot">Feito.</b> A sonda de condutividade foi levada para o copo de água mineral. A sonda de pH ficou sozinha no balde, solta, com a bomba ligada.</p>
<p><b class="rot">Observado.</b> Na leitura seguinte o pH foi {br(depois_da_troca)}: queda de {br(queda, 1)} pH em dez segundos. Nos minutos seguintes a mediana foi {br(c['solta']['ph'])} ({c['solta']['n']} leituras). O espalhamento não caiu: mediana de {br(c['solta']['esp'], 0)} mV, contra {br(c['juntas']['esp'], 0)} mV com as duas sondas, e ficou mais irregular (metade das leituras entre {br(c['solta']['esp_q1'], 0)} e {br(c['solta']['esp_q3'], 0)} mV; antes, entre {br(c['antes']['esp_q1'], 0)} e {br(c['antes']['esp_q3'], 0)}). No copo, o nó da condutividade passou a ler cerca de {br(K['copo'], 0)} µS/cm.</p>
<p><b class="rot">Leitura.</b> Este é o ensaio decisivo para o deslocamento: ele some quando a sonda de condutividade sai e volta quando ela entra (manobra 2). Para o ruído, o resultado é o contrário do esperado: ele continua no balde sem a sonda de condutividade.</p>
</div>

<div class="entrada">
<h3><span class="hora">cerca de 13h15</span>Manobra 4: sonda de pH presa, longe da queda de água</h3>
<p><b class="rot">Feito.</b> A sonda de pH ficava solta, perto da parede do balde, e balançava com a queda de água. Foi presa, parada, longe da queda.</p>
<p><b class="rot">Observado.</b> Espalhamento com mediana de {br(c['presa']['esp'], 0)} mV em {c['presa']['n']} leituras, contra {br(c['solta']['esp'], 0)} mV com a sonda solta. O pH lido ficou em {br(c['presa']['ph'])}.</p>
<p><b class="rot">Leitura.</b> O movimento da sonda responde por uma parte pequena do ruído, não pela maior parte. O trecho é curto (menos de dois minutos).</p>
</div>

<div class="entrada">
<h3><span class="hora">13h17</span>Manobra 5: bomba desligada</h3>
<p><b class="rot">Feito.</b> A bomba do balde foi desligada, com a sonda de pH presa.</p>
<p><b class="rot">Observado.</b> No momento da manobra o nó deu uma leitura de pH {br(transicao.get('13:17', float('nan')), 1)} e levou cerca de um minuto para voltar a 7. Com a bomba desligada, o espalhamento subiu para {br(c['desligada']['esp'], 0)} mV de mediana ({c['desligada']['n']} leituras), e o pH lido ficou em {br(c['desligada']['ph'])}, variando de {br(c['desligada']['ph_min'])} a {br(c['desligada']['ph_max'])}.</p>
<p><b class="rot">Leitura.</b> A bomba em funcionamento não é a origem do ruído: sem ela o ruído aumentou. A leitura absurda no momento de desligar mostra que a bomba está acoplada eletricamente à medida.</p>
</div>

<div class="entrada">
<h3><span class="hora">13h21</span>Manobra 6: bomba ligada de novo</h3>
<p><b class="rot">Feito.</b> A bomba foi religada. A sonda de pH ficou sozinha no balde, presa, por 20 minutos, sem outra manobra.</p>
<p><b class="rot">Observado.</b> Outra leitura de transição (pH {br(transicao.get('13:21', float('nan')), 1)}) e volta a 7 em cerca de um minuto. Até 13h42, pH lido de {br(c['religada']['ph'])} (de {br(c['religada']['ph_min'])} a {br(c['religada']['ph_max'])}, em {c['religada']['n']} leituras) e espalhamento de {br(c['religada']['esp'], 0)} mV de mediana, com metade das leituras entre {br(c['religada']['esp_q1'], 0)} e {br(c['religada']['esp_q3'], 0)} mV. A estimativa do filtro ao fim do trecho era {br(F['antes_da_volta'].filtrado)} ± {br(2 * F['antes_da_volta'].incerteza)}.</p>
<p><b class="rot">Leitura.</b> O pH lido voltou à faixa esperada para este sensor sem calibração. O ruído continua alto. Este trecho, mais longo, é a referência para a manobra 7.</p>
</div>

<div class="entrada">
<h3><span class="hora">13h42</span>Manobra 7: sonda de condutividade de volta ao balde</h3>
<p><b class="rot">Feito.</b> A sonda de condutividade saiu do copo e voltou ao balde. A sonda de pH continuou presa e a bomba, ligada. Nada mais foi mexido por 23 minutos. O objetivo era verificar se a sonda de condutividade aumenta o ruído do pH.</p>
<p><b class="rot">Observado no pH.</b> A tensão do nó da condutividade subiu às 13h42min30. Na leitura seguinte o pH foi {br(volta_primeira, 1)}; um minuto depois, {br(volta_1min, 1)}; ao fim do trecho, {br(c['volta']['ph_fim'], 1)}, com máximo de {br(c['volta']['ph_max'], 1)} ({c['volta']['n']} leituras).</p>
<p><b class="rot">Observado no ruído.</b> O espalhamento teve mediana de {br(c['volta']['esp'], 0)} mV, com metade das leituras entre {br(c['volta']['esp_q1'], 0)} e {br(c['volta']['esp_q3'], 0)} mV; antes da manobra, {br(c['religada']['esp'], 0)} mV. O ruído de uma leitura foi de {br(c['volta']['ruido'], 2)} pH, contra {br(c['religada']['ruido'], 2)} antes.</p>
<p><b class="rot">Observado no outro nó.</b> A condutividade lida foi de {mil(K['volta_inicio'])} µS/cm no início do trecho e de {mil(K['volta_fim'])} no fim. Antes da manobra 1 era de {mil(K['antes'])}.</p>
<p><b class="rot">Leitura.</b> O deslocamento se repetiu, e maior que o da manhã: passou de 3 pH. O pH lido subiu por cerca de 15 minutos e ficou perto de 10,5. O espalhamento dentro de cada leitura não aumentou; ficou mais regular. O ruído de uma leitura ficou dentro da faixa medida sem a sonda de condutividade nas manobras 3, 6 e 8 (de {br(min(ruido_sozinho), 2)} a {br(max(ruido_sozinho), 2)} pH). A sonda de condutividade desloca o pH; não há sinal de que aumente o ruído.</p>
</div>

<div class="entrada">
<h3><span class="hora">14h06</span>Manobra 8: sonda de condutividade sai do balde de novo</h3>
<p><b class="rot">Feito.</b> A sonda de condutividade voltou para o copo de água mineral.</p>
<p><b class="rot">Observado.</b> A tensão do nó da condutividade caiu às 14h05min40. O pH lido foi {br(saida_antes, 1)} na última leitura com as duas sondas e {br(saida_depois, 1)} na seguinte. Até {hm(A.FIM)}, pH lido de {br(c['saida']['ph'])} e espalhamento de {br(c['saida']['esp'], 0)} mV de mediana ({c['saida']['n']} leituras).</p>
<p><b class="rot">Leitura.</b> Quarta repetição do mesmo efeito: o deslocamento some em uma leitura quando a sonda de condutividade sai.</p>
</div>

<h2>5. Quadro das condições</h2>
<table class="cond">
<tr><th>Manobra</th><th>Onde</th><th>Sonda de pH</th><th>Bomba</th><th>Trecho medido</th><th>Leituras</th><th>pH (mediana)</th><th>pH (mín. a máx.)</th><th>Espalhamento (mV)</th><th>Metade central (mV)</th><th>Ruído (pH)</th></tr>
{linhas_cond}</table>
<p>Cada trecho começa depois da manobra indicada e exclui as leituras de transição. O ruído é o de uma leitura: o desvio-padrão calculado pelas diferenças entre leituras seguidas; não foi calculado para trechos com menos de 12 leituras. No trecho da manobra 7 o pH lido subiu de {br(c['volta']['ph_inicio'], 1)} no primeiro minuto para {br(c['volta']['ph_fim'], 1)} no último. Medidor manual: 7,4 no balde e 7,0 no copo.</p>

<h2>6. Hipóteses e resultado</h2>
<table class="txt">
<tr><th style="width:34%">Hipótese</th><th style="width:16%">Resultado</th><th>Evidência</th></tr>
<tr><td>O filtro de redução de ruído desloca o valor</td><td><span class="nao">Descartada</span></td><td>Média da estimativa e das leituras diferem em {br(abs(F['diferenca']), 3)} pH na manhã. O filtro roda no servidor, sobre números já publicados; a tensão que o nó publica já vem deslocada. Ele marcou {F['degraus_ensaios']} degraus durante os ensaios e seguiu cada patamar.</td></tr>
<tr><td>A calibração explica a leitura perto de 9</td><td><span class="nao">Descartada</span></td><td>Sozinha, a sonda lê abaixo do medidor manual ({br(erro_copo, 1)} no copo; {br(erro_balde[0])} a {br(erro_balde[1])} no balde). O erro do balde com as duas sondas era de {br(c['antes']['ph'] - 7.4, 1)} para cima.</td></tr>
<tr><td>A sonda de condutividade no mesmo balde desloca o pH</td><td><span class="sim">Confirmada</span></td><td>Quatro repetições, sempre na leitura seguinte: manobra 2 (sobe para {br(c['juntas']['ph'])}), manobra 3 (cai para {br(depois_da_troca)}), manobra 7 (de {br(c['religada']['ph'])} para {br(volta_primeira, 1)} e depois {br(c['volta']['ph_fim'], 1)}) e manobra 8 (de {br(saida_antes, 1)} para {br(saida_depois, 1)}). Salto simultâneo das duas medidas às 5h45.</td></tr>
<tr><td>O ruído vem da sonda de condutividade</td><td><span class="nao">Descartada</span></td><td>Manobra 7, com 20 minutos em cada condição: espalhamento de {br(c['religada']['esp'], 0)} mV sem ela e {br(c['volta']['esp'], 0)} mV com ela. Ruído de uma leitura de {br(c['volta']['ruido'], 2)} pH com ela e de {br(min(ruido_sozinho), 2)} a {br(max(ruido_sozinho), 2)} sem ela (manobras 3, 6 e 8). Nas manobras 3 e 8 o espalhamento não caiu quando ela saiu.</td></tr>
<tr><td>O ruído vem do movimento da sonda de pH na queda de água</td><td><span class="nao">Parte pequena</span></td><td>Manobra 4: de {br(c['solta']['esp'], 0)} para {br(c['presa']['esp'], 0)} mV com a sonda presa; no copo, {br(c['copo']['esp'], 0)} mV.</td></tr>
<tr><td>O ruído vem da bomba em funcionamento</td><td><span class="nao">Descartada</span></td><td>Manobra 5: com a bomba desligada o espalhamento subiu para {br(c['desligada']['esp'], 0)} mV.</td></tr>
<tr><td>O ruído vem do conversor do ESP32 e da placa da sonda (relatório de 02/12)</td><td><span class="nao">Descartada como origem principal</span></td><td>Com o mesmo nó e a mesma fonte, o espalhamento foi de {br(c['copo']['esp'], 0)} mV no copo e de {br(c['antes']['esp'], 0)} mV no balde.</td></tr>
<tr><td>Origem do ruído no balde</td><td><span class="aberta">Em aberto</span></td><td>Depende das condições elétricas do balde. Faltam os ensaios da Seção 9.</td></tr>
</table>

<h2>7. Conclusões</h2>
<ol>
<li><b>As duas sondas não podem medir ao mesmo tempo na mesma solução, da forma como estão ligadas.</b> Com a sonda de condutividade no balde, o pH lido fica de {br(c['juntas']['ph'] - max(sozinho), 1)} a {br(c['volta']['ph_fim'] - min(sozinho), 1)} acima do que o mesmo sensor lê sozinho.</li>
<li><b>O deslocamento varia.</b> Com as duas sondas no balde, o nó leu entre 7,2 e 7,9 na madrugada, entre 8,5 e 9,5 depois das 5h45 e até {br(c['volta']['ph_max'], 1)} depois da manobra 7. Não há correção fixa que sirva.</li>
<li><b>As leituras de pH gravadas com as duas sondas no mesmo reservatório não valem como pH da solução.</b> Isso inclui as usadas no relatório de redução de ruído de 02/12, quando as duas sondas já dividiam o reservatório.</li>
<li><b>O filtro do servidor está correto no que faz</b>, mas trabalha sobre o que o nó entrega. Ele não corrige deslocamento nem calibração, e não pode ter causado o deslocamento: entrou no ar na tarde de 02/12, e o salto foi às 5h45 de 03/12, na tensão medida pelo próprio nó.</li>
<li><b>A calibração do nó de pH erra de {br(erro_balde[0])} a {br(erro_copo, 1)} pH para baixo</b>, conforme o líquido, tomando o medidor manual como referência.</li>
<li><b>O ruído no balde é cerca de {br(c['antes']['esp'] / c['copo']['esp'], 0)} vezes o do copo</b>, com ou sem a sonda de condutividade, e a origem não foi encontrada.</li>
</ol>

<h3>Causa provável do deslocamento: o sensor de condutividade ligado o tempo todo</h3>
<p>O programa <code>06c</code> do projeto, para o mesmo sensor, alimenta o TDS Meter por um pino do ESP32 (GPIO 32) e o liga só durante a medida, cerca de 0,8 s a cada 10 s. A linha que faz isso traz o comentário <i>“o sensor ligado atrapalha a sonda de pH”</i>. O nó <code>teste/no13</code> usa o programa <code>06d</code>, criado em 01/12 para o ensaio de calibração da condutividade: nele o sensor é alimentado direto pelo pino de 3,3 V e fica ligado o tempo todo.</p>
<p>A interferência, portanto, já era conhecida no projeto e estava contornada no <code>06c</code>; a proteção ficou de fora do <code>06d</code>. Se a montagem anterior usava o <code>06c</code>, isso explica por que as duas sondas conviviam antes e deixaram de conviver. Falta confirmar na montagem do <code>no13</code> onde o fio de alimentação do sensor está ligado, e repetir o ensaio com o sensor ligado só durante a medida (Seção 9).</p>

<h3>Mecanismo (não medido)</h3>
<p>O sensor de condutividade aplica tensão na solução pelos dois eletrodos da sonda. A sonda de pH mede uma tensão pequena, de 59 mV por unidade de pH, entre o bulbo e o eletrodo de referência, que também está em contato com a solução. Se os dois nós têm o terra em comum pela alimentação, a solução fecha um circuito entre eles e uma corrente passa pelo eletrodo de referência. Bastam de 120 a 200 mV a mais nesse eletrodo para deslocar a leitura em 2 a 3 pH. Isso é uma hipótese: mediu-se o efeito, não o caminho da corrente.</p>

<h2>8. Limitações deste registro</h2>
<ul>
<li>As condições das manobras 2 a 5 e 8 foram medidas por um a quatro minutos ({min(curtos)} a {max(curtos)} leituras). As medianas de espalhamento desses trechos são indicativas. Só os trechos das manobras 6 e 7 têm cerca de 20 minutos.</li>
<li>As horas das manobras 4, 5 e 6 não foram anotadas no momento.</li>
<li>O medidor manual deu uma leitura em cada líquido, sem conferência em tampão no dia.</li>
<li>A água mineral tem poucos sais e segura mal o pH. A leitura do nó no copo ainda descia quando a sonda saiu, então o erro de {br(erro_copo, 1)} pH é aproximado.</li>
<li>A sonda de pH foi presa em outro ponto do balde na manobra 4, e a posição em que a sonda de condutividade voltou na manobra 7 não foi anotada. A condutividade lida depois da volta ({mil(K['volta_inicio'])} a {mil(K['volta_fim'])} µS/cm) foi maior que a de antes da manobra 1 ({mil(K['antes'])}).</li>
<li>Não se anotou como cada nó é alimentado, nem se o sensor de temperatura (<code>teste/no11</code>) está dentro do balde. A montagem do <code>no13</code> não foi conferida contra o programa.</li>
</ul>

<h2>9. Pendências e próximos passos</h2>
<p>Lista como estava às 14h10. Os itens 1 e 2 foram feitos na tarde do mesmo dia e estão na Parte 2; o item 6 também foi corrigido lá, no texto da aba.</p>
<ol>
<li><b>Ligar o sensor de condutividade só durante a medida.</b> Conferir a montagem do <code>no13</code>, passar o fio de alimentação do TDS Meter do pino de 3,3 V para o GPIO 32 e gravar no nó um programa que o ligue só na hora da leitura, como o <code>06c</code>. Repetir a manobra 7 e ver se o pH fica onde estava.</li>
<li><b>Leituras que coincidem.</b> Mesmo assim, uma leitura de pH que caia dentro do 0,8 s em que o sensor está ligado sai deslocada. São leituras isoladas, que o filtro do servidor descarta; conferir quantas aparecem.</li>
<li><b>Fontes separadas.</b> Se o item 1 não bastar, alimentar o nó de pH por bateria externa ou por um carregador só dele e repetir o ensaio.</li>
<li><b>Origem do ruído.</b> Com a sonda de pH sozinha no balde, por pelo menos 10 minutos em cada condição: nó de pH na bateria; sensor de temperatura fora do balde; bomba fora da tomada. Anotar a hora de cada manobra.</li>
<li><b>Calibração.</b> Calibrar o nó de pH com os tampões 6,86 e 4,00, com a sonda sozinha, e conferir o medidor manual nos mesmos tampões.</li>
<li><b>Documentos.</b> Corrigir o relatório de redução de ruído de 02/12 e o texto da aba do painel, que atribuem o ruído ao conversor do ESP32.</li>
<li><b>Condutividade da horta.</b> Enquanto a sonda de condutividade estiver fora do balde, o painel mostra a condutividade do copo ({br(K['copo'], 0)} µS/cm), não a da horta.</li>
</ol>

{parte2.gerar()}

<h2>16. Arquivos</h2>
<table class="txt">
<tr><th style="width:44%">Arquivo</th><th>Conteúdo</th></tr>
<tr><td><code>dados/leituras-no12.csv</code>, <code>-no13.csv</code>, <code>-no11.csv</code></td><td>Parte 1: leituras do pH, da condutividade e da temperatura, de {hm(inicio_dos_dados)} de 02/12 às {hm(A.FIM)} de 03/12</td></tr>
<tr><td><code>dados/filtrado-no12-ph.csv</code></td><td>Parte 1: estimativa do filtro do servidor</td></tr>
<tr><td><code>dados/saida-tds-a-cada-10ms-fio-no-3v3.txt</code></td><td>Parte 2: saída do sensor lida a cada 10 ms (o zumbido de 60 Hz)</td></tr>
<tr><td><code>dados/resposta-tds-agua-mineral.txt</code>, <code>-solucao-da-horta.txt</code></td><td>Parte 2: tempo de resposta do sensor, pelo programa <code>06e</code></td></tr>
<tr><td><code>dados/resposta-tds-3v3-e-gpio32.txt</code></td><td>Parte 2: a troca do fio de alimentação entre o GPIO 32 e o 3V3</td></tr>
<tr><td><code>dados/correcao-leituras-no12.csv</code>, <code>-no13.csv</code></td><td>Parte 2: leituras do ensaio final, com os avisos <code>tds-ligado</code></td></tr>
<tr><td><code>dados/correcao-filtrado-no12-ph.csv</code></td><td>Parte 2: estimativa do filtro, com a coluna <code>descartada</code></td></tr>
<tr><td><code>analise.py</code>, <code>analise_correcao.py</code></td><td>Medem cada condição e desenham as figuras das Partes 1 e 2</td></tr>
<tr><td><code>gerar_caderno.py</code>, <code>parte2.py</code></td><td>Escrevem este caderno com os números das análises e os trechos dos programas</td></tr>
</table>
<p>Os arquivos estão em <code>validacao/interferencia-ph-condutividade-2026-12-03/</code>, no repositório <code>telemetria-cria</code>. Os programas do nó da condutividade estão no repositório <code>claudin-rob</code>, em <code>aula-agua/codigo/</code>: <code>06d_tds_esp32_telemetria_so_tds</code> (o do nó), <code>06c_tds_esp32_telemetria</code> (com termômetro, com a mesma mudança) e <code>06e_tds_tempo_de_resposta</code> (o diagnóstico). O aviso <code>tds-ligado</code> está descrito em <code>mqtt/catalogo-topicos.md</code>, seção 4.4.</p>

</body></html>
"""

(AQUI / "caderno.html").write_text(html, encoding="utf-8")
print("caderno.html escrito")
