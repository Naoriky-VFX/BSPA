#!/usr/bin/env python3
"""BSPA 5.8.0 — tipo do projeto (liga sozinho os passos "por tipo", sempre com o motivo) e índice do projeto
(item 12, RAG por script). Módulo irmão do bspa.py: só biblioteca padrão, sem IA, sem rede, nunca levanta exceção
para quem chama e só escreve dentro de <pasta>/.bspa/.

Regra de pontos (detecção por contexto de vários sinais; uma palavra solta nunca liga nada):
  segurança  pedido: termo forte 3 (login, senha, pagamento, pix, cpf, paciente, loja virtual...), termo médio 2
             (cliente, cadastro, usuário), teto 6 | dependência de login/pagamento 3 cada, teto 6 |
             tabela ou modelo de usuário/cliente 2 | assunto achado no código 1 por assunto, teto 4 |
             assunto só em documento 0,5, teto 1.  Liga com LIMITES["pontos_seguranca"] (3).
  carga      pedido (site, api, bot, servidor, painel, no ar...) 3 | framework web ou de bot (dependência ou import)
             3 cada, teto 6 | código que sobe servidor/bot (listen(, app.run(, uvicorn, polling...) 2 por sinal,
             teto 4 | documento 0,5, teto 1.  Liga com LIMITES["pontos_carga"] (3).
  operar     só quando a carga liga; sinais de produção (Dockerfile, compose, Procfile, pm2, systemd, serviço do
             Windows, deploy) 2 cada | pasta/arquivo de log 1 | bot (fica no ar o tempo todo) 1 |
             pedido (produção, no ar, 24h, deploy, hospedar) 2.  Liga com LIMITES["pontos_operar"] (2).
  dependências  nº de bibliotecas nos manifestos >= LIMITES["dependencias"].
  complexidade  linhas de código > LIMITES["linhas_complexidade"] ou arquivos > LIMITES["arquivos_complexidade"],
             ou pedido que descreve sistema grande (ERP, vários módulos...) com a pasta ainda vazia.
  ci         remote github.com no .git/config (lido do arquivo, sem rede).
  rag        arquivos/linhas de código acima de LIMITES["arquivos_rag"]/["linhas_rag"] ou muita documentação.
Assim um README que só cita "login" soma 0,5 e não liga nada; o pedido conta forte porque é a intenção da pessoa.
Limites: LIMITES < campo "tipo" do contrato ({"limites": {...}, "forcar": {...}}) < parâmetro limites=/forcar=.
"""
import ast
import datetime
import fnmatch
import hashlib
import json
import time
import itertools
import os
import re
import unicodedata
from pathlib import Path

VERSAO = "5.8.0"
PASTA_BSPA = ".bspa"
PASSOS = ["seguranca", "dependencias", "carga", "complexidade", "ci", "operar", "rag"]
SEMPRE = ["testes_primeiro", "lint", "changelog", "docs", "triagem"]

LIMITES = {
    "pontos_seguranca": 3,
    "pontos_carga": 3,
    "pontos_operar": 2,
    "dependencias": 15,
    "linhas_complexidade": 3000,
    "arquivos_complexidade": 40,
    "linhas_rag": 8000,
    "arquivos_rag": 80,
    "docs_rag": 15,          # nº de documentos .md/.rst
    "docs_kb_rag": 150,      # tamanho somado dos documentos, em KB
    "max_bytes": 1_000_000,  # arquivo maior que isso não é lido
    "max_arquivos": 20000,   # teto da varredura
    "max_ler": 4000,         # teto de arquivos lidos por inteiro
}

IGNORAR_PASTAS = {".git", "node_modules", ".venv", "venv", "__pycache__", "dist", "build", PASTA_BSPA, ".next",
                  ".nuxt", ".tox", ".mypy_cache", ".pytest_cache", ".ruff_cache", ".gradle", ".idea", "coverage"}

CODIGO = {".py": "python", ".pyw": "python", ".js": "javascript", ".mjs": "javascript", ".cjs": "javascript",
          ".jsx": "javascript", ".ts": "typescript", ".tsx": "typescript", ".go": "go", ".java": "java",
          ".cs": "csharp", ".php": "php", ".rb": "ruby", ".rs": "rust", ".kt": "kotlin", ".kts": "kotlin",
          ".swift": "swift", ".dart": "dart", ".c": "c", ".h": "c", ".cpp": "cpp", ".cc": "cpp", ".hpp": "cpp",
          ".vue": "vue", ".svelte": "svelte", ".lua": "lua", ".sh": "shell", ".ps1": "powershell",
          ".bat": "batch", ".cmd": "batch", ".sql": "sql", ".gd": "gdscript"}
WEB = {".html", ".htm", ".css", ".scss", ".sass", ".less"}
DOCS = {".md", ".markdown", ".rst"}
BINARIOS = {".png", ".jpg", ".jpeg", ".gif", ".bmp", ".ico", ".webp", ".svg", ".pdf", ".zip", ".gz", ".7z", ".rar",
            ".tar", ".exe", ".dll", ".so", ".dylib", ".bin", ".pyc", ".pyo", ".class", ".jar", ".war", ".woff",
            ".woff2", ".ttf", ".otf", ".eot", ".mp3", ".mp4", ".wav", ".ogg", ".avi", ".mov", ".mkv", ".webm",
            ".db", ".sqlite", ".sqlite3", ".psd", ".xlsx", ".xls", ".docx", ".doc", ".pptx", ".ppt", ".iso",
            ".msi", ".apk", ".aab", ".ipa", ".pkl", ".npy", ".npz", ".onnx", ".pt", ".h5", ".lock"}
NOMES_CONFIG = {"dockerfile", "procfile", "gemfile", "pipfile", "makefile", "go.mod", "cargo.toml"}

PLUGINS_POR_PASSO = {"seguranca": ["Security Guidance", "Claude Security plugin"], "operar": ["sentry"],
                     "rag": ["serena"]}

ROTULOS = {"seguranca": ("segurança", "security"), "dependencias": ("dependências", "dependencies"),
           "carga": ("carga", "load test"), "complexidade": ("complexidade", "complexity"),
           "ci": ("CI no GitHub", "GitHub CI"), "operar": ("operar (logs e erros)", "operate (logs and errors)"),
           "rag": ("índice do projeto", "project index"), "testes_primeiro": ("testes primeiro", "tests first"),
           "lint": ("lint", "lint"), "changelog": ("changelog", "changelog"), "docs": ("docs", "docs"),
           "triagem": ("triagem", "triage")}
# 5.8.0 (integrador): nomes dos tipos (kit/plugins.json, gravados em pt no tipo.json) só traduzidos na exibição
TIPOS_EN = {"Automação": "Automation", "Automação / economia": "Automation / savings", "Banco de dados": "Database",
            "Celular": "Mobile", "Código grande": "Large codebase", "Dados / dashboard": "Data / dashboard",
            "Documentação": "Documentation", "Documentos": "Documents", "Erros / uso": "Errors / usage", "Jogos": "Games",
            "Pagamentos": "Payments", "Pesquisa web": "Web research", "Publicar": "Publishing", "Qualidade": "Quality",
            "Segurança": "Security", "Testes": "Tests", "Testes de IA": "AI tests", "Testes no navegador": "Browser tests",
            "Vídeo": "Video", "Vídeo: análise": "Video: analysis", "Vídeo: cortes": "Video: cuts", "Vídeo: gerar": "Video: generate",
            "Vídeo: montagem": "Video: editing", "Web / visual": "Web / visual"}


def _t(pt, en, en_flag):
    return en if en_flag else pt


def _norm(s):
    """Minúsculas e sem acento (para casar o pedido em pt e en)."""
    s = unicodedata.normalize("NFKD", str(s or "").lower())
    return "".join(c for c in s if not unicodedata.combining(c))


def _n(x):
    return f"{x:g}"


# ---------------------------------------------------------------- sinais (rótulo pt, rótulo en, peso, regex)
SEG_PEDIDO = [
    ("login", "login", 3, r"\blog ?(in|on)\b|\bentrar com\b|\bsign ?in\b"),
    ("autenticação", "authentication", 3, r"\bautentica|\bauthenticat"),
    ("senha", "password", 3, r"\bsenhas?\b|\bpasswords?\b"),
    ("jwt/oauth", "jwt/oauth", 3, r"\bjwt\b|\boauth"),
    ("pagamento", "payment", 3, r"\bpagament|\bpagar\b|\bcobranca|\bcheckout\b|\bstripe\b|\bpix\b|\bmercado ?pago\b"
                                r"|\bcartao\b|\bcredit card\b|\bpayments?\b|\bbilling\b"),
    ("dados pessoais", "personal data", 3, r"\bcpf\b|\bcnpj\b|\bpacientes?\b|\bpatients?\b|\blgpd\b|\bgdpr\b"
                                           r"|\bprontuario|\bdados (pessoais|sensiveis|de clientes?)\b"),
    ("loja/SaaS", "store/SaaS", 3, r"\bloja virtual\b|\be-?commerce\b|\bsaas\b|\bmarketplace\b"),
    ("cliente", "customer", 2, r"\bclientes?\b|\bcustomers?\b"),
    ("cadastro", "sign-up", 2, r"\bcadastr|\bsign ?up\b|\bregistration\b"),
    ("usuário", "user", 2, r"\busuarios?\b|\busers?\b"),
]
SEG_CODIGO = [
    ("login", "login", r"(?i)\blog_?in\b|\blogout\b|\bsign_?in\b"),
    ("senha", "password", r"(?i)\bpassword\b|\bsenha\b|\bpasswd\b"),
    ("autenticação", "authentication", r"(?i)\bauthenticat|\bautentica|\bauth\b"),
    ("jwt/oauth", "jwt/oauth", r"(?i)\bjwt\b|\bjsonwebtoken\b|\boauth"),
    ("sessão", "session", r"(?i)\bsession\b"),
    ("pagamento", "payment", r"(?i)\bstripe\b|\bcheckout\b|\bpayments?\b|\bpagamento|\bmercadopago\b|\bpix\b"),
    ("dados pessoais", "personal data", r"(?i)\bcpf\b|\bcnpj\b|\bpaciente|\bpatient|\blgpd\b"),
    ("cliente", "customer", r"(?i)\bcliente|\bcustomer"),
]
SEG_TABELA = re.compile(r"(?i)create\s+table\s+(?:if\s+not\s+exists\s+)?[\"`'\[]?(?:\w+\.)?(?:users?|usuarios?|clientes?"
                        r"|customers?|pacientes?|patients?|accounts?|contas?)\b"
                        r"|class\s+(?:User|Usuario|Cliente|Customer|Paciente|Patient|Account)\w*\s*\([^)]*"
                        r"(?:Model|Base|AbstractUser|AbstractBaseUser|SQLModel|Document)"
                        r"|\bmodel\s+(?:User|Usuario|Customer|Cliente|Account)\s*\{"
                        r"|model\(\s*['\"](?:User|Usuario|Customer|Cliente)['\"]")
