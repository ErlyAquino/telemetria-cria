import assert from 'node:assert/strict';
import { test } from 'node:test';

import { criarAvisoResumido } from '../src/avisos.js';

function preparar(t) {
  t.mock.timers.enable({ apis: ['setTimeout'] });
  const linhas = [];
  const avisar = criarAvisoResumido({
    intervaloMs: 60000,
    escrever: (linha) => linhas.push(linha),
    resumir: ({ vezes, soma, ultimo, segundos }) => `mais ${vezes} em ${segundos} s, ${soma} linhas (${ultimo})`,
  });
  return { linhas, avisar };
}

test('o primeiro aviso sai na hora', (t) => {
  const { linhas, avisar } = preparar(t);
  avisar('falha 1');
  assert.deepEqual(linhas, ['falha 1']);
});

test('os avisos seguintes viram uma linha de resumo por intervalo', (t) => {
  const { linhas, avisar } = preparar(t);
  avisar('falha 1', { valor: 3, detalhe: 'erro a' });
  for (let i = 0; i < 1000; i++) avisar('falha repetida', { valor: 2, detalhe: 'erro b' });
  assert.deepEqual(linhas, ['falha 1']);
  t.mock.timers.tick(60000);
  assert.deepEqual(linhas, ['falha 1', 'mais 1000 em 60 s, 2000 linhas (erro b)']);
});

test('enquanto as falhas continuam, sai um resumo a cada intervalo', (t) => {
  const { linhas, avisar } = preparar(t);
  avisar('falha 1');
  avisar('x', { valor: 1, detalhe: 'e1' });
  t.mock.timers.tick(60000);
  avisar('x', { valor: 5, detalhe: 'e2' });
  avisar('x', { valor: 5, detalhe: 'e3' });
  t.mock.timers.tick(60000);
  assert.deepEqual(linhas, ['falha 1', 'mais 1 em 60 s, 1 linhas (e1)', 'mais 2 em 60 s, 10 linhas (e3)']);
});

test('sem avisos novos, nada mais é escrito, e o próximo aviso sai na hora de novo', (t) => {
  const { linhas, avisar } = preparar(t);
  avisar('falha 1');
  t.mock.timers.tick(60000);
  t.mock.timers.tick(600000);
  assert.deepEqual(linhas, ['falha 1']);
  avisar('falha 2');
  assert.deepEqual(linhas, ['falha 1', 'falha 2']);
});
