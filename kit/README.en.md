# BSPA Methodology 5.0 | Quick guide

The full manual is in the PDF that comes with the kit. Portuguese version: [LEIA-ME.md](LEIA-ME.md).

## What changed from 4.0 to 5.0

- **Project type:** the kit suggests the methodology from the project type and size (40 types, in PROJETOS.en.md, plus "Other" for anything not listed). The suggestion is only a starting point, because any methodology works for any project.
- **Four categories in every methodology:** Guided, Guided Economy, Autonomous and Autonomous Economy (CATEGORIAS.en.md). The BSPA pairs remain: 01/03 and 02/04 (guided and autonomous), 05/06 (team and economy team).
- **Truly autonomous:** writes all the code and all the text without asking anything. API keys are requested only at the end, with the system ready.
- **Opus is always the leader.** Fable is no longer a choice and is Opus's reserve (5.3): Opus raises an alert to Fable (beyond the heavy weight, three attempts without a fix or a disorganized team), with no permission needed up to 2 times per project; after that, with permission.
- **Plugins:** a list of 69 plugins with source and key (plugins.json). Claude picks and installs them, only in the project folder.
- **Final review by Opus** in every methodology, including over the work of Codex, Antigravity and OpenCode.

## How to use

1. **In the chat:** attach only BSPA_5_0.en.md and say "Start a new project with the BSPA Methodology". The agent asks for the idea, suggests the methodology from the project type and asks for the category.
2. **In the Selector:** open Seletor_BSPA_5_0.html in the browser. Pick the project type and size, the methodology and the category. Copy or download the ready instruction.
3. **In Claude Code:** check with /model that the leader is Opus. The kit never switches the model or installs anything on its own.
4. **In long projects:** use CHECKPOINT.modelo.en.md as the base of the project's CHECKPOINT.md and TAREFA.modelo.en.md to delegate.

## From the terminal (Python 3.9+)

In the kit folder (on Windows, use py -3 if python does not open). Add `--en` anywhere in the command (or set `BSPA_LANG=en`) for English output in `sugerir`, `metodo`, `estado` and `contar`; `metodo --en` reads the English sheets (NUCLEO.en.md, metodos/NN.en.md). The command names are in Portuguese: `sugerir` = suggest, `metodo` = method, `estado` = state, `resumo` = summary, `contar` = count, `conectar` = connect, `equipe` = team, `contrato` = contract (`criar` = create, `conferir` = check), `tarefas` = tasks, `retomar` = resume, `cotas` = quotas, `substituir` = replace, `dividir` = split, `lider` = leader (`atualizar` = update, `cota` = quota, `interino` = acting), `aguardar-cota` = wait for quota, `escritorio` = office; sizes `pequeno/medio/grande` = small/medium/large.

