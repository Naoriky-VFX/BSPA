#!/usr/bin/env python3
"""BSPA 5.8.0 (módulo M2): testes de pronto (TDD, item 1), lint/format (item 2) e complexidade (item 9).
Só biblioteca padrão, sem IA e sem cota. Ferramenta externa só se já existir. O bspa.py chama e registra o resultado;
este módulo nunca grava no registro. Toda função pública devolve um dicionário e nunca levanta exceção."""
import ast
import datetime
import difflib
import fnmatch
import functools
import hashlib
import json
import itertools
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

PASTA_BSPA = ".bspa"
PASTA_TESTES = ".bspa/testes-pronto"
PASTA_GARANTIR = ".bspa/garantir"
IGNORAR = {".git", "node_modules", ".venv", "venv", "__pycache__", "dist", "build", ".bspa",
           ".ruff_cache", ".pytest_cache", ".mypy_cache"}
MAX_BYTES = 1024 * 1024
MAX_LINHAS_SAIDA = 60
MAX_PROBLEMAS = 50
EXT_PY = (".py", ".pyw")
EXT_JS = (".js", ".jsx", ".mjs", ".cjs", ".ts", ".tsx")
EXT_GO = (".go",)
EXT_RS = (".rs",)
EXT_OUTRAS = (".java", ".c", ".h", ".cpp", ".hpp", ".cc", ".cs", ".kt", ".swift", ".php", ".scala", ".dart")
NOME_LING = {"python": "Python", "js": "JavaScript/TypeScript", "go": "Go", "rust": "Rust"}
LIDERES = ("lider", "líder", "leader", "claude")
# 5.8.0: regras do ruff/flake8 que são erro real (sintaxe, nome indefinido, comparação inválida), não estilo
GRAVES = ("E9", "F63", "F7", "F82")
# 14ª auditoria (B7): a dica das recusas usa o nome do Python que roda o kit (python3 onde só existe python3)
PY_DICA = Path(sys.executable).stem.lower() or "python"
# 14ª (M5, B1): comando do teste com quebra de linha ou maior que o limite do cmd do Windows não roda inteiro
MAX_COMANDO = 8000
# 14ª (B2): subcomandos de npm/yarn/pnpm que instalam ou baixam (o teste só roda; nunca instala)
_INSTALA = {"install", "i", "ci", "add", "exec", "x", "dlx", "init", "create", "it", "install-test", "cit",
            "install-ci-test", "clean-install", "update", "up", "upgrade", "rebuild"}
_RODA = {"run", "run-script", "test", "t", "tst", "start"}


# ---------------------------------------------------------------- utilidades comuns

def _t(pt, en, en_flag=False):
    """Texto em português ou inglês (o kit usa tr; aqui o módulo decide pelo en=)."""
    return en if en_flag else pt


def _res(situacao, motivo, achados=None, relatorio="", **extra):
    """Dicionário padrão da 5.8.0."""
    d = {"situacao": situacao, "motivo": motivo, "achados": list(achados or []), "relatorio": relatorio}
    d.update(extra)
    return d


def _seguro(padrao):
    """Funções públicas nunca levantam exceção: erro interno vira 'aviso' (registra e segue)."""
    def deco(fn):
        @functools.wraps(fn)
        def envolve(*a, **kw):
            try:
                return fn(*a, **kw)
            except Exception as exc:  # noqa: BLE001 — regra da 5.8.0: nada sobe para quem chama
                if callable(padrao):
                    return padrao(exc, kw.get("en", False))
                return padrao
        return envolve
    return deco


def _erro_interno(exc, en=False):
    return _res("aviso", _t(f"erro interno do módulo de pronto: {exc}", f"internal error in the done module: {exc}", en),
                erro_interno=True)


def _agora():
    return datetime.datetime.now().isoformat(timespec="seconds")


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
    """Grava numa cópia com o PID no nome e troca no fim (igual ao kit): queda no meio não estraga o arquivo."""
    _trocar_atomico(arq, lambda f: f.write(texto.replace("\r\n", "\n")))


def _gravar_json(arq, dados):
    _gravar_atomico(arq, json.dumps(dados, ensure_ascii=False, indent=2) + "\n")


def _rel_norm(rel):
    rel = str(rel).replace("\\", "/").strip()
    while rel.startswith("./"):
        rel = rel[2:]
    return rel.lower() if os.name == "nt" else rel


def _casa(rel, item):
    """Mesma regra do kit: o caminho está dentro do item da área (pasta/, arquivo ou curinga *)?"""
    rel, item = _rel_norm(rel), _rel_norm(item).rstrip("/")
    if item in ("", "."):
        return True
    if any(c in item for c in "*?["):
        return fnmatch.fnmatch(rel, item) or fnmatch.fnmatch(rel, item + "/*")
    return rel == item or rel.startswith(item + "/")


def _na_area(rel, lista):
    """Mesma regra do kit: item com '!' na frente é exclusão."""
    lista = list(lista or [])
    pos = [i for i in lista if not str(i).startswith("!")]
    neg = [str(i)[1:] for i in lista if str(i).startswith("!")]
    return any(_casa(rel, item) for item in pos) and not any(_casa(rel, n) for n in neg)


def _areas_contrato(pasta):
    """Áreas do contrato (.bspa/contrato.json) para dizer a equipe dona de um achado; {} se não houver."""
    try:
        dados = json.loads((Path(pasta) / PASTA_BSPA / "contrato.json").read_text(encoding="utf-8-sig"))
        areas = dados.get("areas")
        return {k: v for k, v in areas.items() if isinstance(v, list)} if isinstance(areas, dict) else {}
    except (OSError, ValueError, AttributeError):
        return {}


def _equipe_de(rel, areas):
    donas = [e for e, lista in areas.items() if _na_area(rel, lista)]
    fora_lider = [e for e in donas if e != "claude"]
    return (fora_lider or donas or [""])[0]


def _sha256(arq):
    try:
        h = hashlib.sha256()
        with open(arq, "rb") as f:
            for bloco in iter(lambda: f.read(65536), b""):
                h.update(bloco)
        return h.hexdigest()
    except OSError:
        return None


def _rel_seguro(pasta, rel):
    """Caminho relativo dentro da pasta (posix) ou None se sair dela."""
    try:
        base = Path(pasta).resolve()
        alvo = (base / str(rel).replace("\\", "/")).resolve()
        return alvo.relative_to(base).as_posix()
    except (ValueError, OSError):
        return None


def _binario(arq):
    try:
        with open(arq, "rb") as f:
            return b"\0" in f.read(4096)
    except OSError:
        return True


def _varrer(pasta, exts=None):
    """Arquivos do projeto (relativos, posix), sem pastas ignoradas, binários e arquivos > 1 MB."""
    base = Path(pasta)
    saida = []
    for raiz, dirs, nomes in os.walk(base):
        dirs[:] = sorted(d for d in dirs if d not in IGNORAR)
        for nome in sorted(nomes):
            if exts is not None and not nome.lower().endswith(tuple(exts)):
                continue
            arq = Path(raiz) / nome
            try:
                if not arq.is_file() or arq.stat().st_size > MAX_BYTES:
                    continue
            except OSError:
                continue
            if _binario(arq):
                continue
            saida.append(arq.relative_to(base).as_posix())
    return saida


def _linguagem(rel):
    r = rel.lower()
    if r.endswith(EXT_PY):
        return "python"
    if r.endswith(EXT_JS):
        return "js"
    if r.endswith(EXT_GO):
        return "go"
    if r.endswith(EXT_RS):
        return "rust"
    if r.endswith(EXT_OUTRAS):
        return "outras"
    return ""


def _filtrar_saida(texto, maximo=MAX_LINHAS_SAIDA):
    """Fim da saída, sem cores de terminal e sem linhas vazias repetidas (no máx. ~60 linhas)."""
    texto = re.sub(r"\x1b\[[0-9;?]*[A-Za-z]", "", texto or "")
    linhas = []
    for l in texto.splitlines():
        l = l.split("\r")[-1].rstrip()
        if not l and (not linhas or not linhas[-1]):
            continue
        linhas.append(l[:400])
    while linhas and not linhas[-1]:
        linhas.pop()
    return linhas[-maximo:]


def _matar(p):
    """Derruba o processo e os filhos (timeout)."""
    try:
        if os.name == "nt":
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(p.pid)], stdin=subprocess.DEVNULL,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=15,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        else:
            import signal
            os.killpg(p.pid, signal.SIGKILL)
    except (OSError, subprocess.SubprocessError):
        pass
    try:
        p.kill()
    except OSError:
        pass
    try:
        p.wait(timeout=5)
    except subprocess.SubprocessError:
        pass


def _ler_tmp(f):
    """Lê a saída (fim, até 2 MB). UTF-8; se não for, a página de código do console do Windows (cmd em português)."""
    f.flush()
    f.seek(0, os.SEEK_END)
    tam = f.tell()
    f.seek(max(0, tam - 2 * MAX_BYTES))
    dados = f.read()
    try:
        return dados.decode("utf-8")
    except UnicodeDecodeError:
        pass
    if os.name == "nt":
        try:
            import ctypes
            return dados.decode(f"cp{ctypes.windll.kernel32.GetOEMCP()}", errors="replace")
        except (AttributeError, LookupError, OSError):
            pass
    return dados.decode("utf-8", errors="replace")


# comandos embutidos do shell do sistema (cmd no Windows, sh nos outros): não são programa a procurar no PATH
_EMBUTIDOS_SHELL = {"echo", "exit", "set", "cd", "chdir", "dir", "type", "call", "if", "for", "copy", "del", "erase", "ver",
                    "rem", "cmd", "start", "pushd", "popd", "setlocal", "endlocal", "md", "mkdir", "rd", "rmdir", "move",
                    "ren", "rename", "cls", "title", "path"} if os.name == "nt" else \
                   {"echo", "exit", "set", "cd", "type", "true", "false", "test", "[", "export", "source", ":", ".",
                    "pushd", "popd", "command"}


def _existe_comando(token, pasta):
    """O primeiro token do comando existe (embutido do shell, caminho ou PATH)?"""
    if not token or "=" in token or "%" in token or "$" in token:
        return True
    if token.lower() in _EMBUTIDOS_SHELL:
        return True
    if os.path.dirname(token) or token.startswith("."):
        return os.path.exists(token) or os.path.exists(os.path.join(str(pasta), token)) or bool(
            shutil.which(os.path.join(str(pasta), token)))
    return bool(shutil.which(token)) or bool(shutil.which(token, path=str(pasta)))


def ambiente_sem_cache(base=None):
    """5.8.0 (M3 da 9ª auditoria): variáveis que impedem as ferramentas de teste/lint de gravar cache no projeto
    (__pycache__, .pytest_cache, .ruff_cache). Soma ao PYTEST_ADDOPTS que já houver."""
    base = os.environ if base is None else base
    addopts = str(base.get("PYTEST_ADDOPTS") or "")
    if "no:cacheprovider" not in addopts:
        addopts = (addopts + " -p no:cacheprovider").strip()
    return {"PYTHONDONTWRITEBYTECODE": "1", "PYTEST_ADDOPTS": addopts, "RUFF_NO_CACHE": "true"}


def _executar(cmd, pasta, timeout, modo_teste=False, caminhos=()):
    """5.8.0: roda um comando sem janela e sem entrada (texto = linha do shell do sistema: cmd no Windows, sh nos
    outros; lista = argv). Devolve (codigo, saida, erro, problema), problema = '' | 'nao_encontrado' | 'timeout' |
    texto do erro. A saída vai para arquivo temporário: filho preso não trava a leitura. modo_teste (teste de pronto):
    a conferência do programa já foi feita antes (estática) e o código de saída nunca é reinterpretado; 'caminhos'
    (os node_modules/.bin do projeto) entram na frente do PATH."""
    shell = isinstance(cmd, str)
    if shell and not modo_teste and not _existe_comando(_primeiro_token(cmd), pasta):
        return None, "", "", "nao_encontrado"
    if not shell:
        cmd = [str(c) for c in cmd]
        if not cmd:
            return None, "", "", "nao_encontrado"
        exe = cmd[0]
        if not os.path.dirname(exe):
            achado = shutil.which(exe)
            if not achado:
                return None, "", "", "nao_encontrado"
            cmd[0] = achado
        elif not os.path.exists(exe) and not os.path.exists(os.path.join(str(pasta), exe)):
            return None, "", "", "nao_encontrado"
    env = dict(os.environ)
    env.setdefault("PYTHONIOENCODING", "utf-8")
    env.update(ambiente_sem_cache(env))               # M3: o que o kit roda não deixa cache na raiz das equipes
    env.setdefault("CI", "1")                         # ferramentas de teste não entram em modo interativo
    env["NPM_CONFIG_YES"] = "false"                   # o npx nunca baixa pacote da internet (11ª auditoria)
    env.setdefault("NPM_CONFIG_UPDATE_NOTIFIER", "false")
    if caminhos:
        env["PATH"] = os.pathsep.join(list(caminhos) + [env.get("PATH", "")])
    extra = {} if os.name == "nt" else {"start_new_session": True}
    with tempfile.TemporaryFile() as fo, tempfile.TemporaryFile() as fe:
        try:
            p = subprocess.Popen(cmd, cwd=str(pasta), shell=shell, stdin=subprocess.DEVNULL, stdout=fo, stderr=fe,
                                 env=env, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0), **extra)
        except (FileNotFoundError, NotADirectoryError):
            return None, "", "", "nao_encontrado"
        except OSError as exc:
            return None, "", "", str(exc)
        problema = ""
        try:
            codigo = p.wait(timeout=max(0.1, float(timeout or 600)))
        except subprocess.TimeoutExpired:
            _matar(p)
            codigo, problema = None, "timeout"
        out, err = _ler_tmp(fo), _ler_tmp(fe)
    if not problema and shell and not modo_teste and codigo in (9009, 127):
        problema = "nao_encontrado"
    return codigo, out, err, problema


def _primeiro_token(cmd):
    if isinstance(cmd, (list, tuple)):
        return str(cmd[0]) if cmd else ""
    m = re.match(r'\s*(?:"([^"]+)"|(\S+))', str(cmd))
    return (m.group(1) or m.group(2)) if m else ""


def _mostrar_cmd(cmd):
    if isinstance(cmd, (list, tuple)):
        return " ".join(f'"{c}"' if " " in str(c) else str(c) for c in cmd)
    return str(cmd)


