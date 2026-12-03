// Testes da redução de ruído (src/filtro.js). Rode com "npm test", na pasta servidor/.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { criarFormatador } from '../src/csv.js';
import { criarFiltro, filtrarSerie, ruidoDasDiferencas } from '../src/filtro.js';

// Gerador de números aleatórios com semente, para o teste dar sempre o mesmo resultado.
function criarAleatorio(semente) {
  let a = semente >>> 0;
  const uniforme = () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
  // Ruído normal de média 0 e desvio-padrão 1 (Box-Muller).
  return () => Math.sqrt(-2 * Math.log(1 - uniforme())) * Math.cos(2 * Math.PI * uniforme());
}

// Série de leituras a cada 10 s: nivel(i) + ruído normal de desvio-padrão "ruido".
function serie(n, nivel, ruido, semente = 1) {
  const normal = criarAleatorio(semente);
  return Array.from({ length: n }, (_, i) => ({ t: 1_800_000_000_000 + i * 10_000, valor: nivel(i) + ruido * normal() }));
}

function desvioPadrao(valores) {
  const media = valores.reduce((s, v) => s + v, 0) / valores.length;
  return Math.sqrt(valores.reduce((s, v) => s + (v - media) ** 2, 0) / (valores.length - 1));
}

test('nível constante: o ruído cai pelo menos cinco vezes e a média não se desloca', () => {
  const saida = filtrarSerie(serie(2000, () => 7.7, 0.13)).slice(200); // sem os minutos iniciais
  const filtrados = saida.map((p) => p.filtrado);
  const media = filtrados.reduce((s, v) => s + v, 0) / filtrados.length;
  assert.ok(desvioPadrao(filtrados) < 0.13 / 5, `desvio-padrão da saída: ${desvioPadrao(filtrados)}`);
  assert.ok(Math.abs(media - 7.7) < 0.01, `média da saída: ${media}`);
  assert.equal(saida.filter((p) => p.degrau).length, 0, 'não deve ver degrau em ruído puro');
});

test('a incerteza informada cobre o erro real em pelo menos 95% das leituras', () => {
  const saida = filtrarSerie(serie(3000, () => 6.2, 0.1, 7)).slice(200);
  const dentro = saida.filter((p) => Math.abs(p.filtrado - 6.2) <= 2 * p.incerteza).length;
  assert.ok(dentro / saida.length >= 0.95, `cobertura: ${dentro / saida.length}`);
});

test('o ruído é medido nas próprias leituras', () => {
  for (const ruido of [0.05, 0.13]) {
    const saida = filtrarSerie(serie(600, () => 7, ruido, 3));
    const medido = saida.at(-1).ruido;
    assert.ok(Math.abs(medido - ruido) / ruido < 0.25, `ruído ${ruido}: medido ${medido}`);
  }
});

test('degrau de 0,3: detectado, e a estimativa chega ao novo patamar em três minutos', () => {
  const saida = filtrarSerie(serie(1200, (i) => (i < 600 ? 7.7 : 8.0), 0.13, 5));
  const depois = saida.slice(600, 700);
  assert.ok(depois.some((p) => p.degrau), 'o detector deve marcar o degrau');
  const aos3min = saida[600 + 18];
  assert.ok(Math.abs(aos3min.filtrado - 8.0) < 0.1, `três minutos depois: ${aos3min.filtrado}`);
  // Um filtro de Kalman sem o detector estaria, a essa altura, a menos da metade do caminho.
  const semDetector = filtrarSerie(serie(1200, (i) => (i < 600 ? 7.7 : 8.0), 0.13, 5), { limiar: Infinity });
  assert.ok(semDetector[600 + 18].filtrado < 7.9, `sem detector: ${semDetector[600 + 18].filtrado}`);
});

test('pico isolado de 2 unidades quase não move a estimativa', () => {
  const pontos = serie(800, () => 7.7, 0.13, 9);
  pontos[500].valor += 2;
  const saida = filtrarSerie(pontos);
  assert.ok(Math.abs(saida[500].filtrado - saida[499].filtrado) < 0.03, `salto: ${saida[500].filtrado - saida[499].filtrado}`);
  assert.equal(saida.slice(495, 520).filter((p) => p.degrau).length, 0, 'um pico não é degrau');
});

test('leitura fora de ordem é ignorada', () => {
  const filtro = criarFiltro();
  assert.ok(filtro.atualizar(1000, 7));
  assert.ok(filtro.atualizar(11000, 7.1));
  assert.equal(filtro.atualizar(11000, 7.2), null);
  assert.equal(filtro.atualizar(5000, 7.2), null);
  assert.equal(filtro.ultimoT, 11000);
});

test('ruidoDasDiferencas: 1,4826 x mediana dos desvios, dividido pela raiz de 2', () => {
  // Mediana 0; desvios absolutos 0, 1, 1, 2, 2: mediana 1.
  assert.ok(Math.abs(ruidoDasDiferencas([-2, -1, 0, 1, 2]) - 1.4826 / Math.SQRT2) < 1e-12);
});

test('CSV da série filtrada: colunas e casas decimais', () => {
  const csv = criarFormatador({ formato: 'br', fusoHorario: 'America/Recife' });
  assert.equal(csv.cabecalhoDoFiltro(), '﻿data_hora;projeto;no;grandeza;bruto;filtrado;incerteza;ruido;degrau;descartada;t_ms\r\n');
  const linha = csv.linhaDoFiltro({
    t: Date.UTC(2026, 11, 2, 17, 0, 0),
    projeto: 'teste',
    no: 'no12',
    grandeza: 'ph',
    bruto: 7.786016,
    filtrado: 7.7412345,
    incerteza: 0.0151,
    ruido: 0.07,
    degrau: false,
    descartada: true,
  });
  assert.equal(linha, '2026-12-02 14:00:00;teste;no12;ph;7,786016;7,7412;0,0151;0,0700;0;1;1796230800000\r\n');
});
