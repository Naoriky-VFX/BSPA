#!/usr/bin/env python3
"""BSPA 5.8.0 (M4): changelog automático (item 3), docs por script (item 4) e CI no GitHub Actions (item 10).
Roda na entrega, depois da revisão final aprovada e antes de fechar: changelog -> docs -> CI. Só biblioteca padrão,
sem IA, sem rede. Funções públicas nunca levantam exceção: devolvem {"situacao", "motivo", "achados", "relatorio", ...}."""
import datetime
import hashlib
import json
import itertools
import os
import re
import shlex
import shutil
import subprocess
import time
import unicodedata
from pathlib import Path

PASTA_BSPA = ".bspa"
IGNORAR = {".git", "node_modules", ".venv", "venv", "__pycache__", "dist", "build", ".bspa"}
MAX_ARQ = 1024 * 1024
INICIO, FIM = "<!-- bspa:inicio -->", "<!-- bspa:fim -->"
MARCA_CI = "# bspa:ci-gerado"
ARQ_CI = ".github/workflows/bspa-testes.yml"
ARQ_ESTADO_CL = "changelog.json"
ARQ_DOCS_PEND = "docs-pendentes.md"
NOME_IA = {"claude": "Claude", "codex": "Codex", "antigravity": "Antigravity", "opencode": "OpenCode", "fable": "Fable"}
ORDEM = ("add", "chg", "rem", "fix", "sec")
TITULOS = {"add": ("Adicionado", "Added"), "chg": ("Alterado", "Changed"), "rem": ("Removido", "Removed"),
           "fix": ("Corrigido", "Fixed"), "sec": ("Segurança", "Security")}
_FLAGS = getattr(subprocess, "CREATE_NO_WINDOW", 0)


# ---- utilidades ---------------------------------------------------------------------------------------------------
def _t(pt, en, en_flag=False):
    """5.8.0: texto no idioma pedido."""
    return en if en_flag else pt


def _res(situacao, motivo, achados=None, relatorio="", **extra):
    d = {"situacao": situacao, "motivo": motivo, "achados": list(achados or []), "relatorio": relatorio}
    d.update(extra)
    return d


def _ler(arq):
    """Texto do arquivo com as quebras de linha originais, ou None (não existe, > 1 MB ou binário)."""
    try:
        arq = Path(arq)
        if not arq.is_file() or arq.stat().st_size > MAX_ARQ:
            return None
        dados = arq.read_bytes()
    except OSError:
        return None
    if b"\x00" in dados[:8192]:
        return None
    return dados.decode("utf-8", errors="replace")


def _json(arq):
    t = _ler(arq)
    if t is None:
        return None
    try:
        return json.loads(t.lstrip("﻿"))
    except ValueError:
        return None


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


def _gravar(arq, texto):
    """Gravação atômica em UTF-8 (.tmp + os.replace), sem trocar as quebras de linha."""
    _trocar_atomico(arq, lambda f: f.write(texto))


def _nl(texto):
    return "\r\n" if texto and "\r\n" in texto else "\n"


def _sem_acento(s):
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")


def _hoje():
    return datetime.date.today().isoformat()


def _rel(pasta, arq):
    try:
        return Path(arq).relative_to(pasta).as_posix()
    except ValueError:
        return str(arq)


def _varrer(pasta, limite=5000):
    """Arquivos do projeto (relativos), pulando pastas ignoradas e ocultas."""
    n = 0
    for raiz, dirs, arqs in os.walk(pasta):
        dirs[:] = sorted(d for d in dirs if d not in IGNORAR and not d.startswith("."))
        for a in sorted(arqs):
            n += 1
            if n > limite:
                return
            yield Path(raiz, a).relative_to(pasta)


def _listar(pasta):
    """(pastas, arquivos) do 1º nível, sem ocultos nem ignorados."""
    dirs, arqs = [], []
    try:
        itens = sorted(Path(pasta).iterdir(), key=lambda p: p.name.lower())
    except OSError:
        return [], []
    for p in itens:
        if p.name.startswith(".") or p.name in IGNORAR or p.name.endswith(".tmp"):
            continue
        (dirs if p.is_dir() else arqs).append(p.name)
    return dirs, arqs


def _git(pasta, *args, timeout=20):
    """Roda git sem janela. -> (código, saída); sem git -> (127, '')."""
    exe = shutil.which("git")
    if not exe:
        return 127, ""
    try:
        r = subprocess.run([exe, "-c", "core.quotepath=false", *args], cwd=str(pasta), capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=timeout, stdin=subprocess.DEVNULL,
                           creationflags=_FLAGS)
        return r.returncode, r.stdout or ""
    except (OSError, subprocess.SubprocessError):
        return 1, ""


# ---- versão e comandos do projeto ---------------------------------------------------------------------------------
def _versao_projeto(pasta):
    """Versão do package.json, pyproject.toml ou VERSION; None se não houver."""
    pj = _json(pasta / "package.json")
    if isinstance(pj, dict) and isinstance(pj.get("version"), str) and pj["version"].strip():
        return pj["version"].strip()
    py = _ler(pasta / "pyproject.toml") or ""
    m = re.search(r"""^\s*version\s*=\s*["']([^"']+)["']""", py, re.M)
    if m:
        return m.group(1).strip()
    v = _ler(pasta / "VERSION")
    if v:
        linha = next((l.strip() for l in v.splitlines() if l.strip()), "")
        if linha and len(linha) < 40:
            return linha
    return None


def _scripts_npm(pasta):
    pj = _json(pasta / "package.json")
    if not isinstance(pj, dict):
        return None
    s = pj.get("scripts")
    return {k: v for k, v in s.items() if isinstance(v, str) and v.strip()} if isinstance(s, dict) else {}


def _npm_tem(scripts, nome):
    s = (scripts or {}).get(nome)
    return bool(s) and "no test specified" not in s


def _secao_toml(texto, nome):
    """Linhas 'chave = valor' de uma seção [nome] do TOML (leitura simples, sem tomllib)."""
    m = re.search(r"^\[" + re.escape(nome) + r"\]\s*$(.*?)(?=^\[|\Z)", texto, re.M | re.S)
    if not m:
        return {}
    pares = {}
    for l in m.group(1).splitlines():
        mm = re.match(r"""^\s*["']?([\w.-]+)["']?\s*=\s*["']?([^"'#]*)""", l)
        if mm:
            pares[mm.group(1)] = mm.group(2).strip()
    return pares


