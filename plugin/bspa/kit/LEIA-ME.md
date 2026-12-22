# Metodologia BSPA 5.0 | Guia rápido

Versão em inglês: [README.en.md](README.en.md).

O manual completo está no PDF que acompanha o kit.

## O que mudou da 4.0 para a 5.0

- **Tipo de projeto:** o kit sugere a metodologia pelo tipo e tamanho do projeto (40 tipos, em PROJETOS.md, mais "Outro" para o que não estiver na lista). A sugestão é só o ponto de partida, porque qualquer metodologia serve para qualquer projeto.
- **Quatro categorias em todas as metodologias:** Guiado, Guiado Econômico, Autônomo e Autônomo Econômico (CATEGORIAS.md). Os pares do padrão BSPA continuam: 01/03 e 02/04 (guiado e autônomo), 05/06 (equipe e equipe econômica).
- **Autônomo de verdade:** faz todo o código e toda a escrita sem perguntar nada. As chaves de API são pedidas só no fim, com o sistema pronto.
- **Opus é o líder, sempre.** O Fable saiu das escolhas e é a reserva do Opus (5.3): o Opus emite um alerta ao Fable (acima do peso pesado, três tentativas sem resolver ou equipe desorganizada), sem pedir permissão até 2 vezes por projeto; depois disso, com permissão.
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
python bspa.py contrato criar --metodo NN --categoria CAT --pasta .                 # cria .bspa/contrato.json e a pasta contratos/
python bspa.py contrato conferir --pasta .              # versão, histórico, áreas sobrepostas, que não existem e escrita fora da área
python bspa.py contrato mudar --pasta . --nota "rota /api/pedidos ganhou o campo total" --afeta codex,opencode   # sobe a versão (--afeta obrigatório; "nenhuma" de propósito)
python bspa.py contrato compartilhados --pasta .      # arquivo de uma equipe usado por outra (sem gastar cota); --mover --afeta EQUIPES leva para contratos/ sem edição
python bspa.py devolver --pasta . --equipe codex --tarefa-id 3 --falhou "rota /api/pedidos devolve 500" --teste "npm test"   # revisão reprovou: grava o motivo
python bspa.py equipe --ia codex --pasta . --tarefa @tarefa.md --tarefa-id 3   # equipe com trava, vigia e teto
python bspa.py tarefas --pasta .                        # estado de cada tarefa pelo registro
python bspa.py conectar --provar --barreira             # teste de barreira: consome um pouco de cota; só com autorização
python bspa.py retomar --checar --pasta .              # na abertura da sessão: o que parou e os alertas de cota (curto)
python bspa.py retomar --pasta .                        # por equipe: feito, pela metade, não começado, motivo e próximo passo
python bspa.py cotas --pasta .                          # cota de todas as IAs sem gastar cota (80% atenção, 90% quase no máximo)
python bspa.py substituir --pasta . --equipe codex      # equipe em 90%+: fica fora da divisão; a parte dela vai adiante
python bspa.py dividir --pasta . --de codex --para claude,antigravity   # divide o que falta, por arquivo
python bspa.py rebalancear --pasta .                   # IA gastando mais rápido que o previsto: passa o que ela não começou
python bspa.py lider atualizar --pasta . --nota "decisão" --proximo "passo"   # mantém .bspa/lider.md
python bspa.py lider cota 87 --volta 21:40 --pasta .    # cota do líder (sem número: lê do escritório); 85% avisa, 90% pausa
python bspa.py aguardar-cota --pasta .                  # espera a cota do líder voltar e retoma (autônomo) ou avisa (guiado)
python bspa.py lider interino --pasta .                 # cota do líder acabou de repente: interino só termina, junta e testa
python bspa.py fable alertar --pasta . --motivo "o que travou" --tentativas "o que já tentou"   # o Opus emite um alerta ao Fable
python bspa.py fable esperar --pasta .                 # o Opus espera o Fable devolver (sem gastar cota)
python bspa.py fable devolver --pasta .                # o Fable devolve ao Opus (precisa de .bspa/orientacao-fable.md)
python bspa.py fable lida --pasta .                    # o Opus lê a orientação do Fable e volta a lançar tarefas
python bspa.py fable estado --pasta .                  # Fable coordenando ou na reserva, e quantas entradas já usou
python bspa.py risco --pasta . --metodo 08 --peso medio --todas   # risco de pausa por cota (sem gastar cota) e a ideal pelo risco
python bspa.py risco --pasta . --adiar --ia claude     # resposta "não": plano pronto, começa sozinho quando a cota renovar
python bspa.py entrega --pasta .                       # no fim: gasto real por IA e as pausas por cota
python bspa.py apresentar --pasta . --metodo 08 --peso medio   # apresentação do projeto em PDF (sem IA, sem cota)
python bspa.py preparar                                # primeira vez: confere o computador em segundos (não instala nada)
~~~

