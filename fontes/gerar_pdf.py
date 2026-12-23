# Gera o PDF público da Metodologia BSPA em português e em inglês (A4 deitado, 15 páginas; a 6 é a das cinco fases da 5.8).
# Uso (na raiz do repositório): python fontes/gerar_pdf.py
# Saída: docs/Metodologia_BSPA.pdf e docs/BSPA_Methodology.en.pdf
# Usa só o que já está no repositório: regras.json, as ilustrações de assets/ e os prints de docs/testes/.
import html as H, json, tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright

RAIZ = Path(__file__).resolve().parents[1]
DADOS = json.loads((RAIZ / "kit/regras.json").read_text(encoding="utf-8"))
e = H.escape
img = lambda rel: (RAIZ / rel).resolve().as_uri()

COR = {"Claude": "#F2A65A", "Codex": "#5FD3B0", "Antigravity": "#A98BFF", "OpenCode": "#4FA3FF", "Ajudante": "#9DB3C6"}


def robo(nome, x, y, s):
    """Robô em pixel art (22x28 unidades) posicionado num SVG maior."""
    c = COR.get(nome, COR["Ajudante"])
    if nome == "Claude":
        ant = '<rect x="9" y="0" width="4" height="4" fill="#FFDE79"/><rect x="10" y="4" width="2" height="3" fill="#2a2f3a"/>'
    elif nome == "OpenCode":
        ant = ('<rect x="5" y="1" width="3" height="2" fill="#9FE3FF"/><rect x="14" y="1" width="3" height="2" fill="#9FE3FF"/>'
               '<rect x="6" y="3" width="1" height="4" fill="#2a2f3a"/><rect x="15" y="3" width="1" height="4" fill="#2a2f3a"/>')
    elif nome == "Antigravity":
        ant = f'<rect x="9" y="1" width="4" height="2" fill="{c}"/>'
    else:
        ant = f'<rect x="10" y="3" width="2" height="4" fill="#2a2f3a"/><rect x="9" y="2" width="4" height="2" fill="{c}"/>'
    visor = '<rect x="5" y="9" width="12" height="1" fill="#102335"/>' if nome == "Codex" else ""
    return (f'<g transform="translate({x},{y}) scale({s})" shape-rendering="crispEdges">{ant}'
            f'<rect x="3" y="7" width="16" height="12" rx="2" fill="#2a2f3a"/><rect x="4" y="8" width="14" height="10" rx="1" fill="{c}"/>{visor}'
            '<rect x="6" y="11" width="10" height="5" fill="#102335"/><rect x="8" y="12" width="2" height="3" fill="#60F5FF"/>'
            '<rect x="12" y="12" width="2" height="3" fill="#60F5FF"/><rect x="7" y="20" width="8" height="6" fill="#2a2f3a"/>'
            f'<rect x="8" y="20" width="6" height="5" fill="{c}"/><rect x="10" y="22" width="2" height="1" fill="#60F5FF"/></g>')


def rotulo(x, y, t, cor="#EAF2FA", tam=15, peso=700):
    return f'<text x="{x}" y="{y}" text-anchor="middle" fill="{cor}" font-size="{tam}" font-weight="{peso}">{e(t)}</text>'


def diagrama_direto(T):
    s = 3.2
    w, h = 470, 330
    partes = [f'<svg viewBox="0 0 {w} {h}" class="dg">']
    lx, ly = w / 2 - 11 * s, 18
    alvos = [(95, 200, "Antigravity"), (w - 95, 200, "OpenCode")]
    for ax, ay, _ in alvos:
        partes.append(f'<path d="M{w/2},{ly+28*s} C{w/2},{ay-30} {ax},{ly+28*s+20} {ax},{ay-6}" stroke="#2E5677" stroke-width="2.5" fill="none" stroke-dasharray="6 5"/>')
    partes.append(robo("Claude", lx, ly, s) + rotulo(w / 2, ly + 28 * s + 22, "Claude · Opus") + rotulo(w / 2, ly + 28 * s + 40, T["lider"], "#93A9BF", 13, 500))
    for ax, ay, nome in alvos:
        partes.append(robo(nome, ax - 11 * s, ay, s) + rotulo(ax, ay + 28 * s + 22, nome) + rotulo(ax, ay + 28 * s + 40, T["executor"], "#93A9BF", 13, 500))
    partes.append("</svg>")
    return "".join(partes)


def diagrama_equipes(T):
    s, sh = 2.7, 1.9
    w, h = 560, 330
    partes = [f'<svg viewBox="0 0 {w} {h}" class="dg">']
    topo = (w / 2, 14)
    pods = [(95, "Claude"), (w / 2, "Antigravity"), (w - 95, "OpenCode")]
    for px, nome in pods:
        partes.append(f'<rect x="{px-84}" y="150" width="168" height="170" rx="16" fill="#0A1B2D" stroke="{COR[nome]}" stroke-opacity=".45"/>')
        partes.append(f'<path d="M{topo[0]},{topo[1]+28*s} C{topo[0]},{120} {px},{110} {px},{162}" stroke="#2E5677" stroke-width="2.5" fill="none" stroke-dasharray="6 5"/>')
    partes.append(robo("Claude", topo[0] - 11 * s, topo[1], s) + rotulo(topo[0], topo[1] + 28 * s + 20, T["lider_global"], "#EAF2FA", 14))
    for px, nome in pods:
        cx, cy = px - 38, 168
        partes.append(robo(nome, cx - 11 * sh, cy, sh))
        for j, hx in enumerate((px + 22, px + 58)):
            partes.append(f'<line x1="{cx+10}" y1="{cy+28*sh+4}" x2="{hx}" y2="{cy+28*sh+4}" stroke="#2E5677" stroke-width="1.5"/>' if j == 0 else "")
            partes.append(robo("Ajudante", hx - 11 * 1.3, cy + 22, 1.3))
        partes.append(rotulo(px, 262, nome, "#EAF2FA", 14) + rotulo(px, 282, T["coord"], "#93A9BF", 12, 500)
                      + rotulo(px, 300, T["ajud"], "#93A9BF", 12, 500))
    partes.append("</svg>")
    return "".join(partes)


