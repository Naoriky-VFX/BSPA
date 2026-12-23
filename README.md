<p align="center">
  <img src="assets/bspa-hero.en.png" alt="BSPA Methodology: Claude Code with Opus leads the Claude, Codex, Antigravity and OpenCode teams, each with its own helpers, and runs the final review" width="100%" />
</p>

<h1 align="center">BSPA Methodology</h1>

<p align="center"><b>English</b> · <a href="README.pt-BR.md">Português</a></p>

> **Easiest way:** copy this repository's link (https://github.com/Naoriky-VFX/BSPA), paste it into your Claude Code and ask: "install this plugin for me". Then open a new conversation and type `/bspa:bspa`. The first time, BSPA checks your computer and sets everything up with you.

<p align="center"><a href="https://naoriky-vfx.github.io/BSPA/demo/neonflix/"><img alt="Open the live demo" src="https://img.shields.io/badge/%E2%96%B6%20Live%20demo-Neonflix%2C%20built%20by%203%20AIs-FF2BD6?style=for-the-badge" /></a></p>

<p align="center">
  A methodology for building software with AI agents: from a simple website to a large system, with AIs from different companies working together, each with its own team.
</p>

<p align="center">
  <img alt="version" src="https://img.shields.io/badge/version-5.8-29D7FF?style=flat-square" />
  <img alt="methodologies" src="https://img.shields.io/badge/methodologies-12-5FD3B0?style=flat-square" />
  <img alt="AIs" src="https://img.shields.io/badge/AIs-Claude%20%C2%B7%20Codex%20%C2%B7%20Antigravity%20%C2%B7%20OpenCode-A98BFF?style=flat-square" />
  <img alt="real tests" src="https://img.shields.io/badge/real%20tests-passed-5FD3B0?style=flat-square" />
  <img alt="Python" src="https://img.shields.io/badge/Python-3.9%2B-3776AB?style=flat-square&logo=python&logoColor=white" />
  <img alt="license" src="https://img.shields.io/badge/license-free%20forever-F2A65A?style=flat-square" />
</p>

<p align="center">
  <b><a href="#what-it-is">What it is</a> · <a href="#tested-for-real">Tested for real</a> · <a href="https://naoriky-vfx.github.io/BSPA/demo/neonflix/">▶ Live demo</a> · <a href="#the-twelve-methodologies">Methodologies</a> · <a href="#step-by-step-tutorial">Tutorial</a> · <a href="docs/BSPA_Methodology.en.pdf">PDF</a> · <a href="#license">License</a></b>
</p>

---

## What it is

BSPA organizes how AI agents work on a software project. It defines **who does what, when the agent stops to ask, how much it may spend, and how to prove the work is done**.

There are **twelve methodologies**, from a single agent up to three different AIs each coordinating its own team. Multi-AI comes in three teams: Claude + Codex + Antigravity, Claude + Antigravity, and Claude + Antigravity + OpenCode. Each one runs in **four categories**: guided or autonomous, standard or economy.

Three rules apply to all of them:

- **The leader is always Claude Code with Opus.** It splits the work, picks the plugins and merges the result.
- **No AI delivers straight to you.** Before delivery, Opus reviews the whole project, runs the full test and fixes what is wrong.
- **In autonomous mode, a missing API key never blocks the work.** The agent writes all the code, tests with mocks and only at the end hands you the list of missing keys.

New here? Read the **[step-by-step guide](docs/GUIDE.md)**.

## Four AIs working together

BSPA makes **AIs from different companies** work on the same project, each with its own team of helpers (subagents), without stepping on each other.

<table>
  <tr>
    <th width="25%">Claude Code · Opus</th>
    <th width="25%">Codex</th>
    <th width="25%">Antigravity</th>
    <th width="25%">OpenCode</th>
  </tr>
  <tr>
    <td valign="top"><b>Leads everything.</b> Splits the project, picks the plugins for every team, coordinates its own team and runs the final review before anything ships.</td>
    <td valign="top"><b>Team in 07 and 08.</b> Gets well-defined tasks and its own writing area, calls its own helpers and returns tested work.</td>
    <td valign="top"><b>Team in 07 to 12.</b> Well-defined tasks, its own area, its own helpers and tests for its part.</td>
    <td valign="top"><b>Team in 11 and 12.</b> Runs the free DeepSeek V4.1 Flash, as coordinator and as helper, at no cost.</td>
  </tr>
</table>

