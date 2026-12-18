<p align="center">
  <img src="assets/bspa-08-equipes.png" alt="BSPA 08: o Claude com Opus lidera três equipes de IA (Claude, Codex e Antigravity), cada uma com seus subagentes, e faz a revisão final" width="100%" />
</p>

<h1 align="center">Família BSPA 5.0</h1>

<p align="center"><a href="README.md">English</a> · <b>Português</b></p>

<p align="center">
  Metodologia para construir software com agentes de IA: do site simples ao sistema grande com três IAs trabalhando juntas.
</p>

<p align="center">
  <img alt="versão" src="https://img.shields.io/badge/vers%C3%A3o-5.0-29D7FF?style=flat-square" />
  <img alt="metodologias" src="https://img.shields.io/badge/metodologias-8-5FD3B0?style=flat-square" />
  <img alt="Python" src="https://img.shields.io/badge/Python-3.9%2B-3776AB?style=flat-square&logo=python&logoColor=white" />
  <img alt="Claude Code" src="https://img.shields.io/badge/l%C3%ADder-Claude%20Code%20%C2%B7%20Opus-F2A65A?style=flat-square" />
  <img alt="idioma" src="https://img.shields.io/badge/idioma-pt--BR-A98BFF?style=flat-square" />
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
  <img src="assets/bspa-familia.png" alt="As oito metodologias agrupadas em: um agente (01 e 03), um agente com auditoria (02 e 04), equipe (05 e 06) e Multi-IA (07 e 08), mais as quatro categorias" width="100%" />
</p>

## Claude, Codex e Antigravity trabalhando juntos

A BSPA é feita para fazer **três IAs de empresas diferentes** trabalharem no mesmo projeto, cada uma com a sua equipe, sem uma atrapalhar a outra.

<table>
  <tr>
    <th width="33%">Claude Code · Opus</th>
    <th width="33%">Codex</th>
    <th width="33%">Antigravity</th>
  </tr>
  <tr>
    <td valign="top"><b>Líder de tudo.</b> Divide o projeto, escolhe os plugins de todas as equipes, coordena a própria equipe e faz a revisão final antes de qualquer entrega.</td>
    <td valign="top"><b>Segunda equipe.</b> Recebe tarefas fechadas, com uma área de escrita só dela, abre os próprios subagentes e devolve o trabalho testado.</td>
    <td valign="top"><b>Terceira equipe.</b> Igual ao Codex: tarefas fechadas, área própria, subagentes próprios e testes da sua parte.</td>
  </tr>
</table>

