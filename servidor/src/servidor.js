// Servidor da Rede de Telemetria do Espaço CRIA.
//
// Assina cria/# no broker, grava cada leitura no InfluxDB e a repassa ao painel
// em tempo real pelo Socket.IO. Também serve o painel, a exportação em CSV, a
// rota HTTP das placas Arduino e o /saude, consultado no teste de disponibilidade.
// As grandezas de PARAMETROS_POR_GRANDEZA (o pH) ganham uma série com redução de ruído.
//
// Uso, na pasta servidor/:  npm start
// Rotas e eventos: servidor/README.md.

import { mkdir } from 'node:fs/promises';
import { createRequire } from 'node:module';
import { dirname, join } from 'node:path';
import { Readable } from 'node:stream';
import { fileURLToPath } from 'node:url';
import fastifyStatic from '@fastify/static';
import Fastify from 'fastify';
import { Server } from 'socket.io';
import { conectarAssinante } from './assinante.js';
import { criarBanco } from './banco.js';
import { NOME_VALIDO, NO_VALIDO, PROJETOS_RESERVADOS, interpretarMensagem, lerLeituraHttp } from './catalogo.js';
import { lerConfig } from './config.js';
import { criarFormatador } from './csv.js';
import { criarEstado } from './estado.js';
import { PARAMETROS_POR_GRANDEZA, criarFiltro, filtrarSerie } from './filtro.js';
import { INTERFERENCIAS, MARCADORES, criarDescarte, criarJanelas } from './interferencia.js';
import {
  ARQUIVO_VALIDO,
  DIA_VALIDO,
  TAMANHO_MAXIMO_DA_IMAGEM,
  eJpeg,
  espacoLivre,
  listarImagens,
  salvarImagem,
  ultimasImagens,
} from './imagens.js';
import { criarPublicadorHttp } from './publicador-http.js';
import { percentil } from './validacao.js';

const PASTA_SERVIDOR = join(dirname(fileURLToPath(import.meta.url)), '..');
const PASTA_CHART_JS = dirname(createRequire(import.meta.url).resolve('chart.js'));
const LEITURAS_POR_ENVIO_HTTP = 1000;
const LATENCIAS_GUARDADAS = 500;
// Latências acima disso são gravadas com este valor, para os atrasos longos
// (por exemplo, leituras guardadas pelo broker num reinício) contarem acima de 2 s.
const LATENCIA_MAXIMA_GRAVADA_MS = 60000;

let config;
try {
  config = lerConfig();
} catch (erro) {
  console.error(erro.message);
  process.exit(1);
}

const banco = criarBanco(config.influx);
const estado = criarEstado({ segundosAteOfflineHttp: config.segundosAteOfflineHttp });
const publicadorHttp = criarPublicadorHttp(config.mqtt);
const app = Fastify();
const io = new Server(app.server);

const iniciadoEm = new Date();
const contadores = { recebidas: 0, invalidas: 0, recebidasPorHttp: 0 };
let mqttConectado = false;
let influxRespondendo = false;
let assinante = null;
let encerrando = false; // o servidor está parando: o banco pode já estar fechado

// Latência do critério 2: últimas medidas e quantos avisos foram recusados.
const latencias = [];
let avisosDeDesenhoRecusados = 0;
// t da última leitura enviada ao painel, por série "projeto/no/grandeza".
const ultimoTEnviado = new Map();

// Redução de ruído (src/filtro.js): um filtro por série das grandezas escolhidas.
// A série filtrada não é gravada no banco: sai sempre das leituras brutas, que
// são o registro do que o nó mediu. Ao vivo, o filtro guarda o estado na
// memória; no histórico (/api/filtrado), é recalculado a partir do banco.
const GRANDEZAS_FILTRADAS = new Set(Object.keys(PARAMETROS_POR_GRANDEZA));
const filtros = new Map();
// O histórico recalculado começa este tempo antes do pedido, para o filtro já
// chegar assentado ao primeiro ponto mostrado.
const AQUECIMENTO_DO_FILTRO_MS = 30 * 60 * 1000;
// Limite de pontos devolvidos ao gráfico do filtro.
const PONTOS_MAXIMOS_DO_FILTRO = 1500;