def _alvos_make(pasta):
    t = _ler(pasta / "Makefile") or ""
    return set(re.findall(r"^([A-Za-z_][\w-]*)\s*:(?!=)", t, re.M))


def _testes_python(pasta):
    """('pytest' | 'unittest' | None, comando)."""
    testes, sinal = [], False
    for rel in _varrer(pasta):
        nome = rel.name
        if nome == "conftest.py" or nome == "pytest.ini":
            sinal = True
        if nome.endswith(".py") and (nome.startswith("test_") or nome.endswith("_test.py")):
            testes.append(rel)
    for cfg in ("pyproject.toml", "setup.cfg", "tox.ini", "requirements.txt", "requirements-dev.txt"):
        t = (_ler(pasta / cfg) or "").lower()
        if "pytest" in t:
            sinal = True
    if not testes:
        return None, ""
    if not sinal:
        for rel in testes[:20]:
            t = _ler(pasta / rel) or ""
            if re.search(r"^\s*(import pytest|from pytest)", t, re.M):
                sinal = True
                break
    if sinal:
        return "pytest", "python -m pytest"
    tops = {rel.parts[0] if len(rel.parts) > 1 else "" for rel in testes}
    if len(tops) == 1 and "" not in tops:
        return "unittest", f"python -m unittest discover -s {tops.pop()}"
    return "unittest", "python -m unittest discover"


def _tem_python(pasta):
    if any((pasta / a).exists() for a in ("pyproject.toml", "setup.py", "requirements.txt", "setup.cfg")):
        return True
    return any(rel.suffix == ".py" for rel in _varrer(pasta, 3000))


def _comandos_pronto(pasta):
    """Comandos dos testes de pronto (.bspa/testes-pronto/*.json), em texto de shell."""
    d = pasta / PASTA_BSPA / "testes-pronto"
    out = []

    def argv(lista):
        lista = [str(x) for x in lista]
        if lista and Path(lista[0]).name.lower() in ("python.exe", "python3.exe", "python", "python3"):
            lista[0] = "python"
        elif lista and Path(lista[0]).stem.lower() in ("node", "npm", "npx"):
            lista[0] = Path(lista[0]).stem.lower()
        return " ".join(shlex.quote(x) for x in lista)

    if not d.is_dir():
        return out
    for f in sorted(d.glob("*.json")):
        j = _json(f)
        if not isinstance(j, dict):
            continue
        for chave in ("comando", "cmd", "command"):
            v = j.get(chave)
            if isinstance(v, str) and v.strip():
                out.append(v.strip())
            elif isinstance(v, list) and v and all(isinstance(x, (str, int, float)) for x in v):
                out.append(argv(v))
        for chave in ("comandos", "commands"):
            for v in j.get(chave) or [] if isinstance(j.get(chave), list) else []:
                if isinstance(v, str) and v.strip():
                    out.append(v.strip())
                elif isinstance(v, list) and v:
                    out.append(argv(v))
    vistos = []
    for c in out:
        if c not in vistos:
            vistos.append(c)
    return vistos


def _comandos(pasta):
    """Como rodar / testar / lint, tirados do package.json, pyproject, Makefile e testes de pronto."""
    rodar, testar, lint = [], [], []
    scripts = _scripts_npm(pasta)
    if scripts is not None:
        lock = (pasta / "package-lock.json").exists() or (pasta / "npm-shrinkwrap.json").exists()
        inst = "npm ci" if lock else "npm install"
        if _npm_tem(scripts, "start"):
            rodar.append("npm start")
        for s in ("dev", "serve"):
            if _npm_tem(scripts, s):
                rodar.append(f"npm run {s}")
        if _npm_tem(scripts, "test"):
            testar.append("npm test")
        if _npm_tem(scripts, "lint"):
            lint.append("npm run lint")
        if rodar:
            rodar.insert(0, inst)
    py = _ler(pasta / "pyproject.toml") or ""
    reqs = (pasta / "requirements.txt").exists()
    progs = list(_secao_toml(py, "project.scripts")) or list(_secao_toml(py, "tool.poetry.scripts"))
    principais = [n for n in ("main.py", "app.py", "run.py") if (pasta / n).exists()]
    if (pasta / "manage.py").exists():
        principais = ["manage.py runserver"]
    if progs or principais:
        if reqs:
            rodar.append("pip install -r requirements.txt")
        elif progs:
            rodar.append("pip install -e .")
        rodar += progs[:3] + [f"python {n}" for n in principais[:2]]
    tipo, cmd = _testes_python(pasta)
    if tipo:
        testar.append(cmd)
    alvos = _alvos_make(pasta)
    for a in ("run", "start", "serve", "dev"):
        if a in alvos:
            rodar.append(f"make {a}")
            break
    if "test" in alvos and not testar:
        testar.append("make test")
    if "lint" in alvos and not lint:
        lint.append("make lint")
    if not rodar and (pasta / "index.html").exists():
        rodar.append("index.html")
    return {"rodar": rodar, "testar": testar, "lint": lint, "pronto": _comandos_pronto(pasta)}


# ---- 1) CHANGELOG -------------------------------------------------------------------------------------------------
_PREFIXO = re.compile(r"^\s*(feat|fix|docs|refactor|test|tests|chore|perf|style|build|ci|security|sec|revert)"
                      r"(\([^)]*\))?!?\s*:\s*", re.I)
_SEG = re.compile(r"\b(seguranc|security|vulnerab|cve-|xss|csrf|injec)")
_REGRAS = (("rem", re.compile(r"\b(remov|apag|exclu|delet|retir|drop)")),
           ("fix", re.compile(r"\b(corrig|correc|conserta|fix|bug|resolv)")),
           ("add", re.compile(r"\b(adicion|acrescent|nov[oa]s?\b|cri(a|ou|ad|ar)|implement|add(s|ed|ing)?\b|new\b|creat"
                              r"|introduc)")),
           ("chg", re.compile(r"\b(mud|alter|atualiz|refator|melhor|troc|ajust|renome|chang|updat|refactor|improv|renam"
                              r"|modif)")))


