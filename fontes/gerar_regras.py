# Gera regras.json e PROJETOS.md da BSPA 5.0 (fonte única dos dados).
import json, sys
from pathlib import Path

KIT = Path(sys.argv[1])

methods = [
 {"name": "BSPA", "short": "Guiado", "desc": "Um agente. Você aprova o plano antes da execução.",
  "prompt": "Apresente uma especificação breve e um plano verificável. Aguarde a aprovação do plano. Execute o que foi aprovado, teste o fluxo principal e informe o resultado observado."},
 {"name": "BSPA+", "short": "Guiado com auditoria", "desc": "Um agente nas sete fases. Você aprova a especificação e o plano. O agente audita a entrega.",
  "prompt": "Siga as sete fases. Obtenha aprovação da especificação e do plano. Relacione cada requisito à sua evidência. Corrija falhas graves e confirme as correções antes da entrega."},
 {"name": "BSPA PLUS", "short": "Autônomo essencial", "desc": "Um agente decide os detalhes, faz tudo sem perguntar e testa o resultado principal.",
  "prompt": "Trabalhe sozinho. Registre as premissas, faça um plano curto e execute sem consultas. Valide o uso principal, corrija falhas e entregue evidências objetivas."},
 {"name": "BSPA+ PLUS", "short": "Autônomo com auditoria", "desc": "Um agente conduz as sete fases sem perguntar e mantém registros de retomada.",
  "prompt": "Conduza sozinho as sete fases, sem aprovações. Atualize o registro a cada fase. Audite os critérios, corrija falhas graves e reveja a hipótese após três tentativas sem progresso."},
 {"name": "BSPA-OM PLUS", "short": "Equipe especializada", "desc": "Um coordenador divide o trabalho entre especialistas e organiza a revisão cruzada.",
  "prompt": "Coordene especialistas conforme a necessidade. Divida tarefas independentes, defina responsáveis e contratos, faça revisão cruzada e valide a entrega integrada."},
 {"name": "BSPA-OM PLUS+", "short": "Equipe com controle de consumo", "desc": "Equipe de um a três agentes ativos, contando o coordenador.",
  "prompt": "Comece sozinho. Respeite o teto global de três agentes ativos, incluindo quem coordena. Compartilhe só o necessário, reúse evidências válidas e mantenha os testes essenciais."},
 {"name": "BSPA-OM PLUS+ MULTI-IA", "short": "Coordenação entre IAs", "desc": "Claude lidera até três agentes no total (Claude, Codex, Antigravity), em um único nível, sem subagentes.",
  "prompt": "Conduza uma equipe direta com Claude Code na liderança. Use até três agentes ativos no total, sem equipes internas. Siga a categoria escolhida e teste a integração.",
  "ias": ["Claude", "Codex", "Antigravity"], "subs": False},
 {"name": "BSPA-OM PLUS+ MULTI-IA+", "short": "Coordenação de três equipes", "desc": "Claude lidera três equipes: a dele, a do Codex e a do Antigravity, cada uma com seus subagentes.",
  "prompt": "Mantenha Claude como líder global e local. Codex e Antigravity coordenam só seus próprios subagentes. Respeite o teto da categoria, isole a escrita e valide as três entregas.",
  "ias": ["Claude", "Codex", "Antigravity"], "subs": True},
 # 18/12/2026 (dono): equipes novas. Mesmo molde da 07 (sem subagentes) e da 08 (cada IA com seus subagentes).
 {"name": "BSPA-OM PLUS+ DUO", "short": "Claude e Antigravity", "desc": "Claude lidera o Antigravity: dois agentes no total, um nível só, sem subagentes.",
  "prompt": "Conduza uma dupla com Claude Code na liderança e o Antigravity como executor. Use no máximo dois agentes ativos, sem subagentes. O Antigravity recebe tarefas fechadas, com área de escrita só dele, e o Claude confere antes de aceitar. Siga a categoria escolhida e teste a integração.",
  "ias": ["Claude", "Antigravity"], "subs": False},
 {"name": "BSPA-OM PLUS+ DUO+", "short": "Duas equipes: Claude e Antigravity", "desc": "Claude lidera duas equipes: a dele e a do Antigravity, cada uma com seus subagentes.",
  "prompt": "Mantenha Claude como líder global e local. O Antigravity coordena só os próprios subagentes. Respeite o teto da categoria, isole a escrita e valide as duas entregas.",
  "ias": ["Claude", "Antigravity"], "subs": True},
 {"name": "BSPA-OM PLUS+ MULTI-IA OC", "short": "Claude, Antigravity e OpenCode", "desc": "Claude lidera Antigravity e OpenCode diretamente: até três agentes no total, sem subagentes.",
  "prompt": "Conduza uma equipe direta com Claude Code na liderança, Antigravity e OpenCode como executores. Use até três agentes ativos no total, sem subagentes. Cada um recebe tarefas fechadas, com área de escrita própria, e o Claude confere antes de aceitar. Siga a categoria escolhida e teste a integração.",
  "ias": ["Claude", "Antigravity", "OpenCode"], "subs": False},
 {"name": "BSPA-OM PLUS+ MULTI-IA+ OC", "short": "Três equipes: Claude, Antigravity e OpenCode", "desc": "Claude lidera três equipes: a dele, a do Antigravity e a do OpenCode, cada uma com seus subagentes.",
  "prompt": "Mantenha Claude como líder global e local. Antigravity e OpenCode coordenam só os próprios subagentes. Respeite o teto da categoria, isole a escrita e valide as três entregas.",
  "ias": ["Claude", "Antigravity", "OpenCode"], "subs": True},
]

