<p align="center">
  <img src="assets/bspa-08-equipes.png" alt="BSPA 08: o Claude com Opus lidera três equipes de IA (Claude, Codex e Antigravity), cada uma com seus subagentes, e faz a revisão final" width="100%" />
</p>

<h1 align="center">Família BSPA 5.0</h1>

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

São **oito metodologias**, de um agente sozinho até três IAs diferentes (Claude, Codex e Antigravity) coordenando suas próprias equipes. Cada uma pode rodar em **quatro categorias**: guiada ou autônoma, normal ou econômica.

Três regras valem em todas:

- **O líder é sempre o Claude Code com Opus.** Ele divide o trabalho, escolhe os plugins e integra o resultado.
- **Nenhuma IA entrega direto para você.** Antes da entrega, o Opus revisa o projeto inteiro, roda o teste completo e corrige o que estiver errado.
- **No modo autônomo, nada trava por falta de chave de API.** O agente faz todo o código, testa com simulação e só no fim entrega a lista das chaves que faltam.

<p align="center">
  <img src="assets/bspa-familia.png" alt="As oito metodologias agrupadas em: um agente (01 e 03), um agente com auditoria (02 e 04), equipe (05 e 06) e Multi-IA (07 e 08), mais as quatro categorias" width="100%" />
</p>

## As oito metodologias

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

As categorias mudam o comportamento de qualquer uma delas:

| Categoria | O que muda |
|---|---|
| **G** · Guiado | Mostra o plano e espera a sua aprovação antes de executar. |
| **GE** · Guiado Econômico | Igual ao guiado, gastando o mínimo de cota: scripts locais, saídas filtradas, resumos curtos. |
| **A** · Autônomo | Faz todo o código e toda a escrita sem perguntar. As chaves de API são pedidas só no fim. |
| **AE** · Autônomo Econômico | Autônomo com menos agentes ao mesmo tempo e resumos menores. |

## Qual usar no meu projeto?

O kit sugere um ponto de partida pelo tipo e tamanho do projeto. É só sugestão: **qualquer metodologia serve para qualquer projeto**.

| Projeto | Pequeno | Médio | Grande |
|---|---|---|---|
| Site ou landing page | 01 | 01 | 03 |
| Sistema web | 02 | 04 | 05 |
| SaaS | 04 | 05 | 08 |
| Dashboard | 02 | 02 | 04 |
| Bot de WhatsApp ou agente de IA | 04 | 06 | 08 |
| API, integração ou automação | 03 | 04 | 05 |
| App de celular, Windows ou extensão | 03 | 04 | 05 |
| Jogo | 04 | 05 | 08 |
| Sistema grande de empresa | 05 | 07 | 08 |

A tabela completa, com 16 tipos de projeto, está em [`kit/PROJETOS.md`](kit/PROJETOS.md).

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
python bspa.py sugerir                                  # lista os 16 tipos de projeto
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

## O que vem no kit

| Arquivo | Para quê |
|---|---|
| [`kit/BSPA_5_0.md`](kit/BSPA_5_0.md) | A instrução completa. Funciona sozinha. |
| [`kit/Seletor_BSPA_5_0.html`](kit/Seletor_BSPA_5_0.html) | Seletor visual, sem internet. |
| [`kit/bspa.py`](kit/bspa.py) | Ferramenta de terminal: sugerir, metodo, estado, resumo, contar, conectar. |
| [`kit/NUCLEO.md`](kit/NUCLEO.md) | Regras que valem em todas as metodologias. |
| [`kit/CATEGORIAS.md`](kit/CATEGORIAS.md) | As quatro categorias e os tetos de agentes. |
| [`kit/PROJETOS.md`](kit/PROJETOS.md) | Os 16 tipos de projeto e a metodologia de partida. |
| [`kit/metodos/`](kit/metodos) | Uma ficha por metodologia (01 a 08). |
| [`kit/plugins.json`](kit/plugins.json) | 69 plugins com origem e tipo de chave, para o Claude escolher. |
| [`kit/CHECKPOINT.modelo.md`](kit/CHECKPOINT.modelo.md) e [`kit/TAREFA.modelo.md`](kit/TAREFA.modelo.md) | Modelos para retomar projetos longos e delegar tarefas. |
| [`docs/Familia_BSPA_Metodologias_v5_0.pdf`](docs/Familia_BSPA_Metodologias_v5_0.pdf) | Manual completo, com todas as metodologias explicadas. |

## Requisitos

- **Claude Code** com o modelo Opus (confira com `/model`). O kit não troca o modelo nem instala nada sozinho.
- **Python 3.9+** para o `bspa.py`.
- Para a 07 e a 08: **Codex** e **Antigravity** instalados. O `bspa.py conectar` encontra os dois, inclusive o Codex que vem dentro da extensão do VS Code.

## Privacidade

O `bspa.py resumo` esconde o valor de senhas e chaves nos logs, mas essa proteção é parcial: revise antes de compartilhar qualquer log. Nenhum comando do kit envia dados para fora, a não ser o `conectar --provar`, e só quando você pede.

## Licença

Uso livre para fins pessoais, de estudo e sem fins lucrativos, com crédito ao autor. **Uso comercial proibido** sem autorização por escrito. Licença [CC BY-NC 4.0](LICENSE).

## Autor

Criada por **Evandro Tavares (Naoriky)**, engenheiro de IA e desenvolvedor full stack.

[Portfólio](https://portfolio.programer.site) · [LinkedIn](https://www.linkedin.com/in/evandro-tavares-154679330/) · [GitHub](https://github.com/Naoriky-VFX)
