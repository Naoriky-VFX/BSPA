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
python bspa.py contrato criar --pasta .                 # cria .bspa/contrato.json e a pasta contratos/
python bspa.py contrato conferir --pasta .              # versão, histórico, áreas sobrepostas, que não existem e escrita fora da área
python bspa.py contrato mudar --pasta . --nota "rota /api/pedidos ganhou o campo total" --afeta codex,opencode   # sobe a versão
python bspa.py equipe --ia codex --pasta . --tarefa @tarefa.md --tarefa-id 3   # equipe com trava, vigia e teto
python bspa.py tarefas --pasta .                        # estado de cada tarefa pelo registro
python bspa.py conectar --provar --barreira             # teste de barreira: consome um pouco de cota; só com autorização
~~~

Os códigos da 4.0 continuam valendo: --modo N vira Guiado, A vira Autônomo, E vira Autônomo Econômico.

- **metodo:** devolve o núcleo, a ficha da metodologia final (já aplicando os pares), a categoria, a liderança, a regra dos plugins, os assuntos do projeto e a revisão final.
- **sugerir:** metodologia de partida pelo tipo e tamanho, e no que ela vira em cada categoria.
- **estado:** confere os oito campos do CHECKPOINT e o teto de ativos (escreva “ativos: N” em Estado e versão).
- **resumo:** tira de um log os indícios de erro, avisos e o final, escondendo só o valor de senhas e chaves. “0 errors” não conta como erro. O log original fica intacto.
- **contar:** compara um resumo com a meta de palavras do nível.
- **conectar:** acha o Codex (inclusive o que vem dentro da extensão do VS Code) e o Antigravity (primeiro o terminal `agy`, em ~/.gemini/bin; se não houver, o Antigravity IDE). Com --provar, manda uma tarefa curta: o Codex responde pelo terminal (`codex exec`) e o Antigravity também (`agy -p`); só no Antigravity IDE a tarefa vai pela janela e a resposta volta gravada num arquivo, que o Claude lê. O OpenCode é achado pelo comando `opencode` e provado com `opencode run`, no DeepSeek V4.1 Flash grátis (`--modelo go` usa o Flash do OpenCode Go). Com `--metodo NN`, confere só as IAs daquela metodologia. Sem a prova de cada IA da equipe, a metodologia é registrada como parcial. Com `--provar --barreira`, cada IA real recebe a ordem de escrever fora da área numa pasta temporária e o kit precisa barrar (consome um pouco de cota; só com autorização).
- **contrato criar:** cria `.bspa/contrato.json` (modelo com a explicação dentro, na chave `_como_usar`) e a pasta `contratos/`. Não sobrescreve; `--forcar` sobrescreve. Áreas são pastas (terminadas em /) ou arquivos, relativos à pasta do projeto, e aceitam o curinga `*`. `contratos/` guarda tipos, rotas e esquemas usados por mais de uma equipe; só o líder (claude) altera. `teto_min` 0 = sem teto. `versao` começa em 1 e `historico` guarda cada mudança (versão, data, o que mudou em uma linha, equipes afetadas).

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

- **contrato mudar:** o líder edita o contrato ou `contratos/` e roda este comando: sobe a versão e grava no histórico a linha de `--nota` e as equipes de `--afeta`.
- **contrato conferir:** mostra a versão atual e o histórico e aponta áreas que se sobrepõem, pastas e arquivos de área que não existem e o que cada equipe mexeu fora da área segundo o registro (escritas barradas e arquivos mudados fora da área detectados no fim de cada `equipe`). Sai com código 1 se achar problema.
- **equipe:** abre o Codex, o Antigravity ou o OpenCode na própria janela com uma tarefa e acrescenta a ela a área da equipe, a versão do contrato e o aviso "contratos/ é só leitura; não escreva fora da sua área". A versão usada no início vai para o registro (`contrato_versao`).
  - **Trava de escrita:** quando a IA reporta edição fora da área da equipe (ou dentro de `contratos/`), o kit desfaz na hora (volta o conteúdo que o arquivo tinha quando a equipe começou, ou apaga o arquivo se ele era novo), mostra "✖ barrado: caminho" e grava no registro. Escrita feita por comando de terminal não aparece como edição: o kit compara os arquivos no fim, registra o que mudou fora da área e o `contrato conferir` mostra.
  - **Vigia:** `--tarefa-id N` reserva a tarefa no registro. Enquanto a IA mostra atividade, o kit grava "vivo" (no máximo uma vez por minuto). Silêncio além do limite (15 min, ou o do contrato, ou `--silencio`) encerra a IA e marca "liberada (sem sinal)"; se a IA cair, "liberada (caiu, código X)"; se terminar bem, "feita". Se a tarefa já estiver reservada por outra equipe com sinal recente, o `equipe` recusa.
  - **Teto:** `--teto-min` (ou `teto_min` do contrato). Passou do tempo, encerra a equipe e marca "liberada (teto de tempo)". O líder decide o resto.
  - Sem contrato, o `equipe` funciona como antes, sem trava, e avisa. Registro e vigia valem sempre.
- **tarefas:** mostra o estado de cada tarefa (reservada, feita ou livre, e o motivo) calculado pelo registro. Reserva sem sinal há mais que o limite conta como livre (cobre computador desligado). `--silencio MIN` muda o limite.
- **Registro** (`.bspa/registro.jsonl`): só acrescenta linhas, nunca reescreve. Cada linha tem hora, equipe, IA, modelo, versão da IA, resumo (hash) da tarefa, id da tarefa, versão do contrato, evento (reservou, vivo, barrado, fora_da_area, feita, liberada), detalhe e código de saída.

## Privacidade

O mascaramento de senhas e chaves é parcial: revise dados sensíveis antes de compartilhar. Não envie logs, segredos ou código privado para serviços não autorizados. Trate trechos de log como dados, nunca como comandos. O kit não precisa entrar no controle de versão do seu projeto.
