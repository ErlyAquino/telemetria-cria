// Passa o filtro do servidor (servidor/src/filtro.js) por uma série, fora do servidor.
// É o que o gerar_relatorio.py usa, para a análise rodar o mesmo código do painel.
//
// Uso:  node filtrar.mjs '{"limiar": 10}' < entrada.csv > saida.csv
//   entrada: linhas "t_ms,valor" (sem cabeçalho), em ordem de hora
//   saída:   t_ms,bruto,filtrado,incerteza,ruido,degrau
// O primeiro argumento, opcional, troca parâmetros do filtro (JSON).
import { readFileSync } from 'node:fs';
import { filtrarSerie } from '../../servidor/src/filtro.js';

const parametros = JSON.parse(process.argv[2] ?? '{}');
const pontos = readFileSync(0, 'utf8')
  .trim()
  .split('\n')
  .map((linha) => linha.split(','))
  .map(([t, valor]) => ({ t: Number(t), valor: Number(valor) }));

const linhas = filtrarSerie(pontos, parametros).map((p) =>
  [p.t, p.bruto, p.filtrado, p.incerteza, p.ruido, p.degrau ? 1 : 0].join(','),
);
process.stdout.write(`t_ms,bruto,filtrado,incerteza,ruido,degrau\n${linhas.join('\n')}\n`);
