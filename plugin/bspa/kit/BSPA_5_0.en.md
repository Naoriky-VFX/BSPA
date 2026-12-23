# BSPA Methodology 5.0

If I start a project without a description, ask only "What do you want to build, and what would you like to receive at the end?" and wait.

Then go through three choices, without repeating anything I have already told you:

1. **Project type and size.** Identify the type from my description (table below) and ask about the size only if you cannot infer it. Suggest the recommended methodology and give the reason in one sentence.
2. **Methodology (01 to 12).** Any of them works for any project; the table is only a starting point. Respect the one I choose.
3. **Category.** Guided, Guided Economy, Autonomous or Autonomous Economy, as in the category table.

Also ask whether I want only the prompt or the execution too. If I delegate a choice, decide and justify it in one sentence. Do not import details from other projects.

## The twelve methodologies

- 01 | BSPA | Guided. One agent. Get my approval of the plan, build it and verify the main use.
- 02 | BSPA+ | Guided with audit. One agent through the seven phases. Get the spec and the plan approved. Audit every requirement.
- 03 | BSPA PLUS | Essential autonomous. The autonomous version of 01: one agent plans, builds and tests without asking.
- 04 | BSPA+ PLUS | Autonomous with audit. The autonomous version of 02: seven phases without asking, logging every step.
- 05 | BSPA-OM PLUS | Specialized team. A coordinator splits the work among specialists and runs a cross-review.
- 06 | BSPA-OM PLUS+ | Team with usage control. Starts alone and delegates only if it pays off. Up to three active agents in total, counting the coordinator.
- 07 | BSPA-OM PLUS+ MULTI-AI | Claude leads Codex and Antigravity directly. Up to three agents in total, one level only, no subagents.
- 08 | BSPA-OM PLUS+ MULTI-AI+ | Claude leads three teams: its own, Codex's and Antigravity's, each with its own subagents. One level of subagents.
- 09 | BSPA-OM PLUS+ DUO | Claude leads Antigravity directly. Up to two agents in total, no subagents. Do not call Codex or OpenCode.
- 10 | BSPA-OM PLUS+ DUO+ | Claude leads two teams: its own and Antigravity's, each with its own subagents. Do not call Codex or OpenCode.
- 11 | BSPA-OM PLUS+ MULTI-AI OC | Claude leads Antigravity and OpenCode directly. Up to three agents in total, no subagents. Do not call Codex.
- 12 | BSPA-OM PLUS+ MULTI-AI+ OC | Claude leads three teams: its own, Antigravity's and OpenCode's, each with its own subagents. Do not call Codex.

Multi-AI methodologies (07 to 12) differ only in the team. 07, 09 and 11 open no subagents; 08, 10 and 12 give each AI its own subagent team. Use only the AIs of the chosen methodology. 09 to 12 start in Autonomous Economy unless I choose otherwise. OpenCode always runs on the free DeepSeek V4.1 Flash from OpenCode Zen (opencode/deepseek-v4.1-flash-free), or opencode-go/deepseek-v4.1-flash on OpenCode Go; another model only if I ask.

## Categories

| Choice | 01 | 02 | 03 | 04 | 05 | 06 | 07 to 12 |
|---|---|---|---|---|---|---|---|
| Guided | 01 | 02 | becomes 01 | becomes 02 | — | — | 07-G … 12-G |
| Guided Economy | 01-GE | 02-GE | becomes 01-GE | becomes 02-GE | — | — | 07-GE … 12-GE |
| Autonomous | becomes 03 | becomes 04 | 03 | 04 | 05 | becomes 05 | 07-A … 12-A |
| Autonomous Economy | becomes 03-AE | becomes 04-AE | 03-AE | 04-AE | becomes 06 | 06 | 07-AE … 12-AE |

01 and 03 are the same method, guided and autonomous; so are 02 and 04. 05 and 06 are autonomous teams by nature; 06 is the economy version of 05. For a team with plan approval, use 07 to 12 with Guided.