// Trechos em que um sensor avisou que ia atrapalhar os outros (src/interferencia.js):
// um conjunto por projeto e por marcador. O filtro pula as leituras desses trechos.
const janelas = new Map();

function janelasDe(projeto, marcador) {
  const chave = `${projeto}/${marcador}`;
  let j = janelas.get(chave);
  if (!j) {
    j = criarJanelas();
    janelas.set(chave, j);
  }
  return j;
}

// A leitura m, de uma grandeza filtrada, caiu num trecho avisado?
function interferida(m) {
  const regra = INTERFERENCIAS[m.grandeza];
  return regra !== undefined && janelasDe(m.projeto, regra.marcador).cobre(m.t, regra);
}

function filtroDa({ projeto, no, grandeza }) {
  const serie = `${projeto}/${no}/${grandeza}`;
  let filtro = filtros.get(serie);
  if (!filtro) {
    filtro = criarFiltro(PARAMETROS_POR_GRANDEZA[grandeza]);
    filtros.set(serie, filtro);
  }
  return filtro;
}

// Erros inesperados nas rotas aparecem no terminal; os de validação (400) não.
app.setErrorHandler((erro, pedido, resposta) => {
  if (!erro.statusCode || erro.statusCode >= 500) {
    console.error(`Erro em ${pedido.method} ${pedido.url}: ${erro.message}`);
  }
  resposta.send(erro);
});

// ---------------------------------------------------------------------------
// Mensagens do broker

let ultimoAvisoDeInvalida = 0;
let invalidasSemAviso = 0;

function aoReceber(topico, texto) {
  const m = interpretarMensagem(topico, texto);
  if (m.tipo === 'leitura') {
    contadores.recebidas += 1;
    const statusMudou = estado.registrarLeitura(m);
    banco.gravarLeitura(m);
    if (!m.fila) ultimoTEnviado.set(`${m.projeto}/${m.no}/${m.grandeza}`, m.t);
    io.emit('leitura', m);
    // O aviso chega antes de o sensor ligar: quando a leitura atrapalhada
    // chegar, o trecho já está registrado.
    if (MARCADORES.has(m.grandeza)) janelasDe(m.projeto, m.grandeza).registrar(m.t, m.valor);
    if (GRANDEZAS_FILTRADAS.has(m.grandeza)) {
      // Leitura fora de ordem (da fila do nó) não entra no filtro ao vivo: ele
      // devolve null. No histórico ela aparece, porque o banco a põe no lugar.
      const filtro = filtroDa(m);
      const filtrada = interferida(m) ? filtro.pular(m.t, m.valor) : filtro.atualizar(m.t, m.valor);
      if (filtrada) io.emit('filtrada', { projeto: m.projeto, no: m.no, grandeza: m.grandeza, ...filtrada });
    }
    if (statusMudou) io.emit('no', estado.resumoDoNo(m.projeto, m.no));
  } else if (m.tipo === 'status') {
    if (estado.registrarStatus(m.projeto, m.no, m.status)) io.emit('no', estado.resumoDoNo(m.projeto, m.no));
  } else if (m.tipo === 'invalida') {
    contadores.invalidas += 1;
    // Um nó com defeito pode mandar a mesma mensagem errada a cada 10 s:
    // avisa no máximo uma vez a cada 10 s, com a contagem do que foi calado.
    const agora = Date.now();
    if (agora - ultimoAvisoDeInvalida > 10000) {
      const extra = invalidasSemAviso ? ` (e mais ${invalidasSemAviso} inválidas desde o último aviso)` : '';
      console.warn(`Mensagem fora do catálogo: ${m.motivo}${extra}`);
      ultimoAvisoDeInvalida = agora;
      invalidasSemAviso = 0;
    } else {
      invalidasSemAviso += 1;
    }
  }
}

// ---------------------------------------------------------------------------
// Painel em tempo real