# Categorias: G guiado, GE guiado econômico, A autônomo, AE autônomo econômico.
# Para cada método: qual método+categoria a escolha vira (o padrão do dono: 01/03 e 02/04 são pares,
# 05 é a equipe e 06 a equipe econômica, 07/08 têm as quatro).
categories = {
 "G":  {"name": "Guiado", "policy": "Apresente o plano e aguarde minha aprovação antes de executar. Aproveite aprovações já válidas. Consulte de novo só se o escopo mudar."},
 "GE": {"name": "Guiado Econômico", "policy": "Apresente o plano e aguarde aprovação. Na execução, comece com o mínimo, use scripts locais, filtre saídas e evite reler o que já foi lido. Preserve os testes obrigatórios."},
 "A":  {"name": "Autônomo", "policy": "Decida os detalhes técnicos, delegue só tarefas independentes e corrija falhas dentro do escopo, sem consultas."},
 "AE": {"name": "Autônomo Econômico", "policy": "Trabalhe com o menor grupo útil. Aumente a equipe só se compensar. Use scripts locais, filtre saídas e preserve os testes obrigatórios."},
}
route = {
 "01": {"G": "01", "GE": "01", "A": "03", "AE": "03"},
 "02": {"G": "02", "GE": "02", "A": "04", "AE": "04"},
 "03": {"G": "01", "GE": "01", "A": "03", "AE": "03"},
 "04": {"G": "02", "GE": "02", "A": "04", "AE": "04"},
 "05": {"A": "05", "AE": "06"},
 "06": {"A": "05", "AE": "06"},
 "07": {"G": "07", "GE": "07", "A": "07", "AE": "07"},
 "08": {"G": "08", "GE": "08", "A": "08", "AE": "08"},
 "09": {"G": "09", "GE": "09", "A": "09", "AE": "09"},
 "10": {"G": "10", "GE": "10", "A": "10", "AE": "10"},
 "11": {"G": "11", "GE": "11", "A": "11", "AE": "11"},
 "12": {"G": "12", "GE": "12", "A": "12", "AE": "12"},
}
# Categoria que já vem marcada quando a metodologia é escolhida (09 a 12: autônomo econômico, pedido do dono).
default_cat = {"09": "AE", "10": "AE", "11": "AE", "12": "AE"}
mode_of = {"G": "N", "GE": "N", "A": "A", "AE": "E"}  # nome antigo (4.0) dos modos da 07/08

autonomy = ("Autonomia total: faça todo o código e toda a escrita sem me perguntar nada até o fim. "
            "Chave de API ou conta não trava o trabalho: deixe o lugar de cada chave marcado (.env.example), "
            "teste com simulação onde ela faltar e, só no fim, entregue a lista 'chaves que faltam' "
            "(qual, para quê, onde pegar, onde colar). Nenhuma pergunta no meio, nem para o Fable "
            "(ele tem autonomia total). Antes de começar, se o risco de pausa por cota for médio ou alto, "
            "pergunte sim ou não (sim = começa; não = começa sozinho quando a cota renovar).")

leader = ("Liderança: Claude Code com Opus, sempre. Confira o modelo real com /model. Não troque de modelo sozinho. "
          "Fable, a reserva do Opus, com autonomia total (sem limite de entradas e sem pedir minha permissão): erro grave "
          "(teste que passava e quebrou, arquivo de outra área apagado ou sobrescrito, contrato violado, equipe parada ou em "
          "loop, a mesma tarefa falhando de novo, ou você não consegue resolver) faz o Fable entrar na hora; erro comum deixa o "
          "Fable em alerta, e ele entra se afetar o projeto ou se repetir (com o kit: python bspa.py fable alertar --pasta . "
          "--erro CÓDIGO --motivo \"o que aconteceu\"). O Fable avalia o projeto e a equipe, acha onde quebrou e por quê, "
          "recupera, reorganiza a equipe, grava .bspa/orientacao-fable.md e devolve; enquanto isso, não lance tarefas; depois, "
          "leia a orientação antes de continuar. Em silêncio: só uma linha quando ele entra e quando devolve. Registre no CHECKPOINT.")

final_review = ("Revisão final do Opus, sempre: antes dela, rode o garantir por script (com o kit: python bspa.py garantir "
                "--pasta .) e leia o relatório em .bspa/garantir/. Estude o projeto inteiro (inclusive o que as outras IAs e os subagentes "
                "fizeram), confira cada requisito pelo teste de pronto gravado antes do código (testes primeiro, 5.8; com o kit: "
                "python bspa.py pronto criar --tarefa-id N, ou geral no agente único), rode o teste completo como o usuário usaria, corrija ou devolva o que "
                "estiver errado e repita o teste. Só então entregue: o que foi feito, o que foi testado, o que ficou sem "
                "teste, plugins usados e a lista de chaves que faltam.")

plugins_rule = ("Plugins: quem decide é a Claude (líder). Leia plugins.json, pegue só os do tipo do projeto (mais Qualidade, "
                "Segurança e Automação), prefira os revisados e com mais estrelas, instale só no escopo da pasta do projeto, "
                "teste e descarte o que não servir. Nos multi-IA, diga às outras IAs da equipe (Codex, Antigravity, OpenCode) "
                "quais conectores MCP cada uma pode usar; elas não instalam nada sozinhas. Nunca crie conta, compre crédito ou suba de plano. Plugin que "
                "precisa de chave entra igual: a chave vai para a lista do fim.")

