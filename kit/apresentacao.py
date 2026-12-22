"""BSPA · Apresentação do projeto em PDF, com custo zero (5.5.0).

Sem IA e só com a biblioteca padrão: lê a ficha do projeto (.bspa/apresentacao.json: o Opus escreve só o curto,
o kit completa o resto) e monta um PDF de 5 páginas (A4 paisagem) em HTML + desenhos SVG feitos por código: capa,
o que vai ser construído, a tela principal, outras telas e como vai ser feito.
O HTML vira PDF no navegador que já existe na máquina (Edge ou Chrome, invisível: --headless --print-to-pdf).
Sem navegador: o Playwright, se estiver instalado. Sem nenhum dos dois: avisa e o projeto segue sem o PDF.

Presentation of the project as a PDF at zero cost: no AI, standard library only. The browser already on the machine
(Edge or Chrome, headless) prints the HTML to PDF.
"""
import base64
import html
import math
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

AQUI = Path(__file__).resolve().parent
ICONE = AQUI / "bspa-icone.png"
EN = False


def T(pt, en):
    return en if EN else pt


FUNDO, TINTA, SUAVE, CIANO = "#08121F", "#EAF2FA", "#93A9BF", "#29D7FF"
COR_IA = {"Claude": "#F2A65A", "Codex": "#5FD3B0", "Antigravity": "#A98BFF", "OpenCode": "#4FA3FF"}
# Telas de exemplo: tela clara dentro da página escura, como um monitor ligado.
UI = {"fundo": "#F3F6FA", "cartao": "#FFFFFF", "borda": "#E1E7EF", "texto": "#14202E", "suave": "#6B7C8F",
      "menu": "#0E1B2B", "ok": "#1FA97A", "alerta": "#E8A317", "erro": "#E0485B", "acento": "#1497C4", "roxo": "#7C5CE0"}
FONTE = "Segoe UI Variable Text, Segoe UI, system-ui, -apple-system, Helvetica, Arial, sans-serif"
FONTE_T = "Segoe UI Variable Display, Segoe UI, system-ui, -apple-system, Helvetica, Arial, sans-serif"
e = html.escape

# Tipo do projeto (chave do cardápio, regras.json) -> modelo de tela.
MODELO_DO_TIPO = {
    "site": "site", "design": "site", "marketing": "site", "docs": "site", "pesquisa": "site", "video": "site",
    "loja": "loja", "marketplace": "loja", "cursos": "loja",
    "webapp": "sistema", "saas": "sistema", "admin": "sistema", "crm": "sistema", "erp": "sistema",
    "agenda": "sistema", "banco": "sistema", "manutencao": "sistema", "grande": "sistema", "migracao": "sistema",
    "refatoracao": "sistema", "planilha": "sistema", "desktop": "sistema", "outro": "sistema",
    "dashboard": "dashboard", "relatorio": "dashboard", "ml": "dashboard",
    "android": "app", "jogo": "app",
    "bot": "bot", "voz": "bot", "chatsite": "bot", "rag": "bot",
    "api": "api", "mcp": "api", "extensao": "api", "infra": "api", "coleta": "api", "pipeline": "api",
    "iot": "api", "seguranca": "api",
}
MODELOS = ("dashboard", "site", "loja", "sistema", "app", "bot", "api")


def modelo_de(ficha):
    m = (ficha.get("modelo") or "").lower()
    if m in MODELOS:
        return m
    return MODELO_DO_TIPO.get((ficha.get("tipo_chave") or "").lower(), "sistema")


def corta(t, n):
    t = str(t)
    return t if len(t) <= n else t[:max(1, n - 1)].rstrip() + "…"


def quebra(t, n, max_linhas=3):
    palavras, linha, linhas = str(t).split(), "", []
    for pz in palavras:
        if linha and len(linha + " " + pz) > n:
            linhas.append(linha)
            linha = pz
        else:
            linha = (linha + " " + pz).strip()
    if linha:
        linhas.append(linha)
    if len(linhas) > max_linhas:
        linhas = linhas[:max_linhas]
        linhas[-1] = corta(linhas[-1] + " …", n)
    return linhas


def svg(w, h, corpo, classe="tela"):
    return f'<svg viewBox="0 0 {w} {h}" class="{classe}" font-family="{FONTE}">{corpo}</svg>'


def robo(nome, x, y, s=2.2):
    """Robozinho do BSPA na cor da IA (o mesmo desenho do escritório)."""
    c = COR_IA.get(nome, "#9DB3C6")
    return (f'<g transform="translate({x},{y}) scale({s})" shape-rendering="crispEdges">'
            f'<rect x="10" y="2" width="2" height="5" fill="#2a2f3a"/><rect x="9" y="1" width="4" height="2" fill="{c}"/>'
            f'<rect x="3" y="7" width="16" height="12" rx="2" fill="#2a2f3a"/><rect x="4" y="8" width="14" height="10" rx="1" fill="{c}"/>'
            '<rect x="6" y="11" width="10" height="5" fill="#102335"/><rect x="8" y="12" width="2" height="3" fill="#60F5FF"/>'
            '<rect x="12" y="12" width="2" height="3" fill="#60F5FF"/><rect x="7" y="20" width="8" height="6" fill="#2a2f3a"/>'
            f'<rect x="8" y="20" width="6" height="5" fill="{c}"/></g>')


def serie(n, base, var, semente):
    r = random.Random(semente)
    v, out = base, []
    for i in range(n):
        v = max(base * .45, v + r.uniform(-var, var) + math.sin(i / 2.3) * var * .6)
        out.append(v)
    return out


def linha_svg(valores, w, h, cor, area=True):
    mx, mn = max(valores) * 1.08, min(valores) * .85
    pts = [(i * w / (len(valores) - 1), h - (v - mn) / (mx - mn) * h) for i, v in enumerate(valores)]
    d = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    a = f'<path d="{d} L{w},{h} L0,{h} Z" fill="{cor}" fill-opacity=".12"/>' if area else ""
    grade = "".join(f'<line x1="0" y1="{h*k/4:.1f}" x2="{w}" y2="{h*k/4:.1f}" stroke="{UI["borda"]}"/>' for k in range(1, 4))
    return f'{grade}{a}<path d="{d}" fill="none" stroke="{cor}" stroke-width="2.2" stroke-linejoin="round"/>'


def txt(x, y, t, tam=12, cor=None, peso=400, ancora="start"):
    return (f'<text x="{x:.1f}" y="{y:.1f}" fill="{cor or UI["texto"]}" font-size="{tam}" font-weight="{peso}" '
            f'text-anchor="{ancora}">{e(str(t))}</text>')


def caixa(x, y, w, h, rx=10, fill=None, borda=True):
    b = f' stroke="{UI["borda"]}"' if borda else ""
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" fill="{fill or UI["cartao"]}"{b}/>'


def pilula(x, y, t, cor, w=56):
    return (f'<rect x="{x:.1f}" y="{y-12:.1f}" width="{w}" height="17" rx="8" fill="{cor}" fill-opacity=".15"/>'
            + txt(x + w / 2, y, corta(t, 9), 10, cor, 700, "middle"))


def botao(x, y, w, t, cor=None, cheio=True, h=28):
    cor = cor or UI["acento"]
    fundo = cor if cheio else UI["cartao"]
    return (f'<rect x="{x:.1f}" y="{y:.1f}" width="{w}" height="{h}" rx="7" fill="{fundo}" stroke="{cor}"/>'
            + txt(x + w / 2, y + h / 2 + 4, corta(t, int(w / 7)), 11.5, "#fff" if cheio else cor, 600, "middle"))


# ---------------------------------------------------------------- dados de exemplo (curtos, sempre presentes)

def _exemplos(p):
    ex = [str(x) for x in (p.get("exemplos") or []) if str(x).strip()]
    base = [T("Exemplo ", "Sample ") + str(i + 1) for i in range(12)]
    return (ex + base[len(ex):])[:12] if len(ex) < 12 else ex[:12]


def _indicadores(p):
    ind = [k for k in (p.get("indicadores") or []) if isinstance(k, dict)]
    padrao = [{"rotulo": T("Ativos", "Active"), "valor": "128", "detalhe": T("hoje", "today")},
              {"rotulo": T("Novos", "New"), "valor": "24", "detalhe": T("+8% na semana", "+8% this week")},
              {"rotulo": T("Pendentes", "Pending"), "valor": "7", "detalhe": T("para hoje", "for today")},
              {"rotulo": T("Concluídos", "Done"), "valor": "93%", "detalhe": T("no mês", "this month")}]
    return (ind + padrao[len(ind):])[:4]


def _partes(p):
    return [x for x in (p.get("partes") or []) if isinstance(x, dict) and x.get("titulo")][:6] or \
        [{"titulo": T("Tela principal", "Main screen"), "texto": ""}]


def _menu(p, n=7):
    return [corta(x["titulo"], 16) for x in _partes(p)][:n]


def _itens(p):
    return corta(p.get("itens") or T("Itens", "Items"), 22)


def _valor(i):
    return [89.9, 149.0, 59.9, 219.0, 39.9, 129.0, 74.5, 299.0, 49.9, 99.0, 179.0, 24.9][i % 12]


def _preco(i, v=None):
    v = _valor(i) if v is None else v
    s = f"{v:,.2f}"
    return ("$ " + s) if EN else ("R$ " + s.replace(",", "X").replace(".", ",").replace("X", "."))


