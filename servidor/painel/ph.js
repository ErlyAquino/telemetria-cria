// Página do pH com redução de ruído.
//
// O filtro roda no servidor (servidor/src/filtro.js). Esta página só desenha:
//   GET /api/filtrado  — as leituras do período já passadas pelo filtro
//   evento "filtrada"  — cada leitura nova, com a estimativa:
//                        { projeto, no, grandeza, t, bruto, filtrado, incerteza, ruido, degrau, descartada }
//                        descartada: a leitura foi feita com o sensor de condutividade ligado
//                        e não entrou na estimativa (src/interferencia.js)
// incerteza e ruido são desvios-padrão; a faixa de 95% é a estimativa ± 2 x incerteza.

const GRANDEZA = 'ph';
const FAIXA = 2; // desvios-padrão da faixa desenhada (95%)

const socket = io();
const seletorDeSerie = document.getElementById('serie');
const seletorDePeriodo = document.getElementById('periodo');
const seletorDeFormato = document.getElementById('formato');
const conexao = document.getElementById('conexao');

// O endereço pode fixar o período e o nó, para deixar uma tela sempre na mesma
// série: ph.html?minutos=1440&no=teste/no12
const DO_ENDERECO = new URLSearchParams(location.search);
if ([...seletorDePeriodo.options].some((o) => o.value === DO_ENDERECO.get('minutos'))) {
  seletorDePeriodo.value = DO_ENDERECO.get('minutos');
}

let serie = null; // { projeto, no }
let pontos = []; // do servidor, em ordem de hora
let sensores = {};
let jaConectou = false;
let pedido = 0; // número do último pedido de histórico: resposta antiga é descartada

// ---------------------------------------------------------------------------
// Gráfico: faixa de 95% (duas linhas com preenchimento entre elas), leituras
// do nó (pontos), estimativa (linha), degraus detectados (triângulos) e
// leituras descartadas (cruzes).

const grafico = new Chart(document.getElementById('grafico'), {
  type: 'line',
  data: {
    datasets: [
      { label: 'faixa (limite de cima)', data: [], borderWidth: 0, pointRadius: 0, fill: false },
      { label: 'faixa (limite de baixo)', data: [], borderWidth: 0, pointRadius: 0, fill: '-1' },
      { label: 'leitura do nó', data: [], showLine: false, pointRadius: 1.5, pointHoverRadius: 4 },
      { label: 'estimativa do filtro', data: [], borderWidth: 2, pointRadius: 0, pointHoverRadius: 4, tension: 0 },
      { label: 'degrau detectado', data: [], showLine: false, pointStyle: 'triangle', pointRadius: 6, pointHoverRadius: 8 },
      { label: 'leitura descartada', data: [], showLine: false, pointStyle: 'crossRot', pointRadius: 4, pointHoverRadius: 6, borderWidth: 1.5 },
    ],
  },
  options: {
    animation: false,
    parsing: false,
    maintainAspectRatio: false,
    interaction: { mode: 'nearest', axis: 'x', intersect: false },
    plugins: {
      legend: { display: false }, // a legenda está no HTML, acima do gráfico
      tooltip: {
        // Só as leituras e a estimativa; a faixa entra na linha da estimativa.
        filter: (item) => item.datasetIndex === 2 || item.datasetIndex === 3 || item.datasetIndex === 5,
        callbacks: {
          title: (itens) => (itens.length ? hora(itens[0].parsed.x) : ''),
          label(item) {
            if (item.datasetIndex === 2) return `leitura do nó: ${formatar(item.parsed.y, 2)}`;
            if (item.datasetIndex === 5) return `leitura descartada: ${formatar(item.parsed.y, 2)}`;
            const p = item.raw;
            return `estimativa: ${formatar(p.y, 2)} ± ${formatar(FAIXA * p.incerteza, 2)}`;
          },
        },
      },
    },
    scales: {
      x: {
        type: 'linear',
        ticks: {
          // O passo das marcas (10 min, 1 h ou 3 h) é acertado em desenhar().
          callback: (t) => hora(t, false),
        },
      },
      y: { title: { display: true, text: 'pH' }, ticks: { maxTicksLimit: 7 } },
    },
  },
});

function coloreGrafico() {
  const estilo = getComputedStyle(document.documentElement);
  const variavel = (nome) => estilo.getPropertyValue(nome).trim();
  const linha = variavel('--linha');
  const [cima, baixo, bruto, estimativa, degrau, descartada] = grafico.data.datasets;
  cima.backgroundColor = baixo.backgroundColor = comTransparencia(linha, 0.22);
  bruto.borderColor = bruto.backgroundColor = variavel('--bruto');
  estimativa.borderColor = estimativa.backgroundColor = linha;
  degrau.borderColor = degrau.backgroundColor = variavel('--texto');
  descartada.borderColor = descartada.backgroundColor = variavel('--neutro');
  for (const eixo of Object.values(grafico.options.scales)) {
    eixo.grid.color = variavel('--grade') || Chart.defaults.borderColor;
    eixo.ticks.color = variavel('--eixo') || variavel('--texto-suave');
    eixo.ticks.font = { family: variavel('--fonte-eixo') || Chart.defaults.font.family };
    if (eixo.title) eixo.title.color = variavel('--eixo') || variavel('--texto-suave');
  }
}

