// Testes do descarte das leituras atrapalhadas por outro sensor (src/interferencia.js).
// Rode com "npm test", na pasta servidor/.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { criarFiltro, filtrarSerie } from '../src/filtro.js';
import { INTERFERENCIAS, MARCADORES, criarDescarte, criarJanelas } from '../src/interferencia.js';

const REGRA = { antesMs: 300, depoisMs: 700 };
const T0 = 1_800_000_000_000;

test('o pH tem regra de interferência, e o marcador dela é "tds-ligado"', () => {
  assert.equal(INTERFERENCIAS.ph.marcador, 'tds-ligado');
  assert.ok(MARCADORES.has('tds-ligado'));
  assert.ok(!MARCADORES.has('ph'));
});

test('a leitura é coberta do aviso até o fim avisado, com as folgas', () => {
  const janelas = criarJanelas();
  janelas.registrar(T0, 1150); // ligado de T0 a T0 + 1150
  assert.equal(janelas.cobre(T0 - 301, REGRA), false, 'antes da folga');
  assert.equal(janelas.cobre(T0 - 300, REGRA), true, 'na folga de antes');
  assert.equal(janelas.cobre(T0 + 600, REGRA), true, 'no meio');
  assert.equal(janelas.cobre(T0 + 1150 + 700, REGRA), true, 'na folga de depois');
  assert.equal(janelas.cobre(T0 + 1150 + 701, REGRA), false, 'depois da folga');
});

test('aviso inválido não cria trecho, e duração absurda é limitada a 10 s', () => {
  const janelas = criarJanelas();
  janelas.registrar(T0, 0);
  janelas.registrar(T0, -5);
  janelas.registrar(NaN, 1000);
  assert.equal(janelas.quantas, 0);
  janelas.registrar(T0, 3_600_000);
  assert.equal(janelas.cobre(T0 + 9_000, REGRA), true);
  assert.equal(janelas.cobre(T0 + 11_000, REGRA), false);
});

test('ao vivo, os avisos antigos são esquecidos', () => {
  const janelas = criarJanelas({ guardarMs: 60_000 });
  for (let i = 0; i < 100; i++) janelas.registrar(T0 + i * 13_000, 1150);
  assert.ok(janelas.quantas <= 6, `guardou ${janelas.quantas}`);
  assert.equal(janelas.cobre(T0 + 99 * 13_000 + 500, REGRA), true);
});

test('pular: a estimativa não muda e a resposta vem marcada', () => {
  const filtro = criarFiltro();
  assert.equal(filtro.pular(T0, 9.5), null, 'sem estimativa ainda');
  for (let i = 0; i < 30; i++) filtro.atualizar(T0 + i * 10_000, 7.1);
  const antes = filtro.atualizar(T0 + 300_000, 7.1);
  const pulada = filtro.pular(T0 + 310_000, 9.8);
  assert.equal(pulada.descartada, true);
  assert.equal(pulada.bruto, 9.8);
  assert.equal(pulada.filtrado, antes.filtrado);
  assert.equal(filtro.ultimoT, T0 + 300_000, 'a hora da última aceita não avança');
  const depois = filtro.atualizar(T0 + 320_000, 7.1);
  assert.equal(depois.descartada, false);
  assert.ok(Math.abs(depois.filtrado - 7.1) < 1e-9);
  assert.equal(filtro.pular(T0 + 320_000, 9.8), null, 'fora de ordem');
});

test('série com o TDS ligado a cada 13 s: as leituras atrapalhadas saem e a estimativa fica no lugar', () => {
  // pH de 7,1 lido a cada 10 s; o TDS avisa a cada 13 s e fica ligado 1,15 s.
  // A leitura de pH feita com ele ligado sai 2,5 acima.
  const marcadores = [];
  for (let t = T0 + 3_000; t < T0 + 3_600_000; t += 13_000) marcadores.push({ t, valor: 1150 });
  const ligado = (t) => marcadores.some((m) => t >= m.t && t <= m.t + m.valor + 200);
  const pontos = [];
  for (let t = T0; t < T0 + 3_600_000; t += 10_000) pontos.push({ t, valor: ligado(t) ? 9.6 : 7.1 });
  const atrapalhadas = pontos.filter((p) => p.valor > 9).length;
  assert.ok(atrapalhadas > 20, `só ${atrapalhadas} leituras atrapalhadas: o teste não testa nada`);

  const saida = filtrarSerie(pontos, {}, criarDescarte(marcadores, REGRA));
  const descartadas = saida.filter((p) => p.descartada);
  assert.ok(descartadas.length >= atrapalhadas, 'toda leitura atrapalhada foi descartada');
  assert.ok(descartadas.length / saida.length < 0.2, `descartou ${descartadas.length} de ${saida.length}`);
  assert.ok(saida.every((p) => p.descartada || p.bruto < 8), 'nenhuma atrapalhada foi aceita');
  // Nunca duas seguidas: 13 s e 10 s não coincidem duas vezes em fila.
  assert.ok(saida.every((p, i) => !(p.descartada && saida[i + 1]?.descartada)), 'duas descartadas seguidas');
  for (const p of saida.slice(30)) assert.ok(Math.abs(p.filtrado - 7.1) < 1e-6, `estimativa ${p.filtrado}`);
  assert.equal(saida.filter((p) => p.degrau).length, 0);

  // Sem o descarte, o corte do filtro segura a maior parte de cada leitura
  // atrapalhada, mas não tudo: a estimativa é empurrada sempre para o mesmo lado.
  const semDescarte = filtrarSerie(pontos);
  const maiorErro = Math.max(...semDescarte.slice(30).map((p) => p.filtrado - 7.1));
  assert.ok(maiorErro > 0.01, `sem descarte o maior erro foi ${maiorErro}`);
});
