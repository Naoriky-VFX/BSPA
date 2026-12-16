# Categorias da Família BSPA 5.0

Toda metodologia tem uma categoria: Guiado (G), Guiado Econômico (GE), Autônomo (A) ou Autônomo Econômico (AE). Pergunte só se ainda não foi informada.

## Como cada escolha fica

| Escolha | 01 | 02 | 03 | 04 | 05 | 06 | 07 | 08 |
|---|---|---|---|---|---|---|---|---|
| G | 01 | 02 | vira 01 | vira 02 | — | — | 07-G | 08-G |
| GE | 01-GE | 02-GE | vira 01-GE | vira 02-GE | — | — | 07-GE | 08-GE |
| A | vira 03 | vira 04 | 03 | 04 | 05 | vira 05 | 07-A | 08-A |
| AE | vira 03-AE | vira 04-AE | 03-AE | 04-AE | vira 06 | 06 | 07-AE | 08-AE |

01/03 e 02/04 são pares (guiado e autônomo do mesmo método). 05 e 06 são equipes autônomas; a 06 é a versão econômica da 05. Para equipe com aprovação do plano, indique 07-G ou 08-G. Códigos antigos da 4.0 continuam aceitos: N = G, A = A, E = AE.

## O que cada categoria muda

- **Guiado:** apresente o plano, os responsáveis e os testes. Aguarde a aprovação antes de executar. Consulte de novo só se o escopo mudar.
- **Econômico (GE e AE):** comece com o menor grupo útil e aumente só se compensar. Use scripts locais, diferenças e revisões dirigidas. Filtre saídas e não releia o que já foi lido. Metas de resumo 40 / 70 / 120 palavras. Reduza o paralelismo antes de reduzir os testes.
- **Autônomo (A e AE):** faça todo o código e toda a escrita sem perguntar nada até o fim. Chave de API não trava: marque o lugar de cada chave (.env.example), teste com simulação e entregue no fim a lista de chaves que faltam. A única pergunta permitida no meio é o pedido de Fable.

## Tetos de agentes ativos

- 01 a 04: um agente.
- 05: conforme a necessidade. 06: até três, contando o coordenador.
- 07: até três ao todo, sem subagentes. Nas econômicas, comece com um.
- 08: três coordenadores (Claude, Codex, Antigravity). G e A: até dois subagentes por coordenador (nove). GE e AE: até um (seis). O Claude conta uma vez, como líder global e local. Subagentes não delegam.

Tetos são limites da metodologia. Respeite limites menores do ambiente.

## Líder e modelo

Claude Code com Opus, sempre. O seletor não troca o modelo: confira com /model. Pedido de Fable só pela regra do NUCLEO.md (três tentativas sem resolver ou projeto grande demais, com permissão do usuário).

## Multi-IA (07 e 08)

Antes de distribuir trabalho, rode `python bspa.py conectar` (instalação) e, com autorização, `python bspa.py conectar --provar` (uma resposta curta de cada IA; consome pouca cota). Atribua a cada tarefa um responsável e uma área de escrita exclusiva. Na 08, confira se cada equipe real consegue abrir um subagente e devolver uma evidência antes de operar em paralelo. A Claude decide os plugins de todas as equipes e informa a Codex e Antigravity os conectores MCP permitidos. Sem integração, trabalhe em sequência e registre a participação parcial. Não declare uma 08 completa sem provar a delegação nas três ferramentas. A revisão final é sempre do Opus.