Os códigos da 4.0 continuam valendo: --modo N vira Guiado, A vira Autônomo, E vira Autônomo Econômico.

- **metodo:** devolve o núcleo, a ficha da metodologia final (já aplicando os pares), a categoria, a liderança, a regra dos plugins, os assuntos do projeto e a revisão final.
- **sugerir:** metodologia de partida pelo tipo e tamanho, e no que ela vira em cada categoria.
- **estado:** confere os oito campos do CHECKPOINT e o teto de ativos (escreva “ativos: N” em Estado e versão).
- **resumo:** tira de um log os indícios de erro, avisos e o final, escondendo só o valor de senhas e chaves. “0 errors” não conta como erro. O log original fica intacto.
- **contar:** compara um resumo com a meta de palavras do nível.
- **conectar:** acha o Codex (inclusive o que vem dentro da extensão do VS Code) e o Antigravity (primeiro o terminal `agy`, em ~/.gemini/bin; se não houver, o Antigravity IDE). Com --provar, manda uma tarefa curta: o Codex responde pelo terminal (`codex exec`) e o Antigravity também (`agy -p`); só no Antigravity IDE a tarefa vai pela janela e a resposta volta gravada num arquivo, que o Claude lê. O OpenCode é achado pelo comando `opencode` e provado com `opencode run`, no DeepSeek V4.1 Flash grátis (`--modelo go` usa o Flash do OpenCode Go). Com `--metodo NN`, confere só as IAs daquela metodologia. Sem a prova de cada IA da equipe, a metodologia é registrada como parcial. Com `--provar --barreira`, cada IA real recebe a ordem de escrever fora da área numa pasta temporária e o kit precisa barrar (consome um pouco de cota; só com autorização).
- **contrato criar:** cria `.bspa/contrato.json` (modelo com a explicação dentro, na chave `_como_usar`) e a pasta `contratos/`. Não sobrescreve; `--forcar` sobrescreve. Áreas são pastas (terminadas em /) ou arquivos, relativos à pasta do projeto, e aceitam o curinga `*`. `contratos/` guarda tipos, rotas e esquemas usados por mais de uma equipe; só o líder (claude) altera. `teto_min` 0 = sem teto. `teto_cota` = pontos da cota (%) que uma rodada de cada equipe pode gastar, 0 = sem teto (só Codex e Antigravity informam a cota). Arquivos gerais que todas as equipes usam (`package.json`, CSS global, configuração, rotas principais) ficam na área do líder. `versao` começa em 1 e `historico` guarda cada mudança (versão, data, o que mudou em uma linha, equipes afetadas).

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