// "#1f6fb2" -> "rgba(31, 111, 178, 0.22)"; outras formas de cor passam como estão.
function comTransparencia(cor, alfa) {
  const m = /^#([0-9a-f]{2})([0-9a-f]{2})([0-9a-f]{2})$/i.exec(cor);
  if (!m) return cor;
  return `rgba(${parseInt(m[1], 16)}, ${parseInt(m[2], 16)}, ${parseInt(m[3], 16)}, ${alfa})`;
}

function desenhar() {
  const [cima, baixo, bruto, estimativa, degrau, descartada] = grafico.data.datasets;
  const aceitas = pontos.filter((p) => !p.descartada);
  cima.data = pontos.map((p) => ({ x: p.t, y: p.filtrado + FAIXA * p.incerteza }));
  baixo.data = pontos.map((p) => ({ x: p.t, y: p.filtrado - FAIXA * p.incerteza }));
  bruto.data = aceitas.map((p) => ({ x: p.t, y: p.bruto }));
  descartada.data = pontos.filter((p) => p.descartada).map((p) => ({ x: p.t, y: p.bruto }));
  estimativa.data = pontos.map((p) => ({ x: p.t, y: p.filtrado, incerteza: p.incerteza }));
  degrau.data = pontos.filter((p) => p.degrau).map((p) => ({ x: p.t, y: p.filtrado }));
  // O eixo do tempo vai da primeira à última leitura, com marcas em horas cheias.
  if (pontos.length > 1) {
    const eixoX = grafico.options.scales.x;
    eixoX.min = pontos[0].t;
    eixoX.max = pontos.at(-1).t;
    const minutos = (eixoX.max - eixoX.min) / 60000;
    eixoX.ticks.stepSize = (minutos <= 90 ? 10 : minutos <= 480 ? 60 : 180) * 60000;
  }
  // A escala acompanha a estimativa e a maior parte das leituras aceitas: um
  // pico isolado (sonda fora da solução, por exemplo) ou uma leitura descartada
  // não achatam o resto do gráfico. A descartada que cair fora da escala some.
  const ordenadas = aceitas.map((p) => p.bruto).sort((a, b) => a - b);
  if (ordenadas.length > 20) {
    const baixoY = ordenadas[Math.floor(ordenadas.length * 0.005)];
    const cimaY = ordenadas[Math.ceil(ordenadas.length * 0.995) - 1];
    const folga = Math.max(0.05, (cimaY - baixoY) * 0.08);
    grafico.options.scales.y.min = Math.floor((baixoY - folga) * 20) / 20;
    grafico.options.scales.y.max = Math.ceil((cimaY + folga) * 20) / 20;
  } else {
    delete grafico.options.scales.y.min;
    delete grafico.options.scales.y.max;
  }
  grafico.update('none');
  mostrarResumo();
}

function mostrarResumo() {
  const ultimo = pontos.at(-1);
  if (!ultimo) return;
  document.getElementById('estimado').textContent = formatar(ultimo.filtrado, 2);
  document.getElementById('faixa').textContent = `± ${formatar(FAIXA * ultimo.incerteza, 2)}`;
  document.getElementById('bruto').textContent = formatar(ultimo.bruto, 2);
  document.getElementById('quando').textContent = `às ${hora(ultimo.t)}${ultimo.descartada ? ' · descartada' : ''}`;
  const descartadas = pontos.filter((p) => p.descartada).length;
  document.getElementById('descartadas').textContent =
    descartadas === 0 ? '' : `${descartadas} de ${pontos.length} leituras do período foram descartadas`;
  document.getElementById('ruido').textContent = formatar(ultimo.ruido, 2);
  document.getElementById('reducao').textContent = formatar(ultimo.ruido / ultimo.incerteza, 1);
}

// ---------------------------------------------------------------------------
// Dados

async function carregar() {
  if (!serie) return;
  const meu = ++pedido;
  const minutos = seletorDePeriodo.value;
  const filtro = `projeto=${serie.projeto}&no=${serie.no}&grandeza=${GRANDEZA}&minutos=${minutos}`;
  atualizarLinkDoCsv();
  const nome = sensores[`${serie.projeto}/${serie.no}`];
  document.getElementById('titulo-grafico').textContent =
    `pH de ${nome ? `${nome}/${serie.no}` : `${serie.projeto}/${serie.no}`}: ${seletorDePeriodo.selectedOptions[0].textContent}`;

  const resposta = await fetch(`/api/filtrado?${filtro}`);
  if (meu !== pedido || !resposta.ok) return;
  const dados = await resposta.json();
  if (meu !== pedido) return;
  // Junta com o que chegou ao vivo enquanto o histórico carregava.
  const ultimoT = dados.pontos.at(-1)?.t ?? 0;
  pontos = [...dados.pontos, ...pontos.filter((p) => p.t > ultimoT)];
  desenhar();
}

