#!/usr/bin/env python3
"""Teste local da 5.8.0, módulo Garantir (kit/bspa_garantir.py): segredos, checklist OWASP, dependências e carga.
Testes de COMPORTAMENTO com projetos falsos. Sem IA, sem cota, sem rede (npm audit e pip-audit são falsos), sem janela;
o teste de carga usa servidores próprios em 127.0.0.1 (porta 0 ou porta livre) e derruba tudo no fim.
Uso: python fontes/testar_580_garantir.py"""
import json
import os
import random
import shutil
import socket
import string
import subprocess
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
sys.path.insert(0, str(AQUI))
os.environ["BSPA_SEM_NOTIFICACAO"] = "1"
os.environ["BSPA_SEM_FABLE_AUTO"] = "1"
os.environ["BSPA_SEM_NAVEGADOR"] = "1"
os.environ["BSPA_SEM_VOLTA_AUTO"] = "1"
os.environ["BSPA_SEM_REDE"] = "1"
from testar_sugestoes import confere, falhas  # noqa: E402
sys.path.insert(0, str(RAIZ / "kit"))
import bspa_garantir as g  # noqa: E402

TMP = Path(tempfile.mkdtemp(prefix="bspa-580-"))
_SORTE = random.SystemRandom()
SEM_JANELA = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def aleatorio(n, alfabeto=string.ascii_letters + string.digits):
    """Valor com cara de segredo, criado na hora (nenhum segredo fica escrito neste arquivo)."""
    return "".join(_SORTE.choice(alfabeto) for _ in range(n))


def projeto(nome, arquivos):
    pasta = TMP / nome
    pasta.mkdir(parents=True, exist_ok=True)
    for rel, conteudo in arquivos.items():
        p = pasta / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(conteudo, bytes):
            p.write_bytes(conteudo)
        else:
            p.write_text(conteudo, encoding="utf-8")
    return pasta


def foto(pasta):
    """Arquivos fora de .bspa/ com o conteúdo (para provar que nada foi escrito fora)."""
    return {p.relative_to(pasta).as_posix(): p.read_bytes() for p in pasta.rglob("*")
            if p.is_file() and ".bspa" not in p.relative_to(pasta).parts}


def porta_livre():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    porta = s.getsockname()[1]
    s.close()
    return porta


def vivo(pid):
    if os.name == "nt":
        out = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/NH"], capture_output=True, text=True,
                             encoding="utf-8", errors="replace", timeout=20, creationflags=SEM_JANELA).stdout
        return f" {pid} " in f" {out} "
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def de(r, arquivo):
    return [a for a in r.get("achados", []) if a.get("arquivo", "").startswith(arquivo)]


# ---------------------------------------------------------------- segredos