SEG_DEPS = {"bcrypt", "bcryptjs", "passlib", "argon2-cffi", "argon2", "passport", "passport-local", "passport-jwt",
            "jsonwebtoken", "pyjwt", "flask-login", "flask-jwt-extended", "flask-security", "flask-security-too",
            "next-auth", "@auth/", "authlib", "python-jose", "django-allauth", "djangorestframework-simplejwt",
            "django.contrib.auth", "express-session", "cookie-session", "@clerk/", "devise", "omniauth",
            "laravel/sanctum", "laravel/breeze", "laravel/fortify", "laravel/passport", "github.com/golang-jwt/jwt",
            "stripe", "@stripe/", "mercadopago", "pagseguro", "paypal-rest-sdk", "@paypal/", "braintree",
            "github.com/stripe/stripe-go", "asaas", "pagarme"}

CARGA_PEDIDO = [
    ("site", "site", 3, r"\bsite\b|\bwebsite\b|\blanding\b|\bpagina web\b"),
    ("API", "API", 3, r"\bapi\b|\bwebhooks?\b|\bendpoints?\b|\brest\b"),
    ("bot", "bot", 3, r"\bbot\b|\bchatbot\b|\bwhatsapp\b|\btelegram\b|\bdiscord\b"),
    ("servidor", "server", 3, r"\bservidor\b|\bserver\b|\bbackend\b"),
    ("painel/sistema web", "panel/web system", 3, r"\bpainel\b|\bdashboard\b|\bsistema web\b|\bsaas\b|\bloja virtual\b"
                                               r"|\be-?commerce\b|\bmarketplace\b"),
    ("no ar", "online", 3, r"\bno ar\b|\bonline\b"),
]
CARGA_CODIGO = [
    ("listen(", "listen(", r"\.listen\s*\("),
    ("app.run(", "app.run(", r"\bapp\.run\s*\(|\bweb\.run_app\s*\("),
    ("uvicorn", "uvicorn", r"\buvicorn\b|\bgunicorn\b"),
    ("http.server", "http.server", r"\bhttp\.server\b|\bHTTPServer\b|\bsocketserver\b"),
    ("createServer(", "createServer(", r"\bcreateServer\s*\(|\bListenAndServe"),
    ("rotas web", "web routes", r"@app\.(?:route|get|post)\b|@router\.(?:get|post)\b|\b(?:app|router)\.(?:get|post)\s*"
                                r"\(\s*['\"]/|\burlpatterns\s*="),
    ("bot no ar", "bot running", r"\brun_polling\b|\bstart_polling\b|\binfinity_polling\b|\bmakeWASocket\b"
                                 r"|\bbot\.launch\s*\(|\bclient\.run\s*\(|\bclient\.login\s*\("),
]
CARGA_DEPS_WEB = {"express", "fastify", "koa", "hapi", "@hapi/hapi", "@nestjs/core", "next", "nuxt", "@sveltejs/kit",
                  "@remix-run/node", "hono", "flask", "fastapi", "django", "aiohttp", "tornado", "starlette",
                  "uvicorn", "gunicorn", "sanic", "bottle", "cherrypy", "waitress", "hypercorn", "streamlit",
                  "github.com/gin-gonic/gin", "github.com/labstack/echo", "github.com/gofiber/fiber",
                  "github.com/gorilla/mux", "actix-web", "axum", "rocket", "warp", "rails", "sinatra", "puma",
                  "laravel/framework", "slim/slim", "symfony/http-kernel", "socket.io"}
CARGA_DEPS_BOT = {"@whiskeysockets/baileys", "baileys", "@adiwajshing/baileys", "whatsapp-web.js", "venom-bot",
                  "@wppconnect-team/wppconnect", "telegraf", "node-telegram-bot-api", "grammy", "python-telegram-bot",
                  "telegram", "aiogram", "pytelegrambotapi", "telebot", "discord.js", "discord.py", "discord",
                  "nextcord", "py-cord", "disnake", "slack-bolt", "@slack/bolt", "github.com/bwmarrin/discordgo",
                  "github.com/go-telegram-bot-api/telegram-bot-api", "serenity", "teloxide"}

OPERAR_PEDIDO = r"\bproducao\b|\bproduction\b|\bno ar\b|\b24 ?h\b|\b24/7\b|\bdeploy|\bhosped|\bpublicar\b|\bvps\b"
OPERAR_SERVICO_WIN = re.compile(r"(?i)\bnssm\b|\bsc(?:\.exe)?\s+create\b|New-Service|\bwinsw\b|schtasks\s+/create"
                                r"|Register-ScheduledTask")
DEPLOY_ARQS = {"fly.toml", "render.yaml", "vercel.json", "netlify.toml", "app.yaml", "railway.json", "railway.toml",
               "wrangler.toml", "heroku.yml"}

COMPLEXO_PEDIDO = (r"\bsistema grande\b|\bprojeto grande\b|\bvarios modulos\b|\bmuitos modulos\b|\berp\b"
                   r"|\bmarketplace\b|\bmuitos arquivos\b|\blarge (?:system|project|codebase)\b|\bmulti-?modul")

# tipos no vocabulário do campo "tipo" do plugins.json: (tipo, regex do pedido, dependências, extensões/arquivos)
TIPOS_REGRAS = [
    ("Web / visual", r"\bsite\b|\blanding\b|\bpagina\b|\btelas?\b|\bpainel\b|\bdashboard\b|\bfrontend\b|\binterface\b"
                     r"|\bloja virtual\b|\be-?commerce\b",
     {"react", "react-dom", "vue", "svelte", "next", "nuxt", "@angular/core", "tailwindcss", "vite"}, set(WEB)),
    ("Dados / dashboard", r"\bdashboard\b|\bgraficos?\b|\bindicadores\b|\brelatorios?\b|\bcharts?\b",
     {"pandas", "plotly", "chart.js", "recharts", "d3", "matplotlib", "seaborn", "streamlit", "dash"}, {".ipynb"}),
    ("Celular", r"\bcelular\b|\bandroid\b|\bios\b|\bflutter\b|\bapp mobile\b|\bmobile\b|\breact native\b",
     {"expo", "react-native"}, {"pubspec.yaml", "androidmanifest.xml", ".dart"}),
    ("Banco de dados", r"\bbanco de dados\b|\bdatabase\b|\bsql\b|\bpostgres|\bmysql\b|\bmongo",
     {"sqlalchemy", "prisma", "@prisma/client", "mongoose", "mongodb", "pg", "mysql", "mysql2", "sqlite3",
      "better-sqlite3", "psycopg2", "psycopg2-binary", "psycopg", "pymongo", "supabase", "@supabase/supabase-js",
      "firebase", "firebase-admin", "typeorm", "sequelize", "knex", "peewee", "sqlmodel", "drizzle-orm"},
     {".sql", "schema.prisma"}),
    ("Pagamentos", r"\bpagament|\bcheckout\b|\bpix\b|\bstripe\b|\bmercado ?pago\b|\bcobranca|\bpayments?\b",
     {"stripe", "@stripe/", "mercadopago", "pagseguro", "braintree", "@paypal/", "asaas", "pagarme"}, set()),
    ("Testes de IA", r"\bagente de ia\b|\binteligencia artificial\b|\bia\b|\bllm\b|\bchatbot\b|\bai agent\b|\brag\b",
     {"anthropic", "@anthropic-ai/sdk", "openai", "langchain", "llama-index", "google-generativeai",
      "@google/genai", "google-genai", "ollama"}, set()),
    ("Jogos", r"\bjogos?\b|\bgames?\b", {"pygame", "phaser", "three", "arcade", "pyxel"}, {"project.godot", ".gd"}),
    ("Vídeo", r"\bvideos?\b|\bcortes\b|\bshorts\b|\blegendas?\b", {"moviepy", "ffmpeg-python", "fluent-ffmpeg",
                                                                    "remotion", "opencv-python"}, set()),
    ("Documentos", r"\bpdf\b|\bplanilhas?\b|\bapresentac|\bdocumentos?\b|\bapostila\b",
     {"reportlab", "openpyxl", "python-docx", "docx", "python-pptx", "pptx", "pdfkit", "fpdf", "fpdf2", "xlsxwriter",
      "pdfmake", "exceljs"}, set()),
    ("Testes no navegador", r"\bplaywright\b|\bcypress\b|\bselenium\b|\bteste no navegador\b",
     {"playwright", "@playwright/test", "cypress", "selenium", "puppeteer"}, set()),
    ("Publicar", r"\bpublicar\b|\bhosped|\bdeploy|\bvercel\b|\bnetlify\b|\bcloudflare\b", {"vercel", "wrangler"},
     set(DEPLOY_ARQS)),
]


