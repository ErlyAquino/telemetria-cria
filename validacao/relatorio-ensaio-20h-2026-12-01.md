# Relatório de validação

Período: de 01/12/2026, 15:34:00 a 02/12/2026, 11:34:00 (20,0 h). Projetos: teste. Gerado em 02/12/2026, 12:06:44 por `npm run relatorio`, na pasta `servidor/`.

> **Resultado preliminar:** o período tem menos de 24 h. O teste de aceitação exige 24 h de operação contínua.

## Resumo

| Critério | Exigido | Medido | Resultado |
| --- | --- | --- | --- |
| 1. Perda de pacotes | menos de 1% | 0,00% (0 de 78.745); veja os avisos | **verificar** |
| 2. Latência | menos de 2 s no percentil 95 | p95 161 ms; mediana 60 ms; máxima 311 ms; medidas insuficientes | pendente |
| 3. Exatidão do pH | ±0,2 | não informado | pendente |
| 4. Exatidão da condutividade | ±5% | não informado | pendente |
| 5. Disponibilidade do servidor | pelo menos 95% | 99,92% (2.400 janelas de 30 s) | **atende** |
| 6. Reuso | até 30 min | não informado | pendente |

"Verificar" quer dizer que há números, mas algo nos dados pede a análise de uma pessoa (veja os avisos). "Pendente" quer dizer que faltam dados para decidir.

## Avisos

- teste/no10: a primeira leitura chegou 6 min depois do início do período.
- teste/no10: passou 10 min seguidos sem nenhuma leitura.

## 1. Perda de pacotes

Em cada boot de cada nó, as leituras esperadas são todas as de `seq` do menor ao maior. No primeiro boot de um nó, o menor é o primeiro `seq` que chegou, porque o boot pode ter começado antes do período; nos boots seguintes, que começaram dentro do período, o menor é 1. As que faltam foram perdidas.

| Nó | Boot | seq | Primeira e última leitura | Recebidas | Esperadas | Perdidas | Perda | Lacunas no seq |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| teste/no6 | 6 | 54323 a 61522 | 01/12/2026, 15:34:01 a 02/12/2026, 11:33:52 | 7.200 | 7.200 | 0 | 0,00% | — |
| teste/no7 | 30 | 51136 a 58335 | 01/12/2026, 15:34:01 a 02/12/2026, 11:33:52 | 7.200 | 7.200 | 0 | 0,00% | — |
| teste/no8 | 13 | 106339 a 120414 | 01/12/2026, 15:34:00 a 02/12/2026, 11:33:51 | 14.076 | 14.076 | 0 | 0,00% | — |
| teste/no10 | 4 | 1155 a 1394 | 01/12/2026, 15:39:33 a 02/12/2026, 11:29:35 | 240 | 240 | 0 | 0,00% | — |
| teste/no11 | 6 | 1570 a 8764 | 01/12/2026, 15:34:09 a 02/12/2026, 11:33:50 | 7.195 | 7.195 | 0 | 0,00% | — |
| teste/no12 | 3 | 24226 a 45825 | 01/12/2026, 15:34:09 a 02/12/2026, 11:33:59 | 21.600 | 21.600 | 0 | 0,00% | — |
| teste/no13 | 5 | 496 a 21729 | 01/12/2026, 15:34:08 a 02/12/2026, 11:33:58 | 21.234 | 21.234 | 0 | 0,00% | — |

As leituras perdidas no fim de um boot, logo antes de um reinício, não deixam lacuna e não entram na conta.

## 2. Latência

Medida pelo painel aberto com `?medir=1`: a hora em que o servidor recebe o aviso de que o ponto foi desenhado, menos o `t` da leitura. Leituras que esperaram na fila do nó ficam de fora. Atrasos acima de 60 s entram como 60 s.

- Amostras: 485, de 78.745 leituras ao vivo no período (0,6% medidas).
- Mediana: 60 ms; percentil 95: 161 ms; percentil 99: 244 ms; máxima: 311 ms.
- Abaixo de 2 s: 100,0% das medidas.
- **Medidas insuficientes para decidir:** o painel precisa medir pelo menos 90% das leituras ao vivo, em todas as horas do período. Horas sem nenhuma medida: 01/12/2026, 16:34:00; 01/12/2026, 17:34:00; 01/12/2026, 18:34:00; 01/12/2026, 19:34:00; 01/12/2026, 20:34:00; 01/12/2026, 21:34:00; 01/12/2026, 22:34:00; 01/12/2026, 23:34:00; 02/12/2026, 00:34:00; 02/12/2026, 01:34:00; 02/12/2026, 02:34:00; 02/12/2026, 03:34:00; 02/12/2026, 04:34:00; 02/12/2026, 05:34:00; 02/12/2026, 06:34:00; 02/12/2026, 07:34:00; 02/12/2026, 08:34:00; 02/12/2026, 09:34:00; 02/12/2026, 10:34:00.

## 3 e 4. Exatidão do pH e da condutividade

- pH: não informado em `validacao/medidas-manuais.json`.
- Condutividade: não informado em `validacao/medidas-manuais.json`.

## 5. Disponibilidade do servidor

O período foi dividido em 2.400 janelas de 30 s. Cada janela vale a fração das suas consultas ao `/saude` que responderam 200; janela sem consulta vale zero. Foram 2.398 consultas no período.

| Início | Fim | Duração | Motivo |
| --- | --- | --- | --- |
| 01/12/2026, 15:34:00 | 01/12/2026, 15:34:30 | 30 s | sem verificação (verificador parado ou sem rede) |
| 01/12/2026, 23:18:00 | 01/12/2026, 23:18:30 | 30 s | sem verificação (verificador parado ou sem rede) |

## 6. Reuso

Não informado em `validacao/medidas-manuais.json`.

## Como este relatório foi feito

- Perda e latência: consultas ao InfluxDB (medidas `leitura` e `latencia_painel`) no período.
- Disponibilidade: arquivos do verificador (`npm run disponibilidade`).
- pH, condutividade e reuso: medidas registradas pela equipe em `validacao/medidas-manuais.json`.
- Os números exigidos são os do plano de trabalho. A latência é avaliada no percentil 95 (veja `decisoes/2026-10-18-latencia-no-percentil-95.md`).