def t1_segredos():
    print("\n[1] segredos")
    chave = "sk-ant-api03-" + aleatorio(48)
    senha = aleatorio(20, string.ascii_letters + string.digits + "!@#%")
    senha_url = aleatorio(14)
    senha_env = aleatorio(24)
    p = projeto("seg1", {
        "app.py": f'CLIENTE = "{chave}"\nprint("oi")\n',
        "config.js": f'const password = "{senha}";\nconst token = process.env.TOKEN;\nconst apiKey = "${{API_KEY}}";\n',
        "db.py": f'DATABASE_URL = "postgres://app:{senha_url}@db:5432/loja"\nLOCAL = "postgres://user:password@localhost/x"\n',
        "settings.py": 'password = "xxx"\nSECRET_KEY = os.environ["SECRET_KEY"]\napi_key = "changeme"\ntoken = "<seu-token>"\n',
        ".env": f"DB_PASSWORD={senha_env}\nPORT=3000\n",
        ".env.example": "API_KEY=changeme\nDB_PASSWORD=\n",
        "tests/test_app.py": 'password = "senha-falsa-123"\nsecret = "abc"\n',
        "docs.md": "Exemplo da AWS: AKIAIOSFODNN7EXAMPLE\n",
        "package-lock.json": json.dumps({"integrity": "sha512-" + aleatorio(80)}),
    })
    antes = foto(p)
    r = g.segredos(p)
    texto = (p / ".bspa" / "garantir" / "segredos.md").read_text(encoding="utf-8")
    confere("segredo real = falhou", r["situacao"] == "falhou", r)
    confere("chave sk- real-parecida é pega", bool(de(r, "app.py")), r["achados"])
    confere("senha literal no JS é pega", bool(de(r, "config.js")), r["achados"])
    confere("URL com usuário:senha é pega (e a padrão user:password não)", len(de(r, "db.py")) == 1, de(r, "db.py"))
    confere(".env fora do .gitignore é pego", bool([a for a in r["achados"] if a["arquivo"] == ".env"]), r["achados"])
    tudo = texto + json.dumps(r, ensure_ascii=False)
    confere("nenhum valor de segredo aparece no relatório nem no retorno",
            all(v not in tudo for v in (chave, senha, senha_url, senha_env)))
    confere("valor mascarado = 4 primeiros + '…'", any(a["valor"] == chave[:4] + "…" for a in de(r, "app.py")), de(r, "app.py"))
    falsos = [a for a in r["achados"] if a["arquivo"] in ("settings.py", ".env.example", "docs.md", "package-lock.json")
              or a["arquivo"].startswith("tests/") or (a["arquivo"] == "config.js" and a["linha"] != 1)]
    confere("marcador, .env.example, process.env, exemplo da AWS, lock e teste falso não são pegos", not falsos, falsos)
    confere("segredos: nada escrito fora de .bspa/", foto(p) == antes)

    p2 = projeto("seg2", {".env": f"DB_PASSWORD={senha_env}\n", ".gitignore": "node_modules/\n.env\n", "main.py": "print(1)\n"})
    r2 = g.segredos(p2)
    confere(".env que está no .gitignore não é pego (projeto limpo passa)", r2["situacao"] == "passou" and not r2["achados"], r2)
    r3 = g.segredos(p, arquivos=["settings.py", "app.py"])
    confere("lista de arquivos restringe a varredura", {a["arquivo"] for a in r3["achados"]} == {"app.py"}, r3["achados"])


# ---------------------------------------------------------------- OWASP

