(function (N) {
  'use strict';

  const chave = 'neonflix:lista';
  const validos = new Set(N.obras.map(o => o.id));
  const salvos = new Set();
  try {
    const ids = JSON.parse(localStorage.getItem(chave));
    if (Array.isArray(ids)) ids.forEach(id => {
      if (validos.has(id)) salvos.add(id);
    });
  } catch {
    // Dados corrompidos ou armazenamento indisponível em file://.
  }

  N.lista = {
    ids: () => Array.from(salvos),
    tem: id => salvos.has(id),
    alternar(id) {
      if (!validos.has(id)) return false;
      if (!salvos.delete(id)) salvos.add(id);
      const ids = N.lista.ids();
      try {
        localStorage.setItem(chave, JSON.stringify(ids));
      } catch {
        // A seleção continua disponível nesta página.
      }
      document.dispatchEvent(new CustomEvent(chave, { detail: { ids } }));
      return salvos.has(id);
    }
  };

  const filtros = document.getElementById('filtros');
  const catalogo = document.getElementById('catalogo');
  const esc = N.esc;
  const generos = [...new Set(N.obras.flatMap(o => o.generos))]
    .sort((a, b) => a.localeCompare(b, 'pt-BR'));
  const anos = [...new Set(N.obras.map(o => o.ano))].sort((a, b) => b - a);

  function seletor(id, rotulo, valores, nomes = {}) {
    const opcoes = valores.map(v =>
      `<option value="${esc(v)}">${esc(nomes[v] || v)}</option>`).join('');
    return `<select id="${esc(id)}" aria-label="${esc(rotulo)}">
      <option value="">${esc(rotulo)}</option>${opcoes}</select>`;
  }

  const tiposDisponiveis = Object.keys(N.tipos).filter(t => N.obras.some(o => o.tipo === t));
  const listaTipos = tiposDisponiveis.length ? tiposDisponiveis : Object.keys(N.tipos);

  filtros.innerHTML = `
    <input type="search" id="busca" aria-label="Buscar por título ou gênero" placeholder="Título ou gênero">
    ${seletor('tipo', 'Todos os tipos', listaTipos, N.tipos)}
    ${seletor('genero', 'Todos os gêneros', generos)}
    ${seletor('ano', 'Todos os anos', anos)}
    <button type="button" class="btn btn--lista" aria-pressed="false">Minha Lista</button>`;

  const busca = document.getElementById('busca');
  const tipo = document.getElementById('tipo');
  const genero = document.getElementById('genero');
  const ano = document.getElementById('ano');
  const lista = filtros.querySelector('.btn--lista');
  let somenteLista = false;

  function urlImagem(u) {
    if (typeof u !== 'string') return '';
    const s = u.trim();
    if (!s || /^(javascript|vbscript):/i.test(s) || /^data:(?!image\/)/i.test(s)) return '';
    return s;
  }

  function capaCard(o, titulo) {
    const c1 = (o.cores && o.cores[0]) || '#00f0ff';
    const c2 = (o.cores && o.cores[1]) || '#ff2bd6';
    const estilo = `--c1:${esc(c1)};--c2:${esc(c2)}`;
    const url = urlImagem(o.capa);
    if (url) {
      return `<span class="card__capa card__capa--poster" style="${estilo}">` +
        `<img class="card__poster" src="${esc(url)}" alt="${titulo}" loading="lazy" decoding="async">` +
        `<span class="card__capa-titulo" aria-hidden="true">${titulo}</span>` +
        `</span>`;
    }
    return `<span class="card__capa" style="${estilo}"><span class="card__capa-titulo" aria-hidden="true">${titulo}</span></span>`;
  }

  function card(o, posicao) {
    const titulo = esc(o.titulo);
    const tagline = o.tagline
      ? `<span class="card__tagline" style="display:block;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-size:.72rem;font-style:italic;opacity:.72;margin-top:.15rem">${esc(o.tagline)}</span>`
      : '';
    const nota = Number(o.nota || 0).toFixed(1).replace('.', ',');
    const botao = `<button type="button" class="card" data-id="${esc(o.id)}"${posicao ? ` aria-label="${titulo} — ${esc(posicao)}º lugar no Top 10"` : ''}>
      ${capaCard(o, titulo)}
      <span class="card__titulo">${titulo}</span>
      ${tagline}
      <span class="card__meta">${esc(N.tipoNome[o.tipo] || o.tipo)} · ${esc(o.ano)}</span>
      <span class="card__nota">★ ${esc(nota)}</span>
    </button>`;
    if (!posicao) return botao;
    return `<div class="top10__item" style="display:flex;align-items:flex-end;gap:.4rem">
      <span class="card__posicao" aria-hidden="true" style="font-size:clamp(2.6rem,5vw,4.2rem);font-weight:900;line-height:.78;flex:0 0 auto;color:transparent;-webkit-text-stroke:2px #00f0ff;text-shadow:0 0 18px rgba(0,240,255,.45)">${esc(posicao)}</span>
      ${botao.replace('class="card"', 'class="card" style="flex:1 1 auto;min-width:0"')}
    </div>`;
  }

  function fileiraTop10() {
    const top = N.obras.filter(o => Number.isInteger(o.top10) && o.top10 >= 1 && o.top10 <= 10)
      .sort((a, b) => a.top10 - b.top10);
    if (!top.length) return '';
    return `<section class="fileira fileira--top10">
      <h2 class="fileira__titulo">Top 10 hoje</h2>
      <div class="fileira__trilho">${top.map(o => card(o, o.top10)).join('')}</div>
    </section>`;
  }

  function normalizar(texto) {
    return texto.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().trim();
  }

  function renderizar() {
    const termo = normalizar(busca.value);
    if (!termo && !tipo.value && !genero.value && !ano.value && !somenteLista) {
      catalogo.innerHTML = fileiraTop10() + Object.entries(N.tipos).map(([valor, nome]) => {
        const obrasTipo = N.obras.filter(o => o.tipo === valor);
        if (!obrasTipo.length) return '';
        return `
        <section class="fileira">
          <h2 class="fileira__titulo">${esc(nome)}</h2>
          <div class="fileira__trilho">${obrasTipo.map(o => card(o)).join('')}</div>
        </section>`;
      }).join('');
      return;
    }

    const resultados = N.obras.filter(o =>
      (!somenteLista || salvos.has(o.id)) &&
      (!tipo.value || o.tipo === tipo.value) &&
      (!genero.value || o.generos.includes(genero.value)) &&
      (!ano.value || String(o.ano) === ano.value) &&
      (!termo || [o.titulo, ...o.generos, o.tagline || ''].some(t => normalizar(t).includes(termo)))
    ).sort((a, b) => b.nota - a.nota || a.titulo.localeCompare(b.titulo, 'pt-BR'));

    if (!resultados.length) {
      const mensagem = somenteLista && !salvos.size
        ? 'Sua lista está vazia. Desative Minha Lista e abra uma obra para adicioná-la.'
        : 'Nenhuma obra encontrada. Tente outro título ou remova algum filtro.';
      catalogo.innerHTML = `<p class="vazio" role="status">${esc(mensagem)}</p>`;
      return;
    }

    catalogo.innerHTML = `
      <h2 class="fileira__titulo" role="status">${esc(somenteLista ? 'Minha Lista' : 'Resultados')} (${esc(resultados.length)})</h2>
      <div class="grade" style="display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%, 190px),1fr));gap:1rem">
        ${resultados.map(o => card(o)).join('')}
      </div>`;
  }

  function atualizarLista() {
    lista.textContent = `Minha Lista (${salvos.size})`;
    if (somenteLista) renderizar();
  }

  catalogo.addEventListener('error', evento => {
    const img = evento.target;
    if (!img || img.tagName !== 'IMG' || !img.classList.contains('card__poster')) return;
    const capa = img.closest('.card__capa');
    if (img.parentNode) img.parentNode.removeChild(img);
    if (!capa) return;
    capa.classList.remove('card__capa--poster');
    if (typeof N.decorarCapa === 'function') N.decorarCapa(capa);
  }, true);

  catalogo.addEventListener('click', evento => {
    const alvo = evento.target.closest('.card');
    if (alvo) N.abrirObra(alvo.dataset.id);
  });

  // Setas ← → pulam de card em card dentro da mesma fileira (ou da grade de resultados).
  const semMovimento = !!(window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches);
  catalogo.addEventListener('keydown', evento => {
    if (evento.key !== 'ArrowRight' && evento.key !== 'ArrowLeft') return;
    if (evento.altKey || evento.ctrlKey || evento.metaKey || evento.shiftKey) return;
    const alvo = evento.target.closest && evento.target.closest('.card');
    if (!alvo) return;
    const trilho = alvo.closest('.fileira__trilho, .grade');
    if (!trilho) return;
    const cards = Array.from(trilho.querySelectorAll('.card'));
    const destino = cards[cards.indexOf(alvo) + (evento.key === 'ArrowRight' ? 1 : -1)];
    if (!destino) return;
    evento.preventDefault();
    destino.focus();
    if (destino.scrollIntoView) {
      destino.scrollIntoView({
        block: 'nearest',
        inline: 'center',
        behavior: semMovimento ? 'auto' : 'smooth'
      });
    }
  });
  busca.addEventListener('input', renderizar);
  [tipo, genero, ano].forEach(campo => campo.addEventListener('change', renderizar));
  lista.addEventListener('click', () => {
    somenteLista = !somenteLista;
    lista.classList.toggle('is-ativo', somenteLista);
    lista.setAttribute('aria-pressed', String(somenteLista));
    renderizar();
  });
  document.addEventListener(chave, atualizarLista);
  atualizarLista();
  renderizar();
})(window.Neonflix);
