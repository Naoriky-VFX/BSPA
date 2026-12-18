> English translation. Antigravity received the original in Portuguese: [tarefa-antigravity.md](tarefa-antigravity.md).

You are the ANTIGRAVITY team of BSPA (methodology 12, category AE: autonomous and economy). The leader is Claude.
Work alone until the end, without asking for approval. DEADLINE: 5 minutes. ECONOMY: at most 1 round of screenshots in the browser.
Project: Neonflix Showcase v2, in this folder. Read CONTRATO.md (v2 section). Edit ONLY css/neon.css and js/efeitos.js.

Improvements (the base already works; improve it, do not rewrite what is right):
1. Helper: send your helper to create the DRAWN COVERS in js/efeitos.js: one SVG per card (.card__arte inside
   .card__capa), generated from the title's id and genre (e.g. sci-fi = grid/planet, horror = moon/fog, romance =
   hearts/waves, action = lightning), in the title's --c1/--c2 colors; also apply it to cards created later
   (MutationObserver on #catalogo and #janela). It edits only efeitos.js.
2. You, in css/neon.css: a more premium look: typography with more hierarchy, cards with an animated light border
   on hover, Top 10 style (.fileira--top10 and .card__posicao: huge outlined number with a neon stroke), more
   elegant scrollbar and row arrows, smooth transitions; respect prefers-reduced-motion.
3. Test: node --check js/efeitos.js and 1 check in the browser.
4. When done, 3 to 5 lines in ENTREGAS.md (Antigravity team).
Do not touch other files. No libraries, no external fonts, no internet.
