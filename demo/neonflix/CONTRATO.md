# Neonflix Vitrine v2 — contrato entre as equipes (BSPA 12-AE)

Página única, HTML + CSS + JavaScript puro, sem framework, sem pacote, sem internet (nenhum CDN, nenhuma fonte externa).
Abre com dois cliques no `index.html`. Todas as obras são **fictícias** (nomes inventados; capas desenhadas em CSS).
Textos da tela em português do Brasil.

## Quem mexe em quê (cada equipe só edita os SEUS arquivos)

| Arquivo | Dono |
|---|---|
| index.html, css/base.css, js/app.js, js/destaque.js, js/janela.js | Claude (líder) |
| js/dados.js, js/catalogo.js | OpenCode |
| css/neon.css, js/efeitos.js | Antigravity |

Se precisar de algo no arquivo de outro, escreva o pedido em `PEDIDOS.md` (uma linha: quem, o quê) e siga sem esperar.

## Ordem de carga (já no index.html)
css/base.css → css/neon.css → js/dados.js → js/app.js → js/catalogo.js → js/destaque.js → js/janela.js → js/efeitos.js
Todos os scripts com `defer`. Nada de `type="module"` (precisa abrir por file://).

## O objeto global `window.Neonflix` (criado em js/app.js)

```js
Neonflix.obras          // array preenchido por js/dados.js (dados.js faz: window.NEONFLIX_OBRAS = [...])
Neonflix.obra(id)       // devolve a obra pelo id
Neonflix.abrirObra(id)  // abre a janela da obra (js/janela.js implementa)
Neonflix.lista          // "Minha Lista" (js/catalogo.js implementa): { ids(), tem(id), alternar(id) }
                        //   salva em localStorage 'neonflix:lista'; ao mudar dispara
                        //   document.dispatchEvent(new CustomEvent('neonflix:lista', {detail:{ids}}))
```

## Formato de uma obra (js/dados.js, umas 30 obras)

```js
{ id: 'ecos-de-cromo', titulo: 'Ecos de Cromo', tipo: 'filme',   // 'filme' | 'serie' | 'anime' | 'dorama'
  generos: ['Ficção científica', 'Ação'], ano: 2024, nota: 8.7,  // nota de 0 a 10
  duracao: '2h 08min',            // filmes; séries/animes/doramas usam temporadas: 2
  classificacao: '14',            // L, 10, 12, 14, 16, 18
  sinopse: 'Duas ou três frases.',
  cores: ['#00f0ff', '#ff2bd6'],  // degradê da capa
  destaque: false }               // 3 a 5 obras com true (o topo usa)
```
Pelo menos 7 de cada tipo, anos de 2015 a 2026, gêneros variados.

## Pontos de montagem no index.html (não renomear)

- `<canvas id="particulas">` — fundo animado (Antigravity)
- `<header class="topo">` com `<h1 class="logo glitch" data-text="NEONFLIX">` e `<nav class="filtros" id="filtros">`
  (Codex preenche #filtros: busca `#busca`, tipo, gênero, ano, botão "Minha Lista")
- `<section id="destaque">` — destaque do topo (Claude)
- `<main id="catalogo">` — fileiras por tipo + resultado da busca (Codex)
- `<div id="janela" hidden>` — janela da obra (Claude)

## Classes de componente (Codex e Claude geram o HTML; Antigravity dá o visual neon)

`.fileira`, `.fileira__titulo`, `.fileira__trilho` (rolagem horizontal), `.card`, `.card__capa` (usa
`--c1` e `--c2` do style inline com as cores da obra), `.card__titulo`, `.card__meta`, `.card__nota`,
`.chip` (gênero/tipo), `.btn`, `.btn--primario`, `.btn--lista`, `.btn--lista.is-ativo`, `.vazio` (busca sem
resultado), `.vidro` (painel de vidro), `.glitch` (texto com efeito; usa `data-text`).
Paleta como variáveis em `:root` (definidas no neon.css): `--ciano #00f0ff`, `--magenta #ff2bd6`,
`--roxo #8b5cf6`, `--amarelo #ffe156`, `--fundo #07060d`.

## Regras
- Acessível: botões de verdade (`<button>`), foco visível, `alt`/`aria-label` onde faltar texto,
  `prefers-reduced-motion` desliga partículas e glitch animado.
- Card abre a obra com clique e com Enter. Esc fecha a janela.
- Teste ao terminar: abrir o index.html, conferir que não há erro no console e que a sua parte funciona.
- Ao terminar, escreva 3 a 6 linhas em `ENTREGAS.md` (sua equipe, o que fez, o que testou).

## v2 — o que muda
- A base já funciona (v1). Cada equipe MELHORA os seus arquivos; não reescreva do zero o que já está certo.
- Visual mais bonito e mais profissional, ainda sem imagens reais (capas desenhadas por código).
- PRAZO: 5 minutos por equipe. ECONOMIA: use script para o que é mecânico (gerar dados, testar); no máximo
  1 rodada de conferência no navegador. Se o tempo acabar, entregue o que está pronto e funcionando.
- Novas classes possíveis: `.card__arte` (SVG da capa, criado pelo efeitos.js dentro de .card__capa),
  `.fileira--top10` e `.card__posicao` (número grande do Top 10), `.card__progresso` (barra de "continuar").
