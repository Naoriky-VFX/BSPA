---
name: bspa
description: "Metodologia BSPA / BSPA Methodology. Use quando a pessoa quiser começar, planejar ou continuar um projeto com a Metodologia BSPA, escolher uma das 12 metodologias (01 a 12), juntar Claude com Codex, Antigravity ou OpenCode, ou retomar um projeto com pasta .bspa/. Use when someone wants to start, plan or resume a project with the BSPA Methodology, pick one of the 12 methodologies, combine Claude with Codex, Antigravity or OpenCode, or resume a project that has a .bspa/ folder."
---

# Metodologia BSPA

Responda sempre no idioma da pessoa. Em inglês, use `--en` nos comandos e os arquivos `.en.md` do kit.
*Always reply in the person's language. For English, add `--en` to the commands and use the kit's `.en.md` files. The English version of these steps is below.*

O kit fica na pasta `kit` deste plugin. Comando base: `python "<raiz do plugin>/kit/bspa.py"` (no Claude Code, a raiz é `${CLAUDE_PLUGIN_ROOT}`; no Windows, `py -3` se `python` não abrir). Nada do kit gasta cota, a não ser `conectar --provar` e `equipe`.

## 1. Antes de tudo

- **Líder = Claude com Opus.** Se o modelo atual não for Opus, avise e peça `/model opus`. O Fable é a reserva, com **autonomia total (5.7.6)**: sem limite de entradas e sem pedir permissão, em qualquer modo. **Erro grave** (teste que passava e quebrou, arquivo de outra área apagado ou sobrescrito, contrato violado, equipe parada ou em loop, a mesma tarefa falhando de novo, ou você não consegue resolver): `bspa.py fable alertar --pasta . --erro CÓDIGO --motivo "..."` e o Fable entra na hora, com intervenção completa. **Erro comum** (teste novo que falhou, tarefa devolvida, comando errado, divisão mal montada, atraso): o mesmo comando com o código comum deixa o Fable em alerta, acompanhando; se o erro afeta o projeto (`--afeta`) ou se repete, ele entra logo. `bspa.py fable checar --pasta .` acha no registro os graves que o kit enxerga; o kit roda o `fable checar` sozinho no fim de cada equipe e em cada `devolver` (5.7.7) e chama o Fable na hora. O Fable segue a ordem: avalia o projeto e a equipe, acha onde quebrou e por quê, recupera, reorganiza a equipe e devolve a coordenação a você com orientação. **Silêncio (5.7.6):** a pessoa não recebe aviso da orquestra interna (entrada e saída do Fable, passagem em cascata, trava de nível, pacote de passagem, revisão do Claude em item difícil, religar do medidor, rebalanceamento, pausa e retomada automática): tudo fica só no registro (`.bspa/`). A única coisa que aparece é uma linha na conversa quando o Fable entra e quando devolve ("⚙ Fable entrou — corrigindo o projeto." / "⚙ Fable devolveu a coordenação ao Opus."). O `retomar` e o relatório final mostram o histórico se a pessoa abrir. O guiado (G/GE) continua propondo o que já propunha.
- **Projeto em andamento?** Se a pasta tem `.bspa/`, rode `bspa.py retomar --pasta .`, leia `.bspa/lider.md` e continue de onde parou. Não comece outro projeto por cima.

### Primeira vez neste computador: a configuração guiada

Para quem nunca programou. Prepara o computador para a **Metodologia BSPA como um todo** (nunca cite números de metodologia nestes textos; diga em palavras o que fica limitado).