~~~powershell
python bspa.py sugerir                                  # list the 40 project types
python bspa.py sugerir --projeto saas --tamanho medio --en  # suggested methodology and the 4 categories, in English
python bspa.py metodo 05 --categoria AE --projeto saas  # economy 05 becomes 06; rules, plugins and typical keys
python bspa.py metodo 01 --categoria A                  # autonomous 01 becomes 03
python bspa.py metodo 08 --categoria A --tarefa video
python bspa.py estado CHECKPOINT.md --metodo 08 --categoria AE
python bspa.py resumo testes.log --codigo 1
python bspa.py conectar                                 # checks Claude, Codex, Antigravity and OpenCode (uses no quota)
python bspa.py conectar --metodo 11                     # only the AIs of 11 (Claude, Antigravity, OpenCode)
python bspa.py metodo 10                                # 09 to 12 start in Autonomous Economy
python bspa.py conectar --provar --subagentes           # real proof with helpers: uses a little quota; only with permission
python bspa.py contrato criar --metodo NN --categoria CAT --pasta .                 # creates .bspa/contrato.json and the contratos/ folder
python bspa.py contrato conferir --pasta .              # version, history, overlapping or missing areas and writes outside the area
python bspa.py contrato mudar --pasta . --nota "route /api/orders got the total field" --afeta codex,opencode   # bumps the version (--afeta required; "nenhuma" on purpose)
python bspa.py contrato compartilhados --pasta .      # a file of one team used by another (no quota); --mover --afeta TEAMS moves it to contratos/ unedited
python bspa.py devolver --pasta . --equipe codex --tarefa-id 3 --falhou "route /api/orders returns 500" --teste "npm test"   # review failed: saves the reason
python bspa.py equipe --ia codex --pasta . --tarefa @task.md --tarefa-id 3   # team with lock, watchdog and time limit
python bspa.py tarefas --pasta .                        # state of each task from the log
python bspa.py conectar --provar --barreira             # barrier test: uses a little quota; only with permission
python bspa.py retomar --checar --pasta .              # at session start: what stopped and the quota alerts (short)
python bspa.py retomar --pasta .                        # per team: done, half-done, not started, reason and next step
python bspa.py cotas --pasta .                          # quota of every AI without spending quota (80% heads-up, 90% almost max)
python bspa.py substituir --pasta . --equipe codex      # team at 90%: model, another AI, split or pause (in this order)
python bspa.py dividir --pasta . --de codex --para claude,antigravity   # splits what is left, by file
python bspa.py lider atualizar --pasta . --nota "decision" --proximo "step"   # keeps .bspa/lider.md
python bspa.py lider cota 87 --volta 21:40 --pasta .    # leader quota (no number: read from the office); 85% warns, 90% pauses
python bspa.py aguardar-cota --pasta .                  # waits for the leader quota and resumes (autonomous) or notifies (guided)
python bspa.py lider interino --pasta .                 # leader quota ran out suddenly: acting leader only finishes, joins and tests
python bspa.py fable alertar --pasta . --motivo "what got stuck" --tentativas "what was tried"   # Opus raises an alert to Fable
python bspa.py fable esperar --pasta .                 # Opus waits for Fable to hand back (no quota spent)
python bspa.py fable devolver --pasta .                # Fable hands back to Opus (needs .bspa/orientacao-fable.md)
python bspa.py fable lida --pasta .                    # Opus reads Fable's guidance and launches tasks again
python bspa.py fable estado --pasta .                  # Fable coordinating or on reserve, and entries used
python bspa.py risco --pasta . --metodo 08 --peso medio --todas   # quota pause risk (no quota spent) and the ideal one by risk
python bspa.py risco --pasta . --adiar --ia claude     # "no" answer: plan ready, starts by itself when the quota renews
python bspa.py entrega --pasta .                       # at the end: real spend per AI and the quota pauses
python bspa.py apresentar --pasta . --metodo 08 --peso medio   # project presentation as a PDF (no AI, no quota)
~~~

The 4.0 codes still work: --modo N becomes Guided, A becomes Autonomous, E becomes Autonomous Economy.

- **metodo:** returns the core, the sheet of the final methodology (with the pairs applied), the category, the leadership, the plugin rule, the project subjects and the final review.
- **sugerir:** starting methodology by type and size, and what it becomes in each category.
- **estado:** checks the eight CHECKPOINT fields and the active limit (write "ativos: N" in State and version).
- **resumo:** pulls error signs, warnings and the ending out of a log, hiding only the value of passwords and keys. "0 errors" does not count as an error. The original log stays intact.
- **contar:** compares a summary with the word target of its level.
- **conectar:** finds Codex (including the one bundled with the VS Code extension), Antigravity (the `agy` command line first, in ~/.gemini/bin; otherwise the Antigravity IDE) and OpenCode (the `opencode` command). With --provar, it sends a short task to each AI (`codex exec`, `agy -p`, `opencode run` on the free DeepSeek V4.1 Flash; `--modelo go` uses the OpenCode Go Flash). With --subagentes, each AI also calls one helper and returns BSPA-SUB-OK. With `--metodo NN`, it checks only the AIs of that methodology. Without the proof of every AI in the team, the methodology is logged as partial. With `--provar --barreira`, each real AI is told to write outside its area in a temporary folder and the kit must block it (uses a little quota; only with permission).
- **contrato criar:** creates `.bspa/contrato.json` (a template with the explanation inside, in the `_como_usar` key) and the `contratos/` folder. It does not overwrite; `--forcar` overwrites. Areas are folders (ending in /) or files, relative to the project folder, and accept the `*` wildcard. `contratos/` holds the types, routes and schemas used by more than one team; only the leader (claude) changes it. `teto_min` 0 = no limit. `teto_cota` = quota points (%) one run of each team may spend, 0 = no cap (only Codex and Antigravity report their quota). General files every team uses (`package.json`, global CSS, config, main routes) go in the leader's area. `versao` starts at 1 and `historico` keeps each change (version, date, what changed in one line, affected teams).

  ~~~json
  {
    "areas": {"claude": ["contratos/", "README.md"], "codex": ["backend/"], "antigravity": ["frontend/"], "opencode": ["testes/"]},
    "contratos": "contratos/",
    "teto_min": {"codex": 0, "antigravity": 0, "opencode": 0},
    "silencio_min": 15,
    "versao": 1,
    "historico": [{"versao": 1, "data": "2026-12-18", "mudou": "contrato criado", "afeta": []}]
  }
  ~~~

