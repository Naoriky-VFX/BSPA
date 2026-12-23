<p align="center">
  <img src="assets/bspa-hero.png" alt="Fluxo da Metodologia BSPA: as cinco fases — Planejar, Construir, Garantir, Monitorar e Operar — e a retroalimentação automática de volta à memória do projeto" width="100%" />
</p>

<h1 align="center">Metodologia BSPA</h1>

<p align="center"><a href="README.md">English</a> · <b>Português</b></p>

> **Jeito mais fácil:** copie o link deste repositório (https://github.com/Naoriky-VFX/BSPA), cole no seu Claude Code e peça: "instale este plugin para mim". Depois abra uma conversa nova e digite `/bspa:bspa`. Na primeira vez, o BSPA confere o seu computador e configura tudo com você.

<p align="center"><a href="https://naoriky-vfx.github.io/BSPA/demo/neonflix/"><img alt="Abrir a demonstração ao vivo" src="https://img.shields.io/badge/%E2%96%B6%20Demonstra%C3%A7%C3%A3o%20ao%20vivo-Neonflix%2C%20feito%20por%203%20IAs-FF2BD6?style=for-the-badge" /></a></p>

<p align="center">
  Uma metodologia para construir software com agentes de IA: do site simples ao sistema grande, com IAs de empresas diferentes trabalhando juntas, cada uma com a sua equipe.
</p>

<p align="center">
  <img alt="versão" src="https://img.shields.io/badge/vers%C3%A3o-5.8-29D7FF?style=flat-square" />
  <img alt="metodologias" src="https://img.shields.io/badge/metodologias-12-5FD3B0?style=flat-square" />
  <img alt="IAs" src="https://img.shields.io/badge/IAs-Claude%20%C2%B7%20Codex%20%C2%B7%20Antigravity%20%C2%B7%20OpenCode-A98BFF?style=flat-square" />
  <img alt="testes reais" src="https://img.shields.io/badge/testes%20reais-aprovados-5FD3B0?style=flat-square" />
  <img alt="Python" src="https://img.shields.io/badge/Python-3.9%2B-3776AB?style=flat-square&logo=python&logoColor=white" />
  <img alt="licença" src="https://img.shields.io/badge/licen%C3%A7a-livre%20e%20gratuita-F2A65A?style=flat-square" />
</p>

<p align="center">
  <b><a href="#o-que-é">O que é</a> · <a href="#testado-de-verdade">Testado de verdade</a> · <a href="https://naoriky-vfx.github.io/BSPA/demo/neonflix/">▶ Demonstração ao vivo</a> · <a href="#as-doze-metodologias">Metodologias</a> · <a href="#tutorial-passo-a-passo">Tutorial</a> · <a href="docs/Metodologia_BSPA.pdf">PDF</a> · <a href="#licença">Licença</a></b>
</p>

---

## O que é

A BSPA organiza o trabalho de agentes de IA em um projeto de software. Ela diz **quem faz o quê, quando o agente para e pergunta, quanto ele pode gastar e como provar que ficou pronto**.

São **doze metodologias**, de um agente sozinho até três IAs diferentes coordenando suas próprias equipes. As multi-IA vêm em três equipes: Claude + Codex + Antigravity, Claude + Antigravity e Claude + Antigravity + OpenCode. Cada uma pode rodar em **quatro categorias**: guiada ou autônoma, normal ou econômica.

Três regras valem em todas:

- **O líder é sempre o Claude Code com Opus.** Ele divide o trabalho, escolhe os plugins e integra o resultado.
- **Nenhuma IA entrega direto para você.** Antes da entrega, o Opus revisa o projeto inteiro, roda o teste completo e corrige o que estiver errado.
- **No modo autônomo, nada trava por falta de chave de API.** O agente faz todo o código, testa com simulação e só no fim entrega a lista das chaves que faltam.

<p align="center">
  <img src="assets/bspa-familia.png" alt="As doze metodologias agrupadas em: um agente, um agente com auditoria, equipe, Multi-IA, Duo e Multi-IA OC, mais as quatro categorias" width="100%" />
</p>

## Quatro IAs trabalhando juntas

A BSPA faz **IAs de empresas diferentes** trabalharem no mesmo projeto, cada uma com a sua equipe de ajudantes (subagentes), sem uma atrapalhar a outra.

<table>
  <tr>
    <th width="25%">Claude Code · Opus</th>
    <th width="25%">Codex</th>
    <th width="25%">Antigravity</th>
    <th width="25%">OpenCode</th>
  </tr>
  <tr>
    <td valign="top"><b>Líder de tudo.</b> Divide o projeto, escolhe os plugins de todas as equipes, coordena a própria equipe e faz a revisão final antes de qualquer entrega.</td>
    <td valign="top"><b>Equipe das 07 e 08.</b> Recebe tarefas fechadas, com uma área de escrita só dela, chama os próprios ajudantes e devolve o trabalho testado.</td>
    <td valign="top"><b>Equipe das 07 a 12.</b> Tarefas fechadas, área própria, ajudantes próprios e testes da sua parte.</td>
    <td valign="top"><b>Equipe das 11 e 12.</b> Roda o DeepSeek V4.1 Flash grátis, como coordenador e como ajudante, sem custo.</td>
  </tr>
</table>

Cada IA trabalha numa janela própria, que mostra em tempo real o que ela faz, os ajudantes que chamou e o código mudando (linhas novas em verde, retiradas em vermelho). Antes de um projeto grande, `bspa.py conectar --provar --subagentes` confirma que todas as IAs estão prontas e sabem chamar ajudante. Veja [como as multi-IA funcionam](#como-as-multi-ia-funcionam).

## Testado de verdade

A BSPA foi testada com as IAs reais, em projetos reais, e **passou em todos os testes**. Abaixo, o passo a passo com os prints de cada etapa.

| Teste | Metodologia | IAs | Resultado |
|---|---|---|---|
| Neonflix Vitrine v1 | 08 · Autônomo Econômico | Claude + Codex + Antigravity | ✅ site completo entregue pelas três equipes |
| Prontidão com ajudantes | 08 | Claude + Codex + Antigravity | ✅ as três chamaram ajudante e receberam a resposta |
| Prontidão com ajudantes | 12 | Claude + Antigravity + OpenCode | ✅ as três chamaram ajudante e receberam a resposta |
| Neonflix Vitrine v2 | 12 · Autônomo Econômico | Claude + Antigravity + OpenCode | ✅ cada equipe com 1 ajudante, tudo encaixado de primeira, 0 erros |
| Neonflix v3: dados reais e cota acabando no meio | 08 · Autônomo Econômico | Claude + Codex + Antigravity | ✅ o Antigravity assumiu só o que faltava do Codex, nada se perdeu |
| Neonflix v3.1: correções pedidas pelo dono | 08 · Autônomo Econômico | Claude + Codex + Antigravity | ✅ as 4 correções feitas pelas equipes em ~8 min |

📄 **[Relatório completo dos testes](docs/RELATORIO-TESTES.md)**: registro de cada teste, antes e depois, as três versões do Neonflix e a comparação com o que já existe.

### Começo · Você escreve o pedido e o plugin sugere a metodologia

Você digita `/bspa:bspa` e escreve o que quer criar, com as suas palavras. O líder (Claude Code com Opus) lê o pedido, confere a cota de cada IA e responde com a **metodologia ideal** para aquele projeto, o porquê e a estimativa de gasto. Abaixo vêm as outras onze metodologias, cada uma com a sua bolinha de gasto (🟢 baixo, 🟡 médio, 🔴 alto) e uma frase explicando o que faz, e a explicação de cada modo. Para seguir, basta responder `ok` ou o número de outra metodologia.

A tela abaixo é a resposta real do plugin ao pedido "uma dashboard de bot de IA".

<p align="center"><img src="docs/testes/17-plugin-metodologias.png" alt="VS Code com o Claude Code em Opus mostrando a metodologia ideal para o projeto, as outras onze em três blocos e os modos explicados" width="100%" /></p>

### Passo 1 · Prontidão: cada IA chama o seu ajudante

O comando `conectar --provar --subagentes` abre uma janela para cada IA. Cada uma chama 1 ajudante com a sua própria ferramenta (Codex `spawn_agent`, Antigravity `invoke_subagent`, OpenCode `subagent`, Claude `Agent`), espera a resposta e devolve **BSPA-SUB-OK**. Codex em 0,2 min, Antigravity em 0,4 min.

<p align="center"><img src="docs/testes/1-prontidao-codex-antigravity.png" alt="Janelas do Codex e do Antigravity: cada uma chamou o ajudante e terminou com BSPA-SUB-OK e código 0" width="100%" /></p>

O mesmo teste na 12, com o OpenCode rodando o DeepSeek V4.1 Flash grátis: ele chama o ajudante, recebe a resposta e termina em 0,1 min.

<p align="center"><img src="docs/testes/2-prontidao-opencode-antigravity.png" alt="Janelas do OpenCode e do Antigravity: as duas chamaram ajudante e responderam BSPA-SUB-OK" width="100%" /></p>

### Passo 2 · O líder divide o trabalho

O Claude escreve um **contrato** ([CONTRATO.md](demo/neonflix/CONTRATO.md)) dizendo quais arquivos são de cada equipe, e manda uma tarefa fechada para cada uma ([tarefas](demo/neonflix/tarefas)). Cada janela mostra a tarefa recebida e o modelo em uso.

O líder é o Claude Code com Opus, dentro do VS Code. Esta tela é do teste feito pelo plugin (um site de receitas, metodologia 08): as tarefas 1 e 2 já estão reservadas pelo Codex e pelo Antigravity e, enquanto as equipes trabalham, o líder escreve o teste do site e o README.

<p align="center"><img src="docs/testes/16-claude-lider-equipes.png" alt="VS Code com o Claude Code em Opus: tarefa 1 reservada pelo Codex, tarefa 2 pelo Antigravity, e o líder escrevendo o teste e o README enquanto acompanha as equipes" width="100%" /></p>

<p align="center"><img src="docs/testes/3-equipes-recebem-a-tarefa.png" alt="Janelas das equipes OpenCode e Antigravity recebendo a tarefa da metodologia 12, categoria Autônoma Econômica" width="100%" /></p>

**Desde a 5.8:** o `contrato criar --pedido` também lê o tipo do projeto e, antes de soltar as equipes, o líder grava o teste de pronto de cada tarefa (`pronto criar`). A equipe recebe o teste no começo da tarefa e não pode mexer nele.

### Passo 3 · As equipes trabalham ao mesmo tempo, com ajudantes

Cada coordenador manda o seu ajudante fazer uma parte. Aqui o OpenCode chama o ajudante para melhorar os dados das obras enquanto ele mesmo cuida do catálogo. O código aparece na janela conforme é escrito.

<p align="center"><img src="docs/testes/4-opencode-chama-ajudante.png" alt="Janela do OpenCode mostrando o código novo em verde e a linha Chamou ajudante: Melhorar dados.js do Neonflix" width="60%" /></p>

<p align="center"><img src="docs/testes/5-equipes-escrevendo-codigo.png" alt="OpenCode e Antigravity escrevendo código em paralelo, cada um nos seus próprios arquivos" width="100%" /></p>

**Desde a 5.8:** no fim de cada equipe, o kit confere o teste, formata, roda o lint só na área dela e roda o teste de pronto. Se falhar, a tarefa volta para a própria equipe.

### Passo 4 · Entrega e revisão

Cada equipe testa a sua parte, escreve o que fez em [ENTREGAS.md](demo/neonflix/ENTREGAS.md) e encerra com **código 0** e **"Ajudantes chamados: 1"**. Depois, o Claude junta tudo e testa a página inteira: 40 cards com capa desenhada, Top 10, busca, Minha Lista e janela da obra, **0 erros** no computador e no celular.

<p align="center"><img src="docs/testes/6-equipes-entregam.png" alt="OpenCode e Antigravity encerram com código 0 e Ajudantes chamados: 1" width="100%" /></p>

**Desde a 5.8:** antes da revisão final, o `garantir` roda o portão por script (lint, testes de pronto e os passos ligados pelo tipo). Depois da revisão, a `entrega` fecha com changelog, docs e CI (se ligado).

### Economia

O modo econômico usa scripts locais para o trabalho braçal (ler, testar, conferir), e a IA fica com o que exige raciocínio. No teste do Neonflix v1, com três IAs trabalhando, o Claude usou cerca de **3% da janela de 5 horas** e o Codex cerca de **2%**. Na 12, o OpenCode trabalhou com o DeepSeek grátis: **custo zero**.

<p align="center"><img src="docs/testes/7-gasto-medido.pt.png" alt="Ilustração com os números medidos: Claude 3% e Codex 2% da janela de 5 horas; Antigravity não medido; OpenCode com modelo grátis, custo zero" width="70%" /></p>

## Contrato, trava e recuperação de emergência

Ideias que vieram da comunidade (comentários no dev.to) e de uma queda de energia no meio dos testes. Tudo fica na pasta `.bspa/` do projeto e foi testado com as IAs reais ([relatório](docs/RELATORIO-TESTES.md)).

- **Contrato em arquivo.** `contrato criar --metodo 08 --categoria AE` grava de quem é cada pasta e arquivo. Tipos e esquemas usados por mais de uma equipe ficam em `contratos/`, que só o líder muda. `contrato mudar` sobe a versão e avisa quem é afetado.
- **Trava de escrita.** Se uma equipe edita um arquivo fora da sua área, o kit desfaz na hora e grava "barrado" no registro.
- **Registro.** `.bspa/registro.jsonl` só recebe linhas novas: quem reservou, sinal de vida, barrado, feita, liberada e o motivo.
- **Teste de pronto protegido (5.8).** Só o líder cria ou muda um teste de pronto (`pronto atualizar --nota`). Se uma equipe mexe no arquivo do teste, a trava desfaz. Se a mudança passou sem a trava ver, o kit restaura o teste e registra `pronto_violado`, que o `fable checar` lê como contrato violado; com duas equipes rodando, ele restaura e registra o erro grave sem afirmar qual das duas foi. A definição (`.bspa/testes-pronto/<id>.json`) também é protegida. Teste só muda com `pronto atualizar`: edição à mão é desfeita (o kit guarda a edição ao lado e volta o original, sem acusar ninguém quando não havia equipe rodando). O `pronto criar` e o `pronto atualizar` conferem antes de rodar que o comando roda neste computador (programa, módulo do `python -m`, `npx` já instalado, script do npm de verdade) e recusam o que não roda (use um que roda aqui, como `python -m unittest`). O kit nunca decide pela mensagem de saída: falha do teste é sempre falha. Programa de dentro do projeto que sumiu volta para a equipe. Sem `--arquivo` (o arquivo de teste), o kit deduz do comando e protege os arquivos de teste que já existem (pelo nome ou pela pasta de teste) e avisa quando não protegeu nenhum. O comando roda sempre pelo shell do sistema (cmd no Windows, sh nos outros), que acha o programa como de costume (inclusive `.venv\Scripts\python` e `node_modules\.bin\jest`). No Windows o `criar` recusa, com a dica: `VAR=valor comando` (use `set VAR=valor&& comando`), aspas simples (use aspas duplas), `;` (use `&&`) e programa com `/` no caminho sem aspas (use `\`). Recusa também, com dica: quebra de linha no comando (use `&&` ou repita `--comando`); comando com mais de 8.000 caracteres; `%VAR%` que não existe; `.bat`/`.cmd` sem `.\` quando o cmd não procura na pasta atual (use `.\run.bat`; em `call X`, confere o X); `start`; subcomandos que instalam ou baixam (`install`, `i`, `ci`, `add`, `exec`, `x`, `dlx`, `init`, `create` no npm, yarn e pnpm: instale antes, o teste só roda); id de tarefa que o kit teria de trocar ou com mais de 60 letras. A dica de Python usa o nome do Python que roda o kit. Também recusa `--workspace`/`--filter` (use `cd PASTA && npm test`); `npm test -- …` vale (o que vem depois do `--` é do script). Programa da pasta WindowsApps (Python da Loja) só é recusado se o `--version` dele não funcionar. A recusa diz "o comando do teste não roda neste computador (…)" ou, quando o programa falta de verdade, "o programa do teste não existe neste computador (…)". O script do `npm test` e o arquivo de `--config` ficam guardados com o teste (do config, o kit guarda uma cópia), e o format e o lint do kit não mexem nesses arquivos. Se mudarem na área da equipe da tarefa, o teste falha e volta para ela. Se mudarem durante a rodada de uma equipe, fora da área dela, o kit volta o original no fim da rodada (o `package.json` ilegível ou apagado volta inteiro, como estava no começo da rodada), registra `pronto_fixo_voltou` sem chamar o Fable e roda o teste com o original: só devolve se o código falhar. A tarefa fica "aguardando o líder" em dois casos: o script ou o config mudou sem rodada no meio (o líder vê o antes e o depois; se foi ele, roda `pronto atualizar`, que mostra o que mudou, inclusive as linhas do config; se não, volta o arquivo) ou o programa do teste não existe mais neste computador (instale ou troque o comando com `pronto atualizar`). Nos dois casos a tarefa não conta como feita, não volta para a equipe, não chama o Fable, e o `garantir` sai 1. A tarefa só conta como feita com o resultado do teste de pronto. Arquivos que mudam fora da área enquanto o kit roda um teste: relatório novo é do kit; o resto vira dúvida para o líder conferir (aparece no `tarefas` e no `garantir`), sem desfazer e sem Fable.
- **Devolução com triagem (5.8).** O `devolver` passa pela triagem antes de gravar. Bug volta para a equipe; só vai para o líder o que a triagem vê com segurança como mudança de produto; abaixo do limite, segue como bug e diz por quê (se for mudança, `devolver --tipo mudanca`). `--tipo bug` ou `--tipo mudanca` é a decisão do líder e vale sempre.
- **Recuperação.** `retomar` diz por que o trabalho parou (energia, internet, cota ou queda) e o que cada equipe já fez, deixou pela metade ou nem começou. O que está gravado em arquivo não se perde.
- **Cota de todas as IAs.** `cotas` lê a cota do Claude, do Codex e do Antigravity sem gastar nada (o OpenCode grátis é estimado pelo uso de hoje). Alerta em 80%; com 90% ou mais, a IA fica fora da divisão (0% do trabalho) e o projeto segue com as outras (5.7.3).
- **Substituição.** Quando uma equipe chega a 90%, a ordem é: trocar de modelo, onde a cota é separada (OpenCode, grupos do Antigravity); passar para outra IA; dividir por arquivo entre as que ficaram; ou pausar. Só o que falta muda de mão.
- **Cota do líder.** Em 85% o Claude registra (desde a 5.7.6, sem aviso à pessoa); em 90% salva tudo em `.bspa/lider.md` e pausa. `aguardar-cota` espera a cota voltar; no modo autônomo, reabre o Claude numa conversa nova e continua. Enquanto isso, um **líder interino** (Codex, por padrão) só termina o que já estava planejado, sem mudar o plano nem fazer a revisão final.

### Novo na 5.2: mais sugestões da comunidade

Segunda rodada de comentários do dev.to. Foi testado no computador com o simulador de IA e com dados reais (o projeto Neonflix e a leitura real das cotas), sem gastar cota. O teste com as IAs reais vem em seguida.

- **Equipes afetadas obrigatórias.** `contrato mudar` só roda com `--afeta` dizendo quais equipes a mudança atinge; mudança que não atinge ninguém precisa dizer isso de propósito (`--afeta nenhuma`).
- **Arquivos gerais são do líder.** `package.json`, o CSS global e a configuração ficam na área do líder. `contrato compartilhados` lê os imports, sem gastar cota, e aponta arquivo de uma equipe que o código de outra importa; `--mover` leva para `contratos/` byte a byte, nunca sobrescreve o que já está lá, faz um commit só com a mudança de pasta num repositório git limpo (5.2.1) e lista quem precisa do caminho novo.
- **Devolução com o motivo gravado.** Quando a revisão final reprova o trabalho de uma equipe, `devolver` grava o que falhou em `.bspa/devolucoes/`. A equipe reaberta recebe só esse motivo, sem reler a revisão inteira.
- **Teto de cota por equipe.** `teto_cota` encerra a equipe que gastou mais pontos de cota do que o permitido numa rodada (Codex e Antigravity, que informam a cota).
- **Prompt de cada rodada.** O texto exato que cada equipe recebeu fica em `.bspa/prompts/`, junto com a IA, o modelo e a versão no registro.
- **Correções da 5.2.2** (de uma auditoria do código, testadas no computador sem gastar cota): a trava também desfaz o que uma equipe muda pelo terminal na área de outra equipe; o registro e o contrato ficam seguros com várias equipes gravando ao mesmo tempo; tarefa grande do Antigravity vai por arquivo, sem estourar o limite do comando no Windows; o Codex da extensão do VS Code é achado também no Mac e no Linux; o `aguardar-cota` abre um terminal também no Mac e no Linux (essas duas últimas testadas simulando Mac e Linux).
- **Acabamentos da 5.2.3** (de uma segunda leitura da mesma auditoria; testados só no computador, sem IA real e sem gastar cota): as janelas das equipes e da prova de ajudantes abrem também no Mac e no Linux (no Windows, igual a antes); `itens-<equipe>.json`, `pausa.json` e `cotas.json` são gravados numa cópia trocada no fim, e o `cotas.json` com trava, para duas equipes não apagarem a parte uma da outra; a trava de arquivo ficou mais firme; o arquivo da tarefa grande do Antigravity nunca sobra na pasta; e um campo novo e opcional no contrato, `permissoes_retomada`, **desligado por padrão**, deixa o Claude reaberto pelo `aguardar-cota` aceitar edições sozinho (só `--permission-mode acceptEdits`, nunca o modo que pula todas as permissões).
- **Cardápio mais claro (5.2.3).** A linha de cota virou duas: "IAs instaladas" e "Suas cotas agora (quanto do seu plano já foi usado)", porque o número parecia ser o gasto do projeto. A metodologia ideal ganhou a linha "IAs que vão trabalhar".

```bash
python bspa.py contrato criar --metodo 08 --categoria AE --pasta .   # contrato das equipes
python bspa.py retomar --pasta .                                     # o que parou, por quê, e o próximo passo
python bspa.py cotas --pasta .                                       # cota de cada IA
python bspa.py substituir --equipe codex --pasta .                   # quem assume quando a cota acaba
```

### Novo na 5.8: cinco fases, testes primeiro e um portão antes da revisão

Decisões do dono (23/12). A BSPA agora segue sempre a mesma ordem: **Planejar → Construir → Garantir → Operar → Retroalimentação**.

- **Planejar.** O kit lê o pedido e descobre o tipo do projeto. A spec ganha uma seção "Decisões" e o contrato é criado. Depois vem o **teste de pronto** de cada tarefa, gravado antes do código. Ele nasce vermelho e as equipes não podem mexer nele.
- **Construir.** As equipes trabalham com a trava. No fim de cada equipe, o kit roda sozinho: confere o teste, formata, roda o lint só na área dela e roda o teste de pronto. Se falhar, a tarefa volta para a própria equipe. Quem relança é o Opus.
- **Garantir.** Antes da revisão final do Opus, o `garantir` roda por script: lint geral, testes de pronto e, se o tipo ligou, complexidade, dependências, segurança e carga (por último). O Opus revisa com esses relatórios. Depois, a `entrega` faz o changelog, as docs e o CI.
- **Operar.** Se o tipo ligou, o `operar` lê os logs do app, agrupa os erros, abre uma issue e faz a triagem. Roda quando chamado ou agendado.
- **Retroalimentação.** Tudo o que volta passa pela triagem (devolução do Opus, reprovação do `garantir`, achado do Fable, issue do `operar`). Bug pontual volta para a equipe dona. Mudança de produto vira mudança de contrato com o líder (`contrato mudar`).

**Sempre ligados**, em toda metodologia e categoria: testes primeiro, lint e format, changelog automático, docs na entrega e triagem automática.

**Ligados pelo tipo do projeto:**

| Passo | Quando liga | O que faz |
|---|---|---|
| Segurança | login, pagamento ou dados de cliente | procura segredos no código (o valor nunca aparece) e monta o checklist OWASP Top 10; sugere dois plugins: Security Guidance e Claude Security plugin |
| Dependências | muitas bibliotecas (15 ou mais) | `npm audit` e `pip-audit`, se existirem, e conferências locais (nome parecido com outro pacote, versão sem fixar) |
| Carga | site, API ou bot que fica no ar | teste de carga leve, só em endereço local e só com `carga.url` ou `carga.comando` no contrato (o kit nunca sobe o app sozinho) |
| Complexidade | código grande (3000 linhas ou 40 arquivos) | mede cada função: acima de 15 avisa, acima de 30 devolve |
| CI no GitHub | repositório no GitHub | grava `.github/workflows/bspa-testes.yml` |
| Operar | app no ar com sinais de produção | lê os logs, agrupa os erros e abre issue; sugere o plugin sentry |
| Índice do projeto | projeto grande ou com muita documentação | grava `.bspa/indice.md` e põe o trecho da área no começo da tarefa de cada equipe; sugere o plugin serena |

- **Como o kit decide o tipo.** Ele lê duas vezes: pelo pedido (`contrato criar --pedido` ou `tipo --pedido`) e pelos arquivos (no `garantir`; sem `.bspa/tipo.json`, o `ci`, a `entrega` e o `operar` também detectam na hora). Cada passo só liga com pontos de vários sinais: um README que só cita "login" não liga a segurança. O motivo de cada passo fica em `.bspa/tipo.json` e no registro. O líder pode forçar com `tipo --ligar` e `tipo --desligar`. A segunda leitura pode desligar a carga que só o pedido ligou, quando não há servidor (religar: `tipo --ligar carga`); decisão do líder nunca é desfeita.
- **Quem confere não muda nada.** O `garantir` e o `lint --sem-formatar` só conferem. Formatar só acontece no fim da equipe, na área dela, ou quando o líder roda o `lint` sem `--sem-formatar`; nunca nos testes de pronto nem nos arquivos de `--config` deles. Repetir o `garantir` não devolve a mesma tarefa de novo enquanto a equipe não rodar. Erro do kit num passo do `garantir` sai 1 e não segue para a entrega. O `garantir --so` grava um relatório parcial, e a `entrega` mostra o último `garantir` completo.
- **Entrega.** Se o projeto não tem README, a `entrega` cria um mínimo. Todos os comandos da 5.8 aceitam `--pasta` e `--en`.
- **Sem custo e sem barulho.** Tudo roda por script, sem IA e sem gastar cota, em silêncio: só vai para o registro. Nenhuma pergunta nova; o guiado (G/GE) pergunta só o que já perguntava.
- **Sem a ferramenta, segue.** Sem ruff, eslint, pip-audit ou gh instalados, o passo fica "pulado", com o motivo, e o trabalho segue. O kit nunca instala nada. Contrato antigo continua valendo.

```bash
python bspa.py contrato criar --metodo 08 --categoria AE --pedido "loja com login e pagamento" --pasta .  # contrato + tipo
python bspa.py tipo --ver --pasta .                          # passos ligados e o motivo de cada um
python bspa.py pronto criar --tarefa-id 1 --comando "python -m unittest tests.test_carrinho" --arquivo tests/test_carrinho.py --descricao "o carrinho soma o total" --pasta .
python bspa.py garantir --pasta .                            # portão antes da revisão final do Opus
python bspa.py entrega --pasta .                             # changelog, docs e CI; depois o gasto
python bspa.py operar --logs logs/ --pasta .                 # logs do app, issue e triagem
```

**Ficou de fora de propósito:** Elasticsearch, Kibana e Logstash (o `operar` lê os logs por script); mutation testing obrigatório (num projeto crítico, o líder pode pôr como comando extra de um teste de pronto); documentos PRD e Techspec separados (no lugar, a seção "Decisões" dentro da spec).

**Limites honestos:** o `operar` não é vigia 24 h, e a BSPA não faz deploy; a carga roda só em endereço local e só mede o que o contrato aponta; o OWASP por script é indício, não prova: a revisão do Opus responde o checklist; arquivo novo que não é código, criado por uma equipe em espaço sem dono justo enquanto o kit roda um teste, é aceito como do kit (fica listado), e outra escrita fora da área nessa hora vira dúvida para o líder, sem ser desfeita. Processo que o teste deixa vivo depois de passar não é encerrado (só no tempo-limite a árvore de processos é encerrada); o script ou o `--config` só não volta sozinho se mudou sem rodada no meio; ao voltar o script, o kit regrava o `package.json` como JSON, e a formatação pode mudar um pouco; a dedução dos arquivos de teste não cobre pasta (`pytest tests`) nem script do npm: nesses casos use `--arquivo`; o ambiente do teste tem de ser o mesmo do `criar`; o que um programa chama por dentro não é conferido.

Testado só no computador (`python fontes/testar_580.py` e mais cinco suítes de módulo, 529 verificações, todas passaram), com o simulador e o Claude falso: nenhuma IA, nenhuma cota e nenhuma rede. As 16 suítes antigas continuaram passando: 22 suítes, 1.134 verificações no total.

### Novo na 5.7.7: o Fable é chamado na hora pelo próprio kit, e a cota do Claude fora do terminal

Decisões do dono (23/12) sobre a sétima auditoria.

- **O kit chama o Fable sozinho.** No fim de cada equipe e em cada `devolver`, ele roda o `fable checar`. Se achar um erro grave no registro, o Fable entra na hora, sem depender do Opus. Os erros graves que o kit enxerga sozinho são:
  - contrato violado;
  - arquivo de outra área;
  - a mesma tarefa devolvida de novo;
  - equipe parada.

  Tudo em silêncio: só aparecem as duas linhas do Fable.
- **Cota do Claude: rode no terminal (CLI).** A leitura do dia a dia vem da statusline, que roda no terminal.
  - Na extensão do VS Code ela pode não rodar. Aí o kit só registra isso no histórico interno, sem aviso e sem pergunta, e o Claude segue "considerado disponível".
  - Fora da statusline, a única leitura local e grátis é o limite que o próprio Claude Code grava na conversa quando a conta bate o teto. Ela diz só "no limite até tal hora" e agora vale como leitura real.
  - Não há chave nova e nenhuma credencial é lida.

Testado só no computador (`python fontes/testar_577.py`, 17 verificações, todas passaram), com o Claude falso: o Fable nunca foi aberto de verdade.

### Novo na 5.7.6: Fable com autonomia total, orquestra em silêncio e medidor sempre ligado

Decisões do dono (23/12) sobre a sexta auditoria.

- **Fable com autonomia total**, em todos os modos: sem limite de entradas e sem pedir permissão. O gatilho é o tipo de erro (`fable alertar --erro CÓDIGO`):
  - **erro grave:** o Fable entra na hora, com intervenção completa (projeto, equipe, agentes e subagentes). São graves: teste que passava e quebrou, arquivo de outra área apagado ou sobrescrito, contrato violado, equipe parada ou em loop, a mesma tarefa falhando de novo, ou o Opus não consegue resolver;
  - **erro comum:** o Fable fica em alerta, acompanhando o Opus. Se o erro afeta o projeto (`--afeta`) ou se repete, ele entra logo, corrige, acerta a coordenação e devolve.

  `fable checar` acha no registro os erros graves que o kit enxerga e chama o Fable sozinho. O Fable segue sempre a mesma ordem: avalia o projeto e a equipe, acha onde quebrou e por quê, recupera, reorganiza a equipe e devolve a coordenação ao Opus com orientação.
- **A orquestra interna trabalha em silêncio.** A pessoa não recebe aviso de: entrada e saída do Fable, passagem em cascata, trava de nível, pacote de passagem, revisão do Claude em item difícil, religar do medidor, rebalanceamento, pausa e retomada automática. Nada de notificação do Windows nem de aviso no escritório: fica só no registro (`.bspa/`). O `retomar` e a `entrega` mostram o histórico interno a quem abrir.
- **A única coisa que aparece** é uma linha na conversa quando o Fable entra e quando devolve:
  - "⚙ Fable entrou — corrigindo o projeto."
  - "⚙ Fable devolveu a coordenação ao Opus."
- **O medidor de cota do Claude fica sempre ligado.** O `preparar` liga por padrão. Se ele cair ou ficar velho, o kit religa sozinho, em silêncio, sem nunca trocar a statusline de outro programa.
- **Correções da sexta auditoria:**
  - um item herdado com o mesmo nome de um item próprio não se perde (vale o número da tarefa, não o texto);
  - no guiado, a abertura da trava de nível também vai para o registro quando a pessoa aplica;
  - o pacote de passagem mostra o motivo real da saída;
  - no autônomo, o vigia de volta da equipe não pergunta nada: relança a tarefa (inclusive a recebida numa passagem) ou só registra.
- **O guiado (G/GE) continua igual:** propõe o que já propunha e pergunta "Posso continuar?" na volta da cota. As perguntas do começo também não mudaram.

Testado só no computador (`python fontes/testar_576.py`, 32 verificações; `python fontes/testar_fable.py`, 66 verificações; todas passaram). Nenhuma IA foi usada e o Fable nunca foi aberto de verdade.

### Novo na 5.7.5: passagem de trabalho em cascata, coordenada pelo Opus

Decisão do dono (22/12) sobre a quinta auditoria.

- **Quando a cota de uma IA acaba de verdade** (leitura real no máximo ou a tarefa parou por cota), o Opus passa a parte dela para UMA IA: a com mais cota livre efetiva entre as outras da metodologia, pelo limite que acaba primeiro. O Claude só recebe se nenhuma outra tiver cota, porque ele precisa ficar livre para liderar.
- **A trava de nível continua no dia a dia.** Ela se abre sozinha só quando a cota acaba de verdade; aí até a IA básica (o OpenCode) pode receber. Isso fica no registro. *(Mudou na 5.7.6: em silêncio, sem aviso à pessoa.)*
- **Cascata:** se a IA que recebeu também ficar sem cota, o trabalho dela (o próprio e o herdado) vai para a próxima com mais cota, até a última. Se nem o Claude tiver cota, vale a pausa com retomada automática.
- **Pacote de passagem** (`.bspa/passagens/`), montado por script a partir do `.bspa/`:
  - o que já foi feito, com arquivos e commits;
  - o que falta, item por item;
  - as decisões;
  - a área nova;
  - os próximos passos;
  - a cadeia A → B → C.

  O contrato é atualizado, e a tarefa da IA que recebe já traz o pacote: ela só começa depois dele. O `retomar` mostra as passagens.
- **Qualidade:** um item difícil que cai numa IA básica ganha revisão do Claude no final (no plano). *(Mudou na 5.7.6: sem aviso, só no registro.)*
- **Os modos continuam como são:** no autônomo (A/AE), o kit aplica *(desde a 5.7.6, em silêncio: só no registro)*. No guiado (G/GE), escolhido pela pessoa, ele mostra a proposta e espera o ok.
- Textos que ainda saíam só em português com `--en` foram traduzidos.

Testado só no computador (`python fontes/testar_575.py`, 26 verificações de comportamento, todas passaram), com 4 IAs zerando uma a uma no simulador; nenhuma IA foi usada.

### Novo na 5.7.4: vale o limite que acaba primeiro

Correções da quarta auditoria (23/12).

- **A divisão usa o limite que acaba primeiro.** A cota livre de cada IA é a MENOR entre a janela de 5 h e a semana. Quem tem pouca folga na semana fica com as partes menores, e o texto diz isso com o número ("pouca folga na semana (19% livre na semana)"). O fator da semana só vale se for medido; sem medida, valem a regra do mínimo e uma margem de segurança.
- **O OpenCode grátis respeita a estimativa do limite grátis diário.** O que ele não aguenta vai para o Claude, que lidera e faz com a própria equipe o que as outras não aguentam agora.
- **`substituir` passa a parte de quem saiu para as OUTRAS IAs da metodologia**, pela cota livre efetiva (a mesma regra). O Claude só recebe por último, se nenhuma outra tiver folga; a pausa só vem se nem ele tiver cota.
- Textos traduzidos (o peso aparece como "weight medium" em inglês), NUCLEO pt/en atualizado e os dois PDFs (pt e en) regerados com as regras atuais.

Testado só no computador (`python fontes/testar_574.py`, 16 verificações de comportamento, todas passaram), com cotas de exemplo (as reais de hoje copiadas em números) e as equipes no simulador; nenhuma IA foi usada.

### Novo na 5.7.3: a mesma regra em todo lugar

Correções da terceira auditoria (23/12).

- **O pilar vale em todo lugar.** No `cotas`, no `risco`, no gancho de abertura, nos alertas e na apresentação, o Claude sem leitura ou com leitura velha aparece como "sem leitura atual (considerado disponível)". Ele nunca entra na lista de 80% e o kit nunca manda substituir o Claude. Com leitura real alta, o kit lembra a pausa do líder.
- **IA zerada = "fica FORA da divisão (0% do trabalho)".** Vale no `cotas`, no alerta, no gancho e ao lançar a equipe. O que era dela vai para as outras com `dividir`. O projeto segue.
- **`retomar` depois do líder interino** mostra o detalhe da tarefa da equipe e o do interino, cada um com o próximo passo.
- **OpenCode grátis com teto:** se ele ficaria com uma fatia grande demais, a fatia é limitada pela estimativa do limite grátis, com aviso; o resto vai para quem tem cota.
- O medidor antigo (5.7.1) é atualizado sozinho; a apresentação leva em conta a IA sem login; no rebalanceamento, outra IA sem leitura não recebe trabalho às cegas; a linha "Renova" não usa leitura ignorada.

Testado só no computador (`python fontes/testar_573.py`, 21 verificações de comportamento, todas passaram), com cotas de exemplo, escritório falso, o gancho de verdade e as equipes no simulador; nenhuma IA foi usada.

### Novo na 5.7.2: o Claude é o pilar, as outras IAs dividem pela cota

Correções da segunda auditoria (23/12), com a regra do dono sobre o Claude.

- **O Claude é o pilar.** Quem roda o plugin tem cota no Claude. Sem leitura, o kit mostra "Claude: sem leitura, considerado disponível" e isso não piora o risco nem a metodologia (nada de 🟡 por falta de leitura). Leitura real vale normalmente, e a pausa do líder em 85/90% só age com leitura real.
- **O foco da cota são as outras IAs.** O kit vê qual está baixa e qual está zerada. A que está zerada (90% ou mais) ou sem login **fica fora da divisão**: 0% do trabalho, com aviso claro, e o projeto segue com as outras. Se a metodologia escolhida dependia dela, o `risco` sugere a mais próxima sem ela (ex.: Codex 100% na semana → a 08 vira 09).
- **Duas contas do Claude nunca se misturam.** O medidor grava por conta (`~/.bspa/claude-uso-<conta>.json`) e diz de qual conta é cada leitura; o escritório só usa a conta desta instância. Usa duas instâncias? Rode `preparar --ligar-medidor` nas duas. Sem saber a conta, o valor não é usado.
- **Janela de 5 h e semana sempre juntas**, de cada IA, com a hora de renovar (Claude, Codex e Antigravity).
- **Líder interino com arquivo de itens próprio** (`.bspa/itens-interino.json`): não apaga mais os itens da equipe da mesma IA.
- **Codex com rede** dentro da área (install e testes que baixam pacotes); `"codex_rede": false` no contrato desliga.
- **OpenCode aprende o limite grátis** do erro real (guardado em `~/.bspa/opencode-limite.json`); a unidade (pedidos por dia) e a renovação diária aparecem no `risco`.
- O `risco` mostra só as IAs da metodologia; arquivo da área ainda não criado é aviso, não problema; `preparar --silencioso` não repete o mesmo aviso; o gancho da sessão tem mais tempo e entende a leitura estimada e a velha.

Testado só no computador (`python fontes/testar_572.py`, 35 verificações de comportamento, todas passaram), com cotas de exemplo, um Codex falso, um escritório falso e as equipes no simulador; nenhuma IA foi usada.

### Novo na 5.7.1: cota de verdade, nunca número velho

Correções da auditoria de 22/12, pensando no teste real da metodologia 12 (Claude + Antigravity + OpenCode).

- **Cota lida na hora, com a hora da leitura.** O Codex é lido ao vivo pelo próprio Codex (`codex app-server`, sem gastar cota), com a semana e a janela de 5 h separadas. O `cotas` mostra quando cada número foi lido; leitura com mais de 30 min aparece como **VELHA** e é tratada com cautela.
- **Cota do Claude desconhecida não é 0%.** *(Mudou na 5.7.2: o Claude sem leitura agora é "considerado disponível" e não piora o risco; veja acima.)* Sem leitura confiável, o kit não pausa às cegas. Para ler a cota do Claude: `python bspa.py preparar --ligar-medidor` liga um medidor na statusline do Claude Code (só se você não tiver outra; faz cópia antes). Na extensão do VS Code a statusline pode não rodar: aí a cota continua "desconhecida".
- **Tarefa pela metade não vira "feita".** A equipe que sai deixando item sem começar fica INCOMPLETA, e o `retomar` manda relançar só o que falta ou dividir.
- **Só as IAs da metodologia.** O contrato nasce só com as áreas delas; `dividir` e `substituir` nunca mandam trabalho para fora; o líder interino padrão sai delas (Antigravity da 09 à 12; o OpenCode também pode ser interino).
- **`substituir` só age com motivo:** cota em 90% (no OpenCode, pela estimativa) ou tarefa parada por cota. Tarefa feita sem nada pendente: não faz nada.
- **Divisão pela cota mais honesta:** o motivo traz o número ("15% livre"); a área de quem cede ganha exclusões (`!arquivo`) em vez de virar uma lista fixa; o `risco` não regrava a base (`--refazer-divisao` para refazer); a abertura de sessão só mede.
- **OpenCode com alerta de 80/90%**, pela estimativa do limite grátis (~250 pedidos/dia; não é número oficial). Em 90% a equipe não é lançada sem o líder decidir.
- IA instalada sem login aparece como "falta login" no cardápio.

Testado só no computador (`python fontes/testar_571.py`, 42 verificações de comportamento, todas passaram), com cotas de exemplo, um Codex falso e um escritório falso; nenhuma IA foi usada. A simulação de ponta a ponta da 12 passou nos 6 pontos que travavam.

### Novo na 5.7: divisão do trabalho pela cota

- **No começo:** nas metodologias com várias IAs, o script (custo zero) lê a cota livre de cada IA e o gasto estimado e dá a fatia de cada uma em %. Exemplo: "Claude 45% · Codex 40% · Antigravity 15% (Antigravity está com pouca cota: fica com as partes menores e rápidas)". O Opus te mostra isso antes de começar e divide as áreas por essas porcentagens; a especialidade de cada IA continua valendo sempre que couber.
- **Durante:** cada `bspa.py cotas` confere a divisão. Se uma IA gasta mais rápido que o previsto e não vai chegar ao fim da parte dela, o que ela **ainda não começou** vai para as outras pela cota livre (por arquivo, nunca o mesmo arquivo para duas equipes). No autônomo aplica e avisa; no guiado propõe e espera o seu ok. No máximo uma vez por IA a cada checagem, com margem de 10 pontos, para não ficar trocando à toa.
- Vale para as quatro equipes (a cota do OpenCode continua estimada). Uma IA só: nada muda.

Testado só no computador (`python fontes/testar_divisao.py`, 24 verificações, todas passaram), com cotas de exemplo; nenhuma IA foi usada.

### Novo na 5.6: primeira vez? O BSPA configura com você

Para quem nunca programou. Num computador sem nada, o Opus confere primeiro o Python e roda `bspa.py preparar`: em poucos segundos (2 s neste computador), sem gastar cota, o script olha o sistema, o disco, a internet, as ferramentas, as IAs, os logins, o navegador e os plugins da metodologia, e mostra o que está pronto (✅), o que falta (❌) e o que está pela metade (⚠️), com o motivo.

- **"Isso eu posso fazer por você"**: instalações pelo terminal, com o comando oficial do seu sistema, **uma de cada vez e só com o seu sim**. Depois de cada uma, o script confere de novo.
- **"Isso precisa de você"**: os logins. O Opus abre a página oficial se você pedir e ensina o caminho, mas **nunca digita senha nem código**. Travou? Mande um print da tela.
- **Só o script confirma** "Seu computador está pronto para usar a Metodologia BSPA ✅".
- **Da segunda vez em diante** o kit lembra o computador (`~/.bspa/maquina.json`, fora da pasta do projeto) e confere calado; o Opus só fala se algo mudou (IA deslogada, ferramenta removida, versão desatualizada, plugin faltando). A configuração completa volta só se você pedir ("/bspa:bspa configurar").
- Só com o Claude instalado, o Opus trabalha com a própria equipe (agentes e subagentes); as metodologias com várias IAs ficam indisponíveis até você instalar a IA que falta, se quiser. O cardápio recomenda só entre as possíveis.

Testado só no computador (`python fontes/testar_preparar.py`, 50 verificações, todas passaram): a máquina sem cada item foi simulada; **nada foi instalado de verdade** e nenhuma IA foi usada.

```bash
python bspa.py preparar          # confere o computador (não instala nada)
python bspa.py preparar --silencioso # da 2ª vez em diante: calado, só fala se algo mudou
```

### Novo na 5.5: apresentação do projeto em PDF, com custo zero

Antes de começar, o Opus prepara um PDF de 5 páginas do seu projeto: capa, o que vai ser construído, um exemplo da tela principal, outras telas e como o trabalho vai ser feito (equipes, etapas, cota estimada e risco de pausa). Ele pergunta se você quer abrir; se algo não estiver como você imagina, é só dizer o que mudar e o PDF é refeito antes de começar.

- **Custo zero de cota.** O Opus escreve só uma ficha curta (nome, resumo, partes, exemplos); o kit completa o resto (metodologia, equipes, gasto estimado, cota e risco) e monta o PDF sem IA.
- **Nada para instalar.** O PDF sai do Edge ou do Chrome que já existe no computador (o Edge já vem no Windows), invisível, sem abrir janela. Sem navegador, o kit avisa em uma linha e o projeto segue sem o PDF.
- **Sete modelos de tela**, escolhidos pelo tipo do projeto: painel, site, loja, sistema com lista e formulário, app de celular, bot e API sem tela.

Testado só no computador (`python fontes/testar_apresentacao.py`, 33 verificações, todas passaram), com o Edge invisível: nenhuma IA real foi usada.

```bash
python bspa.py apresentar --pasta . --metodo 08 --peso medio   # gera .bspa/apresentacao.pdf
```

### Novo na 5.4: risco de pausa por cota no cardápio

Testado só no computador, com cotas de exemplo, o simulador de IA e um comando falso no lugar do Claude: **nenhuma IA real foi usada e nada gastou cota**.

- **Cota disponível e quando renova.** O cardápio mostra o que sobra da cota de cada IA, lido na hora (as mesmas fontes que você vê), e a data e a hora em que cada uma renova.
- **Risco de pausa, sempre.** `risco` compara o gasto estimado da metodologia (uma faixa, por peso do projeto) com a cota que sobra. Aparece sempre uma linha: "🟢 Risco de pausa: baixo", ou o aviso de que o projeto pode pausar pela cota de uma IA, com a data e a hora em que ela renova. A faixa parte da única medição real (site leve na 08: Claude ~3% e Codex ~2% da janela de 5 horas), por isso é estimativa.
- **A ideal leva o risco em conta.** Com pouca cota no Claude, a ideal passa para uma metodologia que divide o trabalho com as outras IAs instaladas; o Claude/Opus continua liderando. As que não cabem na cota agora aparecem com 🔴.
- **Sim ou não antes de começar.** Com risco médio ou alto, o Opus pergunta. Sim: começa, e se pausar volta sozinho. Não: o plano fica pronto e o projeto começa sozinho quando a cota renovar.
- **Todas as equipes voltam sozinhas.** Antes, a volta dependia de alguém rodar `aguardar-cota`. Agora, quando o líder ou qualquer equipe (Codex, Antigravity, OpenCode) para por cota, o kit liga sozinho o vigia de volta, em segundo plano e sem gastar cota, e avisa na pausa e na volta.
- **OpenCode grátis.** O limite do modelo grátis não é publicado. O kit conta os pedidos de hoje no banco local do OpenCode (marcado como estimado) e, quando o limite bate, lê no erro a hora exata da volta.
- **Na entrega:** o gasto real de cada IA e "Pausas: N (motivo, duração), retomada automática".

```bash
python bspa.py risco --pasta . --metodo 08 --peso medio --todas   # cota disponível, renovação, gasto estimado e risco
python bspa.py risco --pasta . --adiar --ia claude                # "não": começa sozinho na renovação
python bspa.py entrega --pasta .                                  # gasto real e pausas
```

### Novo na 5.3: o Fable como reserva do Opus

Testado só no computador, com um comando falso no lugar do Claude: **nenhuma IA real foi usada e o Fable não foi aberto de verdade**.

- **O Opus emite um alerta ao Fable.** Quando o problema está acima do peso pesado, quando o mesmo problema não foi resolvido em três tentativas por caminhos diferentes, ou quando a equipe desandou e o Opus não consegue reorganizá-la, ele roda `fable alertar --motivo "..."`. Não precisa da sua permissão até **2 entradas por projeto** (`fable.max_entradas` no contrato); depois disso, o Fable pede permissão, porque gasta a cota bem mais rápido. *(Mudou na 5.7.6: autonomia total, sem limite e sem permissão; erro grave entra na hora, erro comum deixa o Fable em alerta.)*
- **O kit avisa você e abre o Fable.** Aviso na tela, no escritório dos robôs e na notificação do Windows, dizendo que o Fable entrou e por quê. *(Mudou na 5.7.6: em silêncio; só aparece a linha "⚙ Fable entrou — corrigindo o projeto." e, na volta, "⚙ Fable devolveu a coordenação ao Opus.")* O Claude Code abre com `--model fable` numa conversa nova, na pasta do projeto.
- **O Fable coordena e devolve.** Ele assume a coordenação, acha a causa, corrige, reorganiza a equipe e grava `.bspa/orientacao-fable.md` (o que estava errado, o que corrigiu, como o Opus deve seguir). Enquanto isso, o Opus não lança tarefas nem muda o contrato; as equipes que já trabalhavam seguem. Quando o Fable devolve, o Opus lê a orientação (`fable lida`) antes de continuar.
- **Limite consciente.** Não há vigia automático olhando o projeto: só o Opus chama o Fable. Se o próprio Opus travar ou não perceber o erro, ninguém chama o Fable. *(Mudou na 5.7.6: `fable checar` acha no registro os erros graves e chama o Fable sozinho.)*

```bash
python bspa.py fable alertar --pasta . --motivo "a rota de pedidos falhou 3 vezes" --tentativas "1) ...; 2) ...; 3) ..."
python bspa.py fable esperar --pasta .    # o Opus espera o Fable devolver
python bspa.py fable lida --pasta .       # o Opus lê a orientação e volta a coordenar
```

## Demonstração: Neonflix

O **Neonflix** é o site feito nos testes reais: a v1 pela metodologia 08 (Claude, Codex e Antigravity), a v2 melhorada pela 12 (Claude, Antigravity e OpenCode, cada um com o seu ajudante) e a v3 de novo pela 08, com dados reais do TMDB, trailers (com reserva no YouTube) e as correções da v3.1. É **HTML, CSS e JavaScript puro**, sem framework e sem biblioteca. As chaves das APIs ficam só no computador de quem gera os dados, nunca no site. **[▶ Abrir a demonstração ao vivo](https://naoriky-vfx.github.io/BSPA/demo/neonflix/)** · código completo em [`demo/neonflix`](demo/neonflix).

<p align="center"><img src="docs/testes/neonflix-inicio.png" alt="Neonflix: destaque do topo com o fundo real do filme e a fileira Top 10 hoje" width="100%" /></p>

<p align="center"><img src="docs/testes/neonflix-catalogo.png" alt="Neonflix: fileira Top 10 com capas reais e os números em neon ao lado de cada card" width="100%" /></p>

<p align="center"><img src="docs/testes/neonflix-celular.png" alt="Neonflix no celular" width="32%" /></p>

| Equipe na v2 | Arquivos | O que fez |
|---|---|---|
| Claude (líder) + ajudante | `index.html`, `base.css`, `app.js`, `destaque.js`, `janela.js` | Estrutura, destaque com arte, janela da obra, revisão final |
| OpenCode + ajudante | `dados.js`, `catalogo.js` | 30 obras com sinopse e frase de efeito, Top 10, busca ordenada e navegação pelo teclado |
| Antigravity + ajudante | `neon.css`, `efeitos.js` | Visual neon, capas desenhadas em SVG, partículas e animações |

Na v3 e na v3.1 o Codex cuidou dos dados (script do TMDB, trailers, aviso do BSPA) e o Antigravity do visual (capas reais, Top 10, tocador do trailer, título com partículas).

<sub>Este produto usa a API do TMDB, mas não é endossado nem certificado pelo TMDB.</sub>

## As doze metodologias

| | Nome | Para quê | Agentes |
|---|---|---|---|
| **01** | BSPA | Trabalho simples, com o seu ok no plano | 1 |
| **02** | BSPA+ | Trabalho com várias exigências, auditado item por item | 1 |
| **03** | BSPA PLUS | A 01 autônoma: planeja, faz e testa sem perguntar | 1 |
| **04** | BSPA+ PLUS | A 02 autônoma, com registro de cada etapa | 1 |
| **05** | BSPA-OM PLUS | Equipe de especialistas com revisão cruzada | conforme a necessidade |
| **06** | BSPA-OM PLUS+ | A 05 econômica | até 3 |
| **07** | MULTI-IA | Claude lidera Codex e Antigravity direto | até 3 |
| **08** | MULTI-IA+ | Três equipes, cada IA com seus subagentes | até 9 (6 no econômico) |
| **09** | DUO | Claude lidera o Antigravity direto | até 2 |
| **10** | DUO+ | Duas equipes (Claude e Antigravity), cada uma com seus subagentes | até 6 (4 no econômico) |
| **11** | MULTI-IA OC | Claude lidera Antigravity e OpenCode direto | até 3 |
| **12** | MULTI-IA+ OC | Três equipes (Claude, Antigravity e OpenCode), cada uma com seus subagentes | até 9 (6 no econômico) |

As 09 a 12 já vêm em Autônomo Econômico. O OpenCode trabalha com o DeepSeek V4.1 Flash grátis do OpenCode Zen (ou o Flash do OpenCode Go); outro modelo só se o programador pedir.

As categorias mudam o comportamento de qualquer uma delas:

| Categoria | O que muda |
|---|---|
| **G** · Guiado | Mostra o plano e espera a sua aprovação antes de executar. |
| **GE** · Guiado Econômico | Igual ao guiado, gastando o mínimo de cota: scripts locais, saídas filtradas, resumos curtos. |
| **A** · Autônomo | Faz todo o código e toda a escrita sem perguntar. As chaves de API são pedidas só no fim. |
| **AE** · Autônomo Econômico | Autônomo com menos agentes ao mesmo tempo e resumos menores. |

## Qual usar no meu projeto?

A BSPA serve para **qualquer projeto que dê para dividir em tarefas e conferir se ficou certo**: sites, sistemas, IA, apps, dados, infraestrutura e até trabalho fora do código, como documentos, pesquisa e marketing.

O kit sugere a metodologia de partida pelo tipo e pelo tamanho do projeto. São **40 tipos**, e o "Outro" cobre o que não estiver aqui. É só sugestão: qualquer metodologia serve para qualquer projeto.

| Área | Projeto | Exemplos | Pequeno | Médio | Grande |
|---|---|---|---|---|---|
| **Sites, sistemas e negócios** | Site ou landing page | página de empresa, portfólio, página de vendas | 01 | 01 | 03 |
|  | Sistema web | cadastro, agenda, controle interno com login | 02 | 04 | 05 |
|  | SaaS | sistema por assinatura com login, planos e cobrança | 04 | 05 | 08 |
|  | Dashboard | painel de indicadores, gráficos, relatórios | 02 | 02 | 04 |
|  | Painel administrativo | painel para gerenciar um bot, loja ou sistema | 02 | 04 | 05 |
|  | Loja virtual (e-commerce) | catálogo, carrinho, pagamento, frete | 04 | 05 | 08 |
|  | Marketplace | vários vendedores, comissão, avaliações | 05 | 07 | 08 |
|  | CRM e funil de vendas | clientes, contatos, etapas de venda, lembretes | 02 | 04 | 05 |
|  | ERP ou gestão de empresa | estoque, financeiro, compras, notas | 04 | 05 | 08 |
|  | Sistema de agendamento | clínica, salão, aulas, reservas | 02 | 04 | 05 |
|  | Plataforma de cursos | aulas, alunos, progresso, certificados | 04 | 05 | 08 |
|  | Design system e identidade visual | cores, componentes, padrão de telas | 01 | 03 | 05 |
| **Inteligência artificial** | Bot de WhatsApp ou agente de IA | atendente, assistente, bot de grupo com painel | 04 | 06 | 08 |
|  | Base de conhecimento com IA | IA que responde com base nos seus documentos | 04 | 06 | 08 |
|  | Chat de atendimento no site | assistente de IA no canto do site | 03 | 04 | 06 |
|  | Agente de voz ou telefone | atendente que fala, URA, assistente por áudio | 04 | 06 | 08 |
|  | Servidor MCP, plugin ou skill de IA | ferramenta nova para o Claude, Codex ou outra IA | 03 | 04 | 05 |
|  | Treino ou ajuste de modelo de IA | classificador, ajuste fino, avaliação de modelo | 02 | 04 | 06 |
| **Apps e ferramentas** | App de celular | app Android, Flutter ou Expo | 03 | 04 | 05 |
|  | App Windows ou desktop | programa instalável, ferramenta local | 03 | 04 | 05 |
|  | Extensão ou ferramenta de programação | extensão do VS Code, CLI, plugin | 03 | 04 | 05 |
|  | API, integração ou automação | API REST, webhook, fluxo no n8n, robô de rotina | 03 | 04 | 05 |
|  | Automação residencial e dispositivos (IoT) | sensores, casa inteligente, painel de dispositivos | 03 | 04 | 05 |
|  | Jogo | jogo 2D/3D, servidor de jogo | 04 | 05 | 08 |
| **Dados** | Banco de dados e dados | modelagem, migração, importação, limpeza de dados | 02 | 02 | 04 |
|  | Pipeline de dados (ETL) | buscar, limpar e gravar dados sozinho, em rotina | 02 | 04 | 05 |
|  | Coleta de dados de sites | preços, notícias, catálogos (respeitando os termos do site) | 03 | 04 | 06 |
|  | Relatório ou análise de dados | análise de planilhas, indicadores, estudo | 02 | 02 | 04 |
|  | Planilhas e automação de escritório | planilhas inteligentes, macros, relatórios automáticos | 01 | 03 | 04 |
| **Infraestrutura e manutenção** | Servidor, Docker e publicação automática | deploy, CI/CD, monitoramento, backup | 02 | 04 | 05 |
|  | Auditoria de segurança do próprio sistema | revisão de código, senhas, permissões, dependências | 02 | 04 | 05 |
|  | Migração de sistema antigo | trocar tecnologia, banco ou servidor sem perder dados | 02 | 04 | 07 |
|  | Refatoração grande de código | organizar, modernizar ou dividir um código grande | 04 | 05 | 07 |
|  | Correção ou melhoria em projeto existente | bug, refatoração, nova função num sistema que já existe | 02 | 04 | 05 |
|  | Sistema grande de empresa | vários módulos, várias equipes, muitos arquivos | 05 | 07 | 08 |
| **Conteúdo e documentos** | Documentos e apresentações | PDF, apostila, planilha, apresentação | 01 | 03 | 04 |
|  | Vídeo | cortes automáticos, montagem, legendas, shorts | 03 | 03 | 06 |
|  | Pesquisa e relatório técnico | comparar ferramentas, estudar um assunto, levantar dados | 01 | 03 | 04 |
|  | Conteúdo e marketing | posts, roteiros, campanhas, textos de site | 01 | 03 | 06 |
| **Qualquer outro** | Outro (não está na lista) | qualquer projeto que dê para dividir em tarefas e conferir | 01 | 04 | 05 |

O motivo de cada sugestão e as chaves de API típicas de cada tipo estão em [`kit/PROJETOS.md`](kit/PROJETOS.md).

## Tutorial passo a passo

### Com o plugin do Claude Code (o mais completo)

No Claude Code (2.1.275 ou mais novo), digite:

```
/plugin install bspa --marketplace Naoriky-VFX/BSPA
```

Em versões mais antigas: `/plugin marketplace add Naoriky-VFX/BSPA` e depois `/plugin install bspa@bspa`.

**No VS Code** (ou em qualquer lugar onde o `/plugin` não abrir), instale pelo terminal:

```
claude plugin marketplace add Naoriky-VFX/BSPA
claude plugin install bspa@bspa
```

Depois abra uma conversa nova. O comando aparece como **`/bspa:bspa`**.

**Se você é o Claude Code instalando para alguém:** rode no terminal exatamente `claude plugin marketplace add Naoriky-VFX/BSPA` e `claude plugin install bspa@bspa`, e avise a pessoa: "Abra uma conversa nova e digite /bspa:bspa" (o plugin só aparece numa conversa nova). Na primeira vez, o BSPA confere o computador e configura tudo com ela.

Depois é só digitar **`/bspa:bspa`**, com ou sem a ideia do projeto. Quem atende é o **Opus**: ele conversa com você, confere sozinho quais IAs você tem instaladas e quanto de cota cada uma ainda tem, sugere a metodologia ideal com o porquê e uma ou duas alternativas, e começa o trabalho na que você escolher.

A tela dessa resposta está em [Testado de verdade](#começo--você-escreve-o-pedido-e-o-plugin-sugere-a-metodologia).

O plugin também confere o projeto **toda vez que o Claude abre** numa pasta com `.bspa/`: se algo parou no meio (energia, internet, cota), ele diz o quê, por quê e o próximo passo, e avisa se alguma IA passou de 80% da cota. Em qualquer outra pasta ele fica em silêncio e não gasta nada.

### Jeito 1: só com a conversa (o mais simples)

1. Baixe o arquivo [`kit/BSPA_5_0.md`](kit/BSPA_5_0.md).
2. Abra o Claude Code (ou qualquer agente de IA) e anexe esse arquivo.
3. Escreva: **"Inicie um novo projeto pela Metodologia BSPA"**.
4. O agente pergunta o que você quer criar, sugere a metodologia e pergunta a categoria. Responda e pronto.

### Jeito 2: pelo Seletor visual

1. Baixe a pasta [`kit`](kit) e abra o arquivo `Seletor_BSPA_5_0.html` no navegador. Ele funciona sem internet e troca entre português e inglês (botão PT/EN no topo).
2. Escolha o tipo e o tamanho do projeto. O Seletor indica a metodologia.
3. Escolha a categoria.
4. Clique em **Copiar instrução** e cole no seu agente.

<p align="center">
  <img src="assets/seletor.png" alt="Seletor BSPA em português: à esquerda o tipo de projeto, o tamanho, a metodologia e a categoria; à direita a equipe de robôs e a instrução pronta para copiar" width="100%" />
</p>

### Jeito 3: pelo terminal

O `bspa.py` não precisa de nenhuma instalação além do Python 3.9 ou mais novo. Na pasta `kit`:

```bash
python bspa.py sugerir                                  # lista os 40 tipos de projeto
python bspa.py sugerir --projeto saas --tamanho medio   # metodologia indicada e as 4 categorias
python bspa.py metodo 05 --categoria AE --projeto saas  # instrução completa (aqui a 05 econômica vira 06)
python bspa.py conectar                                 # confere se Claude, Codex, Antigravity e OpenCode estão instalados
```

<p align="center">
  <img src="assets/terminal.png" alt="Saída real do comando python bspa.py sugerir --projeto saas --tamanho medio" width="100%" />
</p>

Outros comandos úteis em projetos longos:

```bash
python bspa.py estado CHECKPOINT.md --metodo 08 --categoria AE   # confere o registro de retomada
python bspa.py resumo testes.log --codigo 1                      # tira de um log só os erros, avisos e o final
python bspa.py conectar --provar                                 # prova real com cada IA (gasta um pouco de cota)
python bspa.py retomar --checar --pasta .                        # ao abrir a sessão: algo parou no meio?
```

Desde a 5.8 (por script, sem IA e sem cota):

```bash
python bspa.py tipo --pedido "API com login" --pasta .   # tipo do projeto e os passos que ele liga
python bspa.py indice --pasta .                          # índice do código e das docs (.bspa/indice.md)
python bspa.py pronto listar --pasta .                   # testes de pronto e a situação de cada um
python bspa.py lint --pasta . --equipe codex             # format e lint só na área de uma equipe
python bspa.py garantir --pasta .                        # portão antes da revisão final
python bspa.py changelog --pasta .                       # CHANGELOG.md pelo registro e pelos commits
python bspa.py docs --pasta .                            # bloco do README e docs/ESTRUTURA.md
python bspa.py ci --pasta .                              # workflow de testes do GitHub Actions
python bspa.py triagem listar --pasta .                  # o que voltou: bug ou mudança
python bspa.py operar --pasta .                          # logs do app, issue e triagem
```

> No Windows, use `py -3` se o comando `python` não abrir.

## Como as multi-IA funcionam

1. **Coordenação.** O Claude (Opus) confere se as IAs da equipe estão instaladas, respondendo e chamando ajudante (`bspa.py conectar --provar --subagentes`).
2. **Divisão.** Cada equipe recebe tarefas fechadas e uma área de escrita só dela, para ninguém sobrescrever o trabalho do outro.
3. **Equipes.** O líder abre cada equipe numa janela própria com `bspa.py equipe --ia codex|antigravity|opencode --ajudantes N`. Cada coordenador chama até dois ajudantes (um nas categorias econômicas). Ajudantes não abrem outros ajudantes.
4. **Integração.** Cada coordenador consolida os testes da sua área. O Claude junta as versões, resolve conflitos e roda o teste integrado.
5. **Revisão final.** Antes, o `garantir` roda o portão por script (5.8). O Opus estuda o projeto inteiro, inclusive o que as outras IAs e os ajudantes fizeram, e só então entrega.

## Motor de Scripts e inglês (desde a 5.1)

<p align="center">
  <img src="assets/bspa-scripts.png" alt="Motor de Scripts BSPA: os agentes Claude, Codex e Antigravity pedem ao motor, e scripts locais (vigia, trecho, resumo, gerar, conferir, fila) fazem o trabalho braçal sem gastar cota" width="100%" />
</p>

- **Motor de Scripts em todas as metodologias.** Antes de ler, esperar, conferir ou repetir algo, o agente verifica se um script resolve. O script é criado uma vez e usado por todos os agentes, sem gastar cota. A IA fica com o que exige raciocínio.
- **Seletor e terminal em inglês**, além do português.

## O que vem no kit

| Arquivo | Para quê |
|---|---|
| [`kit/BSPA_5_0.md`](kit/BSPA_5_0.md) | A instrução completa. Funciona sozinha. Em inglês: [`kit/BSPA_5_0.en.md`](kit/BSPA_5_0.en.md). |
| [`kit/Seletor_BSPA_5_0.html`](kit/Seletor_BSPA_5_0.html) | Seletor visual, sem internet. [Abrir online](https://naoriky-vfx.github.io/BSPA/kit/Seletor_BSPA_5_0.html). |
| [`kit/bspa.py`](kit/bspa.py) | Ferramenta de terminal: sugerir, metodo, estado, resumo, contar, conectar, equipe, escritorio, contrato, devolver, tarefas, retomar, dividir, rebalancear, lider, cotas, aguardar-cota, substituir, fable, risco, entrega, apresentar, preparar, medidor e, na 5.8, tipo, indice, pronto, lint, garantir, changelog, docs, ci, triagem e operar. |
| [`kit/bspa_tipo.py`](kit/bspa_tipo.py), [`bspa_pronto.py`](kit/bspa_pronto.py), [`bspa_garantir.py`](kit/bspa_garantir.py), [`bspa_entrega.py`](kit/bspa_entrega.py), [`bspa_operar.py`](kit/bspa_operar.py) | Módulos da 5.8 que o `bspa.py` chama: tipo e índice; testes de pronto, lint e complexidade; segurança, dependências e carga; changelog, docs e CI; triagem e operar. Só biblioteca padrão, sem IA. |
| [`plugin/bspa`](plugin/bspa) | O plugin do Claude Code: o `/bspa` com o Opus e a conferência de abertura de cada sessão. Montado a partir do `kit` com `python fontes/montar_plugin.py`. |
| [`kit/LEIA-ME.md`](kit/LEIA-ME.md) | Guia rápido do kit e de todos os comandos do terminal. |
| [`kit/NUCLEO.md`](kit/NUCLEO.md) | Regras que valem em todas as metodologias. |
| [`kit/CATEGORIAS.md`](kit/CATEGORIAS.md) | As quatro categorias e os tetos de agentes. |
| [`kit/PROJETOS.md`](kit/PROJETOS.md) | Os 40 tipos de projeto e a metodologia de partida. |
| [`kit/metodos/`](kit/metodos) | Uma ficha por metodologia, de 01 a 12 (`NN.en.md` em inglês). |
| [`kit/FERRAMENTAS.md`](kit/FERRAMENTAS.md) | Plugins e recursos por assunto. |
| [`kit/plugins.json`](kit/plugins.json) | 69 plugins com origem e tipo de chave, para o Claude escolher. |
| [`kit/CHECKPOINT.modelo.md`](kit/CHECKPOINT.modelo.md) e [`kit/TAREFA.modelo.md`](kit/TAREFA.modelo.md) | Modelos para retomar projetos longos e delegar tarefas. |
| [`docs/GUIDE.md`](docs/GUIDE.md) | Guia passo a passo em inglês, para quem vem de fora. |
| [`docs/Metodologia_BSPA.pdf`](docs/Metodologia_BSPA.pdf) | A Metodologia BSPA em 15 páginas ilustradas: as IAs, como se conectam, as cinco fases da 5.8, os testes reais, as correções, a recuperação de emergência e a demonstração. Relatório dos testes: [`RELATORIO-TESTES.md`](docs/RELATORIO-TESTES.md). Em inglês: [`BSPA_Methodology.en.pdf`](docs/BSPA_Methodology.en.pdf). |

## Requisitos

Primeira vez? Não precisa instalar nada antes: o Opus confere o computador com você (`bspa.py preparar`) e instala o que faltar, um item de cada vez, só com o seu sim.


- **Claude Code** com o modelo Opus (confira com `/model`). O kit não troca o modelo nem instala nada sozinho.
- **Python 3.9+** para o `bspa.py` (só a biblioteca padrão: nenhum pacote extra).
- As IAs da metodologia escolhida: nas 01 a 06, só o Claude; **Codex** e **Antigravity** (07 e 08), **Antigravity** (09 e 10), **Antigravity** e **OpenCode** (11 e 12). O `bspa.py conectar` encontra todas, inclusive o Codex que vem dentro da extensão do VS Code.
- Para a apresentação em PDF: o **Edge** ou o **Chrome** (o Edge já vem no Windows). Sem eles, o projeto segue sem o PDF.
- **Opcional (5.8):** ruff, black ou flake8 (Python), eslint e prettier (JavaScript), radon (complexidade), npm audit e pip-audit (dependências) e o gh logado (issue no GitHub). Nada disso é obrigatório: sem a ferramenta, o passo fica "pulado" e o trabalho segue. O kit nunca instala nada.

## Privacidade

O `bspa.py resumo` esconde o valor de senhas e chaves nos logs, mas essa proteção é parcial: revise antes de compartilhar qualquer log. Nenhum comando do kit envia dados para fora, a não ser o `conectar --provar` e o `equipe`, e só quando você pede. Na 5.8, o `npm audit` e o `pip-audit` (se instalados) consultam a lista de vulnerabilidades com as dependências do projeto (`BSPA_SEM_REDE=1` desliga), e o `operar --github` abre a issue no GitHub. Os avisos ao escritório dos robôs ficam no seu computador (127.0.0.1).

## Escritório dos robôs (opcional)

Nas multi-IA, cada equipe pode aparecer como um robozinho num escritório em pixel art: laranja para o líder (Claude), verde-água para o Codex, roxo para o Antigravity, azul com duas antenas para o OpenCode e cinza-azulado para os ajudantes. O `bspa.py equipe` abre o Codex, o Antigravity ou o OpenCode numa janela própria, mostra o andamento em texto claro e avisa o escritório. O `bspa.py escritorio` avisa o líder e os ajudantes do Claude. Veja o escritório do autor ao vivo, só para assistir: **[bspa.programer.site](https://bspa.programer.site)**.

## Licença

A BSPA é **livre, pública e gratuita** ([Licença Pública Livre BSPA 1.0](LICENSE), resumo em [LICENCA.md](LICENCA.md)).

- Qualquer pessoa ou empresa pode usar, copiar, modificar e compartilhar, de graça, inclusive no trabalho.
- Empresas de IA (Claude, Antigravity, Codex, OpenCode e outras) podem colocar a BSPA nos seus agentes, até como ferramenta principal e em produtos com plano pago.
- O que você constrói com a BSPA é seu e pode ser vendido.
- **A BSPA em si nunca pode ser vendida** nem cobrada como extra, complemento ou recurso "premium".
- Crédito obrigatório: "BSPA, criado por Evandro Tavares (Naoriky)".

## Autor

Criada por **Evandro Tavares (Naoriky)**, engenheiro de IA e desenvolvedor full stack.

[Portfólio](https://portfolio.programer.site) · [LinkedIn](https://www.linkedin.com/in/evandro-tavares-154679330/) · [GitHub](https://github.com/Naoriky-VFX)

<sub>O escritório dos robôs é baseado no [habblaud](https://github.com/marmottajr/habblaud), de Márcio Junior, sob licença MIT.</sub>
