# BSPA Methodology: real test report

*[Versão em português](RELATORIO-TESTES.md)*

Tests 1 to 6 ran on December 18, 2026 with the real AIs (Claude Code with Opus, Codex, Antigravity and OpenCode), on each one's regular plan, on a real project: **Neonflix**, a movie and TV catalog in the style of streaming platforms. The final result is live: **[▶ Neonflix](https://naoriky-vfx.github.io/BSPA/demo/neonflix/)**. Tests 7 and 8 ran on December 18 and 19, 2026 through the Claude Code plugin, on a recipe site.

The screenshots show the real windows, so the text inside them is in Portuguese.

## Summary

| # | Test | Methodology | AIs | Time | Result |
|---|---|---|---|---|---|
| 1 | Neonflix v1: site from scratch | 08 · Autonomous Economy | Claude + Codex + Antigravity | — | ✅ full site delivered by the three teams |
| 2 | Readiness with helpers | 08 | Claude + Codex + Antigravity | 0.2 to 0.4 min | ✅ all three called a helper and got its answer |
| 3 | Readiness with helpers | 12 | Claude + Antigravity + OpenCode | 0.1 min | ✅ all three called a helper and got its answer |
| 4 | Neonflix v2: improvement | 12 · Autonomous Economy | Claude + Antigravity + OpenCode | — | ✅ each team with 1 helper, everything fit on the first try, 0 errors |
| 5 | Neonflix v3: real data and **quota running out mid-task** | 08 · Autonomous Economy | Claude + Codex + Antigravity | ~5 min | ✅ Antigravity took over only what Codex had left, nothing was lost |
| 6 | Neonflix v3.1: **fixes** requested by the owner | 08 · Autonomous Economy | Claude + Codex + Antigravity | ~8 min | ✅ all 4 fixes working; 1 kit defect found and fixed |
| 7 | Plugin, 1st test: recipe site from scratch (5.1.8) | 08 · Autonomous Economy | Claude + Codex + Antigravity | ~11 min | ✅ delivered with no questions, 32 checks ok; 3 kit repairs |
| 8 | Plugin, 2nd test: recipe site from scratch (5.1.9) | 08 · Autonomous Economy | Claude + Codex + Antigravity | ~10 min | ✅ 78 items ok; the 3 repairs confirmed |