# ---------------------------------------------------------------- utilidades
_SEQ_TMP = itertools.count(1)


def _trocar_atomico(arq, escrever):
    """5.8.0 (B2 da 9ª auditoria): grava numa cópia de nome único (PID + contador, como o kit), vai ao disco e troca;
    repete no Windows se outro processo segura o arquivo; se der errado, a cópia não fica para trás."""
    arq = Path(arq)
    arq.parent.mkdir(parents=True, exist_ok=True)
    tmp = arq.with_name(f"{arq.name}.{os.getpid()}.{next(_SEQ_TMP)}.tmp")
    try:
        with open(tmp, "w", encoding="utf-8", newline="") as f:
            escrever(f)
            f.flush()
            os.fsync(f.fileno())
        for n in range(20):
            try:
                os.replace(tmp, arq)
                return
            except PermissionError:
                time.sleep(0.05 * (n + 1))
        os.replace(tmp, arq)
    finally:
        if tmp.exists():
            try:
                tmp.unlink()
            except OSError:
                pass


def _gravar_atomico(arq, texto):
    """Grava em .tmp e troca (os.replace), em UTF-8."""
    _trocar_atomico(arq, lambda f: f.write(texto.replace("\r\n", "\n")))


def _resposta(situacao, motivo, **extra):
    r = {"situacao": situacao, "motivo": motivo, "achados": [], "relatorio": ""}
    r.update(extra)
    return r


def _limites(pasta, limites, forcar):
    """Junta LIMITES < campo "tipo" do contrato < parâmetros. Devolve (limites, forcar, tipo do contrato, avisos)."""
    lim = dict(LIMITES)
    frc = {}
    tipo_contrato = ""
    avisos = []
    arq = Path(pasta) / PASTA_BSPA / "contrato.json" if pasta else None
    if arq is not None and arq.is_file():
        try:
            dados = json.loads(arq.read_text(encoding="utf-8-sig"))
            tipo = dados.get("tipo") if isinstance(dados, dict) else None
            if isinstance(tipo, str):
                tipo_contrato = tipo
            elif isinstance(tipo, dict):
                tipo_contrato = str(tipo.get("nome") or "")
                for k, v in (tipo.get("limites") or {}).items():
                    if k in lim and isinstance(v, (int, float)) and not isinstance(v, bool):
                        lim[k] = v
                for k, v in (tipo.get("forcar") or {}).items():
                    if k in PASSOS and isinstance(v, bool):
                        frc[k] = v
        except (ValueError, OSError, AttributeError, TypeError):
            avisos.append("contrato")
    for k, v in (limites or {}).items() if isinstance(limites, dict) else []:
        if k in lim and isinstance(v, (int, float)) and not isinstance(v, bool):
            lim[k] = v
    for k, v in (forcar or {}).items() if isinstance(forcar, dict) else []:
        if k in PASSOS and v is not None:
            frc[k] = bool(v)
    return lim, frc, tipo_contrato, avisos


def _classe(rel, nome, ext):
    n = nome.lower()
    if ext in BINARIOS:
        return "binario"
    if ext in CODIGO:
        return "codigo"
    if ext in WEB:
        return "web"
    if ext in DOCS or (ext == ".txt" and (rel.lower().startswith("docs/") or n.startswith("readme"))):
        return "doc"
    if ext in (".json", ".toml", ".yml", ".yaml", ".cfg", ".ini", ".txt", ".xml", ".service", ".env.example",
               ".prisma", ".gradle", ".vbs") or n in NOMES_CONFIG or n.startswith("dockerfile"):
        return "config"
    return "outro"


def _varrer(pasta, lim):
    """Arquivos do projeto (sem as pastas ignoradas): caminho relativo, extensão, tamanho, mtime e classe."""
    raiz = Path(pasta)
    itens, pastas = [], []
    cortado = False
    if not raiz.is_dir():
        return itens, pastas, cortado
    for atual, dirs, arqs in os.walk(raiz):
        dirs[:] = sorted(d for d in dirs if d not in IGNORAR_PASTAS and not d.endswith(".egg-info"))
        base = Path(atual)
        rel_dir = "" if base == raiz else base.relative_to(raiz).as_posix()
        if rel_dir:
            pastas.append(rel_dir)
        for nome in sorted(arqs):
            if len(itens) >= lim["max_arquivos"]:
                cortado = True
                break
            p = base / nome
            try:
                st = p.stat()
            except OSError:
                continue
            if not p.is_file():
                continue
            rel = (rel_dir + "/" + nome) if rel_dir else nome
            ext = p.suffix.lower()
            itens.append({"rel": rel, "nome": nome, "ext": ext, "tam": st.st_size, "mtime": st.st_mtime_ns,
                          "abs": p, "classe": _classe(rel, nome, ext)})
        if cortado:
            break
    return itens, pastas, cortado


class _Leitor:
    """Lê texto com teto de tamanho e de quantidade; binário ou erro vira None (nunca derruba)."""

    def __init__(self, lim):
        self.lim = lim
        self.lidos = 0
        self.cache = {}

    def texto(self, item):
        rel = item["rel"]
        if rel in self.cache:
            return self.cache[rel]
        txt = None
        if item["tam"] <= self.lim["max_bytes"] and item["classe"] != "binario" and self.lidos < self.lim["max_ler"]:
            self.lidos += 1
            try:
                with open(item["abs"], "rb") as f:
                    dados = f.read()
                if b"\0" not in dados[:8192]:
                    txt = dados.decode("utf-8", errors="replace")
            except OSError:
                txt = None
        self.cache[rel] = txt
        return txt


def _linhas(txt):
    return sum(1 for x in txt.splitlines() if x.strip()) if txt else 0


# ---------------------------------------------------------------- dependências (manifestos)
_RE_CHAVE = re.compile(r"""^\s*["']?([A-Za-z0-9_@][A-Za-z0-9._@/-]*)["']?\s*=""")
_RE_STR = re.compile(r"""["']([A-Za-z0-9@][A-Za-z0-9._@/-]*)""")


def _norm_dep(nome):
    n = nome.strip().lower()
    return n if ("/" in n or n.startswith("@")) else n.replace("_", "-")


def _deps_toml(txt, eco):
    """pyproject.toml, Pipfile e Cargo.toml por linhas (sem tomllib, que só existe no 3.11)."""
    nomes = set()
    secao, em_lista = "", False
    for linha in txt.splitlines():
        s = linha.split("#", 1)[0].strip() if not linha.strip().startswith(("'", '"')) else linha.strip()
        if not s:
            continue
        if em_lista:
            nomes.update(_norm_dep(x) for x in _RE_STR.findall(s))
            if "]" in re.sub(r'"[^"]*"|\'[^\']*\'', "", s):
                em_lista = False
            continue
        if s.startswith("["):
            secao = s.strip("[] ").lower()
            if eco == "cargo" and re.match(r"(?:target\..+\.)?(?:dev-|build-)?dependencies\.(.+)$", secao):
                nomes.add(_norm_dep(secao.rsplit(".", 1)[-1]))
            continue
        m = _RE_CHAVE.match(s)
        if eco == "pyproject":
            lista_proj = (secao == "project" and m and m.group(1) == "dependencies") or \
                secao in ("project.optional-dependencies", "dependency-groups")
            if lista_proj and "=" in s and "[" in s.split("=", 1)[1]:
                resto = s.split("=", 1)[1]
                nomes.update(_norm_dep(x) for x in _RE_STR.findall(resto))
                em_lista = "]" not in re.sub(r'"[^"]*"|\'[^\']*\'', "", resto)
                continue
            if m and re.match(r"tool\.poetry\.(?:dev-)?dependencies$|tool\.poetry\.group\..+\.dependencies$", secao):
                if m.group(1).lower() != "python":
                    nomes.add(_norm_dep(m.group(1)))
        elif eco == "pipfile":
            if m and secao in ("packages", "dev-packages"):
                nomes.add(_norm_dep(m.group(1)))
        elif eco == "cargo":
            if m and re.match(r"(?:target\..+\.)?(?:dev-|build-)?dependencies$", secao):
                nomes.add(_norm_dep(m.group(1)))
    nomes.discard("python")
    return nomes