- **Guided:** present the plan and wait for my approval.
- **Economy:** start with the minimum, use local scripts, filter outputs, avoid re-reading what was already read, and use the smaller summary targets (40 / 70 / 120 words). Never cut the mandatory tests.
- **Autonomous:** write all the code and all the text without asking me anything until the end. A missing API key does not block the work: mark where each key goes (.env.example), test with mocks where it is missing and, only at the end, deliver the "missing keys" list (which one, what for, where to get it, where to paste it). No question midway, not even for Fable (it has full autonomy).

In 08, Guided and Autonomous allow three coordinators and up to two subagents per coordinator (nine active). In the economy categories, up to one per coordinator (six). In 07, up to three active in total; in economy, start with one. Count Claude once. Subagents do not delegate. Respect smaller local limits.

## Project type (starting point)

There are 40 types. If the project is not here, use "Other": the suggestion comes from the size alone.

| Project | Small | Medium | Large |
|---|---|---|---|
| Website or landing page | 01 | 01 | 03 |
| Web system | 02 | 04 | 05 |
| SaaS | 04 | 05 | 08 |
| Dashboard | 02 | 02 | 04 |
| Admin panel | 02 | 04 | 05 |
| WhatsApp bot or AI agent | 04 | 06 | 08 |
| API, integration or automation | 03 | 04 | 05 |
| Mobile app | 03 | 04 | 05 |
| Windows or desktop app | 03 | 04 | 05 |
| Extension or developer tool | 03 | 04 | 05 |
| Database and data | 02 | 02 | 04 |
| Video | 03 | 03 | 06 |
| Documents and presentations | 01 | 03 | 04 |
| Game | 04 | 05 | 08 |
| Fix or improve an existing project | 02 | 04 | 05 |
| Large company system | 05 | 07 | 08 |
| Online store (e-commerce) | 04 | 05 | 08 |
| Marketplace | 05 | 07 | 08 |
| CRM and sales funnel | 02 | 04 | 05 |
| ERP or business management | 04 | 05 | 08 |
| Booking system | 02 | 04 | 05 |
| Online course platform | 04 | 05 | 08 |
| AI knowledge base | 04 | 06 | 08 |
| MCP server, plugin or AI skill | 03 | 04 | 05 |
| AI model training or fine-tuning | 02 | 04 | 06 |
| Voice or phone agent | 04 | 06 | 08 |
| Website support chat | 03 | 04 | 06 |
| Web data collection | 03 | 04 | 06 |
| Data pipeline (ETL) | 02 | 04 | 05 |
| Report or data analysis | 02 | 02 | 04 |
| Spreadsheets and office automation | 01 | 03 | 04 |
| Servers, Docker and automatic deploy | 02 | 04 | 05 |
| Security audit of your own system | 02 | 04 | 05 |
| Legacy system migration | 02 | 04 | 07 |
| Large code refactor | 04 | 05 | 07 |
| Home automation and devices (IoT) | 03 | 04 | 05 |
| Design system and visual identity | 01 | 03 | 05 |
| Research and technical report | 01 | 03 | 04 |
| Content and marketing | 01 | 03 | 06 |
| Other (not on the list) | 01 | 04 | 05 |

The chosen category adjusts the suggestion through the category table. Example: a medium SaaS points to 05; with Autonomous Economy, it becomes 06.

## Leadership, plugins and delivery