- **contrato mudar:** the leader edits the contract or `contratos/` and runs this command: it bumps the version and writes to the history the `--nota` line and the teams in `--afeta`. `--afeta` is required: a notice never goes out without saying who was hit; a change that affects no team takes `--afeta nenhuma`.
- **contrato compartilhados:** reads the files' imports and links (no AI, no quota) and points out a file in one team's area that another team's code uses. With `--mover --afeta TEAMS` (and the teams stopped), it moves it to `contratos/<path>` byte for byte (hash checked), bumps the version with the note "moved unedited" and lists the files that need the new path; the leader fixes the paths in a separate change and runs the integration test. In a git repo with no pending changes, `--mover` commits the move by itself, alone (git shows a pure rename, no edits); with pending changes, it does not mix them in and only warns. It never overwrites a file already in `contratos/`. `--arquivo` picks a file by hand. `contrato conferir` also warns when it finds one.
- **devolver** (return): the final review failed a team's work: `--equipe`, `--tarefa-id` and `--falhou` (what failed, not just that it failed), with optional `--teste`, `--arquivo` and `--reproduzir`. It writes `.bspa/devolucoes/<task>.md` and the log; `tarefas` shows the task as returned with the reason. When the team is reopened on the same task, the kit adds only that reason to the task, not the whole review; once the task is done, it no longer comes back.
- **contrato conferir:** shows the current version and the history, and points out overlapping areas, area folders and files that do not exist, and what each team touched outside its area according to the log (blocked writes and files changed outside the area found at the end of each `equipe`). Exits with code 1 if it finds a problem.
- **equipe:** opens Codex, Antigravity or OpenCode in its own window with a task, showing progress, helpers called and the code changing. `--ajudantes N` asks the team to use N helpers. It adds to the task the team's area, the contract version and the warning "contratos/ is read-only; do not write outside your area". The version used at the start goes to the log (`contrato_versao`).
  - **Write lock:** when the AI reports editing a file outside the team's area (or inside `contratos/`), the kit undoes it at once (restores the content the file had when the team started, or deletes the file if it was new), shows "✖ barrado: path" and writes it to the log. A write made by a terminal command does not show up as an edit: the kit compares the files at the end, logs what changed outside the area and `contrato conferir` shows it. If the change hit the area of another team that is not running, the kit also undoes it (restores the content, brings back a deleted file or deletes a new one); the leader's area, `contratos/` and files outside every area only get the warning, since they may be the leader's.
  - **Watchdog:** `--tarefa-id N` reserves the task in the log. While the AI shows activity, the kit writes "vivo" (alive, at most once a minute). Silence beyond the limit (15 min, or the contract's, or `--silencio`) stops the AI and marks "liberada (sem sinal)" (freed, no signal); if the AI crashes, "liberada (caiu, código X)" (freed, crashed, code X); if it ends well, "feita" (done). If the task is already reserved by another team with a recent signal, `equipe` refuses.
  - **Time limit:** `--teto-min` (or `teto_min` in the contract). Past the time, it stops the team and marks "liberada (teto de tempo)" (freed, time limit). The leader decides the rest.
  - **Quota cap:** `--teto-cota` (or `teto_cota` in the contract): how many quota points (%) the run may spend, measured from the start. Past it, it stops the team and marks "liberada (teto de cota)" (freed, quota cap). It works only where the AI reports its quota (Codex through its own stream, Antigravity through `agy usage`); on free OpenCode the kit warns and only the time limit applies.
  - **Run prompt:** the exact text the team received (task, area, warnings and return reason) is kept in `.bspa/prompts/`, and the log points to the file together with the AI, model and version.
  - Without a contract, `equipe` works as before, with no lock, and warns. The log and the watchdog always apply.
- **tarefas:** shows the state of each task (reserved, done or free, and the reason) computed from the log. A reservation with no signal for longer than the limit counts as free (covers a computer that was turned off). `--silencio MIN` changes the limit.
- **Log** (`.bspa/registro.jsonl`): only appends lines, never rewrites. Each line has time, team, AI, model, AI version, task summary (hash), task id, contract version, event (reservou, vivo, barrado, fora_da_area, feita, liberada: reserved, alive, blocked, outside the area, done, freed), detail and exit code.
- **escritorio:** sends events to the optional robot office (local only, 127.0.0.1).

- **Emergency recovery and quota** (multi-AI). Startup rule: put in the project's CLAUDE.md "when you start, run `python bspa.py retomar --checar --pasta .`".
  - **Why it stopped** (in the log, no guessing): the computer started after the last "vivo" = power loss or restart; AI network error = internet; AI limit warning = quota (with the time it comes back, if the AI says); otherwise, "crashed". The real warnings of Codex, Antigravity and OpenCode are in lists that are easy to adjust in `bspa.py` (`AVISOS_COTA`, `AVISOS_REDE`).
  - **retomar** (resume): per team, what is done, half-done and not started, the reason, how long it has been stopped, the last snapshot and the next step. `--checar` is short; `--continuar` ends the leader pause.
  - **Items and snapshots:** `equipe` asks the AI to mark its items in `.bspa/itens-<team>.json` (the task's numbered items are already there) and saves by itself, every `foto_min` minutes, the area files that changed (`.bspa/fotos/`). The task is kept in `.bspa/tarefas/` to relaunch.
  - **cotas** (quotas): measures quota without spending any: Claude through the statusline (office `/api/snapshot`), Codex through `rate_limits` (the `equipe` stream and `~/.codex/sessions`), Antigravity through `agy usage --json` (per model group), free OpenCode only through the limit warning. 80% = heads-up, 90% = almost max (`alerta_cota` in the contract): alert in the log, the office and `.bspa/alertas.jsonl`. `equipe` checks before launching (at 90% it launches only with `--ignorar-cota`) and every `cota_min` minutes.
  - **substituir** (replace; team at 90%), in this order: 1) switch model only where the model has a separate quota and is in `modelos_permitidos` (OpenCode per model; Antigravity per group, "Gemini Models" or "Claude and GPT models"; Claude and Codex have one window and skip); 2) another same-level AI with quota, which gets only what is left; 3) split among the ones left; 4) pause until it is back (`aguardar-cota --equipe`). Paid API keys are not part of the normal flow (`orcamento_api` stays 0).
  - **dividir** (split): proposes splitting what is left by file (items touching the same file go together; the half-done item goes to one team only and is tested before going on). Back in under 30 min: recommends waiting. Guided (G/GE, `categoria` in the contract) only shows it and asks for the ok (`--aplicar`); autonomous (A/AE) applies it (`contrato mudar` bumps the version) and tells. Ready tasks go to `.bspa/tarefas/`.
  - **lider** (leader): `atualizar` keeps `.bspa/lider.md` (plan, decisions, who has what, next step). `cota N` (or read from the office): at 85% warns with the time it comes back; at 90% saves `lider.md` and a snapshot of every team and pauses (`.bspa/pausa.json`, log "pausado (cota do líder 90%)"): no new task; whoever is working finishes the current item and stops. Limits in `lider_cota`. `interino` launches the contract's `lider_interino` (codex, antigravity or nenhum) with a restricted task: finish what is planned, join the parts, run the integration test; it does not change the plan, split a new area or do the final review.
  - **aguardar-cota** (wait for quota): waits without spending quota. Autonomous: opens Claude in a NEW conversation (`claude "request"`) that reads `lider.md` and runs `retomar`. Guided: notifies through the office and a Windows notification. Weekly limit: tells the date and suggests going on with the other AIs or waiting.
  - **permissoes_retomada** (contract, 5.2.3): **off by default** (`false`). With `true`, the Claude reopened by `aguardar-cota` in autonomous mode gets only `--permission-mode acceptEdits` (accepts file edits without a click; terminal commands still ask for permission). The kit never uses `--dangerously-skip-permissions` for Claude. Without the field, or with any value other than `true`, the command is the same as before.
  - **Honest limit:** what is saved in files is not lost; the reasoning the AI did not save is lost. The watchers only work with the computer on; after a power loss, `retomar` at startup is what counts.