TXT = {
 "pt": {
  "arquivo": "docs/Metodologia_BSPA.pdf", "lang": "pt-BR", "titulo": "Metodologia BSPA",
  "hero": "assets/bspa-hero.png", "familia": "assets/bspa-familia.png", "scripts": "assets/bspa-scripts.png",
  "seletor": "assets/seletor.png", "terminal": "assets/terminal.png",
  "rodape": "Metodologia BSPA · criada por Evandro Tavares (Naoriky) · github.com/Naoriky-VFX/BSPA",
  "capa_sub": "Doze metodologias para conduzir projetos com IA: de um agente sozinho a equipes de IAs de empresas diferentes, lideradas pelo Claude.",
  "capa_info": "Versão 5.8.0 · Livre, pública e gratuita · Português e inglês · Testada com as IAs reais",
  "lider": "líder", "executor": "executor", "lider_global": "Claude · líder global e local", "coord": "coordena a equipe", "ajud": "com 1 ou 2 ajudantes",
  "p2_t": "O que é a Metodologia BSPA",
  "p2_l": "A BSPA é um jeito organizado de pedir trabalho a uma IA. Você diz o que quer construir; a metodologia diz como o trabalho anda: quem planeja, quem faz, quem confere e quando você aprova. Serve para qualquer projeto que dê para dividir em tarefas e conferir se ficou certo: sites, sistemas, IA, apps, dados, documentos, pesquisa.",
  "p2_pontos": ["Doze metodologias, de um agente até três equipes de IAs trabalhando ao mesmo tempo.",
                "Quatro categorias em todas elas: Guiado, Guiado Econômico, Autônomo e Autônomo Econômico.",
                "O Claude com Opus lidera sempre e faz a revisão final antes de qualquer entrega.",
                "Três formas de usar: só o chat, o Seletor visual ou o terminal (bspa.py)."],
  "p2_ias_t": "Quatro IAs trabalhando juntas",
  "ias": [("Claude", "Claude Code · Opus", "Líder de tudo. Divide o projeto, escolhe os plugins de todas as equipes e faz a revisão final."),
          ("Codex", "Codex", "Equipe das 07 e 08. Tarefas fechadas, área de escrita própria e ajudantes próprios."),
          ("Antigravity", "Antigravity", "Equipe das 07 a 12. Faz a sua parte, testa e devolve com evidência."),
          ("OpenCode", "OpenCode", "Equipe das 11 e 12. Roda o DeepSeek V4.1 Flash grátis, sem custo.")],
  "p3_t": "As doze metodologias",
  "p3_l": "Em seis grupos, cada um com a versão base e a versão ampliada. As de 07 a 12 juntam IAs de empresas diferentes.",
  "p4_t": "Metodologias e categorias",
  "tab12_cab": ["", "Nome", "Para quê", "Agentes"],
  "tab12": [("01", "BSPA", "Trabalho simples, com o seu ok no plano", "1"),
            ("02", "BSPA+", "Várias exigências, auditadas item por item", "1"),
            ("03", "BSPA PLUS", "A 01 autônoma: planeja, faz e testa sem perguntar", "1"),
            ("04", "BSPA+ PLUS", "A 02 autônoma, com registro de cada etapa", "1"),
            ("05", "BSPA-OM PLUS", "Equipe de especialistas com revisão cruzada", "conforme a necessidade"),
            ("06", "BSPA-OM PLUS+", "A 05 econômica", "até 3"),
            ("07", "MULTI-IA", "Claude lidera Codex e Antigravity direto", "até 3"),
            ("08", "MULTI-IA+", "Três equipes, cada IA com seus subagentes", "até 9 (6 no econômico)"),
            ("09", "DUO", "Claude lidera o Antigravity direto", "até 2"),
            ("10", "DUO+", "Duas equipes: Claude e Antigravity", "até 6 (4 no econômico)"),
            ("11", "MULTI-IA OC", "Claude lidera Antigravity e OpenCode direto", "até 3"),
            ("12", "MULTI-IA+ OC", "Três equipes: Claude, Antigravity e OpenCode", "até 9 (6 no econômico)")],
  "cat_t": "As categorias mudam o jeito de qualquer uma",
  "cats": [("G", "Guiado", "Mostra o plano e espera a sua aprovação antes de executar."),
           ("GE", "Guiado Econômico", "Igual ao guiado, gastando o mínimo de cota: scripts locais, saídas filtradas, resumos curtos."),
           ("A", "Autônomo", "Faz todo o código e toda a escrita sem perguntar. Chaves de API só no fim."),
           ("AE", "Autônomo Econômico", "Autônomo com menos agentes ao mesmo tempo e resumos menores.")],
  "cat_nota": "Pares do padrão BSPA: 01/03 e 02/04 são o mesmo método guiado e autônomo; 06 é a 05 econômica. As 09 a 12 começam em Autônomo Econômico.",
  "p5_t": "Como as IAs se conectam",
  "p5_l": "O Claude lidera sempre. Ele escreve um contrato dizendo de quem é cada arquivo e manda uma tarefa fechada para cada equipe. Cada IA trabalha numa janela própria, só na sua área.",
  "p5_a": "Equipe direta: 07, 09 e 11", "p5_a_txt": "O Claude passa as tarefas direto para cada IA. Sem subagentes: até 2 ou 3 agentes no total.",
  "p5_b": "Equipes com ajudantes: 08, 10 e 12", "p5_b_txt": "Cada IA coordena a própria equipe de ajudantes, com a ferramenta dela. O Claude conta uma vez. Ajudantes não delegam.",
  "p5_ferr": "Ferramenta de ajudante de cada IA: Claude Agent · Codex spawn_agent · Antigravity invoke_subagent · OpenCode subagent",
  "f_t": "Cinco fases, testes primeiro e um portão (5.8)",
  "f_l": "Desde a 5.8.0, toda metodologia segue a mesma ordem. Tudo por script: sem IA, sem gastar cota, em silêncio (só no registro) e sem pergunta nova.",
  "fases": [("Planejar", "Tipo do projeto, spec com “Decisões”, contrato e o teste de pronto gravado antes do código."),
            ("Construir", "Equipes com a trava. No fim de cada uma: teste, format, lint da área e teste de pronto."),
            ("Garantir", "Portão por script antes da revisão do Opus. Depois: changelog, docs e CI."),
            ("Operar", "Lê os logs do app, agrupa os erros e abre issue. Quando chamado ou agendado."),
            ("Retroalimentação", "Triagem: bug volta à equipe dona; mudança de produto vai ao líder.")],
  "sempre_t": "Sempre ligados",
  "sempre": ["Testes primeiro", "Lint e format", "Changelog automático", "Docs na entrega", "Triagem automática"],
  "f_decide": "O tipo vem do pedido e dos arquivos, por pontos de vários sinais. O motivo fica registrado e o líder pode forçar. Sem a ferramenta instalada, o passo fica pulado e o trabalho segue: o kit nunca instala nada.",
  "tipo_t": "Ligados pelo tipo do projeto",
  "tipo_cab": ["Passo", "Quando liga", "O que faz"],
  "tipo": [("Segurança", "login, pagamento, dados de cliente", "segredos + checklist OWASP Top 10"),
           ("Dependências", "15 bibliotecas ou mais", "npm audit / pip-audit e conferências locais"),
           ("Carga", "site, API ou bot no ar", "teste de carga leve, só local"),
           ("Complexidade", "3000 linhas ou 40 arquivos", "acima de 15 avisa, acima de 30 devolve"),
           ("CI no GitHub", "repositório no GitHub", "workflow de testes do GitHub Actions"),
           ("Operar", "app no ar com sinais de produção", "logs → grupos de erro → issue"),
           ("Índice", "projeto grande ou muita documentação", ".bspa/indice.md e o trecho de cada área")],
  "f_testes": "Testado só no computador, sem IA e sem cota: 22 suítes, 1.071 verificações, todas passaram. O Operar não é vigia 24 h, a carga roda só em endereço local apontado no contrato e o OWASP por script é indício: a revisão do Opus responde o checklist.",
  "p6_t": "Qual metodologia usar",
  "p6_l": "O Seletor sugere a metodologia de partida pelo tipo e pelo tamanho do projeto. São 40 tipos, e o “Outro” cobre o resto. É só sugestão: qualquer metodologia serve para qualquer projeto.",
  "p6_passos": ["Escolha o tipo de projeto e o tamanho.", "Veja a metodologia indicada e a equipe de robôs.", "Escolha a categoria.",
                "Copie ou baixe a instrução pronta e cole no seu agente."],
  "p6_nota": "O Seletor funciona sem internet, em português e em inglês, e nada sai da página.",
  "p7_t": "Testado de verdade",
  "p7_l": "A BSPA foi testada com as IAs reais, em projetos reais, e passou em todos os testes.",
  "testes_cab": ["Teste", "Metodologia", "IAs", "Resultado"],
  "testes": [("Neonflix Vitrine v1", "08 · Autônomo Econômico", "Claude + Codex + Antigravity", "site completo entregue pelas três equipes"),
             ("Prontidão com ajudantes", "08", "Claude + Codex + Antigravity", "as três chamaram ajudante e receberam a resposta"),
             ("Prontidão com ajudantes", "12", "Claude + Antigravity + OpenCode", "as três chamaram ajudante e receberam a resposta"),
             ("Neonflix Vitrine v2", "12 · Autônomo Econômico", "Claude + Antigravity + OpenCode", "cada equipe com 1 ajudante, tudo encaixado de primeira, 0 erros"),
             ("Neonflix v3: cota acaba no meio", "08 · Autônomo Econômico", "Claude + Codex + Antigravity", "o Antigravity assumiu só o que faltava do Codex, nada se perdeu"),
             ("Neonflix v3.1: correções", "08 · Autônomo Econômico", "Claude + Codex + Antigravity", "as 4 correções feitas pelas equipes em ~8 min"),
             ("Plugin: site de receitas (1º)", "08 · Autônomo Econômico", "Claude + Codex + Antigravity", "entregue em ~11 min, sem perguntas, 32 conferências ok"),
             ("Plugin: site de receitas (2º)", "08 · Autônomo Econômico", "Claude + Codex + Antigravity", "entregue em ~10 min, 78 itens ok")],
  "p7_c1": "Prontidão na 08: Codex e Antigravity chamam o ajudante e devolvem BSPA-SUB-OK.",
  "p7_c2": "Prontidão na 12: o OpenCode com o DeepSeek grátis termina em 0,1 min.",
  "p8_t": "Passo a passo do teste na 12",
  "p8": [("docs/testes/3-equipes-recebem-a-tarefa.png", "1. Cada equipe recebe a sua tarefa fechada e mostra o modelo em uso."),
         ("docs/testes/4-opencode-chama-ajudante.png", "2. O OpenCode chama o ajudante para os dados enquanto cuida do catálogo."),
         ("docs/testes/5-equipes-escrevendo-codigo.png", "3. As equipes trabalham ao mesmo tempo; o código aparece na janela."),
         ("docs/testes/6-equipes-entregam.png", "4. Cada equipe testa, registra a entrega e encerra com código 0.")],
  "prints_nota": "",
  "rec_t": "Contrato, trava e recuperação de emergência",
  "rec_l": "Tudo fica na pasta .bspa/ do projeto. Se a energia, a internet ou a cota de uma IA cair, nada do que foi gravado se perde.",
  "rec": ["Contrato em arquivo: de quem é cada pasta e arquivo; tipos comuns ficam em contratos/, que só o líder muda.",
          "Trava de escrita: escrita fora da área da equipe é desfeita na hora e registrada.",
          "Retomar: diz por que parou (energia, internet, cota ou queda) e o que cada equipe fez.",
          "Cota das 4 IAs lida na hora, sem gastar. Vale o limite que acaba primeiro (5 h ou semana). IA zerada fica fora da divisão (0%) e o Opus passa a parte dela em cascata, com pacote de passagem, para a IA com mais cota, em silêncio (só no registro).",
          "Claude é o pilar: sem leitura, considerado disponível; medidor sempre ligado. Líder: registra em 85%; em 90% salva tudo e pausa; volta sozinho, sem aviso."],
  "rec_teste": "Teste real (v3): a cota do Codex foi simulada no meio do trabalho. O kit pulou a troca de modelo (o Codex tem cota única), passou só o que faltava para o Antigravity e subiu o contrato para a versão 2. Tudo pronto em ~5 min.",
  "rec_c": "O robô roxo (Antigravity) assume a parte do Codex no escritório dos robôs.",
  "cor_t": "A metodologia também faz correções",
  "cor_l": "O dono olhou a v3 e pediu 4 correções. Quem corrigiu foram as equipes, não o líder: o líder só atualizou o contrato (v3), escreveu as tarefas e conferiu. Codex em 2 min 29 s, Antigravity em 7 min 40 s.",
  "cor_antes": "Antes: os números do Top 10 ficavam atrás dos cards.",
  "cor_depois": "Depois: números inteiros, em neon, ao lado de cada card.",
  "cor_trailer": "Trailers: 23 do TMDB + 12 da reserva do YouTube, tocando dentro da janela.",
  "cor_popup": "Aviso do BSPA aos 5 minutos de página aberta.",
  "p9_t": "Economia",
  "p9_l": "O modo econômico usa scripts locais para o trabalho braçal (ler, testar, conferir), e a IA fica com o que exige raciocínio.",
  "p9_nums": [("3%", "da janela de 5 horas do Claude no teste com três IAs"), ("2%", "do Codex no mesmo teste"), ("0", "de custo para o OpenCode com o DeepSeek grátis")],
  "p10_t": "Demonstração: Neonflix",
  "p10_l": "O site feito nos testes reais: v1 e v2 com capas desenhadas por código; v3 com dados reais do TMDB, trailers e as correções da v3.1. HTML, CSS e JavaScript puro, sem framework.",
  "p10_link": "Ao vivo: naoriky-vfx.github.io/BSPA/demo/neonflix",
  "equipes_cab": ["Equipe na v2", "O que fez"],
  "equipes": [("Claude", "Claude (líder) + ajudante", "Estrutura, destaque com arte, janela da obra, revisão final"),
              ("OpenCode", "OpenCode + ajudante", "30 obras com sinopse, Top 10, busca ordenada e navegação pelo teclado"),
              ("Antigravity", "Antigravity + ajudante", "Visual neon, capas desenhadas em SVG, partículas e animações")],
  "p11_t": "Como começar",
  "comecar": [("Só o chat", "Anexe o arquivo da metodologia ao chat do seu agente e diga: “Comece um projeto novo com a Metodologia BSPA”. O agente pergunta a ideia e sugere a metodologia."),
              ("O Seletor visual", "Abra Seletor_BSPA_5_0.html no navegador, ou a versão on-line. Escolha tipo, tamanho, metodologia e categoria, e copie a instrução."),
              ("O terminal", "Na pasta kit, com Python 3.9 ou mais novo: python bspa.py sugerir --projeto saas --tamanho medio")],
  "p11_req": "Para as multi-IA: Claude Code, mais Codex, Antigravity ou OpenCode, conforme a metodologia. Antes do projeto, python bspa.py conectar --provar --subagentes confirma que todas estão prontas.",
  "p12_t": "Licença",
  "lic": ["Qualquer pessoa ou empresa pode usar, copiar, modificar e compartilhar, de graça, inclusive no trabalho.",
          "Empresas de IA podem colocar a BSPA nos seus agentes, até em produtos com plano pago.",
          "O que você constrói com a BSPA é seu e pode ser vendido.",
          "A BSPA em si nunca pode ser vendida nem cobrada como extra, complemento ou recurso premium.",
          "Crédito obrigatório: “BSPA, criado por Evandro Tavares (Naoriky)”."],
  "lic_nome": "Licença Pública Livre BSPA 1.0",
  "autor_t": "Autor", "autor": "Evandro Tavares (Naoriky), engenheiro de IA e desenvolvedor full stack.",
  "links": "portfolio.programer.site · github.com/Naoriky-VFX/BSPA",
 },
 "en": {
  "arquivo": "docs/BSPA_Methodology.en.pdf", "lang": "en", "titulo": "BSPA Methodology",
  "hero": "assets/bspa-hero.en.png", "familia": "assets/bspa-familia.en.png", "scripts": "assets/bspa-scripts.en.png",
  "seletor": "assets/seletor.en.png", "terminal": "assets/terminal.en.png",
  "rodape": "BSPA Methodology · created by Evandro Tavares (Naoriky) · github.com/Naoriky-VFX/BSPA",
  "capa_sub": "Twelve methodologies to run projects with AI: from a single agent to teams of AIs from different companies, led by Claude.",
  "capa_info": "Version 5.8.0 · Free and public · English and Portuguese · Tested with the real AIs",
  "lider": "leader", "executor": "executor", "lider_global": "Claude · global and local leader", "coord": "coordinates the team", "ajud": "with 1 or 2 helpers",
  "p2_t": "What the BSPA Methodology is",
  "p2_l": "BSPA is an organized way to ask an AI for work. You say what you want to build; the methodology says how the work moves: who plans, who builds, who checks and when you approve. It works for any project you can split into tasks and verify: websites, systems, AI, apps, data, documents, research.",
  "p2_pontos": ["Twelve methodologies, from one agent up to three teams of AIs working at the same time.",
                "Four categories in all of them: Guided, Guided Economy, Autonomous and Autonomous Economy.",
                "Claude with Opus always leads and runs the final review before anything ships.",
                "Three ways to use it: just the chat, the visual Selector or the terminal (bspa.py)."],
  "p2_ias_t": "Four AIs working together",
  "ias": [("Claude", "Claude Code · Opus", "Leads everything. Splits the project, picks the plugins for every team and runs the final review."),
          ("Codex", "Codex", "Team in 07 and 08. Well-defined tasks, its own writing area and its own helpers."),
          ("Antigravity", "Antigravity", "Team in 07 to 12. Does its part, tests it and returns it with evidence."),
          ("OpenCode", "OpenCode", "Team in 11 and 12. Runs the free DeepSeek V4.1 Flash, at no cost.")],
  "p3_t": "The twelve methodologies",
  "p3_l": "In six groups, each with a base version and an extended one. 07 to 12 bring together AIs from different companies.",
  "p4_t": "Methodologies and categories",
  "tab12_cab": ["", "Name", "What for", "Agents"],
  "tab12": [("01", "BSPA", "Simple job, with your OK on the plan", "1"),
            ("02", "BSPA+", "Many requirements, audited item by item", "1"),
            ("03", "BSPA PLUS", "Autonomous 01: plans, builds and tests without asking", "1"),
            ("04", "BSPA+ PLUS", "Autonomous 02, logging every step", "1"),
            ("05", "BSPA-OM PLUS", "Team of specialists with cross-review", "as needed"),
            ("06", "BSPA-OM PLUS+", "05 on a budget", "up to 3"),
            ("07", "MULTI-AI", "Claude leads Codex and Antigravity directly", "up to 3"),
            ("08", "MULTI-AI+", "Three teams, each AI with its own subagents", "up to 9 (6 in economy)"),
            ("09", "DUO", "Claude leads Antigravity directly", "up to 2"),
            ("10", "DUO+", "Two teams: Claude and Antigravity", "up to 6 (4 in economy)"),
            ("11", "MULTI-AI OC", "Claude leads Antigravity and OpenCode directly", "up to 3"),
            ("12", "MULTI-AI+ OC", "Three teams: Claude, Antigravity and OpenCode", "up to 9 (6 in economy)")],
  "cat_t": "Categories change how any of them behaves",
  "cats": [("G", "Guided", "Shows the plan and waits for your approval before building."),
           ("GE", "Guided Economy", "Like guided, using as little quota as possible: local scripts, filtered output, short summaries."),
           ("A", "Autonomous", "Writes all the code and text without asking. API keys only at the end."),
           ("AE", "Autonomous Economy", "Autonomous with fewer agents at the same time and shorter summaries.")],
  "cat_nota": "BSPA pairs: 01/03 and 02/04 are the same method, guided and autonomous; 06 is 05 on a budget. 09 to 12 start in Autonomous Economy.",
  "p5_t": "How the AIs connect",
  "p5_l": "Claude always leads. It writes a contract stating which files belong to each team and sends each team a well-defined task. Each AI works in its own window, only in its own area.",
  "p5_a": "Direct team: 07, 09 and 11", "p5_a_txt": "Claude hands the tasks straight to each AI. No subagents: up to 2 or 3 agents in total.",
  "p5_b": "Teams with helpers: 08, 10 and 12", "p5_b_txt": "Each AI coordinates its own team of helpers, with its own tool. Claude counts once. Helpers do not delegate.",
  "p5_ferr": "Each AI's helper tool: Claude Agent · Codex spawn_agent · Antigravity invoke_subagent · OpenCode subagent",
  "f_t": "Five phases, tests first and a gate (5.8)",
  "f_l": "Since 5.8.0, every methodology follows the same order. All by script: no AI, no quota, silently (only in the log) and with no new question.",
  "fases": [("Plan", "Project type, spec with “Decisions”, contract and the done test saved before the code."),
            ("Build", "Teams under the lock. At the end of each: test, format, area lint and done test."),
            ("Assure", "A script gate before Opus's review. Then: changelog, docs and CI."),
            ("Operate", "Reads the app's logs, groups the errors and opens an issue. When called or scheduled."),
            ("Feedback", "Triage: a bug goes back to the owning team; a product change goes to the leader.")],
  "sempre_t": "Always on",
  "sempre": ["Tests first", "Lint and format", "Automatic changelog", "Docs on delivery", "Automatic triage"],
  "f_decide": "The type comes from the request and the files, by points from several signals. The reason is logged and the leader can force it. Without the tool installed, the step is skipped and the work goes on: the kit never installs anything.",
  "tipo_t": "Turned on by the project type",
  "tipo_cab": ["Step", "When it turns on", "What it does"],
  "tipo": [("Security", "login, payment, customer data", "secrets + OWASP Top 10 checklist"),
           ("Dependencies", "15 or more libraries", "npm audit / pip-audit and local checks"),
           ("Load", "a site, API or bot online", "a light load test, local only"),
           ("Complexity", "3000 lines or 40 files", "above 15 warns, above 30 sends back"),
           ("GitHub CI", "a repository on GitHub", "GitHub Actions test workflow"),
           ("Operate", "an online app with production signs", "logs → error groups → issue"),
           ("Index", "a big project or lots of docs", ".bspa/indice.md and each area's slice")],
  "f_testes": "Tested only on the computer, with no AI and no quota: 22 suites, 1,071 checks, all passed. Operate is not a 24/7 watchdog, the load test runs only on a local address given in the contract and OWASP by script is a hint: Opus's review answers the checklist.",
  "p6_t": "Which methodology to use",
  "p6_l": "The Selector suggests a starting methodology from the project type and size. There are 40 types, and “Other” covers the rest. It is only a suggestion: any methodology works for any project.",
  "p6_passos": ["Pick the project type and size.", "See the suggested methodology and the robot team.", "Choose the category.",
                "Copy or download the ready instruction and paste it into your agent."],
  "p6_nota": "The Selector works offline, in English and Portuguese, and nothing leaves the page.",
  "p7_t": "Tested for real",
  "p7_l": "BSPA was tested with the real AIs, on real projects, and passed every test.",
  "testes_cab": ["Test", "Methodology", "AIs", "Result"],
  "testes": [("Neonflix Showcase v1", "08 · Autonomous Economy", "Claude + Codex + Antigravity", "full site delivered by the three teams"),
             ("Readiness with helpers", "08", "Claude + Codex + Antigravity", "all three called a helper and got its answer"),
             ("Readiness with helpers", "12", "Claude + Antigravity + OpenCode", "all three called a helper and got its answer"),
             ("Neonflix Showcase v2", "12 · Autonomous Economy", "Claude + Antigravity + OpenCode", "each team with 1 helper, everything fit on the first try, 0 errors"),
             ("Neonflix v3: quota runs out mid-task", "08 · Autonomous Economy", "Claude + Codex + Antigravity", "Antigravity took over only what Codex had left, nothing was lost"),
             ("Neonflix v3.1: fixes", "08 · Autonomous Economy", "Claude + Codex + Antigravity", "all 4 fixes made by the teams in ~8 min"),
             ("Plugin: recipe site (1st)", "08 · Autonomous Economy", "Claude + Codex + Antigravity", "delivered in ~11 min, no questions, 32 checks ok"),
             ("Plugin: recipe site (2nd)", "08 · Autonomous Economy", "Claude + Codex + Antigravity", "delivered in ~10 min, 78 items ok")],
  "p7_c1": "Readiness on 08: Codex and Antigravity call their helper and return BSPA-SUB-OK.",
  "p7_c2": "Readiness on 12: OpenCode with the free DeepSeek finishes in 0.1 min.",
  "p8_t": "Step by step of the test on 12",
  "p8": [("docs/testes/3-equipes-recebem-a-tarefa.png", "1. Each team gets its well-defined task and shows the model in use."),
         ("docs/testes/4-opencode-chama-ajudante.png", "2. OpenCode calls its helper for the data while it works on the catalog."),
         ("docs/testes/5-equipes-escrevendo-codigo.png", "3. The teams work at the same time; the code shows up in the window."),
         ("docs/testes/6-equipes-entregam.png", "4. Each team tests, logs its delivery and finishes with exit code 0.")],
  "prints_nota": "The screenshots show the real windows, so the text inside them is in Portuguese.",
  "rec_t": "Contract, lock and emergency recovery",
  "rec_l": "Everything lives in the project's .bspa/ folder. If power, internet or one AI's quota goes down, nothing that was saved is lost.",
  "rec": ["Contract in a file: who owns each folder and file; shared types live in contratos/, which only the leader changes.",
          "Write lock: a write outside the team's area is undone right away and logged.",
          "Resume: says why it stopped (power, internet, quota or crash) and what each team has done.",
          "Quota of the 4 AIs read on the spot, for free. The limit that runs out first counts (5 h or week). A used-up AI is out of the split (0%) and Opus hands its part on in a cascade, with a handoff package, to the AI with the most quota, silently (only in the log).",
          "Claude is the pillar: no reading = considered available; the meter is always on. Leader: logged at 85%; at 90% it saves everything and pauses; resumes on its own, silently."],
  "rec_teste": "Real test (v3): Codex's quota was simulated to run out mid-task. The kit skipped the model switch (Codex has a single quota), handed only what was left to Antigravity and raised the contract to version 2. All done in ~5 min.",
  "rec_c": "The purple robot (Antigravity) takes over Codex's part in the robot office.",
  "cor_t": "The methodology also handles fixes",
  "cor_l": "The owner looked at v3 and asked for 4 fixes. The teams made them, not the leader: the leader only updated the contract (v3), wrote the tasks and checked. Codex in 2 min 29 s, Antigravity in 7 min 40 s.",
  "cor_antes": "Before: the Top 10 numbers sat behind the cards.",
  "cor_depois": "After: full numbers, in neon, beside each card.",
  "cor_trailer": "Trailers: 23 from TMDB + 12 from the YouTube fallback, playing inside the window.",
  "cor_popup": "BSPA notice after 5 minutes on the page.",
  "p9_t": "Economy",
  "p9_l": "Economy mode uses local scripts for the grunt work (reading, testing, checking), and the AI keeps the work that needs reasoning.",
  "p9_nums": [("3%", "of Claude's 5-hour window in the test with three AIs"), ("2%", "for Codex in the same test"), ("0", "cost for OpenCode with the free DeepSeek")],
  "p10_t": "Demo: Neonflix",
  "p10_l": "The site built in the real tests: v1 and v2 with covers drawn by code; v3 with real TMDB data, trailers and the v3.1 fixes. Plain HTML, CSS and JavaScript, no framework.",
  "p10_link": "Live: naoriky-vfx.github.io/BSPA/demo/neonflix",
  "equipes_cab": ["Team in v2", "What it did"],
  "equipes": [("Claude", "Claude (leader) + helper", "Structure, hero with art, title window, final review"),
              ("OpenCode", "OpenCode + helper", "30 titles with synopsis, Top 10, sorted search and keyboard navigation"),
              ("Antigravity", "Antigravity + helper", "Neon look, SVG drawn covers, particles and animations")],
  "p11_t": "How to start",
  "comecar": [("Just the chat", "Attach the methodology file to your agent's chat and say: “Start a new project with the BSPA Methodology”. The agent asks for the idea and suggests the methodology."),
              ("The visual Selector", "Open Seletor_BSPA_5_0.html in your browser, or the online version. Pick type, size, methodology and category, and copy the instruction."),
              ("The terminal", "In the kit folder, with Python 3.9 or newer: python bspa.py sugerir --projeto saas --tamanho medio --en")],
  "p11_req": "For multi-AI: Claude Code, plus Codex, Antigravity or OpenCode, depending on the methodology. Before the project, python bspa.py conectar --provar --subagentes confirms that all of them are ready.",
  "p12_t": "License",
  "lic": ["Anyone, person or company, may use, copy, modify and share it, free of charge, including at work.",
          "AI companies may put BSPA in their agents, even in products with paid plans.",
          "What you build with BSPA is yours and can be sold.",
          "BSPA itself can never be sold or charged as an extra, add-on or premium feature.",
          "Required credit: “BSPA, created by Evandro Tavares (Naoriky)”."],
  "lic_nome": "BSPA Free Public License 1.0",
  "autor_t": "Author", "autor": "Evandro Tavares (Naoriky), AI engineer and full stack developer.",
  "links": "portfolio.programer.site · github.com/Naoriky-VFX/BSPA",
 },
}