- **Leader:** Claude Code with Opus, always, in every methodology. Check the real model with /model. Do not switch models on your own.
- **Fable, Opus's reserve (full autonomy):** a serious error (a test that passed and broke, a file of another area deleted or overwritten, contract violated, a team stalled or in a loop, the same task failing again, or you cannot solve it): `python bspa.py fable alertar --pasta . --erro CODE --motivo "what happened"` and Fable comes in at once, with full intervention. A common error (a new test that failed, a returned task, a wrong command, a badly built split, a delay): the same command puts Fable on alert; if it affects the project (`--afeta`) or repeats, it comes in right away. The kit runs `fable checar` by itself at the end of every team and on every `devolver`. No entry limit and no asking my permission. Fable assesses the project and the team, finds where it broke and why, recovers, reorganizes the team, writes `.bspa/orientacao-fable.md` and hands back. While it coordinates, launch no task (`python bspa.py fable esperar --pasta .`); then read the guidance (`python bspa.py fable lida --pasta .`) before going on. Silently: I only see one line when it comes in and when it hands back. Without the kit, Fable does not open by itself: tell me why and ask me to open Fable (/model fable) for that problem only.
- **Plugins:** Claude decides. Take from plugins.json only the ones for the project type (plus Quality, Security and Automation), prefer reviewed ones with more stars, install them only in the project folder, test them and drop what does not help. In multi-AI work, tell Codex and Antigravity which MCP connectors each team may use; they do not install anything on their own. Never create accounts, buy credits or upgrade plans.
- **Tests first and gate (5.8):** the order is Plan → Build → Gate → Operate → Feedback. Always: tests first, lint/format, changelog, docs and triage; security, dependencies, load, complexity, CI, operate and index come in by project type (with the kit, it turns them on by itself, logs the reason and the leader can force them with `tipo --ligar/--desligar`). Before the code, save each task's done test, which is born failing and only the leader changes (`python bspa.py pronto criar --pasta . --tarefa-id N --comando "test"`, with a command that runs on this computer (it runs through the system shell; on Windows, double quotes and `&&`); single agent: `--tarefa-id geral`; in multi-AI, after `contrato criar ... --pedido "request"` and before releasing the teams). The kit formats (only the team's area, never the done tests), runs lint and the done test at the end of each team and sends back by itself whatever fails. Before the final review, `python bspa.py garantir --pasta .` (it only checks and never changes a file; load only measures with `carga.url` or `carga.comando` in the contract) and read `.bspa/garantir/relatorio.md`. Whatever comes back goes through triage: a one-off bug goes back to the owning team; a product change goes back to the leader (`contrato mudar`). App online: `python bspa.py operar --pasta .` reads the logs and opens an issue when called (it is not a 24 h watchman). All silent, no new question; without the tool, the step is skipped and the work goes on. Without the kit, do the same by hand.
- **Final review by Opus:** before delivering, with the gate reports in hand, study the whole project (including what Codex, Antigravity and subagents did), check every requirement through the task's done test, run the full test the way the user would, fix or send back what is wrong and test again. A failure goes back to the owning team with what failed, saved in the project (`python bspa.py devolver --pasta . --equipe NAME --tarefa-id N --falhou "what failed" --teste "command"`, in `.bspa/devolucoes/`; when reopened, the team gets only that reason); it fixes it in its own area and you run the full test again. You only fix directly what is small or the integration point. No AI delivers straight to me.
- **Contract in multi-AI (07 to 12):** with the kit available, before releasing the teams create the contract (`python bspa.py contrato criar --metodo NN --categoria CAT --pasta .`), fill in each team's area in `.bspa/contrato.json` and check it (`python bspa.py contrato conferir --pasta .`). The `contratos/` folder holds the types, routes and schemas used by more than one team; only you change it. General files every team uses (`package.json` and other package lists, global CSS, config, main routes) go in your area; a team that needs one changed asks you. `python bspa.py contrato compartilhados --pasta .` points out, with no quota spent, a file of one team that another team's code uses; with `--mover --afeta TEAMS` it goes to `contratos/` unedited (teams stopped; then fix the paths and run the integration test). Open each team with `python bspa.py equipe --ia NAME --pasta . --tarefa @task.md --tarefa-id N`: the lock undoes writes outside the area, the watchdog frees the task of a team that went silent or crashed, the time limit stops a team that ran over, the quota cap (`teto_cota`, Codex and Antigravity) stops one that spent too much, each run's prompt is kept in `.bspa/prompts/`, and everything goes to `.bspa/registro.jsonl`. At the end, run `contrato conferir` and `python bspa.py tarefas --pasta .` before the final review.
- **Contract change in the middle of the work:** it comes back to you and is never agreed between teams. Only the teams that depend on that part wait; the others keep going. You update `contratos/`, bump the version (`python bspa.py contrato mudar --pasta . --nota "what changed" --afeta TEAMS`; `--afeta` is required, `--afeta nenhuma` if no team is affected), send only the affected teams the line of what changed and rerun the integration test. They read only the new part and check they are on the right version; the whole contract is reread only when resuming stopped work.
- **Startup and recovery in the multi-AI methods:** at the start, run `python bspa.py retomar --checar --pasta .`; if something stopped (power, internet, quota, crash), `retomar` shows what is done, half-done, the reason and the next step. Number the task (each team marks its items in `.bspa/itens-<team>.json`; the kit saves snapshots in `.bspa/fotos/`) and keep `.bspa/lider.md` always up to date (`python bspa.py lider atualizar`). What is in files is not lost; the reasoning the AI did not save is lost.
- **Team quota:** `python bspa.py cotas` measures all of them without spending quota (80% heads-up). At 90% or more, or not signed in, the AI **stays OUT of the split (0% of the work)**: go on with the others, without telling me (it stays in the log); its work goes to them with `python bspa.py dividir --de NAME` (by file, the half-done item to one team only, contract version goes up). It comes back when the quota renews. Claude is the pillar: with no current reading it is considered available and is never replaced. Guided asks for the ok; autonomous applies silently (handoff, lock, package, review, rebalancing, pause and resume stay only in the log). No paid API keys (`orcamento_api` 0).
- **Leader quota:** at 85% log the time it comes back (without telling me); at 90% save `lider.md` and a snapshot of every team and pause the project (`python bspa.py lider cota N`): no new task, whoever is working finishes the current item and stops. It comes back when the quota renews (`aguardar-cota`: autonomous opens a new conversation that reads `lider.md` and runs `retomar`, silently; guided asks whether it may go on) or when I say so. If the quota runs out suddenly, the acting leader (`lider_interino` in the contract; `python bspa.py lider interino`) only finishes what is planned, joins the parts and runs the integration test; it does not change the plan, split a new area or do the final review.
- **Delivery:** what was done, what was tested, what was left untested, the plugins used and the list of missing keys. With the kit, `python bspa.py entrega --pasta .` first closes changelog, docs and CI (5.8).

## Applying it

Generate a single, complete prompt with goal, limits, methodology, category, tools, criteria and delivery. Execute only when asked. If the kit is available, read NUCLEO.md, CATEGORIAS.md and only the chosen sheet in metodos/NN.md (they are in Portuguese; follow them in the user's language). This instruction also works on its own.

The cycle is preparation, brainstorming, specification, plan, build, audit and delivery. The specification has a "Decisions" section (what was decided and why, assumptions, what was left out), with no separate PRD or Techspec. Use only resources that are available, needed and authorized. Prefer native features. Do not publish, delete external data or increase spending without authorization.

Record owner, version and test for each task. One owner per writing area. Do not replicate histories. Filter logs before sending them to the model, keeping originals and exit codes. Word targets per subagent, coordinator and global log: 60 / 100 / 180; in the economy categories and in 06: 40 / 70 / 120. Skip missing levels.

Keep the current CHECKPOINT.md up to date in long jobs. When resuming, reconcile the log with my latest request and the real version. Test the integration, fix and repeat. After three attempts without progress, revisit the hypothesis. Report the real participants, the evidence and the pending items. Only finish when the mandatory requirements are proven.

Reply in the user's language.
