# Ensaio final da Rede de Telemetria do Espaço CRIA

**Início:** 03/12/2026, 15h30 · **Fim previsto:** 04/12/2026, 15h30 · **Fim real:** 04/12/2026, 13h37 (22 h 07 min)

O ensaio foi planejado para 24 horas e encerrado antes, por decisão da coordenação, para a troca da solução do reservatório. O resultado está na seção 7 e, completo, em `relatorio-ensaio-final-2026-12-03.pdf`.

Este caderno registra o ensaio final do servidor da telemetria. A pergunta do ensaio é uma só: **o sistema funciona sem intervenção por 24 horas?** Os nós publicam, o servidor recebe, grava no banco e mostra no painel, e o que se mede é quanto disso chega, em quanto tempo e por quanto tempo o servidor fica no ar.

A exatidão das medidas (calibração do pH e da condutividade) fica fora deste ensaio, por decisão da coordenação: é assunto para os próximos projetos.

## 1. O que o ensaio mede

| Critério do plano de trabalho | Exigido | Como é medido neste ensaio |
| --- | --- | --- |
| 1. Perda de pacotes | menos de 1% | Pela numeração das leituras (`seq` e `boot`) de cada nó, no banco |
| 2. Latência | menos de 2 s no percentil 95 | Pelo painel aberto com `?medir=1`, que avisa o servidor quando desenha cada ponto |
| 5. Disponibilidade do servidor | pelo menos 95% | Pelo verificador, que consulta o `/saude` a cada 30 s |
| 3. Exatidão do pH, 4. Exatidão da condutividade e 6. Reuso | ±0,2; ±5%; até 30 min | **Não medidos neste ensaio.** Dependem de medidas manuais e sairão como "pendente" no relatório |

## 2. Como o sistema estava no início

### Servidor

| Item | Estado às 15h30 |
| --- | --- |
| Computador | `professor-erly`, com suspensão e bloqueio de tela desligados |
| Programa | `servidor/` na versão do commit `a7b21b1` (ramo `ensaio-ph-e-calibracao-condutividade`, já mesclado no `main` em `756fd33`) |
| Como roda | Serviço do usuário `telemetria-servidor.service` (systemd), com reinício automático. No ar desde 15h22min02, sem reinícios |
| Banco, broker e relógio | InfluxDB, Mosquitto e chrony ativos |
| Leituras recebidas desde 15h22 | 439, nenhuma inválida |
| Disco do sistema (`/`) | 97% cheio, com 2,1 GB livres |

### Nós

| Nó | Sensor | Grandezas | Boot | Estado às 15h30 |
| --- | --- | --- | --- | --- |
| `teste/no6` | MQ-2 | `mq2` | 6 | publicando a cada 10 s |
| `teste/no7` | MH-Z19C | `co2` | 30 | publicando a cada 10 s |
| `teste/no10` | ESP32-CAM | `fotos`, `pendentes` | 4 | publicando a cada 10 min |
| `teste/no11` | DS18B20 | `temperatura` | 6 | publicando a cada 10 s |
| `teste/no12` | PH-4502C | `ph`, `tensao`, `ruido` | 4 | publicando a cada 10 s |
| `teste/no13` | TDS Meter | `tds-ligado`, `tensao`, `condutividade`, `tds` | 10 | publicando a cada 13 s |
| `teste/no8` | DHT22 | `temperatura`, `umidade` | – | **desligado:** sem leituras desde a madrugada de 03/12. Não entra no ensaio |

As sondas de pH e de condutividade estão juntas no balde da horta, com a bomba ligada. O nó da condutividade roda o programa novo, que liga o sensor só durante a medida e avisa o servidor antes (`validacao/interferencia-ph-condutividade-2026-12-03/`). O estado completo de cada nó no início está em `estado-dos-nos-no-inicio.json`, e o do servidor, em `saude-no-inicio.json`.

### Instrumentos de medida

| Instrumento | Como está |
| --- | --- |
| Verificador de disponibilidade | `npm run disponibilidade -- --url http://localhost:3000`, rodando desde 01/12, 15h34, no mesmo computador do servidor. Grava em `validacao/dados/disponibilidade-AAAA-MM-DD.jsonl` |
| Painel que mede a latência | Janela própria do Chrome, aberta às 15h22 em `http://localhost:3000/?medir=1`, no mesmo computador. Até 15h30: 403 medidas, mediana de 64 ms, percentil 95 de 147 ms, máxima de 245 ms |

