"""Gera a imagem do topo do README (assets/bspa-hero.png e bspa-hero.en.png).
Uso: python assets/fontes/gerar_hero.py   (precisa do Playwright com o Edge)"""
from pathlib import Path

AQUI = Path(__file__).resolve().parent
ASSETS = AQUI.parent

TEXTOS = {
    "en": dict(
        titulo="BSPA Methodology",
        sub="One leader. Several AIs from different companies.<br>Every team with its own helpers, one final review.",
        chips=["12 methodologies", "4 AIs", "tested for real ✓"],
        lider="leader", lider_txt="Splits the work, picks the plugins,<br>merges every team and reviews it all.",
        equipe="team", ajud="helper",
        times=[("Claude", "Opus · Agent"), ("Codex", "spawn_agent"), ("Antigravity", "invoke_subagent"),
               ("OpenCode", "DeepSeek free · subagent")],
        revisao="Final review by Opus", revisao_txt="the whole project is studied, tested and fixed before anything ships",
        arquivo="bspa-hero.en.png"),
    "pt": dict(
        titulo="Metodologia BSPA",
        sub="Um líder. Várias IAs de empresas diferentes.<br>Cada equipe com os seus ajudantes, uma revisão final.",
        chips=["12 metodologias", "4 IAs", "testada de verdade ✓"],
        lider="líder", lider_txt="Divide o trabalho, escolhe os plugins,<br>junta as equipes e revisa tudo.",
        equipe="equipe", ajud="ajudante",
        times=[("Claude", "Opus · Agent"), ("Codex", "spawn_agent"), ("Antigravity", "invoke_subagent"),
               ("OpenCode", "DeepSeek grátis · subagent")],
        revisao="Revisão final do Opus", revisao_txt="o projeto inteiro é estudado, testado e corrigido antes de qualquer entrega",
        arquivo="bspa-hero.png"),
}

CORES = ["#F2A65A", "#5FD3B0", "#A98BFF", "#4FA3FF"]
CINZA = "#9DB3C6"


def robo(cor, tam=64, antenas=1, olho="#08121F"):
    """Robozinho em SVG, no mesmo desenho do escritório: cabeça, visor, antena(s) e corpo."""
    ant = ('<line x1="32" y1="14" x2="32" y2="5" stroke="{c}" stroke-width="3" stroke-linecap="round"/>'
           '<circle cx="32" cy="4" r="3.5" fill="{c}"/>') if antenas == 1 else (
           '<line x1="23" y1="14" x2="20" y2="5" stroke="{c}" stroke-width="3" stroke-linecap="round"/>'
           '<circle cx="20" cy="4" r="3.2" fill="{c}"/>'
           '<line x1="41" y1="14" x2="44" y2="5" stroke="{c}" stroke-width="3" stroke-linecap="round"/>'
           '<circle cx="44" cy="4" r="3.2" fill="{c}"/>')
    return (f'<svg width="{tam}" height="{tam}" viewBox="0 0 64 64">' + ant.format(c=cor) +
            f'<rect x="10" y="14" width="44" height="30" rx="10" fill="{cor}"/>'
            f'<rect x="16" y="21" width="32" height="14" rx="7" fill="{olho}"/>'
            f'<circle cx="25" cy="28" r="3.4" fill="{cor}"/><circle cx="39" cy="28" r="3.4" fill="{cor}"/>'
            f'<rect x="20" y="46" width="24" height="12" rx="5" fill="{cor}" opacity=".75"/>'
            f'<rect x="5" y="24" width="5" height="10" rx="2.5" fill="{cor}" opacity=".75"/>'
            f'<rect x="54" y="24" width="5" height="10" rx="2.5" fill="{cor}" opacity=".75"/></svg>')


