# Ensaio de 20 h: caderno

- Início: 01/12/2026 15h34 (primeira consulta do verificador de disponibilidade). Fim previsto: 02/12/2026 11h34.
- Verificador: `servidor/ferramentas/verificar-disponibilidade.js`, no próprio servidor, a cada 30 s; saída em `validacao/dados/`.
- Servidor no ar desde 30/11/2026 16h48, por `npm start`.
- Painel com `?medir=1` aberto no servidor às 15h35 para medir a latência.

## Nós no início

| Nó | Estado | Grandezas | Boot |
| --- | --- | --- | --- |
| `teste/no6` | online | mq2 | 6 |
| `teste/no7` | online | co2 | 30 |
| `teste/no8` | online | temperatura, umidade | 13 |
| `teste/no9` | desconhecido | ciclo, falhas-co2, falhas-dht, volta | - |
| `teste/no10` | online | fotos, pendentes | 4 |
| `teste/no11` | online | temperatura | 6 |
| `teste/no12` | online | tensao, ruido, ph | 3 |
| `teste/no13` | online | condutividade, tds, tensao | 5 |

## Intervenções

- 01/12 ~15h16: 1 L de água mineral no reservatório da hidroponia, antes do início (ver `validacao/calibracao-condutividade-2026-12-01`).