def _categoria(texto):
    """Chave da categoria (add/chg/rem/fix/sec) por regra simples: segurança, prefixo convencional, 1º verbo."""
    base = _sem_acento(texto).lower()
    if _SEG.search(base):
        return "sec"
    m = _PREFIXO.match(texto)
    if m:
        tipo = m.group(1).lower()
        return {"feat": "add", "fix": "fix", "security": "sec", "sec": "sec"}.get(tipo, "chg")
    melhor = None
    for cat, rx in _REGRAS:
        mm = rx.search(base)
        if mm and (melhor is None or mm.start() < melhor[0]):
            melhor = (mm.start(), cat)
    return melhor[1] if melhor else "chg"


def classificar(texto, en=False):
    """5.8.0: título da seção do Keep a Changelog para uma linha (Adicionado, Alterado, Removido, Corrigido, Segurança)."""
    try:
        pt, ing = TITULOS[_categoria(str(texto or ""))]
    except Exception:
        pt, ing = TITULOS["chg"]
    return ing if en else pt


def _chave(texto):
    s = _sem_acento(_PREFIXO.sub("", texto.strip())).lower()
    return " ".join(re.findall(r"[a-z0-9]+", s))


def _ruido_texto(texto):
    s = texto.strip().lower()
    return (not s or s.startswith("merge ") or s.startswith("merge:") or s in ("wip", "work in progress")
            or bool(re.match(r"^(\[wip\]|wip\b)", s)))


def _ler_estado(pasta):
    d = _json(pasta / PASTA_BSPA / ARQ_ESTADO_CL)
    return d if isinstance(d, dict) else {}


def _registro_novo(pasta, desde):
    """Eventos do registro depois da linha 'desde' (linha quebrada é pulada). -> (eventos, linhas completas)."""
    arq = pasta / PASTA_BSPA / "registro.jsonl"
    try:
        bruto = arq.read_bytes().decode("utf-8", errors="replace") if arq.is_file() else ""
    except OSError:
        bruto = ""
    completas = bruto.split("\n")[:-1]           # a última, sem \n, pode estar sendo escrita
    if desde > len(completas):
        desde = 0                                # o registro recomeçou
    eventos = []
    for l in completas[desde:]:
        try:
            d = json.loads(l)
        except ValueError:
            continue
        if isinstance(d, dict):
            eventos.append(d)
    return eventos, len(completas)


def _entregas(pasta):
    """Linhas de ENTREGAS.md (o que cada equipe escreveu) -> [(texto, equipe)]; pula as de 'Testes:'."""
    texto = _ler(pasta / "ENTREGAS.md")
    if not texto:
        return []
    equipe, itens = "", []
    for l in texto.splitlines():
        s = l.strip()
        if s.startswith("#"):
            if re.match(r"^#{2,4}\s", s):
                equipe = re.split(r"\s+[—–-]\s+|\s*\(|:", s.lstrip("#").strip(), maxsplit=1)[0].strip()
            continue
        m = re.match(r"^\s*(?:[-*+]|\d+[.)])\s+(.+)$", l)
        if not m:
            continue
        txt = m.group(1).strip()
        if re.match(r"^(testes?|tests?|testado|tested)\b", _sem_acento(txt).lower()):
            continue
        itens.append((txt, equipe))
    return itens


def _marca(texto):
    return hashlib.sha1(_chave(texto).encode("utf-8")).hexdigest()[:16]


def _commits_novos(pasta, estado):
    """Commits desde a última entrada (commit guardado, última tag ou data). -> ([(hash, assunto, arquivos)], HEAD)."""
    cod, _ = _git(pasta, "rev-parse", "--is-inside-work-tree")
    if cod != 0:
        return [], None
    cod, head = _git(pasta, "rev-parse", "--verify", "HEAD")
    if cod != 0:
        return [], None
    head = head.strip()
    args = ["log", "--no-color", "--relative", "--name-only", "--format=%x1e%H%x1f%s", "-n", "300"]
    ultimo = str(estado.get("commit") or "")
    if ultimo and _git(pasta, "cat-file", "-e", ultimo + "^{commit}")[0] == 0:
        args.append(f"{ultimo}..HEAD")
    else:
        cod, tag = _git(pasta, "describe", "--tags", "--abbrev=0")
        if cod == 0 and tag.strip():
            args.append(f"{tag.strip()}..HEAD")
        elif estado.get("data"):
            args.append(f"--since={estado['data']}")
    cod, saida = _git(pasta, *args, "--", ".")
    if cod != 0:
        return [], head
    commits = []
    for bloco in saida.split("\x1e"):
        linhas = [l for l in bloco.splitlines() if l.strip()]
        if not linhas or "\x1f" not in linhas[0]:
            continue
        h, assunto = linhas[0].split("\x1f", 1)
        commits.append((h, assunto.strip(), [l.strip() for l in linhas[1:]]))
    commits.reverse()                            # do mais antigo para o mais novo
    return commits, head


def _commit_ruido(assunto, arquivos):
    if _ruido_texto(assunto):
        return True
    return bool(arquivos) and all(a.startswith(PASTA_BSPA + "/") or a == "CHANGELOG.md" for a in arquivos)


def changelog(pasta, versao=None, data=None, en=False):
    """5.8.0 (item 3): junta registro + ENTREGAS.md + commits, classifica e põe a seção nova no TOPO do CHANGELOG.md
    (Keep a Changelog). Idempotente (.bspa/changelog.json). Nada novo = 'pulado'."""
    try:
        return _changelog(Path(pasta).resolve(), versao, data, en)
    except Exception as e:      # nunca derruba a entrega
        return _res("aviso", _t(f"changelog não gerado ({type(e).__name__}: {e})",
                                f"changelog not generated ({type(e).__name__}: {e})", en))