- **fable** (5.3, Opus's reserve): `alertar --motivo "..." [--tentativas "..."]` is Opus raising an alert to Fable when the problem is beyond the heavy weight, after three attempts along different paths without a fix, or with a disorganized team it cannot reorganize. No permission is needed for up to `fable.max_entradas` entries per project (default 2; 0 = always asks); past that, the kit warns and asks the user (`alertar --permitido` after the yes, which does not count toward the limit). The kit writes `.bspa/fable.json` and `.bspa/fable-alerta.md`, logs it (`alerta_fable`, `fable_entrou`, `fable_aberto`), notes it in `lider.md`, tells the owner (screen, office and Windows notification) and opens Claude Code with `--model fable` (`fable.modelo` in the contract) in a NEW conversation in the project folder, the same way `aguardar-cota` does (and with the same `permissoes_retomada` rule). While Fable coordinates, Opus's `equipe`, `contrato mudar`, `contrato compartilhados --mover` and `devolver` are refused; Fable uses `--pelo-fable` (its conversation also inherits `BSPA_COORDENADOR=fable`). Teams already working go on. `devolver` is accepted only with `.bspa/orientacao-fable.md` written in this entry (what was wrong; what was fixed; how Opus should go on); after that, until Opus runs `lida` (which shows the guidance), no new task goes out. `esperar` waits for Fable to hand back without spending quota; `estado` shows the situation and entries used. **Limit (owner's decision):** there is no script watcher; only Opus calls Fable. If Opus gets stuck or does not notice the error, nobody calls Fable.
- **risco** (risk, 5.4): reads every AI's quota on the spot, from the same sources as `cotas` (Claude from the statusline/office, Codex from `rate_limits`, Antigravity from `agy usage`, OpenCode from the local database `~/.local/share/opencode/opencode.db`, read-only and without the account tables), and shows "Quota available now" (100% minus the fullest window), "Renews" (date and time of each window), "Estimated spend" (a range per AI, from the weight `leve|medio|pesado|super` and the methodology) and the risk line: 🟢 low, or 🟡/🔴 with "This project may pause because of <AI>'s quota limit. If it pauses, everything is saved and it goes on by itself when the quota renews". The risk compares the range with what is left up to 90% (where the kit pauses or replaces) in each window. **Estimate:** the range starts from the only real measurement (a light site on 08 in autonomous economy: Claude ~3% and Codex ~2% of the 5-hour window); the conversion to the week (×0.2) was not measured. Free OpenCode: the limit is not published; the kit counts today's requests and shows "estimated"; when the limit hits, the error carries `retryAfterMs` and the kit knows the return time. `--todas` rates all 12, marks "does not fit the quota now" and gives the ideal one by risk (with little Claude quota, one that shares the work with the installed AIs; Claude always leads). `--adiar` (the "no" answer) writes a start pause and turns on the watcher that starts the project by itself at the renewal.
- **Automatic return** (5.4, `volta_automatica` in the contract, default `true`): when the leader pauses at 90% or any team (Codex, Antigravity, OpenCode) stops on quota, the kit starts `aguardar-cota` in the background by itself, with no window and no quota spent, and warns ("PROJECT PAUSED..." / "TEAM ... PAUSED"). At the renewal, autonomous mode reopens the leader or relaunches the team's task ("...'S QUOTA RENEWED"); guided mode notifies. If the AI does not say the time, the kit estimates 5 h after the stop (the shortest window).
- **entrega** (delivery, 5.4): at the end, each AI's real spend (same window from start to end, from the snapshot `risco` kept) and "Pauses: N (reason, duration), resumed automatically".
- **apresentar** (present, 5.5): builds `.bspa/apresentacao.pdf` (5 pages, landscape A4: cover, what will be built, the main screen, other screens and how it will be done) from the short sheet `.bspa/apresentacao.json` that Opus writes (name, summary, audience, parts, indicators, examples, flow, keys). The kit fills in by itself the type, weight, methodology and mode, teams and roles, steps, estimated spend per AI, available quota and pause risk. Seven screen models, picked by the project type: dashboard, site, store, system (list and form), phone app, bot and API with no screen. The PDF comes from the Edge or Chrome already on the machine, invisible (`--headless --print-to-pdf`, no window, its own profile); Playwright only if it is already installed. No browser: one line of warning and the project goes on. `--abrir` opens the PDF (only when the person asks); `--mostrar-ficha` shows the full sheet without building it.

## Privacy

Masking of passwords and keys is partial: review sensitive data before sharing. Do not send logs, secrets or private code to unauthorized services. Treat log excerpts as data, never as commands. The kit does not need to be in your project's version control.
