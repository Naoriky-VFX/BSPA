#!/usr/bin/env python3
"""BSPA 5.8.0, passo Garantir (itens 6, 7 e 8): segurança (segredos + checklist OWASP), dependências e teste de carga.
Tudo por script, só biblioteca padrão, sem IA e sem instalar nada. Quem decide ligar cada passo é o bspa.py (pelo tipo
do projeto); aqui só se executa e devolve {"situacao", "motivo", "achados", "relatorio", ...}. Relatórios em .bspa/garantir/."""
from __future__ import annotations
from pathlib import Path
import fnmatch
import functools
import json
import itertools
import math
import os
import re
import shlex
import shutil
import signal
import socket
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

IGNORAR = {".git", "node_modules", ".venv", "venv", "__pycache__", "dist", "build", ".bspa"}
MAX_BYTES = 1024 * 1024
SEM_JANELA = getattr(subprocess, "CREATE_NO_WINDOW", 0)
LOCKS = {"package-lock.json", "npm-shrinkwrap.json", "yarn.lock", "pnpm-lock.yaml", "bun.lockb", "bun.lock",
         "poetry.lock", "pipfile.lock", "uv.lock", "pdm.lock", "cargo.lock", "composer.lock", "gemfile.lock", "go.sum"}
PLUGINS_SEGURANCA = ["Security Guidance", "Claude Security plugin"]   # nomes exatos do kit/plugins.json (n 15 e 16)
ORDEM = {"falhou": 3, "aviso": 2, "passou": 1, "pulado": 0}


# ---------------------------------------------------------------- base comum

def _t(pt, en, en_flag=False):
    """5.8.0: texto em português ou inglês."""
    return en if en_flag else pt


def _res(situacao, motivo, achados=None, relatorio="", **extra):
    """5.8.0: dicionário padrão que todo passo devolve."""
    d = {"situacao": situacao, "motivo": motivo, "achados": list(achados or []), "relatorio": relatorio}
    d.update(extra)
    return d


def _seguro(func):
    """5.8.0: função pública nunca levanta exceção; erro interno vira 'aviso' e o trabalho segue."""
    @functools.wraps(func)
    def envolta(*a, **k):
        try:
            return func(*a, **k)
        except Exception as e:  # noqa: BLE001
            en = bool(k.get("en"))
            return _res("aviso", _t(f"o passo não terminou ({type(e).__name__}); fica para a revisão final",
                                    f"the step did not finish ({type(e).__name__}); left for the final review", en),
                        erro_interno=True)
    return envolta


def _sem_rede():
    """5.8.0: BSPA_SEM_REDE=1 desliga tudo o que usa rede."""
    return os.environ.get("BSPA_SEM_REDE", "").strip() not in ("", "0")


def _varrer(pasta):
    """5.8.0: arquivos do projeto, sem as pastas ignoradas pela spec."""
    for raiz, dirs, nomes in os.walk(pasta):
        dirs[:] = sorted(d for d in dirs if d not in IGNORAR and not d.endswith(".egg-info"))
        for n in sorted(nomes):
            yield Path(raiz) / n


def _texto(p):
    """5.8.0: conteúdo de texto do arquivo, ou None (binário, grande demais ou ilegível)."""
    try:
        if p.stat().st_size > MAX_BYTES:
            return None
        b = p.read_bytes()
    except OSError:
        return None
    if b"\0" in b[:8192]:
        return None
    return b.decode("utf-8", errors="replace")


def _rel(pasta, p):
    try:
        return Path(p).resolve().relative_to(Path(pasta).resolve()).as_posix()
    except (ValueError, OSError):
        return Path(p).name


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


def _gravar(pasta, nome, texto):
    """5.8.0: grava o relatório em .bspa/garantir/ (atômico, UTF-8) e devolve o caminho relativo."""
    d = Path(pasta) / ".bspa" / "garantir"
    d.mkdir(parents=True, exist_ok=True)
    alvo = d / nome
    _trocar_atomico(alvo, lambda f: f.write(texto.replace("\r\n", "\n").replace("\n", os.linesep)))
    return f".bspa/garantir/{nome}"


def _eh_teste(rel):
    """5.8.0: arquivo de teste (valores falsos são esperados ali)."""
    partes = rel.lower().split("/")
    nome = partes[-1]
    if any(p in ("test", "tests", "__tests__", "spec", "specs", "fixtures", "__mocks__") for p in partes[:-1]):
        return True
    return bool(re.match(r"(test_.*|.*_test\.\w+|.*\.(test|spec)\.\w+|conftest\.py)$", nome))


def _entropia(s):
    if not s:
        return 0.0
    n = len(s)
    return -sum(c / n * math.log2(c / n) for c in (s.count(x) for x in set(s)))


