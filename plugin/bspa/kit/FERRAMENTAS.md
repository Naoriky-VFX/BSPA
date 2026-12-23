# Recursos por assunto

Quem escolhe é a Claude, líder do projeto. Pelo tipo de projeto (PROJETOS.md), consulte só as linhas dos assuntos daquele tipo, mais Qualidade, Segurança e Automação, que valem para todos. A lista completa, com origem, revisão e chave de cada plugin, está em plugins.json. Instale no escopo da pasta do projeto, teste e descarte o que não servir.

- **Interface web** (`web`) | Web / visual: frontend-design ou Design. Teste no navegador com playwright.
- **Dados e gráficos** (`dados`) | Dados / dashboard: dataviz. Confira os dados de origem, os totais e o resultado visual.
- **Banco de dados** (`banco`) | Banco de dados: supabase, neon, firebase, MongoDB Atlas ou Prisma, conforme o banco do projeto. Prefira banco local para testes.
- **Testes e revisão** (`teste`) | Qualidade: code-review, pr-review-toolkit. Navegador: playwright ou Cypress. Prefira os testes existentes.
- **Celular** (`android`) | Celular: Dart and Flutter ou expo. Confirme o dispositivo ou emulador disponível.
- **Código extenso** (`busca`) | Código grande: serena e o LSP da linguagem. Comece por Git e ripgrep.
- **APIs e serviços** (`api`) | Documentação: context7 ou microsoft-docs. Consulte a documentação do fornecedor envolvido.
- **Pesquisa web** (`pesquisa`) | Pesquisa web: Exa ou firecrawl (funcionam sem chave, com limite); Tavily com chave.
- **Vídeo** (`video`) | Vídeo: ffmpeg-skill, auto-editor e lossless-cut para cortes; Remotion, hyperframes ou OpenMontage para montagem. Leia o README dos não revisados antes de instalar.
- **Documentos** (`docs`) | Documentos: document-skills (PDF, Word, Excel, PowerPoint).
- **Jogos** (`jogo`) | Jogos: Unity ou Unreal Engine Skills, conforme o motor.
- **Publicar e monitorar** (`publicar`) | Publicar: Vercel, Cloudflare ou aws-amplify. Erros e uso: sentry ou posthog. Publique só com autorização.
- **Pagamentos** (`pagamento`) | Pagamentos: Stripe (modo de teste até a autorização).
- **Testes de IA** (`ia`) | Testes de IA: DeepEval para medir respostas do modelo.
- **Contexto e logs** (`economia`) | Economia: filtre logs com 'bspa.py resumo', use session-report e hookify. Não envie log inteiro ao modelo.
- **Automação** (`planejamento`) | Automação: superpowers, commit-commands, skill-creator. Mantenha um só plano.

## Todos os plugins por tipo

| Tipo | Plugins | Precisa de chave ou conta |
|---|---|---|
| Web / visual | Design, frontend-design, playground, Mobbin | Mobbin: Conta Mobbin (a maior parte é assinatura) |
| Dados / dashboard | dataviz, BigQuery | BigQuery: Conta Google Cloud |
| Testes no navegador | playwright, Browser Use (modo local) | não |
| Celular | Dart and Flutter, expo | não |
| Código grande | serena, LSP da linguagem (pyright, typescript, kotlin, swift) | não |
| Qualidade | code-review, code-simplifier, feature-dev, pr-review-toolkit, CodeRabbit | CodeRabbit: Conta CodeRabbit |
| Segurança | Security Guidance, Claude Security plugin | não |
| Automação / economia | superpowers, hookify, session-report, claude-md-management | não |
| Automação | commit-commands, skill-creator, ralph-loop, Desktop Commander | não |
| Documentos | document-skills | não |
| Documentação | context7, microsoft-docs | context7: Funciona sem chave; chave grátis dá mais uso |
| Pesquisa web | firecrawl, Exa, Tavily | Exa: Funciona sem chave (com limite); Tavily: Chave Tavily; firecrawl: scrape/search sem chave (com limite); resto com chave |
| Testes de IA | DeepEval | não |
| Banco de dados | supabase, neon, firebase, MongoDB Atlas, Prisma | MongoDB Atlas: Conta MongoDB; Prisma: Conta Prisma (só para a parte na nuvem); firebase: Conta Google/Firebase; neon: Conta Neon; supabase: Conta Supabase |
| Publicar | Vercel, Cloudflare, aws-amplify | Cloudflare: Conta Cloudflare; Vercel: Conta Vercel; aws-amplify: Conta AWS |
| Erros / uso | sentry, posthog, Datadog | Datadog: Conta Datadog; posthog: Conta PostHog; sentry: Conta Sentry |
| Jogos | Unreal Engine Skills, Unity | não |
| Vídeo | Remotion (remotion-dev) ⚠️, Notes-to-Video (Manim) ⚠️ | Notes-to-Video (Manim): README não lido: conferir de onde vem a voz |
| Vídeo: cortes | lossless-cut ⚠️, auto-editor ⚠️, ffmpeg-skill ⚠️, openshorts ⚠️, AI-Youtube-Shorts-Generator ⚠️, NarratoAI ⚠️, VideoDB, AI Producer (OpusClip), Tella | AI Producer (OpusClip): Conta OpusClip; AI-Youtube-Shorts-Generator: OpenAI ou Gemini; NarratoAI: IA compatível com OpenAI; Tella: Conta Tella; VideoDB: Chave VideoDB; openshorts: Gemini (ElevenLabs e fal.ai opcionais) |
| Vídeo: montagem | hyperframes (HeyGen) ⚠️, OpenMontage ⚠️, Concat ⚠️, openfilm ⚠️, herk-edit-kit ⚠️, video-shotcraft ⚠️ | OpenMontage: Opcional (mais chaves = mais recursos); herk-edit-kit: Opcional (ElevenLabs/Kie.ai; Whisper local serve); openfilm: README não detalhou: conferir |
| Vídeo: análise | rea-video ⚠️ | não |
| Vídeo: gerar | Kling AI, Runway Dev | Kling AI: Chave/créditos Kling; Runway Dev: Chave/créditos Runway |
| Testes | Cypress | não |
| Pagamentos | Stripe | Stripe: Conta Stripe (taxa só por venda) |

⚠️ = não revisado pelo catálogo oficial: leia o README e o código antes de instalar.
Reserva (vídeo): peepshow, ffmpeg-llm, watch-video. Fora: filmcraft (sem ligação com agente), superdesign (envia telas para fora), hypit (troca de rosto, aguarda decisão do dono).
Chave que faltar não trava o trabalho: entra na lista de chaves do fim.

## Ferramentas que o kit usa se existirem (5.8)

O kit nunca instala nada. Se a ferramenta já está no computador (ou em `node_modules/.bin`), ele usa; se não está, o passo fica pulado com o motivo e o trabalho segue.

| Passo | Ferramentas | Sem elas |
|---|---|---|
| Formatar e lint | Python: ruff (ou black e flake8); JavaScript: prettier e eslint (ou os scripts `format` e `lint` do projeto); Go: gofmt e go vet; Rust: cargo fmt | no Python, só a sintaxe é conferida |
| Complexidade | radon (Python) | conta por script; fora do Python, aproximada |
| Dependências | npm audit, pip-audit, cargo audit, composer audit, bundler-audit, govulncheck | só as checagens locais (versão solta, falta de lockfile) |
| Issue no GitHub (`operar --github`) | gh instalado e logado | a issue fica em `.bspa/issues/` |

npm audit e pip-audit usam a internet; com `BSPA_SEM_REDE=1` ficam pulados.
