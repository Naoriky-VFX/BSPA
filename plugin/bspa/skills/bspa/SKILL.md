---
name: bspa
description: "Metodologia BSPA / BSPA Methodology. Use quando a pessoa quiser começar, planejar ou continuar um projeto com a Metodologia BSPA, escolher uma das 12 metodologias (01 a 12), juntar Claude com Codex, Antigravity ou OpenCode, ou retomar um projeto com pasta .bspa/. Use when someone wants to start, plan or resume a project with the BSPA Methodology, pick one of the 12 methodologies, combine Claude with Codex, Antigravity or OpenCode, or resume a project that has a .bspa/ folder."
---

# Metodologia BSPA

Responda sempre no idioma da pessoa. Em inglês, use `--en` nos comandos e os arquivos `.en.md` do kit.
*Always reply in the person's language. For English, add `--en` to the commands and use the kit's `.en.md` files. The English version of these steps is below.*

O kit fica na pasta `kit` deste plugin. Comando base: `python "<raiz do plugin>/kit/bspa.py"` (no Claude Code, a raiz é `${CLAUDE_PLUGIN_ROOT}`; no Windows, `py -3` se `python` não abrir). Nada do kit gasta cota, a não ser `conectar --provar` e `equipe`.

## 1. Antes de tudo

- **Líder = Claude com Opus.** Se o modelo atual não for Opus, avise e peça `/model opus`. Fable só com permissão da pessoa, depois de 3 tentativas do Opus.
- **Projeto em andamento?** Se a pasta tem `.bspa/`, rode `bspa.py retomar --pasta .`, leia `.bspa/lider.md` e continue de onde parou. Não comece outro projeto por cima.

## 2. O pedido (uma pergunta só, e só se faltar)

- Se a pessoa não escreveu nada junto com o comando, pergunte **apenas**: "O que você quer criar? Cole o seu prompt ou escreva com as suas palavras." e espere.
- Se ela já escreveu ou colou um prompt (inclusive o que o Seletor gera), **não pergunte nada**: leia.

Do texto dela, tire sozinho, sem perguntar: o tipo de projeto (o mais próximo dos 40 de `bspa.py sugerir`; "outro" serve para o resto), o que precisa ter e o **peso**:

| Peso | Como reconhecer |
|---|---|
| leve | uma parte só, poucos arquivos, sem integração (site simples, script, documento) |
| médio | várias partes que se encaixam, ou uma integração (API, banco, login) |
| pesado | sistema com várias áreas, banco, API e painel; semanas de trabalho de uma pessoa |
| super pesado | muitos módulos, várias integrações, trabalho longo e em etapas |

Depois rode, sem perguntar: `bspa.py conectar` (quais IAs estão instaladas), `bspa.py cotas --pasta .` (cota de cada uma) e `bspa.py sugerir --projeto TIPO --tamanho pequeno|medio|grande` (leve = pequeno; médio = medio; pesado e super pesado = grande).

## 3. O cardápio (sempre neste formato)

Mostre em uma mensagem só, nesta ordem. A ideal vem **separada em cima**; a lista de baixo traz só as outras 11, **sem repetir a ideal**.

```
O que entendi: <tipo de projeto> · peso <leve|médio|pesado|super pesado>
IAs e cota: Claude NN% · Codex NN% · Antigravity NN% · OpenCode grátis

⭐ METODOLOGIA IDEAL PARA ESTE PROJETO

   NN · NOME    <bolinha> Gasto <nível>
   <o que ela faz, em uma linha>
   Por quê: <o motivo, em uma linha, ligado a este projeto>

   Modo: Autônomo e econômico
   Autônomo: executa o projeto 100%, sem fazer perguntas ao dono do projeto.
   Econômico: usa scripts locais no trabalho repetitivo para gastar o mínimo de cota.

O gasto é uma estimativa: o valor não é exato, é uma margem aproximada.
No fim eu digo quanto gastou de verdade.

Se preferir outra metodologia:

<bolinha> NN · NOME: <o que faz>. Gasto <nível>
... (as outras 11, em ordem de número)

Se preferir outro modo:

   Autônomo: executa 100% sem perguntas, mas sem a economia de cota
   Guiado e econômico: mostra o plano, espera a sua aprovação e gasta o mínimo de cota
   Guiado: mostra o plano e espera a sua aprovação, sem a economia de cota

Para seguir com a ideal, responda: ok
Para outra metodologia, responda o número. Exemplo: 08 (continua no modo autônomo e econômico)
Para outro modo, escreva também o nome de um dos modos da lista acima.
```

