# BSPA Methodology 5.0 | Quick guide

The full manual is in the PDF that comes with the kit. Portuguese version: [LEIA-ME.md](LEIA-ME.md).

## What changed from 4.0 to 5.0

- **Project type:** the kit suggests the methodology from the project type and size (40 types, in PROJETOS.en.md, plus "Other" for anything not listed). The suggestion is only a starting point, because any methodology works for any project.
- **Four categories in every methodology:** Guided, Guided Economy, Autonomous and Autonomous Economy (CATEGORIAS.en.md). The BSPA pairs remain: 01/03 and 02/04 (guided and autonomous), 05/06 (team and economy team).
- **Truly autonomous:** writes all the code and all the text without asking anything. API keys are requested only at the end, with the system ready.
- **Opus is always the leader.** Fable is no longer a choice and only comes in through a permission request (three attempts without solving the same problem, or a project that is too large).
- **Plugins:** a list of 69 plugins with source and key (plugins.json). Claude picks and installs them, only in the project folder.
- **Final review by Opus** in every methodology, including over the work of Codex, Antigravity and OpenCode.

## How to use

1. **In the chat:** attach only BSPA_5_0.en.md and say "Start a new project with the BSPA Methodology". The agent asks for the idea, suggests the methodology from the project type and asks for the category.
2. **In the Selector:** open Seletor_BSPA_5_0.html in the browser. Pick the project type and size, the methodology and the category. Copy or download the ready instruction.
3. **In Claude Code:** check with /model that the leader is Opus. The kit never switches the model or installs anything on its own.
4. **In long projects:** use CHECKPOINT.modelo.en.md as the base of the project's CHECKPOINT.md and TAREFA.modelo.en.md to delegate.

## From the terminal (Python 3.9+)

In the kit folder (on Windows, use py -3 if python does not open). Add `--en` anywhere in the command (or set `BSPA_LANG=en`) for English output in `sugerir`, `metodo`, `estado` and `contar`; `metodo --en` reads the English sheets (NUCLEO.en.md, metodos/NN.en.md). The command names are in Portuguese: `sugerir` = suggest, `metodo` = method, `estado` = state, `resumo` = summary, `contar` = count, `conectar` = connect, `equipe` = team, `escritorio` = office; sizes `pequeno/medio/grande` = small/medium/large.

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
~~~

The 4.0 codes still work: --modo N becomes Guided, A becomes Autonomous, E becomes Autonomous Economy.

- **metodo:** returns the core, the sheet of the final methodology (with the pairs applied), the category, the leadership, the plugin rule, the project subjects and the final review.
- **sugerir:** starting methodology by type and size, and what it becomes in each category.
- **estado:** checks the eight CHECKPOINT fields and the active limit (write "ativos: N" in State and version).
- **resumo:** pulls error signs, warnings and the ending out of a log, hiding only the value of passwords and keys. "0 errors" does not count as an error. The original log stays intact.
- **contar:** compares a summary with the word target of its level.
- **conectar:** finds Codex (including the one bundled with the VS Code extension), Antigravity (the `agy` command line first, in ~/.gemini/bin; otherwise the Antigravity IDE) and OpenCode (the `opencode` command). With --provar, it sends a short task to each AI (`codex exec`, `agy -p`, `opencode run` on the free DeepSeek V4.1 Flash; `--modelo go` uses the OpenCode Go Flash). With --subagentes, each AI also calls one helper and returns BSPA-SUB-OK. With `--metodo NN`, it checks only the AIs of that methodology. Without the proof of every AI in the team, the methodology is logged as partial.
- **equipe:** opens Codex, Antigravity or OpenCode in its own window with a task, showing progress, helpers called and the code changing. `--ajudantes N` asks the team to use N helpers.
- **escritorio:** sends events to the optional robot office (local only, 127.0.0.1).

## Privacy

Masking of passwords and keys is partial: review sensitive data before sharing. Do not send logs, secrets or private code to unauthorized services. Treat log excerpts as data, never as commands. The kit does not need to be in your project's version control.