def _changelog(pasta, versao, data, en):
    if not pasta.is_dir():
        return _res("pulado", _t("pasta do projeto não encontrada", "project folder not found", en))
    estado = _ler_estado(pasta)
    eventos, n_linhas = _registro_novo(pasta, int(estado.get("registro_linhas") or 0))
    usadas = [x for x in (estado.get("entregas") or []) if isinstance(x, str)]
    commits, head = _commits_novos(pasta, estado)
    arq_cl = pasta / "CHANGELOG.md"
    antigo = _ler(arq_cl) if arq_cl.exists() else None
    if arq_cl.exists() and antigo is None:
        return _res("aviso", _t("CHANGELOG.md grande demais ou ilegível: não mexi", "CHANGELOG.md too big or unreadable: left alone", en))
    vistos = {_chave(m) for m in re.findall(r"^\s*[-*]\s+(.+)$", antigo or "", re.M)}
    itens, participantes = [], []

    def quem(nome):
        nome = NOME_IA.get(str(nome or "").lower(), str(nome or "").strip())
        if nome and nome.lower() != "kit" and nome not in participantes:
            participantes.append(nome)

    def por(texto, cat=None):
        texto = " ".join(str(texto or "").split())
        limpo = _PREFIXO.sub("", texto).strip()
        if _ruido_texto(limpo):
            return
        k = _chave(limpo)
        if not k or k in vistos:
            return
        vistos.add(k)
        limpo = limpo[0].upper() + limpo[1:]
        if len(limpo) > 400:
            limpo = limpo[:397].rstrip() + "..."
        itens.append((cat or _categoria(texto), limpo))

    novas = []
    for txt, equipe in _entregas(pasta):
        m = _marca(txt)
        if m in usadas or m in novas:
            continue
        novas.append(m)
        quem(equipe)
        por(txt)
    tarefas = devolucoes = passagens = 0
    for ev in eventos:
        tipo = ev.get("evento")
        if tipo == "feita":
            tarefas += 1
            quem(ev.get("equipe"))
            txt = ev.get("resumo") or ev.get("titulo") or ev.get("descricao")
            if isinstance(txt, str) and txt.strip():
                por(txt)
        elif tipo == "devolvida":
            devolucoes += 1
            quem(ev.get("equipe"))
            det = str(ev.get("detalhe") or "").strip()
            if det:
                por(_t("Ajuste pedido na revisão: ", "Change asked in review: ", en) + det, "fix")
        elif tipo == "contrato_mudou":
            det = str(ev.get("detalhe") or "").strip()
            if det:
                cat = _categoria(det)
                por(_t("Contrato", "Contract", en) + f" v{ev.get('contrato_versao', '?')}: {det}", cat)
        elif tipo == "passagem":
            passagens += 1
            quem(ev.get("de"))
            quem(ev.get("para"))
        elif tipo in ("fable_entrou", "fable_devolveu"):
            quem("Fable")
    for _h, assunto, arquivos in commits:
        if not _commit_ruido(assunto, arquivos):
            por(assunto)
    ultima_hora = next((e.get("hora") for e in reversed(eventos) if e.get("hora")), estado.get("registro_hora"))
    novo_estado = {"commit": head or estado.get("commit"), "data": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
                   "registro_linhas": n_linhas, "registro_hora": ultima_hora, "entregas": (usadas + novas)[-3000:]}
    arq_estado = pasta / PASTA_BSPA / ARQ_ESTADO_CL
    if not itens:
        if any(novo_estado[k] != estado.get(k) for k in ("commit", "registro_linhas", "entregas")):
            _gravar(arq_estado, json.dumps(novo_estado, ensure_ascii=False, indent=2) + "\n")
        return _res("pulado", _t("nada novo desde a última entrega", "nothing new since the last delivery", en))
    v = versao or _versao_projeto(pasta)
    if v and antigo and re.search(r"^##\s*\[?" + re.escape(str(v)) + r"\]?(\s|$)", antigo, re.M):
        v = None                                 # essa versão já tem seção: o novo entra como "Não lançado"
    rotulo = f"[{v}]" if v else _t("[Não lançado]", "[Unreleased]", en)
    if isinstance(data, (datetime.date, datetime.datetime)):
        data = data.strftime("%Y-%m-%d")
    data = str(data or _hoje())
    linhas = [f"## {rotulo} - {data}", ""]
    achados = []
    for cat in ORDEM:
        its = [t for c, t in itens if c == cat]
        if its:
            titulo = TITULOS[cat][1 if en else 0]
            linhas += [f"### {titulo}", ""] + [f"- {t}" for t in its] + [""]
            achados += [f"{titulo}: {t}" for t in its]
    partes = []
    if participantes:
        partes.append(_t("Participaram: ", "Took part: ", en) + ", ".join(participantes))
    if tarefas:
        partes.append(_t(f"{tarefas} tarefa(s) concluída(s)", f"{tarefas} task(s) done", en))
    if devolucoes:
        partes.append(_t(f"{devolucoes} devolução(ões) na revisão", f"{devolucoes} review hand-back(s)", en))
    if passagens:
        partes.append(_t(f"{passagens} passagem(ns)", f"{passagens} handoff(s)", en))
    if partes:
        linhas += ["_" + " · ".join(partes) + "_", ""]
    if antigo is None:
        cab = [_t("# Changelog", "# Changelog", en), "",
               _t("Todas as mudanças importantes deste projeto ficam neste arquivo.",
                  "All notable changes to this project are documented in this file.", en), "",
               _t("O formato segue o [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/).",
                  "The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).", en), ""]
        novo = "\n".join(cab + linhas)
    else:
        nl = _nl(antigo)
        secao = nl.join(linhas)
        m = re.search(r"^## ", antigo, re.M)
        if m:
            novo = antigo[:m.start()] + secao + nl + antigo[m.start():]
        else:
            novo = antigo + ("" if antigo.endswith("\n") or not antigo else nl) + nl + secao
    _gravar(arq_cl, novo)
    _gravar(arq_estado, json.dumps(novo_estado, ensure_ascii=False, indent=2) + "\n")
    return _res("passou", _t(f"{len(itens)} item(ns) em {rotulo}", f"{len(itens)} item(s) in {rotulo}", en), achados,
                "CHANGELOG.md", versao=rotulo.strip("[]"), data=data, itens=len(itens), participantes=participantes,
                secao="\n".join(linhas))


# ---- 2) DOCS ------------------------------------------------------------------------------------------------------
def _ultima_secao(pasta):
    """Última seção do CHANGELOG.md: {'versao', 'data', 'linhas', 'adicionados': [(nº linha, texto)]} ou None."""
    t = _ler(pasta / "CHANGELOG.md")
    if not t:
        return None
    linhas = t.splitlines()
    ini = next((i for i, l in enumerate(linhas) if l.startswith("## ")), None)
    if ini is None:
        return None
    m = re.match(r"^##\s*\[?([^\]]+?)\]?\s*(?:-\s*(\S+))?\s*$", linhas[ini])
    versao, data = (m.group(1).strip(), m.group(2) or "") if m else (linhas[ini][3:].strip(), "")
    itens, adic, cat = [], [], ""
    for i in range(ini + 1, len(linhas)):
        l = linhas[i]
        if l.startswith("## "):
            break
        if l.startswith("### "):
            cat = l[4:].strip()
            continue
        mm = re.match(r"^\s*[-*]\s+(.+)$", l)
        if mm:
            itens.append(mm.group(1).strip())
            if cat in ("Adicionado", "Added"):
                adic.append((i + 1, mm.group(1).strip()))
    return {"versao": versao, "data": data, "linhas": itens, "adicionados": adic}


