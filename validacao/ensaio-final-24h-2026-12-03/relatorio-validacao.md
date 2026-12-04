# Relatório de validação

Período: de 03/12/2026, 15:30:00 a 04/12/2026, 13:37:00 (22,1 h). Projetos: teste. Gerado em 04/12/2026, 13:37:32 por `npm run relatorio`, na pasta `servidor/`.

> **Resultado preliminar:** o período tem menos de 24 h. O teste de aceitação exige 24 h de operação contínua.

## Resumo

| Critério | Exigido | Medido | Resultado |
| --- | --- | --- | --- |
| 1. Perda de pacotes | menos de 1% | 0,00% (0 de 72.673); veja os avisos | **verificar** |
| 2. Latência | menos de 2 s no percentil 95 | p95 153 ms; mediana 67 ms; máxima 2,28 s; medidas insuficientes | pendente |
| 3. Exatidão do pH | ±0,2 | não informado | pendente |
| 4. Exatidão da condutividade | ±5% | não informado | pendente |
| 5. Disponibilidade do servidor | pelo menos 95% | 99,92% (2.654 janelas de 30 s) | **atende** |
| 6. Reuso | até 30 min | não informado | pendente |

"Verificar" quer dizer que há números, mas algo nos dados pede a análise de uma pessoa (veja os avisos). "Pendente" quer dizer que faltam dados para decidir.

## Avisos

- teste/no8: a primeira leitura chegou 1312 min depois do início do período.
- teste/no10: a primeira leitura chegou 10 min depois do início do período.
- teste/no10: a última leitura chegou 7 min antes do fim do período.
- teste/no10: passou 70 min seguidos sem nenhuma leitura.

## 1. Perda de pacotes

Em cada boot de cada nó, as leituras esperadas são todas as de `seq` do menor ao maior. No primeiro boot de um nó, o menor é o primeiro `seq` que chegou, porque o boot pode ter começado antes do período; nos boots seguintes, que começaram dentro do período, o menor é 1. As que faltam foram perdidas.

| Nó | Boot | seq | Primeira e última leitura | Recebidas | Esperadas | Perdidas | Perda | Lacunas no seq |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| teste/no6 | 6 | 71579 a 79540 | 03/12/2026, 15:30:03 a 04/12/2026, 13:36:54 | 7.962 | 7.962 | 0 | 0,00% | — |
| teste/no7 | 30 | 68392 a 76353 | 03/12/2026, 15:30:03 a 04/12/2026, 13:36:53 | 7.962 | 7.962 | 0 | 0,00% | — |
| teste/no8 | 14 | 1 a 182 | 04/12/2026, 13:21:32 a 04/12/2026, 13:36:52 | 182 | 182 | 0 | 0,00% | — |
| teste/no10 | 4 | 1585 a 1810 | 03/12/2026, 15:39:38 a 04/12/2026, 13:29:38 | 226 | 226 | 0 | 0,00% | — |
| teste/no11 | 6 | 18813 a 26771 | 03/12/2026, 15:30:01 a 04/12/2026, 13:36:52 | 7.959 | 7.959 | 0 | 0,00% | — |
| teste/no12 | 4 | 26755 a 50640 | 03/12/2026, 15:30:03 a 04/12/2026, 13:36:54 | 23.886 | 23.886 | 0 | 0,00% | — |
| teste/no13 | 10 | 667 a 25162 | 03/12/2026, 15:30:08 a 04/12/2026, 13:36:49 | 24.496 | 24.496 | 0 | 0,00% | — |

As leituras perdidas no fim de um boot, logo antes de um reinício, não deixam lacuna e não entram na conta.

## 2. Latência

Medida pelo painel aberto com `?medir=1`: a hora em que o servidor recebe o aviso de que o ponto foi desenhado, menos o `t` da leitura. Leituras que esperaram na fila do nó ficam de fora. Atrasos acima de 60 s entram como 60 s.

- Amostras: 66.117, de 72.673 leituras ao vivo no período (91,0% medidas).
- Mediana: 67 ms; percentil 95: 153 ms; percentil 99: 221 ms; máxima: 2,28 s.
- Abaixo de 2 s: 100,0% das medidas.
- **Medidas insuficientes para decidir:** o painel precisa medir pelo menos 90% das leituras ao vivo, em todas as horas do período. Horas sem nenhuma medida: 04/12/2026, 12:30:00.

## 3 e 4. Exatidão do pH e da condutividade

- pH: não informado em `validacao/medidas-manuais.json`.
- Condutividade: não informado em `validacao/medidas-manuais.json`.

## 5. Disponibilidade do servidor

O período foi dividido em 2.654 janelas de 30 s. Cada janela vale a fração das suas consultas ao `/saude` que responderam 200; janela sem consulta vale zero. Foram 2.652 consultas no período.

| Início | Fim | Duração | Motivo |
| --- | --- | --- | --- |
| 03/12/2026, 19:02:00 | 03/12/2026, 19:02:30 | 30 s | sem verificação (verificador parado ou sem rede) |
| 04/12/2026, 10:17:00 | 04/12/2026, 10:17:30 | 30 s | sem verificação (verificador parado ou sem rede) |

## 6. Reuso

Não informado em `validacao/medidas-manuais.json`.

## Como este relatório foi feito

- Perda e latência: consultas ao InfluxDB (medidas `leitura` e `latencia_painel`) no período.
- Disponibilidade: arquivos do verificador (`npm run disponibilidade`).
- pH, condutividade e reuso: medidas registradas pela equipe em `validacao/medidas-manuais.json`.
- Os números exigidos são os do plano de trabalho. A latência é avaliada no percentil 95 (veja `decisoes/2026-10-18-latencia-no-percentil-95.md`).