Each AI works in its own window that shows, live, what it is doing, the helpers it called and the code changing (new lines in green, removed lines in red). Before a big project, `bspa.py conectar --provar --subagentes` confirms that every AI is ready and knows how to call a helper. See [how multi-AI works](#how-multi-ai-works).

## Tested for real

BSPA was tested with the real AIs, on real projects, and **passed every test**. Below is the step-by-step, with a screenshot of each stage.

| Test | Methodology | AIs | Result |
|---|---|---|---|
| Neonflix Showcase v1 | 08 · Autonomous Economy | Claude + Codex + Antigravity | ✅ full site delivered by the three teams |
| Readiness with helpers | 08 | Claude + Codex + Antigravity | ✅ all three called a helper and got its answer |
| Readiness with helpers | 12 | Claude + Antigravity + OpenCode | ✅ all three called a helper and got its answer |
| Neonflix Showcase v2 | 12 · Autonomous Economy | Claude + Antigravity + OpenCode | ✅ each team with 1 helper, everything fit on the first try, 0 errors |
| Neonflix v3: real data and quota running out mid-task | 08 · Autonomous Economy | Claude + Codex + Antigravity | ✅ Antigravity took over only what Codex had left, nothing was lost |
| Neonflix v3.1: fixes requested by the owner | 08 · Autonomous Economy | Claude + Codex + Antigravity | ✅ all 4 fixes made by the teams in ~8 min |

📄 **[Full test report](docs/TEST-REPORT.md)**: the log of each test, before and after, the three Neonflix versions and a comparison with what already exists.

> The screenshots show the real windows, so the text inside them is in Portuguese.

### Start · You write the request and the plugin suggests the methodology

You type `/bspa:bspa` and describe what you want to build, in your own words. The leader (Claude Code with Opus) reads the request, checks each AI's quota and answers with the **ideal methodology** for that project, the reason and a spend estimate. Below come the other eleven methodologies, each with its spend dot (🟢 low, 🟡 medium, 🔴 high) and one sentence on what it does, and an explanation of each mode. To go on, just answer `ok` or the number of another methodology.

The screen below is the plugin's real answer to the request "a dashboard for an AI bot".

<p align="center"><img src="docs/testes/17-plugin-metodologias.png" alt="VS Code with Claude Code on Opus showing the ideal methodology for the project, the other eleven in three groups and the modes explained" width="100%" /></p>

### Step 1 · Readiness: each AI calls its helper

`conectar --provar --subagentes` opens one window per AI. Each one calls 1 helper with its own tool (Codex `spawn_agent`, Antigravity `invoke_subagent`, OpenCode `subagent`, Claude `Agent`), waits for the answer and returns **BSPA-SUB-OK**. Codex in 0.2 min, Antigravity in 0.4 min.

<p align="center"><img src="docs/testes/1-prontidao-codex-antigravity.png" alt="Codex and Antigravity windows: each one called its helper and finished with BSPA-SUB-OK and exit code 0" width="100%" /></p>

The same test on 12, with OpenCode running the free DeepSeek V4.1 Flash: it calls the helper, gets the answer and finishes in 0.1 min.

<p align="center"><img src="docs/testes/2-prontidao-opencode-antigravity.png" alt="OpenCode and Antigravity windows: both called a helper and answered BSPA-SUB-OK" width="100%" /></p>

### Step 2 · The leader splits the work

Claude writes a **contract** ([contract](demo/neonflix/CONTRATO.en.md)) stating which files belong to each team, and sends each team a well-defined task ([OpenCode task](demo/neonflix/tarefas/tarefa-opencode.en.md), [Antigravity task](demo/neonflix/tarefas/tarefa-antigravity.en.md)). Each window shows the task it received and the model in use.

The leader is Claude Code with Opus, inside VS Code. This screen is from the test run through the plugin (a recipes site, methodology 08): tasks 1 and 2 are already reserved by Codex and Antigravity and, while the teams work, the leader writes the site test and the README.

<p align="center"><img src="docs/testes/16-claude-lider-equipes.png" alt="VS Code with Claude Code on Opus: task 1 reserved by Codex, task 2 by Antigravity, and the leader writing the test and the README while following the teams" width="100%" /></p>

<p align="center"><img src="docs/testes/3-equipes-recebem-a-tarefa.png" alt="OpenCode and Antigravity team windows receiving their methodology 12 task, Autonomous Economy category" width="100%" /></p>

**Since 5.8:** `contrato criar --pedido` also reads the project type and, before releasing the teams, the leader saves the done test of each task (`pronto criar`). The team gets the test at the start of its task and cannot touch it.

### Step 3 · The teams work at the same time, with helpers

Each coordinator sends its helper to do one part. Here OpenCode calls its helper to improve the titles data while it works on the catalog itself. The code shows up in the window as it is written.

<p align="center"><img src="docs/testes/4-opencode-chama-ajudante.png" alt="OpenCode window showing the new code in green and the line: called helper to improve dados.js" width="60%" /></p>

<p align="center"><img src="docs/testes/5-equipes-escrevendo-codigo.png" alt="OpenCode and Antigravity writing code in parallel, each in its own files" width="100%" /></p>

**Since 5.8:** at the end of each team, the kit checks the test, formats, runs lint only on that team's area and runs the done test. If it fails, the task goes back to the same team.

### Step 4 · Delivery and review

Each team tests its part, writes what it did in the [delivery report](demo/neonflix/ENTREGAS.en.md) and finishes with **exit code 0** and **"helpers called: 1"**. Then Claude merges everything and tests the whole page: 40 cards with drawn covers, Top 10, search, My List and the title window, **0 errors** on desktop and mobile.

<p align="center"><img src="docs/testes/6-equipes-entregam.png" alt="OpenCode and Antigravity finish with exit code 0 and helpers called: 1" width="100%" /></p>

**Since 5.8:** before the final review, `garantir` runs the gate by script (lint, done tests and the steps the type turned on). After the review, `entrega` closes with the changelog, docs and CI (if on).

### Economy

Economy mode uses local scripts for the grunt work (reading, testing, checking), and the AI keeps the work that needs reasoning. In the Neonflix v1 test, with three AIs working, Claude used about **3% of its 5-hour window** and Codex about **2%**. On 12, OpenCode worked with the free DeepSeek: **zero cost**.

<p align="center"><img src="docs/testes/7-gasto-medido.en.png" alt="Illustration with the measured numbers: Claude 3% and Codex 2% of the 5-hour window; Antigravity not measured; OpenCode with a free model, zero cost" width="70%" /></p>

## Contract, lock and emergency recovery

Ideas that came from the community (comments on dev.to) and from a power cut in the middle of the tests. Everything lives in the project's `.bspa/` folder and was tested with the real AIs ([report](docs/TEST-REPORT.md)).

- **Contract in a file.** `contrato criar --metodo 08 --categoria AE` records which folders and files belong to each team. Types and schemas shared by more than one team live in `contratos/`, which only the leader changes. `contrato mudar` raises the version and tells the affected teams.
- **Write lock.** If a team edits a file outside its area, the kit undoes it right away and logs "blocked".
- **Log.** `.bspa/registro.jsonl` only gets new lines: who reserved a task, signs of life, blocked, done, released and the reason.
- **Protected done test (5.8).** Only the leader creates or changes a done test (`pronto atualizar --nota`). If a team touches the test file, the lock undoes it. If the change got past the lock, the kit restores the test and logs `pronto_violado`, which `fable checar` reads as a violated contract; with two teams running, it restores and logs the serious error without claiming which of the two it was. The definition (`.bspa/testes-pronto/<id>.json`) is protected too. A test only changes with `pronto atualizar`: a hand edit is undone (the kit keeps the edit aside and puts the original back, blaming no one when no team was running). `pronto criar` and `pronto atualizar` check before running that the command runs on this computer (program, the `python -m` module, `npx` already installed, a real npm script) and refuse what does not (use one that runs here, such as `python -m unittest`). The kit never decides from the output message: a test failure is always a failure. A program from inside the project that vanished goes back to the team. Without `--arquivo` (the test file), the kit works it out from the command, protects the test files that already exist (by test name or test folder) and warns when it protected none. The command always runs through the system shell (cmd on Windows, sh elsewhere), which finds the program as usual (including `.venv\Scripts\python` and `node_modules\.bin\jest`). On Windows `criar` refuses, with a hint: `VAR=value command` (use `set VAR=value&& command`), single quotes (use double quotes), `;` (use `&&`) and a program with `/` in its path without quotes (use `\`). It also refuses, with a hint: a line break in the command (use `&&` or repeat `--comando`); a command longer than 8,000 characters; a `%VAR%` that does not exist; a `.bat`/`.cmd` without `.\` when cmd does not search the current folder (use `.\run.bat`; with `call X`, it checks X); `start`; subcommands that install or download (`install`, `i`, `ci`, `add`, `exec`, `x`, `dlx`, `init`, `create` in npm, yarn and pnpm: install first, the test only runs); a task id the kit would have to change or longer than 60 letters. The Python hint uses the name of the Python running the kit. It also refuses `--workspace`/`--filter` (use `cd FOLDER && npm test`); `npm test -- …` is fine (what comes after `--` belongs to the script). A program from the WindowsApps folder (Store Python) is refused only if its `--version` does not work. The refusal says "the test command does not run on this computer (…)" or, when the program is really missing, "the test program does not exist on this computer (…)". The `npm test` script and the `--config` file are saved with the test (for the config, the kit keeps a copy), and the kit's format and lint never touch these files. If they change in the task team's area, the test fails and goes back to that team. If they change during a team's round, outside its area, the kit puts the original back at the end of the round (an unreadable or deleted `package.json` comes back whole, as it was at the start of the round), logs `pronto_fixo_voltou` without calling Fable and runs the test with the original: it only sends the task back if the code fails. The task is "waiting for the leader" in two cases: the script or config changed with no round in between (the leader sees the before and after; if it was the leader, run `pronto atualizar`, which shows what changed, including the config lines; if not, put the file back) or the test program no longer exists on this computer (install it or change the command with `pronto atualizar`). In both cases the task does not count as done, does not go back to the team, does not call Fable, and `garantir` exits 1. A task only counts as done with the done test's result. Files that change outside the area while the kit runs a test: a new report belongs to the kit; the rest becomes a doubt for the leader to check (it shows in `tarefas` and `garantir`), not undone and no Fable.
- **Return with triage (5.8).** `devolver` goes through triage before saving. A bug goes back to the team; only what the triage sees, with confidence, as a product change goes to the leader; below the threshold it stays a bug and says why (if it is a change, `devolver --tipo mudanca`). `--tipo bug` or `--tipo mudanca` is the leader's decision and always wins.
- **Recovery.** `retomar` says why the work stopped (power, internet, quota or crash) and what each team has done, left half done or not started. Whatever is saved to a file is never lost.
- **Quota for every AI.** `cotas` reads the quota of Claude, Codex and Antigravity without spending anything (the free OpenCode is estimated from today's usage). Alert at 80%; at 90% or more, the AI stays out of the split (0% of the work) and the project goes on with the others (5.7.3).
- **Replacement.** When a team reaches 90%, the order is: switch model where the quota is separate (OpenCode, Antigravity groups); hand over to another AI; split by file among the teams that remain; or pause. Only what is left changes hands.
- **Leader quota.** At 85% Claude logs it (since 5.7.6, with no notice to the person); at 90% it saves everything to `.bspa/lider.md` and pauses. `aguardar-cota` waits for the quota to come back; in autonomous mode it reopens Claude in a new conversation and carries on. Meanwhile an **interim leader** (Codex by default) only finishes what was already planned, without changing the plan or running the final review.

### New in 5.2: more community suggestions

Second round of dev.to comments. These were tested on the computer with the AI simulator and with real data (the Neonflix project and the real quota readings), without spending quota. The test with the real AIs comes next.

- **Affected teams are required.** `contrato mudar` only runs with `--afeta` naming the teams hit by the change; a change that hits nobody has to say so on purpose (`--afeta nenhuma`).
- **General files belong to the leader.** `package.json`, the global CSS and config files go in the leader's area. `contrato compartilhados` reads the imports, with no quota, and points out a file of one team that another team's code imports; `--mover` moves it to `contratos/` byte for byte, never overwrites what is already there, commits the move alone in a clean git repo (5.2.1) and lists who needs the new path.
- **Return with the reason saved.** When the final review fails a team's work, `devolver` saves what failed in `.bspa/devolucoes/`. The reopened team gets only that reason, without rereading the whole review.
- **Quota cap per team.** `teto_cota` stops a team that spent more quota points than allowed in one run (Codex and Antigravity, which report their quota).
- **Each run's prompt.** The exact text each team received is kept in `.bspa/prompts/`, next to the AI, model and version in the log.
- **5.2.2 fixes** (from a code audit, tested on the computer with no quota spent): the write lock also undoes what a team changes by terminal command in another team's area; the log and the contract stay safe with several teams writing at the same time; a big Antigravity task goes through a file, so it no longer hits the Windows command-line limit; the Codex from the VS Code extension is found on Mac and Linux too; `aguardar-cota` opens a terminal on Mac and Linux too (these last two tested by simulating Mac and Linux).
- **5.2.3 finishing touches** (from a second pass of the same audit; tested only on the computer, with no real AI and no quota spent): the team windows and the helper check open on Mac and Linux too (on Windows, same as before); `itens-<team>.json`, `pausa.json` and `cotas.json` are written to a copy swapped in at the end, and `cotas.json` under a lock, so two teams do not erase each other's part; the file lock is sturdier; the big-task file of Antigravity is never left behind in the folder; and a new optional contract field, `permissoes_retomada`, **off by default**, lets the Claude reopened by `aguardar-cota` accept edits on its own (only `--permission-mode acceptEdits`, never the mode that skips every permission).
- **Clearer menu (5.2.3).** The quota line became two: "Installed AIs" and "Your quotas now (how much of your plan is already used)", because the number looked like the project's spend. The ideal methodology got an "AIs that will work" line.

```bash
python bspa.py contrato criar --metodo 08 --categoria AE --pasta .   # the teams' contract
python bspa.py retomar --pasta .                                     # what stopped, why, and the next step
python bspa.py cotas --pasta .                                       # quota of each AI
python bspa.py substituir --equipe codex --pasta .                   # who takes over when the quota runs out
```

### New in 5.8: five phases, tests first and a gate before the review

The owner's decisions (23/12). BSPA now always follows the same order: **Plan → Build → Assure → Operate → Feedback**.

- **Plan.** The kit reads the request and works out the project type. The spec gets a "Decisions" section and the contract is created. Then comes the **done test** of each task, saved before the code. It starts red and the teams cannot touch it.
- **Build.** The teams work under the lock. At the end of each team, the kit runs on its own: checks the test, formats, runs lint only on that team's area and runs the done test. If it fails, the task goes back to the same team. Opus is the one who relaunches it.
- **Assure.** Before Opus's final review, `garantir` runs by script: overall lint, done tests and, if the type turned them on, complexity, dependencies, security and load (last). Opus reviews with those reports. Then `entrega` writes the changelog, the docs and the CI.
- **Operate.** If the type turned it on, `operar` reads the app's logs, groups the errors, opens an issue and runs the triage. It runs when called or scheduled.
- **Feedback.** Everything that comes back goes through triage (a return from Opus, a `garantir` failure, a Fable finding, an `operar` issue). A one-off bug goes back to the owning team. A product change becomes a contract change with the leader (`contrato mudar`).

**Always on**, in every methodology and category: tests first, lint and format, automatic changelog, docs on delivery and automatic triage.

**Turned on by the project type:**

| Step | When it turns on | What it does |
|---|---|---|
| Security | login, payment or customer data | looks for secrets in the code (the value never shows) and builds the OWASP Top 10 checklist; suggests two plugins: Security Guidance and Claude Security plugin |
| Dependencies | many libraries (15 or more) | `npm audit` and `pip-audit`, if present, and local checks (a name close to another package, an unpinned version) |
| Load | a site, API or bot that stays online | a light load test, on a local address only and only with `carga.url` or `carga.comando` in the contract (the kit never starts the app on its own) |
| Complexity | big code (3000 lines or 40 files) | measures each function: above 15 it warns, above 30 it sends back |
| GitHub CI | a repository on GitHub | writes `.github/workflows/bspa-testes.yml` |
| Operate | an online app with production signs | reads the logs, groups the errors and opens an issue; suggests the sentry plugin |
| Project index | a big project or one with lots of docs | writes `.bspa/indice.md` and puts the area's slice at the start of each team's task; suggests the serena plugin |

- **How the kit decides the type.** It reads twice: from the request (`contrato criar --pedido` or `tipo --pedido`) and from the files (in `garantir`; with no `.bspa/tipo.json`, `ci`, `entrega` and `operar` also detect it on the spot). Each step only turns on with points from several signals: a README that only mentions "login" does not turn security on. The reason for each step goes to `.bspa/tipo.json` and the log. The leader can force it with `tipo --ligar` and `tipo --desligar`. The second reading may turn off a load test that only the request turned on, when there is no server (turn it back on: `tipo --ligar carga`); a leader's decision is never undone.
- **Checking changes nothing.** `garantir` and `lint --sem-formatar` only check. Formatting only happens at the end of a team, in its area, or when the leader runs `lint` without `--sem-formatar`; never on the done tests or their `--config` files. Running `garantir` again does not return the same task again until the team runs. A kit error in a `garantir` step exits 1 and does not move on to delivery. `garantir --so` saves a partial report, and `entrega` shows the last full `garantir`.
- **Delivery.** If the project has no README, `entrega` creates a minimal one. Every 5.8 command takes `--pasta` and `--en`.
- **No cost and no noise.** Everything runs by script, with no AI and no quota, silently: it only goes to the log. No new question; guided mode (G/GE) asks only what it already asked.
- **No tool, it goes on.** Without ruff, eslint, pip-audit or gh installed, the step is "skipped", with the reason, and the work goes on. The kit never installs anything. An old contract still works.

```bash
python bspa.py contrato criar --metodo 08 --categoria AE --pedido "store with login and payment" --pasta .  # contract + type
python bspa.py tipo --ver --pasta . --en                     # steps turned on and the reason for each
python bspa.py pronto criar --tarefa-id 1 --comando "python -m unittest tests.test_cart" --arquivo tests/test_cart.py --descricao "the cart adds up the total" --pasta .
python bspa.py garantir --pasta . --en                       # gate before Opus's final review
python bspa.py entrega --pasta . --en                        # changelog, docs and CI; then the spend
python bspa.py operar --logs logs/ --pasta . --en            # app logs, issue and triage
```

**Left out on purpose:** Elasticsearch, Kibana and Logstash (`operar` reads the logs by script); mandatory mutation testing (on a critical project, the leader can add it as an extra command of a done test); separate PRD and Techspec documents (instead, the "Decisions" section inside the spec).

**Honest limits:** `operar` is not a 24/7 watchdog, and BSPA does not deploy; the load test runs on a local address only and only measures what the contract points to; OWASP by script is a hint, not proof: Opus's review answers the checklist; a new non-code file that a team creates in an unowned place right while the kit runs a test is accepted as the kit's (it stays listed), and other writing outside the area at that time becomes a doubt for the leader, not undone. A process the test leaves running after passing is not stopped (only on timeout is the process tree stopped); the script or `--config` only stays changed if it changed with no round in between; when it puts the script back, the kit rewrites `package.json` as JSON, so the formatting may change a little; working out the test files does not cover a folder (`pytest tests`) or an npm script: in those cases use `--arquivo`; the test environment must be the same as at `criar`; what a program calls inside is not checked.

Tested only on the computer (`python fontes/testar_580.py` and five more module suites, 529 checks, all passed), with the simulator and a fake Claude: no AI, no quota and no network. The 16 older suites still pass: 22 suites, 1,134 checks in all.

### New in 5.7.7: the kit itself calls Fable at once, and Claude's quota outside the terminal

The owner's decisions (23/12) on the seventh audit.

- **The kit calls Fable by itself.** At the end of every team and on every `devolver`, it runs `fable checar`. If it finds a serious error in the log, Fable comes in at once, without depending on Opus. The serious errors the kit sees by itself are:
  - contract violated;
  - a file of another area;
  - the same task returned again;
  - a stalled team.

  All silently: only Fable's two lines show.
- **Claude's quota: run in the terminal (CLI).** The day-to-day reading comes from the statusline, which runs in the terminal.
  - In the VS Code extension it may not run. Then the kit only logs this in the internal history, with no notice and no question, and Claude stays "considered available".
  - Outside the statusline, the only local, free reading is the limit Claude Code itself writes in the conversation when the account hits the cap. It only says "at the limit until this time", and it now counts as a real reading.
  - No new key, and no credential is read.

Tested only on the computer (`python fontes/testar_577.py`, 17 checks, all passed), with a fake Claude: Fable was never actually opened.

### New in 5.7.6: Fable with full autonomy, a silent orchestra and the meter always on

The owner's decisions (23/12) on the sixth audit.

- **Fable has full autonomy**, in every mode: no entry limit and no permission asked. The trigger is the kind of error (`fable alertar --erro CODE`):
  - **serious error:** Fable comes in at once, with full intervention (project, team, agents and subagents). Serious errors are: a test that passed and broke, a file of another area deleted or overwritten, contract violated, a team stalled or in a loop, the same task failing again, or Opus cannot solve it;
  - **common error:** Fable goes on alert, following Opus. If the error affects the project (`--afeta`) or repeats, it comes in right away, fixes it, sets the coordination right and hands back.

  `fable checar` finds in the log the serious errors the kit can see and calls Fable by itself. Fable always follows the same order: assesses the project and the team, finds where it broke and why, recovers, reorganizes the team and hands coordination back to Opus with guidance.
- **The internal orchestra works silently.** The person gets no notice of: Fable coming in and out, the cascade handoff, the level lock, the handoff package, Claude's review of a hard item, the meter coming back on, rebalancing, pause and automatic resume. No Windows notification and no office notice: it all stays only in the log (`.bspa/`). `retomar` and `entrega` show the internal history to whoever opens them.
- **The only thing shown** is one line in the conversation when Fable comes in and when it hands back:
  - "⚙ Fable came in — fixing the project."
  - "⚙ Fable handed coordination back to Opus."
- **Claude's quota meter is always on.** `preparar` turns it on by default. If it drops or gets old, the kit turns it back on by itself, silently, and never replaces another program's statusline.
- **Fixes from the sixth audit:**
  - an inherited item with the same name as one of the AI's own items is not lost (the task number counts, not the text);
  - in guided mode, the level lock opening is also logged when the person applies;
  - the handoff package shows the real reason the AI left;
  - in autonomous mode, the team's return watcher asks nothing: it relaunches the task (including one received in a handoff) or only logs.
- **Guided mode (G/GE) stays the same:** it proposes what it already proposed and asks "May I go on?" when the quota is back. The questions at the start did not change either.

Tested only on the computer (`python fontes/testar_576.py`, 32 checks; `python fontes/testar_fable.py`, 66 checks; all passed). No AI was used and Fable was never actually opened.

### New in 5.7.5: cascade work handoff, coordinated by Opus

The owner's decision (22/12) on the fifth audit.

- **When an AI's quota really runs out** (a real reading at the max, or the task stopped on quota), Opus hands its part to ONE AI: the one with the most effective free quota among the methodology's others, by the limit that runs out first. Claude only gets it if no other AI has quota, because it has to stay free to lead.
- **The level lock still holds day to day.** It opens by itself only when the quota really runs out; then even the basic AI (OpenCode) can receive. This is logged. *(Changed in 5.7.6: silently, with no notice to the person.)*
- **Cascade:** if the AI that received also runs out, its work (its own and the inherited) goes to the next AI with the most quota, down to the last one. If not even Claude has quota, the pause with automatic resume applies.
- **Handoff package** (`.bspa/passagens/`), built by script from `.bspa/`:
  - what is done, with files and commits;
  - what is left, item by item;
  - the decisions;
  - the new area;
  - the next steps;
  - the A → B → C chain.

  The contract is updated, and the receiving AI's task already carries the package: it only starts after it. `retomar` shows the handoffs.
- **Quality:** a hard item that lands on a basic AI gets a Claude review at the end (in the plan). *(Changed in 5.7.6: no warning, only in the log.)*
- **The modes stay as they are:** in autonomous mode (A/AE) the kit applies *(since 5.7.6, silently: only in the log)*. In guided mode (G/GE), chosen by the person, it shows the proposal and waits for the ok.
- Texts that still came out only in Portuguese with `--en` are translated.

Tested only on the computer (`python fontes/testar_575.py`, 26 behavior checks, all passed), with 4 AIs running out one by one in the simulator; no AI was used.

### New in 5.7.4: the limit that runs out first counts

Fixes from the fourth audit (23/12).

- **The split uses the limit that runs out first.** Each AI's free quota is the SMALLER of the 5-hour window and the week. An AI with little room in the week gets the smaller parts, and the text says so with the number ("little room in the week (19% free in the week)"). The week factor only counts if it was measured; without a measurement, the minimum rule and a safety margin apply.
- **Free OpenCode respects the daily free-limit estimate.** What it cannot take goes to Claude, which leads and does with its own team what the others cannot take now.
- **`substituir` hands the leaving AI's part to the methodology's OTHER AIs**, by effective free quota (the same rule). Claude only gets it last, if no other AI has room; the pause only comes if Claude has no quota either.
- Texts translated (the weight shows as "weight medium" in English), NUCLEO pt/en updated and both PDFs (pt and en) regenerated with the current rules.

Tested only on the computer (`python fontes/testar_574.py`, 16 behavior checks, all passed), with sample quotas (today's real ones copied as numbers) and the teams in the simulator; no AI was used.

### New in 5.7.3: the same rule everywhere

Fixes from the third audit (23/12).

- **The pillar holds everywhere.** In `cotas`, `risco`, the session hook, the alerts and the presentation, Claude with no reading or an old reading shows as "no current reading (considered available)". It never goes on the 80% list and the kit never says to replace Claude. With a high real reading, the kit reminds you of the leader's pause.
- **A used-up AI = "stays OUT of the split (0% of the work)".** This holds in `cotas`, the alert, the hook and when launching the team. Its work goes to the others with `dividir`. The project goes on.
- **`retomar` after the acting leader** shows the team's task details and the acting leader's, each with its next step.
- **Free OpenCode with a ceiling:** if it would get too big a share, its share is limited by the free-limit estimate, with a warning; the rest goes to whoever has quota.
- The old meter (5.7.1) updates itself; the presentation counts AIs not signed in; in rebalancing, another AI with no reading gets no work blindly; the "Renews" line does not use an ignored reading.

Tested only on the computer (`python fontes/testar_573.py`, 21 behavior checks, all passed), with sample quotas, a fake office, the real hook and the teams in the simulator; no AI was used.

### New in 5.7.2: Claude is the pillar, the other AIs split by quota

Fixes from the second audit (23/12), with the owner's rule about Claude.

- **Claude is the pillar.** Whoever runs the plugin has Claude quota. With no reading, the kit shows "Claude: no reading, considered available" and that never makes the risk or the methodology worse (no 🟡 for a missing reading). A real reading is used normally, and the leader's 85/90% pause acts only on a real reading.
- **The quota focus is the other AIs.** The kit sees which one is low and which is used up. One that is used up (90% or more) or not signed in **stays out of the split**: 0% of the work, with a clear warning, and the project goes on with the others. If the chosen methodology depended on it, `risco` suggests the nearest one without it (e.g. Codex at 100% for the week → 08 becomes 09).
- **Two Claude accounts are never mixed.** The meter saves per account (`~/.bspa/claude-uso-<account>.json`) and says which account each reading is from; the office only uses this instance's account. Using two instances? Run `preparar --ligar-medidor` in both. If the account is unknown, the value is not used.
- **5-hour window and week always together**, for each AI, with the renewal time (Claude, Codex and Antigravity).
- **The acting leader has its own items file** (`.bspa/itens-interino.json`): it no longer erases the items of the same AI's team.
- **Codex with network** inside its area (installs and tests that download packages); `"codex_rede": false` in the contract turns it off.
- **OpenCode learns the free limit** from the real error (saved in `~/.bspa/opencode-limite.json`); the unit (requests per day) and the daily renewal show in `risco`.
- `risco` shows only the methodology's AIs; an area file not created yet is a heads-up, not a problem; `preparar --silencioso` does not repeat the same warning; the session hook has more time and understands estimated and old readings.

Tested only on the computer (`python fontes/testar_572.py`, 35 behavior checks, all passed), with sample quotas, a fake Codex, a fake office and the teams in the simulator; no AI was used.

### New in 5.7.1: real quota, never an old number

Fixes from the 22/12 audit, aimed at the real test of methodology 12 (Claude + Antigravity + OpenCode).

- **Quota read on the spot, with the reading time.** Codex is read live through Codex itself (`codex app-server`, no quota spent), with the week and the 5-hour window apart. `cotas` shows when each number was read; a reading older than 30 min shows as **OLD** and is handled with care.
- **An unknown Claude quota is not 0%.** *(Changed in 5.7.2: Claude with no reading is now "considered available" and does not raise the risk; see above.)* With no reliable reading, the kit never pauses blindly. To read Claude's quota: `python bspa.py preparar --ligar-medidor` turns on a meter in Claude Code's statusline (only if you have no other one; it makes a copy first). In the VS Code extension the statusline may not run: then the quota stays "unknown".
- **A half-done task does not become "done".** A team that quits leaving items not started stays INCOMPLETE, and `retomar` says to relaunch only what is left or split it.
- **Only the methodology's AIs.** The contract starts with their areas only; `dividir` and `substituir` never send work outside them; the default acting leader comes from them (Antigravity from 09 to 12; OpenCode can be the acting leader too).
- **`substituir` acts only with a reason:** quota at 90% (for OpenCode, by the estimate) or a task stopped on quota. A done task with nothing pending: it does nothing.
- **A more honest split by quota:** the reason shows the number ("15% free"); the giving team's area gets exclusions (`!file`) instead of turning into a fixed file list; `risco` does not rewrite the base (`--refazer-divisao` to redo it); session start only measures.
- **OpenCode gets the 80/90% alert**, from the free-limit estimate (~250 requests/day; not an official number). At 90% the team is not launched until the leader decides.
- An AI installed but not signed in shows as "not signed in" on the menu.

Tested only on the computer (`python fontes/testar_571.py`, 42 behavior checks, all passed), with sample quotas, a fake Codex and a fake office; no AI was used. The end-to-end simulation of 12 passed the 6 points that were blocking.

### New in 5.7: work split by quota

- **At the start:** in multi-AI methodologies, the script (zero cost) reads each AI's free quota and the estimated spend and gives each one's share in %. Example: "Claude 45% · Codex 40% · Antigravity 15% (Antigravity is low on quota: gets the smaller, quick parts)". Opus shows you this before starting and splits the areas by those percentages; each AI's specialty still applies whenever it fits.
- **During:** every `bspa.py cotas` checks the split. If an AI spends faster than expected and will not reach the end of its part, what it **has not started yet** goes to the others by free quota (by file, never the same file for two teams). Autonomous applies and tells; guided proposes and waits for your ok. At most once per AI per check, with a 10-point margin, so it does not keep switching.
- It works for all four teams (OpenCode's quota is still estimated). A single AI: nothing changes.

Tested only on the computer (`python fontes/testar_divisao.py`, 24 checks, all passed), with sample quotas; no AI was used.

### New in 5.6: first time? BSPA sets up with you

For people who never programmed. On a computer with nothing, Opus first checks Python and runs `bspa.py preparar`: in a few seconds (2 s on this computer), with no quota spent, the script looks at the system, disk, internet, tools, AIs, sign-ins, browser and methodology plugins, and shows what is ready (✅), what is missing (❌) and what is half-way (⚠️), with the reason.

- **"This I can do for you"**: installs in the terminal, with the official command for your system, **one at a time and only with your yes**. After each one, the script checks again.
- **"This needs you"**: the sign-ins. Opus opens the official page if you ask and shows the way, but **never types a password or a code**. Stuck? Send a screenshot.
- **Only the script confirms** "Your computer is ready to use the BSPA Methodology ✅".
- **From the second time on** the kit remembers the computer (`~/.bspa/maquina.json`, outside the project folder) and checks quietly; Opus speaks only if something changed (AI signed out, tool removed, outdated version, missing plugin). The full setup comes back only if you ask ("/bspa:bspa configurar").
- With only Claude installed, Opus works with its own team (agents and subagents); the multi-AI methodologies stay unavailable until you install the missing AI, if you want to. The menu recommends only among the possible ones.

Tested only on the computer (`python fontes/testar_preparar.py`, 50 checks, all passed): the machine without each item was simulated; **nothing was really installed** and no AI was used.

```bash
python bspa.py preparar          # checks the computer (installs nothing)
python bspa.py preparar --silencioso # from the 2nd time on: quiet, speaks only if something changed
```

### New in 5.5: project presentation as a PDF, at zero cost

Before starting, Opus prepares a 5-page PDF of your project: the cover, what will be built, a sample of the main screen, other screens and how the work will be done (teams, steps, estimated quota and pause risk). It asks whether you want to open it; if something is not as you imagine, just say what to change and the PDF is redone before starting.

- **Zero quota cost.** Opus writes only a short sheet (name, summary, parts, examples); the kit fills in the rest (methodology, teams, estimated spend, quota and risk) and builds the PDF with no AI.
- **Nothing to install.** The PDF comes from the Edge or Chrome already on the computer (Edge comes with Windows), invisibly, with no window. With no browser, the kit says so in one line and the project goes on without the PDF.
- **Seven screen models**, picked by the project type: dashboard, site, store, system with list and form, phone app, bot and API with no screen.

Tested only on the computer (`python fontes/testar_apresentacao.py`, 33 checks, all passed), with an invisible Edge: no real AI was used.

```bash
python bspa.py apresentar --pasta . --metodo 08 --peso medio   # builds .bspa/apresentacao.pdf
```

### New in 5.4: quota pause risk in the menu

Tested only on the computer, with sample quotas, the AI simulator and a fake command in place of Claude: **no real AI was used and nothing spent quota**.

- **Available quota and when it renews.** The menu shows what is left of each AI's quota, read on the spot (the same sources you see), and the date and time each one renews.
- **Pause risk, always.** `risco` compares the methodology's estimated spend (a range, by project weight) with the quota left. One line always shows: "🟢 Pause risk: low", or the warning that the project may pause because of one AI's quota, with the date and time it renews. The range starts from the only real measurement (a light site on 08: Claude ~3% and Codex ~2% of the 5-hour window), so it is an estimate.
- **The ideal one takes the risk into account.** With little Claude quota, the ideal moves to a methodology that shares the work with the other installed AIs; Claude/Opus still leads. The ones that do not fit the quota now show 🔴.
- **Yes or no before starting.** With a medium or high risk, Opus asks. Yes: it starts, and if it pauses it comes back by itself. No: the plan is ready and the project starts by itself when the quota renews.
- **Every team comes back by itself.** Before, the return depended on someone running `aguardar-cota`. Now, when the leader or any team (Codex, Antigravity, OpenCode) stops on quota, the kit starts the return watcher by itself, in the background and with no quota spent, and warns at the pause and at the return.
- **Free OpenCode.** The free model's limit is not published. The kit counts today's requests in OpenCode's local database (marked as estimated) and, when the limit hits, reads the exact return time from the error.
- **At delivery:** each AI's real spend and "Pauses: N (reason, duration), resumed automatically".

```bash
python bspa.py risco --pasta . --metodo 08 --peso medio --todas   # available quota, renewal, estimated spend and risk
python bspa.py risco --pasta . --adiar --ia claude                # "no": starts by itself at the renewal
python bspa.py entrega --pasta .                                  # real spend and pauses
```

### New in 5.3: Fable as Opus's reserve

Tested only on the computer, with a fake command in place of Claude: **no real AI was used and Fable was never actually opened**.

- **Opus raises an alert to Fable.** When the problem is beyond the heavy weight, when the same problem was not solved in three attempts through different approaches, or when the team went off track and Opus cannot reorganize it, Opus runs `fable alertar --motivo "..."`. It does not need your permission for up to **2 entries per project** (`fable.max_entradas` in the contract); after that, Fable asks for permission, because it uses the quota much faster. *(Changed in 5.7.6: full autonomy, no limit and no permission; a serious error comes in at once, a common error puts Fable on alert.)*
- **The kit tells you and opens Fable.** A message on screen, in the robot office and as a Windows notification, saying Fable came in and why. *(Changed in 5.7.6: silently; only the line "⚙ Fable came in — fixing the project." shows, and on the way back "⚙ Fable handed coordination back to Opus.")* Claude Code opens with `--model fable` in a new conversation, in the project folder.
- **Fable coordinates and hands back.** It takes over coordination, finds the cause, fixes it, reorganizes the team and writes `.bspa/orientacao-fable.md` (what was wrong, what it fixed, how Opus should go on). Meanwhile, Opus launches no task and changes no contract; teams already working go on. When Fable hands back, Opus reads the guidance (`fable lida`) before going on.
- **A conscious limit.** No automatic watcher looks at the project: only Opus calls Fable. If Opus itself gets stuck or does not notice the error, nobody calls Fable. *(Changed in 5.7.6: `fable checar` finds the serious errors in the log and calls Fable by itself.)*

```bash
python bspa.py fable alertar --pasta . --motivo "the orders route failed 3 times" --tentativas "1) ...; 2) ...; 3) ..."
python bspa.py fable esperar --pasta .    # Opus waits for Fable to hand back
python bspa.py fable lida --pasta .       # Opus reads the guidance and coordinates again
```

## Demo: Neonflix

**Neonflix** is the site built in the real tests: v1 with methodology 08 (Claude, Codex and Antigravity), v2 improved with 12 (Claude, Antigravity and OpenCode, each with its own helper) and v3 again with 08, with real TMDB data, trailers (with a YouTube fallback) and the v3.1 fixes. It is **plain HTML, CSS and JavaScript**, with no framework and no library. The API keys stay only on the computer that builds the data, never on the site. **[▶ Open the live demo](https://naoriky-vfx.github.io/BSPA/demo/neonflix/)** · full code in [`demo/neonflix`](demo/neonflix).

<p align="center"><img src="docs/testes/neonflix-inicio.png" alt="Neonflix: hero with the real movie backdrop and the Top 10 today row" width="100%" /></p>

<p align="center"><img src="docs/testes/neonflix-catalogo.png" alt="Neonflix: Top 10 row with real posters and the neon numbers beside each card" width="100%" /></p>

<p align="center"><img src="docs/testes/neonflix-celular.png" alt="Neonflix on a phone" width="32%" /></p>

| Team in v2 | Files | What it did |
|---|---|---|
| Claude (leader) + helper | `index.html`, `base.css`, `app.js`, `destaque.js`, `janela.js` | Structure, hero with art, title window, final review |
| OpenCode + helper | `dados.js`, `catalogo.js` | 30 titles with synopsis and tagline, Top 10, sorted search and keyboard navigation |
| Antigravity + helper | `neon.css`, `efeitos.js` | Neon look, SVG drawn covers, particles and animations |

In v3 and v3.1, Codex handled the data (TMDB script, trailers, BSPA notice) and Antigravity the look (real posters, Top 10, trailer player, title with particles).

<sub>This product uses the TMDB API but is not endorsed or certified by TMDB.</sub>

<p align="center">
  <img src="assets/bspa-familia.en.png" alt="The twelve methodologies grouped as: one agent, one agent with audit, team, multi-AI, duo and multi-AI OC, plus the four categories" width="100%" />
</p>

## The twelve methodologies

| | Name | What for | Agents |
|---|---|---|---|
| **01** | BSPA | Simple job, with your OK on the plan | 1 |
| **02** | BSPA+ | Job with many requirements, audited item by item | 1 |
| **03** | BSPA PLUS | Autonomous 01: plans, builds and tests without asking | 1 |
| **04** | BSPA+ PLUS | Autonomous 02, logging every step | 1 |
| **05** | BSPA-OM PLUS | Team of specialists with cross-review | as needed |
| **06** | BSPA-OM PLUS+ | 05 on a budget | up to 3 |
| **07** | MULTI-AI | Claude leads Codex and Antigravity directly | up to 3 |
| **08** | MULTI-AI+ | Three teams, each AI with its own subagents | up to 9 (6 in economy) |
| **09** | DUO | Claude leads Antigravity directly | up to 2 |
| **10** | DUO+ | Two teams (Claude and Antigravity), each with its own subagents | up to 6 (4 in economy) |
| **11** | MULTI-AI OC | Claude leads Antigravity and OpenCode directly | up to 3 |
| **12** | MULTI-AI+ OC | Three teams (Claude, Antigravity and OpenCode), each with its own subagents | up to 9 (6 in economy) |

09 to 12 start in Autonomous Economy. OpenCode runs on the free DeepSeek V4.1 Flash from OpenCode Zen (or the OpenCode Go Flash); another model only if the developer asks.

The categories change how any of them behaves:

| Category | What changes |
|---|---|
| **G** · Guided | Shows the plan and waits for your approval before building. |
| **GE** · Guided Economy | Like guided, using as little quota as possible: local scripts, filtered output, short summaries. |
| **A** · Autonomous | Writes all the code and text without asking. API keys are requested only at the end. |
| **AE** · Autonomous Economy | Autonomous with fewer agents at the same time and shorter summaries. |

## Which one fits my project?

BSPA works for **any project you can split into tasks and verify**: websites, systems, AI, apps, data, infrastructure and even non-code work such as documents, research and marketing.

The kit suggests a starting methodology from the project type and size. There are **40 types**, and "Other" covers anything not listed. It is only a suggestion: any methodology works for any project.

| Area | Project | Examples | Small | Medium | Large |
|---|---|---|---|---|---|
| **Websites, systems and business** | Website or landing page | company page, portfolio, sales page | 01 | 01 | 03 |
|  | Web system | sign-up, scheduling, internal tools with login | 02 | 04 | 05 |
|  | SaaS | subscription product with login, plans and billing | 04 | 05 | 08 |
|  | Dashboard | KPI panel, charts, reports | 02 | 02 | 04 |
|  | Admin panel | panel to manage a bot, store or system | 02 | 04 | 05 |
|  | Online store (e-commerce) | catalog, cart, payment, shipping | 04 | 05 | 08 |
|  | Marketplace | many sellers, commissions, reviews | 05 | 07 | 08 |
|  | CRM and sales funnel | customers, contacts, deal stages, reminders | 02 | 04 | 05 |
|  | ERP or business management | inventory, finance, purchasing, invoices | 04 | 05 | 08 |
|  | Booking system | clinic, salon, classes, reservations | 02 | 04 | 05 |
|  | Online course platform | lessons, students, progress, certificates | 04 | 05 | 08 |
|  | Design system and visual identity | colors, components, screen patterns | 01 | 03 | 05 |
| **Artificial intelligence** | WhatsApp bot or AI agent | support agent, assistant, group bot with a panel | 04 | 06 | 08 |
|  | AI knowledge base | AI that answers from your own documents | 04 | 06 | 08 |
|  | Website support chat | AI assistant in the corner of a site | 03 | 04 | 06 |
|  | Voice or phone agent | talking assistant, IVR, audio assistant | 04 | 06 | 08 |
|  | MCP server, plugin or AI skill | a new tool for Claude, Codex or another AI | 03 | 04 | 05 |
|  | AI model training or fine-tuning | classifier, fine-tuning, model evaluation | 02 | 04 | 06 |
| **Apps and tools** | Mobile app | Android, Flutter or Expo app | 03 | 04 | 05 |
|  | Windows or desktop app | installable program, local tool | 03 | 04 | 05 |
|  | Extension or developer tool | VS Code extension, CLI, plugin | 03 | 04 | 05 |
|  | API, integration or automation | REST API, webhook, n8n flow, scheduled robot | 03 | 04 | 05 |
|  | Home automation and devices (IoT) | sensors, smart home, device panel | 03 | 04 | 05 |
|  | Game | 2D/3D game, game server | 04 | 05 | 08 |
| **Data** | Database and data | modeling, migration, import, data cleaning | 02 | 02 | 04 |
|  | Data pipeline (ETL) | fetch, clean and store data on a schedule | 02 | 04 | 05 |
|  | Web data collection | prices, news, catalogs (respecting the site's terms) | 03 | 04 | 06 |
|  | Report or data analysis | spreadsheet analysis, KPIs, studies | 02 | 02 | 04 |
|  | Spreadsheets and office automation | smart spreadsheets, macros, automatic reports | 01 | 03 | 04 |
| **Infrastructure and maintenance** | Servers, Docker and automatic deploy | deploy, CI/CD, monitoring, backup | 02 | 04 | 05 |
|  | Security audit of your own system | code review, passwords, permissions, dependencies | 02 | 04 | 05 |
|  | Legacy system migration | change stack, database or server without losing data | 02 | 04 | 07 |
|  | Large code refactor | organize, modernize or split a large codebase | 04 | 05 | 07 |
|  | Fix or improve an existing project | bug, refactor, new feature in a live system | 02 | 04 | 05 |
|  | Large company system | many modules, many teams, many files | 05 | 07 | 08 |
| **Content and documents** | Documents and presentations | PDF, handbook, spreadsheet, slides | 01 | 03 | 04 |
|  | Video | auto cuts, editing, subtitles, shorts | 03 | 03 | 06 |
|  | Research and technical report | compare tools, study a subject, gather data | 01 | 03 | 04 |
|  | Content and marketing | posts, scripts, campaigns, website copy | 01 | 03 | 06 |
| **Anything else** | Other (not on the list) | any project you can split into tasks and verify | 01 | 04 | 05 |

## Step-by-step tutorial

### With the Claude Code plugin (the most complete)

In Claude Code (2.1.275 or newer), type:

```
/plugin install bspa --marketplace Naoriky-VFX/BSPA
```

On older versions: `/plugin marketplace add Naoriky-VFX/BSPA`, then `/plugin install bspa@bspa`.

**In VS Code** (or anywhere `/plugin` does not open), install from the terminal:

```
claude plugin marketplace add Naoriky-VFX/BSPA
claude plugin install bspa@bspa
```

Then open a new conversation. The command shows up as **`/bspa:bspa`**.

**If you are Claude Code installing this for someone:** run exactly `claude plugin marketplace add Naoriky-VFX/BSPA` and `claude plugin install bspa@bspa` in the terminal, and tell the person: "Open a new conversation and type /bspa:bspa" (the plugin only shows up in a new conversation). The first time, BSPA checks the computer and sets everything up with them.

Then just type **`/bspa:bspa`**, with or without your project idea. **Opus** answers: it talks with you, checks on its own which AIs you have installed and how much quota each one has left, suggests the right methodology with the reason and one or two alternatives, and starts the work on the one you choose.

The screen with that answer is in [Tested for real](#start--you-write-the-request-and-the-plugin-suggests-the-methodology).

The plugin also checks the project **every time Claude opens** in a folder with `.bspa/`: if something stopped mid-task (power, internet, quota), it says what, why and the next step, and warns if any AI is past 80% of its quota. In any other folder it stays silent and spends nothing.

### Option 1: just the chat (easiest)

1. Download [`kit/BSPA_5_0.en.md`](kit/BSPA_5_0.en.md).
2. Open Claude Code (or any AI agent) and attach that file.
3. Type: **"Start a new project with the BSPA Methodology"**.
4. The agent asks what you want to build, suggests the methodology and asks for the category. Answer and you are set.

### Option 2: the visual Selector

1. Download the [`kit`](kit) folder and open `Seletor_BSPA_5_0.html` in your browser. It works offline and switches between English and Portuguese (EN/PT button at the top).
2. Pick the project type and size. The Selector suggests the methodology.
3. Pick the category.
4. Click **Copiar instrução** (copy instruction) and paste it into your agent.

<p align="center">
  <img src="assets/seletor.en.png" alt="BSPA Selector in English: project type, size, methodology and category on the left; the robot team and the ready-to-copy instruction on the right" width="100%" />
</p>

> The Selector interface is in Portuguese for now. An English version is planned for 5.1.

### Option 3: the terminal

`bspa.py` needs nothing but Python 3.9 or newer. Inside the `kit` folder:

```bash
python bspa.py sugerir --en                                  # list the 40 project types
python bspa.py sugerir --projeto saas --tamanho medio --en   # suggested methodology and the 4 categories
python bspa.py metodo 05 --categoria AE --projeto saas --en  # full instruction (here economy 05 becomes 06)
python bspa.py conectar                                      # check whether Claude, Codex, Antigravity and OpenCode are installed
python bspa.py retomar --checar --pasta .                    # when a session opens: did anything stop mid-task?
```

Since 5.8 (by script, with no AI and no quota):

```bash
python bspa.py tipo --pedido "API with login" --pasta . --en   # project type and the steps it turns on
python bspa.py indice --pasta .                                # index of the code and docs (.bspa/indice.md)
python bspa.py pronto listar --pasta .                         # done tests and the state of each
python bspa.py lint --pasta . --equipe codex                   # format and lint only on one team's area
python bspa.py garantir --pasta . --en                         # gate before the final review
python bspa.py changelog --pasta .                             # CHANGELOG.md from the log and the commits
python bspa.py docs --pasta .                                  # README block and docs/ESTRUTURA.md
python bspa.py ci --pasta .                                    # GitHub Actions test workflow
python bspa.py triagem listar --pasta .                        # what came back: bug or change
python bspa.py operar --pasta . --en                           # app logs, issue and triage
```

<p align="center">
  <img src="assets/terminal.en.png" alt="Real output of python bspa.py sugerir --projeto saas --tamanho medio --en" width="100%" />
</p>

> Add `--en` (or set `BSPA_LANG=en`) for English output in `sugerir`, `metodo`, `estado`, `contar` and the 5.8 commands. The command names stay in Portuguese: `sugerir` = suggest, `metodo` = method, `conectar` = connect, `pequeno/medio/grande` = small/medium/large.

## How multi-AI works

1. **Coordination.** Claude (Opus) checks that the team's AIs are installed, responding and calling helpers (`bspa.py conectar --provar --subagentes`).
2. **Split.** Each team gets well-defined tasks and a writing area of its own, so nobody overwrites anyone else.
3. **Teams.** The leader opens each team in its own window with `bspa.py equipe --ia codex|antigravity|opencode --ajudantes N`. Each coordinator calls up to two helpers (one in the economy categories). Helpers never open other helpers.
4. **Integration.** Each coordinator consolidates the tests of its area. Claude merges the versions, resolves conflicts and runs the integration test.
5. **Final review.** First, `garantir` runs the gate by script (5.8). Opus studies the whole project, including what the other AIs and the helpers did, and only then delivers.

## Script Engine and English (since 5.1)

<p align="center">
  <img src="assets/bspa-scripts.en.png" alt="BSPA Script Engine: Claude, Codex and Antigravity ask the engine, and local scripts (watch, slice, summary, build, check, queue) do the grunt work with zero quota" width="100%" />
</p>

- **Script Engine in every methodology.** Before reading, waiting, checking or repeating anything, the agent checks whether a script can do it. The script is written once and shared by every agent, with zero quota. The AI keeps the work that needs reasoning.
- **English interface** for the Selector and the terminal tool.

## What is in the kit

| File | What for |
|---|---|
| [`kit/BSPA_5_0.en.md`](kit/BSPA_5_0.en.md) | The full instruction in English. Works on its own. |
| [`kit/BSPA_5_0.md`](kit/BSPA_5_0.md) | The same instruction in Portuguese. |
| [`kit/Seletor_BSPA_5_0.html`](kit/Seletor_BSPA_5_0.html) | Visual Selector, works offline. [Open it online](https://naoriky-vfx.github.io/BSPA/kit/Seletor_BSPA_5_0.html). |
| [`kit/bspa.py`](kit/bspa.py) | Terminal tool: sugerir, metodo, estado, resumo, contar, conectar, equipe, escritorio, contrato, devolver, tarefas, retomar, dividir, rebalancear, lider, cotas, aguardar-cota, substituir, fable, risco, entrega, apresentar, preparar, medidor and, in 5.8, tipo, indice, pronto, lint, garantir, changelog, docs, ci, triagem and operar. |
| [`kit/bspa_tipo.py`](kit/bspa_tipo.py), [`bspa_pronto.py`](kit/bspa_pronto.py), [`bspa_garantir.py`](kit/bspa_garantir.py), [`bspa_entrega.py`](kit/bspa_entrega.py), [`bspa_operar.py`](kit/bspa_operar.py) | The 5.8 modules `bspa.py` calls: type and index; done tests, lint and complexity; security, dependencies and load; changelog, docs and CI; triage and operate. Standard library only, no AI. |
| [`plugin/bspa`](plugin/bspa) | The Claude Code plugin: `/bspa` with Opus and the startup check of every session. Built from `kit` with `python fontes/montar_plugin.py`. |
| [`kit/README.en.md`](kit/README.en.md) | Quick guide to the kit and every terminal command. |
| [`kit/NUCLEO.en.md`](kit/NUCLEO.en.md) | Rules shared by all methodologies. |
| [`kit/CATEGORIAS.en.md`](kit/CATEGORIAS.en.md) | The four categories and the agent limits. |
| [`kit/PROJETOS.en.md`](kit/PROJETOS.en.md) | The 40 project types with the starting methodology and the reason. |
| [`kit/projects.en.json`](kit/projects.en.json) | English names and examples of the project types. |
| [`kit/metodos/`](kit/metodos) | One sheet per methodology, 01 to 12 (`NN.en.md` in English). |
| [`kit/FERRAMENTAS.en.md`](kit/FERRAMENTAS.en.md) | Plugins and resources by subject. |
| [`kit/CHECKPOINT.modelo.en.md`](kit/CHECKPOINT.modelo.en.md) and [`kit/TAREFA.modelo.en.md`](kit/TAREFA.modelo.en.md) | Templates to resume long projects and delegate tasks. |
| [`kit/plugins.json`](kit/plugins.json) | 69 plugins with source and key type, for Claude to choose from. |
| [`docs/GUIDE.md`](docs/GUIDE.md) | Step-by-step guide in English. |
| [`docs/BSPA_Methodology.en.pdf`](docs/BSPA_Methodology.en.pdf) | The BSPA Methodology in 15 illustrated pages: the AIs, how they connect, the five phases of 5.8, the real tests, fixes, emergency recovery and the demo. Test report: [`TEST-REPORT.md`](docs/TEST-REPORT.md). Portuguese: [`Metodologia_BSPA.pdf`](docs/Metodologia_BSPA.pdf). |

## Requirements

First time? You do not need to install anything first: Opus checks the computer with you (`bspa.py preparar`) and installs what is missing, one item at a time, only with your yes.


- **Claude Code** with the Opus model (check with `/model`). The kit never switches the model or installs anything on its own.
- **Python 3.9+** for `bspa.py` (standard library only: no extra package).
- The AIs of the chosen methodology: 01 to 06 need only Claude; **Codex** and **Antigravity** (07 and 08), **Antigravity** (09 and 10), **Antigravity** and **OpenCode** (11 and 12). `bspa.py conectar` finds them all, including the Codex bundled with the VS Code extension and the Antigravity `agy` command line.
- For the PDF presentation: **Edge** or **Chrome** (Edge comes with Windows). Without them, the project goes on without the PDF.
- **Optional (5.8):** ruff, black or flake8 (Python), eslint and prettier (JavaScript), radon (complexity), npm audit and pip-audit (dependencies) and a signed-in gh (GitHub issue). None of them is required: without the tool, the step is "skipped" and the work goes on. The kit never installs anything.

## Privacy

`bspa.py resumo` hides the value of passwords and keys in logs, but that protection is partial: review any log before sharing it. No kit command sends data anywhere, except `conectar --provar` and `equipe`, and only when you ask for it. In 5.8, `npm audit` and `pip-audit` (if installed) look up the vulnerability list with the project's dependencies (`BSPA_SEM_REDE=1` turns this off), and `operar --github` opens the issue on GitHub. Notices to the robot office stay on your computer (127.0.0.1).

## Robot office (optional)

In multi-AI, each team can show up as a little robot in a pixel-art office: orange for the leader (Claude), mint for Codex, purple for Antigravity, blue with two antennas for OpenCode and blue-grey for helpers. `bspa.py equipe` opens Codex, Antigravity or OpenCode in its own window, shows progress in plain text and notifies the office. `bspa.py escritorio` notifies it about the Claude leader and helpers. Watch the author's office live, view only: **[bspa.programer.site](https://bspa.programer.site)**.

## License

BSPA is **free, public and gratuitous** ([BSPA Free Public License 1.0](LICENSE), summary in [LICENCA.md](LICENCA.md)).

- Anyone, person or company, may use, copy, modify and share it for free, including at work.
- AI companies (Claude, Antigravity, Codex, OpenCode and others) may ship BSPA in their agents, even as a main tool and in products with paid plans.
- What you build with BSPA is yours, and you may sell it.
- **BSPA itself can never be sold** or charged as an extra, add-on or "premium" feature.
- Required credit: "BSPA, created by Evandro Tavares (Naoriky)".

## Author

Created by **Evandro Tavares (Naoriky)**, AI engineer and full-stack developer.

[Portfolio](https://portfolio.programer.site) · [LinkedIn](https://www.linkedin.com/in/evandro-tavares-154679330/) · [GitHub](https://github.com/Naoriky-VFX)

<sub>The robot office is based on [habblaud](https://github.com/marmottajr/habblaud) by Márcio Junior, under the MIT license.</sub>