Antes de começar, o `bspa.py conectar --provar` manda uma tarefa curta para cada IA e só libera a 08 quando as três respondem. Veja [como a 08 funciona](#como-a-08-funciona).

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

### Jeito 1: só com a conversa (o mais simples)

1. Baixe o arquivo [`kit/BSPA_5_0.md`](kit/BSPA_5_0.md).
2. Abra o Claude Code (ou qualquer agente de IA) e anexe esse arquivo.
3. Escreva: **"Inicie um novo projeto pela Família BSPA"**.
4. O agente pergunta o que você quer criar, sugere a metodologia e pergunta a categoria. Responda e pronto.

### Jeito 2: pelo Seletor visual

1. Baixe a pasta [`kit`](kit) e abra o arquivo `Seletor_BSPA_5_0.html` no navegador. Ele funciona sem internet.
2. Escolha o tipo e o tamanho do projeto. O Seletor indica a metodologia.
3. Escolha a categoria.
4. Clique em **Copiar instrução** e cole no seu agente.

<p align="center">
  <img src="assets/seletor.png" alt="Tela do Seletor BSPA 5.0: à esquerda o tipo de projeto, o tamanho, a metodologia e a categoria; à direita a instrução pronta para copiar" width="100%" />
</p>

### Jeito 3: pelo terminal

O `bspa.py` não precisa de nenhuma instalação além do Python 3.9 ou mais novo. Na pasta `kit`:

```bash
python bspa.py sugerir                                  # lista os 40 tipos de projeto
python bspa.py sugerir --projeto saas --tamanho medio   # metodologia indicada e as 4 categorias
python bspa.py metodo 05 --categoria AE --projeto saas  # instrução completa (aqui a 05 econômica vira 06)
python bspa.py conectar                                 # confere se Claude, Codex e Antigravity estão instalados
```

<p align="center">
  <img src="assets/terminal.png" alt="Saída real do comando python bspa.py sugerir --projeto saas --tamanho medio" width="100%" />
</p>

Outros comandos úteis em projetos longos:

```bash
python bspa.py estado CHECKPOINT.md --metodo 08 --categoria AE   # confere o registro de retomada
python bspa.py resumo testes.log --codigo 1                      # tira de um log só os erros, avisos e o final
python bspa.py conectar --provar                                 # prova real com cada IA (gasta um pouco de cota)
```

> No Windows, use `py -3` se o comando `python` não abrir.

## Como a 08 funciona

1. **Coordenação.** O Claude (Opus) confere se o Codex e o Antigravity estão instalados e respondendo (`bspa.py conectar --provar`). Sem as três provas, a 08 é registrada como parcial.
2. **Divisão.** Cada equipe recebe tarefas fechadas e uma área de escrita só dela, para ninguém sobrescrever o trabalho do outro.
3. **Equipes.** Cada coordenador abre até dois subagentes (um nas categorias econômicas). Subagentes não abrem outros subagentes.
4. **Integração.** Cada coordenador consolida os testes da sua área. O Claude junta as versões, resolve conflitos e roda o teste integrado.
5. **Revisão final.** O Opus estuda o projeto inteiro, inclusive o que Codex, Antigravity e subagentes fizeram, e só então entrega.

## Em construção: versão 5.1

<p align="center">
  <img src="assets/bspa-scripts.png" alt="Motor de Scripts BSPA: os agentes Claude, Codex e Antigravity pedem ao motor, e scripts locais (vigia, trecho, resumo, gerar, conferir, fila) fazem o trabalho braçal sem gastar cota" width="100%" />
</p>

- **Motor de Scripts em todas as metodologias.** Antes de ler, esperar, conferir ou repetir algo, o agente verifica se um script resolve. O script é criado uma vez e usado por todos os agentes, sem gastar cota. A IA fica com o que exige raciocínio.
- **Metodologia 13 · Enxame.** Três equipes maiores (Claude, Codex e Antigravity) com até 15 agentes. Começa pequena e um script de fila libera mais agentes só quando há trabalho parado esperando. Nas categorias econômicas, até 9.
- **Escritório visual.** Uma tela para ver os agentes trabalhando ao vivo, como robôs num escritório.
- **Seletor e terminal em inglês**, além do português.

## O que vem no kit

| Arquivo | Para quê |
|---|---|
| [`kit/BSPA_5_0.md`](kit/BSPA_5_0.md) | A instrução completa. Funciona sozinha. Em inglês: [`kit/BSPA_5_0.en.md`](kit/BSPA_5_0.en.md). |
| [`kit/Seletor_BSPA_5_0.html`](kit/Seletor_BSPA_5_0.html) | Seletor visual, sem internet. |
| [`kit/bspa.py`](kit/bspa.py) | Ferramenta de terminal: sugerir, metodo, estado, resumo, contar, conectar, equipe e escritorio. |
| [`kit/NUCLEO.md`](kit/NUCLEO.md) | Regras que valem em todas as metodologias. |
| [`kit/CATEGORIAS.md`](kit/CATEGORIAS.md) | As quatro categorias e os tetos de agentes. |
| [`kit/PROJETOS.md`](kit/PROJETOS.md) | Os 40 tipos de projeto e a metodologia de partida. |
| [`kit/metodos/`](kit/metodos) | Uma ficha por metodologia (01 a 12). |
| [`kit/plugins.json`](kit/plugins.json) | 69 plugins com origem e tipo de chave, para o Claude escolher. |
| [`kit/CHECKPOINT.modelo.md`](kit/CHECKPOINT.modelo.md) e [`kit/TAREFA.modelo.md`](kit/TAREFA.modelo.md) | Modelos para retomar projetos longos e delegar tarefas. |
| [`docs/GUIDE.md`](docs/GUIDE.md) | Guia passo a passo em inglês, para quem vem de fora. |
| [`docs/Familia_BSPA_Metodologias_v5_0.pdf`](docs/Familia_BSPA_Metodologias_v5_0.pdf) | Manual completo, com todas as metodologias explicadas. |

## Requisitos

- **Claude Code** com o modelo Opus (confira com `/model`). O kit não troca o modelo nem instala nada sozinho.
- **Python 3.9+** para o `bspa.py`.
- Para as multi-IA, as IAs da equipe escolhida: **Codex** e **Antigravity** (07 e 08), **Antigravity** (09 e 10), **Antigravity** e **OpenCode** (11 e 12). O `bspa.py conectar` encontra os dois, inclusive o Codex que vem dentro da extensão do VS Code.

## Privacidade

O `bspa.py resumo` esconde o valor de senhas e chaves nos logs, mas essa proteção é parcial: revise antes de compartilhar qualquer log. Nenhum comando do kit envia dados para fora, a não ser o `conectar --provar` e o `equipe`, e só quando você pede. Os avisos ao escritório dos robôs ficam no seu computador (127.0.0.1).

## Escritório dos robôs (opcional)

Na 08, cada equipe pode aparecer como um robozinho num escritório em pixel art: laranja para o líder (Claude), verde-água para o Codex, roxo para o Antigravity, azul com duas antenas para o OpenCode e cinza-azulado para os ajudantes. O `bspa.py equipe` abre o Codex ou o Antigravity numa janela própria, mostra o andamento em texto claro e avisa o escritório. O `bspa.py escritorio` avisa o líder e os ajudantes do Claude.

## Licença

Uso livre para fins pessoais, de estudo e sem fins lucrativos, com crédito ao autor. **Uso comercial proibido** sem autorização por escrito. Licença [CC BY-NC 4.0](LICENSE).

## Autor

Criada por **Evandro Tavares (Naoriky)**, engenheiro de IA e desenvolvedor full stack.

[Portfólio](https://portfolio.programer.site) · [LinkedIn](https://www.linkedin.com/in/evandro-tavares-154679330/) · [GitHub](https://github.com/Naoriky-VFX)

<sub>O escritório dos robôs é baseado no [habblaud](https://github.com/marmottajr/habblaud), de Márcio Junior, sob licença MIT.</sub>
