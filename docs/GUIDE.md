# BSPA Methodology 5.0: step-by-step guide

This guide takes you from zero to your first project run with BSPA. It assumes you have used an AI coding agent before, but not BSPA.

[Back to the README](../README.md) · [Leia em português](../README.pt-BR.md)

---

## 1. What you need

| Tool | Needed for | How to check |
|---|---|---|
| Claude Code with Opus | every methodology (Opus is always the leader) | run `/model` inside Claude Code |
| Python 3.9+ | the `bspa.py` terminal tool (optional) | `python --version` (on Windows, `py -3 --version`) |
| Codex | methodologies 07 and 08 | `python bspa.py conectar` |
| Antigravity | methodologies 07 and 08 | `python bspa.py conectar` |

You do not need Codex or Antigravity for methodologies 01 to 06.

Optional (5.8): ruff, black or flake8, eslint and prettier, radon, npm audit, pip-audit and a signed-in `gh`. The kit uses them only if they are already installed; without them, that step is "skipped" with the reason and the work goes on. The kit never installs anything.

## 2. Get the kit

Download this repository (green **Code** button, then **Download ZIP**) or clone it:

```bash
git clone https://github.com/Naoriky-VFX/BSPA.git
```

Everything you need is in the `kit` folder. You do not have to copy it into your project.

## 3. Your first project in five minutes

1. Open Claude Code in your project folder.
2. Attach `kit/BSPA_5_0.en.md` to the conversation.
3. Type: **"Start a new project with the BSPA Methodology"**.
4. Answer the three questions:
   - **What do you want to build?** Describe it in your own words. Example: *"A booking system for a small clinic, with a patient area and an admin panel."*
   - **Methodology.** The agent suggests one from the project type and size and explains why. Accept it or pick another.
   - **Category.** Guided, Guided Economy, Autonomous or Autonomous Economy (see section 5).
5. Say whether you want only the prompt or the full execution.

That is it. If you chose a guided category, the agent shows you the plan before building anything.

## 4. Choosing the methodology

Think about the **size of the job**, not only the type.

| If the job is... | Start with |
|---|---|
| Small and clear, one person could do it in a day | 01 (guided) or 03 (autonomous) |
| Has many rules or requirements that must not be forgotten | 02 (guided) or 04 (autonomous) |
| Has several fronts at once: screens, server, database, billing | 05, or 06 on a budget |
| Large, and you want more than one AI on it | 07 (three agents) or 08 (three teams) |

The README has a table with 40 project types and the suggested methodology for each size. When in doubt, pick the type "Other" and let the size decide.

## 5. Choosing the category

| Category | Choose it when |
|---|---|
| **Guided (G)** | You want to approve the plan before anything is built. |
| **Guided Economy (GE)** | Same, but your quota is tight. |
| **Autonomous (A)** | You want to describe the goal and come back to a finished project. |
| **Autonomous Economy (AE)** | Same, with fewer agents at the same time to save quota. |

Some combinations turn into another methodology. For example, 01 in Autonomous becomes 03, and 05 in Autonomous Economy becomes 06. The agent does this for you.

**About API keys in autonomous mode:** the agent does not stop to ask for keys. It leaves a placeholder for each one (`.env.example`), tests with mocks and, at the end, gives you a list: which key, what it is for, where to get it and where to paste it.

## 6. Running methodology 08 (Claude + Codex + Antigravity)

1. Install Codex and Antigravity and sign in to both.
2. In the `kit` folder, run:

   ```bash
   python bspa.py conectar
   ```

   It shows where it found each tool. It finds the Codex bundled with the VS Code extension and the Antigravity `agy` command line.
3. With your permission, prove that each AI answers. This uses a small amount of quota:

   ```bash
   python bspa.py conectar --provar
   ```

4. Start the project as in section 3 and pick methodology 08.

What happens next:

- Claude (Opus) splits the project and gives each team its own writing area.
- Before the teams start, the leader saves a done test for each task (5.8, see below).
- Each coordinator (Claude, Codex, Antigravity) opens up to two subagents (one in the economy categories).
- Each team tests its own part. Claude merges everything and runs the integration test.
- `garantir` runs the gate by script (5.8), then Opus runs the final review of the whole project before delivering.