def _aplicar_bloco(texto, linhas_bloco):
    """Troca só o que está entre os marcadores; sem marcadores, acrescenta no fim. Marcador pela metade -> None."""
    nl = _nl(texto)
    bloco = nl.join(linhas_bloco)
    i = texto.find(INICIO)
    j = texto.find(FIM, i + len(INICIO)) if i >= 0 else -1
    if i >= 0 and j >= 0:
        return texto[:i] + bloco + texto[j + len(FIM):]
    if i >= 0 or FIM in texto:
        return None
    if not texto:
        return bloco + nl
    return texto + ("" if texto.endswith("\n") else nl) + nl + bloco + nl


def _fora_do_bloco(texto):
    """[(nº linha, linha)] fora do bloco bspa."""
    out, dentro = [], False
    for n, l in enumerate(texto.splitlines(), 1):
        if INICIO in l:
            dentro = True
        if not dentro:
            out.append((n, l))
        if FIM in l:
            dentro = False
    return out


def _bloco_readme(cmds, pastas, ultima, en):
    L = [INICIO, _t("## Situação do projeto", "## Project status", en), "",
         _t("_Bloco atualizado pela BSPA a cada entrega. O texto fora dele é seu e não é mexido._",
            "_Block updated by BSPA on every delivery. The text outside it is yours and is never touched._", en), ""]
    if ultima:
        L += [f"**{_t('Última entrega', 'Last delivery', en)}:** {ultima['versao']}"
              + (f" ({ultima['data']})" if ultima["data"] else ""), ""]
        if ultima["linhas"]:
            L += [_t("### O que mudou", "### What changed", en), ""] + [f"- {x}" for x in ultima["linhas"][:15]]
            if len(ultima["linhas"]) > 15:
                L.append(_t(f"- e mais {len(ultima['linhas']) - 15} (veja o CHANGELOG.md)",
                            f"- and {len(ultima['linhas']) - 15} more (see CHANGELOG.md)", en))
            L.append("")
    if cmds["rodar"]:
        rodar = [(_t("abra o index.html no navegador", "open index.html in the browser", en) if c == "index.html" else c)
                 for c in cmds["rodar"]]
        L += [_t("### Como rodar", "### How to run", en), "", "```", *rodar, "```", ""]
    testar = cmds["testar"] + cmds["lint"] + cmds["pronto"]
    if testar:
        L += [_t("### Como testar", "### How to test", en), "", "```", *testar, "```", ""]
    if pastas:
        L += [_t("### Estrutura", "### Structure", en), ""] + [f"- `{p}/`" for p in pastas[:40]] + [""]
    L.append(FIM)
    return L


def _bloco_regras(cmds, pastas, en):
    L = [INICIO, _t("## Comandos do projeto (BSPA)", "## Project commands (BSPA)", en), ""]
    for rot, lista in ((_t("Testar", "Test", en), cmds["testar"] + cmds["pronto"]), ("Lint", cmds["lint"]),
                       (_t("Rodar", "Run", en), [c for c in cmds["rodar"] if c != "index.html"])):
        for c in lista:
            L.append(f"- {rot}: `{c}`")
    if pastas:
        L += ["", _t("Pastas de 1º nível: ", "Top-level folders: ", en) + ", ".join(f"`{p}/`" for p in pastas[:40])]
    L.append(FIM)
    return L


def _arvore(pasta, en):
    """Árvore resumida (2 níveis) para docs/ESTRUTURA.md."""
    dirs, arqs = _listar(pasta)
    L = []
    for d in dirs:
        L.append(f"{d}/")
        sub_d, sub_a = _listar(pasta / d)
        filhos = [f"{x}/" for x in sub_d] + [x for x in sub_a if not (d == "docs" and x == "ESTRUTURA.md")]
        L += [f"  {x}" for x in filhos[:15]]
        if len(filhos) > 15:
            L.append(f"  ... (+{len(filhos) - 15})")
    L += arqs
    if len(L) > 150:
        L = L[:150] + ["..."]
    return [INICIO, _t("## Árvore (resumida)", "## Tree (summary)", en), "", "```", *L, "```", FIM]


def _readmes(pasta, en):
    """[(arquivo, en do arquivo)]: README.md, README.pt-BR.md, README.en.md (o que existir)."""
    try:
        nomes = {p.name.lower(): p for p in pasta.iterdir() if p.is_file()}
    except OSError:
        return []
    base, pt_br, ing = nomes.get("readme.md"), nomes.get("readme.pt-br.md"), nomes.get("readme.en.md")
    out = []
    if base:
        out.append((base, True if pt_br else (False if ing else en)))
    if pt_br:
        out.append((pt_br, False))
    if ing:
        out.append((ing, True))
    return out


_EXT = r"\.(py|js|mjs|cjs|ts|tsx|jsx|json|md|html|htm|css|scss|toml|ya?ml|sh|ps1|bat|cmd|txt|cfg|ini|sql|go|rs|java|rb|php|vue|svelte)$"
_NAO_ARQ = {"node.js", "next.js", "vue.js", "react.js", "express.js", "nuxt.js", "three.js", "d3.js", "chart.js"}
_FONTES = {".py", ".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx", ".go", ".rb", ".php", ".java", ".vue", ".svelte"}


def _parece_caminho(w):
    w = w.strip().strip("'\"").rstrip(".,;:)")
    w = re.sub(r":\d+$", "", w)
    if not w or "://" in w or w.startswith(("-", "~", "/", "\\", "$", "#", "@")) or re.match(r"^[A-Za-z]:", w):
        return None
    if re.search(r"[*?<>{}|$%]", w) or not re.search(r"[A-Za-z]", w) or w.lower() in _NAO_ARQ:
        return None
    if w.startswith("./"):
        w = w[2:]
    primeiro = w.split("/")[0]
    if primeiro in IGNORAR or primeiro == ".github" and "workflows" not in w:
        return None
    if "/" in w or re.search(_EXT, w, re.I):
        return w
    return None


def _indice_fontes(pasta):
    partes, total = [], 0
    for rel in _varrer(pasta, 3000):
        if rel.suffix.lower() in _FONTES:
            t = _ler(pasta / rel)
            if t:
                partes.append(t)
                total += len(t)
                if total > 20 * MAX_ARQ:
                    break
    return "\n".join(partes)