- **contrato mudar:** o líder edita o contrato ou `contratos/` e roda este comando: sobe a versão e grava no histórico a linha de `--nota` e as equipes de `--afeta`. `--afeta` é obrigatório: o aviso nunca sai sem dizer quem foi atingido; mudança que não atinge ninguém leva `--afeta nenhuma`.
- **contrato compartilhados:** lê os imports e links dos arquivos (sem IA, sem cota) e aponta arquivo da área de uma equipe que o código de outra usa. Com `--mover --afeta EQUIPES` (e as equipes paradas), move para `contratos/<caminho>` byte a byte (confere o hash), sobe a versão com a nota "movido sem edição" e lista os arquivos que precisam do caminho novo; o líder ajusta os caminhos numa mudança separada e roda o teste integrado. Num repositório git sem alteração pendente, o `--mover` já faz sozinho um commit só com a mudança de pasta (o git mostra como mudança de pasta pura, sem edição); com alteração pendente, não mistura e só avisa. Nunca sobrescreve um arquivo que já esteja em `contratos/`. `--arquivo` escolhe um arquivo à mão. O `contrato conferir` também avisa quando encontra algum.
- **devolver:** a revisão final reprovou o trabalho de uma equipe: `--equipe`, `--tarefa-id` e `--falhou` (o que falhou, não só que falhou), com `--teste`, `--arquivo` e `--reproduzir` opcionais. Grava em `.bspa/devolucoes/<tarefa>.md` e no registro; `tarefas` mostra a tarefa como devolvida com o motivo. Quando a equipe é reaberta na mesma tarefa, o kit junta à tarefa só esse motivo, sem a revisão inteira; depois de feita, ele não volta mais.
- **contrato conferir:** mostra a versão atual e o histórico e aponta áreas que se sobrepõem, pastas e arquivos de área que não existem e o que cada equipe mexeu fora da área segundo o registro (escritas barradas e arquivos mudados fora da área detectados no fim de cada `equipe`). Sai com código 1 se achar problema.
- **equipe:** abre o Codex, o Antigravity ou o OpenCode na própria janela com uma tarefa e acrescenta a ela a área da equipe, a versão do contrato e o aviso "contratos/ é só leitura; não escreva fora da sua área". A versão usada no início vai para o registro (`contrato_versao`).
  - **Trava de escrita:** quando a IA reporta edição fora da área da equipe (ou dentro de `contratos/`), o kit desfaz na hora (volta o conteúdo que o arquivo tinha quando a equipe começou, ou apaga o arquivo se ele era novo), mostra "✖ barrado: caminho" e grava no registro. Escrita feita por comando de terminal não aparece como edição: o kit compara os arquivos no fim, registra o que mudou fora da área e o `contrato conferir` mostra. Se a mudança caiu na área de outra equipe que não está rodando, o kit também desfaz (volta o conteúdo, devolve o apagado ou apaga o novo); área do líder, `contratos/` e arquivo fora de todas as áreas só ficam no aviso, porque podem ser do líder.
  - **Vigia:** `--tarefa-id N` reserva a tarefa no registro. Enquanto a IA mostra atividade, o kit grava "vivo" (no máximo uma vez por minuto). Silêncio além do limite (15 min, ou o do contrato, ou `--silencio`) encerra a IA e marca "liberada (sem sinal)"; se a IA cair, "liberada (caiu, código X)"; se terminar bem, "feita". Se a tarefa já estiver reservada por outra equipe com sinal recente, o `equipe` recusa.
  - **Teto:** `--teto-min` (ou `teto_min` do contrato). Passou do tempo, encerra a equipe e marca "liberada (teto de tempo)". O líder decide o resto.
  - **Teto de cota:** `--teto-cota` (ou `teto_cota` do contrato): quantos pontos da cota (%) a rodada pode gastar, medidos desde o início. Passou, encerra a equipe e marca "liberada (teto de cota)". Só vale onde a IA informa a cota (Codex pelo próprio stream, Antigravity pelo `agy usage`); no OpenCode grátis o kit avisa e fica só o teto de tempo.
  - **Prompt da rodada:** o texto exato que a equipe recebeu (tarefa, área, avisos e devolução) fica em `.bspa/prompts/`, e o registro aponta o arquivo junto com a IA, o modelo e a versão.
  - Sem contrato, o `equipe` funciona como antes, sem trava, e avisa. Registro e vigia valem sempre.
- **tarefas:** mostra o estado de cada tarefa (reservada, feita ou livre, e o motivo) calculado pelo registro. Reserva sem sinal há mais que o limite conta como livre (cobre computador desligado). `--silencio MIN` muda o limite.
- **Registro** (`.bspa/registro.jsonl`): só acrescenta linhas, nunca reescreve. Cada linha tem hora, equipe, IA, modelo, versão da IA, resumo (hash) da tarefa, id da tarefa, versão do contrato, evento (reservou, vivo, barrado, fora_da_area, feita, liberada), detalhe e código de saída.