If one of the three AIs does not answer, the work continues in sequence and the run is logged as partial. BSPA never claims a full 08 without proof from all three tools.

### The team contract (07 to 12)

Before releasing the teams, Claude writes down who may write where:

```bash
python bspa.py contrato criar --metodo NN --categoria CAT --pasta .      # creates .bspa/contrato.json and the contratos/ folder
python bspa.py contrato conferir --pasta .   # version, history, overlapping or missing areas, writes outside the area
```

`.bspa/contrato.json` lists each team's area (folders ending in /, or files), the time limit per team (`teto_min`, 0 = none) the silence limit (`silencio_min`, 15 by default), the version (`versao`, starting at 1) and the history (`historico`: version, date, what changed, affected teams). The `contratos/` folder holds the types, routes and schemas shared by more than one team; only Claude changes it.

Each team then opens with a task id:

```bash
python bspa.py equipe --ia codex --pasta . --tarefa @task.md --tarefa-id 3
```

- **Write lock:** an edit outside the team's area, or in `contratos/`, is undone at once and logged. Writes made by terminal commands are caught by comparing the files at the end; in the area of another team that is not running, they are undone too.
- **Watchdog:** a team that goes silent for longer than the limit, or crashes, is stopped and its task is freed.
- **Time limit:** `--teto-min` stops a team that runs over time. Claude decides the rest.
- **Log:** everything goes to `.bspa/registro.jsonl`, which only appends lines. `python bspa.py tarefas --pasta .` shows which tasks are reserved, done or free.

A contract change in the middle of the work goes back to Claude, never between teams: only the teams that depend on that part wait. Claude updates `contratos/`, bumps the version with `python bspa.py contrato mudar --pasta . --nota "route /api/orders got the total field" --afeta codex,opencode` (`--afeta` is required; `--afeta nenhuma` when no team is affected), sends only the affected teams the line of what changed and reruns the integration test. They read only the new part and check they are on the right version; the whole contract is reread only when resuming stopped work. `equipe` puts the contract version in each team's task and in the log. A failure in the final review goes back to the owning team with what failed, saved by `python bspa.py devolver` in `.bspa/devolucoes/`; it fixes it in its own area, reading only that reason; Claude runs the full test again and only fixes directly what is small or the integration point. Before the final review, Claude runs `contrato conferir` and `tarefas`.

### Five phases: tests first, the gate and delivery (5.8)

Since 5.8, every methodology follows the same order: **Plan → Build → Assure → Operate → Feedback**. All of it runs by script, with no AI and no quota, silently (only in `.bspa/registro.jsonl`), and asks you nothing new.