def _imagem(x, y, w, h, semente, rx=8):
    """Lugar de imagem: degradê com formas simples (nada de foto inventada)."""
    r = random.Random(semente)
    c1, c2 = r.choice([("#CFE8F5", "#8CC7E6"), ("#E5DDFB", "#B9A6F2"), ("#D6F2E7", "#8ED8BC"), ("#FBE7CF", "#F2BE80")])
    gid = f"g{semente}"
    return (f'<defs><linearGradient id="{gid}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{c1}"/>'
            f'<stop offset="1" stop-color="{c2}"/></linearGradient></defs>'
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" fill="url(#{gid})"/>'
            f'<circle cx="{x+w*.72:.1f}" cy="{y+h*.34:.1f}" r="{min(w,h)*.12:.1f}" fill="#fff" fill-opacity=".55"/>'
            f'<path d="M{x+w*.08:.1f},{y+h*.9:.1f} L{x+w*.38:.1f},{y+h*.5:.1f} L{x+w*.58:.1f},{y+h*.72:.1f} '
            f'L{x+w*.72:.1f},{y+h*.58:.1f} L{x+w*.92:.1f},{y+h*.9:.1f} Z" fill="#fff" fill-opacity=".45"/>')


# ---------------------------------------------------------------- modelo: dashboard (o do protótipo aprovado)

def _lateral(p, w, h, ativo=0):
    s = [f'<rect width="{w}" height="{h}" rx="12" fill="{UI["fundo"]}"/>',
         f'<rect width="150" height="{h}" rx="12" fill="{UI["menu"]}"/><rect x="138" width="12" height="{h}" fill="{UI["menu"]}"/>',
         f'<circle cx="26" cy="30" r="9" fill="{CIANO}"/>' + txt(42, 35, corta(p["nome"], 13), 13.5, "#fff", 700)]
    for i, m in enumerate(_menu(p) + [T("Ajustes", "Settings")]):
        y = 72 + i * 34
        if y > h - 20:
            break
        if i == ativo:
            s.append(f'<rect x="10" y="{y-20}" width="128" height="30" rx="7" fill="#1C3350"/>')
        s.append(f'<rect x="22" y="{y-10}" width="10" height="10" rx="2" fill="{CIANO if i == ativo else "#4A6380"}"/>'
                 + txt(42, y, m, 12.5, "#fff" if i == ativo else "#9FB3C8"))
    return s


def _kpis(p, x0, y, w, h=84):
    s = []
    kw = (w - 3 * 12) / 4
    cores = [UI["ok"], UI["acento"], UI["alerta"], UI["roxo"]]
    for i, k in enumerate(_indicadores(p)):
        x = x0 + i * (kw + 12)
        cor = cores[i]
        s.append(caixa(x, y, kw, h) + f'<rect x="{x:.1f}" y="{y}" width="4" height="{h}" rx="2" fill="{cor}"/>'
                 + txt(x + 16, y + 24, corta(k.get("rotulo", ""), int(kw / 6.6)), 11.5, UI["suave"])
                 + txt(x + 16, y + 56, corta(k.get("valor", ""), int(kw / 14)), 25, UI["texto"], 700)
                 + txt(x + 16, y + 74, corta(k.get("detalhe", ""), int(kw / 6.2)), 10.5, cor, 600))
    return s


def tela_dashboard(p, w=900, h=470):
    s = _lateral(p, w, h)
    x0 = 170
    ex = _exemplos(p)
    s.append(txt(x0, 36, T("Visão geral", "Overview"), 19, None, 700) + txt(x0, 54, T("Hoje · atualizado agora", "Today · updated now"), 11.5, UI["suave"])
             + botao(w - 150, 20, 128, T("+ Novo", "+ New")))
    s += _kpis(p, x0, 70, w - x0 - 20)
    gw = (w - x0 - 20) * .58
    s.append(caixa(x0, 168, gw, h - 188) + txt(x0 + 16, 192, corta(p.get("grafico") or T("Movimento do dia", "Activity today"), 40), 13, None, 700)
             + f'<g transform="translate({x0+16},208)">{linha_svg(serie(24, 700, 160, 7), gw-32, h-260, UI["acento"])}</g>')
    for j, hr in enumerate(["0h", "6h", "12h", "18h", "23h"]):
        s.append(txt(x0 + 16 + (gw - 32) * j / 4, h - 30, hr, 10, UI["suave"], 400, "middle"))
    bx, bw = x0 + gw + 12, w - 20 - (x0 + gw + 12)
    s.append(caixa(bx, 168, bw, h - 188) + txt(bx + 16, 192, _itens(p), 13, None, 700)
             + txt(bx + bw - 16, 192, T("ao vivo", "live"), 11, UI["suave"], 400, "end"))
    r = random.Random(3)
    for i in range(40):
        col, lin = i % 10, i // 10
        cx, cy = bx + 22 + col * (bw - 44) / 9, 218 + lin * 24
        est = UI["erro"] if i in (13, 31) else UI["alerta"] if i == 26 else UI["ok"]
        s.append(f'<circle cx="{cx:.1f}" cy="{cy}" r="7.5" fill="{est}" fill-opacity="{.9 if est != UI["ok"] else .25 + r.random()*.5:.2f}"/>')
    ly = 218 + 4 * 24 + 8
    estados = [(T("Ok", "Ok"), UI["ok"]), (T("Ok", "Ok"), UI["ok"]), (T("Erro", "Error"), UI["erro"]), (T("Ok", "Ok"), UI["ok"]),
               (T("Lento", "Slow"), UI["alerta"])]
    for i, nome in enumerate(ex[:5]):
        y = ly + i * 25
        s.append(f'<line x1="{bx+12:.1f}" y1="{y-16}" x2="{bx+bw-12:.1f}" y2="{y-16}" stroke="{UI["borda"]}"/>'
                 + txt(bx + 16, y, corta(nome, int((bw - 90) / 6.4)), 11.5) + pilula(bx + bw - 72, y, *estados[i]))
    return svg(w, h, "".join(s))


def tela_detalhe(p, w=440, h=330):
    ex = _exemplos(p)
    s = [f'<rect width="{w}" height="{h}" rx="12" fill="{UI["fundo"]}"/>',
         txt(20, 34, corta(ex[0], 22), 17, None, 700), pilula(20, 57, T("Ativo", "Active"), UI["ok"], 62),
         txt(92, 58, T("Atualizado há 2 min", "Updated 2 min ago"), 11, UI["suave"])]
    for i, (b, cor) in enumerate([(T("Editar", "Edit"), UI["acento"]), (T("Pausar", "Pause"), UI["alerta"]), (T("Remover", "Remove"), UI["erro"])]):
        s.append(botao(w - 20 - (3 - i) * 70, 16, 64, b, cor, i == 0, 26))
    s.append(caixa(20, 78, w - 40, 96) + txt(34, 98, T("Últimas 24 horas", "Last 24 hours"), 11, UI["suave"])
             + f'<g transform="translate(34,108)">{linha_svg(serie(30, 1.4, .35, 11), w-68, 54, UI["ok"])}</g>')
    s.append(caixa(20, 186, w - 40, h - 206) + txt(34, 206, T("Registro recente", "Recent log"), 12, None, 700))
    reg = [("14:32", T(f"{corta(ex[1], 20)} atualizado", f"{corta(ex[1], 20)} updated"), UI["ok"]),
           ("14:20", T("Alerta resolvido sozinho", "Alert resolved by itself"), UI["alerta"]),
           ("13:58", T("Ajuste salvo pelo painel", "Setting saved from the panel"), UI["acento"]),
           ("13:41", T(f"Novo registro: {corta(ex[2], 18)}", f"New record: {corta(ex[2], 18)}"), UI["suave"])]
    for i, (hr, t, cor) in enumerate(reg):
        y = 230 + i * 22
        s.append(f'<circle cx="38" cy="{y-4}" r="4" fill="{cor}"/>' + txt(50, y, hr, 10.5, UI["suave"]) + txt(90, y, corta(t, 44), 11))
    return svg(w, h, "".join(s))


def tela_barras(p, w=440, h=330, titulo=None, nota=None):
    ex = _exemplos(p)
    s = [f'<rect width="{w}" height="{h}" rx="12" fill="{UI["fundo"]}"/>',
         txt(20, 34, titulo or T("Relatório", "Report"), 17, None, 700),
         txt(20, 54, T("Este mês · comparado ao anterior", "This month · compared with last"), 11, UI["suave"]),
         f'<rect x="20" y="64" width="{w-40}" height="8" rx="4" fill="{UI["borda"]}"/>'
         f'<rect x="20" y="64" width="{(w-40)*.62:.0f}" height="8" rx="4" fill="{UI["acento"]}"/>']
    vals = [8.2, 6.9, 5.1, 3.8, 2.9, 2.2]
    for i, (nome, v) in enumerate(zip(ex, vals)):
        y = 92 + i * 28
        bw = (w - 200) * v / vals[0]
        s.append(txt(20, y + 12, corta(nome, 14), 11.5)
                 + f'<rect x="120" y="{y}" width="{bw:.0f}" height="16" rx="4" fill="{UI["alerta"] if i == 0 else UI["acento"]}" fill-opacity="{1 if i == 0 else .75}"/>'
                 + txt(126 + bw, y + 12, f"{v*10:.0f}", 10.5, UI["suave"]))
    s.append(f'<rect x="20" y="{h-46}" width="{w-40}" height="30" rx="8" fill="{UI["alerta"]}" fill-opacity=".12"/>'
             + txt(34, h - 27, corta(nota or T(f"{ex[0]} subiu 18% e pede atenção", f"{ex[0]} went up 18% and needs attention"), 58), 11, "#9A6A00", 600))
    return svg(w, h, "".join(s))


# ---------------------------------------------------------------- modelo: site / landing

def _navegador(w, h, endereco):
    return (f'<rect width="{w}" height="{h}" rx="12" fill="#fff"/>'
            f'<rect width="{w}" height="34" rx="12" fill="#E9EEF4"/><rect y="22" width="{w}" height="12" fill="#E9EEF4"/>'
            + "".join(f'<circle cx="{18+i*16}" cy="17" r="5" fill="{c}"/>' for i, c in enumerate(("#F26B6B", "#F2C14E", "#5BC77A")))
            + f'<rect x="80" y="8" width="{w-160}" height="18" rx="9" fill="#fff"/>' + txt(w / 2, 21, corta(endereco, 50), 10.5, UI["suave"], 400, "middle"))


def _slug(t):
    s = re.sub(r"[^a-z0-9]+", "", str(t).lower().encode("ascii", "ignore").decode())
    return (s or "projeto")[:24]


def tela_site(p, w=900, h=470):
    s = [_navegador(w, h, _slug(p["nome"]) + ".com.br")]
    menu = _menu(p, 4)
    s.append(f'<circle cx="34" cy="62" r="9" fill="{UI["acento"]}"/>' + txt(50, 67, corta(p["nome"], 22), 14, None, 700))
    for i, m in enumerate(menu):
        s.append(txt(w - 330 + i * 78, 67, corta(m, 11), 11.5, UI["suave"]))
    linhas = quebra(p["nome"], 22, 2)
    for i, l in enumerate(linhas):
        s.append(txt(40, 140 + i * 40, l, 34, UI["texto"], 700))
    yb = 140 + len(linhas) * 40
    for i, l in enumerate(quebra(p.get("resumo", ""), 56, 3)):
        s.append(txt(40, yb + i * 20, l, 13, UI["suave"]))
    s.append(botao(40, yb + 78, 150, p.get("chamada") or T("Quero conhecer", "Get started"), UI["acento"], True, 36)
             + botao(202, yb + 78, 120, T("Saiba mais", "Learn more"), UI["acento"], False, 36))
    s.append(_imagem(w * .55, 92, w * .41, 236, 21, 14))
    s.append(f'<rect x="{w*.55+18:.1f}" y="268" width="170" height="44" rx="10" fill="#fff" stroke="{UI["borda"]}"/>'
             + txt(w * .55 + 32, 286, corta(_indicadores(p)[0]["rotulo"], 22), 10.5, UI["suave"])
             + txt(w * .55 + 32, 303, corta(_indicadores(p)[0]["valor"], 16), 13, UI["texto"], 700))
    cw = (w - 80 - 2 * 16) / 3
    for i, x in enumerate(_partes(p)[:3]):
        cx = 40 + i * (cw + 16)
        s.append(caixa(cx, 350, cw, 96, 12, "#F7F9FC") + f'<rect x="{cx+16:.1f}" y="366" width="26" height="26" rx="7" fill="{[UI["acento"], UI["ok"], UI["roxo"]][i]}" fill-opacity=".2"/>'
                 + txt(cx + 52, 384, corta(x["titulo"], int((cw - 60) / 7.2)), 13, None, 700))
        for k, l in enumerate(quebra(x.get("texto", ""), int((cw - 32) / 6.1), 2)):
            s.append(txt(cx + 16, 414 + k * 16, l, 11, UI["suave"]))
    return svg(w, h, "".join(s))


def tela_site_secoes(p, w=440, h=330):
    ex = _exemplos(p)
    s = [_navegador(w, h, _slug(p["nome"]) + ".com.br/#contato"), txt(24, 66, T("Fale com a gente", "Talk to us"), 17, None, 700),
         txt(24, 86, T("Resposta no mesmo dia.", "Reply on the same day."), 11, UI["suave"])]
    for i, rot in enumerate([T("Nome", "Name"), T("E-mail ou WhatsApp", "E-mail or WhatsApp"), T("Mensagem", "Message")]):
        y = 104 + i * 50
        alto = 56 if i == 2 else 28
        s.append(txt(24, y + 8, rot, 10.5, UI["suave"]) + caixa(24, y + 14, 220, alto, 7, "#F7F9FC"))
    s.append(botao(24, 278, 120, T("Enviar", "Send"), UI["acento"], True, 30))
    s.append(caixa(264, 104, w - 288, 200, 12, "#F7F9FC") + txt(280, 128, T("O que dizem", "What people say"), 12, None, 700))
    for i in range(2):
        y = 150 + i * 74
        s.append(f'<circle cx="294" cy="{y+4}" r="12" fill="{[UI["acento"], UI["roxo"]][i]}" fill-opacity=".25"/>'
                 + txt(314, y + 8, corta(ex[i], 16), 11, None, 700)
                 + txt(280, y + 30, T("“Atendimento rápido,", "“Fast service,"), 10.5, UI["suave"])
                 + txt(280, y + 45, T("recomendo muito.”", "highly recommended.”"), 10.5, UI["suave"]))
    return svg(w, h, "".join(s))


def _celular(x, y, w, h, corpo):
    return (f'<g transform="translate({x:.1f},{y:.1f})"><rect width="{w}" height="{h}" rx="22" fill="#0E1B2B"/>'
            f'<rect x="7" y="7" width="{w-14}" height="{h-14}" rx="16" fill="#fff"/>'
            f'<rect x="{w/2-22:.1f}" y="12" width="44" height="7" rx="3.5" fill="#0E1B2B"/>{corpo}</g>')


def tela_site_celular(p, w=440, h=330):
    pw, ph = 150, 300
    corpo = [txt(20, 44, corta(p["nome"], 16), 12, None, 700)]
    for i, l in enumerate(quebra(p["nome"], 14, 2)):
        corpo.append(txt(20, 78 + i * 20, l, 17, None, 700))
    corpo.append(_imagem(18, 124, pw - 36, 84, 33, 8) + botao(18, 220, pw - 36, T("Quero conhecer", "Get started"), UI["acento"], True, 26))
    for k, l in enumerate(quebra(p.get("resumo", ""), 22, 2)):
        corpo.append(txt(20, 266 + k * 13, l, 9.5, UI["suave"]))
    s = [f'<rect width="{w}" height="{h}" rx="12" fill="{UI["fundo"]}"/>', _celular(30, 15, pw, ph, "".join(corpo))]
    s.append(txt(206, 70, T("No celular", "On the phone"), 17, None, 700))
    itens = [T("Abre rápido, mesmo no 4G", "Opens fast, even on 4G"), T("Botões grandes e fáceis", "Big, easy buttons"),
             T("Mesmo visual do computador", "Same look as on the computer"), T("Pronto para o Google achar", "Ready for Google to find")]
    for i, t in enumerate(itens):
        y = 104 + i * 34
        s.append(f'<circle cx="214" cy="{y-4}" r="8" fill="{UI["ok"]}" fill-opacity=".2"/>'
                 f'<path d="M210,{y-4} l3,3 l5,-6" stroke="{UI["ok"]}" stroke-width="2" fill="none"/>' + txt(230, y, corta(t, 30), 11.5))
    return svg(w, h, "".join(s))


# ---------------------------------------------------------------- modelo: loja

def tela_loja(p, w=900, h=470):
    ex = _exemplos(p)
    s = [_navegador(w, h, _slug(p["nome"]) + ".com.br"),
         f'<circle cx="34" cy="62" r="9" fill="{UI["roxo"]}"/>' + txt(50, 67, corta(p["nome"], 20), 14, None, 700),
         caixa(260, 48, 360, 30, 15, "#F3F6FA") + txt(278, 67, T("Buscar produtos…", "Search products…"), 11.5, UI["suave"]),
         botao(w - 150, 48, 120, T("Carrinho (2)", "Cart (2)"), UI["roxo"], True, 30)]
    for i, m in enumerate(_menu(p, 5)):
        s.append(txt(40 + i * 120, 104, corta(m, 15), 11.5, UI["suave"] if i else UI["texto"], 600 if not i else 400))
    s.append(_imagem(30, 118, w - 60, 92, 41, 12) + txt(56, 156, corta(p.get("chamada") or T("Ofertas da semana", "Deals of the week"), 34), 22, "#0E1B2B", 700)
             + txt(56, 180, T("Frete grátis acima de R$ 199", "Free shipping over $ 199"), 12, "#0E1B2B"))
    cw = (w - 60 - 3 * 14) / 4
    for i in range(4):
        x = 30 + i * (cw + 14)
        s.append(caixa(x, 224, cw, 226, 12) + _imagem(x + 10, 234, cw - 20, 120, 50 + i, 8)
                 + txt(x + 14, 376, corta(ex[i], int(cw / 7.3)), 12.5, None, 600)
                 + txt(x + 14, 396, _preco(i), 14, UI["texto"], 700)
                 + txt(x + 14, 412, T("ou 3x sem juros", "or 3 interest-free payments"), 9.5, UI["suave"])
                 + botao(x + 14, 418, cw - 28, T("Comprar", "Buy"), UI["roxo"], i == 0, 24))
    return svg(w, h, "".join(s))


def tela_produto(p, w=440, h=330):
    ex = _exemplos(p)
    s = [f'<rect width="{w}" height="{h}" rx="12" fill="{UI["fundo"]}"/>', _imagem(20, 20, 180, 200, 61, 10)]
    for i in range(3):
        s.append(_imagem(20 + i * 62, 230, 54, 54, 62 + i, 6))
    s.append(txt(218, 44, corta(ex[0], 22), 16, None, 700) + txt(218, 64, "★★★★★  4,8 (126)" if not EN else "★★★★★  4.8 (126)", 11, UI["alerta"])
             + txt(218, 98, _preco(0), 22, None, 700) + txt(218, 116, T("em até 3x sem juros", "up to 3 interest-free payments"), 10.5, UI["suave"]))
    for i, t in enumerate([T("Tamanho", "Size"), T("Cor", "Color")]):
        y = 140 + i * 42
        s.append(txt(218, y, t, 10.5, UI["suave"]))
        for k in range(4):
            s.append(f'<rect x="{218+k*36}" y="{y+6}" width="30" height="22" rx="6" fill="{UI["cartao"]}" stroke="{UI["roxo"] if k == 1 else UI["borda"]}"/>')
    s.append(botao(218, 232, 196, T("Adicionar ao carrinho", "Add to cart"), UI["roxo"], True, 32)
             + txt(218, 286, T("Chega em 2 a 5 dias úteis", "Arrives in 2 to 5 business days"), 10.5, UI["ok"], 600))
    return svg(w, h, "".join(s))


def tela_carrinho(p, w=440, h=330):
    ex = _exemplos(p)
    s = [f'<rect width="{w}" height="{h}" rx="12" fill="{UI["fundo"]}"/>', txt(20, 34, T("Seu carrinho", "Your cart"), 17, None, 700)]
    for i in range(3):
        y = 52 + i * 62
        s.append(caixa(20, y, w - 40, 54, 10) + _imagem(30, y + 7, 40, 40, 70 + i, 6)
                 + txt(82, y + 24, corta(ex[i], 24), 12, None, 600) + txt(82, y + 42, T("Qtd. 1", "Qty 1"), 10.5, UI["suave"])
                 + txt(w - 34, y + 32, _preco(i), 12.5, None, 700, "end"))
    s.append(f'<line x1="20" y1="248" x2="{w-20}" y2="248" stroke="{UI["borda"]}"/>' + txt(20, 270, T("Total", "Total"), 13, None, 700)
             + txt(w - 20, 270, _preco(None, sum(_valor(i) for i in range(3))), 15, None, 700, "end") + botao(20, 284, w - 40, T("Finalizar compra (Pix ou cartão)", "Checkout (card or wallet)"), UI["ok"], True, 30))
    return svg(w, h, "".join(s))


# ---------------------------------------------------------------- modelo: sistema (lista e formulário)

def tela_sistema(p, w=900, h=470):
    ex = _exemplos(p)
    s = _lateral(p, w, h)
    x0 = 170
    s.append(txt(x0, 36, _itens(p), 19, None, 700) + txt(x0, 54, T(f"{len(ex)*11} registros · 3 filtros", f"{len(ex)*11} records · 3 filters"), 11.5, UI["suave"])
             + caixa(w - 420, 20, 250, 30, 8) + txt(w - 404, 40, T("Buscar…", "Search…"), 11.5, UI["suave"])
             + botao(w - 150, 20, 128, T("+ Novo", "+ New")))
    tw = w - x0 - 20
    s.append(caixa(x0, 68, tw, h - 88))
    cols = [(T("Nome", "Name"), 0), (T("Responsável", "Owner"), .36), (T("Data", "Date"), .58), (T("Situação", "Status"), .74), ("", .92)]
    s.append(f'<rect x="{x0}" y="68" width="{tw}" height="34" rx="10" fill="#F7F9FC"/>')
    for c, f in cols:
        s.append(txt(x0 + 18 + tw * f, 90, c, 11, UI["suave"], 700))
    pessoas = ["Ana", "Bruno", "Carla", "Diego", "Elisa", "Fábio", "Gabi", "Hugo", "Iara"]
    est = [(T("Ativo", "Active"), UI["ok"]), (T("Pendente", "Pending"), UI["alerta"]), (T("Ativo", "Active"), UI["ok"]),
           (T("Atrasado", "Late"), UI["erro"]), (T("Ativo", "Active"), UI["ok"]), (T("Novo", "New"), UI["acento"])]
    for i in range(9):
        y = 128 + i * 35
        if y > h - 30:
            break
        s.append(f'<line x1="{x0+12}" y1="{y-21}" x2="{x0+tw-12}" y2="{y-21}" stroke="{UI["borda"]}"/>'
                 + f'<rect x="{x0+18}" y="{y-11}" width="12" height="12" rx="3" fill="none" stroke="{UI["borda"]}"/>'
                 + txt(x0 + 40, y, corta(ex[i % len(ex)], int(tw * .33 / 6.6)), 12) + txt(x0 + 18 + tw * .36, y, pessoas[i], 12, UI["suave"])
                 + txt(x0 + 18 + tw * .58, y, f"{12+i:02d}/01", 12, UI["suave"]) + pilula(x0 + 18 + tw * .74, y, *est[i % 6], 64)
                 + txt(x0 + tw - 30, y, "···", 14, UI["suave"], 700, "middle"))
    return svg(w, h, "".join(s))


def tela_formulario(p, w=440, h=330):
    ex = _exemplos(p)
    s = [f'<rect width="{w}" height="{h}" rx="12" fill="{UI["fundo"]}"/>',
         txt(20, 34, T("Novo registro", "New record"), 17, None, 700), txt(20, 52, T("Campos com * são obrigatórios", "Fields with * are required"), 10.5, UI["suave"])]
    campos = [(T("Nome *", "Name *"), ex[0]), (T("Categoria", "Category"), ex[1]), (T("Responsável", "Owner"), "Ana"),
              (T("Data *", "Date *"), "12/01"), (T("Valor", "Amount"), _preco(3)), (T("Situação", "Status"), T("Ativo", "Active"))]
    for i, (rot, val) in enumerate(campos):
        col, lin = i % 2, i // 2
        x, y = 20 + col * 206, 72 + lin * 58
        s.append(txt(x, y + 8, rot, 10.5, UI["suave"]) + caixa(x, y + 14, 194, 30, 7) + txt(x + 10, y + 34, corta(val, 24), 11.5))
    s.append(botao(w - 250, h - 52, 110, T("Cancelar", "Cancel"), UI["suave"], False, 30) + botao(w - 130, h - 52, 110, T("Salvar", "Save"), UI["acento"], True, 30))
    return svg(w, h, "".join(s))


# ---------------------------------------------------------------- modelo: app de celular

def _tela_app_inicio(p, pw, ph):
    ind = _indicadores(p)
    ex = _exemplos(p)
    c = [txt(18, 46, T("Olá, Ana", "Hi, Ana"), 10, UI["suave"]), txt(18, 64, corta(p["nome"], 17), 14, None, 700)]
    for i in range(2):
        x = 16 + i * ((pw - 40) / 2 + 8)
        c.append(caixa(x, 78, (pw - 40) / 2, 58, 10, ["#E6F4FB", "#EAF7F1"][i], False)
                 + txt(x + 10, 96, corta(ind[i]["rotulo"], 11), 9, UI["suave"]) + txt(x + 10, 120, corta(ind[i]["valor"], 8), 16, None, 700))
    c.append(txt(18, 160, _itens(p), 11, None, 700))
    for i in range(4):
        y = 172 + i * 40
        if y + 34 > ph - 46:
            break
        c.append(caixa(16, y, pw - 32, 34, 9, "#F7F9FC", False) + f'<circle cx="34" cy="{y+17}" r="9" fill="{[UI["acento"], UI["ok"], UI["roxo"], UI["alerta"]][i]}" fill-opacity=".3"/>'
                 + txt(50, y + 21, corta(ex[i], 16), 10.5))
    c.append(_barra_app(pw, ph))
    return c


def _barra_app(pw, ph):
    y = ph - 44
    out = f'<rect x="7" y="{y}" width="{pw-14}" height="37" fill="#F3F6FA"/>'
    for i in range(4):
        out += f'<rect x="{24+i*(pw-48)/3-7:.1f}" y="{y+11}" width="14" height="14" rx="4" fill="{UI["acento"] if i == 0 else "#B5C3D2"}"/>'
    return out


def tela_app(p, w=900, h=470):
    pw, ph = 200, 410
    ex = _exemplos(p)
    s = [f'<rect width="{w}" height="{h}" rx="12" fill="{UI["fundo"]}"/>']
    s.append(_celular(60, 30, pw, ph, "".join(_tela_app_inicio(p, pw, ph))))
    lista = [txt(18, 52, _itens(p), 15, None, 700), caixa(16, 64, pw - 32, 28, 14, "#F3F6FA", False) + txt(30, 82, T("Buscar", "Search"), 10, UI["suave"])]
    for i in range(6):
        y = 104 + i * 44
        lista.append(_imagem(16, y, 36, 36, 80 + i, 8) + txt(60, y + 16, corta(ex[i], 15), 11, None, 600)
                     + txt(60, y + 31, T("toque para abrir", "tap to open"), 9, UI["suave"]))
    lista.append(_barra_app(pw, ph))
    s.append(_celular(350, 30, pw, ph, "".join(lista)))
    det = [_imagem(16, 30, pw - 32, 130, 90, 10), txt(18, 186, corta(ex[0], 17), 15, None, 700),
           txt(18, 204, T("Atualizado agora", "Updated now"), 9.5, UI["suave"])]
    for k, l in enumerate(quebra(p.get("resumo", ""), 30, 4)):
        det.append(txt(18, 228 + k * 15, l, 9.5, UI["suave"]))
    det.append(botao(16, ph - 96, pw - 32, T("Continuar", "Continue"), UI["acento"], True, 34))
    s.append(_celular(640, 30, pw, ph, "".join(det)))
    for x in (275, 565):
        s.append(f'<path d="M{x},235 l40,0" stroke="{UI["suave"]}" stroke-width="2" stroke-dasharray="4 4"/>'
                 f'<path d="M{x+34},229 l7,6 l-7,6" fill="none" stroke="{UI["suave"]}" stroke-width="2"/>')
    return svg(w, h, "".join(s))


def tela_app_login(p, w=440, h=330):
    pw, ph = 150, 300
    c = [f'<circle cx="{pw/2}" cy="70" r="20" fill="{UI["acento"]}" fill-opacity=".25"/>', txt(pw / 2, 114, corta(p["nome"], 16), 13, None, 700, "middle")]
    for i, t in enumerate([T("E-mail", "E-mail"), T("Senha", "Password")]):
        c.append(caixa(16, 132 + i * 38, pw - 32, 28, 8, "#F7F9FC") + txt(26, 150 + i * 38, t, 9.5, UI["suave"]))
    c.append(botao(16, 214, pw - 32, T("Entrar", "Sign in"), UI["acento"], True, 28) + txt(pw / 2, 262, T("Criar conta", "Create account"), 9.5, UI["acento"], 600, "middle"))
    s = [f'<rect width="{w}" height="{h}" rx="12" fill="{UI["fundo"]}"/>', _celular(30, 15, pw, ph, "".join(c)),
         txt(206, 70, T("Entrar e começar", "Sign in and start"), 17, None, 700)]
    for i, t in enumerate([T("Conta com e-mail ou Google", "Account with e-mail or Google"), T("Lembra quem já entrou", "Remembers who signed in"),
                           T("Recuperar senha pelo e-mail", "Password reset by e-mail")]):
        y = 104 + i * 34
        s.append(f'<circle cx="214" cy="{y-4}" r="8" fill="{UI["acento"]}" fill-opacity=".2"/>' + txt(230, y, corta(t, 30), 11.5))
    return svg(w, h, "".join(s))


def tela_app_aviso(p, w=440, h=330):
    ex = _exemplos(p)
    pw, ph = 150, 300
    c = [f'<rect x="7" y="7" width="{pw-14}" height="{ph-14}" rx="16" fill="#1B2A3D"/>', txt(pw / 2, 70, "09:41", 26, "#fff", 300, "middle")]
    for i in range(2):
        y = 104 + i * 62
        c.append(f'<rect x="14" y="{y}" width="{pw-28}" height="54" rx="10" fill="#fff" fill-opacity=".92"/>'
                 + txt(24, y + 18, corta(p["nome"], 15), 9.5, None, 700) + txt(24, y + 34, corta(ex[i], 18), 9.5)
                 + txt(24, y + 47, T("agora", "now"), 8.5, UI["suave"]))
    s = [f'<rect width="{w}" height="{h}" rx="12" fill="{UI["fundo"]}"/>', _celular(30, 15, pw, ph, "".join(c)),
         txt(206, 70, T("Avisos no celular", "Phone notifications"), 17, None, 700)]
    for i, t in enumerate([T("Lembra a pessoa na hora certa", "Reminds people at the right time"), T("Toque abre direto na tela", "A tap opens the right screen"),
                           T("A pessoa escolhe o que recebe", "People choose what they get")]):
        y = 104 + i * 34
        s.append(f'<circle cx="214" cy="{y-4}" r="8" fill="{UI["roxo"]}" fill-opacity=".2"/>' + txt(230, y, corta(t, 30), 11.5))
    return svg(w, h, "".join(s))


# ---------------------------------------------------------------- modelo: bot / automação

def tela_bot(p, w=900, h=470):
    ex = _exemplos(p)
    s = [f'<rect width="{w}" height="{h}" rx="12" fill="{UI["fundo"]}"/>']
    cw = 400
    s.append(caixa(20, 20, cw, h - 40, 12, "#EFE7DD", False) + f'<rect x="20" y="20" width="{cw}" height="52" rx="12" fill="#0F6E5C"/>'
             f'<rect x="20" y="60" width="{cw}" height="12" fill="#0F6E5C"/><circle cx="48" cy="46" r="14" fill="#fff" fill-opacity=".3"/>'
             + txt(72, 43, corta(p["nome"], 26), 13, "#fff", 700) + txt(72, 59, T("online · responde na hora", "online · replies right away"), 10, "#CFEDE6"))
    falas = [(0, T(f"Oi! Queria saber sobre {corta(ex[0], 18)}", f"Hi! I'd like to know about {corta(ex[0], 18)}")),
             (1, T("Claro! Posso te ajudar com isso agora mesmo.", "Sure! I can help you with that right now.")),
             (1, T("Você prefere ver as opções ou falar com alguém?", "Would you rather see the options or talk to someone?")),
             (0, T("Quero ver as opções", "Show me the options")),
             (1, T(f"Aqui estão: {corta(ex[1], 14)}, {corta(ex[2], 14)} e mais.", f"Here they are: {corta(ex[1], 14)}, {corta(ex[2], 14)} and more."))]
    y = 96
    for quem, t in falas:
        linhas = quebra(t, 34, 2)
        bh = 14 + 16 * len(linhas)
        bw = max(len(l) for l in linhas) * 6.4 + 24
        x = 20 + cw - bw - 16 if quem == 0 else 36
        s.append(f'<rect x="{x:.1f}" y="{y}" width="{bw:.1f}" height="{bh}" rx="9" fill="{"#D8F8C8" if quem == 0 else "#fff"}"/>')
        for k, l in enumerate(linhas):
            s.append(txt(x + 12, y + 20 + k * 16, l, 11.5))
        y += bh + 10
    s.append(f'<rect x="32" y="{h-66}" width="{cw-24}" height="34" rx="17" fill="#fff"/>' + txt(50, h - 44, T("Mensagem", "Message"), 11, UI["suave"]))
    x0, pw = 440, w - 460
    s.append(txt(x0, 44, T("Painel do bot", "Bot panel"), 18, None, 700) + txt(x0, 62, T("Hoje", "Today"), 11, UI["suave"]))
    ind = _indicadores(p)
    kw = (pw - 12) / 2
    for i in range(4):
        col, lin = i % 2, i // 2
        x, yy = x0 + col * (kw + 12), 76 + lin * 74
        cor = [UI["ok"], UI["acento"], UI["alerta"], UI["roxo"]][i]
        s.append(caixa(x, yy, kw, 64) + f'<rect x="{x:.1f}" y="{yy}" width="4" height="64" rx="2" fill="{cor}"/>'
                 + txt(x + 14, yy + 22, corta(ind[i]["rotulo"], int(kw / 6.6)), 11, UI["suave"]) + txt(x + 14, yy + 50, corta(ind[i]["valor"], 12), 20, None, 700))
    s.append(caixa(x0, 232, pw, h - 252) + txt(x0 + 16, 256, T("Conversas agora", "Conversations now"), 12.5, None, 700))
    est = [(T("Bot", "Bot"), UI["ok"]), (T("Humano", "Human"), UI["roxo"]), (T("Bot", "Bot"), UI["ok"]), (T("Espera", "Waiting"), UI["alerta"])]
    for i in range(4):
        yy = 282 + i * 36
        if yy > h - 30:
            break
        s.append(f'<circle cx="{x0+26}" cy="{yy-4}" r="10" fill="{est[i][1]}" fill-opacity=".2"/>' + txt(x0 + 44, yy, corta(ex[i + 3], 22), 11.5)
                 + pilula(x0 + pw - 80, yy, est[i][0], est[i][1], 64))
    return svg(w, h, "".join(s))


def tela_bot_regras(p, w=440, h=330):
    s = [f'<rect width="{w}" height="{h}" rx="12" fill="{UI["fundo"]}"/>', txt(20, 34, T("Como o bot age", "How the bot behaves"), 17, None, 700),
         txt(20, 52, T("Ligue ou desligue sem programar", "Turn on or off with no code"), 10.5, UI["suave"])]
    itens = [(T("Responder fora do horário", "Reply after hours"), True), (T("Passar para uma pessoa quando pedirem", "Hand off to a person when asked"), True),
             (T("Mandar lembrete no dia seguinte", "Send a reminder the next day"), False), (T("Aceitar áudio e imagem", "Accept audio and images"), True),
             (T("Avisar a equipe em caso de reclamação", "Warn the team on complaints"), True)]
    for i, (t, lig) in enumerate(itens):
        y = 70 + i * 46
        cor = UI["ok"] if lig else "#B5C3D2"
        s.append(caixa(20, y, w - 40, 38, 9) + txt(34, y + 24, corta(t, 44), 11.5)
                 + f'<rect x="{w-76}" y="{y+10}" width="36" height="18" rx="9" fill="{cor}"/><circle cx="{w-49 if lig else w-67}" cy="{y+19}" r="7" fill="#fff"/>')
    return svg(w, h, "".join(s))


# ---------------------------------------------------------------- modelo: API / automação sem tela

def _rotas(p):
    out = []
    for i, x in enumerate(_partes(p)[:5]):
        out.append((["GET", "POST", "GET", "PUT", "DELETE"][i], "/" + (_slug(x["titulo"])[:16] or f"item{i}")))
    return out


def tela_api(p, w=900, h=470):
    ex = _exemplos(p)
    s = [f'<rect width="{w}" height="{h}" rx="12" fill="#0B1522"/>',
         f'<rect width="{w}" height="34" rx="12" fill="#13233A"/><rect y="22" width="{w}" height="12" fill="#13233A"/>']
    s += [f'<circle cx="{18+i*16}" cy="17" r="5" fill="{c}"/>' for i, c in enumerate(("#F26B6B", "#F2C14E", "#5BC77A"))]
    s.append(txt(w / 2, 22, T("terminal · exemplo de uso", "terminal · usage example"), 11, "#7F96AE", 400, "middle"))
    rota = _rotas(p)[0]
    cmd = [("$ ", "#5FD3B0"), (f"curl https://api.{_slug(p['nome'])}.com{rota[1]}", "#EAF2FA")]
    s.append(f'<text x="24" y="68" font-family="Consolas, Menlo, monospace" font-size="13">'
             + "".join(f'<tspan fill="{c}">{e(t)}</tspan>' for t, c in cmd) + "</text>")
    resp = ['{', '  "ok": true,', f'  "total": {len(ex)},', '  "itens": [']
    for i in range(3):
        resp.append(f'    {{ "id": {101+i}, "nome": "{corta(ex[i], 18)}", "estado": "{T("ativo", "active")}" }}' + ("," if i < 2 else ""))
    resp += ['  ],', f'  "tempo_ms": 42', '}']
    for i, l in enumerate(resp):
        s.append(f'<text x="24" y="{98+i*20}" font-family="Consolas, Menlo, monospace" font-size="12.5" style="white-space:pre" xml:space="preserve" fill="{"#A98BFF" if ":" in l else "#93A9BF"}">{e(l)}</text>')
    s.append(f'<text x="24" y="{98+len(resp)*20+10}" font-family="Consolas, Menlo, monospace" font-size="12.5" fill="#5FD3B0">'
             + e(T("200 OK · 42 ms", "200 OK · 42 ms")) + "</text>")
    x0, pw = 560, w - 580
    s.append(f'<rect x="{x0}" y="54" width="{pw}" height="{h-74}" rx="12" fill="#101F33" stroke="#1D3B58"/>'
             + txt(x0 + 18, 82, T("Rotas", "Routes"), 14, "#EAF2FA", 700))
    cores = {"GET": "#5FD3B0", "POST": "#29D7FF", "PUT": "#F2A65A", "DELETE": "#E0485B"}
    for i, (met, cam) in enumerate(_rotas(p)):
        y = 116 + i * 46
        s.append(f'<rect x="{x0+16}" y="{y-16}" width="58" height="22" rx="6" fill="{cores[met]}" fill-opacity=".18"/>'
                 + txt(x0 + 45, y - 1, met, 10.5, cores[met], 700, "middle") + txt(x0 + 86, y - 1, corta(cam, 22), 12, "#EAF2FA")
                 + txt(x0 + 86, y + 15, corta(_partes(p)[i]["titulo"], 28), 10, "#7F96AE"))
    return svg(w, h, "".join(s))


def tela_api_monitor(p, w=440, h=330):
    s = [f'<rect width="{w}" height="{h}" rx="12" fill="{UI["fundo"]}"/>', txt(20, 34, T("Monitor", "Monitor"), 17, None, 700),
         pilula(110, 34, T("no ar", "up"), UI["ok"], 56)]
    for i, (rot, val) in enumerate([(T("Pedidos/min", "Requests/min"), "1.240" if not EN else "1,240"), (T("Erros", "Errors"), "0,2%" if not EN else "0.2%"), (T("Resposta", "Latency"), "42 ms")]):
        x = 20 + i * 136
        s.append(caixa(x, 50, 128, 58) + txt(x + 12, 70, rot, 10.5, UI["suave"]) + txt(x + 12, 96, val, 18, None, 700))
    s.append(caixa(20, 120, w - 40, h - 140) + txt(34, 142, T("Pedidos nas últimas 24 h", "Requests in the last 24 h"), 11, UI["suave"])
             + f'<g transform="translate(34,154)">{linha_svg(serie(30, 900, 180, 5), w-68, h-196, UI["acento"])}</g>')
    return svg(w, h, "".join(s))


def tela_api_log(p, w=440, h=330):
    ex = _exemplos(p)
    s = [f'<rect width="{w}" height="{h}" rx="12" fill="#0B1522"/>', txt(20, 34, T("Registro das tarefas automáticas", "Automatic jobs log"), 14, "#EAF2FA", 700)]
    linhas = [("08:00", T(f"coleta {corta(ex[0], 14)}", f"collect {corta(ex[0], 14)}"), "ok", "#5FD3B0"),
              ("08:05", T(f"atualiza {corta(ex[1], 14)}", f"update {corta(ex[1], 14)}"), "ok", "#5FD3B0"),
              ("08:10", T("tentativa 2 de 3", "retry 2 of 3"), T("aviso", "warn"), "#F2A65A"),
              ("08:10", T(f"envia {corta(ex[2], 14)}", f"send {corta(ex[2], 14)}"), "ok", "#5FD3B0"),
              ("09:00", T("relatório do dia", "daily report"), "ok", "#5FD3B0"),
              ("09:30", T("cópia de segurança", "backup"), "ok", "#5FD3B0")]
    for i, (hr, t, est, cor) in enumerate(linhas):
        y = 70 + i * 36
        s.append(f'<text x="20" y="{y}" font-family="Consolas, Menlo, monospace" font-size="12" fill="#7F96AE">{hr}</text>'
                 f'<text x="74" y="{y}" font-family="Consolas, Menlo, monospace" font-size="12" fill="#EAF2FA">{e(corta(t, 30))}</text>'
                 f'<text x="{w-20}" y="{y}" font-family="Consolas, Menlo, monospace" font-size="12" fill="{cor}" text-anchor="end">{e(est)}</text>')
    return svg(w, h, "".join(s))


# ---------------------------------------------------------------- cada modelo: telas e textos

def _modelos():
    return {
        "dashboard": {"principal": tela_dashboard, "outras": [tela_detalhe, tela_barras],
                      "sub3": T("Um exemplo de como o painel pode ficar. As cores, os textos e a ordem dos blocos podem mudar: diga o que prefere.",
                                "An example of how the dashboard may look. Colors, texts and the order of the blocks can change: tell us what you prefer."),
                      "sub4": T("Cada item tem a sua página, e os números do mês ficam a um clique.", "Each item has its own page, and the month's numbers are one click away."),
                      "leg": [T("<b>Detalhe:</b> estado, histórico do dia e o que aconteceu por último.", "<b>Detail:</b> status, today's history and what happened last."),
                              T("<b>Relatório:</b> quem mais pesou no mês e o aviso do que pede atenção.", "<b>Report:</b> what weighed most this month and a warning of what needs attention.")],
                      "etapas": [T("Plano e contrato", "Plan and contract"), T("Dados e API", "Data and API"), T("Painel e gráficos", "Dashboard and charts"),
                                 T("Alertas", "Alerts"), T("Testes e entrega", "Tests and delivery")]},
        "site": {"principal": tela_site, "outras": [tela_site_secoes, tela_site_celular],
                 "sub3": T("Um exemplo de como a página pode abrir. As cores, as fotos e os textos finais mudam com a sua marca.",
                           "An example of how the page may open. Colors, photos and final texts change with your brand."),
                 "sub4": T("Quem visita consegue falar com você, e a página funciona bem no celular.", "Visitors can reach you, and the page works well on the phone."),
                 "leg": [T("<b>Contato:</b> formulário simples e depoimentos de quem já usou.", "<b>Contact:</b> a simple form and testimonials from people who used it."),
                         T("<b>Celular:</b> a mesma página, ajustada para a tela pequena.", "<b>Phone:</b> the same page, adjusted for the small screen.")],
                 "etapas": [T("Plano e textos", "Plan and copy"), T("Visual e marca", "Look and brand"), T("Páginas", "Pages"),
                            T("Celular e velocidade", "Phone and speed"), T("Testes e publicação", "Tests and publishing")]},
        "loja": {"principal": tela_loja, "outras": [tela_produto, tela_carrinho],
                 "sub3": T("Um exemplo da vitrine. Os produtos, as fotos e as cores serão os seus.", "An example of the storefront. Products, photos and colors will be yours."),
                 "sub4": T("Do produto ao pagamento em poucos toques.", "From product to payment in a few taps."),
                 "leg": [T("<b>Produto:</b> fotos, preço, opções e o botão de comprar.", "<b>Product:</b> photos, price, options and the buy button."),
                         T("<b>Carrinho:</b> resumo do pedido e pagamento.", "<b>Cart:</b> order summary and payment.")],
                 "etapas": [T("Plano e catálogo", "Plan and catalog"), T("Vitrine", "Storefront"), T("Carrinho e pagamento", "Cart and payment"),
                            T("Pedidos e estoque", "Orders and stock"), T("Testes e publicação", "Tests and publishing")]},
        "sistema": {"principal": tela_sistema, "outras": [tela_formulario, tela_barras],
                    "sub3": T("Um exemplo da lista principal, com busca e filtros. As colunas mudam conforme o que você precisa guardar.",
                              "An example of the main list, with search and filters. The columns change with what you need to keep."),
                    "sub4": T("Cadastrar é simples, e os números do mês aparecem sozinhos.", "Adding records is simple, and the month's numbers show up by themselves."),
                    "leg": [T("<b>Cadastro:</b> formulário curto, com aviso do que falta preencher.", "<b>Form:</b> a short form that warns about missing fields."),
                            T("<b>Relatório:</b> o resumo do mês, sem planilha.", "<b>Report:</b> the month's summary, no spreadsheet.")],
                    "etapas": [T("Plano e contrato", "Plan and contract"), T("Banco e regras", "Database and rules"), T("Telas de cadastro", "Record screens"),
                               T("Relatórios e acesso", "Reports and access"), T("Testes e entrega", "Tests and delivery")]},
        "app": {"principal": tela_app, "outras": [tela_app_login, tela_app_aviso],
                "sub3": T("Um exemplo do caminho principal no app: início, lista e detalhe.", "An example of the main path in the app: home, list and detail."),
                "sub4": T("Entrar é rápido, e o app avisa a pessoa na hora certa.", "Signing in is quick, and the app notifies people at the right time."),
                "leg": [T("<b>Entrada:</b> criar conta e entrar sem complicação.", "<b>Sign-in:</b> create an account and sign in with no hassle."),
                        T("<b>Avisos:</b> notificações que levam direto à tela certa.", "<b>Notifications:</b> they lead straight to the right screen.")],
                "etapas": [T("Plano e telas", "Plan and screens"), T("Base e login", "Backend and login"), T("Telas do app", "App screens"),
                           T("Avisos e ajustes", "Notifications and settings"), T("Testes no celular", "Tests on the phone")]},
        "bot": {"principal": tela_bot, "outras": [tela_bot_regras, tela_detalhe],
                "sub3": T("Um exemplo de conversa e do painel onde você acompanha o bot. O jeito de falar é combinado com você.",
                          "An example of a conversation and the panel where you follow the bot. The way it talks is agreed with you."),
                "sub4": T("Você ajusta o comportamento do bot e vê o que ele fez, sem programar.", "You adjust how the bot behaves and see what it did, with no code."),
                "leg": [T("<b>Comportamento:</b> chaves simples para ligar e desligar o que o bot faz.", "<b>Behavior:</b> simple switches for what the bot does."),
                        T("<b>Histórico:</b> o que aconteceu por último em cada conversa.", "<b>History:</b> what happened last in each conversation.")],
                "etapas": [T("Plano e roteiro", "Plan and script"), T("Conexão do canal", "Channel connection"), T("Respostas e regras", "Replies and rules"),
                           T("Painel do bot", "Bot panel"), T("Testes e entrega", "Tests and delivery")]},
        "api": {"principal": tela_api, "outras": [tela_api_monitor, tela_api_log],
                "sub3": T("Este projeto trabalha por trás das telas. Um exemplo de como outro sistema conversa com ele.",
                          "This project works behind the screens. An example of how another system talks to it."),
                "sub4": T("Você acompanha se está tudo no ar e o que rodou sozinho.", "You can see that everything is up and what ran by itself."),
                "leg": [T("<b>Monitor:</b> pedidos, erros e tempo de resposta.", "<b>Monitor:</b> requests, errors and response time."),
                        T("<b>Registro:</b> cada tarefa automática, com o resultado.", "<b>Log:</b> each automatic job, with its result.")],
                "etapas": [T("Plano e contrato", "Plan and contract"), T("Rotas e dados", "Routes and data"), T("Tarefas automáticas", "Automatic jobs"),
                           T("Monitor e alertas", "Monitor and alerts"), T("Testes e entrega", "Tests and delivery")]},
    }


# ---------------------------------------------------------------- páginas

def fluxo_svg(passos, w=820, h=120):
    passos = [corta(x, 22) for x in (passos or [])][:5] or ["—"]
    s, n = [], len(passos)
    bw = (w - (n - 1) * 46) / n
    tam = 16 if bw > 170 else 13.5 if bw > 130 else 12
    for i, t in enumerate(passos):
        x = i * (bw + 46)
        linhas = quebra(t, max(6, int(bw / (tam * .58))), 2)
        s.append(f'<rect x="{x:.1f}" y="30" width="{bw:.1f}" height="60" rx="12" fill="#0E2236" stroke="{CIANO}" stroke-opacity=".55"/>')
        for k, l in enumerate(linhas):
            s.append(f'<text x="{x+bw/2:.1f}" y="{66 + (k - (len(linhas)-1)/2) * (tam+3):.1f}" fill="{TINTA}" font-size="{tam}" font-weight="600" text-anchor="middle">{e(l)}</text>')
        if i < n - 1:
            ax = x + bw + 6
            s.append(f'<path d="M{ax:.1f},60 L{ax+34:.1f},60" stroke="{CIANO}" stroke-width="2.5"/><path d="M{ax+28:.1f},54 L{ax+35:.1f},60 L{ax+28:.1f},66" fill="none" stroke="{CIANO}" stroke-width="2.5"/>')
    return f'<svg viewBox="0 0 {w} {h}" class="fluxo" font-family="{FONTE_T}">{"".join(s)}</svg>'


def equipes_svg(equipes, w=520, h=150):
    s, n = [], len(equipes)
    for i, q in enumerate(equipes[:4]):
        cx = w / 2 if n == 1 else 60 + i * (w - 120) / max(1, min(n, 4) - 1)
        s.append(robo(q["ia"], cx - 24, 6, 2.2)
                 + f'<text x="{cx:.1f}" y="84" fill="{COR_IA.get(q["ia"], TINTA)}" font-size="15" font-weight="700" text-anchor="middle">{e(q.get("nome") or q["ia"])}</text>')
        for k, l in enumerate(quebra(q.get("papel", ""), 22 if n > 2 else 30, 3)):
            s.append(f'<text x="{cx:.1f}" y="{104+k*16}" fill="{SUAVE}" font-size="12" text-anchor="middle">{e(l)}</text>')
    return f'<svg viewBox="0 0 {w} {h}" class="equipes" font-family="{FONTE}">{"".join(s)}</svg>'


def montar(p, en=False):
    """HTML das 5 páginas a partir da ficha completa (o kit já preencheu o que calcula)."""
    global EN
    EN = bool(en)
    mod = _modelos()[modelo_de(p)]
    icone = base64.b64encode(ICONE.read_bytes()).decode() if ICONE.exists() else ""
    img = f'<img src="data:image/png;base64,{icone}"/>' if icone else ""
    marca = f'<div class="marca">{img}BSPA</div>'
    rod = lambda n: f'<div class="rodape"><span>{e(p["nome"])} · {T("apresentação do projeto", "project presentation")}</span><span>{n} / 5</span></div>'
    m = p.get("metodologia") or {}
    partes_l = _partes(p)
    partes = "".join(f'<div class="parte"><b>{e(corta(x["titulo"], 40))}</b><p>{e(corta(x.get("texto", ""), 150))}</p></div>' for x in partes_l)
    etapas_l = (p.get("etapas") or mod["etapas"])[:6]
    etapas = "".join(f'<div class="etapa"><span>{i+1}</span>{e(corta(t, 34))}</div>' for i, t in enumerate(etapas_l))
    gasto = ""
    for g in p.get("gasto") or []:
        disp = g.get("disponivel")
        barra_d = f'<s style="width:{max(0, min(100, disp))}%"></s>' if isinstance(disp, (int, float)) else ""
        uso = max(0, min(100, g.get("uso_max") or 0))
        # passa do que sobra = vermelho; perto do limite = âmbar; cabe = ciano
        cor_uso = CIANO if not isinstance(disp, (int, float)) or uso <= disp * .7 else "#E8A317" if uso <= disp else "#E0485B"
        tem = (T(f"tem {disp:.0f}% disponível", f"{disp:.0f}% available") if isinstance(disp, (int, float))
               else e(g.get("disponivel_txt") or T("cota não lida", "quota not read")))
        gasto += (f'<div class="gasto"><b style="color:{COR_IA.get(g["ia"], TINTA)}">{e(g["ia"])}</b>'
                  f'<div class="barra">{barra_d}<i style="width:{uso}%;background:{cor_uso}"></i></div>'
                  f'<small>{T("vai usar", "will use")} {e(g["faixa"])} · {tem}</small></div>')
    risco = p.get("risco") or {}
    nivel = (risco.get("nivel") or "").lower()
    cor_r = {"baixo": "#1FA97A", "low": "#1FA97A", "médio": "#E8A317", "medio": "#E8A317", "medium": "#E8A317",
             "alto": "#E0485B", "high": "#E0485B"}.get(nivel, "#93A9BF")
    bloco_risco = (f'<div class="risco" style="border-color:{cor_r}"><b style="color:{cor_r}">{T("Risco de pausa", "Pause risk")}: '
                   f'{e(risco.get("nivel", "—"))}.</b> {e(corta(risco.get("texto", ""), 190))}</div>') if risco else ""
    chaves_l = p.get("chaves") or [T("Nenhuma chave por enquanto.", "No keys for now.")]
    chaves = "".join(f"<li>{e(corta(c, 56))}</li>" for c in chaves_l[:5])
    n_partes = len(partes_l)
    palavras_n = T({1: "uma parte", 2: "duas partes", 3: "três partes", 4: "quatro partes", 5: "cinco partes", 6: "seis partes"}[n_partes],
                   {1: "one part", 2: "two parts", 3: "three parts", 4: "four parts", 5: "five parts", 6: "six parts"}[n_partes])
    modo = (m.get("modo") or "").lower()
    autonomo = "autôn" in modo or "auton" in modo
    jeito = T("a equipe trabalha sozinha do começo ao fim e você recebe o projeto pronto e testado." if autonomo else
              "você aprova o plano e acompanha cada etapa; no fim recebe o projeto pronto e testado.",
              "the team works on its own from start to end and you get the project ready and tested." if autonomo else
              "you approve the plan and follow each step; at the end you get the project ready and tested.")
    outras = mod["outras"]
    f = lambda t: e(str(t))
    return f"""<!doctype html><html lang="{T('pt-BR', 'en')}"><head><meta charset="utf-8"><title>{f(p["nome"])}</title><style>
@page{{size:A4 landscape;margin:0}}
*{{box-sizing:border-box;-webkit-print-color-adjust:exact;print-color-adjust:exact}}
html,body{{margin:0;padding:0;background:{FUNDO}}}
body{{font-family:{FONTE};color:{TINTA}}}
.pg{{width:297mm;height:210mm;position:relative;overflow:hidden;padding:16mm 18mm 14mm;page-break-after:always;break-after:page;
 background:radial-gradient(800px 380px at 95% -10%,#0F2A44 0,transparent 70%),{FUNDO}}}
.pg:last-child{{page-break-after:auto;break-after:auto}}
h1,h2{{font-family:{FONTE_T};margin:0;letter-spacing:-.01em}}
h2{{font-size:27px;font-weight:700;margin-bottom:4px}}.sub{{color:{SUAVE};font-size:14px;margin:0 0 8mm;max-width:210mm;line-height:1.5}}
p{{margin:0;line-height:1.5;color:#B8C9D9;font-size:13px}}
.marca{{position:absolute;right:18mm;top:11mm;display:flex;align-items:center;gap:7px;font:700 13px {FONTE_T};color:{CIANO}}}
.marca img{{width:22px;height:22px}}
.rodape{{position:absolute;left:18mm;right:18mm;bottom:8mm;display:flex;justify-content:space-between;color:#5F7690;font-size:10.5px;border-top:1px solid #16304A;padding-top:3mm}}
.capa{{display:flex;flex-direction:column;justify-content:center;padding-left:24mm}}
.capa .logo{{width:58px;height:58px;margin-bottom:9mm}}
.capa .tag{{color:{CIANO};font-size:14px;font-weight:600;margin-bottom:4mm}}
.capa h1{{font-size:{50 if len(p["nome"]) > 18 else 58}px;font-weight:700;line-height:1.04;max-width:135mm;position:relative;z-index:2}}
.capa .resumo{{font-size:15.5px;color:#C9D8E6;max-width:126mm;margin:7mm 0 11mm;line-height:1.5;position:relative;z-index:2}}
.fichas{{display:flex;gap:4mm;position:relative;z-index:2;flex-wrap:wrap;max-width:150mm}}.ficha{{border:1px solid #1D3B58;border-radius:12px;padding:4mm 5mm;min-width:34mm;background:#0B1A2B}}
.ficha small{{display:block;color:{SUAVE};font-size:11px;margin-bottom:1mm}}.ficha b{{font-size:15px}}
.capa .mini{{position:absolute;right:-30mm;top:30mm;width:150mm;transform:rotate(-5deg);filter:drop-shadow(0 18px 40px #000a);z-index:1}}
.partes{{display:grid;grid-template-columns:repeat(3,1fr);gap:5mm;margin-bottom:8mm}}
.parte{{background:#0B1A2B;border:1px solid #17324D;border-radius:12px;padding:5mm 6mm;min-height:27mm}}.parte b{{display:block;font-size:15px;margin-bottom:1.5mm}}
.fluxo{{width:100%;height:auto}}.rot{{color:{SUAVE};font-size:12px;font-weight:600;margin-bottom:2mm}}
.tela{{width:100%;height:auto;border-radius:12px;filter:drop-shadow(0 12px 30px #0009)}}
.principal .tela{{max-height:142mm}}
.duas{{display:grid;grid-template-columns:1fr 1fr;gap:8mm}}.legenda{{margin-top:3mm;font-size:12.5px;color:#B8C9D9;line-height:1.45}}
.legenda b{{color:{TINTA}}}
.plano{{display:grid;grid-template-columns:1.05fr 1fr;gap:8mm}}
.caixa{{background:#0B1A2B;border:1px solid #17324D;border-radius:12px;padding:4.5mm 6mm;margin-bottom:4.5mm}}
.caixa h3{{margin:0 0 3mm;font-size:14px;color:{CIANO};font-weight:600}}
.equipes{{width:100%;height:auto}}
.etapas{{display:flex;gap:2.5mm}}.etapa{{flex:1;font-size:11.5px;color:#C9D8E6;line-height:1.3}}
.etapa span{{display:grid;place-items:center;width:24px;height:24px;border-radius:50%;background:#12304C;color:{CIANO};font-weight:700;margin-bottom:2mm}}
.gasto{{display:grid;grid-template-columns:28mm 1fr;align-items:center;gap:1mm 4mm;margin-bottom:2.5mm}}
.gasto small{{grid-column:2;color:{SUAVE};font-size:11px}}.barra{{height:10px;background:#14283D;border-radius:5px;overflow:hidden;position:relative}}
.barra s{{position:absolute;left:0;top:0;height:100%;background:#1E4A6B;border-radius:5px}}
.barra i{{position:absolute;left:0;top:0;height:100%;background:{CIANO};border-radius:5px}}
.risco{{border-left:4px solid;padding-left:4mm;font-size:12.5px;color:#C9D8E6;line-height:1.45;margin-top:3mm}}
ul{{margin:0;padding-left:5mm;font-size:12.5px;color:#C9D8E6;line-height:1.55}}
.proximo{{background:linear-gradient(90deg,#0F3550,#0B1A2B);border:1px solid #1F5677;border-radius:12px;padding:4.5mm 6mm;font-size:13px;line-height:1.5}}
.proximo b{{color:{CIANO}}}
</style></head><body>

<section class="pg capa">
 {f'<img class="logo" src="data:image/png;base64,{icone}"/>' if icone else ''}
 <div class="tag">{T("Apresentação do projeto · Metodologia BSPA", "Project presentation · BSPA Methodology")}</div>
 <h1>{f(corta(p["nome"], 40))}</h1>
 <div class="resumo">{f(corta(p.get("resumo", ""), 230))}</div>
 <div class="fichas">
  <div class="ficha"><small>{T("Tipo", "Type")}</small><b>{f(corta(p.get("tipo", "—"), 26))}</b></div>
  <div class="ficha"><small>{T("Tamanho", "Size")}</small><b>{f(p.get("peso", "—"))}</b></div>
  <div class="ficha"><small>{T("Metodologia", "Methodology")}</small><b>{f(m.get("numero", "—"))} · {f(corta(m.get("nome", ""), 24))}</b></div>
 </div>
 <div class="mini">{mod["principal"](p)}</div>
</section>

<section class="pg">{marca}
 <h2>{T("O que vai ser construído", "What will be built")}</h2>
 <p class="sub">{f(corta(p.get("para_quem", ""), 160))} {T(f"O projeto tem {palavras_n}, que se encaixam como no desenho abaixo.", f"The project has {palavras_n} that fit together as in the drawing below.")}</p>
 <div class="partes">{partes}</div>
 <div class="rot">{T("Como as coisas andam", "How things flow")}</div>
 {fluxo_svg(p.get("fluxo"))}
 {rod(2)}
</section>

<section class="pg principal">{marca}
 <h2>{T("A tela principal", "The main screen")}</h2>
 <p class="sub">{mod["sub3"]}</p>
 {mod["principal"](p)}
 {rod(3)}
</section>

<section class="pg">{marca}
 <h2>{T("Outras telas", "Other screens")}</h2>
 <p class="sub">{mod["sub4"]}</p>
 <div class="duas">
  <div>{outras[0](p)}<div class="legenda">{mod["leg"][0]}</div></div>
  <div>{outras[1](p)}<div class="legenda">{mod["leg"][1]}</div></div>
 </div>
 {rod(4)}
</section>

<section class="pg">{marca}
 <h2>{T("Como vai ser feito", "How it will be done")}</h2>
 <p class="sub">{T("Metodologia", "Methodology")} {f(m.get("numero", ""))} · {f(m.get("nome", ""))}, {T("modo", "mode")} {f(modo)}: {jeito}</p>
 <div class="plano">
  <div>
   <div class="caixa"><h3>{T("Quem trabalha", "Who works")}</h3>{equipes_svg(p.get("equipes") or [{"ia": "Claude", "papel": ""}])}</div>
   <div class="caixa"><h3>{T("Etapas", "Steps")}</h3><div class="etapas">{etapas}</div></div>
   <div class="proximo"><b>{T("Próximo passo:", "Next step:")}</b> {T("confira se o projeto está como você imaginou. Se estiver, é só confirmar e começamos. Se quiser mudar algo, diga o quê e esta apresentação é refeita.", "check whether the project is as you imagined. If it is, just confirm and we start. If you want to change something, say what and this presentation is redone.")}</div>
  </div>
  <div>
   <div class="caixa"><h3>{T("Cota estimada", "Estimated quota")}</h3>{gasto or f'<p>{T("Sem leitura de cota.", "No quota reading.")}</p>'}{bloco_risco}</div>
   <div class="caixa"><h3>{T("O que você vai precisar fornecer no fim", "What you will need to provide at the end")}</h3><ul>{chaves}</ul></div>
  </div>
 </div>
 {rod(5)}
</section>
</body></html>"""


# ---------------------------------------------------------------- HTML -> PDF no navegador da máquina (invisível)

SEM_JANELA = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def _lugares_navegador():
    if sys.platform == "win32":
        bases = [os.environ.get(v) for v in ("PROGRAMFILES(X86)", "PROGRAMFILES", "LOCALAPPDATA")]
        rel = [r"Microsoft\Edge\Application\msedge.exe", r"Google\Chrome\Application\chrome.exe",
               r"Chromium\Application\chrome.exe", r"BraveSoftware\Brave-Browser\Application\brave.exe"]
        return [str(Path(b) / r) for r in rel for b in bases if b]
    if sys.platform == "darwin":
        return ["/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
                "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
                "/Applications/Chromium.app/Contents/MacOS/Chromium"]
    return []


def achar_navegador():
    """Edge ou Chrome já instalado. BSPA_NAVEGADOR força um caminho ("" = nenhum, usado nos testes)."""
    forcado = os.environ.get("BSPA_NAVEGADOR")
    if forcado is not None:
        return forcado if forcado and Path(forcado).exists() else None
    for c in _lugares_navegador():
        if Path(c).is_file():
            return c
    for nome in ("msedge", "microsoft-edge", "microsoft-edge-stable", "google-chrome", "google-chrome-stable",
                 "chromium", "chromium-browser", "chrome"):
        achado = shutil.which(nome)
        if achado:
            return achado
    return None


def _pdf_navegador(nav, html_arq, saida, tmp):
    """Imprime o HTML em PDF com o navegador invisível (perfil próprio: não mexe no navegador aberto da pessoa)."""
    cmd = [nav, "--headless", "--disable-gpu", "--no-pdf-header-footer", "--no-first-run", "--no-default-browser-check",
           "--disable-extensions", f"--user-data-dir={Path(tmp) / 'perfil'}", f"--print-to-pdf={saida}",
           Path(html_arq).resolve().as_uri()]
    try:
        subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL,
                       timeout=120, creationflags=SEM_JANELA)
    except (OSError, subprocess.TimeoutExpired):
        return False
    return Path(saida).is_file() and Path(saida).stat().st_size > 1000