def _pendencias(pasta, en):
    """O que o script não sabe corrigir: trechos do README (fora do bloco) que citam arquivo, comando ou rota que não
    existe mais ou versão antiga, e novidades do changelog sem menção na documentação."""
    pend = []
    scripts = _scripts_npm(pasta)
    atual = _versao_projeto(pasta)
    tupla = lambda v: tuple(int(x) for x in re.findall(r"\d+", v)[:3])     # noqa: E731
    fontes = [None]

    def add(arq, n, linha, motivo):
        item = {"arquivo": _rel(pasta, arq), "linha": n, "trecho": linha.strip()[:200], "motivo": motivo}
        if item not in pend:
            pend.append(item)

    for arq, _en in _readmes(pasta, en):
        texto = _ler(arq)
        if texto is None:
            continue
        for n, l in _fora_do_bloco(texto):
            candidatos = []
            for trecho in re.findall(r"`([^`]+)`", l):
                candidatos += trecho.split()
            candidatos += [x.split("#")[0] for x in re.findall(r"\]\(([^)\s]+)", l)]
            candidatos += re.findall(r"\bpython3?\s+(\S+\.py)\b", l)
            for c in candidatos:
                w = _parece_caminho(c.replace("%20", " "))
                if w and not (pasta / w).exists() and not (arq.parent / w).exists():
                    add(arq, n, l, _t(f"cita o arquivo `{w}`, que não existe mais", f"mentions the file `{w}`, which no longer exists", en))
            if scripts is not None:
                for s in re.findall(r"\bnpm\s+run\s+([\w:.-]+)", l) + re.findall(r"\bnpm\s+(test|start)\b", l):
                    if not _npm_tem(scripts, s):
                        add(arq, n, l, _t(f"cita o comando `npm {'run ' if s not in ('test', 'start') else ''}{s}`, que não existe "
                                          "no package.json", f"mentions `npm {'run ' if s not in ('test', 'start') else ''}{s}`, "
                                          "which is not in package.json", en))
            for rota in re.findall(r"`(/[A-Za-z][\w\-/:{}]*)`", l):
                if re.match(r"^/(usr|etc|home|tmp|var|opt|bin|mnt|dev|proc)\b", rota):
                    continue
                if fontes[0] is None:
                    fontes[0] = _indice_fontes(pasta)
                base = re.split(r"[:{]", rota)[0].rstrip("/") or rota
                if fontes[0] and base not in fontes[0]:
                    add(arq, n, l, _t(f"cita a rota `{rota}`, que não aparece no código", f"mentions the route `{rota}`, which is not in the code", en))
            if atual and tupla(atual):
                for v in re.findall(r"(?:\bv|\bvers[aã]o\s*:?\s*v?|\bversion\s*:?\s*v?)(\d+\.\d+\.\d+)\b", l, re.I):
                    if tupla(v) < tupla(atual):
                        add(arq, n, l, _t(f"cita a versão {v}; a atual é {atual}", f"mentions version {v}; current is {atual}", en))
    ultima = _ultima_secao(pasta)
    if ultima and ultima["adicionados"]:
        docs = []
        for arq, _en in _readmes(pasta, en):
            docs += [l for _n, l in _fora_do_bloco(_ler(arq) or "")]
        for nome in ("CLAUDE.md", "AGENTS.md"):
            docs += [l for _n, l in _fora_do_bloco(_ler(pasta / nome) or "")]
        if (pasta / "docs").is_dir():
            for rel in _varrer(pasta / "docs", 500):
                if rel.suffix.lower() == ".md":
                    docs += [l for _n, l in _fora_do_bloco(_ler(pasta / "docs" / rel) or "")]
        todo = "\n".join(docs).lower()
        for n, txt in ultima["adicionados"]:
            toks = []
            for c in re.findall(r"`([^`]+)`", txt) + re.findall(r"[\w./-]+", txt):
                w = _parece_caminho(c.rstrip(":"))
                if w and (pasta / w).exists() and w not in toks:
                    toks.append(w)
            if toks and not any(t.lower() in todo or Path(t).name.lower() in todo for t in toks):
                add(pasta / "CHANGELOG.md", n, txt, _t("novidade sem menção na documentação", "new feature not mentioned in the docs", en))
    return pend


def _texto_tarefa(pend, ultima, en):
    if not pend:
        return ""
    L = [_t("# Tarefa de docs (BSPA 5.8.0)", "# Docs task (BSPA 5.8.0)", en), "",
         _t("Para: equipe de docs (uma equipe já aberta ou um modelo barato). Atualize SÓ os trechos abaixo, no estilo do "
            "texto que já existe. Não mexa em código nem no bloco entre `<!-- bspa:inicio -->` e `<!-- bspa:fim -->` "
            "(ele é gerado por script).",
            "For: docs team (a team already open or a cheap model). Update ONLY the parts below, in the style of the "
            "existing text. Do not touch code or the block between `<!-- bspa:inicio -->` and `<!-- bspa:fim -->` "
            "(it is generated by script).", en), ""]
    if ultima and ultima["linhas"]:
        L += [_t(f"## O que mudou ({ultima['versao']})", f"## What changed ({ultima['versao']})", en), ""]
        L += [f"- {x}" for x in ultima["linhas"][:20]] + [""]
    L += [_t("## Trechos para revisar", "## Parts to review", en), ""]
    for i, p in enumerate(pend[:40], 1):
        L.append(f"{i}. `{p['arquivo']}`, " + _t("linha", "line", en) + f" {p['linha']}: {p['motivo']}.")
        L.append(f"   > {p['trecho']}")
    L += ["", _t("Ao terminar, escreva uma linha em ENTREGAS.md dizendo o que atualizou.",
                 "When done, write one line in ENTREGAS.md saying what you updated.", en), ""]
    return "\n".join(L)


def tarefa_docs(pasta, en=False):
    """5.8.0: tarefa curta para IA com os trechos de docs que o script não resolve ('' se a documentação está em dia)."""
    try:
        pasta = Path(pasta).resolve()
        return _texto_tarefa(_pendencias(pasta, en), _ultima_secao(pasta), en)
    except Exception:
        return ""


