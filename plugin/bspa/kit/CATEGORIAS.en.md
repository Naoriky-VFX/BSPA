# BSPA Methodology 5.0 categories

Every methodology has a category: Guided (G), Guided Economy (GE), Autonomous (A) or Autonomous Economy (AE). Ask only if it was not given yet.

## How each choice resolves

| Choice | 01 | 02 | 03 | 04 | 05 | 06 | 07 | 08 | 09 | 10 | 11 | 12 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| G | 01 | 02 | becomes 01 | becomes 02 | — | — | 07-G | 08-G | 09-G | 10-G | 11-G | 12-G |
| GE | 01-GE | 02-GE | becomes 01-GE | becomes 02-GE | — | — | 07-GE | 08-GE | 09-GE | 10-GE | 11-GE | 12-GE |
| A | becomes 03 | becomes 04 | 03 | 04 | 05 | becomes 05 | 07-A | 08-A | 09-A | 10-A | 11-A | 12-A |
| AE | becomes 03-AE | becomes 04-AE | 03-AE | 04-AE | becomes 06 | 06 | 07-AE | 08-AE | 09-AE | 10-AE | 11-AE | 12-AE |

01/03 and 02/04 are pairs (guided and autonomous versions of the same method). 05 and 06 are autonomous teams; 06 is the economy version of 05. For a team with plan approval, pick 07 to 12 with G. 09 to 12 start in AE. The old 4.0 codes are still accepted: N = G, A = A, E = AE.

## What each category changes

- **Guided:** present the plan, the owners and the tests. Wait for approval before building. Ask again only if the scope changes.
- **Economy (GE and AE):** start with the smallest useful group and grow only if it pays off. Use local scripts, diffs and targeted reviews. Filter output and do not reread what was already read. Summary targets of 40 / 70 / 120 words. Reduce parallelism before reducing tests.
- **Autonomous (A and AE):** write all the code and all the text without asking anything until the end. A missing API key never blocks: mark the place of each key (.env.example), test with mocks and hand over the list of missing keys at the end. No question midway, not even for Fable (it has full autonomy). Before starting, with a medium or high pause risk, ask yes or no.
- **5.8 steps (in all four):** tests first, lint/format, changelog, docs and triage always apply; the kit turns on the by-type steps by itself, with the reason (NUCLEO.en.md). G and GE get no new question: the plan the person approves already shows each task's done test and the steps turned on by the type. A and AE apply everything silently. In the economy ones, all of this is script: zero quota cost.

## Active agent limits

- 01 to 04: one agent.
- 05: as needed. 06: up to three, counting the coordinator.
- 07: up to three in total, no subagents. In the economy categories, start with one.
- 09: up to two in total (Claude + Antigravity), no subagents. 11: up to three (Claude + Antigravity + OpenCode), no subagents.
- 10: two coordinators (Claude, Antigravity). G and A: up to two subagents per coordinator (six). GE and AE: up to one (four).
- 12: three coordinators (Claude, Antigravity, OpenCode), same limits as 08.
- 08: three coordinators (Claude, Codex, Antigravity). G and A: up to two subagents per coordinator (nine). GE and AE: up to one (six). Claude counts once, as global and local leader. Subagents never delegate.

These are the methodology's limits. Respect smaller limits from the environment.

## Leader and model

Claude Code with Opus, always. The Selector never switches the model: check it with /model. Fable is Opus's reserve, under the NUCLEO.en.md rule: full autonomy (5.7.6): a serious error makes Fable come in at once; a common error puts it on alert and it comes in if it affects the project or repeats; no entry limit and no permission asked, silently.

## Multi-AI (07 to 12)

Teams: 07 and 08 = Claude + Codex + Antigravity; 09 and 10 = Claude + Antigravity; 11 and 12 = Claude + Antigravity + OpenCode. Use only the AIs of the chosen methodology.

Before handing out work, run `python bspa.py conectar --metodo NN` (installation) and, with permission, `python bspa.py conectar --metodo NN --provar --subagentes` (a short answer from each AI and a helper call; uses little quota). Give each task one owner and an exclusive writing area. With helpers, confirm that each real team can open a subagent and return evidence before working in parallel. Claude decides the plugins for every team and tells Codex, Antigravity and OpenCode which MCP connectors are allowed. Without integration, work in sequence and log the partial participation. Never declare a multi-AI run complete without proving the delegation in every tool. The final review is always by Opus.

OpenCode: always works with the free DeepSeek V4.1 Flash from OpenCode Zen (`opencode/deepseek-v4.1-flash-free`); on the OpenCode Go plan, with `opencode-go/deepseek-v4.1-flash`. Another model only if the developer asks (`--modelo` in `bspa.py`).