def t2_owasp():
    print("\n[2] OWASP")
    p = projeto("owasp1", {
        "sql.py": 'def busca(cur, uid):\n    cur.execute(f"SELECT * FROM users WHERE id = {uid}")\n',
        "ev.py": "def calc(entrada):\n    return eval(entrada)\n",
        "pk.py": "import pickle, yaml\ndef ler(dados, texto):\n    a = pickle.loads(dados)\n    b = yaml.load(texto)\n",
        "sh.py": "import subprocess\ndef rodar(cmd):\n    subprocess.run(cmd, shell=True)\n",
        "web.js": "function mostra(el, nome) {\n  el.innerHTML = nome;\n}\n",
        "req.py": "import requests\nr = requests.get('https://api.local', verify=False)\n",
        "app.py": "from flask import Flask\napp = Flask(__name__)\nif __name__ == '__main__':\n    app.run(debug=True)\n",
        "cors.py": 'from flask_cors import CORS\nCORS(app, origins="*", supports_credentials=True)\n',
        "login.py": ('import hashlib\n@app.route("/login", methods=["POST"])\ndef login():\n'
                     '    h = hashlib.md5(password.encode()).hexdigest()\n    if user.password == senha_digitada:\n'
                     '        resp.set_cookie("session", sid)\n'),
    })
    r = g.owasp(p)
    tem = lambda arq, item: any(a["arquivo"] == arq and a["item"] == item for a in r["achados"])  # noqa: E731
    confere("SQL com f-string = A03 alta", tem("sql.py", "A03") and any(a["gravidade"] == "alta" for a in de(r, "sql.py")), de(r, "sql.py"))
    confere("eval com variável = A03", tem("ev.py", "A03"), de(r, "ev.py"))
    confere("pickle.loads e yaml.load sem SafeLoader = A08 (2 indícios)", len([a for a in de(r, "pk.py") if a["item"] == "A08"]) == 2, de(r, "pk.py"))
    confere("subprocess shell=True com variável = A03", tem("sh.py", "A03"), de(r, "sh.py"))
    confere("innerHTML com variável = A03 média", tem("web.js", "A03") and de(r, "web.js")[0]["gravidade"] == "média", de(r, "web.js"))
    confere("verify=False = A02", tem("req.py", "A02"), de(r, "req.py"))
    confere("debug=True = A05", tem("app.py", "A05"), de(r, "app.py"))
    confere("CORS '*' com credenciais = A05", tem("cors.py", "A05"), de(r, "cors.py"))
    lg = de(r, "login.py")
    confere("md5 para senha, senha em texto puro, cookie sem flags, login sem limite e sem hash",
            {("A02", "alta"), ("A07", "alta"), ("A05", "média"), ("A07", "baixa"), ("A02", "média")}
            <= {(a["item"], a["gravidade"]) for a in lg}, lg)
    confere("indício de gravidade alta = falhou", r["situacao"] == "falhou", r["motivo"])
    md = (p / ".bspa" / "garantir" / "owasp.md").read_text(encoding="utf-8")
    confere("owasp.md tem os 10 itens, cada um com a pergunta para o Opus",
            all(f"## A{n:02d}" in md for n in range(1, 11)) and md.count("Pergunta para a revisão do Opus") == 10)

    limpo = projeto("owasp2", {
        "app.py": ('import subprocess, yaml\ndef f(cur, uid, t):\n    cur.execute("SELECT * FROM t WHERE id = %s", (uid,))\n'
                   '    subprocess.run(["ls", "-la"])\n    x = eval("1+1")\n    return yaml.safe_load(t)\n'),
        "web.js": "el.textContent = nome;\nel.innerHTML = '<b>fixo</b>';\n",
        "tests/test_x.py": "import pickle\npickle.loads(b'')\n",
    })
    r2 = g.owasp(limpo)
    md2 = (limpo / ".bspa" / "garantir" / "owasp.md").read_text(encoding="utf-8")
    confere("projeto limpo passa (SQL parametrizado, eval literal, teste ignorado)", r2["situacao"] == "passou" and not r2["achados"], r2["achados"])
    confere("relatório do projeto limpo também tem os 10 itens", all(f"## A{n:02d}" in md2 for n in range(1, 11)) and "Nada achado pelo script" in md2)
    so_media = projeto("owasp3", {"settings.py": "DEBUG = True\n"})
    confere("só indício médio = aviso", g.owasp(so_media)["situacao"] == "aviso")

    s = g.seguranca(p)
    confere("seguranca junta os dois, grava seguranca.md e sugere os 2 plugins com os nomes do plugins.json",
            s["situacao"] == "falhou" and (p / ".bspa" / "garantir" / "seguranca.md").is_file()
            and s["plugins_sugeridos"] == ["Security Guidance", "Claude Security plugin"]
            and "escopo do projeto" in s["plugins_frase"], s.get("plugins_sugeridos"))
    cat = json.loads((RAIZ / "kit" / "plugins.json").read_text(encoding="utf-8"))
    nomes = {x.get("plugin") for x in cat.get("plugins", []) if isinstance(x, dict)}
    confere("nomes dos plugins batem com kit/plugins.json", set(s["plugins_sugeridos"]) <= nomes, nomes)


# ---------------------------------------------------------------- dependências

NPM_ALTA = {"auditReportVersion": 2, "vulnerabilities": {
    "lodash": {"name": "lodash", "severity": "high", "isDirect": True,
               "via": [{"source": 1094, "name": "lodash", "title": "Prototype Pollution", "url": "https://github.com/advisories/GHSA-x",
                        "severity": "high", "range": "<4.17.21"}],
               "effects": [], "range": "<4.17.21", "nodes": ["node_modules/lodash"],
               "fixAvailable": {"name": "lodash", "version": "4.17.21", "isSemVerMajor": False}}},
    "metadata": {"vulnerabilities": {"info": 0, "low": 0, "moderate": 0, "high": 1, "critical": 0, "total": 1},
                 "dependencies": {"prod": 2, "dev": 0, "optional": 0, "peer": 0, "peerOptional": 0, "total": 1}}}
NPM_MODERADA = {"auditReportVersion": 2, "vulnerabilities": {
    "minimist": {"name": "minimist", "severity": "moderate", "isDirect": True, "via": [{"title": "Proto", "severity": "moderate"}],
                 "effects": [], "range": "<1.2.6", "nodes": [], "fixAvailable": True}},
    "metadata": {"vulnerabilities": {"info": 0, "low": 0, "moderate": 1, "high": 0, "critical": 0, "total": 1}}}
PIP_AUDIT = {"dependencies": [{"name": "flask", "version": "0.5", "vulns": [
    {"id": "PYSEC-2019-179", "fix_versions": ["1.0"], "aliases": ["CVE-2019-1010083"], "description": "DoS"}]},
    {"name": "requests", "version": "2.31.0", "vulns": []}], "fixes": []}