## 3. Limitações conhecidas antes de começar

- **O verificador e o painel de latência estão no mesmo computador do servidor.** O roteiro (`validacao/README.md`) pede outro computador. Se o computador do servidor desligar, o verificador para junto; as janelas sem consulta contam como zero, então a queda aparece na disponibilidade. A latência medida não inclui a rede entre o servidor e outro aparelho.
- **Todos os nós são do projeto `teste`.** O relatório precisa da opção `--projetos teste`.
- **A câmera publica a cada 10 minutos.** O relatório avisa quando um nó passa mais de 5 minutos sem leituras, e por isso o critério 1 deve sair como "verificar" mesmo sem perda. Foi assim no ensaio de 20 horas.
- **O disco do sistema está quase cheio.** Se encher, o banco para de gravar.
- **O nó `teste/no8` está desligado.**
- **Seis nós, e não dez.** O plano de trabalho fala em dez nós e oito grandezas; o ensaio é feito com o que está montado.

## 4. Regras durante as 24 horas

- Não mexer nos nós, nas sondas, na bomba nem no computador do servidor.
- Não fechar nem minimizar a janela "Telemetria do Espaço CRIA" que mede a latência.
- Qualquer intervenção entra na tabela abaixo, com a hora.

## 5. Intervenções e ocorrências

| Hora | O que aconteceu |
| --- | --- |
| 03/12, 15h21 | **Antes do início.** O servidor, que rodava num terminal, foi parado e religado no mesmo terminal (cerca de 15 s fora do ar) |
| 03/12, 15h22 | **Antes do início.** O servidor passou a rodar como serviço do usuário (mais alguns segundos fora do ar). Aberta a janela de medição da latência |
| 03/12, 15h30 | **Início do ensaio** |
| 04/12, 11h30 e 11h40 | **Ocorrência descoberta no fechamento: a janela que media a latência foi usada para navegar.** O histórico da janela mostra a página da câmera (`192.168.0.10`) aberta às 11h30min22, a aba do pH às 11h40min16 e a volta ao painel às 11h40min20, pelo endereço `index.html`, sem o `?medir=1`. A última medida de latência é de 11h40min15. A janela continuou aberta e desenhando, mas sem medir |
| 04/12, 11h41 | **Intervenção: 1 L de água adicionado ao balde da horta** (informado pela coordenação como "pouco antes das 12h"; a hora vem dos dados). A condutividade caiu de cerca de 1.925 para 1.796 µS/cm (−6,7%) entre as leituras de 11h40min40 e 11h41min20, e a temperatura da solução subiu de 25,9 para 26,4 °C no mesmo minuto. O pH passou de cerca de 7,04 para 7,12. Nenhum nó parou de publicar |
| 04/12, 13h21 | **Intervenção: nó `teste/no8` (DHT22) religado pela coordenação.** Primeira leitura às 13h21min32, boot 14, `seq` a partir de 1, publicando temperatura e umidade a cada 10 s. Estava desligado desde a madrugada de 03/12 e não fazia parte do ensaio |
| 04/12, 13h22 | **Conferência parcial (21,9 h de ensaio), sem intervenção.** (A prévia desta conferência não mostrou que a latência tinha parado de ser medida às 11h40; isso só apareceu no fechamento.) Serviço ativo desde 03/12, 15h22, sem reinícios; registro do serviço sem nenhuma mensagem; 72.144 leituras recebidas, nenhuma inválida, nenhuma falha de gravação no banco; nenhum nó reiniciou (boots iguais aos do início). Prévia do relatório: perda de 0 em 71.723 leituras, latência com percentil 95 de 153 ms e máxima de 2,28 s, verificador com 2.624 consultas, todas respondidas com 200. Disco do sistema em 98%, com 1,6 GB livres (eram 2,1 GB no início) |
| 04/12, 13h37 | **Fim do ensaio**, por decisão da coordenação, para a troca da solução do balde. Estado do servidor e dos nós gravado em `saude-no-fim.json` e `estado-dos-nos-no-fim.json` |

### O que as intervenções mudam no relatório

- **Água no balde:** não afeta os critérios medidos (perda, latência e disponibilidade). Muda os valores de condutividade, temperatura e pH a partir de 11h41 de 04/12; quem analisar essas séries deve tratar o degrau como intervenção, e não como deriva do sensor.
- **Nó `no8` religado:** ele entra no relatório com cerca de 2 h de dados, e o relatório avisa que "a primeira leitura chegou 1312 min depois do início do período". O aviso é esperado e não indica perda: a conta de perda usa só as leituras do boot 14.

