#!/usr/bin/env python3
"""Teste local da 5.8.0 (M4): changelog automático, docs por script e CI no GitHub Actions (kit/bspa_entrega.py).
Testes de COMPORTAMENTO em projetos falsos (pasta temporária). Sem IA, sem rede, sem janela.
Uso: python fontes/testar_580_entrega.py"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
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
import bspa_entrega as be  # noqa: E402

TMP = Path(tempfile.mkdtemp(prefix="bspa-580-"))
DATA = "2026-12-23"
_n = [0]


def projeto(nome):
    _n[0] += 1
    p = TMP / f"{_n[0]:02d}-{nome}"
    p.mkdir(parents=True)
    return p


def escrever(p, rel, texto, crlf=False):
    arq = p / rel
    arq.parent.mkdir(parents=True, exist_ok=True)
    with open(arq, "w", encoding="utf-8", newline="") as f:
        f.write(texto.replace("\n", "\r\n") if crlf else texto)
    return arq


def ler_bytes(arq):
    return Path(arq).read_bytes()


def registro(p, eventos, quebrada=True):
    linhas = [json.dumps(e, ensure_ascii=False) for e in eventos]
    if quebrada:
        linhas.insert(1, '{"hora": "2026-12-23T10:00:00", "evento": "feita", "equi')   # linha quebrada no meio
    escrever(p, ".bspa/registro.jsonl", "\n".join(linhas) + "\n")


def foto(p):
    """{caminho relativo: bytes} de tudo na pasta (para conferir o que foi escrito)."""
    out = {}
    for raiz, _d, arqs in os.walk(p):
        for a in arqs:
            arq = Path(raiz, a)
            rel = arq.relative_to(p).as_posix()
            if rel.startswith(".git/"):
                continue
            out[rel] = arq.read_bytes()
    return out


TEM_GIT = shutil.which("git") is not None


def git(p, *args):
    return subprocess.run(["git", *args], cwd=str(p), capture_output=True, text=True, encoding="utf-8", errors="replace",
                          timeout=30, stdin=subprocess.DEVNULL, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))


def commit(p, msg, arquivo=None, texto="x"):
    if arquivo:
        escrever(p, arquivo, texto)
        git(p, "add", "--", arquivo)
        return git(p, "commit", "-q", "-m", msg)
    return git(p, "commit", "-q", "--allow-empty", "-m", msg)


# ---- verificador simples de YAML (estrutura do workflow) ---------------------------------------------------------
def yaml_ok(texto):
    """Indentação de 2 em 2, sem tab, toda linha 'chave: valor' (ou '- chave: valor'), aspas fechadas e as chaves
    esperadas do GitHub Actions. -> (ok, motivo)."""
    if "\t" in texto:
        return False, "tem tab"
    topo, jobs, atual, ant_ind, ant_item = [], {}, None, 0, False
    for l in texto.splitlines():
        if not l.strip() or l.lstrip().startswith("#"):
            continue
        ind = len(l) - len(l.lstrip(" "))
        if ind % 2:
            return False, f"indentação ímpar: {l!r}"
        if ind > ant_ind + 2 + (2 if ant_item else 0):
            return False, f"indentação pulou: {l!r}"
        corpo = l.strip()
        item = corpo.startswith("- ")
        if item:
            corpo = corpo[2:]
        m = re.match(r"^([A-Za-z_][\w-]*):(?: (.+))?$", corpo)
        if not m:
            return False, f"linha sem 'chave:': {l!r}"
        val = (m.group(2) or "").strip()
        if val.startswith("'") and (len(val) < 2 or not val.endswith("'")):
            return False, f"aspas abertas: {l!r}"
        if val and not val.startswith("'") and (": " in val or val.startswith(("{", "[", "&", "*", "!", "|", ">"))):
            return False, f"valor precisa de aspas: {l!r}"
        if ind == 0:
            topo.append(m.group(1))
        elif ind == 2 and topo and topo[-1] == "jobs":
            atual = m.group(1)
            jobs[atual] = set()
        elif ind == 4 and atual and topo[-1] == "jobs":
            jobs[atual].add(m.group(1))
        ant_ind, ant_item = ind, item
    for k in ("name", "on", "permissions", "jobs"):
        if k not in topo:
            return False, f"falta a chave {k}"
    if not jobs:
        return False, "sem jobs"
    for j, ch in jobs.items():
        if not {"runs-on", "steps"} <= ch:
            return False, f"job {j} sem runs-on/steps"
    return True, ""


# ---- changelog ---------------------------------------------------------------------------------------------------
def t1_changelog_com_git():
    print("\n[1] changelog: registro + ENTREGAS + git, classificação, sem duplicar, idempotente, no topo")
    if not TEM_GIT:
        print("  AVISO: git não encontrado; a parte com git foi pulada.")
        return
    p = projeto("git")
    git(p, "init", "-q")
    git(p, "config", "user.name", "Teste BSPA")
    git(p, "config", "user.email", "teste@bspa.local")
    git(p, "config", "commit.gpgsign", "false")
    escrever(p, "package.json", json.dumps({"name": "app", "version": "1.2.0", "scripts": {"test": "node t.js"}}))
    git(p, "add", "package.json")
    git(p, "commit", "-q", "-m", "chore: projeto inicial")
    commit(p, "feat: adiciona tela de login em src/login.js", "src/login.js", "// login")
    commit(p, "fix: corrige cálculo do total", "src/total.js", "// total")
    commit(p, "refactor: reorganiza utilitários", "src/util.js", "// util")
    commit(p, "wip", "src/rascunho.js")
    commit(p, "Merge branch 'dev'")
    commit(p, "bspa: registro", ".bspa/nota.txt")
    registro(p, [
        {"hora": "2026-12-23T09:00:00", "evento": "feita", "equipe": "codex", "ia": "Codex", "detalhe": "feita"},
        {"hora": "2026-12-23T09:10:00", "evento": "devolvida", "equipe": "antigravity", "detalhe": "botão salvar não gravava"},
        {"hora": "2026-12-23T09:20:00", "evento": "contrato_mudou", "equipe": "claude", "contrato_versao": 2,
         "detalhe": "adiciona campo email no cadastro"},
        {"hora": "2026-12-23T09:30:00", "evento": "passagem", "de": "codex", "para": "opencode"},
        {"hora": "2026-12-23T09:40:00", "evento": "risco", "equipe": "claude", "ia": "kit", "cotas_inicio": {"claude": 40}},
    ])
    escrever(p, "ENTREGAS.md", "# Entregas\n\n## Codex — equipe\n- Adiciona tela de login em src/login.js\n"
                               "- Testes: node --check ok\n\n## Antigravity (com 1 ajudante)\n- Remove o tema antigo do css\n")
    r = be.changelog(p, data=DATA)
    texto = (p / "CHANGELOG.md").read_text(encoding="utf-8") if (p / "CHANGELOG.md").exists() else ""
    confere("changelog passou e criou CHANGELOG.md", r["situacao"] == "passou" and texto.startswith("# Changelog"), r)
    confere("versão do package.json e data na seção", "## [1.2.0] - 2026-12-23" in texto, texto[:400])
    secao = lambda nome: texto.split(f"### {nome}")[1].split("###")[0] if f"### {nome}" in texto else ""  # noqa: E731
    confere("feat/ENTREGAS em Adicionado", "tela de login" in secao("Adicionado") and "campo email" in secao("Adicionado"), texto)
    confere("fix e devolução em Corrigido", "cálculo do total" in secao("Corrigido") and "botão salvar" in secao("Corrigido"), texto)
    confere("refactor em Alterado e 'Remove' em Removido", "Reorganiza" in secao("Alterado") and "tema antigo" in secao("Removido"), texto)
    confere("mesma frase de duas fontes entra uma vez só", texto.lower().count("tela de login") == 1, texto)
    confere("ruído fora (wip, merge, commit só de .bspa, linha de Testes)",
            not re.search(r"(?i)\bwip\b|merge|bspa: registro|node --check", texto), texto)
    confere("rodapé com quem participou, sem cota",
            "Participaram:" in texto and "Codex" in texto and "Antigravity" in texto and "OpenCode" in texto
            and "cota" not in texto.lower() and "kit" not in texto.split("Participaram:")[1].split("\n")[0], texto)
    confere("estado guardado em .bspa/changelog.json", (p / ".bspa" / "changelog.json").exists())
    antes = ler_bytes(p / "CHANGELOG.md")
    r2 = be.changelog(p, data=DATA)
    confere("rodar de novo sem nada novo = pulado e não duplica",
            r2["situacao"] == "pulado" and "nada novo" in r2["motivo"] and ler_bytes(p / "CHANGELOG.md") == antes, r2)
    commit(p, "feat: adiciona exportação CSV", "src/csv.js")
    with open(p / ".bspa" / "registro.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps({"hora": "2026-12-23T11:00:00", "evento": "feita", "equipe": "opencode"}) + "\n")
    r3 = be.changelog(p, data="2026-12-24")
    novo = ler_bytes(p / "CHANGELOG.md")
    i = antes.find(b"## [1.2.0]")
    confere("seção nova no topo, antigas intactas (mesma versão vira Não lançado)",
            r3["situacao"] == "passou" and novo.startswith(antes[:i]) and novo.endswith(antes[i:])
            and novo.find(b"[N\xc3\xa3o lan\xc3\xa7ado] - 2026-12-24") < novo.find(b"## [1.2.0]")
            and b"exporta\xc3\xa7\xc3\xa3o CSV" in novo and novo.count(b"tela de login") == 1, r3)


def t2_changelog_sem_git():
    print("\n[2] changelog sem git, CHANGELOG antigo com CRLF, registro quebrado, entradas estranhas")
    p = projeto("semgit")
    escrever(p, "VERSION", "0.4.0\n")
    antigo = ("# Changelog\n\nNotas da pessoa.\n\n## [0.3.0] - 2026-01-01\n\n### Adicionado\n\n- Primeira tela\n\n"
              "## [0.2.0] - 2025-12-01\n\n- Base\n")
    escrever(p, "CHANGELOG.md", antigo, crlf=True)
    escrever(p, "ENTREGAS.md", "## OpenCode\n- Atualiza a busca para ignorar acentos\n- Primeira tela\n- Corrige falha de segurança no login\n")
    registro(p, [{"hora": "2026-12-23T09:00:00", "evento": "feita", "equipe": "opencode",
                  "resumo": "Cria filtro por gênero"}])
    r = be.changelog(p, data=DATA)
    b = ler_bytes(p / "CHANGELOG.md")
    a = antigo.replace("\n", "\r\n").encode("utf-8")
    i = a.find(b"## [0.3.0]")
    confere("sem git: passou só com registro + ENTREGAS", r["situacao"] == "passou", r)
    confere("insere no topo e preserva o antigo byte a byte (CRLF)",
            b.startswith(a[:i]) and b.endswith(a[i:]) and b.find(b"## [0.4.0]") < i + (len(b) - len(a)), b[:300])
    t = b.decode("utf-8")
    confere("linha já existente no changelog não repete", t.count("Primeira tela") == 1, t)
    confere("segurança e resumo do registro classificados",
            "### Segurança\r\n\r\n- Corrige falha de segurança" in t and "Cria filtro por gênero" in t.split("### Adicionado")[1], t)
    confere("classificar: regras pt/en e prefixos",
            be.classificar("feat: login") == "Adicionado" and be.classificar("fix: total") == "Corrigido"
            and be.classificar("Remove tela antiga") == "Removido" and be.classificar("Atualiza dependências") == "Alterado"
            and be.classificar("Adds new export", en=True) == "Added" and be.classificar("docs: atualiza readme") == "Alterado"
            and be.classificar("Corrige bug ao adicionar item") == "Corrigido" and be.classificar(None) == "Alterado")
    q = projeto("so-quebrado")
    escrever(q, ".bspa/registro.jsonl", '{"evento": "feita", "equipe": "codex"}\n{quebrada\n\x00\x01lixo\n')
    r = be.changelog(q, data=DATA)
    confere("registro quebrado e nada para listar = pulado, sem criar CHANGELOG",
            r["situacao"] == "pulado" and not (q / "CHANGELOG.md").exists(), r)
    r = be.changelog(TMP / "nao-existe")
    confere("pasta que não existe: pulado, sem exceção", r["situacao"] == "pulado", r)
    v = projeto("vazia")
    confere("pasta vazia: pulado", be.changelog(v)["situacao"] == "pulado")
    e = projeto("en")
    escrever(e, "ENTREGAS.md", "- Adds dark mode\n")
    r = be.changelog(e, data=DATA, en=True)
    t = (e / "CHANGELOG.md").read_text(encoding="utf-8")
    confere("en: títulos em inglês e 'Unreleased' sem versão", "## [Unreleased] - 2026-12-23" in t and "### Added" in t, t)


# ---- docs --------------------------------------------------------------------------------------------------------
def fora(texto):
    i, j = texto.find(be.INICIO.encode()), texto.find(be.FIM.encode())
    return texto[:i], texto[j + len(be.FIM):]


def t3_docs():
    print("\n[3] docs: bloco no README, regras, docs/ESTRUTURA.md, idempotente")
    p = projeto("docs")
    escrever(p, "package.json", json.dumps({"name": "app", "version": "2.0.0", "scripts": {"start": "node s.js", "test": "node t.js"}}))
    escrever(p, "src/app.js", "app.get('/api/itens', f)\n")
    escrever(p, "docs/guia.md", "# Guia\n")
    escrever(p, ".bspa/testes-pronto/login.json", json.dumps({"comando": ["python", "fontes/pronto_login.py"]}))
    escrever(p, "CHANGELOG.md", "# Changelog\n\n## [2.0.0] - 2026-12-23\n\n### Alterado\n\n- Tela inicial mais rápida\n")
    pessoa = "# Meu App\n\nTexto da pessoa, com acentuação.\n\nRode `npm start` e abra `/api/itens`.\n"
    escrever(p, "README.md", pessoa, crlf=True)
    escrever(p, "CLAUDE.md", "# Regras\n\nNão use tabs.\n")
    r = be.docs(p)
    b = ler_bytes(p / "README.md")
    confere("README: bloco acrescentado no fim, texto da pessoa intacto",
            r["situacao"] == "passou" and b.startswith(pessoa.replace("\n", "\r\n").encode()) and be.INICIO.encode() in b, r)
    t = b.decode("utf-8")
    confere("bloco com versão, o que mudou, rodar, testar (inclui teste de pronto) e pastas",
            "2.0.0 (2026-12-23)" in t and "Tela inicial mais rápida" in t and "npm start" in t.split(be.INICIO)[1]
            and "npm test" in t and "python fontes/pronto_login.py" in t and "`src/`" in t and "`docs/`" in t, t)
    claude = (p / "CLAUDE.md").read_text(encoding="utf-8")
    confere("CLAUDE.md existente ganha o bloco; AGENTS.md não é criado",
            claude.startswith("# Regras\n\nNão use tabs.\n") and "`npm test`" in claude and not (p / "AGENTS.md").exists(), claude)
    est = (p / "docs" / "ESTRUTURA.md").read_text(encoding="utf-8") if (p / "docs" / "ESTRUTURA.md").exists() else ""
    confere("docs/ESTRUTURA.md com a árvore entre marcadores", be.INICIO in est and "src/" in est and "app.js" in est, est)
    confere("devolve os arquivos mudados", set(r["mudados"]) == {"README.md", "CLAUDE.md", "docs/ESTRUTURA.md"}, r["mudados"])
    f1 = foto(p)
    r2 = be.docs(p)
    confere("rodar de novo não muda nada (idempotente)", r2["mudados"] == [] and foto(p) == f1, r2)
    # pessoa escreve depois do bloco; projeto ganha script de lint; o bloco é trocado, o resto fica byte a byte
    escrever(p, "README.md", t.replace("\n", "\r\n").replace("\r\r\n", "\r\n") + "Texto final da pessoa.\r\n")
    escrever(p, "package.json", json.dumps({"name": "app", "version": "2.0.0",
                                            "scripts": {"start": "node s.js", "test": "node t.js", "lint": "eslint ."}}))
    antes = ler_bytes(p / "README.md")
    be.docs(p)
    depois = ler_bytes(p / "README.md")
    confere("bloco atualizado (lint) sem tocar no texto fora dos marcadores",
            b"npm run lint" in depois and fora(antes) == fora(depois) and antes != depois, depois[-300:])
    s = projeto("sem-readme")
    escrever(s, "app.py", "print(1)\n")
    r = be.docs(s)
    t = (s / "README.md").read_text(encoding="utf-8") if (s / "README.md").exists() else ""
    confere("sem README: cria um mínimo com o bloco", t.startswith(f"# {s.name}") and be.FIM in t and "python app.py" in t, t)
    m = projeto("meio-marcador")
    escrever(m, "README.md", f"# X\n\n{be.INICIO}\nresto sem fim\n")
    antes = ler_bytes(m / "README.md")
    r = be.docs(m)
    confere("marcador pela metade: não mexe e avisa", ler_bytes(m / "README.md") == antes and r["achados"], r)
    c = projeto("cursor")
    escrever(c, ".cursor/rules/estilo.mdc", "regra da pessoa\n")
    escrever(c, "AGENTS.md", "# Agentes\n")
    be.docs(c)
    confere(".cursor/rules: bloco em arquivo próprio, regra da pessoa intacta; AGENTS.md atualizado",
            (c / ".cursor/rules/bspa.mdc").exists() and (c / ".cursor/rules/estilo.mdc").read_text(encoding="utf-8") == "regra da pessoa\n"
            and be.INICIO in (c / "AGENTS.md").read_text(encoding="utf-8"))


def t4_pendencias():
    print("\n[4] docs: pendências para IA (tarefa curta) e documentação em dia")
    p = projeto("pend")
    escrever(p, "package.json", json.dumps({"name": "app", "version": "1.2.0", "scripts": {"test": "node t.js"}}))
    escrever(p, "src/login.js", "app.post('/api/login', f)\n")
    escrever(p, "src/csv.js", "// csv\n")
    escrever(p, "CHANGELOG.md", "# Changelog\n\n## [1.2.0] - 2026-12-23\n\n### Adicionado\n\n- Exportação em `src/csv.js`\n"
                                "- Tela de login em src/login.js\n")
    escrever(p, "README.md", "# App\n\nVersão 1.0.0 do app.\n\nVeja `src/velho.js` e rode `npm run build`.\n"
                             "A rota `/api/antiga` lista tudo; o login fica em `src/login.js` e `/api/login`.\n")
    r = be.docs(p)
    motivos = " | ".join(f"{x['linha']}:{x['motivo']}" for x in r["pendencias"])
    confere("pendências: arquivo que sumiu, script inexistente, rota sumida e versão antiga",
            "src/velho.js" in motivos and "npm run build" in motivos and "/api/antiga" in motivos and "1.0.0" in motivos, motivos)
    confere("sem falso positivo (arquivo e rota que existem)", "src/login.js`, que" not in motivos and "/api/login" not in motivos, motivos)
    confere("novidade do changelog sem menção vira pendência (só a que falta)",
            "src/csv.js" in json.dumps(r["pendencias"], ensure_ascii=False)
            and not any(x["arquivo"] == "CHANGELOG.md" and "login" in x["trecho"] for x in r["pendencias"]), r["pendencias"])
    tarefa = be.tarefa_docs(p)
    arq = p / ".bspa" / "docs-pendentes.md"
    confere("situação aviso + .bspa/docs-pendentes.md + tarefa_docs não vazia",
            r["situacao"] == "aviso" and arq.exists() and "src/velho.js" in tarefa and "O que mudou" in tarefa
            and r["tarefa"] == ".bspa/docs-pendentes.md", r)
    escrever(p, "README.md", "# App\n\nVersão 1.2.0. Login em `src/login.js` (`/api/login`), exportação em `src/csv.js`.\n"
                             "Rode `npm test`.\n")
    r = be.docs(p)
    confere("em dia: sem pendência, tarefa_docs vazia, arquivo de tarefa some",
            r["situacao"] == "passou" and r["pendencias"] == [] and be.tarefa_docs(p) == "" and not arq.exists(), r)
    confere("tarefa_docs em pasta que não existe devolve ''", be.tarefa_docs(TMP / "nada") == "")


# ---- CI ----------------------------------------------------------------------------------------------------------
def wf(p):
    a = p / ".github" / "workflows" / "bspa-testes.yml"
    return a.read_text(encoding="utf-8") if a.exists() else ""


def t5_ci():
    print("\n[5] CI: Node, Python, os dois, workflow existente, editado pela pessoa, nada para testar")
    n = projeto("node")
    escrever(n, "package.json", json.dumps({"name": "a", "scripts": {"test": "node t.js", "lint": "eslint ."}, "engines": {"node": ">=18"}}))
    escrever(n, "package-lock.json", "{}")
    r = be.ci(n)
    t = wf(n)
    ok, mot = yaml_ok(t)
    confere("Node: workflow gerado e YAML válido", r["situacao"] == "passou" and ok, mot or r)
    confere("Node: npm ci, npm test, lint, versão do engines, ações fixas",
            "npm ci" in t and "run: npm test" in t and "npm run lint" in t and "node-version: '18'" in t
            and "actions/checkout@v4" in t and "actions/setup-node@v4" in t, t)
    confere("on push/pull_request, permissions read, sem segredo, marcador no topo",
            "\n  push:" in t and "\n  pull_request:" in t and "contents: read" in t and "secrets" not in t
            and t.startswith(be.MARCA_CI), t[:200])
    antes = ler_bytes(n / be.ARQ_CI)
    r2 = be.ci(n)
    confere("rodar de novo: já em dia, arquivo igual", r2["situacao"] == "passou" and ler_bytes(n / be.ARQ_CI) == antes, r2)
    escrever(n, ".nvmrc", "v20\n")
    be.ci(n)
    confere("gerado pela BSPA é atualizado (.nvmrc)", "node-version: '20'" in wf(n), wf(n))

    py = projeto("python")
    escrever(py, ".python-version", "3.10\n")
    escrever(py, "requirements.txt", "requests\n")
    escrever(py, "tests/test_conta.py", "import unittest\nclass T(unittest.TestCase):\n    def test_a(self): pass\n")
    r = be.ci(py)
    t = wf(py)
    ok, mot = yaml_ok(t)
    confere("Python: unittest discover, requirements, versão entre aspas, YAML válido",
            r["situacao"] == "passou" and ok and "python -m unittest discover -s tests" in t and "pip install -r requirements.txt" in t
            and "python-version: '3.10'" in t and "actions/setup-python@v5" in t, mot or t)
    escrever(py, "conftest.py", "")
    be.ci(py)
    t = wf(py)
    confere("Python com pytest: instala e roda pytest", "pip install pytest" in t and "python -m pytest" in t, t)

    dois = projeto("dois")
    escrever(dois, "package.json", json.dumps({"name": "a", "scripts": {"test": "node t.js"}}))
    escrever(dois, "fontes/test_x.py", "import pytest\n")
    escrever(dois, ".bspa/testes-pronto/a.json", json.dumps({"tarefa_id": "1", "comandos": [[sys.executable, "-m", "pronto_a"]]}))
    r = be.ci(dois)
    t = wf(dois)
    ok, mot = yaml_ok(t)
    confere("os dois: jobs node + python + prontos (sem .gitignore)",
            ok and r.get("jobs") == ["node", "python", "prontos"] and "run: python -m pronto_a" in t and "npm install" in t, mot or t)
    escrever(dois, ".gitignore", "node_modules/\n.bspa/\n")
    be.ci(dois)
    t = wf(dois)
    confere("teste de pronto fica fora quando .bspa está no .gitignore", "pronto_a" not in t and "prontos:" not in t, t)

    ex = projeto("existente")
    escrever(ex, "package.json", json.dumps({"name": "a", "scripts": {"test": "node t.js"}}))
    escrever(ex, ".github/workflows/ci.yml", "name: CI\non: push\njobs:\n  t:\n    runs-on: ubuntu-latest\n    steps:\n      - run: npm test\n")
    r = be.ci(ex)
    confere("já existe workflow de testes: pulado, nada criado",
            r["situacao"] == "pulado" and "ci.yml" in r["motivo"] and not (ex / be.ARQ_CI).exists(), r)

    ed = projeto("editado")
    escrever(ed, "package.json", json.dumps({"name": "a", "scripts": {"test": "node t.js"}}))
    escrever(ed, be.ARQ_CI, "name: meu\n# editado pela pessoa\n")
    antes = ler_bytes(ed / be.ARQ_CI)
    r = be.ci(ed)
    confere("bspa-testes.yml editado pela pessoa (sem marcador): não mexe",
            r["situacao"] == "pulado" and ler_bytes(ed / be.ARQ_CI) == antes, r)

    nada = projeto("nada")
    escrever(nada, "package.json", json.dumps({"name": "a", "scripts": {"test": "echo \"Error: no test specified\" && exit 1"}}))
    escrever(nada, "index.html", "<html></html>")
    r = be.ci(nada)
    confere("sem nada para testar: pulado e sem .github", r["situacao"] == "pulado" and not (nada / ".github").exists(), r)
    confere("pasta que não existe: pulado", be.ci(TMP / "nao-existe-ci")["situacao"] == "pulado")


# ---- resumo e nada escrito além do permitido --------------------------------------------------------------------
def t6_entrega_e_limites():
    print("\n[6] entrega na ordem, resumo e nada escrito além do permitido")
    p = projeto("limites")
    escrever(p, "package.json", json.dumps({"name": "a", "version": "3.0.0", "scripts": {"test": "node t.js"}}))
    escrever(p, "src/a.js", "x\n")
    escrever(p, "docs/uso.md", "# Uso\n")
    escrever(p, "CLAUDE.md", "# Regras\n")
    escrever(p, "README.md", "# A\n")
    escrever(p, "imagem.png", "\x89PNG\x00\x00binario")
    escrever(p, "ENTREGAS.md", "## Codex\n- Adiciona tela A em src/a.js\n")
    registro(p, [{"hora": "2026-12-23T09:00:00", "evento": "feita", "equipe": "codex"}])
    antes = foto(p)
    r = be.entrega(p, data=DATA)
    depois = foto(p)
    permitidos = {"CHANGELOG.md", "README.md", "CLAUDE.md", "docs/ESTRUTURA.md", be.ARQ_CI}
    mudou = {k for k in depois if antes.get(k) != depois[k]}
    fora_do_permitido = [k for k in mudou if k not in permitidos and not k.startswith(".bspa/")]
    confere("só escreve o permitido (CHANGELOG, README, regras, docs/ESTRUTURA, workflow, .bspa/)", not fora_do_permitido, fora_do_permitido)
    confere("nenhum arquivo apagado e nenhum .tmp sobrando",
            set(antes) <= set(depois) and not any(k.endswith(".tmp") for k in depois), set(antes) - set(depois))
    confere("ordem changelog -> docs: README já mostra o que mudou nesta entrega",
            "Adiciona tela A" in (p / "README.md").read_text(encoding="utf-8") and r["ci"]["situacao"] == "passou", r)
    texto = be.resumo(r)
    confere("resumo: uma linha por passo",
            texto.count("\n") == 2 and texto.startswith("- Changelog: feito") and "- Docs:" in texto and "- CI (GitHub Actions):" in texto, texto)
    en = be.resumo({"changelog": {"situacao": "pulado", "motivo": "nothing new"}}, en=True)
    confere("resumo em inglês e entrada estranha não quebra",
            en == "- Changelog: skipped (nothing new)" and be.resumo(None) == "" and be.resumo({"ci": "x"}) == "", en)
    confere("funções públicas devolvem o dicionário padrão",
            all(set(("situacao", "motivo", "achados", "relatorio")) <= set(r[k]) for k in ("changelog", "docs", "ci")), r)


def main():
    try:
        t1_changelog_com_git()
        t2_changelog_sem_git()
        t3_docs()
        t4_pendencias()
        t5_ci()
        t6_entrega_e_limites()
    finally:
        shutil.rmtree(TMP, ignore_errors=True)
    total = len(falhas)
    print(f"\n{'TUDO CERTO' if not total else f'{total} FALHA(S)'}")
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main())