def _deps_de(item, txt):
    """Nomes das bibliotecas de um manifesto (conjunto vazio se não for manifesto ou estiver quebrado)."""
    n = item["nome"].lower()
    nomes = set()
    try:
        if n == "package.json":
            d = json.loads(txt)
            for k in ("dependencies", "devDependencies"):
                if isinstance(d.get(k), dict):
                    nomes.update(x.lower() for x in d[k])
        elif n == "composer.json":
            d = json.loads(txt)
            for k in ("require", "require-dev"):
                if isinstance(d.get(k), dict):
                    nomes.update(x.lower() for x in d[k] if x.lower() != "php" and not x.lower().startswith(("ext-", "lib-")))
        elif (n.startswith("requirements") and n.endswith(".txt")) or \
                (item["rel"].lower().startswith("requirements/") and n.endswith(".txt")):
            for linha in txt.splitlines():
                s = linha.split("#", 1)[0].strip()
                if not s or s.startswith("-"):
                    continue
                m = re.search(r"#egg=([\w.-]+)", linha) or re.match(r"([A-Za-z0-9][A-Za-z0-9._-]*)", s)
                if m:
                    nomes.add(_norm_dep(m.group(1)))
        elif n == "pyproject.toml":
            nomes = _deps_toml(txt, "pyproject")
        elif n == "pipfile":
            nomes = _deps_toml(txt, "pipfile")
        elif n == "cargo.toml":
            nomes = _deps_toml(txt, "cargo")
        elif n == "go.mod":
            bloco = False
            for linha in txt.splitlines():
                s = linha.strip()
                if s.startswith("require ("):
                    bloco = True
                    continue
                if bloco and s.startswith(")"):
                    bloco = False
                    continue
                if "// indirect" in s:
                    continue
                m = re.match(r"require\s+(\S+)\s+v", s) or (re.match(r"(\S+)\s+v\d", s) if bloco else None)
                if m:
                    nomes.add(m.group(1).lower())
        elif n == "gemfile":
            nomes.update(x.lower() for x in re.findall(r"""^\s*gem\s+['"]([^'"]+)""", txt, re.M))
    except (ValueError, AttributeError, TypeError):
        return set()
    return nomes


def _casa_dep(dep, conjunto):
    for s in conjunto:
        if s.endswith("/"):
            if dep.startswith(s):
                return s.rstrip("/")
        elif dep == s or dep.startswith(s + "/"):
            return s
    return None


_RE_IMP_PY = re.compile(r"^\s*(?:from|import)\s+([A-Za-z_][\w.]*)", re.M)
_RE_IMP_JS = re.compile(r"""(?:require\s*\(\s*|\bfrom\s+|\bimport\s+)['"]([^.'"/][^'"]*)['"]""")
_RE_IMP_GO = re.compile(r'"((?:github\.com|golang\.org)/[^"\s]+)"')


def _importados(item, txt):
    """Pacotes de fora que o código importa (conta como sinal de dependência mesmo sem manifesto)."""
    lang = CODIGO.get(item["ext"], "")
    out = set()
    if lang == "python":
        for mod in _RE_IMP_PY.findall(txt):
            out.add(_norm_dep(mod.split(".")[0]))
            out.add(mod.lower())
        if "django.contrib.auth" in txt:
            out.add("django.contrib.auth")
    elif lang in ("javascript", "typescript", "vue", "svelte"):
        for mod in _RE_IMP_JS.findall(txt):
            partes = mod.split("/")
            out.add(("/".join(partes[:2]) if mod.startswith("@") else partes[0]).lower())
    elif lang == "go":
        out.update(x.lower() for x in _RE_IMP_GO.findall(txt))
    return out


# ---------------------------------------------------------------- git (ci)
def _remotes_github(pasta):
    """Remotes com github.com no .git/config (segue o arquivo .git de worktree). Credenciais na URL são cortadas."""
    git = Path(pasta) / ".git"
    try:
        if git.is_file():
            alvo = git.read_text(encoding="utf-8", errors="replace").strip()
            if alvo.lower().startswith("gitdir:"):
                git = (Path(pasta) / alvo.split(":", 1)[1].strip()).resolve()
                comum = git / "commondir"
                if comum.is_file():
                    git = (git / comum.read_text(encoding="utf-8", errors="replace").strip()).resolve()
        cfg = git / "config"
        if not cfg.is_file():
            return []
        txt = cfg.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return []
    achados, remoto = [], None
    for linha in txt.splitlines():
        s = linha.strip()
        m = re.match(r'\[remote\s+"([^"]+)"\]', s)
        if m:
            remoto = m.group(1)
            continue
        if s.startswith("["):
            remoto = None
            continue
        m = re.match(r"url\s*=\s*(\S+)", s)
        if remoto and m and "github.com" in m.group(1).lower():
            url = re.sub(r"(https?://)[^/@]+@", r"\1", m.group(1))
            achados.append(f"{remoto} {url}")
    return achados


# ---------------------------------------------------------------- detecção
def _somar_pedido(pedido_n, regras, en):
    """Pontos do pedido: cada assunto conta uma vez, com o seu peso."""
    pts, sinais = 0.0, []
    for pt, ing, peso, rx in regras:
        if re.search(rx, pedido_n):
            pts += peso
            sinais.append(_t("pedido: ", "request: ", en) + _t(pt, ing, en))
    return pts, sinais


def _passo(ligado, motivo, sinais, pontos=None):
    d = {"ligado": bool(ligado), "motivo": motivo, "sinais": list(sinais)[:12]}
    if pontos is not None:
        d["pontos"] = round(float(pontos), 2)
    return d


def _motivo_pontos(lig, pts, minimo, sinais, en):
    if lig:
        return _t(f"{_n(pts)} pontos (mínimo {_n(minimo)}): ", f"{_n(pts)} points (minimum {_n(minimo)}): ", en) + \
            "; ".join(sinais[:3])
    if not sinais:
        return _t("nenhum sinal", "no signal", en)
    return _t(f"poucos sinais ({_n(pts)} de {_n(minimo)} pontos)", f"few signals ({_n(pts)} of {_n(minimo)} points)", en)


def detectar(pasta, pedido="", en=False, limites=None, forcar=None):
    """5.8.0: lê o pedido e os arquivos da pasta e diz quais passos "por tipo" ligam, cada um com motivo e sinais.
    Devolve {"situacao", "motivo", "achados", "relatorio", "passos", "tipos", "plugins_sugeridos", "sempre", "medidas"}."""
    try:
        return _detectar(pasta, pedido, en, limites, forcar)
    except Exception as exc:  # nunca derruba o kit
        r = _resposta("aviso", _t(f"detecção do tipo incompleta ({type(exc).__name__})",
                                  f"project type detection incomplete ({type(exc).__name__})", en))
        r.update({"passos": {p: _passo(False, _t("não detectado", "not detected", en), []) for p in PASSOS},
                  "tipos": [], "plugins_sugeridos": [], "sempre": list(SEMPRE), "medidas": {}})
        return r


