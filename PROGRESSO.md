# BSPA | Progresso (para o Claudinho continuar daqui)

## 18/12 noite: GitHub caprichado
- Licença nova bilíngue (Licença Pública Livre BSPA 1.0): livre e gratuita para todos, empresas de IA podem embutir
  (até em plano pago), o que se constrói com o BSPA pode ser vendido, o BSPA em si nunca. LICENCA.md = resumo pt/en.
- "Família BSPA" virou "Metodologia BSPA" em todo o kit, guia, Seletor e ilustrações (backup em escritorio/_backup-1812/familia).
- Imagem do topo nova (assets/bspa-hero*.png, gerar_hero.py): 4 IAs com robôs, sem número de metodologia.
  Ilustração das 12 metodologias (gerar_familia.py). Imagem antiga da 08 removida.
- READMEs: menu, selos, seção "Testado de verdade" passo a passo com 7 prints escolhidos (docs/testes), demo do
  Neonflix em demo/neonflix (HTML/CSS/JS puro), licença nova. prints/ brutos ficam fora do git.
- Falta: PDF novo pt/en, Seletor com visual novo, GitHub Pages (perguntar ao dono).

## 18/12/2026 — metodologias 09 a 12 e robô do OpenCode (FEITO)

- **Novas metodologias** (pedido do dono), todas aceitam G/GE/A/AE e já vêm marcadas em **AE**:
  - 09 DUO: Claude + Antigravity, sem subagentes (até 2).
  - 10 DUO+: Claude + Antigravity, cada um com seus subagentes (6; 4 no econômico).
  - 11 MULTI-IA OC: Claude + Antigravity + OpenCode, sem subagentes (até 3).
  - 12 MULTI-IA+ OC: Claude + Antigravity + OpenCode, cada um com seus subagentes (9; 6 no econômico).
- **OpenCode** trabalha sempre com `opencode/deepseek-v4.1-flash-free` (DeepSeek Flash grátis do Zen); no plano Go,
  `opencode-go/deepseek-v4.1-flash` (`--modelo go`). Outro modelo só se o programador pedir.
- Fontes dos geradores agora ficam em `fontes/` (gerar_regras.py → kit/regras.json e PROJETOS.md;
  gerar_seletor.py → kit/Seletor; gerar_pdf.py ainda NÃO atualizado para 09–12). Uso:
  `python fontes/gerar_regras.py kit` e `python fontes/gerar_seletor.py kit fontes/seletor-4x.html`.
- Seletor: escolha 09–12, equipe escrita no prompt ("Trabalhe só com essas IAs; não chame ..."), robozinhos da
  equipe no painel. Testado nas 48 combinações sem erro.
- bspa.py: `conectar --metodo NN` (só as IAs da equipe; acha e prova o OpenCode), `equipe --ia opencode`,
  `metodo 09..12` (sem categoria = AE), tetos e níveis novos, nomes das contas no escritório pelas IAs.
- Escritório: robô **azul #4FA3FF com duas antenas** para o OpenCode (equipe t4). Mudado no fonte TypeScript e
  direto no dist compilado (sem node_modules; recompilar precisa de `npm ci`, que baixa pacotes — pedir ok).
  Backup em `escritorio/_backup-1812/`. O escritório fica fora do git.
- Escritório: desligada a propaganda "Novidade: Habblaud World" (popup de lançamento do habblaud original), no fonte
  (client/src/ui/world/world-popups.ts) e no dist. O dist é servido com cache de 1 ano: navegador que já abriu precisa de Ctrl+F5.
- Escritório sem a marca habblaud (pedido do dono): nome na tela = "Escritório BSPA", título da aba, letreiro da
  recepção "BSPA", logo e ícones do BSPA (assets/brand), wordmark "BSPA" no código (client/src/ui/icons.ts) e no dist.
  World e aviso de versão nova desligados no INICIAR-BSPA.cmd (HABBLAUD_WORLD=0, HABBLAUD_UPDATE_CHECK=0).
  Os nomes internos de variáveis ficaram como estão (não aparecem na tela). Créditos e LICENSE MIT: o dono põe
  depois na página final do GitHub. dist anterior em `escritorio/_backup-1812/dist-antes-marca/`.
- Enxame passou a ser a **13** (README). Ideia do plugin /bspa salva em IDEIAS.md.

## 18/12/2026 — teste real 08-AE: Neonflix Vitrine (FEITO)
- Equipe: Claude líder + 1 ajudante, Codex e Antigravity, cada um nas janelas próprias (monitor 3). Prova de conexão ok.
- Resultado em `testes/neonflix-vitrine` (fora do git): 30 obras fictícias, destaque, busca/filtros, janela da obra,
  Minha Lista, visual neon com partículas e glitch. Teste integrado sem erro (desktop e celular). Entregas em ENTREGAS.md.
- Gravação dos 3 monitores + prints em `testes/gravacoes/neonflix-1812` (parte 1 ~9 min; caiu a energia às 10:37,
  o arquivo .mkv sobreviveu; parte 2 = revisão final). Falta editar o vídeo curto.
- Defeito achado e corrigido no bspa.py: no Windows o `codex.cmd` cortava a tarefa na 1ª quebra de linha; agora a
  tarefa vai ao Codex pela entrada padrão (`codex exec ... -`). Conferir o mesmo no OpenCode (`opencode.cmd`) antes da 11/12.