def falso(nome, dados, codigo=1):
    """Ferramenta falsa: imprime o JSON no formato real e sai com o código que a real usaria."""
    js = TMP / f"{nome}.json"
    js.write_text(json.dumps(dados), encoding="utf-8")
    py = TMP / f"{nome}.py"
    py.write_text(f"import sys\nsys.stdout.write(open(r'{js}', encoding='utf-8').read())\nsys.exit({codigo})\n", encoding="utf-8")
    return [sys.executable, str(py)]


def t3_dependencias():
    print("\n[3] dependências")
    pkg = json.dumps({"name": "x", "dependencies": {"lodash": "^4.17.0"}})
    p = projeto("dep1", {"package.json": pkg, "package-lock.json": "{}"})
    os.environ.pop("BSPA_SEM_REDE", None)
    try:
        r = g.dependencias(p, ferramentas={"npm": falso("npm-alta", NPM_ALTA)})
        v = r.get("vulnerabilidades", [])
        confere("npm audit com high = falhou", r["situacao"] == "falhou", r["motivo"])
        confere("vulnerabilidade normalizada (pacote, gravidade, versão corrigida)",
                v and v[0]["pacote"] == "lodash" and v[0]["gravidade"] == "high" and v[0]["corrigida"] == "4.17.21", v)
        r = g.dependencias(p, ferramentas={"npm": falso("npm-mod", NPM_MODERADA)})
        confere("só moderate = aviso", r["situacao"] == "aviso" and r["vulnerabilidades"][0]["gravidade"] == "moderate", r)
        pp = projeto("dep2", {"requirements.txt": "flask==0.5\nrequests==2.31.0\n"})
        r = g.dependencias(pp, ferramentas={"pip-audit": falso("pip-audit", PIP_AUDIT, 1)})
        v = r.get("vulnerabilidades", [])
        confere("pip-audit: vulnerabilidade sem nota tratada como high (falhou) com versão corrigida",
                r["situacao"] == "falhou" and v and v[0]["pacote"] == "flask" and v[0]["corrigida"] == "1.0", v)
        r = g.dependencias(p, ferramentas={"npm": falso("npm-lixo", "isto não é saída do npm", 0)})
        confere("saída que não é JSON do npm = aviso, sem travar", r["situacao"] == "aviso", r)
    finally:
        os.environ["BSPA_SEM_REDE"] = "1"
    sem_lock = projeto("dep3", {"package.json": pkg})
    r = g.dependencias(sem_lock, ferramentas={"npm": falso("npm-alta2", NPM_ALTA)})
    ex = r.get("execucoes", [])
    confere("sem package-lock = npm audit pulado com motivo (nunca npm install)",
            ex and ex[0]["situacao"] == "pulado" and "package-lock" in ex[0]["motivo"], ex)
    confere("sem lockfile vira aviso local", any("lockfile" in a["tipo"] for a in r["locais"]), r["locais"])
    q = projeto("dep4", {"package.json": json.dumps({"dependencies": {"lodahs": "1.0.0", "meu": "github:fulano/meu-pacote"}}),
                         "package-lock.json": "{}",
                         "requirements.txt": "reqeusts==2.0.0\nflask==2.0.0\n", "requirements-dev.txt": "flask==2.1.0\nnumpy\n"})
    antes = foto(q)
    r = g.dependencias(q, ferramentas={"npm": falso("npm-alta3", NPM_ALTA), "pip-audit": falso("pip2", PIP_AUDIT)})
    tipos = " | ".join(f"{a['pacote']}: {a['tipo']}" for a in r["locais"])
    confere("BSPA_SEM_REDE=1: auditorias puladas (mesmo com a ferramenta presente)",
            r["execucoes"] and all(e["situacao"] == "pulado" and "BSPA_SEM_REDE" in e["motivo"] for e in r["execucoes"]), r["execucoes"])
    confere("BSPA_SEM_REDE=1: checagem local roda e dá aviso", r["situacao"] == "aviso" and r["locais"], r["situacao"])
    confere("typosquatting pego (lodahs ~ lodash, reqeusts ~ requests)", "lodahs: nome parecido com 'lodash'" in tipos
            and "reqeusts: nome parecido com 'requests'" in tipos, tipos)
    confere("dependência direta de git e versão sem fixar viram aviso", "meu: dependência direta" in tipos and "numpy: versão não fixada" in tipos, tipos)
    confere("mesmo pacote com versões diferentes em dois arquivos = aviso", "flask: declarado com versões diferentes" in tipos, tipos)
    confere("dependencias.md gravado e nada fora de .bspa/", (q / ".bspa" / "garantir" / "dependencias.md").is_file() and foto(q) == antes)
    quebrado = projeto("dep5", {"package.json": "{ isto não é json"})
    r = g.dependencias(quebrado)
    confere("package.json quebrado não trava (aviso local)", r["situacao"] == "aviso", r)