# ---------------------------------------------------------------- 1) testes de pronto (TDD)

def _tid(tarefa_id):
    return re.sub(r"[^\w.-]+", "_", str("" if tarefa_id is None else tarefa_id)).strip("._")[:80]


def _arq_teste(pasta, tid):
    return Path(pasta) / PASTA_TESTES / f"{tid}.json"


def _comandos(comando):
    """Texto ou lista. Na lista, cada texto é um comando; uma sublista é um argv."""
    if isinstance(comando, str):
        itens = [comando]
    elif isinstance(comando, (list, tuple)):
        itens = list(comando)
    else:
        itens = []
    saida = []
    for c in itens:
        if isinstance(c, str) and c.strip():
            saida.append(c.strip())
        elif isinstance(c, (list, tuple)) and c:
            saida.append([str(x) for x in c])
    return saida


def _ler_teste(pasta, tid):
    """Registro do teste ou None; ValueError se o JSON estiver quebrado."""
    arq = _arq_teste(pasta, tid)
    if not arq.is_file():
        return None
    dados = json.loads(arq.read_text(encoding="utf-8-sig"))
    if not isinstance(dados, dict) or not _comandos(dados.get("comandos")):
        raise ValueError("registro sem 'comandos'")
    return dados


def _ids_registrados(pasta):
    pasta_t = Path(pasta) / PASTA_TESTES
    if not pasta_t.is_dir():
        return []
    return sorted(a.name[:-5] for a in pasta_t.glob("*.json") if not a.name.endswith(".resultado.json"))


def _hashes(pasta, arquivos, en):
    """{rel: sha256} dos arquivos de teste; devolve (dict, erro)."""
    saida = {}
    for a in arquivos or ():
        rel = _rel_seguro(pasta, a)
        if not rel:
            return None, _t(f"arquivo de teste fora da pasta do projeto: {a}", f"test file outside the project folder: {a}", en)
        h = _sha256(Path(pasta) / rel)
        if h is None:
            return None, _t(f"arquivo de teste não encontrado: {rel} (grave o teste antes de registrar)",
                            f"test file not found: {rel} (write the test before registering it)", en)
        saida[rel] = h
    return saida, ""


def _dividir_shell(texto):
    """Partes de uma linha de shell separadas por &&, ||, ; e |, respeitando aspas (o ';' dentro de
    python -c "a; b" não separa)."""
    partes, atual, aspa, i = [], [], "", 0
    while i < len(texto):
        ch = texto[i]
        if aspa:
            atual.append(ch)
            if ch == aspa:
                aspa = ""
        elif ch in "\"'":
            aspa = ch
            atual.append(ch)
        elif texto.startswith("&&", i) or texto.startswith("||", i):
            partes.append("".join(atual))
            atual = []
            i += 1
        elif ch in ";|":
            partes.append("".join(atual))
            atual = []
        else:
            atual.append(ch)
        i += 1
    partes.append("".join(atual))
    return [x.strip() for x in partes if x.strip()]


def _tokens(parte):
    """Palavras de uma parte do comando: separa por espaço fora de aspas (simples e duplas agrupam; sem escape).
    O VAR=valor do começo (sh) e o 'set VAR=valor' (cmd) não são programa: saem da conta."""
    toks, atual, aspa, tem = [], [], "", False
    for ch in parte:
        if aspa:
            if ch == aspa:
                aspa = ""
            else:
                atual.append(ch)
        elif ch in "\"'":
            aspa, tem = ch, True
        elif ch.isspace():
            if atual or tem:
                toks.append("".join(atual))
            atual, tem = [], False
        else:
            atual.append(ch)
    if atual or tem:
        toks.append("".join(atual))
    while toks and re.match(r"^[A-Za-z_]\w*=", toks[0]):
        toks.pop(0)
    if len(toks) >= 2 and toks[0].lower() == "set" and "=" in toks[1]:
        return []
    return toks


def _fora_de_aspas_duplas(texto):
    """O texto sem o que está entre aspas duplas (o cmd do Windows só conhece aspas duplas)."""
    return "".join(re.split(r'"[^"]*"?', texto))


def _forma_windows(cmd, en=False):
    """13ª auditoria (M1): o comando do teste roda sempre pelo shell do sistema. No Windows é o cmd, que não entende a
    escrita do bash; o 'pronto criar' recusa o que o cmd não roda como está escrito, com a dica certa. [] se nada."""
    if isinstance(cmd, (list, tuple)) or os.name != "nt":
        return []
    texto, saida = str(cmd), []
    livre = _fora_de_aspas_duplas(texto)
    if "'" in livre:
        saida.append(_t("aspas simples não agrupam no cmd do Windows: use aspas duplas",
                        "single quotes do not group in the Windows cmd: use double quotes", en))
    if ";" in livre:
        saida.append(_t("o `;` não separa comandos no cmd do Windows: use `&&`",
                        "`;` does not separate commands in the Windows cmd: use `&&`", en))
    for parte in _dividir_shell(texto):
        if re.match(r"^\s*[A-Za-z_]\w*=", parte):
            saida.append(_t("`VAR=valor comando` não roda no cmd do Windows: use `set VAR=valor&& comando`",
                            "`VAR=value command` does not run in the Windows cmd: use `set VAR=value&& command`", en))
            break
    for parte in _dividir_shell(texto):
        m = re.match(r"\s*(\S+)", parte)
        prog = m.group(1) if m else ""
        if "/" in prog and not prog.startswith('"') and not re.match(r"^[A-Za-z]:/", prog):
            barra = chr(92)
            saida.append(_t(f"o cmd do Windows não roda programa com `/` no caminho ({prog}): use `{barra}` (ex. "
                            f"{prog.replace('/', barra)}) ou aspas duplas",
                            f"the Windows cmd does not run a program with `/` in its path ({prog}): use `{barra}` (e.g. "
                            f"{prog.replace('/', barra)}) or double quotes", en))
            break
    return saida


def _partes_cmd(cmd):
    """[(tokens, cwd relativo)] de cada parte do comando; acompanha os 'cd' (cd testes && pytest)."""
    if isinstance(cmd, (list, tuple)):
        return [([str(x) for x in cmd], ".")]
    saida, cwd = [], "."
    for parte in _dividir_shell(str(cmd)):
        toks = _tokens(parte)
        if len(toks) >= 2 and toks[0].lower() == "call":
            toks = toks[1:]                       # 14ª (M4): 'call x.bat' roda o x.bat: é ele que se confere
        if not toks:
            continue
        if toks[0].lower() in ("cd", "pushd", "chdir") and len(toks) >= 2:
            alvo = [t for t in toks[1:] if t.lower() != "/d"]
            if alvo:
                cwd = os.path.normpath(os.path.join(cwd, alvo[0]))
            continue
        saida.append((toks, cwd))
    return saida


def _nome_prog(tok):
    n = os.path.basename(str(tok)).lower()
    for ext in (".exe", ".cmd", ".bat"):
        if n.endswith(ext):
            n = n[: -len(ext)]
    return n


def _eh_python(tok):
    return bool(re.match(r"^(python[\d.]*|py|pythonw)$", _nome_prog(tok)))


def _modulo_m(toks):
    for k, t in enumerate(toks[:-1]):
        if t == "-m":
            return toks[k + 1]
    return ""


_MOD_OK = {}


def _dentro(caminho, raiz):
    try:
        Path(caminho).resolve().relative_to(Path(raiz).resolve())
        return True
    except (ValueError, OSError):
        return False