1. **Python primeiro**, antes de usar o `bspa.py`: rode `python --version` (no Windows também `py -3 --version`; no Mac e no Linux `python3 --version`). Faltou ou é mais velho que 3.9: explique que o kit da metodologia precisa dele e ofereça instalar (Windows `winget install Python.Python.3.12`; Mac `brew install python@3.12`; Linux `sudo apt install python3`; ou https://www.python.org/downloads/).
2. **O kit lembra a máquina** (`~/.bspa/maquina.json`, fora da pasta do projeto, com a data e o resultado da última checagem). Em toda sessão rode `bspa.py preparar --silencioso`: da segunda vez em diante ele confere calado e rápido. Código 0 e nada escrito = nada mudou: **não diga nada** e siga para o pedido. Código 3 = algo mudou (IA deslogada, ferramenta removida, versão desatualizada, plugin faltando para o tipo do projeto): fale só disso, em poucas linhas, e resolva com os passos 4 e 5. Código 1 = primeira vez: faça a configuração completa abaixo. A configuração completa com a pessoa só acontece na primeira vez ou quando ela pedir (ex.: "/bspa:bspa configurar", "configurar o computador"). Na configuração completa, diga em uma linha "Vou conferir rapidinho o seu computador (leva alguns segundos)." e rode `bspa.py preparar` (com `--tipo TIPO` se já souber o tipo do projeto). O **script** faz a varredura (zero tokens, poucos segundos): sistema e versão, arquitetura, espaço em disco, internet, se dá para instalar, Python, Git, Node, Claude Code, Codex, Antigravity, OpenCode, os logins, o navegador da apresentação e os plugins da metodologia. Leia o resultado; se faltar algo que o script não cobre, complete você mesmo com poucos comandos rápidos (sem subagente).
3. Explique antes de qualquer ajuste: "Para a Metodologia BSPA funcionar no seu computador, vamos precisar fazer alguns ajustes. Vou te mostrar o que já está pronto, o que falta e por quê. Nada é instalado sem a sua autorização." Mostre a lista ✅/❌/⚠️ e as duas partes que o script dá: **"Isso eu posso fazer por você"** (instalações pelo terminal) e **"Isso precisa de você"** (login, senha, códigos).
4. Se houver algo para instalar ou logar, pergunte: "Quer que eu te acompanhe em tempo real, passo a passo, na configuração?" Depois, **um item de cada vez**: diga o que é e para que serve, peça o sim, instale com o comando oficial que o script mostrou (só os comandos dele, adaptados ao sistema detectado) e rode `bspa.py preparar` de novo para confirmar. Nunca instale sem o sim. Plugins entram só na pasta do projeto, quando ele começar.
5. **Login:** você nunca digita senha nem código. Ofereça: "Quer que eu abra a página de login para você?" e, com o sim, `bspa.py preparar --abrir-login claude|codex|antigravity|opencode` (página oficial). Ensine o comando de login que o script mostrou e o que vai aparecer; se a pessoa esqueceu a senha, o mesmo comando mostra o caminho oficial de recuperar. Depois confira com `bspa.py preparar`.
6. Convide: "Se travar em algum passo, mande um print da tela que eu te oriento." (o Claude Code aceita imagem colada).
7. **Só o script confirma** "Seu computador está pronto para usar a Metodologia BSPA ✅". Se a pessoa preferir pular o que falta, siga com o que já funciona: as metodologias que precisam da IA que falta ficam indisponíveis no cardápio.

## 2. O pedido (uma pergunta só, e só se faltar)

- Se a pessoa não escreveu nada junto com o comando, pergunte **apenas**: "O que você quer criar? Cole o seu prompt ou escreva com as suas palavras." e espere.
- Se ela já escreveu ou colou um prompt (inclusive o que o Seletor gera), **não pergunte nada**: leia.

Do texto dela, tire sozinho, sem perguntar: o tipo de projeto (o mais próximo dos 40 de `bspa.py sugerir`; "outro" serve para o resto), o que precisa ter e o **peso**:

| Peso | Como reconhecer |
|---|---|
| leve | uma parte só, poucos arquivos, sem integração (site simples, script, documento) |
| médio | várias partes que se encaixam, ou uma integração (API, banco, login) |
| pesado | sistema com várias áreas, banco, API e painel; semanas de trabalho de uma pessoa |
| super pesado | muitos módulos, várias integrações, trabalho longo e em etapas |

Depois rode, sem perguntar: `bspa.py conectar` (quais IAs estão instaladas), `bspa.py sugerir --projeto TIPO --tamanho pequeno|medio|grande` (leve = pequeno; médio = medio; pesado e super pesado = grande) e `bspa.py risco --pasta . --metodo NN --peso leve|medio|pesado|super --todas` (NN = a sugerida). O `risco` lê a cota de cada IA **agora**, nas mesmas fontes que a pessoa vê, e não gasta cota: ele dá as linhas "Cota disponível agora", "Renova", "Gasto estimado" e a do risco, e diz a ideal pelo risco. Copie essas linhas como vieram; se uma leitura falhou, ele diz "não lida": nunca invente número.

## 3. O cardápio (sempre neste formato)

Mostre em uma mensagem só, nesta ordem. A ideal vem **separada em cima**; a lista de baixo traz só as outras 11, **sem repetir a ideal**.

```
O que entendi: <tipo de projeto> · peso <leve|médio|pesado|super pesado>
IAs instaladas: Claude · Codex · Antigravity · OpenCode
Cota disponível agora: Claude NN% · Codex NN% · Antigravity NN% · OpenCode grátis (com limite)
Renova: Claude <data hora> · Codex <data hora> · Antigravity <data hora> · OpenCode <...>

⭐ METODOLOGIA IDEAL PARA ESTE PROJETO

   <bolinha> NN · NOME   [<modo>]   Gasto <nível>
   IAs que vão trabalhar: <ex.: Claude (sozinho) | Claude (líder), Codex e Antigravity>
   <texto fixo da metodologia>
   Por quê: <o motivo, em uma linha, ligado a este projeto>
   Gasto estimado: Claude X a Y% · Codex X a Y% · Antigravity X a Y%
   🟢 Risco de pausa: baixo
   (ou, no médio/alto: 🟡/🔴 + "Este projeto pode pausar por limite de cota do <IA>. Se pausar, tudo fica salvo e ele continua sozinho quando a cota renovar (<IA>: <data e hora>).")

O gasto é uma estimativa: o valor não é exato, é uma margem aproximada.
No fim eu digo quanto gastou de verdade.

Se preferir outra metodologia:

Um agente só
<bolinha> NN · NOME   [<modo>]  <texto fixo>. Gasto <nível>
Equipe do Claude
<bolinha> NN · NOME   [<modo>]  <texto fixo>. Gasto <nível>
Várias IAs juntas
<bolinha> NN · NOME   [<modo>]  <texto fixo>. Gasto <nível>
... (as outras 11, em ordem de número, dentro do seu bloco)
Exemplo: 🟢 08 · MULTI-IA+   [Autônomo e econômico]  três equipes (Claude, Codex e Antigravity), cada IA com os seus ajudantes; até 9 agentes, 6 no modo econômico. Gasto baixo
(quando não cabe: 🔴 NN · NOME   [<modo>]  <texto fixo>. Não cabe na cota agora)

Os modos, explicados:

   Autônomo: executa o projeto 100%, sem fazer perguntas ao dono do projeto. Chaves de API ficam para o fim.
   Econômico: gasta o mínimo de cota. Scripts locais fazem o trabalho repetitivo, com menos agentes ao mesmo tempo.
   Autônomo e econômico: as duas coisas juntas. Faz tudo sozinho e gastando o mínimo. É o indicado.
   Guiado: mostra o plano e espera a sua aprovação antes de fazer.
   Guiado e econômico: mostra o plano, espera a sua aprovação e gasta o mínimo.

Para seguir com a ideal, responda: ok
Para outra metodologia, responda o número (ela segue no modo entre colchetes).
Para outro modo (ex.: guiado), escreva também o nome do modo. Exemplo: 12 guiado
```

Texto fixo de cada metodologia (use **exatamente** estas frases, para todo mundo ver a mesma explicação; no bloco da ideal, use a mesma frase):

| Bloco | Nº · Nome | Texto fixo |
|---|---|---|
| Um agente só | 01 · BSPA | mostra o plano, você aprova, e ele faz e testa |
| Um agente só | 02 · BSPA+ | lista cada exigência do projeto e confere uma por uma no fim; você aprova o plano |
| Um agente só | 03 · BSPA PLUS | planeja, faz e testa sozinho, sem perguntar |
| Um agente só | 04 · BSPA+ PLUS | confere cada exigência como a 02, mas sozinho, anotando cada etapa |
| Equipe do Claude | 05 · BSPA-OM PLUS | o Claude monta uma equipe de especialistas (um para o visual, outro para os dados, por exemplo) e um revisa o trabalho do outro |
| Equipe do Claude | 06 · BSPA-OM PLUS+ | a mesma equipe da 05, com no máximo 3 agentes, para gastar menos |
| Várias IAs juntas | 07 · MULTI-IA | o Claude lidera e passa as tarefas direto para o Codex e o Antigravity; até 3 agentes |
| Várias IAs juntas | 08 · MULTI-IA+ | três equipes (Claude, Codex e Antigravity), cada IA com os seus ajudantes; até 9 agentes, 6 no modo econômico |
| Várias IAs juntas | 09 · DUO | o Claude lidera o Antigravity direto; 2 agentes |
| Várias IAs juntas | 10 · DUO+ | duas equipes (Claude e Antigravity), cada uma com os seus ajudantes; até 6 agentes, 4 no modo econômico |
| Várias IAs juntas | 11 · MULTI-IA OC | o Claude lidera o Antigravity e o OpenCode, que é grátis; até 3 agentes |
| Várias IAs juntas | 12 · MULTI-IA+ OC | três equipes (Claude, Antigravity e OpenCode), cada IA com os seus ajudantes; até 9 agentes, 6 no modo econômico |

Modo entre colchetes (o que vale quando a pessoa só digita o número): 01 [Guiado] · 02 [Guiado] · 03 [Autônomo e econômico] · 04 [Autônomo e econômico] · 05 [Autônomo] · 06 [Autônomo e econômico] · 07 a 12 [Autônomo e econômico]. Ele aparece em **todas** as linhas, na ideal e nas outras 11. Se a pessoa escolheu outro modo, mostre o modo escolhido.

Se a pessoa escolher um número com um modo que vira outra metodologia (a 01 autônoma é a 03; a 02 autônoma é a 04; a 05 econômica é a 06), avise em uma linha e siga com a que vale.

Bolinhas (a conversa não tem cor de texto; use estes sinais):

- 🟢 gasto muito baixo ou baixo
- 🟡 gasto médio
- 🔴 gasto alto ou muito alto, ou a metodologia usa uma IA com 80% de cota ou mais (diga qual); quando o `risco` diz "não cabe na cota agora", escreva isso na linha dela
- ⚪ não dá para usar agora: falta instalar uma IA (diga qual). 07 e 08 precisam de Codex e Antigravity; 09 e 10, de Antigravity; 11 e 12, de Antigravity e OpenCode
- ⭐ só na ideal

Regras do cardápio:

- A ideal nunca pode ser ⚪; evite que seja 🔴 se houver outra que resolva. **Recomende só entre as possíveis com as IAs que a pessoa tem** (`risco --todas` dá "Ideal com as IAs que você tem"). Só com o Claude, diga em uma linha: "Aqui só tem o Claude, que sou eu. Vou trabalhar com a minha própria equipe (agentes e subagentes), com autonomia e economia.", recomende entre as que usam só o Claude (projeto médio ou maior: a equipe do Claude com subagentes, no autônomo e econômico) e explique a sequência do que vai acontecer. As de várias IAs aparecem como indisponíveis, com uma linha: dá para liberar instalando a IA que falta (opcional, com a configuração guiada).
- "IAs instaladas" lista só o que o `conectar` achou. "Cota disponível agora" é o que **sobra** do plano de cada IA (100% menos a janela mais cheia), lido na hora; "Renova" é a data e hora de cada janela. O gasto do projeto é a faixa do "Gasto estimado".
- A ideal leva o risco em conta: use a "Ideal pelo risco" do `risco --todas`. Com pouca cota no Claude, ela passa para uma metodologia que divide o trabalho com as outras IAs instaladas; o Claude/Opus continua sempre liderando.
- A linha do risco aparece **sempre**: "🟢 Risco de pausa: baixo" ou o aviso do médio/alto.
- "IAs que vão trabalhar" na ideal: 01 a 04 = Claude (sozinho); 05 e 06 = Claude (líder) com a equipe de agentes do Claude; 07 e 08 = Claude (líder), Codex e Antigravity; 09 e 10 = Claude (líder) e Antigravity; 11 e 12 = Claude (líder), Antigravity e OpenCode.
- **Nunca mostre siglas de modo (AE, A, GE, G) na tela**: escreva sempre o nome completo (autônomo e econômico, autônomo, guiado e econômico, guiado). As siglas confundem quem está começando; aceite-as se a pessoa usar, e use-as só nos comandos do kit (`--categoria AE`).
- Entenda a resposta do jeito que vier: "ok", "pode", "08", "a oito", "08 guiado", "quero a 5 com aprovação". Só o número = essa metodologia no modo entre colchetes.
- O modo indicado é o que aparece entre colchetes (o autônomo e econômico, salvo 01/02 guiado e 05 autônomo). O bloco "Os modos, explicados" aparece sempre inteiro, com as cinco linhas. Só indique outro se a pessoa pediu para aprovar o plano ou disse que não quer economizar; nesse caso, mostre entre colchetes o modo escolhido.
- Se a conexão das multi-IA ainda não foi provada nesta pasta, diga isso em uma linha depois da lista.
- Se a pessoa já escreveu a metodologia e o modo no pedido, pule o cardápio: confirme em uma linha e comece. Se escreveu só um dos dois, mostre só a parte que falta.
- "ok" (ou "sim", "pode") = a ideal com o modo indicado. Depois da resposta, veja o risco da escolhida (`bspa.py risco --pasta . --metodo NN --peso P`):
  - **Divisão do trabalho pela cota** (metodologias com várias IAs): o mesmo `risco --metodo NN` dá a linha "Divisão do trabalho pela cota: Claude 45% · Codex 40% · Antigravity 15% (...)", calculada pelo script (custo zero) pela cota livre de cada IA e pelo gasto estimado, e a grava em `.bspa/fatias.json`. **Informe essa linha à pessoa antes de começar**, junto do risco, com o motivo de quem ficou com menos. Uma IA só: não há linha, nada muda. A divisão é gravada uma vez, no começo (o `risco` de novo não troca a base; para refazer: `--refazer-divisao`).
  - **Claude é o pilar (5.7.2):** quem roda o plugin tem cota no Claude. Se a linha disser "Claude sem leitura (considerado disponível)", diga isso à pessoa com honestidade e siga: não piore a metodologia nem o risco por isso. Leitura real do Claude vale normalmente, e a pausa de 85/90% só age com leitura real. O medidor (5.7.6) vem **sempre ligado**: o `preparar` liga por padrão e, se ele cair ou parar, o kit religa sozinho, em silêncio (nunca troca a statusline de outro programa; grava por conta, e na outra instância liga quando o kit rodar nela).
  - **As outras IAs (5.7.2):** cota desconhecida ou "leitura velha (há X)" do Codex, Antigravity ou OpenCode nunca vale como livre. A que estiver zerada ou sem login aparece com "⛔ fica FORA da divisão (0% do trabalho)": avise a pessoa claramente, divida entre o Claude e as outras, e se a metodologia dependia dela ofereça a mais próxima sem ela (o `risco` já sugere).
  - **Risco baixo:** nenhuma pergunta sobre cota; siga para a apresentação (abaixo).
  - **Risco médio ou alto:** pergunte, e espere a resposta (vale também no modo autônomo, porque é antes de começar): "Seu projeto pode pausar por limite de cota do <IA>. Se pausar, tudo fica salvo e ele continua sozinho quando a cota renovar (<data e hora>). Quer continuar assim mesmo? Responda sim ou não."
    - **sim:** siga para a apresentação (abaixo). Se o projeto pausar depois, o kit liga sozinho o vigia de volta e ele continua na renovação.
    - **não:** não comece. Grave o plano (`bspa.py lider atualizar --pasta . --plano "..."`) e rode `bspa.py risco --pasta . --adiar --ia <ia>`: o projeto fica pronto e começa sozinho quando a cota renovar. Diga a data e a hora.

### Apresentação do projeto em PDF (antes de começar, custo zero)

Depois que a pessoa responder tudo (a escolha da metodologia e, se houve risco, o sim ou não), faça a apresentação. **Seja breve: é a única parte que gasta tokens.**

1. Escreva `.bspa/apresentacao.json` só com o curto (do que você já entendeu na conversa; não pergunte nada novo):
   `{"nome": "...", "tipo": "dashboard", "resumo": "1 ou 2 frases", "para_quem": "1 frase", "partes": [{"titulo": "...", "texto": "1 frase curta"}], "indicadores": [{"rotulo": "...", "valor": "47", "detalhe": "de 50"}], "itens": "Bots", "exemplos": ["nomes que aparecem nas telas de exemplo"], "fluxo": ["Passo 1", "Passo 2", "Passo 3"], "chaves": ["chave ou conta que a pessoa fornece no fim"]}`
   Limites: até 6 partes, 4 indicadores, 12 exemplos, 5 passos no fluxo, 5 chaves. `tipo` é a chave do cardápio (site, loja, dashboard, crm, bot, api, android...): ela escolhe o modelo de tela (painel, site, loja, sistema com lista e formulário, app de celular, bot, API sem tela). O resto o **kit preenche sozinho**: tipo, peso, metodologia e modo, equipes e papéis, etapas, gasto estimado por IA, cota disponível e risco de pausa.
2. `python bspa.py apresentar --pasta . --metodo NN --peso P` gera `.bspa/apresentacao.pdf` (5 páginas, A4 paisagem) no navegador que já existe na máquina (Edge ou Chrome), invisível, sem IA e sem cota. Sem navegador: o kit avisa em uma linha; pule este passo e comece.
3. Explique de forma profissional, por exemplo: "Antes de começar, preparei uma apresentação do seu projeto em PDF, gerada sem custo de cota. Ela mostra o que será construído, exemplos das telas e como o trabalho será feito. Quer que eu abra para você conferir? Se algo não estiver como você imagina, me diga o que mudar e eu ajusto antes de começar."
4. Abra o PDF **só se a pessoa pedir** (`apresentar ... --abrir`). Mudanças: ajuste a ficha e rode `apresentar` de novo (o PDF não custa nada). Aprovou (ou não quis ver): comece, e daí em diante segue como combinado (autônomo sem perguntas; guiado com a aprovação do plano). Com o "não" ao risco, o projeto começa sozinho na renovação.

É só indicação: qualquer metodologia serve para qualquer projeto. A pessoa escolhe.

### Estimativa de gasto (diga sempre que é estimativa)

Gasto do plano do Claude, por peso do projeto. Use as palavras, não invente porcentagem. Diga junto, com estas palavras ou parecidas: **"o valor não é exato, é uma margem aproximada; no fim eu digo quanto gastou de verdade"**.

| Metodologias | leve | médio | pesado | super pesado |
|---|---|---|---|---|
| 01 a 04 (1 agente) | muito baixo | baixo | médio | alto |
| 05 e 06 (equipe do Claude) | baixo | médio | alto | muito alto |
| 07, 09 e 11 (multi-IA direta) | muito baixo | baixo | médio | alto |
| 08, 10 e 12 (multi-IA com ajudantes) | baixo | baixo | médio | alto |

- Nas multi-IA, parte do trabalho sai do plano do Codex e do Antigravity, e o OpenCode com o modelo grátis não custa nada: por isso o Claude gasta menos nelas.
- Modos econômicos (AE, GE) gastam menos que A e G: menos agentes ao mesmo tempo, resumos curtos e scripts locais no trabalho braçal.
- Única medição real até agora: um site leve na 08 em AE gastou cerca de 3% da janela de 5 horas do Claude e 2% do Codex. As faixas do `risco` partem dela (por isso são faixas): cite-a quando ajudar.
- O `risco` do começo guarda a foto das cotas. No fim, rode `bspa.py entrega --pasta .`: ele dá o gasto real de cada IA (a mesma janela do começo ao fim) e "Pausas: N (motivo, duração), retomada automática". Ponha as duas linhas na entrega.
- Compare sempre a **mesma barra** de cada IA no começo e no fim (5 horas com 5 horas, semana com semana). O `cotas` destaca a barra mais cheia, e ela pode trocar no meio do trabalho; os dois números ficam entre parênteses, use esses. Se a barra de 5 horas zerou no meio, diga isso em vez de fazer a conta.

## 4. Execução

1. Carregue a instrução escolhida: `bspa.py metodo NN --categoria CAT --projeto TIPO`. **Ela é a metodologia: siga-a à risca**, inclusive o CHECKPOINT e a revisão final. A spec ganha a seção "Decisões" (o que foi decidido e por quê, premissas, o que ficou de fora); nada de PRD ou Techspec separados. **Testes primeiro (5.8), em silêncio e sem pergunta nova** (no guiado, o plano que a pessoa aprova já mostra o teste de pronto de cada tarefa e os passos ligados pelo tipo). Agente único (01 a 06): `bspa.py tipo --pasta . --pedido "pedido"` e, antes do código, `bspa.py pronto criar --pasta . --tarefa-id geral --comando "teste" --descricao "critério"` (05 e 06: um por tarefa delegada, com `--tarefa-id N`, e `pronto rodar --tarefa-id N` ao receber cada parte).
2. Multi-IA (07 a 12):
   - `bspa.py contrato criar --metodo NN --categoria CAT --pasta . --pedido "pedido"` (o `--pedido` faz a primeira leitura do tipo do projeto) e ajuste as áreas de cada equipe **seguindo as porcentagens da divisão pela cota**: quem tem a fatia maior fica com as partes grandes; quem tem pouca cota, com as partes menores e rápidas (revisão, testes, telas simples). A especialidade de cada IA continua valendo sempre que couber;
   - **testes primeiro (5.8):** depois do contrato e antes de soltar as equipes, grave o teste de pronto de cada tarefa: `bspa.py pronto criar --pasta . --tarefa-id N --equipe NOME --comando "teste" --arquivo ARQ --descricao "critério"` (`--arquivo` é o arquivo de teste; sem ele, o kit deduz do comando, protege os arquivos de teste que já existem e avisa quando não protegeu nenhum). O kit confere antes de rodar que o comando roda neste computador (programa, módulo do `python -m`, `npx` já instalado, script do npm de verdade; ex. `python -m unittest`), senão recusa; o comando roda sempre pelo shell do sistema (cmd no Windows, sh nos outros), que acha o programa (inclusive `.venv\Scripts\python`); no Windows o `criar` recusa, com a dica, `VAR=valor comando` (use `set VAR=valor&& comando`), aspas simples (use duplas), `;` (use `&&`) e `/` no caminho do programa sem aspas (use `\`); recusa também quebra de linha (use `&&`), `start`, `.bat` sem `.\`, `%VAR%` que não existe, subcomando que instala ou baixa (`npm install`, `npm exec`, `pnpm dlx`…: instale antes) e id com mais de 60 letras; recusa `--workspace`/`--filter` (use `cd PASTA && npm test`); `npm test -- …` vale; o script do `npm test` e o arquivo de `--config` ficam guardados com o teste, e o format/lint do kit não mexe neles (mudou na área da equipe da tarefa, falha e volta para ela; mudou na rodada de uma equipe, fora da área dela, o kit volta o original no fim da rodada, registra `pronto_fixo_voltou` e roda o teste com ele; mudou sem rodada no meio, ou o programa do teste não existe mais aqui, a tarefa fica "aguardando o líder": não conta como feita, não volta para a equipe e o `garantir` sai 1; veja o antes e o depois e rode `pronto atualizar` se foi você, ou volte o arquivo / instale o programa); falha do teste é sempre falha; programa de dentro do projeto que sumiu volta para a equipe. A tarefa só conta como feita com o resultado do teste de pronto. Ele nasce falhando e só você muda (só com `pronto atualizar`; teste ou `.json` editado à mão é desfeito, com a edição guardada ao lado). Arquivo que muda fora da área enquanto o kit roda um teste vira dúvida para você conferir no `tarefas`/`garantir` (relatório novo é do kit). No fim de cada equipe o kit confere o teste, formata (só a área dela, nunca os testes de pronto), roda o lint na área dela e o teste de pronto; falhou, devolve sozinho à própria equipe: relance-a na mesma tarefa;
   - antes de um projeto grande, `bspa.py conectar --provar --subagentes` (gasta um pouco de cota; no guiado, pergunte antes);
   - antes de abrir as equipes, grave o plano: `bspa.py lider atualizar --pasta . --plano "passo 1; passo 2; ..."`;
   - `bspa.py lider atualizar --pasta . --nota "..." --proximo "..."` sempre que decidir algo;
   - cada equipe trabalha com `bspa.py equipe` numa janela própria, só na sua área.
3. Durante o trabalho:
   - rode `bspa.py cotas --pasta .` entre as etapas. Ele também confere a divisão: se uma IA gasta mais rápido que o previsto e não chega ao fim da parte dela, os itens que ela **ainda não começou** vão para as outras pela cota livre (por arquivo, como o `dividir`; ela termina o que já começou). No autônomo ele aplica em silêncio (fica no registro e na linha "REBALANCEADO" da checagem): mande a tarefa de `.bspa/tarefas/rebalanceio-*.md` para quem recebeu. No guiado ele só propõe: mostre à pessoa e, com o ok, `bspa.py rebalancear --pasta . --aplicar`. No máximo uma vez por IA a cada checagem, e só de novo se a cota dela subir mais 10 pontos;
   - equipe em 90% ou mais (zerada) ou sem login: ela **fica FORA da divisão (0% do trabalho)**. Siga com as outras, sem avisar a pessoa (fica no registro). A parte dela passa em **cascata, coordenada por você (5.7.5)**: `bspa.py substituir --pasta . --equipe NOME`. O kit escolhe UMA IA, a com mais cota livre efetiva entre as outras da metodologia (inclusive a básica: a trava de nível só se abre quando a cota acaba de verdade, e isso fica no registro). Ele monta o **pacote de passagem** (`.bspa/passagens/`: o que foi feito, com arquivos e commits; o que falta, item por item; decisões; área nova; próximos passos; a cadeia A→B→C) e atualiza o contrato. Mande a tarefa `.bspa/tarefas/divisao-vN-<ia>.md`, que já traz o pacote, para essa IA: ela só começa depois de recebê-lo. Se ela também zerar, rode de novo: o dela e o herdado vão para a próxima com cota, até a última; o Claude só recebe se nenhuma outra tiver cota. Item difícil numa IA básica ganha revisão sua no final (está no plano). No autônomo o kit aplica em silêncio (passagem, trava, pacote e revisão ficam só no registro); no guiado mostra a proposta e espera o ok. Nunca pause o projeto por isso;
   - a sua própria cota em 85%: fica no registro (sem aviso à pessoa); em 90%: `bspa.py lider cota --pasta . --volta HH:MM`, salve tudo em `lider.md` e pause; `bspa.py aguardar-cota --pasta .` retoma.
   - erro grave ou erro comum que afeta o projeto ou se repete: `bspa.py fable alertar --pasta . --erro CÓDIGO --motivo "..."` (erro comum sem `--afeta`: o Fable só fica em alerta); o `fable checar` roda sozinho no fim de cada equipe e em cada `devolver`. O kit abre o Fable sem perguntar e só mostra a linha "⚙ Fable entrou — corrigindo o projeto.". Enquanto ele coordena, não lance tarefas (`bspa.py fable esperar --pasta .`); quando ele devolver, rode `bspa.py fable lida --pasta .` e siga a orientação.
   - pausa por cota (líder ou qualquer equipe: Claude, Codex, Antigravity, OpenCode): o kit salva tudo, registra ("PROJETO PAUSADO..." ou "EQUIPE ... PAUSADA", em `.bspa/avisos.jsonl`, sem aviso à pessoa) e liga sozinho o vigia de volta, sem gastar cota; na renovação, o autônomo continua sozinho e em silêncio e o guiado pergunta se pode continuar, como no desenho.
4. Fim: teste integrado; `bspa.py garantir --pasta .` (só confere, nunca altera arquivo: lint geral, testes de pronto e os passos do tipo; trate o que ele devolver, relance a equipe e rode de novo até sair 0; erro do kit num passo também sai 1 e não segue para a entrega; repetido sem rodada nova da equipe, não devolve de novo; a carga só mede com `carga.url` ou `carga.comando` no contrato); **revisão final do Opus** sobre o trabalho de todas as equipes, com `.bspa/garantir/relatorio.md` (e `owasp.md`, quando houver) em mãos, conferindo cada requisito pelo teste de pronto; `bspa.py entrega --pasta .` (fecha changelog, docs e CI, cria um README.md mínimo se não houver, mostra o último `garantir` completo e dá o gasto real e as pausas; se ele apontar `.bspa/docs-pendentes.md`, passe esse texto a uma equipe já aberta ou a um modelo barato) e, no autônomo, a lista das chaves de API que faltam. App no ar com o passo operar ligado: `bspa.py operar --pasta .` quando a pessoa pedir ou no agendamento (não é vigia 24 h).

## Regras

- **Tudo em segundo plano.** Ferramentas, scripts, testes e servidores que você ou as equipes rodarem não abrem janela nem aparecem na barra de tarefas (Windows, Mac ou Linux). As únicas janelas que abrem são as das equipes (`bspa.py equipe`), que ficam abertas mostrando o trabalho. Servidor de teste: rode escondido e encerre no fim. Escreva essa regra na tarefa de cada equipe.
- Nunca invente resultado de teste: mostre o que o comando ou o teste mostrou.
- Nunca mostre chave de API nem senha; elas ficam em `.env`, fora do git.
- Mudança no meio da obra volta para o líder: `bspa.py contrato mudar --nota "..." --afeta EQUIPES --pasta .` sobe a versão e avisa quem é afetado (`--afeta` é obrigatório; `--afeta nenhuma` se não atinge ninguém).
- Arquivos gerais que todas as equipes usam (`package.json`, CSS global, configuração, rotas principais) ficam na área do líder no contrato. Antes de soltar as equipes, rode `bspa.py contrato compartilhados --pasta .`: o que uma equipe usa da outra vai para `contratos/` com `--mover --afeta EQUIPES`, sem edição (num repositório git limpo, ele já faz o commit só da mudança de pasta).
- Revisão final reprovou o trabalho de uma equipe: `bspa.py devolver --equipe NOME --tarefa-id N --falhou "o que falhou" --teste "comando" --pasta .` e reabra a equipe na mesma tarefa; ela recebe só o motivo. O `devolver` passa pela triagem (5.8): bug pontual volta à equipe; mudança de produto clara vira `contrato mudar` com você (e `pronto atualizar`, se o critério mudou); abaixo do limite segue como bug e diz por quê (se for mudança, `--tipo mudanca`). `--tipo bug|mudanca` é a sua decisão e vale sempre.
- Passo 5.8 sem a ferramenta (ruff, eslint, pip-audit, gh...): fica pulado com o motivo e o trabalho segue; nunca instale só por isso.
- Crédito: "BSPA, criado por Evandro Tavares (Naoriky)". Licença Pública Livre BSPA 1.0.

---

# BSPA Methodology (English)

The kit lives in this plugin's `kit` folder. Base command: `python "<plugin root>/kit/bspa.py"` (in Claude Code the root is `${CLAUDE_PLUGIN_ROOT}`; on Windows use `py -3` if `python` does not open). Nothing in the kit spends quota except `conectar --provar` and `equipe`. Command names stay in Portuguese; add `--en` for English output.

## 1. First

- **Leader = Claude with Opus.** If the current model is not Opus, say so and ask for `/model opus`. Fable is the reserve, with **full autonomy (5.7.6)**: no entry limit and no permission asked, in any mode. **Serious error** (a test that passed and broke, a file of another area deleted or overwritten, contract violated, a team stalled or in a loop, the same task failing again, or you cannot solve it): `bspa.py fable alertar --pasta . --erro CODE --motivo "..."` and Fable comes in at once, with full intervention. **Common error** (a new test that failed, a returned task, a wrong command, a badly built split, a delay): the same command with the common code puts Fable on alert, following you; if the error affects the project (`--afeta`) or repeats, it comes in right away. `bspa.py fable checar --pasta .` finds in the log the serious errors the kit can see; the kit runs `fable checar` by itself at the end of every team and on every `devolver` (5.7.7) and calls Fable at once. Fable follows the order: assesses the project and the team, finds where it broke and why, recovers, reorganizes the team and hands coordination back to you with guidance. **Silence (5.7.6):** the person gets no notice from the internal orchestra (Fable coming in and out, the cascade handoff, the level lock, the handoff package, Claude's review of a hard item, the meter coming back on, rebalancing, pause and automatic resume): it all stays only in the log (`.bspa/`). The only thing shown is one line in the conversation when Fable comes in and when it hands back ("⚙ Fable came in — fixing the project." / "⚙ Fable handed coordination back to Opus."). `retomar` and the final report show the history if the person opens them. Guided mode (G/GE) still proposes what it already proposed.
- **Project in progress?** If the folder has `.bspa/`, run `bspa.py retomar --pasta .`, read `.bspa/lider.md` and carry on from where it stopped. Do not start another project on top of it.

### First time on this computer: the guided setup

For people who never programmed. It prepares the computer for the **BSPA Methodology as a whole** (never mention methodology numbers in these texts; say in words what is limited).

1. **Python first**, before using `bspa.py`: run `python --version` (on Windows also `py -3 --version`; on Mac and Linux `python3 --version`). Missing or older than 3.9: explain that the methodology kit needs it and offer to install it (Windows `winget install Python.Python.3.12`; Mac `brew install python@3.12`; Linux `sudo apt install python3`; or https://www.python.org/downloads/).
2. **The kit remembers the machine** (`~/.bspa/maquina.json`, outside the project folder, with the date and result of the last check). In every session run `bspa.py preparar --silencioso --en`: from the second time on it checks quietly and fast. Exit code 0 and nothing printed = nothing changed: **say nothing** and go to the request. Code 3 = something changed (AI signed out, tool removed, outdated version, plugin missing for the project type): talk only about that, in a few lines, and fix it with steps 4 and 5. Code 1 = first time: do the full setup below. The full setup with the person happens only the first time or when they ask (e.g. "/bspa:bspa configurar", "set up the computer"). In the full setup, say in one line "I'll quickly check your computer (it takes a few seconds)." and run `bspa.py preparar --en` (with `--tipo TYPE` if you already know the project type). The **script** does the sweep (zero tokens, a few seconds): system and version, architecture, disk space, internet, whether installing is possible, Python, Git, Node, Claude Code, Codex, Antigravity, OpenCode, the sign-ins, the presentation browser and the methodology plugins. Read the result; if something the script does not cover is missing, complete it yourself with a few quick commands (no subagent).
3. Explain before any change: "For the BSPA Methodology to work on your computer, we will need a few adjustments. I'll show you what is ready, what is missing and why. Nothing is installed without your permission." Show the ✅/❌/⚠️ list and the two parts the script gives: **"This I can do for you"** (installs in the terminal) and **"This needs you"** (sign-in, passwords, codes).
4. If there is something to install or sign in to, ask: "Do you want me to walk you through the setup in real time, step by step?" Then, **one item at a time**: say what it is and what it is for, ask for the yes, install it with the official command the script showed (only its commands, adapted to the detected system) and run `bspa.py preparar` again to confirm. Never install without the yes. Plugins go only into the project folder, when it starts.
5. **Sign-in:** you never type passwords or codes. Offer: "Do you want me to open the sign-in page for you?" and, with the yes, `bspa.py preparar --abrir-login claude|codex|antigravity|opencode` (official page). Teach the sign-in command the script showed and what will appear; if the person forgot the password, the same command shows the official recovery path. Then check with `bspa.py preparar`.
6. Invite: "If you get stuck on any step, send a screenshot and I will guide you." (Claude Code accepts pasted images).
7. **Only the script confirms** "Your computer is ready to use the BSPA Methodology ✅". If the person prefers to skip what is missing, go on with what already works: the methodologies that need the missing AI are unavailable in the menu.

## 2. The request (one question only, and only if missing)

- If the person wrote nothing with the command, ask **only**: "What do you want to build? Paste your prompt or describe it in your own words." and wait.
- If they already wrote or pasted a prompt (including the one the Selector generates), **ask nothing**: read it.

From their text, work out on your own, without asking: the project type (the closest of the 40 in `bspa.py sugerir --en`; "outro" covers the rest), what it needs and its **weight**:

| Weight | How to recognize it |
|---|---|
| light | a single part, few files, no integration (simple site, script, document) |
| medium | several parts that fit together, or one integration (API, database, login) |
| heavy | a system with several areas, database, API and dashboard; weeks of one person's work |
| very heavy | many modules, several integrations, long work in stages |

Then run, without asking: `bspa.py conectar` (which AIs are installed), `bspa.py sugerir --projeto TYPE --tamanho pequeno|medio|grande --en` (light = pequeno; medium = medio; heavy and very heavy = grande) and `bspa.py risco --pasta . --metodo NN --peso leve|medio|pesado|super --todas` (NN = the suggested one). `risco` reads each AI's quota **now**, from the same sources the person sees, and spends no quota: it gives the "Quota available now", "Renews", "Estimated spend" and risk lines, and the ideal one by risk. Copy those lines as they come; if a reading failed it says "not read": never make up a number.

## 3. The menu (always in this format)

Show it in a single message, in this order. The ideal one comes **on its own at the top**; the list below has only the other 11, **without repeating the ideal one**.

```
What I understood: <project type> · weight <light|medium|heavy|very heavy>
Installed AIs: Claude · Codex · Antigravity · OpenCode
Quota available now: Claude NN% · Codex NN% · Antigravity NN% · OpenCode free (limited)
Renews: Claude <date time> · Codex <date time> · Antigravity <date time> · OpenCode <...>

⭐ IDEAL METHODOLOGY FOR THIS PROJECT

   <dot> NN · NAME   [<mode>]   Spend <level>
   AIs that will work: <e.g.: Claude (alone) | Claude (leader), Codex and Antigravity>
   <the methodology's fixed text>
   Why: <the reason, in one line, tied to this project>
   Estimated spend: Claude X to Y% · Codex X to Y% · Antigravity X to Y%
   🟢 Pause risk: low
   (or, if medium/high: 🟡/🔴 + "This project may pause because of <AI>'s quota limit. If it pauses, everything is saved and it goes on by itself when the quota renews (<AI>: <date and time>).")

The spend is an estimate: the figure is not exact, it is an approximate range.
At the end I will tell you how much was actually spent.

If you prefer another methodology:

A single agent
<dot> NN · NAME   [<mode>]  <fixed text>. Spend <level>
Claude's team
<dot> NN · NAME   [<mode>]  <fixed text>. Spend <level>
Several AIs together
<dot> NN · NAME   [<mode>]  <fixed text>. Spend <level>
... (the other 11, in number order, inside their block)
Example: 🟢 08 · MULTI-AI+   [Autonomous and economical]  three teams (Claude, Codex and Antigravity), each AI with its own helpers; up to 9 agents, 6 in economy mode. Spend low
(when it does not fit: 🔴 NN · NAME   [<mode>]  <fixed text>. Does not fit the quota now)

The modes, explained:

   Autonomous: runs the project 100%, without asking the project owner any questions. API keys are left for the end.
   Economy: spends as little quota as possible. Local scripts do the repetitive work, with fewer agents at once.
   Autonomous and economical: both together. Does everything on its own, spending the minimum. This is the suggested one.
   Guided: shows the plan and waits for your approval before building.
   Guided and economical: shows the plan, waits for your approval and spends the minimum.

To go with the ideal one, reply: ok
For another methodology, reply with its number (it keeps the mode in brackets).
For another mode (e.g.: guided), also write the mode's name. Example: 12 guided
```

Fixed text for each methodology (use **exactly** these sentences, so everyone sees the same explanation; in the ideal block, use the same sentence):

| Block | No. · Name | Fixed text |
|---|---|---|
| A single agent | 01 · BSPA | shows the plan, you approve, then it builds and tests |
| A single agent | 02 · BSPA+ | lists every project requirement and checks them one by one at the end; you approve the plan |
| A single agent | 03 · BSPA PLUS | plans, builds and tests on its own, without asking |
| A single agent | 04 · BSPA+ PLUS | checks every requirement like 02, but on its own, logging each step |
| Claude's team | 05 · BSPA-OM PLUS | Claude builds a team of specialists (one for the look, another for the data, for example) and they review each other's work |
| Claude's team | 06 · BSPA-OM PLUS+ | the same team as 05, with at most 3 agents, to spend less |
| Several AIs together | 07 · MULTI-AI | Claude leads and hands tasks straight to Codex and Antigravity; up to 3 agents |
| Several AIs together | 08 · MULTI-AI+ | three teams (Claude, Codex and Antigravity), each AI with its own helpers; up to 9 agents, 6 in economy mode |
| Several AIs together | 09 · DUO | Claude leads Antigravity directly; 2 agents |
| Several AIs together | 10 · DUO+ | two teams (Claude and Antigravity), each with its own helpers; up to 6 agents, 4 in economy mode |
| Several AIs together | 11 · MULTI-AI OC | Claude leads Antigravity and OpenCode, which is free; up to 3 agents |
| Several AIs together | 12 · MULTI-AI+ OC | three teams (Claude, Antigravity and OpenCode), each AI with its own helpers; up to 9 agents, 6 in economy mode |

Mode in brackets (the one that applies when the person types only the number): 01 [Guided] · 02 [Guided] · 03 [Autonomous and economical] · 04 [Autonomous and economical] · 05 [Autonomous] · 06 [Autonomous and economical] · 07 to 12 [Autonomous and economical]. It shows on **every** line, the ideal one and the other 11. If the person chose another mode, show the chosen mode.

If the person picks a number with a mode that turns it into another methodology (autonomous 01 is 03; autonomous 02 is 04; economy 05 is 06), say so in one line and go with the one that applies.

Dots (the chat has no text color; use these marks):

- 🟢 very low or low spend
- 🟡 medium spend
- 🔴 high or very high spend, or the methodology uses an AI at 80% quota or more (say which); when `risco` says "does not fit the quota now", write that on its line
- ⚪ cannot be used now: an AI needs to be installed (say which). 07 and 08 need Codex and Antigravity; 09 and 10, Antigravity; 11 and 12, Antigravity and OpenCode
- ⭐ only on the ideal one

Menu rules:

- The ideal one can never be ⚪; avoid 🔴 if another one does the job. **Recommend only among the ones possible with the AIs the person has** (`risco --todas` gives "Ideal with the AIs you have"). With Claude only, say in one line: "Only Claude is here, and that is me. I will work with my own team (agents and subagents), autonomously and economically.", recommend among the Claude-only ones (medium project or bigger: Claude's team with subagents, autonomous and economical) and explain the sequence of what will happen. The multi-AI ones show as unavailable, with one line: they can be unlocked by installing the missing AI (optional, with the guided setup).
- "Installed AIs" lists only what `conectar` found. "Quota available now" is what is **left** of each AI's plan (100% minus the fullest window), read on the spot; "Renews" is the date and time of each window. The project's spend is the "Estimated spend" range.
- The ideal one takes the risk into account: use the "Ideal by risk" from `risco --todas`. With little Claude quota, it moves to a methodology that shares the work with the other installed AIs; Claude/Opus always stays the leader.
- The risk line **always** shows: "🟢 Pause risk: low" or the medium/high warning.
- "AIs that will work" on the ideal one: 01 to 04 = Claude (alone); 05 and 06 = Claude (leader) with Claude's own team of agents; 07 and 08 = Claude (leader), Codex and Antigravity; 09 and 10 = Claude (leader) and Antigravity; 11 and 12 = Claude (leader), Antigravity and OpenCode.
- **Never show mode abbreviations (AE, A, GE, G) on screen**: always write the full name (autonomous and economical, autonomous, guided and economical, guided). Abbreviations confuse newcomers; accept them if the person uses them, and use them only in the kit commands (`--categoria AE`).
- Understand the reply however it comes: "ok", "go", "08", "number eight", "08 guided", "I want 5 with approval". Just the number = that methodology in the mode in brackets.
- The suggested mode is the one in brackets (autonomous and economical, except 01/02 guided and 05 autonomous). The "The modes, explained" block always appears in full, with its five lines. Suggest another only if the person asked to approve the plan or said they do not want to save quota; in that case, show the chosen mode in brackets.
- If the multi-AI connection has not been proven in this folder yet, say so in one line after the list.
- If the person already wrote the methodology and the mode in the request, skip the menu: confirm in one line and start. If they wrote only one of the two, show only the missing part.
- "ok" (or "yes", "go") = the ideal one with the suggested mode. After the reply, check the chosen one's risk (`bspa.py risco --pasta . --metodo NN --peso W`):
  - **Work split by quota** (multi-AI methodologies): the same `risco --metodo NN` gives the line "Work split by quota: Claude 45% · Codex 40% · Antigravity 15% (...)", computed by the script (zero cost) from each AI's free quota and the estimated spend, and saves it in `.bspa/fatias.json`. **Tell the person this line before starting**, together with the risk, with the reason for whoever got less. A single AI: no line, nothing changes. The split is saved once, at the start (running `risco` again does not change the base; to redo it: `--refazer-divisao`).
  - **Claude is the pillar (5.7.2):** whoever runs the plugin has Claude quota. If the line says "Claude no reading (considered available)", tell the person honestly and go on: do not make the methodology or the risk worse because of it. A real Claude reading is used normally, and the 85/90% pause only acts on a real reading. The meter (5.7.6) is **always on**: `preparar` turns it on by default and, if it drops or stops, the kit turns it back on by itself, silently (it never replaces another program's statusline; it saves per account, and in the other instance it comes on when the kit runs there).
  - **The other AIs (5.7.2):** an unknown quota or "old reading (X ago)" of Codex, Antigravity or OpenCode never counts as free. One that is used up or not logged in shows "⛔ stays OUT of the split (0% of the work)": tell the person clearly, split between Claude and the others, and if the methodology depended on it offer the nearest one without it (`risco` already suggests it).
  - **Low risk:** no quota question; go to the presentation (below).
  - **Medium or high risk:** ask, and wait for the answer (also in autonomous mode, because it is before starting): "Your project may pause because of <AI>'s quota limit. If it pauses, everything is saved and it goes on by itself when the quota renews (<date and time>). Do you want to go on anyway? Answer yes or no."
    - **yes:** go to the presentation (below). If the project pauses later, the kit starts the return watcher by itself and it goes on at the renewal.
    - **no:** do not start. Save the plan (`bspa.py lider atualizar --pasta . --plano "..."`) and run `bspa.py risco --pasta . --adiar --ia <ai>`: the project is ready and starts by itself when the quota renews. Say the date and time.

### Project presentation in PDF (before starting, zero cost)

After the person answers everything (the methodology choice and, if there was a risk, the yes or no), make the presentation. **Be brief: it is the only part that spends tokens.**

1. Write `.bspa/apresentacao.json` with only the short part (from what you already understood in the conversation; do not ask anything new):
   `{"nome": "...", "tipo": "dashboard", "resumo": "1 or 2 sentences", "para_quem": "1 sentence", "partes": [{"titulo": "...", "texto": "1 short sentence"}], "indicadores": [{"rotulo": "...", "valor": "47", "detalhe": "of 50"}], "itens": "Bots", "exemplos": ["names that show up in the sample screens"], "fluxo": ["Step 1", "Step 2", "Step 3"], "chaves": ["key or account the person provides at the end"]}`
   Limits: up to 6 parts, 4 indicators, 12 examples, 5 flow steps, 5 keys. `tipo` is the menu key (site, loja, dashboard, crm, bot, api, android...): it picks the screen model (dashboard, site, store, system with list and form, phone app, bot, API with no screen). Everything else the **kit fills in by itself**: type, weight, methodology and mode, teams and roles, steps, estimated spend per AI, available quota and pause risk.
2. `python bspa.py apresentar --pasta . --metodo NN --peso P` makes `.bspa/apresentacao.pdf` (5 pages, landscape A4) in the browser already on the machine (Edge or Chrome), invisible, with no AI and no quota. No browser: the kit says so in one line; skip this step and start.
3. Explain professionally, for example: "Before starting, I prepared a PDF presentation of your project, made at no quota cost. It shows what will be built, sample screens and how the work will be done. Do you want me to open it so you can check? If something is not how you imagine it, tell me what to change and I will adjust it before starting."
4. Open the PDF **only if the person asks** (`apresentar ... --abrir`). Changes: adjust the sheet and run `apresentar` again (the PDF costs nothing). Approved (or the person does not want to see it): start, and from there it goes on as agreed (autonomous with no questions; guided with the plan approval). With the "no" to the risk, the project starts by itself at the renewal.

It is only a suggestion: any methodology works for any project. The person chooses.

### Spend estimate (always say it is an estimate)

Spend from the Claude plan, by project weight. Use the words, do not invent percentages. Say along with it, in these or similar words: **"the figure is not exact, it is an approximate range; at the end I will tell you how much was actually spent"**.

| Methodologies | light | medium | heavy | very heavy |
|---|---|---|---|---|
| 01 to 04 (1 agent) | very low | low | medium | high |
| 05 and 06 (Claude team) | low | medium | high | very high |
| 07, 09 and 11 (direct multi-AI) | very low | low | medium | high |
| 08, 10 and 12 (multi-AI with helpers) | low | low | medium | high |

- In multi-AI, part of the work comes out of the Codex and Antigravity plans, and OpenCode with the free model costs nothing: that is why Claude spends less in them.
- Economy modes (AE, GE) spend less than A and G: fewer agents at once, short summaries and local scripts for the grunt work.
- The only real measurement so far: a light site on 08 in AE used about 3% of Claude's 5-hour window and 2% of Codex's. Quote it when it helps.
- The `risco` run at the start keeps a snapshot of the quotas. At the end, run `bspa.py entrega --pasta .`: it gives each AI's real spend (same window from start to end) and "Pauses: N (reason, duration), resumed automatically". Put both lines in the delivery.
- Always compare the **same bar** of each AI at the start and at the end (5 hours with 5 hours, week with week). `cotas` highlights the fullest bar, and it can switch during the work; both numbers are in parentheses, use those. If the 5-hour bar reset in the middle, say so instead of doing the math.

## 4. Running it

1. Load the chosen instruction: `bspa.py metodo NN --categoria CAT --projeto TYPE --en`. **It is the methodology: follow it exactly**, including the CHECKPOINT and the final review. The spec gets a "Decisions" section (what was decided and why, assumptions, what was left out); no separate PRD or Techspec. **Tests first (5.8), silently and with no new question** (in guided mode, the plan the person approves already shows each task's done test and the steps turned on by the type). Single agent (01 to 06): `bspa.py tipo --pasta . --pedido "request"` and, before the code, `bspa.py pronto criar --pasta . --tarefa-id geral --comando "test" --descricao "criterion"` (05 and 06: one per delegated task, with `--tarefa-id N`, and `pronto rodar --tarefa-id N` as each part comes back).
2. Multi-AI (07 to 12):
   - `bspa.py contrato criar --metodo NN --categoria CAT --pasta . --pedido "request"` (`--pedido` does the first reading of the project type) and adjust each team's area **following the percentages of the split by quota**: whoever has the bigger share gets the big parts; whoever is low on quota gets the smaller, quick parts (review, tests, simple screens). Each AI's specialty still applies whenever it fits;
   - **tests first (5.8):** after the contract and before releasing the teams, save each task's done test: `bspa.py pronto criar --pasta . --tarefa-id N --equipe NAME --comando "test" --arquivo FILE --descricao "criterion"` (`--arquivo` is the test file; without it, the kit works it out from the command, protects the test files that already exist and warns when it protected none). Before running, the kit checks that the command runs on this computer (program, the `python -m` module, `npx` already installed, a real npm script; e.g. `python -m unittest`), or it refuses it; the command always runs through the system shell (cmd on Windows, sh elsewhere), which finds the program (including `.venv\Scripts\python`); on Windows `criar` refuses, with a hint, `VAR=value command` (use `set VAR=value&& command`), single quotes (use double), `;` (use `&&`) and `/` in the program path without quotes (use `\`); it also refuses a line break (use `&&`), `start`, a `.bat` without `.\`, a `%VAR%` that does not exist, a subcommand that installs or downloads (`npm install`, `npm exec`, `pnpm dlx`…: install first) and an id longer than 60 letters; it refuses `--workspace`/`--filter` (use `cd FOLDER && npm test`); `npm test -- …` is fine; the `npm test` script and the `--config` file are saved with the test, and the kit's format/lint never touches them (changed in the task team's area, it fails and goes back to the team; changed in a team's round, outside its area, the kit puts the original back at the end of the round, logs `pronto_fixo_voltou` and runs the test with it; changed with no round in between, or the test program no longer exists here, the task is "waiting for the leader": it does not count as done, does not go back to the team and `garantir` exits 1; see the before and after and run `pronto atualizar` if it was you, or put the file back / install the program); a test failure is always a failure; a program from inside the project that vanished goes back to the team. A task only counts as done with the done test's result. It is born failing and only you change it (only with `pronto atualizar`; a test or `.json` edited by hand is undone, with the edit kept aside). A file that changes outside the area while the kit runs a test becomes a doubt for you to check in `tarefas`/`garantir` (a new report belongs to the kit). At the end of each team the kit checks the test, formats (only its area, never the done tests), runs lint on the team's area and the done test; if it fails, it sends the task back to that same team by itself: relaunch it on the same task;
   - before a large project, `bspa.py conectar --provar --subagentes` (spends a little quota; in guided mode, ask first);
   - before opening the teams, save the plan: `bspa.py lider atualizar --pasta . --plano "step 1; step 2; ..."`;
   - `bspa.py lider atualizar --pasta . --nota "..." --proximo "..."` whenever you decide something;
   - each team works through `bspa.py equipe` in its own window, only in its own area.
3. While working:
   - run `bspa.py cotas --pasta .` between stages. It also checks the split: if an AI spends faster than expected and will not reach the end of its part, the items it **has not started yet** go to the others by free quota (by file, like `dividir`; it finishes what it already started). In autonomous mode it applies silently (it stays in the log and in the check's "REBALANCED" line): send the task in `.bspa/tarefas/rebalanceio-*.md` to whoever received it. In guided mode it only proposes: show the person and, with the ok, `bspa.py rebalancear --pasta . --aplicar`. At most once per AI per check, and again only if its quota goes up 10 more points;
   - a team at 90% or more (used up) or not signed in: it **stays OUT of the split (0% of the work)**. Go on with the others, with no notice to the person (it stays in the log); its part is handed on in a **cascade that you coordinate (5.7.5)**: `bspa.py substituir --pasta . --equipe NAME`. The kit picks ONE AI, the one with the most effective free quota among the methodology's others (the basic one included: the level lock only opens when the quota really runs out, and that is logged). It builds the **handoff package** (`.bspa/passagens/`: what is done, with files and commits; what is left, item by item; decisions; the new area; next steps; the A→B→C chain) and updates the contract. Send the task `.bspa/tarefas/divisao-vN-<ai>.md`, which already carries the package, to that AI: it only starts after receiving it. If it also runs out, run it again: its own work and the inherited work go to the next AI with quota, down to the last one; Claude only gets it if no other has quota. A hard item on a basic AI gets your review at the end (it is in the plan). In autonomous mode the kit applies silently (handoff, lock, package and review stay only in the log); in guided mode it shows the proposal and waits for the ok. Never pause the project for this;
   - your own quota at 85%: it goes to the log (no notice to the person); at 90%: `bspa.py lider cota --pasta . --volta HH:MM`, save everything to `lider.md` and pause; `bspa.py aguardar-cota --pasta .` resumes.
   - a serious error, or a common error that affects the project or repeats: `bspa.py fable alertar --pasta . --erro CODE --motivo "..."` (a common error without `--afeta`: Fable only goes on alert); `fable checar` runs by itself at the end of every team and on every `devolver`. The kit opens Fable without asking and only shows the line "⚙ Fable came in — fixing the project.". While it coordinates, launch no task (`bspa.py fable esperar --pasta .`); when it hands back, run `bspa.py fable lida --pasta .` and follow the guidance.
   - quota pause (the leader or any team: Claude, Codex, Antigravity, OpenCode): the kit saves everything, logs it ("PROJECT PAUSED..." or "TEAM ... PAUSED", in `.bspa/avisos.jsonl`, with no notice to the person) and starts the return watcher by itself, with no quota spent; at the renewal, autonomous mode goes on by itself and silently and guided mode asks whether it may go on, as designed.
4. End: integrated test; `bspa.py garantir --pasta .` (it only checks and never changes a file: general lint, done tests and the type's steps; handle what it sends back, relaunch the team and run it again until it exits 0; a kit error in a step also exits 1 and does not move on to delivery; run again with no new team round, it does not send back again; load only measures with `carga.url` or `carga.comando` in the contract); **final review by Opus** of every team's work, with `.bspa/garantir/relatorio.md` (and `owasp.md`, when there is one) in hand, checking each requirement through the done test; `bspa.py entrega --pasta .` (closes changelog, docs and CI, creates a minimal README.md if there is none, shows the last full `garantir` and gives the real spend and pauses; if it points to `.bspa/docs-pendentes.md`, hand that text to a team already open or to a cheap model) and, in autonomous mode, the list of missing API keys. App online with the operate step on: `bspa.py operar --pasta .` when the person asks or on a schedule (it is not a 24 h watchman).

## Rules

- **Everything in the background.** Tools, scripts, tests and servers that you or the teams run open no window and do not show on the taskbar (Windows, Mac or Linux). The only windows that open are the team windows (`bspa.py equipe`), which stay open showing the work. Test server: run it hidden and stop it at the end. Write this rule into each team's task.
- Never invent a test result: show what the command or test showed.
- Never show an API key or password; they stay in `.env`, out of git.
- A change mid-project goes back to the leader: `bspa.py contrato mudar --nota "..." --afeta TEAMS --pasta .` raises the version and tells the affected teams (`--afeta` is required; `--afeta nenhuma` if no team is affected).
- General files every team uses (`package.json`, global CSS, config, main routes) go in the leader's area in the contract. Before releasing the teams, run `bspa.py contrato compartilhados --pasta .`: what one team uses from another moves to `contratos/` with `--mover --afeta TEAMS`, unedited (in a clean git repo, it also commits the move alone).
- The final review failed a team's work: `bspa.py devolver --equipe NAME --tarefa-id N --falhou "what failed" --teste "command" --pasta .` and reopen the team on the same task; it gets only the reason. `devolver` goes through triage (5.8): a one-off bug goes back to the team; a clear product change becomes `contrato mudar` with you (and `pronto atualizar`, if the criterion changed); below the threshold it stays a bug and says why (if it is a change, `--tipo mudanca`). `--tipo bug|mudanca` is your decision and always wins.
- A 5.8 step without its tool (ruff, eslint, pip-audit, gh...): skipped with the reason and the work goes on; never install just for that.
- Credit: "BSPA, created by Evandro Tavares (Naoriky)". BSPA Free Public License 1.0.
