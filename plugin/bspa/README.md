# BSPA (Metodologia BSPA / BSPA Methodology)

**Português** · [English below](#english)

Plugin da **Metodologia BSPA** para o Claude Code. Digite `/bspa:bspa` e o **Opus** conversa com você: pergunta o que vai construir, o tamanho e se quer o modo guiado ou autônomo, confere quais IAs você tem instaladas (Claude Code, Codex, Antigravity, OpenCode) e quanto de cota cada uma ainda tem, sugere a metodologia ideal entre as 12, com o porquê e uma ou duas alternativas, e lidera o trabalho na que você escolher.

## Instalar

```
/plugin install bspa --marketplace Naoriky-VFX/BSPA
```

Em versões antigas do Claude Code: `/plugin marketplace add Naoriky-VFX/BSPA` e depois `/plugin install bspa@bspa`.

**No VS Code** (ou em qualquer lugar onde o `/plugin` não abrir), instale pelo terminal:

```
claude plugin marketplace add Naoriky-VFX/BSPA
claude plugin install bspa@bspa
```

Depois abra uma conversa nova. O comando aparece como **`/bspa:bspa`**.

## O que o plugin roda

- **Comando `/bspa`** e a **skill `bspa`**: instruções em texto para o Claude.
- **Conferência ao abrir a sessão** (hook `SessionStart`, arquivo `hooks/sessao.py`): só age numa pasta de projeto com `.bspa/`. Roda, no seu computador, `kit/bspa.py retomar --checar` (lê `.bspa/`) e `kit/bspa.py cotas` (lê a cota do Codex nos arquivos locais dele, roda `agy usage --json` do Antigravity se ele estiver instalado e consulta o escritório dos robôs em 127.0.0.1, se estiver ligado). Não gasta cota de nenhuma IA. Em qualquer outra pasta não faz nada.
- **`kit/bspa.py`**: ferramenta de terminal em Python 3.9+, sem dependências. Grava dentro de `.bspa/` na pasta do projeto; na 5.8, a pedido do líder, também `CHANGELOG.md`, um bloco marcado no README (ou um README.md mínimo, se o projeto não tiver) e nas regras que já existem (`CLAUDE.md`, `AGENTS.md`), `docs/ESTRUTURA.md`, `.github/workflows/bspa-testes.yml` e os arquivos que o formatador do projeto arrumar, só no fim de cada equipe e na área dela, nunca nos testes de pronto (o `garantir` só confere; nunca apaga arquivo). Dois comandos abrem outras IAs, e só quando o líder os usa no trabalho: `conectar --provar` (uma tarefa curta para cada IA, para conferir a conexão) e `equipe` (põe o Codex, o Antigravity ou o OpenCode para trabalhar numa janela própria). `aguardar-cota`, no modo autônomo, reabre o Claude Code numa conversa nova quando a cota volta.

**Nada é enviado para fora do seu computador** pelo plugin. As exceções são opcionais e usam ferramentas que você já tem: `npm audit` e `pip-audit` consultam a internet se estiverem instalados (`BSPA_SEM_REDE=1` desliga), e `operar --github` abre a issue pelo `gh` logado. Ele não lê nem guarda dados pessoais e não usa chaves de API.

Requisitos: Claude Code com o modelo Opus e Python 3.9 ou mais novo. Para as metodologias de 07 a 12, também Codex, Antigravity ou OpenCode.

Documentação completa, relatório dos testes reais, PDF e Seletor: https://github.com/Naoriky-VFX/BSPA

Licença Pública Livre BSPA 1.0. Crédito: "BSPA, criado por Evandro Tavares (Naoriky)".

---

## English

**BSPA Methodology** plugin for Claude Code. Type `/bspa:bspa` and **Opus** talks with you: it asks what you are building, its size and whether you want guided or autonomous mode, checks which AIs you have installed (Claude Code, Codex, Antigravity, OpenCode) and how much quota each one has left, suggests the right methodology out of 12, with the reason and one or two alternatives, and leads the work on the one you choose.

## Install

```
/plugin install bspa --marketplace Naoriky-VFX/BSPA
```

On older Claude Code versions: `/plugin marketplace add Naoriky-VFX/BSPA`, then `/plugin install bspa@bspa`.

**In VS Code** (or anywhere `/plugin` does not open), install from the terminal:

```
claude plugin marketplace add Naoriky-VFX/BSPA
claude plugin install bspa@bspa
```

Then open a new conversation. The command shows up as **`/bspa:bspa`**.

## What the plugin runs

- **The `/bspa` command** and **the `bspa` skill**: text instructions for Claude.
- **Session-start check** (`SessionStart` hook, file `hooks/sessao.py`): acts only in a project folder with `.bspa/`. On your computer it runs `kit/bspa.py retomar --checar` (reads `.bspa/`) and `kit/bspa.py cotas` (reads Codex's quota from its local files, runs Antigravity's `agy usage --json` if it is installed and asks the robot office at 127.0.0.1, if it is running). It spends no AI quota. In any other folder it does nothing.
- **`kit/bspa.py`**: a Python 3.9+ terminal tool with no dependencies. It writes inside `.bspa/` in the project folder; in 5.8, when the leader asks, also `CHANGELOG.md`, a marked block in the README (or a minimal README.md, if the project has none) and in the rules files that already exist (`CLAUDE.md`, `AGENTS.md`), `docs/ESTRUTURA.md`, `.github/workflows/bspa-testes.yml` and the files the project's formatter tidies up, only at the end of each team and in its area, never the done tests (`garantir` only checks; it never deletes a file). Two commands open other AIs, and only when the leader uses them during the work: `conectar --provar` (a short task for each AI, to check the connection) and `equipe` (puts Codex, Antigravity or OpenCode to work in its own window). In autonomous mode, `aguardar-cota` reopens Claude Code in a new conversation when the quota comes back.

**The plugin sends nothing off your computer.** The exceptions are optional and use tools you already have: `npm audit` and `pip-audit` query the internet if installed (`BSPA_SEM_REDE=1` turns that off), and `operar --github` opens the issue through a signed-in `gh`. It does not read or store personal data and uses no API keys.

Requirements: Claude Code with the Opus model and Python 3.9 or newer. For methodologies 07 to 12, also Codex, Antigravity or OpenCode.

Full docs, real test report, PDF and Selector: https://github.com/Naoriky-VFX/BSPA

BSPA Free Public License 1.0. Credit: "BSPA, created by Evandro Tavares (Naoriky)".
