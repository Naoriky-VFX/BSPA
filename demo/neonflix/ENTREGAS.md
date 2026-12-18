# Entregas das equipes (v2)


## Claude — ajudante (janela v2)
- js/janela.js: tagline (.janela__tagline, itálico), selo .chip--top "TOP n hoje", .janela__arte vazio na capa para efeitos.js, barra .janela__barra (nota*10%).
- Setas ← → trocam entre a obra e seus Parecidos (navegação circular). node --check OK.

## OpenCode (com 1 ajudante)
- js/dados.js (ajudante): 30 sinopses mais vivas, `tagline` única nas 30 obras e `top10` (1 a 10) nas 10 de maior nota; ids, notas, tipos e destaques intactos.
- js/catalogo.js: fileira "Top 10 hoje" (.fileira--top10) primeiro, com número grande .card__posicao ao lado do card; tagline em 1 linha (.card__tagline); busca/filtros ordenados por nota; setas ← → navegam entre cards da fileira/grade (respeitando prefers-reduced-motion).
- Testes: node --check nos dois arquivos e script que confere 30 obras, 8/8/7/7 por tipo, 10 top10 (1..10 sem repetir, ordem por nota) e 30 taglines únicas — tudo certo. Navegador: Top 10 renderiza 1..10, busca ordenada, setas funcionam, 0 erros no console.


## Antigravity (com 1 ajudante)
- js/efeitos.js (ajudante): capas desenhadas em SVG procedural (`.card__arte` dentro de `.card__capa`) combinando hash determinístico do `id`, gênero da obra (14 gêneros + padrão) e cores `--c1`/`--c2`, com IDs únicos em `<defs>` e `MutationObserver` anti-loop em `#catalogo` e `#janela`, preservando partículas, tilt 3D e `prefers-reduced-motion`.
- css/neon.css: visual neon premium com hierarquia tipográfica reforçada, borda de luz animada no hover/foco dos cards, Top 10 (`.fileira--top10` e `.card__posicao` vazado com contorno neon e destaque dourado no #1), `.card__arte`/`.card__tagline`/`.card__progresso`, barra de rolagem e setas elegantes, transições suaves e suporte completo a `prefers-reduced-motion`.
- Testes: `node --check js/efeitos.js` (exit 0) e 1 rodada no Chrome headless em `index.html` (`file://`) — 0 erros no console, 40/40 cards iniciais com `.card__arte`, `MutationObserver` validado na busca (`#catalogo`) e nos 6 "Parecidos" (`#janela`), 280/280 IDs únicos em `<defs>` e ajuste fino do alinhamento de `.card__posicao` e `.card__tagline`.