topics = [
 ["web", "Interface web", "site|web|frontend|layout|css|navegador|portal|interface|html|landing",
  "Web / visual: frontend-design ou Design. Teste no navegador com playwright."],
 ["dados", "Dados e gráficos", "dashboard|indicadores|grafico|mapa|painel|visualizacao|relatorio",
  "Dados / dashboard: dataviz. Confira os dados de origem, os totais e o resultado visual."],
 ["banco", "Banco de dados", "banco|sql|postgres|mysql|sqlite|supabase|firebase|mongo|prisma|tabela",
  "Banco de dados: supabase, neon, firebase, MongoDB Atlas ou Prisma, conforme o banco do projeto. Prefira banco local para testes."],
 ["teste", "Testes e revisão", "auditor|qualidade|teste|revis|bug|erro|falha",
  "Qualidade: code-review, pr-review-toolkit. Navegador: playwright ou Cypress. Prefira os testes existentes."],
 ["android", "Celular", "apk|android|mobile|flutter|dart|expo|celular",
  "Celular: Dart and Flutter ou expo. Confirme o dispositivo ou emulador disponível."],
 ["busca", "Código extenso", "monorepo|refator|referencias|varios arquivos|repositorio grande|codigo extenso|muitos arquivos",
  "Código grande: serena e o LSP da linguagem. Comece por Git e ripgrep."],
 ["api", "APIs e serviços", "gemini|openai|api|google cloud|sdk|integracao|n8n|webhook",
  "Documentação: context7 ou microsoft-docs. Consulte a documentação do fornecedor envolvido."],
 ["pesquisa", "Pesquisa web", "pesquisa|pesquisar|internet|scrap|noticia|buscar na web",
  "Pesquisa web: Exa ou firecrawl (funcionam sem chave, com limite); Tavily com chave."],
 ["video", "Vídeo", "video|corte|cortes|montagem|shorts|reels|edicao|legenda",
  "Vídeo: ffmpeg-skill, auto-editor e lossless-cut para cortes; Remotion, hyperframes ou OpenMontage para montagem. Leia o README dos não revisados antes de instalar."],
 ["docs", "Documentos", "pdf|docx|planilha|xlsx|apresentacao|pptx|documento|contrato",
  "Documentos: document-skills (PDF, Word, Excel, PowerPoint)."],
 ["jogo", "Jogos", "jogo|game|unity|unreal|godot",
  "Jogos: Unity ou Unreal Engine Skills, conforme o motor."],
 ["publicar", "Publicar e monitorar", "deploy|publicar|hospedar|vercel|cloudflare|producao|monitorar|sentry",
  "Publicar: Vercel, Cloudflare ou aws-amplify. Erros e uso: sentry ou posthog. Publique só com autorização."],
 ["pagamento", "Pagamentos", "pagamento|cobranca|assinatura|stripe|checkout|plano pago",
  "Pagamentos: Stripe (modo de teste até a autorização)."],
 ["ia", "Testes de IA", "agente|llm|prompt|bot|chatbot|ia|inteligencia artificial",
  "Testes de IA: DeepEval para medir respostas do modelo."],
 ["economia", "Contexto e logs", "contexto|logs?|token|cota|memoria|projeto grande",
  "Economia: filtre logs com 'bspa.py resumo', use session-report e hookify. Não envie log inteiro ao modelo."],
 ["planejamento", "Automação", "automacao|processo|planejamento|plugins?|hooks|rotina",
  "Automação: superpowers, commit-commands, skill-creator. Mantenha um só plano."],
]

