"""Gera a ilustração das 12 metodologias (assets/bspa-familia.png e bspa-familia.en.png).
Uso: python assets/fontes/gerar_familia.py   (precisa do Playwright com o Edge)"""
from pathlib import Path

AQUI = Path(__file__).resolve().parent
ASSETS = AQUI.parent

T = {
    "en": dict(
        arquivo="bspa-familia.en.png",
        h1="BSPA Methodology: twelve methodologies, four categories",
        lead="Pick by the size of the job. The leader is always Claude with Opus, and the final review is always his.",
        grupos=[
            ("#29D7FF", "One agent", "guided or autonomous",
             [("01", "BSPA", "You approve the plan; it builds and tests."), ("03", "BSPA PLUS", "01 with no questions, from plan to tests.")]),
            ("#5FD3B0", "One agent with audit", "every requirement checked",
             [("02", "BSPA+", "Spec and plan approved, audit at the end."), ("04", "BSPA+ PLUS", "02 with no questions, every step logged.")]),
            ("#F2C14E", "Team", "coordinator and specialists",
             [("05", "BSPA-OM PLUS", "Specialists per area, with cross-review."), ("06", "BSPA-OM PLUS+", "05 on a budget: up to three agents.")]),
            ("#F2A65A", "Multi-AI", "Claude · Codex · Antigravity",
             [("07", "MULTI-AI", "Claude leads the other two AIs directly."), ("08", "MULTI-AI+", "Three teams, each AI with its helpers.")]),
            ("#A98BFF", "Duo", "Claude · Antigravity",
             [("09", "DUO", "Claude leads Antigravity directly."), ("10", "DUO+", "Two teams, each with its helpers.")]),
            ("#4FA3FF", "Multi-AI OC", "Claude · Antigravity · OpenCode",
             [("11", "MULTI-AI OC", "Claude leads Antigravity and OpenCode."), ("12", "MULTI-AI+ OC", "Three teams; OpenCode runs DeepSeek for free.")]),
        ],
        cats=[("G", "Guided", "Shows the plan and waits for your approval."),
              ("GE", "Guided Economy", "With approval and the lowest quota use."),
              ("A", "Autonomous", "Does everything; asks for API keys only at the end."),
              ("AE", "Autonomous Economy", "Autonomous with fewer agents and local scripts.")],
        rodape="BSPA Methodology · created by Evandro Tavares (Naoriky)"),
    "pt": dict(
        arquivo="bspa-familia.png",
        h1="Metodologia BSPA: doze metodologias, quatro categorias",
        lead="Escolha pelo tamanho do trabalho. O líder é sempre o Claude com Opus, e a revisão final é sempre dele.",
        grupos=[
            ("#29D7FF", "Um agente", "guiado ou autônomo",
             [("01", "BSPA", "Você aprova o plano; ele faz e testa."), ("03", "BSPA PLUS", "A 01 sem perguntas, do plano ao teste.")]),
            ("#5FD3B0", "Um agente com auditoria", "cada exigência conferida",
             [("02", "BSPA+", "Especificação e plano aprovados, auditoria no fim."), ("04", "BSPA+ PLUS", "A 02 sem perguntas, cada etapa registrada.")]),
            ("#F2C14E", "Equipe", "coordenador e especialistas",
             [("05", "BSPA-OM PLUS", "Especialistas por área, com revisão cruzada."), ("06", "BSPA-OM PLUS+", "A 05 econômica: até três agentes.")]),
            ("#F2A65A", "Multi-IA", "Claude · Codex · Antigravity",
             [("07", "MULTI-IA", "O Claude lidera as outras duas IAs direto."), ("08", "MULTI-IA+", "Três equipes, cada IA com seus ajudantes.")]),
            ("#A98BFF", "Duo", "Claude · Antigravity",
             [("09", "DUO", "O Claude lidera o Antigravity direto."), ("10", "DUO+", "Duas equipes, cada uma com seus ajudantes.")]),
            ("#4FA3FF", "Multi-IA OC", "Claude · Antigravity · OpenCode",
             [("11", "MULTI-IA OC", "O Claude lidera Antigravity e OpenCode."), ("12", "MULTI-IA+ OC", "Três equipes; o OpenCode roda o DeepSeek grátis.")]),
        ],
        cats=[("G", "Guiado", "Mostra o plano e espera a sua aprovação."),
              ("GE", "Guiado Econômico", "Com aprovação e o menor gasto de cota."),
              ("A", "Autônomo", "Faz tudo; pede as chaves de API só no fim."),
              ("AE", "Autônomo Econômico", "Autônomo com menos agentes e scripts locais.")],
        rodape="Metodologia BSPA · criada por Evandro Tavares (Naoriky)"),
}