socket.on('filtrada', (l) => {
  if (!serie || l.grandeza !== GRANDEZA || l.projeto !== serie.projeto || l.no !== serie.no) return;
  if (pontos.length && l.t <= pontos.at(-1).t) return;
  pontos.push(l);
  const limite = l.t - Number(seletorDePeriodo.value) * 60 * 1000;
  let antigos = 0;
  while (antigos < pontos.length && pontos[antigos].t < limite) antigos += 1;
  if (antigos > 0) pontos.splice(0, antigos);
  desenhar();
});

function atualizarLinkDoCsv() {
  if (!serie) return;
  document.getElementById('baixar').href =
    `/api/filtrado.csv?projeto=${serie.projeto}&no=${serie.no}&grandeza=${GRANDEZA}` +
    `&minutos=${seletorDePeriodo.value}&formato=${seletorDeFormato.value}`;
}

// Séries disponíveis: os nós que têm a grandeza pH.
async function listarSeries() {
  const [nos, nomes] = await Promise.all([
    fetch('/api/nos').then((r) => r.json()),
    fetch('sensores.json', { cache: 'no-store' })
      .then((r) => (r.ok ? r.json() : {}))
      .catch(() => ({})),
  ]);
  sensores = nomes ?? {};
  const comPh = nos
    .filter((n) => n.grandezas && GRANDEZA in n.grandezas)
    .sort((a, b) => `${a.projeto}/${a.no}`.localeCompare(`${b.projeto}/${b.no}`, 'pt-BR', { numeric: true }));
  const escolhida = seletorDeSerie.value || DO_ENDERECO.get('no');
  seletorDeSerie.replaceChildren(
    ...comPh.map((n) => {
      const chave = `${n.projeto}/${n.no}`;
      const opcao = new Option(sensores[chave] ? `${sensores[chave]} (${chave})` : chave, chave);
      return opcao;
    }),
  );
  document.getElementById('vazio').hidden = comPh.length > 0;
  document.getElementById('conteudo').hidden = comPh.length === 0;
  if (comPh.length === 0) return;
  if ([...seletorDeSerie.options].some((o) => o.value === escolhida)) seletorDeSerie.value = escolhida;
  escolherSerie();
}

function escolherSerie() {
  const [projeto, no] = seletorDeSerie.value.split('/');
  serie = { projeto, no };
  pontos = [];
  carregar();
}

seletorDeSerie.addEventListener('change', escolherSerie);
seletorDePeriodo.addEventListener('change', () => {
  pontos = [];
  carregar();
});
seletorDeFormato.addEventListener('change', atualizarLinkDoCsv);

// ---------------------------------------------------------------------------
// Conexão com o servidor

socket.on('connect', () => {
  conexao.dataset.estado = 'conectado';
  conexao.textContent = 'Conectado: atualizando ao vivo';
  // Na primeira conexão, lista as séries; numa reconexão, recarrega o período,
  // para repor o que se perdeu enquanto a página esteve fora.
  if (jaConectou) carregar();
  else listarSeries();
  jaConectou = true;
});
socket.on('disconnect', (motivo) => {
  conexao.dataset.estado = 'desconectado';
  conexao.textContent = 'Sem conexão com o servidor: tentando de novo';
  if (motivo === 'io server disconnect') socket.connect();
});

// ---------------------------------------------------------------------------
// Perfil de aparência (o mesmo da página principal)

const seletorDePerfil = document.getElementById('perfil');
seletorDePerfil.value = document.documentElement.dataset.perfil ?? 'padrao';
seletorDePerfil.addEventListener('change', () => {
  const perfil = seletorDePerfil.value;
  if (perfil === 'padrao') delete document.documentElement.dataset.perfil;
  else document.documentElement.dataset.perfil = perfil;
  try {
    localStorage.setItem('perfil', perfil);
  } catch {
    // Navegador sem armazenamento: o perfil vale só até recarregar a página.
  }
  coloreGrafico();
  grafico.update('none');
});
// O tema claro ou escuro do aparelho muda as cores das variáveis.
matchMedia('(prefers-color-scheme: dark)').addEventListener('change', () => {
  coloreGrafico();
  grafico.update('none');
});
coloreGrafico();

// ---------------------------------------------------------------------------
// Formatação em português

function formatar(numero, casas) {
  return numero.toLocaleString('pt-BR', { minimumFractionDigits: casas, maximumFractionDigits: casas });
}

function hora(t, comSegundos = true) {
  return new Date(t).toLocaleTimeString('pt-BR', comSegundos ? {} : { hour: '2-digit', minute: '2-digit' });
}
