# Delegated task

- Code, task id (`--tarefa-id`), phase and owner (team: Claude, Codex, Antigravity or OpenCode)
- Starting reference, dependencies and allowed writing area (the one in `.bspa/contrato.json`; `contratos/` is read-only)
- One-sentence goal, constraints and authorized resources (plugins or MCP connectors released by Claude)
- Participant limit and usage limit
- Expected result, acceptance test and required proof
- Done test (5.8): the command the leader saved (`pronto criar`) that must pass at the end; do not change the test files
- Short return with changes, output version, test, path to the proof, missing keys, risk and next action

Use one owner per area. A contract change goes back to the leader; do not agree it with another team. Do not install anything Claude did not release. Do not change the test files: only the leader changes the done test. Check the state before reassigning an interrupted task. Keep the original local record. Do not send credentials or unnecessary data. The delivery goes through the final review by Opus.