# Tipos de projeto: [id, nome, exemplo, indicado por tamanho (pequeno, medio, grande), motivo, assuntos, chaves típicas]
projects = [
 ["site", "Site ou landing page", "página de empresa, portfólio, página de vendas", ["01", "01", "03"],
  "Escopo curto e visual: um agente resolve; o guiado deixa você aprovar o visual antes.", ["web", "publicar"], "geralmente nenhuma; conta de hospedagem para publicar"],
 ["webapp", "Sistema web", "cadastro, agenda, controle interno com login", ["02", "04", "05"],
  "Tem regras e dados: as sete fases com auditoria evitam requisito esquecido.", ["web", "banco", "teste"], "banco de dados na nuvem, se houver"],
 ["saas", "SaaS", "sistema por assinatura com login, planos e cobrança", ["04", "05", "08"],
  "Várias frentes (tela, servidor, banco, cobrança, segurança) pedem equipe com revisão cruzada.", ["web", "banco", "pagamento", "teste", "publicar"], "Stripe, banco na nuvem, hospedagem, e-mail"],
 ["dashboard", "Dashboard", "painel de indicadores, gráficos, relatórios", ["02", "02", "04"],
  "Os números precisam bater com a origem: a auditoria confere cada indicador.", ["dados", "web", "banco"], "acesso à fonte dos dados"],
 ["admin", "Painel administrativo", "painel para gerenciar um bot, loja ou sistema", ["02", "04", "05"],
  "Lê e grava dados reais: o registro por fase permite retomar sem perder nada.", ["web", "banco", "teste"], "acesso ao sistema gerenciado"],
 ["bot", "Bot de WhatsApp ou agente de IA", "atendente, assistente, bot de grupo com painel", ["04", "06", "08"],
  "Ponte, cérebro, memória e painel são frentes separadas; a 06 faz equipe sem estourar a cota.", ["ia", "api", "banco", "teste"], "chave do modelo de IA (Claude, Gemini, OpenAI), número do WhatsApp"],
 ["api", "API, integração ou automação", "API REST, webhook, fluxo no n8n, robô de rotina", ["03", "04", "05"],
  "Entrada e saída bem definidas: um agente autônomo testa cada rota.", ["api", "teste", "planejamento"], "chaves dos serviços integrados"],
 ["android", "App de celular", "app Android, Flutter ou Expo", ["03", "04", "05"],
  "Precisa compilar e rodar no aparelho: registro por fase ajuda a retomar o build.", ["android", "teste"], "conta de desenvolvedor só para publicar na loja"],
 ["desktop", "App Windows ou desktop", "programa instalável, ferramenta local", ["03", "04", "05"],
  "Roda na máquina do usuário: o teste como usuário real é o critério principal.", ["teste", "planejamento"], "geralmente nenhuma"],
 ["extensao", "Extensão ou ferramenta de programação", "extensão do VS Code, CLI, plugin", ["03", "04", "05"],
  "Depende da API da ferramenta: documentação oficial e testes da extensão.", ["api", "busca", "teste"], "conta de publicação no marketplace, só para publicar"],
 ["banco", "Banco de dados e dados", "modelagem, migração, importação, limpeza de dados", ["02", "02", "04"],
  "Mexer em dados é difícil de desfazer: aprovação do plano e auditoria antes de executar.", ["banco", "dados"], "acesso ao banco"],
 ["video", "Vídeo", "cortes automáticos, montagem, legendas, shorts", ["03", "03", "06"],
  "Processamento em lote: autonomia com controle de consumo.", ["video"], "opcional: Gemini, OpenAI ou ElevenLabs para voz e legenda"],
 ["docs", "Documentos e apresentações", "PDF, apostila, planilha, apresentação", ["01", "03", "04"],
  "Entrega visual que você quer ver antes: guiado no pequeno, autônomo no grande.", ["docs"], "nenhuma"],
 ["jogo", "Jogo", "jogo 2D/3D, servidor de jogo", ["04", "05", "08"],
  "Arte, regras, servidor e testes são frentes separadas.", ["jogo", "teste"], "nenhuma para começar"],
 ["manutencao", "Correção ou melhoria em projeto existente", "bug, refatoração, nova função num sistema que já existe", ["02", "04", "05"],
  "Já existe código em produção: auditoria e teste antes e depois.", ["busca", "teste"], "as que o projeto já usa"],
 ["grande", "Sistema grande de empresa", "vários módulos, várias equipes, muitos arquivos", ["05", "07", "08"],
  "Volume grande: várias IAs em paralelo, Claude no comando e revisão final do Opus.", ["busca", "teste", "economia"], "as de cada módulo"],
 # 5.0.1: mais tipos, para ficar claro que a família serve para quase tudo
 ["loja", "Loja virtual (e-commerce)", "catálogo, carrinho, pagamento, frete", ["04", "05", "08"],
  "Produto, estoque, pagamento e entrega precisam bater: equipe com revisão cruzada.", ["web", "banco", "pagamento", "teste", "publicar"], "Stripe ou Mercado Pago, frete, hospedagem"],
 ["marketplace", "Marketplace", "vários vendedores, comissão, avaliações", ["05", "07", "08"],
  "Muitos tipos de usuário e dinheiro passando por vários lados: várias frentes em paralelo.", ["web", "banco", "pagamento", "teste", "publicar"], "pagamento com repasse, hospedagem, e-mail"],
 ["crm", "CRM e funil de vendas", "clientes, contatos, etapas de venda, lembretes", ["02", "04", "05"],
  "Dados de clientes e regras de funil: a auditoria confere cada etapa.", ["web", "banco", "teste"], "e-mail ou WhatsApp, se integrar"],
 ["erp", "ERP ou gestão de empresa", "estoque, financeiro, compras, notas", ["04", "05", "08"],
  "Módulos que dependem uns dos outros: equipe e teste integrado.", ["web", "banco", "dados", "teste"], "as de cada módulo (nota fiscal, banco, e-mail)"],
 ["agenda", "Sistema de agendamento", "clínica, salão, aulas, reservas", ["02", "04", "05"],
  "Horários e conflitos de agenda: requisitos claros e auditoria.", ["web", "banco", "api", "teste"], "Google Agenda, WhatsApp ou e-mail, se integrar"],
 ["cursos", "Plataforma de cursos", "aulas, alunos, progresso, certificados", ["04", "05", "08"],
  "Vídeo, pagamento e área do aluno são frentes separadas.", ["web", "banco", "pagamento", "video"], "pagamento, hospedagem de vídeo"],
 ["rag", "Base de conhecimento com IA", "IA que responde com base nos seus documentos", ["04", "06", "08"],
  "Ler, dividir, indexar e responder são etapas separadas: rendem com equipe.", ["ia", "dados", "busca", "banco"], "chave do modelo de IA e de embeddings"],
 ["mcp", "Servidor MCP, plugin ou skill de IA", "ferramenta nova para o Claude, Codex ou outra IA", ["03", "04", "05"],
  "Entrada e saída definidas pelo protocolo: um agente autônomo testa cada ferramenta.", ["ia", "api", "teste"], "as do serviço conectado"],
 ["ml", "Treino ou ajuste de modelo de IA", "classificador, ajuste fino, avaliação de modelo", ["02", "04", "06"],
  "Experimento caro: plano aprovado e consumo controlado.", ["ia", "dados", "economia"], "GPU na nuvem, se precisar"],
 ["voz", "Agente de voz ou telefone", "atendente que fala, URA, assistente por áudio", ["04", "06", "08"],
  "Voz, cérebro e integração com telefone são frentes separadas.", ["ia", "api", "teste"], "voz (ElevenLabs ou OpenAI) e telefonia"],
 ["chatsite", "Chat de atendimento no site", "assistente de IA no canto do site", ["03", "04", "06"],
  "Escopo fechado: um agente faz e testa as conversas.", ["ia", "web", "api"], "chave do modelo de IA"],
 ["coleta", "Coleta de dados de sites", "preços, notícias, catálogos (respeitando os termos do site)", ["03", "04", "06"],
  "Muitas páginas e repetição: autonomia com scripts e consumo controlado.", ["dados", "busca", "api"], "API de coleta ou proxy, se o site exigir"],
 ["pipeline", "Pipeline de dados (ETL)", "buscar, limpar e gravar dados sozinho, em rotina", ["02", "04", "05"],
  "Dado errado se espalha: auditoria de cada etapa do fluxo.", ["dados", "banco", "teste"], "acesso às fontes e ao destino"],
 ["relatorio", "Relatório ou análise de dados", "análise de planilhas, indicadores, estudo", ["02", "02", "04"],
  "Os números precisam ser conferidos com a origem.", ["dados", "docs"], "acesso aos dados"],
 ["planilha", "Planilhas e automação de escritório", "planilhas inteligentes, macros, relatórios automáticos", ["01", "03", "04"],
  "Entrega que você quer ver: guiado no pequeno, autônomo no grande.", ["docs", "dados", "planejamento"], "Google ou Microsoft, se integrar"],
 ["infra", "Servidor, Docker e publicação automática", "deploy, CI/CD, monitoramento, backup", ["02", "04", "05"],
  "Mexe no que está no ar: plano aprovado e teste antes e depois.", ["publicar", "teste", "planejamento"], "acesso ao servidor ou à nuvem"],
 ["seguranca", "Auditoria de segurança do próprio sistema", "revisão de código, senhas, permissões, dependências", ["02", "04", "05"],
  "Só no seu sistema e com autorização: auditoria item por item.", ["busca", "teste"], "nenhuma; acesso apenas ao próprio sistema"],
 ["migracao", "Migração de sistema antigo", "trocar tecnologia, banco ou servidor sem perder dados", ["02", "04", "07"],
  "Difícil de desfazer: plano aprovado, cópia de segurança e conferência dos dados.", ["banco", "busca", "teste"], "acesso ao sistema antigo e ao novo"],
 ["refatoracao", "Refatoração grande de código", "organizar, modernizar ou dividir um código grande", ["04", "05", "07"],
  "Muitos arquivos com o mesmo objetivo: equipe com áreas separadas e testes.", ["busca", "teste", "economia"], "as que o projeto já usa"],
 ["iot", "Automação residencial e dispositivos (IoT)", "sensores, casa inteligente, painel de dispositivos", ["03", "04", "05"],
  "Software e dispositivo precisam conversar: teste com o aparelho real.", ["api", "teste"], "conta da plataforma dos dispositivos"],
 ["design", "Design system e identidade visual", "cores, componentes, padrão de telas", ["01", "03", "05"],
  "Visual que você aprova: guiado no pequeno; equipe no grande.", ["web", "docs"], "nenhuma"],
 ["pesquisa", "Pesquisa e relatório técnico", "comparar ferramentas, estudar um assunto, levantar dados", ["01", "03", "04"],
  "Fontes e conclusões conferidas, com a data de cada informação.", ["pesquisa", "docs"], "opcional: Tavily ou Exa"],
 ["marketing", "Conteúdo e marketing", "posts, roteiros, campanhas, textos de site", ["01", "03", "06"],
  "Muitas peças parecidas: autonomia econômica no volume.", ["docs", "pesquisa", "video"], "redes sociais, só para publicar"],
 ["outro", "Outro (não está na lista)", "qualquer projeto que dê para dividir em tarefas e conferir", ["01", "04", "05"],
  "Sem tipo definido: a sugestão vem só do tamanho. A Metodologia BSPA serve para qualquer projeto.", ["teste"], "as que o projeto pedir"],
]