Bolinhas (a conversa não tem cor de texto; use estes sinais):

- 🟢 gasto muito baixo ou baixo
- 🟡 gasto médio
- 🔴 gasto alto ou muito alto, ou a metodologia usa uma IA com 80% de cota ou mais (diga qual)
- ⚪ não dá para usar agora: falta instalar uma IA (diga qual). 07 e 08 precisam de Codex e Antigravity; 09 e 10, de Antigravity; 11 e 12, de Antigravity e OpenCode
- ⭐ só na ideal

Regras do cardápio:

- A ideal nunca pode ser ⚪; evite que seja 🔴 se houver outra que resolva.
- **Nunca mostre siglas de modo (AE, A, GE, G) na tela**: escreva sempre o nome completo (autônomo e econômico, autônomo, guiado e econômico, guiado). As siglas confundem quem está começando; aceite-as se a pessoa usar, e use-as só nos comandos do kit (`--categoria AE`).
- Entenda a resposta do jeito que vier: "ok", "pode", "08", "a oito", "08 guiado", "quero a 5 com aprovação". Só o número = essa metodologia no modo indicado.
- O modo indicado é **sempre o autônomo e econômico**, com as duas linhas de explicação (o que é autônomo, o que é econômico). Só indique outro se a pessoa pediu para aprovar o plano ou disse que não quer economizar; nesse caso ele sobe para o bloco da ideal e o autônomo econômico desce para a lista.
- Se a conexão das multi-IA ainda não foi provada nesta pasta, diga isso em uma linha depois da lista.
- Se a pessoa já escreveu a metodologia e o modo no pedido, pule o cardápio: confirme em uma linha e comece. Se escreveu só um dos dois, mostre só a parte que falta.
- "ok" (ou "sim", "pode") = a ideal com o modo indicado. Depois da resposta, **não faça mais perguntas**: comece o trabalho (nos modos guiados, a próxima parada é a aprovação do plano).

É só indicação: qualquer metodologia serve para qualquer projeto. A pessoa escolhe.

### Estimativa de gasto (diga sempre que é estimativa)

Gasto do plano do Claude, por peso do projeto. Use as palavras, não invente porcentagem. Diga junto, com estas palavras ou parecidas: **"o valor não é exato, é uma margem aproximada; no fim eu digo quanto gastou de verdade"**.

| Metodologias | leve | médio | pesado | super pesado |
|---|---|---|---|---|
| 01 a 04 (1 agente) | muito baixo | baixo | médio | alto |
| 05 e 06 (equipe do Claude) | baixo | médio | alto | muito alto |
| 07, 09 e 11 (multi-IA direta) | muito baixo | baixo | médio | alto |
| 08, 10 e 12 (multi-IA com ajudantes) | baixo | baixo | médio | alto |

- Nas multi-IA, parte do trabalho sai do plano do Codex e do Antigravity, e o OpenCode com o modelo grátis não custa nada: por isso o Claude gasta menos nelas.
- Modos econômicos (AE, GE) gastam menos que A e G: menos agentes ao mesmo tempo, resumos curtos e scripts locais no trabalho braçal.
- Única medição real até agora: um site leve na 08 em AE gastou cerca de 3% da janela de 5 horas do Claude e 2% do Codex. Cite-a quando ajudar.
- No começo e no fim do trabalho, rode `bspa.py cotas --pasta .`, anote em `.bspa/lider.md` e diga à pessoa quanto gastou de verdade.

## 4. Execução

1. Carregue a instrução escolhida: `bspa.py metodo NN --categoria CAT --projeto TIPO`. **Ela é a metodologia: siga-a à risca**, inclusive o CHECKPOINT e a revisão final.
2. Multi-IA (07 a 12):
   - `bspa.py contrato criar --metodo NN --categoria CAT --pasta .` e ajuste as áreas de cada equipe;
   - antes de um projeto grande, `bspa.py conectar --provar --subagentes` (gasta um pouco de cota; no guiado, pergunte antes);
   - `bspa.py lider atualizar --pasta . --nota "..." --proximo "..."` sempre que decidir algo;
   - cada equipe trabalha com `bspa.py equipe` numa janela própria, só na sua área.