io.on('connection', (socket) => {
  // "agora" deixa o painel corrigir a diferença entre o relógio dele e o do servidor.
  socket.emit('nos', { agora: Date.now(), nos: estado.resumo() });
  socket.data.medidos = new Map(); // série -> t já medido por este painel

  // O painel avisa quando desenhou um ponto; a diferença entre essa hora e o t
  // da leitura é a latência do critério 2 (mqtt/catalogo-topicos.md, seção 2).
  // Só vale para a última leitura enviada daquela série, uma vez por painel:
  // assim ninguém inventa medidas nem multiplica as gravações.
  socket.on('desenhado', (dados) => {
    if (encerrando) return;
    try {
      const { projeto, no, grandeza, t } = dados ?? {};
      if (typeof projeto !== 'string' || typeof no !== 'string' || typeof grandeza !== 'string') return;
      if (!Number.isSafeInteger(t)) return;
      const serie = `${projeto}/${no}/${grandeza}`;
      if (ultimoTEnviado.get(serie) !== t || socket.data.medidos.get(serie) === t) {
        avisosDeDesenhoRecusados += 1;
        return;
      }
      socket.data.medidos.set(serie, t);
      const atraso = Date.now() - t;
      if (atraso < 0) {
        // Relógio do nó adiantado em relação ao do servidor: a medida não vale.
        avisosDeDesenhoRecusados += 1;
        return;
      }
      const ms = Math.min(atraso, LATENCIA_MAXIMA_GRAVADA_MS);
      latencias.push(ms);
      if (latencias.length > LATENCIAS_GUARDADAS) latencias.shift();
      banco.gravarLatencia({ projeto, no, grandeza, ms });
    } catch (erro) {
      console.error(`Erro ao registrar latência: ${erro.message}`);
    }
  });
});

function resumoDasLatencias() {
  const resumo = { amostras: latencias.length, avisosRecusados: avisosDeDesenhoRecusados };
  if (latencias.length === 0) return resumo;
  // O mesmo cálculo de percentil do relatório de validação.
  const ordenadas = [...latencias].sort((a, b) => a - b);
  return {
    ...resumo,
    mediana: percentil(ordenadas, 0.5),
    p95: percentil(ordenadas, 0.95),
    maxima: ordenadas[ordenadas.length - 1],
  };
}

// ---------------------------------------------------------------------------
// Rotas

await app.register(fastifyStatic, { root: join(PASTA_SERVIDOR, 'painel') });
await app.register(fastifyStatic, { root: PASTA_CHART_JS, prefix: '/vendor/chart.js/', decorateReply: false });

app.get('/saude', async (_pedido, resposta) => {
  const gravacaoEmDia = banco.gravacaoEmDia();
  const ok = mqttConectado && influxRespondendo && gravacaoEmDia;
  resposta.code(ok ? 200 : 503);
  return {
    ok,
    mqtt: { conectado: mqttConectado },
    influx: { respondendo: influxRespondendo, gravacaoEmDia, ...banco.contagem },
    leituras: contadores,
    latenciaPainelMs: resumoDasLatencias(),
    iniciadoEm: iniciadoEm.toISOString(),
    segundosNoAr: Math.round((Date.now() - iniciadoEm) / 1000),
  };
});

app.get('/api/nos', async () => estado.resumo());

const NOME = { type: 'string', pattern: NOME_VALIDO.source };
const NO = { type: 'string', pattern: NO_VALIDO.source };

app.get(
  '/api/historico',
  {
    schema: {
      querystring: {
        type: 'object',
        required: ['projeto', 'no', 'grandeza'],
        properties: { projeto: NOME, no: NO, grandeza: NOME, minutos: { type: 'integer', minimum: 1, maximum: 1440, default: 60 } },
      },
    },
  },
  async (pedido, resposta) => {
    try {
      return await banco.consultarSerie(pedido.query);
    } catch (erro) {
      console.error(`Histórico: o InfluxDB falhou (${erro.message}).`);
      resposta.code(503);
      return { erro: 'o banco de dados não respondeu; tente de novo em instantes' };
    }
  },
);

// A função descartar(t) de uma grandeza filtrada num período: diz quais
// leituras caíram nos trechos em que outro sensor avisou que estava ligado.
async function descarteDoPeriodo({ projeto, grandeza, inicio, fim }) {
  const regra = INTERFERENCIAS[grandeza];
  if (!regra) return () => false;
  // Um aviso de pouco antes do início ainda cobre as primeiras leituras.
  const marcadores = await banco.consultarMarcadores({
    projeto,
    grandeza: regra.marcador,
    inicio: new Date(inicio.getTime() - 60 * 1000),
    fim,
  });
  return criarDescarte(marcadores, regra);
}