CSS = """
@page{size:297mm 210mm;margin:0}
*{box-sizing:border-box}html,body{margin:0;background:#08121F;color:#EAF2FA;font-family:'Space Grotesk',sans-serif}
.pg{width:297mm;height:210mm;position:relative;overflow:hidden;page-break-after:always;padding:17mm 18mm 16mm;
 background:radial-gradient(900px 420px at 92% -8%,#0F2A44 0,transparent 70%),#08121F}
.pg:last-child{page-break-after:auto}
h1{font-size:46px;line-height:1.02;letter-spacing:-.03em;margin:0}
h2{font-size:30px;letter-spacing:-.025em;margin:0 0 4mm;line-height:1.1}
h3{font-size:17px;margin:0 0 2mm}
p{margin:0;color:#B8C9D9;font-size:14.5px;line-height:1.55}
.lead{font-size:16px;max-width:205mm;color:#C9D8E6}
.num{position:absolute;right:18mm;bottom:8mm;font:500 11px 'IBM Plex Mono',monospace;color:#5F7A93}
.rod{position:absolute;left:18mm;bottom:8mm;font:500 11px 'IBM Plex Mono',monospace;color:#5F7A93}
.marca{position:absolute;right:18mm;top:12mm;font:600 12px 'Space Grotesk';color:#29D7FF}
.capa{padding:0}.capa img.hero{width:100%;display:block}
.capa .faixa{padding:7mm 18mm 0;display:flex;justify-content:space-between;gap:12mm;align-items:flex-start}
.capa .faixa p{font-size:16.5px;color:#C9D8E6;max-width:170mm}
.capa .info{font:500 12.5px 'IBM Plex Mono',monospace;color:#29D7FF;margin-top:3mm}
.capa .autor{text-align:right;font-size:13px;color:#93A9BF;white-space:nowrap}.capa .autor b{display:block;color:#EAF2FA;font-size:15px}
.duas{display:grid;grid-template-columns:1fr 1fr;gap:10mm}
ul.lista{margin:5mm 0 0;padding:0;list-style:none}ul.lista li{position:relative;padding-left:7mm;margin:0 0 3mm;font-size:14.5px;color:#C9D8E6;line-height:1.5}
ul.lista li::before{content:"";position:absolute;left:0;top:7px;width:9px;height:9px;border-radius:2px;background:#29D7FF}
.ias{display:grid;grid-template-columns:1fr 1fr;gap:4mm;margin-top:3mm}
.ia{border:1px solid #1D3249;border-radius:12px;padding:4mm;background:#0C1A2B;display:flex;gap:4mm;align-items:flex-start}
.ia svg{flex:none}.ia b{display:block;font-size:15px;margin-bottom:1mm}.ia span{font-size:12.5px;color:#B8C9D9;line-height:1.45}
img.full{width:100%;border-radius:12px;display:block;border:1px solid #1D3249}
table{width:100%;border-collapse:collapse;font-size:12.5px}
th{text-align:left;color:#29D7FF;font-weight:600;padding:2mm 2.5mm;border-bottom:1px solid #2A4561}
td{padding:1.7mm 2.5mm;border-bottom:1px solid #16283D;color:#D3E1EE;vertical-align:top}
td.c{font:700 13px 'Space Grotesk';color:#29D7FF;width:9mm}
.cat{display:flex;gap:3mm;margin-bottom:3mm;align-items:flex-start}
.cat i{flex:none;font:700 13px 'IBM Plex Mono';color:#04202B;background:#29D7FF;border-radius:6px;padding:1mm 2mm;font-style:normal;min-width:11mm;text-align:center}
.cat b{display:block;font-size:14px}.cat span{font-size:12.5px;color:#B8C9D9}
.nota{font-size:12px;color:#93A9BF;margin-top:3mm}
.dgbox{border:1px solid #1D3249;border-radius:16px;background:radial-gradient(#173350 1px,transparent 1.5px) 0 0/16px 16px,#050C16;padding:5mm 5mm 4mm}
.dg{width:100%;display:block;font-family:'Space Grotesk'}
.dgbox h3{color:#EAF2FA}.dgbox p{font-size:12.5px}
.ferr{margin-top:5mm;font:500 12px 'IBM Plex Mono',monospace;color:#29D7FF}
ol.passos{margin:4mm 0 0;padding:0;list-style:none;counter-reset:p}
ol.passos li{counter-increment:p;position:relative;padding-left:11mm;margin-bottom:4mm;font-size:14.5px;color:#C9D8E6;min-height:8mm}
ol.passos li::before{content:counter(p);position:absolute;left:0;top:-1px;width:7.5mm;height:7.5mm;border-radius:50%;border:1px solid #2A4561;
 display:grid;place-items:center;font:700 12px 'Space Grotesk';color:#29D7FF}
.shot{border-radius:10px;border:1px solid #1D3249;width:100%;display:block}
.leg{font-size:11.5px;color:#93A9BF;margin-top:1.5mm;line-height:1.4}
.g2{display:grid;grid-template-columns:1fr 1fr;gap:5mm 7mm}
.nums{display:grid;grid-template-columns:repeat(3,1fr);gap:5mm;margin:5mm 0}
.nums div{border:1px solid #1D3249;border-radius:12px;padding:4mm;background:#0C1A2B}
.nums b{display:block;font-size:34px;color:#29D7FF;line-height:1}.nums span{font-size:12.5px;color:#B8C9D9}
.ok{color:#5FD3B0;font-weight:700}
.op{border:1px solid #1D3249;border-radius:14px;padding:5mm;background:#0C1A2B}
.op h3{color:#29D7FF}.op p{font-size:13px}
code,.mono{font-family:'IBM Plex Mono',monospace;font-size:12px;color:#F2E7A8}
.lic li{margin-bottom:3.5mm}
.fases{display:grid;grid-template-columns:repeat(5,1fr);gap:5mm;margin:4mm 0 6mm}
.fase{position:relative;border:1px solid #1D3249;border-radius:12px;padding:3.5mm;background:#0C1A2B}
.fase:not(:last-child)::after{content:"→";position:absolute;right:-4.6mm;top:50%;transform:translateY(-50%);color:#29D7FF;font:700 15px 'Space Grotesk'}
.fase i{font:700 11px 'IBM Plex Mono';color:#29D7FF;font-style:normal}.fase b{display:block;font-size:15px;margin:.5mm 0 1mm}
.fase span{font-size:11.5px;color:#B8C9D9;line-height:1.4;display:block}
ul.sempre{margin:2mm 0 0;padding:0;list-style:none;display:grid;grid-template-columns:1fr;gap:2mm}
ul.sempre li{font-size:13.5px;color:#D3E1EE;padding-left:6mm;position:relative}
ul.sempre li::before{content:"✓";position:absolute;left:0;color:#5FD3B0;font-weight:700}
"""