def _detectar(pasta, pedido, en, limites, forcar):
    pasta_ok = bool(pasta) and Path(pasta).is_dir()
    lim, frc, tipo_contrato, avisos = _limites(pasta if pasta_ok else None, limites, forcar)
    pedido = str(pedido or "")
    pn = _norm(pedido)
    itens, pastas, cortado = _varrer(pasta, lim) if pasta_ok else ([], [], False)
    leitor = _Leitor(lim)

    deps_manifesto, importados = set(), set()
    n_cod, n_lin, n_docs, docs_bytes = 0, 0, 0, 0
    seg_cod, carga_cod, seg_doc, carga_doc = {}, {}, {}, {}
    tabelas, prod, exts, nomes = [], [], set(), set()
    tem_log = any(p.split("/")[-1].lower() in ("logs", "log") for p in pastas)
    for it in itens:
        exts.add(it["ext"])
        nomes.add(it["nome"].lower())
        cl, n = it["classe"], it["nome"].lower()
        if it["ext"] == ".log":
            tem_log = True
        if cl == "binario":
            continue
        if cl == "doc":
            n_docs += 1
            docs_bytes += it["tam"]
            txt = leitor.texto(it)
            if txt:   # documento vale no máximo 1 ponto: para de procurar quando já chegou lá
                for pt, ing, rx in (SEG_CODIGO if len(seg_doc) < 2 else []):
                    if _t(pt, ing, en) not in seg_doc and re.search(rx, txt):
                        seg_doc[_t(pt, ing, en)] = it["rel"]
                for pt, ing, rx in (CARGA_CODIGO if len(carga_doc) < 2 else []):
                    if _t(pt, ing, en) not in carga_doc and re.search(rx, txt):
                        carga_doc[_t(pt, ing, en)] = it["rel"]
            continue
        txt = leitor.texto(it) if cl in ("codigo", "config") else None
        if cl == "codigo":
            n_cod += 1
            n_lin += _linhas(txt)
            if txt:
                importados |= _importados(it, txt)
                for pt, ing, rx in SEG_CODIGO:   # até 3 arquivos por sinal bastam (o ponto já foi dado)
                    if len(seg_cod.get(_t(pt, ing, en), [])) < 3 and re.search(rx, txt):
                        seg_cod.setdefault(_t(pt, ing, en), []).append(it["rel"])
                for pt, ing, rx in CARGA_CODIGO:
                    if len(carga_cod.get(_t(pt, ing, en), [])) < 3 and re.search(rx, txt):
                        carga_cod.setdefault(_t(pt, ing, en), []).append(it["rel"])
        if txt:
            deps_manifesto |= _deps_de(it, txt)
            if not tabelas and SEG_TABELA.search(txt):
                tabelas.append(it["rel"])
        # sinais de produção (operar)
        if n.startswith("dockerfile") or it["ext"] == ".dockerfile":
            prod.append(("Dockerfile", it["rel"]))
        elif re.match(r"(docker-)?compose[\w.-]*\.ya?ml$", n):
            prod.append(("docker compose", it["rel"]))
        elif n == "procfile":
            prod.append(("Procfile", it["rel"]))
        elif re.match(r"ecosystem\.config\.(js|cjs|json)$", n):
            prod.append(("pm2", it["rel"]))
        elif it["ext"] == ".service" or (txt and "[Service]" in txt and "ExecStart" in txt):
            prod.append(("systemd", it["rel"]))
        elif n in DEPLOY_ARQS:
            prod.append(("deploy", it["rel"]))
        elif it["rel"].lower().startswith(".github/workflows/") and ("deploy" in n or (txt and re.search(r"(?i)\bdeploy", txt))):
            prod.append(("deploy", it["rel"]))
        elif txt and it["ext"] in (".yml", ".yaml") and re.search(r"(?m)^kind:\s*Deployment\b", txt):
            prod.append(("deploy", it["rel"]))
        if txt and it["ext"] in (".bat", ".cmd", ".ps1", ".vbs", ".xml") and OPERAR_SERVICO_WIN.search(txt):
            prod.append((_t("serviço do Windows", "Windows service", en), it["rel"]))
        if n == "package.json" and txt and re.search(r"\bpm2\b", txt):
            prod.append(("pm2", it["rel"]))
    evid = deps_manifesto | importados
    if pasta_ok and lim["max_ler"] <= leitor.lidos:
        avisos.append("leitura")

    passos = {}
    # segurança
    p_ped, s_ped = _somar_pedido(pn, SEG_PEDIDO, en)
    p_ped = min(p_ped, 6)
    deps_seg = sorted({c for c in (_casa_dep(d, SEG_DEPS) for d in evid) if c})
    p_dep = min(3 * len(deps_seg), 6)
    p_tab = 2 if tabelas else 0
    p_cod = min(len(seg_cod), 4)
    p_doc = min(0.5 * len(seg_doc), 1)
    pts = p_ped + p_dep + p_tab + p_cod + p_doc
    sinais = s_ped + [_t("dependência: ", "dependency: ", en) + d for d in deps_seg]
    sinais += [_t(f"tabela de usuários/clientes ({tabelas[0]})", f"user/customer table ({tabelas[0]})", en)] if tabelas else []
    sinais += [_t("código: ", "code: ", en) + f"{k} ({v[0]}" + (f" +{len(v) - 1}" + ("..." if len(v) >= 3 else "") if len(v) > 1 else "") + ")"
               for k, v in seg_cod.items()]
    sinais += [_t("documento: ", "doc: ", en) + f"{k} ({v})" for k, v in seg_doc.items()]
    lig = pts >= lim["pontos_seguranca"]
    passos["seguranca"] = _passo(lig, _motivo_pontos(lig, pts, lim["pontos_seguranca"], sinais, en), sinais, pts)

    # dependências
    n_dep = len(deps_manifesto)
    lig = n_dep >= lim["dependencias"]
    if n_dep == 0:
        mot = _t("nenhuma lista de bibliotecas ainda", "no dependency list yet", en)
    else:
        mot = _t(f"{n_dep} bibliotecas (limite {_n(lim['dependencias'])})",
                 f"{n_dep} libraries (limit {_n(lim['dependencias'])})", en)
    passos["dependencias"] = _passo(lig, mot, sorted(deps_manifesto)[:12])

    # carga
    p_ped, s_ped = _somar_pedido(pn, CARGA_PEDIDO, en)
    p_ped = min(p_ped, 3)
    deps_web = sorted({c for c in (_casa_dep(d, CARGA_DEPS_WEB) for d in evid) if c})
    deps_bot = sorted({c for c in (_casa_dep(d, CARGA_DEPS_BOT) for d in evid) if c})
    p_dep = min(3 * (len(deps_web) + len(deps_bot)), 6)
    p_cod = min(2 * len(carga_cod), 4)
    p_doc = min(0.5 * len(carga_doc), 1)
    pts_carga = p_ped + p_dep + p_cod + p_doc
    sinais = s_ped + [_t("servidor web: ", "web server: ", en) + d for d in deps_web]
    sinais += [_t("bot: ", "bot: ", en) + d for d in deps_bot]
    sinais += [_t("código: ", "code: ", en) + f"{k} ({v[0]})" for k, v in carga_cod.items()]
    sinais += [_t("documento: ", "doc: ", en) + f"{k} ({v})" for k, v in carga_doc.items()]
    carga_lig = pts_carga >= lim["pontos_carga"]
    passos["carga"] = _passo(carga_lig, _motivo_pontos(carga_lig, pts_carga, lim["pontos_carga"], sinais, en),
                             sinais, pts_carga)

    # complexidade
    pedido_grande = bool(re.search(COMPLEXO_PEDIDO, pn))
    acima = n_lin > lim["linhas_complexidade"] or n_cod > lim["arquivos_complexidade"]
    medida = _t(f"{n_lin} linhas em {n_cod} arquivos de código (limites {_n(lim['linhas_complexidade'])} linhas / "
                f"{_n(lim['arquivos_complexidade'])} arquivos)",
                f"{n_lin} lines in {n_cod} code files (limits {_n(lim['linhas_complexidade'])} lines / "
                f"{_n(lim['arquivos_complexidade'])} files)", en)
    if acima:
        lig, mot = True, medida
    elif pedido_grande and n_cod == 0:
        lig, mot = True, _t("pedido descreve sistema grande (medir de novo quando houver código)",
                            "request describes a large system (measure again once there is code)", en)
    else:
        lig, mot = False, medida
    passos["complexidade"] = _passo(lig, mot, [medida] + ([_t("pedido: sistema grande", "request: large system", en)]
                                                          if pedido_grande else []))

    # ci
    remotes = _remotes_github(pasta) if pasta_ok else []
    passos["ci"] = _passo(bool(remotes), _t("projeto no GitHub (remote no .git/config)",
                                            "project on GitHub (remote in .git/config)", en) if remotes else
                          _t("sem remote do GitHub no .git/config", "no GitHub remote in .git/config", en), remotes)

    # operar
    sinais = []
    vistos = set()
    p_op = 0.0
    for nome, rel in prod:
        if nome not in vistos:
            vistos.add(nome)
            p_op += 2
            sinais.append(f"{nome} ({rel})")
    if tem_log:
        p_op += 1
        sinais.append(_t("pasta ou arquivo de log", "log folder or file", en))
    if deps_bot or _t("bot no ar", "bot running", en) in carga_cod:
        p_op += 1
        sinais.append(_t("bot fica no ar o tempo todo", "bot stays online all the time", en))
    if re.search(OPERAR_PEDIDO, pn):
        p_op += 2
        sinais.append(_t("pedido: fica no ar / produção", "request: stays online / production", en))
    lig = carga_lig and p_op >= lim["pontos_operar"]
    if lig:
        mot = _t(f"app que fica no ar, {_n(p_op)} pontos de produção: ", f"app that stays online, {_n(p_op)} production "
                 f"points: ", en) + "; ".join(sinais[:3])
    elif not carga_lig:
        mot = _t("não é app que fica no ar", "not an app that stays online", en)
    else:
        mot = _t(f"fica no ar, mas sem sinais de produção ({_n(p_op)} de {_n(lim['pontos_operar'])} pontos)",
                 f"stays online, but no production signals ({_n(p_op)} of {_n(lim['pontos_operar'])} points)", en)
    passos["operar"] = _passo(lig, mot, sinais, p_op)

    # rag
    kb = docs_bytes / 1024
    motivos = []
    if n_cod > lim["arquivos_rag"]:
        motivos.append(_t(f"{n_cod} arquivos de código (limite {_n(lim['arquivos_rag'])})",
                          f"{n_cod} code files (limit {_n(lim['arquivos_rag'])})", en))
    if n_lin > lim["linhas_rag"]:
        motivos.append(_t(f"{n_lin} linhas de código (limite {_n(lim['linhas_rag'])})",
                          f"{n_lin} lines of code (limit {_n(lim['linhas_rag'])})", en))
    if n_docs >= lim["docs_rag"]:
        motivos.append(_t(f"{n_docs} documentos (limite {_n(lim['docs_rag'])})",
                          f"{n_docs} documents (limit {_n(lim['docs_rag'])})", en))
    if kb >= lim["docs_kb_rag"]:
        motivos.append(_t(f"{kb:.0f} KB de documentação (limite {_n(lim['docs_kb_rag'])} KB)",
                          f"{kb:.0f} KB of documentation (limit {_n(lim['docs_kb_rag'])} KB)", en))
    medida = _t(f"{n_cod} arquivos de código, {n_lin} linhas, {n_docs} documentos ({kb:.0f} KB)",
                f"{n_cod} code files, {n_lin} lines, {n_docs} documents ({kb:.0f} KB)", en)
    passos["rag"] = _passo(bool(motivos), "; ".join(motivos) if motivos else
                           _t("projeto pequeno: ", "small project: ", en) + medida, [medida])

    # força manual do líder
    for k, v in frc.items():
        antes = passos[k]["ligado"]
        passos[k]["ligado"] = v
        passos[k]["forcado"] = True
        passos[k]["motivo"] = _t("decisão do líder", "leader's decision", en) + \
            _t(f" (a detecção dizia: {'ligado' if antes else 'desligado'})",
               f" (detection said: {'on' if antes else 'off'})", en)

    # tipos e plugins
    tipos = []
    for nome_tipo, rx, deps_t, arqs_t in TIPOS_REGRAS:
        if (rx and re.search(rx, pn)) or any(_casa_dep(d, deps_t) for d in evid) or (exts | nomes) & arqs_t:
            tipos.append(nome_tipo)
    if passos["seguranca"]["ligado"]:
        tipos.insert(0, "Segurança")
    if passos["operar"]["ligado"]:
        tipos.append("Erros / uso")
    if passos["rag"]["ligado"] or passos["complexidade"]["ligado"]:
        tipos.append("Código grande")
    vocab = _vocabulario_plugins()
    if vocab["tipos"]:
        tipos = [x for x in tipos if x in vocab["tipos"]]
    tipos = list(dict.fromkeys(tipos))
    sugeridos = []
    for passo, nomes_p in PLUGINS_POR_PASSO.items():
        if passos[passo]["ligado"]:
            sugeridos += [x for x in nomes_p if not vocab["plugins"] or x in vocab["plugins"]]

    ligados = [p for p in PASSOS if passos[p]["ligado"]]
    achados = [{"passo": p, "ligado": True, "motivo": passos[p]["motivo"]} for p in ligados]
    if "contrato" in avisos:
        achados.append({"aviso": _t("campo 'tipo' do contrato ilegível; usei os limites padrão",
                                    "contract 'tipo' field unreadable; used default limits", en)})
    if cortado or "leitura" in avisos:
        achados.append({"aviso": _t("projeto muito grande: a varredura parou no teto (LIMITES)",
                                    "very large project: the scan stopped at the cap (LIMITES)", en)})
    if ligados:
        motivo = _t(f"{len(ligados)} de {len(PASSOS)} passos por tipo ligados: ",
                    f"{len(ligados)} of {len(PASSOS)} per-type steps on: ", en) + \
            ", ".join(_t(*ROTULOS[p], en) for p in ligados)
    else:
        motivo = _t("nenhum passo por tipo ligado (seguem só os de sempre)",
                    "no per-type step on (only the always-on steps run)", en)
    situacao = "passou" if (pasta_ok or pedido.strip()) else "pulado"
    if situacao == "pulado":
        motivo = _t("pasta não encontrada e pedido vazio: nada para detectar",
                    "folder not found and empty request: nothing to detect", en)
    r = _resposta(situacao, motivo, achados=achados)
    r.update({"versao": VERSAO, "pasta": str(pasta or ""), "pedido": pedido[:500], "en": bool(en),
              "tipo_contrato": tipo_contrato, "passos": passos, "tipos": tipos, "plugins_sugeridos": sugeridos,
              "sempre": list(SEMPRE), "limites": lim,
              "medidas": {"arquivos": len(itens), "arquivos_codigo": n_cod, "linhas_codigo": n_lin,
                          "documentos": n_docs, "documentos_kb": round(kb, 1), "dependencias": n_dep,
                          "varredura_cortada": cortado}})
    return r