// Série com redução de ruído: as leituras brutas do período passadas pelo
// filtro, sem as que caíram num trecho de interferência avisado.
async function serieFiltrada({ projeto, no, grandeza, minutos }) {
  const fim = new Date();
  const inicio = new Date(fim.getTime() - minutos * 60 * 1000);
  const desde = new Date(inicio.getTime() - AQUECIMENTO_DO_FILTRO_MS);
  const [brutas, descartar] = await Promise.all([
    banco.consultarBrutas({ projeto, no, grandeza, inicio: desde, fim }),
    descarteDoPeriodo({ projeto, grandeza, inicio: desde, fim }),
  ]);
  return filtrarSerie(brutas, PARAMETROS_POR_GRANDEZA[grandeza], descartar).filter((p) => p.t >= inicio.getTime());
}

const CONSULTA_DO_FILTRO = {
  type: 'object',
  required: ['projeto', 'no', 'grandeza'],
  properties: {
    projeto: NOME,
    no: NO,
    grandeza: NOME,
    minutos: { type: 'integer', minimum: 1, maximum: 1440, default: 60 },
    formato: { type: 'string', enum: ['br', 'internacional'], default: 'br' },
  },
};

function recusarSeNaoFiltrada(grandeza, resposta) {
  if (GRANDEZAS_FILTRADAS.has(grandeza)) return false;
  resposta.code(400).send({ erro: `"${grandeza}" não tem redução de ruído; grandezas com filtro: ${[...GRANDEZAS_FILTRADAS].join(', ')}` });
  return true;
}

app.get('/api/filtrado', { schema: { querystring: CONSULTA_DO_FILTRO } }, async (pedido, resposta) => {
  if (recusarSeNaoFiltrada(pedido.query.grandeza, resposta)) return resposta;
  let pontos;
  try {
    pontos = await serieFiltrada(pedido.query);
  } catch (erro) {
    console.error(`Filtro: o InfluxDB falhou (${erro.message}).`);
    resposta.code(503);
    return { erro: 'o banco de dados não respondeu; tente de novo em instantes' };
  }
  // Períodos longos vão ao gráfico com um ponto a cada "passo"; o filtro passou
  // por todas as leituras. Os degraus detectados e o último ponto sempre vão.
  const passo = Math.ceil(pontos.length / PONTOS_MAXIMOS_DO_FILTRO) || 1;
  return {
    parametros: PARAMETROS_POR_GRANDEZA[pedido.query.grandeza],
    interferencia: INTERFERENCIAS[pedido.query.grandeza] ?? null,
    leituras: pontos.length,
    descartadas: pontos.filter((p) => p.descartada).length,
    passo,
    pontos: pontos.filter((p, i) => i % passo === 0 || p.degrau || p.descartada || i === pontos.length - 1),
  };
});

app.get('/api/filtrado.csv', { schema: { querystring: CONSULTA_DO_FILTRO } }, async (pedido, resposta) => {
  const { projeto, no, grandeza, formato } = pedido.query;
  if (recusarSeNaoFiltrada(grandeza, resposta)) return resposta;
  let pontos;
  try {
    pontos = await serieFiltrada(pedido.query);
  } catch (erro) {
    console.error(`Filtro: o InfluxDB falhou (${erro.message}).`);
    resposta.code(503);
    return { erro: 'o banco de dados não respondeu; tente de novo em instantes' };
  }
  const csv = criarFormatador({ formato, fusoHorario: config.fusoHorario });
  const hoje = new Intl.DateTimeFormat('sv-SE', { timeZone: config.fusoHorario }).format(new Date());
  const linhas = pontos.map((p) => csv.linhaDoFiltro({ projeto, no, grandeza, ...p }));
  resposta
    .type('text/csv; charset=utf-8')
    .header('Content-Disposition', `attachment; filename="filtrado-${projeto}-${no}-${grandeza}-${hoje}.csv"`);
  return csv.cabecalhoDoFiltro() + linhas.join('');
});

// Uma exportação por vez: um CSV de 31 dias pesa no servidor e no banco.
let exportando = false;

