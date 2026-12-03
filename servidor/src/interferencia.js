// Leituras feitas enquanto outro sensor atrapalhava a medida.
//
// O sensor de condutividade (TDS Meter) aplica tensão na solução. Enquanto ele
// está ligado, a sonda de pH que está na mesma água lê de 2 a 3 unidades acima
// (validacao/interferencia-ph-condutividade-2026-12-03). Por isso o nó da
// condutividade liga o sensor só na hora da medida e avisa antes de ligar:
//
//   cria/{projeto}/{no}/tds-ligado   { "valor": 1150, "unidade": "ms", "t": ... }
//
// A mensagem diz: "a partir de t, o sensor fica ligado por 1150 ms". Este módulo
// guarda esses trechos e responde se uma leitura caiu dentro de algum deles. O
// filtro de redução de ruído (filtro.js) não usa as leituras que caíram: a
// estimativa fica como estava e a leitura sai marcada como descartada.
//
// Vale para o projeto inteiro: supõe-se que as sondas de um projeto estão no
// mesmo reservatório. No projeto "teste", com bancadas separadas, o custo é
// descartar à toa cerca de uma leitura de pH em cada dez.
//
// Tudo aqui é função pura: sem rede nem banco (testes em test/interferencia.test.js).

// Para cada grandeza filtrada, o marcador que a atrapalha e as folgas:
//   antesMs   folga antes do aviso, para a diferença entre os relógios dos nós;
//   depoisMs  folga depois do fim avisado: a medida de pH leva 0,15 s e a hora
//             dela é a do fim da medida; o resto é diferença de relógio e o
//             tempo de a sonda de pH voltar ao normal.
export const INTERFERENCIAS = Object.freeze({
  ph: Object.freeze({ marcador: 'tds-ligado', antesMs: 300, depoisMs: 700 }),
});

// Grandezas que são marcadores, e não medidas.
export const MARCADORES = new Set(Object.values(INTERFERENCIAS).map((r) => r.marcador));

// Um aviso com duração absurda (nó com defeito) não pode esconder o pH inteiro.
const MAIOR_DURACAO_MS = 10_000;

// Guarda os trechos avisados de um projeto. Mantém só os recentes: ao vivo, uma
// leitura nunca é comparada com um aviso de minutos atrás.
export function criarJanelas({ guardarMs = 5 * 60 * 1000 } = {}) {
  let janelas = []; // { inicio, fim }, em ordem de chegada

  return {
    // Aviso recebido: o sensor fica ligado de t até t + duracaoMs.
    registrar(t, duracaoMs) {
      if (!Number.isFinite(t) || !(duracaoMs > 0)) return;
      janelas.push({ inicio: t, fim: t + Math.min(duracaoMs, MAIOR_DURACAO_MS) });
      const limite = t - guardarMs;
      if (janelas[0].fim < limite) janelas = janelas.filter((j) => j.fim >= limite);
    },
    // A leitura feita em t caiu num trecho avisado (com as folgas da regra)?
    cobre(t, { antesMs, depoisMs }) {
      return janelas.some((j) => t >= j.inicio - antesMs && t <= j.fim + depoisMs);
    },
    get quantas() {
      return janelas.length;
    },
  };
}

// Para o histórico: devolve a função descartar(t) de uma série inteira, a partir
// dos avisos do período (marcadores = [{ t, valor }], valor em ms).
export function criarDescarte(marcadores, regra) {
  const janelas = criarJanelas({ guardarMs: Infinity });
  for (const { t, valor } of marcadores) janelas.registrar(t, valor);
  return (t) => janelas.cobre(t, regra);
}