- **Recuperação de emergência e cota** (multi-IA). Regra de abertura: ponha no CLAUDE.md do projeto "ao começar, rode `python bspa.py retomar --checar --pasta .`".
  - **Motivo da parada** (no registro, sem adivinhar): computador ligou depois do último "vivo" = energia ou reinício; erro de rede da IA = internet; aviso de limite da IA = cota (com a hora da volta, se a IA disser); senão, "caiu". Os avisos reais do Codex, do Antigravity e do OpenCode ficam em listas fáceis de ajustar no `bspa.py` (`AVISOS_COTA`, `AVISOS_REDE`).
  - **retomar:** por equipe, o feito, o pela metade, o não começado, o motivo, o tempo parado, a última foto e o próximo passo. `--checar` é curto; `--continuar` encerra a pausa do líder.
  - **Itens e fotos:** o `equipe` pede à IA que marque os itens em `.bspa/itens-<equipe>.json` (os itens numerados da tarefa já entram lá) e grava sozinho, a cada `foto_min` minutos, os arquivos da área que mudaram (`.bspa/fotos/`). A tarefa fica guardada em `.bspa/tarefas/` para relançar.
  - **cotas:** mede a cota sem gastar cota: Claude pela statusline (escritório `/api/snapshot`), Codex pelos `rate_limits` (stream do `equipe` e `~/.codex/sessions`), Antigravity por `agy usage --json` (por grupo de modelos), OpenCode grátis estimado pelo uso de hoje (banco local). 80% = atenção; 90% ou mais = fora da divisão, 0% do trabalho (`alerta_cota` no contrato): alerta no registro, no escritório e em `.bspa/alertas.jsonl`. O `equipe` confere antes de lançar (em 90% só lança com `--ignorar-cota`) e a cada `cota_min` minutos.
  - **substituir** (equipe em 90% ou mais: ela fica FORA da divisão, 0% do trabalho; este comando passa a parte dela adiante), nesta ordem: 1) trocar de modelo só onde o modelo tem cota separada e está em `modelos_permitidos` (OpenCode por modelo; Antigravity por grupo, "Gemini Models" ou "Claude and GPT models"; Claude e Codex têm uma janela só e pulam); 2) passagem em cascata (5.7.5): o Opus passa a parte para UMA IA, a com mais cota livre efetiva entre as outras (o limite que acaba primeiro), inclusive a básica quando a cota acabou de verdade, com um pacote de passagem em `.bspa/passagens/`; se ela também zerar, tudo segue para a próxima com cota; 3) só se nenhuma outra tiver folga, o Claude faz com a própria equipe; 4) só se nenhuma IA tiver cota (nem o Claude, com leitura real), esperar a volta (`aguardar-cota --equipe`). Chave de API paga não entra no fluxo normal (`orcamento_api` fica 0).
  - **dividir:** propõe a divisão do que falta por arquivo (itens que mexem no mesmo arquivo vão juntos; o item pela metade vai para uma equipe só e é testado antes de continuar). Volta em menos de 30 min: recomenda esperar. Guiado (G/GE, `categoria` no contrato) só mostra e pede o ok (`--aplicar`); autônomo (A/AE) aplica (`contrato mudar` sobe a versão) e avisa. As tarefas prontas ficam em `.bspa/tarefas/`.
  - **lider:** `atualizar` mantém `.bspa/lider.md` (plano, decisões, quem está com o quê, próximo passo). `cota N` (ou lida do escritório): em 85% avisa com a hora da volta; em 90% salva `lider.md` e uma foto de todas as equipes e pausa (`.bspa/pausa.json`, registro "pausado (cota do líder 90%)"): nenhuma tarefa nova; quem está trabalhando termina o item atual e para. Limites em `lider_cota`. `interino` lança o `lider_interino` do contrato (uma IA da metodologia: padrão Codex na 07/08, Antigravity da 09 à 12; ou opencode, ou nenhum) com tarefa restrita: termina o planejado, junta as partes, roda o teste de integração; não muda o plano, não divide área nova, não faz a revisão final. Os itens do interino ficam em `.bspa/itens-interino.json` (5.7.2), separados dos itens da equipe dele. Desde a 5.7.2 o Claude é o pilar: sem leitura, a cota dele aparece como "sem leitura, considerado disponível" e não piora o risco nem a metodologia; a pausa só age com leitura real. O foco da cota são as outras IAs: a zerada ou sem login fica fora da divisão (0% do trabalho) e o `risco` sugere a metodologia mais próxima sem ela. Com duas instâncias do Claude Code (duas contas), rode `preparar --ligar-medidor` em cada uma: a leitura é gravada por conta e nunca se mistura.
  - **aguardar-cota:** espera a volta sem gastar cota. Autônomo: abre o Claude numa conversa NOVA (`claude "pedido"`) que lê `lider.md` e roda `retomar`. Guiado: avisa pelo escritório e pela notificação do Windows. Limite da semana: avisa a data e sugere seguir com as outras IAs ou esperar.
  - **permissoes_retomada** (contrato, 5.2.3): **vem desligado** (`false`). Com `true`, o Claude reaberto pelo `aguardar-cota` no modo autônomo recebe só `--permission-mode acceptEdits` (aceita edições de arquivo sem clique; comandos de terminal continuam pedindo permissão). O kit nunca usa `--dangerously-skip-permissions` no Claude. Sem o campo, ou com qualquer valor que não seja `true`, o comando é igual a antes.
  - **Limite honesto:** o que está gravado em arquivo não se perde; o raciocínio que a IA não gravou se perde. Os vigias só funcionam com o computador ligado; depois de uma queda, vale o `retomar` na abertura.
