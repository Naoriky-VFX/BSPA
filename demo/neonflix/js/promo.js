(() => {
  function mostrar() {
    const anuncio = document.createElement('aside');
    anuncio.className = 'promo-bspa';
    anuncio.setAttribute('aria-label', 'Conheça o projeto BSPA');
    anuncio.innerHTML = `
      <button type="button" aria-label="Fechar anúncio">×</button>
      <div aria-hidden="true">
        <svg viewBox="0 0 60 60" width="54" height="54" fill="none" stroke-width="4">
          <path stroke="#00e5ff" d="M7 25 19 5h22l-8 14H21l-4 6Z"/>
          <path stroke="#ff48ac" d="M45 10 56 30 45 50l-8-14 4-6-4-6Z"/>
          <path stroke="#bc86ff" d="M7 35 19 55h22l-8-14H21l-4-6Z"/>
          <path fill="white" d="M24 23v14l12-7Z"/>
        </svg>
        BSPA
      </div>
      <h2>Metodologia BSPA: Claude, Codex, Antigravity e OpenCode trabalhando juntos</h2>
      <p>Este site foi feito por elas</p>
      <a href="https://github.com/Naoriky-VFX/BSPA" target="_blank" rel="noopener noreferrer">Conhecer o BSPA <span aria-hidden="true">↗</span></a>`;

    function fechar() {
      anuncio.remove();
      document.removeEventListener('keydown', teclado);
    }
    function teclado(evento) {
      if (evento.key === 'Escape' && !document.body.classList.contains('sem-rolagem')) fechar();
    }
    anuncio.querySelector('button').addEventListener('click', fechar);
    document.addEventListener('keydown', teclado);
    document.body.append(anuncio);
  }

  if (new URLSearchParams(location.search).get('popup') === 'agora') mostrar();
  else setTimeout(mostrar, 5 * 60 * 1000);
})();