def _mascarar(v):
    """5.8.0: só os 4 primeiros caracteres (menos, se o valor for curto) + reticências."""
    v = str(v)
    return v[:min(4, max(1, len(v) // 2))] + "…"


# ---------------------------------------------------------------- .gitignore

def _regras_gitignore(pasta):
    """5.8.0: regras do .gitignore da raiz do projeto (leitura simples, sem git)."""
    arq = Path(pasta) / ".gitignore"
    txt = _texto(arq) if arq.is_file() else None
    regras = []
    for bruta in (txt or "").splitlines():
        s = bruta.strip()
        if not s or s.startswith("#"):
            continue
        neg = s.startswith("!")
        if neg:
            s = s[1:]
        so_pasta = s.endswith("/")
        s = s.rstrip("/")
        ancorado = "/" in s
        s = s.lstrip("/").lower()
        if s:
            regras.append((neg, s, ancorado, so_pasta))
    return regras


def _ignorado(rel, regras):
    """5.8.0: o caminho (relativo, com /) cai em alguma regra do .gitignore?"""
    partes = rel.lower().split("/")
    res = False
    for neg, pad, anc, so_pasta in regras:
        casou = False
        for i in range(1, len(partes) + 1):
            if so_pasta and i == len(partes):
                continue
            if anc:
                sub = "/".join(partes[:i])
                casou = fnmatch.fnmatchcase(sub, pad) or (pad.startswith("**/") and fnmatch.fnmatchcase(sub, pad[3:]))
            else:
                casou = fnmatch.fnmatchcase(partes[i - 1], pad)
            if casou:
                break
        if casou:
            res = not neg
    return res


# ---------------------------------------------------------------- 6a. segredos

_PREFIXOS = (
    ("chave de API (sk-)", "API key (sk-)", re.compile(r"(?<![\w-])sk-(?:ant-|proj-|svcacct-)?[A-Za-z0-9_-]{20,}")),
    ("chave do Stripe", "Stripe key", re.compile(r"\b(?:sk|rk)_live_[A-Za-z0-9]{16,}")),
    ("token do GitHub", "GitHub token", re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,})")),
    ("token do Slack", "Slack token", re.compile(r"\bxox[abposr]-[A-Za-z0-9-]{10,}")),
    ("chave do Google", "Google key", re.compile(r"\bAIza[0-9A-Za-z_-]{35}")),
    ("chave da AWS", "AWS key", re.compile(r"\b(?:AKIA|ASIA|AGPA|AIDA|AROA)[0-9A-Z]{16}\b")),
    ("token JWT", "JWT token", re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}")),
)
_PRIV = re.compile(r"-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY-----")
_URL_SENHA = re.compile(r"\b[a-z][a-z0-9+.-]*://([^\s:/@'\"`]+):([^\s/@'\"`]+)@")
_PALAVRA_SEGREDO = r"(?:senha|password|passwd|pwd|secret|token|api[_-]?key|apikey|chave[_-]?api|private[_-]?key|access[_-]?key)"
_ATRIB = re.compile(r"(?i)\b([A-Za-z0-9_.-]*" + _PALAVRA_SEGREDO + r"[A-Za-z0-9_]*)[\"']?\s*(?::=|=|:)\s*"
                    r"(?:[rbuRBU]{1,2})?([\"'`])(.*?)\2")
_CHAVE_NAO = re.compile(r"(?i)(?:_|-)(?:url|uri|path|file|name|type|field|label|header|endpoint|len|length|min|max|"
                        r"prefix|regex|pattern|hint|msg|message|placeholder|key_name|env|var|id_field|expires?|ttl)$")
_MARCADORES = ("xxx", "changeme", "change_me", "change-me", "your", "seu_", "sua_", "seu-", "sua-", "example", "exemplo",
               "dummy", "fake", "falso", "placeholder", "sample", "redacted", "oculto", "<", ">", "${", "{{", "%(", "$(",
               "process.env", "os.environ", "getenv", "***", "...", "…", "todo", "replace", "insira", "coloque", "aqui",
               "here", "test", "teste", "senha", "password", "secret", "token", "dummy", "null", "none", "undefined")
_SENHAS_PADRAO = {"password", "pass", "senha", "secret", "admin", "root", "postgres", "user", "guest", "test", "teste",
                  "changeme", "example", "pwd"}
_ENV_EXEMPLO = (".example", ".sample", ".template", ".dist", ".defaults", ".tpl")


def _marcador(v):
    """5.8.0: o valor é marcador/exemplo (não é segredo de verdade)?"""
    s = v.strip()
    low = s.lower()
    if len(s) < 8 or re.fullmatch(r"(.)\1+", s):
        return True
    if any(m in low for m in _MARCADORES):
        return True
    if re.fullmatch(r"[a-z_]+", s) and "_" in s:    # cara de identificador, não de segredo
        return True
    return False


def _eh_env(nome):
    n = nome.lower()
    if n.endswith(_ENV_EXEMPLO) or n.startswith("example") or n.startswith("sample"):
        return False
    return n == ".env" or n.startswith(".env.") or n.endswith(".env")


def _env_real(texto):
    """5.8.0: linha do .env com valor de verdade (chave sensível ou valor com cara de segredo); (linha, valor) ou None."""
    for i, bruta in enumerate(texto.splitlines(), 1):
        m = re.match(r"\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_.]*)\s*=\s*(.*)$", bruta)
        if not m:
            continue
        chave, valor = m.group(1), m.group(2).strip().strip("\"'").strip()
        if not valor or any(x in valor.lower() for x in _MARCADORES):
            continue
        sensivel = re.search(r"(?i)" + _PALAVRA_SEGREDO + r"|cookie|auth|credential", chave)
        if (sensivel and len(valor) >= 4 and valor.lower() not in _SENHAS_PADRAO) or (len(valor) >= 16 and _entropia(valor) >= 3.5):
            return i, valor
    return None


def _segredos_linha(linhas, i, linha, teste):
    """5.8.0: (tipo_pt, tipo_en, valor) do segredo da linha, ou None."""
    for pt, en, rx in _PREFIXOS:
        for m in rx.finditer(linha):
            v = m.group(0)
            if en == "JWT token" and len(v) < 60:
                continue
            if any(x in v.lower() for x in ("xxxx", "example", "exemplo", "your", "fake", "dummy", "0000000000")):
                continue
            if _entropia(v) < 3.0:
                continue
            return pt, en, v
    if _PRIV.search(linha):
        corpo = "".join(l.strip() for l in linhas[i:i + 6])
        corpo = re.sub(r"[^A-Za-z0-9+/=]", "", corpo)
        if len(corpo) >= 64 and _entropia(corpo) >= 4.0:
            return "chave privada (PEM)", "private key (PEM)", corpo
    for m in _URL_SENHA.finditer(linha):
        senha = m.group(2)
        if senha.lower() in _SENHAS_PADRAO or len(senha) < 4 or any(x in senha.lower() for x in ("${", "<", "{", "%", "xxx", "***", "$")):
            continue
        return "URL com usuário e senha", "URL with user and password", senha
    for m in _ATRIB.finditer(linha):
        chave, valor = m.group(1), m.group(3)
        if _CHAVE_NAO.search(chave) or " " in valor.strip() or re.match(r"(?i)(https?:|/|\./|\.\./|[a-z]:\\)", valor):
            continue
        if _marcador(valor):
            continue
        minimo, ent = (16, 3.5) if teste else (8, 3.0)
        if len(valor) < minimo or _entropia(valor) < ent:
            continue
        return "senha ou chave escrita no código", "password or key written in the code", valor
    return None


@_seguro
def segredos(pasta, arquivos=None, en=False):
    """5.8.0 (item 6): procura segredo gravado no código e .env fora do .gitignore. Segredo real = 'falhou'."""
    pasta = Path(pasta)
    if not pasta.is_dir():
        return _res("pulado", _t("a pasta do projeto não existe", "the project folder does not exist", en))
    regras = _regras_gitignore(pasta)
    if arquivos:
        lista = []
        for a in arquivos:
            p = Path(a)
            p = p if p.is_absolute() else pasta / p
            if p.is_file() and not (set(_rel(pasta, p).split("/")[:-1]) & IGNORAR):
                lista.append(p)
    else:
        lista = list(_varrer(pasta))
    achados, vistos = [], 0
    for p in lista:
        rel = _rel(pasta, p)
        nome = p.name
        if nome.lower() in LOCKS or nome.lower().endswith((".min.js", ".map")):
            continue
        ignorado = _ignorado(rel, regras)
        if _eh_env(nome):
            if ignorado:
                continue           # .env no .gitignore: é o lugar certo do segredo
            txt = _texto(p)
            if txt is None:
                continue
            vistos += 1
            real = _env_real(txt)
            if real:
                achados.append({"arquivo": rel, "linha": real[0], "tipo": _t(".env fora do .gitignore", ".env not in .gitignore", en),
                                "valor": _mascarar(real[1])})
            continue
        if ignorado or nome.lower().startswith(".env"):
            continue               # arquivo fora do git, ou .env.example
        txt = _texto(p)
        if txt is None:
            continue
        vistos += 1
        teste = _eh_teste(rel)
        linhas = txt.splitlines()
        for i, linha in enumerate(linhas, 1):
            if len(linha) > 4000:
                continue
            r = _segredos_linha(linhas, i, linha, teste)
            if r:
                achados.append({"arquivo": rel, "linha": i, "tipo": _t(r[0], r[1], en), "valor": _mascarar(r[2])})
    if not vistos:
        sit, motivo = "pulado", _t("nada para varrer (pasta sem arquivos de texto)", "nothing to scan (no text files)", en)
    elif achados:
        sit, motivo = "falhou", _t(f"{len(achados)} segredo(s) gravado(s) no projeto", f"{len(achados)} secret(s) stored in the project", en)
    else:
        sit, motivo = "passou", _t(f"nenhum segredo achado em {vistos} arquivo(s)", f"no secret found in {vistos} file(s)", en)
    linhas_md = [_t("# Segredos no código (BSPA 5.8.0, item 6)", "# Secrets in the code (BSPA 5.8.0, item 6)", en), "",
                 _t(f"Situação: **{sit}**. {motivo}.", f"Status: **{sit}**. {motivo}.", en),
                 _t("Os valores aparecem mascarados (só o começo).", "Values are masked (only the start is shown).", en), ""]
    if achados:
        linhas_md += [_t("| Arquivo | Linha | Tipo | Valor (mascarado) |", "| File | Line | Type | Value (masked) |", en),
                      "|---|---|---|---|"]
        linhas_md += [f"| {a['arquivo']} | {a['linha']} | {a['tipo']} | `{a['valor']}` |" for a in achados]
        linhas_md += ["", _t("O que fazer: tirar o valor do código, ler de variável de ambiente, pôr o .env no .gitignore; "
                             "se o segredo já foi para o GitHub, trocar a chave na origem.",
                             "What to do: remove the value from the code, read it from an environment variable, add .env to "
                             ".gitignore; if the secret already reached GitHub, rotate the key at the source.", en)]
    rel_md = _gravar(pasta, "segredos.md", "\n".join(linhas_md) + "\n")
    return _res(sit, motivo, achados, rel_md, arquivos_vistos=vistos)


# ---------------------------------------------------------------- 6b. checklist OWASP

OWASP = (
    ("A01", "Quebra de controle de acesso", "Broken Access Control",
     "Cada rota que lê ou muda dado confere se a pessoa logada pode mexer NAQUELE registro (dono/perfil), e o CSRF está ligado?",
     "Does every route that reads or changes data check that the logged-in person may touch THAT record (owner/role), and is CSRF on?"),
    ("A02", "Falhas de criptografia", "Cryptographic Failures",
     "Senha guardada com hash forte (bcrypt/argon2/scrypt/pbkdf2), TLS conferido e dado sensível nunca em texto puro?",
     "Are passwords stored with a strong hash (bcrypt/argon2/scrypt/pbkdf2), TLS verified and sensitive data never in plain text?"),
    ("A03", "Injeção", "Injection",
     "Todo SQL, comando do sistema e HTML usa parâmetro/escape, sem montar texto com entrada da pessoa?",
     "Does all SQL, shell command and HTML use parameters/escaping, never building text from user input?"),
    ("A04", "Design inseguro", "Insecure Design",
     "O fluxo tem limite de uso, regra de negócio validada no servidor e caso de abuso pensado (ex.: cupom, saque, cadastro em massa)?",
     "Does the flow have usage limits, business rules validated on the server and abuse cases considered (coupon, withdrawal, mass sign-up)?"),
    ("A05", "Configuração insegura", "Security Misconfiguration",
     "Em produção: debug desligado, CORS restrito, cookies com HttpOnly/Secure/SameSite e mensagens de erro sem detalhe interno?",
     "In production: debug off, CORS restricted, cookies with HttpOnly/Secure/SameSite and error messages without internals?"),
    ("A06", "Componentes vulneráveis e desatualizados", "Vulnerable and Outdated Components",
     "O relatório de dependências (item 7) foi lido e as vulnerabilidades graves foram corrigidas ou justificadas?",
     "Was the dependencies report (item 7) read and were serious vulnerabilities fixed or justified?"),
    ("A07", "Falhas de identificação e autenticação", "Identification and Authentication Failures",
     "O login limita tentativas, a sessão expira e é trocada no login, e a senha nunca é comparada em texto puro?",
     "Does login limit attempts, does the session expire and rotate on login, and is the password never compared in plain text?"),
    ("A08", "Falhas de integridade de software e dados", "Software and Data Integrity Failures",
     "Nada de fora é desserializado sem checagem (pickle, yaml.load, eval) e o que vem de CDN/atualização é conferido?",
     "Is nothing from outside deserialized unchecked (pickle, yaml.load, eval), and are CDN/update sources verified?"),
    ("A09", "Falhas de registro e monitoramento", "Security Logging and Monitoring Failures",
     "Login, erro e ação sensível ficam registrados, sem senha/token no log, e alguém vê o alerta?",
     "Are logins, errors and sensitive actions logged, with no password/token in the log, and does someone see the alert?"),
    ("A10", "Falsificação de requisição do lado do servidor (SSRF)", "Server-Side Request Forgery (SSRF)",
     "Quando o servidor busca uma URL que veio da pessoa, há lista de destinos permitidos e bloqueio de endereço interno?",
     "When the server fetches a URL given by the user, is there an allow-list and a block on internal addresses?"),
)
_EXT_PY = {".py"}
_EXT_JS = {".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".vue", ".svelte"}
_EXT_WEB = _EXT_JS | {".html", ".htm"}
_EXT_CODIGO = _EXT_PY | _EXT_WEB | {".php", ".rb", ".java", ".go", ".cs", ".kt"}
_STR = re.compile(r"\"(?:\\.|[^\"\\])*\"|'(?:\\.|[^'\\])*'|`(?:\\.|[^`\\])*`")
_SQL = re.compile(r"(?i)\b(?:select\b[^;]*?\bfrom|insert\s+into|update\s+[\w.\"`\[\]]+\s+set|delete\s+from)\b")
_EVAL = re.compile(r"(?<![\w.$])(?:eval|exec)\s*\(\s*(?![\"'`)\s])")
_COMPARA = re.compile(r"(?i)\b[\w.]*(?:senha|password|passwd|pwd)\w*[\"'\]]*(?:\[[^\]]*\])?\s*(?:===?|!==?)\s*"
                      r"(?!None\b|null\b|undefined\b|nil\b|0\b|\"\"|''|\s*$)\S")
_COMPARA_NAO = re.compile(r"(?i)confirm|repet|again|hash|bcrypt|argon|check_?password|verify|compare|digest|len\(|\.length|field")
_LOGIN = re.compile(r"(?i)(?:route|get|post|path|re_path|api_view)\s*\(\s*[\"'][^\"']*(?:login|signin|sign-in|entrar|logon|auth/token)[^\"']*[\"']")
_LIMITE_TENT = re.compile(r"(?i)limiter|rate[_-]?limit|ratelimit|slowapi|throttl|express-rate-limit|max_attempts|tentativas|lockout|brute")
_HASH = re.compile(r"(?i)bcrypt|argon2|scrypt|pbkdf2|generate_password_hash|check_password_hash|make_password|check_password|"
                   r"passlib|password_hash|password_verify|hashpw|django\.contrib\.auth")
_AUTH_LIB = re.compile(r"(?i)flask[_-]login|passport|jsonwebtoken|express-session|OAuth2PasswordBearer|next-auth|\bjwt\b|login_user")
_CORS_TUDO = re.compile(r"(?i)(?:access-control-allow-origin[\"']?\s*[,:=]\s*[\"']\*|origins?\s*[=:]\s*[\"']\*[\"']|"
                        r"CORS_ALLOW_ALL_ORIGINS\s*=\s*True|CORS_ORIGIN_ALLOW_ALL\s*=\s*True)")
_CORS_CRED = re.compile(r"(?i)supports_credentials\s*=\s*True|credentials\s*:\s*true|allow_credentials\s*=\s*True|"
                        r"access-control-allow-credentials[\"']?\s*[,:=]\s*[\"']?true|CORS_ALLOW_CREDENTIALS\s*=\s*True")
_SESSAO = re.compile(r"(?i)session|sess\b|auth|login|token")


def _interpola(linha):
    return bool((re.search(r"\b[fF][\"']", linha) and "{" in linha) or "${" in linha
                or re.search(r"[\"'`]\s*\+\s*[\w(]", linha) or re.search(r"[\w)\]]\s*\+\s*[\"'`]", linha)
                or re.search(r"[\"']\s*%\s*[\w(]", linha) or ".format(" in linha)


def _indicios_linha(ext, crua, cod, arquivo_txt):
    """5.8.0: indícios OWASP de uma linha: lista de (item, gravidade, texto_pt, texto_en)."""
    r = []
    low = crua.lower()
    if _SQL.search(crua) and _interpola(crua):
        r.append(("A03", "alta", "SQL montado com variável (concatenação/f-string)", "SQL built with a variable (concatenation/f-string)"))
    if ext in _EXT_PY | _EXT_JS:
        if _EVAL.search(cod) or (ext in _EXT_JS and re.search(r"\bnew\s+Function\s*\(", cod)):
            r.append(("A03", "alta", "eval/exec com valor variável", "eval/exec with a variable value"))
    if ext in _EXT_PY:
        if re.search(r"\b(?:pickle|cPickle|dill|marshal)\.loads\s*\(", cod) or re.search(r"\byaml\.unsafe_load\s*\(", cod):
            r.append(("A08", "alta", "desserialização insegura (pickle.loads/yaml.unsafe_load)", "unsafe deserialization (pickle.loads/yaml.unsafe_load)"))
        elif re.search(r"\b(?:pickle|cPickle|dill)\.load\s*\(", cod):
            r.append(("A08", "média", "pickle.load de arquivo (só é seguro se o arquivo for de confiança)", "pickle.load from a file (safe only if trusted)"))
        if re.search(r"\byaml\.load\s*\(", cod) and not re.search(r"Loader\s*=\s*(?:yaml\.)?(?:C?SafeLoader|BaseLoader)", crua):
            r.append(("A08", "alta", "yaml.load sem SafeLoader", "yaml.load without SafeLoader"))
        if re.search(r"\bshell\s*=\s*True\b", cod):
            literal = re.search(r"\(\s*[rbuRBU]?[\"'][^\"'{}%]*[\"']\s*,\s*(?:[\w=]+\s*,\s*)*shell\s*=\s*True", crua)
            if not literal or _interpola(crua):
                r.append(("A03", "alta", "subprocess com shell=True e comando variável", "subprocess with shell=True and a variable command"))
        if re.search(r"\bos\.(?:system|popen)\s*\(", cod) and not re.search(r"\bos\.(?:system|popen)\s*\(\s*[rbu]?[\"'][^\"'{}%]*[\"']\s*\)", crua):
            r.append(("A03", "alta", "os.system/os.popen com comando variável", "os.system/os.popen with a variable command"))
        if re.search(r"\bverify\s*=\s*False\b", cod) or re.search(r"_create_unverified_context|CERT_NONE", cod):
            r.append(("A02", "média", "certificado TLS não conferido (verify=False)", "TLS certificate not verified (verify=False)"))
        if re.search(r"\b(?:debug|DEBUG)\s*=\s*True\b", cod):
            r.append(("A05", "média", "debug ligado (debug=True/DEBUG = True)", "debug on (debug=True/DEBUG = True)"))
    if ext in _EXT_JS:
        if "child_process" in arquivo_txt and re.search(r"\b(?:exec|execSync)\s*\(\s*(?:`[^`]*\$\{|[A-Za-z_$][\w.$]*\s*[,)+]|[\"'][^\"']*[\"']\s*\+)", crua):
            r.append(("A03", "alta", "child_process.exec com comando variável", "child_process.exec with a variable command"))
        if re.search(r"rejectUnauthorized\s*:\s*false", crua) or re.search(r"NODE_TLS_REJECT_UNAUTHORIZED[\"']?\s*\]?\s*=\s*[\"']?0", crua):
            r.append(("A02", "média", "certificado TLS não conferido (rejectUnauthorized: false)", "TLS certificate not verified (rejectUnauthorized: false)"))
    if ext in _EXT_WEB:
        if (re.search(r"\.(?:innerHTML|outerHTML)\s*\+?=(?!\s*[\"'][^\"'+]*[\"']\s*;?\s*$)(?!\s*`[^`$]*`\s*;?\s*$)", crua)
                or "dangerouslySetInnerHTML" in crua
                or re.search(r"\bdocument\.write(?:ln)?\s*\((?!\s*[\"'][^\"'+]*[\"']\s*\))", crua)
                or re.search(r"\binsertAdjacentHTML\s*\(\s*[^,]+,(?!\s*[\"'][^\"'+]*[\"']\s*\))", crua)):
            r.append(("A03", "média", "HTML inserido com variável (innerHTML/document.write/dangerouslySetInnerHTML)",
                      "HTML inserted from a variable (innerHTML/document.write/dangerouslySetInnerHTML)"))
    if re.search(r"(?i)\b(?:md5|sha1)\b", cod) and re.search(r"(?i)senha|passw|pwd", crua):
        r.append(("A02", "alta", "md5/sha1 usado para senha", "md5/sha1 used for a password"))
    if _SESSAO.search(arquivo_txt):
        if re.search(r"\bset_cookie\s*\(|\bres\.cookie\s*\(|\bresponse\.cookie\s*\(|\bsetcookie\s*\(", cod) and not ("httponly" in low and "secure" in low):
            r.append(("A05", "média", "cookie sem HttpOnly/Secure (no mesmo comando)", "cookie without HttpOnly/Secure (in the same call)"))
        if re.search(r"SESSION_COOKIE_(?:SECURE|HTTPONLY)\s*=\s*False|(?i:httponly)\s*[=:]\s*(?:false|False)", crua):
            r.append(("A05", "média", "cookie de sessão com HttpOnly/Secure desligado", "session cookie with HttpOnly/Secure off"))
    if _COMPARA.search(crua) and not _COMPARA_NAO.search(crua.replace("password", "").replace("senha", "")):
        r.append(("A07", "alta", "senha comparada em texto puro", "password compared in plain text"))
    if re.search(r"\bcsrf_exempt\b|WTF_CSRF_ENABLED\s*=\s*False|\bcsrf\s*=\s*False", cod):
        r.append(("A01", "média", "proteção CSRF desligada", "CSRF protection turned off"))
    if (re.search(r"(?i)\b(?:requests\.(?:get|post|put|delete|head)|urlopen|httpx\.(?:get|post)|fetch|axios\.(?:get|post))\s*\(", crua)
            and re.search(r"request\.(?:args|form|values|json|GET|POST|query_params)|req\.(?:query|body|params)", crua)):
        r.append(("A10", "média", "o servidor busca URL que vem da requisição", "the server fetches a URL taken from the request"))
    if (re.search(r"(?i)\b(?:log(?:ger|ging)?\.(?:debug|info|warning|warn|error|critical|exception)|print|console\.(?:log|info|debug))\s*\(", cod)
            and (re.search(r"(?i)\b(?:senha|password|passwd)\b", cod)
                 or re.search(r"(?i)\{[^}]*\b(?:senha|password|passwd)\b[^}]*\}", crua))):
        r.append(("A09", "média", "senha indo para o log/print", "password going to the log/print"))
    return r


@_seguro
def owasp(pasta, en=False):
    """5.8.0 (item 6): indícios OWASP Top 10 (2021) por script + checklist para a revisão do Opus. Alta = 'falhou'."""
    pasta = Path(pasta)
    if not pasta.is_dir():
        return _res("pulado", _t("a pasta do projeto não existe", "the project folder does not exist", en))
    achados, vistos = [], 0
    corpus_login, tem_limite, tem_hash, tem_auth, tem_senha = [], False, False, False, False
    for p in _varrer(pasta):
        nome = p.name.lower()
        ext = p.suffix.lower()
        rel = _rel(pasta, p)
        if nome in ("package.json", "pyproject.toml") or nome.startswith("requirements"):
            txt = _texto(p) or ""
            tem_limite = tem_limite or bool(_LIMITE_TENT.search(txt))
            tem_hash = tem_hash or bool(_HASH.search(txt))
            tem_auth = tem_auth or bool(_AUTH_LIB.search(txt))
            continue
        if ext not in _EXT_CODIGO or nome.endswith(".min.js") or _eh_teste(rel):
            continue
        txt = _texto(p)
        if txt is None:
            continue
        vistos += 1
        tem_limite = tem_limite or bool(_LIMITE_TENT.search(txt))
        tem_hash = tem_hash or bool(_HASH.search(txt))
        tem_auth = tem_auth or bool(_AUTH_LIB.search(txt))
        linhas = txt.splitlines()
        cred = bool(_CORS_CRED.search(txt))
        for i, crua in enumerate(linhas, 1):
            if len(crua) > 2000:
                continue
            s = crua.strip()
            if not s or s.startswith(("#", "//", "/*", "*", "<!--")):
                continue
            cod = _STR.sub('""', crua)
            if re.search(r"(?i)\b(?:senha|password|passwd)\b", crua):
                tem_senha = True
            if _LOGIN.search(crua):
                corpus_login.append((rel, i))
            for item, grav, tpt, ten in _indicios_linha(ext, crua, cod, txt):
                achados.append({"arquivo": rel, "linha": i, "item": item, "gravidade": grav, "indicio": _t(tpt, ten, en)})
            if cred and _CORS_TUDO.search(crua):
                achados.append({"arquivo": rel, "linha": i, "item": "A05", "gravidade": "média",
                                "indicio": _t("CORS '*' junto com credenciais", "CORS '*' together with credentials", en)})
    if corpus_login and not tem_limite:
        rel, i = corpus_login[0]
        achados.append({"arquivo": rel, "linha": i, "item": "A07", "gravidade": "baixa",
                        "indicio": _t("rota de login sem limite de tentativas à vista (indício fraco)",
                                      "login route with no visible attempt limit (weak hint)", en)})
    if (corpus_login or tem_auth) and tem_senha and not tem_hash:
        rel, i = corpus_login[0] if corpus_login else ("", 0)
        achados.append({"arquivo": rel, "linha": i, "item": "A02", "gravidade": "média",
                        "indicio": _t("há login/autenticação, mas nenhum hash de senha (bcrypt/argon2/scrypt/pbkdf2) no projeto",
                                      "there is login/authentication but no password hash (bcrypt/argon2/scrypt/pbkdf2) in the project", en)})
    graves = [a for a in achados if a["gravidade"] == "alta"]
    if not vistos:
        sit, motivo = "pulado", _t("sem código para checar", "no code to check", en)
    elif graves:
        sit, motivo = "falhou", _t(f"{len(graves)} indício(s) de gravidade alta (de {len(achados)})",
                                   f"{len(graves)} high-severity hint(s) (of {len(achados)})", en)
    elif achados:
        sit, motivo = "aviso", _t(f"{len(achados)} indício(s) de gravidade média/baixa", f"{len(achados)} medium/low hint(s)", en)
    else:
        sit, motivo = "passou", _t(f"nada achado pelo script em {vistos} arquivo(s) de código",
                                   f"nothing found by the script in {vistos} code file(s)", en)
    itens = {}
    md = [_t("# Checklist OWASP Top 10 (2021) — BSPA 5.8.0, item 6", "# OWASP Top 10 (2021) checklist — BSPA 5.8.0, item 6", en), "",
          _t(f"Situação do script: **{sit}**. {motivo}.", f"Script status: **{sit}**. {motivo}.", en),
          _t("Os achados abaixo são indícios por script, não prova. A revisão final do Opus lê este checklist e responde a "
             "pergunta de cada item; o script não substitui a revisão.",
             "The findings below are script hints, not proof. The final Opus review reads this checklist and answers each "
             "item's question; the script does not replace the review.", en), ""]
    for cod_item, npt, nen, ppt, pen in OWASP:
        meus = [a for a in achados if a["item"] == cod_item]
        itens[cod_item] = meus
        md.append(f"## {cod_item} — {_t(npt, nen, en)}")
        if meus:
            md.append(_t("- O script achou:", "- The script found:", en))
            md += [f"  - {a['arquivo']}:{a['linha']} ({_t(a['gravidade'], {'alta': 'high', 'média': 'medium', 'baixa': 'low'}[a['gravidade']], en)}) — {a['indicio']}"
                   for a in meus[:40]]
            if len(meus) > 40:
                md.append(_t(f"  - (+{len(meus) - 40} outros)", f"  - (+{len(meus) - 40} more)", en))
        elif cod_item == "A06":
            md.append(_t("- Nada achado pelo script aqui (as versões vulneráveis ficam no relatório de dependências, item 7).",
                         "- Nothing found by the script here (vulnerable versions are in the dependencies report, item 7).", en))
        else:
            md.append(_t("- Nada achado pelo script.", "- Nothing found by the script.", en))
        md.append(_t(f"- Pergunta para a revisão do Opus: {ppt}", f"- Question for the Opus review: {pen}", en))
        md.append("")
    rel_md = _gravar(pasta, "owasp.md", "\n".join(md))
    return _res(sit, motivo, achados, rel_md, itens=itens, arquivos_vistos=vistos)


@_seguro
def seguranca(pasta, en=False):
    """5.8.0 (item 6): segredos + OWASP num relatório só, com os plugins de segurança sugeridos."""
    pasta = Path(pasta)
    r1 = segredos(pasta, en=en)
    r2 = owasp(pasta, en=en)
    sit = max((r1["situacao"], r2["situacao"]), key=lambda s: ORDEM.get(s, 0))
    motivo = _t(f"segredos: {r1['motivo']}; OWASP: {r2['motivo']}", f"secrets: {r1['motivo']}; OWASP: {r2['motivo']}", en)
    frase = _t("a Claude instala no escopo do projeto se ainda não tiver", "Claude installs them in the project scope if not there yet", en)
    achados = [dict(a, passo="segredos") for a in r1.get("achados", [])] + [dict(a, passo="owasp") for a in r2.get("achados", [])]
    relatorio = ""
    if pasta.is_dir():
        md = [_t("# Segurança (BSPA 5.8.0, item 6)", "# Security (BSPA 5.8.0, item 6)", en), "",
              _t(f"Situação: **{sit}**.", f"Status: **{sit}**.", en), "",
              _t(f"- Segredos: **{r1['situacao']}** — {r1['motivo']} ({r1.get('relatorio') or '-'})",
                 f"- Secrets: **{r1['situacao']}** — {r1['motivo']} ({r1.get('relatorio') or '-'})", en),
              _t(f"- OWASP: **{r2['situacao']}** — {r2['motivo']} ({r2.get('relatorio') or '-'})",
                 f"- OWASP: **{r2['situacao']}** — {r2['motivo']} ({r2.get('relatorio') or '-'})", en), "",
              _t("Plugins sugeridos: " + ", ".join(PLUGINS_SEGURANCA) + f" ({frase}).",
                 "Suggested plugins: " + ", ".join(PLUGINS_SEGURANCA) + f" ({frase}).", en), ""]
        relatorio = _gravar(pasta, "seguranca.md", "\n".join(md))
    return _res(sit, motivo, achados, relatorio, segredos=r1, owasp=r2,
                plugins_sugeridos=list(PLUGINS_SEGURANCA), plugins_frase=frase)


# ---------------------------------------------------------------- 7. dependências

_POPULARES = {
    "npm": {"react", "react-dom", "lodash", "express", "axios", "moment", "request", "chalk", "commander", "webpack",
            "typescript", "jquery", "next", "eslint", "prettier", "dotenv", "debug", "uuid", "yargs", "body-parser",
            "cors", "mongoose", "socket.io", "jest", "vite", "redux", "nodemon", "bcrypt", "jsonwebtoken", "underscore",
            "async", "colors", "minimist", "cross-env", "electron", "puppeteer", "sequelize", "mocha"},
    "pypi": {"requests", "numpy", "pandas", "django", "flask", "urllib3", "setuptools", "boto3", "pyyaml", "pillow",
             "scipy", "matplotlib", "cryptography", "jinja2", "sqlalchemy", "pytest", "fastapi", "beautifulsoup4",
             "selenium", "tensorflow", "torch", "colorama", "python-dateutil", "certifi", "click", "uvicorn",
             "pydantic", "openai", "anthropic", "httpx", "aiohttp", "psycopg2", "pymongo", "redis", "celery"},
}
_LEGITIMOS = {"preact", "uid", "nexe", "vuex", "axioms", "chai", "next-auth", "requests-oauthlib", "pyyml", "flasgger",
              "redis-py", "react-is", "pytest-cov", "torchx", "numpy-quaternion", "jest-cli", "cors-anywhere"}


def _distancia1(a, b):
    """5.8.0: a e b diferem por exatamente uma edição (troca, inclusão, remoção ou inversão de vizinhos)."""
    if a == b or abs(len(a) - len(b)) > 1:
        return False
    if len(a) == len(b):
        dif = [i for i in range(len(a)) if a[i] != b[i]]
        return len(dif) == 1 or (len(dif) == 2 and dif[1] == dif[0] + 1 and a[dif[0]] == b[dif[1]] and a[dif[1]] == b[dif[0]])
    if len(a) > len(b):
        a, b = b, a
    i = 0
    while i < len(a) and a[i] == b[i]:
        i += 1
    return a[i:] == b[i + 1:]


def _typo(eco, nome):
    n = nome.lower().replace("_", "-") if eco == "pypi" else nome.lower()
    if n in _POPULARES[eco] or n in _LEGITIMOS:
        return None
    for pop in _POPULARES[eco]:
        if len(pop) >= 4 and _distancia1(n, pop):
            return pop
    return None


def _ler_requirements(txt):
    """5.8.0: [(nome, versão_texto, fixado, direto, linha)] de um requirements.txt."""
    out = []
    for i, bruta in enumerate(txt.splitlines(), 1):
        s = bruta.split(" #", 1)[0].strip()
        if not s or s.startswith("#"):
            continue
        direto = bool(re.search(r"git\+|://", s))
        if s.startswith("-"):
            if direto:
                nome = re.search(r"#egg=([\w.-]+)", s)
                out.append(((nome.group(1) if nome else s.split()[-1][-40:]), s, False, True, i))
            continue
        m = re.match(r"([A-Za-z0-9][A-Za-z0-9._-]*)\s*(\[[^\]]*\])?\s*(.*)$", s)
        if not m:
            continue
        spec = m.group(3).split(";", 1)[0].strip()
        fixado = bool(re.match(r"===?\s*[\w.+!-]+$", spec)) and "*" not in spec
        out.append((m.group(1), spec, fixado, direto or spec.startswith("@"), i))
    return out


def _ler_pyproject(txt):
    """5.8.0: [(nome, versão_texto, fixado, direto, linha)] do pyproject.toml (PEP 621 e Poetry)."""
    reqs = []
    try:
        import tomllib  # Python 3.11+
        dados = tomllib.loads(txt)
        proj = dados.get("project") or {}
        reqs += [str(x) for x in proj.get("dependencies") or []]
        for grupo in (proj.get("optional-dependencies") or {}).values():
            reqs += [str(x) for x in grupo or []]
        poetry = ((dados.get("tool") or {}).get("poetry") or {}).get("dependencies") or {}
        for nome, v in poetry.items():
            if nome.lower() == "python":
                continue
            if isinstance(v, dict):
                v = v.get("version") or ("git+" + str(v["git"]) if v.get("git") else ("@" + str(v["url"]) if v.get("url") else ""))
            vs = str(v)
            reqs.append(nome + ("==" + vs if re.match(r"^\d", vs) else ("" if vs == "*" else " " + vs)))
    except ImportError:
        m = re.search(r"(?ms)^dependencies\s*=\s*\[(.*?)\]", txt)
        if m:
            reqs = re.findall(r"[\"']([^\"']+)[\"']", m.group(1))
    except Exception:  # noqa: BLE001
        return None
    linhas = txt.splitlines()
    out = []
    for r in reqs:
        nome = re.match(r"\s*([A-Za-z0-9][A-Za-z0-9._-]*)", r)
        if not nome:
            continue
        lin = next((i for i, l in enumerate(linhas, 1) if nome.group(1) in l), 0)
        for item in _ler_requirements(r):
            out.append(item[:4] + (lin,))
    return out


def _npm_direto(v):
    v = str(v).strip()
    return bool(re.match(r"(?i)(git\+|git:|github:|gitlab:|bitbucket:|https?:)", v) or re.fullmatch(r"[\w.-]+/[\w.-]+(#.+)?", v))


def _npm_solto(v):
    v = str(v).strip()
    return v in ("", "*", "latest", "x") or v[:1] in "^~><" or ".x" in v or "||" in v or " - " in v


def _sev(s):
    s = str(s or "").lower()
    return {"critical": "critical", "high": "high", "moderate": "moderate", "medium": "moderate",
            "low": "low", "info": "low"}.get(s, "high")


def _ler_json(saida):
    """5.8.0: primeiro JSON da saída (ignora texto antes dele)."""
    i = min([k for k in (saida.find("{"), saida.find("[")) if k >= 0], default=-1)
    if i < 0:
        raise ValueError("sem JSON")
    return json.JSONDecoder().raw_decode(saida[i:])[0]


def _ler_npm_audit(dados, arquivo):
    """5.8.0: normaliza a saída de 'npm audit --json' (v7+ e o formato antigo v6)."""
    if isinstance(dados, dict) and dados.get("error"):
        raise LookupError(str((dados["error"] or {}).get("summary") or dados["error"])[:160])
    out = []
    vulns = dados.get("vulnerabilities") if isinstance(dados, dict) else None
    if isinstance(vulns, dict):
        for nome, v in vulns.items():
            if not isinstance(v, dict):
                continue
            fix = v.get("fixAvailable")
            if isinstance(fix, dict):
                corr = (fix.get("version") if fix.get("name") in (None, nome) else f"{fix.get('name')}@{fix.get('version')}")
            else:
                corr = "npm audit fix" if fix is True else None
            via = [x for x in v.get("via") or [] if isinstance(x, dict)]
            out.append({"pacote": v.get("name") or nome, "versao": v.get("range") or "", "gravidade": _sev(v.get("severity")),
                        "corrigida": corr, "titulo": (via[0].get("title") if via else "") or "",
                        "id": (via[0].get("url") or via[0].get("source") if via else "") or "", "fonte": "npm audit",
                        "arquivo": arquivo})
    elif isinstance(dados, dict) and isinstance(dados.get("advisories"), dict):
        for a in dados["advisories"].values():
            out.append({"pacote": a.get("module_name", "?"), "versao": a.get("vulnerable_versions", ""),
                        "gravidade": _sev(a.get("severity")), "corrigida": a.get("patched_versions"),
                        "titulo": a.get("title", ""), "id": str(a.get("id", "")), "fonte": "npm audit", "arquivo": arquivo})
    elif not isinstance(dados, dict) or "metadata" not in dados:
        raise ValueError("formato desconhecido")
    return out


def _ler_pip_audit(dados, arquivo):
    """5.8.0: normaliza a saída de 'pip-audit -f json' (lista antiga ou {'dependencies': [...]})."""
    deps = dados.get("dependencies") if isinstance(dados, dict) else dados
    if not isinstance(deps, list):
        raise ValueError("formato desconhecido")
    out = []
    for d in deps:
        for v in (d or {}).get("vulns") or []:
            sev = v.get("severity")
            out.append({"pacote": d.get("name", "?"), "versao": d.get("version", ""), "gravidade": _sev(sev),
                        "corrigida": ", ".join(v.get("fix_versions") or []) or None, "titulo": (v.get("description") or "")[:120],
                        "id": v.get("id", ""), "fonte": "pip-audit", "arquivo": arquivo,
                        **({} if sev else {"nota": "pip-audit não informa gravidade; tratada como high"})})
    return out


def _ler_generico(dados, arquivo, fonte):
    """5.8.0: cargo audit, composer audit, bundler-audit e govulncheck (gravidade ausente = high, conservador)."""
    out = []
    if fonte == "govulncheck":
        vistos = set()
        for obj in dados:
            f = obj.get("finding") if isinstance(obj, dict) else None
            if f and f.get("osv") not in vistos:
                vistos.add(f.get("osv"))
                mod = ((f.get("trace") or [{}])[0] or {}).get("module", "?")
                out.append({"pacote": mod, "versao": "", "gravidade": "high", "corrigida": f.get("fixed_version"),
                            "titulo": "", "id": f.get("osv", ""), "fonte": fonte, "arquivo": arquivo})
    elif fonte == "cargo audit":
        for v in ((dados.get("vulnerabilities") or {}).get("list") or []):
            adv, pk = v.get("advisory") or {}, v.get("package") or {}
            out.append({"pacote": pk.get("name", "?"), "versao": pk.get("version", ""), "gravidade": _sev(adv.get("severity")),
                        "corrigida": ", ".join((v.get("versions") or {}).get("patched") or []) or None,
                        "titulo": adv.get("title", ""), "id": adv.get("id", ""), "fonte": fonte, "arquivo": arquivo})
    elif fonte == "composer audit":
        for pacote, lista in (dados.get("advisories") or {}).items():
            for a in (lista.values() if isinstance(lista, dict) else lista) or []:
                out.append({"pacote": pacote, "versao": a.get("affectedVersions", ""), "gravidade": _sev(a.get("severity")),
                            "corrigida": None, "titulo": a.get("title", ""), "id": a.get("cve") or a.get("advisoryId", ""),
                            "fonte": fonte, "arquivo": arquivo})
    elif fonte == "bundler-audit":
        for r in dados.get("results") or []:
            g, a = r.get("gem") or {}, r.get("advisory") or {}
            out.append({"pacote": g.get("name", "?"), "versao": g.get("version", ""), "gravidade": _sev(a.get("criticality")),
                        "corrigida": ", ".join(a.get("patched_versions") or []) or None, "titulo": a.get("title", ""),
                        "id": a.get("cve") or a.get("id", ""), "fonte": fonte, "arquivo": arquivo})
    return out


def _achar_ferramenta(nome, ferramentas, pasta):
    """5.8.0: comando-base da ferramenta (injetado pelo teste, no PATH ou em node_modules/.bin), ou None."""
    if ferramentas and nome in ferramentas:
        v = ferramentas[nome]
        return [str(x) for x in v] if isinstance(v, (list, tuple)) else [str(v)]
    exe = shutil.which(nome)
    if not exe:
        local = Path(pasta) / "node_modules" / ".bin"
        exe = shutil.which(nome, path=str(local)) if local.is_dir() else None
    if not exe and nome == "pip-audit":
        import importlib.util
        if importlib.util.find_spec("pip_audit"):
            return [sys.executable, "-m", "pip_audit"]
    return [exe] if exe else None


def _rodar_auditoria(nome_ferr, fonte, args, cwd, arquivo, ferramentas, timeout, pasta, leitor, en):
    """5.8.0: roda uma auditoria pela rede; devolve (execução, vulnerabilidades)."""
    exec_ = {"ferramenta": fonte, "arquivo": arquivo}
    if _sem_rede():
        return dict(exec_, situacao="pulado", motivo=_t("sem rede (BSPA_SEM_REDE=1)", "no network (BSPA_SEM_REDE=1)", en)), []
    base = _achar_ferramenta(nome_ferr, ferramentas, pasta)
    if not base:
        return dict(exec_, situacao="pulado", motivo=_t(f"{nome_ferr} não está instalado", f"{nome_ferr} is not installed", en)), []
    try:
        p = subprocess.run(base + args, cwd=str(cwd), capture_output=True, text=True, encoding="utf-8", errors="replace",
                           timeout=timeout, stdin=subprocess.DEVNULL, creationflags=SEM_JANELA)
    except subprocess.TimeoutExpired:
        return dict(exec_, situacao="pulado", motivo=_t(f"demorou mais de {timeout} s", f"took longer than {timeout} s", en)), []
    except OSError as e:
        return dict(exec_, situacao="pulado", motivo=_t(f"não consegui rodar ({type(e).__name__})", f"could not run ({type(e).__name__})", en)), []
    try:
        if fonte == "govulncheck":
            dec, txt, i, dados = json.JSONDecoder(), p.stdout, 0, []
            while True:
                j = txt.find("{", i)
                if j < 0:
                    break
                obj, i = dec.raw_decode(txt[j:])
                i += j
                dados.append(obj)
        else:
            dados = _ler_json(p.stdout)
        vulns = leitor(dados, arquivo)
    except LookupError as e:
        return dict(exec_, situacao="pulado", motivo=_t(f"a ferramenta não auditou: {e}", f"the tool did not audit: {e}", en)), []
    except (ValueError, AttributeError, TypeError):
        return dict(exec_, situacao="aviso", motivo=_t("rodou, mas a saída não foi entendida", "ran, but the output was not understood", en)), []
    return dict(exec_, situacao="passou", motivo=_t(f"{len(vulns)} vulnerabilidade(s)", f"{len(vulns)} vulnerability(ies)", en)), vulns


@_seguro
def dependencias(pasta, timeout=180, ferramentas=None, en=False):
    """5.8.0 (item 7): auditoria de dependências (npm audit, pip-audit e outras, se existirem) + checagens locais sem rede."""
    pasta = Path(pasta)
    if not pasta.is_dir():
        return _res("pulado", _t("a pasta do projeto não existe", "the project folder does not exist", en))
    execucoes, vulns, locais = [], [], []
    declarados = {}           # (eco, nome) -> [(arquivo, versão)]
    manifestos = 0

    def local(arquivo, linha, pacote, tipo_pt, tipo_en):
        locais.append({"arquivo": arquivo, "linha": linha, "pacote": pacote, "tipo": _t(tipo_pt, tipo_en, en), "gravidade": "aviso"})

    def anotar(eco, nome, arquivo, versao, linha, direto):
        chave = nome.lower().replace("_", "-") if eco == "pypi" else nome
        declarados.setdefault((eco, chave), []).append((arquivo, str(versao).replace(" ", ""), linha))
        if direto:
            local(arquivo, linha, nome, "dependência direta de git/http (sem registro, sem auditoria)",
                  "direct git/http dependency (no registry, no audit)")
        pop = _typo(eco, nome)
        if pop:
            local(arquivo, linha, nome, f"nome parecido com '{pop}' (possível typosquatting)",
                  f"name close to '{pop}' (possible typosquatting)")

    arquivos = list(_varrer(pasta))
    por_pasta = {}
    for p in arquivos:
        por_pasta.setdefault(p.parent, set()).add(p.name.lower())
    for p in arquivos:
        nome = p.name.lower()
        rel = _rel(pasta, p)
        irmaos = por_pasta.get(p.parent, set())
        if nome == "package.json":
            manifestos += 1
            txt = _texto(p)
            try:
                dados = json.loads(txt or "")
                assert isinstance(dados, dict)
            except Exception:  # noqa: BLE001
                local(rel, 0, "-", "package.json ilegível (JSON quebrado)", "unreadable package.json (broken JSON)")
                continue
            tem_lock = bool(irmaos & {"package-lock.json", "npm-shrinkwrap.json", "yarn.lock", "pnpm-lock.yaml", "bun.lockb", "bun.lock"})
            linhas = (txt or "").splitlines()
            total = 0
            for secao in ("dependencies", "devDependencies", "optionalDependencies"):
                for dep, ver in (dados.get(secao) or {}).items() if isinstance(dados.get(secao), dict) else []:
                    total += 1
                    lin = next((i for i, l in enumerate(linhas, 1) if f'"{dep}"' in l), 0)
                    anotar("npm", dep, f"{rel} ({secao})", ver, lin, _npm_direto(ver))
                    if not tem_lock and _npm_solto(ver) and not _npm_direto(ver):
                        local(rel, lin, dep, f"versão não fixada ('{ver}') e sem lockfile", f"unpinned version ('{ver}') and no lockfile")
            if total and not tem_lock:
                local(rel, 0, "-", "sem lockfile (package-lock.json/yarn.lock/pnpm-lock.yaml)", "no lockfile (package-lock.json/yarn.lock/pnpm-lock.yaml)")
            if not total:
                continue
            if not irmaos & {"package-lock.json", "npm-shrinkwrap.json"}:
                execucoes.append({"ferramenta": "npm audit", "arquivo": rel, "situacao": "pulado",
                                  "motivo": _t("sem package-lock.json (o kit nunca roda npm install)",
                                               "no package-lock.json (the kit never runs npm install)", en)})
                continue
            e, v = _rodar_auditoria("npm", "npm audit", ["audit", "--json"], p.parent, rel, ferramentas, timeout, pasta, _ler_npm_audit, en)
            execucoes.append(e)
            vulns += v
        elif (nome.startswith("requirements") and nome.endswith(".txt")) or (p.parent.name.lower() == "requirements" and nome.endswith(".txt")):
            manifestos += 1
            txt = _texto(p) or ""
            py_lock = bool(irmaos & {"poetry.lock", "pipfile.lock", "uv.lock", "pdm.lock"})
            itens = _ler_requirements(txt)
            for nome_dep, spec, fixado, direto, lin in itens:
                anotar("pypi", nome_dep, rel, spec, lin, direto)
                if not fixado and not direto and not py_lock:
                    local(rel, lin, nome_dep, "versão não fixada (use ==)", "unpinned version (use ==)")
            if itens:
                e, v = _rodar_auditoria("pip-audit", "pip-audit", ["-r", p.name, "-f", "json"], p.parent, rel, ferramentas,
                                        timeout, pasta, _ler_pip_audit, en)
                execucoes.append(e)
                vulns += v
        elif nome == "pyproject.toml":
            manifestos += 1
            itens = _ler_pyproject(_texto(p) or "")
            if itens is None:
                local(rel, 0, "-", "pyproject.toml ilegível", "unreadable pyproject.toml", )
                continue
            py_lock = bool(irmaos & {"poetry.lock", "pipfile.lock", "uv.lock", "pdm.lock"})
            for nome_dep, spec, fixado, direto, lin in itens:
                anotar("pypi", nome_dep, rel, spec, lin, direto)
                if not fixado and not direto and not py_lock:
                    local(rel, lin, nome_dep, "versão não fixada e sem lockfile", "unpinned version and no lockfile")
            if itens and not any(n.startswith("requirements") for n in irmaos):
                execucoes.append({"ferramenta": "pip-audit", "arquivo": rel, "situacao": "pulado",
                                  "motivo": _t("pip-audit aqui só audita requirements.txt", "pip-audit here only audits requirements.txt", en)})
        elif nome in ("cargo.toml", "go.mod", "composer.json", "gemfile"):
            manifestos += 1
            cfg = {"cargo.toml": ("cargo-audit", "cargo audit", ["audit", "--json"], "cargo.lock"),
                   "go.mod": ("govulncheck", "govulncheck", ["-json", "./..."], None),
                   "composer.json": ("composer", "composer audit", ["audit", "--format=json", "--no-interaction"], "composer.lock"),
                   "gemfile": ("bundle-audit", "bundler-audit", ["check", "--format", "json"], "gemfile.lock")}[nome]
            if cfg[3] and cfg[3] not in irmaos:
                local(rel, 0, "-", f"sem lockfile ({cfg[3]})", f"no lockfile ({cfg[3]})")
                execucoes.append({"ferramenta": cfg[1], "arquivo": rel, "situacao": "pulado",
                                  "motivo": _t(f"sem {cfg[3]}", f"no {cfg[3]}", en)})
                continue
            e, v = _rodar_auditoria(cfg[0], cfg[1], cfg[2], p.parent, rel, ferramentas, timeout, pasta,
                                    lambda d, a, f=cfg[1]: _ler_generico(d, a, f), en)
            execucoes.append(e)
            vulns += v
    for (eco, nome), usos in sorted(declarados.items()):
        versoes = {u[1] for u in usos if u[1]}
        if len(usos) > 1 and len(versoes) > 1:
            onde = "; ".join(f"{u[0]}={u[1] or '?'}" for u in usos)
            local(usos[0][0].split(" (")[0], usos[0][2], nome, f"declarado com versões diferentes ({onde})",
                  f"declared with different versions ({onde})")
    if not manifestos:
        return _res("pulado", _t("o projeto não tem arquivo de dependências", "the project has no dependency file", en),
                    execucoes=[], vulnerabilidades=[], locais=[])
    graves = [v for v in vulns if v["gravidade"] in ("critical", "high")]
    rede_pulada = [e for e in execucoes if e["situacao"] == "pulado"]
    if graves:
        sit = "falhou"
        motivo = _t(f"{len(graves)} vulnerabilidade(s) critical/high", f"{len(graves)} critical/high vulnerability(ies)", en)
    elif vulns or locais or any(e["situacao"] == "aviso" for e in execucoes):
        sit = "aviso"
        motivo = _t(f"{len(vulns)} vulnerabilidade(s) moderate/low e {len(locais)} aviso(s) local(is)",
                    f"{len(vulns)} moderate/low vulnerability(ies) and {len(locais)} local warning(s)", en)
    else:
        sit = "passou"
        motivo = _t("nenhuma vulnerabilidade conhecida e checagem local limpa", "no known vulnerability and clean local check", en)
    if rede_pulada and sit != "falhou":
        motivo += _t(f" ({len(rede_pulada)} auditoria(s) pulada(s))", f" ({len(rede_pulada)} audit(s) skipped)", en)
    achados = [dict(v, tipo="vulnerabilidade") for v in vulns] + locais
    md = [_t("# Dependências (BSPA 5.8.0, item 7)", "# Dependencies (BSPA 5.8.0, item 7)", en), "",
          _t(f"Situação: **{sit}**. {motivo}.", f"Status: **{sit}**. {motivo}.", en), "",
          _t("## Auditorias", "## Audits", en), "", _t("| Ferramenta | Arquivo | Situação | Motivo |", "| Tool | File | Status | Reason |", en),
          "|---|---|---|---|"]
    md += [f"| {e['ferramenta']} | {e['arquivo']} | {e['situacao']} | {e['motivo']} |" for e in execucoes] or ["| - | - | - | - |"]
    md += ["", _t("## Vulnerabilidades", "## Vulnerabilities", en), ""]
    if vulns:
        md += [_t("| Pacote | Gravidade | Versão afetada | Corrigida em | Fonte | Arquivo |", "| Package | Severity | Affected | Fixed in | Source | File |", en),
               "|---|---|---|---|---|---|"]
        md += [f"| {v['pacote']} | {v['gravidade']} | {v['versao'] or '-'} | {v['corrigida'] or '-'} | {v['fonte']} | {v['arquivo']} |" for v in vulns]
    else:
        md.append(_t("Nenhuma informada pelas ferramentas que rodaram.", "None reported by the tools that ran.", en))
    md += ["", _t("## Checagens locais (sem rede)", "## Local checks (no network)", en), ""]
    if locais:
        md += [_t("| Arquivo | Linha | Pacote | Aviso |", "| File | Line | Package | Warning |", en), "|---|---|---|---|"]
        md += [f"| {a['arquivo']} | {a['linha'] or '-'} | {a['pacote']} | {a['tipo']} |" for a in locais[:200]]
    else:
        md.append(_t("Nada a apontar.", "Nothing to point out.", en))
    rel_md = _gravar(pasta, "dependencias.md", "\n".join(md) + "\n")
    return _res(sit, motivo, achados, rel_md, execucoes=execucoes, vulnerabilidades=vulns, locais=locais)


# ---------------------------------------------------------------- 8. teste de carga

LOCAIS = {"127.0.0.1", "localhost", "::1"}
LIMITES_PADRAO = {"taxa_erro_max": 1.0, "p95_ms_max": 2000.0}


def _porta_em_uso(host, porta):
    """5.8.0: alguém responde nessa porta?"""
    try:
        with socket.create_connection((host, porta), timeout=0.5):
            return True
    except OSError:
        return False


def _descobrir(pasta):
    """5.8.0: (url, comando) quando há UM jeito claro de subir o app; senão None."""
    cands = []
    pj = pasta / "package.json"
    if pj.is_file():
        try:
            scripts = (json.loads(_texto(pj) or "{}").get("scripts") or {})
        except Exception:  # noqa: BLE001
            scripts = {}
        olhar = sorted(pasta.glob("*.js"))[:20] + sorted(pasta.glob("*.ts"))[:20] + [pasta / ".env"]
        fontes = " ".join((_texto(p) or "") if p.is_file() else "" for p in olhar)
        for s in ("start", "dev"):
            if isinstance(scripts.get(s), str):
                m = (re.search(r"(?:--port[= ]|-p\s+|PORT=)(\d{2,5})", scripts[s])
                     or re.search(r"(?m)^\s*PORT\s*=\s*(\d{2,5})", fontes)
                     or re.search(r"listen\(\s*(?:process\.env\.PORT\s*\|\|\s*)?(\d{2,5})", fontes)
                     or re.search(r"process\.env\.PORT\s*\|\|\s*(\d{2,5})", fontes))
                if m and shutil.which("npm"):
                    cands.append((f"http://127.0.0.1:{m.group(1)}/", ["npm", "start"] if s == "start" else ["npm", "run", "dev"]))
                break
    for p in sorted(pasta.glob("*.py"))[:50]:
        txt = _texto(p) or ""
        m = re.search(r"\.run\([^)]*\bport\s*=\s*(\d{2,5})", txt)
        if m and re.search(r"__name__\s*==\s*[\"']__main__[\"']", txt):
            cands.append((f"http://127.0.0.1:{m.group(1)}/", [sys.executable, p.name]))
    return cands[0] if len(cands) == 1 else None


def _argv(comando, pasta):
    """5.8.0: comando em lista, com o executável achado no PATH (ou em node_modules/.bin)."""
    if isinstance(comando, (list, tuple)):
        args = [str(a) for a in comando]
    else:
        args = shlex.split(str(comando), posix=(os.name != "nt"))
        if os.name == "nt":
            args = [a[1:-1] if len(a) >= 2 and a[0] == a[-1] and a[0] in "\"'" else a for a in args]
    if args:
        exe = shutil.which(args[0])
        bin_local = pasta / "node_modules" / ".bin"
        if not exe and bin_local.is_dir():
            exe = shutil.which(args[0], path=str(bin_local))
        if not exe and args[0] in ("python", "python3", "py"):
            exe = sys.executable
        if exe:
            args[0] = exe
    return args


def _derrubar(proc):
    """5.8.0: derruba o processo que o kit subiu e os filhos dele (nunca outro)."""
    try:
        if os.name == "nt":
            subprocess.run([shutil.which("taskkill") or "taskkill", "/PID", str(proc.pid), "/T", "/F"], capture_output=True,
                           timeout=15, stdin=subprocess.DEVNULL, creationflags=SEM_JANELA)
        else:
            try:
                os.killpg(proc.pid, signal.SIGTERM)
                proc.wait(timeout=3)
            except Exception:  # noqa: BLE001
                os.killpg(proc.pid, signal.SIGKILL)
    except Exception:  # noqa: BLE001
        pass
    try:
        if proc.poll() is None:
            proc.kill()
        proc.wait(timeout=5)
    except Exception:  # noqa: BLE001
        pass


def _percentil(ordenada, p):
    if not ordenada:
        return 0.0
    k = max(0, min(len(ordenada) - 1, math.ceil(p / 100 * len(ordenada)) - 1))
    return ordenada[k]


def _disparar(base, caminhos, segundos, simultaneos):
    """5.8.0: GET em paralelo por 'segundos'; devolve as medidas."""
    urls = [urllib.parse.urljoin(base, c) for c in (caminhos or [])] or [base]
    lat, cont, trava = [], {"total": 0, "erros_5xx": 0, "conexao": 0, "tempo": 0, "4xx": 0}, threading.Lock()
    tempo_req = max(2.0, min(10.0, segundos + 2))
    inicio = time.monotonic()
    fim = inicio + segundos

    def trabalhador(n):
        abridor = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        k = n
        while time.monotonic() < fim:
            u = urls[k % len(urls)]
            k += 1
            t0 = time.perf_counter()
            cod, erro = None, None
            try:
                with abridor.open(urllib.request.Request(u, headers={"User-Agent": "bspa-carga"}), timeout=tempo_req) as r:
                    r.read()
                    cod = r.status
            except urllib.error.HTTPError as e:
                cod = e.code
                try:
                    e.read()
                    e.close()
                except Exception:  # noqa: BLE001
                    pass
            except (socket.timeout, TimeoutError):
                erro = "tempo"
            except Exception as e:  # noqa: BLE001
                erro = "tempo" if "timed out" in str(e).lower() else "conexao"
            ms = (time.perf_counter() - t0) * 1000
            with trava:
                cont["total"] += 1
                if erro:
                    cont[erro] += 1
                else:
                    lat.append(ms)
                    if cod >= 500:
                        cont["erros_5xx"] += 1
                    elif cod >= 400:
                        cont["4xx"] += 1
            if erro:
                time.sleep(0.02)

    fios = [threading.Thread(target=trabalhador, args=(i,), daemon=True) for i in range(simultaneos)]
    for f in fios:
        f.start()
    for f in fios:
        f.join(timeout=segundos + tempo_req + 5)
    dur = max(0.001, time.monotonic() - inicio)
    lat.sort()
    erros = cont["erros_5xx"] + cont["conexao"] + cont["tempo"]
    return {"total": cont["total"], "erros": erros, "erros_5xx": cont["erros_5xx"], "erros_conexao": cont["conexao"],
            "erros_tempo": cont["tempo"], "respostas_4xx": cont["4xx"],
            "taxa_erro": round(100.0 * erros / cont["total"], 2) if cont["total"] else 0.0,
            "req_s": round(cont["total"] / dur, 1), "media_ms": round(sum(lat) / len(lat), 1) if lat else 0.0,
            "p50_ms": round(_percentil(lat, 50), 1), "p95_ms": round(_percentil(lat, 95), 1),
            "p99_ms": round(_percentil(lat, 99), 1), "max_ms": round(lat[-1], 1) if lat else 0.0, "duracao_s": round(dur, 2)}


@_seguro
def carga(pasta, url=None, comando=None, segundos=5, simultaneos=10, espera_subir=20, limites=None, en=False, caminhos=None,
          descobrir=False):
    """5.8.0 (item 8): teste de carga leve, só em endereço local; sobe e derruba o app só se vier 'comando'.
    M6 da 9ª auditoria: o kit NUNCA sobe o app por conta própria (num projeto com bot, subir liga o bot de verdade).
    Sem 'url' nem 'comando', a descoberta vira só sugestão no texto; descobrir=True (chamada explícita) usa o que achar."""
    pasta = Path(pasta)
    if not pasta.is_dir():
        return _res("pulado", _t("a pasta do projeto não existe", "the project folder does not exist", en))
    lim = dict(LIMITES_PADRAO)
    lim.update(limites or {})
    a_medir = _t("a medir quando o app rodar: informe `carga.url` ou `carga.comando` no contrato para medir",
                 "to measure once the app runs: set `carga.url` or `carga.comando` in the contract to measure", en)
    origem = "informado"
    if not url:
        desc = _descobrir(pasta)
        if not desc:
            if comando:
                return _res("pulado", _t("veio `carga.comando`, mas não achei o endereço do app; informe também `carga.url` "
                                         "(endereço local) no contrato para medir",
                                         "`carga.comando` was given, but I could not find the app address; also set `carga.url` "
                                         "(local address) in the contract to measure", en))
            return _res("pulado", a_medir)
        if comando:
            url = desc[0]
        elif descobrir:
            url, comando = desc
            origem = "descoberto"
        else:
            cmd_txt = " ".join(Path(c).name if i == 0 else str(c) for i, c in enumerate(desc[1]))
            if Path(desc[1][0]).name.lower().startswith("python"):
                cmd_txt = "python " + " ".join(str(c) for c in desc[1][1:])
            return _res("pulado", _t(f"a medir quando o app rodar: parece que sobe com `{cmd_txt}` em {desc[0]}; para medir, "
                                     f"o líder põe em `carga.comando` (ou `carga.url` com o app já de pé) no contrato",
                                     f"to measure once the app runs: it seems to start with `{cmd_txt}` at {desc[0]}; to measure, "
                                     f"the lead sets `carga.comando` (or `carga.url` with the app already up) in the contract", en),
                        sugestao={"url": desc[0], "comando": cmd_txt})
    try:
        u = urllib.parse.urlparse(str(url))
        host, porta = u.hostname, u.port or (443 if u.scheme == "https" else 80)
    except ValueError:
        host, porta, u = None, None, None
    if not u or u.scheme not in ("http", "https") or (host or "").lower() not in LOCAIS:
        return _res("pulado", _t("teste de carga só em endereço local (127.0.0.1, localhost ou ::1)",
                                 "load test only on a local address (127.0.0.1, localhost or ::1)", en), url=str(url))
    segundos = max(0.2, min(float(segundos), 300.0))
    simultaneos = max(1, min(int(simultaneos), 200))
    proc, log, med, caiu = None, None, None, False
    try:
        if comando:
            if _porta_em_uso(host, porta):
                return _res("pulado", _t(f"a porta {porta} já está em uso por outro processo; não subo nada por cima e não derrubo o que não criei",
                                         f"port {porta} is already used by another process; I won't start on top of it nor stop what I didn't create", en),
                            url=url)
            d = pasta / ".bspa" / "garantir"
            d.mkdir(parents=True, exist_ok=True)
            log = open(d / "carga-app.log", "w", encoding="utf-8", errors="replace")
            env = dict(os.environ, PORT=str(porta))
            extra = {"creationflags": SEM_JANELA | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)} if os.name == "nt" else {"start_new_session": True}
            proc = subprocess.Popen(_argv(comando, pasta), cwd=str(pasta), stdin=subprocess.DEVNULL, stdout=log,
                                    stderr=subprocess.STDOUT, env=env, **extra)
            limite_t = time.monotonic() + max(1.0, float(espera_subir))
            subiu = False
            while time.monotonic() < limite_t:
                if proc.poll() is not None:
                    break
                if _porta_em_uso(host, porta):
                    subiu = True
                    break
                time.sleep(0.2)
            if not subiu:
                if proc.poll() is not None:
                    return _res("falhou", _t(f"o app fechou sozinho antes de responder (código {proc.returncode}); veja .bspa/garantir/carga-app.log",
                                             f"the app exited before answering (code {proc.returncode}); see .bspa/garantir/carga-app.log", en), url=url)
                return _res("aviso", _t(f"o app não respondeu em {espera_subir} s; carga não medida",
                                        f"the app did not answer within {espera_subir} s; load not measured", en), url=url)
        elif not _porta_em_uso(host, porta):
            return _res("pulado", _t(f"nada respondendo em {url}; informe o 'comando' para o kit subir o app",
                                     f"nothing answering at {url}; give the 'comando' so the kit starts the app", en), url=url)
        med = _disparar(url, caminhos, segundos, simultaneos)
        caiu = (proc.poll() is not None) if proc else not _porta_em_uso(host, porta)
    finally:
        if proc is not None:
            _derrubar(proc)
        if log is not None:
            try:
                log.close()
            except Exception:  # noqa: BLE001
                pass
    med["caiu"] = caiu
    achados = []
    if caiu:
        achados.append({"tipo": _t("o app caiu durante o teste", "the app went down during the test", en), "gravidade": "falhou"})
    if med["total"] == 0:
        achados.append({"tipo": _t("nenhuma requisição completou", "no request completed", en), "gravidade": "falhou"})
    if med["taxa_erro"] > float(lim["taxa_erro_max"]):
        achados.append({"tipo": _t(f"taxa de erro {med['taxa_erro']}% (limite {lim['taxa_erro_max']}%)",
                                   f"error rate {med['taxa_erro']}% (limit {lim['taxa_erro_max']}%)", en), "gravidade": "falhou"})
    if med["p95_ms"] > float(lim["p95_ms_max"]):
        achados.append({"tipo": _t(f"p95 de {med['p95_ms']} ms (limite {lim['p95_ms_max']} ms)",
                                   f"p95 of {med['p95_ms']} ms (limit {lim['p95_ms_max']} ms)", en), "gravidade": "aviso"})
    if any(a["gravidade"] == "falhou" for a in achados):
        sit = "falhou"
    elif achados:
        sit = "aviso"
    else:
        sit = "passou"
    motivo = _t(f"{med['total']} requisições, {med['req_s']} req/s, erro {med['taxa_erro']}%, p95 {med['p95_ms']} ms",
                f"{med['total']} requests, {med['req_s']} req/s, error {med['taxa_erro']}%, p95 {med['p95_ms']} ms", en)
    if achados:
        motivo = "; ".join(a["tipo"] for a in achados) + " — " + motivo
    sim, nao = _t("sim", "yes", en), _t("não", "no", en)
    md = [_t("# Teste de carga (BSPA 5.8.0, item 8)", "# Load test (BSPA 5.8.0, item 8)", en), "",
          _t(f"Situação: **{sit}**. {motivo}.", f"Status: **{sit}**. {motivo}.", en), "",
          _t("| Medida | Valor |", "| Measure | Value |", en), "|---|---|",
          _t(f"| Endereço | {url} |", f"| Address | {url} |", en),
          _t(f"| App subido pelo kit | {sim if comando else nao} ({origem}) |", f"| App started by the kit | {sim if comando else nao} ({origem}) |", en),
          _t(f"| Duração | {med['duracao_s']} s |", f"| Duration | {med['duracao_s']} s |", en),
          _t(f"| Simultâneos | {simultaneos} |", f"| Concurrent | {simultaneos} |", en),
          _t(f"| Requisições | {med['total']} |", f"| Requests | {med['total']} |", en),
          _t(f"| Erros | {med['erros']} ({med['taxa_erro']}%): 5xx {med['erros_5xx']}, conexão {med['erros_conexao']}, tempo esgotado {med['erros_tempo']} |",
             f"| Errors | {med['erros']} ({med['taxa_erro']}%): 5xx {med['erros_5xx']}, connection {med['erros_conexao']}, timeout {med['erros_tempo']} |", en),
          f"| Req/s | {med['req_s']} |",
          _t(f"| Latência média | {med['media_ms']} ms |", f"| Mean latency | {med['media_ms']} ms |", en),
          f"| p50 / p95 / p99 | {med['p50_ms']} / {med['p95_ms']} / {med['p99_ms']} ms |",
          _t(f"| Máxima | {med['max_ms']} ms |", f"| Max | {med['max_ms']} ms |", en),
          _t(f"| App caiu durante o teste | {sim if caiu else nao} |", f"| App went down during the test | {sim if caiu else nao} |", en), "",
          _t(f"Limites: erro até {lim['taxa_erro_max']}% (acima = falhou); p95 até {lim['p95_ms_max']} ms (acima = aviso); app caiu = falhou.",
             f"Limits: error up to {lim['taxa_erro_max']}% (above = failed); p95 up to {lim['p95_ms_max']} ms (above = warning); app down = failed.", en), ""]
    rel_md = _gravar(pasta, "carga.md", "\n".join(md))
    return _res(sit, motivo, achados, rel_md, medidas=med, url=url, comando=(comando if isinstance(comando, str) else
                                                                                  (" ".join(map(str, comando)) if comando else None)),
                origem=origem, limites=lim)


# ---------------------------------------------------------------- resumo

def resumo(resultados, en=False):
    """5.8.0: bloco curto, uma linha por passo do Garantir que rodou."""
    try:
        nomes = (("seguranca", "Segurança", "Security"), ("dependencias", "Dependências", "Dependencies"),
                 ("carga", "Teste de carga", "Load test"))
        sits = {"passou": "passed", "falhou": "failed", "aviso": "warning", "pulado": "skipped"}
        linhas = []
        for chave, npt, nen in nomes:
            r = (resultados or {}).get(chave)
            if not isinstance(r, dict):
                continue
            s = str(r.get("situacao", "?"))
            rel = r.get("relatorio") or ""
            linhas.append(f"- {_t(npt, nen, en)}: {_t(s, sits.get(s, s), en)} — {r.get('motivo', '')}" + (f" ({rel})" if rel else ""))
        return "\n".join(linhas) if linhas else _t("- Garantir: nenhum passo rodou.", "- Assurance: no step ran.", en)
    except Exception:  # noqa: BLE001
        return ""
