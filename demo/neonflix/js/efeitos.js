// Neonflix Vitrine — partículas neon interativas e inclinação 3D (Equipe Antigravity). Ver CONTRATO.md.
(function () {
  'use strict';

  var mqReduzido = window.matchMedia
    ? window.matchMedia('(prefers-reduced-motion: reduce)')
    : null;
  var movimentoReduzido = !!(mqReduzido && mqReduzido.matches);

  /* =========================================================================
   * 1. Partículas animadas no <canvas id="particulas"> que fogem do mouse
   * ========================================================================= */
  var canvas = document.getElementById('particulas');
  var ctx = canvas && canvas.getContext ? canvas.getContext('2d') : null;

  var CORES = [
    { r: 0, g: 240, b: 255 },   // --ciano (#00f0ff)
    { r: 255, g: 43, b: 214 },  // --magenta (#ff2bd6)
    { r: 139, g: 92, b: 246 }   // --roxo (#8b5cf6)
  ];

  var RAIO_CONEXAO = 128;
  var RAIO_CONEXAO_SQ = RAIO_CONEXAO * RAIO_CONEXAO;
  var RAIO_FUGA = 148;
  var RAIO_FUGA_SQ = RAIO_FUGA * RAIO_FUGA;
  var VEL_MAX = 4.2;

  var largura = 0;
  var altura = 0;
  var particulas = [];
  var rafId = 0;
  var resizeTimer = 0;
  var mouse = { x: -9999, y: -9999, ativo: false };

  function aleatorio(min, max) {
    return min + Math.random() * (max - min);
  }

  function criarParticula() {
    var angulo = Math.random() * Math.PI * 2;
    var vel = aleatorio(0.18, 0.55);
    var bvx = Math.cos(angulo) * vel;
    var bvy = Math.sin(angulo) * vel;
    return {
      x: Math.random() * largura,
      y: Math.random() * altura,
      vx: bvx,
      vy: bvy,
      baseVx: bvx,
      baseVy: bvy,
      raio: aleatorio(1.3, 2.7),
      cor: CORES[Math.floor(Math.random() * CORES.length)],
      alfa: aleatorio(0.48, 0.92)
    };
  }

  function calcularQuantidade() {
    var area = largura * altura;
    return Math.max(36, Math.min(88, Math.floor(area / 18500)));
  }

  function redimensionarCanvas() {
    if (!canvas || !ctx) return;
    var dpr = Math.min(window.devicePixelRatio || 1, 2);
    largura = window.innerWidth || document.documentElement.clientWidth || 1024;
    altura = window.innerHeight || document.documentElement.clientHeight || 768;

    canvas.width = Math.floor(largura * dpr);
    canvas.height = Math.floor(altura * dpr);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

    var alvo = calcularQuantidade();
    if (particulas.length === 0) {
      for (var i = 0; i < alvo; i++) {
        particulas.push(criarParticula());
      }
    } else if (particulas.length < alvo) {
      while (particulas.length < alvo) {
        particulas.push(criarParticula());
      }
    } else if (particulas.length > alvo) {
      particulas.length = alvo;
    }

    for (var j = 0; j < particulas.length; j++) {
      if (particulas[j].x > largura) particulas[j].x = Math.random() * largura;
      if (particulas[j].y > altura) particulas[j].y = Math.random() * altura;
    }
  }

  function limparCanvas() {
    if (!ctx) return;
    ctx.clearRect(0, 0, largura, altura);
  }

  function atualizarEdesenhar() {
    rafId = 0;
    if (!ctx || movimentoReduzido || document.hidden) return;

    ctx.clearRect(0, 0, largura, altura);

    var total = particulas.length;
    var i, j, p, q, dx, dy, distSq, dist, forca, opacidade, vSq, fator;

    for (i = 0; i < total; i++) {
      p = particulas[i];

      // Repulsão suave: partículas fogem do ponteiro do mouse
      if (mouse.ativo) {
        dx = p.x - mouse.x;
        dy = p.y - mouse.y;
        distSq = dx * dx + dy * dy;
        if (distSq < RAIO_FUGA_SQ && distSq > 0.01) {
          dist = Math.sqrt(distSq);
          forca = (1 - dist / RAIO_FUGA) * 0.92;
          p.vx += (dx / dist) * forca;
          p.vy += (dy / dist) * forca;
        }
      }

      // Retorno gradual à velocidade de deriva natural
      p.vx += (p.baseVx - p.vx) * 0.032;
      p.vy += (p.baseVy - p.vy) * 0.032;

      vSq = p.vx * p.vx + p.vy * p.vy;
      if (vSq > VEL_MAX * VEL_MAX) {
        fator = VEL_MAX / Math.sqrt(vSq);
        p.vx *= fator;
        p.vy *= fator;
      }

      p.x += p.vx;
      p.y += p.vy;

      // Rebote suave nas bordas da tela
      if (p.x < 0) {
        p.x = 0;
        p.vx = Math.abs(p.vx);
        p.baseVx = Math.abs(p.baseVx);
      } else if (p.x > largura) {
        p.x = largura;
        p.vx = -Math.abs(p.vx);
        p.baseVx = -Math.abs(p.baseVx);
      }

      if (p.y < 0) {
        p.y = 0;
        p.vy = Math.abs(p.vy);
        p.baseVy = Math.abs(p.baseVy);
      } else if (p.y > altura) {
        p.y = altura;
        p.vy = -Math.abs(p.vy);
        p.baseVy = -Math.abs(p.baseVy);
      }
    }

    // Linhas finas entre partículas próximas
    ctx.lineWidth = 0.85;
    for (i = 0; i < total; i++) {
      p = particulas[i];
      for (j = i + 1; j < total; j++) {
        q = particulas[j];
        dx = p.x - q.x;
        dy = p.y - q.y;
        distSq = dx * dx + dy * dy;
        if (distSq < RAIO_CONEXAO_SQ) {
          dist = Math.sqrt(distSq);
          opacidade = (1 - dist / RAIO_CONEXAO) * 0.28;
          ctx.strokeStyle =
            'rgba(' + p.cor.r + ',' + p.cor.g + ',' + p.cor.b + ',' + opacidade.toFixed(3) + ')';
          ctx.beginPath();
          ctx.moveTo(p.x, p.y);
          ctx.lineTo(q.x, q.y);
          ctx.stroke();
        }
      }
    }

    // Pontos neon com halo discreto
    for (i = 0; i < total; i++) {
      p = particulas[i];
      ctx.fillStyle =
        'rgba(' + p.cor.r + ',' + p.cor.g + ',' + p.cor.b + ',' + (p.alfa * 0.22).toFixed(3) + ')';
      ctx.beginPath();
      ctx.arc(p.x, p.y, p.raio * 2.5, 0, Math.PI * 2);
      ctx.fill();

      ctx.fillStyle =
        'rgba(' + p.cor.r + ',' + p.cor.g + ',' + p.cor.b + ',' + p.alfa.toFixed(3) + ')';
      ctx.beginPath();
      ctx.arc(p.x, p.y, p.raio, 0, Math.PI * 2);
      ctx.fill();
    }

    rafId = window.requestAnimationFrame(atualizarEdesenhar);
  }

  function iniciarParticulas() {
    if (!canvas || !ctx || movimentoReduzido || document.hidden) return;
    if (!largura || !altura) redimensionarCanvas();
    if (!rafId) {
      rafId = window.requestAnimationFrame(atualizarEdesenhar);
    }
  }

  function pararParticulas(limpar) {
    if (rafId) {
      window.cancelAnimationFrame(rafId);
      rafId = 0;
    }
    if (limpar) limparCanvas();
  }

  if (canvas && ctx) {
    window.addEventListener(
      'pointermove',
      function (e) {
        if (e.pointerType === 'touch') return;
        mouse.x = e.clientX;
        mouse.y = e.clientY;
        mouse.ativo = true;
      },
      { passive: true }
    );

    document.documentElement.addEventListener(
      'pointerleave',
      function () {
        mouse.ativo = false;
      },
      { passive: true }
    );

    window.addEventListener('blur', function () {
      mouse.ativo = false;
    });

    window.addEventListener(
      'resize',
      function () {
        window.clearTimeout(resizeTimer);
        resizeTimer = window.setTimeout(function () {
          redimensionarCanvas();
          if (movimentoReduzido) limparCanvas();
        }, 120);
      },
      { passive: true }
    );

    document.addEventListener('visibilitychange', function () {
      if (document.hidden) {
        pararParticulas(false);
      } else {
        iniciarParticulas();
      }
    });

    redimensionarCanvas();
    if (!movimentoReduzido) {
      iniciarParticulas();
    } else {
      limparCanvas();
    }
  }

  /* =========================================================================
   * 1B. Partículas neon em volta e por dentro das letras do título NEONFLIX
   * ========================================================================= */
  var logoEl = document.querySelector('.logo--particulas');
  var logoCanvas = logoEl ? logoEl.querySelector('.logo__canvas') : null;
  var logoTexto = logoEl ? logoEl.querySelector('.logo__texto') : null;
  var logoCtx = logoCanvas && logoCanvas.getContext ? logoCanvas.getContext('2d') : null;

  var LOGO_CORES = [
    { r: 0, g: 240, b: 255 },    // ciano neon
    { r: 255, g: 43, b: 214 },   // magenta neon
    { r: 168, g: 130, b: 255 },  // roxo luminoso
    { r: 255, g: 255, b: 255 }   // centelha branca
  ];

  var logoW = 0;
  var logoH = 0;
  var logoPontosBorda = [];
  var logoPontosInternos = [];
  var logoParticulasFora = [];
  var logoParticulasDentro = [];
  var logoRafId = 0;
  var logoResizeTimer = 0;
  var logoTempo = 0;

  function escolherAleatorio(lista) {
    return lista[Math.floor(Math.random() * lista.length)];
  }

  function criarParticulaFora(vidaInicial) {
    var pt = escolherAleatorio(logoPontosBorda);
    var cor = LOGO_CORES[Math.floor(Math.random() * 3)]; // ciano, magenta ou roxo
    var alcance = aleatorio(5, 16);
    var tang = aleatorio(-0.55, 0.55);
    var vx = pt.nx * alcance - pt.ny * alcance * tang;
    var vy = pt.ny * alcance + pt.nx * alcance * tang - aleatorio(1.5, 5);
    return {
      ox: pt.x + pt.nx * aleatorio(1.2, 3.2),
      oy: pt.y + pt.ny * aleatorio(1.2, 3.2),
      dx: vx,
      dy: vy,
      vida: typeof vidaInicial === 'number' ? vidaInicial : 0,
      vel: aleatorio(0.0045, 0.0115),
      raio: aleatorio(1.0, 2.2),
      cor: cor,
      alfaMax: aleatorio(0.55, 0.95),
      estrela: Math.random() < 0.22
    };
  }

  function criarParticulaDentro() {
    var pt = escolherAleatorio(logoPontosInternos);
    var cor = LOGO_CORES[Math.floor(Math.random() * LOGO_CORES.length)];
    return {
      ox: pt.x,
      oy: pt.y,
      ampX: aleatorio(0.6, 1.8),
      ampY: aleatorio(0.6, 1.8),
      fase: aleatorio(0, Math.PI * 2),
      velFase: aleatorio(0.025, 0.06),
      raio: aleatorio(0.85, 1.65),
      cor: cor,
      alfaMax: aleatorio(0.52, 0.92),
      estrela: Math.random() < 0.28
    };
  }

  function construirMapaLogo() {
    if (!logoCanvas || !logoTexto || !logoCtx) return false;
    var cRect = logoCanvas.getBoundingClientRect();
    var tRect = logoTexto.getBoundingClientRect();
    if (!cRect.width || !cRect.height || !tRect.width || !tRect.height) return false;

    logoW = Math.max(1, Math.ceil(cRect.width));
    logoH = Math.max(1, Math.ceil(cRect.height));
    var dpr = Math.min(window.devicePixelRatio || 1, 2);
    logoCanvas.width = Math.round(logoW * dpr);
    logoCanvas.height = Math.round(logoH * dpr);
    logoCtx.setTransform(dpr, 0, 0, dpr, 0, 0);

    var off = document.createElement('canvas');
    off.width = logoW;
    off.height = logoH;
    var octx = off.getContext('2d');
    if (!octx) return false;

    var cs = window.getComputedStyle(logoTexto);
    var fontWeight = cs.fontWeight || '900';
    var fontSize = parseFloat(cs.fontSize) || 44;
    var fontFamily = cs.fontFamily || 'system-ui, sans-serif';
    var letterSpacing = parseFloat(cs.letterSpacing);
    if (!isFinite(letterSpacing)) letterSpacing = 0;
    var texto = (logoTexto.textContent || 'NEONFLIX').trim().toUpperCase();

    octx.font = fontWeight + ' ' + fontSize + 'px ' + fontFamily;
    octx.textBaseline = 'middle';
    octx.textAlign = 'left';
    octx.fillStyle = '#ffffff';

    var larguras = [];
    var totalW = 0;
    var i;
    for (i = 0; i < texto.length; i++) {
      var lw = octx.measureText(texto[i]).width;
      larguras.push(lw);
      totalW += lw;
      if (i < texto.length - 1) totalW += letterSpacing;
    }

    var startX = (tRect.left - cRect.left) + (tRect.width - totalW) * 0.5;
    var centerY = (tRect.top - cRect.top) + tRect.height * 0.52;
    var curX = startX;
    for (i = 0; i < texto.length; i++) {
      octx.fillText(texto[i], curX, centerY);
      curX += larguras[i] + letterSpacing;
    }

    var img;
    try {
      img = octx.getImageData(0, 0, logoW, logoH).data;
    } catch (err) {
      return false;
    }

    logoPontosBorda = [];
    logoPontosInternos = [];

    var passo = 2;
    var x, y, idx, a, aL, aR, aU, aD, nx, ny, mag;
    function alfaEm(px, py) {
      if (px < 0 || py < 0 || px >= logoW || py >= logoH) return 0;
      return img[(py * logoW + px) * 4 + 3];
    }

    for (y = 2; y < logoH - 2; y += passo) {
      for (x = 2; x < logoW - 2; x += passo) {
        idx = (y * logoW + x) * 4 + 3;
        a = img[idx];
        if (a <= 120) continue;

        aL = alfaEm(x - 2, y);
        aR = alfaEm(x + 2, y);
        aU = alfaEm(x, y - 2);
        aD = alfaEm(x, y + 2);

        if (aL <= 120 || aR <= 120 || aU <= 120 || aD <= 120) {
          nx = (aL <= 120 ? -1 : 0) + (aR <= 120 ? 1 : 0);
          ny = (aU <= 120 ? -1 : 0) + (aD <= 120 ? 1 : 0);
          mag = Math.sqrt(nx * nx + ny * ny) || 1;
          logoPontosBorda.push({ x: x, y: y, nx: nx / mag, ny: ny / mag });
        } else if (a > 150) {
          logoPontosInternos.push({ x: x, y: y });
        }
      }
    }

    // Fallback seguro caso o texto ainda não tenha rasterizado
    if (!logoPontosBorda.length) {
      var bx0 = Math.max(4, tRect.left - cRect.left);
      var by0 = Math.max(4, tRect.top - cRect.top);
      var bx1 = Math.min(logoW - 4, bx0 + tRect.width);
      var by1 = Math.min(logoH - 4, by0 + tRect.height);
      for (i = 0; i < 32; i++) {
        var frac = i / 32;
        logoPontosBorda.push({ x: bx0 + (bx1 - bx0) * frac, y: by0, nx: 0, ny: -1 });
        logoPontosBorda.push({ x: bx0 + (bx1 - bx0) * frac, y: by1, nx: 0, ny: 1 });
      }
    }
    if (!logoPontosInternos.length) {
      logoPontosInternos = logoPontosBorda.slice();
    }

    var qtdFora = Math.max(26, Math.min(48, Math.round(logoW / 8.5)));
    var qtdDentro = Math.max(24, Math.min(42, Math.round(logoW / 9.5)));

    logoParticulasFora = [];
    for (i = 0; i < qtdFora; i++) {
      logoParticulasFora.push(criarParticulaFora(Math.random()));
    }
    logoParticulasDentro = [];
    for (i = 0; i < qtdDentro; i++) {
      logoParticulasDentro.push(criarParticulaDentro());
    }
    return true;
  }

  function desenharCentelhaLogo(ctx2d, x, y, r, cor, alfa, estrela) {
    if (alfa <= 0.02) return;
    // Halo suave neon
    ctx2d.fillStyle =
      'rgba(' + cor.r + ',' + cor.g + ',' + cor.b + ',' + (alfa * 0.26).toFixed(3) + ')';
    ctx2d.beginPath();
    ctx2d.arc(x, y, r * 2.7, 0, Math.PI * 2);
    ctx2d.fill();

    // Núcleo brilhante
    ctx2d.fillStyle =
      'rgba(' + cor.r + ',' + cor.g + ',' + cor.b + ',' + alfa.toFixed(3) + ')';
    ctx2d.beginPath();
    ctx2d.arc(x, y, r, 0, Math.PI * 2);
    ctx2d.fill();

    // Brilho em cruz discreto nas centelhas mais vivas
    if (estrela && alfa > 0.52) {
      var braco = r * 3.1;
      ctx2d.strokeStyle =
        'rgba(255,255,255,' + (alfa * 0.65).toFixed(3) + ')';
      ctx2d.lineWidth = 0.75;
      ctx2d.beginPath();
      ctx2d.moveTo(x - braco, y);
      ctx2d.lineTo(x + braco, y);
      ctx2d.moveTo(x, y - braco);
      ctx2d.lineTo(x, y + braco);
      ctx2d.stroke();
    }
  }

  function desenharLogoQuadro(animar) {
    if (!logoCtx || !logoW || !logoH) return;
    logoCtx.clearRect(0, 0, logoW, logoH);
    logoCtx.save();
    logoCtx.globalCompositeOperation = 'lighter';

    var i, p, t, x, y, alfa;

    // 1. Partículas orbitando e emanando em volta das letras
    for (i = 0; i < logoParticulasFora.length; i++) {
      p = logoParticulasFora[i];
      if (animar) {
        p.vida += p.vel;
        if (p.vida >= 1) {
          logoParticulasFora[i] = criarParticulaFora(0);
          p = logoParticulasFora[i];
        }
      }
      t = animar ? p.vida : (0.28 + (i % 5) * 0.12);
      x = p.ox + p.dx * t;
      y = p.oy + p.dy * t;
      alfa = Math.sin(t * Math.PI) * p.alfaMax;
      desenharCentelhaLogo(logoCtx, x, y, p.raio * (0.75 + 0.35 * Math.sin(t * Math.PI)), p.cor, alfa, p.estrela);
    }

    // 2. Micro-partículas cintilando por dentro dos traços das letras (sem tampar a leitura)
    for (i = 0; i < logoParticulasDentro.length; i++) {
      p = logoParticulasDentro[i];
      if (animar) {
        p.fase += p.velFase;
      }
      x = p.ox + (animar ? Math.cos(p.fase + logoTempo * 0.015) * p.ampX : 0);
      y = p.oy + (animar ? Math.sin(p.fase * 1.15) * p.ampY : 0);
      alfa = (0.18 + 0.82 * (0.5 + 0.5 * Math.sin(p.fase))) * p.alfaMax;
      desenharCentelhaLogo(logoCtx, x, y, p.raio, p.cor, alfa, p.estrela);
    }

    logoCtx.restore();
  }

  function loopLogo() {
    logoRafId = 0;
    if (!logoCtx || movimentoReduzido || document.hidden) return;
    logoTempo += 1;
    desenharLogoQuadro(true);
    logoRafId = window.requestAnimationFrame(loopLogo);
  }

  function iniciarLogoParticulas() {
    if (!logoCanvas || !logoCtx || !logoTexto) return;
    if (!logoPontosBorda.length) {
      if (!construirMapaLogo()) return;
    }
    if (movimentoReduzido) {
      pararLogoParticulas(false);
      desenharLogoQuadro(false);
      return;
    }
    if (document.hidden) return;
    if (!logoRafId) {
      logoRafId = window.requestAnimationFrame(loopLogo);
    }
  }

  function pararLogoParticulas(limpar) {
    if (logoRafId) {
      window.cancelAnimationFrame(logoRafId);
      logoRafId = 0;
    }
    if (limpar && logoCtx) {
      logoCtx.clearRect(0, 0, logoW, logoH);
    }
  }

  if (logoCanvas && logoCtx && logoTexto) {
    window.addEventListener(
      'resize',
      function () {
        window.clearTimeout(logoResizeTimer);
        logoResizeTimer = window.setTimeout(function () {
          if (construirMapaLogo()) {
            if (movimentoReduzido) desenharLogoQuadro(false);
            else iniciarLogoParticulas();
          }
        }, 140);
      },
      { passive: true }
    );

    document.addEventListener('visibilitychange', function () {
      if (document.hidden) {
        pararLogoParticulas(false);
      } else {
        iniciarLogoParticulas();
      }
    });

    function inicializarLogo() {
      if (construirMapaLogo()) {
        iniciarLogoParticulas();
      }
    }

    inicializarLogo();
    if (document.fonts && document.fonts.ready && typeof document.fonts.ready.then === 'function') {
      document.fonts.ready.then(inicializarLogo);
    }
    window.addEventListener('load', inicializarLogo);
  }

  /* =========================================================================
   * 2. Inclinação 3D dos .card seguindo o mouse (delegação no document)
   * ========================================================================= */
  var MAX_INCLINACAO = 10; // graus
  var cardAtivo = null;

  function resetarCard(card) {
    if (!card) return;
    card.style.setProperty('--rx', '0deg');
    card.style.setProperty('--ry', '0deg');
    card.style.setProperty('--mx', '50%');
    card.style.setProperty('--my', '50%');
    card.classList.remove('is-tilting');
  }

  function atualizarInclinacaoCard(e) {
    if (e.pointerType === 'touch') return;

    if (movimentoReduzido) {
      if (cardAtivo) {
        resetarCard(cardAtivo);
        cardAtivo = null;
      }
      return;
    }

    var alvo = e.target;
    var card = alvo && alvo.closest ? alvo.closest('.card') : null;

    if (cardAtivo && cardAtivo !== card) {
      resetarCard(cardAtivo);
      cardAtivo = null;
    }

    if (!card) return;

    var rect = card.getBoundingClientRect();
    if (!rect.width || !rect.height) return;

    var px = (e.clientX - rect.left) / rect.width;
    var py = (e.clientY - rect.top) / rect.height;
    if (px < 0) px = 0;
    else if (px > 1) px = 1;
    if (py < 0) py = 0;
    else if (py > 1) py = 1;

    var rx = (0.5 - py) * 2 * MAX_INCLINACAO;
    var ry = (px - 0.5) * 2 * MAX_INCLINACAO;

    card.style.setProperty('--rx', rx.toFixed(2) + 'deg');
    card.style.setProperty('--ry', ry.toFixed(2) + 'deg');
    card.style.setProperty('--mx', (px * 100).toFixed(1) + '%');
    card.style.setProperty('--my', (py * 100).toFixed(1) + '%');

    if (cardAtivo !== card) {
      card.classList.add('is-tilting');
      cardAtivo = card;
    }
  }

  function limparCardAtivo() {
    if (cardAtivo) {
      resetarCard(cardAtivo);
      cardAtivo = null;
    }
  }

  document.addEventListener('pointermove', atualizarInclinacaoCard, { passive: true });
  document.addEventListener('pointercancel', limparCardAtivo, { passive: true });
  document.documentElement.addEventListener('pointerleave', limparCardAtivo, { passive: true });
  window.addEventListener('blur', limparCardAtivo);
  window.addEventListener('scroll', limparCardAtivo, { passive: true });

  /* =========================================================================
   * 3. Reação dinâmica a mudanças de prefers-reduced-motion
   * ========================================================================= */
  function aoMudarPreferenciaMovimento(e) {
    movimentoReduzido = !!e.matches;
    if (movimentoReduzido) {
      pararParticulas(true);
      pararLogoParticulas(false);
      desenharLogoQuadro(false);
      limparCardAtivo();
    } else {
      redimensionarCanvas();
      iniciarParticulas();
      iniciarLogoParticulas();
    }
  }

  if (mqReduzido) {
    if (typeof mqReduzido.addEventListener === 'function') {
      mqReduzido.addEventListener('change', aoMudarPreferenciaMovimento);
    } else if (typeof mqReduzido.addListener === 'function') {
      mqReduzido.addListener(aoMudarPreferenciaMovimento);
    }
  }

  /* =========================================================================
   * 4. Capas desenhadas em SVG procedural (.card__arte) por gênero e hash
   * ========================================================================= */
  var SVG_NS = 'http://www.w3.org/2000/svg';
  var COR_PADRAO_1 = '#00f0ff';
  var COR_PADRAO_2 = '#ff2bd6';
  var COR_SEGURA_RE = /^(#[0-9a-f]{3,8}|rgba?\(\s*\d{1,3}\s*,\s*\d{1,3}\s*,\s*\d{1,3}(?:\s*,\s*(?:0|1|0?\.\d+))?\s*\)|hsla?\(\s*\d{1,3}(?:deg)?\s*,\s*\d{1,3}%\s*,\s*\d{1,3}%(?:\s*,\s*(?:0|1|0?\.\d+))?\s*\))$/i;
  var arteContador = 0;

  function sanitizarCor(valor, padrao) {
    if (typeof valor !== 'string') return padrao;
    var limpa = valor.trim();
    return COR_SEGURA_RE.test(limpa) ? limpa : padrao;
  }

  function hashTexto(texto) {
    var s = String(texto || 'neonflix');
    var h = 2166136261;
    for (var i = 0; i < s.length; i++) {
      h ^= s.charCodeAt(i);
      h = Math.imul(h, 16777619);
    }
    return h >>> 0;
  }

  function criarPrng(semente) {
    var a = (semente || 1) >>> 0;
    return function () {
      a = (a + 0x6d2b79f5) | 0;
      var t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }

  function entre(rng, min, max) {
    return min + rng() * (max - min);
  }

  function num(v) {
    return String(Math.round(v * 100) / 100);
  }

  function normalizarGeneroTexto(texto) {
    var s = String(texto || '').trim();
    if (typeof s.normalize === 'function') {
      s = s.normalize('NFD').replace(/[\u0300-\u036f]/g, '');
    } else {
      s = s
        .replace(/[áàâãä]/gi, 'a')
        .replace(/[éèêë]/gi, 'e')
        .replace(/[íìîï]/gi, 'i')
        .replace(/[óòôõö]/gi, 'o')
        .replace(/[úùûü]/gi, 'u')
        .replace(/[ç]/gi, 'c');
    }
    return s.toLowerCase();
  }

  function classificarGenero(genero) {
    var g = normalizarGeneroTexto(genero);
    if (!g) return 'padrao';
    if (g.indexOf('ficcao') >= 0 || g.indexOf('sci-fi') >= 0) return 'ficcao';
    if (g.indexOf('terror') >= 0 || g.indexOf('horror') >= 0) return 'terror';
    if (g.indexOf('romance') >= 0) return 'romance';
    if (g.indexOf('acao') >= 0) return 'acao';
    if (g.indexOf('fantasia') >= 0) return 'fantasia';
    if (g.indexOf('misterio') >= 0) return 'misterio';
    if (g.indexOf('suspense') >= 0) return 'suspense';
    if (g.indexOf('comedia') >= 0) return 'comedia';
    if (g.indexOf('drama') >= 0) return 'drama';
    if (g.indexOf('aventura') >= 0) return 'aventura';
    if (g.indexOf('crime') >= 0) return 'crime';
    if (g.indexOf('musical') >= 0) return 'musical';
    if (g.indexOf('esporte') >= 0) return 'esporte';
    if (g.indexOf('familia') >= 0) return 'familia';
    return 'padrao';
  }

  function svgEl(tag, attrs, pai) {
    var no = document.createElementNS(SVG_NS, tag);
    if (attrs) {
      var chaves = Object.keys(attrs);
      for (var i = 0; i < chaves.length; i++) {
        var k = chaves[i];
        var val = attrs[k];
        if (val !== undefined && val !== null) {
          no.setAttribute(k, String(val));
        }
      }
    }
    if (pai) pai.appendChild(no);
    return no;
  }

  function addGradienteLinear(defs, id, x1, y1, x2, y2, paradas) {
    var grad = svgEl('linearGradient', { id: id, x1: x1, y1: y1, x2: x2, y2: y2 }, defs);
    for (var i = 0; i < paradas.length; i++) {
      svgEl(
        'stop',
        {
          offset: paradas[i][0],
          'stop-color': paradas[i][1],
          'stop-opacity': paradas[i][2]
        },
        grad
      );
    }
    return grad;
  }

  function addGradienteRadial(defs, id, cx, cy, r, paradas) {
    var grad = svgEl('radialGradient', { id: id, cx: cx, cy: cy, r: r }, defs);
    for (var i = 0; i < paradas.length; i++) {
      svgEl(
        'stop',
        {
          offset: paradas[i][0],
          'stop-color': paradas[i][1],
          'stop-opacity': paradas[i][2]
        },
        grad
      );
    }
    return grad;
  }

  function desenharEstrela4(pai, cx, cy, r, cor, opacidade) {
    var d =
      'M' + num(cx) + ' ' + num(cy - r) +
      ' Q' + num(cx) + ' ' + num(cy) + ' ' + num(cx + r) + ' ' + num(cy) +
      ' Q' + num(cx) + ' ' + num(cy) + ' ' + num(cx) + ' ' + num(cy + r) +
      ' Q' + num(cx) + ' ' + num(cy) + ' ' + num(cx - r) + ' ' + num(cy) +
      ' Q' + num(cx) + ' ' + num(cy) + ' ' + num(cx) + ' ' + num(cy - r) + ' Z';
    svgEl('path', { d: d, fill: cor, opacity: num(opacidade) }, pai);
  }

  function desenharEstrelasFundo(pai, rng, c1, c2, qtd, yMax) {
    for (var i = 0; i < qtd; i++) {
      var x = entre(rng, 10, 230);
      var y = entre(rng, 10, yMax || 250);
      var r = entre(rng, 0.7, 2.1);
      var cor = i % 3 === 0 ? c1 : (i % 3 === 1 ? c2 : '#ffffff');
      svgEl('circle', {
        cx: num(x),
        cy: num(y),
        r: num(r),
        fill: cor,
        opacity: num(entre(rng, 0.25, 0.85))
      }, pai);
    }
  }

  function caminhoCoracao(cx, cy, s) {
    return (
      'M' + num(cx) + ' ' + num(cy + 14 * s) +
      ' C' + num(cx - 24 * s) + ' ' + num(cy - 2 * s) + ' ' +
        num(cx - 24 * s) + ' ' + num(cy - 22 * s) + ' ' +
        num(cx - 10 * s) + ' ' + num(cy - 22 * s) +
      ' C' + num(cx - 3 * s) + ' ' + num(cy - 22 * s) + ' ' +
        num(cx) + ' ' + num(cy - 15 * s) + ' ' +
        num(cx) + ' ' + num(cy - 11 * s) +
      ' C' + num(cx) + ' ' + num(cy - 15 * s) + ' ' +
        num(cx + 3 * s) + ' ' + num(cy - 22 * s) + ' ' +
        num(cx + 10 * s) + ' ' + num(cy - 22 * s) +
      ' C' + num(cx + 24 * s) + ' ' + num(cy - 22 * s) + ' ' +
        num(cx + 24 * s) + ' ' + num(cy - 2 * s) + ' ' +
        num(cx) + ' ' + num(cy + 14 * s) + ' Z'
    );
  }

  function desenharFiccao(g, c1, c2, rng, uid) {
    desenharEstrelasFundo(g, rng, c1, c2, 22, 210);
    var horizY = entre(rng, 206, 228);
    var fugaX = entre(rng, 96, 144);

    // Grade perspectiva cyberpunk na metade inferior
    var grade = svgEl('g', { stroke: c1, fill: 'none' }, g);
    for (var i = 0; i < 8; i++) {
      var t = i / 7;
      var y = horizY + Math.pow(t, 1.85) * (320 - horizY);
      svgEl('line', {
        x1: 0,
        y1: num(y),
        x2: 240,
        y2: num(y),
        'stroke-width': num(0.7 + t * 0.9),
        opacity: num(0.18 + t * 0.45)
      }, grade);
    }
    for (var j = -5; j <= 5; j++) {
      var bx = fugaX + j * 46;
      svgEl('line', {
        x1: num(fugaX + j * 4),
        y1: num(horizY),
        x2: num(bx),
        y2: 320,
        'stroke-width': 0.9,
        opacity: num(0.32 - Math.abs(j) * 0.035)
      }, grade);
    }
    svgEl('line', {
      x1: 0,
      y1: num(horizY),
      x2: 240,
      y2: num(horizY),
      stroke: c2,
      'stroke-width': 1.8,
      opacity: 0.72
    }, g);

    // Planeta central com anéis e órbitas
    var px = entre(rng, 96, 148);
    var py = entre(rng, 118, 152);
    var pr = entre(rng, 34, 44);
    var tilt = entre(rng, -24, -10);

    svgEl('circle', {
      cx: num(px),
      cy: num(py),
      r: num(pr * 1.95),
      fill: 'url(#' + uid + '-glow1)',
      opacity: 0.55
    }, g);

    // Órbita distante
    svgEl('ellipse', {
      cx: num(px),
      cy: num(py),
      rx: num(pr * 2.1),
      ry: num(pr * 0.72),
      fill: 'none',
      stroke: '#ffffff',
      'stroke-width': 0.8,
      'stroke-dasharray': '3 6',
      opacity: 0.3,
      transform: 'rotate(' + num(tilt + 18) + ' ' + num(px) + ' ' + num(py) + ')'
    }, g);

    // Metade traseira do anel
    svgEl('path', {
      d: 'M' + num(px - pr * 1.85) + ' ' + num(py) +
        ' A' + num(pr * 1.85) + ' ' + num(pr * 0.48) + ' 0 0 1 ' + num(px + pr * 1.85) + ' ' + num(py),
      fill: 'none',
      stroke: c2,
      'stroke-width': 4.5,
      opacity: 0.45,
      transform: 'rotate(' + num(tilt) + ' ' + num(px) + ' ' + num(py) + ')'
    }, g);

    // Corpo do planeta
    svgEl('circle', {
      cx: num(px),
      cy: num(py),
      r: num(pr),
      fill: 'url(#' + uid + '-g1)'
    }, g);
    svgEl('circle', {
      cx: num(px + pr * 0.24),
      cy: num(py + pr * 0.2),
      r: num(pr * 0.92),
      fill: '#07060d',
      opacity: 0.42
    }, g);
    svgEl('circle', {
      cx: num(px),
      cy: num(py),
      r: num(pr),
      fill: 'none',
      stroke: '#ffffff',
      'stroke-width': 1.1,
      opacity: 0.5
    }, g);

    // Metade frontal do anel
    var anelFront = 'M' + num(px - pr * 1.85) + ' ' + num(py) +
      ' A' + num(pr * 1.85) + ' ' + num(pr * 0.48) + ' 0 0 0 ' + num(px + pr * 1.85) + ' ' + num(py);
    svgEl('path', {
      d: anelFront,
      fill: 'none',
      stroke: c2,
      'stroke-width': 6.5,
      opacity: 0.25,
      transform: 'rotate(' + num(tilt) + ' ' + num(px) + ' ' + num(py) + ')'
    }, g);
    svgEl('path', {
      d: anelFront,
      fill: 'none',
      stroke: '#ffffff',
      'stroke-width': 1.8,
      opacity: 0.88,
      transform: 'rotate(' + num(tilt) + ' ' + num(px) + ' ' + num(py) + ')'
    }, g);

    // Lua satélite
    var angSat = entre(rng, 0.3, 2.7);
    var sx = px + Math.cos(angSat) * pr * 1.75;
    var sy = py - Math.sin(angSat) * pr * 1.1;
    svgEl('circle', { cx: num(sx), cy: num(sy), r: 5.5, fill: c1, opacity: 0.9 }, g);
    desenharEstrela4(g, entre(rng, 28, 72), entre(rng, 44, 96), 7, '#ffffff', 0.8);
  }

  function desenharTerror(g, c1, c2, rng, uid) {
    desenharEstrelasFundo(g, rng, c1, c2, 14, 150);

    // Lua brilhante/crescente
    var lx = entre(rng, 92, 154);
    var ly = entre(rng, 102, 134);
    var lr = entre(rng, 36, 46);

    svgEl('circle', {
      cx: num(lx),
      cy: num(ly),
      r: num(lr * 2.2),
      fill: 'url(#' + uid + '-glow2)',
      opacity: 0.65
    }, g);
    svgEl('circle', {
      cx: num(lx),
      cy: num(ly),
      r: num(lr),
      fill: 'url(#' + uid + '-g2)',
      opacity: 0.92
    }, g);

    // Recorte crescente ou lua cheia sombria
    if (rng() > 0.3) {
      svgEl('circle', {
        cx: num(lx + lr * 0.36),
        cy: num(ly - lr * 0.14),
        r: num(lr * 0.86),
        fill: '#080614',
        opacity: 0.94
      }, g);
    }

    // Silhueta sombria (galhos retorcidos / colina sinistra)
    var colinaY = entre(rng, 212, 232);
    svgEl('path', {
      d: 'M0 320 L0 ' + num(colinaY + 12) +
        ' Q70 ' + num(colinaY - 18) + ' 132 ' + num(colinaY + 8) +
        ' T240 ' + num(colinaY - 6) + ' L240 320 Z',
      fill: '#05040b',
      opacity: 0.88
    }, g);

    // Árvores/galhos ou monólito sombrio
    var tx = entre(rng, 52, 86);
    var arvore = svgEl('g', { stroke: '#05040b', 'stroke-linecap': 'round', fill: 'none' }, g);
    svgEl('path', {
      d: 'M' + num(tx) + ' 260 L' + num(tx + 4) + ' 172 L' + num(tx - 16) + ' 142 M' +
        num(tx + 4) + ' 186 L' + num(tx + 24) + ' 156 M' +
        num(tx + 2) + ' 198 L' + num(tx - 22) + ' 176',
      'stroke-width': 4.5,
      opacity: 0.92
    }, arvore);
    var tx2 = entre(rng, 166, 204);
    svgEl('path', {
      d: 'M' + num(tx2) + ' 268 L' + num(tx2 - 3) + ' 182 L' + num(tx2 + 18) + ' 152 M' +
        num(tx2 - 3) + ' 198 L' + num(tx2 - 22) + ' 168',
      'stroke-width': 3.8,
      opacity: 0.85
    }, arvore);

    // Camadas onduladas de névoa / bruma
    for (var n = 0; n < 4; n++) {
      var ny = 158 + n * 24;
      var amp = 14 + n * 4;
      var corNevoa = n % 2 === 0 ? c1 : c2;
      svgEl('path', {
        d: 'M-10 ' + num(ny) +
          ' C55 ' + num(ny - amp) + ' 115 ' + num(ny + amp) + ' 175 ' + num(ny - amp * 0.5) +
          ' S235 ' + num(ny + amp * 0.7) + ' 255 ' + num(ny) +
          ' L255 325 L-10 325 Z',
        fill: corNevoa,
        opacity: num(0.11 + n * 0.045)
      }, g);
      svgEl('path', {
        d: 'M-10 ' + num(ny) +
          ' C55 ' + num(ny - amp) + ' 115 ' + num(ny + amp) + ' 175 ' + num(ny - amp * 0.5) +
          ' S235 ' + num(ny + amp * 0.7) + ' 255 ' + num(ny),
        fill: 'none',
        stroke: corNevoa,
        'stroke-width': 1.2,
        opacity: 0.42
      }, g);
    }

    // Par de olhos sutis na penumbra
    var ox = entre(rng, 114, 152);
    var oy = entre(rng, 194, 214);
    svgEl('circle', { cx: num(ox - 5), cy: num(oy), r: 1.8, fill: c1, opacity: 0.85 }, g);
    svgEl('circle', { cx: num(ox + 5), cy: num(oy), r: 1.8, fill: c1, opacity: 0.85 }, g);
  }

  function desenharRomance(g, c1, c2, rng, uid) {
    // Ondas fluidas suaves atravessando a capa
    for (var w = 0; w < 5; w++) {
      var wy = 88 + w * 36;
      var dy = entre(rng, 22, 42) * (w % 2 === 0 ? 1 : -1);
      var cor = w % 2 === 0 ? c1 : c2;
      svgEl('path', {
        d: 'M-12 ' + num(wy) +
          ' C60 ' + num(wy - dy) + ' 155 ' + num(wy + dy) + ' 252 ' + num(wy - dy * 0.35),
        fill: 'none',
        stroke: cor,
        'stroke-width': num(2.2 + (w % 2) * 1.4),
        opacity: num(0.24 + w * 0.08)
      }, g);
    }

    // Coração central neon em camadas
    var cx = entre(rng, 108, 134);
    var cy = entre(rng, 146, 168);
    var esc = entre(rng, 2.25, 2.75);
    var rot = entre(rng, -11, 11);

    svgEl('circle', {
      cx: num(cx),
      cy: num(cy),
      r: 72,
      fill: 'url(#' + uid + '-glow1)',
      opacity: 0.58
    }, g);

    var grupoCoracao = svgEl('g', {
      transform: 'rotate(' + num(rot) + ' ' + num(cx) + ' ' + num(cy) + ')'
    }, g);

    // Aura do coração
    svgEl('path', {
      d: caminhoCoracao(cx, cy, esc * 1.08),
      fill: 'url(#' + uid + '-g1)',
      opacity: 0.24
    }, grupoCoracao);
    svgEl('path', {
      d: caminhoCoracao(cx, cy, esc),
      fill: 'none',
      stroke: c2,
      'stroke-width': 7,
      opacity: 0.28
    }, grupoCoracao);
    svgEl('path', {
      d: caminhoCoracao(cx, cy, esc),
      fill: 'none',
      stroke: 'url(#' + uid + '-g2)',
      'stroke-width': 2.5,
      opacity: 0.96
    }, grupoCoracao);
    // Coração interno deslocado
    svgEl('path', {
      d: caminhoCoracao(cx + 9, cy + 5, esc * 0.58),
      fill: 'none',
      stroke: c1,
      'stroke-width': 1.6,
      opacity: 0.78
    }, grupoCoracao);

    // Coração secundário pequeno e brilhos
    var cx2 = cx > 120 ? entre(rng, 44, 68) : entre(rng, 174, 198);
    var cy2 = entre(rng, 88, 122);
    svgEl('path', {
      d: caminhoCoracao(cx2, cy2, 0.72),
      fill: c2,
      opacity: 0.42
    }, g);

    for (var s = 0; s < 9; s++) {
      desenharEstrela4(
        g,
        entre(rng, 24, 216),
        entre(rng, 40, 250),
        entre(rng, 3.5, 9),
        s % 2 === 0 ? '#ffffff' : c1,
        entre(rng, 0.45, 0.92)
      );
    }
  }

  function desenharAcao(g, c1, c2, rng, uid) {
    // Linhas diagonais de velocidade
    var incl = entre(rng, 22, 34);
    var linhas = svgEl('g', {
      transform: 'rotate(' + num(-incl) + ' 120 160)'
    }, g);
    for (var i = 0; i < 14; i++) {
      var lx = -40 + i * 24;
      var ly = entre(rng, 20, 140);
      var comp = entre(rng, 90, 210);
      svgEl('line', {
        x1: num(lx),
        y1: num(ly),
        x2: num(lx),
        y2: num(ly + comp),
        stroke: i % 2 === 0 ? c1 : c2,
        'stroke-width': num(entre(rng, 1, 3.2)),
        opacity: num(entre(rng, 0.18, 0.52))
      }, linhas);
    }

    // Chevrons de impacto
    var chevY = entre(rng, 134, 166);
    for (var c = 0; c < 3; c++) {
      var dx = c * 22;
      svgEl('polyline', {
        points: num(36 + dx) + ',' + num(chevY - 38) + ' ' +
          num(68 + dx) + ',' + num(chevY) + ' ' +
          num(36 + dx) + ',' + num(chevY + 38),
        fill: 'none',
        stroke: c === 1 ? '#ffffff' : c1,
        'stroke-width': num(4.5 - c),
        'stroke-linejoin': 'miter',
        opacity: num(0.32 + c * 0.2)
      }, g);
    }

    // Raio / relâmpago principal diagonal
    var rx = entre(rng, 108, 148);
    var raioPts =
      num(rx + 42) + ',26 ' +
      num(rx - 8) + ',122 ' +
      num(rx + 26) + ',128 ' +
      num(rx - 32) + ',232 ' +
      num(rx + 6) + ',156 ' +
      num(rx - 22) + ',148 ' +
      num(rx + 18) + ',58';

    svgEl('circle', {
      cx: num(rx),
      cy: 145,
      r: 76,
      fill: 'url(#' + uid + '-glow1)',
      opacity: 0.52
    }, g);
    svgEl('polygon', {
      points: raioPts,
      fill: c2,
      opacity: 0.34,
      transform: 'translate(4, 3)'
    }, g);
    svgEl('polygon', {
      points: raioPts,
      fill: 'url(#' + uid + '-g1)',
      stroke: '#ffffff',
      'stroke-width': 1.4,
      opacity: 0.94
    }, g);

    // Faíscas energéticas
    for (var f = 0; f < 10; f++) {
      var fx = entre(rng, 30, 210);
      var fy = entre(rng, 68, 240);
      svgEl('line', {
        x1: num(fx),
        y1: num(fy),
        x2: num(fx + entre(rng, 10, 26)),
        y2: num(fy - entre(rng, 6, 18)),
        stroke: f % 2 === 0 ? '#ffffff' : c2,
        'stroke-width': 1.6,
        opacity: 0.72
      }, g);
    }
  }

  function desenharFantasia(g, c1, c2, rng, uid) {
    desenharEstrelasFundo(g, rng, c1, c2, 18, 230);
    var cx = entre(rng, 108, 132);
    var cy = entre(rng, 138, 162);

    // Halo do portal luminoso
    svgEl('circle', {
      cx: num(cx),
      cy: num(cy),
      r: 86,
      fill: 'url(#' + uid + '-glow1)',
      opacity: 0.56
    }, g);

    // Portal / anéis rúnicos geométricos
    var raios = [66, 54, 38];
    for (var i = 0; i < raios.length; i++) {
      svgEl('circle', {
        cx: num(cx),
        cy: num(cy),
        r: raios[i],
        fill: i === 2 ? 'url(#' + uid + '-glow2)' : 'none',
        stroke: i % 2 === 0 ? c1 : c2,
        'stroke-width': i === 0 ? 1.8 : 1.2,
        'stroke-dasharray': i === 1 ? '6 5' : null,
        opacity: num(0.42 + i * 0.18)
      }, g);
    }

    // Estrela / runa geométrica inscrita (hexagrama ou octograma)
    var pontas = rng() > 0.5 ? 6 : 8;
    var rExt = 58;
    var rotBase = entre(rng, 0, Math.PI / pontas);
    var ptsA = [];
    for (var p = 0; p < pontas; p++) {
      var ang = rotBase + (p * Math.PI * 2) / pontas;
      ptsA.push(num(cx + Math.cos(ang) * rExt) + ',' + num(cy + Math.sin(ang) * rExt));
    }
    svgEl('polygon', {
      points: ptsA.join(' '),
      fill: 'none',
      stroke: '#ffffff',
      'stroke-width': 0.9,
      opacity: 0.42
    }, g);

    // Cristais facetados emergindo no centro/base
    var cristais = [
      { x: cx, y: cy + 36, h: 86, w: 22, ang: entre(rng, -6, 6), cor: 'url(#' + uid + '-g1)' },
      { x: cx - 32, y: cy + 44, h: 62, w: 16, ang: entre(rng, -24, -14), cor: c1 },
      { x: cx + 32, y: cy + 44, h: 58, w: 15, ang: entre(rng, 14, 24), cor: c2 }
    ];
    for (var k = 0; k < cristais.length; k++) {
      var cr = cristais[k];
      var cg = svgEl('g', {
        transform: 'rotate(' + num(cr.ang) + ' ' + num(cr.x) + ' ' + num(cr.y) + ')'
      }, g);
      svgEl('polygon', {
        points: num(cr.x) + ',' + num(cr.y - cr.h) + ' ' +
          num(cr.x + cr.w) + ',' + num(cr.y - cr.h * 0.35) + ' ' +
          num(cr.x + cr.w * 0.55) + ',' + num(cr.y) + ' ' +
          num(cr.x - cr.w * 0.55) + ',' + num(cr.y) + ' ' +
          num(cr.x - cr.w) + ',' + num(cr.y - cr.h * 0.35),
        fill: cr.cor,
        stroke: '#ffffff',
        'stroke-width': 1.1,
        opacity: k === 0 ? 0.9 : 0.68
      }, cg);
      // Faceta iluminada
      svgEl('polygon', {
        points: num(cr.x) + ',' + num(cr.y - cr.h) + ' ' +
          num(cr.x) + ',' + num(cr.y) + ' ' +
          num(cr.x - cr.w) + ',' + num(cr.y - cr.h * 0.35),
        fill: '#ffffff',
        opacity: 0.22
      }, cg);
    }

    // Constelação ligada
    var cPts = [
      [entre(rng, 26, 58), entre(rng, 44, 86)],
      [entre(rng, 70, 96), entre(rng, 28, 62)],
      [entre(rng, 152, 184), entre(rng, 34, 72)],
      [entre(rng, 190, 218), entre(rng, 74, 112)]
    ];
    svgEl('polyline', {
      points: cPts.map(function (pt) { return num(pt[0]) + ',' + num(pt[1]); }).join(' '),
      fill: 'none',
      stroke: c1,
      'stroke-width': 0.9,
      opacity: 0.45
    }, g);
    for (var m = 0; m < cPts.length; m++) {
      desenharEstrela4(g, cPts[m][0], cPts[m][1], 5.5, '#ffffff', 0.85);
    }
  }

  function desenharMisterio(g, c1, c2, rng, uid, ehSuspense) {
    var cx = entre(rng, 108, 132);
    var cy = entre(rng, 144, 166);

    // Sombras diagonais enigmáticas
    for (var s = 0; s < 4; s++) {
      var sx = -20 + s * 72;
      svgEl('polygon', {
        points: num(sx) + ',0 ' + num(sx + 34) + ',0 ' + num(sx - 54) + ',320 ' + num(sx - 88) + ',320',
        fill: '#05040c',
        opacity: ehSuspense ? 0.34 : 0.22
      }, g);
    }

    // Anéis concêntricos / radar
    for (var r = 1; r <= 5; r++) {
      var raio = 24 + r * 22;
      svgEl('circle', {
        cx: num(cx),
        cy: num(cy),
        r: raio,
        fill: 'none',
        stroke: r % 2 === 0 ? c1 : c2,
        'stroke-width': r === 2 ? 1.5 : 0.85,
        'stroke-dasharray': r % 2 === 1 ? '4 6' : null,
        opacity: num(0.56 - r * 0.08)
      }, g);
    }

    // Varredura radar (mais marcada em suspense)
    var angVar = entre(rng, -0.9, 0.9);
    svgEl('path', {
      d: 'M' + num(cx) + ' ' + num(cy) +
        ' L' + num(cx + Math.cos(angVar) * 120) + ' ' + num(cy + Math.sin(angVar) * 120) +
        ' A120 120 0 0 1 ' + num(cx + Math.cos(angVar + 0.55) * 120) + ' ' + num(cy + Math.sin(angVar + 0.55) * 120) + ' Z',
      fill: c1,
      opacity: ehSuspense ? 0.2 : 0.12
    }, g);

    // Eixos de lente
    svgEl('line', { x1: 20, y1: num(cy), x2: 220, y2: num(cy), stroke: c1, 'stroke-width': 0.8, opacity: 0.34 }, g);
    svgEl('line', { x1: num(cx), y1: 56, x2: num(cx), y2: 262, stroke: c2, 'stroke-width': 0.8, opacity: 0.34 }, g);

    // Olho / lente geométrica central
    var wOlho = 78;
    var hOlho = ehSuspense ? 34 : 42;
    var olhoD =
      'M' + num(cx - wOlho) + ' ' + num(cy) +
      ' Q' + num(cx) + ' ' + num(cy - hOlho * 1.45) + ' ' + num(cx + wOlho) + ' ' + num(cy) +
      ' Q' + num(cx) + ' ' + num(cy + hOlho * 1.45) + ' ' + num(cx - wOlho) + ' ' + num(cy) + ' Z';

    svgEl('path', { d: olhoD, fill: '#070612', opacity: 0.68 }, g);
    svgEl('path', { d: olhoD, fill: 'none', stroke: c1, 'stroke-width': 6, opacity: 0.22 }, g);
    svgEl('path', { d: olhoD, fill: 'none', stroke: 'url(#' + uid + '-g1)', 'stroke-width': 2.2, opacity: 0.94 }, g);

    // Íris e pupila
    svgEl('circle', { cx: num(cx), cy: num(cy), r: 24, fill: 'url(#' + uid + '-glow2)', opacity: 0.88 }, g);
    svgEl('circle', { cx: num(cx), cy: num(cy), r: 19, fill: 'none', stroke: c2, 'stroke-width': 1.8, opacity: 0.85 }, g);
    svgEl('circle', { cx: num(cx), cy: num(cy), r: 9.5, fill: '#07060d', stroke: '#ffffff', 'stroke-width': 1.2 }, g);
    svgEl('circle', { cx: num(cx - 4), cy: num(cy - 4), r: 2.8, fill: '#ffffff', opacity: 0.9 }, g);
  }

  function desenharComedia(g, c1, c2, rng, uid) {
    // Ondas dinâmicas pop
    for (var w = 0; w < 4; w++) {
      var wy = 88 + w * 42;
      var amp = 18 + (w % 2) * 10;
      svgEl('path', {
        d: 'M-10 ' + num(wy) +
          ' Q30 ' + num(wy - amp) + ' 65 ' + num(wy) +
          ' T140 ' + num(wy) + ' T215 ' + num(wy) + ' T260 ' + num(wy),
        fill: 'none',
        stroke: w % 2 === 0 ? c1 : c2,
        'stroke-width': w === 1 ? 4 : 2.2,
        opacity: num(0.32 + w * 0.12)
      }, g);
    }

    // Círculo pop de destaque ao centro
    var cx = entre(rng, 102, 138);
    var cy = entre(rng, 138, 168);
    svgEl('circle', { cx: num(cx), cy: num(cy), r: 58, fill: 'url(#' + uid + '-glow1)', opacity: 0.52 }, g);
    svgEl('circle', {
      cx: num(cx),
      cy: num(cy),
      r: 42,
      fill: 'none',
      stroke: c2,
      'stroke-width': 3,
      'stroke-dasharray': '12 8',
      opacity: 0.72
    }, g);

    // Confetes geométricos variados
    for (var i = 0; i < 20; i++) {
      var x = entre(rng, 18, 222);
      var y = entre(rng, 32, 254);
      var rot = entre(rng, 0, 360);
      var cor = i % 3 === 0 ? c1 : (i % 3 === 1 ? c2 : '#ffffff');
      var op = entre(rng, 0.55, 0.95);
      var tipo = i % 4;
      if (tipo === 0) {
        svgEl('rect', {
          x: num(x - 7),
          y: num(y - 3),
          width: 14,
          height: 6,
          rx: 3,
          fill: cor,
          opacity: num(op),
          transform: 'rotate(' + num(rot) + ' ' + num(x) + ' ' + num(y) + ')'
        }, g);
      } else if (tipo === 1) {
        svgEl('polygon', {
          points: num(x) + ',' + num(y - 7) + ' ' + num(x + 7) + ',' + num(y + 6) + ' ' + num(x - 7) + ',' + num(y + 6),
          fill: cor,
          opacity: num(op),
          transform: 'rotate(' + num(rot) + ' ' + num(x) + ' ' + num(y) + ')'
        }, g);
      } else if (tipo === 2) {
        svgEl('circle', {
          cx: num(x),
          cy: num(y),
          r: num(entre(rng, 3.2, 6.5)),
          fill: 'none',
          stroke: cor,
          'stroke-width': 2.2,
          opacity: num(op)
        }, g);
      } else {
        desenharEstrela4(g, x, y, entre(rng, 5.5, 11), cor, op);
      }
    }
  }

  function desenharDrama(g, c1, c2, rng, uid) {
    var horizY = entre(rng, 178, 206);

    // Feixes de holofote cruzados vindos do topo
    svgEl('polygon', {
      points: '18,0 78,0 218,' + num(horizY + 60) + ' 112,' + num(horizY + 60),
      fill: 'url(#' + uid + '-feixe)',
      opacity: 0.72
    }, g);
    svgEl('polygon', {
      points: '162,0 222,0 132,' + num(horizY + 60) + ' 24,' + num(horizY + 60),
      fill: 'url(#' + uid + '-feixe2)',
      opacity: 0.68
    }, g);

    // Arcos concêntricos cinematográficos no horizonte
    var cx = entre(rng, 104, 136);
    for (var i = 1; i <= 5; i++) {
      var r = 20 + i * 21;
      svgEl('path', {
        d: 'M' + num(cx - r) + ' ' + num(horizY) +
          ' A' + r + ' ' + r + ' 0 0 1 ' + num(cx + r) + ' ' + num(horizY),
        fill: 'none',
        stroke: i % 2 === 0 ? c2 : c1,
        'stroke-width': i === 2 ? 2.4 : 1.2,
        opacity: num(0.75 - i * 0.1)
      }, g);
    }

    // Horizonte dividido com brilho e reflexo
    svgEl('rect', {
      x: 0,
      y: num(horizY),
      width: 240,
      height: num(320 - horizY),
      fill: '#070612',
      opacity: 0.48
    }, g);
    svgEl('line', {
      x1: 0,
      y1: num(horizY),
      x2: 240,
      y2: num(horizY),
      stroke: '#ffffff',
      'stroke-width': 1.6,
      opacity: 0.82
    }, g);

    // Linhas de reflexo na metade inferior
    for (var k = 1; k <= 6; k++) {
      var ry = horizY + k * 14;
      var larg = Math.max(24, 130 - k * 18);
      svgEl('line', {
        x1: num(cx - larg / 2),
        y1: num(ry),
        x2: num(cx + larg / 2),
        y2: num(ry),
        stroke: k % 2 === 0 ? c2 : c1,
        'stroke-width': 1.5,
        opacity: num(0.45 - k * 0.05)
      }, g);
    }
  }

  function desenharAventura(g, c1, c2, rng, uid) {
    desenharEstrelasFundo(g, rng, c1, c2, 16, 150);

    // Rosa dos ventos / bússola luminosa
    var bx = entre(rng, 104, 140);
    var by = entre(rng, 108, 136);
    var br = entre(rng, 34, 42);

    svgEl('circle', { cx: num(bx), cy: num(by), r: num(br * 1.8), fill: 'url(#' + uid + '-glow1)', opacity: 0.5 }, g);
    svgEl('circle', { cx: num(bx), cy: num(by), r: num(br), fill: 'none', stroke: c1, 'stroke-width': 1.6, opacity: 0.72 }, g);
    svgEl('circle', {
      cx: num(bx),
      cy: num(by),
      r: num(br * 0.72),
      fill: 'none',
      stroke: c2,
      'stroke-width': 1,
      'stroke-dasharray': '3 4',
      opacity: 0.65
    }, g);

    // Pontas cardinais da bússola
    var comp = br * 1.22;
    svgEl('polygon', {
      points: num(bx) + ',' + num(by - comp) + ' ' + num(bx + 6) + ',' + num(by) + ' ' +
        num(bx) + ',' + num(by + comp) + ' ' + num(bx - 6) + ',' + num(by),
      fill: 'url(#' + uid + '-g2)',
      opacity: 0.92
    }, g);
    svgEl('polygon', {
      points: num(bx - comp) + ',' + num(by) + ' ' + num(bx) + ',' + num(by - 6) + ' ' +
        num(bx + comp) + ',' + num(by) + ' ' + num(bx) + ',' + num(by + 6),
      fill: c1,
      opacity: 0.82
    }, g);

    // Camadas de silhuetas de montanhas
    var p1 = entre(rng, 44, 78);
    var p2 = entre(rng, 114, 150);
    var p3 = entre(rng, 178, 214);
    svgEl('polygon', {
      points: '0,260 ' + num(p1) + ',156 ' + num(p1 + 64) + ',232 ' + num(p2) + ',148 ' + num(p3) + ',174 240,224 240,320 0,320',
      fill: '#0c0920',
      stroke: c1,
      'stroke-width': 1.2,
      opacity: 0.75
    }, g);
    svgEl('polygon', {
      points: '0,280 54,190 108,246 168,176 240,248 240,320 0,320',
      fill: '#070510',
      stroke: c2,
      'stroke-width': 1.4,
      opacity: 0.9
    }, g);

    // Trilha luminosa sinuosa rumo ao horizonte
    var trilha = 'M' + num(entre(rng, 88, 128)) + ' 318 Q154 264 116 232 T138 176';
    svgEl('path', { d: trilha, fill: 'none', stroke: c2, 'stroke-width': 5, opacity: 0.25 }, g);
    svgEl('path', {
      d: trilha,
      fill: 'none',
      stroke: '#ffffff',
      'stroke-width': 1.8,
      'stroke-dasharray': '6 5',
      opacity: 0.9
    }, g);
  }

  function desenharCrime(g, c1, c2, rng, uid) {
    // Persianas / feixes noir inclinados
    var noir = svgEl('g', { transform: 'rotate(-16 120 160)' }, g);
    for (var i = 0; i < 12; i++) {
      var y = -10 + i * 28;
      svgEl('rect', {
        x: -40,
        y: num(y),
        width: 320,
        height: 11,
        fill: i % 2 === 0 ? c1 : '#04030a',
        opacity: i % 2 === 0 ? 0.14 : 0.44
      }, noir);
    }

    // Linhas urbanas / silhueta de prédios ao fundo
    var predios = [
      [10, 178, 34],
      [48, 152, 32],
      [86, 188, 28],
      [120, 146, 38],
      [164, 172, 30],
      [198, 160, 34]
    ];
    for (var p = 0; p < predios.length; p++) {
      var pr = predios[p];
      var alt = pr[1] + entre(rng, -12, 12);
      svgEl('rect', {
        x: pr[0],
        y: num(alt),
        width: pr[2],
        height: num(320 - alt),
        fill: '#070611',
        stroke: p % 2 === 0 ? c1 : c2,
        'stroke-width': 1,
        opacity: 0.72
      }, g);
    }

    // Mira geométrica central
    var mx = entre(rng, 102, 138);
    var my = entre(rng, 132, 164);
    svgEl('circle', { cx: num(mx), cy: num(my), r: 64, fill: 'url(#' + uid + '-glow2)', opacity: 0.45 }, g);
    svgEl('circle', { cx: num(mx), cy: num(my), r: 46, fill: 'none', stroke: c2, 'stroke-width': 2.2, opacity: 0.88 }, g);
    svgEl('circle', {
      cx: num(mx),
      cy: num(my),
      r: 28,
      fill: 'none',
      stroke: c1,
      'stroke-width': 1.4,
      'stroke-dasharray': '8 6',
      opacity: 0.82
    }, g);
    svgEl('circle', { cx: num(mx), cy: num(my), r: 4.5, fill: '#ffffff', opacity: 0.92 }, g);

    // Retículo da mira
    var ret = svgEl('g', { stroke: '#ffffff', 'stroke-width': 1.5, opacity: 0.82 }, g);
    svgEl('line', { x1: num(mx - 62), y1: num(my), x2: num(mx - 18), y2: num(my) }, ret);
    svgEl('line', { x1: num(mx + 18), y1: num(my), x2: num(mx + 62), y2: num(my) }, ret);
    svgEl('line', { x1: num(mx), y1: num(my - 62), x2: num(mx), y2: num(my - 18) }, ret);
    svgEl('line', { x1: num(mx), y1: num(my + 18), x2: num(mx), y2: num(my + 62) }, ret);
  }

  function desenharMusical(g, c1, c2, rng, uid) {
    var cx = entre(rng, 108, 132);
    var cy = entre(rng, 134, 158);

    // Disco de vinil com sulcos concêntricos
    svgEl('circle', { cx: num(cx), cy: num(cy), r: 78, fill: 'url(#' + uid + '-glow1)', opacity: 0.48 }, g);
    svgEl('circle', { cx: num(cx), cy: num(cy), r: 64, fill: '#080612', stroke: c1, 'stroke-width': 1.6, opacity: 0.84 }, g);
    for (var s = 1; s <= 4; s++) {
      svgEl('circle', {
        cx: num(cx),
        cy: num(cy),
        r: num(26 + s * 8.5),
        fill: 'none',
        stroke: s % 2 === 0 ? c2 : c1,
        'stroke-width': 0.9,
        opacity: num(0.48 - s * 0.06)
      }, g);
    }
    svgEl('circle', { cx: num(cx), cy: num(cy), r: 21, fill: 'url(#' + uid + '-g1)', opacity: 0.92 }, g);
    svgEl('circle', { cx: num(cx), cy: num(cy), r: 5.5, fill: '#07060d', stroke: '#ffffff', 'stroke-width': 1.1 }, g);

    // Ondas sonoras fluidas
    for (var w = 0; w < 3; w++) {
      var wy = cy + (w - 1) * 18;
      var amp = 22 + w * 8;
      svgEl('path', {
        d: 'M0 ' + num(wy) +
          ' C45 ' + num(wy - amp) + ' 80 ' + num(wy + amp) + ' 120 ' + num(wy) +
          ' S195 ' + num(wy - amp) + ' 240 ' + num(wy),
        fill: 'none',
        stroke: w === 1 ? '#ffffff' : (w === 0 ? c1 : c2),
        'stroke-width': w === 1 ? 1.8 : 2.2,
        opacity: w === 1 ? 0.82 : 0.62
      }, g);
    }

    // Barras de equalizador na região inferior-central
    var baseEq = 248;
    var barras = 15;
    for (var b = 0; b < barras; b++) {
      var bx = 24 + b * 13.2;
      var distCentro = Math.abs(b - (barras - 1) / 2);
      var alt = Math.max(10, (56 - distCentro * 5) * entre(rng, 0.55, 1.15));
      svgEl('rect', {
        x: num(bx),
        y: num(baseEq - alt),
        width: 7.5,
        height: num(alt),
        rx: 3.5,
        fill: b % 2 === 0 ? c1 : c2,
        opacity: 0.78
      }, g);
    }
  }

  function desenharEsporte(g, c1, c2, rng, uid) {
    var cx = 120;
    var cy = entre(rng, 148, 166);

    // Faixas velozes de pista / estádio
    for (var f = 0; f < 5; f++) {
      var y = 62 + f * 44;
      svgEl('line', {
        x1: -20,
        y1: num(y + 38),
        x2: 260,
        y2: num(y - 38),
        stroke: f % 2 === 0 ? c1 : c2,
        'stroke-width': f === 2 ? 4 : 1.6,
        opacity: num(0.24 + (f === 2 ? 0.34 : 0.14))
      }, g);
    }

    // Círculo central / arena
    svgEl('circle', { cx: cx, cy: num(cy), r: 54, fill: 'none', stroke: c1, 'stroke-width': 2.2, opacity: 0.65 }, g);
    svgEl('circle', { cx: cx, cy: num(cy), r: 34, fill: 'url(#' + uid + '-glow1)', opacity: 0.45 }, g);

    // Arcos de trajetória / cometa energético
    var d1 = 'M16 ' + num(cy + 68) + ' Q98 ' + num(cy - 54) + ' 206 ' + num(cy - 42);
    var d2 = 'M22 ' + num(cy + 82) + ' Q112 ' + num(cy - 28) + ' 216 ' + num(cy - 20);
    svgEl('path', { d: d1, fill: 'none', stroke: c2, 'stroke-width': 8, opacity: 0.28, 'stroke-linecap': 'round' }, g);
    svgEl('path', { d: d1, fill: 'none', stroke: 'url(#' + uid + '-g2)', 'stroke-width': 3.2, opacity: 0.95, 'stroke-linecap': 'round' }, g);
    svgEl('path', { d: d2, fill: 'none', stroke: c1, 'stroke-width': 2, opacity: 0.72, 'stroke-linecap': 'round' }, g);

    // Núcleo do cometa / esfera
    var kx = 204;
    var ky = cy - 41;
    svgEl('circle', { cx: kx, cy: num(ky), r: 24, fill: 'url(#' + uid + '-glow2)', opacity: 0.85 }, g);
    svgEl('circle', { cx: kx, cy: num(ky), r: 10, fill: '#ffffff', stroke: c1, 'stroke-width': 2.5 }, g);
    desenharEstrela4(g, kx, ky, 18, '#ffffff', 0.78);
  }

  function desenharFamilia(g, c1, c2, rng, uid) {
    desenharEstrelasFundo(g, rng, c1, c2, 16, 160);
    var cx = 120;
    var baseY = entre(rng, 210, 228);

    // Arcos luminosos acolhedores
    var raios = [104, 86, 68, 50];
    for (var i = 0; i < raios.length; i++) {
      var r = raios[i];
      svgEl('path', {
        d: 'M' + num(cx - r) + ' ' + num(baseY) +
          ' A' + r + ' ' + r + ' 0 0 1 ' + num(cx + r) + ' ' + num(baseY),
        fill: 'none',
        stroke: i % 2 === 0 ? c1 : c2,
        'stroke-width': num(8 - i * 1.2),
        'stroke-linecap': 'round',
        opacity: num(0.32 + i * 0.14)
      }, g);
    }

    // Nuvens suaves translúcidas
    var nuvens = [
      [54, baseY - 6, 1.05, c1, 0.32],
      [182, baseY - 12, 0.95, c2, 0.34],
      [120, baseY + 12, 1.25, '#ffffff', 0.18]
    ];
    for (var n = 0; n < nuvens.length; n++) {
      var nv = nuvens[n];
      var ng = svgEl('g', { fill: nv[3], opacity: nv[4] }, g);
      svgEl('circle', { cx: num(nv[0] - 24 * nv[2]), cy: num(nv[1]), r: num(20 * nv[2]) }, ng);
      svgEl('circle', { cx: num(nv[0]), cy: num(nv[1] - 12 * nv[2]), r: num(26 * nv[2]) }, ng);
      svgEl('circle', { cx: num(nv[0] + 26 * nv[2]), cy: num(nv[1]), r: num(19 * nv[2]) }, ng);
    }

    // Estrelas acolhedoras brilhantes
    for (var e = 0; e < 7; e++) {
      desenharEstrela4(
        g,
        entre(rng, 28, 212),
        entre(rng, 44, 165),
        entre(rng, 6, 13),
        e % 2 === 0 ? '#ffffff' : (e % 3 === 0 ? c1 : c2),
        entre(rng, 0.65, 0.95)
      );
    }
    svgEl('circle', { cx: cx, cy: num(baseY - 64), r: 46, fill: 'url(#' + uid + '-glow1)', opacity: 0.42 }, g);
  }

  function desenharPadrao(g, c1, c2, rng, uid) {
    // Grade cyberpunk sutil
    for (var i = 1; i <= 5; i++) {
      svgEl('line', { x1: i * 40, y1: 0, x2: i * 40, y2: 320, stroke: c1, 'stroke-width': 0.6, opacity: 0.14 }, g);
      svgEl('line', { x1: 0, y1: i * 54, x2: 240, y2: i * 54, stroke: c2, 'stroke-width': 0.6, opacity: 0.14 }, g);
    }

    var cx = entre(rng, 104, 136);
    var cy = entre(rng, 136, 166);
    var rot = entre(rng, -20, 20);
    svgEl('circle', { cx: num(cx), cy: num(cy), r: 74, fill: 'url(#' + uid + '-glow1)', opacity: 0.5 }, g);

    // Prismas e arcos neon
    var grp = svgEl('g', { transform: 'rotate(' + num(rot) + ' ' + num(cx) + ' ' + num(cy) + ')' }, g);
    svgEl('polygon', {
      points: num(cx) + ',' + num(cy - 68) + ' ' + num(cx + 56) + ',' + num(cy) + ' ' +
        num(cx) + ',' + num(cy + 68) + ' ' + num(cx - 56) + ',' + num(cy),
      fill: 'url(#' + uid + '-g1)',
      opacity: 0.3,
      stroke: c1,
      'stroke-width': 2
    }, grp);
    svgEl('polygon', {
      points: num(cx) + ',' + num(cy - 42) + ' ' + num(cx + 34) + ',' + num(cy) + ' ' +
        num(cx) + ',' + num(cy + 42) + ' ' + num(cx - 34) + ',' + num(cy),
      fill: 'none',
      stroke: '#ffffff',
      'stroke-width': 1.4,
      opacity: 0.78
    }, grp);
    svgEl('circle', {
      cx: num(cx),
      cy: num(cy),
      r: 52,
      fill: 'none',
      stroke: c2,
      'stroke-width': 1.6,
      'stroke-dasharray': '14 10',
      opacity: 0.7
    }, g);
  }

  function desenharToqueSecundario(g, genero2, c1, c2, rng) {
    if (!genero2 || genero2 === 'padrao') return;
    var toque = svgEl('g', { opacity: 0.42 }, g);
    if (genero2 === 'ficcao') {
      svgEl('ellipse', {
        cx: 120,
        cy: 156,
        rx: 96,
        ry: 28,
        fill: 'none',
        stroke: c1,
        'stroke-width': 1,
        'stroke-dasharray': '4 6',
        transform: 'rotate(' + num(entre(rng, -28, 28)) + ' 120 156)'
      }, toque);
    } else if (genero2 === 'romance' || genero2 === 'fantasia' || genero2 === 'familia') {
      for (var i = 0; i < 4; i++) {
        desenharEstrela4(toque, entre(rng, 24, 216), entre(rng, 42, 224), entre(rng, 4, 8), i % 2 === 0 ? '#ffffff' : c2, 0.85);
      }
    } else if (genero2 === 'acao' || genero2 === 'esporte') {
      for (var j = 0; j < 4; j++) {
        var y = 60 + j * 48;
        svgEl('line', { x1: 16, y1: num(y + 18), x2: 68, y2: num(y - 8), stroke: c2, 'stroke-width': 1.4 }, toque);
      }
    } else if (genero2 === 'misterio' || genero2 === 'suspense' || genero2 === 'crime') {
      svgEl('circle', { cx: 120, cy: 156, r: 86, fill: 'none', stroke: c2, 'stroke-width': 1, 'stroke-dasharray': '2 7' }, toque);
    } else if (genero2 === 'terror') {
      svgEl('path', {
        d: 'M0 226 Q60 208 120 226 T240 222',
        fill: 'none',
        stroke: c1,
        'stroke-width': 2
      }, toque);
    } else if (genero2 === 'comedia') {
      for (var k = 0; k < 5; k++) {
        svgEl('circle', {
          cx: num(entre(rng, 24, 216)),
          cy: num(entre(rng, 40, 220)),
          r: num(entre(rng, 2.5, 5)),
          fill: 'none',
          stroke: k % 2 === 0 ? c1 : c2,
          'stroke-width': 1.6
        }, toque);
      }
    } else if (genero2 === 'musical') {
      svgEl('path', {
        d: 'M0 94 Q40 76 80 94 T160 94 T240 94',
        fill: 'none',
        stroke: c2,
        'stroke-width': 1.4
      }, toque);
    } else if (genero2 === 'aventura' || genero2 === 'drama') {
      svgEl('line', { x1: 18, y1: 212, x2: 222, y2: 212, stroke: c1, 'stroke-width': 1, 'stroke-dasharray': '8 6' }, toque);
    }
  }

  function criarSvgCapa(chaveId, obra, c1, c2) {
    var uid = 'nf-g-' + (++arteContador);
    var rng = criarPrng(hashTexto(chaveId));

    var svg = svgEl('svg', {
      'class': 'card__arte',
      viewBox: '0 0 240 320',
      preserveAspectRatio: 'xMidYMid slice',
      'aria-hidden': 'true',
      focusable: 'false',
      'data-arte-id': chaveId
    });

    var defs = svgEl('defs', null, svg);
    var x1 = num(entre(rng, 0, 28)) + '%';
    var y1 = num(entre(rng, 0, 20)) + '%';
    var x2 = num(entre(rng, 72, 100)) + '%';
    var y2 = num(entre(rng, 80, 100)) + '%';

    addGradienteLinear(defs, uid + '-bg', x1, y1, x2, y2, [
      ['0%', c1, '0.46'],
      ['48%', '#110c24', '0.92'],
      ['100%', c2, '0.5']
    ]);
    addGradienteLinear(defs, uid + '-g1', '0%', '0%', '100%', '100%', [
      ['0%', c1, '0.95'],
      ['100%', c2, '0.92']
    ]);
    addGradienteLinear(defs, uid + '-g2', '0%', '0%', '100%', '100%', [
      ['0%', '#ffffff', '0.96'],
      ['55%', c1, '0.9'],
      ['100%', c2, '0.88']
    ]);
    addGradienteRadial(defs, uid + '-glow1', '50%', '50%', '50%', [
      ['0%', c1, '0.72'],
      ['52%', c1, '0.18'],
      ['100%', c1, '0']
    ]);
    addGradienteRadial(defs, uid + '-glow2', '50%', '50%', '50%', [
      ['0%', c2, '0.7'],
      ['52%', c2, '0.16'],
      ['100%', c2, '0']
    ]);
    addGradienteLinear(defs, uid + '-feixe', '0%', '0%', '0%', '100%', [
      ['0%', c1, '0.44'],
      ['100%', c1, '0']
    ]);
    addGradienteLinear(defs, uid + '-feixe2', '0%', '0%', '0%', '100%', [
      ['0%', c2, '0.4'],
      ['100%', c2, '0']
    ]);

    // Fundo escuro + gradiente das cores da obra + auras atmosféricas
    svgEl('rect', { x: 0, y: 0, width: 240, height: 320, fill: '#080614' }, svg);
    svgEl('rect', { x: 0, y: 0, width: 240, height: 320, fill: 'url(#' + uid + '-bg)' }, svg);
    svgEl('circle', {
      cx: num(entre(rng, 28, 96)),
      cy: num(entre(rng, 34, 118)),
      r: num(entre(rng, 78, 118)),
      fill: 'url(#' + uid + '-glow1)',
      opacity: 0.42
    }, svg);
    svgEl('circle', {
      cx: num(entre(rng, 144, 214)),
      cy: num(entre(rng, 174, 256)),
      r: num(entre(rng, 82, 122)),
      fill: 'url(#' + uid + '-glow2)',
      opacity: 0.42
    }, svg);

    // Gênero primário e toque do gênero secundário
    var generos = obra && Array.isArray(obra.generos) ? obra.generos : [];
    var g1 = classificarGenero(generos[0]);
    var g2 = classificarGenero(generos[1]);

    var camadaPrincipal = svgEl('g', null, svg);
    if (g1 === 'ficcao') desenharFiccao(camadaPrincipal, c1, c2, rng, uid);
    else if (g1 === 'terror') desenharTerror(camadaPrincipal, c1, c2, rng, uid);
    else if (g1 === 'romance') desenharRomance(camadaPrincipal, c1, c2, rng, uid);
    else if (g1 === 'acao') desenharAcao(camadaPrincipal, c1, c2, rng, uid);
    else if (g1 === 'fantasia') desenharFantasia(camadaPrincipal, c1, c2, rng, uid);
    else if (g1 === 'misterio') desenharMisterio(camadaPrincipal, c1, c2, rng, uid, false);
    else if (g1 === 'suspense') desenharMisterio(camadaPrincipal, c1, c2, rng, uid, true);
    else if (g1 === 'comedia') desenharComedia(camadaPrincipal, c1, c2, rng, uid);
    else if (g1 === 'drama') desenharDrama(camadaPrincipal, c1, c2, rng, uid);
    else if (g1 === 'aventura') desenharAventura(camadaPrincipal, c1, c2, rng, uid);
    else if (g1 === 'crime') desenharCrime(camadaPrincipal, c1, c2, rng, uid);
    else if (g1 === 'musical') desenharMusical(camadaPrincipal, c1, c2, rng, uid);
    else if (g1 === 'esporte') desenharEsporte(camadaPrincipal, c1, c2, rng, uid);
    else if (g1 === 'familia') desenharFamilia(camadaPrincipal, c1, c2, rng, uid);
    else desenharPadrao(camadaPrincipal, c1, c2, rng, uid);

    if (g2 && g2 !== g1) {
      desenharToqueSecundario(svg, g2, c1, c2, rng);
    }

    // Cantoneiras HUD cyberpunk discretas para acabamento unificado
    var hud = svgEl('g', { fill: 'none', stroke: '#ffffff', 'stroke-width': 1.1, opacity: 0.24 }, svg);
    svgEl('path', { d: 'M12 28 L12 12 L28 12' }, hud);
    svgEl('path', { d: 'M212 12 L228 12 L228 28' }, hud);
    svgEl('path', { d: 'M12 292 L12 308 L28 308' }, hud);
    svgEl('path', { d: 'M212 308 L228 308 L228 292' }, hud);

    return svg;
  }

  function obterCoresCapa(capa, obra) {
    var estiloC1 = capa.style ? capa.style.getPropertyValue('--c1') : '';
    var estiloC2 = capa.style ? capa.style.getPropertyValue('--c2') : '';
    var obraC1 = obra && Array.isArray(obra.cores) ? obra.cores[0] : '';
    var obraC2 = obra && Array.isArray(obra.cores) ? obra.cores[1] : '';

    return {
      c1: sanitizarCor(estiloC1, sanitizarCor(obraC1, COR_PADRAO_1)),
      c2: sanitizarCor(estiloC2, sanitizarCor(obraC2, COR_PADRAO_2))
    };
  }

  function decorarCapa(capa) {
    if (!capa || capa.nodeType !== 1) return;
    if (capa.classList.contains('card__capa--poster') && capa.querySelector('img.card__poster')) {
      return;
    }
    var card = capa.closest ? capa.closest('.card') : null;
    var id = card ? (card.getAttribute('data-id') || '') : '';
    var chaveId = id || ('capa:' + (capa.textContent || '').trim().slice(0, 40));

    var existente = capa.querySelector('.card__arte');
    if (existente && existente.getAttribute('data-arte-id') === chaveId) {
      return;
    }

    var obra =
      id && window.Neonflix && typeof window.Neonflix.obra === 'function'
        ? window.Neonflix.obra(id)
        : null;
    var cores = obterCoresCapa(capa, obra);
    var svg = criarSvgCapa(chaveId, obra, cores.c1, cores.c2);

    if (existente && existente.parentNode === capa) {
      capa.removeChild(existente);
    }
    capa.insertBefore(svg, capa.firstChild);
  }

  function decorarCapasEm(raiz) {
    if (!raiz) return;
    if (raiz.nodeType === 1 && raiz.matches && raiz.matches('.card__capa')) {
      if (!raiz.closest || raiz.closest('.card')) {
        decorarCapa(raiz);
      }
      return;
    }
    if (typeof raiz.querySelectorAll !== 'function') return;
    var capas = raiz.querySelectorAll('.card .card__capa');
    for (var i = 0; i < capas.length; i++) {
      decorarCapa(capas[i]);
    }
  }

  var observados = [];
  var observadorCapas =
    typeof window.MutationObserver === 'function'
      ? new window.MutationObserver(function (mutacoes) {
          for (var i = 0; i < mutacoes.length; i++) {
            var m = mutacoes[i];
            if (m.type !== 'childList' || !m.addedNodes || !m.addedNodes.length) continue;

            for (var j = 0; j < m.addedNodes.length; j++) {
              var no = m.addedNodes[j];
              if (!no || no.nodeType !== 1) continue;
              if (no.classList && no.classList.contains('card__arte')) continue;
              decorarCapasEm(no);
            }
          }
        })
      : null;

  function registrarAlvoObservacao(idElemento) {
    if (!observadorCapas) return;
    var alvo = document.getElementById(idElemento);
    if (!alvo || observados.indexOf(alvo) >= 0) return;
    observados.push(alvo);
    observadorCapas.observe(alvo, { childList: true, subtree: true });
  }

  function iniciarCapas() {
    decorarCapasEm(document);
    registrarAlvoObservacao('catalogo');
    registrarAlvoObservacao('janela');
  }

  window.Neonflix = window.Neonflix || {};
  window.Neonflix.decorarCapa = decorarCapa;

  document.addEventListener('error', function (e) {
    var alvo = e.target;
    if (!alvo || alvo.tagName !== 'IMG' || !alvo.classList.contains('card__poster')) return;
    var capa = alvo.closest ? alvo.closest('.card__capa') : null;
    if (alvo.parentNode) alvo.parentNode.removeChild(alvo);
    if (!capa) return;
    capa.classList.remove('card__capa--poster');
    decorarCapa(capa);
  }, true);

  iniciarCapas();
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', iniciarCapas);
  }
})();
