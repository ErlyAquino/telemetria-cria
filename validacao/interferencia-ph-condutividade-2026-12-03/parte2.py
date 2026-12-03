"""Parte 2 do caderno de 03/12/2026: a correção (sensor de condutividade ligado só na medida).

Devolve o HTML das seções da correção, com os números de analise_correcao.py e
com os trechos dos programas lidos dos próprios arquivos:
  - o nó da condutividade: claudin-rob/aula-agua/codigo/06d... e 06e... (repositório vizinho);
  - o servidor: servidor/src/interferencia.js, filtro.js e servidor.js.
"""
import html as html_
from pathlib import Path

import analise_correcao as C

AQUI = Path(__file__).parent
SERVIDOR = AQUI.parent.parent / "servidor"
SKETCHES = AQUI.parent.parent.parent / "claudin-rob" / "aula-agua" / "codigo"
INO_06D = SKETCHES / "06d_tds_esp32_telemetria_so_tds" / "06d_tds_esp32_telemetria_so_tds.ino"
INO_06E = SKETCHES / "06e_tds_tempo_de_resposta" / "06e_tds_tempo_de_resposta.ino"


def br(x, casas=2):
    return f"{x:.{casas}f}".replace(".", ",")


def mil(n):
    return f"{int(round(n)):,}".replace(",", ".")


def hms(t):
    return f"{t:%Hh%Mmin%S}"


def hm(t):
    return f"{t:%Hh%M}"


def trecho(arquivo, inicio, fim):
    """Linhas de um arquivo, da que contém `inicio` à primeira seguinte que contém `fim`."""
    linhas = Path(arquivo).read_text(encoding="utf-8").split("\n")
    a = next(i for i, l in enumerate(linhas) if inicio in l)
    b = next(i for i, l in enumerate(linhas) if fim in l and i >= a)
    bloco = linhas[a : b + 1]
    recuo = min(len(l) - len(l.lstrip()) for l in bloco if l.strip())
    return html_.escape("\n".join(l[recuo:] for l in bloco))