def pagina(conteudo, n, T, classe="", marca=True):
    extra = f'<div class="marca">{e(T["titulo"])}</div>' if marca else ""
    rod = f'<div class="rod">{e(T["rodape"])}</div><div class="num">{n:02d}</div>' if n > 1 else ""
    return f'<section class="pg {classe}">{extra}{conteudo}{rod}</section>'


def mini_robo(nome, s=2.2):
    return f'<svg width="{22*s}" height="{28*s}" viewBox="0 0 {22*s} {28*s}">{robo(nome, 0, 0, s)}</svg>'


def montar(T):
    pg = []
    pg.append(pagina(f'<img class="hero" src="{img(T["hero"])}"><div class="faixa"><div><p>{e(T["capa_sub"])}</p>'
                     f'<div class="info">{e(T["capa_info"])}</div></div><div class="autor"><b>Evandro Tavares (Naoriky)</b>github.com/Naoriky-VFX/BSPA</div></div>',
                     1, T, "capa", marca=False))
    ias = "".join(f'<div class="ia">{mini_robo(k)}<div><b>{e(t)}</b><span>{e(d)}</span></div></div>' for k, t, d in T["ias"])
    pg.append(pagina(f'<h2>{e(T["p2_t"])}</h2><div class="duas"><div><p class="lead">{e(T["p2_l"])}</p><ul class="lista">'
                     + "".join(f"<li>{e(x)}</li>" for x in T["p2_pontos"]) + f'</ul></div><div><h3>{e(T["p2_ias_t"])}</h3><div class="ias">{ias}</div></div></div>', len(pg) + 1, T))
    pg.append(pagina(f'<h2>{e(T["p3_t"])}</h2><p class="lead" style="margin-bottom:5mm">{e(T["p3_l"])}</p><img class="full" src="{img(T["familia"])}">', len(pg) + 1, T))
    linhas = "".join(f'<tr><td class="c">{a}</td><td><b>{e(b)}</b></td><td>{e(c)}</td><td>{e(d)}</td></tr>' for a, b, c, d in T["tab12"])
    cats = "".join(f'<div class="cat"><i>{a}</i><div><b>{e(b)}</b><span>{e(c)}</span></div></div>' for a, b, c in T["cats"])
    pg.append(pagina(f'<h2>{e(T["p4_t"])}</h2><div class="duas" style="grid-template-columns:1.35fr 1fr"><table><tr>'
                     + "".join(f"<th>{e(x)}</th>" for x in T["tab12_cab"]) + f'</tr>{linhas}</table><div><h3>{e(T["cat_t"])}</h3>{cats}'
                     f'<p class="nota">{e(T["cat_nota"])}</p></div></div>', len(pg) + 1, T))
    pg.append(pagina(f'<h2>{e(T["p5_t"])}</h2><p class="lead" style="margin-bottom:5mm">{e(T["p5_l"])}</p><div class="duas" style="grid-template-columns:1fr 1.2fr">'
                     f'<div class="dgbox"><h3>{e(T["p5_a"])}</h3><p>{e(T["p5_a_txt"])}</p>{diagrama_direto(T)}</div>'
                     f'<div class="dgbox"><h3>{e(T["p5_b"])}</h3><p>{e(T["p5_b_txt"])}</p>{diagrama_equipes(T)}</div></div>'
                     f'<div class="ferr">{e(T["p5_ferr"])}</div>', len(pg) + 1, T))
    fases = "".join(f'<div class="fase"><i>{i:02d}</i><b>{e(a)}</b><span>{e(b)}</span></div>' for i, (a, b) in enumerate(T["fases"], 1))
    tipos = "".join(f'<tr><td><b>{e(a)}</b></td><td>{e(b)}</td><td>{e(c)}</td></tr>' for a, b, c in T["tipo"])
    pg.append(pagina(f'<h2>{e(T["f_t"])}</h2><p class="lead">{e(T["f_l"])}</p><div class="fases">{fases}</div>'
                     f'<div class="duas" style="grid-template-columns:1fr 1.9fr"><div><h3>{e(T["sempre_t"])}</h3><ul class="sempre">'
                     + "".join(f"<li>{e(x)}</li>" for x in T["sempre"]) + f'</ul><p class="nota">{e(T["f_decide"])}</p></div>'
                     f'<div><h3>{e(T["tipo_t"])}</h3><table><tr>' + "".join(f"<th>{e(x)}</th>" for x in T["tipo_cab"]) + f'</tr>{tipos}</table></div></div>'
                     f'<p class="nota" style="margin-top:4mm;color:#C9D8E6">{e(T["f_testes"])}</p>', len(pg) + 1, T))
    pg.append(pagina(f'<h2>{e(T["p6_t"])}</h2><div class="duas" style="grid-template-columns:1fr 1.55fr"><div><p class="lead">{e(T["p6_l"])}</p>'
                     '<ol class="passos">' + "".join(f"<li>{e(x)}</li>" for x in T["p6_passos"]) + f'</ol><p class="nota">{e(T["p6_nota"])}</p></div>'
                     f'<div><img class="shot" src="{img(T["seletor"])}" style="height:150mm;object-fit:cover;object-position:top"></div></div>', len(pg) + 1, T))
    testes = "".join(f'<tr><td>{e(a)}</td><td>{e(b)}</td><td>{e(c)}</td><td><span class="ok">✓</span> {e(d)}</td></tr>' for a, b, c, d in T["testes"])
    pg.append(pagina(f'<h2>{e(T["p7_t"])}</h2><p class="lead" style="margin-bottom:4mm">{e(T["p7_l"])}</p><table><tr>'
                     + "".join(f"<th>{e(x)}</th>" for x in T["testes_cab"]) + f'</tr>{testes}</table><div class="g2" style="margin-top:4mm;gap:0 6mm">'
                     f'<div><img class="shot" src="{img("docs/testes/1-prontidao-codex-antigravity.png")}" style="height:30mm;object-fit:cover;object-position:top left"><div class="leg">{e(T["p7_c1"])}</div></div>'
                     f'<div><img class="shot" src="{img("docs/testes/2-prontidao-opencode-antigravity.png")}" style="height:30mm;object-fit:cover;object-position:top left"><div class="leg">{e(T["p7_c2"])}</div></div></div>', len(pg) + 1, T))
    grade = "".join(f'<div><img class="shot" src="{img(a)}" style="height:66mm;object-fit:cover;object-position:top"><div class="leg">{e(b)}</div></div>' for a, b in T["p8"])
    pg.append(pagina(f'<h2>{e(T["p8_t"])}</h2><div class="g2">{grade}</div>'
                     + (f'<p class="nota" style="margin-top:2mm">{e(T["prints_nota"])}</p>' if T["prints_nota"] else ""), len(pg) + 1, T))
    pg.append(pagina(f'<h2>{e(T["rec_t"])}</h2><div class="duas" style="grid-template-columns:1.1fr 1fr"><div><p class="lead">{e(T["rec_l"])}</p><ul class="lista">'
                     + "".join(f"<li>{e(x)}</li>" for x in T["rec"]) + f'</ul><p class="nota" style="font-size:13px;color:#C9D8E6">{e(T["rec_teste"])}</p></div>'
                     f'<div><img class="shot" src="{img("docs/testes/8-v3-escritorio.jpg")}" style="height:112mm;object-fit:cover;object-position:center"><div class="leg">{e(T["rec_c"])}</div></div></div>', len(pg) + 1, T))
    def sh(a, b, h, pos="top"): return f'<div><img class="shot" src="{img(a)}" style="height:{h}mm;object-fit:cover;object-position:{pos}"><div class="leg">{e(b)}</div></div>'
    pg.append(pagina(f'<h2>{e(T["cor_t"])}</h2><p class="lead" style="margin-bottom:4mm">{e(T["cor_l"])}</p><div class="g2" style="gap:3mm 6mm">'
                     + sh("docs/testes/12-top10-antes.jpg", T["cor_antes"], 40) + sh("docs/testes/13-top10-depois.jpg", T["cor_depois"], 40)
                     + sh("docs/testes/14-trailer.jpg", T["cor_trailer"], 52, "center") + sh("docs/testes/15-popup.jpg", T["cor_popup"], 52, "right bottom") + '</div>', len(pg) + 1, T))
    nums = "".join(f"<div><b>{a}</b><span>{e(b)}</span></div>" for a, b in T["p9_nums"])
    pg.append(pagina(f'<h2>{e(T["p9_t"])}</h2><div class="duas" style="grid-template-columns:1fr 1.25fr"><div><p class="lead">{e(T["p9_l"])}</p>'
                     f'<div class="nums" style="grid-template-columns:1fr">{nums}</div></div><div><img class="full" src="{img(T["scripts"])}"></div></div>', len(pg) + 1, T))
    eq = "".join(f'<tr><td>{mini_robo(k, 1.1)}</td><td><b>{e(a)}</b></td><td>{e(b)}</td></tr>' for k, a, b in T["equipes"])
    pg.append(pagina(f'<h2>{e(T["p10_t"])}</h2><p class="lead">{e(T["p10_l"])}</p><p class="mono" style="margin:2mm 0 5mm;color:#29D7FF">{e(T["p10_link"])}</p>'
                     f'<div class="duas" style="grid-template-columns:1.6fr 1fr"><div><img class="shot" src="{img("docs/testes/neonflix-inicio.png")}" style="height:68mm;object-fit:cover;object-position:top">'
                     f'<img class="shot" src="{img("docs/testes/neonflix-catalogo.png")}" style="height:44mm;object-fit:cover;object-position:top;margin-top:4mm"></div>'
                     f'<div><table><tr><th></th>' + "".join(f"<th>{e(x)}</th>" for x in T["equipes_cab"]) + f'</tr>{eq}</table>'
                     f'<img class="shot" src="{img("docs/testes/neonflix-celular.png")}" style="height:58mm;width:auto;margin:5mm auto 0"></div></div>', len(pg) + 1, T))
    ops = "".join(f'<div class="op"><h3>{e(a)}</h3><p>{e(b)}</p></div>' for a, b in T["comecar"])
    pg.append(pagina(f'<h2>{e(T["p11_t"])}</h2><div style="display:grid;grid-template-columns:repeat(3,1fr);gap:5mm">{ops}</div>'
                     f'<img class="full" src="{img(T["terminal"])}" style="margin-top:6mm"><p class="nota">{e(T["p11_req"])}</p>', len(pg) + 1, T))
    pg.append(pagina(f'<div class="duas" style="grid-template-columns:1.4fr 1fr;align-items:start"><div><h2>{e(T["p12_t"])}</h2>'
                     f'<p class="mono" style="color:#29D7FF;margin-bottom:4mm">{e(T["lic_nome"])}</p><ul class="lista lic">'
                     + "".join(f"<li>{e(x)}</li>" for x in T["lic"]) + f'</ul></div><div style="padding-top:2mm"><div style="display:flex;gap:3mm;align-items:flex-end;margin-bottom:6mm">'
                     + "".join(mini_robo(k, 2.4) for k in ("Claude", "Codex", "Antigravity", "OpenCode"))
                     + f'</div><h3>{e(T["autor_t"])}</h3><p>{e(T["autor"])}</p><p class="mono" style="margin-top:3mm;color:#29D7FF">{e(T["links"])}</p></div></div>', len(pg) + 1, T))
    return (f'<!doctype html><html lang="{T["lang"]}"><head><meta charset="utf-8"><title>{e(T["titulo"])}</title>'
            '<link href="https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@400;500;600;700&family=IBM+Plex+Mono:wght@500&display=swap" rel="stylesheet">'
            f'<style>{CSS}</style></head><body>{"".join(pg)}</body></html>')


with sync_playwright() as p, tempfile.TemporaryDirectory() as tmp:
    b = p.chromium.launch(channel="msedge")
    for lang, T in TXT.items():
        arq = Path(tmp) / f"bspa-{lang}.html"
        arq.write_text(montar(T), encoding="utf-8")
        pg = b.new_page()
        pg.goto(arq.as_uri(), wait_until="networkidle")
        pg.wait_for_timeout(600)
        pg.pdf(path=str(RAIZ / T["arquivo"]), width="297mm", height="210mm", print_background=True, prefer_css_page_size=True)
        pg.close()
        print("ok", T["arquivo"])
    b.close()