def _pdf_playwright(html_arq, saida):
    """Alternativa, só se o Playwright já estiver instalado (o kit não pede para instalar)."""
    if os.environ.get("BSPA_SEM_PLAYWRIGHT"):
        return False
    try:
        from playwright.sync_api import sync_playwright
    except Exception:
        return False
    try:
        with sync_playwright() as pw:
            nav = None
            for canal in ("msedge", "chrome", None):
                try:
                    nav = pw.chromium.launch(channel=canal, headless=True) if canal else pw.chromium.launch(headless=True)
                    break
                except Exception:
                    nav = None
            if nav is None:
                return False
            pg = nav.new_page()
            pg.goto(Path(html_arq).resolve().as_uri())
            pg.pdf(path=str(saida), prefer_css_page_size=True, print_background=True)
            nav.close()
    except Exception:
        return False
    return Path(saida).is_file()


def gerar_pdf(ficha, saida, en=False, html_saida=None):
    """Monta e imprime. Devolve (caminho_ou_None, como): como = 'edge/chrome', 'playwright' ou o motivo de não ter PDF."""
    pagina = montar(ficha, en)
    saida = Path(saida)
    saida.parent.mkdir(parents=True, exist_ok=True)
    if html_saida:
        Path(html_saida).write_text(pagina, encoding="utf-8")
    with tempfile.TemporaryDirectory(prefix="bspa-apres-") as tmp:
        arq = Path(tmp) / "apresentacao.html"
        arq.write_text(pagina, encoding="utf-8")
        provisorio = Path(tmp) / "apresentacao.pdf"
        nav = achar_navegador()
        como = None
        if nav and _pdf_navegador(nav, arq, provisorio, tmp):
            como = Path(nav).stem
        elif _pdf_playwright(arq, provisorio):
            como = "playwright"
        if not como:
            return None, ("sem_navegador" if not nav else "falhou")
        shutil.copyfile(provisorio, saida)
    return saida, como