_VOCAB = {}


def _vocabulario_plugins():
    """Tipos e nomes do kit/plugins.json (vazio se não der para ler: aí nada é filtrado)."""
    if not _VOCAB:
        _VOCAB.update({"tipos": set(), "plugins": set()})
        try:
            dados = json.loads((Path(__file__).resolve().parent / "plugins.json").read_text(encoding="utf-8"))
            for p in dados.get("plugins", []):
                _VOCAB["tipos"].add(p.get("tipo", ""))
                _VOCAB["plugins"].add(p.get("plugin", ""))
        except (OSError, ValueError, AttributeError):
            pass
    return _VOCAB


# ---------------------------------------------------------------- gravar / ler / resumo
def gravar(pasta, resultado):
    """5.8.0: grava o resultado de detectar em .bspa/tipo.json (atômico, com data e hora)."""
    try:
        dados = dict(resultado or {})
        dados["gravado_em"] = datetime.datetime.now().isoformat(timespec="seconds")
        _gravar_atomico(Path(pasta) / PASTA_BSPA / "tipo.json", json.dumps(dados, ensure_ascii=False, indent=1,
                                                                           default=str) + "\n")
        en = bool(dados.get("en"))
        return _resposta("passou", _t("tipo do projeto gravado", "project type saved", en),
                         relatorio=f"{PASTA_BSPA}/tipo.json")
    except Exception as exc:
        return _resposta("aviso", f"tipo.json: {type(exc).__name__}")


def ler(pasta):
    """5.8.0: lê .bspa/tipo.json. Sem arquivo (ou quebrado) devolve situação "pulado" com o motivo."""
    arq = Path(pasta or ".") / PASTA_BSPA / "tipo.json"
    try:
        if not arq.is_file():
            return _resposta("pulado", "ainda não há tipo gravado", passos={}, tipos=[], sempre=list(SEMPRE))
        dados = json.loads(arq.read_text(encoding="utf-8-sig"))
        if not isinstance(dados, dict):
            raise ValueError("formato")
        return dados
    except Exception as exc:
        return _resposta("pulado", f"tipo.json ilegível ({type(exc).__name__})", passos={}, tipos=[],
                         sempre=list(SEMPRE))


def resumo(resultado, en=False):
    """5.8.0: bloco curto, uma linha por passo (ligado/desligado + motivo), para o kit mostrar e registrar."""
    try:
        r = resultado or {}
        passos = r.get("passos") or {}
        linhas = [_t("Tipo do projeto: ", "Project type: ", en) + (", ".join(TIPOS_EN.get(x, x) if en else x
                                                                              for x in (r.get("tipos") or [])) or
                                                                   _t("geral", "general", en))]
        linhas.append(_t("Sempre ligados: ", "Always on: ", en) +
                      ", ".join(_t(*ROTULOS.get(x, (x, x)), en) for x in (r.get("sempre") or SEMPRE)))
        for p in PASSOS:
            d = passos.get(p) or {}
            estado = _t("ligado", "on", en) if d.get("ligado") else _t("desligado", "off", en)
            linhas.append(f"- {_t(*ROTULOS[p], en)}: {estado} — {d.get('motivo') or _t('sem dados', 'no data', en)}")
        if r.get("plugins_sugeridos"):
            linhas.append(_t("Plugins sugeridos: ", "Suggested plugins: ", en) + ", ".join(r["plugins_sugeridos"]))
        return "\n".join(linhas)
    except Exception:
        return _t("Tipo do projeto: sem dados", "Project type: no data", en)


# ---------------------------------------------------------------- índice (item 12)
_RE_SIMB = {
    "js": [("classe", r"^\s*(?:export\s+)?(?:default\s+)?(?:abstract\s+)?class\s+([A-Za-z_$][\w$]*)"),
           ("funcao", r"^\s*(?:export\s+)?(?:default\s+)?(?:async\s+)?function\s*\*?\s*([A-Za-z_$][\w$]*)"),
           ("funcao", r"^(?:export\s+)?(?:const|let|var)\s+([A-Za-z_$][\w$]*)\s*=\s*(?:async\s*)?"
                      r"(?:function\b|\([^)]*\)\s*=>|[A-Za-z_$][\w$]*\s*=>)"),
           ("export", r"^export\s+(?:const|let|var|interface|type|enum)\s+([A-Za-z_$][\w$]*)")],
    "python": [("classe", r"^class\s+(\w+)"), ("funcao", r"^(?:async\s+)?def\s+(\w+)")],
    "go": [("funcao", r"^func\s+(?:\([^)]*\)\s*)?([A-Za-z_]\w*)"), ("classe", r"^type\s+(\w+)\s+(?:struct|interface)")],
    "rust": [("funcao", r"^\s*(?:pub(?:\([^)]*\))?\s+)?(?:async\s+)?fn\s+(\w+)"),
             ("classe", r"^\s*(?:pub(?:\([^)]*\))?\s+)?(?:struct|enum|trait)\s+(\w+)")],
    "php": [("classe", r"^\s*(?:abstract\s+|final\s+)?(?:class|interface|trait)\s+(\w+)"),
            ("funcao", r"^\s*(?:public\s+|private\s+|protected\s+)?(?:static\s+)?function\s+(\w+)")],
    "java": [("classe", r"^\s*(?:(?:public|private|protected|internal|static|abstract|final|sealed|partial|data|open)\s+)*"
                        r"(?:class|interface|enum|record|struct|object)\s+(\w+)"),
             ("funcao", r"^\s+(?:public|protected|internal)\s+(?:static\s+)?(?:async\s+)?(?:override\s+)?"
                        r"[\w<>\[\],.?]+\s+(\w+)\s*\(")],
    "ruby": [("classe", r"^\s*(?:class|module)\s+([A-Z]\w*)"), ("funcao", r"^\s*def\s+(?:self\.)?(\w+[?!]?)")],
}
_LANG_RE = {"javascript": "js", "typescript": "js", "vue": "js", "svelte": "js", "python": "python", "go": "go",
            "rust": "rust", "php": "php", "java": "java", "csharp": "java", "kotlin": "java", "ruby": "ruby",
            "dart": "java", "swift": "java"}
ENTRADAS = {"main.py", "app.py", "__main__.py", "manage.py", "wsgi.py", "asgi.py", "server.py", "bot.py", "run.py",
            "index.js", "index.ts", "index.mjs", "server.js", "server.ts", "app.js", "app.ts", "main.js", "main.ts",
            "bot.js", "main.go", "main.rs", "program.cs", "index.php", "main.dart", "main.kt", "main.java"}


def _simbolos(lang, txt):
    """Classes e funções de topo: Python pelo ast (com volta para regex se o arquivo não compila), o resto por regex."""
    out = []
    if lang == "python":
        try:
            arv = ast.parse(txt)
            for n in arv.body:
                if isinstance(n, ast.ClassDef):
                    out.append(("classe", n.name))
                elif isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    out.append(("funcao", n.name))
            return _ordenar_simb(out)
        except (SyntaxError, ValueError, RecursionError, MemoryError, TypeError):
            out = []
    regras = _RE_SIMB.get(_LANG_RE.get(lang, ""), [])
    if not regras:
        return out
    vistos = set()
    for linha in txt.splitlines()[:20000]:
        for tipo, rx in regras:
            m = re.match(rx, linha)
            if m and m.group(1) not in vistos and m.group(1) not in ("if", "for", "while", "switch", "return", "new"):
                vistos.add(m.group(1))
                out.append((tipo, m.group(1)))
                break
    return _ordenar_simb(out)


