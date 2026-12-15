// Redução de ruído de uma série de leituras (usada no pH).
//
// Tudo aqui é função pura: recebe a hora e o valor de cada leitura e devolve a
// estimativa. Não fala com a rede nem com o banco; os testes estão em
// test/filtro.test.js. O motivo da escolha do método está em
// decisoes/2026-12-02-filtro-de-ruido-do-ph-no-servidor.md.
//
// O método é um filtro de Kalman de uma dimensão (item 1), com três acréscimos
// (itens 2 a 4):
//
//   1. Kalman. A estimativa é uma média que se corrige a cada leitura:
//        estimativa nova = estimativa anterior + ganho x (leitura - estimativa anterior)
//      O ganho vai de 0 a 1 e sai da comparação entre duas incertezas: a da
//      estimativa (P) e a do ruído de uma leitura (R). Estimativa incerta: ganho
//      alto, a leitura pesa muito. Estimativa firme: ganho baixo, a leitura pesa pouco.
//      Entre uma leitura e outra, P cresce um pouco (q por segundo), porque o
//      valor verdadeiro pode ter mudado.
//
//   2. Ruído medido na hora. R não é fixo: sai das diferenças entre leituras
//      vizinhas, nas últimas "janelaDoRuido" leituras. O nível verdadeiro quase
//      não muda em 10 s, então a diferença entre duas leituras seguidas é quase
//      só ruído. Usa-se a mediana dos desvios, que não se deixa levar por picos.
//
//   3. Corte de picos. A surpresa de uma leitura (o quanto ela se afasta da
//      estimativa, em desvios-padrão) é limitada a "corte". Uma leitura absurda
//      puxa a estimativa tanto quanto uma leitura a 3 desvios, e não mais.
//
//   4. Detector de degrau (CUSUM). O filtro soma as surpresas seguidas para o
//      mesmo lado, descontando uma "folga" a cada leitura. Ruído ora sobe, ora
//      desce, e a soma volta a zero. Se o nível mudou de verdade, a soma cresce;
//      ao passar do "limiar", o filtro recomeça do novo patamar, a partir da
//      mediana das últimas leituras. Sem isso, um filtro que alisa bem levaria
//      mais de 10 minutos para acompanhar um degrau.
//
// O filtro tira o ruído aleatório. Não corrige erro de calibração, deriva da
// sonda nem interferência: o que ele entrega é a melhor estimativa do que o
// sensor está lendo, e não a garantia do pH verdadeiro da solução.

export const PARAMETROS_PADRAO = Object.freeze({
  // Quanto o valor verdadeiro pode variar em uma hora (desvio-padrão), sem
  // contar os degraus, de que o detector cuida. Maior: acompanha mais rápido e
  // alisa menos.
  variacaoPorHora: 0.07,
  // Leituras usadas para medir o ruído (90 leituras a cada 10 s: 15 minutos).
  janelaDoRuido: 90,
  // Com menos diferenças do que isto, vale o ruído inicial.
  minimoParaMedirRuido: 12,
  // Desvio-padrão do ruído de uma leitura antes de haver dados para medi-lo.
  ruidoInicial: 0.13,
  // Piso do ruído medido: leituras repetidas (sensor travado) dariam ruído zero.
  ruidoMinimo: 0.01,
  // Limite da surpresa de uma leitura, em desvios-padrão.
  corte: 3,
  // CUSUM: folga descontada a cada leitura e limiar da soma, em desvios-padrão.
  folga: 0.5,
  limiar: 10,
  // Leituras usadas para recomeçar depois de um degrau (mediana delas).
  leiturasNoRecomeco: 5,
  // Um intervalo maior que este entre duas leituras conta como este.
  intervaloMaximoS: 600,
});

// Grandezas que ganham a série com redução de ruído, cada uma com seus
// parâmetros. Os valores acima estão em unidades de pH: para filtrar outra
// grandeza, acrescente uma linha com variacaoPorHora, ruidoInicial e ruidoMinimo
// na unidade dela (por exemplo, em µS/cm para a condutividade).
export const PARAMETROS_POR_GRANDEZA = Object.freeze({
  ph: PARAMETROS_PADRAO,
});

function mediana(valores) {
  const v = [...valores].sort((a, b) => a - b);
  const meio = v.length >> 1;
  return v.length % 2 ? v[meio] : (v[meio - 1] + v[meio]) / 2;
}

// Desvio-padrão do ruído de uma leitura, a partir das diferenças entre leituras
// vizinhas. 1,4826 x mediana dos desvios estima o desvio-padrão de uma
// distribuição normal; a diferença de duas leituras tem raiz de 2 vezes o ruído de uma.
export function ruidoDasDiferencas(diferencas) {
  const centro = mediana(diferencas);
  const desvios = diferencas.map((d) => Math.abs(d - centro));
  return (1.4826 * mediana(desvios)) / Math.SQRT2;
}