app.get(
  '/api/exportar.csv',
  {
    schema: {
      querystring: {
        type: 'object',
        properties: {
          projeto: NOME,
          no: NO,
          grandeza: NOME,
          horas: { type: 'integer', minimum: 1, maximum: 24 * 31, default: 24 },
          formato: { type: 'string', enum: ['br', 'internacional'], default: 'br' },
        },
      },
    },
  },
  async (pedido, resposta) => {
    if (exportando) {
      resposta.code(429);
      return { erro: 'outra exportação está em andamento; tente de novo em instantes' };
    }
    const { projeto = '', no = '', grandeza = '', horas, formato } = pedido.query;
    const fim = new Date();
    const inicio = new Date(fim.getTime() - horas * 3600 * 1000);
    const csv = criarFormatador({ formato, fusoHorario: config.fusoHorario });
    const hoje = new Intl.DateTimeFormat('sv-SE', { timeZone: config.fusoHorario }).format(fim);
    const nome = ['telemetria', projeto, no, grandeza, hoje].filter(Boolean).join('-');

    exportando = true;
    const registros = banco.consultarParaExportar({ projeto, no, grandeza, inicio, fim })[Symbol.asyncIterator]();
    // Busca a primeira linha antes de responder: se o banco estiver fora, a
    // resposta é um erro, e não um arquivo só com o cabeçalho.
    let primeiro;
    try {
      primeiro = await registros.next();
    } catch (erro) {
      exportando = false;
      console.error(`Exportação: o InfluxDB falhou (${erro.message}).`);
      resposta.code(503);
      return { erro: 'o banco de dados não respondeu; tente de novo em instantes' };
    }

    async function* linhas() {
      try {
        yield csv.cabecalho();
        if (!primeiro.done) yield csv.linha(primeiro.value);
        for (let r = await registros.next(); !r.done; r = await registros.next()) yield csv.linha(r.value);
      } catch (erro) {
        console.error(`Exportação interrompida no meio: ${erro.message}`);
        throw erro;
      } finally {
        exportando = false;
      }
    }
    resposta
      .type('text/csv; charset=utf-8')
      .header('Content-Disposition', `attachment; filename="${nome}.csv"`);
    return resposta.send(Readable.from(linhas()));
  },
);

// Rotas que os nós usam por HTTP (gateway das placas Arduino e câmera). Usuário
// e senha são os do projeto no broker, enviados por autenticação Basic, e o
// broker é quem confere a senha. A conferência do formato vem antes de ler o corpo.
app.decorateRequest('credencial', null);

async function exigirProjeto(pedido, resposta) {
  const credencial = lerAutenticacaoBasic(pedido.headers.authorization);
  if (!credencial) {
    return resposta
      .code(401)
      .header('WWW-Authenticate', 'Basic realm="telemetria-cria"')
      .send({ erro: 'envie o usuário e a senha do projeto (autenticação Basic)' });
  }
  if (!NOME_VALIDO.test(credencial.usuario) || PROJETOS_RESERVADOS.has(credencial.usuario)) {
    return resposta.code(403).send({ erro: `"${credencial.usuario.slice(0, 40)}" não é um projeto do catálogo` });
  }
  pedido.credencial = credencial;
}

// Leituras das placas Arduino (gateway). O corpo é uma lista de leituras no
// formato da seção 2 do catálogo, com "no" e "grandeza" em cada uma.
app.post(
  '/api/leituras',
  {
    bodyLimit: 256 * 1024,
    onRequest: exigirProjeto,
  },
  async (pedido, resposta) => {
    const { usuario: projeto, senha } = pedido.credencial;
    const itens = pedido.body;
    if (!Array.isArray(itens) || itens.length === 0 || itens.length > LEITURAS_POR_ENVIO_HTTP) {
      resposta.code(400);
      return { erro: `o corpo deve ser uma lista JSON com 1 a ${LEITURAS_POR_ENVIO_HTTP} leituras` };
    }

    const aceitas = [];
    const recusadas = [];
    itens.forEach((item, indice) => {
      const { leitura, erro } = lerLeituraHttp(item);
      if (erro) recusadas.push({ indice, motivo: erro });
      else aceitas.push(leitura);
    });
    if (aceitas.length === 0) {
      resposta.code(400);
      return { aceitas: 0, recusadas };
    }

    try {
      await publicadorHttp.publicar(projeto, senha, aceitas);
    } catch (erro) {
      if (erro.codigo === 'recusado') {
        resposta.code(401).header('WWW-Authenticate', 'Basic realm="telemetria-cria"');
        return { erro: `o broker recusou o usuário "${projeto}" com essa senha` };
      }
      resposta.code(503);
      return { erro: erro.message };
    }

    contadores.recebidasPorHttp += aceitas.length;
    for (const no of new Set(aceitas.map((l) => l.no))) estado.marcarOrigemHttp(projeto, no);
    return { aceitas: aceitas.length, recusadas };
  },
);

