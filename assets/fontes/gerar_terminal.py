# Gera assets/terminal.png (pt) e assets/terminal.en.png (en) com a saída REAL do bspa.py.
# Uso (na raiz do repositório): python assets/fontes/gerar_terminal.py
import html, json, subprocess, sys
from pathlib import Path
from playwright.sync_api import sync_playwright

RAIZ = Path(__file__).resolve().parents[2]
modelo = (RAIZ / "assets/fontes/terminal.html").read_text(encoding="utf-8")
cmd = ["sugerir", "--projeto", "saas", "--tamanho", "medio"]

with sync_playwright() as p:
    b = p.chromium.launch(channel="msedge")
    for lang, nome in (("pt", "terminal.png"), ("en", "terminal.en.png")):
        extra = ["--en"] if lang == "en" else []
        out = subprocess.run([sys.executable, "bspa.py", *cmd, *extra], cwd=RAIZ / "kit", capture_output=True,
                             text=True, encoding="utf-8", check=True).stdout.rstrip()
        linhas = out.split("\n")
        corpo = ['<span class="p">kit&gt;</span> <span class="c">python bspa.py ' + " ".join(cmd + extra) + "</span>"]
        for i, l in enumerate(linhas):
            l = html.escape(l)
            corpo.append(f'<span class="ok">{l}</span>' if i == 0 else (f'<span class="d">{l}</span>' if i >= len(linhas) - 2 else l))
        pagina = modelo.replace("__SAIDA__", json.dumps("\n".join(corpo)))
        if lang == "en":
            pagina = pagina.replace('lang="pt-BR"', 'lang="en"')
        pg = b.new_page(viewport={"width": 1400, "height": 420}, device_scale_factor=1.5)
        pg.set_content(pagina, wait_until="networkidle")
        pg.screenshot(path=str(RAIZ / "assets" / nome))
        pg.close()
    b.close()
print("ok")