// Cria um filtro para uma série. Chame atualizar(t, valor) a cada leitura, em
// ordem de hora (t em milissegundos). Devolve:
//   { t, bruto, filtrado, incerteza, ruido, degrau, descartada }
// incerteza é o desvio-padrão da estimativa; ruido, o desvio-padrão medido de
// uma leitura; degrau diz se o detector recomeçou nesta leitura.
// Uma leitura fora de ordem (t igual ou anterior ao da última) devolve null.
//
// Para uma leitura que não merece confiança (feita enquanto outro sensor
// atrapalhava a medida: veja interferencia.js), chame pular(t, valor) no lugar
// de atualizar: a estimativa não muda e a resposta vem com descartada: true.
export function criarFiltro(parametros = {}) {
  const p = { ...PARAMETROS_PADRAO, ...parametros };
  const q = p.variacaoPorHora ** 2 / 3600; // variância acrescentada por segundo

  let x = null; // estimativa
  let P = 0; // variância da estimativa
  let R = p.ruidoInicial ** 2; // variância do ruído de uma leitura
  let tAnterior = 0;
  let valorAnterior = 0;
  let somaAcima = 0; // CUSUM das surpresas para cima
  let somaAbaixo = 0; // e para baixo
  const diferencas = [];
  const ultimas = [];

  function resposta(t, valor, degrau, descartada = false) {
    return { t, bruto: valor, filtrado: x, incerteza: Math.sqrt(P), ruido: Math.sqrt(R), degrau, descartada };
  }

  // Leitura descartada: não entra na estimativa, na medida do ruído nem no
  // detector de degrau. O tempo que passou é contado na próxima leitura aceita.
  // Antes da primeira leitura aceita não há estimativa a devolver.
  function pular(t, valor) {
    if (x === null || t <= tAnterior) return null;
    return resposta(t, valor, false, true);
  }

  function atualizar(t, valor) {
    if (x === null) {
      x = valor;
      P = R;
      tAnterior = t;
      valorAnterior = valor;
      ultimas.push(valor);
      return resposta(t, valor, false);
    }
    if (t <= tAnterior) return null;

    // Previsão: o tempo passou, a estimativa fica um pouco mais incerta.
    const dt = Math.min((t - tAnterior) / 1000, p.intervaloMaximoS);
    tAnterior = t;
    P += q * dt;

    // Ruído das leituras, medido nas diferenças entre vizinhas.
    diferencas.push(valor - valorAnterior);
    valorAnterior = valor;
    if (diferencas.length > p.janelaDoRuido) diferencas.shift();
    ultimas.push(valor);
    if (ultimas.length > p.leiturasNoRecomeco) ultimas.shift();
    if (diferencas.length >= p.minimoParaMedirRuido) {
      R = Math.max(ruidoDasDiferencas(diferencas), p.ruidoMinimo) ** 2;
    }

    // Correção: a surpresa da leitura, em desvios-padrão, limitada pelo corte.
    const S = P + R;
    const desvio = Math.sqrt(S);
    const surpresa = (valor - x) / desvio;
    const limitada = Math.max(-p.corte, Math.min(p.corte, surpresa));
    const ganho = P / S;
    const peso = surpresa === 0 ? 1 : limitada / surpresa; // 1 quando não houve corte
    x += ganho * limitada * desvio;
    P *= 1 - ganho * peso;

    // Detector de degrau.
    somaAcima = Math.max(0, somaAcima + limitada - p.folga);
    somaAbaixo = Math.max(0, somaAbaixo - limitada - p.folga);
    let degrau = false;
    if (somaAcima > p.limiar || somaAbaixo > p.limiar) {
      x = mediana(ultimas);
      P = R;
      somaAcima = 0;
      somaAbaixo = 0;
      degrau = true;
    }
    return resposta(t, valor, degrau);
  }

  return {
    atualizar,
    pular,
    parametros: p,
    // Hora da última leitura aceita (0 antes da primeira).
    get ultimoT() {
      return tAnterior;
    },
  };
}

// Passa o filtro por uma série inteira: pontos = [{ t, valor }], em ordem de hora.
// descartar(t) diz se a leitura feita em t deve ser pulada (interferencia.js).
export function filtrarSerie(pontos, parametros = {}, descartar = () => false) {
  const filtro = criarFiltro(parametros);
  const saida = [];
  for (const { t, valor } of pontos) {
    const r = descartar(t) ? filtro.pular(t, valor) : filtro.atualizar(t, valor);
    if (r) saida.push(r);
  }
  return saida;
}