def docs(pasta, en=False):
    """5.8.0 (item 4): bloco marcado no README, nas regras do projeto (CLAUDE.md/AGENTS.md/.cursor) e docs/ESTRUTURA.md;
    pendências que exigem texto viram .bspa/docs-pendentes.md. Nunca reescreve o texto da pessoa."""
    try:
        return _docs(Path(pasta).resolve(), en)
    except Exception as e:
        return _res("aviso", _t(f"docs não atualizadas ({type(e).__name__}: {e})", f"docs not updated ({type(e).__name__}: {e})", en),
                    mudados=[], pendencias=[], tarefa="")


def _docs(pasta, en):
    if not pasta.is_dir():
        return _res("pulado", _t("pasta do projeto não encontrada", "project folder not found", en), mudados=[], pendencias=[], tarefa="")
    cmds = _comandos(pasta)
    pastas, _a = _listar(pasta)
    ultima = _ultima_secao(pasta)
    mudados, achados = [], []

    def aplicar(arq, linhas, novo_cab=None):
        antigo = _ler(arq) if arq.exists() else None
        if arq.exists() and antigo is None:
            achados.append(_t(f"{_rel(pasta, arq)}: grande demais ou binário, não mexi", f"{_rel(pasta, arq)}: too big or binary, left alone", en))
            return
        base = antigo if antigo is not None else (novo_cab or "")
        novo = _aplicar_bloco(base, linhas)
        if novo is None:
            achados.append(_t(f"{_rel(pasta, arq)}: marcador bspa pela metade, não mexi", f"{_rel(pasta, arq)}: half a bspa marker, left alone", en))
            return
        if novo != antigo:
            _gravar(arq, novo)
            mudados.append(_rel(pasta, arq))

    readmes = _readmes(pasta, en)
    if not readmes:
        aplicar(pasta / "README.md", _bloco_readme(cmds, pastas, ultima, en), f"# {pasta.name}\n\n")
    for arq, en_arq in readmes:
        aplicar(arq, _bloco_readme(cmds, pastas, _ultima_secao(pasta), en_arq))
    regras = [pasta / n for n in ("CLAUDE.md", "AGENTS.md", ".cursorrules") if (pasta / n).is_file()]
    cursor = pasta / ".cursor" / "rules"
    if cursor.is_file():
        regras.append(cursor)
    elif cursor.is_dir():
        regras.append(cursor / "bspa.mdc")      # pasta de regras do Cursor: o bloco vai num arquivo próprio
    for arq in regras:
        cab = "---\ndescription: BSPA\nalwaysApply: true\n---\n\n" if arq.name == "bspa.mdc" else ""
        aplicar(arq, _bloco_regras(cmds, pastas, en), cab)
    if (pasta / "docs").is_dir():
        aplicar(pasta / "docs" / "ESTRUTURA.md", _arvore(pasta, en),
                _t("# Estrutura do projeto\n\n", "# Project structure\n\n", en))
    pend = _pendencias(pasta, en)
    arq_t = pasta / PASTA_BSPA / ARQ_DOCS_PEND
    if pend:
        texto = _texto_tarefa(pend, _ultima_secao(pasta), en)
        if _ler(arq_t) != texto:
            _gravar(arq_t, texto)
    elif arq_t.exists():
        try:
            arq_t.unlink()                        # arquivo do próprio kit: some quando a doc fica em dia
        except OSError:
            pass
    rel_t = f"{PASTA_BSPA}/{ARQ_DOCS_PEND}" if pend else ""
    achados += [f"{p['arquivo']}:{p['linha']}: {p['motivo']}" for p in pend]
    if pend:
        motivo = _t(f"{len(mudados)} arquivo(s) atualizado(s); {len(pend)} trecho(s) para a equipe de docs",
                    f"{len(mudados)} file(s) updated; {len(pend)} part(s) for the docs team", en)
        sit = "aviso"
    else:
        motivo = (_t(f"{len(mudados)} arquivo(s) atualizado(s)", f"{len(mudados)} file(s) updated", en) if mudados
                  else _t("documentação já em dia", "docs already up to date", en))
        sit = "passou"
    return _res(sit, motivo, achados, rel_t, mudados=mudados, pendencias=pend, tarefa=rel_t)


# ---- 3) CI --------------------------------------------------------------------------------------------------------
_RX_TESTE_WF = re.compile(r"\b(npm|yarn|pnpm)\s+(run\s+)?test\b|\bpytest\b|\bunittest\b|\btox\b|\bnox\b|\bgo\s+test\b"
                          r"|\bcargo\s+test\b|\bmake\s+test\b|\bmvn\b[^\n]*\btest\b|\bgradlew?\s+test\b")


def _y(s):
    """Escalar YAML: simples quando seguro, senão entre aspas simples."""
    s = str(s)
    if re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_ ./=+-]*", s) and not s.endswith(" "):
        return s
    return "'" + s.replace("'", "''") + "'"


def _versao_node(pasta):
    n = _ler(pasta / ".nvmrc")
    if n and n.strip():
        return n.strip().splitlines()[0].lstrip("v").strip().replace("'", "")
    pj = _json(pasta / "package.json")
    eng = (pj or {}).get("engines") if isinstance(pj, dict) else None
    if isinstance(eng, dict) and isinstance(eng.get("node"), str):
        m = re.search(r"\d+", eng["node"])
        if m:
            return m.group(0)
    return "20"


def _versao_python(pasta):
    v = _ler(pasta / ".python-version")
    if v and v.strip():
        return v.strip().splitlines()[0].strip().replace("'", "")
    py = _ler(pasta / "pyproject.toml") or ""
    m = re.search(r"""requires-python\s*=\s*["'][^"'\d]*(\d+\.\d+)""", py)
    if m:
        return m.group(1)
    return "3.12"


def _bspa_no_gitignore(pasta):
    t = _ler(pasta / ".gitignore") or ""
    return any(l.strip() in (".bspa", ".bspa/", "/.bspa", "/.bspa/", ".bspa/*", "/.bspa/*", ".bspa/**")
               for l in t.splitlines())


def _passos_node(pasta, cmds):
    lock = (pasta / "package-lock.json").exists() or (pasta / "npm-shrinkwrap.json").exists()
    p = ["      - uses: actions/setup-node@v4", "        with:", f"          node-version: '{_versao_node(pasta)}'"]
    if lock:
        p.append("          cache: npm")
    p.append(f"      - run: {'npm ci' if lock else 'npm install'}")
    return p