### Pontos a analisar no fechamento (vistos na conferência das 13h22)

- **Duas janelas de 30 s "sem verificação"** (03/12, 19h02, e 04/12, 10h17). Não houve consulta sem resposta nem intervalo maior que 31 s entre consultas. As consultas vizinhas caíram em 19h01min59,992 e 19h02min30,012 (e em 10h16min59,990 e 10h17min30,009): o verificador consulta a cada 30 s, o instante da consulta escorregou alguns milésimos e a janela de 30 s do relatório ficou sem nenhuma consulta dentro. É efeito da conta, e não queda do servidor. Cada janela dessas tira 0,03 ponto percentual da disponibilidade.
- **Silêncios da câmera (`no10`).** Entre 17h10 de 03/12 e 01h20 de 04/12 a câmera ficou nove vezes sem publicar por 20 a 70 min, e o contador de fotos andou só 1 em cada silêncio. O `seq` não tem lacuna (224 recebidas de 224 esperadas), ou seja, a câmera não chegou a publicar nesses momentos; não é perda no servidor. A causa não foi investigada.

## 6. Como o ensaio foi fechado

Na pasta `servidor/`, com o fim real do ensaio:

```bash
npm run relatorio -- --inicio 2026-12-03T15:30 --fim 2026-12-04T13:37 --projetos teste --saida ../validacao/ensaio-final-24h-2026-12-03/relatorio-validacao.md
```

Nesta pasta, para os dados, as figuras e o PDF:

```bash
python3 exportar_dados.py
python3 gerar_relatorio.py        # precisa de pandas e matplotlib
weasyprint relatorio.html relatorio-ensaio-final-2026-12-03.pdf
```

Conferido também, antes de escrever o resultado:

- `systemctl --user show telemetria-servidor.service -p NRestarts -p ActiveEnterTimestamp`: o serviço reiniciou?
- `journalctl --user -u telemetria-servidor.service --since "2026-12-03 15:30"`: houve erro no registro do servidor?
- no painel, o número do boot de cada nó: algum nó reiniciou?
- `curl localhost:3000/saude`: leituras inválidas e falhas de gravação no banco.

## 7. Resultado

**O servidor funcionou sem intervenção por 22 h 07 min.** Recebeu e gravou as 72.673 leituras dos nós sem perder nenhuma, sem reiniciar e sem registrar erro. O ensaio vale como ensaio de 22 h, e não como o teste de aceitação de 24 h.

| Critério | Exigido | Medido | Relatório automático | Análise |
| --- | --- | --- | --- | --- |
| 1. Perda de pacotes | menos de 1% | 0,00% (0 de 72.673) | verificar | Dentro do limite. Os quatro avisos não indicam perda: o `no8` só voltou às 13h21, e a câmera publica a cada 10 min e ficou trechos da noite sem publicar |
| 2. Latência | menos de 2 s no percentil 95 | 153 ms; mediana de 67 ms; máxima de 2,28 s | pendente | Dentro do limite nas primeiras 20 h 10 min, com medida em todas as 66.117 leituras. Sem medida nas últimas 1 h 57 min |
| 5. Disponibilidade | pelo menos 95% | 99,92% (2.652 de 2.654 janelas de 30 s) | atende | Dentro do limite. As 2.652 consultas foram respondidas; as duas janelas restantes não tiveram consulta dentro delas (efeito da conta) |
| 3, 4 e 6 | ±0,2; ±5%; até 30 min | não medidos | pendente | Fora deste ensaio |

Conferências do fim, às 13h37:

- **Serviço:** ativo desde 03/12, 15h22min02, com o mesmo processo; nenhum reinício; registro sem nenhuma mensagem.
- **Servidor (`/saude`):** 73.123 leituras recebidas desde que o serviço subiu, nenhuma inválida; 139.642 linhas gravadas no banco, nenhuma descartada, nenhuma tentativa com falha.
- **Nós:** nenhum reiniciou (boots iguais aos do início).
- **Disco do sistema:** 98% cheio, com 1,6 GB livres.

O que o ensaio mostrou além do servidor:

- **pH e condutividade juntos.** Com o sensor de condutividade ligado só na medida, o pH filtrado ficou entre 7,05 e 7,18 durante todo o período, sem os degraus do ensaio de 01/12. O servidor descartou 1.224 das 7.962 leituras de pH (15,4%), nunca duas seguidas. Nas primeiras leituras aceitas depois do descarte o pH sai 0,02 abaixo do normal: a folga `depoisMs` não precisa aumentar, o que responde à dúvida deixada em `decisoes/2026-12-03-sensor-de-condutividade-ligado-so-na-medida.md`.
- **Fragilidade do painel.** A medição de latência se perde quando se navega na janela aberta com `?medir=1`, porque os links do painel não levam o parâmetro adiante.
- **Câmera.** Nove trechos de 20 a 70 min sem publicar, entre 17h09 de 03/12 e 01h19 de 04/12, sem lacuna na numeração. Causa não investigada.

Pendências que ficam: liberar espaço no disco do servidor; corrigir o painel para não perder o `?medir=1`; verificador em outro computador; calibração do pH com tampões, conferência com medidores manuais e medida do reuso (próximos projetos).

## 8. Depois do ensaio: troca da solução do reservatório (04/12, das 13h42 às 13h57)

Registro feito para servir de referência em ensaios futuros. A troca aconteceu depois do fim do ensaio (13h37) e não entra nos números da seção 7.

**O que foi feito.** A coordenação trocou toda a água do balde da horta por uma solução nutritiva nova. Os três nós da horta e a câmera ficaram desligados durante a troca e voltaram num boot novo. Os nós da sala (`no6`, `no7` e `no8`) continuaram publicando, e o servidor não parou.

| Nó | Última leitura antes | Primeira leitura depois | Boot antes → depois |
| --- | --- | --- | --- |
| `teste/no11` (temperatura da solução) | 13h42min52 | 13h57min39 | 6 → 7 |
| `teste/no12` (pH) | 13h42min54 | 13h57min42 | 4 → 5 |
| `teste/no13` (condutividade) | 13h42min53 | 13h57min42 | 10 → 11 |
| `teste/no10` (câmera) | 13h39min38 | 13h57min44 | 4 → 5 |

**Leituras dos nós, antes e depois.** Os valores de "antes" são as medianas de 13h30 a 13h42; os de "depois", as médias das leituras de 13h58 a 14h01, os três primeiros minutos da solução nova.

| Grandeza | Solução antiga | Solução nova | Observação |
| --- | --- | --- | --- |
| Condutividade | 1.793 µS/cm | 1.642 µS/cm (de 1.638 a 1.645) | Estável desde a terceira leitura. As duas primeiras deram 1.418 e 1.384 |
| pH (reta de referência do módulo, sem calibração com tampões) | 7,13 | cerca de 6,25 (leituras de 6,03 a 6,67) | Tensão da sonda de 2,53 V para 2,69 V. Poucos minutos de dados: conferir depois de estabilizar |
| Temperatura da solução | 26,1 °C | 28,2 °C, caindo (28,6 °C na primeira leitura) | A solução nova entrou mais quente que a antiga |
| Ruído do pH (espalhamento das 30 amostras) | cerca de 195 mV | cerca de 225 mV | Sem mudança clara |

**Histórico da solução antiga**, para comparação: condutividade de 1.868 µS/cm no início do ensaio (03/12, 15h30), máxima de 1.974 µS/cm, 1.925 µS/cm antes da adição de 1 L de água (04/12, 11h41) e 1.793 µS/cm depois; pH filtrado entre 7,05 e 7,18 durante todo o ensaio.

**Observação sobre os nós.** Nos boots novos de `no12` e `no13`, a primeira leitura que chegou ao servidor foi a de `seq` 3: as de `seq` 1 e 2 não chegaram. Em `no11` e `no10` a primeira foi a de `seq` 1. A causa não foi investigada. Não afeta o ensaio, que já estava encerrado.

**Nota de 08/12/2026.** Nesse dia a luz de cultivo da horta, acesa por dez minutos, deslocou a tensão da sonda de pH em +0,22 V (−1,24 pH), um salto do mesmo tamanho do que aparece acima na linha do pH. Se a luz estava acesa na hora da troca, o valor de 6,25 pode não ser da solução nova. O registro está em `validacao/interferencia-luz-ph-2026-12-08/caderno.md`.

**O que falta anotar** (a preencher pela coordenação):

- Luz de cultivo acesa ou apagada em 04/12 por volta das 13h57: _a preencher_
- Receita e marca da solução nova, e o volume colocado no balde: _a preencher_
- pH e condutividade da solução nova medidos com os medidores manuais, com a hora: _a preencher_
- Destino da solução antiga e motivo da troca: _a preencher_