3. Durante o trabalho:
   - rode `bspa.py cotas --pasta .` entre as etapas;
   - equipe em 90%: `bspa.py substituir --equipe NOME --pasta .` (trocar modelo onde a cota é separada, outra IA, dividir por arquivo, pausar);
   - a sua própria cota em 85%: avise; em 90%: `bspa.py lider cota --pasta . --volta HH:MM`, salve tudo em `lider.md` e pause; `bspa.py aguardar-cota --pasta .` retoma.
4. Fim: teste integrado, **revisão final do Opus** sobre o trabalho de todas as equipes e, no autônomo, a lista das chaves de API que faltam.

## Regras

- **Tudo em segundo plano.** Ferramentas, scripts, testes e servidores que você ou as equipes rodarem não abrem janela nem aparecem na barra de tarefas (Windows, Mac ou Linux). As únicas janelas que abrem são as das equipes (`bspa.py equipe`), que ficam abertas mostrando o trabalho. Servidor de teste: rode escondido e encerre no fim. Escreva essa regra na tarefa de cada equipe.
- Nunca invente resultado de teste: mostre o que o comando ou o teste mostrou.
- Nunca mostre chave de API nem senha; elas ficam em `.env`, fora do git.
- Mudança no meio da obra volta para o líder: `bspa.py contrato mudar --nota "..." --pasta .` sobe a versão e avisa quem é afetado.
- Crédito: "BSPA, criado por Evandro Tavares (Naoriky)". Licença Pública Livre BSPA 1.0.

---

# BSPA Methodology (English)

The kit lives in this plugin's `kit` folder. Base command: `python "<plugin root>/kit/bspa.py"` (in Claude Code the root is `${CLAUDE_PLUGIN_ROOT}`; on Windows use `py -3` if `python` does not open). Nothing in the kit spends quota except `conectar --provar` and `equipe`. Command names stay in Portuguese; add `--en` for English output.

## 1. First

- **Leader = Claude with Opus.** If the current model is not Opus, say so and ask for `/model opus`. Fable only with the person's permission, after 3 Opus attempts.
- **Project in progress?** If the folder has `.bspa/`, run `bspa.py retomar --pasta .`, read `.bspa/lider.md` and carry on from where it stopped. Do not start another project on top of it.

## 2. The request (one question only, and only if missing)

- If the person wrote nothing with the command, ask **only**: "What do you want to build? Paste your prompt or describe it in your own words." and wait.
- If they already wrote or pasted a prompt (including the one the Selector generates), **ask nothing**: read it.

From their text, work out on your own, without asking: the project type (the closest of the 40 in `bspa.py sugerir --en`; "outro" covers the rest), what it needs and its **weight**:

| Weight | How to recognize it |
|---|---|
| light | a single part, few files, no integration (simple site, script, document) |
| medium | several parts that fit together, or one integration (API, database, login) |
| heavy | a system with several areas, database, API and dashboard; weeks of one person's work |
| very heavy | many modules, several integrations, long work in stages |