def _ordenar_simb(lista):
    return [x for x in lista if not x[1].startswith("_")] + [x for x in lista if x[1].startswith("_")]


def _titulos_md(txt):
    tit, cerca = [], False
    for linha in txt.splitlines():
        if linha.strip().startswith(("```", "~~~")):
            cerca = not cerca
            continue
        m = None if cerca else re.match(r"^(#{1,3})\s+(.+?)\s*#*\s*$", linha)
        if m:
            tit.append(m.group(2)[:80])
            if len(tit) >= 15:
                break
    return tit


def _chave_import(rel):
    p = Path(rel)
    return (p.parent.name if p.stem in ("__init__", "index", "mod") else p.stem).lower()


_RE_IMP_REL_JS = re.compile(r"""(?:require\s*\(\s*|\bfrom\s+|\bimport\s*\(?\s*)['"](\.{1,2}/[^'"]+)['"]""")
_RE_FROM_PY = re.compile(r"^\s*from\s+(\.*)([\w.]*)\s+import\s+\(?([\w, ]+)", re.M)
_RE_IMPORT_PY = re.compile(r"^\s*import\s+([\w., ]+)", re.M)


def _chaves_importadas(lang, txt):
    ch = set()
    if lang == "python":
        for pontos, mod, nomes in _RE_FROM_PY.findall(txt):
            ch.update(x.lower() for x in mod.split(".") if x)
            if pontos:
                ch.update(x.strip().split(" ")[0].lower() for x in nomes.split(",") if x.strip())
        for grupo in _RE_IMPORT_PY.findall(txt):
            for mod in grupo.split(","):
                ch.update(x.lower() for x in mod.strip().split(" ")[0].split(".") if x)
    elif lang in ("javascript", "typescript", "vue", "svelte"):
        for caminho in _RE_IMP_REL_JS.findall(txt):
            p = Path(caminho)
            nome = p.name.split(".")[0] if p.suffix in (".js", ".ts", ".jsx", ".tsx", ".mjs", ".cjs", ".vue") else p.name
            ch.add((p.parent.name if nome == "index" else nome).lower())
    return ch


def _eh_teste(rel):
    n = rel.lower()
    base = n.rsplit("/", 1)[-1]
    return base.startswith("test_") or "_test." in base or ".test." in base or ".spec." in base or \
        n.startswith(("tests/", "test/", "__tests__/")) or "/tests/" in n or "/__tests__/" in n


def _linha_arquivo(a, en):
    partes = [a["linguagem"], _t(f"{a['linhas']} linhas", f"{a['linhas']} lines", en)]
    if a.get("entrada"):
        partes.append(_t("entrada", "entry", en))
    if a.get("importado_por"):
        partes.append(_t(f"importado por {a['importado_por']}", f"imported by {a['importado_por']}", en))
    cls = [s["nome"] for s in a["simbolos"] if s["tipo"] == "classe"][:6]
    fun = [s["nome"] for s in a["simbolos"] if s["tipo"] != "classe"][:8]
    sim = []
    if cls:
        sim.append(_t("classes ", "classes ", en) + ", ".join(cls))
    if fun:
        sim.append(_t("funções ", "functions ", en) + ", ".join(fun))
    return f"- `{a['caminho']}` ({', '.join(partes)})" + (": " + "; ".join(sim) if sim else "")


def _linha_doc(d):
    return f"- `{d['caminho']}`" + (": " + "; ".join(d["titulos"][:6]) if d["titulos"] else "")


def _assinatura(itens):
    h = hashlib.sha1()
    for it in itens:
        if it["classe"] in ("codigo", "doc"):
            h.update(f"{it['rel']}|{it['tam']}|{it['mtime']}\n".encode("utf-8", "replace"))
    return h.hexdigest()


def indexar(pasta, limite_linhas=400, en=False, limites=None):
    """5.8.0 item 12: grava .bspa/indice.md (curto, para IA) e .bspa/indice.json (completo). Se nada mudou desde o
    último índice, não refaz ("pulado", "índice em dia"). Devolve o dicionário padrão + arquivos, docs, cortado."""
    try:
        return _indexar(pasta, limite_linhas, en, limites)
    except Exception as exc:
        return _resposta("aviso", _t(f"índice não gerado ({type(exc).__name__})", f"index not built ({type(exc).__name__})",
                                     en))


def _indexar(pasta, limite_linhas, en, limites):
    raiz = Path(pasta or "")
    if not pasta or not raiz.is_dir():
        return _resposta("pulado", _t("pasta não encontrada", "folder not found", en))
    try:
        limite_linhas = max(5, int(limite_linhas))
    except (TypeError, ValueError):
        limite_linhas = 400
    lim, _, _, _ = _limites(pasta, limites, None)
    itens, pastas, cortado_varr = _varrer(pasta, lim)
    validos = [it for it in itens if it["classe"] in ("codigo", "doc")]
    if not validos:
        return _resposta("pulado", _t("nada para indexar (sem código nem documentos)",
                                      "nothing to index (no code or documents)", en))
    assin = _assinatura(itens)
    arq_json = raiz / PASTA_BSPA / "indice.json"
    arq_md = raiz / PASTA_BSPA / "indice.md"
    try:
        velho = json.loads(arq_json.read_text(encoding="utf-8")) if arq_json.is_file() else {}
    except (OSError, ValueError):
        velho = {}
    if isinstance(velho, dict) and velho.get("assinatura") == assin and velho.get("limite_linhas") == limite_linhas \
            and velho.get("en") == bool(en) and arq_md.is_file():
        return _resposta("pulado", _t("índice em dia", "index up to date", en), relatorio=f"{PASTA_BSPA}/indice.md",
                         json=f"{PASTA_BSPA}/indice.json", arquivos=len(velho.get("arquivos", [])),
                         docs=len(velho.get("docs", [])), cortado=velho.get("cortado", False))

    leitor = _Leitor(lim)
    entradas_pkg = set()
    pkg = raiz / "package.json"
    if pkg.is_file():
        try:
            d = json.loads(pkg.read_text(encoding="utf-8-sig"))
            for v in [d.get("main")] + (list(d["bin"].values()) if isinstance(d.get("bin"), dict) else [d.get("bin")]):
                if isinstance(v, str):
                    entradas_pkg.add(v.replace("\\", "/").lstrip("./") if v.startswith("./") else v.replace("\\", "/"))
        except (OSError, ValueError, AttributeError, TypeError):
            pass
    arquivos, docs, contagem = [], [], {}
    # Desempenho (9ª auditoria): só relê o arquivo que mudou (tamanho ou data); o resto vem do índice anterior.
    cache_velho = velho.get("cache") if isinstance(velho, dict) and velho.get("versao") == VERSAO and         isinstance(velho.get("cache"), dict) else {}
    cache = {}
    for it in validos:
        ant = cache_velho.get(it["rel"])
        if isinstance(ant, dict) and ant.get("tam") == it["tam"] and ant.get("mtime") == it["mtime"]:
            cache[it["rel"]] = ant
            if it["classe"] == "doc":
                docs.append({"caminho": it["rel"], "titulos": list(ant.get("titulos") or []), "bytes": it["tam"]})
                continue
            lang, simb, n_lin, chaves, legivel = CODIGO[it["ext"]], [tuple(x) for x in ant.get("simb") or []],                 int(ant.get("linhas") or 0), list(ant.get("chaves") or []), bool(ant.get("legivel"))
        else:
            txt = leitor.texto(it)
            if it["classe"] == "doc":
                tit = _titulos_md(txt) if txt else []
                docs.append({"caminho": it["rel"], "titulos": tit, "bytes": it["tam"]})
                if txt is not None:
                    cache[it["rel"]] = {"tam": it["tam"], "mtime": it["mtime"], "titulos": tit}
                continue
            lang = CODIGO[it["ext"]]
            simb = (_simbolos(lang, txt) if txt else [])[:40]
            n_lin, chaves, legivel = _linhas(txt), sorted(_chaves_importadas(lang, txt) if txt else set()), txt is not None
            if legivel:                          # não lido (corte de leitura): tenta de novo na próxima vez
                cache[it["rel"]] = {"tam": it["tam"], "mtime": it["mtime"], "simb": [list(x) for x in simb], "linhas": n_lin,
                                    "chaves": chaves, "legivel": legivel}
        for ch in chaves:
            if ch != _chave_import(it["rel"]):
                contagem[ch] = contagem.get(ch, 0) + 1
        prof = it["rel"].count("/")
        entrada = it["rel"] in entradas_pkg or (it["nome"].lower() in ENTRADAS and
                                                (prof == 0 or (prof == 1 and it["rel"].split("/")[0].lower()
                                                               in ("src", "app", "cmd", "server", "bot", "backend"))))
        arquivos.append({"caminho": it["rel"], "linguagem": lang, "linhas": n_lin, "bytes": it["tam"],
                         "entrada": entrada, "teste": _eh_teste(it["rel"]),
                         "simbolos": [{"tipo": t, "nome": n} for t, n in simb[:40]], "legivel": legivel})
    for a in arquivos:
        a["importado_por"] = contagem.get(_chave_import(a["caminho"]), 0)
        a["importancia"] = (1000 if a["entrada"] else 0) + 40 * min(a["importado_por"], 25) + \
            min(a["linhas"], 2000) / 10 - (300 if a["teste"] else 0)
    arquivos.sort(key=lambda a: (-a["importancia"], a["caminho"]))
    docs.sort(key=lambda d: (0 if d["caminho"].lower().startswith("readme") else 1, -d["bytes"], d["caminho"]))

    # árvore resumida: até 2 níveis, com contagem de código e docs
    arvore = {}
    for it in validos:
        partes = it["rel"].split("/")[:-1]
        for i in range(1, min(len(partes), 2) + 1):
            k = "/".join(partes[:i]) + "/"
            c = arvore.setdefault(k, [0, 0])
            c[0 if it["classe"] == "codigo" else 1] += 1
    linhas_arv = [f"- `{k}` ({_t(f'{v[0]} código, {v[1]} docs', f'{v[0]} code, {v[1]} docs', en)})"
                  for k, v in sorted(arvore.items(), key=lambda kv: (-(kv[1][0] + kv[1][1]), kv[0]))]
    raiz_n = sum(1 for it in validos if "/" not in it["rel"])
    linhas_arv.insert(0, f"- `./` ({_t(f'{raiz_n} arquivos na raiz', f'{raiz_n} files at the root', en)})")

    tot_lin = sum(a["linhas"] for a in arquivos)
    cab = [_t(f"# Índice do projeto (BSPA {VERSAO}, gerado por script)", f"# Project index (BSPA {VERSAO}, built by script)", en),
           _t(f"{len(arquivos)} arquivos de código ({tot_lin} linhas), {len(docs)} documentos. "
              f"Gerado em {datetime.datetime.now().isoformat(timespec='minutes')}. Lista completa: .bspa/indice.json",
              f"{len(arquivos)} code files ({tot_lin} lines), {len(docs)} documents. "
              f"Built at {datetime.datetime.now().isoformat(timespec='minutes')}. Full list: .bspa/indice.json", en),
           ""]
    l_cod = [_linha_arquivo(a, en) for a in arquivos]
    l_doc = [_linha_doc(d) for d in docs]
    resto = limite_linhas - len(cab) - 1
    q_arv = min(len(linhas_arv), max(0, int(resto * 0.15) - 1))
    q_doc = min(len(l_doc), max(0, int(resto * 0.25) - 1))
    q_cod = min(len(l_cod), max(0, resto - (q_arv + 1 if q_arv else 0) - (q_doc + 1 if q_doc else 0) - 1))
    sobra = resto - (q_arv + 1 if q_arv else 0) - (q_doc + 1 if q_doc else 0) - (q_cod + 1)
    for _ in range(2):
        if sobra > 1 and q_doc < len(l_doc):
            add = min(len(l_doc) - q_doc, sobra - (0 if q_doc else 1))
            sobra -= add + (0 if q_doc else 1)
            q_doc += add
        if sobra > 1 and q_arv < len(linhas_arv):
            add = min(len(linhas_arv) - q_arv, sobra - (0 if q_arv else 1))
            sobra -= add + (0 if q_arv else 1)
            q_arv += add
    md = list(cab)
    if q_arv:
        md += [_t("## Pastas", "## Folders", en)] + linhas_arv[:q_arv]
    md += [_t("## Código (mais importantes primeiro)", "## Code (most important first)", en)] + l_cod[:q_cod]
    if q_doc:
        md += [_t("## Documentos", "## Documents", en)] + l_doc[:q_doc]
    fora = (len(l_cod) - q_cod) + (len(l_doc) - q_doc)
    cortado = fora > 0 or q_arv < len(linhas_arv)
    if cortado:
        md.append(_t(f"(... {fora} arquivos fora do corte de {limite_linhas} linhas; ver .bspa/indice.json)",
                     f"(... {fora} files beyond the {limite_linhas}-line cut; see .bspa/indice.json)", en))
    md = md[:limite_linhas]

    dados = {"versao": VERSAO, "gerado_em": datetime.datetime.now().isoformat(timespec="seconds"),
             "assinatura": assin, "limite_linhas": limite_linhas, "en": bool(en), "cortado": cortado,
             "varredura_cortada": cortado_varr, "pastas": arvore, "arquivos": arquivos, "docs": docs, "cache": cache}
    _gravar_atomico(arq_json, json.dumps(dados, ensure_ascii=False, indent=1) + "\n")
    _gravar_atomico(arq_md, "\n".join(md) + "\n")
    return _resposta("passou", _t(f"índice gravado ({len(arquivos)} arquivos de código, {len(docs)} documentos)",
                                  f"index saved ({len(arquivos)} code files, {len(docs)} documents)", en),
                     relatorio=f"{PASTA_BSPA}/indice.md", json=f"{PASTA_BSPA}/indice.json", arquivos=len(arquivos),
                     docs=len(docs), cortado=cortado, linhas_md=len(md))


