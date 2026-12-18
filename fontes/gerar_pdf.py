# Gera o manual da BSPA 5.0 em HTML (A4) para imprimir em PDF pelo Chrome sem janela.
import json, sys, html as H
from pathlib import Path

KIT = Path(sys.argv[1]); SELETOR_ANTIGO = Path(sys.argv[2]); SAIDA = Path(sys.argv[3])
d = json.loads((KIT / "regras.json").read_text(encoding="utf-8"))
pl = json.loads((KIT / "plugins.json").read_text(encoding="utf-8"))["plugins"]
linhas = SELETOR_ANTIGO.read_text(encoding="utf-8").split("\n")
fontes = linhas[5] + "\n" + linhas[6]
M = d["methods"]
e = H.escape

MINT, BLUE, AMBER, LINE, CARD, SUB = "#59efc5", "#a2d4ff", "#f1c68c", "#2a3a3a", "#0d1517", "#9fb3b2"

# ---------- desenho das equipes (SVG) ----------
def no(x, y, w, h, titulo, sub="", cor=MINT, cheio=False):
    fill = cor if cheio else CARD
    tc = "#061a16" if cheio else "#eef5f5"
    sc = "#0b3a30" if cheio else SUB
    s = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="{fill}" stroke="{cor}" stroke-width="1.6"/>'
    s += f'<text x="{x+w/2}" y="{y+h/2-(6 if sub else -5)}" text-anchor="middle" font-family="heading" font-size="15" font-weight="700" fill="{tc}">{e(titulo)}</text>'
    if sub:
        s += f'<text x="{x+w/2}" y="{y+h/2+13}" text-anchor="middle" font-family="body" font-size="11.5" fill="{sc}">{e(sub)}</text>'
    return s

