// Neonflix Vitrine: destaque do topo (Claude). Gira entre as obras com destaque:true.
(function () {
  'use strict';
  var N = window.Neonflix;
  var alvo = document.getElementById('destaque');
  if (!N || !alvo) return;

  var lista = N.obras.filter(function (o) { return o.destaque; });
  if (!lista.length) lista = N.obras.slice().sort(function (a, b) { return b.nota - a.nota; }).slice(0, 4);
  if (!lista.length) { alvo.hidden = true; return; }

  var reduzir = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var atual = 0, relogio = null, pausado = false;

  function nota(n) { return '★ ' + Number(n || 0).toFixed(1).replace('.', ','); }
  function extra(o) { return o.duracao ? o.duracao : (o.temporadas ? o.temporadas + (o.temporadas > 1 ? ' temporadas' : ' temporada') : ''); }
  function urlImagem(u) {
    if (typeof u !== 'string') return '';
    var s = u.trim();
    if (!s || /^(javascript|vbscript):/i.test(s) || /^data:(?!image\/)/i.test(s)) return '';
    return s;
  }
  function urlLink(u) {
    if (typeof u !== 'string') return '';
    var s = u.trim();
    return /^https?:\/\//i.test(s) ? s : '';
  }
  // Arte do destaque: céu de anéis e grade em perspectiva nas cores da obra, gerada pelo id (sempre a mesma por obra).
  function arte(o) {
    var c1 = N.esc(o.cores && o.cores[0] || '#00f0ff'), c2 = N.esc(o.cores && o.cores[1] || '#ff2bd6');
    var h = 0; for (var i = 0; i < o.id.length; i++) h = (h * 31 + o.id.charCodeAt(i)) >>> 0;
    var cx = 340 + (h % 160), cy = 150 + (h % 70), r = 90 + (h % 50), linhas = '', aneis = '';
    for (var k = 1; k <= 4; k++) aneis += '<circle cx="' + cx + '" cy="' + cy + '" r="' + (r + k * 34) + '" fill="none" stroke="' + c2 + '" stroke-opacity="' + (0.5 / k).toFixed(2) + '"/>';
    for (var j = 0; j <= 12; j++) linhas += '<line x1="' + (j * 70 - 70) + '" y1="420" x2="' + (380 + (j - 6) * 12) + '" y2="300" stroke="' + c1 + '" stroke-opacity=".35"/>';
    for (var y = 0; y < 5; y++) linhas += '<line x1="0" y1="' + (310 + y * y * 5.5) + '" x2="760" y2="' + (310 + y * y * 5.5) + '" stroke="' + c1 + '" stroke-opacity=".3"/>';
    return '<svg viewBox="0 0 760 420" preserveAspectRatio="xMidYMid slice" aria-hidden="true">' +
      '<defs><radialGradient id="sol-' + N.esc(o.id) + '"><stop offset="0" stop-color="#fff" stop-opacity=".95"/><stop offset=".35" stop-color="' + c2 + '"/><stop offset="1" stop-color="' + c1 + '" stop-opacity="0"/></radialGradient></defs>' +
      aneis + '<circle cx="' + cx + '" cy="' + cy + '" r="' + r + '" fill="url(#sol-' + N.esc(o.id) + ')"/>' +
      '<rect x="0" y="300" width="760" height="120" fill="#07060d" fill-opacity=".55"/>' + linhas + '</svg>';
  }

  function naLista(o) { return !!(N.lista && N.lista.tem && N.lista.tem(o.id)); }

  function montar() {
    var o = lista[atual], e = N.esc;
    var c1 = o.cores && o.cores[0] || '#00f0ff';
    var c2 = o.cores && o.cores[1] || '#ff2bd6';
    var fundo = urlImagem(o.fundo);
    var tmdb = urlLink(o.tmdb);
    var classif = o.classificacao ? (o.classificacao === 'L' ? 'Livre' : o.classificacao + ' anos') : '';
    var chips = [N.tipoNome[o.tipo] || o.tipo, o.ano, classif, extra(o)]
      .concat((o.generos || []).slice(0, 2)).filter(Boolean)
      .map(function (t) { return '<span class="chip">' + e(t) + '</span>'; }).join('');
    var pontos = lista.length > 1 ? '<div class="destaque__pontos">' + lista.map(function (x, i) {
      return '<button type="button" class="destaque__ponto" data-i="' + i + '" aria-label="Destaque ' + (i + 1) + ': ' + e(x.titulo) + '"' +
        (i === atual ? ' aria-current="true"' : '') + '></button>';
    }).join('') + '</div>' : '';
    var ativo = naLista(o);
    alvo.innerHTML =
      '<article class="destaque' + (fundo ? ' destaque--com-fundo' : '') + '" style="--c1:' + e(c1) + ';--c2:' + e(c2) + '">' +
        '<div class="destaque__fundo">' +
          (fundo ? '<img class="destaque__backdrop" src="' + e(fundo) + '" alt="" decoding="async">' : '') +
        '</div>' +
        '<div class="destaque__texto">' +
          '<span class="destaque__selo chip">' + (o.top10 ? 'Top ' + e(o.top10) + ' hoje' : 'Em destaque') + '</span>' +
          '<h2 class="destaque__titulo glitch" data-text="' + e(o.titulo) + '">' + e(o.titulo) + '</h2>' +
          (o.tagline ? '<p class="destaque__tagline">' + e(o.tagline) + '</p>' : '') +
          '<div class="destaque__meta">' + chips + '<span class="card__nota">' + nota(o.nota) + '</span></div>' +
          '<p class="destaque__sinopse">' + e(o.sinopse) + '</p>' +
          '<div class="destaque__acoes">' +
            '<button type="button" class="btn btn--primario" data-acao="ver">Ver detalhes</button>' +
            '<button type="button" class="btn btn--lista' + (ativo ? ' is-ativo' : '') + '" data-acao="lista" aria-pressed="' + ativo + '">' +
              (ativo ? '✓ Na Minha Lista' : '+ Minha Lista') + '</button>' +
            (tmdb ? '<a class="btn btn--tmdb" href="' + e(tmdb) + '" target="_blank" rel="noopener noreferrer">Ver no TMDB</a>' : '') +
          '</div>' +
        '</div>' +
        '<div class="destaque__arte" aria-hidden="true">' + arte(o) + '</div>' +
        pontos + (reduzir || lista.length < 2 ? '' : '<span class="destaque__tempo" aria-hidden="true"></span>') +
      '</article>';
  }

  function ir(i) { atual = (i + lista.length) % lista.length; montar(); }
  function girar() {
    clearInterval(relogio);
    if (reduzir || lista.length < 2) return;
    relogio = setInterval(function () { if (!pausado && !document.hidden) ir(atual + 1); }, 8000);
  }

  alvo.addEventListener('error', function (ev) {
    var img = ev.target;
    if (!img || img.tagName !== 'IMG' || !img.classList.contains('destaque__backdrop')) return;
    var art = img.closest('.destaque');
    if (img.parentNode) img.parentNode.removeChild(img);
    if (art) art.classList.remove('destaque--com-fundo');
  }, true);

  alvo.addEventListener('click', function (ev) {
    var b = ev.target.closest('button');
    if (!b) return;
    if (b.dataset.i != null) { ir(+b.dataset.i); girar(); return; }
    var o = lista[atual];
    if (b.dataset.acao === 'ver') N.abrirObra(o.id);
    if (b.dataset.acao === 'lista' && N.lista && N.lista.alternar) N.lista.alternar(o.id);
  });
  // Não troca a obra enquanto a pessoa lê ou usa os botões.
  alvo.addEventListener('mouseenter', function () { pausado = true; });
  alvo.addEventListener('mouseleave', function () { pausado = false; });
  alvo.addEventListener('focusin', function () { pausado = true; });
  alvo.addEventListener('focusout', function () { pausado = false; });
  document.addEventListener('neonflix:lista', function () {
    var foco = document.activeElement && alvo.contains(document.activeElement) ? document.activeElement.dataset.acao : null;
    montar();
    if (foco) { var b = alvo.querySelector('[data-acao="' + foco + '"]'); if (b) b.focus(); }
  });

  montar();
  girar();
})();
