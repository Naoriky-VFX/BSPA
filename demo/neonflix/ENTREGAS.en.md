# Team deliveries (v2)

> English translation. Each team wrote the original in Portuguese: [ENTREGAS.md](ENTREGAS.md).

## Claude: helper (title window v2)
- js/janela.js: tagline (.janela__tagline, italic), .chip--top badge "TOP n today", empty .janela__arte in the cover for efeitos.js, .janela__barra bar (score*10%).
- ← → arrows switch between the title and its Similar titles (circular navigation). node --check OK.

## OpenCode (with 1 helper)
- js/dados.js (helper): 30 livelier synopses, a unique `tagline` for all 30 titles and `top10` (1 to 10) for the 10 highest scores; ids, scores, types and highlights intact.
- js/catalogo.js: "Top 10 today" row (.fileira--top10) first, with a big .card__posicao number next to the card; tagline on 1 line (.card__tagline); search/filters sorted by score; ← → arrows move between cards in the row/grid (respecting prefers-reduced-motion).
- Tests: node --check on both files and a script that checks 30 titles, 8/8/7/7 per type, 10 top10 (1..10 with no repeats, ordered by score) and 30 unique taglines: all correct. Browser: Top 10 renders 1..10, sorted search, arrows work, 0 console errors.

## Antigravity (with 1 helper)
- js/efeitos.js (helper): procedural SVG covers (`.card__arte` inside `.card__capa`) combining a deterministic hash of the `id`, the title's genre (14 genres + default) and the `--c1`/`--c2` colors, with unique IDs in `<defs>` and an anti-loop `MutationObserver` on `#catalogo` and `#janela`, keeping the particles, 3D tilt and `prefers-reduced-motion`.
- css/neon.css: premium neon look with stronger typographic hierarchy, animated light border on card hover/focus, Top 10 (`.fileira--top10` and an outlined `.card__posicao` with a neon stroke and a gold highlight on #1), `.card__arte`/`.card__tagline`/`.card__progresso`, elegant scrollbar and arrows, smooth transitions and full `prefers-reduced-motion` support.
- Tests: `node --check js/efeitos.js` (exit 0) and 1 run in headless Chrome on `index.html` (`file://`): 0 console errors, 40/40 initial cards with `.card__arte`, `MutationObserver` validated in search (`#catalogo`) and in the 6 "Similar" titles (`#janela`), 280/280 unique IDs in `<defs>` and fine alignment of `.card__posicao` and `.card__tagline`.