def seta(x1, y1, x2, y2, cor=SUB, trac=False):
    da = ' stroke-dasharray="5 4"' if trac else ""
    return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{cor}" stroke-width="1.6"{da} marker-end="url(#ponta)"/>'

def svg(conteudo, h=330):
    return (f'<svg viewBox="0 0 640 {h}" width="100%" xmlns="http://www.w3.org/2000/svg">'
            f'<defs><marker id="ponta" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto">'
            f'<path d="M0,0 L10,5 L0,10 z" fill="{SUB}"/></marker></defs>{conteudo}</svg>')

def revisao(y):
    return no(170, y, 300, 52, "Revisão final do Opus", "estuda tudo, testa como usuário, entrega", AMBER)

def d01(auto=False, fases=False):
    s = no(20, 20, 160, 56, "Você", "aprova o plano" if not auto else "só no fim: chaves", BLUE)
    s += no(240, 20, 160, 56, "Opus", "agente único", MINT, True)
    s += no(460, 20, 160, 56, "Entrega", "relatório + chaves", BLUE)
    s += seta(180, 48, 238, 48, BLUE, auto) + seta(400, 48, 458, 48)
    if fases:
        nomes = ["Preparo", "Ideias", "Espec.", "Plano", "Constrói", "Audita", "Entrega"]
        for i, n in enumerate(nomes):
            x = 20 + i * 88
            cor = AMBER if n == "Audita" else MINT
            s += f'<rect x="{x}" y="120" width="80" height="34" rx="8" fill="{CARD}" stroke="{cor}"/>'
            s += f'<text x="{x+40}" y="142" text-anchor="middle" font-family="body" font-size="12" fill="#e8f1f1">{n}</text>'
            if i: s += seta(x - 8, 137, x - 1, 137)
        s += f'<text x="320" y="182" text-anchor="middle" font-family="body" font-size="12" fill="{SUB}">sete fases{" · CHECKPOINT a cada fase" if auto else " · você aprova especificação e plano"}</text>'
    else:
        s += f'<text x="320" y="130" text-anchor="middle" font-family="body" font-size="13" fill="{SUB}">plano curto → executa → testa o uso principal{" · sem perguntas" if auto else ""}</text>'
    s += revisao(220)
    return svg(s, 290)

def equipe(n, coord_sub, cor_extra=False, teto=None):
    s = no(220, 15, 200, 58, "Coordenador", "Opus · divide e integra", MINT, True)
    w = 128; gap = (640 - n * w) / (n + 1)
    nomes = ["Front-end", "Back-end", "Banco", "Testes"][:n]
    for i, nm in enumerate(nomes):
        x = gap + i * (w + gap)
        s += no(x, 130, w, 54, nm, "especialista", BLUE)
        s += seta(320, 73, x + w / 2, 128)
    s += f'<text x="320" y="214" text-anchor="middle" font-family="body" font-size="12.5" fill="{SUB}">{e(coord_sub)}</text>'
    s += revisao(240)
    return svg(s, 305)

def d07():
    s = no(220, 15, 200, 58, "Claude · Opus", "líder · também executa", MINT, True)
    s += no(70, 140, 180, 56, "Codex", "tarefa fechada", BLUE)
    s += no(390, 140, 180, 56, "Antigravity", "tarefa fechada", BLUE)
    s += seta(290, 73, 170, 138) + seta(350, 73, 470, 138)
    s += f'<text x="320" y="228" text-anchor="middle" font-family="body" font-size="12.5" fill="{SUB}">até 3 agentes ao todo · um nível · sem subagentes</text>'
    s += revisao(250)
    return svg(s, 315)

def d08():
    s = no(220, 10, 200, 54, "Claude · Opus", "líder geral", MINT, True)
    cols = [("Equipe Claude", "Claude coordena"), ("Equipe Codex", "Codex coordena"), ("Equipe Antigravity", "Antigravity coordena")]
    for i, (t, sb) in enumerate(cols):
        x = 20 + i * 210
        s += no(x, 100, 190, 52, t, sb, MINT if i == 0 else BLUE)
        s += seta(320, 64, x + 95, 98)
        for j in range(2):
            sx = x + 8 + j * 92
            s += f'<rect x="{sx}" y="190" width="82" height="36" rx="8" fill="{CARD}" stroke="{SUB}" stroke-dasharray="{"" if j == 0 else "4 3"}"/>'
            s += f'<text x="{sx+41}" y="213" text-anchor="middle" font-family="body" font-size="11.5" fill="#dfe9e9">subagente</text>'
            s += seta(x + 95, 152, sx + 41, 188)
    s += f'<text x="320" y="252" text-anchor="middle" font-family="body" font-size="12" fill="{SUB}">G e A: até 2 subagentes por equipe (9 ativos) · GE e AE: 1 (6 ativos) · subagente não delega</text>'
    s += revisao(268)
    return svg(s, 330)

desenhos = {"01": d01(), "02": d01(fases=True), "03": d01(auto=True), "04": d01(auto=True, fases=True),
            "05": equipe(4, "quantos especialistas forem necessários · revisão cruzada entre eles"),
            "06": equipe(2, "até 3 ativos contando o coordenador · começa sozinho, chama se compensar"),
            "07": d07(), "08": d08()}

quando = {
 "01": "Projetos curtos em que você quer ver e aprovar o plano antes: site, landing page, documento.",
 "02": "Quando os requisitos importam e os números precisam bater: dashboard, banco de dados, sistema com regras.",
 "03": "A 01 sem perguntas. Bom para API, automação, app pequeno e vídeo.",
 "04": "A 02 sem perguntas, com registro para retomar. Bom para SaaS pequeno, bot, extensão, app médio.",
 "05": "Várias frentes ao mesmo tempo: SaaS, sistema web grande, jogo.",
 "06": "Equipe gastando menos cota: bot com painel, vídeo em lote, projeto médio com orçamento curto.",
 "07": "Quando vale ter três IAs olhando o mesmo projeto, sem montar equipes: projeto grande, revisão de outra IA.",
 "08": "O máximo: sistema de empresa, SaaS grande, bot grande. Três equipes em paralelo.",
}
pares = {"01": "Par: 03 é a versão autônoma.", "02": "Par: 04 é a versão autônoma.", "03": "Par: 01 é a versão guiada.",
         "04": "Par: 02 é a versão guiada.", "05": "Par: 06 é a versão econômica.", "06": "Par: 05 é a versão completa.",
         "07": "Versão menor da 08.", "08": "Versão maior da 07."}
tetos = {"01": "1 agente", "02": "1 agente", "03": "1 agente", "04": "1 agente", "05": "conforme a necessidade",
         "06": "até 3 ativos", "07": "até 3 ao todo", "08": "9 (G, A) ou 6 (GE, AE)"}

def cats_do(mid):
    r = d["route"][mid]; out = []
    for c in ("G", "GE", "A", "AE"):
        nome = d["categories"][c]["name"]
        if c not in r:
            out.append(f'<span class="chip off">{nome}: use 07/08</span>')
        elif r[c] == mid:
            out.append(f'<span class="chip on">{nome}</span>')
        else:
            out.append(f'<span class="chip">{nome} → {r[c]}</span>')
    return "".join(out)

# ---------- páginas ----------
P = []
def pagina(conteudo, n, titulo_rodape="Metodologia BSPA 5.0"):
    P.append(f'<section class="page">{conteudo}<footer><span>{titulo_rodape}</span><span>{n:02d}</span></footer></section>')

# 1 capa
pagina(f'''<div class="capa">
<div class="logo"><svg viewBox="0 0 40 36" width="64" height="58"><path fill="{MINT}" d="M2 10L20 2L38 10L20 18Z"/><path fill="none" stroke="#46ddb4" stroke-width="3" d="M2 17L20 25L38 17"/><path stroke="#258e79" fill="none" stroke-width="3" d="M2 24L20 32L38 24"/></svg></div>
<p class="kicker">Metodologia de desenvolvimento com agentes de IA</p>
<h1>Metodologia BSPA<br><span>5.0</span></h1>
<p class="lead">Oito metodologias, quatro categorias e dezesseis tipos de projeto. Claude Opus na liderança, plugins escolhidos pelo agente e revisão final antes de toda entrega.</p>
<div class="capa-num"><div><b>8</b><span>metodologias</span></div><div><b>4</b><span>categorias</span></div><div><b>40</b><span>tipos de projeto</span></div><div><b>69</b><span>plugins mapeados</span></div></div>
<p class="autor">Criação de Evandro Tavares da Cruz · NET&amp;TEC</p></div>''', 1)

# 2 como escolher
pagina(f'''<h2>Como escolher em três passos</h2>
<div class="passos">
<div><b>1</b><h3>Tipo e tamanho do projeto</h3><p>Site, SaaS, bot, dashboard, app, vídeo... O kit indica a metodologia de partida pelo tipo e pelo tamanho (pequeno, médio, grande).</p></div>
<div><b>2</b><h3>Metodologia, de 01 a 08</h3><p>Qualquer uma serve para qualquer projeto. A indicação é só o ponto de partida: o tamanho e o risco pesam mais que o tipo.</p></div>
<div><b>3</b><h3>Categoria</h3><p>Guiado, Guiado Econômico, Autônomo ou Autônomo Econômico. A categoria segue os pares da família: a 01 autônoma é a 03, a 05 econômica é a 06.</p></div>
</div>
<h2 style="margin-top:34px">O que mudou da 4.0 para a 5.0</h2>
<ul class="lista">
<li><b>Tipo de projeto:</b> 40 tipos com a metodologia indicada por tamanho e os assuntos de plugins de cada um.</li>
<li><b>Quatro categorias em todas:</b> economia e autonomia visíveis em toda a família, respeitando os pares 01/03, 02/04 e 05/06.</li>
<li><b>Autônomo de verdade:</b> todo o código e toda a escrita sem perguntas. As chaves de API são pedidas só no fim, com o sistema pronto.</li>
<li><b>Opus sempre no comando.</b> O Fable saiu das escolhas e só entra por pedido de permissão.</li>
<li><b>Plugins:</b> 69 mapeados com origem e chave. A Claude decide e instala só na pasta do projeto.</li>
<li><b>Revisão final do Opus</b> em todas as metodologias, inclusive sobre o trabalho do Codex e do Antigravity.</li>
<li><b>Conexão real com as outras IAs:</b> o script acha o Codex e o Antigravity IDE e prova a ligação antes da 07 e da 08.</li>
</ul>''', 2)

# 3 menu
cards = "".join(f'<div class="m"><span class="num">{i+1:02d}</span><div><h3>{e(m["name"])}</h3><p class="short">{e(m["short"])}</p><p>{e(m["desc"])}</p></div></div>' for i, m in enumerate(M))
pagina(f'<h2>As oito metodologias</h2><p class="intro">O padrão da família: pares guiado e autônomo (01/03, 02/04), a equipe e a equipe econômica (05/06), e as duas formas de várias IAs (07/08).</p><div class="menu">{cards}</div>', 3)

# 4 categorias
lin = ""
for c in ("G", "GE", "A", "AE"):
    tds = ""
    for mid in [f"{i:02d}" for i in range(1, 9)]:
        r = d["route"][mid]
        if c not in r: tds += '<td class="off">—</td>'
        elif r[c] == mid: tds += f'<td class="on">{mid}{"-"+c if mid in ("07","08") or (c in ("GE","AE") and mid!="06") else ""}</td>'
        else: tds += f'<td>vira {r[c]}</td>'
    lin += f'<tr><th>{d["categories"][c]["name"]}</th>{tds}</tr>'
pagina(f'''<h2>As quatro categorias</h2>
<table class="tab cat"><tr><th>Escolha</th>{"".join(f"<th>{i:02d}</th>" for i in range(1,9))}</tr>{lin}</table>
<div class="tres">
<div><h3>Guiado</h3><p>Você vê o plano e aprova antes da execução. O agente só pergunta de novo se o escopo mudar.</p></div>
<div><h3>Econômico</h3><p>Começa com o mínimo, usa scripts locais, filtra os logs e não relê o que já leu. Resumos menores: 40 / 70 / 120 palavras. Nunca corta os testes obrigatórios.</p></div>
<div><h3>Autônomo</h3><p>Todo o código e toda a escrita sem perguntas. Chave de API não trava: o lugar de cada chave fica marcado, o teste usa simulação e a lista de chaves que faltam chega no fim. A única pergunta permitida no meio é o pedido de Fable.</p></div>
</div>
<p class="nota">05 e 06 são equipes autônomas por natureza. Para uma equipe com aprovação do plano, use 07 ou 08 em Guiado. Os códigos da 4.0 continuam aceitos: N = Guiado, A = Autônomo, E = Autônomo Econômico.</p>''', 4)

# 5-12 fichas
for i, m in enumerate(M):
    mid = f"{i+1:02d}"
    ficha = (KIT / "metodos" / f"{mid}.md").read_text(encoding="utf-8").split("\n")
    paras = [l for l in ficha if l and not l.startswith("#") and not l.startswith("Identificador") and not l.startswith("Categoria")]
    pagina(f'''<div class="ficha-top"><span class="numg">{mid}</span><div><h2>{e(m["name"])}</h2><p class="short">{e(m["short"])} · {pares[mid]}</p></div></div>
<div class="diag">{desenhos[mid]}</div>
<div class="duas"><div><h3>Quando usar</h3><p>{quando[mid]}</p><h3>Categorias</h3><div class="chips">{cats_do(mid)}</div><h3>Teto de agentes</h3><p>{tetos[mid]}</p></div>
<div><h3>Como trabalha</h3>{"".join(f"<p>{e(p)}</p>" for p in paras[:3])}</div></div>''', 5 + i)

# 13 projetos
nomes = {t[0]: t[1] for t in d["topics"]}
def _tab(ps):
    return '<table class="tab proj2"><tr><th>Projeto</th><th>P</th><th>M</th><th>G</th></tr>' + "".join(
        f'<tr><th>{e(p[1])}</th><td>{p[3][0]}</td><td>{p[3][1]}</td><td>{p[3][2]}</td></tr>' for p in ps) + '</table>'
_ps = d["projects"]; _meio = (len(_ps) + 1) // 2
pagina(f'''<h2>Tipos de projeto</h2><p class="intro">{len(_ps)} tipos com a metodologia de partida por tamanho (P pequeno, M médio, G grande). É só o ponto de partida: qualquer metodologia serve para qualquer projeto, e o tipo "Outro" cobre o que não está aqui. Depois, a categoria ajusta pelo par: um SaaS médio indica a 05; em Autônomo Econômico, vira 06. O motivo de cada sugestão está em PROJETOS.md.</p>
<div class="duas proj2w"><div>{_tab(_ps[:_meio])}</div><div>{_tab(_ps[_meio:])}</div></div>''', 13)

# 14 plugins
from collections import OrderedDict
g = OrderedDict()
for x in pl:
    if not x.get("reserva"): g.setdefault(x["tipo"], []).append(x)
blocos = "".join(f'<div class="pg"><h4>{e(t)} <i>{len(xs)}</i></h4><p>{", ".join(e(x["plugin"]) + ("" if x.get("revisado") else "*") for x in xs)}</p></div>' for t, xs in g.items())
proj_ch = "".join(f'<tr><th>{e(p[1])}</th><td>{", ".join(e(nomes[t]) for t in p[5])}</td><td>{e(p[6])}</td></tr>' for p in d["projects"][:8])
pagina(f'''<h2>Plugins por tipo</h2><p class="intro">A Claude escolhe, instala só na pasta do projeto, testa e descarta o que não serve. Qualidade, Segurança e Automação valem para todos. * não revisado no catálogo oficial: o agente lê o código antes de instalar.</p>
<div class="plug">{blocos}</div>
<p class="nota">Plugin que precisa de chave entra igual: a chave vai para a lista do fim. Nunca se cria conta, compra crédito ou sobe de plano. Fora da lista: filmcraft, superdesign e hypit.</p>''', 14)

# 15 liderança
fluxo = svg(
    no(20, 20, 180, 56, "Opus lidera", "todas as metodologias", MINT, True) +
    no(250, 20, 170, 56, "Problema travado", "3 tentativas, 3 caminhos", AMBER) +
    no(470, 20, 150, 56, "Pede permissão", "a você, com o custo", BLUE) +
    seta(200, 48, 248, 48) + seta(420, 48, 468, 48) +
    no(470, 120, 150, 56, "Fable", "só nesse problema", AMBER) + seta(545, 76, 545, 118) +
    no(250, 120, 170, 56, "Volta ao Opus", "segue o projeto", MINT) + seta(470, 148, 422, 148) +
    no(20, 120, 180, 56, "Enquanto espera", "faz o que não depende", BLUE) +
    revisao(220), 290)
pagina(f'''<h2>Liderança, Fable e entrega</h2>
<div class="diag">{fluxo}</div>
<div class="tres">
<div><h3>Plugins</h3><p>A Claude decide para todas as equipes. Codex e Antigravity recebem a lista de conectores que podem usar e não instalam nada sozinhos.</p></div>
<div><h3>Revisão final</h3><p>O Opus estuda o projeto inteiro, confere cada requisito, testa como o usuário usaria e corrige ou devolve. Nenhuma IA entrega direto.</p></div>
<div><h3>Entrega</h3><p>O que foi feito, o que foi testado, o que ficou sem teste, os plugins usados e a lista de chaves que faltam: qual, para quê, onde pegar, onde colar.</p></div>
</div>''', 15)

# 16 kit
pagina(f'''<h2>O kit</h2>
<table class="tab kit">
<tr><th>Arquivo</th><th>Para quê</th></tr>
<tr><th>BSPA_5_0.md</th><td>Instrução única. Anexe na conversa e diga “Inicie um novo projeto pela Metodologia BSPA”.</td></tr>
<tr><th>Seletor_BSPA_5_0.html</th><td>Abra no navegador: tipo de projeto, metodologia e categoria geram a instrução pronta. Funciona sem internet.</td></tr>
<tr><th>NUCLEO.md · CATEGORIAS.md</th><td>Regras comuns e as quatro categorias com os tetos de agentes.</td></tr>
<tr><th>metodos/01 a 08.md</th><td>Uma ficha por metodologia. O agente lê só a escolhida.</td></tr>
<tr><th>PROJETOS.md · FERRAMENTAS.md</th><td>Tipos de projeto com a metodologia indicada, e os assuntos com seus plugins.</td></tr>
<tr><th>plugins.json</th><td>Os 69 plugins com tipo, origem, revisão e chave. É daqui que a Claude instala.</td></tr>
<tr><th>CHECKPOINT · TAREFA (modelos)</th><td>Registro para retomar projetos longos e contrato de tarefa delegada.</td></tr>
<tr><th>bspa.py</th><td>Script local, sem IA: sugerir, metodo, estado, resumo, contar e conectar.</td></tr>
</table>
<pre>python bspa.py sugerir --projeto saas --tamanho medio
python bspa.py metodo 05 --categoria AE --projeto saas
python bspa.py conectar            # confere Claude, Codex e Antigravity
python bspa.py conectar --provar   # prova real, consome um pouco de cota</pre>
<p class="nota">O kit não troca o modelo, não instala nada sozinho e não publica nada. Confira com /model que o líder é o Opus.</p>''', 16)

css = f"""
@page{{size:A4;margin:0}}*{{box-sizing:border-box}}
html,body{{margin:0;background:#06090b;-webkit-print-color-adjust:exact;print-color-adjust:exact}}
body{{font:10.5pt/1.5 body,system-ui,sans-serif;color:#e6eeee}}
.page{{width:210mm;height:297mm;padding:18mm 17mm 16mm;position:relative;overflow:hidden;page-break-after:always;background:#06090b}}
.page:last-child{{page-break-after:auto}}
footer{{position:absolute;left:17mm;right:17mm;bottom:9mm;display:flex;justify-content:space-between;font:8.5pt ui-monospace,monospace;color:{SUB};border-top:1px solid {LINE};padding-top:3mm}}
h1,h2,h3,h4{{font-family:heading,sans-serif;margin:0;color:#f3f7f7}}
h2{{font-size:22pt;letter-spacing:-.03em;margin-bottom:5mm}}h3{{font-size:12pt;margin:4mm 0 1.5mm;color:{MINT}}}
p{{margin:0 0 2.5mm;color:#c8d6d5}}.intro{{font-size:11pt;margin-bottom:6mm;max-width:165mm}}
.capa{{height:100%;display:flex;flex-direction:column;justify-content:center}}
.kicker{{font:9.5pt ui-monospace,monospace;color:{MINT};letter-spacing:.08em;margin-top:10mm}}
.capa h1{{font-size:52pt;line-height:.98;letter-spacing:-.04em;margin:4mm 0 6mm}}.capa h1 span{{color:{MINT}}}
.lead{{font-size:13pt;max-width:150mm;color:#d4e1e0}}
.capa-num{{display:grid;grid-template-columns:repeat(4,1fr);margin:14mm 0;border-top:1px solid {LINE};border-bottom:1px solid {LINE}}}
.capa-num div{{padding:5mm 0 4mm}}.capa-num div+div{{border-left:1px solid {LINE};padding-left:5mm}}
.capa-num b{{display:block;font:700 30pt heading,sans-serif;color:{MINT}}}.capa-num span{{color:{SUB};font-size:9.5pt}}
.autor{{color:{SUB};font-size:10pt}}
.passos{{display:grid;grid-template-columns:repeat(3,1fr);gap:5mm}}.passos div{{background:{CARD};border:1px solid {LINE};border-radius:4mm;padding:5mm}}
.passos b{{font:700 26pt heading;color:{MINT}}}.passos h3{{color:#f3f7f7;margin-top:1mm}}
.lista{{padding-left:5mm;margin:0}}.lista li{{margin:0 0 2.6mm;color:#c8d6d5}}.lista b{{color:#f3f7f7}}
.menu{{display:grid;grid-template-columns:1fr 1fr;gap:4mm}}.m{{display:flex;gap:4mm;background:{CARD};border:1px solid {LINE};border-radius:4mm;padding:4mm}}
.num{{font:700 22pt heading;color:{MINT};line-height:1}}.m h3{{margin:0;color:#f3f7f7;font-size:11.5pt}}.short{{color:{MINT};font-size:9.5pt;margin:.5mm 0 1.5mm}}.m p{{font-size:9.5pt}}
.tab{{width:100%;border-collapse:collapse;font-size:9.5pt}}.tab th,.tab td{{border-bottom:1px solid {LINE};padding:2.4mm 2mm;text-align:left;vertical-align:top}}
.tab tr:first-child th{{color:{MINT};font:9pt ui-monospace,monospace;border-bottom:1px solid {MINT}}}
.cat td{{text-align:center;color:{SUB}}}.cat td.on{{color:#061a16;background:{MINT};font-weight:700}}.cat td.off{{color:#4a5a5a}}
.tres{{display:grid;grid-template-columns:repeat(3,1fr);gap:5mm;margin-top:7mm}}.tres div{{background:{CARD};border:1px solid {LINE};border-radius:4mm;padding:4mm}}.tres h3{{margin-top:0}}.tres p{{font-size:9.5pt}}
.nota{{margin-top:6mm;font-size:9.5pt;color:{SUB};border-left:2px solid {AMBER};padding-left:3mm}}
.ficha-top{{display:flex;gap:5mm;align-items:center;margin-bottom:4mm}}.numg{{font:700 44pt heading;color:{MINT};line-height:1}}.ficha-top h2{{margin:0}}
.diag{{background:#0a1012;border:1px solid {LINE};border-radius:4mm;padding:5mm;margin:2mm 0 4mm}}
.duas{{display:grid;grid-template-columns:1fr 1.25fr;gap:7mm}}.duas p{{font-size:9.8pt}}
.chips{{display:flex;flex-wrap:wrap;gap:2mm}}.chip{{font-size:8.8pt;border:1px solid {LINE};border-radius:20px;padding:1mm 3mm;color:#d6e2e2}}
.chip.on{{background:#0b2c25;border-color:{MINT};color:{MINT}}}.chip.off{{color:#5b6b6b;border-style:dashed}}
.proj2 th,.proj2 td{{padding:.75mm 1.4mm;font-size:8.2pt;line-height:1.2}}.proj2 td{{text-align:center;color:{MINT};font-weight:700;font-family:heading;width:7mm}}.proj2w{{gap:5mm;grid-template-columns:1fr 1fr}}
.proj th small{{display:block;font-weight:400;color:{SUB};font-size:8pt}}.proj td{{text-align:center;color:{MINT};font-weight:700;font-family:heading}}.proj td.why{{text-align:left;color:#c8d6d5;font-weight:400;font-family:body;font-size:8.6pt}}
.proj th,.proj td{{padding:1.1mm 1.6mm}}.proj tr th:first-child{{width:72mm}}.proj th small{{font-size:7.4pt!important;line-height:1.25}}.proj td.why{{font-size:8.1pt!important;line-height:1.3}}
.plug{{display:grid;grid-template-columns:1fr 1fr;gap:2.5mm 6mm}}.pg h4{{font-size:10pt;color:{MINT}}}.pg h4 i{{font-style:normal;color:{SUB};font:8.5pt ui-monospace}}.pg p{{font-size:8.8pt;margin:.5mm 0 0}}
.kit th{{width:58mm;color:#f3f7f7;font-family:heading}}
pre{{background:#0a1012;border:1px solid {LINE};border-radius:3mm;padding:4mm;font:9pt ui-monospace,monospace;color:{MINT};margin-top:6mm;white-space:pre-wrap}}
"""
doc = f'<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8"><title>Metodologia BSPA 5.0</title><style>{fontes}\n{css}</style></head><body>{"".join(P)}</body></html>'
SAIDA.write_text(doc, encoding="utf-8")
print("ok", len(P), "páginas")