data = {
 "versao": "5.0",
 "categories": categories,
 "route": route,
 "default_cat": default_cat,
 "mode_of": mode_of,
 "scale": {"padrao": [60, 100, 180], "economico": [40, 70, 120]},
 "methods": methods,
 "projects": projects,
 "sizes": {"pequeno": "Pequeno", "medio": "Médio", "grande": "Grande"},
 "topics": topics,
 "autonomy": autonomy,
 "leader": leader,
 "final_review": final_review,
 "plugins_rule": plugins_rule,
 "multi_rule": ("Multi-IA, regras confirmadas no teste real: 1) o líder começa este projeto numa conversa nova, só dele, "
                "porque reler uma conversa longa a cada passo multiplica o gasto; 2) antes de soltar as equipes, mostre ao "
                "programador como o resultado vai ficar e o que fica de fora (ex.: imagens reais ou desenhadas) e só siga com o ok; "
                "3) abra cada equipe com python bspa.py equipe --ia NOME --tarefa @arquivo.md (a janela mostra o código mudando); "
                "4) conferência visual por prints: no máximo 2 rodadas por equipe; "
                "5) antes de soltar as equipes, crie e preencha o contrato (python bspa.py contrato criar --metodo NN --categoria CAT, áreas de cada equipe e "
                "pasta contratos/ só sua) e confira (contrato conferir); abra cada equipe com --tarefa-id N; mudança de contrato "
                "volta a você (contrato mudar --afeta EQUIPES sobe a versão, --afeta é obrigatório, 'nenhuma' de propósito; avise só as afetadas); arquivos gerais (package.json, CSS global, configuração) ficam na sua área; contrato compartilhados aponta o que uma equipe usa da outra e --mover leva para contratos/ sem edição; reprovado na revisão final: python bspa.py devolver --equipe NOME --tarefa-id N --falhou \"o que falhou\" e reabra a equipe na mesma tarefa; no fim rode contrato conferir e tarefas antes da revisão final; "
                "6) ao começar, rode python bspa.py retomar --checar --pasta .; numere as tarefas (cada equipe marca .bspa/itens-EQUIPE.json) e "
                "mantenha .bspa/lider.md atualizado (lider atualizar); equipe parada (energia, internet, cota, queda): retomar mostra o feito, "
                "o pela metade e o próximo passo; cota das equipes: python bspa.py cotas (80% atenção); com 90% ou mais (ou sem login) a "
                "IA fica FORA da divisão (0% do trabalho): siga com as outras, sem me avisar (fica no registro); o que era dela vai para elas com "
                "dividir --de NOME (por arquivo, item pela metade para uma só, contrato sobe a versão); ela volta quando a cota renovar; "
                "o Claude é o pilar: sem leitura atual ele é considerado disponível e nunca é substituído; guiado pede meu ok, autônomo "
                "aplica em silêncio (só no registro); sua cota em 85% (leitura real): registre a hora da volta, sem me avisar; em 90%: salve lider.md e uma foto das equipes e pause o "
                "projeto (lider cota N; aguardar-cota retoma numa conversa nova); se a cota acabar de repente, o líder interino do contrato "
                "só termina o planejado, junta as partes e roda o teste de integração (sem mudar o plano, sem dividir área nova, sem revisão "
                "final); o que está em arquivo não se perde, o raciocínio não gravado da IA se perde."),
 "opencode_rule": ("OpenCode: use sempre o DeepSeek V4.1 Flash grátis do OpenCode Zen (opencode/deepseek-v4.1-flash-free); "
                   "no plano OpenCode Go, opencode-go/deepseek-v4.1-flash. Troque de modelo só se eu pedir. "
                   "Para abrir a equipe: python bspa.py equipe --ia opencode (aceita --modelo)."),
}
(KIT / "regras.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")

# PROJETOS.md
num = lambda m: f"{m} {methods[int(m)-1]['name']}"
linhas = ["# Tipos de projeto | qual metodologia usar", "",
          "Qualquer metodologia serve para qualquer projeto. Esta tabela é o ponto de partida sugerido. "
          "O tamanho do projeto pesa mais que o tipo: no pequeno, a sugestão desce; no grande, sobe. "
          "Depois de escolher a metodologia, escolha a categoria (Guiado, Guiado Econômico, Autônomo, Autônomo Econômico).", "",
          "| Projeto | Exemplos | Pequeno | Médio | Grande | Por quê | Assuntos (plugins) | Chaves típicas (pedidas no fim) |",
          "|---|---|---|---|---|---|---|---|"]
tn = {t[0]: t[1] for t in topics}
for p in projects:
    linhas.append(f"| {p[1]} | {p[2]} | {num(p[3][0])} | {num(p[3][1])} | {num(p[3][2])} | {p[4]} | "
                  + ", ".join(tn[t] for t in p[5]) + f" | {p[6]} |")