def _origem_modulo(exe, modulo, base, raiz):
    """Onde o Python do comando acha o módulo de 'python -m X': 'ambiente' (fora do projeto), 'projeto' (dentro da
    pasta do projeto, ex. .venv/ ou pacote do próprio projeto) ou '' (não acha). Python que não rodou = 'ambiente'."""
    chave = (str(exe), modulo, str(base))
    if chave not in _MOD_OK:
        val = "ambiente"
        try:
            r = subprocess.run([exe, "-c", "import importlib.util, sys\n"
                                "s = importlib.util.find_spec(sys.argv[1].split('.')[0])\n"
                                "o = '' if s is None else (s.origin or ''.join(list(s.submodule_search_locations or [])[:1]))\n"
                                "print(o)\nsys.exit(0 if s else 3)", modulo],
                               cwd=str(base), stdin=subprocess.DEVNULL, capture_output=True, timeout=30,
                               creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            if r.returncode == 3:
                val = ""
            elif r.returncode == 0:
                origem = r.stdout.decode("utf-8", errors="replace").strip()
                val = "projeto" if origem and os.path.isabs(origem) and _dentro(origem, raiz) else "ambiente"
        except (OSError, subprocess.SubprocessError):
            pass
        _MOD_OK[chave] = val
    return _MOD_OK[chave]


def _dirs_bin(pasta, cwds):
    """node_modules/.bin do projeto (raiz e pastas dos 'cd' do comando): entram na frente do PATH do teste."""
    saida = []
    for cwd in list(cwds) + ["."]:
        d = (Path(pasta) / cwd / "node_modules" / ".bin")
        if d.is_dir() and str(d) not in saida:
            saida.append(str(d))
    return saida


def _bin_local(pasta, cwd, nome):
    for d in _dirs_bin(pasta, [cwd]):
        for suf in ("", ".cmd", ".exe", ".ps1"):
            if (Path(d) / (nome + suf)).is_file():
                return True
    return False


_VERSAO_OK = {}


def _versao_ok(caminho):
    """13ª auditoria (M2): programa da pasta WindowsApps (Python da Loja ou do gerenciador novo de Python) pode ser um
    atalho que só abre a Loja. Roda '<programa> --version' uma vez (curto, sem janela, sem entrada): vale se sair 0."""
    if caminho not in _VERSAO_OK:
        try:
            r = subprocess.run([caminho, "--version"], stdin=subprocess.DEVNULL, capture_output=True, timeout=15,
                               creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            _VERSAO_OK[caminho] = r.returncode == 0
        except (OSError, subprocess.SubprocessError):
            _VERSAO_OK[caminho] = False
    return _VERSAO_OK[caminho]


def _cmd_procura_na_pasta():
    """14ª (M4): o cmd do Windows acha programa na pasta atual antes do PATH, SALVO com a variável
    NoDefaultCurrentDirectoryInExePath no ambiente (o Claude Code a põe; as equipes herdam)."""
    return os.name == "nt" and not any(k.lower() == "nodefaultcurrentdirectoryinexepath" for k in os.environ)


def _achar_prog(prog, base):
    """Caminho do programa como o shell acha (PATHEXT no Windows), a partir da pasta do comando; None se não acha."""
    if os.path.dirname(prog) or prog.startswith("."):
        return shutil.which(prog if os.path.isabs(prog) else str(Path(base) / prog))
    return (shutil.which(prog, path=str(base)) if _cmd_procura_na_pasta() else None) or shutil.which(prog)


def _onde_programa(prog, base, raiz, cwd):
    """'ambiente' | 'projeto' | '' (não roda aqui). Resolve como o shell resolve (13ª auditoria): no Windows, com as
    extensões do PATHEXT (.venv\\Scripts\\python acha o python.exe; node_modules\\.bin\\jest acha o jest.cmd), também
    com pasta no caminho e a partir da pasta do comando. Embutido do shell e variável = 'ambiente'. 14ª (B1): no
    Windows o %VAR% é trocado pelo valor do ambiente, como o cmd faz; variável indefinida = programa que não existe."""
    if os.name == "nt" and "%" in prog:
        prog = re.sub(r"%([^%]+)%", lambda m: os.environ.get(m.group(1), m.group(0)), prog)
        if "%" in prog:
            return ""
    if not prog or "=" in prog or "%" in prog or "$" in prog or prog.lower() in _EMBUTIDOS_SHELL:
        return "ambiente"
    if not (os.path.dirname(prog) or prog.startswith(".")) and _bin_local(raiz, cwd, prog):
        return "projeto"
    achado = _achar_prog(prog, base)
    if not achado:
        return ""
    if "windowsapps" in str(achado).lower() and not _versao_ok(achado):
        return ""
    return "projeto" if _dentro(achado, raiz) else "ambiente"


_SCRIPTS_NPM = {"test": "test", "t": "test", "tst": "test", "start": "start", "stop": "stop", "restart": "restart"}
_EMBUTIDOS_YARN = {"add", "install", "i", "remove", "rm", "upgrade", "up", "why", "exec", "dlx", "info", "init", "config",
                   "cache", "global", "link", "unlink", "outdated", "pack", "publish", "list", "ls", "audit", "bin",
                   "create", "help", "import", "licenses", "login", "logout", "owner", "policies", "tag", "team",
                   "version", "versions", "workspace", "workspaces", "node", "set", "plugin", "rebuild", "store",
                   "fetch", "patch", "prune", "root", "update", "setup", "env", "x"}


_OPC_PASTA = {"npm": ("--prefix", "-C"), "yarn": ("--cwd",), "pnpm": ("-C", "--dir")}
_OPC_SEM_SUPORTE = ("--workspace", "-w", "--workspaces", "-ws", "--filter", "-F", "--recursive", "-r")


def _pasta_do_gerenciador(nome, toks):
    """(pasta do --prefix/-C/--cwd/--dir ou '', tokens sem ela, entendeu?) — B1 da 12ª auditoria."""
    if nome not in _OPC_PASTA:
        return "", toks, True
    saida, pasta, k = [toks[0]], "", 1
    while k < len(toks):
        t = toks[k]
        if t == "--":                      # B2 (13ª): o que vem depois do '--' é do script (npm test -- -w 1)
            saida += toks[k:]
            break
        chave = t.split("=", 1)[0]
        if chave in _OPC_SEM_SUPORTE:
            return "", toks, False
        if chave in _OPC_PASTA[nome]:
            if "=" in t:
                pasta = t.split("=", 1)[1]
            elif k + 1 < len(toks):
                pasta, k = toks[k + 1], k + 1
            else:
                return "", toks, False
        else:
            saida.append(t)
        k += 1
    return pasta, saida, True


def _script_de(nome, toks):
    """Nome do script do package.json que o comando roda (npm test, npm run X, yarn X, pnpm X) ou ''."""
    args = [t for t in toks[1:] if not t.startswith("-")]
    if not args:
        return ""
    if nome == "npm":
        if args[0] in _SCRIPTS_NPM:
            return _SCRIPTS_NPM[args[0]]
        if args[0] in ("run", "run-script", "rum", "urn") and len(args) >= 2:
            return args[1]
        return ""
    if nome in ("yarn", "pnpm"):
        if args[0] == "run":
            return args[1] if len(args) >= 2 else ""
        if args[0] in ("test", "t") and nome == "pnpm":
            return "test"
        return "" if args[0] in _EMBUTIDOS_YARN else args[0]
    return ""


def _package_json(pasta, base):
    """package.json que o npm usa: o da pasta do comando ou o mais perto subindo até a raiz do projeto."""
    raiz = Path(pasta).resolve()
    atual = Path(base).resolve()
    while True:
        if (atual / "package.json").is_file():
            return atual / "package.json"
        if atual == raiz or raiz not in atual.parents:
            return None
        atual = atual.parent


def _ler_scripts(arq):
    try:
        dados = json.loads(Path(arq).read_text(encoding="utf-8-sig"))
        s = dados.get("scripts") if isinstance(dados, dict) else None
        return {str(k): str(v) for k, v in s.items()} if isinstance(s, dict) else {}
    except (OSError, ValueError):
        return {}


_SHELLS = {"bash", "sh", "zsh", "cmd", "powershell", "pwsh", "node", "deno", "bun", "ruby", "perl"}


def _configs_de(toks, base, raiz):
    """Arquivos de configuração citados no comando (-c X, --config X, --config=X) que existem no projeto."""
    nome = _nome_prog(toks[0]) if toks else ""
    saida = []
    for k, t in enumerate(toks[1:], 1):
        alvo = ""
        if t in ("--config", "--config-file", "--configfile") or (t == "-c" and not _eh_python(nome) and nome not in _SHELLS):
            alvo = toks[k + 1] if k + 1 < len(toks) else ""
        elif t.startswith("--config=") or t.startswith("--config-file="):
            alvo = t.split("=", 1)[1]
        if alvo:
            p = Path(base) / alvo
            rel = _rel_seguro(raiz, p) if p.is_file() else None          # N2 (15ª): de fora/outro disco = None
            if rel and rel not in saida:
                saida.append(rel)
    return saida


def _analisar(pasta, cmds, en=False):
    """5.8.0 (11ª auditoria): conferência ESTÁTICA do comando do teste, sem rodar nada e sem olhar a saída.
    Em cada parte da cadeia (&&, ||, ;, |, depois de cd): o programa existe como o shell o acha (PATH, PATHEXT,
    node_modules/.bin), o módulo do 'python -m X' tem spec, o pacote do npx está instalado (o kit nunca roda o npx
    para descobrir) e o script do npm/yarn/pnpm existe e não é o padrão do 'npm init'. Devolve {falta, forma,
    faltam_ferramentas, ferramentas, scripts, configs}: 'falta' = programa/módulo/pacote que não existe aqui; 'forma' =
    comando que não roda aqui como está escrito (13ª: cmd do Windows, script, forma do gerenciador); 'ferramentas' diz
    se cada programa/módulo é do ambiente ou do projeto; 'scripts' e 'configs' entram na definição."""
    pasta = Path(pasta)
    an = {"falta": [], "forma": [], "faltam_ferramentas": [], "ferramentas": {}, "scripts": [], "configs": {}}

    def faltou(txt, chave=None, lista="falta"):
        if txt not in an[lista]:
            an[lista].append(txt)
        if chave and chave not in an["faltam_ferramentas"]:
            an["faltam_ferramentas"].append(chave)

    for c in cmds:
        if isinstance(c, str) and (chr(10) in c or chr(13) in c):
            # 14ª (M5): no cmd do Windows só a 1ª linha roda; no sh rodam todas. Recusa em qualquer sistema.
            faltou(_t(f"comando com quebra de linha (no Windows só a 1ª linha roda): junte com `&&` ou repita "
                      f"`--comando`: {_mostrar_cmd(c)[:120]}", f"command with a line break (on Windows only the 1st line "
                      f"runs): join with `&&` or repeat `--comando`: {_mostrar_cmd(c)[:120]}", en), lista="forma")
            continue
        if isinstance(c, str) and len(c) > MAX_COMANDO:
            faltou(_t(f"comando com {len(c)} caracteres, maior que o limite do cmd do Windows ({MAX_COMANDO}): "
                      f"ponha os argumentos num script de teste", f"command with {len(c)} characters, longer than the "
                      f"Windows cmd limit ({MAX_COMANDO}): put the arguments in a test script", en), lista="forma")
            continue
        for txt in _forma_windows(c, en):
            faltou(f"{txt}: {_mostrar_cmd(c)}", lista="forma")
        for toks, cwd in _partes_cmd(c):
            prog, base = toks[0], pasta / cwd
            nome = _nome_prog(prog)
            if prog.lower() == "start":
                # 14ª (B3): 'start' abre outra janela e sai na hora, sem esperar o teste
                faltou(_t("`start` abre outra janela e não espera o teste: rode o programa direto",
                          "`start` opens another window and does not wait for the test: run the program directly", en),
                       lista="forma")
                continue
            onde = _onde_programa(prog, base, pasta, cwd)
            an["ferramentas"][f"prog:{prog}"] = onde or an["ferramentas"].get(f"prog:{prog}", "")
            if not onde and os.name == "nt" and not os.path.dirname(prog) and shutil.which(prog, path=str(base)):
                # 14ª (M4): o programa está na pasta do comando, mas este cmd não procura na pasta atual (na hora de
                # rodar, é com o líder: o ambiente mudou, não o projeto)
                faltou(_t(f"o cmd deste ambiente não procura programa na pasta atual: use `.{chr(92)}{prog}`",
                          f"this environment's cmd does not look in the current folder: use `.{chr(92)}{prog}`", en),
                       f"pasta:{prog}", lista="forma")
                continue
            if not onde:
                faltou(prog, f"prog:{prog}")
                continue
            if _eh_python(prog) and _modulo_m(toks):
                mod = _modulo_m(toks)
                o = _origem_modulo(_achar_prog(prog, base) or prog, mod, base, pasta)
                an["ferramentas"][f"mod:{mod}"] = o
                if not o:
                    faltou(f"{prog} -m {mod}", f"mod:{mod}")
            elif nome in ("npx", "pnpx"):
                pacote = next((t for t in toks[1:] if not t.startswith("-")), "")
                if pacote:
                    pacote_bin = pacote.rsplit("/", 1)[-1].split("@")[0] or pacote
                    o = "projeto" if _bin_local(pasta, cwd, pacote_bin) else \
                        ("ambiente" if shutil.which(pacote_bin) else "")
                    an["ferramentas"][f"npx:{pacote_bin}"] = o
                    if not o:
                        faltou(_t(f"npx {pacote} (não instalado no projeto nem no PATH; o kit não baixa nada)",
                                  f"npx {pacote} (not installed in the project nor in the PATH; the kit downloads nothing)",
                                  en), f"npx:{pacote_bin}")
            elif nome in ("npm", "yarn", "pnpm"):
                pasta_g, toks_g, entendeu = _pasta_do_gerenciador(nome, toks)
                if not entendeu:
                    faltou(_t(f"{' '.join(toks)}: forma que o kit não lê; use `cd PASTA && {nome} test`",
                              f"{' '.join(toks)}: a form the kit does not read; use `cd FOLDER && {nome} test`", en),
                           lista="forma")
                    continue
                ts = toks_g[1:]
                k = next((i for i, t in enumerate(ts) if not t.startswith("-")), None)
                sub = ts[k] if k is not None else ("install" if nome == "yarn" else "")   # N3 (15ª): yarn = yarn install
                if k and "=" not in ts[k - 1] and sub not in _INSTALA | _RODA and k + 1 < len(ts):
                    sub, k = ts[k + 1], k + 1     # N3: npm --loglevel silent install ('silent' é o valor da opção)
                if sub == "exec":
                    x = next((t for t in ts[ts.index("exec") + 1:] if not t.startswith("-")), "X")
                    faltou(_t(f"`{nome} exec` fica fora do teste: use `npx {x}` ou `node_modules{chr(92)}.bin{chr(92)}{x}`",
                              f"`{nome} exec` is not allowed in the test: use `npx {x}` or "
                              f"`node_modules{chr(92)}.bin{chr(92)}{x}`", en), lista="forma")
                    continue
                if sub in _INSTALA:
                    faltou(_t(f"`{nome} {sub}` instala ou baixa pacotes: instale antes; o teste só roda (ex. `{nome} test`)",
                              f"`{nome} {sub}` installs or downloads packages: install first; the test only runs (e.g. "
                              f"`{nome} test`)", en), lista="forma")
                    continue
                script = _script_de(nome, [toks_g[0]] + ts[k:]) if k is not None else ""   # F1 (16ª): do subcomando em diante
                if script:
                    if pasta_g:
                        base_g = Path(base) / pasta_g
                        arq = base_g / "package.json" if (base_g / "package.json").is_file() else None
                    else:
                        arq = _package_json(pasta, base)
                    scripts = _ler_scripts(arq) if arq else {}
                    if script in scripts:
                        if "no test specified" in scripts[script].lower():
                            faltou(_t(f'{nome} {script}: o package.json ainda tem o "no test specified" do npm init',
                                      f'{nome} {script}: package.json still has the npm init "no test specified"', en),
                                   lista="forma")
                        else:
                            an["scripts"].append({"arquivo": _rel_seguro(pasta, os.path.relpath(arq, pasta)),
                                                  "script": script, "texto": scripts[script]})
                    elif nome != "npm" and _bin_local(pasta, cwd, script):
                        an["ferramentas"][f"prog:{script}"] = "projeto"      # yarn jest: roda o binário local
                    else:
                        faltou(_t(f'{nome} {script}: sem o script "{script}" no package.json',
                                  f'{nome} {script}: no "{script}" script in package.json', en), lista="forma")
            for rel in _configs_de(toks, base, pasta):
                h = _sha256(pasta / rel)
                if h:
                    an["configs"][rel] = h
    return an


def _recusa_programa(an, en):
    """O 'pronto criar/atualizar' recusa (nada gravado): diz se é o programa que não existe ou o comando que não roda
    aqui como está escrito (B1 da 13ª: em inglês com --en)."""
    partes = []
    if an.get("forma"):
        partes.append(_t(f"o comando do teste não roda neste computador ({'; '.join(an['forma'])})",
                         f"the test command does not run on this computer ({'; '.join(an['forma'])})", en))
    if an.get("falta"):
        partes.append(_t(f"o programa do teste não existe neste computador ({', '.join(an['falta'])})",
                         f"the test program does not exist on this computer ({', '.join(an['falta'])})", en))
    return _res("falhou", "; ".join(partes) + _t(f"; use um comando que rode aqui, ex. `{PY_DICA} -m unittest ...` (nada "
                                                 f"foi gravado).", f"; use a command that runs here, e.g. `{PY_DICA} -m "
                                                 f"unittest ...` (nothing was saved).", en),
                sem_programa=list(an.get("falta") or []) + list(an.get("forma") or []))


PASTA_COPIAS = PASTA_TESTES + "/copias"


def _gravar_bytes(arq, dados):
    """Grava bytes numa cópia de nome único e troca (queda no meio não estraga o arquivo)."""
    arq = Path(arq)
    arq.parent.mkdir(parents=True, exist_ok=True)
    tmp = arq.with_name(f"{arq.name}.{os.getpid()}.{next(_SEQ_TMP)}.tmp")
    try:
        with open(tmp, "wb") as f:
            f.write(dados)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, arq)
    finally:
        if tmp.exists():
            try:
                tmp.unlink()
            except OSError:
                pass


def _guardar_copias(pasta, hashes):
    """Cópia própria do kit de cada arquivo de teste (.bspa/testes-pronto/copias/<caminho>): restaura sempre,
    qualquer que seja o tamanho do projeto (B2 da 11ª auditoria)."""
    for rel in hashes or {}:
        try:
            destino = Path(pasta) / PASTA_COPIAS / rel
            destino.parent.mkdir(parents=True, exist_ok=True)
            _gravar_bytes(destino, (Path(pasta) / rel).read_bytes())
        except OSError:
            continue


def restaurar_teste(pasta, rel):
    """Volta um arquivo de teste registrado a partir da cópia do kit (conferida pelo hash da definição).
    Nunca apaga. Devolve 'restaurado', 'intacto' ou '' (sem cópia boa: o chamador decide, sem apagar)."""
    pasta = Path(pasta)
    alvo = _rel_seguro(pasta, rel)
    if not alvo:
        return ""
    for tid in _ids_registrados(pasta):
        try:
            d = _ler_teste(pasta, tid) or {}
        except ValueError:
            continue
        h = (d.get("arquivos") or {}).get(alvo)
        if not h:
            continue
        if _sha256(pasta / alvo) == h:
            return "intacto"
        copia = pasta / PASTA_COPIAS / alvo
        if _sha256(copia) != h:
            return ""
        try:
            dados = copia.read_bytes()
            _gravar_bytes(pasta / alvo, dados)
            return "restaurado"
        except OSError:
            return ""
    return ""


_PASTAS_TESTE = {"test", "tests", "testes", "__tests__"}


def _nome_de_teste(rel):
    """Nome ou pasta de teste: test_*, *_test.*, *.test.*, *.spec.*, ou dentro de test/, tests/, testes/."""
    partes = str(rel).lower().split("/")
    return partes[-1].startswith("test_") or bool(re.search(r"(_test|\.test|\.spec)\.[^./]+$", partes[-1])) \
        or any(p in _PASTAS_TESTE for p in partes[:-1])


def _arquivos_do_comando(pasta, cmds, fora=()):
    """14ª (A2): sem --arquivo, os arquivos de teste que o comando cita e que JÁ existem no projeto: palavra que é
    arquivo do projeto, 'python -m unittest a.b.c' (a/b/c.py) e 'discover -s X -p P' (os P de X). Só os de
    nome/pasta de teste; os de 'fora' (arquivos de --config) ficam de fora."""
    pasta = Path(pasta)
    saida = []

    def junta(caminho, filtrar=True):
        rel = _rel_seguro(pasta, caminho)          # N2 (15ª): de fora/outro disco = None (não deduz)
        if rel and rel not in saida and rel not in fora and (not filtrar or _nome_de_teste(rel)):
            saida.append(rel)

    for c in cmds:
        for toks, cwd in _partes_cmd(c):
            base = pasta / cwd
            unittest = _eh_python(toks[0]) and _modulo_m(toks) == "unittest"
            for t in (x.split("::")[0] for x in toks[1:]):
                alvo = base / t if t and not t.startswith("-") else None
                if alvo is None:
                    continue
                if os.path.isfile(alvo):
                    junta(alvo)
                elif unittest and re.fullmatch(r"\w+(\.\w+)+|\w+", t):
                    partes = t.split(".")
                    for k in range(len(partes), 0, -1):      # a.b.C.test_x: o arquivo é o prefixo mais longo que existe
                        if os.path.isfile(base / ("/".join(partes[:k]) + ".py")):
                            junta(base / ("/".join(partes[:k]) + ".py"))
                            break
            if unittest and "discover" in toks:
                resto = toks[toks.index("discover") + 1:]
                opc = {resto[k]: resto[k + 1] for k in range(len(resto) - 1) if resto[k].startswith("-")}
                livres = [x for k, x in enumerate(resto) if not x.startswith("-") and (k == 0 or not resto[k - 1].startswith("-"))]
                inicio = opc.get("-s") or opc.get("--start-directory") or (livres[0] if livres else ".")
                padrao = opc.get("-p") or opc.get("--pattern") or (livres[1] if len(livres) > 1 else "test*.py")
                if os.path.isdir(base / inicio):
                    for rel in _varrer(base / inicio, (".py",)):
                        if fnmatch.fnmatch(rel.rsplit("/", 1)[-1], padrao):
                            junta(base / inicio / rel, filtrar=False)    # o padrão do discover já diz que é teste
    return saida


def _txt_protegidos(deduzidos, hashes, en):
    """Frase do criar/atualizar: quais arquivos de teste ficaram protegidos (ou o aviso de que nenhum ficou)."""
    if deduzidos:
        return _t(f" Arquivo(s) de teste protegido(s), tirado(s) do comando: {', '.join(deduzidos)}.",
                  f" Test file(s) protected, taken from the command: {', '.join(deduzidos)}.", en)
    if not hashes:
        return _t(" Atenção: nenhum arquivo de teste protegido (a equipe poderia mudar o teste): passe --arquivo.",
                  " Warning: no test file protected (the team could change the test): pass --arquivo.", en)
    return ""


@_seguro(_erro_interno)
def criar(pasta, tarefa_id, comando, descricao="", arquivos=(), equipe="", autor="lider", en=False):
    """5.8.0: grava o teste de pronto da tarefa ANTES do código (.bspa/testes-pronto/<id>.json)."""
    pasta = Path(pasta)
    if not pasta.is_dir():
        return _res("falhou", _t(f"pasta não encontrada: {pasta}", f"folder not found: {pasta}", en))
    tid = _tid(tarefa_id)
    if not tid:
        return _res("falhou", _t("falta o id da tarefa (ex.: 1 ou geral).", "task id missing (e.g. 1 or geral).", en))
    if tid != str(tarefa_id) or len(tid) > 60:
        # 14ª (B5): o id vira nome de arquivo e é a chave do 'tarefas': só o que não muda ao normalizar
        return _res("falhou", _t(f"id da tarefa que o kit teria de trocar ({tarefa_id!r} viraria {tid!r}): use só letras, "
                                 f"números, `-`, `_` e `.` (sem `.` ou `_` nas pontas), até 60.",
                                 f"task id the kit would have to change ({tarefa_id!r} would become {tid!r}): use only "
                                 f"letters, digits, `-`, `_` and `.` (no `.` or `_` at the ends), up to 60.", en))
    cmds = _comandos(comando)
    if not cmds:
        return _res("falhou", _t("falta o comando do teste (sai 0 quando está pronto).",
                                 "test command missing (exits 0 when done).", en))
    an = _analisar(pasta, cmds, en)
    if an["falta"] or an["forma"]:              # teste impossível neste computador: não nasce
        return _recusa_programa(an, en)
    arq = _arq_teste(pasta, tid)
    if arq.exists():
        return _res("falhou", _t(f"a tarefa {tid} já tem teste de pronto; para mudar, o líder usa atualizar.",
                                 f"task {tid} already has a done test; to change it, the leader uses atualizar.", en),
                    relatorio=arq.relative_to(pasta).as_posix())
    deduzidos = [] if arquivos else _arquivos_do_comando(pasta, cmds, an["configs"])
    hashes, erro = _hashes(pasta, list(arquivos or []) or deduzidos, en)
    if erro:
        return _res("falhou", erro)
    dados = {"tarefa_id": tid, "equipe": str(equipe or ""), "descricao": str(descricao or ""), "comandos": cmds,
             "arquivos": hashes, "ferramentas": an["ferramentas"], "scripts": an["scripts"], "configs": an["configs"],
             "criado_em": _agora(), "autor": str(autor or ""), "versao": 1, "historico": [], "estado_inicial": "nao_rodado"}
    _guardar_copias(pasta, dict(hashes, **an["configs"]))     # M3 (14ª): cópia do --config também, para voltar
    _gravar_json(arq, dados)
    return _res("passou", _t(f"teste de pronto da tarefa {tid} gravado antes do código.",
                             f"done test for task {tid} saved before the code.", en) + _txt_protegidos(deduzidos, hashes, en),
                relatorio=arq.relative_to(pasta).as_posix(), teste=dados)


def _da_equipe(pasta, rel, equipe):
    """O arquivo é da área da equipe da tarefa (pelo contrato), fora de contratos/? (M2 da 12ª auditoria)"""
    if not equipe:
        return False
    try:
        dados = json.loads((Path(pasta) / PASTA_BSPA / "contrato.json").read_text(encoding="utf-8-sig"))
        contratos = str(dados.get("contratos") or "contratos/")
    except (OSError, ValueError, AttributeError):
        contratos = "contratos/"
    area = _areas_contrato(pasta).get(str(equipe).lower()) or []
    return bool(area) and _na_area(rel, area) and not _casa(rel, contratos)


def fixos_fora(pasta, en=False):
    """Linhas 'Para o líder' (pronto conferir, tarefas, garantir): script/config do teste mudado fora da área da equipe
    da tarefa, sem equipe rodando, com o antes e o depois. O que é da área da equipe não entra (é devolução)."""
    linhas = []
    for tid in _ids_registrados(pasta):
        try:
            d = _ler_teste(Path(pasta), tid) or {}
        except ValueError:
            continue
        for m in _fixos_mudados(pasta, d, en):
            if m["quem"] == "lider":
                linhas.append(f"{tid}: {m['texto']}")
    return linhas


def _voltar_script(pasta, s, inicio=None):
    """Volta no package.json o texto do script guardado na definição (13ª auditoria, A1). B4 (14ª): com o package.json
    ilegível ou apagado, volta o arquivo inteiro do início da rodada (inicio(rel) -> bytes), se ele tinha o script
    guardado. True se voltou."""
    arq = Path(pasta) / s["arquivo"]
    nome, texto = str(s.get("script")), s.get("texto")
    try:
        bruto = arq.read_text(encoding="utf-8-sig")
        dados = json.loads(bruto)
    except (OSError, ValueError):
        try:
            b = inicio(s["arquivo"]) if inicio else None
            if b is None or (json.loads(b.decode("utf-8-sig")).get("scripts") or {}).get(nome) != texto:
                return False
            _gravar_bytes(arq, b)
            return True
        except (OSError, ValueError, AttributeError):
            return False
    try:
        if not isinstance(dados, dict):
            return False
        if not isinstance(dados.get("scripts"), dict):
            dados["scripts"] = {}
        dados["scripts"][nome] = texto
        m = re.search(r'\n([ \t]+)"', bruto)
        _gravar_atomico(arq, json.dumps(dados, ensure_ascii=False, indent=m.group(1) if m else 2) + "\n")
        return _ler_scripts(arq).get(nome) == texto
    except (OSError, ValueError):
        return False


def _voltar_config(pasta, rel, h, inicio=None):
    """M3 (14ª): volta o arquivo de --config da cópia do kit (ou do início da rodada), conferido pelo hash guardado."""
    for b in (_ler_bytes_ou_none(Path(pasta) / PASTA_COPIAS / rel), inicio(rel) if inicio else None):
        if b is not None and hashlib.sha256(b).hexdigest() == h:
            try:
                _gravar_bytes(Path(pasta) / rel, b)
                return True
            except OSError:
                return False
    return False


def _ja_no_inicio(inicio, rel, nome, atual):
    """N4 (15ª): o script `nome` (ou o config, nome=None e atual=hash) já estava assim no início da rodada? Então não
    mudou durante ela: mudou antes, sem `pronto atualizar` (aguardando o líder)."""
    try:
        b = inicio(rel) if inicio else None
        if b is None:
            return False
        if nome is None:
            return hashlib.sha256(b).hexdigest() == atual
        return (json.loads(b.decode("utf-8-sig")).get("scripts") or {}).get(nome) == atual
    except (ValueError, AttributeError):
        return False


def _ler_bytes_ou_none(arq):
    try:
        return Path(arq).read_bytes()
    except OSError:
        return None


@_seguro(lambda exc, en=False: [])
def voltar_fixos(pasta, mudados, inicio=None, en=False):
    """14ª auditoria (M1 a M3): no fim de TODA rodada de equipe, confere o script do npm e o --config de TODAS as
    definições. O que mudou nesta rodada fora da área da equipe que rodou (mudados = o que a trava viu mudar fora da
    área) volta ao original: o script guardado na definição, o config da cópia do kit (inicio(rel) -> bytes do começo
    da rodada, se não houver cópia). Depois o teste roda com o original: ninguém leva devolução por isso.
    -> [{tarefa_id, arquivo, texto, voltou}]"""
    pasta = Path(pasta)
    mudados = {_rel_norm(x) for x in mudados or []}
    saida = []
    for tid in _ids_registrados(pasta) if mudados else []:
        try:
            d = _ler_teste(pasta, tid) or {}
        except ValueError:
            continue
        for s in d.get("scripts") or []:
            if not isinstance(s, dict) or _rel_norm(s.get("arquivo") or "") not in mudados:
                continue
            atual = _ler_scripts(pasta / s["arquivo"]).get(str(s.get("script")))
            if atual == s.get("texto") or _ja_no_inicio(inicio, s["arquivo"], str(s.get("script")), atual):
                continue
            voltou = _voltar_script(pasta, s, inicio)
            agora = _t("(apagado ou ilegível)", "(deleted or unreadable)", en) if atual is None else atual
            saida.append({"tarefa_id": tid, "arquivo": s["arquivo"], "voltou": voltou, "texto": _t(
                f"o script `{s.get('script')}` de {s['arquivo']} mudou durante a rodada (era: {s.get('texto')}; ficou: "
                f"{agora}); " + ("o kit voltou o script" if voltou else "o kit não conseguiu voltar"),
                f"the `{s.get('script')}` script in {s['arquivo']} changed during the round (it was: {s.get('texto')}; "
                f"it became: {agora}); " + ("the kit put the script back" if voltou else "the kit could not put it back"), en)})
        for rel, h in sorted((d.get("configs") or {}).items()):
            cur = _sha256(pasta / rel)
            if _rel_norm(rel) not in mudados or cur == h or _ja_no_inicio(inicio, rel, None, cur):
                continue
            voltou = _voltar_config(pasta, rel, h, inicio)
            saida.append({"tarefa_id": tid, "arquivo": rel, "voltou": voltou, "texto": _t(
                f"o arquivo de configuração {rel} mudou durante a rodada; " + ("o kit voltou a cópia guardada" if voltou
                                                                                else "o kit não tinha cópia para voltar"),
                f"the config file {rel} changed during the round; " + ("the kit put the saved copy back" if voltou
                                                                        else "the kit had no copy to put back"), en)})
    return saida


def fixos_protegidos(pasta):
    """14ª auditoria (A1): os arquivos de --config dos testes de pronto. O format/lint do kit nunca mexe neles (como
    nos arquivos de teste); a equipe pode, e aí é com ela."""
    saida = []
    for tid in _ids_registrados(pasta):
        try:
            d = _ler_teste(Path(pasta), tid) or {}
        except ValueError:
            continue
        saida += [rel for rel in d.get("configs") or {} if rel not in saida]
    return saida


def fixos_arquivos(pasta):
    """F3 (16ª): arquivos de script (package.json) e de --config de todas as definições, para a foto do início da
    rodada (a trava guarda a cópia mesmo dentro da área da equipe; o _ja_no_inicio enxerga o início)."""
    saida = []
    for tid in _ids_registrados(pasta):
        try:
            d = _ler_teste(Path(pasta), tid) or {}
        except ValueError:
            continue
        for rel in [s.get("arquivo") for s in d.get("scripts") or [] if isinstance(s, dict)] + list(d.get("configs") or {}):
            if rel and rel not in saida:
                saida.append(rel)
    return saida


def _fixos_mudados(pasta, dados, en, rodada=None):
    """Script do package.json e arquivo de configuração que o teste roda, guardados na definição: mudaram? Quem?
    -> [{texto, quem}]: 'equipe' (arquivo da área da equipe da tarefa: ela volta), 'rodada' (na área da equipe que
    rodou, teste sem --equipe; ou mudou nesta rodada fora da área e o voltar_fixos não conseguiu voltar: o kit tenta
    voltar o script guardado e devolve, como na 13ª) ou 'lider' (mudou sem rodada no meio: aguardando o líder).
    rodada = {"mudados": [arquivos mudados nesta rodada], "area": [área da equipe que rodou]}."""
    mudados = {_rel_norm(x) for x in (rodada or {}).get("mudados") or []}
    area = list((rodada or {}).get("area") or [])
    inicio = (rodada or {}).get("inicio")

    def quem(rel, antes=False):
        if _da_equipe(pasta, rel, dados.get("equipe")):
            return "equipe"
        if antes:                 # N4 (15ª): já estava assim no início da rodada: mudou sem rodada no meio
            return "lider"
        if rodada is not None and (_rel_norm(rel) in mudados or (area and _na_area(rel, area))):
            return "rodada"
        return "lider"

    saida = []
    for s in dados.get("scripts") or []:
        if not isinstance(s, dict) or not s.get("arquivo"):
            continue
        atual = _ler_scripts(Path(pasta) / s["arquivo"]).get(str(s.get("script")))
        if atual == s.get("texto"):
            continue
        nome, arq, era = s.get("script"), s["arquivo"], s.get("texto")
        agora = _t("(apagado)", "(deleted)", en) if atual is None else atual
        q = quem(arq, _ja_no_inicio(inicio, arq, str(nome), atual))
        if q == "equipe":
            txt = _t(f"o script `{nome}` do {arq} {'foi apagado' if atual is None else 'foi alterado'} depois que o teste "
                     f"de pronto foi criado (era: {era}); volte o script (o líder muda com pronto atualizar)",
                     f"the `{nome}` script in {arq} {'was deleted' if atual is None else 'was changed'} after the done "
                     f"test was created (it was: {era}); put the script back (the leader changes it with pronto atualizar)", en)
        elif q == "rodada":
            voltou = _voltar_script(pasta, s)
            txt = _t(f"o script `{nome}` de {arq} mudou durante a rodada da equipe, fora da área dela (era: {era}; ficou: "
                     f"{agora}); " + ("o kit voltou o script" if voltou else "volte o script"),
                     f"the `{nome}` script in {arq} changed during the team's round, outside its area (it was: {era}; it "
                     f"became: {agora}); " + ("the kit put the script back" if voltou else "put the script back"), en)
        else:
            txt = _t(f"o script `{nome}` de {arq} mudou depois do teste de pronto (era: {era}; agora: {agora}): se foi "
                     f"você, rode `pronto atualizar`; se não, volte o script",
                     f"the `{nome}` script in {arq} changed after the done test (it was: {era}; now: {agora}): if it "
                     f"was you, run `pronto atualizar`; if not, put the script back", en)
        saida.append({"texto": txt, "quem": q})
    for rel, h in sorted((dados.get("configs") or {}).items()):
        cur = _sha256(Path(pasta) / rel)
        if cur == h:
            continue
        q = quem(rel, _ja_no_inicio(inicio, rel, None, cur))
        if q == "lider":
            txt = _t(f"o arquivo de configuração {rel} mudou depois do teste de pronto: se foi você, rode `pronto "
                     f"atualizar`; se não, volte o arquivo",
                     f"the config file {rel} changed after the done test: if it was you, run `pronto atualizar`; if not, "
                     f"put the file back", en)
        else:
            txt = _t(f"o arquivo de configuração {rel}, citado no comando do teste, mudou depois que o teste de pronto foi "
                     f"criado; volte o arquivo (o líder muda com pronto atualizar)",
                     f"the config file {rel}, named in the test command, changed after the done test was created; put "
                     f"it back (the leader changes it with pronto atualizar)", en)
        saida.append({"texto": txt, "quem": q})
    return saida


def _faltando_agora(pasta, cmd, dados):
    """Na hora de rodar: (do ambiente, do projeto). Só o que falta e era do AMBIENTE é 'sem ferramenta' (outra
    máquina); o que estava no projeto quando o teste foi criado e sumiu é da equipe (a tarefa falha)."""
    an = _analisar(pasta, [cmd])
    gravadas = dados.get("ferramentas") or {}
    amb, proj = [], []
    for chave in an["faltam_ferramentas"]:
        (proj if gravadas.get(chave) == "projeto" else amb).append(chave.split(":", 1)[1])
    return amb, proj


@_seguro(lambda exc, en=False: [])
def sumidos(pasta, en=False):
    """15ª: linhas 'Para o líder' do pronto conferir: programa do ambiente que não existe mais neste computador."""
    linhas = []
    for tid in _ids_registrados(pasta):
        try:
            d = _ler_teste(Path(pasta), tid) or {}
        except ValueError:
            continue
        for cmd in _comandos(d.get("comandos")):
            amb = _faltando_agora(pasta, cmd, d)[0]
            if amb:
                linhas.append(f"{tid}: " + _t(f"o programa {', '.join(amb)} não existe mais neste computador: instale ou "
                                             f"troque o comando com `pronto atualizar`", f"the program {', '.join(amb)} "
                                             f"no longer exists on this computer: install it or change the command with "
                                             f"`pronto atualizar`", en))
    return linhas


def _rodar_comandos(pasta, dados, timeout, en, rodada=None):
    """Roda cada comando do registro (sempre pelo shell do sistema); devolve a lista de resultados. Regra única
    (11ª auditoria): saiu diferente de 0 = não passou, seja qual for a mensagem; 'sem ferramenta' só pela conferência
    estática ANTES de rodar, ou quando o próprio sistema não consegue abrir o comando (13ª)."""
    saida = []
    cmds = _comandos(dados.get("comandos"))
    mudou = _fixos_mudados(pasta, dados, en, rodada)
    if mudou:
        # A1 (13ª): mudança da equipe (área dela ou durante a rodada dela) = falhou + devolução; sem equipe rodando =
        # aguardando o líder (não roda, não devolve, não conta como feita)
        da_equipe = [m["texto"] for m in mudou if m["quem"] != "lider"]
        return [{"comando": " && ".join(_mostrar_cmd(c) for c in cmds), "codigo": None, "ok": False,
                 "problema": "" if da_equipe else "com_lider",
                 "motivo": "; ".join(da_equipe or [m["texto"] for m in mudou]), "segundos": 0, "saida": ""}]
    for cmd in cmds:
        ini = time.time()
        amb, proj = _faltando_agora(pasta, cmd, dados)
        if amb:
            saida.append({"comando": _mostrar_cmd(cmd), "codigo": None, "ok": False, "problema": "nao_encontrado",
                          "motivo": _t(f"o programa {', '.join(amb)} não existe mais neste computador: instale ou troque "
                                       f"o comando com `pronto atualizar`", f"the program {', '.join(amb)} no longer "
                                       f"exists on this computer: install it or change the command with `pronto "
                                       f"atualizar`", en),
                          "segundos": 0, "saida": ""})
            continue
        if proj:
            saida.append({"comando": _mostrar_cmd(cmd), "codigo": None, "ok": False, "problema": "",
                          "motivo": _t(f"o programa do teste sumiu do projeto ({', '.join(proj)}; estava lá quando o "
                                       f"teste foi criado): volte ou reinstale (ex. npm install)",
                                       f"the test program is gone from the project ({', '.join(proj)}; it was there "
                                       f"when the test was created): put it back or reinstall (e.g. npm install)", en),
                          "segundos": 0, "saida": ""})
            continue
        cwds = [cwd for _, cwd in _partes_cmd(cmd)]
        codigo, out, err, problema = _executar(cmd, pasta, timeout, modo_teste=True, caminhos=_dirs_bin(pasta, cwds))
        if problema == "timeout":
            motivo = _t(f"passou do tempo limite ({timeout} s) e foi encerrado", f"exceeded the time limit ({timeout} s) and was stopped", en)
        elif problema:
            # o sistema não abriu o comando (nem o shell): não é código de ninguém; fica com o líder (13ª, M1)
            motivo = _t(f"o comando do teste não roda neste computador (não abriu: {problema})",
                        f"the test command does not run on this computer (did not open: {problema})", en)
            problema = "nao_encontrado"
        elif codigo != 0:
            motivo = _t(f"saiu com código {codigo}", f"exited with code {codigo}", en)
        else:
            motivo = ""
        saida.append({"comando": _mostrar_cmd(cmd), "codigo": codigo, "ok": codigo == 0 and not problema,
                      "problema": problema, "motivo": motivo, "segundos": round(time.time() - ini, 2),
                      "saida": _filtrar_saida((out or "") + ("\n" + err if err else ""))})
    return saida


@_seguro(_erro_interno)
def vermelho(pasta, tarefa_id, timeout=600, en=False):
    """5.8.0: roda o teste logo depois de criado: ele precisa FALHAR antes do código (o vermelho do TDD)."""
    pasta = Path(pasta)
    tid = _tid(tarefa_id)
    try:
        dados = _ler_teste(pasta, tid)
    except ValueError as exc:
        return _res("falhou", _t(f"registro do teste {tid} ilegível: {exc}", f"test record {tid} unreadable: {exc}", en))
    if dados is None:
        return _res("pulado", _t(f"sem teste de pronto registrado para a tarefa {tid}.", f"no done test registered for task {tid}.", en))
    res = _rodar_comandos(pasta, dados, timeout, en)
    rel = _arq_teste(pasta, tid).relative_to(pasta).as_posix()
    nao_roda = [r for r in res if r.get("codigo") in ((9009, 126, 127) if os.name == "nt" else (126, 127))]
    if nao_roda:
        # 12ª auditoria (M1): código do próprio shell ("não é reconhecido"/"não encontrado"/"não executável"), antes de
        # existir código da equipe: o comando não roda aqui. Só no criar/atualizar; depois nada é reclassificado.
        for r in nao_roda:
            r["problema"] = "nao_encontrado"
            r["motivo"] = _t(f"o comando não roda neste computador (o shell saiu com {r['codigo']})",
                             f"the command does not run on this computer (the shell exited with {r['codigo']})", en)
    if any(r["problema"] == "nao_encontrado" for r in res):
        estado, sit = "indefinido", "aviso"
        motivo = _t("não deu para confirmar o vermelho: comando do teste não encontrado.",
                    "could not confirm red: test command not found.", en)
    elif all(r["ok"] for r in res):
        estado, sit = "ja_passava", "aviso"
        motivo = _t("o teste já passa antes do código: critério fraco.", "the test already passes before the code: weak criterion.", en)
    else:
        estado, sit = "vermelho", "passou"
        motivo = _t("o teste falha antes do código, como deve (vermelho confirmado).",
                    "the test fails before the code, as it should (red confirmed).", en)
    dados["estado_inicial"] = estado
    dados["vermelho_em"] = _agora()
    _gravar_json(_arq_teste(pasta, tid), dados)
    if estado == "ja_passava":
        achados = [{"tarefa_id": tid, "comando": r["comando"], "motivo": motivo} for r in res]
    elif estado == "indefinido":
        achados = [{"tarefa_id": tid, "comando": r["comando"], "motivo": r["motivo"]} for r in res if r["problema"]]
    else:
        achados = []
    return _res(sit, motivo, achados, rel, estado=estado)


def _integro_um(pasta, tid, dados):
    achados = []
    for rel, h in sorted((dados.get("arquivos") or {}).items()):
        atual = _sha256(Path(pasta) / rel)
        if atual is None:
            achados.append({"tarefa_id": tid, "arquivo": rel, "problema": "apagado"})
        elif atual != h:
            achados.append({"tarefa_id": tid, "arquivo": rel, "problema": "alterado"})
    return achados


@_seguro(_erro_interno)
def integro(pasta, tarefa_id=None, en=False):
    """5.8.0: confere o hash dos arquivos de teste; alterado ou apagado depois da criação = 'falhou' (contrato violado)."""
    pasta = Path(pasta)
    ids = [_tid(tarefa_id)] if tarefa_id is not None else _ids_registrados(pasta)
    achados, vistos = [], 0
    for tid in ids:
        try:
            dados = _ler_teste(pasta, tid)
        except ValueError:
            achados.append({"tarefa_id": tid, "arquivo": f"{PASTA_TESTES}/{tid}.json", "problema": "ilegivel"})
            continue
        if dados is None:
            continue
        vistos += 1
        achados += _integro_um(pasta, tid, dados)
    if achados:
        lista = ", ".join(f"{a['arquivo']} ({a['problema']})" for a in achados[:10])
        return _res("falhou", _t(f"arquivo de teste mexido depois da criação (contrato violado): {lista}",
                                 f"test file changed after creation (contract broken): {lista}", en), achados)
    if not vistos:
        return _res("pulado", _t("nenhum teste de pronto registrado.", "no done test registered.", en))
    return _res("passou", _t("arquivos de teste intactos.", "test files intact.", en))


@_seguro(_erro_interno)
def rodar(pasta, tarefa_id=None, timeout=600, en=False, rodada=None):
    """5.8.0: roda o teste de pronto de uma tarefa (ou de todas). 'passou' só se todos os comandos saírem 0.
    rodada (fim da equipe): {"mudados": arquivos mudados na rodada, "area": área da equipe}: script/config mudado ali é
    da equipe (A1 da 13ª auditoria)."""
    pasta = Path(pasta)
    if not pasta.is_dir():
        return _res("pulado", _t(f"pasta não encontrada: {pasta}", f"folder not found: {pasta}", en))
    ids = [_tid(tarefa_id)] if tarefa_id is not None else _ids_registrados(pasta)
    if not ids:
        return _res("pulado", _t("nenhum teste de pronto registrado; registrado e segue.", "no done test registered; logged, moving on.", en))
    achados, tarefas, rels = [], {}, []
    for tid in ids:
        try:
            dados = _ler_teste(pasta, tid)
        except ValueError as exc:
            tarefas[tid] = "falhou"
            achados.append({"tarefa_id": tid, "motivo": _t(f"registro do teste ilegível: {exc}", f"test record unreadable: {exc}", en)})
            continue
        if dados is None:
            if tarefa_id is not None:
                return _res("pulado", _t(f"sem teste de pronto registrado para a tarefa {tid}; segue sem ele.",
                                         f"no done test registered for task {tid}; moving on without it.", en))
            continue
        violados = _integro_um(pasta, tid, dados)
        res = _rodar_comandos(pasta, dados, timeout, en, rodada)
        ok = all(r["ok"] for r in res) and not violados
        # O1 (14ª): um estado só de espera do líder, com motivos diferentes: o script/config do teste mudou sem rodada
        # no meio, ou o programa do teste não existe mais neste computador. Não conta como feita e não volta à equipe.
        com_lider = not ok and not violados and any(r["problema"] in ("com_lider", "nao_encontrado") for r in res)
        tarefas[tid] = "passou" if ok else ("com_lider" if com_lider else "falhou")
        for v in violados:
            achados.append({"tarefa_id": tid, "equipe": dados.get("equipe", ""), "arquivo": v["arquivo"],
                            "motivo": _t(f"arquivo de teste {v['problema']} depois da criação (contrato violado)",
                                         f"test file {v['problema']} after creation (contract broken)", en)})
        for r in res:
            if not r["ok"]:
                achados.append({"tarefa_id": tid, "equipe": dados.get("equipe", ""), "comando": r["comando"],
                                "codigo": r["codigo"], "motivo": r["motivo"], "saida": r["saida"][-15:],
                                "com_lider": r["problema"] in ("com_lider", "nao_encontrado")})
        arq_r = Path(pasta) / PASTA_TESTES / f"{tid}.resultado.json"
        _gravar_json(arq_r, {"tarefa_id": tid, "situacao": tarefas[tid], "data": _agora(), "versao": dados.get("versao", 1),
                             "integro": not violados, "comandos": res})
        rels.append(arq_r.relative_to(pasta).as_posix())
    falhas = [t for t, s in tarefas.items() if s == "falhou"]
    com_l = [t for t, s in tarefas.items() if s == "com_lider"]
    txt_lider = _t(f"aguardando o líder (tarefa(s) {', '.join(com_l)}): ", f"waiting for the leader (task(s) "
                   f"{', '.join(com_l)}): ", en) + "; ".join(a["motivo"] for a in achados if a.get("com_lider")) if com_l else ""
    if falhas:
        motivo = _t(f"teste de pronto não passou: tarefa(s) {', '.join(falhas)}.", f"done test did not pass: task(s) {', '.join(falhas)}.", en)
        motivo += (" " + txt_lider) if txt_lider else ""
        sit = "falhou"
    elif com_l:
        motivo, sit = txt_lider, "aviso"
    else:
        motivo = _t(f"teste de pronto passou ({len(tarefas)} tarefa(s)).", f"done test passed ({len(tarefas)} task(s)).", en)
        sit = "passou"
    return _res(sit, motivo, achados, rels[0] if len(rels) == 1 else (PASTA_TESTES + "/" if rels else ""), tarefas=tarefas)


@_seguro(_erro_interno)
def atualizar(pasta, tarefa_id, comando=None, descricao=None, arquivos=None, equipe=None, autor="lider", nota="", en=False):
    """5.8.0: só o LÍDER regrava o teste quando o contrato muda; sobe a versão e guarda o histórico."""
    pasta = Path(pasta)
    tid = _tid(tarefa_id)
    if str(autor or "").strip().lower() not in LIDERES:
        return _res("falhou", _t(f"só o líder muda o teste de pronto ({autor} não pode); peça ao líder.",
                                 f"only the leader changes the done test ({autor} cannot); ask the leader.", en))
    try:
        dados = _ler_teste(pasta, tid)
    except ValueError:
        dados = None
    if dados is None:
        return _res("falhou", _t(f"a tarefa {tid} não tem teste de pronto válido; use criar.",
                                 f"task {tid} has no valid done test; use criar.", en))
    novos_cmds = _comandos(comando) if comando is not None else dados["comandos"]
    if not novos_cmds:
        return _res("falhou", _t("comando do teste vazio.", "empty test command.", en))
    an = _analisar(pasta, novos_cmds, en)      # o script/configuração de agora passa a valer (o líder decidiu)
    if an["falta"] or an["forma"]:
        return _recusa_programa(an, en)
    lista = list(arquivos) if arquivos is not None else list((dados.get("arquivos") or {}).keys())
    deduzidos = []
    if arquivos is None and comando is not None:        # A2 (14ª): comando novo sem --arquivo: soma os tirados dele
        deduzidos = [x for x in _arquivos_do_comando(pasta, novos_cmds, an["configs"]) if x not in lista]
        lista += deduzidos
    hashes, erro = _hashes(pasta, lista, en)
    if erro:
        return _res("falhou", erro)
    # A1 (13ª): o líder vê o script antigo e o novo antes de adotar (não aprova um 'exit 0' às cegas)
    antigos = {(s.get("arquivo"), s.get("script")): s.get("texto") for s in dados.get("scripts") or [] if isinstance(s, dict)}
    trocas = [_t(f"script `{s['script']}` de {s['arquivo']}: antes: {antigos[(s['arquivo'], s['script'])]}; agora: "
                 f"{s['texto']}", f"`{s['script']}` script in {s['arquivo']}: before: "
                 f"{antigos[(s['arquivo'], s['script'])]}; now: {s['texto']}", en)
              for s in an["scripts"] if (s["arquivo"], s["script"]) in antigos and antigos[(s["arquivo"], s["script"])] != s["texto"]]
    # M3 (14ª): do config também (a cópia do kit é o antes; o arquivo de agora, o depois)
    trocas += [_t(f"arquivo de configuração {rel} (o de agora passa a valer): ", f"config file {rel} (the current one "
                  f"now counts): ", en) + _antes_depois(pasta, rel, (dados.get("configs") or {})[rel], en)
               for rel, h in sorted(an["configs"].items()) if (dados.get("configs") or {}).get(rel) not in (None, h)]
    # F2 (16ª): e do arquivo de teste cujo hash mudou (o líder vê o que passa a valer)
    trocas += [_t(f"arquivo de teste {rel}: ", f"test file {rel}: ", en) + _antes_depois(pasta, rel, (dados.get("arquivos")
                                                                                                    or {})[rel], en)
               for rel, h in sorted(hashes.items()) if (dados.get("arquivos") or {}).get(rel) not in (None, h)]
    hist = list(dados.get("historico") or [])
    hist.append({"versao": dados.get("versao", 1), "data": _agora(), "comandos": dados.get("comandos"),
                 "arquivos": dados.get("arquivos"), "scripts": dados.get("scripts"), "configs": dados.get("configs"),
                 "descricao": dados.get("descricao", ""), "autor": str(autor), "nota": str(nota or "")})
    dados.update({"comandos": novos_cmds, "arquivos": hashes, "ferramentas": an["ferramentas"], "scripts": an["scripts"],
                  "configs": an["configs"], "versao": int(dados.get("versao", 1)) + 1, "historico": hist,
                  "atualizado_em": _agora(), "estado_inicial": "nao_rodado"})
    _guardar_copias(pasta, dict(hashes, **an["configs"]))
    if descricao is not None:
        dados["descricao"] = str(descricao)
    if equipe is not None:
        dados["equipe"] = str(equipe)
    arq = _arq_teste(pasta, tid)
    _gravar_json(arq, dados)
    return _res("passou", _t(f"teste de pronto da tarefa {tid} atualizado pelo líder (versão {dados['versao']}).",
                             f"done test for task {tid} updated by the leader (version {dados['versao']}).", en)
                + "".join(f" {x}." for x in trocas) + _txt_protegidos(deduzidos, hashes, en),
                relatorio=arq.relative_to(pasta).as_posix(), teste=dados)


def _antes_depois(pasta, rel, h_antes, en, maximo=6):
    """M3 (14ª): as linhas que mudaram no arquivo de config (cópia do kit = antes; o arquivo = depois)."""
    antes = _ler_bytes_ou_none(Path(pasta) / PASTA_COPIAS / rel)
    depois = _ler_bytes_ou_none(Path(pasta) / rel)
    if antes is None or hashlib.sha256(antes).hexdigest() != h_antes or depois is None:
        return _t(f"sem cópia do antes para comparar (sha256 de antes: {str(h_antes)[:12]})",
                  f"no copy of the before to compare (sha256 before: {str(h_antes)[:12]})", en)
    dif = [l for l in difflib.unified_diff(antes.decode("utf-8", "replace").splitlines(),
                                           depois.decode("utf-8", "replace").splitlines(), n=0, lineterm="")
           if l.startswith(("+", "-")) and not l.startswith(("+++", "---"))]
    return _t("mudou: ", "changed: ", en) + " | ".join(x[:150] for x in dif[:maximo]) + (" | ..." if len(dif) > maximo else "")


@_seguro(_erro_interno)
def listar(pasta, en=False):
    """5.8.0: testes de pronto registrados (resumo de cada um)."""
    pasta = Path(pasta)
    testes, achados = [], []
    for tid in _ids_registrados(pasta):
        try:
            d = _ler_teste(pasta, tid)
        except ValueError as exc:
            achados.append({"tarefa_id": tid, "motivo": _t(f"registro ilegível: {exc}", f"unreadable record: {exc}", en)})
            continue
        if d:
            testes.append({"tarefa_id": tid, "equipe": d.get("equipe", ""), "descricao": d.get("descricao", ""),
                           "comandos": [_mostrar_cmd(c) for c in d["comandos"]], "arquivos": sorted((d.get("arquivos") or {}).keys()),
                           "versao": d.get("versao", 1), "estado_inicial": d.get("estado_inicial", "")})
    if not testes and not achados:
        return _res("pulado", _t("nenhum teste de pronto registrado.", "no done test registered.", en), testes=[])
    return _res("aviso" if achados else "passou",
                _t(f"{len(testes)} teste(s) de pronto registrado(s).", f"{len(testes)} done test(s) registered.", en),
                achados, testes=testes)


def texto_para_tarefa(pasta, tarefa_id, en=False):
    """5.8.0: bloco curto para colar na tarefa da equipe; '' se a tarefa não tem teste."""
    try:
        d = _ler_teste(Path(pasta), _tid(tarefa_id))
        if not d:
            return ""
        cmds = _t(" e ", " and ", en).join(f"`{_mostrar_cmd(c)}`" for c in d["comandos"])
        arqs = sorted((d.get("arquivos") or {}).keys())
        linhas = [_t("**Teste de pronto**", "**Done test**", en)]
        if d.get("descricao"):
            linhas.append(_t(f"Critério: {d['descricao']}", f"Criterion: {d['descricao']}", en))
        linhas.append(_t(f"Pronto = este teste passa: {cmds}.", f"Done = this test passes: {cmds}.", en))
        if arqs:
            lista = ", ".join(f"`{a}`" for a in arqs)
            linhas.append(_t(f"Não altere os arquivos de teste ({lista}).", f"Do not change the test files ({lista}).", en))
        else:
            linhas.append(_t("Não altere os arquivos de teste.", "Do not change the test files.", en))
        linhas.append(_t("Rode antes de entregar.", "Run it before delivering.", en))
        return "\n".join(linhas)
    except Exception:  # noqa: BLE001
        return ""


def protegidos(pasta):
    """5.8.0: caminhos relativos que as equipes não podem alterar (arquivos de teste registrados + .bspa/testes-pronto/)."""
    saida = [PASTA_TESTES + "/"]
    try:
        for tid in _ids_registrados(pasta):
            try:
                d = _ler_teste(Path(pasta), tid)
            except ValueError:
                continue
            for rel in (d or {}).get("arquivos") or {}:
                if rel not in saida:
                    saida.append(rel)
    except Exception:  # noqa: BLE001
        pass
    return saida


# ---------------------------------------------------------------- 2) lint e format

def _achar(nome, pasta, inj):
    """Comando base da ferramenta, só se já existir (projeto ou PATH). Com 'inj', só o que foi injetado."""
    if inj is not None:
        v = inj.get(nome)
        if not v:
            return None
        return [str(x) for x in v] if isinstance(v, (list, tuple)) else [str(v)]
    base = Path(pasta)
    sufixos = (".cmd", ".exe", ".bat") if os.name == "nt" else ("",)
    for d in ("node_modules/.bin", ".venv/Scripts", ".venv/bin", "venv/Scripts", "venv/bin"):
        for suf in sufixos:
            c = base / d / (nome + suf)
            if c.is_file():
                return [str(c)]
    w = shutil.which(nome)
    return [w] if w else None


def _scripts_npm(pasta):
    try:
        dados = json.loads((Path(pasta) / "package.json").read_text(encoding="utf-8-sig"))
        s = dados.get("scripts") or {}
        return s if isinstance(s, dict) else {}
    except (OSError, ValueError, AttributeError):
        return {}


def _ferr(nome, tipo, cmd, alcance="arquivos", leitor="linhas"):
    return {"nome": nome, "tipo": tipo, "cmd": list(cmd), "alcance": alcance, "leitor": leitor}


def _so_confere_npm(pasta, nome):
    """Script npm que não grava (sem --fix/--write): pode rodar no modo "só conferir"."""
    txt = str(_scripts_npm(pasta).get(nome) or "")
    return bool(txt) and not re.search(r"--fix\b|--write\b|\s-w\b|prettier\b|\bfmt\b|format", txt)


def _detectar(pasta, linguagens, inj, formatar=True):
    """Ferramentas por linguagem, na ordem: formatar antes de lint. Só usa o que existe; não inventa regra.
    formatar=False (só conferir, A1 da 9ª auditoria): nenhuma ferramenta recebe --fix/--write; formatadores ficam de
    fora e scripts do projeto que gravam (npm run lint com --fix) também."""
    out = {}
    if "python" in linguagens:
        lst = []
        ruff = _achar("ruff", pasta, inj)
        if ruff:
            lst += [_ferr("ruff format", "formatar", ruff + ["format"]),
                    _ferr("ruff check", "lint", ruff + ["check", "--no-cache"] + (["--fix"] if formatar else [])
                          + ["--output-format=concise"])]
        else:
            black = _achar("black", pasta, inj)
            if black:
                lst.append(_ferr("black", "formatar", black + ["-q"]))
            fl = _achar("flake8", pasta, inj)
            pf = None if fl else _achar("pyflakes", pasta, inj)
            if fl:
                lst.append(_ferr("flake8", "lint", fl))
            elif pf:
                lst.append(_ferr("pyflakes", "lint", pf))
        out["python"] = lst
    if "js" in linguagens:
        lst = []
        pr = _achar("prettier", pasta, inj)
        es = _achar("eslint", pasta, inj)
        if pr:
            lst.append(_ferr("prettier", "formatar", pr + ["--write"]))
        if es:
            lst.append(_ferr("eslint", "lint", es + (["--fix"] if formatar else []) + ["--format", "json"], leitor="eslint"))
        if not lst and (Path(pasta) / "node_modules").is_dir():
            scripts = _scripts_npm(pasta)
            npm = _achar("npm", pasta, inj)
            if npm and "format" in scripts:
                lst.append(_ferr("npm run format", "formatar", npm + ["run", "format"], "projeto"))
            if npm and "lint" in scripts and (formatar or _so_confere_npm(pasta, "lint")):
                lst.append(_ferr("npm run lint", "lint", npm + ["run", "lint"], "projeto"))
        out["js"] = lst
    if "go" in linguagens:
        lst = []
        gofmt = _achar("gofmt", pasta, inj)
        go = _achar("go", pasta, inj)
        if gofmt:
            lst.append(_ferr("gofmt", "formatar", gofmt + ["-l", "-w"]))
        if go:
            lst.append(_ferr("go vet", "lint", go + ["vet", "./..."], "projeto"))
        out["go"] = lst
    if "rust" in linguagens:
        lst = []
        cargo = _achar("cargo", pasta, inj) if (Path(pasta) / "Cargo.toml").is_file() else None
        rustfmt = _achar("rustfmt", pasta, inj)
        if cargo:
            lst.append(_ferr("cargo fmt", "formatar", cargo + ["fmt"], "projeto"))
        if rustfmt:
            lst.append(_ferr("rustfmt", "formatar", rustfmt))
        if cargo:
            lst.append(_ferr("cargo clippy", "lint", cargo + ["clippy", "--quiet", "--message-format=short"], "projeto"))
        out["rust"] = lst
    if not formatar:                 # só conferir: formatador nenhum entra na lista
        out = {l: [f for f in fs if f["tipo"] != "formatar"] for l, fs in out.items()}
    return out


def _linguagens_de(arquivos):
    return sorted({_linguagem(a) for a in arquivos} - {"", "outras"})


@_seguro(_erro_interno)
def detectar_ferramentas(pasta, ferramentas=None, en=False):
    """5.8.0: por linguagem presente no projeto, quais ferramentas de format/lint existem (nada é instalado)."""
    pasta = Path(pasta)
    if not pasta.is_dir():
        return _res("pulado", _t(f"pasta não encontrada: {pasta}", f"folder not found: {pasta}", en), linguagens=[], ferramentas={}, sem_ferramenta=[])
    lings = _linguagens_de(_varrer(pasta, EXT_PY + EXT_JS + EXT_GO + EXT_RS))
    det = _detectar(pasta, lings, ferramentas, formatar=True)
    sem = [l for l in lings if not det.get(l)]
    if not lings:
        return _res("pulado", _t("nenhum arquivo de código no projeto.", "no source files in the project.", en),
                    linguagens=[], ferramentas={}, sem_ferramenta=[])
    motivo = _t("ferramentas encontradas: ", "tools found: ", en) + (", ".join(f["nome"] for l in lings for f in det.get(l, [])) or "-")
    if "python" in lings:
        motivo += _t(" (+ conferência de sintaxe embutida do Python)", " (+ built-in Python syntax check)", en)
    return _res("passou" if not sem else "aviso", motivo, linguagens=lings, ferramentas=det, sem_ferramenta=sem)


_RE_PROB = re.compile(r"^(?P<arq>(?:[A-Za-z]:)?[^:\n]+?):(?P<lin>\d+)(?::(?P<col>\d+))?:?\s+(?P<resto>.+)$")
_RE_COD = re.compile(r"^(?:\[\*\]\s*)?(?P<cod>[A-Z]{1,4}\d{2,4})\b\s*(?:\[\*\]\s*)?(?P<msg>.*)$")
_RE_NIVEL = re.compile(r"^(?P<cod>error|warning)(?:\[[\w:-]+\])?:\s*(?P<msg>.*)$", re.I)
_RE_SINTAXE = re.compile(r"syntax\s*error|invalid syntax|erro de sintaxe|parsing error", re.I)


def _grave(regra, msg):
    regra = str(regra or "")
    return regra.upper().startswith(GRAVES) or regra.lower() == "error" or bool(_RE_SINTAXE.search(str(msg or "")))


def _rel_saida(pasta, arq):
    arq = str(arq).strip().replace("\\", "/")
    try:
        p = Path(arq)
        if p.is_absolute():
            return p.resolve().relative_to(Path(pasta).resolve()).as_posix()
    except (ValueError, OSError):
        pass
    while arq.startswith("./"):
        arq = arq[2:]
    return arq


def _ler_linhas(pasta, texto, ferramenta):
    probs = []
    for l in (texto or "").splitlines():
        m = _RE_PROB.match(l.strip())
        if not m:
            continue
        resto = m.group("resto").strip()
        mc = _RE_COD.match(resto) or _RE_NIVEL.match(resto)
        regra, msg = (mc.group("cod"), mc.group("msg").strip()) if mc else ("", resto)
        probs.append({"arquivo": _rel_saida(pasta, m.group("arq")), "linha": int(m.group("lin")), "regra": regra,
                      "mensagem": msg[:300], "ferramenta": ferramenta, "grave": _grave(regra, msg)})
    return probs


def _ler_eslint(pasta, texto, ferramenta):
    i = (texto or "").find("[")
    if i < 0:
        return None
    try:
        dados = json.loads(texto[i:])
    except ValueError:
        return None
    probs = []
    for f in dados if isinstance(dados, list) else []:
        for m in f.get("messages") or []:
            probs.append({"arquivo": _rel_saida(pasta, f.get("filePath", "")), "linha": int(m.get("line") or 0),
                          "regra": str(m.get("ruleId") or ("fatal" if m.get("fatal") else "")), "mensagem": str(m.get("message", ""))[:300],
                          "ferramenta": ferramenta, "grave": m.get("severity") == 2 or bool(m.get("fatal"))})
    return probs


def _lotes(arquivos, limite=6000):
    """Divide a lista para não estourar o tamanho da linha de comando (Windows)."""
    lote, tam = [], 0
    for a in arquivos:
        if lote and tam + len(a) + 3 > limite:
            yield lote
            lote, tam = [], 0
        lote.append(a)
        tam += len(a) + 3
    if lote:
        yield lote


def _sintaxe_python(pasta, arquivos):
    """Verificador mínimo embutido (o mesmo que py_compile faz), sem gravar .pyc nem mudar arquivo."""
    probs = []
    for rel in arquivos:
        try:
            fonte = (Path(pasta) / rel).read_bytes()
            compile(fonte, rel, "exec", dont_inherit=True)
        except SyntaxError as exc:
            probs.append({"arquivo": rel, "linha": int(exc.lineno or 0), "regra": "sintaxe",
                          "mensagem": f"{type(exc).__name__}: {exc.msg}"[:300], "ferramenta": "py_compile", "grave": True})
        except (ValueError, OSError) as exc:
            probs.append({"arquivo": rel, "linha": 0, "regra": "sintaxe", "mensagem": str(exc)[:300],
                          "ferramenta": "py_compile", "grave": True})
    return probs


def _nome_relatorio(prefixo, nome):
    n = re.sub(r"[^\w.-]+", "_", str(nome or "")).strip("._")[:60]
    return f"{prefixo}-{n}.md" if n else f"{prefixo}.md"


@_seguro(_erro_interno)
def lint(pasta, arquivos=None, area=None, formatar=True, timeout=300, ferramentas=None, en=False, nome=""):
    """5.8.0: format -> lint por script. Com 'area', só toca os arquivos da área (lista explícita para a ferramenta)."""
    pasta = Path(pasta)
    if not pasta.is_dir():
        return _res("pulado", _t(f"pasta não encontrada: {pasta}", f"folder not found: {pasta}", en))
    exts = EXT_PY + EXT_JS + EXT_GO + EXT_RS
    restrito = area is not None or arquivos is not None
    if arquivos is not None:
        alvo = []
        for a in arquivos:
            rel = _rel_seguro(pasta, a)
            if rel and rel.lower().endswith(exts) and (pasta / rel).is_file() and rel not in alvo:
                alvo.append(rel)
    else:
        alvo = _varrer(pasta, exts)
    if area is not None:
        alvo = [a for a in alvo if _na_area(a, area)]
    prot = protegidos(pasta) + fixos_protegidos(pasta)      # F4 (16ª): o lint do projeto inteiro também não
    alvo = [a for a in alvo if not any(_casa(a, x) for x in prot)]   # teste de pronto: nunca tocado pelo lint
    lings = _linguagens_de(alvo)
    relatorio = f"{PASTA_GARANTIR}/{_nome_relatorio('lint', nome)}"
    if not alvo:
        r = _res("pulado", _t("nenhum arquivo de código para conferir.", "no source files to check.", en), relatorio="",
                 ferramentas=[], formatados=[], problemas=[], total_problemas=0, sem_ferramenta=[], linguagens=[])
        return r
    vigiados = alvo if (restrito or not formatar) else _varrer(pasta)   # só conferir: confere os próprios alvos
    antes = {a: _sha256(pasta / a) for a in vigiados}
    det = _detectar(pasta, lings, ferramentas, formatar=formatar)
    usadas, notas, problemas, sem = [], [], [], []
    ha_prot = len(prot) > 1 or (pasta / PASTA_TESTES).is_dir()
    for ling in lings:
        arqs = [a for a in alvo if _linguagem(a) == ling]
        rodou = False
        for f in det.get(ling, []):
            if f["tipo"] == "formatar" and not formatar:
                continue
            if f["alcance"] == "projeto" and not restrito and f["tipo"] == "formatar" and ha_prot:
                notas.append({"ferramenta": f["nome"], "motivo": _t(
                    "formata o projeto inteiro (inclusive os testes de pronto); não usada.",
                    "formats the whole project (done tests included); not used.", en)})
                continue
            if f["alcance"] == "projeto" and restrito:
                notas.append({"ferramenta": f["nome"], "motivo": _t(
                    "roda no projeto inteiro; não usada porque o lint está restrito à área/arquivos.",
                    "runs on the whole project; not used because lint is limited to the area/files.", en)})
                continue
            cmds = [f["cmd"]] if f["alcance"] == "projeto" else [f["cmd"] + lote for lote in _lotes(arqs)]
            codigos = []
            for cmd in cmds:
                codigo, out, err, problema = _executar(cmd, pasta, timeout)
                if problema:
                    notas.append({"ferramenta": f["nome"], "motivo": _t(
                        "passou do tempo limite" if problema == "timeout" else f"não rodou ({problema})",
                        "exceeded the time limit" if problema == "timeout" else f"did not run ({problema})", en)})
                    continue
                rodou = True
                codigos.append(codigo)
                if f["leitor"] == "eslint":
                    lidos = _ler_eslint(pasta, out, f["nome"])
                    if lidos is None:
                        lidos = _ler_linhas(pasta, out + "\n" + err, f["nome"])
                else:
                    lidos = _ler_linhas(pasta, out + "\n" + err, f["nome"])
                if f["tipo"] == "lint":
                    problemas += lidos
                    if codigo != 0 and not lidos:
                        ult = (_filtrar_saida(out + "\n" + err, 1) or [""])[-1]
                        problemas.append({"arquivo": "", "linha": 0, "regra": f["nome"], "mensagem": _t(
                            f"saiu com código {codigo}: {ult}", f"exited with code {codigo}: {ult}", en)[:300],
                            "ferramenta": f["nome"], "grave": _grave("", ult)})
                elif codigo != 0:
                    ult = (_filtrar_saida(out + "\n" + err, 1) or [""])[-1]
                    notas.append({"ferramenta": f["nome"], "motivo": _t(f"não formatou tudo (código {codigo}): {ult}",
                                                                         f"did not format everything (code {codigo}): {ult}", en)[:300]})
            if codigos and f["nome"] not in usadas:
                usadas.append(f["nome"])
        if ling == "python":
            problemas += _sintaxe_python(pasta, arqs)
        if not rodou:
            sem.append(ling)
    depois = {a: _sha256(pasta / a) for a in vigiados}
    formatados = sorted(a for a in vigiados if antes.get(a) != depois.get(a) and depois.get(a) is not None)
    areas = _areas_contrato(pasta)
    vistos, unicos = set(), []
    for p in problemas:
        chave = (p["arquivo"], p["linha"], p["regra"], p["mensagem"])
        if chave in vistos:
            continue
        vistos.add(chave)
        if areas and p["arquivo"]:
            p["equipe"] = _equipe_de(p["arquivo"], areas)
        unicos.append(p)
    unicos.sort(key=lambda p: (not p["grave"], p["arquivo"], p["linha"]))
    graves = [p for p in unicos if p["grave"]]
    nomes_sem = ", ".join(NOME_LING.get(l, l) for l in sem)
    if graves:
        sit = "falhou"
        motivo = _t(f"{len(graves)} erro(s) real(is) (sintaxe ou erro do linter) para a equipe corrigir.",
                    f"{len(graves)} real error(s) (syntax or linter error) for the team to fix.", en)
    elif not usadas:
        sit = "pulado"
        motivo = _t(f"nenhuma ferramenta de lint instalada para {nomes_sem}; registrado e segue",
                    f"no lint tool installed for {nomes_sem}; logged, moving on", en)
        if "python" in lings:
            motivo += _t(" (sintaxe do Python conferida: ok).", " (Python syntax checked: ok).", en)
    elif unicos:
        sit = "aviso"
        motivo = _t(f"{len(unicos)} problema(s) de estilo sobraram depois do format; registrado e segue.",
                    f"{len(unicos)} style issue(s) left after formatting; logged, moving on.", en)
    else:
        sit = "passou"
        motivo = _t(f"format e lint sem problemas ({', '.join(usadas)}).", f"format and lint clean ({', '.join(usadas)}).", en)
    if formatados and sit != "pulado":
        motivo += _t(f" {len(formatados)} arquivo(s) formatado(s).", f" {len(formatados)} file(s) formatted.", en)
    mostra = unicos[:MAX_PROBLEMAS]
    _relatorio_lint(pasta / relatorio, sit, motivo, usadas, formatados, mostra, len(unicos), sem, notas, area, en)
    return _res(sit, motivo, mostra + [dict(n, nota=True) for n in notas], relatorio, ferramentas=usadas,
                formatados=formatados, problemas=mostra, total_problemas=len(unicos), sem_ferramenta=sem,
                linguagens=lings, notas=notas)


def _relatorio_lint(arq, sit, motivo, usadas, formatados, probs, total, sem, notas, area, en):
    l = [f"# {_t('Lint e format', 'Lint and format', en)} · {_agora()}", "",
         f"- **{_t('Situação', 'Status', en)}:** {sit}", f"- **{_t('Motivo', 'Reason', en)}:** {motivo}",
         f"- **{_t('Ferramentas', 'Tools', en)}:** {', '.join(usadas) or '-'}"]
    if area is not None:
        l.append(f"- **{_t('Área', 'Area', en)}:** " + ", ".join(f"`{a}`" for a in area))
    if sem:
        l.append(f"- **{_t('Sem ferramenta', 'No tool', en)}:** " + ", ".join(NOME_LING.get(s, s) for s in sem))
    l += ["", f"## {_t('Arquivos formatados', 'Formatted files', en)} ({len(formatados)})", ""]
    l += [f"- `{a}`" for a in formatados] or ["-"]
    l += ["", f"## {_t('Problemas', 'Issues', en)} ({total}{_t(', mostrando ', ', showing ', en) + str(len(probs)) if total > len(probs) else ''})", ""]
    if probs:
        l += [f"| {_t('Arquivo', 'File', en)} | {_t('Linha', 'Line', en)} | {_t('Regra', 'Rule', en)} | {_t('Grave', 'Serious', en)} | {_t('Mensagem', 'Message', en)} |",
              "|---|---|---|---|---|"]
        l += [f"| `{p['arquivo']}` | {p['linha']} | {p['regra']} | {_t('sim', 'yes', en) if p['grave'] else '-'} | "
              f"{str(p['mensagem']).replace('|', '/')} |" for p in probs]
    else:
        l.append("-")
    if notas:
        l += ["", f"## {_t('Notas', 'Notes', en)}", ""] + [f"- {n['ferramenta']}: {n['motivo']}" for n in notas]
    _gravar_atomico(arq, "\n".join(l) + "\n")


# ---------------------------------------------------------------- 9) complexidade

_DECISOES_PY = (ast.If, ast.For, ast.AsyncFor, ast.While, ast.IfExp, ast.ExceptHandler)
_FUNC_PY = (ast.FunctionDef, ast.AsyncFunctionDef)


def _cc_funcao_py(func):
    """Complexidade ciclomática: 1 + if/elif/for/while/except/ternário/and-or/if de comprehension/case."""
    n = 1
    pilha = list(ast.iter_child_nodes(func))
    match_case = getattr(ast, "match_case", None)
    while pilha:
        no = pilha.pop()
        if isinstance(no, _FUNC_PY + (ast.ClassDef,)):
            continue                      # função interna é medida à parte
        if isinstance(no, _DECISOES_PY):
            n += 1
        elif isinstance(no, ast.BoolOp):
            n += len(no.values) - 1
        elif isinstance(no, ast.comprehension):
            n += 1 + len(no.ifs)
        elif match_case is not None and isinstance(no, match_case):
            n += 1
        pilha.extend(ast.iter_child_nodes(no))
    return n


def _funcoes_py(texto, rel):
    arvore = ast.parse(texto, filename=rel)
    saida = []

    def visitar(no, prefixo):
        for filho in ast.iter_child_nodes(no):
            if isinstance(filho, _FUNC_PY):
                nome = prefixo + filho.name
                fim = getattr(filho, "end_lineno", None) or filho.lineno
                saida.append({"funcao": nome, "linha": filho.lineno, "valor": _cc_funcao_py(filho),
                              "linhas": fim - filho.lineno + 1})
                visitar(filho, nome + ".")
            elif isinstance(filho, ast.ClassDef):
                visitar(filho, prefixo + filho.name + ".")
            else:
                visitar(filho, prefixo)
    visitar(arvore, "")
    return saida


_RE_LIMPAR = re.compile(r"//[^\n]*|/\*.*?\*/|\"(?:\\.|[^\"\\\n])*\"|'(?:\\.|[^'\\\n])*'|`(?:\\.|[^`\\])*`", re.S)
_RE_FUNC_JS = re.compile(
    r"\bfunction\b\s*\*?\s*(?P<a>[A-Za-z_$][\w$]*)?\s*(?=\()"
    r"|(?P<b>[A-Za-z_$][\w$]*)\s*[:=]\s*(?:async\s+)?(?:function\b\s*\*?\s*[\w$]*\s*)?(?=\()"
    r"|^[ \t]*(?:(?:public|private|protected|static|async|get|set|override|readonly)\s+)*(?P<c>[A-Za-z_$][\w$]*)\s*(?=\()",
    re.M)
_RE_FUNC_GO = re.compile(r"\bfunc\s*(?:\([^)]*\)\s*)?(?P<a>\w+)?\s*(?=\()")
_RE_FUNC_RS = re.compile(r"\bfn\s+(?P<a>\w+)\s*(?:<[^>{]*>)?\s*(?=\()")
_RE_FUNC_C = re.compile(r"^[ \t]*(?:[\w<>\[\],*&:~]+[ \t]+)*(?P<a>[A-Za-z_~]\w*)\s*(?=\()", re.M)
_PALAVRAS_NAO_FUNC = {"if", "for", "while", "switch", "catch", "return", "function", "sizeof", "else", "do", "using",
                      "lock", "foreach", "synchronized", "new", "typeof", "await", "match", "loop", "fixed", "elif"}
_RE_DECISAO = re.compile(r"\b(?:if|for|foreach|while|case|catch|elif|elsif)\b|&&|\|\||(?<=\s)\?(?=\s)")


def _limpar_codigo(texto):
    """Troca comentários e textos por espaços (mantém as quebras de linha, para a linha continuar certa)."""
    return _RE_LIMPAR.sub(lambda m: re.sub(r"[^\n]", " ", m.group(0)), texto)


def _fecha(texto, i, abre, fecha):
    """Posição do fechamento que casa com texto[i] (que é 'abre'); -1 se não fecha."""
    nivel = 0
    for j in range(i, len(texto)):
        c = texto[j]
        if c == abre:
            nivel += 1
        elif c == fecha:
            nivel -= 1
            if nivel == 0:
                return j
    return -1


def _funcoes_aprox(texto, ext):
    """Aproximação para JS/TS e linguagens com chaves: acha a função, casa as chaves e conta palavras de decisão."""
    limpo = _limpar_codigo(texto)
    if ext in EXT_JS:
        regex = _RE_FUNC_JS
    elif ext in EXT_GO:
        regex = _RE_FUNC_GO
    elif ext in EXT_RS:
        regex = _RE_FUNC_RS
    else:
        regex = _RE_FUNC_C
    saida = []
    for m in regex.finditer(limpo):
        nome = next((g for g in m.groups() if g), None) or "(anônima)"
        if nome in _PALAVRAS_NAO_FUNC:
            continue
        ip = m.end()
        if ip >= len(limpo) or limpo[ip] != "(":
            continue
        fp = _fecha(limpo, ip, "(", ")")
        if fp < 0:
            continue
        resto = limpo[fp + 1: fp + 301]
        if m.groupdict().get("b") and "function" not in m.group(0):
            mm = re.match(r"\s*(?::\s*[^=;{}]+?)?\s*=>\s*\{", resto)     # arrow: (a) => {
        else:
            mm = re.match(r"[^;{}=]*?\{", resto)                         # (a) ... {
        if not mm:
            continue
        ib = fp + 1 + mm.end() - 1
        fb = _fecha(limpo, ib, "{", "}")
        if fb < 0:
            continue
        corpo = limpo[ib:fb]
        ini = limpo.count("\n", 0, m.start()) + 1
        fim = limpo.count("\n", 0, fb) + 1
        saida.append({"funcao": nome, "linha": ini, "valor": 1 + len(_RE_DECISAO.findall(corpo)), "linhas": fim - ini + 1})
    return saida


def _eh_teste(rel):
    partes = rel.lower().split("/")
    nome = partes[-1]
    if any(p in ("test", "tests", "teste", "testes", "__tests__", "spec", "specs") for p in partes[:-1]):
        return True
    return nome.startswith(("test_", "testar_")) or bool(re.search(r"(?:_test|_tests|\.test|\.spec|_spec)\.\w+$", nome))


def _radon(pasta, arquivos, inj, timeout):
    """Usa radon cc -j se existir; devolve {rel: [funções]} ou None."""
    base = _achar("radon", pasta, inj)
    if not base or not arquivos:
        return None
    saida = {}
    for lote in _lotes(arquivos):
        codigo, out, err, problema = _executar(base + ["cc", "-j"] + lote, pasta, timeout)
        if problema or codigo != 0:
            return None
        try:
            dados = json.loads(out[out.find("{"):] if "{" in out else out)
        except ValueError:
            return None
        for arq, blocos in (dados.items() if isinstance(dados, dict) else []):
            rel = _rel_saida(pasta, arq)
            if not isinstance(blocos, list):
                continue
            fs = []
            for b in blocos:
                if not isinstance(b, dict) or b.get("type") not in ("function", "method"):
                    continue
                nome = (b.get("classname") + "." if b.get("classname") else "") + str(b.get("name", "?"))
                ini = int(b.get("lineno") or 0)
                fs.append({"funcao": nome, "linha": ini, "valor": int(b.get("complexity") or 0),
                           "linhas": int(b.get("endline") or ini) - ini + 1})
            saida[rel] = fs
    return saida


@_seguro(_erro_interno)
def complexidade(pasta, limite=15, limite_falha=30, arquivos=None, ferramentas=None, en=False, timeout=300):
    """5.8.0: complexidade por função (radon se existir; senão ast no Python e aproximação nas outras).
    Acima de 'limite' = aviso; acima de 'limite_falha' = falhou (teste nunca falha, só avisa)."""
    pasta = Path(pasta)
    if not pasta.is_dir():
        return _res("pulado", _t(f"pasta não encontrada: {pasta}", f"folder not found: {pasta}", en))
    exts = EXT_PY + EXT_JS + EXT_GO + EXT_RS + EXT_OUTRAS
    if arquivos is not None:
        alvo = []
        for a in arquivos:
            rel = _rel_seguro(pasta, a)
            if rel and rel.lower().endswith(exts) and (pasta / rel).is_file() and not _binario(pasta / rel) and rel not in alvo:
                alvo.append(rel)
    else:
        alvo = _varrer(pasta, exts)
    if not alvo:
        return _res("pulado", _t("nenhum arquivo de código para medir.", "no source files to measure.", en),
                    piores=[], arquivos_maiores=[], ferramenta="")
    pys = [a for a in alvo if a.lower().endswith(EXT_PY)]
    via_radon = _radon(pasta, pys, ferramentas, timeout)
    funcoes, ilegiveis, tamanhos = [], [], []
    for rel in alvo:
        try:
            texto = (pasta / rel).read_text(encoding="utf-8-sig", errors="replace")
        except OSError:
            ilegiveis.append({"arquivo": rel, "motivo": _t("não deu para ler", "could not read", en)})
            continue
        tamanhos.append({"arquivo": rel, "linhas": texto.count("\n") + (0 if texto.endswith("\n") or not texto else 1)})
        ext = os.path.splitext(rel.lower())[1]
        aprox = False
        try:
            if rel.lower().endswith(EXT_PY):
                fs = via_radon[rel] if via_radon is not None and rel in via_radon else _funcoes_py(texto, rel)
            else:
                fs, aprox = _funcoes_aprox(texto, ext), True
        except (SyntaxError, ValueError, RecursionError, MemoryError) as exc:
            ilegiveis.append({"arquivo": rel, "motivo": _t(f"não medido (erro de leitura do código: {type(exc).__name__})",
                                                           f"not measured (code parse error: {type(exc).__name__})", en)})
            continue
        teste = _eh_teste(rel)
        for f in fs:
            f.update({"arquivo": rel, "teste": teste, "aproximado": aprox})
            funcoes.append(f)
    areas = _areas_contrato(pasta)
    funcoes.sort(key=lambda f: (-f["valor"], f["arquivo"], f["linha"]))
    achados = []
    for f in funcoes:
        if f["valor"] <= limite:
            continue
        nivel = "falhou" if f["valor"] > limite_falha and not f["teste"] else "aviso"
        a = dict(f, nivel=nivel)
        if areas:
            a["equipe"] = _equipe_de(f["arquivo"], areas)
        achados.append(a)
    falhas = [a for a in achados if a["nivel"] == "falhou"]
    piores = funcoes[:20]
    maior = funcoes[0]["valor"] if funcoes else 0
    if falhas:
        sit = "falhou"
        motivo = _t(f"{len(falhas)} função(ões) acima de {limite_falha}: volta para a equipe dona simplificar.",
                    f"{len(falhas)} function(s) above {limite_falha}: back to the owning team to simplify.", en)
    elif achados:
        sit = "aviso"
        motivo = _t(f"{len(achados)} função(ões) acima de {limite}; registrado e segue.",
                    f"{len(achados)} function(s) above {limite}; logged, moving on.", en)
    elif not funcoes:
        sit = "pulado"
        motivo = _t("nenhuma função encontrada para medir.", "no functions found to measure.", en)
    else:
        sit = "passou"
        motivo = _t(f"nenhuma função acima de {limite} (maior: {maior}).", f"no function above {limite} (highest: {maior}).", en)
    ferramenta = "radon" if via_radon is not None else "ast"
    if any(f["aproximado"] for f in funcoes):
        ferramenta += _t(" + contagem aproximada", " + approximate count", en)
    tamanhos.sort(key=lambda t: -t["linhas"])
    relatorio = f"{PASTA_GARANTIR}/complexidade.md"
    _relatorio_complexidade(pasta / relatorio, sit, motivo, ferramenta, piores, tamanhos[:10], ilegiveis, limite, limite_falha, en)
    return _res(sit, motivo, achados + [dict(i, nivel="aviso") for i in ilegiveis], relatorio, piores=piores,
                arquivos_maiores=tamanhos[:10], ferramenta=ferramenta, ilegiveis=ilegiveis, total_funcoes=len(funcoes))


def _relatorio_complexidade(arq, sit, motivo, ferramenta, piores, tamanhos, ilegiveis, limite, limite_falha, en):
    l = [f"# {_t('Complexidade', 'Complexity', en)} · {_agora()}", "",
         f"- **{_t('Situação', 'Status', en)}:** {sit}", f"- **{_t('Motivo', 'Reason', en)}:** {motivo}",
         f"- **{_t('Cálculo', 'Method', en)}:** {ferramenta}",
         f"- **{_t('Limites', 'Limits', en)}:** {_t('aviso acima de', 'warning above', en)} {limite}, "
         f"{_t('falha acima de', 'failure above', en)} {limite_falha} ({_t('teste só avisa', 'tests only warn', en)})", "",
         f"## {_t('As 20 piores funções', 'The 20 worst functions', en)}", ""]
    if piores:
        l += [f"| {_t('Arquivo', 'File', en)} | {_t('Função', 'Function', en)} | {_t('Linha', 'Line', en)} | {_t('Valor', 'Value', en)} | "
              f"{_t('Linhas', 'Lines', en)} | {_t('Observação', 'Note', en)} |", "|---|---|---|---|---|---|"]
        for f in piores:
            obs = ", ".join(x for x in ((_t("teste", "test", en) if f["teste"] else ""),
                                        (_t("aproximado", "approximate", en) if f["aproximado"] else "")) if x)
            l.append(f"| `{f['arquivo']}` | {f['funcao']} | {f['linha']} | {f['valor']} | {f['linhas']} | {obs or '-'} |")
    else:
        l.append("-")
    l += ["", f"## {_t('Maiores arquivos (linhas)', 'Largest files (lines)', en)}", ""]
    l += [f"- `{t['arquivo']}`: {t['linhas']}" for t in tamanhos] or ["-"]
    if ilegiveis:
        l += ["", f"## {_t('Não medidos', 'Not measured', en)}", ""] + [f"- `{i['arquivo']}`: {i['motivo']}" for i in ilegiveis]
    _gravar_atomico(arq, "\n".join(l) + "\n")