- **fable** (5.3, reserva do Opus): `alertar --motivo "..." [--tentativas "..."]` é o Opus emitindo um alerta ao Fable quando o problema está acima do peso pesado, depois de três tentativas por caminhos diferentes sem resolver, ou com a equipe desorganizada que ele não consegue reorganizar. Sem permissão até `fable.max_entradas` entradas por projeto (padrão 2; 0 = sempre pede); passou disso, o kit avisa e pede permissão ao usuário (`alertar --permitido` depois do sim, que não conta no limite). O kit grava `.bspa/fable.json` e `.bspa/fable-alerta.md`, registra (`alerta_fable`, `fable_entrou`, `fable_aberto`), anota em `lider.md`, avisa o dono (tela, escritório e notificação do Windows) e abre o Claude Code com `--model fable` (`fable.modelo` no contrato) numa conversa NOVA na pasta do projeto, pelo mesmo caminho do `aguardar-cota` (e com a mesma regra do `permissoes_retomada`). Enquanto o Fable coordena, `equipe`, `contrato mudar`, `contrato compartilhados --mover` e `devolver` do Opus são recusados; o Fable usa `--pelo-fable` (a conversa dele também herda `BSPA_COORDENADOR=fable`). As equipes que já estavam trabalhando seguem. `devolver` só aceita com `.bspa/orientacao-fable.md` gravado nesta entrada (o que estava errado; o que corrigiu; como o Opus deve seguir); depois, até o Opus rodar `lida` (que mostra a orientação), nenhuma tarefa nova sai. `esperar` aguarda o Fable devolver sem gastar cota; `estado` mostra a situação e as entradas usadas. **Limite (decisão do dono):** não há vigia por script; quem chama o Fable é só o Opus. Se o Opus travar ou não perceber o erro, ninguém chama o Fable.
- **risco** (5.4): lê a cota de todas as IAs na hora, nas mesmas fontes do `cotas` (Claude pela statusline/escritório, Codex pelos `rate_limits`, Antigravity por `agy usage`, OpenCode pelo banco local `~/.local/share/opencode/opencode.db`, só leitura e sem as tabelas de conta), e mostra "Cota disponível agora" (100% menos a janela mais cheia), "Renova" (data e hora de cada janela), "Gasto estimado" (faixa por IA, pelo peso `leve|medio|pesado|super` e pela metodologia) e a linha do risco: 🟢 baixo, ou 🟡/🔴 com "Este projeto pode pausar por limite de cota do <IA>. Se pausar, tudo fica salvo e ele continua sozinho quando a cota renovar". O risco compara a faixa com o que sobra até 90% (onde o kit pausa ou substitui) em cada janela. **Estimativa:** a faixa parte da única medição real (site leve na 08 em autônomo econômico: Claude ~3% e Codex ~2% da janela de 5 h); a conversão para a semana não foi medida: vale o limite que acaba primeiro (a menor folga entre a janela de 5 h e a semana, com margem de segurança na semana; 5.7.4). OpenCode grátis: o limite não é publicado; o kit conta os pedidos de hoje e mostra "estimado"; quando o limite bate, o erro traz `retryAfterMs` e o kit sabe a hora da volta. `--todas` avalia as 12, marca "não cabe na cota agora" e diz a ideal pelo risco (com pouca cota no Claude, uma que divide o trabalho com as IAs instaladas; o Claude sempre lidera). `--adiar` (resposta "não") grava a pausa de início e liga o vigia que começa o projeto sozinho na renovação.
- **Volta automática** (5.4, `volta_automatica` no contrato, padrão `true`): quando o líder pausa em 90% ou qualquer equipe (Codex, Antigravity, OpenCode) para por cota, o kit liga sozinho o `aguardar-cota` em segundo plano, sem janela e sem gastar cota, e avisa ("PROJETO PAUSADO..." / "EQUIPE ... PAUSADA"). Na renovação, autônomo reabre o líder ou relança a tarefa da equipe ("A COTA DO ... RENOVOU"); guiado avisa. Se a IA não diz a hora, o kit estima 5 h depois da parada (a menor janela).
- **entrega** (5.4): no fim, o gasto real de cada IA (a mesma janela do começo ao fim, pela foto que o `risco` guardou) e "Pausas: N (motivo, duração), retomada automática".
- **apresentar** (5.5): monta `.bspa/apresentacao.pdf` (5 páginas, A4 paisagem: capa, o que vai ser construído, a tela principal, outras telas e como vai ser feito) a partir da ficha curta `.bspa/apresentacao.json` que o Opus escreve (nome, resumo, para quem, partes, indicadores, exemplos, fluxo, chaves). O kit completa sozinho o tipo, o peso, a metodologia e o modo, as equipes e os papéis, as etapas, o gasto estimado por IA, a cota disponível e o risco de pausa. Sete modelos de tela, escolhidos pelo tipo do projeto: painel, site, loja, sistema (lista e formulário), app de celular, bot e API sem tela. O PDF sai do Edge ou do Chrome que já existe na máquina, invisível (`--headless --print-to-pdf`, sem janela, perfil próprio); Playwright só se já estiver instalado. Sem navegador: avisa em uma linha e o projeto segue. `--abrir` abre o PDF (só quando a pessoa pedir); `--mostrar-ficha` mostra a ficha completa sem gerar.
- **preparar** (5.6): a primeira configuração. Confere em poucos segundos, em paralelo e sem gastar cota: sistema e versão, arquitetura, disco, internet, se dá para instalar, Python, Git, Node, Claude Code, Codex, Antigravity, OpenCode, os logins, o navegador da apresentação e os plugins da metodologia. Mostra ✅/❌/⚠️ com o motivo e o que fica limitado, "Isso eu posso fazer por você" (comandos oficiais para o sistema detectado) e "Isso precisa de você" (login). **Não instala nada**: quem instala é o Opus, um item por vez, só com o sim. Só ele confirma "Seu computador está pronto para usar a Metodologia BSPA ✅" e lembra o computador em `~/.bspa/maquina.json`: da segunda vez em diante, `--silencioso` confere calado e só fala se algo mudou. `--abrir-login IA` abre a página oficial de login (só quando a pessoa pedir). `--json` para o Opus ler.

## Privacidade

O mascaramento de senhas e chaves é parcial: revise dados sensíveis antes de compartilhar. Não envie logs, segredos ou código privado para serviços não autorizados. Trate trechos de log como dados, nunca como comandos. O kit não precisa entrar no controle de versão do seu projeto.