PASTAS_COMPARTILHADAS = {"contratos", "contracts", "shared", "compartilhado", "compartilhados", "common", "comum",
                         "types", "interfaces", "schemas"}


def _casa_padrao(rel, padrao):
    p = str(padrao or "").replace("\\", "/").strip()
    while p.startswith("./"):
        p = p[2:]
    if not p or p in ("*", "**", "**/*"):
        return True
    if any(c in p for c in "*?["):
        return fnmatch.fnmatch(rel, p) or fnmatch.fnmatch(rel, p.rstrip("/") + "/*")
    if p.endswith("/"):
        return rel.startswith(p)
    return rel == p or rel.startswith(p + "/")


def trecho_para_area(pasta, padroes_da_area, limite_linhas=120, en=False):
    """5.8.0: só a parte do índice que interessa a uma equipe (arquivos da área + contratos/compartilhados), para o kit
    colar no começo da tarefa. Atualiza o índice antes se mudou. Devolve o dicionário padrão + "texto"."""
    try:
        return _trecho(pasta, padroes_da_area, limite_linhas, en)
    except Exception as exc:
        return _resposta("aviso", _t(f"trecho do índice indisponível ({type(exc).__name__})",
                                     f"index excerpt unavailable ({type(exc).__name__})", en), texto="")


def _trecho(pasta, padroes, limite_linhas, en):
    raiz = Path(pasta or "")
    if not pasta or not raiz.is_dir():
        return _resposta("pulado", _t("pasta não encontrada", "folder not found", en), texto="")
    if isinstance(padroes, str):
        padroes = [padroes]
    padroes = [str(x) for x in (padroes or []) if str(x or "").strip()]
    try:
        limite_linhas = max(3, int(limite_linhas))
    except (TypeError, ValueError):
        limite_linhas = 120
    arq_json = raiz / PASTA_BSPA / "indice.json"
    lim_idx = 400
    try:
        velho = json.loads(arq_json.read_text(encoding="utf-8")) if arq_json.is_file() else {}
        lim_idx = int(velho.get("limite_linhas", 400))
    except (OSError, ValueError, TypeError, AttributeError):
        pass
    indexar(pasta, limite_linhas=lim_idx, en=en)
    try:
        dados = json.loads(arq_json.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return _resposta("pulado", _t("sem índice (projeto sem código ainda)", "no index (project has no code yet)", en),
                         texto="")
    contratos = ["contratos/"]
    try:
        c = json.loads((raiz / PASTA_BSPA / "contrato.json").read_text(encoding="utf-8-sig"))
        if isinstance(c.get("contratos"), str):
            contratos = [c["contratos"]]
        if isinstance(c.get("compartilhados"), list):
            contratos += [str(x) for x in c["compartilhados"]]
    except (OSError, ValueError, AttributeError):
        pass

    def compartilhado(rel):
        if any(_casa_padrao(rel, p) for p in contratos):
            return True
        return any(seg.lower() in PASTAS_COMPARTILHADAS for seg in rel.split("/")[:-1]) or \
            Path(rel).stem.lower() in ("types", "schema", "schemas", "contrato", "contract")

    area_c, area_d, comp = [], [], []
    for a in dados.get("arquivos", []):
        if padroes and any(_casa_padrao(a["caminho"], p) for p in padroes):
            area_c.append(_linha_arquivo(a, en))
        elif compartilhado(a["caminho"]):
            comp.append(_linha_arquivo(a, en))
    for d in dados.get("docs", []):
        if padroes and any(_casa_padrao(d["caminho"], p) for p in padroes):
            area_d.append(_linha_doc(d))
        elif compartilhado(d["caminho"]):
            comp.append(_linha_doc(d))
    if not (area_c or area_d or comp):
        return _resposta("pulado", _t("nenhum arquivo da área no índice ainda", "no file of this area in the index yet",
                                      en), texto="", relatorio=f"{PASTA_BSPA}/indice.json", arquivos=0,
                         compartilhados=0)
    cab = [_t(f"Índice da sua área (BSPA {VERSAO}): {', '.join(padroes) or '-'}",
              f"Index of your area (BSPA {VERSAO}): {', '.join(padroes) or '-'}", en)]
    corpo = area_c + area_d
    if comp:
        corpo += [_t("Contratos e compartilhados (só ler; mudança passa pelo líder):",
                     "Contracts and shared files (read only; changes go through the leader):", en)] + comp
    total = len(cab) + len(corpo)
    if total > limite_linhas:
        corpo = corpo[:max(0, limite_linhas - len(cab) - 1)]
        fora = total - len(cab) - len(corpo)
        corpo.append(_t(f"(... mais {fora} linhas em .bspa/indice.json)", f"(... {fora} more lines in .bspa/indice.json)",
                        en))
    texto = "\n".join((cab + corpo)[:limite_linhas])
    return _resposta("passou", _t(f"{len(area_c) + len(area_d)} arquivos da área, {len(comp)} compartilhados",
                                  f"{len(area_c) + len(area_d)} area files, {len(comp)} shared", en),
                     relatorio=f"{PASTA_BSPA}/indice.json", texto=texto, arquivos=len(area_c) + len(area_d),
                     compartilhados=len(comp))