// Imagens da câmera (nó horta/no3): o corpo é o JPEG, com Content-Type image/jpeg.
app.addContentTypeParser('image/jpeg', { parseAs: 'buffer', bodyLimit: TAMANHO_MAXIMO_DA_IMAGEM }, (_pedido, corpo, feito) =>
  feito(null, corpo),
);

// A senha é conferida no broker antes de o servidor receber os até 2 MB da imagem.
async function conferirNoBroker(pedido, resposta) {
  const { usuario: projeto, senha } = pedido.credencial;
  try {
    await publicadorHttp.conferirSenha(projeto, senha);
  } catch (erro) {
    if (erro.codigo === 'recusado') {
      return resposta
        .code(401)
        .header('WWW-Authenticate', 'Basic realm="telemetria-cria"')
        .send({ erro: `o broker recusou o usuário "${projeto}" com essa senha` });
    }
    return resposta.code(503).send({ erro: erro.message });
  }
}

app.post(
  '/api/imagens/:no',
  {
    bodyLimit: TAMANHO_MAXIMO_DA_IMAGEM,
    onRequest: [exigirProjeto, conferirNoBroker],
    schema: { params: { type: 'object', properties: { no: NO } } },
  },
  async (pedido, resposta) => {
    const { usuario: projeto } = pedido.credencial;
    const { no } = pedido.params;
    if (!Buffer.isBuffer(pedido.body) || !eJpeg(pedido.body)) {
      resposta.code(400);
      return { erro: 'o corpo deve ser uma imagem JPEG inteira, com Content-Type image/jpeg' };
    }
    const livre = await espacoLivre(config.imagens.pasta);
    if (livre < config.imagens.espacoMinimoMb * 1024 * 1024) {
      console.warn(`Imagens: disco com ${Math.round(livre / 1024 / 1024)} MB livres; imagem de ${projeto}/${no} recusada.`);
      resposta.code(507);
      return { erro: 'o disco do servidor está quase cheio: a imagem foi recusada' };
    }
    const imagem = await salvarImagem({
      pasta: config.imagens.pasta,
      projeto,
      no,
      jpeg: pedido.body,
      fusoHorario: config.fusoHorario,
    });
    estado.registrarImagem(projeto, no, { ...imagem, endereco: pedido.ip });
    io.emit('no', estado.resumoDoNo(projeto, no));
    resposta.code(201);
    return { caminho: imagem.caminho, bytes: pedido.body.length };
  },
);

app.get(
  '/api/imagens',
  {
    schema: {
      querystring: {
        type: 'object',
        required: ['projeto', 'no'],
        properties: { projeto: NOME, no: NO, limite: { type: 'integer', minimum: 1, maximum: 500, default: 50 } },
      },
    },
  },
  async (pedido) => {
    const { projeto, no, limite } = pedido.query;
    const lista = await listarImagens({ pasta: config.imagens.pasta, projeto, no, limite });
    return lista.map((i) => ({ ...i, url: `/api/imagens/arquivo/${i.caminho}` }));
  },
);

app.get(
  '/api/imagens/arquivo/:projeto/:no/:dia/:arquivo',
  {
    schema: {
      params: {
        type: 'object',
        properties: {
          projeto: NOME,
          no: NO,
          dia: { type: 'string', pattern: DIA_VALIDO.source },
          arquivo: { type: 'string', pattern: ARQUIVO_VALIDO.source },
        },
      },
    },
  },
  async (pedido, resposta) => {
    const { projeto, no, dia, arquivo } = pedido.params;
    // Uma imagem não muda depois de gravada.
    return resposta.sendFile(`${projeto}/${no}/${dia}/${arquivo}`, config.imagens.pasta, {
      maxAge: 24 * 3600 * 1000,
      immutable: true,
    });
  },
);