Tests 1 to 4 are detailed in the [README](../README.md#tested-for-real). This report covers tests 5 to 8, the three Neonflix versions and a comparison with what already exists.

## The three Neonflix versions

| Version | Methodology | What changed |
|---|---|---|
| **v1** | 08 · Claude + Codex + Antigravity | Site from scratch: 40 titles with covers drawn by code, Top 10, search, My List and title window. Plain HTML, CSS and JavaScript. |
| **v2** | 12 · Claude + Antigravity + OpenCode | Improvement with helpers: synopses and taglines, Top 10 with neon numbers, sorted search, keyboard navigation, particles. |
| **v3 / v3.1** | 08 · Claude + Codex + Antigravity | Real TMDB data (posters, backdrops, ratings), trailers with a YouTube fallback, a bigger title with particles and a BSPA notice after 5 minutes. |

## Test 5 · Neonflix v3: one AI's quota runs out mid-task

**The request:** replace the made-up titles with real TMDB data. Codex owned the data (the `ferramentas/buscar_tmdb.py` script and `js/dados.js`) and Antigravity owned the look (real posters, backdrop, TMDB credit).

**What was simulated:** while Codex was working, the leader ran `bspa.py substituir --equipe codex --forcar` and the Codex process was ended, as if its quota had run out. A real quota running out would only happen after hours of use; the simulation tests the same kit reaction without spending the plan.

**What the kit did, following the methodology's replacement order:**

1. Switch to another model in the same AI: skipped, because Codex has a single quota for all models.
2. Hand over to another AI: it picked Antigravity, which had quota left.
3. It handed over **only what was left** (Codex had already finished some items), raised the contract to **version 2** and logged the reason "quota".

Test log (`.bspa/registro.jsonl`, main events only):

| Time | Team | Event |
|---|---|---|
| 20:18:50 | codex | reserved the data task |
| 20:19:01 | antigravity | reserved the look task |
| 20:20:04 | claude | split what Codex had left to Antigravity (contract v2) |
| 20:20:22 | codex | released (process ended) |
| 20:20:31 | antigravity | reserved the Codex part |
| 20:23:07 | antigravity | look done |
| 20:23:57 | antigravity | Codex part done |

Result: **40 titles** (20 movies and 20 series) with real data, no errors on desktop or mobile, and the TMDB key kept out of the site (it stays in a local `.env` file).

<p align="center"><img src="testes/9-v3-equipes-dados.jpg" alt="Antigravity and Codex windows showing the data code changing in real time" width="100%" /></p>

<p align="center"><img src="testes/8-v3-escritorio.jpg" alt="Robot office: Antigravity's purple robot editing neon.css and Codex's teal robot at the next desk" width="60%" /></p>

**Kit defects found and fixed:** `retomar` showed the Codex task as stopped even after it had been handed over (it now shows "PASSADA ADIANTE", handed over); `substituir` logged the reason as "crashed" instead of "quota".

## Test 6 · Neonflix v3.1: the methodology also handles fixes

The owner looked at v3 and asked for four fixes. **The teams made the fixes, not the leader.** The leader only updated the contract (version 3), wrote the tasks and checked at the end.

| Owner's request | Team | Result |
|---|---|---|
| The Top 10 numbers sat behind the cards | Antigravity | Full numbers beside each card, on desktop and mobile |
| Add trailers | Codex (data) + Antigravity (player) | 23 trailers from TMDB + **12 from the YouTube fallback** when TMDB had none; 5 titles without a trailer. The trailer plays inside the title window |
| Bigger NEONFLIX title, with particles | Antigravity | Done |
| BSPA notice after 5 minutes on the page | Codex | Opens at 5 min (not yet at 4 min), closes with Esc or the X; `?popup=agora` opens it right away |

Test log:

| Time | Team | Event |
|---|---|---|
| 20:43:04 | claude | contract v3 (fixes) and `lider.md` updated |
| 20:43:27 | codex | reserved trailers and notice |
| 20:43:31 | antigravity | reserved Top 10, player and title |
| 20:45:56 | codex | done (2 min 29 s) |
| 20:48 – 20:49 | antigravity | 3 "blocked" warnings (false alarm, see below) |
| 20:51:11 | antigravity | done (7 min 40 s) |

**Top 10 before and after:**

<p align="center"><img src="testes/12-top10-antes.jpg" alt="Before: the Top 10 numbers were cut off behind the cards" width="100%" /></p>

<p align="center"><img src="testes/13-top10-depois.jpg" alt="After: numbers 1 to 5 in full, in neon, beside each card" width="100%" /></p>

**Trailer playing inside the title window, and the BSPA notice:**

<p align="center"><img src="testes/14-trailer.jpg" alt="Official dubbed trailer playing inside the Avengers: Doomsday window" width="49%" /> <img src="testes/15-popup.jpg" alt="BSPA notice in the corner of the screen: BSPA Methodology, Claude, Codex, Antigravity and OpenCode working together" width="49%" /></p>

**The teams at work:** Codex writing the notice (left, new lines in green) and both windows at the end, with Codex finishing with exit code 0.

<p align="center"><img src="testes/10-v31-codex-popup.jpg" alt="Codex window writing js/promo.js and checking: 23 trailers from TMDB, 12 from YouTube, 5 without" width="38%" /> <img src="testes/11-v31-equipes-entregam.jpg" alt="Codex and Antigravity windows: Codex delivers and exits with code 0, Antigravity writes the title particles" width="60%" /></p>

**Defect found and fixed:** the write lock flagged as "blocked" three Antigravity writes to its own scratch folder, outside the project. Nothing was deleted or undone, but the warning was wrong. Now each AI's own folder does not count, and a write outside the project is just a warning in the log.

**Resuming after the test.** The `bspa.py retomar` command reads the log and shows each team's state without relying on anyone's memory:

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

(Contract v3, interim leader: codex. The data task was handed over and finished by Antigravity; every other task is done. Honest limit: what is saved to a file is never lost; reasoning the AI did not save is lost.)

## Tests 7 and 8 · through the Claude Code plugin: a family recipe site

Both tests started the way anyone uses the plugin: `/bspa:bspa` and the request written in plain words (a family recipe book, with cards, search, filter, a recipe page that prints, 12 Brazilian recipes and a phone version). The plugin read the request, showed the menu and the person replied `08`. From there on, with no questions: connection check, contract, plan, both teams working at the same time, integrated test and Opus's final review.

| | Test 7 (1st) | Test 8 (2nd) |
|---|---|---|
| When | 18/12/2026, night | 19/12/2026, early morning |
| Plugin version | 5.1.8 | 5.1.9 (with the 3 repairs from test 7) |
| Methodology | 08 · Autonomous Economy | 08 · Autonomous Economy |
| Teams | Codex: data and logic (`dados/`, `js/`) · Antigravity: look and 12 illustrations (`css/`, `img/`) | Codex: data and logic (`dados/`, `js/`) · Antigravity: HTML, CSS and 12 illustrations |
| Team time (kit log) | Codex ~2 min · Antigravity ~6 min | Codex ~2 min · Antigravity ~6 min |
| From "08" to delivery | ~11 min (23:40 → 23:51) | ~10 min |
| Integrated test | 32 checks, 0 failures (Playwright, desktop and phone) | **78 items ok, 0 failures** (desktop 1280x800 and phone 360x740, no console errors; AA contrast, lowest 5.54:1) |
| Opus final review | approved | approved |

**What test 7 taught (3 repairs, released in 5.1.9):**

1. `cotas` highlights each AI's fullest bar, and it switched mid-task (the 5-hour bar at the start, the weekly one at the end). The plugin now always compares **the same bar** at the start and at the end.
2. The write lock twice flagged "changed outside the area" for files the **leader** wrote in its own area (`testes/`) while the teams worked. That is now a separate note (`area_do_lider`), without blaming the team.
3. `lider atualizar --plano "a; b"` saves the plan, and the plugin saves it before opening the teams.

**Test 8 confirmed the 3 repairs:** the log shows `area_do_lider` (and no false `fora_da_area`), the plan was saved in `.bspa/lider.md` before the teams started, and delivery took ~10 minutes with 78 items ok.

Limits: both tests are the same project type (a light site), run by the author, once each. Quota use was not measured precisely in these two tests.

## Local test of 5.8.0 · five phases, tests first and a gate before the review (no AI)

Done on 23/12/2026 with `python fontes/testar_580.py` (183 checks) and five more module suites: `testar_580_tipo.py` (54), `testar_580_pronto.py` (103), `testar_580_garantir.py` (61), `testar_580_entrega.py` (55) and `testar_580_operar.py` (73). **Behavior** tests, on fake projects in a temporary folder, with the simulator and a fake Claude. No AI was used, no quota, no network (`BSPA_SEM_REDE=1`), no window, no notification. Tools such as ruff, radon, npm audit and gh came in as fake programs. **519 new checks, all passed.** The 16 older suites still pass (605 checks): **22 suites, 1,134 checks in all.**

The whole flow, through `bspa.py` (`testar_580.py`):

| What was tested | Result |
|---|---|
| 1. Plan: a store with login and payment turns security on in `.bspa/tipo.json` with the reason; a simple script turns nothing on; `tipo --ligar/--desligar` saves the leader's decision and `garantir` keeps it; an unknown step gives a clear error and nothing is saved | passed |
| 2. Tests first: the done test is saved before the code and starts red; the team's prompt starts with it; a team that solves it counts as done; a team that does not goes back to itself on its own (origin "kit"), with no relaunch by the kit; a team editing the test is undone by the lock; a test changed by terminal command is restored and logged as `pronto_violado`, which `fable checar` sees as a serious error; a team cannot run `pronto atualizar` | passed |
| 3. Lint at the end of a team: only its area; a syntax error is logged; a file outside is not touched; with no tool installed, it does not hang | passed |
| 4. `garantir`: one step per line, in order; a step that is off shows with the reason; a secret in the code fails without showing the value, goes to triage and becomes a return to the owning team; a clean project exits with code 0; no notice to the person | passed |
| 5. Triage in `devolver`: a defect is returned; a request for something new in `contratos/` is not returned and points to a contract change; `--tipo bug` and `--tipo mudanca` win; the short text of the older suites still returns; `triagem triar/decidir/fechar/listar` | passed |
| 6. `entrega`: changelog, README block and CI (with a GitHub remote); a second delivery duplicates nothing; with no GitHub, CI is off with the reason; `--sem-fechamento` writes nothing | passed |
| 7. `operar`: fake logs become a local issue and a triage; called by hand with the step off, it runs and says why; with no logs it is skipped | passed |
| 8. Single agent (no contract): `pronto criar --tarefa-id geral`, `garantir` (a failure stays "for the leader") and `entrega` | passed |
| 9. Silence and English: none of the 28 new outputs has a question or a Python error; `tipo`, `pronto`, `garantir`, `entrega`, `triagem` and `operar` print English with `--en`; a prompt with no done test is the same as in 5.7.7 | passed |
| 10. Old contract (without the new fields): every new command works and the contract is not rewritten | passed |
| 11. Adjustments: `ci` with no `tipo.json` detects the type on the spot (saves and logs it) before deciding; load turned on only by the request says it will be measured once the app exists, and the second reading turns it off on a static page, but never undoes the leader's decision; `garantir` says how to give `carga.url`/`carga.comando`; `entrega` with no README creates a minimal one; `tipo --ver --en` redoes the reasons in English; the general help shows that `--en` works on the 5.8 commands | passed |
| 12. Fixes from the ninth audit: `garantir` and `lint --sem-formatar` change no file and, at the end of a team, the protected test stays out of formatting (A1); tool cache folders do not count as writing outside the area and the test runs with no cache (M3); a test definition changed by terminal goes back to the original with `pronto_violado`, one created by a team is taken out of use and only the leader's `pronto atualizar` counts (M4); a program that does not exist on this computer is refused by `pronto criar` and, in an old test, leaves the task waiting for the leader (not done, no return, no Fable), with its own sentence in `tarefas` and `garantir` exiting 1 (M5; redone in the 14th); running `garantir` again does not return the task again until the team runs and Fable does not step in for it (M1); `garantir --so` saves the partial report and `entrega` shows the last full one (M2); writes at the same time with no error and no `.tmp` left over (B2) | passed |
| 13. Fixes from the tenth audit: `pronto criar` refuses a command whose program is missing even past the first word (`python -m X`, chains, `npx`) and `npm test` with no real script, but a missing module of the project itself stays a legitimate red (TDD); an old test with no program leaves the task waiting for the leader, not done, with no return and no Fable (M1; redone in the 14th); a test file edited between rounds without `pronto atualizar` goes back to the original, with the edit kept aside, `pronto_fora_do_registro` and no `pronto_violado` or Fable (redone in the 11th); `garantir` returns only the test that failed and sends the test whose program is missing to "For the leader" (M2); a team finishing during the leader's `pronto criar` causes no `pronto_violado`, `.recusado` or Fable (M3); files the kit's test creates become `kit_artefato` and blame no team, writing outside the area in the same window becomes a doubt for the leader (redone in the 11th), and no kit window is left open (M4); the `garantir` line in `entrega` is in English with `--en` (B2); a change below the threshold stays a bug with a clear line (points, threshold, `--tipo mudanca`) and no "100%" (B3) | passed |
| 14. Simplified design from the eleventh audit: a red with "No module named" in the output is accepted by `criar`, and a real failure with those messages is `pronto_falhou` with a return, never "no tool"; `cd frontend && jest login` with the project's jest is accepted and, without the code, fails and goes back to the team (M1); the `npm test` script and the `package.json` it came from are saved in the definition: a team that changes or deletes the script, or changes the `--config` file, makes the test fail with the reason and the task goes back to it, and the leader's `pronto atualizar` makes the test count again (M2); a "kit running" mark from a dead process or from a `pronto criar` killed by force makes no one wait and no window is left (M5); a new report outside the areas belongs to the kit, another team's file changed by the kit's test and the team's writing outside the area during the window become a doubt listed in `tarefas` and `garantir`, not undone and no Fable, and `contratos/` works as always (M3/M4); a definition edited by hand goes back to the original with the edit kept aside and `pronto conferir` exits 1, and with another team running nothing is adopted and its end restores and flags it (B1); with an incomplete lock, the touched test comes back from the copy in `.bspa/testes-pronto/copias/` (B2); the `garantir` return carries only the task's failures and `tarefas` shows "failed in garantir" (B3); a test result the kit does not understand becomes an error, not "done" | passed |
| 15. Fixes from the twelfth audit (redone in the 13th): `CI=7 python ...` and `PYTHONPATH=...` (on Windows, `set VAR=value&& ...`) are accepted and the value reaches the test; on Windows, single quotes are refused by `criar` asking for double quotes, and on sh they run; a WindowsApps program that only opens the Store (`--version` does not exit 0) is refused as a missing program; a red that exits with the \"command not found\" code (127; 9009 on Windows) is refused (M1, M2); an npm script outside the team's area changed with no team running is \"waiting for the leader\": `pronto conferir` exits 1 and shows the before and after, `tarefas` and `garantir` show the line, `garantir` exits 1 with its own sentence and `pronto atualizar` shows the old and new script before adopting it (A1, B3); `--prefix`/`--cwd` save the script from the right `package.json` and `--workspace` is refused asking for `cd FOLDER && npm test` (B1); with a long kit window, only what changed after it opened becomes a doubt (B2); an internal error in the done-tests step of `garantir` becomes an \"error\" step, exits 1, logs `erro_580` and does not send to delivery (B3); `tarefas` shows the \"For the leader\" lines even with no task id (B4) | passed |\n| 16. Fixes from the thirteenth audit: `.venv\Scripts\python -m unittest ...` starts red and closes with the right code; `.venv/Scripts/python` (forward slash, which cmd does not run) is refused with the backslash hint; `node_modules\.bin\jest` runs the `.cmd`, as the shell does (M1); an npm script changed to `exit 0` by the team during its round, in all four ways (its area, the leader's area during the round, a test with no `--equipe`), fails and goes back to the team, and `garantir` afterwards does not tell the leader to adopt the `exit 0` (A1); `npm test -- -w 1` is accepted (B2); `pronto criar --en` refuses in English (B1) | passed |\n
| 16. Fixes from the thirteenth audit: an `npm` script changed by the team during the round goes back to the original and the task does not count as done; changed with no round in between, the task waits for the leader, who sees before and after, and `garantir` exits 1; `.venv\Scripts\python` and `node_modules\.bin` run; refusals in English with `--en`; `npm test -- ...` is accepted | passed |
| 17. Fixes from the fourteenth audit: the end-of-team format/lint does not touch the test's `--config` and the task closes in the 1st round (A1); `criar` with no `--arquivo` protects the test taken from the command, and a team that swaps the test and gets the code wrong does not pass (A2); another task's script changed in a team's round comes back at the end of the round (`pronto_fixo_voltou`) and `tarefas` shows the leader the kit put it back, without telling them to adopt the change (M1); with two teams running, the one that did not touch it gets no return: the script comes back and it runs with the original (M2); a `--config` in the leader's area changed by the team comes back from the kit's copy and the test runs with the original (M3); a `package.json` broken by the team comes back whole from the start of the round and, with the right code, the task closes (B4) | passed |
| 18. Check of the 14th audit fix: the script is put back inside the kit window and a team running alongside is not blamed; a script that was already different when the round started is not undone and waits for the leader; `pronto conferir` also exits 1 when the test program no longer exists | passed |
| 19. Final audit (16th): `npm --loglevel warn test` saves and watches the script; `pronto atualizar` shows before and after of the test file and waits for the end of the round when a team is running and the test file changed; a leader change between rounds inside the team's area waits for the leader, with no return; whole-project `lint` does not touch the test's `--config` | passed |
The modules, one by one:

| Suite | What it checks | Checks |
|---|---|---|
| `testar_580_tipo.py` | Type from the request only (empty folder); a store with login and Stripe vs. a small script; Flask API, bot and production signs (Dockerfile + logs turn operate on); a big project, many libraries and a GitHub remote (the URL's password never shows; GitLab does not turn CI on); a README that only mentions "login" turns nothing on; the leader's override; a broken `tipo.json`; the project index (Python by ast, JS by regex, doc headings, incremental, slice per area, cut by limit, nothing outside `.bspa/`) | 54 |
| `testar_580_pronto.py` | Done tests: saved before the code with the test's hash, red, passing after the code, weak criterion flagged, a tampered or deleted test does not pass, only the leader updates; edges (missing command, timeout, several commands, corrupted log; a program that does not exist on this computer is refused by `criar`/`atualizar` and, in an old test, leaves the task waiting for the leader); lint and format (no tool = skipped, Python syntax without creating `__pycache__`, format → lint order, only the team's area; a check-only run passes no `--fix`/`--write` and changes no file; when formatting, the protected test stays out; ruff with no cache); complexity (20 branches warns, 35 fails, a test file never fails, approximate JS, a fake radon used when present); thirteenth audit (a project program with no extension, such as `.venv\Scripts\python`, accepted; on Windows, `VAR=value`, single quotes, `;` and `/` without quotes refused with the hint, and `set CI=7&& ...` works; a command the system cannot open refused by `criar` and, at run time, left with the leader; a WindowsApps program counts only if `--version` exits 0; `npm test -- ...` accepted; refusals in English with `--en`; npm script changed: the team's area or its round = failed and the kit puts the script back, no team running = waiting for the leader with the before and after); fourteenth audit (with no `--arquivo`, the kit protects the test taken from the command, including by the `discover` pattern, and warns when it protects nothing; `pronto atualizar` with a new command also takes its files and shows the config lines that changed; the kit's format/lint does not touch the tests' `--config`; `voltar_fixos` puts back another task's script and the config from the kit's copy, an unreadable `package.json` comes back whole and the test runs with the original; what changed with no round in between stays with the leader; new refusals: `.bat` without `.\` and `call`, a line break, a command too long, an undefined `%VAR%`, `npm install/ci/exec/x/init` and `pnpm dlx`, `start`, an id that would change or is longer than 60 letters; the hint uses the name of the Python running the kit) | 103 |
| `testar_580_garantir.py` | Secrets (real-looking keys caught, value masked, placeholders and `.env.example` ignored); OWASP (SQL built from text, eval, pickle, shell=True, innerHTML, verify=False, debug, CORS, unhashed password; report with the 10 items and the question for Opus); dependencies (fake npm audit and pip-audit, no network = skipped, a name close to another package, unpinned versions); load (local address only, busy port = skipped, with `carga.comando` starts and stops the app, with no `carga.url`/`carga.comando` never starts the app and only suggests the command, 500 fails); odd input | 61 |
| `testar_580_entrega.py` | Changelog (log + ENTREGAS + git, no duplicates, on top, CRLF kept, no git); docs (README and rules block, `docs/ESTRUTURA.md`, idempotent, a half marker is left alone, items that need text); CI (Node, Python, both, the person's workflow untouched, nothing to test = skipped); delivery order and nothing written outside what is allowed | 55 |
| `testar_580_operar.py` | Triage (bug vs. change with auditable points, a defect symptom read from context: HTTP code after a response verb, blank screen, "does not open", owning team from the contract, undecided stays a bug, a secret never reaches the file, decide and close); operate (finds the logs, groups equal errors with different ids, points to the project file, reads only what is new, rotation, huge and binary logs, no repeated issue, anomaly, fake gh only with `github=True`, no gh = local only) | 73 |

Limits: these are local tests, with fake programs in place of the tools and the AIs. The test with the real AIs comes next.

## Local test of 5.7.7 · Fable called by the kit and Claude's quota outside the terminal (no AI)

Done on 23/12/2026 with `python fontes/testar_577.py`: **behavior** tests. No AI was used, Fable was never actually opened (fake Claude), no window opened, no notification. **17 checks, all passed.** Still passing: the other 15 suites (571 43, 572 35, 573 21, 574 16, 575 26, 576 32, presentation 34, community 29, fixes 40, split 24, Fable 66, prepare 50, recovery 81, risk 43, suggestions 48; 605 checks in all).

| What was tested | Result |
|---|---|
| End of a team with a blocked write in `contratos/`: Fable comes in by itself, origin "kit", only the "⚙" line | passed |
| A team with no serious error: Fable does not come in | passed |
| `devolver` of the same task for the 2nd time: Fable comes in (tarefa_repetida); while it coordinates, it does not open again | passed |
| VS Code extension with the meter not writing: only logged (`medidor_sem_leitura`, once every 6 h) and `medidor.log`, no notice; `retomar` shows it; in the terminal nothing is logged | passed |
| Limit written by Claude Code ("rejected" with a return time): Claude 100% for the week; already renewed or another status: considered available | passed |

## Local test of 5.7.6 · Fable with full autonomy, silence and the meter always on (no AI)

Done on 23/12/2026 with `python fontes/testar_576.py` (32 checks) and `python fontes/testar_fable.py` (66 checks): **behavior** tests. No AI was used, Fable was never actually opened (a fake command in place of Claude), no window opened, no notification. **All passed.** Still passing: the other 14 suites (571 43, 572 35, 573 21, 574 16, 575 26, presentation 34, community 29, fixes 40, split 24, prepare 50, recovery 81, risk 43, suggestions 48; 588 checks in all).

| What was tested | Result |
|---|---|
| R1: an inherited item with the same name as one of the AI's own items goes along (the task number counts) | passed |
| R2: in guided mode, the proposed command carries `--motivo cota --liberar-nivel` and, once applied, logs the lock | passed |
| R3: the package says the real reason ("ran out of quota" or "stopped (sem login)") | passed |
| V1: in A/AE the return watcher asks nothing and relaunches the handoff task; in G/GE it still asks | passed |
| Meter: on by default in `preparar`, turned back on by itself and silently when it drops or gets old, another program's statusline untouched | passed |
| Silence: cascade, lock, package, review, rebalancing, pause and resume with no office, no notification and no "just a notice"; only guided mode's "May I go on?" notifies | passed |
| Fable: a serious error comes in at once (5 codes), a common error goes on alert and comes in if it repeats or with `--afeta`, `fable checar` finds serious errors in the log, no entry limit, only the two "⚙" lines show | passed |

## Local test of 5.7.5 · cascade handoff coordinated by Opus (no AI)

Done on 23/12/2026 with `python fontes/testar_575.py`: **behavior** tests. No AI was used, no window opened, no notification. **26 checks, all passed.** Still passing: 574 16, 573 21, 572 35, 571 43, split 24, prepare 50, presentation 34, risk 43, fable 48, fixes 40, community 29, suggestions 48 and recovery 81 (14 suites, 538 checks).

| What was tested | Result |
|---|---|
| Cascade with 4 AIs (autonomous): Codex runs out → Antigravity (most free quota) → Antigravity runs out → OpenCode (level lock opened by itself, logged) → OpenCode at its limit → Claude last | passed |
| Handoff package: done work with files, what is left item by item, decisions, area, next steps, chain; the task carries the package; informative notice without a question; `retomar` shows the handoffs | passed |
| A hard item on a basic AI: Claude review in the plan, with a warning | passed |
| Guided (G): Opus picks the AI, nothing changes without the ok; with `--aplicar`, it goes out with the package | passed |
| Every AI out of quota (real Claude 95%): pause | passed |
| Level lock day to day (`--forcar` with a quota that has not run out): the basic OpenCode does not receive | passed |
| On 12 with `--en`: OpenCode receives, texts and package in English | passed |
| SKILL, NUCLEO, READMEs and pt/en PDFs mention the cascade with a package | passed |

## Local test of 5.7.4 · fourth audit: the limit that runs out first counts (no AI)

Done on 23/12/2026 with `python fontes/testar_574.py`: **behavior** tests. No AI was used, no window opened, no notification. **16 checks, all passed.** Still passing: 573 21, 572 35, 571 43, split 24, prepare 50, presentation 34, risk 43, fable 48, fixes 40, community 29, suggestions 48 and recovery 81 (13 suites, 512 checks).

| What was tested | Result |
|---|---|
| Today's real quotas in 12 (Antigravity with 19% free in the week): it gets the SMALLEST share, the text says "little room in the week (19% free in the week)", adding up to 100% | passed |
| OpenCode limited by the daily free-limit estimate; Claude with the leader's part or more | passed |
| Week factor: without a measurement it is 1.0 (minimum rule); measured, it counts | passed |
| `substituir` with Codex at 100% in 08: Antigravity, which has room, gets the work, not Claude; with no other AI with room, Claude does it last | passed |
| Effective free quota: the minimum up to 90%, with the week margin | passed |
| `--en`: "weight medium"; NUCLEO pt/en updated; pt and en PDFs with the current rules | passed |

## Local test of 5.7.3 · third audit: the same rule everywhere (no AI)

Done on 23/12/2026 with `python fontes/testar_573.py`: **behavior** tests. The session hook ran for real, with sample quotas. No AI was used, no window opened, no notification. **21 checks, all passed.** Still passing: 572 35, 571 43, split 24, preparar 50, presentation 34, risk 43, fable 48, fixes 40, community 29, suggestions 48 and recovery 81.

| What was tested | Result |
|---|---|
| `retomar` after the acting leader: the team's task details (item 2 not started, relaunch) and the acting leader's | passed |
| Hook: old Claude reading off the 80% list and no "replace"; Codex at 100% = "Out of the split now (0% of the work)"; real Claude 88% = leader's pause reminder | passed |
| `cotas`: old Claude = "no current reading (considered available)"; Codex 100% = "OUT OF THE SPLIT"; alert without "substituir"; old Claude makes no alert | passed |
| Used-up Codex team: not launched, points to `dividir` | passed |
| "Renews" without the ignored reading's time; old meter updated by itself | passed |
| Presentation: Codex not signed in = "out now"; rebalancing gives no work to an AI with no reading | passed |
| OpenCode with Antigravity out: share limited by the free-limit estimate, with a warning, adding up to 100% | passed |

## Local test of 5.7.2 · second audit and Claude as the pillar (no AI)

Done on 23/12/2026 with `python fontes/testar_572.py`: **behavior** tests. Sample quotas, a fake Codex (a `.bat` that only records its arguments), a fake office on a local server with two Claude accounts and the teams in the simulator. No AI was used, no window opened, no notification. **35 checks, all passed.** Still passing: 571 43, split 24, preparar 50, presentation 34, risk 43, fable 48, fixes 40, community 29, suggestions 48 and recovery 81.

| What was tested | Result |
|---|---|
| Claude with no reading: "no reading (considered available)", 🟢 risk with no 🟡, the leader's pause does not act blindly; with a real 92% the pause acts | passed |
| Codex at 100%: ⚪ on 07/08 with the reason, ideal 09; with 08 chosen: "⛔ Codex stays OUT of the split (0% of the work)", 09 suggested, split with Codex 0% adding up to 100%; Codex at 86%: stays in | passed |
| Two accounts: office and meter each read only their own account (70% x 12%), with 5 h and week; an account with no meter never takes another's number | passed |
| Acting leader: items in `itens-interino.json`; the same AI's team items stay intact and `retomar` shows them | passed |
| `conferir`: an area file not created yet = heads-up; `preparar --silencioso` does not repeat the warning | passed |
| OpenCode: learned limit (180) is used; an absurd number is not | passed |
| Codex: with the default `codex_rede` the command allows network; with `false`, it does not | passed |
| `risco` for 03 lists no other AI; 12 explains "requests per day" and "the free limit is daily"; the hook understands "~ 92%" | passed |
| Old text tests became behavior tests: open the PDF only with `--abrir` (0 and 1 time) and the same Codex for the team and the quota | passed |

## Local test of 5.7.1 · audit fixes (no AI)

Done on 23/12/2026 with `python fontes/testar_571.py`: **behavior** tests (the kit runs and the result is checked), not text searches in the code. Sample quotas, a fake Codex that answers like `codex app-server`, a fake office on a local server and the teams in the simulator. No AI was used, no window opened, no notification. **42 checks, all passed.** Still passing: split 24, setup 50, presentation 33, risk 41, Fable 48, fixes 40, community 29, suggestions 48 and recovery 81.

| What was tested | Result |
|---|---|
| Claude with no reading: "UNKNOWN", medium risk, the leader pause does not pause blindly; a window with no reset time does not count | passed |
| Office with 0% and no date: discarded; read 59 h ago: OLD, and the leader pause does not use it; read now: counts | passed |
| Codex: a rollout from 40 h ago shows OLD with its age; live (fake Codex): 100% on the week, 5 h and week apart | passed |
| Team exits with code 0 and 1 item not started: INCOMPLETE; `retomar` says relaunch what is left or split; all done: done | passed |
| Contract of 12: only Claude, Antigravity and OpenCode; acting leader Antigravity (08: Codex); OpenCode accepted; `dividir --para codex` refused | passed |
| `substituir` at 30%: does not act; done task with nothing pending at 95%: does not act | passed |
| Repeated `dividir` on an empty area: no new version | passed |
| Split reason shows the number; no "has more quota" for whoever has less; `!file` exclusion in the area and in `conferir` | passed |
| `risco` again does not rewrite `fatias.json` (`--refazer-divisao` does); the session-start hook calls `cotas --sem-rebalancear` | passed |
| AI not signed in: ⚪ "not signed in" on the menu; OpenCode with 230 requests: "ALMOST MAX (estimated)" alert and the team is not launched | passed |
| Claude meter: turns on the statusline (never replaces someone else's), saves the quota and `cotas` reads "just now" | passed |
| SKILL with `/bspa:bspa configurar`; README without methodology 13 | passed |

End-to-end simulation of 12 (folder with accent and space, Codex at 100%): the 6 points that blocked the real test (#1 to #6 of the audit) passed, 12 of 12 checks.

Real quota reading (no quota spent): Codex live through `codex app-server`; Antigravity through `agy usage`; Claude through the office (only a window with a reset time, read recently) or the meter; OpenCode estimated from the local database.

Honest limits: the Claude meter depends on Claude Code's statusline (Pro/Max accounts; it may not run in the VS Code extension). OpenCode's free limit (~250 requests/day) is what this machine saw, not an official number. Nothing here ran a real AI.

## Local test of 5.7.0 · work split by quota (no AI)

Done on 23/12/2026 with `python fontes/testar_divisao.py`, with the sample quotas (Claude statusline, Codex rollout, `agy usage` and OpenCode database copied with the test numbers). No AI was used. **24 checks, all passed.** Still passing: prepare 50, presentation 33, risk 40, Fable 48, fixes 40, community 29, suggestions 48 and recovery 81.

| What was tested | Result |
|---|---|
| Plenty of quota: the shares add up to 100% and are saved in `.bspa/fatias.json` with the starting quota and the expected spend | passed |
| Codex at 86%: smaller share, the reason in words, and whoever has more quota gets the big parts | passed |
| 12 with OpenCode at the free limit: OpenCode 0%; a single AI (03): no line; English | passed |
| Autonomous: Codex spends 65 points (expected 2.8): the items not started go to Claude and Antigravity by file; the done and half-done ones stay; contract without overlap; task ready; `rebalanceou` event | passed |
| No loop: the same check again does not rebalance; guided does not repeat the proposal 5 points higher, only 11 higher | passed |
| Guided: only proposes (same contract) and applies with `rebalancear --aplicar` | passed |
| Within the expected spend (8 points, 10 margin): nothing changes; `cotas --sem-rebalancear` only measures; no saved split: explains | passed |

Honest limits: the split uses the 5.4 spend estimate (a single real measurement). Rebalancing compares the 5-hour window (not the weekly one, because its factor was not measured) and moves only items that are **marked and not started** with a file. The team that gave up items notices through the lock and the items file; Opus sends the new task to whoever received it. The leader (Claude) is not rebalanced here: its quota has the leader pause.

## Local test of 5.6.0 · first setup (nothing installed, no AI)

Done on 23/12/2026 with `python fontes/testar_preparar.py`. The machine without each item was **simulated** (each check can have its answer swapped in the test); one run read this computer for real only to measure the time: **2 s**. Nothing was installed, no page was opened and no AI was used. **50 checks, all passed.** Still passing: presentation 33, risk 40, Fable 48, fixes 40, community 29, suggestions 48 and recovery 81.

| What was tested | Result |
|---|---|
| The real computer: the 5 stages in a few seconds, starting with "Nothing is installed without your permission." | passed |
| Raw machine (Python 3.8, no Claude Code, no internet, no AIs): "Still missing", official Windows commands and no methodology number in the texts | passed |
| Without Codex, Antigravity, OpenCode, Git, Node or browser, one at a time: ❌/⚠️, the official command, what is limited in words, and still "ready" | passed |
| AI installed but not signed in: ⚠️ and the sign-in under "This needs you"; less than 2 GB of disk blocks; the detected system shows | passed |
| All ready: only the script says "Your computer is ready to use the BSPA Methodology ✅" and marks the computer (`--checar`); English | passed |
| Official sign-in and password-recovery page only with `--abrir-login`; the check only reads (no install command) and runs in parallel | passed |
| Second time: remembers the machine in `maquina.json`; nothing changed = silence (code 0); AI signed out, tool removed, old Python or plugin missing for the type = only what changed (code 3) | passed |
| Menu: the SKILL's fixed format (header, ideal with [mode], the other 11 with [mode] and spend, the modes explained, "12 guided") in Portuguese and English | passed |
| Claude only: the own-team sentence and the ideal among the possible ones (light 03, medium and heavy 06); Claude + Antigravity: nothing with Codex or OpenCode | passed |

Not tested on a really raw machine, nor on Mac or Linux: the official install commands were checked on each vendor's page on 23/12/2026, but not run.

## Local test of 5.5.0 · project presentation as a PDF (no AI, no quota)

Done on 23/12/2026 with `python fontes/testar_apresentacao.py`: sample quotas and the Edge already installed, invisible (`--headless --print-to-pdf`, no window, its own profile in a temporary folder); no PDF viewer was opened. **33 checks, all passed.** Still passing: testar_risco.py (40), testar_fable.py (48), testar_correcoes.py (40), testar_comunidade.py (29), testar_sugestoes.py (48) and testar_recuperacao.py (81).

| What was tested | Result |
|---|---|
| With no sheet, the kit shows the short format; a sheet with no name is refused | passed |
| The kit fills in type, weight, methodology and mode, teams and roles, spend range, available quota (Codex 91% used = 9%) and risk (high because of Codex, with the renewal); what Opus wrote stays the same | passed |
| With no `--metodo`: it uses the contract; with no contract, the last `risco` evaluation (01 light: Claude only) | passed |
| No Edge, Chrome or Playwright: exit code 0, one warning line, no PDF and the `apresentacao sem_navegador` log entry | passed |
| The 7 screen models (dashboard, site, store, system, app, bot, API) become 5-page landscape A4 PDFs in the invisible Edge; a sheet with overly long texts still gives 5 pages | passed |
| English: pages and what the kit fills in | passed |
| Nothing opens a window (`--headless`, `CREATE_NO_WINDOW`); the PDF opens only with `--abrir`; no test browser is left open | passed |

The pages of the 7 models (and of a sheet with overly long texts) were rendered as images and checked: nothing cut, nothing overlapping. Not tested on Mac or Linux (the Chrome and Edge paths are in the code, with no real test).

## Local test of 5.4.0 · quota pause risk and automatic return (no AI, no quota)

Done on 23/12/2026 with `python fontes/testar_risco.py`: sample quotas (Claude statusline, Codex rollout, Antigravity `agy usage` and an OpenCode database built in the test), teams on the simulator and a fake command in place of Claude. All in the background, no window opened. **40 checks, all passed.** Still passing: testar_fable.py (48), testar_correcoes.py (40), testar_comunidade.py (29), testar_sugestoes.py (48) and testar_recuperacao.py (81).

| What was tested | Result |
|---|---|
| Risk line always shown: 🟢 low, 🟡 medium and 🔴 high, with the right AI (including a team: Codex at 91%) and the renewal date and time | passed |
| Available quota = 100% minus the fullest window; a failed reading shows as "not read", with no made-up number | passed |
| Estimated spend as a range (08 light: Claude 2 to 4%, Codex 1 to 3%) and the start snapshot of the quotas in the log | passed |
| Ideal by risk: with little Claude quota, it moves from Claude-only to a multi-AI one; Claude-only ones get 🔴 "does not fit the quota now"; without the other AIs installed, ⚪ | passed |
| Free OpenCode: today's requests and tokens from the local database (estimated); an error with `retryAfterMs` = at the limit, with the return time; `FreeUsageLimitError` and `GoUsageLimitError` recognized | passed |
| "No" answer: start pause, plan in `lider.md` and the project starts by itself at the renewal (fake Claude opened) | passed |
| Claude (leader): pause at 90% with the warning, return watcher started by itself, comes back by itself; `entrega` with the real spend on the same window and "Pauses: 1 (..., resumed automatically)" | passed |
| Codex, Antigravity and OpenCode stop on quota, warn and come back by themselves at the renewal (task relaunched and finished); guided only notifies; `volta_automatica` false turns it off | passed |

Not tested with the real AIs. Still to prove: the spend range on real medium and heavy projects (there is only one real measurement, on a light project), the 5-hour-to-week conversion (×0.2, not measured) and the return watcher really reopening Claude and the teams at a real renewal.

## Local test of 5.3.0 · Fable as Opus's reserve (no AI, no quota)

Done on 23/12/2026 with `python fontes/testar_fable.py`. Claude was replaced by a fake command (`--claude-falso`) that only writes down the arguments it would receive, and the teams ran on the simulator: Fable **was never actually opened** and nothing spent quota. **48 checks, all passed.** `testar_correcoes.py` (40), `testar_comunidade.py` (29), `testar_sugestoes.py` (48) and `testar_recuperacao.py` (81) kept passing.

| What was tested | Result |
|---|---|
| Opus raises an alert to Fable: a new conversation opens with `--model fable`, in the project folder, with the full request (read the alert, `lider.md`, log and returns; take over; find the cause; fix; reorganize; write the guidance; hand back) | passed |
| State, log (`alerta_fable`, `fable_entrou`, `fable_aberto`), `.bspa/fable-alerta.md`, `lider.md` and the owner notice; an alert without a reason is refused | passed |
| While Fable coordinates: Opus's `equipe`, `contrato mudar` and `devolver` are refused; Fable can (with `--pelo-fable` or inheriting `BSPA_COORDENADOR=fable`); `retomar --checar` shows it | passed |
| Hand-back: without guidance (or too short) it is refused; with it, Fable leaves, and Opus launches tasks again only after `fable lida` | passed |
| Limit: 2 entries without permission; the 3rd asks for permission and opens nothing; with `--permitido` it comes in and does not count; `max_entradas` 0 = always asks | passed |
| Contract model goes in `--model`; `permissoes_retomada` only adds `acceptEdits`; an invalid value falls back to the default | passed |
| `fable esperar` returns on its own when Fable hands back; a project without a contract also works; 3 alerts at once = a single entry; English output | passed |

Not tested with the real AIs: Fable was never opened and nothing in 5.3.0 spent quota. Still to prove: that Fable, really opened, follows the request, uses `--pelo-fable` and writes the guidance.

## Local test of 5.2.3 · finishing touches A1 to A6 (no AI, no quota)

Run on 23/12/2026 with `python fontes/testar_correcoes.py`, calling the kit's functions directly and swapping the window opener and the AI program for fake ones: **40 checks, all passed** (the 21 from 5.2.2 and 19 new ones). `testar_comunidade.py` (29), `testar_sugestoes.py` (48) and `testar_recuperacao.py` (81) still pass.

| What was tested | Result |
|---|---|
| A1: a team without `--aqui` and the helper check open their window through the same function `aguardar-cota` uses (Windows same as before; Mac and Linux tested by simulation in 5.2.2); with no terminal, the team returns an error instead of saying it opened | passed |
| A2: `permissoes_retomada` missing, `false` or an odd value = the same command as before; `true` = only `--permission-mode acceptEdits`, never `--dangerously-skip-permissions` (also end to end through `aguardar-cota` in autonomous mode) | passed |
| A3: `itens-<team>.json`, `pausa.json` and `cotas.json` written to a copy swapped in at the end; 4 processes × 40 writes to `cotas.json` at the same time = all 160 parts kept | passed |
| A4: copy with the PID in its name and `fsync` before the swap; an impossible swap leaves no copy behind; whoever did not get the lock does not release the holder's lock; a busy `open` is retried | passed |
| A5: with Antigravity not installed, the big-task file is never created; with an error mid-run, it is deleted at the end | passed |
| A6: Antigravity's quota looks for the program in the same places as `conectar` and `equipe` | passed |

Not tested with the real AIs: nothing in 5.2.3 spent quota.

## Local test of 5.2 · dev.to suggestions (no AI, no quota)

Run on 19/12/2026 with `python fontes/testar_comunidade.py`: the AI simulator stands in for Codex, Antigravity and OpenCode. Result: **23 checks, all passed** (29 after 5.2.1, on 20/12/2026), and the earlier tests (`testar_sugestoes.py` and `testar_recuperacao.py`) still pass.

| What was tested | Result |
|---|---|
| `contrato mudar` without `--afeta` is refused; `--afeta nenhuma` is accepted | passed |
| `devolver` saves the reason; the reopened team gets only that; it goes away once the task is done | passed |
| `teto_cota` stops the team above the cap and lets it finish below it | passed |
| Each run's prompt is kept in `.bspa/prompts/`, pointed to by the log | passed |
| `contrato compartilhados` finds the file another team imports and moves it unedited (same hash) | passed |
| 5.2.1: in a clean git repo, `--mover` commits the move alone (git shows R100, a pure rename); with pending changes it does not commit and warns; outside git nothing changes (tested with real git repos) | passed |

It also ran on real data, still without spending quota, and that found two defects, already fixed:

- **Neonflix v3 (a copy):** `compartilhados` flagged Codex files only because `index.html` loads them. Fixed: only `import`, `require`, `@import` and `from` count. Limit: Neonflix passes data through a global variable, which the kit cannot see; the leader still decides what goes to `contratos/`.
- **Real quota readings** (Codex 8%, Antigravity 8.6%): the 5-hour and weekly windows can swap places mid-run. Fixed: the quota cap compares each window with itself.

Not done with the real AIs yet: whether the team fixes only the returned reason, and whether the quota cap stops a real AI.

## Comparison with what already exists

Research done on December 18, 2026, based on what each project shows publicly. Several BSPA pieces already exist elsewhere, and that should be said:

- **Agent frameworks** ([CrewAI, LangGraph, AutoGen](https://www.datacamp.com/tutorial/crewai-vs-langgraph-vs-autogen)): build agent teams in code, calling the models through the API, paying per use. LangGraph saves its state and survives restarts.
- **Helpers inside one AI** (Claude Code subagents, Codex `spawn_agent`, Antigravity `invoke_subagent`): helpers from the same company, inside the same tool.
- **Orchestrators of several terminal AIs** ([multiagents](https://github.com/zetbrush/multiagents), [Maestro](https://github.com/josstei/maestro-orchestrate), [Parallel Code](https://agentmarketcap.ai/blog/2026/04/06/open-source-multi-agent-cli-orchestration-parallel-code-claude-bridge-moonmind)): already run Claude Code, Codex and Gemini or Antigravity together, usually each in its own copy of the project (git worktree).
- **Switching AI when the quota runs out** ([AgentMesh](https://github.com/Luisv8181/agentmesh), [agent-orchestrator](https://github.com/willynikes2/agent-orchestrator)): when one AI hits its limit, the next one in line carries on.

| | BSPA | Frameworks (CrewAI etc.) | Helpers of one AI | Multi-AI orchestrators | Quota failover |
|---|---|---|---|---|---|
| AIs from different companies on the same project | ✅ | through the API | ❌ | ✅ | ✅ |
| Uses the AIs' subscription plans, no pay-per-use | ✅ | ❌ | ✅ | ✅ | ✅ |
| Written method that works even through chat alone (12 methodologies × 4 categories) | ✅ | ❌ | ❌ | ❌ | ❌ |
| Economy and autonomous at the same time, with local scripts doing the grunt work without spending quota | ✅ | not found | not found | not found | not found |
| Contract of who owns each file, with a lock that undoes writes outside the area | ✅ | ❌ | ❌ | separate copy per AI | not stated |
| Quota meter for the 4 AIs with alerts at 80% and 90%, **before** it runs out | ✅ | ❌ | ❌ | ❌ | reacts when it runs out |
| Replacement order: model → another AI → split by file → pause | ✅ | ❌ | ❌ | ❌ | next in line |
| **Leader** quota: pauses at 90%, resumes on its own, interim leader with limited powers | ✅ | ❌ | ❌ | ❌ | ❌ |
| Resume that says **why** it stopped (power, internet, quota, crash) | ✅ | saved state (LangGraph) | ❌ | ❌ | shared state |
| Final review always by the leader before delivery | ✅ | depends on the code | ❌ | some | ❌ |

**Honest conclusion.** BSPA is not the only way to bring together AIs from different companies, nor the only one that switches AI when the quota runs out. In our research we found no other public work that combines all of this in a **written method**: an economy and autonomous mode with local scripts that save quota, a file contract with a lock, measuring quota before it runs out, a replacement order, pausing the leader itself with an interim leader, and resuming from the log. We also found none with real tests published step by step, like these. If you know of one, open an issue and the comparison will be corrected.

## Limits of this report

- The tests were run by the author, on one project type (a website), once each.
- The quota in test 5 was **simulated** (replace command + process ended), not actually exhausted.
- Times come from the kit's log; each AI's quota use was not measured in tests 5 and 6.
- The comparison is based on what each project shows publicly on December 18, 2026.
- The 5.2.2 fixes (C1 to C6) were also tested only on the computer (`python fontes/testar_correcoes.py`, 21 checks, all passed; against the previous code the write-lock test fails, which confirms the bug). Finding Codex and opening the terminal on Mac and Linux were tested by simulating those systems on Windows.
- The 5.2.3 finishing touches (A1 to A6) and the new menu were also tested only on the computer, with no real AI (`python fontes/testar_correcoes.py`, 40 checks, all passed). The `permissoes_retomada` field comes off and was not proven with a really reopened Claude.
- The 5.2 improvements were tested only on the computer (simulator and real data, no quota spent), not with the real AIs yet.
- The first setup (5.6.0) was tested only with a simulated machine (`python fontes/testar_preparar.py`, 50 checks, all passed); nothing was really installed.
- The PDF presentation (5.5.0) was tested only on Windows, with an invisible Edge (`python fontes/testar_apresentacao.py`, 33 checks, all passed). Mac and Linux were not tested.
- The pause risk and the automatic return (5.4.0) were tested only on the computer (`python fontes/testar_risco.py`, 40 checks, all passed). The spend range starts from a single real measurement (a light project) and the conversion to the week was not measured.
- Fable as Opus's reserve (5.3.0) was tested only on the computer, with a fake command in place of Claude (`python fontes/testar_fable.py`, 48 checks, all passed). Fable was never actually opened. There is also no automatic watcher: if Opus gets stuck or does not notice the error, nobody calls Fable.
- 5.8.0 was tested only on the computer (22 suites, 1,134 checks, all passed), with fake programs in place of ruff, radon, npm audit, pip-audit and gh. `operar` is not a 24/7 watchdog; the load test runs on a local address only; OWASP by script is a hint, not proof (Opus's review answers the checklist); with no linter installed, lint checks only Python syntax; a new non-code file that a team creates in an unowned place right while the kit runs a test is accepted as the kit's (it stays listed), and other writing outside the area at that time becomes a doubt for the leader, not undone; a test that exits with 127 (9009 on Windows) on purpose is refused by `pronto criar`, because the kit reads that code as "command not found"; a process the test leaves running after passing is not stopped (only on timeout is the process tree stopped); the script or `--config` only stays changed if it changed with no round in between; when it puts the script back, the kit rewrites `package.json` as JSON, so the formatting may change a little; working out the test files does not cover a folder (`pytest tests`) or an npm script: in those cases use `--arquivo`; the test environment must be the same as at `criar`; what a program calls inside is not checked.

---
BSPA Methodology · created by Evandro Tavares (Naoriky) · [BSPA Free Public License 1.0](../LICENSE)