linhas += ["", "Equipes de IAs: onde a tabela indica 07 ou 08 (Claude + Codex + Antigravity), troque pela equipe que você tem: "
           "09 ou 10 para Claude + Antigravity, 11 ou 12 para Claude + Antigravity + OpenCode. 07, 09 e 11 trabalham sem "
           "subagentes; 08, 10 e 12 dão a cada IA a sua equipe de subagentes."]
linhas += ["", "Os plugins de cada assunto estão em FERRAMENTAS.md e plugins.json. Quem escolhe e instala é a Claude, líder do projeto."]
(KIT / "PROJETOS.md").write_text("\n".join(linhas) + "\n", encoding="utf-8")
print("ok", len(projects), "projetos,", len(topics), "assuntos")

# PROJETOS.en.md (same table in English; names and examples come from projects.en.json)
EN = {
 "site": ("Short, visual scope: one agent handles it; guided lets you approve the look first.", "usually none; a hosting account to publish"),
 "webapp": ("Has rules and data: the seven phases with audit avoid forgotten requirements.", "cloud database, if any"),
 "saas": ("Many fronts (screens, server, database, billing, security) call for a team with cross-review.", "Stripe, cloud database, hosting, e-mail"),
 "dashboard": ("The numbers must match the source: the audit checks each indicator.", "access to the data source"),
 "admin": ("Reads and writes real data: the per-phase record lets you resume without losing anything.", "access to the managed system"),
 "bot": ("Bridge, brain, memory and panel are separate fronts; 06 builds a team without blowing the quota.", "AI model key (Claude, Gemini, OpenAI), WhatsApp number"),
 "api": ("Well-defined input and output: one autonomous agent tests each route.", "keys of the integrated services"),
 "android": ("It must compile and run on the device: the per-phase record helps resume the build.", "developer account only to publish in the store"),
 "desktop": ("Runs on the user's machine: testing as a real user is the main criterion.", "usually none"),
 "extensao": ("Depends on the tool's API: official documentation and extension tests.", "marketplace publisher account, only to publish"),
 "banco": ("Changing data is hard to undo: plan approval and audit before running.", "database access"),
 "video": ("Batch processing: autonomy with usage control.", "optional: Gemini, OpenAI or ElevenLabs for voice and subtitles"),
 "docs": ("A visual delivery you want to see first: guided when small, autonomous when large.", "none"),
 "jogo": ("Art, rules, server and tests are separate fronts.", "none to start"),
 "manutencao": ("There is code in production already: audit and test before and after.", "the ones the project already uses"),
 "grande": ("Large volume: several AIs in parallel, Claude in charge and the final review by Opus.", "the ones of each module"),
 "loja": ("Product, stock, payment and shipping must match: a team with cross-review.", "Stripe or Mercado Pago, shipping, hosting"),
 "marketplace": ("Many user types and money flowing several ways: many fronts in parallel.", "payment with split payouts, hosting, e-mail"),
 "crm": ("Customer data and funnel rules: the audit checks each stage.", "e-mail or WhatsApp, if integrated"),
 "erp": ("Modules that depend on each other: a team and an integrated test.", "the ones of each module (invoicing, bank, e-mail)"),
 "agenda": ("Time slots and booking conflicts: clear requirements and audit.", "Google Calendar, WhatsApp or e-mail, if integrated"),
 "cursos": ("Video, payment and the student area are separate fronts.", "payment, video hosting"),
 "rag": ("Reading, splitting, indexing and answering are separate steps: they pay off with a team.", "AI model and embeddings keys"),
 "mcp": ("Input and output defined by the protocol: one autonomous agent tests each tool.", "the ones of the connected service"),
 "ml": ("Expensive experiments: approved plan and controlled usage.", "cloud GPU, if needed"),
 "voz": ("Voice, brain and phone integration are separate fronts.", "voice (ElevenLabs or OpenAI) and telephony"),
 "chatsite": ("Closed scope: one agent builds and tests the conversations.", "AI model key"),
 "coleta": ("Many pages and repetition: autonomy with scripts and controlled usage.", "scraping API or proxy, if the site requires it"),
 "pipeline": ("Bad data spreads: audit of every step of the flow.", "access to the sources and the destination"),
 "relatorio": ("The numbers must be checked against the source.", "data access"),
 "planilha": ("A delivery you want to see: guided when small, autonomous when large.", "Google or Microsoft, if integrated"),
 "infra": ("It touches what is live: approved plan and tests before and after.", "server or cloud access"),
 "seguranca": ("Only on your own system and with permission: audit item by item.", "none; access only to your own system"),
 "migracao": ("Hard to undo: approved plan, backup and data check.", "access to the old and the new system"),
 "refatoracao": ("Many files with the same goal: a team with separate areas and tests.", "the ones the project already uses"),
 "iot": ("Software and device must talk: test with the real device.", "device platform account"),
 "design": ("A look you approve: guided when small; a team when large.", "none"),
 "pesquisa": ("Sources and conclusions checked, with the date of each piece of information.", "optional: Tavily or Exa"),
 "marketing": ("Many similar pieces: economy autonomy for the volume.", "social networks, only to publish"),
 "outro": ("No defined type: the suggestion comes from the size only. The BSPA Methodology works for any project.", "whatever the project needs"),
}
TOPICOS_EN = {"web": "Web interface", "dados": "Data and charts", "banco": "Database", "teste": "Tests and review",
              "android": "Mobile", "busca": "Large codebase", "api": "APIs and services", "pesquisa": "Web research",
              "video": "Video", "docs": "Documents", "jogo": "Games", "publicar": "Publish and monitor",
              "pagamento": "Payments", "ia": "AI tests", "economia": "Context and logs", "planejamento": "Automation"}
nomes_en = json.loads((KIT / "projects.en.json").read_text(encoding="utf-8"))
num_en = lambda m: f"{m} {methods[int(m)-1]['name'].replace('MULTI-IA', 'MULTI-AI')}"
falta = [p[0] for p in projects if p[0] not in EN or p[0] not in nomes_en]
assert not falta, f"faltam em inglês: {falta}"
linhas = ["# Project types | which methodology to use", "",
          "Any methodology works for any project. This table is the suggested starting point. "
          "Project size weighs more than type: when small, the suggestion goes down; when large, it goes up. "
          "After choosing the methodology, choose the category (Guided, Guided Economy, Autonomous, Autonomous Economy). "
          "Portuguese version: [PROJETOS.md](PROJETOS.md).", "",
          "| Project | Examples | Small | Medium | Large | Why | Subjects (plugins) | Typical keys (asked at the end) |",
          "|---|---|---|---|---|---|---|---|"]
