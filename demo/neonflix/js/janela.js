// Neonflix Vitrine: janela da obra (Claude). Ver CONTRATO.md.
(function () {
  'use strict';
  var N = window.Neonflix = window.Neonflix || {};
  var raiz = null;
  var obraAtual = null;
  var voltarFoco = null;
  var navIds = [];
  var iniciado = false;

  function esc(t) {
    return N.esc ? N.esc(t) : String(t == null ? '' : t).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }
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
  function codigoTrailer(v) {
    if (typeof v !== 'string') return '';
    var s = v.trim();
    return /^[A-Za-z0-9_-]{6,20}$/.test(s) ? s : '';
  }
  function notaTxt(n) { return (Number(n) || 0).toFixed(1).replace('.', ','); }
  function coresStyle(o) {
    var c = o.cores || [];
    return '--c1:' + esc(c[0] || '#00f0ff') + ';--c2:' + esc(c[1] || c[0] || '#ff2bd6');
  }
  function duracao(o) {
    if (o.tipo === 'filme') return o.duracao || '';
    if (o.temporadas) return o.temporadas + (o.temporadas === 1 ? ' temporada' : ' temporadas');
    if (typeof o.duracao === 'number') return o.duracao + (o.duracao === 1 ? ' temporada' : ' temporadas');
    return o.duracao || '';
  }
  function naLista(id) {
    return !!(N.lista && typeof N.lista.tem === 'function' && N.lista.tem(id));
  }
  function parecidos(o) {
    var gs = o.generos || [];
    var todos = (N.obras || []).filter(function (x) {
      return x.id !== o.id && (x.tipo === o.tipo || (x.generos || []).some(function (g) { return gs.indexOf(g) >= 0; }));
    });
    // quem tem gênero em comum vem primeiro
    function pontos(x) {
      return (x.generos || []).filter(function (g) { return gs.indexOf(g) >= 0; }).length * 2 + (x.tipo === o.tipo ? 1 : 0);
    }
    todos.sort(function (a, b) { return pontos(b) - pontos(a); });
    return todos.slice(0, 6);
  }

  function atualizarLista() {
    if (!raiz || !obraAtual) return;
    var b = raiz.querySelector('.btn--lista');
    if (!b) return;
    var on = naLista(obraAtual.id);
    b.classList.toggle('is-ativo', on);
    b.setAttribute('aria-pressed', on ? 'true' : 'false');
    b.textContent = on ? '✓ Na Minha Lista' : '+ Minha Lista';
  }

  function focaveis() {
    var l = raiz.querySelectorAll('button, a[href], iframe, [tabindex]:not([tabindex="-1"])');
    return Array.prototype.filter.call(l, function (e) {
      return !e.disabled && !e.hidden && (!e.closest || !e.closest('[hidden]'));
    });
  }

  function onTecla(e) {
    if (!raiz || raiz.hidden) return;
    if (e.key === 'Escape') { e.preventDefault(); fechar(); return; }
    if ((e.key === 'ArrowLeft' || e.key === 'ArrowRight') && obraAtual && navIds.length > 1) {
      var i = navIds.indexOf(obraAtual.id);
      if (i < 0) return;
      e.preventDefault();
      var j = (i + (e.key === 'ArrowRight' ? 1 : -1) + navIds.length) % navIds.length;
      abrir(navIds[j], true);
      return;
    }
    if (e.key !== 'Tab') return;
    var f = focaveis();
    if (!f.length) { e.preventDefault(); return; }
    var ini = f[0], fim = f[f.length - 1], at = document.activeElement;
    if (!raiz.contains(at)) { e.preventDefault(); ini.focus(); }
    else if (e.shiftKey && at === ini) { e.preventDefault(); fim.focus(); }
    else if (!e.shiftKey && at === fim) { e.preventDefault(); ini.focus(); }
  }

  function fecharTrailer(retornarFoco) {
    if (!raiz) return;
    var box = raiz.querySelector('.janela__player');
    if (box) {
      var iframe = box.querySelector('iframe');
      if (iframe) {
        try { iframe.src = 'about:blank'; } catch (e) { /* noop */ }
      }
      box.innerHTML = '';
      box.hidden = true;
    }
    var btn = raiz.querySelector('.janela__trailer');
    if (btn) {
      btn.setAttribute('aria-expanded', 'false');
      if (retornarFoco && typeof btn.focus === 'function') btn.focus();
    }
  }

  function abrirTrailer() {
    if (!raiz || !obraAtual) return;
    var id = codigoTrailer(obraAtual.trailer);
    if (!id) return;
    var box = raiz.querySelector('.janela__player');
    if (!box) return;
    var semMovimento = !!(window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches);
    if (!box.hidden && box.querySelector('iframe')) {
      if (box.scrollIntoView) {
        box.scrollIntoView({ block: 'center', behavior: semMovimento ? 'auto' : 'smooth' });
      }
      var jaFechar = box.querySelector('.janela__fechar-video');
      if (jaFechar) {
        try { jaFechar.focus({ preventScroll: true }); } catch (e) { jaFechar.focus(); }
      }
      return;
    }
    var url = 'https://www.youtube-nocookie.com/embed/' + encodeURIComponent(id) + '?autoplay=1';
    box.innerHTML =
      '<div class="janela__player-topo">' +
        '<span class="janela__player-titulo">▶ Trailer · ' + esc(obraAtual.titulo) + '</span>' +
        '<button type="button" class="btn janela__fechar-video" aria-label="Fechar vídeo">✕ Fechar vídeo</button>' +
      '</div>' +
      '<div class="janela__player-quadro">' +
        '<iframe class="janela__iframe" src="' + esc(url) + '" title="Trailer de ' + esc(obraAtual.titulo) + '" ' +
          'allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" ' +
          'referrerpolicy="strict-origin-when-cross-origin" allowfullscreen></iframe>' +
      '</div>';
    box.hidden = false;
    var btn = raiz.querySelector('.janela__trailer');
    if (btn) btn.setAttribute('aria-expanded', 'true');
    if (box.scrollIntoView) {
      box.scrollIntoView({ block: 'center', behavior: semMovimento ? 'auto' : 'smooth' });
    }
    var fecharBtn = box.querySelector('.janela__fechar-video');
    if (fecharBtn) {
      try { fecharBtn.focus({ preventScroll: true }); } catch (e) { fecharBtn.focus(); }
    }
  }

  function fechar() {
    if (!raiz || raiz.hidden) return;
    fecharTrailer(false);
    raiz.hidden = true;
    raiz.innerHTML = '';
    obraAtual = null;
    document.body.classList.remove('sem-rolagem');
    document.removeEventListener('keydown', onTecla, true);
    var f = voltarFoco;
    voltarFoco = null;
    if (f && typeof f.focus === 'function' && document.contains(f)) f.focus();
  }

  function capaCardPequeno(x) {
    var titulo = esc(x.titulo);
    var url = urlImagem(x.capa);
    if (url) {
      return '<span class="card__capa card__capa--poster" style="' + coresStyle(x) + '">' +
        '<img class="card__poster" src="' + esc(url) + '" alt="' + titulo + '" loading="lazy" decoding="async">' +
        '<span class="card__capa-titulo" aria-hidden="true">' + titulo + '</span>' +
        '</span>';
    }
    return '<span class="card__capa" style="' + coresStyle(x) + '"><span class="card__capa-titulo" aria-hidden="true">' + titulo + '</span></span>';
  }

  function montar(o) {
    var chips = ['<span class="chip">' + esc(N.tipoNome ? N.tipoNome[o.tipo] || o.tipo : o.tipo) + '</span>'];
    if (o.ano) chips.push('<span class="chip">' + esc(o.ano) + '</span>');
    if (o.classificacao) chips.push('<span class="chip">Classificação ' + esc(o.classificacao) + '</span>');
    var d = duracao(o);
    if (d) chips.push('<span class="chip">' + esc(d) + '</span>');
    (o.generos || []).forEach(function (g) { chips.push('<span class="chip">' + esc(g) + '</span>'); });
    if (o.top10) chips.push('<span class="chip chip--top">TOP ' + esc(o.top10) + ' hoje</span>');
    var nota = Math.max(0, Math.min(10, Number(o.nota) || 0));
    var fundo = urlImagem(o.fundo);
    var capa = urlImagem(o.capa);
    var tmdb = urlLink(o.tmdb);
    var trailerId = codigoTrailer(o.trailer);

    var pr = parecidos(o).map(function (x) {
      return '<button type="button" class="card card--pequeno" data-id="' + esc(x.id) + '" aria-label="Abrir ' + esc(x.titulo) + '">' +
        capaCardPequeno(x) +
        '<span class="card__titulo">' + esc(x.titulo) + '</span>' +
        '<span class="card__meta">' + esc(x.ano) + ' · <span class="card__nota">★ ' + notaTxt(x.nota) + '</span></span></button>';
    }).join('');

    var posterHtml = capa
      ? '<div class="janela__poster-wrap"><img class="janela__poster" src="' + esc(capa) + '" alt="' + esc(o.titulo) + '" loading="lazy" decoding="async"></div>'
      : '';

    raiz.innerHTML =
      '<div class="janela__fundo" data-fechar="1"></div>' +
      '<div class="janela__painel vidro" role="dialog" aria-modal="true" aria-labelledby="janela-titulo" style="' + coresStyle(o) + '">' +
        '<button type="button" class="btn janela__fechar" aria-label="Fechar">×</button>' +
        '<div class="janela__capa' + (fundo ? ' janela__capa--fundo' : '') + '" style="' + coresStyle(o) + '">' +
          (fundo ? '<img class="janela__backdrop" src="' + esc(fundo) + '" alt="" decoding="async">' : '') +
          '<div class="janela__arte"></div>' +
          (fundo ? '' : '<span class="janela__capa-titulo">' + esc(o.titulo) + '</span>') +
        '</div>' +
        '<div class="janela__corpo">' +
          '<div class="janela__detalhes' + (capa ? ' janela__detalhes--com-poster' : '') + '">' +
            posterHtml +
            '<div class="janela__info">' +
              '<h2 id="janela-titulo">' + esc(o.titulo) + '</h2>' +
              (o.tagline ? '<p class="janela__tagline" style="font-style:italic">' + esc(o.tagline) + '</p>' : '') +
              '<div class="janela__chips">' + chips.join('') + '</div>' +
              '<p class="card__nota">★ ' + notaTxt(o.nota) + '</p>' +
              '<div class="janela__barra" role="img" aria-label="Nota ' + notaTxt(o.nota) + ' de 10" style="display:block;height:6px;border-radius:3px;background:rgba(255,255,255,.12);overflow:hidden"><span style="display:block;height:100%;width:' + (nota * 10) + '%;background:linear-gradient(90deg,var(--c1),var(--c2))"></span></div>' +
              '<p class="janela__sinopse">' + esc(o.sinopse) + '</p>' +
              '<div class="janela__acoes">' +
                (trailerId ? '<button type="button" class="btn btn--primario janela__trailer" aria-expanded="false">▶ Assistir trailer</button>' : '') +
                '<button type="button" class="btn btn--lista" aria-pressed="false">+ Minha Lista</button>' +
                (tmdb ? '<a class="btn btn--tmdb" href="' + esc(tmdb) + '" target="_blank" rel="noopener noreferrer">Ver no TMDB</a>' : '') +
              '</div>' +
            '</div>' +
          '</div>' +
          (trailerId ? '<section class="janela__player" aria-label="Trailer de ' + esc(o.titulo) + '" hidden></section>' : '') +
          (pr ? '<section class="janela__parecidos" aria-label="Parecidos"><h3>Parecidos</h3><div class="janela__trilho">' + pr + '</div></section>' : '') +
        '</div>' +
      '</div>';
    atualizarLista();
  }

  function abrir(id, manterNav) {
    var o = N.obra ? N.obra(id) : null;
    if (!o) return;
    if (!iniciado) iniciar();
    if (manterNav !== true || navIds.indexOf(o.id) < 0) {
      navIds = [o.id].concat(parecidos(o).map(function (x) { return x.id; }));
    }
    raiz = document.getElementById('janela');
    if (!raiz) return;
    var jaAberta = !raiz.hidden;
    if (jaAberta) fecharTrailer(false);
    else voltarFoco = document.activeElement;
    obraAtual = o;
    montar(o);
    raiz.hidden = false;
    document.body.classList.add('sem-rolagem');
    if (!jaAberta) document.addEventListener('keydown', onTecla, true);
    var fe = raiz.querySelector('.janela__fechar');
    if (fe) fe.focus();
  }

  function iniciar() {
    if (iniciado) return;
    raiz = document.getElementById('janela');
    if (!raiz) return;
    iniciado = true;
    raiz.addEventListener('error', function (e) {
      var img = e.target;
      if (!img || img.tagName !== 'IMG') return;
      if (img.classList.contains('janela__backdrop')) {
        var capaTopo = img.closest('.janela__capa');
        if (img.parentNode) img.parentNode.removeChild(img);
        if (capaTopo) capaTopo.classList.remove('janela__capa--fundo');
        return;
      }
      if (img.classList.contains('janela__poster')) {
        var wrap = img.closest('.janela__poster-wrap');
        var det = img.closest('.janela__detalhes');
        if (wrap && wrap.parentNode) wrap.parentNode.removeChild(wrap);
        if (det) det.classList.remove('janela__detalhes--com-poster');
        return;
      }
      if (img.classList.contains('card__poster')) {
        var cardCapa = img.closest('.card__capa');
        if (img.parentNode) img.parentNode.removeChild(img);
        if (cardCapa) {
          cardCapa.classList.remove('card__capa--poster');
          if (typeof N.decorarCapa === 'function') N.decorarCapa(cardCapa);
        }
      }
    }, true);
    raiz.addEventListener('click', function (e) {
      var alvo = e.target;
      if (!alvo || !alvo.closest) return;
      if (alvo.closest('.janela__fechar') || alvo.hasAttribute('data-fechar')) { fechar(); return; }
      if (alvo.closest('.janela__fechar-video')) { fecharTrailer(true); return; }
      var tr = alvo.closest('.janela__trailer');
      if (tr) {
        abrirTrailer();
        return;
      }
      var bl = alvo.closest('.btn--lista');
      if (bl) {
        if (obraAtual && N.lista && typeof N.lista.alternar === 'function') N.lista.alternar(obraAtual.id);
        atualizarLista();
        return;
      }
      var card = alvo.closest('.janela__parecidos .card');
      if (card) abrir(card.getAttribute('data-id'), true);
    });
    document.addEventListener('neonflix:lista', atualizarLista);
    var m = /[#&]obra=([^&]+)/.exec(location.hash || '');
    if (m) { try { abrir(decodeURIComponent(m[1])); } catch (e) { /* hash inválido */ } }
  }

  N.abrirObra = abrir;
  N.fecharObra = fechar;

  if (document.readyState === 'complete') iniciar();
  else window.addEventListener('load', iniciar);
})();
