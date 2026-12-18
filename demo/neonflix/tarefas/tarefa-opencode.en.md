> English translation. OpenCode received the original in Portuguese: [tarefa-opencode.md](tarefa-opencode.md).

You are the OPENCODE team of BSPA (methodology 12, category AE: autonomous and economy). The leader is Claude.
Work alone until the end, without asking for approval. DEADLINE: 5 minutes. ECONOMY: use scripts for mechanical work.
Project: Neonflix Showcase v2, in this folder. Read CONTRATO.md (v2 section) and js/app.js. Edit ONLY js/dados.js and js/catalogo.js.

Improvements (the base already works; improve it, do not rewrite what is right):
1. Helper: send your helper to improve js/dados.js: livelier synopses, a `tagline` field (short catchphrase)
   on every title and a `top10` field (position 1 to 10) on 10 titles. It edits only dados.js.
2. You, in js/catalogo.js: a new first row "Top 10 today" (.fileira--top10) with the big .card__posicao number
   next to each card; show the tagline on the card (below the title, 1 line); sort search results by score;
   ← → keyboard arrows to move between the cards of a row.
3. Test with node --check and a short script that checks the data (30 titles, 10 with top10 from 1 to 10, no repeats).
4. When done, 3 to 5 lines in ENTREGAS.md (OpenCode team).
Do not touch other files. No libraries, no internet.