def pagina(t):
    grupos = ""
    for cor, nome, desc, mets in t["grupos"]:
        ms = "".join(f'<div class="met"><div class="n" style="color:{cor}">{n}</div><div class="t">{ti}</div>'
                     f'<div class="s">{s}</div></div>' for n, ti, s in mets)
        grupos += f'<div class="grupo" style="border-color:{cor}"><div class="nome">{nome}</div><div class="desc">{desc}</div>{ms}</div>'
    cats = "".join(f'<div class="cat"><b>{c}</b><span>{n}</span><p>{p}</p></div>' for c, n, p in t["cats"])
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@500;600;700&family=IBM+Plex+Mono:wght@400;500&display=swap" rel="stylesheet">
<style>
*{{margin:0;padding:0;box-sizing:border-box}}
html,body{{width:1600px;height:770px;overflow:hidden}}
body{{background:#08121F;font-family:"Space Grotesk",sans-serif;color:#E8F1F8;padding:52px 64px;position:relative}}
h1{{font-size:40px;font-weight:700;letter-spacing:-.02em}}
.lead{{font-size:19px;color:#9DB3C6;margin-top:8px}}
.grupos{{display:grid;grid-template-columns:repeat(6,1fr);gap:18px;margin-top:38px}}
.grupo{{border-top:3px solid;padding-top:12px}}
.grupo .nome{{font-size:17px;font-weight:600}}
.grupo .desc{{font-size:13.5px;color:#8EA6BB;margin-top:4px;height:36px;line-height:1.3}}
.met{{background:#0D1D30;border:1px solid #1C3550;border-radius:14px;padding:14px 16px;margin-top:12px;height:146px}}
.met .n{{font-family:"IBM Plex Mono",monospace;font-size:30px;font-weight:500}}
.met .t{{font-size:16px;font-weight:600;margin-top:2px}}
.met .s{{font-size:13.5px;color:#9DB3C6;margin-top:5px;line-height:1.38}}
.cats{{display:grid;grid-template-columns:repeat(4,1fr);gap:18px;margin-top:30px}}
.cat{{border:1px dashed #2A4A6A;border-radius:12px;padding:13px 16px}}
.cat b{{font-family:"IBM Plex Mono",monospace;font-weight:500;color:#29D7FF;margin-right:8px}}
.cat span{{font-size:15.5px;font-weight:600}}
.cat p{{font-size:13.5px;color:#8EA6BB;margin-top:4px;line-height:1.35}}
.rodape{{position:absolute;left:64px;bottom:34px;font-family:"IBM Plex Mono",monospace;font-size:14px;color:#6E8AA3}}
</style></head><body>
<h1>{t["h1"]}</h1><p class="lead">{t["lead"]}</p>
<div class="grupos">{grupos}</div><div class="cats">{cats}</div>
<div class="rodape">{t["rodape"]}</div></body></html>"""


if __name__ == "__main__":
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch(channel="msedge")
        for t in T.values():
            html = AQUI / t["arquivo"].replace(".png", ".html")
            html.write_text(pagina(t), encoding="utf-8")
            pg = b.new_page(viewport={"width": 1600, "height": 770}, device_scale_factor=1.5)
            pg.goto(html.as_uri()); pg.wait_for_timeout(1200)
            pg.screenshot(path=str(ASSETS / t["arquivo"])); pg.close()
            print("ok", t["arquivo"])
        b.close()
