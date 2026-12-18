# Ideias guardadas do BSPA

## Plugin /bspa (ideia do dono, 18/12/2026) — fazer DEPOIS de aperfeiçoar o projeto

**O que é:** a metodologia inteira vira um plugin. A pessoa digita `/bspa` e quem atende é o **Opus**.

1. O Opus conversa com a pessoa: o que vai construir, para quem, tamanho, quanto quer gastar, se quer aprovar o plano
   ou deixar autônomo, e quais IAs tem instaladas (Codex, Antigravity, OpenCode).
2. Estuda o projeto junto com o programador e sugere a metodologia ideal (01 a 12), com o porquê e uma ou duas
   alternativas ("a 10 é a melhor; se quiser gastar menos, a 09").
3. A pessoa escolhe e o Opus já começa o trabalho naquela metodologia, usando o `bspa.py` e o kit que vão dentro do
   plugin. O Seletor HTML continua para quem prefere clicar.

**Como publicar:**
- Repositório Naoriky-VFX/BSPA ganha `.claude-plugin/plugin.json` e `.claude-plugin/marketplace.json`
  (entrada com source "./"). Instalação para qualquer pessoa:
  `/plugin marketplace add Naoriky-VFX/BSPA` e `/plugin install bspa@bspa`. Validar com `claude plugin validate`.
- Depois de testado: enviar para o marketplace comunitário da Anthropic (só com o ok do dono, é publicação em nome dele).
- Comando/skill com `model: opus` para o Opus atender; se a conta não tiver Opus, avisar.

**Universal (Antigravity, OpenCode, Codex):** o coração é uma skill no formato aberto SKILL.md (Agent Skills),
que as quatro ferramentas leem. Um `bspa.py instalar` copia a skill para a pasta de skills de cada IA instalada
(conferir os caminhos atuais na documentação de cada uma). Fora do Claude Code quem atende é a IA de lá: ela conversa
e sugere, e na execução lembra que o líder do BSPA é o Claude com Opus e passa o trabalho para ele pelo terminal.

**Ordem combinada:** 1) metodologias 09–12 e robôs; 2) teste real gravado (Neonflix Vitrine); 3) aperfeiçoar;
4) plugin /bspa (destaque da 5.1); 5) instalador dos robozinhos para quem quiser ver os agentes trabalhando.

Fontes consultadas: code.claude.com/docs/pt/plugins/publish, code.claude.com/docs/en/plugins/host-marketplace,
agentskills.io, antigravity.google/docs/skills.

## Robozinhos para todo mundo (dono, 18/12) — a definir
Hoje o escritório roda local (escritorio/habblaud-bspa, INICIAR-BSPA.cmd, porta 4747) e fica fora do git.
Falta decidir como quem baixar o BSPA instala essa parte para ver os robôs trabalhando (instalador, zip pronto
ou comando `bspa.py robos`). Créditos ao habblaud (MIT) sempre no README.

## Metodologia 13 · Enxame (era a "09" anunciada no README)
Três equipes maiores (Claude, Codex e Antigravity) com até 15 agentes; script de fila libera agentes só quando há
trabalho parado. Nas econômicas, até 9. Virou 13 porque 09–12 ficaram com as equipes novas (18/12).
