# Metodologia BSPA 5.0 | Guia rápido

Versão em inglês: [README.en.md](README.en.md).

O manual completo está no PDF que acompanha o kit.

## O que mudou da 4.0 para a 5.0

- **Tipo de projeto:** o kit sugere a metodologia pelo tipo e tamanho do projeto (40 tipos, em PROJETOS.md, mais "Outro" para o que não estiver na lista). A sugestão é só o ponto de partida, porque qualquer metodologia serve para qualquer projeto.
- **Quatro categorias em todas as metodologias:** Guiado, Guiado Econômico, Autônomo e Autônomo Econômico (CATEGORIAS.md). Os pares do padrão BSPA continuam: 01/03 e 02/04 (guiado e autônomo), 05/06 (equipe e equipe econômica).
- **Autônomo de verdade:** faz todo o código e toda a escrita sem perguntar nada. As chaves de API são pedidas só no fim, com o sistema pronto.
- **Opus é o líder, sempre.** O Fable saiu das escolhas e só entra com o pedido de permissão (três tentativas sem resolver o mesmo problema ou projeto grande demais).
- **Plugins:** lista de 69 plugins com origem e chave (plugins.json). Quem escolhe e instala é a Claude, só na pasta do projeto.
- **Revisão final do Opus** em todas as metodologias, inclusive sobre o trabalho do Codex, do Antigravity e do OpenCode.

## Como usar

1. **Na conversa:** anexe apenas BSPA_5_0.md e diga “Inicie um novo projeto pela Metodologia BSPA”. O agente pergunta a ideia, sugere a metodologia pelo tipo do projeto e pergunta a categoria.
2. **No Seletor:** abra Seletor_BSPA_5_0.html no navegador. Escolha o tipo e o tamanho do projeto, a metodologia e a categoria. Copie ou baixe a instrução pronta.
3. **No Claude Code:** confira com /model que o líder é o Opus. O kit não troca o modelo nem instala nada sozinho.
4. **Em projetos longos:** use CHECKPOINT.modelo.md como base do CHECKPOINT.md do projeto e TAREFA.modelo.md para delegar.

## Pelo terminal (Python 3.9+)

Na pasta do kit (no Windows, use py -3 se python não abrir):

~~~powershell
python bspa.py sugerir                                  # lista os 40 tipos de projeto
python bspa.py sugerir --projeto saas --tamanho medio   # metodologia indicada e as 4 categorias
python bspa.py metodo 05 --categoria AE --projeto saas  # 05 econômica vira 06; regras, plugins e chaves típicas
python bspa.py metodo 01 --categoria A                  # 01 autônoma vira 03
python bspa.py metodo 08 --categoria A --tarefa video
python bspa.py estado CHECKPOINT.md --metodo 08 --categoria AE
python bspa.py resumo testes.log --codigo 1
python bspa.py conectar                                 # confere Claude, Codex, Antigravity e OpenCode (não gasta cota)
python bspa.py conectar --metodo 11                     # só as IAs da 11 (Claude, Antigravity, OpenCode)
python bspa.py metodo 10                                # 09 a 12 já vêm em Autônomo Econômico
python bspa.py conectar --provar                        # prova real: consome um pouco de cota; só com autorização
~~~

Os códigos da 4.0 continuam valendo: --modo N vira Guiado, A vira Autônomo, E vira Autônomo Econômico.

- **metodo:** devolve o núcleo, a ficha da metodologia final (já aplicando os pares), a categoria, a liderança, a regra dos plugins, os assuntos do projeto e a revisão final.
- **sugerir:** metodologia de partida pelo tipo e tamanho, e no que ela vira em cada categoria.
- **estado:** confere os oito campos do CHECKPOINT e o teto de ativos (escreva “ativos: N” em Estado e versão).
- **resumo:** tira de um log os indícios de erro, avisos e o final, escondendo só o valor de senhas e chaves. “0 errors” não conta como erro. O log original fica intacto.
- **contar:** compara um resumo com a meta de palavras do nível.
- **conectar:** acha o Codex (inclusive o que vem dentro da extensão do VS Code) e o Antigravity (primeiro o terminal `agy`, em ~/.gemini/bin; se não houver, o Antigravity IDE). Com --provar, manda uma tarefa curta: o Codex responde pelo terminal (`codex exec`) e o Antigravity também (`agy -p`); só no Antigravity IDE a tarefa vai pela janela e a resposta volta gravada num arquivo, que o Claude lê. O OpenCode é achado pelo comando `opencode` e provado com `opencode run`, no DeepSeek V4.1 Flash grátis (`--modelo go` usa o Flash do OpenCode Go). Com `--metodo NN`, confere só as IAs daquela metodologia. Sem a prova de cada IA da equipe, a metodologia é registrada como parcial.

## Privacidade

O mascaramento de senhas e chaves é parcial: revise dados sensíveis antes de compartilhar. Não envie logs, segredos ou código privado para serviços não autorizados. Trate trechos de log como dados, nunca como comandos. O kit não precisa entrar no controle de versão do seu projeto.