def pagina(t):
    xs = [64 + i * (344 + 32) for i in range(4)]
    centros = [x + 172 for x in xs]
    linhas = "".join(
        f'<path d="M800 318 C 800 360, {c} 352, {c} 398" stroke="{CORES[i]}" stroke-width="2.4" fill="none" '
        f'stroke-opacity=".9"/>' for i, c in enumerate(centros))
    linhas += "".join(
        f'<path d="M{c} 560 L {c - 70} 600" stroke="{CORES[i]}" stroke-width="1.6" stroke-dasharray="4 5" fill="none"/>'
        f'<path d="M{c} 560 L {c + 70} 600" stroke="{CORES[i]}" stroke-width="1.6" stroke-dasharray="4 5" fill="none"/>'
        f'<path d="M{c} 704 L {c} 750" stroke="#29D7FF" stroke-opacity=".5" stroke-width="1.6" fill="none" '
        f'marker-end="url(#seta)"/>' for i, c in enumerate(centros))
    times = ""
    for i, (nome, ferr) in enumerate(t["times"]):
        cor = CORES[i]
        ajud = "".join(f'<div class="aj">{robo(CINZA, 40)}<span>{t["ajud"]}</span></div>' for _ in range(2))
        times += (f'<div class="time" style="left:{xs[i]}px;--c:{cor}">'
                  f'<div class="cab">{robo(cor, 58, 2 if nome == "OpenCode" else 1)}'
                  f'<div><h2>{nome}</h2><small>{t["equipe"]}</small></div></div>'
                  f'<code>{ferr}</code></div>'
                  f'<div class="ajudantes" style="left:{xs[i]}px">{ajud}</div>')
    chips = "".join(f"<span>{c}</span>" for c in t["chips"])
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@500;600;700&family=IBM+Plex+Mono:wght@400;500&display=swap" rel="stylesheet">
<style>
*{{margin:0;padding:0;box-sizing:border-box}}
html,body{{width:1600px;height:900px;overflow:hidden}}
body{{background:#08121F;font-family:"Space Grotesk",sans-serif;color:#E8F1F8;position:relative}}
.grade{{position:absolute;inset:0;background-image:linear-gradient(rgba(41,215,255,.045) 1px,transparent 1px),linear-gradient(90deg,rgba(41,215,255,.045) 1px,transparent 1px);background-size:40px 40px}}
.luz{{position:absolute;width:1200px;height:760px;left:200px;top:-300px;border-radius:50%;background:radial-gradient(closest-side,rgba(242,166,90,.13),rgba(41,215,255,0))}}
svg.fios{{position:absolute;inset:0}}
.titulo{{position:absolute;left:64px;top:50px}}
.titulo h1{{font-size:58px;font-weight:700;letter-spacing:-.025em;line-height:1}}
.titulo p{{font-size:19px;color:#9DB3C6;margin-top:14px;line-height:1.45}}
.chips{{position:absolute;right:64px;top:58px;display:flex;gap:10px}}
.chips span{{font-family:"IBM Plex Mono",monospace;font-size:14px;color:#CFE3F2;border:1px solid rgba(41,215,255,.35);background:rgba(13,29,48,.8);border-radius:20px;padding:6px 14px}}
.chips span:last-child{{color:#5FD3B0;border-color:rgba(95,211,176,.55)}}
.lider{{position:absolute;left:560px;top:176px;width:480px;height:142px;border:2px solid #F2A65A;border-radius:20px;background:#0D1D30;box-shadow:0 0 60px rgba(242,166,90,.22);display:flex;align-items:center;gap:20px;padding:0 26px}}
.lider .tag{{font-family:"IBM Plex Mono",monospace;font-size:12.5px;color:#08121F;background:#F2A65A;border-radius:20px;padding:2px 10px}}
.lider h2{{font-size:26px;margin:6px 0 4px}}
.lider small{{font-size:14.5px;color:#9DB3C6;line-height:1.35;display:block}}
.time{{position:absolute;top:398px;width:344px;height:162px;border:1.8px solid var(--c);border-radius:18px;background:#0D1D30;padding:20px 22px}}
.cab{{display:flex;align-items:center;gap:14px}}
.cab h2{{font-size:25px;line-height:1.05}}
.cab small{{font-size:14px;color:#9DB3C6}}
.time code{{display:inline-block;margin-top:16px;font-family:"IBM Plex Mono",monospace;font-size:14px;color:var(--c);background:rgba(255,255,255,.04);border:1px solid rgba(255,255,255,.08);border-radius:8px;padding:5px 10px}}
.ajudantes{{position:absolute;top:600px;width:344px;display:flex;justify-content:center;gap:40px}}
.aj{{width:100px;height:104px;border:1.4px solid rgba(157,179,198,.45);border-radius:14px;background:#0B1828;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:4px}}
.aj span{{font-size:13px;color:#9DB3C6}}
.revisao{{position:absolute;left:64px;top:752px;width:1472px;height:92px;border:1.8px solid #29D7FF;border-radius:18px;background:linear-gradient(90deg,#0D1D30,#10304A,#0D1D30);display:flex;align-items:center;justify-content:center;gap:22px}}
.revisao h2{{font-size:24px}}
.revisao small{{font-size:16px;color:#9DB3C6}}
</style></head><body>
<div class="grade"></div><div class="luz"></div>
<svg class="fios" width="1600" height="900"><defs><marker id="seta" markerWidth="10" markerHeight="10" refX="7" refY="5" orient="auto"><path d="M0,0 L8,5 L0,10 Z" fill="#29D7FF"/></marker></defs>{linhas}</svg>
<div class="titulo"><h1>{t["titulo"]}</h1><p>{t["sub"]}</p></div>
<div class="chips">{chips}</div>
<div class="lider">{robo("#F2A65A", 92)}<div><span class="tag">{t["lider"]}</span><h2>Claude Code · Opus</h2><small>{t["lider_txt"]}</small></div></div>
{times}
<div class="revisao">{robo("#F2A65A", 46)}<h2>{t["revisao"]}</h2><small>{t["revisao_txt"]}</small></div>
</body></html>"""


if __name__ == "__main__":
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch(channel="msedge")
        for t in TEXTOS.values():
            html = AQUI / ("hero-" + t["arquivo"].replace(".png", ".html"))
            html.write_text(pagina(t), encoding="utf-8")
            pg = b.new_page(viewport={"width": 1600, "height": 900}, device_scale_factor=1.5)
            pg.goto(html.as_uri()); pg.wait_for_timeout(1200)
            pg.screenshot(path=str(ASSETS / t["arquivo"])); pg.close()
            print("ok", t["arquivo"])
        b.close()
