// Neonflix Vitrine: núcleo compartilhado (Claude). Ver CONTRATO.md.
(function () {
  'use strict';
  var obras = Array.isArray(window.NEONFLIX_OBRAS) ? window.NEONFLIX_OBRAS : [];
  var porId = {};
  obras.forEach(function (o) { porId[o.id] = o; });

  window.Neonflix = window.Neonflix || {};
  var N = window.Neonflix;
  N.obras = obras;
  N.obra = function (id) { return porId[id] || null; };
  // Substituído por js/janela.js; até lá, não quebra quem chamar cedo.
  N.abrirObra = N.abrirObra || function () {};
  N.tipos = { filme: 'Filmes', serie: 'Séries', anime: 'Animes', dorama: 'Doramas' };
  N.tipoNome = { filme: 'Filme', serie: 'Série', anime: 'Anime', dorama: 'Dorama' };
  N.esc = function (t) {
    return String(t == null ? '' : t).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  };
})();