for p in projects:
    nome, ex = nomes_en[p[0]][0], nomes_en[p[0]][1]
    linhas.append(f"| {nome} | {ex} | {num_en(p[3][0])} | {num_en(p[3][1])} | {num_en(p[3][2])} | {EN[p[0]][0]} | "
                  + ", ".join(TOPICOS_EN[t] for t in p[5]) + f" | {EN[p[0]][1]} |")
linhas += ["", "AI teams: where the table says 07 or 08 (Claude + Codex + Antigravity), switch to the team you have: "
           "09 or 10 for Claude + Antigravity, 11 or 12 for Claude + Antigravity + OpenCode. 07, 09 and 11 work without "
           "subagents; 08, 10 and 12 give each AI its own team of subagents."]
linhas += ["", "The plugins for each subject are in FERRAMENTAS.en.md and plugins.json. Claude, the project leader, picks and installs them."]
(KIT / "PROJETOS.en.md").write_text("\n".join(linhas) + "\n", encoding="utf-8")
print("ok PROJETOS.en.md")

# regras.json "en": the same data in English, used by the Selector's EN mode (and by bspa.py --en).
import re as _re
_ferr = (KIT / "FERRAMENTAS.en.md").read_text(encoding="utf-8")
DICA_EN = {m.group(2): m.group(3).strip() for m in _re.finditer(r"^- \*\*(.+?)\*\* \(`(\w+)`\) \| (.+)$", _ferr, _re.M)}
REGEX_EN = {"web": "website|landing|page|browser|ui", "dados": "chart|graph|kpi|metrics|report|analytics",
            "banco": "database|db|table", "teste": "test|review|quality|audit", "android": "mobile|app store|ios",
            "busca": "refactor|large codebase|many files|legacy", "api": "integration|automation|rest",
            "pesquisa": "research|search the web|scraping|news", "video": "video|clip|editing|subtitle|shorts",
            "docs": "document|spreadsheet|slides|presentation|word|excel", "jogo": "game", "publicar": "deploy|hosting|publish|production|monitor",
            "pagamento": "payment|billing|subscription|checkout", "ia": "agent|ai|chatbot|llm|prompt",
            "economia": "context|logs?|tokens?|quota|memory", "planejamento": "automation|workflow|plugins?|hooks|routine"}
