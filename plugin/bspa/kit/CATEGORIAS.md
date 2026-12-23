# Categorias da Metodologia BSPA 5.0

Toda metodologia tem uma categoria: Guiado (G), Guiado Econômico (GE), Autônomo (A) ou Autônomo Econômico (AE). Pergunte só se ainda não foi informada.

## Como cada escolha fica

| Escolha | 01 | 02 | 03 | 04 | 05 | 06 | 07 | 08 | 09 | 10 | 11 | 12 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| G | 01 | 02 | vira 01 | vira 02 | — | — | 07-G | 08-G | 09-G | 10-G | 11-G | 12-G |
| GE | 01-GE | 02-GE | vira 01-GE | vira 02-GE | — | — | 07-GE | 08-GE | 09-GE | 10-GE | 11-GE | 12-GE |
| A | vira 03 | vira 04 | 03 | 04 | 05 | vira 05 | 07-A | 08-A | 09-A | 10-A | 11-A | 12-A |
| AE | vira 03-AE | vira 04-AE | 03-AE | 04-AE | vira 06 | 06 | 07-AE | 08-AE | 09-AE | 10-AE | 11-AE | 12-AE |

01/03 e 02/04 são pares (guiado e autônomo do mesmo método). 05 e 06 são equipes autônomas; a 06 é a versão econômica da 05. Para equipe com aprovação do plano, indique 07 a 12 com G. As 09 a 12 já vêm marcadas em AE. Códigos antigos da 4.0 continuam aceitos: N = G, A = A, E = AE.

## O que cada categoria muda

- **Guiado:** apresente o plano, os responsáveis e os testes. Aguarde a aprovação antes de executar. Consulte de novo só se o escopo mudar.
- **Econômico (GE e AE):** comece com o menor grupo útil e aumente só se compensar. Use scripts locais, diferenças e revisões dirigidas. Filtre saídas e não releia o que já foi lido. Metas de resumo 40 / 70 / 120 palavras. Reduza o paralelismo antes de reduzir os testes.
- **Autônomo (A e AE):** faça todo o código e toda a escrita sem perguntar nada até o fim. Chave de API não trava: marque o lugar de cada chave (.env.example), teste com simulação e entregue no fim a lista de chaves que faltam. Nenhuma pergunta no meio, nem para o Fable (ele tem autonomia total). Antes de começar, com risco de pausa médio ou alto, pergunte sim ou não.
- **Passos da 5.8 (nas quatro):** testes primeiro, lint/format, changelog, docs e triagem valem sempre; os passos por tipo o kit liga sozinho, com o motivo (NUCLEO.md). G e GE não ganham pergunta nova: o plano que a pessoa aprova já mostra o teste de pronto de cada tarefa e os passos ligados pelo tipo. A e AE aplicam tudo em silêncio. Nas econômicas, isso tudo é script: custo zero de cota.

## Tetos de agentes ativos

- 01 a 04: um agente.
- 05: conforme a necessidade. 06: até três, contando o coordenador.
- 07: até três ao todo, sem subagentes. Nas econômicas, comece com um.
- 09: até dois ao todo (Claude + Antigravity), sem subagentes. 11: até três (Claude + Antigravity + OpenCode), sem subagentes.
- 10: dois coordenadores (Claude, Antigravity). G e A: até dois subagentes por coordenador (seis). GE e AE: até um (quatro).
- 12: três coordenadores (Claude, Antigravity, OpenCode), mesmos tetos da 08.
- 08: três coordenadores (Claude, Codex, Antigravity). G e A: até dois subagentes por coordenador (nove). GE e AE: até um (seis). O Claude conta uma vez, como líder global e local. Subagentes não delegam.

Tetos são limites da metodologia. Respeite limites menores do ambiente.

## Líder e modelo

Claude Code com Opus, sempre. O seletor não troca o modelo: confira com /model. O Fable é a reserva do Opus, pela regra do NUCLEO.md: autonomia total (5.7.6): erro grave faz o Fable entrar na hora; erro comum deixa ele em alerta e ele entra se afetar o projeto ou se repetir; sem limite de entradas e sem pedir permissão, em silêncio.

## Multi-IA (07 a 12)

Equipes: 07 e 08 = Claude + Codex + Antigravity; 09 e 10 = Claude + Antigravity; 11 e 12 = Claude + Antigravity + OpenCode. Use só as IAs da metodologia escolhida.

Antes de distribuir trabalho, rode `python bspa.py conectar --metodo NN` (instalação) e, com autorização, `python bspa.py conectar --metodo NN --provar` (uma resposta curta de cada IA; consome pouca cota). Atribua a cada tarefa um responsável e uma área de escrita exclusiva. Na 08, confira se cada equipe real consegue abrir um subagente e devolver uma evidência antes de operar em paralelo. A Claude decide os plugins de todas as equipes e informa a Codex e Antigravity os conectores MCP permitidos. Sem integração, trabalhe em sequência e registre a participação parcial. Não declare uma 08 completa sem provar a delegação nas três ferramentas. A revisão final é sempre do Opus.

OpenCode: trabalha sempre com o DeepSeek V4.1 Flash grátis do OpenCode Zen (`opencode/deepseek-v4.1-flash-free`); no plano OpenCode Go, com `opencode-go/deepseek-v4.1-flash`. Outro modelo só se o programador pedir (`--modelo` no `bspa.py`).