function lerAutenticacaoBasic(cabecalho) {
  if (typeof cabecalho !== 'string' || !cabecalho.startsWith('Basic ')) return null;
  const texto = Buffer.from(cabecalho.slice(6), 'base64').toString('utf8');
  const separador = texto.indexOf(':');
  if (separador <= 0) return null;
  return { usuario: texto.slice(0, separador), senha: texto.slice(separador + 1) };
}

// ---------------------------------------------------------------------------
// Tarefas periódicas

async function verificarInflux() {
  const antes = influxRespondendo;
  influxRespondendo = await banco.estaRespondendo();
  if (antes && !influxRespondendo) console.error('InfluxDB: não está respondendo.');
  if (!antes && influxRespondendo) console.log(`InfluxDB: respondendo em ${config.influx.url}`);
}
setInterval(verificarInflux, 15000).unref();

// A cada 5 s: nós das placas Arduino que se calaram, e a perda estimada dos
// nós que receberam leituras, para o painel não ficar com o número parado.
setInterval(() => {
  const mudaram = new Set([...estado.verificarSilencio(), ...estado.retirarAlterados()]);
  for (const n of mudaram) io.emit('no', estado.resumoDe(n));
}, 5000).unref();

// ---------------------------------------------------------------------------
// Partida e parada
//
// A assinatura do broker é o último passo: as leituras guardadas pelo broker
// só chegam quando o banco, o estado e a porta HTTP já estão prontos. Se a porta
// estiver ocupada (outro servidor rodando), o processo para antes de tomar a
// sessão do broker do servidor que já está no ar.

await verificarInflux();
if (influxRespondendo) {
  try {
    const ultimas = await banco.consultarUltimasLeituras();
    estado.carregarUltimas(ultimas);
    // Os filtros começam assentados: repassam a última meia hora de cada série
    // filtrada antes de chegarem as leituras novas.
    const fim = new Date();
    const inicio = new Date(fim.getTime() - AQUECIMENTO_DO_FILTRO_MS);
    for (const u of ultimas) {
      if (!GRANDEZAS_FILTRADAS.has(u.grandeza) || u.t < inicio.getTime()) continue;
      const filtro = filtroDa(u);
      const descartar = await descarteDoPeriodo({ ...u, inicio, fim });
      for (const { t, valor } of await banco.consultarBrutas({ ...u, inicio, fim })) {
        if (descartar(t)) filtro.pular(t, valor);
        else filtro.atualizar(t, valor);
      }
    }
  } catch (erro) {
    console.warn(`InfluxDB: não foi possível carregar as últimas leituras (${erro.message}).`);
  }
}

try {
  await mkdir(config.imagens.pasta, { recursive: true });
  for (const u of await ultimasImagens({ pasta: config.imagens.pasta, nomeValido: NOME_VALIDO, noValido: NO_VALIDO })) {
    estado.registrarImagem(u.projeto, u.no, u);
  }
} catch (erro) {
  console.warn(`Imagens: não foi possível usar a pasta ${config.imagens.pasta} (${erro.message}).`);
}

await app.listen({ port: config.portaHttp, host: '0.0.0.0' });
console.log(`Painel: http://localhost:${config.portaHttp}  (saúde em /saude)`);

assinante = conectarAssinante(config.mqtt, {
  aoReceber,
  aoMudarConexao: (conectado) => {
    mqttConectado = conectado;
  },
});

async function encerrar() {
  console.log('Encerrando: gravando o que falta no banco...');
  setTimeout(() => process.exit(1), 10000).unref();
  // Daqui em diante nenhum "desenhado" é gravado, porque o banco vai fechar.
  encerrando = true;
  // Fecha a conexão de cada painel como uma queda de rede, e o servidor HTTP
  // junto: assim o painel tenta voltar sozinho (com disconnectSockets, ele
  // entenderia que foi mandado embora e não tentaria), e nenhuma reconexão
  // chega a segurar o fechamento até o novo processo subir.
  io.close();
  try {
    await assinante?.fechar();
    await publicadorHttp.fechar();
  } finally {
    await banco.fechar().catch((erro) => console.error(`InfluxDB: ${erro.message}`));
    await app.close(); // fecha também o servidor HTTP que o Socket.IO usa
    process.exit(0);
  }
}
process.once('SIGINT', encerrar);
process.once('SIGTERM', encerrar);