def gerar():
    R, S, M, A = C.resultado, C.resposta_solucao, C.resposta_mineral, C.alimentacao
    descarte_s = (C.ANTES_MS + R["duracao_avisada"] + C.DEPOIS_MS) / 1000
    um_em = round(1 / R["fracao"]) if R["descartadas"] else 0
    gpio_antes, v3, gpio_depois = A["gpio_antes"], A["v3"], A["gpio_depois"]

    return f"""
<h1 class="parte">Parte 2. A correção: sensor de condutividade ligado só na medida</h1>
<div class="sub">Tarde de 03/12/2026, das 14h23 às {hm(R['fim'])} · nós <code>teste/no12</code> (pH) e <code>teste/no13</code> (condutividade)</div>

<div class="resumo">
<p><b>Resumo.</b> O nó da condutividade passou a ligar o sensor só durante a medida, a avisar o servidor antes de ligar e a medir a cada 13 s. O servidor passou a deixar fora do filtro do pH as leituras feitas no trecho avisado.</p>
<ul>
<li><b>O deslocamento sumiu.</b> Com as duas sondas no balde por {br(R['minutos'], 0)} minutos, o pH lido ficou em {br(R['ph_juntas'])}; com a sonda de pH sozinha, uma hora antes, estava em {br(R['ph_sozinha'])}. Com o sensor ligado o tempo todo, de manhã, ele tinha passado de 10.</li>
<li><b>A espera de 0,8 s basta.</b> Na solução da horta, a saída do sensor chega a 99% do valor final em {br(S['t99'] / 1000, 1)} s.</li>
<li><b>Alimentar o sensor pelo GPIO 32 não muda a leitura.</b> A diferença para o pino de 3,3 V foi de {br(abs(A['diferenca_mv']), 0)} mV em {br(v3.mean() / 1000, 2)} V ({br(abs(A['diferenca_pct']), 1)}%).</li>
<li><b>O servidor descartou {R['descartadas']} de {R['n']} leituras de pH</b> ({br(100 * R['fracao'], 0)}%), nunca duas seguidas.</li>
<li><b>O ruído do pH continua igual</b>, e a medida a cada 10 ms mostrou de onde ele provavelmente vem: a saída do sensor traz o zumbido de 60 Hz da rede elétrica, captado pela água.</li>
</ul>
</div>

<h2>11. O que se quis resolver e como</h2>
<p>A Parte 1 mostrou que o sensor de condutividade, ligado o tempo todo, desloca a leitura do pH em 2 a 3 unidades quando as duas sondas estão na mesma solução. O programa <code>06c</code> do projeto já ligava o sensor só na medida, mas o <code>06d</code>, em uso no <code>no13</code>, não. A correção tem três partes, e cada uma existe por um motivo:</p>
<table class="txt">
<tr><th style="width:27%">O que muda</th><th style="width:25%">Onde</th><th>Por quê</th></tr>
<tr><td>O sensor fica desligado e só é ligado durante a medida</td><td>Nó da condutividade: fio <code>+</code> do sensor no GPIO 32, em vez do 3V3</td><td>Desligado, o sensor não aplica tensão na solução. Ele passa a ficar ligado cerca de 1 s a cada 13 s.</td></tr>
<tr><td>O nó avisa o servidor antes de ligar o sensor</td><td>Nó da condutividade: mensagem <code>tds-ligado</code>. Servidor: <code>src/interferencia.js</code></td><td>A leitura de pH que cair nesse segundo pode sair deslocada. Com o aviso, o servidor sabe qual é e não a usa na estimativa.</td></tr>
<tr><td>A condutividade é medida a cada 13 s, e não a cada 10 s</td><td>Nó da condutividade</td><td>O nó do pH mede a cada 10 s. Com 10 s nos dois, a medida da condutividade cairia sempre no mesmo ponto do ciclo do pH: ou nunca atrapalharia, ou atrapalharia todas as leituras por horas. Com 13 s ela cai cada vez num ponto diferente.</td></tr>
</table>
<p>Como 13 e 10 não têm divisor comum, a posição da medida da condutividade dentro do ciclo do pH avança 3 s a cada vez e só se repete depois de 130 s. O trecho que o servidor descarta dura {br(descarte_s, 2)} s (o aviso mais as folgas), menos que os 3 s do avanço: por isso nunca caem duas leituras de pH seguidas.</p>

<h2>12. O programa do nó da condutividade</h2>
<p>O programa é o <code>06d_tds_esp32_telemetria_so_tds.ino</code>, do repositório <code>claudin-rob</code> (pasta <code>aula-agua/codigo</code>). Os trechos abaixo são os que mudaram.</p>

<h3>12.1 Os ajustes</h3>
<pre>{trecho(INO_06D, "const int PINO_TDS = 34;", "const uint32_t INTERVALO_MS")}</pre>
<table class="txt">
<tr><th style="width:34%">Constante</th><th>O que faz</th></tr>
<tr><td><code>PINO_ALIMENTACAO_TDS = 32</code></td><td>O pino que alimenta o sensor. Em nível alto ele entrega os 3,3 V; em nível baixo, 0 V. O sensor consome de 3 a 6 mA, que um pino do ESP32 fornece.</td></tr>
<tr><td><code>DESLIGAR_TDS_ENTRE_LEITURAS</code></td><td>Com <code>true</code>, o sensor só é ligado na medida. Com <code>false</code>, fica ligado sempre, como no programa antigo (serve para comparar).</td></tr>
<tr><td><code>ESPERA_TDS_LIGADO_MS = 800</code></td><td>Tempo entre ligar o sensor e começar a ler. A medida da Seção 14 mostrou que {br(S['t99'] / 1000, 1)} s bastariam; os 0,8 s ficaram, com folga.</td></tr>
<tr><td><code>AVISO_ANTES_DE_LIGAR_MS = 150</code></td><td>Antecedência do aviso. A mensagem precisa chegar ao servidor antes da leitura de pH que será atrapalhada.</td></tr>
<tr><td><code>TEMPO_AVISADO_MS</code></td><td>O tempo que vai escrito no aviso: antecedência, espera e medida (30 amostras a cada 5 ms), com folga. Dá 1150 ms.</td></tr>
<tr><td><code>INTERVALO_MS = 13000</code></td><td>Uma medida a cada 13 s.</td></tr>
</table>

<h3>12.2 A leitura: liga, espera, lê e desliga</h3>
<pre>{trecho(INO_06D, "// Condutividade a 25 C, em uS/cm, pela curva do fabricante", "return ce / (1.0")}
}}</pre>
<p>O liga e desliga fica dentro da função de leitura, e não no <code>loop()</code>, porque a ferramenta de calibração pela USB também lê o sensor por essa função. Assim o sensor nunca fica ligado fora de uma medida.</p>

<h3>12.3 O laço principal: avisa, mede e publica</h3>
<pre>{trecho(INO_06D, "void loop() {", "no.publicar(\"tds\"")}
}}</pre>
<table class="txt">
<tr><th style="width:42%">Linha</th><th>O que faz</th></tr>
<tr><td><code>no.aCada(INTERVALO_MS)</code></td><td>Verdadeiro uma vez a cada 13 s, e só depois de o relógio do nó estar acertado pelo servidor.</td></tr>
<tr><td><code>no.publicar("tds-ligado", TEMPO_AVISADO_MS, "ms")</code></td><td>O aviso: “a partir de agora, o sensor fica ligado por 1150 ms”. A hora da mensagem é a hora do aviso.</td></tr>
<tr><td><code>delay(AVISO_ANTES_DE_LIGAR_MS)</code></td><td>Espera 0,15 s para o aviso chegar ao servidor.</td></tr>
<tr><td><code>calibracao.ler("condutividade")</code></td><td>Chama a função da Seção 12.2 (liga, espera, lê, desliga) e aplica a reta de calibração.</td></tr>
<tr><td><code>no.publicar("tensao", ...)</code> e as seguintes</td><td>Publicam a tensão, a condutividade e os sólidos dissolvidos, como antes.</td></tr>
</table>

<h3>12.4 A conferência ao ligar</h3>
<pre>{trecho(INO_06D, "pinMode(PINO_ALIMENTACAO_TDS, OUTPUT);", "#endif")}</pre>
<p>Com o sensor desligado a saída fica em 0 V (o ESP32 lê 0,14 V, o piso do conversor). Se a leitura vier acima disso com o pino desligado, o fio <code>+</code> não está no GPIO 32, e o programa avisa no Monitor Serial. Foi esse o caso na primeira gravação (Seção 14).</p>

<h2>13. O servidor: a leitura feita com o sensor ligado fica fora da estimativa</h2>
<p>O servidor grava o aviso como qualquer leitura. Um módulo novo, <code>servidor/src/interferencia.js</code>, guarda os trechos avisados e responde se uma leitura caiu dentro de algum deles.</p>

<h3>13.1 A regra e as folgas</h3>
<pre>{trecho(SERVIDOR / "src/interferencia.js", "// Para cada grandeza filtrada, o marcador", "export const MARCADORES")}</pre>
<p>Uma leitura de pH feita no instante <i>t</i> é descartada se existe um aviso do mesmo projeto com</p>
<p class="formula">hora do aviso − {C.ANTES_MS} ms ≤ <i>t</i> ≤ hora do aviso + duração avisada + {C.DEPOIS_MS} ms.</p>
<p>As folgas cobrem a diferença entre os relógios dos dois nós, que são acertados pelo servidor a cada 15 minutos, e a duração da própria medida de pH (0,15 s, com a hora marcada no fim).</p>

<h3>13.2 Os trechos avisados</h3>
<pre>{trecho(SERVIDOR / "src/interferencia.js", "export function criarJanelas", "// Para o histórico")}</pre>
<p><code>registrar</code> guarda cada aviso como um trecho de início e fim. Uma duração absurda é limitada a 10 s, para que um nó com defeito não esconda o pH inteiro. <code>cobre</code> responde se uma leitura caiu em algum trecho.</p>

<h3>13.3 No filtro: pular a leitura</h3>
<pre>{trecho(SERVIDOR / "src/filtro.js", "// Leitura descartada: não entra na estimativa", "return resposta(t, valor, false, true);")}
}}</pre>
<p>A leitura pulada não entra na estimativa, na medida do ruído nem no detector de degrau. A resposta traz a estimativa que já existia e a marca <code>descartada</code>. A leitura bruta continua gravada no banco.</p>

<h3>13.4 Na chegada de cada mensagem</h3>
<pre>{trecho(SERVIDOR / "src/servidor.js", "// O aviso chega antes de o sensor ligar", "if (filtrada) io.emit")}
}}</pre>
<p>O histórico e o CSV usam a mesma regra: o servidor busca no banco os avisos do período e refaz o filtro com eles. Na aba “pH com redução de ruído” a leitura descartada aparece como uma cruz, e o CSV ganhou a coluna <code>descartada</code>. O módulo tem 6 testes automáticos; os 44 testes do servidor passam.</p>

<h2>14. Ensaios da correção</h2>

<div class="entrada">
<h3><span class="hora">14h23 a 14h36</span>Diagnóstico pela serial: o fio <code>+</code> ainda no 3V3 e o zumbido de 60 Hz</h3>
<p><b class="rot">Feito.</b> O ESP32 do <code>no13</code> foi ligado à USB do computador do servidor. Foi gravado nele um programa de diagnóstico (<code>06e_tds_tempo_de_resposta.ino</code>), que liga o sensor pelo GPIO 32, anota a saída e desliga.</p>
<p><b class="rot">Observado.</b> Com o GPIO 32 desligado o sensor continuava respondendo: o fio <code>+</code> estava no 3V3, como previsto pelo programa <code>06d</code> antigo. Lida a cada 10 ms, a saída não era estável: ia de 142 a cerca de 1.000 mV, num desenho que se repetia a cada 50 ms. Ligado à USB do computador, a posição da sonda nesse momento não foi anotada.</p>
<p><b class="rot">Leitura.</b> Uma oscilação de 60 Hz lida 100 vezes por segundo aparece como se tivesse 40 Hz, e foi essa a frequência medida (39,9 Hz, com correlação de 0,96 entre leituras afastadas de 50 ms). É o zumbido da rede elétrica, captado pela sonda. Os programas dos nós já tiram a média de 30 amostras em 150 ms, que são 9 ciclos da rede, e por isso a leitura publicada não o mostra. O programa de diagnóstico passou a anotar médias de 50 ms, que são 3 ciclos.</p>
</div>

<div class="entrada">
<h3><span class="hora">14h40</span>Fio <code>+</code> no GPIO 32; resposta do sensor na água mineral</h3>
<p><b class="rot">Feito.</b> O fio <code>+</code> do sensor passou do 3V3 para o pino D32. Sonda parada no copo de água mineral.</p>
<p><b class="rot">Observado.</b> Com o pino desligado a saída ficou em 142 mV, o piso do conversor do ESP32. Com o pino ligado subiu para {br(M['estavel'], 0)} mV e estabilizou em {br(M['t99'] / 1000, 2)} s. Ao desligar, voltou ao piso em menos de 0,1 s.</p>
<p><b class="rot">Leitura.</b> O programa passou a ligar e desligar o sensor de fato. A água mineral tem pouca condutividade e a saída fica colada no piso do conversor: não serve para medir o tempo de resposta.</p>
</div>

<div class="entrada">
<h3><span class="hora">14h46</span>Resposta do sensor na solução da horta</h3>
<p><b class="rot">Feito.</b> A sonda foi posta num copo com solução tirada do balde, parada, com o ESP32 ainda na USB.</p>
<p><b class="rot">Observado.</b> Média de {len(sorted(C.solucao.ciclo.unique())[3:])} ciclos, depois de a sonda se acomodar: {br(S['aos50'] / 1000, 2)} V aos 0,05 s, {br(S['aos100'] / 1000, 2)} V aos 0,1 s, {br(S['aos200'] / 1000, 2)} V aos 0,2 s, {br(S['aos800'] / 1000, 2)} V aos 0,8 s e {br(S['estavel'] / 1000, 2)} V entre 2 e 3 s (Figura 5). Ao desligar, {br(S['depois_100'] / 1000, 2)} V depois de 0,1 s e {br(S['depois_1000'] / 1000, 2)} V depois de 1 s. Dentro de cada janela de 50 ms a saída ainda variava cerca de {br(C.zumbido_solucao, 0)} mV entre a menor e a maior amostra.</p>
<p><b class="rot">Leitura.</b> A saída chega a 99% do valor final em {br(S['t99'] / 1000, 1)} s. Os 0,8 s de espera do programa são quatro vezes isso. A descida é mais lenta que a subida, o que justifica a folga depois do fim avisado. A variação dentro da janela é o zumbido de 60 Hz, também presente na solução.</p>
</div>
<figure><img src="figuras/f5-resposta-do-sensor.png" alt="Saída do sensor ao ligar e ao desligar">
<figcaption>Figura 5. Saída do sensor de condutividade ao ser ligado (em 0 s) e desligado (em 3 s), na solução da horta e na água mineral.</figcaption></figure>

<div class="entrada">
<h3><span class="hora">14h47 a 14h49</span>Alimentação pelo 3V3 e pelo GPIO 32</h3>
<p><b class="rot">Feito.</b> Sem mexer na sonda nem no copo, o fio <code>+</code> foi do D32 para o 3V3, ficou cerca de 30 s e voltou para o D32. A calibração da condutividade tinha sido feita com o sensor no 3V3.</p>
<p><b class="rot">Observado.</b> No GPIO 32, antes: de {br(gpio_antes.min() / 1000, 3)} a {br(gpio_antes.max() / 1000, 3)} V. No 3V3: de {br(v3.min() / 1000, 3)} a {br(v3.max() / 1000, 3)} V. No GPIO 32, depois: de {br(gpio_depois.min() / 1000, 3)} a {br(gpio_depois.max() / 1000, 3)} V (Figura 6). A leitura caiu devagar durante todo o ensaio, {br(abs(A['queda_por_ciclo']), 1)} mV por ciclo. Em todos os ciclos no GPIO 32, a leitura aos 0,8 s e a leitura estável diferiram em no máximo {br(A['aos800_menos_estavel'], 0)} mV.</p>
<p><b class="rot">Leitura.</b> Descontada a queda, a leitura no 3V3 ficou {br(abs(A['diferenca_mv']), 0)} mV {'abaixo' if A['diferenca_mv'] < 0 else 'acima'} da do GPIO 32, ou {br(abs(A['diferenca_pct']), 1)}%. É menos que a variação entre ciclos vizinhos. A reta de calibração continua valendo. São só {len(v3)} ciclos no 3V3; a queda lenta é provavelmente a solução mudando de temperatura no copo.</p>
</div>
<figure><img src="figuras/f6-3v3-e-gpio32.png" alt="Saída do sensor alimentado pelo GPIO 32 e pelo 3V3">
<figcaption>Figura 6. Saída estável do sensor em cada ciclo de medida, com o fio de alimentação no GPIO 32 e no 3V3.</figcaption></figure>

<div class="entrada">
<h3><span class="hora">{hm(R['entrada'])}</span>Ensaio final: as duas sondas no balde, sensor ligado só na medida</h3>
<p><b class="rot">Feito.</b> O programa definitivo foi gravado no <code>no13</code>. O nó voltou para o balde, com a fonte dele, e a sonda de condutividade entrou na solução às {hms(R['entrada'])}, junto com a de pH (presa, bomba ligada). Nada foi mexido até {hm(R['fim'])}.</p>
<p><b class="rot">Observado no pH.</b> Em {R['n']} leituras ({br(R['minutos'], 0)} minutos), o pH lido teve mediana de {br(R['ph_juntas'])}, e a estimativa do filtro ficou entre {br(R['estimativa_min'])} e {br(R['estimativa_max'])}. Com a sonda de pH sozinha no balde, das 14h10 às 14h42, a mediana tinha sido {br(R['ph_sozinha'])} ({R['n_sozinha']} leituras). O filtro não marcou {'nenhum degrau' if R['degraus'] == 0 else str(R['degraus']) + ' degrau(s)'} (Figura 7).</p>
<p><b class="rot">Observado no descarte.</b> O nó publicou {R['avisos']} avisos, um a cada {br(R['intervalo_s'], 1)} s. O servidor descartou {R['descartadas']} leituras de pH ({br(100 * R['fracao'], 0)}%, uma em cada {um_em}), {'nunca duas seguidas' if R['seguidas'] == 0 else str(R['seguidas']) + ' vezes duas seguidas'}. As descartadas tiveram mediana {br(abs(R['desvio_descartadas']))} pH {'abaixo' if R['desvio_descartadas'] < 0 else 'acima'} das aceitas; a mais afastada ficou a {br(R['maior_desvio_descartadas'])} (Figura 8). {R['n_pegou']} leituras foram feitas com o sensor ligado, e {'todas' if R['pegou_e_aceita'] == 0 else 'todas menos ' + str(R['pegou_e_aceita'])} foram descartadas.</p>
<p><b class="rot">Observado na condutividade.</b> {mil(R['cond'])} µS/cm de mediana ({R['cond_n']} leituras, de {mil(R['cond_min'])} a {mil(R['cond_max'])}), com {br(R['tensao_cond'])} V na saída do sensor.</p>
<p><b class="rot">Observado no ruído.</b> Espalhamento de {br(R['esp_juntas'], 0)} mV de mediana, contra {br(R['esp_sozinha'], 0)} mV com a sonda de pH sozinha; ruído de uma leitura de {br(R['ruido_juntas'])} pH, contra {br(R['ruido_sozinha'])}.</p>
<p><b class="rot">Observado logo depois de o sensor desligar.</b> As {R['n_logo_depois']} leituras aceitas nos 4 s seguintes ao trecho descartado tiveram mediana de {br(R['ph_logo_depois'])}; as outras {R['n_restantes']} aceitas, {br(R['ph_restantes'])}. {'Uma leitura aceita saiu longe das outras: ' + br(R['afastada_ph']) + ' às ' + hms(R['afastada_hora']) + ', ' + br(R['afastada_fase_s'], 1) + ' s depois do aviso, com espalhamento de ' + br(R['afastada_esp'], 0) + ' mV. A estimativa do filtro ficou em ' + br(R['afastada_estimativa']) + '.' if R['n_afastadas'] == 1 else str(R['n_afastadas']) + ' leituras aceitas saíram a mais de 0,5 pH das outras.'}</p>
<p><b class="rot">Leitura.</b> Com o sensor de condutividade ligado só na medida, o pH lido com as duas sondas no balde é o mesmo da sonda de pH sozinha. As leituras que pegaram o sensor ligado não saíram deslocadas de forma visível: o efeito de 1 s de sensor ligado é muito menor que o do sensor sempre ligado, que de manhã levou minutos para chegar a 3 pH. O descarte, portanto, age como proteção, e não como a correção principal. O ruído não mudou.</p>
<p>Há um sinal fraco de efeito logo depois de o sensor desligar: as leituras desses segundos ficaram {br(abs(R['ph_restantes'] - R['ph_logo_depois']))} pH {'abaixo' if R['ph_logo_depois'] < R['ph_restantes'] else 'acima'} das outras, e a leitura afastada caiu nesse trecho. Com {R['n_logo_depois']} leituras e ruído de {br(R['ruido_juntas'])} pH por leitura, a diferença é de cerca de dois erros-padrão: não dá para afirmar. Um ensaio mais longo decide se a folga depois do aviso deve aumentar.</p>
</div>
<figure><img src="figuras/f7-antes-e-depois-da-correcao.png" alt="pH e tensão do nó da condutividade antes e depois da correção">
<figcaption>Figura 7. O pH lido das 13h20 às {hm(R['fim'])}. Na primeira faixa cinza o sensor de condutividade estava no balde e ligado o tempo todo; na segunda, no balde e ligado só na medida. Entre as duas, a tensão do nó da condutividade mostra os ensaios feitos com a sonda num copo, fora do balde.</figcaption></figure>
<figure><img src="figuras/f8-ph-por-fase.png" alt="pH lido conforme o instante no ciclo do sensor de condutividade">
<figcaption>Figura 8. Cada leitura de pH do ensaio final, pelo tempo entre o aviso do nó da condutividade e a leitura. A faixa roxa é onde a leitura de pH foi feita com o sensor ligado; a cinza, o trecho que o servidor descarta.</figcaption></figure>

<h2>15. Resultado da correção</h2>
<table class="txt">
<tr><th style="width:40%">Pergunta</th><th style="width:14%">Resposta</th><th>Medida</th></tr>
<tr><td>Ligar o sensor só na medida acaba com o deslocamento do pH?</td><td><span class="sim">Sim</span></td><td>pH de {br(R['ph_juntas'])} com as duas sondas no balde e de {br(R['ph_sozinha'])} com a de pH sozinha. Com o sensor sempre ligado: de 8,5 a 10,9.</td></tr>
<tr><td>A espera de 0,8 s basta para o sensor responder?</td><td><span class="sim">Sim</span></td><td>99% do valor final em {br(S['t99'] / 1000, 1)} s, na solução da horta.</td></tr>
<tr><td>Os 3,3 V de um pino do ESP32 bastam para alimentar o sensor?</td><td><span class="sim">Sim</span></td><td>Diferença de {br(abs(A['diferenca_pct']), 1)}% para o pino de 3,3 V.</td></tr>
<tr><td>A leitura de pH feita com o sensor ligado sai errada?</td><td><span class="aberta">Não se viu</span></td><td>{R['n_pegou']} leituras nessa condição, com mediana a {br(abs(R['desvio_pegou']))} pH das outras. São poucas; o descarte fica como proteção.</td></tr>
<tr><td>A condutividade continua certa?</td><td><span class="aberta">Parece</span></td><td>{mil(R['cond'])} µS/cm no balde. Às 14h, com o sensor sempre ligado, lia de 2.041 a 2.102, e às 12h50, 1.690: a leitura muda com a posição da sonda, e o valor não foi conferido com o medidor manual.</td></tr>
</table>

<h3>O que a correção custa</h3>
<ul>
<li>O servidor deixa de usar cerca de uma leitura de pH em cada {um_em}. A estimativa do filtro não perde qualidade visível: a faixa de 95% ficou em ±{br(2 * float(C.juntas.incerteza.median()))} pH.</li>
<li>A condutividade passa a ter uma leitura a cada 13 s, e não a cada 10 s. É a única exceção ao intervalo padrão do catálogo de tópicos.</li>
<li>O nó da condutividade publica uma mensagem a mais por medida.</li>
</ul>

<h3>O que continua em aberto</h3>
<ul>
<li><b>O ruído do pH no balde.</b> O zumbido de 60 Hz visto na saída do sensor de condutividade é o principal suspeito: o balde tem a bomba ligada à tomada. Falta medir a sonda de pH a cada 10 ms no balde e repetir com a bomba fora da tomada.</li>
<li><b>A calibração do pH</b>, que erra de 0,25 a 0,5 para baixo (Parte 1).</li>
<li><b>Um ensaio longo.</b> Este durou {br(R['minutos'], 0)} minutos. Vale conferir em 24 horas se o pH se mantém, quantas leituras são descartadas e se as leituras feitas logo depois de o sensor desligar saem mesmo um pouco abaixo das outras. Se saírem, a folga <code>depoisMs</code> do servidor deve aumentar.</li>
<li><b>A condutividade contra o medidor manual</b>, com o sensor já ligado pelo GPIO 32.</li>
<li><b>O nó <code>horta/no1</code></b>, que lê o pH e a condutividade no mesmo ESP32, não foi ensaiado. Nele o próprio programa lê o pH com o sensor de condutividade desligado.</li>
</ul>
"""
