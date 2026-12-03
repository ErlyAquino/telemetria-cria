"""Relatório da redução de ruído do pH (nó teste/no12).

Roda a análise (analise.py), que desenha as figuras, e escreve relatorio.html
com os números dela e com os códigos do servidor. O PDF sai com:

    weasyprint relatorio.html relatorio-reducao-ruido-ph-2026-12-02.pdf

Precisa de pandas, matplotlib e Node.js (por exemplo, o ambiente uv de
claudin-rob/python-dados, na máquina do servidor).
"""
import html as html_
import re
from pathlib import Path

import analise as A

AQUI = Path(__file__).parent
SERVIDOR = AQUI.parent.parent / "servidor"


def br(x, casas=2):
    return f"{x:.{casas}f}".replace(".", ",")


def mil(n):
    return f"{n:,}".replace(",", ".")


def tempo(s):
    if s is None:
        return "mais de 100 min"
    return f"{s} s" if s < 120 else f"{br(s / 60, 1)} min"


def trecho(arquivo, inicio, fim):
    """Linhas de um arquivo do servidor, da que contém `inicio` à que contém `fim`."""
    linhas = (SERVIDOR / arquivo).read_text(encoding="utf-8").split("\n")
    a = next(i for i, l in enumerate(linhas) if inicio in l)
    b = next(i for i, l in enumerate(linhas) if fim in l and i >= a)
    bloco = linhas[a : b + 1]
    recuo = min(len(l) - len(l.lstrip()) for l in bloco if l.strip())
    return html_.escape("\n".join(l[recuo:] for l in bloco))


nA, nB = A.noites["A"], A.noites["B"]
eA, eB = A.ensaio["A"], A.ensaio["B"]
P = dict(re.findall(r"^  (\w+): ([\d.]+),", (SERVIDOR / "src/filtro.js").read_text(encoding="utf-8"), re.M))

# Tabela do ensaio com sinal conhecido
linhas_ensaio = ""
for nome in A.METODOS:
    a, b = eA[nome], eB[nome]
    negrito = ' class="destaque"' if nome == "Filtro adotado" else ""
    t90 = "–" if nome == "Leitura bruta" else f"{tempo(b['t90'])} a {tempo(a['t90'])}" if a["t90"] != b["t90"] else tempo(a["t90"])
    linhas_ensaio += (
        f"<tr{negrito}><td>{nome}</td><td>{br(a['plano'], 3)}</td><td>{br(b['plano'], 3)}</td>"
        f"<td>{t90}</td><td>{br(max(a['pico'], b['pico']))}</td>"
        f"<td>{br(max(a['rmse'], b['rmse']), 3)}</td></tr>\n"
    )

quietas = nA["n"] + nB["n"]
horas_quietas = quietas / 360
degraus_quietos = nA["degraus"] + nB["degraus"]
# Ruído de uma amostra do conversor, a partir do espalhamento publicado pelo nó:
# a distância entre a 6ª e a 25ª de 30 amostras ordenadas vale 1,79 desvio-padrão.
d = A.pd.read_csv(AQUI / "dados" / "leituras-no12.csv")
ruido_mv = d[d.grandeza == "ruido"].valor.median()
amostra_ph = ruido_mv / 1.79 / 177