1. **Plan.** `contrato criar --pedido "..."` (or `tipo --pedido`) reads the project type from your request. The spec gets a "Decisions" section. Then the leader saves the **done test** of each task before any code: `python bspa.py pronto criar --pasta . --tarefa-id 3 --comando "python -m unittest tests.test_cart" --arquivo tests/test_cart.py --descricao "the cart adds up the total"`. Without `--arquivo`, the kit works it out from the command, protects the test files that already exist (by test name or test folder) and warns when it protected none. It runs once and starts red. Before running, the kit checks that the command runs on this computer (program, the `python -m` module, `npx` already installed, a real npm script; for example `python -m unittest`), or `pronto criar` refuses it. A test failure is always a failure; a program from inside the project that vanished goes back to the team. The command always runs through the system shell (cmd on Windows, sh elsewhere), which finds the program as usual (including `.venv\Scripts\python` and `node_modules\.bin\jest`). On Windows `criar` refuses, with a hint: `VAR=value command` (use `set VAR=value&& command`), single quotes (use double quotes), `;` (use `&&`) and a program with `/` in its path without quotes (use `\`). It also refuses, with a hint: a line break in the command (use `&&` or repeat `--comando`); a command longer than 8,000 characters; a `%VAR%` that does not exist; a `.bat`/`.cmd` without `.\` when cmd does not search the current folder (use `.\run.bat`; with `call X`, it checks X); `start`; subcommands that install or download (`install`, `i`, `ci`, `add`, `exec`, `x`, `dlx`, `init`, `create` in npm, yarn and pnpm: install first, the test only runs); a task id the kit would have to change or longer than 60 letters. The Python hint uses the name of the Python running the kit. It also refuses `--workspace`/`--filter` (use `cd FOLDER && npm test`); `npm test -- …` is fine (what comes after `--` belongs to the script). A program from the WindowsApps folder (Store Python) is refused only if its `--version` does not work. The refusal says "the test command does not run on this computer (…)" or, when the program is really missing, "the test program does not exist on this computer (…)". The `npm test` script and the `--config` file are saved with the test (for the config, the kit keeps a copy), and the kit's format and lint never touch these files. If they change in the task team's area, the test fails and goes back to that team. If they change during a team's round, outside its area, the kit puts the original back at the end of the round (an unreadable or deleted `package.json` comes back whole, as it was at the start of the round), logs `pronto_fixo_voltou` without calling Fable and runs the test with the original: it only sends the task back if the code fails. The task is "waiting for the leader" in two cases: the script or config changed with no round in between (the leader sees the before and after; if it was the leader, run `pronto atualizar`, which shows what changed, including the config lines; if not, put the file back) or the test program no longer exists on this computer (install it or change the command with `pronto atualizar`). In both cases the task does not count as done, does not go back to the team, does not call Fable, and `garantir` exits 1. In a single-agent methodology (01 to 06), use `--tarefa-id geral`.
2. **Build.** The team gets the done test at the start of its task. It cannot change it: the lock undoes an edit to the test file, and only the leader can change a test (`pronto atualizar --nota`; a test file or `.bspa/testes-pronto/<id>.json` edited by hand is undone: the kit keeps the edit aside and puts the original back). While the kit runs a test, a new report outside the areas belongs to the kit; anything else that changes outside the area becomes a doubt for the leader (in `tarefas` and `garantir`), not undone and no Fable. A task only counts as done with the done test's result. At the end of each team, the kit checks the test, formats (only the team's area, never the done tests), runs lint only on the team's area (`lint --equipe`) and runs the done test. If it fails, the task goes back to the same team; Opus relaunches it.
3. **Assure.** `python bspa.py garantir --pasta .` runs before Opus's final review: overall lint and every done test, then complexity, dependencies, security (secrets + OWASP Top 10 checklist) and load, each only if the project type turned it on. It only checks: it never changes a file. Load only measures with `carga.url` or `carga.comando` in the contract; the kit never starts the app on its own. The report is `.bspa/garantir/relatorio.md` (`--so` writes `relatorio-parcial.md` instead); the exit code is 0 when nothing failed and 1 when something did, and the output says Opus's next step; a kit error in a step also exits 1 and does not move on to delivery. A failure with a single owning team becomes an automatic return to that team; running `garantir` again does not return it again until the team runs. After the review, `python bspa.py entrega --pasta .` writes the changelog, then the docs, then the CI (if on), and then shows the last full `garantir` and the spend (`--sem-fechamento` shows only the spend). With no README, it creates a minimal one.
4. **Operate** (only if the type turned it on). `python bspa.py operar --pasta .` reads the app's logs, groups the errors, opens an issue in `.bspa/issues/` (also on GitHub with `--github` and a signed-in `gh`) and runs the triage. It runs when called or scheduled; it is not a 24/7 watchdog, and BSPA does not deploy.
5. **Feedback.** Triage is the single door for what comes back. `devolver` triages before saving: a one-off bug goes back to the owning team (a change below the threshold also stays a bug, and the output says why: use `devolver --tipo mudanca` if it is a change); a product change goes to the leader as a contract change (`contrato mudar`). `devolver --tipo bug|mudanca` is the leader's decision and always wins.

**Always on:** tests first, lint and format, changelog, docs, triage. **Turned on by the project type** (from the request and from the files, by points from several signals, with the reason saved in `.bspa/tipo.json`): security (login, payment or customer data), dependencies (15+ libraries), load (a site, API or bot that stays online; local address only), complexity (3000+ lines or 40+ files: above 15 warns, above 30 sends back), GitHub CI (a GitHub remote), operate (an online app with production signs) and the project index (a big project or lots of docs). The leader can force a step on or off: `python bspa.py tipo --pasta . --ligar seguranca --desligar carga`. With no `.bspa/tipo.json`, `ci`, `garantir`, `entrega` and `operar` detect the type on the spot; the second reading may turn load off when there is no server (turn it back on: `tipo --ligar carga`). Every 5.8 command takes `--en`.

Honest limits: OWASP by script is a hint, not proof (Opus's review answers the checklist); a new non-code file a team creates in an unowned place right while the kit runs a test is accepted as the kit's (it stays listed), and other writing outside the area at that time becomes a doubt for the leader, not undone; a process the test leaves running after passing is not stopped (only on timeout is the process tree stopped); the script or `--config` only stays changed if it changed with no round in between; when it puts the script back, the kit rewrites `package.json` as JSON, so the formatting may change a little; working out the test files does not cover a folder (`pytest tests`) or an npm script: in those cases use `--arquivo`; the test environment must be the same as at `criar`; what a program calls inside is not checked; without a linter installed, lint checks only Python syntax; symbols and complexity outside Python are approximate.

Without a contract, `equipe` works as before, with no lock, and warns. `python bspa.py conectar --provar --barreira` proves the lock with each real AI in a temporary folder (uses a little quota; only with your permission).


### Recovery and quota (07 to 12)

Put this rule in your project's CLAUDE.md: "when you start, run `python bspa.py retomar --checar --pasta .`". After a power loss, an internet drop or a quota that ran out, nothing saved in files is lost:

```bash
python bspa.py retomar --checar --pasta .   # short: what stopped, why, and the quota alerts
python bspa.py retomar --pasta .            # per team: done, half-done, not started, reason, time stopped, next step
```

- **Why it stopped:** the kit compares the computer's start time with the last sign of life (power loss or restart), reads the AI's network errors (internet) and limit warnings (quota, with the time it comes back when the AI says it). Otherwise it is a crash.
- **Items and snapshots:** each task is numbered; the team marks its items in `.bspa/itens-<team>.json`, and the kit saves snapshots of the changed files in `.bspa/fotos/` every few minutes without depending on the AI.
- **Quota meter:** `python bspa.py cotas --pasta .` reads every AI's quota without spending any (Claude through the statusline, Codex through its `rate_limits`, Antigravity through `agy usage --json`, free OpenCode only through its limit warning). 80% is a heads-up, 90% is almost at the max; alerts go to the log and `.bspa/alertas.jsonl`, silently (5.7.6). `equipe` checks the quota before launching and while it runs.
- **A team at 90% or more:** it stays OUT of the split (0% of the work) and the project goes on with the others (5.7.3). Its part is handed on with `python bspa.py substituir --pasta . --equipe NAME`, in this order: (1) switch model only where the model has its own quota and is allowed in the contract (`modelos_permitidos`: OpenCode per model, Antigravity per model group; Claude and Codex have a single 5-hour window, so they skip this); (2) a cascade handoff coordinated by Opus (5.7.5): ONE AI receives, the one with the most effective free quota among the methodology's others (the limit that runs out first, 5 hours or week), the basic one included when the quota really ran out (the level lock opens by itself and it is logged), with a handoff package in `.bspa/passagens/` (done work with files and commits, what is left item by item, decisions, new area, next steps and the A→B→C chain); if it also runs out, its own and the inherited work go to the next AI with quota; a hard item on a basic AI gets a Claude review at the end; this uses `python bspa.py dividir` (by file, never the same file for two teams, the half-done item to one team that tests it first; the contract version goes up); (3) only if no other AI has room, Claude does it with its own team; (4) only if no AI has quota (not even Claude, by a real reading), wait for it (`aguardar-cota --equipe`). If the quota is back in under 30 minutes, wait. Guided categories propose and ask for your ok; autonomous ones apply and tell you. Paid API keys are not part of the normal flow (`orcamento_api` stays 0).
- **The leader's quota:** Claude keeps `.bspa/lider.md` up to date (`python bspa.py lider atualizar`). At 85% it logs the time the quota comes back (no notice to you, 5.7.6); at 90% it saves `lider.md` and a snapshot of every team and pauses the project (`python bspa.py lider cota N`, or read from the office): no new tasks, running teams finish only the current item and stop. `python bspa.py aguardar-cota --pasta .` waits for the quota; in autonomous mode it opens Claude in a new conversation that reads `lider.md` and runs `retomar`, silently; in guided mode it asks whether it may go on. The optional contract field `permissoes_retomada` (5.2.3) comes **off**; set to `true`, that reopened Claude gets only `--permission-mode acceptEdits` (file edits without a click; never the mode that skips every permission). A weekly limit can take days: the warning shows the date. If the quota runs out suddenly before 90%, the acting leader (`lider_interino` in the contract: an AI of the methodology, default Codex in 07/08 and Antigravity from 09 to 12; opencode or nenhum also work; `python bspa.py lider interino`) only finishes what is planned, joins the parts and runs the integration test. It never changes the plan, never splits a new area and never does the final review. Since 5.7.2, Claude is the pillar: with no reading its quota shows as "no reading, considered available" and never makes the risk or the methodology worse; the pause acts only on a real reading. The quota focus is the other AIs: one that is used up or not signed in stays out of the split (0% of the work) and `risco` suggests the nearest methodology without it. The meter is always on (5.7.6): `preparar` turns it on by default and the kit turns it back on by itself, silently, if it drops (it never replaces another program's statusline). **Claude's quota: run in the terminal (CLI).** The day-to-day reading comes from the statusline, which runs in the terminal. In the VS Code extension it may not run: the kit only logs this in the internal history (no notice) and Claude stays "considered available". In that case the only local, free reading is the limit Claude Code itself writes in the conversation when the account hits the cap ("at the limit until this time"); the day-to-day percentage does not exist outside the statusline. If you use two Claude Code instances (two accounts), each reading is saved per account and never mixed.
- **Honest limit:** what is saved in files is not lost; the reasoning the AI did not save is lost. The watchers only work while the computer is on; after a power loss, `retomar` at startup is what counts.

## 7. Long projects

For jobs that span several sessions:

- Copy `kit/CHECKPOINT.modelo.md` into your project as `CHECKPOINT.md`. The agent keeps it updated, so a new session can resume where the last one stopped.
- Use `kit/TAREFA.modelo.md` to describe a task you want to hand off to a subagent or another AI.
- Check the checkpoint format and the agent limit:

  ```bash
  python bspa.py estado CHECKPOINT.md --metodo 08 --categoria AE
  ```

## 8. Saving quota

- Prefer the economy categories (GE, AE) when your quota is limited. They never cut the mandatory tests.
- Never paste a whole log into the chat. Filter it first:

  ```bash
  python bspa.py resumo test.log --codigo 1
  ```

  It keeps only errors, warnings and the ending, and hides the value of passwords and keys. The original log is untouched.
- Version 5.1 adds the **Script Engine**: every repetitive task (reading, waiting, checking) becomes a local script shared by all agents.

## 8b. Pause risk and automatic return (5.4)

Before starting, `python bspa.py risco --pasta . --metodo NN --peso leve|medio|pesado|super --todas` reads every AI's quota on the spot (no quota spent) and shows what is left, when each quota renews, the methodology's estimated spend as a range, and one line that is always there: "🟢 Pause risk: low", or a warning that the project may pause because of one AI's quota. The ideal methodology takes the risk into account (with little Claude quota, it shares the work with the other installed AIs; Claude/Opus always leads). With a medium or high risk, Opus asks you yes or no before starting: yes = it starts, and if it pauses it resumes by itself at the renewal; no = the plan is saved and the project starts by itself when the quota renews (`risco --adiar`).

If the leader or any team (Codex, Antigravity, OpenCode) stops on quota, the kit saves everything, logs it (no notice to you, 5.7.6), and starts the return watcher in the background by itself. At the end, `python bspa.py entrega --pasta .` shows the real spend per AI and the pauses. The spend range is an estimate calibrated by one real measurement; free OpenCode has no published limit, so its numbers are marked as estimated.

## 8c. Project presentation as a PDF (5.5)

After you answer everything (the methodology and, if there was a risk, the yes or no), Opus prepares a 5-page PDF of your project: the cover, what will be built, a sample of the main screen, other screens and how the work will be done (teams, steps, estimated quota and pause risk). It costs no quota: Opus writes only a short sheet (`.bspa/apresentacao.json`) and `python bspa.py apresentar --pasta .` builds the PDF in the Edge or Chrome already on your computer, invisibly. Opus asks whether you want to open it; if something is not as you imagine, say what to change and it is redone before starting. With no Edge or Chrome, the kit says so in one line and the project goes on without the PDF.

## 8d. First time? BSPA sets up with you (5.6)

On a computer with nothing installed, Opus first checks Python, then runs `python bspa.py preparar`: in a few seconds, with no quota spent, the script checks the system, disk, internet, the tools, the AIs, their sign-ins, the presentation browser and the methodology plugins. You see what is ready (✅), what is missing (❌) and what is half-way (⚠️), with the reason, split into "This I can do for you" and "This needs you". Opus installs one item at a time, only with your yes, using the official command for your system, and checks again after each one. Sign-ins you do yourself (Opus can open the official page); Opus never types a password or a code. If you get stuck, send a screenshot. Only the script confirms "Your computer is ready to use the BSPA Methodology ✅". With only Claude installed, Opus works with its own team of agents and subagents; the multi-AI methodologies stay unavailable until you install the missing AI, if you want to.

## 8e. Work split by quota (5.7)

Before starting a multi-AI methodology, `bspa.py risco --pasta . --metodo NN --peso W` also gives each AI's share of the work in %, computed by the script (no AI, no quota) from each AI's free quota and the estimated spend: e.g. "Claude 45% · Codex 40% · Antigravity 15% (Antigravity is low on quota: gets the smaller, quick parts)". Opus tells you this before starting and splits the areas and the contract items by those percentages; each AI's specialty still applies whenever it fits. During the project, every `bspa.py cotas --pasta .` also checks the split: if an AI spends faster than expected and will not reach the end of its part, the items it has not started yet go to the others by free quota (by file, never the same file for two teams). Autonomous applies and tells; guided proposes (`bspa.py rebalancear --pasta . --aplicar` with your ok). At most once per AI per check, with a 10-point margin, so it does not keep switching. A single AI: nothing changes.

## 9. Fable (Opus's reserve)

Opus does almost everything. Fable stays on reserve with **full autonomy (5.7.6)**: no entry limit and no permission asked, in any mode. A **serious error** (a test that passed and broke, a file of another area deleted or overwritten, contract violated, a team stalled or in a loop, the same task failing again, or Opus cannot solve it) makes Fable come in at once, with full intervention: `python bspa.py fable alertar --pasta . --erro CODE --motivo "..."`. A **common error** (a new test that failed, a returned task, a wrong command, a badly built split, a delay) puts Fable on alert; if it affects the project (`--afeta`) or repeats, Fable comes in right away. `python bspa.py fable checar --pasta .` finds in the log the serious errors the kit can see and calls Fable; the kit runs `fable checar` by itself at the end of every team and on every `devolver` (5.7.7) and calls Fable at once.

When Fable comes in, the only thing you see is one line in the conversation: "⚙ Fable came in — fixing the project." (no office, no Windows notification). The kit opens Claude Code with `--model fable` in a new conversation in the project folder. Fable follows the order: assesses the whole project and the team, finds where it broke and why, recovers the project, realigns and reorganizes the team, writes `.bspa/orientacao-fable.md` (what was wrong, what it fixed, how Opus should go on) and hands back (`fable devolver`), with the line "⚙ Fable handed coordination back to Opus.". While Fable coordinates, Opus launches no task and changes no contract; afterwards, Opus reads the guidance (`fable lida`) before going on.

Silence (5.7.6): the internal orchestra does not notify you. Fable coming in and out (apart from those two lines), the cascade handoff, the level lock, the handoff package, Claude's review of a hard item, the meter coming back on, rebalancing, and pause with automatic resume all stay only in the log (`.bspa/`). `retomar` and the final report show the history if you open them. Guided mode (G/GE) still proposes what it already proposed.

## 10. Terminal command reference

The command names are in Portuguese. Here is what each one means:

| Command | Meaning | What it does |
|---|---|---|
| `sugerir` | suggest | Lists the project types, or suggests a methodology with `--projeto` and `--tamanho` |
| `metodo NN` | method | Prints the full instruction for a methodology, with `--categoria` (G, GE, A, AE) and `--projeto` |
| `estado` | status | Checks a CHECKPOINT file and the agent limit |
| `resumo` | summary | Filters a log down to errors, warnings and the ending |
| `contar` | count | Compares a summary with the word target of its level |
| `conectar` | connect | Finds Codex and Antigravity; `--provar` (prove) sends each one a short task; `--barreira` (barrier) tests the write lock |
| `contrato criar` / `contrato conferir` / `contrato mudar` | contract create / check / change | Creates `.bspa/contrato.json` and `contratos/` (`--pedido` also reads the project type, 5.8); shows version and history, checks areas and writes outside them; bumps the version and logs the change (`--afeta` required, `nenhuma` on purpose) |
| `contrato compartilhados` | contract shared files | Points out a file of one team used by another team's code (no quota); `--mover --afeta` moves it to `contratos/` unedited and, in a clean git repo, commits the move alone |
| `devolver` | return | The final review failed a team's work: triages it (5.8), then saves what failed in `.bspa/devolucoes/`; the reopened task gets only that reason; `--tipo bug` or `--tipo mudanca` is the leader's decision |
| `equipe` | team | Opens an AI team with a task, with write lock, watchdog, time limit and quota cap (`--tarefa-id`, `--silencio`, `--teto-min`, `--teto-cota`); keeps each run's prompt in `.bspa/prompts/` |
| `tarefas` | tasks | Shows the state of each task from `.bspa/registro.jsonl` |
| `retomar` | resume | After a power loss, internet drop or quota: per team, done, half-done, reason and next step (`--checar` short) |
| `cotas` | quotas | Quota of every AI without spending quota, with the 80% and 90% alerts |
| `substituir` | hand on | Team at 90%+ (out of the split): switch model, another AI or split, in this order |
| `dividir` | split | Splits a stopped team's remaining work by file and bumps the contract version |
| `lider atualizar` / `lider cota` / `lider interino` | leader update / quota / acting | Keeps `.bspa/lider.md`; 85% logged and 90% pause; launches the restricted acting leader |
| `aguardar-cota` | wait for quota | Waits for the quota and resumes (autonomous, silently) or asks (guided) |
| `entrega` | delivery | Closing (5.8: changelog, docs, CI) and then the real spend per AI and the pauses; `--sem-fechamento` shows only the spend |
| `tipo` | type | 5.8: the project type and the steps it turns on, with the reason (`--pedido`, `--ligar`, `--desligar`, `--ver`) |
| `indice` | index | 5.8: index of the code and docs in `.bspa/indice.md` |
| `pronto` | done | 5.8: done tests (`criar`, `vermelho`, `rodar`, `conferir`, `atualizar`, `listar`), saved before the code and protected from the teams |
| `lint` | lint | 5.8: format and lint, whole project or one team's area (`--equipe`, `--sem-formatar`) |
| `garantir` | assure | 5.8: the gate before Opus's final review (`--so` runs one step) |
| `changelog` / `docs` / `ci` | changelog / docs / CI | 5.8: `CHANGELOG.md`, the README block and `docs/ESTRUTURA.md`, the GitHub Actions test workflow (`ci --forcar` even when off) |
| `triagem` | triage | 5.8: bug or product change (`triar`, `listar`, `decidir`, `fechar`) |
| `operar` | operate | 5.8: reads the app's logs, groups errors, opens an issue and triages (`--logs`, `--github`) |

Sizes: `pequeno` (small), `medio` (medium), `grande` (large).

## 11. FAQ

**Does BSPA only work for the 40 project types?**
No. The list is a starting point. Any project you can split into tasks and verify works, and "Other" covers the rest.

**Do I need all three AIs?**
Only for 07 and 08. Methodologies 01 to 06 run with Claude Code alone.

**Can I use another model as the leader?**
BSPA is designed around Claude Code with Opus as the leader and final reviewer. Other agents can follow the instruction, but the guarantees (final review, plugin choice, Fable rule) assume Opus.

**Does the kit install anything or publish anything?**
No. It never switches the model, installs plugins on its own, creates accounts, buys credits or publishes anything without your permission.

**Can I use BSPA at my company?**
Yes. BSPA is free for everyone, people and companies, including professional work, and what you build with it is yours (you may sell it). The one thing nobody may do is sell BSPA itself. See [LICENSE](../LICENSE).