METODOS_EN = [
 ("Guided", "One agent. You approve the plan before it runs.",
  "Present a short specification and a verifiable plan. Wait for the plan to be approved. Carry out what was approved, test the main flow and report the observed result."),
 ("Guided with audit", "One agent through the seven phases. You approve the specification and the plan. The agent audits the delivery.",
  "Follow the seven phases. Get approval for the specification and the plan. Link each requirement to its evidence. Fix serious failures and confirm the fixes before delivery."),
 ("Autonomous essentials", "One agent decides the details, does everything without asking and tests the main result.",
  "Work alone. Record the assumptions, make a short plan and carry it out without asking. Validate the main use, fix failures and deliver objective evidence."),
 ("Autonomous with audit", "One agent runs the seven phases without asking and keeps resume records.",
  "Run the seven phases alone, without approvals. Update the record at each phase. Audit the criteria, fix serious failures and revisit the hypothesis after three attempts without progress."),
 ("Specialist team", "A coordinator splits the work among specialists and organizes cross-review.",
  "Coordinate specialists as needed. Split independent tasks, define owners and contracts, run cross-review and validate the integrated delivery."),
 ("Team with usage control", "A team of one to three active agents, counting the coordinator.",
  "Start alone. Respect the global cap of three active agents, including the coordinator. Share only what is needed, reuse valid evidence and keep the essential tests."),
 ("Coordination across AIs", "Claude leads up to three agents in total (Claude, Codex, Antigravity), on a single level, without subagents.",
  "Run a direct team with Claude Code in the lead. Use up to three active agents in total, without inner teams. Follow the chosen category and test the integration."),
 ("Coordination of three teams", "Claude leads three teams: its own, Codex's and Antigravity's, each with its own subagents.",
  "Keep Claude as global and local leader. Codex and Antigravity coordinate only their own subagents. Respect the category cap, isolate writing and validate the three deliveries."),
 ("Claude and Antigravity", "Claude leads Antigravity: two agents in total, a single level, no subagents.",
  "Run a pair with Claude Code in the lead and Antigravity as executor. Use at most two active agents, without subagents. Antigravity receives closed tasks with a writing area of its own, and Claude checks before accepting. Follow the chosen category and test the integration."),
 ("Two teams: Claude and Antigravity", "Claude leads two teams: its own and Antigravity's, each with its own subagents.",
  "Keep Claude as global and local leader. Antigravity coordinates only its own subagents. Respect the category cap, isolate writing and validate the two deliveries."),
 ("Claude, Antigravity and OpenCode", "Claude leads Antigravity and OpenCode directly: up to three agents in total, no subagents.",
  "Run a direct team with Claude Code in the lead, Antigravity and OpenCode as executors. Use up to three active agents in total, without subagents. Each one receives closed tasks with its own writing area, and Claude checks before accepting. Follow the chosen category and test the integration."),
 ("Three teams: Claude, Antigravity and OpenCode", "Claude leads three teams: its own, Antigravity's and OpenCode's, each with its own subagents.",
  "Keep Claude as global and local leader. Antigravity and OpenCode coordinate only their own subagents. Respect the category cap, isolate writing and validate the three deliveries."),
]
assert len(METODOS_EN) == len(methods)
falta_dica = [t[0] for t in topics if t[0] not in DICA_EN]
assert not falta_dica, f"FERRAMENTAS.en.md sem: {falta_dica}"
data["en"] = {
 "categories": {
  "G":  {"name": "Guided", "policy": "Present the plan and wait for my approval before running it. Reuse approvals that are still valid. Ask again only if the scope changes."},
  "GE": {"name": "Guided Economy", "policy": "Present the plan and wait for approval. When running, start with the minimum, use local scripts, filter output and avoid rereading what was already read. Keep the required tests."},
  "A":  {"name": "Autonomous", "policy": "Decide the technical details, delegate only independent tasks and fix failures within scope, without asking."},
  "AE": {"name": "Autonomous Economy", "policy": "Work with the smallest useful group. Grow the team only if it pays off. Use local scripts, filter output and keep the required tests."},
 },
 "sizes": {"pequeno": "Small", "medio": "Medium", "grande": "Large"},
 "methods": [dict(m, name=m["name"].replace("MULTI-IA", "MULTI-AI"), short=e[0], desc=e[1], prompt=e[2]) for m, e in zip(methods, METODOS_EN)],
 "projects": [[p[0], nomes_en[p[0]][0], nomes_en[p[0]][1], p[3], EN[p[0]][0], p[5], EN[p[0]][1]] for p in projects],
 "topics": [[t[0], TOPICOS_EN[t[0]], t[2] + "|" + REGEX_EN[t[0]], DICA_EN[t[0]]] for t in topics],
 "autonomy": ("Full autonomy: write all the code and all the text without asking me anything until the end. "
              "An API key or account never blocks the work: mark the place of each key (.env.example), test with mocks where it is missing "
              "and, only at the end, hand over the list 'missing keys' (which, what for, where to get it, where to paste it). "
              "No question midway, not even for Fable (it has full autonomy). "
              "Before starting, if the quota pause risk is medium or high, ask yes or no (yes = start; no = it starts by itself when the quota renews)."),
 "leader": ("Leadership: Claude Code with Opus, always. Check the real model with /model. Do not switch models on your own. "
            "Fable, Opus's reserve, with full autonomy (no entry limit, no asking my permission): a serious error (a test that passed and broke, "
            "a file of another area deleted or overwritten, contract violated, a team stalled or in a loop, the same task failing again, or you cannot solve it) "
            "makes it come in at once, a common error puts it on alert and it comes in if it affects the project or repeats "
            "(with the kit: python bspa.py fable alertar --pasta . --erro CODE --motivo \"what happened\"). Fable assesses the project and the team, finds where it broke and why, "
            "recovers, reorganizes the team, writes .bspa/orientacao-fable.md and hands back; meanwhile, launch no task; afterwards, read the guidance before going on. "
            "Silently: only one line when it comes in and when it hands back. "
            "Log it in the CHECKPOINT."),
 "final_review": ("Final review by Opus, always: before it, run the gate by script (with the kit: python bspa.py garantir --pasta .) "
                  "and read the report in .bspa/garantir/. Study the whole project (including what the other AIs and the subagents did), "
                  "check each requirement through the done test saved before the code (tests first, 5.8; with the kit: "
                  "python bspa.py pronto criar --tarefa-id N, or geral with a single agent), run the full test the way the user would, fix or send back what is wrong and repeat the test. "
                  "Only then deliver: what was done, what was tested, what was left untested, plugins used and the list of missing keys."),
 "plugins_rule": ("Plugins: Claude (the leader) decides. Read plugins.json, take only the ones for the project type (plus Quality, Security and Automation), "
                  "prefer reviewed ones with more stars, install only in the project folder scope, test and drop what does not help. "
                  "In multi-AI runs, tell the other AIs on the team (Codex, Antigravity, OpenCode) which MCP connectors each one may use; "
                  "they install nothing on their own. Never create an account, buy credits or upgrade a plan. "
                  "A plugin that needs a key still comes in: the key goes to the list at the end."),
 "multi_rule": ("Multi-AI, rules confirmed in the real test: 1) the leader starts this project in a new conversation of its own, "
                "because rereading a long conversation at every step multiplies the cost; 2) before releasing the teams, show the developer "
                "how the result will look and what is left out (e.g. real or drawn images) and go on only with their ok; "
                "3) open each team with python bspa.py equipe --ia NAME --tarefa @file.md (the window shows the code changing); "
                "4) visual check through screenshots: at most 2 rounds per team; "
                "5) before releasing the teams, create and fill in the contract (python bspa.py contrato criar --metodo NN --categoria CAT, each team's area and "
                "the contratos/ folder that only you change) and check it (contrato conferir); open each team with --tarefa-id N; a contract "
                "change comes back to you (contrato mudar --afeta TEAMS bumps the version, --afeta is required, 'nenhuma' on purpose; tell only the affected teams); general files (package.json, global CSS, config) go in your area; contrato compartilhados points out what one team uses from another and --mover moves it to contratos/ unedited; failed in the final review: python bspa.py devolver --equipe NAME --tarefa-id N --falhou \"what failed\" and reopen the team on the same task; at the end run contrato conferir and tarefas before the final review; "
                "6) at the start, run python bspa.py retomar --checar --pasta .; number the tasks (each team marks .bspa/itens-TEAM.json) and "
                "keep .bspa/lider.md up to date (lider atualizar); a stopped team (power, internet, quota, crash): retomar shows what is done, "
                "half-done and the next step; team quotas: python bspa.py cotas (80% heads-up); at 90% or more (or not signed in) the AI "
                "stays OUT of the split (0% of the work): go on with the others, without telling me (it stays in the log); its work goes to them with "
                "dividir --de NAME (by file, half-done item to one team only, contract version goes up); it comes back when the quota "
                "renews; Claude is the pillar: with no current reading it is considered available and is never replaced; guided asks for "
                "my ok, autonomous applies silently (only in the log); your quota at 85% (real reading): log the time it comes back, without telling me; at 90%: save lider.md and a snapshot of the teams and "
                "pause the project (lider cota N; aguardar-cota resumes in a new conversation); if the quota runs out suddenly, the "
                "contract's acting leader only finishes what is planned, joins the parts and runs the integration test (no plan change, no "
                "new area split, no final review); what is in files is not lost, the AI's unsaved reasoning is lost."),
 "opencode_rule": ("OpenCode: always use the free DeepSeek V4.1 Flash from OpenCode Zen (opencode/deepseek-v4.1-flash-free); "
                   "on the OpenCode Go plan, opencode-go/deepseek-v4.1-flash. Switch models only if I ask. "
                   "To open the team: python bspa.py equipe --ia opencode (accepts --modelo)."),
}
(KIT / "regras.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
print("ok regras.json com en")