def _passos_python(pasta, tipo):
    p = ["      - uses: actions/setup-python@v5", "        with:", f"          python-version: '{_versao_python(pasta)}'",
         "      - run: python -m pip install --upgrade pip"]
    reqs = [n for n in ("requirements.txt", "requirements-dev.txt") if (pasta / n).exists()]
    for r in reqs:
        p.append(f"      - run: pip install -r {_y(r)}")
    if tipo == "pytest" and not any("pytest" in (_ler(pasta / r) or "").lower() for r in reqs):
        p.append("      - run: pip install pytest")
    return p


def _gerar_workflow(pasta, en=False):
    """-> (texto do YAML, comandos, jobs) ou (None, [], []) se não há o que testar."""
    scripts = _scripts_npm(pasta)
    node_cmds = []
    if scripts is not None:
        if _npm_tem(scripts, "test"):
            node_cmds.append("npm test")
        if _npm_tem(scripts, "lint"):
            node_cmds.append("npm run lint")
    tipo, py_cmd = _testes_python(pasta) if _tem_python(pasta) else (None, "")
    pronto = [] if _bspa_no_gitignore(pasta) else _comandos_pronto(pasta)
    if not node_cmds and not py_cmd and not pronto:
        return None, [], []
    L = [MARCA_CI + _t(" (gerado pela BSPA 5.8.0; apague esta linha para editar à mão e a BSPA não mexe mais)",
                       " (generated by BSPA 5.8.0; delete this line to edit by hand and BSPA leaves it alone)", en),
         "name: BSPA testes", "", "on:", "  push:", "  pull_request:", "", "permissions:", "  contents: read", "",
         "jobs:"]
    jobs, comandos = [], []
    if node_cmds:
        jobs.append("node")
        L += ["  node:", "    runs-on: ubuntu-latest", "    steps:", "      - uses: actions/checkout@v4"]
        L += _passos_node(pasta, node_cmds)
        for c in node_cmds:
            L.append(f"      - run: {_y(c)}")
        comandos += node_cmds
    if py_cmd:
        jobs.append("python")
        L += ["  python:", "    runs-on: ubuntu-latest", "    steps:", "      - uses: actions/checkout@v4"]
        L += _passos_python(pasta, tipo)
        L.append(f"      - run: {_y(py_cmd)}")
        comandos.append(py_cmd)
    if pronto:
        jobs.append("prontos")
        L += ["  prontos:", "    runs-on: ubuntu-latest", "    steps:", "      - uses: actions/checkout@v4"]
        if scripts is not None:
            L += _passos_node(pasta, node_cmds)
        if _tem_python(pasta) or any(c.startswith("python") for c in pronto):
            L += _passos_python(pasta, tipo)
        for c in pronto:
            L.append(f"      - run: {_y(c)}")
        comandos += pronto
    return "\n".join(L) + "\n", comandos, jobs


def ci(pasta, en=False):
    """5.8.0 (item 10): gera .github/workflows/bspa-testes.yml (Node/Python/testes de pronto). Não sobrescreve workflow
    de testes que já existe nem o que a pessoa editou; sem nada para testar = 'pulado'."""
    try:
        return _ci(Path(pasta).resolve(), en)
    except Exception as e:
        return _res("aviso", _t(f"CI não gerado ({type(e).__name__}: {e})", f"CI not generated ({type(e).__name__}: {e})", en))


def _ci(pasta, en):
    if not pasta.is_dir():
        return _res("pulado", _t("pasta do projeto não encontrada", "project folder not found", en))
    wf = pasta / ".github" / "workflows"
    alvo = pasta / ARQ_CI
    if wf.is_dir():
        for f in sorted(wf.iterdir()):
            if f.suffix.lower() in (".yml", ".yaml") and f.name != alvo.name and _RX_TESTE_WF.search(_ler(f) or ""):
                return _res("pulado", _t(f"o projeto já tem workflow de testes ({_rel(pasta, f)})",
                                         f"the project already has a test workflow ({_rel(pasta, f)})", en), arquivo="")
    antigo = _ler(alvo) if alvo.exists() else None
    if alvo.exists() and not (antigo or "").startswith(MARCA_CI):
        return _res("pulado", _t(f"{ARQ_CI} foi editado pela pessoa: não mexi", f"{ARQ_CI} was edited by hand: left alone", en),
                    arquivo="")
    texto, comandos, jobs = _gerar_workflow(pasta, en)
    if texto is None:
        return _res("pulado", _t("nenhum comando de teste encontrado no projeto", "no test command found in the project", en),
                    arquivo="")
    if antigo is not None:
        texto = texto.replace("\n", _nl(antigo))
    if texto == antigo:
        return _res("passou", _t("workflow de testes já em dia", "test workflow already up to date", en), comandos, ARQ_CI,
                    arquivo=ARQ_CI, comandos=comandos, jobs=jobs)
    _gravar(alvo, texto)
    return _res("passou", _t(f"workflow gerado ({', '.join(jobs)})", f"workflow generated ({', '.join(jobs)})", en),
                comandos, ARQ_CI, arquivo=ARQ_CI, comandos=comandos, jobs=jobs)


# ---- 4) resumo e ordem da entrega ---------------------------------------------------------------------------------
def resumo(resultados, en=False):
    """5.8.0: {'changelog': r1, 'docs': r2, 'ci': r3} -> bloco curto, uma linha por passo."""
    try:
        rot = {"passou": _t("feito", "done", en), "aviso": _t("feito, com pontos para revisar", "done, with points to review", en),
               "pulado": _t("pulado", "skipped", en), "falhou": _t("não feito", "not done", en)}
        linhas = []
        for k, nome in (("changelog", "Changelog"), ("docs", "Docs"), ("ci", "CI (GitHub Actions)")):
            r = (resultados or {}).get(k)
            if not isinstance(r, dict):
                continue
            sit = r.get("situacao", "")
            linhas.append(f"- {nome}: {rot.get(sit, sit)}" + (f" ({r['motivo']})" if r.get("motivo") else ""))
        return "\n".join(linhas)
    except Exception:
        return ""


def entrega(pasta, versao=None, data=None, en=False, com_ci=True):
    """5.8.0: roda na ordem changelog -> docs -> CI e devolve os três resultados + o resumo."""
    r = {"changelog": changelog(pasta, versao=versao, data=data, en=en), "docs": docs(pasta, en=en)}
    if com_ci:
        r["ci"] = ci(pasta, en=en)
    r["resumo"] = resumo(r, en=en)
    return r
