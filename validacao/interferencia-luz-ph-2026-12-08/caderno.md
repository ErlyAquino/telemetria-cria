# Caderno de laboratório: a luz de cultivo desloca a leitura do pH

**Data:** 08/12/2026, das 07h47 às 07h57
**Local:** horta do Espaço CRIA
**Nó afetado:** `teste/no12` (pH)
**Registro:** feito às 08h00, logo depois do aviso da coordenação, com os dados que o servidor já tinha gravado.

## 1. O que aconteceu

**Relato da coordenação:** as luzes de cultivo de espectro completo (*full spectrum*) da horta foram ligadas e a leitura do pH diminuiu nos minutos em que ficaram acesas.

**O que os dados mostram:** a tensão da sonda de pH subiu 0,22 V de uma leitura para a outra às 07h47min15 e voltou ao nível anterior às 07h57min15. Nesse intervalo de dez minutos o pH lido caiu de 7,39 para 6,15. A solução não foi mexida: condutividade e temperatura não acompanham o salto.

## 2. Horários

Os horários de ligar e desligar foram tirados das leituras, não de anotação feita na hora. A coordenação pode confirmar ou corrigir.

| Hora | Evento | Fonte |
| --- | --- | --- |
| 07h37min49 | Foto da horta com a iluminação normal da sala | `servidor/imagens/teste/no10/2026-12-08/07-37-49.jpg` |
| 07h47min05 | Última leitura no nível anterior: 2,517 V | `dados/leituras-no12.csv` |
| 07h47min15 | Primeira leitura deslocada: 2,712 V. As duas seguintes: 2,774 V e 2,796 V | idem |
| 07h47min50 | Foto da horta visivelmente mais clara que a das 07h37 | `.../07-47-50.jpg` |
| 07h57min05 | Última leitura deslocada: 2,634 V | `dados/leituras-no12.csv` |
| 07h57min15 | Volta: 2,551 V. Vinte segundos depois, 2,510 V | idem |
| 07h57min52 | Foto de novo com a iluminação normal, com uma pessoa ao lado do suporte da lâmpada | `.../07-57-52.jpg` |

O nó publica uma leitura a cada 10 s. Cada salto coube num único intervalo entre leituras.

## 3. Números

Medianas das leituras brutas de cada período. O pH é o da reta de referência do módulo, sem calibração com tampões: vale como comparação entre os períodos, não como valor absoluto.

| Grandeza | Antes (07h20 a 07h47, 163 leituras) | Luz ligada (07h47 a 07h57, 60 leituras) | Depois (07h57 a 08h01, 21 leituras) |
| --- | --- | --- | --- |
| Tensão da sonda de pH | 2,485 V | 2,705 V (de 2,632 a 2,807) | 2,502 V |
| pH lido | 7,39 | 6,15 (de 5,57 a 6,56) | 7,29 |
| Ruído do pH (espalhamento das 30 amostras) | 236 mV | 231 mV | 134 mV |
| Condutividade (`no13`) | 1.586 µS/cm | 1.590 µS/cm | 1.587 µS/cm |
| Temperatura da solução (`no11`) | 28,81 °C | 28,75 °C | 28,56 °C |

- **Tamanho do efeito:** +0,22 V na tensão, o que a reta do módulo converte em −1,24 pH.
- **Forma:** degrau. Nos três primeiros minutos a tensão ficou em 2,74 V (pH 5,95); nos sete seguintes assentou em 2,70 V (pH 6,20).
- **Volta:** em cerca de 20 s. Três minutos e meio depois, a tensão ainda estava 0,017 V acima do nível anterior (pH 0,10 abaixo). São só 21 leituras: não dá para dizer se a diferença permanece.
- **Ruído:** não aumentou com a luz ligada. O deslocamento é um nível novo e estável, não uma oscilação. O valor menor depois de desligar (134 mV) vem de poucas leituras e precisa ser conferido.
- **Condutividade:** variou 0,25%, dentro do que já oscilava antes (de 1.579 a 1.592 µS/cm).
- **Temperatura:** caiu cerca de 0,3 °C entre 07h47 e 08h00 e continuou caindo depois de a luz apagar. Não tem a forma de degrau do pH; a causa não foi investigada.

## 4. O que isso muda

- **Leitura de pH com a luz acesa não vale.** O erro é de 1,2 pH.
- **O filtro do servidor não corrige.** Ele reduz o ruído de uma leitura para a outra; um nível deslocado por dez minutos passa inteiro (ver `decisoes/2026-12-02-filtro-de-ruido-do-ph-no-servidor.md`).
- **A calibração com tampões deve ser feita com a luz apagada**, ou repetida nas duas condições, enquanto a causa não for conhecida.
- **Não há outro salto igual desde 04/12.** Nas medianas de 10 minutos da tensão, de 04/12 às 13h até hoje às 07h47, o único outro salto maior que 0,06 V é o da troca da solução (04/12, entre 13h50 e 14h00). Uma luz ligada por menos de cinco minutos poderia não aparecer nessa conta.
- **A leitura logo depois da troca da solução fica em dúvida.** Em 04/12 a tensão foi de 2,53 V para 2,69 V (pH de 7,13 para cerca de 6,25), um salto do mesmo tamanho do de hoje. Naquele dia a tensão não voltou de uma vez: desceu aos poucos, até 2,42 V às 06h de 05/12, o que parece mais com a solução e a sonda assentando do que com uma lâmpada sendo desligada. Se a luz estava acesa em 04/12 por volta das 13h57, vale anotar na seção 8 do caderno do ensaio final.

## 5. O que não se sabe

A causa do deslocamento não foi testada. Duas hipóteses, ambas minhas e sem verificação:

1. **Elétrica:** a fonte da lâmpada interfere no circuito da sonda, que é de impedância muito alta, pelo ar, pela tomada ou pela própria solução.
2. **Óptica:** a luz forte age sobre a sonda.

O que distingue as duas, com a solução parada e anotando a hora de cada passo:

| Passo | O que fazer | O que indica |
| --- | --- | --- |
| 1 | Ligar e desligar a lâmpada três vezes, 3 minutos em cada estado | Se o salto se repete e de que tamanho |
| 2 | Lâmpada ligada, com a sonda e o balde cobertos por material opaco | Se o salto continua, não é a luz na sonda |
| 3 | Lâmpada ligada, virada para longe da horta, na mesma tomada | Se o salto continua, é elétrico |
| 4 | Lâmpada ligada em outra tomada, longe da fonte do `no12` | Se o salto some, entra pela alimentação |

## 6. O que falta anotar (a preencher pela coordenação)

- Modelo e potência da lâmpada, e se a fonte fica no próprio suporte: _a preencher_
- Distância da lâmpada até o balde, a sonda de pH e o `no12`: _a preencher_
- Tomada ou régua em que a lâmpada e o `no12` estão ligados: _a preencher_
- Hora exata em que a luz foi ligada e desligada (para conferir com 07h47min15 e 07h57min15): _a preencher_
- Se foi a primeira vez que a luz ficou acesa com os sensores ligados: _a preencher_

## 7. Dados

`dados/leituras-no11.csv`, `leituras-no12.csv` e `leituras-no13.csv`: leituras brutas de 07h01 a 08h01, baixadas do painel às 08h01.

```bash
curl -s "http://localhost:3000/api/exportar.csv?projeto=teste&no=no12&horas=1&formato=internacional" > dados/leituras-no12.csv
```

As três fotos citadas na seção 2 ficam em `servidor/imagens/teste/no10/2026-12-08/`.