## 18/12/2026 — ajustes depois do teste real (FEITO)
- `bspa.py equipe`: a janela mostra o **código mudando** (+ verde, - vermelho; até 40 linhas por arquivo; sem gastar
  cota: o bspa compara os arquivos no próprio computador; `--sem-codigo` desliga); título da janela fixo (o codex.cmd
  trocava para "cmd.exe"); `--ajudantes N` manda a IA usar a ferramenta de subagentes dela (Codex spawn_agent,
  Antigravity invoke_subagent, OpenCode task) e cada ajudante vira um robô cinza no escritório.
- OpenCode: a tarefa vai num arquivo anexo (`-f`), porque o opencode.cmd também cortaria na 1ª quebra de linha.
- `conectar --metodo NN --provar --subagentes`: **teste de prontidão** — cada IA chama 1 ajudante que só responde
  SUB-OK (janelas abertas para o programador ver). 08 provada em 18/12: Claude ✅, Codex ✅, Antigravity ✅.
  12 provada em 18/12: Claude ✅, Antigravity ✅, OpenCode ✅ (o ajudante do OpenCode também roda no DeepSeek V4.1
  Flash grátis, custo 0). Na versão 2.5 do OpenCode a ferramenta se chama `subagent` (antes era `task`).
  Com cada IA provada, 09/10 (Claude+Antigravity) e 11 (sem subagentes) ficam cobertas pelas mesmas provas.
  No Neonflix os ajudantes não apareceram porque a tarefa dizia "se a ferramenta permitir": tem que mandar usar.
- Regra nova no prompt das multi-IA (`multi_rule` em regras.json/Seletor): líder numa conversa nova; mostrar ao
  programador como vai ficar e o que fica de fora antes de soltar as equipes; no máximo 2 rodadas de print por equipe;
  provar a equipe com `--subagentes` antes do projeto.
- Gasto do Neonflix Vitrine (estimativa): Claude ~3% da janela de 5 h (quase tudo por reler a conversa longa),
  Codex ~2% da janela de 5 h, Antigravity ~1,6 milhão de tokens (sem porcentagem no registro dele).

## 18/12/2026 — teste real 12-AE: Neonflix v2 (FEITO)
- Claude + Antigravity + OpenCode, cada um com 1 ajudante de verdade (Claude: janela da obra; OpenCode/DeepSeek Flash
  grátis: dados com tagline e Top 10; Antigravity: capas SVG geradas por gênero). Pasta `testes/neonflix-v2`.
- Tempo (prazo pedido de 5 min): Claude <1 min, OpenCode ~5 min, Antigravity ~8 min (prazo é pedido, não trava;
  o dono decidiu deixar terminar). Teste integrado: 40 cards, 5 fileiras, Top 10, 40 capas desenhadas, sem erro.
- Código aparecendo nas janelas funcionou. Defeito: cada janela mostra as mudanças de TODOS os arquivos da pasta
  (deveria mostrar só os da própria equipe). O OpenCode encerrou com taskkill o servidor local que ele mesmo abriu
  (porta 8199) — permitido, mas conferir a regra de só encerrar o que a própria IA abriu.
- Pendências visuais pequenas: a capa grande da janela da obra ficou sem a arte; o número do Top 10 encosta no card.

## Plano combinado com o dono (18/12, fim do dia) — começar numa CONVERSA NOVA
Ordem: 1) Seletor; 2) escritório dos robôs com a cara do BSPA; 3) PDF novo. Os três com a MESMA identidade visual.
**Regra do dono: tudo o que for para o GitHub sai em português E inglês** (README, PDF, Seletor, documentos).
1. **Seletor (HTML):** visual novo, profissional, com a cara do BSPA (usar a skill frontend-design); revisão cuidadosa
   dos prompts gerados (ler um de cada metodologia: alinhado, sem repetição, claro e detalhado).
2. **Escritório:** já é nosso o nome, logo, letreiro, cores dos robôs por IA. Ainda é do habblaud: arte do prédio e
   móveis, decoração de Natal, estilo dos painéis, nomes sorteados dos robôs. Proposta: salas no visual BSPA
   (verde-água/escuro, logo, "sala de comando" do líder), robôs com o nome da função, painéis no estilo do Seletor.
3. **PDF novo (do zero):** PÚBLICO, para empresas/recrutadores verem o diferencial do dono; português e inglês;
   bonito e chamativo, com ilustrações da estrutura, conexões agentes↔subagentes, equipes (OpenCode incluído),
   robozinhos e prints dos testes (pasta `prints/`). Diferenciais a destacar (pesquisar concorrentes — CrewAI,
   AutoGen, subagentes do Claude — antes de afirmar "não existe igual"): IAs de empresas diferentes numa equipe só
   com líder Claude Opus e contrato de arquivos; usa as assinaturas que a pessoa já tem (CLIs, sem chave de API);
   equipe custo zero com OpenCode + DeepSeek Flash grátis; 12 metodologias × 4 categorias; teste de prontidão antes
   de gastar; escritório visual e código ao vivo; modo econômico com scripts.
- Prints dos testes do dono em `prints/` (fora do git até o dono decidir se sobem).

## Próximo
1. Janela de cada equipe mostrar só os arquivos dela.
2. Editar o vídeo do teste (2 a 3 minutos) a partir das gravações.
2. Visual novo do Seletor com a cara do BSPA; PDF com 09–12.
3. Plugin /bspa e instalador dos robozinhos (ver IDEIAS.md).