# ---------------------------------------------------------------- carga

def servidor(codigo):
    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(codigo)
            self.send_header("Content-Length", "2")
            self.end_headers()
            self.wfile.write(b"ok")

        def log_message(self, *a):
            pass
    srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


APP = r'''import http.server, os, subprocess, sys
arq = sys.argv[1]
filho = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(120)"], creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
open(arq, "w").write(f"{os.getpid()} {filho.pid}")
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200); self.send_header("Content-Length", "2"); self.end_headers(); self.wfile.write(b"ok")
    def log_message(self, *a):
        pass
http.server.ThreadingHTTPServer(("127.0.0.1", int(os.environ["PORT"])), H).serve_forever()
'''


def t4_carga():
    print("\n[4] carga")
    p = projeto("carga1", {"main.py": "print('oi')\n"})
    antes = foto(p)
    srv = servidor(200)
    try:
        porta = srv.server_address[1]
        r = g.carga(p, url=f"http://127.0.0.1:{porta}/", segundos=1, simultaneos=4, caminhos=["/", "/a"])
        m = r.get("medidas", {})
        confere("servidor bom = passou com medidas (total, req/s, p50/p95/p99, máx)",
                r["situacao"] == "passou" and m.get("total", 0) > 0 and m["erros"] == 0
                and all(k in m for k in ("req_s", "media_ms", "p50_ms", "p95_ms", "p99_ms", "max_ms")), r)
        md = (p / ".bspa" / "garantir" / "carga.md")
        confere("carga.md gravado com a tabela", md.is_file() and "p50 / p95 / p99" in md.read_text(encoding="utf-8"))
        r = g.carga(p, url=f"http://localhost:{porta}/", segundos=0.5, simultaneos=2, limites={"p95_ms_max": 0})
        confere("limite de p95 trocado = aviso", r["situacao"] == "aviso", r["motivo"])
    finally:
        srv.shutdown()
        srv.server_close()
    srv = servidor(500)
    try:
        r = g.carga(p, url=f"http://127.0.0.1:{srv.server_address[1]}/", segundos=0.5, simultaneos=2)
        confere("servidor que responde 500 = falhou", r["situacao"] == "falhou" and r["medidas"]["erros_5xx"] > 0, r["motivo"])
    finally:
        srv.shutdown()
        srv.server_close()
    r = g.carga(p, url="http://example.com/", segundos=1)
    confere("URL não local = pulado (nunca ataca site de fora)", r["situacao"] == "pulado" and "local" in r["motivo"], r)

    marca = TMP / "nao-devia-subir.txt"
    ocupado = socket.socket()
    ocupado.bind(("127.0.0.1", 0))
    ocupado.listen(5)
    try:
        r = g.carga(p, url=f"http://127.0.0.1:{ocupado.getsockname()[1]}/", segundos=1,
                    comando=[sys.executable, "-c", f"open(r'{marca}', 'w').write('x')"])
        confere("porta ocupada com comando = pulado e o comando nem roda", r["situacao"] == "pulado" and "porta" in r["motivo"]
                and not marca.exists(), r)
    finally:
        ocupado.close()

    app = TMP / "app_falso.py"
    app.write_text(APP, encoding="utf-8")
    pids = TMP / "pids.txt"
    porta = porta_livre()
    r = g.carga(p, url=f"http://127.0.0.1:{porta}/", comando=[sys.executable, str(app), str(pids)], segundos=1, simultaneos=3,
                espera_subir=20)
    confere("comando: o kit sobe o app, mede e passa", r["situacao"] == "passou" and r["medidas"]["total"] > 0, r)
    ids = [int(x) for x in pids.read_text().split()] if pids.is_file() else []
    confere("processo do comando e o filho dele derrubados no fim", len(ids) == 2 and not any(vivo(x) for x in ids), ids)
    confere("porta do app livre de novo", not g._porta_em_uso("127.0.0.1", porta))
    morre = [sys.executable, "-c", "import sys; sys.exit(3)"]
    r = g.carga(p, url=f"http://127.0.0.1:{porta_livre()}/", comando=morre, segundos=1, espera_subir=5)
    confere("app que fecha antes de responder = falhou com motivo", r["situacao"] == "falhou" and "código 3" in r["motivo"], r)
    vazio = projeto("carga2", {})
    r = g.carga(vazio)
    confere("sem url nem comando e sem como descobrir = pulado com o motivo do contrato",
            r["situacao"] == "pulado" and "informe `carga.url` ou `carga.comando` no contrato" in r["motivo"], r)
    # M6 (9ª auditoria): app que o kit saberia subir; sem carga.url/comando ele NUNCA sobe sozinho, só sugere
    pd = porta_livre()
    marca = TMP / "subiu-m6.txt"
    descob = projeto("carga-m6", {"app.py": "import pathlib\nclass A:\n    def run(self, port=0):\n        pass\n"
                                            f"if __name__ == '__main__':\n    pathlib.Path(r'{marca}').write_text('x')\n"
                                            f"    A().run(port={pd})\n"})
    r = g.carga(descob, segundos=0.5)
    confere("M6: sem carga.url/comando o kit não sobe o app (só sugere o comando)",
            r["situacao"] == "pulado" and not marca.exists() and "python app.py" in r["motivo"]
            and "carga.comando" in r["motivo"] and (r.get("sugestao") or {}).get("url", "").endswith(f":{pd}/"), r)
    r = g.carga(descob, segundos=0.3, espera_subir=3, descobrir=True)
    confere("M6: descobrir=True (chamada explícita) usa o comando achado", marca.exists(), r)
    so_log = {k for k in foto(p)} == {k for k in antes}
    confere("carga: nada escrito fora de .bspa/", so_log and foto(p) == antes)


