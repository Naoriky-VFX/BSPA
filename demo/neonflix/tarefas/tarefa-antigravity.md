Você é a equipe ANTIGRAVITY do BSPA (metodologia 12, categoria AE: autônoma e econômica). O líder é o Claude.
Trabalhe sozinho até o fim, sem pedir aprovação. PRAZO: 5 minutos. ECONOMIA: no máximo 1 rodada de print no navegador.
Projeto: Neonflix Vitrine v2, nesta pasta. Leia CONTRATO.md (seção v2). Edite SOMENTE css/neon.css e js/efeitos.js.

Melhorias (a base já funciona; melhore, não reescreva o que está certo):
1. Ajudante: mande o seu ajudante criar em js/efeitos.js as CAPAS DESENHADAS: um SVG por card (.card__arte dentro de
   .card__capa), gerado pelo id e pelo gênero da obra (ex.: ficção = grade/planeta, terror = lua/névoa, romance =
   corações/ondas, ação = raios), nas cores --c1/--c2 da obra; aplicar também nos cards criados depois
   (MutationObserver no #catalogo e no #janela). Ele mexe só no efeitos.js.
2. Você, em css/neon.css: visual mais premium — tipografia com mais hierarquia, cards com borda de luz animada no
   hover, estilo do Top 10 (.fileira--top10 e .card__posicao: número enorme vazado com contorno neon), barra de
   rolagem e setas das fileiras mais elegantes, transições suaves; respeite prefers-reduced-motion.
3. Teste: node --check js/efeitos.js e 1 conferência no navegador.
4. Ao terminar, 3 a 5 linhas em ENTREGAS.md (equipe Antigravity).
Não mexa em outros arquivos. Sem bibliotecas, sem fontes externas, sem internet.
