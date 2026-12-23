# Relatório dos testes reais da Metodologia BSPA

*[English version](TEST-REPORT.md)*

Os testes 1 a 6 foram feitos em 18/12/2026 com as IAs reais (Claude Code com Opus, Codex, Antigravity e OpenCode), nos planos normais de cada uma, num projeto de verdade: o **Neonflix**, um catálogo de filmes e séries no estilo das plataformas de streaming. O resultado final está no ar: **[▶ Neonflix](https://naoriky-vfx.github.io/BSPA/demo/neonflix/)**. Os testes 7 e 8 foram feitos em 18 e 19/12/2026 pelo plugin do Claude Code, num site de receitas.

## Resumo

| # | Teste | Metodologia | IAs | Tempo | Resultado |
|---|---|---|---|---|---|
| 1 | Neonflix v1: site do zero | 08 · Autônomo Econômico | Claude + Codex + Antigravity | — | ✅ site completo entregue pelas três equipes |
| 2 | Prontidão com ajudantes | 08 | Claude + Codex + Antigravity | 0,2 a 0,4 min | ✅ as três chamaram ajudante e receberam a resposta |
| 3 | Prontidão com ajudantes | 12 | Claude + Antigravity + OpenCode | 0,1 min | ✅ as três chamaram ajudante e receberam a resposta |
| 4 | Neonflix v2: melhoria | 12 · Autônomo Econômico | Claude + Antigravity + OpenCode | — | ✅ cada equipe com 1 ajudante, tudo encaixado de primeira, 0 erros |
| 5 | Neonflix v3: dados reais e **cota acabando no meio** | 08 · Autônomo Econômico | Claude + Codex + Antigravity | ~5 min | ✅ o Antigravity assumiu só o que faltava do Codex, nada se perdeu |
| 6 | Neonflix v3.1: **correções** pedidas pelo dono | 08 · Autônomo Econômico | Claude + Codex + Antigravity | ~8 min | ✅ as 4 correções funcionando; 1 defeito do kit achado e corrigido |
| 7 | Plugin, 1º teste: site de receitas do zero (5.1.8) | 08 · Autônomo Econômico | Claude + Codex + Antigravity | ~11 min | ✅ entregue sem perguntas, 32 conferências ok; 3 reparos no kit |
| 8 | Plugin, 2º teste: site de receitas do zero (5.1.9) | 08 · Autônomo Econômico | Claude + Codex + Antigravity | ~10 min | ✅ 78 itens ok; os 3 reparos confirmados |

Os testes 1 a 4 estão detalhados no [README](../README.pt-BR.md#testado-de-verdade). Este relatório traz os testes 5 a 8, as três versões do Neonflix e a comparação com o que já existe.

## As três versões do Neonflix

| Versão | Metodologia | O que mudou |
|---|---|---|
| **v1** | 08 · Claude + Codex + Antigravity | Site do zero: 40 obras com capas desenhadas por código, Top 10, busca, Minha Lista e janela da obra. HTML, CSS e JavaScript puro. |
| **v2** | 12 · Claude + Antigravity + OpenCode | Melhoria com ajudantes: sinopses e frases de efeito, Top 10 com números em neon, busca ordenada, navegação pelo teclado, partículas. |
| **v3 / v3.1** | 08 · Claude + Codex + Antigravity | Dados reais do TMDB (capas, fundos, notas), trailers com reserva no YouTube, título maior com partículas e aviso do BSPA aos 5 minutos. |

## Teste 5 · Neonflix v3: a cota de uma IA acaba no meio do trabalho

**O que foi pedido:** trocar as obras inventadas por dados reais do TMDB. O Codex ficou com os dados (script `ferramentas/buscar_tmdb.py` e `js/dados.js`) e o Antigravity com o visual (capas reais, fundo, crédito ao TMDB).

**O que foi simulado:** com o Codex trabalhando, o líder rodou `bspa.py substituir --equipe codex --forcar` e o processo do Codex foi encerrado, como se a cota tivesse acabado. Uma cota acabando de verdade só aconteceria depois de horas de uso; a simulação testa a mesma reação do kit sem gastar o plano.

**O que o kit fez, pela ordem de substituição da metodologia:**

1. Trocar de modelo na mesma IA: pulado, porque o Codex tem uma cota só para todos os modelos.
2. Passar para outra IA: escolheu o Antigravity, que estava com cota.
3. Passou **só o que faltava** (o Codex já tinha terminado parte dos itens), subiu o contrato para a **versão 2** e gravou o motivo "cota" no registro.

Registro do teste (`.bspa/registro.jsonl`, só eventos principais):

| Hora | Equipe | Evento |
|---|---|---|
| 20:18:50 | codex | reservou a tarefa de dados |
| 20:19:01 | antigravity | reservou a tarefa de visual |
| 20:20:04 | claude | dividiu o que faltava do Codex para o Antigravity (contrato v2) |
| 20:20:22 | codex | liberada (processo encerrado) |
| 20:20:31 | antigravity | reservou a parte do Codex |
| 20:23:07 | antigravity | visual feito |
| 20:23:57 | antigravity | parte do Codex feita |

Resultado: **40 obras** (20 filmes e 20 séries) com dados reais, sem erro no computador e no celular, e a chave do TMDB fora do site (fica só num arquivo `.env` local).

<p align="center"><img src="testes/9-v3-equipes-dados.jpg" alt="Janelas do Antigravity e do Codex mostrando o código dos dados mudando em tempo real" width="100%" /></p>

<p align="center"><img src="testes/8-v3-escritorio.jpg" alt="Escritório dos robôs: o robô roxo do Antigravity editando neon.css e o verde-água do Codex na mesa ao lado" width="60%" /></p>

**Defeitos achados e corrigidos no kit:** o `retomar` mostrava a tarefa do Codex como parada mesmo depois de ela ter sido passada adiante (agora mostra "PASSADA ADIANTE"); o `substituir` gravava o motivo como "caiu" em vez de "cota".

## Teste 6 · Neonflix v3.1: a metodologia também faz correções

O dono olhou a v3 e pediu quatro correções. **Quem corrigiu foram as equipes, não o líder.** O líder só atualizou o contrato (versão 3), escreveu as tarefas e conferiu no fim.

| Pedido do dono | Equipe | Resultado |
|---|---|---|
| Os números do Top 10 ficavam atrás dos cards | Antigravity | Números inteiros ao lado de cada card, no computador e no celular |
| Colocar trailers | Codex (dados) + Antigravity (tocador) | 23 trailers do TMDB + **12 da reserva do YouTube** quando o TMDB não tinha; 5 obras sem trailer. O trailer toca dentro da janela da obra |
| Título NEONFLIX maior, com partículas | Antigravity | Feito |
| Aviso do BSPA aos 5 minutos de página aberta | Codex | Abre aos 5 min (aos 4 min ainda não), fecha com Esc ou no X; `?popup=agora` abre na hora |

Registro do teste:

| Hora | Equipe | Evento |
|---|---|---|
| 20:43:04 | claude | contrato v3 (correções) e `lider.md` atualizado |
| 20:43:27 | codex | reservou trailers e aviso |
| 20:43:31 | antigravity | reservou Top 10, tocador e título |
| 20:45:56 | codex | feita (2 min 29 s) |
| 20:48 – 20:49 | antigravity | 3 avisos de "barrado" (alarme falso, ver abaixo) |
| 20:51:11 | antigravity | feita (7 min 40 s) |

**Antes e depois do Top 10:**

<p align="center"><img src="testes/12-top10-antes.jpg" alt="Antes: os números do Top 10 ficavam cortados atrás dos cards" width="100%" /></p>

<p align="center"><img src="testes/13-top10-depois.jpg" alt="Depois: os números 1 a 5 inteiros, em neon, ao lado de cada card" width="100%" /></p>

**Trailer tocando dentro da janela da obra e o aviso do BSPA:**

<p align="center"><img src="testes/14-trailer.jpg" alt="Trailer oficial dublado tocando dentro da janela de Vingadores: Doutor Destino" width="49%" /> <img src="testes/15-popup.jpg" alt="Aviso do BSPA no canto da tela: Metodologia BSPA, Claude, Codex, Antigravity e OpenCode trabalhando juntos" width="49%" /></p>

**As equipes trabalhando:** o Codex escrevendo o aviso (à esquerda, linhas novas em verde) e as duas janelas no fim, com o Codex encerrando com código 0.

<p align="center"><img src="testes/10-v31-codex-popup.jpg" alt="Janela do Codex escrevendo js/promo.js e conferindo: 23 trailers do TMDB, 12 do YouTube, 5 sem" width="38%" /> <img src="testes/11-v31-equipes-entregam.jpg" alt="Janelas do Codex e do Antigravity: o Codex entrega e encerra com código 0, o Antigravity escreve as partículas do título" width="60%" /></p>

**Defeito achado e corrigido:** a trava de escrita marcou como "barrado" três escritas do Antigravity na pasta de rascunho dele mesmo, fora do projeto. Nada foi apagado nem desfeito, mas o aviso estava errado. Agora a pasta própria de cada IA não conta, e uma escrita fora do projeto vira só um aviso no registro.

**Retomada depois do teste.** O comando `bspa.py retomar` lê o registro e mostra o estado de cada equipe sem depender da memória de ninguém:

```
Contrato v3 | líder interino: codex | modo: AE
Equipe codex
  Tarefa dados: PASSADA ADIANTE (parada, contrato v2) · antigravity: FEITA
  Tarefa v31-codex: FEITA
Equipe antigravity
  Tarefa visual: FEITA
  Tarefa dados-antigravity: FEITA
  Tarefa v31-antigravity: FEITA
Limite honesto: o que está gravado em arquivo não se perde; o raciocínio que a IA não gravou se perde.
```

## Testes 7 e 8 · pelo plugin do Claude Code: site de receitas da família

Os dois testes começaram do jeito que qualquer pessoa usa o plugin: `/bspa:bspa` e o pedido escrito com palavras comuns (um caderno de receitas da família, com cards, busca, filtro, página da receita com impressão, 12 receitas brasileiras e versão para celular). O plugin leu o pedido, mostrou o cardápio e a pessoa respondeu `08`. Daí em diante, sem nenhuma pergunta: prova da conexão, contrato, plano, as duas equipes trabalhando ao mesmo tempo, teste integrado e revisão final do Opus.

| | Teste 7 (1º) | Teste 8 (2º) |
|---|---|---|
| Quando | 18/12/2026, noite | 19/12/2026, madrugada |
| Versão do plugin | 5.1.8 | 5.1.9 (com os 3 reparos do teste 7) |
| Metodologia | 08 · Autônomo Econômico | 08 · Autônomo Econômico |
| Equipes | Codex: dados e lógica (`dados/`, `js/`) · Antigravity: visual e 12 ilustrações (`css/`, `img/`) | Codex: dados e lógica (`dados/`, `js/`) · Antigravity: HTML, CSS e 12 ilustrações |
| Tempo das equipes (registro do kit) | Codex ~2 min · Antigravity ~6 min | Codex ~2 min · Antigravity ~6 min |
| Do "08" à entrega | ~11 min (23:40 → 23:51) | ~10 min |
| Teste integrado | 32 conferências, 0 falhas (Playwright, computador e celular) | **78 itens ok, 0 falhas** (computador 1280x800 e celular 360x740, console sem erro; contraste AA, menor 5,54:1) |
| Revisão final do Opus | aprovada | aprovada |

**O que o teste 7 ensinou (3 reparos, publicados na 5.1.9):**

1. O `cotas` destaca a barra mais cheia de cada IA, e ela trocou no meio (a de 5 horas no começo, a da semana no fim). Agora o plugin manda comparar sempre **a mesma barra** no começo e no fim.
2. A trava acusou duas vezes "mudou fora da área" por arquivos que o **líder** gravou na própria área (`testes/`) enquanto as equipes trabalhavam. Agora isso vira um aviso à parte (`area_do_lider`), sem culpar a equipe.
3. `lider atualizar --plano "a; b"` grava o plano, e o plugin manda gravá-lo antes de abrir as equipes.

**O teste 8 confirmou os 3 reparos:** o registro mostra `area_do_lider` (e nenhum `fora_da_area` falso), o plano ficou gravado em `.bspa/lider.md` antes das equipes, e a entrega saiu em ~10 minutos com 78 itens ok.

Limites: os dois testes são o mesmo tipo de projeto (site leve), feitos pelo autor, uma vez cada. O gasto de cota não foi medido com precisão nestes dois testes.

## Teste local da 5.8.0 · cinco fases, testes primeiro e portão antes da revisão (sem IA)

Feito em 23/12/2026 com `python fontes/testar_580.py` (183 verificações) e mais cinco suítes de módulo: `testar_580_tipo.py` (54), `testar_580_pronto.py` (103), `testar_580_garantir.py` (61), `testar_580_entrega.py` (55) e `testar_580_operar.py` (73). Testes de **comportamento**, em projetos falsos numa pasta temporária, com o simulador e o Claude falso. Nenhuma IA foi usada, nenhuma cota, nenhuma rede (`BSPA_SEM_REDE=1`), nenhuma janela, nenhuma notificação. Ferramentas como ruff, radon, npm audit e gh entraram como programas falsos. **529 verificações novas, todas passaram.** Continuaram passando as 16 suítes antigas (605 verificações): **22 suítes, 1.134 verificações ao todo.**

O fluxo inteiro, pelo `bspa.py` (`testar_580.py`):

| O que foi testado | Resultado |
|---|---|
| 1. Planejar: loja com login e pagamento liga a segurança em `.bspa/tipo.json` com o motivo; script simples não liga nada; `tipo --ligar/--desligar` grava a decisão do líder e o `garantir` a mantém; passo desconhecido dá erro claro e nada é gravado | passou |
| 2. Testes primeiro: o teste de pronto é gravado antes do código e nasce vermelho; o prompt da equipe começa com ele; equipe que resolve conta como feita; equipe que não resolve volta sozinha para ela mesma (origem "kit"), sem o kit relançar; equipe que edita o teste é desfeita pela trava; teste mexido pelo terminal é restaurado e vira `pronto_violado`, que o `fable checar` vê como erro grave; equipe não consegue `pronto atualizar` | passou |
| 3. Lint no fim da equipe: só a área dela; erro de sintaxe registrado; arquivo de fora não é tocado; sem ferramenta instalada, não trava | passou |
| 4. `garantir`: um passo por linha, na ordem; desligado aparece com o motivo; segredo no código reprova sem mostrar o valor, vai para a triagem e vira devolução para a equipe dona; projeto limpo sai com código 0; nenhum aviso à pessoa | passou |
| 5. Triagem no `devolver`: defeito devolve; pedido de coisa nova em `contratos/` não devolve e orienta mudança de contrato; `--tipo bug` e `--tipo mudanca` mandam; o texto curto das suítes antigas continua devolvendo; `triagem triar/decidir/fechar/listar` | passou |
| 6. `entrega`: changelog, bloco do README e CI (com remote do GitHub); segunda entrega não duplica; sem GitHub, CI desligado com o motivo; `--sem-fechamento` não escreve nada | passou |
| 7. `operar`: logs falsos viram issue local e triagem; chamado à mão com o passo desligado roda e diz o motivo; sem logs fica pulado | passou |
| 8. Agente único (sem contrato): `pronto criar --tarefa-id geral`, `garantir` (falha fica "para o líder") e `entrega` | passou |
| 9. Silêncio e inglês: nenhuma das 28 saídas novas tem pergunta nem erro do Python; `tipo`, `pronto`, `garantir`, `entrega`, `triagem` e `operar` saem em inglês com `--en`; prompt sem teste de pronto igual ao da 5.7.7 | passou |
| 10. Contrato antigo (sem os campos novos): todos os comandos novos funcionam e o contrato não é reescrito | passou |
| 11. Ajustes: `ci` sem `tipo.json` detecta o tipo na hora (grava e registra) antes de decidir; carga ligada só pelo pedido avisa que será medida quando o app existir e a segunda leitura a desliga numa página estática, mas nunca desfaz a decisão do líder; o `garantir` diz como informar `carga.url`/`carga.comando`; `entrega` sem README cria um mínimo; `tipo --ver --en` refaz os motivos em inglês; a ajuda geral mostra que `--en` vale nos comandos da 5.8 | passou |
| 12. Correções da nona auditoria: `garantir` e `lint --sem-formatar` não alteram nenhum arquivo e, no fim da equipe, o teste protegido fica fora do format (A1); pastas de cache de ferramenta não viram escrita fora da área e o teste roda sem cache (M3); definição do teste trocada pelo terminal volta à original com `pronto_violado`, a criada pela equipe sai de uso e só o `pronto atualizar` do líder vale (M4); programa que não existe neste computador é recusado no `pronto criar` e, num teste antigo, deixa a tarefa aguardando o líder (não feita, sem devolução nem Fable), com a frase própria no `tarefas` e o `garantir` saindo 1 (M5; refeito na 14ª); repetir o `garantir` não devolve de novo enquanto a equipe não roda e o Fable não entra por isso (M1); `garantir --so` grava o relatório parcial e a `entrega` mostra o último completo (M2); gravações ao mesmo tempo sem erro e sem `.tmp` sobrando (B2) | passou |
| 13. Correções da décima auditoria: `pronto criar` recusa comando cujo programa falta mesmo fora da primeira palavra (`python -m X`, cadeias, `npx`) e `npm test` sem script de verdade, mas módulo do próprio projeto faltando continua vermelho legítimo; teste antigo sem o programa deixa a tarefa aguardando o líder, não feita, sem devolução nem Fable (M1; refeito na 14ª); arquivo de teste editado entre rodadas sem `pronto atualizar` volta ao original, com a edição guardada ao lado, `pronto_fora_do_registro` e sem `pronto_violado` nem Fable (refeito na 11ª); o `garantir` devolve só o teste que falhou e manda o teste cujo programa falta para "Para o líder" (M2); equipe que termina durante o `pronto criar` do líder não gera `pronto_violado`, `.recusado` nem Fable (M3); arquivos que o teste do kit gera viram `kit_artefato` e não culpam a equipe, escrita fora da área na mesma janela vira dúvida para o líder (refeito na 11ª), e nenhuma janela do kit sobra aberta (M4); linha do `garantir` na `entrega` em inglês com `--en` (B2); mudança abaixo do limite segue como bug com a linha clara (pontos, limite, `--tipo mudanca`) e sem "100%" (B3) | passou |
| 14. Desenho simplificado da décima primeira auditoria: vermelho com "No module named" na saída é aceito no `criar`, e falha real com essas mensagens é `pronto_falhou` com devolução, nunca "sem ferramenta"; `cd frontend && jest login` com o jest do projeto é aceito e, sem o código, falha e volta para a equipe (M1); o script do `npm test` e o `package.json` de onde veio ficam na definição: equipe que troca ou apaga o script, ou muda o arquivo de `--config`, faz o teste falhar com o motivo e a tarefa volta para ela, e o `pronto atualizar` do líder faz o teste valer de novo (M2); marca "kit rodando" de processo morto ou de `pronto criar` encerrado à força não faz ninguém esperar e nenhuma janela sobra (M5); relatório novo fora das áreas é do kit, arquivo de outra equipe mudado pelo teste do kit e escrita da equipe fora da área durante a janela viram dúvida listada no `tarefas` e no `garantir`, sem desfazer e sem Fable, e `contratos/` continua como sempre (M3/M4); definição editada à mão volta à original com a edição guardada e `pronto conferir` sai 1, e com outra equipe rodando nada é adotado e o fim dela restaura e acusa (B1); com a trava incompleta, o teste mexido volta da cópia em `.bspa/testes-pronto/copias/` (B2); a devolução do `garantir` leva só as falhas da tarefa e o `tarefas` mostra "falhou no garantir" (B3); resultado do teste que o kit não entende vira erro, não "feita" | passou |
| 15. Correções da décima segunda auditoria (refeitas na 13ª): `CI=7 python ...` e `PYTHONPATH=...` (no Windows, `set VAR=valor&& ...`) são aceitos e o valor chega ao teste; no Windows, aspas simples são recusadas no `criar` pedindo aspas duplas, e no sh rodam; programa da pasta WindowsApps que só abre a Loja (`--version` não sai 0) é recusado como programa que não existe; vermelho que sai com o código de \"comando não encontrado\" (127; 9009 no Windows) é recusado (M1, M2); script do npm fora da área da equipe mudado sem equipe rodando fica \"aguardando o líder\": o `pronto conferir` sai 1 e mostra o antes e o depois, o `tarefas` e o `garantir` mostram a linha, o `garantir` sai 1 com frase própria e o `pronto atualizar` mostra o script antigo e o novo antes de adotar (A1, B3); `--prefix`/`--cwd` guardam o script do `package.json` certo e `--workspace` é recusado pedindo `cd PASTA && npm test` (B1); com a janela do kit longa, só vira dúvida o que mudou depois de ela abrir (B2); erro interno no passo de testes de pronto do `garantir` vira passo \"erro\", sai 1, registra `erro_580` e não manda para a entrega (B3); o `tarefas` mostra as linhas \"Para o líder\" mesmo sem tarefa com id (B4) | passou |\n| 16. Correções da décima terceira auditoria: `.venv\Scripts\python -m unittest ...` nasce vermelho e fecha com o código certo; `.venv/Scripts/python` (barra normal, que o cmd não roda) é recusado com a dica da barra invertida; `node_modules\.bin\jest` roda o `.cmd`, como o shell faz (M1); script do npm trocado para `exit 0` pela equipe na rodada, nos quatro jeitos (área dela, área do líder durante a rodada, teste sem `--equipe`), falha e volta para ela, e o `garantir` depois não manda o líder adotar o `exit 0` (A1); `npm test -- -w 1` é aceito (B2); `pronto criar --en` recusa em inglês (B1) | passou |\n
| 16. Correções da décima terceira auditoria: script do `npm` trocado pela equipe durante a rodada volta ao original e a tarefa não conta como feita; trocado sem rodada no meio, a tarefa fica aguardando o líder, que vê o antes e o depois, e o `garantir` sai 1; `.venv\Scripts\python` e `node_modules\.bin` rodam; recusas em inglês com `--en`; `npm test -- ...` é aceito | passou |
| 17. Correções da décima quarta auditoria: o format/lint do fim da equipe não mexe no `--config` do teste e a tarefa fecha na 1ª rodada (A1); `criar` sem `--arquivo` protege o teste tirado do comando, e a equipe que troca o teste e erra o código não passa (A2); script de outra tarefa trocado na rodada de uma equipe volta no fim da rodada (`pronto_fixo_voltou`) e o `tarefas` mostra ao líder que o kit voltou, sem mandar adotar a troca (M1); com duas equipes rodando, a que não mexeu não leva devolução: o script volta e ela roda com o original (M2); `--config` da área do líder trocado pela equipe volta da cópia do kit e o teste roda com o original (M3); `package.json` quebrado pela equipe volta inteiro do início da rodada e, com o código certo, a tarefa fecha (B4) | passou |
| 18. Conferência da correção da 14ª: a volta do script roda na janela do kit e a equipe que rodava junto não é acusada; script que já estava diferente no início da rodada não é desfeito e fica aguardando o líder; `pronto conferir` sai 1 também quando o programa do teste não existe mais | passou |
| 19. Auditoria final (16ª): `npm --loglevel warn test` guarda e vigia o script; `pronto atualizar` mostra o antes e o depois do arquivo de teste e espera o fim da rodada quando uma equipe roda e o arquivo de teste mudou; mudança do líder entre rodadas na área da equipe fica aguardando o líder, sem devolução; o `lint` do projeto inteiro não mexe no `--config` do teste | passou |
Os módulos, um por um:

| Suíte | O que confere | Verificações |
|---|---|---|
| `testar_580_tipo.py` | Tipo só pelo pedido (pasta vazia); loja com login e Stripe x script pequeno; API Flask, bot e sinais de produção (Dockerfile + logs ligam o operar); projeto grande, muitas bibliotecas e remote do GitHub (a senha da URL nunca aparece; GitLab não liga CI); README que só cita "login" não liga nada; força do líder; `tipo.json` quebrado; índice do projeto (Python pelo ast, JS por regex, títulos das docs, incremental, trecho por área, corte por limite, nada fora de `.bspa/`) | 54 |
| `testar_580_pronto.py` | Testes de pronto: grava antes do código com o hash do teste, vermelho, passou depois do código, critério fraco avisado, teste adulterado ou apagado não passa, só o líder atualiza; bordas (comando inexistente, timeout, vários comandos, registro corrompido; programa que não existe neste computador é recusado no `criar`/`atualizar` e, num teste antigo, deixa a tarefa aguardando o líder); lint e format (sem ferramenta = pulado, sintaxe do Python sem criar `__pycache__`, ordem format → lint, só a área da equipe; quem só confere não passa `--fix`/`--write` nem muda arquivo; formatando, o teste protegido fica de fora; ruff sem cache); complexidade (20 desvios avisa, 35 reprova, arquivo de teste nunca reprova, JS aproximado, radon falso usado quando existe); décima terceira auditoria (programa do projeto sem extensão, como `.venv\Scripts\python`, aceito; no Windows, `VAR=valor`, aspas simples, `;` e `/` sem aspas recusados com a dica, e `set CI=7&& ...` funciona; comando que o sistema não abre recusado no `criar` e, no rodar, com o líder; programa da pasta WindowsApps vale só se `--version` sair 0; `npm test -- ...` aceito; recusas em inglês com `--en`; script do npm mudado: área da equipe ou rodada dela = falhou e o kit volta o script, sem equipe rodando = aguardando o líder com o antes e o depois); décima quarta auditoria (sem `--arquivo`, o kit protege o teste tirado do comando, inclusive pelo padrão do `discover`, e avisa quando não protege nada; o `pronto atualizar` com comando novo também tira os arquivos dele e mostra as linhas do config que mudaram; o format/lint do kit não mexe no `--config` dos testes; `voltar_fixos` volta o script de outra tarefa e o config pela cópia do kit, o `package.json` ilegível volta inteiro e o teste roda com o original; o que mudou sem rodada no meio fica para o líder; recusas novas: `.bat` sem `.\` e `call`, quebra de linha, comando longo demais, `%VAR%` indefinida, `npm install/ci/exec/x/init` e `pnpm dlx`, `start`, id que mudaria ou com mais de 60 letras; a dica usa o nome do Python que roda o kit) | 103 |
| `testar_580_garantir.py` | Segredos (chaves reais pegas, valor mascarado, marcadores e `.env.example` ignorados); OWASP (SQL montado com texto, eval, pickle, shell=True, innerHTML, verify=False, debug, CORS, senha sem hash; relatório com os 10 itens e a pergunta para o Opus); dependências (npm audit e pip-audit falsos, sem rede = pulado, nome parecido com outro pacote, versão sem fixar); carga (só endereço local, porta ocupada = pulado, com `carga.comando` sobe e derruba o app, sem `carga.url`/`carga.comando` nunca sobe o app e só sugere o comando, 500 reprova); entrada estranha | 61 |
| `testar_580_entrega.py` | Changelog (registro + ENTREGAS + git, sem duplicar, no topo, CRLF preservado, sem git); docs (bloco no README e nas regras, `docs/ESTRUTURA.md`, idempotente, marcador pela metade não mexe, pendências que pedem texto); CI (Node, Python, os dois, workflow da pessoa intocado, nada para testar = pulado); ordem da entrega e nada escrito fora do permitido | 55 |
| `testar_580_operar.py` | Triagem (bug x mudança com pontos auditáveis, sintoma de defeito pelo contexto: código HTTP depois de verbo de resposta, tela branca, "não abre", equipe dona pelo contrato, indeciso segue como bug, segredo não vai para o arquivo, decidir e fechar); operar (acha os logs, agrupa erros iguais com ids diferentes, aponta o arquivo do projeto, lê só o que é novo, rotação, log enorme e binário, issue sem repetir, anomalia, gh falso só com `github=True`, sem gh = só local) | 73 |

Limites: são testes locais, com programas falsos no lugar das ferramentas e das IAs. O teste com as IAs reais vem em seguida.

## Teste local da 5.7.7 · Fable chamado pelo kit e cota do Claude fora do terminal (sem IA)

Feito em 23/12/2026 com `python fontes/testar_577.py`: testes de **comportamento**. Nenhuma IA foi usada, o Fable nunca foi aberto de verdade (Claude falso), nenhuma janela abriu, nenhuma notificação. **17 verificações, todas passaram.** Continuaram passando: as outras 15 suítes (571 43, 572 35, 573 21, 574 16, 575 26, 576 32, apresentação 34, comunidade 29, correções 40, divisão 24, Fable 66, preparar 50, recuperação 81, risco 43, sugestões 48; 605 verificações ao todo).

| O que foi testado | Resultado |
|---|---|
| Fim da equipe com escrita barrada em `contratos/`: o Fable entra sozinho, origem "kit", só a linha "⚙" | passou |
| Equipe sem erro grave: o Fable não entra | passou |
| `devolver` da mesma tarefa pela 2ª vez: o Fable entra (tarefa_repetida); com ele coordenando, não abre de novo | passou |
| Extensão do VS Code com o medidor sem gravar: só registro (`medidor_sem_leitura`, uma vez a cada 6 h) e `medidor.log`, sem aviso; o `retomar` mostra; no terminal não registra | passou |
| Limite gravado pelo Claude Code ("rejected" com hora de volta): Claude 100% na semana; já renovado ou outro status: considerado disponível | passou |

## Teste local da 5.7.6 · Fable com autonomia total, silêncio e medidor sempre ligado (sem IA)

Feito em 23/12/2026 com `python fontes/testar_576.py` (32 verificações) e `python fontes/testar_fable.py` (66 verificações): testes de **comportamento**. Nenhuma IA foi usada, o Fable nunca foi aberto de verdade (comando falso no lugar do Claude), nenhuma janela abriu, nenhuma notificação. **Todas passaram.** Continuaram passando: as outras 14 suítes (571 43, 572 35, 573 21, 574 16, 575 26, apresentação 34, comunidade 29, correções 40, divisão 24, preparar 50, recuperação 81, risco 43, sugestões 48; 588 verificações ao todo).

| O que foi testado | Resultado |
|---|---|
| R1: item herdado com o mesmo nome de um item próprio vai junto (vale o número da tarefa) | passou |
| R2: no guiado, o comando proposto leva `--motivo cota --liberar-nivel` e, aplicado, registra a trava | passou |
| R3: o pacote diz o motivo real ("ficou sem cota" ou "parou (sem login)") | passou |
| V1: no A/AE o vigia de volta não pergunta e relança a tarefa da passagem; no G/GE continua perguntando | passou |
| Medidor: ligado por padrão no `preparar`, religado sozinho e calado quando cai ou fica velho, statusline de outro programa intocada | passou |
| Silêncio: cascata, trava, pacote, revisão, rebalanceamento, pausa e retomada sem escritório, sem notificação e sem "só aviso"; só o "Posso continuar?" do guiado notifica | passou |
| Fable: erro grave entra na hora (5 códigos), erro comum fica em alerta e entra se repetir ou com `--afeta`, `fable checar` acha os graves no registro, sem limite de entradas, só as duas linhas "⚙" aparecem | passou |

## Teste local da 5.7.5 · passagem em cascata coordenada pelo Opus (sem IA)

Feito em 23/12/2026 com `python fontes/testar_575.py`: testes de **comportamento**. Nenhuma IA foi usada, nenhuma janela abriu, nenhuma notificação. **26 verificações, todas passaram.** Continuaram passando: 574 16, 573 21, 572 35, 571 43, divisão 24, preparar 50, apresentação 34, risco 43, fable 48, correções 40, comunidade 29, sugestões 48 e recuperação 81 (14 suítes, 538 verificações).

| O que foi testado | Resultado |
|---|---|
| Cascata com 4 IAs (autônomo): Codex zera → Antigravity (mais cota livre) → Antigravity zera → OpenCode (trava de nível liberada sozinha, registrada) → OpenCode no limite → Claude por último | passou |
| Pacote de passagem: feito com arquivos, o que falta item por item, decisões, área, próximos passos, cadeia; a tarefa traz o pacote; aviso informativo sem pergunta; `retomar` mostra as passagens | passou |
| Item difícil numa IA básica: revisão do Claude no plano, com aviso | passou |
| Guiado (G): o Opus indica a IA, nada muda sem o ok; com `--aplicar`, sai com o pacote | passou |
| Todas sem cota (Claude real 95%): pausa | passou |
| Trava de nível no dia a dia (`--forcar` com cota que não acabou): o OpenCode básico não recebe | passou |
| Na 12 com `--en`: o OpenCode recebe, textos e pacote em inglês | passou |
| SKILL, NUCLEO, READMEs e PDFs pt/en citam a cascata com pacote | passou |

## Teste local da 5.7.4 · quarta auditoria: vale o limite que acaba primeiro (sem IA)

Feito em 23/12/2026 com `python fontes/testar_574.py`: testes de **comportamento**. Nenhuma IA foi usada, nenhuma janela abriu, nenhuma notificação. **16 verificações, todas passaram.** Continuaram passando: 573 21, 572 35, 571 43, divisão 24, preparar 50, apresentação 34, risco 43, fable 48, correções 40, comunidade 29, sugestões 48 e recuperação 81 (13 suítes, 512 verificações).

| O que foi testado | Resultado |
|---|---|
| Cotas reais de hoje na 12 (Antigravity com 19% livre na semana): ele fica com a MENOR fatia, o texto diz "pouca folga na semana (19% livre na semana)", soma 100% | passou |
| OpenCode limitado pela estimativa do limite grátis diário; Claude com a parte de líder ou mais | passou |
| Fator da semana: sem medida vale 1,0 (regra do mínimo); medido, passa a valer | passou |
| `substituir` com o Codex em 100% na 08: o Antigravity com folga recebe, não o Claude; sem outra com folga, o Claude faz por último | passou |
| Cota livre efetiva: o mínimo até 90%, com a margem da semana | passou |
| `--en`: "weight medium"; NUCLEO pt/en atualizado; PDFs pt e en com as regras atuais | passou |

## Teste local da 5.7.3 · terceira auditoria: a mesma regra em todo lugar (sem IA)

Feito em 23/12/2026 com `python fontes/testar_573.py`: testes de **comportamento**. O gancho de abertura rodou de verdade, com cotas de exemplo. Nenhuma IA foi usada, nenhuma janela abriu, nenhuma notificação. **21 verificações, todas passaram.** Continuaram passando: 572 35, 571 43, divisão 24, preparar 50, apresentação 34, risco 43, fable 48, correções 40, comunidade 29, sugestões 48 e recuperação 81.

| O que foi testado | Resultado |
|---|---|
| `retomar` depois do interino: detalhe da tarefa da equipe (item 2 não começado, relançar) e do interino | passou |
| Gancho: Claude velho fora da lista de 80% e sem "substituir"; Codex 100% = "Fora da divisão agora (0% do trabalho)"; Claude real 88% = lembra a pausa do líder | passou |
| `cotas`: Claude velho = "sem leitura atual (considerado disponível)"; Codex 100% = "FORA DA DIVISÃO"; alerta sem "substituir"; Claude velho não gera alerta | passou |
| Equipe Codex zerada: não lança e manda `dividir` | passou |
| "Renova" sem a hora da leitura ignorada; medidor antigo atualizado sozinho | passou |
| Apresentação: Codex sem login = "fora agora"; rebalanceamento não dá trabalho a IA sem leitura | passou |
| OpenCode com Antigravity fora: fatia limitada pela estimativa do limite grátis, com aviso, soma 100% | passou |

## Teste local da 5.7.2 · segunda auditoria e o Claude como pilar (sem IA)

Feito em 23/12/2026 com `python fontes/testar_572.py`: testes de **comportamento**. Cotas de exemplo, um Codex falso (um `.bat` que só grava os argumentos), um escritório falso num servidor local com duas contas do Claude e as equipes no simulador. Nenhuma IA foi usada, nenhuma janela abriu, nenhuma notificação. **35 verificações, todas passaram.** Continuaram passando: 571 43, divisão 24, preparar 50, apresentação 34, risco 43, fable 48, correções 40, comunidade 29, sugestões 48 e recuperação 81.

| O que foi testado | Resultado |
|---|---|
| Claude sem leitura: "sem leitura (considerado disponível)", risco 🟢 sem 🟡, a pausa do líder não age às cegas; com 92% real a pausa age | passou |
| Codex 100%: ⚪ na 07/08 com o motivo, ideal 09; na 08 escolhida: "⛔ Codex fica FORA da divisão (0% do trabalho)", sugestão da 09, divisão com Codex 0% somando 100%; Codex 86%: continua | passou |
| Duas contas: escritório e medidor leem cada um só a sua conta (70% x 12%), com 5 h e semana; conta sem medidor não pega número de outra | passou |
| Líder interino: itens em `itens-interino.json`; os itens da equipe da mesma IA ficam intactos e o `retomar` os mostra | passou |
| `conferir`: arquivo da área ainda não criado = aviso; `preparar --silencioso` não repete o aviso | passou |
| OpenCode: limite aprendido (180) vale; número absurdo não vale | passou |
| Codex: com `codex_rede` padrão o comando leva a rede liberada; com `false`, não | passou |
| `risco` da 03 não lista outras IAs; a 12 explica "pedidos por dia" e "o limite grátis é diário"; o gancho entende "~ 92%" | passou |
| Testes antigos de texto viraram comportamento: abrir o PDF só com `--abrir` (0 e 1 vez) e o mesmo Codex para equipe e cota | passou |

## Teste local da 5.7.1 · correções da auditoria (sem IA)

Feito em 23/12/2026 com `python fontes/testar_571.py`: testes de **comportamento** (o kit roda e o resultado é conferido), não de texto no código. Cotas de exemplo, um Codex falso que responde como o `codex app-server`, um escritório falso num servidor local e as equipes no simulador. Nenhuma IA foi usada, nenhuma janela abriu, nenhuma notificação. **42 verificações, todas passaram.** Continuaram passando: divisão 24, preparar 50, apresentação 33, risco 41, Fable 48, correções 40, comunidade 29, sugestões 48 e recuperação 81.

| O que foi testado | Resultado |
|---|---|
| Claude sem leitura: "DESCONHECIDA", risco médio, a pausa do líder não pausa às cegas; janela sem hora de renovar não vale | passou |
| Escritório com 0% sem data: descartado; lido há 59 h: VELHO, e a pausa do líder não o usa; lido agora: vale | passou |
| Codex: rollout de 40 h atrás aparece VELHO com a idade; ao vivo (Codex falso): 100% na semana, 5 h e semana separadas | passou |
| Equipe sai com código 0 e 1 item sem começar: INCOMPLETA; `retomar` manda relançar o que falta ou dividir; com tudo feito: feita | passou |
| Contrato da 12: só Claude, Antigravity e OpenCode; interino Antigravity (08: Codex); OpenCode aceito; `dividir --para codex` recusado | passou |
| `substituir` com 30%: não age; tarefa feita sem pendência com 95%: não age | passou |
| `dividir` repetido em área vazia: não cria versão | passou |
| Motivo da divisão com o número; nada de "tem mais cota" para quem tem menos; exclusão `!arquivo` na área e no `conferir` | passou |
| `risco` de novo não regrava `fatias.json` (`--refazer-divisao` regrava); o gancho de abertura chama `cotas --sem-rebalancear` | passou |
| IA sem login: ⚪ "falta login" no cardápio; OpenCode com 230 pedidos: alerta "QUASE NO MÁXIMO (estimado)" e a equipe não é lançada | passou |
| Medidor do Claude: liga a statusline (não troca a de outra pessoa), grava a cota e o `cotas` lê "lida agora" | passou |
| SKILL com `/bspa:bspa configurar`; README sem a metodologia 13 | passou |

Simulação de ponta a ponta da 12 (pasta com acento e espaço, Codex 100%): os 6 pontos que travavam o teste real (#1 a #6 da auditoria) passaram, 12 de 12 conferências.

Leitura real das cotas (sem gastar cota): Codex ao vivo pelo `codex app-server`; Antigravity pelo `agy usage`; Claude pelo escritório (só janela com hora de renovar e lida há pouco) ou pelo medidor; OpenCode estimado pelo banco local.

Limites honestos: o medidor do Claude depende da statusline do Claude Code (contas Pro/Max; na extensão do VS Code pode não rodar). O limite grátis do OpenCode (~250 pedidos/dia) é o que esta máquina viu, não um número oficial. Nada aqui rodou uma IA de verdade.

## Teste local da 5.7.0 · divisão do trabalho pela cota (sem IA)

Feito em 23/12/2026 com `python fontes/testar_divisao.py`, com as cotas de exemplo (statusline do Claude, rollout do Codex, `agy usage` e banco do OpenCode copiados com os números do teste). Nenhuma IA foi usada. **24 verificações, todas passaram.** Continuaram passando: preparar 50, apresentação 33, risco 40, Fable 48, correções 40, comunidade 29, sugestões 48 e recuperação 81.

| O que foi testado | Resultado |
|---|---|
| Cota de sobra: as fatias somam 100% e ficam gravadas em `.bspa/fatias.json` com a cota do começo e o gasto previsto | passou |
| Codex com 86%: fatia menor, o motivo em palavras, e quem tem mais cota fica com as partes grandes | passou |
| 12 com o OpenCode no limite grátis: OpenCode 0%; uma IA só (03): nenhuma linha; inglês | passou |
| Autônomo: o Codex gasta 65 pontos (previsto 2,8): os itens não começados vão para Claude e Antigravity por arquivo; o feito e o pela metade ficam; contrato sem sobreposição; tarefa pronta; evento `rebalanceou` | passou |
| Sem loop: a mesma checagem de novo não rebalanceia; no guiado não repete a proposta 5 pontos acima, só 11 acima | passou |
| Guiado: só propõe (contrato igual) e aplica com `rebalancear --aplicar` | passou |
| Dentro do previsto (8 pontos, margem 10): nada muda; `cotas --sem-rebalancear` só mede; sem divisão gravada: explica | passou |

Limites honestos: a divisão usa a estimativa de gasto da 5.4 (uma medição real só). O rebalanceamento compara a janela de 5 h (a semanal não, porque o fator dela não foi medido) e só move itens **marcados e não começados** com arquivo. A equipe que cedeu percebe pela trava e pelo arquivo de itens; o Opus manda a tarefa nova a quem recebeu. O líder (Claude) não é rebalanceado aqui: a cota dele tem a pausa do líder.

## Teste local da 5.6.0 · primeira configuração (sem instalar nada, sem IA)

Feito em 23/12/2026 com `python fontes/testar_preparar.py`. A máquina sem cada item foi **simulada** (cada checagem pode ter a resposta trocada no teste); uma rodada leu este computador de verdade só para medir o tempo: **2 s**. Nada foi instalado, nenhuma página foi aberta e nenhuma IA foi usada. **50 verificações, todas passaram.** Continuaram passando: apresentação 33, risco 40, Fable 48, correções 40, comunidade 29, sugestões 48 e recuperação 81.

| O que foi testado | Resultado |
|---|---|
| Computador de verdade: as 5 etapas em poucos segundos, começando por "Nada é instalado sem a sua autorização." | passou |
| Máquina crua (Python 3.8, sem Claude Code, sem internet, sem IAs): "Ainda falta", comandos oficiais do Windows e nenhum número de metodologia nos textos | passou |
| Sem Codex, Antigravity, OpenCode, Git, Node ou navegador, um de cada vez: ❌/⚠️, o comando oficial, o que fica limitado em palavras e continua "pronto" | passou |
| IA instalada sem login: ⚠️ e o login em "Isso precisa de você"; disco com menos de 2 GB trava; o sistema detectado aparece | passou |
| Tudo pronto: só o script diz "Seu computador está pronto para usar a Metodologia BSPA ✅" e marca o computador (`--checar`); inglês | passou |
| Página oficial de login e de recuperar a senha só com `--abrir-login`; a checagem só lê (nenhum comando de instalar) e roda em paralelo | passou |
| Segunda vez: lembra a máquina em `maquina.json`; nada mudou = silêncio (código 0); IA deslogada, ferramenta removida, Python velho ou plugin faltando para o tipo = só o que mudou (código 3) | passou |
| Cardápio: o formato fixo do SKILL (cabeçalho, ideal com [modo], as outras 11 com [modo] e gasto, os modos explicados, "12 guiado") em português e inglês | passou |
| Só com o Claude: a frase da própria equipe e a ideal entre as possíveis (leve 03, médio e pesado 06); Claude + Antigravity: nada com Codex ou OpenCode | passou |

Não foi testado numa máquina crua de verdade, nem no Mac ou no Linux: os comandos oficiais de instalação foram conferidos nas páginas de cada fornecedor em 23/12/2026, mas não rodados.

## Teste local da 5.5.0 · apresentação do projeto em PDF (sem IA, sem cota)

Feito em 23/12/2026 com `python fontes/testar_apresentacao.py`: cotas de exemplo e o Edge já instalado, invisível (`--headless --print-to-pdf`, sem janela, perfil próprio numa pasta temporária); nenhum visualizador de PDF foi aberto. **33 verificações, todas passaram.** Continuaram passando: testar_risco.py (40), testar_fable.py (48), testar_correcoes.py (40), testar_comunidade.py (29), testar_sugestoes.py (48) e testar_recuperacao.py (81).

| O que foi testado | Resultado |
|---|---|
| Sem a ficha, o kit mostra o formato curto; ficha sem nome é recusada | passou |
| O kit preenche sozinho tipo, peso, metodologia e modo, equipes e papéis, gasto em faixa, cota disponível (Codex 91% usado = 9%) e risco (alto pelo Codex, com a renovação); o que o Opus escreveu fica igual | passou |
| Sem `--metodo`: usa o contrato; sem contrato, a última avaliação do `risco` (01 leve: só o Claude) | passou |
| Sem Edge, Chrome e Playwright: código 0, uma linha de aviso, nenhum PDF e o registro `apresentacao sem_navegador` | passou |
| Os 7 modelos de tela (painel, site, loja, sistema, app, bot, API) viram PDF de 5 páginas A4 paisagem no Edge invisível; ficha com textos longos demais continua com 5 páginas | passou |
| Inglês: páginas e o que o kit preenche | passou |
| Nada abre janela (`--headless`, `CREATE_NO_WINDOW`); o PDF só abre com `--abrir`; nenhum navegador do teste fica aberto | passou |

As páginas dos 7 modelos (e de uma ficha com textos longos demais) foram renderizadas em imagem e conferidas: nada cortado, nada sobreposto. Não foi testado no Mac nem no Linux (os caminhos do Chrome e do Edge estão no código, sem teste real).

## Teste local da 5.4.0 · risco de pausa por cota e volta automática (sem IA, sem cota)

Feito em 23/12/2026 com `python fontes/testar_risco.py`: cotas de exemplo (statusline do Claude, rollout do Codex, `agy usage` do Antigravity e um banco do OpenCode montado no teste), equipes no simulador e um comando falso no lugar do Claude. Tudo em segundo plano, sem abrir janela. **40 verificações, todas passaram.** Continuaram passando: testar_fable.py (48), testar_correcoes.py (40), testar_comunidade.py (29), testar_sugestoes.py (48) e testar_recuperacao.py (81).

| O que foi testado | Resultado |
|---|---|
| Linha do risco sempre presente: 🟢 baixo, 🟡 médio e 🔴 alto, com a IA certa (inclusive equipe: Codex em 91%) e a data e hora da renovação | passou |
| Cota disponível = 100% menos a janela mais cheia; leitura que falhou aparece como "não lida", sem número inventado | passou |
| Gasto estimado em faixa (08 leve: Claude 2 a 4%, Codex 1 a 3%) e a foto das cotas do começo no registro | passou |
| A ideal pelo risco: com pouca cota no Claude, sai da só-Claude para uma multi-IA; só-Claude com 🔴 "não cabe na cota agora"; sem as outras IAs instaladas, ⚪ | passou |
| OpenCode grátis: pedidos e tokens de hoje pelo banco local (estimado); erro com `retryAfterMs` = no limite, com a hora da volta; `FreeUsageLimitError` e `GoUsageLimitError` reconhecidos | passou |
| Resposta "não": pausa de início, plano no `lider.md` e o projeto começa sozinho na renovação (Claude falso aberto) | passou |
| Claude (líder): pausa em 90% com o aviso, vigia de volta ligado sozinho, volta sozinho; `entrega` com o gasto real pela mesma janela e "Pausas: 1 (..., retomada automática)" | passou |
| Codex, Antigravity e OpenCode param por cota, avisam e voltam sozinhos na renovação (tarefa relançada e terminada); guiado só avisa; `volta_automatica` false desliga | passou |

Não foi testado com as IAs reais. Falta provar: a faixa de gasto em projetos médios e pesados de verdade (só há uma medição real, num projeto leve), a conversão da janela de 5 h para a semana (×0,2, não medida) e o vigia de volta reabrindo o Claude e as equipes de verdade numa renovação real.

## Teste local da 5.3.0 · o Fable como reserva do Opus (sem IA, sem cota)

Feito em 23/12/2026 com `python fontes/testar_fable.py`. O Claude foi trocado por um comando falso (`--claude-falso`) que só anota os argumentos que receberia, e as equipes rodaram no simulador: o Fable **nunca foi aberto de verdade** e nada gastou cota. **48 verificações, todas passaram.** `testar_correcoes.py` (40), `testar_comunidade.py` (29), `testar_sugestoes.py` (48) e `testar_recuperacao.py` (81) continuaram passando.

| O que foi testado | Resultado |
|---|---|
| O Opus emite um alerta ao Fable: abre uma conversa nova com `--model fable`, na pasta do projeto, com o pedido completo (ler alerta, `lider.md`, registro e devoluções; assumir; achar a causa; corrigir; reorganizar; gravar a orientação; devolver) | passou |
| Estado, registro (`alerta_fable`, `fable_entrou`, `fable_aberto`), `.bspa/fable-alerta.md`, `lider.md` e aviso ao dono; alerta sem motivo é recusado | passou |
| Enquanto o Fable coordena: `equipe`, `contrato mudar` e `devolver` do Opus são recusados; o Fable consegue (com `--pelo-fable` ou herdando `BSPA_COORDENADOR=fable`); `retomar --checar` mostra | passou |
| Devolução: sem orientação (ou curta demais) é recusada; com ela, o Fable sai, e o Opus só volta a lançar tarefa depois de `fable lida` | passou |
| Limite: 2 entradas sem permissão; a 3ª pede permissão e não abre; com `--permitido` entra e não conta no limite; `max_entradas` 0 = sempre pede | passou |
| Modelo do contrato no `--model`; `permissoes_retomada` só acrescenta `acceptEdits`; valor inválido volta ao padrão | passou |
| `fable esperar` volta sozinho quando o Fable devolve; projeto sem contrato também funciona; 3 alertas ao mesmo tempo = uma entrada só; saída em inglês | passou |

Não foi testado com as IAs reais: o Fable nunca foi aberto e nada da 5.3.0 gastou cota. Falta provar que o Fable, aberto de verdade, segue o pedido, usa `--pelo-fable` e grava a orientação.

## Teste local da 5.2.3 · acabamentos A1 a A6 (sem IA, sem cota)

Feito em 23/12/2026 com `python fontes/testar_correcoes.py`, chamando as funções do kit direto e trocando a abertura de janelas e o programa da IA por versões falsas: **40 verificações, todas passaram** (as 21 da 5.2.2 e 19 novas). `testar_comunidade.py` (29), `testar_sugestoes.py` (48) e `testar_recuperacao.py` (81) continuaram passando.

| O que foi testado | Resultado |
|---|---|
| A1: a equipe sem `--aqui` e a prova de ajudantes abrem a janela pela mesma função do `aguardar-cota` (Windows igual a antes; Mac e Linux testados simulando, na 5.2.2); sem terminal, a equipe devolve erro em vez de dizer que abriu | passou |
| A2: `permissoes_retomada` ausente, `false` ou com valor estranho = comando igual a antes; `true` = só `--permission-mode acceptEdits`, nunca `--dangerously-skip-permissions` (também de ponta a ponta pelo `aguardar-cota` no modo autônomo) | passou |
| A3: `itens-<equipe>.json`, `pausa.json` e `cotas.json` gravados numa cópia trocada no fim; 4 processos × 40 gravações no `cotas.json` ao mesmo tempo = as 160 partes ficaram | passou |
| A4: cópia com o PID no nome e `fsync` antes da troca; troca impossível não deixa cópia sobrando; quem não conseguiu a trava não solta a de quem tem; `open` ocupado tenta de novo | passou |
| A5: sem o Antigravity instalado, o arquivo da tarefa grande nem é criado; com erro no meio da rodada, ele é apagado no fim | passou |
| A6: a cota do Antigravity procura o programa nos mesmos lugares do `conectar` e da `equipe` | passou |

Não foi testado com as IAs reais: nada da 5.2.3 gastou cota.

## Teste local da 5.2 · sugestões do dev.to (sem IA, sem cota)

Feito em 19/12/2026 com `python fontes/testar_comunidade.py`: o simulador de IA no lugar do Codex, do Antigravity e do OpenCode. Resultado: **23 verificações, todas passaram** (29 depois da 5.2.1, em 20/12/2026), e os testes anteriores (`testar_sugestoes.py` e `testar_recuperacao.py`) continuaram passando.

| O que foi testado | Resultado |
|---|---|
| `contrato mudar` sem `--afeta` é recusado; `--afeta nenhuma` é aceito | passou |
| `devolver` grava o motivo; a equipe reaberta recebe só ele; some depois de feita | passou |
| `teto_cota` encerra a equipe acima do teto e deixa terminar abaixo dele | passou |
| O prompt de cada rodada fica em `.bspa/prompts/`, apontado no registro | passou |
| `contrato compartilhados` acha o arquivo importado por outra equipe e move sem edição (hash igual) | passou |
| 5.2.1: num repositório git limpo, o `--mover` faz um commit só com a mudança de pasta (o git mostra R100, mudança de pasta pura); com alteração pendente não faz commit e avisa; fora do git nada muda (testado com repositórios git de verdade) | passou |

Também rodou com dados reais, ainda sem gastar cota, e isso achou dois defeitos, já corrigidos:

- **Neonflix v3 (cópia):** `compartilhados` apontava arquivos do Codex só porque o `index.html` os carrega. Corrigido: só conta `import`, `require`, `@import` e `from`. Limite: o Neonflix passa os dados por variável global, que o kit não enxerga; o líder continua decidindo o que vai para `contratos/`.
- **Leitura real das cotas** (Codex 8%, Antigravity 8,6%): as janelas de 5 horas e da semana podem trocar de lugar no meio da rodada. Corrigido: o teto de cota compara cada janela com ela mesma.

Ainda não foi feito com as IAs reais: se a equipe corrige só o motivo da devolução e se o teto de cota para uma IA de verdade.

## Comparação com o que já existe

Pesquisa feita em 18/12/2026, com base no que cada projeto mostra publicamente. Várias peças da BSPA já existem em outros lugares, e isso precisa ser dito:

- **Frameworks de agentes** ([CrewAI, LangGraph, AutoGen](https://www.datacamp.com/tutorial/crewai-vs-langgraph-vs-autogen)): montam equipes de agentes em código, chamando os modelos pela API, com custo por uso. O LangGraph guarda o estado e sobrevive a reinício.
- **Ajudantes dentro de uma IA** (subagentes do Claude Code, `spawn_agent` do Codex, `invoke_subagent` do Antigravity): ajudantes da mesma empresa, dentro da mesma ferramenta.
- **Orquestradores de várias IAs de terminal** ([multiagents](https://github.com/zetbrush/multiagents), [Maestro](https://github.com/josstei/maestro-orchestrate), [Parallel Code](https://agentmarketcap.ai/blog/2026/04/06/open-source-multi-agent-cli-orchestration-parallel-code-claude-bridge-moonmind)): já rodam Claude Code, Codex e Gemini ou Antigravity juntos, em geral cada um numa cópia separada do projeto (git worktree).
- **Troca de IA quando a cota acaba** ([AgentMesh](https://github.com/Luisv8181/agentmesh), [agent-orchestrator](https://github.com/willynikes2/agent-orchestrator)): quando uma IA bate no limite, a próxima da fila continua.

| | BSPA | Frameworks (CrewAI etc.) | Ajudantes de uma IA | Orquestradores multi-IA | Troca por cota |
|---|---|---|---|---|---|
| IAs de empresas diferentes no mesmo projeto | ✅ | pela API | ❌ | ✅ | ✅ |
| Usa o plano de assinatura das IAs, sem pagar por uso | ✅ | ❌ | ✅ | ✅ | ✅ |
| Método escrito, que funciona até só pelo chat (12 metodologias × 4 categorias) | ✅ | ❌ | ❌ | ❌ | ❌ |
| Econômico e autônomo ao mesmo tempo, com scripts locais fazendo o trabalho braçal sem gastar cota | ✅ | não encontrado | não encontrado | não encontrado | não encontrado |
| Contrato de quem é cada arquivo, com trava que desfaz escrita fora da área | ✅ | ❌ | ❌ | cópia separada por IA | não informado |
| Medidor de cota das 4 IAs com alerta em 80% e 90%, **antes** de acabar | ✅ | ❌ | ❌ | ❌ | reage ao acabar |
| Ordem de substituição: modelo → outra IA → dividir por arquivo → pausar | ✅ | ❌ | ❌ | ❌ | próxima da fila |
| Cota do **líder**: pausa em 90%, volta sozinha e líder interino com poderes limitados | ✅ | ❌ | ❌ | ❌ | ❌ |
| Retomada que diz **por que** parou (energia, internet, cota, queda) | ✅ | estado salvo (LangGraph) | ❌ | ❌ | estado compartilhado |
| Revisão final sempre do líder antes da entrega | ✅ | conforme o código | ❌ | alguns | ❌ |

**Conclusão honesta.** A BSPA não é a única a juntar IAs de empresas diferentes, nem a única a trocar de IA quando a cota acaba. Na pesquisa, não encontramos outro trabalho público que junte tudo isto num **método escrito**: modo econômico e autônomo com scripts locais que poupam cota, contrato de arquivos com trava, medição da cota antes de acabar, ordem de substituição, pausa do próprio líder com interino e retomada pelo registro. Também não encontramos outro com testes reais publicados passo a passo, como estes. Se você conhece um, abra uma issue: a comparação será corrigida.

## Limites deste relatório

- Os testes foram feitos pelo autor, num tipo de projeto (site), uma vez cada.
- A cota do teste 5 foi **simulada** (comando de troca + processo encerrado), não esgotada de verdade.
- Os tempos medidos são do registro do kit; o gasto de cota de cada IA não foi medido nos testes 5 e 6.
- A comparação se baseia no que cada projeto mostra publicamente em 18/12/2026.
- As correções da 5.2.2 (C1 a C6) também foram testadas só no computador (`python fontes/testar_correcoes.py`, 21 verificações, todas passaram; contra o código anterior o teste da trava falha, o que confirma a falha). A busca do Codex e a abertura do terminal no Mac e no Linux foram testadas simulando esses sistemas no Windows.
- Os acabamentos da 5.2.3 (A1 a A6) e o cardápio novo também foram testados só no computador, sem IA real (`python fontes/testar_correcoes.py`, 40 verificações, todas passaram). O campo `permissoes_retomada` vem desligado e não foi provado com o Claude reaberto de verdade.
- As melhorias da 5.2 foram testadas só no computador (simulador e dados reais, sem gastar cota), ainda não com as IAs reais.
- A primeira configuração (5.6.0) foi testada só com a máquina simulada (`python fontes/testar_preparar.py`, 50 verificações, todas passaram); nada foi instalado de verdade.
- A apresentação em PDF (5.5.0) foi testada só no Windows, com o Edge invisível (`python fontes/testar_apresentacao.py`, 33 verificações, todas passaram). Mac e Linux não foram testados.
- O risco de pausa e a volta automática (5.4.0) foram testados só no computador (`python fontes/testar_risco.py`, 40 verificações, todas passaram). A faixa de gasto parte de uma só medição real (projeto leve) e a conversão para a semana não foi medida.
- O Fable como reserva do Opus (5.3.0) foi testado só no computador, com um comando falso no lugar do Claude (`python fontes/testar_fable.py`, 48 verificações, todas passaram). O Fable nunca foi aberto de verdade. Também não há vigia automático: se o Opus travar ou não perceber o erro, ninguém chama o Fable.
- A 5.8.0 foi testada só no computador (22 suítes, 1.134 verificações, todas passaram), com programas falsos no lugar do ruff, do radon, do npm audit, do pip-audit e do gh. O `operar` não é vigia 24 h; a carga roda só em endereço local; o OWASP por script é indício, não prova (a revisão do Opus responde o checklist); sem linter instalado, o lint confere só a sintaxe do Python; arquivo novo que não é código, criado por uma equipe em espaço sem dono justo enquanto o kit roda um teste, é aceito como do kit (fica listado), e outra escrita fora da área nessa hora vira dúvida para o líder, sem ser desfeita; teste que de propósito sai com 127 (9009 no Windows) é recusado no `pronto criar`, porque o kit lê esse código como "comando não encontrado"; processo que o teste deixa vivo depois de passar não é encerrado (só no tempo-limite a árvore de processos é encerrada); o script ou o `--config` só não volta sozinho se mudou sem rodada no meio; ao voltar o script, o kit regrava o `package.json` como JSON, e a formatação pode mudar um pouco; a dedução dos arquivos de teste não cobre pasta (`pytest tests`) nem script do npm: nesses casos use `--arquivo`; o ambiente do teste tem de ser o mesmo do `criar`; o que um programa chama por dentro não é conferido.

---
Metodologia BSPA · criada por Evandro Tavares (Naoriky) · [Licença Pública Livre BSPA 1.0](../LICENCA.md)