# ---------------------------------------------------------------- entrada estranha e resumo

def t5_estranho():
    print("\n[5] entrada estranha e resumo")
    vazio = projeto("vazio", {})
    rs = [g.segredos(vazio), g.owasp(vazio), g.dependencias(vazio)]
    confere("pasta vazia: segredos, owasp e dependências = pulado", all(x["situacao"] == "pulado" for x in rs), [x["situacao"] for x in rs])
    chave = "ghp_" + aleatorio(36)
    b = projeto("binario", {"imagem.png": b"\x89PNG\x00\x00" + chave.encode() + bytes(range(256)),
                            "grande.txt": "x" * (1024 * 1024 + 10) + f'\ntoken = "{chave}"\n'})
    r = g.segredos(b)
    confere("binário e arquivo > 1 MB são ignorados sem travar", r["situacao"] == "pulado" and not r["achados"], r)
    nada = TMP / "nao-existe"
    rs = [g.segredos(nada), g.owasp(nada), g.seguranca(nada), g.dependencias(nada), g.carga(nada)]
    confere("pasta que não existe: nenhum erro, tudo pulado e nada criado",
            all(x["situacao"] == "pulado" for x in rs) and not nada.exists(), [x["situacao"] for x in rs])
    confere("função pública não levanta exceção (entrada absurda)", g.carga(TMP, url="::::", comando=None)["situacao"] in ("pulado", "aviso"))
    txt = g.resumo({"seguranca": {"situacao": "falhou", "motivo": "2 segredos", "relatorio": ".bspa/garantir/seguranca.md"},
                    "dependencias": {"situacao": "aviso", "motivo": "1 aviso"}, "carga": rs[-1]})
    confere("resumo: uma linha por passo", len(txt.splitlines()) == 3 and txt.startswith("- Segurança: falhou"), txt)
    en = g.resumo({"carga": {"situacao": "passou", "motivo": "ok"}}, en=True)
    r_en = g.owasp(projeto("owasp-en", {"a.py": "x = eval(y)\n"}), en=True)
    confere("versão em inglês (resumo e achados)", en.startswith("- Load test: passed") and "variable" in r_en["achados"][0]["indicio"], (en, r_en))


def main():
    try:
        t1_segredos()
        t2_owasp()
        t3_dependencias()
        t4_carga()
        t5_estranho()
    finally:
        shutil.rmtree(TMP, ignore_errors=True)
    total = len(falhas)
    print(f"\n{'TUDO CERTO' if not total else f'{total} FALHA(S)'}")
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main())