Then run, without asking: `bspa.py conectar` (which AIs are installed), `bspa.py cotas --pasta .` (each one's quota) and `bspa.py sugerir --projeto TYPE --tamanho pequeno|medio|grande --en` (light = pequeno; medium = medio; heavy and very heavy = grande).

## 3. The menu (always in this format)

Show it in a single message, in this order. The ideal one comes **on its own at the top**; the list below has only the other 11, **without repeating the ideal one**.

```
What I understood: <project type> · weight <light|medium|heavy|very heavy>
AIs and quota: Claude NN% · Codex NN% · Antigravity NN% · OpenCode free

⭐ IDEAL METHODOLOGY FOR THIS PROJECT

   NN · NAME    <dot> Spend <level>
   <what it does, in one line>
   Why: <the reason, in one line, tied to this project>

   Mode: Autonomous and economy
   Autonomous: runs the project 100%, without asking the project owner any questions.
   Economy: uses local scripts for repetitive work to spend as little quota as possible.

The spend is an estimate: the figure is not exact, it is an approximate range.
At the end I will tell you how much was actually spent.

If you prefer another methodology:

<dot> NN · NAME: <what it does>. Spend <level>
... (the other 11, in number order)

If you prefer another mode:

   Autonomous: runs 100% without questions, but without the quota savings
   Guided and economy: shows the plan, waits for your approval and spends as little quota as possible
   Guided: shows the plan and waits for your approval, without the quota savings

To go with the ideal one, reply: ok
For another methodology, reply with its number. Example: 08 (it stays in autonomous and economy mode)
For another mode, also write the name of one of the modes listed above.
```

Dots (the chat has no text color; use these marks):

- 🟢 very low or low spend
- 🟡 medium spend
- 🔴 high or very high spend, or the methodology uses an AI at 80% quota or more (say which)
- ⚪ cannot be used now: an AI needs to be installed (say which). 07 and 08 need Codex and Antigravity; 09 and 10, Antigravity; 11 and 12, Antigravity and OpenCode
- ⭐ only on the ideal one

Menu rules:

- The ideal one can never be ⚪; avoid 🔴 if another one does the job.
- **Never show mode abbreviations (AE, A, GE, G) on screen**: always write the full name (autonomous and economy, autonomous, guided and economy, guided). Abbreviations confuse newcomers; accept them if the person uses them, and use them only in the kit commands (`--categoria AE`).
- Understand the reply however it comes: "ok", "go", "08", "number eight", "08 guided", "I want 5 with approval". Just the number = that methodology in the suggested mode.
- The suggested mode is **always autonomous and economy**, with the two explanation lines (what autonomous means, what economy means). Suggest another only if the person asked to approve the plan or said they do not want to save quota; in that case it moves up to the ideal block and autonomous economy moves down to the list.
- If the multi-AI connection has not been proven in this folder yet, say so in one line after the list.
- If the person already wrote the methodology and the mode in the request, skip the menu: confirm in one line and start. If they wrote only one of the two, show only the missing part.
- "ok" (or "yes", "go") = the ideal one with the suggested mode. After the reply, **ask no more questions**: start the work (in guided modes, the next stop is the plan approval).

It is only a suggestion: any methodology works for any project. The person chooses.

### Spend estimate (always say it is an estimate)

Spend from the Claude plan, by project weight. Use the words, do not invent percentages. Say along with it, in these or similar words: **"the figure is not exact, it is an approximate range; at the end I will tell you how much was actually spent"**.

| Methodologies | light | medium | heavy | very heavy |
|---|---|---|---|---|
| 01 to 04 (1 agent) | very low | low | medium | high |
| 05 and 06 (Claude team) | low | medium | high | very high |
| 07, 09 and 11 (direct multi-AI) | very low | low | medium | high |
| 08, 10 and 12 (multi-AI with helpers) | low | low | medium | high |

- In multi-AI, part of the work comes out of the Codex and Antigravity plans, and OpenCode with the free model costs nothing: that is why Claude spends less in them.
- Economy modes (AE, GE) spend less than A and G: fewer agents at once, short summaries and local scripts for the grunt work.
- The only real measurement so far: a light site on 08 in AE used about 3% of Claude's 5-hour window and 2% of Codex's. Quote it when it helps.
- At the start and at the end of the work, run `bspa.py cotas --pasta .`, note it in `.bspa/lider.md` and tell the person how much was actually spent.

## 4. Running it

1. Load the chosen instruction: `bspa.py metodo NN --categoria CAT --projeto TYPE --en`. **It is the methodology: follow it exactly**, including the CHECKPOINT and the final review.
2. Multi-AI (07 to 12):
   - `bspa.py contrato criar --metodo NN --categoria CAT --pasta .` and adjust each team's area;
   - before a large project, `bspa.py conectar --provar --subagentes` (spends a little quota; in guided mode, ask first);
   - `bspa.py lider atualizar --pasta . --nota "..." --proximo "..."` whenever you decide something;
   - each team works through `bspa.py equipe` in its own window, only in its own area.
3. While working:
   - run `bspa.py cotas --pasta .` between stages;
   - a team at 90%: `bspa.py substituir --equipe NAME --pasta .` (switch model where the quota is separate, another AI, split by file, pause);
   - your own quota at 85%: warn; at 90%: `bspa.py lider cota --pasta . --volta HH:MM`, save everything to `lider.md` and pause; `bspa.py aguardar-cota --pasta .` resumes.
4. End: integrated test, **final review by Opus** of every team's work and, in autonomous mode, the list of missing API keys.

## Rules

- **Everything in the background.** Tools, scripts, tests and servers that you or the teams run open no window and do not show on the taskbar (Windows, Mac or Linux). The only windows that open are the team windows (`bspa.py equipe`), which stay open showing the work. Test server: run it hidden and stop it at the end. Write this rule into each team's task.
- Never invent a test result: show what the command or test showed.
- Never show an API key or password; they stay in `.env`, out of git.
- A change mid-project goes back to the leader: `bspa.py contrato mudar --nota "..." --pasta .` raises the version and tells the affected teams.
- Credit: "BSPA, created by Evandro Tavares (Naoriky)". BSPA Free Public License 1.0.
