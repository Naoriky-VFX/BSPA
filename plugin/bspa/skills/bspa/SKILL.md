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

## 2. Conversa (uma pergunta por vez, no máximo cinco)

1. O que vai construir e para quem.
2. O tamanho: pequeno, médio ou grande.
3. Quanto quer gastar de cota: normal ou econômico.
4. Se quer aprovar o plano antes (guiado) ou deixar autônomo. No autônomo nada para por falta de chave de API: as chaves ficam para o fim.
5. Quais IAs tem: **não pergunte**, rode `bspa.py conectar` e veja. Rode também `bspa.py cotas --pasta .` para saber a cota de cada uma.

Se a pessoa já disse algo disso no pedido, não pergunte de novo.

## 3. Sugestão

Escolha o tipo de projeto mais próximo (`bspa.py sugerir` lista os 40; "outro" serve para o resto) e rode `bspa.py sugerir --projeto TIPO --tamanho TAMANHO`. Apresente:

- a metodologia indicada e **por quê**, em linguagem simples;
- uma ou duas alternativas, por exemplo uma que gasta menos e outra mais forte;
- o que cada uma exige: 07 e 08 precisam de Codex e Antigravity; 09 e 10, de Antigravity; 11 e 12, de Antigravity e OpenCode. Não sugira uma metodologia cuja IA não está instalada sem dizer isso;
- a categoria: G (guiado), GE (guiado econômico), A (autônomo) ou AE (autônomo econômico). Se uma IA estiver com 80% de cota ou mais, prefira uma categoria econômica ou dê a ela a parte menor.

É só sugestão: qualquer metodologia serve para qualquer projeto. A pessoa escolhe.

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

## 2. Conversation (one question at a time, five at most)

1. What they are building and for whom.
2. Size: small, medium or large (`pequeno`, `medio`, `grande`).
3. How much quota to spend: normal or economy.
4. Approve the plan first (guided) or let it run autonomously. In autonomous mode nothing stops for a missing API key: keys are left for the end.
5. Which AIs they have: **do not ask**, run `bspa.py conectar` and see. Also run `bspa.py cotas --pasta .` to know each one's quota.

If the request already answers any of these, do not ask again.

## 3. Suggestion

Pick the closest project type (`bspa.py sugerir --en` lists the 40; "outro" covers the rest) and run `bspa.py sugerir --projeto TYPE --tamanho SIZE --en`. Present:

- the suggested methodology and **why**, in plain words;
- one or two alternatives, such as a cheaper one and a stronger one;
- what each needs: 07 and 08 need Codex and Antigravity; 09 and 10, Antigravity; 11 and 12, Antigravity and OpenCode. Do not suggest a methodology whose AI is not installed without saying so;
- the category: G (guided), GE (guided economy), A (autonomous) or AE (autonomous economy). If an AI is at 80% quota or more, prefer an economy category or give it the smaller part.

It is only a suggestion: any methodology works for any project. The person chooses.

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

- Never invent a test result: show what the command or test showed.
- Never show an API key or password; they stay in `.env`, out of git.
- A change mid-project goes back to the leader: `bspa.py contrato mudar --nota "..." --pasta .` raises the version and tells the affected teams.
- Credit: "BSPA, created by Evandro Tavares (Naoriky)". BSPA Free Public License 1.0.