html = f"""<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8">
<title>Redução de ruído na medida de pH</title>
<style>
@page {{ size: A4; margin: 18mm 17mm 18mm 17mm; @bottom-center {{ content: counter(page) " / " counter(pages); font-size: 8pt; color: #666; }} }}
body {{ font-family: "Carlito", "DejaVu Sans", sans-serif; font-size: 10.5pt; line-height: 1.42; color: #191919; }}
h1 {{ font-size: 19pt; margin: 0 0 2pt; }}
h2 {{ font-size: 13.5pt; margin: 18pt 0 5pt; border-bottom: 1px solid #ccc; padding-bottom: 2pt; break-after: avoid; }}
h3 {{ font-size: 11pt; margin: 12pt 0 3pt; break-after: avoid; }}
p {{ margin: 0 0 7pt; }}
.sub {{ color: #666; margin-bottom: 12pt; }}
table {{ border-collapse: collapse; width: 100%; font-size: 9pt; margin: 6pt 0 10pt; break-inside: avoid; }}
th, td {{ border-bottom: 1px solid #ddd; padding: 2.5pt 5pt; text-align: right; }}
th {{ border-bottom: 1.2px solid #888; font-weight: bold; }}
th:first-child, td:first-child {{ text-align: left; }}
table.txt td, table.txt th {{ text-align: left; vertical-align: top; }}
tr.destaque td {{ font-weight: bold; background: #f3f6fb; }}
figure {{ margin: 8pt 0 10pt; break-inside: avoid; }}
figure img {{ width: 100%; }}
figure.tela img {{ border: 1px solid #ccc; }}
figcaption {{ font-size: 8.8pt; color: #555; margin-top: 2pt; }}
.resumo {{ background: #f3f6fb; border-left: 3px solid {A.AZUL}; padding: 7pt 10pt; margin: 8pt 0 10pt; }}
.resumo p:last-child, li:last-child {{ margin-bottom: 0; }}
ul, ol {{ margin: 0 0 7pt; padding-left: 16pt; }}
li {{ margin-bottom: 3pt; }}
code {{ font-family: "Liberation Mono", monospace; font-size: 8.8pt; }}
pre {{ font-family: "Liberation Mono", monospace; font-size: 7.6pt; line-height: 1.3; background: #f6f6f6; border: 1px solid #ddd; padding: 6pt 8pt; margin: 4pt 0 9pt; white-space: pre-wrap; }}
pre.curto {{ break-inside: avoid; }}
.formula {{ margin: 4pt 0 8pt 14pt; font-style: italic; }}
</style></head><body>

<h1>Redução de ruído na medida de pH</h1>
<div class="sub">Rede de telemetria do Espaço CRIA · nó <code>teste/no12</code> (sonda de pH com a placa PH-4502C, lida pelo conversor do ESP32)<br>
Leituras de {A.INICIO:%d/%m/%Y %Hh%M} a {A.FIM:%d/%m/%Y %Hh%M} · relatório de 02/12/2026</div>

<div class="resumo">
<p><b>Resumo.</b> As leituras de pH oscilam com desvio-padrão de {br(nB['sd'])} a {br(nA['sd'])} pH, e esse ruído é aleatório, sem relação entre uma leitura e a seguinte. Por isso ele pode ser reduzido por média, e a questão passa a ser como tirar a média sem perder as mudanças verdadeiras.</p>
<p>O servidor passou a calcular, a cada leitura, uma estimativa do pH por um <b>filtro de Kalman</b> com três acréscimos: mede o ruído nas próprias leituras, limita o efeito de leituras absurdas e recomeça quando o nível muda de patamar. Nas {br(A.HORAS, 0)} horas de leituras gravadas:</p>
<ul>
<li>com a solução parada, a estimativa oscila {br(nA['sd_filtrado'], 3)} pH, contra {br(nA['sd'], 3)} das leituras na primeira noite ({br(nA['sd'] / nA['sd_filtrado'], 0)} vezes menos) e {br(nB['sd'], 3)} na segunda ({br(nB['sd'] / nB['sd_filtrado'], 0)} vezes menos);</li>
<li>num ensaio com sinal conhecido, a estimativa acompanhou um degrau de 0,25 pH em {tempo(eB['Filtro adotado']['t90'])} a {tempo(eA['Filtro adotado']['t90'])}; uma média móvel com o mesmo ruído residual leva cerca de {br(eA['Média móvel de 10 min (60)']['t90'] / 60, 0)} minutos;</li>
<li>uma leitura isolada 1,5 pH fora do lugar desloca a estimativa em menos de {br(max(eA['Filtro adotado']['pico'], eB['Filtro adotado']['pico']) + 0.005, 2)} pH.</li>
</ul>
<p>A estimativa aparece na aba <b>pH com redução de ruído</b> do painel, com a faixa de 95%, e pode ser baixada em CSV. O filtro tira o ruído aleatório; <b>não corrige a calibração</b>: o pH mostrado continua vindo da reta da folha de dados somada a 0,3, sem conferência com solução-tampão (Seção 6).</p>
</div>

<h2>1. De onde vem o ruído</h2>
<p>A cada 10 segundos, o nó mede a tensão da placa PH-4502C 30 vezes, uma a cada 5 ms, ordena as 30 amostras, descarta as 5 mais altas e as 5 mais baixas e publica a média das 20 restantes, convertida em pH. A tensão passa por um divisor de resistores e é lida pelo conversor analógico-digital do próprio ESP32, de 12 bits. O projeto previa um conversor externo de 16 bits (ADS1115), mas os dois módulos comprados não funcionaram.</p>
<p>O nó publica também o espalhamento das amostras de cada leitura (grandeza <code>ruido</code>). A mediana é de {br(ruido_mv, 0)} mV na saída da placa, o que corresponde a um desvio-padrão de cerca de {br(amostra_ph, 1)} pH <i>por amostra</i>. A média das 20 amostras já reduz esse valor para perto de 0,1 pH por leitura, que é o que chega ao servidor.</p>
<p>Duas noites com a solução parada serviram para medir o ruído das leituras: a noite A ({nA['rotulo']}, {mil(nA['n'])} leituras) e a noite B ({nB['rotulo']}, {mil(nB['n'])} leituras). Em cada uma, o desvio é a leitura menos a média dos 30 minutos em volta dela.</p>
<figure><img src="figuras/f2-ruido.png"><figcaption>Figura 1. À esquerda, a distribuição dos desvios nas duas noites, com a curva normal de mesmo desvio-padrão. À direita, o desvio-padrão da média de várias leituras seguidas (pontos) e o que se espera de um ruído sem memória (retas): o ruído dividido pela raiz quadrada do número de leituras.</figcaption></figure>
<table>
<tr><th>Medida do ruído</th><th>Noite A</th><th>Noite B</th></tr>
<tr><td>Desvio-padrão de uma leitura (pH)</td><td>{br(nA['sd'], 3)}</td><td>{br(nB['sd'], 3)}</td></tr>
<tr><td>Correlação entre uma leitura e a seguinte</td><td>{br(nA['acf1'])}</td><td>{br(nB['acf1'])}</td></tr>
<tr><td>Desvio-padrão da média de 1 min (pH)</td><td>{br(nA['curva'][2], 3)}</td><td>{br(nB['curva'][2], 3)}</td></tr>
<tr><td>Desvio-padrão da média de 10 min (pH)</td><td>{br(nA['curva'][5], 3)}</td><td>{br(nB['curva'][5], 3)}</td></tr>
<tr><td>Leituras a mais de 3 desvios-padrão (esperado: 0,3%)</td><td>{br(nA['fora3'] * 100, 1)}%</td><td>{br(nB['fora3'] * 100, 1)}%</td></tr>
</table>
<p>Três conclusões saem dessas medidas e orientam a escolha do método:</p>
<ol>
<li><b>O ruído não tem memória.</b> A correlação entre leituras vizinhas é praticamente zero, e a média de <i>N</i> leituras tem o ruído dividido por raiz de <i>N</i>, como prevê a teoria, até pelo menos 30 minutos. Tirar média funciona.</li>
<li><b>O nível do ruído muda.</b> Na noite B o ruído foi quase a metade do da noite A, sem mudança no programa do nó. Um filtro com o ruído fixo ficaria mal ajustado numa das duas.</li>
<li><b>Há leituras absurdas.</b> A noite A tem {br(nA['fora3'] / 0.0027, 0)} vezes mais leituras distantes do que uma distribuição normal teria, e, fora dessas noites, {len(A.extremos)} leituras ficaram abaixo de 6,8 ou acima de 8,8 (a menor, {br(A.serie.min(), 1)}), quase todas em dois episódios, às 11h e às 15h de 01/12. A média simples se deixa levar por elas.</li>
</ol>

<h2>2. Os métodos de redução de ruído</h2>
<p>Todos os métodos abaixo trabalham sobre as leituras que já chegam ao servidor, sem mexer no nó. A diferença entre eles está em como pesam as leituras antigas e em como reagem a uma mudança verdadeira.</p>
<table class="txt">
<tr><th style="width:20%">Método</th><th style="width:40%">Como calcula</th><th>Ponto fraco</th></tr>
<tr><td>Média móvel</td><td>Média das últimas <i>N</i> leituras, todas com o mesmo peso.</td><td>Para alisar bem precisa de <i>N</i> grande, e então demora <i>N</i> leituras para acompanhar uma mudança. Um pico entra na média com peso 1/<i>N</i>.</td></tr>
<tr><td>Mediana móvel</td><td>O valor do meio das últimas <i>N</i> leituras, postas em ordem.</td><td>Ignora picos, mas tem o mesmo atraso da média móvel e um pouco mais de ruído.</td></tr>
<tr><td>Média exponencial</td><td>estimativa nova = estimativa anterior + α × (leitura − estimativa anterior), com α fixo entre 0 e 1.</td><td>O mesmo compromisso: α pequeno alisa e atrasa; α grande acompanha e não alisa.</td></tr>
<tr><td>Filtro de Kalman</td><td>A mesma conta da média exponencial, mas com o peso (o ganho) calculado a cada leitura a partir de duas incertezas: a da estimativa e a do ruído da leitura.</td><td>Na forma simples, com as incertezas fixas, acaba num ganho constante e se comporta como a média exponencial.</td></tr>
</table>
<h3>O filtro de Kalman em uma dimensão</h3>
<p>O filtro guarda dois números: a estimativa do pH (<i>x</i>) e a incerteza dessa estimativa (a variância <i>P</i>). O ruído de uma leitura também é uma variância (<i>R</i>). A cada leitura <i>z</i>, faz duas contas.</p>
<p><b>Previsão.</b> Desde a última leitura passaram-se alguns segundos, e o pH verdadeiro pode ter mudado um pouco. A estimativa fica igual, e a incerteza cresce:</p>
<p class="formula">P ← P + q × (segundos desde a última leitura)</p>
<p><b>Correção.</b> O ganho compara a incerteza da estimativa com a da leitura, e a estimativa anda uma fração da diferença:</p>
<p class="formula">ganho = P ÷ (P + R)&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;x ← x + ganho × (z − x)&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;P ← (1 − ganho) × P</p>
<p>Quando a estimativa é incerta (logo depois de ligar, ou depois de um degrau), <i>P</i> é grande, o ganho fica perto de 1 e as leituras novas pesam muito. Conforme as leituras se acumulam, <i>P</i> diminui, o ganho cai e a estimativa fica firme. O valor de <i>q</i> diz quanto o pH verdadeiro costuma variar: com <i>q</i> = 0, o filtro acabaria ignorando as leituras novas; com <i>q</i> grande, acompanharia o ruído. A raiz de <i>P</i> é o desvio-padrão da estimativa, e é dela que sai a faixa de 95% mostrada no painel (estimativa ± 2 × raiz de <i>P</i>).</p>

<h2>3. O filtro adotado</h2>
<p>O filtro do servidor é o de Kalman acima, com três acréscimos, um para cada conclusão da Seção 1.</p>
<table class="txt">
<tr><th style="width:22%">Acréscimo</th><th>O que faz</th><th style="width:30%">Problema que resolve</th></tr>
<tr><td>Ruído medido na hora</td><td>O valor de <i>R</i> sai das diferenças entre leituras vizinhas, nas últimas {P['janelaDoRuido']} leituras (15 minutos). Como o pH quase não muda em 10 segundos, a diferença entre duas leituras seguidas é quase só ruído. A conta usa a mediana dos desvios, que não se altera com alguns picos.</td><td>O nível do ruído muda de um dia para o outro.</td></tr>
<tr><td>Corte de picos</td><td>A surpresa de uma leitura é o quanto ela se afasta da estimativa, medido em desvios-padrão. O filtro limita a surpresa a {P['corte']}: uma leitura a 10 desvios puxa a estimativa tanto quanto uma a {P['corte']}.</td><td>Leituras absurdas.</td></tr>
<tr><td>Detector de degrau</td><td>O filtro soma as surpresas seguidas para o mesmo lado, descontando {br(float(P['folga']), 1)} a cada leitura (método CUSUM, de soma acumulada). Com ruído, a soma volta a zero; se o nível mudou, ela cresce. Ao passar de {P['limiar']}, o filtro recomeça: a estimativa vira a mediana das últimas {P['leiturasNoRecomeco']} leituras e a incerteza volta a ser a de uma leitura.</td><td>O atraso para acompanhar uma mudança verdadeira de patamar.</td></tr>
</table>
<table class="txt">
<tr><th style="width:27%">Parâmetro (<code>filtro.js</code>)</th><th style="width:11%">Valor</th><th>Significado</th></tr>
<tr><td><code>variacaoPorHora</code></td><td>{br(float(P['variacaoPorHora']))} pH</td><td>Quanto o pH verdadeiro pode variar em uma hora, fora os degraus. Define o <i>q</i>. Maior: acompanha mais rápido e alisa menos.</td></tr>
<tr><td><code>janelaDoRuido</code></td><td>{P['janelaDoRuido']}</td><td>Leituras usadas para medir o ruído.</td></tr>
<tr><td><code>ruidoInicial</code></td><td>{br(float(P['ruidoInicial']))} pH</td><td>Ruído suposto até haver {P['minimoParaMedirRuido']} diferenças para medi-lo.</td></tr>
<tr><td><code>ruidoMinimo</code></td><td>{br(float(P['ruidoMinimo']))} pH</td><td>Piso do ruído medido, para um sensor travado não dar ruído zero.</td></tr>
<tr><td><code>corte</code></td><td>{P['corte']}</td><td>Limite da surpresa de uma leitura, em desvios-padrão.</td></tr>
<tr><td><code>folga</code> e <code>limiar</code></td><td>{br(float(P['folga']), 1)} e {P['limiar']}</td><td>Do detector de degrau. Limiar menor detecta mais rápido e dá mais alarmes falsos.</td></tr>
<tr><td><code>leiturasNoRecomeco</code></td><td>{P['leiturasNoRecomeco']}</td><td>Leituras cuja mediana vira a estimativa depois de um degrau.</td></tr>
</table>

<h2>4. Comparação dos métodos</h2>
<p>Nas leituras reais não se conhece o pH verdadeiro, e por isso não dá para medir o erro de cada método. A comparação foi feita com um sinal inventado, de valor conhecido, somado ao <b>ruído real</b> das duas noites (os desvios da Figura 1): um patamar em 7,70, um degrau de +0,25, uma rampa de −0,20 ao longo de um quinto do ensaio, um degrau pequeno de −0,10 e seis picos de 1,5 pH. Os filtros de Kalman da tabela são o próprio código do servidor.</p>
<table>
<tr><th>Método</th><th>Erro com nível parado,<br>noite A (pH)</th><th>Erro com nível parado,<br>noite B (pH)</th><th>Tempo para 90%<br>do degrau de 0,25</th><th>Desvio causado<br>por um pico (pH)</th><th>Erro total<br>(pH)</th></tr>
{linhas_ensaio}</table>
<p>Erro é a raiz do erro quadrático médio em relação ao valor verdadeiro; o "nível parado" exclui os 15 minutos depois de cada degrau; o erro total é o maior das duas noites. "Kalman simples" é o filtro sem os três acréscimos, com o ruído fixo em {br(float(P['ruidoInicial']))} pH.</p>
<figure><img src="figuras/f3-degrau-e-pico.png"><figcaption>Figura 2. Ensaio com sinal conhecido e o ruído da noite A. À esquerda, o degrau de 0,25 pH: a média móvel de 10 minutos e o Kalman simples levam de 10 a 15 minutos para chegar ao novo patamar; o filtro adotado detecta o degrau e recomeça. À direita, um pico isolado.</figcaption></figure>
<p>A média móvel de 10 minutos, a mediana, a média exponencial e o Kalman simples chegam ao mesmo ruído residual, perto de 0,015 pH, e todos pagam por isso com 9 a 15 minutos de atraso num degrau. O filtro adotado tem o mesmo ruído residual e acompanha o degrau em {tempo(eB['Filtro adotado']['t90'])} (noite B, menos ruído) a {tempo(eA['Filtro adotado']['t90'])} (noite A). A faixa de 95% conteve o valor verdadeiro em {br(eA['Filtro adotado']['cobertura'] * 100, 0)}% e {br(eB['Filtro adotado']['cobertura'] * 100, 0)}% das leituras com nível parado, ou seja, é um pouco mais larga que o necessário.</p>
<p>O detector tem um custo: às vezes vê degrau onde só há ruído. Com nível constante e o ruído real, marcou {A.falsos['A']['n']} degrau em {br(A.falsos['A']['horas'], 0)} horas na noite A e {A.falsos['B']['n']} em {br(A.falsos['B']['horas'], 0)} horas na noite B. Um alarme falso faz a estimativa recomeçar da mediana de {P['leiturasNoRecomeco']} leituras e a deixa mais ruidosa por alguns minutos; a faixa de 95% se alarga nesse intervalo.</p>

<h2>5. Resultado nas leituras reais</h2>
<figure><img src="figuras/f1-leituras-e-estimativa.png"><figcaption>Figura 3. Todas as leituras gravadas e a estimativa do filtro. Os triângulos são os {len(A.degraus_reais)} degraus detectados.</figcaption></figure>
<table>
<tr><th>Com a solução parada</th><th>Noite A</th><th>Noite B</th></tr>
<tr><td>Desvio-padrão das leituras (pH)</td><td>{br(nA['sd'], 3)}</td><td>{br(nB['sd'], 3)}</td></tr>
<tr><td>Ruído que o filtro mediu, em média (pH)</td><td>{br(nA['ruido_medido'], 3)}</td><td>{br(nB['ruido_medido'], 3)}</td></tr>
<tr><td>Desvio-padrão da estimativa, em torno da média de 30 min (pH)</td><td>{br(nA['sd_filtrado'], 3)}</td><td>{br(nB['sd_filtrado'], 3)}</td></tr>
<tr><td>Redução</td><td>{br(nA['sd'] / nA['sd_filtrado'], 1)} vezes</td><td>{br(nB['sd'] / nB['sd_filtrado'], 1)} vezes</td></tr>
<tr><td>Faixa de 95% informada pelo filtro (pH)</td><td>± {br(2 * nA['incerteza'])}</td><td>± {br(2 * nB['incerteza'])}</td></tr>
<tr><td>Degraus marcados</td><td>{nA['degraus']}</td><td>{nB['degraus']}</td></tr>
</table>
<p>O ruído residual é o mesmo nas duas noites, perto de 0,013 pH, embora o das leituras seja o dobro numa delas: com menos ruído, o filtro passa a pesar mais cada leitura e acompanha mais de perto. Nas {br(horas_quietas, 0)} horas dessas duas noites o detector marcou {degraus_quietos} degrau. Os outros {len(A.degraus_reais) - degraus_quietos} concentram-se nas horas em que a Figura 3 mostra mudança de patamar.</p>
<figure><img src="figuras/f4-trechos-reais.png"><figcaption>Figura 4. Dois trechos das leituras reais. À esquerda, três horas da madrugada de 02/12. À direita, a tarde de 02/12, com uma queda de quase 0,4 pH às 14h10 e uma subida de 0,2 às 14h45, as duas acompanhadas em cerca de um minuto; o nó reiniciou às 14h43.</figcaption></figure>

<h2>6. O que a estimativa não corrige</h2>
<p>O filtro responde à pergunta "qual é o valor que este sensor está lendo, sem o ruído?". A pergunta "qual é o pH da solução?" depende de mais três coisas, que nenhum filtro resolve:</p>
<ul>
<li><b>Calibração.</b> O nó converte tensão em pH pela reta da folha de dados da placa, somada a 0,3 pH. Não houve calibração com soluções-tampão nesta montagem. Um erro de calibração desloca todas as leituras por igual, e a estimativa vai junto.</li>
<li><b>Deriva com a temperatura da sala.</b> No ensaio de 30/11 a 01/12, a média do pH caiu cerca de 0,2 durante o dia, junto com a temperatura da sala, e voltou a subir à noite. O filtro acompanha essa variação lenta como se fosse da solução.</li>
<li><b>Degraus de origem elétrica.</b> No ensaio com sete nós, o pH e a condutividade deram degraus simultâneos e opostos, sem nada ser adicionado à solução; a causa provável, ainda não testada, é a interferência entre as duas sondas no mesmo reservatório. O filtro trata esses degraus como mudanças verdadeiras e os segue. Boa parte dos {len(A.degraus_reais)} degraus da Figura 3 pode ser desse tipo.</li>
</ul>
<p>A faixa de 95% do painel cobre só o ruído aleatório. Ela diz o quanto a estimativa pode estar longe do valor que o sensor leria sem ruído, e não o quanto pode estar longe do pH verdadeiro.</p>

<h2>7. Os códigos</h2>
<table class="txt">
<tr><th style="width:38%">Arquivo</th><th>O que faz</th></tr>
<tr><td><code>servidor/src/filtro.js</code></td><td>O filtro. Funções puras: recebem a hora e o valor de cada leitura e devolvem a estimativa. A listagem completa está no anexo.</td></tr>
<tr><td><code>servidor/test/filtro.test.js</code></td><td>Oito testes automáticos (<code>npm test</code>): redução do ruído, cobertura da faixa de 95%, medida do ruído, degrau, pico, leitura fora de ordem e formato do CSV.</td></tr>
<tr><td><code>servidor/src/servidor.js</code></td><td>Liga o filtro ao servidor: um filtro por série de pH, o evento <code>filtrada</code> e as rotas <code>/api/filtrado</code> e <code>/api/filtrado.csv</code>.</td></tr>
<tr><td><code>servidor/src/banco.js</code></td><td>Consulta <code>consultarBrutas</code>: todas as leituras de uma grandeza no período, sem resumir em médias.</td></tr>
<tr><td><code>servidor/src/csv.js</code></td><td>Colunas do CSV da série filtrada.</td></tr>
<tr><td><code>servidor/painel/ph.html</code>, <code>ph.js</code></td><td>A aba "pH com redução de ruído". Só desenha; a conta é feita no servidor.</td></tr>
<tr><td><code>validacao/reducao-ruido-ph-2026-12-02/</code></td><td>Esta análise: <code>analise.py</code> (medidas e figuras), <code>filtrar.mjs</code> (roda o filtro do servidor sobre um CSV), <code>gerar_relatorio.py</code> e as leituras exportadas.</td></tr>
</table>

<h3>O coração do filtro</h3>
<p>A função <code>atualizar</code> é chamada a cada leitura. Os quatro blocos são a previsão, a medida do ruído, a correção com o corte de picos e o detector de degrau.</p>
<pre>{trecho('src/filtro.js', '// Previsão: o tempo passou', 'return resposta(t, valor, degrau);')}</pre>

<h3>A ligação com o servidor</h3>
<p>Cada leitura que chega do broker é gravada no banco e enviada ao painel, como antes. Se a grandeza tem filtro, o servidor atualiza o filtro daquela série e envia também o evento <code>filtrada</code>:</p>
<pre class="curto">{trecho('src/servidor.js', "io.emit('leitura', m);", "if (filtrada) io.emit('filtrada'")}
}}</pre>
<p>A série filtrada não é gravada no banco. Para o histórico, a rota lê as leituras brutas do período, com meia hora a mais no começo para o filtro chegar assentado, e passa o filtro por elas:</p>
<pre class="curto">{trecho('src/servidor.js', 'async function serieFiltrada', "return filtrarSerie(brutas")}
}}</pre>
<p>Assim o banco guarda só o que o nó mediu, e uma mudança nos parâmetros vale também para o passado. Ao iniciar, o servidor repassa a última meia hora de leituras de cada série de pH pelo filtro, para a estimativa ao vivo não começar do zero.</p>

<h3>Rotas e evento</h3>
<table class="txt">
<tr><th style="width:47%">Rota ou evento</th><th>Conteúdo</th></tr>
<tr><td><code>GET /api/filtrado?projeto=teste&amp;no=no12&amp;grandeza=ph&amp;minutos=60</code></td><td>JSON com os parâmetros e os pontos: <code>t</code>, <code>bruto</code>, <code>filtrado</code>, <code>incerteza</code>, <code>ruido</code>, <code>degrau</code>. Até 1.440 minutos; períodos longos vêm com no máximo 1.500 pontos.</td></tr>
<tr><td><code>GET /api/filtrado.csv?...&amp;formato=br</code></td><td>A mesma série em CSV, com todas as leituras.</td></tr>
<tr><td>evento <code>filtrada</code> (Socket.IO)</td><td>Uma leitura nova com a estimativa, enviada a todas as páginas abertas.</td></tr>
</table>
<p><code>incerteza</code> e <code>ruido</code> são desvios-padrão, em pH. Para filtrar outra grandeza, acrescenta-se uma linha em <code>PARAMETROS_POR_GRANDEZA</code>, no <code>filtro.js</code>, com os parâmetros na unidade dela.</p>

<h2>8. A aba do painel</h2>
<figure class="tela"><img src="figuras/tela-aba-24h.png"><figcaption>Figura 5. A aba "pH com redução de ruído" em 02/12/2026, com as últimas 24 horas.</figcaption></figure>
<p>A aba fica em <code>http://&lt;servidor&gt;:3000/ph.html</code> e é aberta pelo botão ao lado de "Todos os nós". Mostra:</p>
<ul>
<li><b>pH estimado</b>, com a faixa de 95% (por exemplo, 7,78 ± 0,04);</li>
<li>a <b>última leitura do nó</b>, sem filtro, para comparação;</li>
<li>o <b>ruído de uma leitura</b>, medido pelo filtro nos últimos 15 minutos;</li>
<li>a <b>redução do ruído</b>: quantas vezes a incerteza da estimativa é menor que o ruído de uma leitura;</li>
<li>o gráfico com as leituras (pontos), a estimativa (linha), a faixa de 95% e os degraus detectados (triângulos), para a última hora, 6 horas ou 24 horas, atualizado a cada leitura.</li>
</ul>
<p>O botão "Baixar em CSV" entrega as leituras do período com a estimativa ao lado, para os estudantes refazerem as contas numa planilha. O endereço aceita <code>?minutos=1440</code> e <code>?no=teste/no12</code>, para deixar uma tela fixa.</p>

<h2>9. Limites desta análise e próximos passos</h2>
<ul>
<li><b>Os parâmetros saíram de {br(A.HORAS, 0)} horas de um único nó.</b> O limiar do detector, em especial, foi escolhido com duas noites de ruído. Convém rever a contagem de degraus depois de uma semana de uso.</li>
<li><b>A comparação da Seção 4 usa um sinal inventado.</b> O ruído é real, mas os degraus e a rampa são hipóteses sobre como o pH muda. Uma adição de solução nutritiva anotada com hora serviria de teste com um degrau verdadeiro.</li>
<li><b>Calibrar a sonda</b> com as soluções-tampão 4,00 e 6,86. Sem isso, a estimativa é precisa em torno de um valor que não foi conferido.</li>
<li><b>Reduzir o ruído na origem.</b> Como o ruído não tem memória, aumentar o número de amostras por leitura no nó reduz o ruído antes do filtro e sem atraso: de 30 para 300 amostras (1,5 s de medida a cada 10 s), o ruído de uma leitura deve cair cerca de três vezes, para perto de 0,03 pH. É uma estimativa pela regra da raiz de <i>N</i>, ainda não ensaiada, e exige regravar o nó.</li>
<li><b>Repor o ADS1115</b> e repetir a medida de ruído, para saber quanto do ruído é do conversor do ESP32.</li>
<li><b>Testar a hipótese de interferência</b> entre as sondas de pH e de condutividade. Enquanto ela existir, parte dos degraus que o filtro acompanha não é da solução.</li>
</ul>

<h2 style="break-before: page">Anexo: <code>servidor/src/filtro.js</code></h2>
<pre>{html_.escape((SERVIDOR / 'src/filtro.js').read_text(encoding='utf-8'))}</pre>

</body></html>
"""
(AQUI / "relatorio.html").write_text(html, encoding="utf-8")
print("ok", P)
