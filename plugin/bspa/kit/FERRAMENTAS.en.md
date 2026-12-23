# Resources by subject

Claude, the project leader, makes the choice. From the project type (PROJETOS.en.md), check only the lines for that type's subjects, plus Quality, Security and Automation, which apply to everything. The full list, with source, review status and key for each plugin, is in plugins.json. Install in the project folder scope, test, and drop what does not help.

- **Web interface** (`web`) | Web / visual: frontend-design or Design. Test in the browser with playwright.
- **Data and charts** (`dados`) | Data / dashboard: dataviz. Check the source data, the totals and the visual result.
- **Database** (`banco`) | Database: supabase, neon, firebase, MongoDB Atlas or Prisma, matching the project's database. Prefer a local database for tests.
- **Tests and review** (`teste`) | Quality: code-review, pr-review-toolkit. Browser: playwright or Cypress. Prefer the existing tests.
- **Mobile** (`android`) | Mobile: Dart and Flutter or expo. Confirm the available device or emulator.
- **Large codebase** (`busca`) | Large code: serena and the language's LSP. Start with Git and ripgrep.
- **APIs and services** (`api`) | Documentation: context7 or microsoft-docs. Check the documentation of the vendor involved.
- **Web research** (`pesquisa`) | Web research: Exa or firecrawl (work without a key, with limits); Tavily with a key.
- **Video** (`video`) | Video: ffmpeg-skill, auto-editor and lossless-cut for cuts; Remotion, hyperframes or OpenMontage for editing. Read the README of unreviewed ones before installing.
- **Documents** (`docs`) | Documents: document-skills (PDF, Word, Excel, PowerPoint).
- **Games** (`jogo`) | Games: Unity or Unreal Engine Skills, matching the engine.
- **Publish and monitor** (`publicar`) | Publish: Vercel, Cloudflare or aws-amplify. Errors and usage: sentry or posthog. Publish only with permission.
- **Payments** (`pagamento`) | Payments: Stripe (test mode until authorized).
- **AI tests** (`ia`) | AI tests: DeepEval to measure model answers.
- **Context and logs** (`economia`) | Economy: filter logs with 'bspa.py resumo', use session-report and hookify. Never send a whole log to the model.
- **Automation** (`planejamento`) | Automation: superpowers, commit-commands, skill-creator. Keep a single plan.

## All plugins by type

| Type | Plugins | Needs a key or account |
|---|---|---|
| Web / visual | Design, frontend-design, playground, Mobbin | Mobbin: Mobbin account (mostly subscription) |
| Data / dashboard | dataviz, BigQuery | BigQuery: Google Cloud account |
| Browser tests | playwright, Browser Use (local mode) | no |
| Mobile | Dart and Flutter, expo | no |
| Large code | serena, language LSP (pyright, typescript, kotlin, swift) | no |
| Quality | code-review, code-simplifier, feature-dev, pr-review-toolkit, CodeRabbit | CodeRabbit: CodeRabbit account |
| Security | Security Guidance, Claude Security plugin | no |
| Automation / economy | superpowers, hookify, session-report, claude-md-management | no |
| Automation | commit-commands, skill-creator, ralph-loop, Desktop Commander | no |
| Documents | document-skills | no |
| Documentation | context7, microsoft-docs | context7: works without a key; a free key gives more usage |
| Web research | firecrawl, Exa, Tavily | Exa: works without a key (with limits); Tavily: Tavily key; firecrawl: scrape/search without a key (with limits), the rest with a key |
| AI tests | DeepEval | no |
| Database | supabase, neon, firebase, MongoDB Atlas, Prisma | MongoDB Atlas: MongoDB account; Prisma: Prisma account (cloud part only); firebase: Google/Firebase account; neon: Neon account; supabase: Supabase account |
| Publish | Vercel, Cloudflare, aws-amplify | Cloudflare: Cloudflare account; Vercel: Vercel account; aws-amplify: AWS account |
| Errors / usage | sentry, posthog, Datadog | Datadog: Datadog account; posthog: PostHog account; sentry: Sentry account |
| Games | Unreal Engine Skills, Unity | no |
| Video | Remotion (remotion-dev) ⚠️, Notes-to-Video (Manim) ⚠️ | Notes-to-Video (Manim): check where the voice comes from |
| Video: cuts | lossless-cut ⚠️, auto-editor ⚠️, ffmpeg-skill ⚠️, openshorts ⚠️, AI-Youtube-Shorts-Generator ⚠️, NarratoAI ⚠️, VideoDB, AI Producer (OpusClip), Tella | AI Producer (OpusClip): OpusClip account; AI-Youtube-Shorts-Generator: OpenAI or Gemini; NarratoAI: OpenAI-compatible AI; Tella: Tella account; VideoDB: VideoDB key; openshorts: Gemini (ElevenLabs and fal.ai optional) |
| Video: editing | hyperframes (HeyGen) ⚠️, OpenMontage ⚠️, Concat ⚠️, openfilm ⚠️, herk-edit-kit ⚠️, video-shotcraft ⚠️ | OpenMontage: optional (more keys = more features); herk-edit-kit: optional (ElevenLabs/Kie.ai; local Whisper works); openfilm: check the README |
| Video: analysis | rea-video ⚠️ | no |
| Video: generation | Kling AI, Runway Dev | Kling AI: Kling key/credits; Runway Dev: Runway key/credits |
| Tests | Cypress | no |
| Payments | Stripe | Stripe: Stripe account (fee per sale only) |

⚠️ = not reviewed by the official catalog: read the README and the code before installing.
Backup options (video): peepshow, ffmpeg-llm, watch-video. Not included: filmcraft (no agent link), superdesign (sends screens to an outside service), hypit (face swap).
A missing key never blocks the work: it goes into the list of keys at the end.

## Tools the kit uses if they exist (5.8)

The kit never installs anything. If the tool is already on the computer (or in `node_modules/.bin`), it uses it; if not, the step is skipped with the reason and the work goes on.

| Step | Tools | Without them |
|---|---|---|
| Format and lint | Python: ruff (or black and flake8); JavaScript: prettier and eslint (or the project's `format` and `lint` scripts); Go: gofmt and go vet; Rust: cargo fmt | in Python, only the syntax is checked |
| Complexity | radon (Python) | counted by script; outside Python, approximate |
| Dependencies | npm audit, pip-audit, cargo audit, composer audit, bundler-audit, govulncheck | only the local checks (loose version, missing lockfile) |
| GitHub issue (`operar --github`) | gh installed and signed in | the issue stays in `.bspa/issues/` |

npm audit and pip-audit use the internet; with `BSPA_SEM_REDE=1` they are skipped.
