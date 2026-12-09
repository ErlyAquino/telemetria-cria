// Avisos repetidos no registro viram um resumo por minuto.
//
// Com o InfluxDB fora do ar, cada lote de leituras falha e tenta de novo várias
// vezes por segundo. Um aviso por tentativa encheu o registro do sistema em
// 09/12/2026: foram 2,2 milhões de linhas em quatro horas e meia, gravadas
// justamente no disco que já estava cheio (decisoes/2026-12-09-banco-no-disco-do-projeto.md).
//
// O primeiro aviso sai na hora. Os seguintes são só contados e, ao fim de cada
// intervalo, sai uma linha com o total. Sem avisos novos, nada mais é escrito.

export function criarAvisoResumido({ resumir, intervaloMs = 60000, escrever = console.error }) {
  let relogio = null;
  let vezes = 0;
  let soma = 0;
  let ultimo = '';

  function fecharIntervalo() {
    relogio = null;
    if (vezes === 0) return;
    escrever(resumir({ vezes, soma, ultimo, segundos: Math.round(intervaloMs / 1000) }));
    vezes = 0;
    soma = 0;
    abrirIntervalo();
  }

  function abrirIntervalo() {
    relogio = setTimeout(fecharIntervalo, intervaloMs);
    // O resumo pendente não segura o processo na hora de desligar.
    relogio.unref?.();
  }

  // texto: a linha do aviso; valor: quantidade somada no resumo (linhas, por
  // exemplo); detalhe: o que o resumo cita como exemplo (a mensagem de erro).
  return function avisar(texto, { valor = 0, detalhe = '' } = {}) {
    if (relogio === null) {
      escrever(texto);
      abrirIntervalo();
      return;
    }
    vezes += 1;
    soma += valor;
    ultimo = detalhe;
  };
}
