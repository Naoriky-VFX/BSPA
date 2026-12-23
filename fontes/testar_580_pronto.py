#!/usr/bin/env python3
"""Teste local da 5.8.0, módulo M2 (kit/bspa_pronto.py): testes de pronto (TDD), lint/format e complexidade.
Testes de COMPORTAMENTO em projetos falsos. Sem IA, sem cota, sem rede; ferramentas externas são scripts falsos injetados.
Uso: python fontes/testar_580_pronto.py"""
import hashlib
import json
import os
import sys
import tempfile
import time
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
import bspa_pronto as bp  # noqa: E402

TMP = Path(tempfile.mkdtemp(prefix="bspa-580-"))
PY = sys.executable
FERR = TMP / "_ferramentas"          # scripts falsos ficam FORA dos projetos
FERR.mkdir()
LOG_RUFF = FERR / "ruff.log"
RUFF_FALSO = FERR / "ruff_falso.py"
RUFF_FALSO.write_text(
    "import sys, json\n"
    f"open(r'{LOG_RUFF}', 'a', encoding='utf-8').write(json.dumps(sys.argv[1:]) + chr(10))\n"
    "arqs = [a for a in sys.argv[2:] if a.endswith('.py')]\n"
    "if sys.argv[1] == 'format':\n"
    "    for a in arqs:\n"
    "        t = open(a, encoding='utf-8').read()\n"
    "        if 'x=1' in t:\n"
    "            open(a, 'w', encoding='utf-8').write(t.replace('x=1', 'x = 1'))\n"
    "    sys.exit(0)\n"
    "achou = False\n"
    "for a in arqs:\n"
    "    t = open(a, encoding='utf-8').read()\n"
    "    if 'LONGA' in t:\n"
    "        print(a + ':1:80: E501 Line too long (120 > 79)'); achou = True\n"
    "    if 'UNDEF' in t:\n"
    "        print(a + ':2:5: F821 Undefined name `UNDEF`'); achou = True\n"
    "sys.exit(1 if achou else 0)\n", encoding="utf-8")
RADON_FALSO = FERR / "radon_falso.py"
RADON_FALSO.write_text(
    "import json, sys\n"
    "arqs = [a for a in sys.argv[1:] if a.endswith('.py')]\n"
    "print(json.dumps({a: [{'type': 'function', 'name': 'medida_pelo_radon', 'lineno': 1, 'endline': 3, "
    "'complexity': 42}] for a in arqs}))\n", encoding="utf-8")


def projeto(nome, arquivos):
    p = TMP / nome
    p.mkdir()
    for rel, txt in arquivos.items():
        (p / rel).parent.mkdir(parents=True, exist_ok=True)
        (p / rel).write_text(txt, encoding="utf-8")
    return p


def foto(pasta):
    """Hash de todos os arquivos fora de .bspa/."""
    saida = {}
    for raiz, dirs, nomes in os.walk(pasta):
        dirs[:] = [d for d in dirs if d != ".bspa"]
        for n in nomes:
            a = Path(raiz) / n
            saida[a.relative_to(pasta).as_posix()] = hashlib.sha256(a.read_bytes()).hexdigest()
    return saida


def cmd_py(codigo):
    return f'"{PY}" -c "{codigo}"'


def t1_tdd():
    print("\n[1] testes de pronto (TDD)")
    p = projeto("tdd", {"calc_test.py": "import sys\nsys.path.insert(0, '.')\nfrom calc import soma\nassert soma(2, 3) == 5\n"})
    antes = foto(p)
    r = bp.criar(p, "1", f'"{PY}" calc_test.py', descricao="soma de dois números", arquivos=["calc_test.py"], equipe="codex")
    arq = p / ".bspa" / "testes-pronto" / "1.json"
    dados = json.loads(arq.read_text(encoding="utf-8")) if arq.exists() else {}
    confere("criar grava o teste antes do código, com hash do arquivo de teste",
            r["situacao"] == "passou" and len(dados.get("arquivos", {}).get("calc_test.py", "")) == 64
            and dados.get("equipe") == "codex" and dados.get("estado_inicial") == "nao_rodado", r)
    r = bp.vermelho(p, "1")
    dados = json.loads(arq.read_text(encoding="utf-8"))
    confere("vermelho: o teste falha antes do código e fica gravado", r["situacao"] == "passou" and dados["estado_inicial"] == "vermelho", r)
    r = bp.rodar(p, "1")
    confere("rodar sem o código ainda = falhou com a saída do erro",
            r["situacao"] == "falhou" and r["achados"] and any("calc" in l for l in r["achados"][0]["saida"]), r)
    (p / "calc.py").write_text("def soma(a, b):\n    return a + b\n", encoding="utf-8")
    r = bp.rodar(p, "1")
    res = p / ".bspa" / "testes-pronto" / "1.resultado.json"
    confere("rodar depois do código = passou e grava o resultado",
            r["situacao"] == "passou" and res.exists() and json.loads(res.read_text(encoding="utf-8"))["situacao"] == "passou", r)
    r = bp.criar(p, "1", "exit 0")
    confere("criar de novo a mesma tarefa é recusado (só o líder atualiza)", r["situacao"] == "falhou", r)
    r = bp.criar(p, "fraco", cmd_py("pass"))
    r = bp.vermelho(p, "fraco")
    confere("teste que já passa antes do código = aviso de critério fraco", r["situacao"] == "aviso" and "fraco" in r["motivo"], r)
    t = bp.texto_para_tarefa(p, "1")
    confere("texto para a tarefa traz o comando e a regra de não mexer no teste",
            "Pronto = este teste passa" in t and "calc_test.py" in t and "Não altere" in t and "Rode antes de entregar" in t, t)
    confere("texto em inglês", "Done = this test passes" in bp.texto_para_tarefa(p, "1", en=True))
    prot = bp.protegidos(p)
    confere("protegidos = pasta dos testes + arquivos de teste", ".bspa/testes-pronto/" in prot and "calc_test.py" in prot, prot)
    lst = bp.listar(p)
    confere("listar mostra os testes registrados", lst["situacao"] == "passou" and len(lst["testes"]) == 2, lst)
    confere("integro com tudo intacto = passou", bp.integro(p, "1")["situacao"] == "passou")
    # alguém enfraquece o teste
    (p / "calc_test.py").write_text("assert True\n", encoding="utf-8")
    r = bp.integro(p, "1")
    confere("arquivo de teste alterado = integro falhou com o arquivo na lista",
            r["situacao"] == "falhou" and r["achados"][0]["arquivo"] == "calc_test.py" and r["achados"][0]["problema"] == "alterado", r)
    r = bp.rodar(p, "1")
    confere("rodar com teste adulterado não passa, mesmo saindo 0", r["situacao"] == "falhou", r)
    r = bp.atualizar(p, "1", autor="codex")
    confere("equipe não pode atualizar o teste", r["situacao"] == "falhou", r)
    r = bp.atualizar(p, "1", autor="lider", nota="contrato v2")
    dados = json.loads(arq.read_text(encoding="utf-8"))
    confere("líder atualiza: versão sobe, histórico guardado, integro volta a passar",
            r["situacao"] == "passou" and dados["versao"] == 2 and len(dados["historico"]) == 1
            and bp.integro(p, "1")["situacao"] == "passou", r)
    (p / "calc_test.py").unlink()
    r = bp.integro(p)
    confere("arquivo de teste apagado = falhou (apagado)",
            r["situacao"] == "falhou" and any(a["problema"] == "apagado" for a in r["achados"]), r)
    novos = set(foto(p)) - set(antes)
    confere("TDD só escreve em .bspa/ (fora dele, só o código que o teste escreveu)", novos <= {"calc.py"}, novos)
    r = bp.criar(p, "fora", "exit 0", arquivos=["../fora.py"])
    confere("arquivo de teste fora da pasta é recusado", r["situacao"] == "falhou", r)


def t2_tdd_bordas():
    print("\n[2] testes de pronto: bordas")
    p = projeto("tdd2", {})
    confere("rodar sem nenhum teste = pulado", bp.rodar(p)["situacao"] == "pulado")
    r = bp.rodar(p, "99")
    confere("tarefa sem teste = pulado com motivo claro", r["situacao"] == "pulado" and "99" in r["motivo"], r)
    r = bp.criar(p, "x", "comando-que-nao-existe-bspa-580 --versao")
    confere("M5: criar com programa que não existe aqui = recusado, nada gravado",
            r["situacao"] == "falhou" and "não existe neste computador" in r["motivo"]
            and not (p / ".bspa" / "testes-pronto" / "x.json").exists(), r)
    (p / ".bspa" / "testes-pronto").mkdir(parents=True, exist_ok=True)     # teste antigo / de outra máquina
    (p / ".bspa" / "testes-pronto" / "x.json").write_text(json.dumps(
        {"tarefa_id": "x", "comandos": ["comando-que-nao-existe-bspa-580 --versao"], "arquivos": {}}), encoding="utf-8")
    r = bp.rodar(p, "x")
    confere("O1 (14ª): programa inexistente no rodar = aguardando o líder (com_lider; aviso, não falha da equipe), "
            "com a frase própria", r["situacao"] == "aviso" and r["tarefas"].get("x") == "com_lider"
            and r["achados"][0].get("com_lider") and "não existe mais neste computador: instale ou troque o comando com "
            "`pronto atualizar`" in r["achados"][0]["motivo"] and "aguardando o líder" in r["motivo"], r)
    r = bp.atualizar(p, "x", comando="outro-programa-inexistente-bspa y")
    confere("M5: atualizar para programa que não existe = recusado", r["situacao"] == "falhou"
            and "não existe neste computador" in r["motivo"], r)
    bp.criar(p, "lento", cmd_py("import time; time.sleep(30)"))
    ini = time.time()
    r = bp.rodar(p, "lento", timeout=1)
    gasto = time.time() - ini
    confere("timeout curto = falhou, encerra o processo e não trava", r["situacao"] == "falhou" and "tempo" in r["achados"][0]["motivo"]
            and gasto < 20, (r, gasto))
    bp.criar(p, "varios", [cmd_py("pass"), cmd_py("import sys; sys.exit(3)")])
    r = bp.rodar(p, "varios")
    confere("vários comandos: um sai 3 = falhou e só ele aparece",
            r["situacao"] == "falhou" and len(r["achados"]) == 1 and r["achados"][0]["codigo"] == 3, r)
    bp.criar(p, "varios-ok", [cmd_py("pass"), [PY, "-c", "print('ok')"]])
    confere("vários comandos (texto e argv) que saem 0 = passou", bp.rodar(p, "varios-ok")["situacao"] == "passou")
    (p / ".bspa" / "testes-pronto" / "ruim.json").write_text("{quebrado", encoding="utf-8")
    r = bp.rodar(p)
    confere("registro corrompido não derruba o rodar de todos", r["situacao"] == "falhou" and r["tarefas"].get("ruim") == "falhou", r)
    r = bp.vermelho(p, "x")
    confere("vermelho com comando inexistente = aviso (não trava)", r["situacao"] == "aviso", r)
    r = bp.criar(TMP / "nao-existe", "1", "exit 0")
    confere("pasta inexistente = falhou, sem exceção", r["situacao"] == "falhou", r)


def t3_lint():
    print("\n[3] lint e format")
    p = projeto("lint1", {"a.py": "x = 1\n", "web/app.js": "let a = 1\n"})
    r = bp.lint(p, ferramentas={})
    confere("sem ferramenta = pulado e segue, com as linguagens no motivo",
            r["situacao"] == "pulado" and "nenhuma ferramenta" in r["motivo"] and "JavaScript" in r["motivo"], r)
    confere("relatório lint.md gravado em .bspa/garantir", (p / ".bspa" / "garantir" / "lint.md").exists())
    p2 = projeto("lint2", {"ruim.py": "def f(:\n    pass\n"})
    r = bp.lint(p2, ferramentas={})
    confere("erro de sintaxe Python = falhou (conferência embutida)",
            r["situacao"] == "falhou" and r["problemas"][0]["regra"] == "sintaxe" and r["problemas"][0]["linha"] == 1, r)
    confere("a conferência de sintaxe não cria __pycache__", not (p2 / "__pycache__").exists())
    p3 = projeto("lint3", {"backend/a.py": "x=1\n", "backend/b.py": "y = 2  # LONGA\n", "frontend/c.py": "x=1\n",
                           ".bspa/contrato.json": json.dumps({"areas": {"codex": ["backend/"], "antigravity": ["frontend/"]}})})
    antes = foto(p3)
    LOG_RUFF.write_text("", encoding="utf-8")
    inj = {"ruff": [PY, str(RUFF_FALSO)]}
    r = bp.lint(p3, area=["backend/"], ferramentas=inj, nome="codex")
    depois = foto(p3)
    chamadas = LOG_RUFF.read_text(encoding="utf-8")
    confere("ferramenta falsa formata: arquivo mudou e aparece na lista", r["formatados"] == ["backend/a.py"], r)
    confere("ordem format -> lint", chamadas.find('"format"') < chamadas.find('"check"') and '"check"' in chamadas, chamadas)
    confere("problema de estilo que sobrou = aviso com arquivo/linha/regra",
            r["situacao"] == "aviso" and r["problemas"][0]["arquivo"] == "backend/b.py" and r["problemas"][0]["regra"] == "E501"
            and r["problemas"][0]["linha"] == 1, r)
    confere("achado traz a equipe dona (pelo contrato)", r["problemas"][0].get("equipe") == "codex", r["problemas"])
    confere("área: arquivo fora não é passado à ferramenta", "frontend" not in chamadas, chamadas)
    confere("área: arquivo fora não é tocado", depois["frontend/c.py"] == antes["frontend/c.py"])
    mudou = {k for k in depois if depois.get(k) != antes.get(k)}
    confere("nada escrito fora de .bspa/ além do arquivo formatado", mudou == {"backend/a.py"}, mudou)
    confere("relatório com nome próprio (lint-codex.md)", (p3 / ".bspa" / "garantir" / "lint-codex.md").exists())
    (p3 / "backend" / "b.py").write_text("y = 2\nz = UNDEF\n", encoding="utf-8")
    r = bp.lint(p3, area=["backend/"], ferramentas=inj)
    confere("erro real do linter (F821) = falhou", r["situacao"] == "falhou" and r["problemas"][0]["regra"] == "F821", r)
    r = bp.lint(p3, arquivos=["backend/a.py"], ferramentas=inj, formatar=False)
    confere("lista de arquivos explícita e sem formatar = passou", r["situacao"] == "passou" and r["formatados"] == [], r)
    r = bp.lint(p3, area=["docs/"], ferramentas=inj)
    confere("área sem código = pulado", r["situacao"] == "pulado", r)
    p4 = projeto("lint4", {})
    (p4 / "bin.py").write_bytes(b"\x00\x01\x02binario")
    confere("pasta só com binário = pulado, sem exceção", bp.lint(p4, ferramentas={})["situacao"] == "pulado")
    d = bp.detectar_ferramentas(p3, ferramentas=inj)
    confere("detectar_ferramentas mostra o ruff injetado para Python",
            [f["nome"] for f in d["ferramentas"]["python"]] == ["ruff format", "ruff check"], d)
    d = bp.detectar_ferramentas(p, ferramentas={})
    confere("detectar_ferramentas sem nada = linguagens sem ferramenta", sorted(d["sem_ferramenta"]) == ["js", "python"], d)


def t4_complexidade():
    print("\n[4] complexidade")
    muitos = lambda n: "def g(x):\n" + "".join(f"    if x == {i}:\n        return {i}\n" for i in range(n)) + "    return -1\n"
    p = projeto("cc1", {"simples.py": "def f():\n    return 1\n", "medio.py": muitos(20)})
    r = bp.complexidade(p)
    confere("função com 20 desvios = aviso (limite 15)", r["situacao"] == "aviso" and r["piores"][0]["valor"] == 21, r)
    confere("função simples vale 1", any(f["funcao"] == "f" and f["valor"] == 1 for f in r["piores"]), r["piores"])
    confere("relatório complexidade.md gravado", (p / ".bspa" / "garantir" / "complexidade.md").exists())
    (p / "pesado.py").write_text(muitos(35).replace("def g", "class C:\n    pass\n\ndef pesada"), encoding="utf-8")
    r = bp.complexidade(p)
    confere("função com 35 desvios = falhou e é a pior", r["situacao"] == "falhou" and r["piores"][0]["funcao"] == "pesada"
            and r["piores"][0]["valor"] == 36, r["piores"][:2])
    confere("limite_falha maior = só aviso", bp.complexidade(p, limite_falha=100)["situacao"] == "aviso")
    pt = projeto("cc2", {"tests/test_x.py": muitos(40)})
    r = bp.complexidade(pt)
    confere("arquivo de teste nunca gera falhou (marcado como teste)", r["situacao"] == "aviso" and r["piores"][0]["teste"] is True, r)
    js = "function decide(x) {\n" + "".join(f"  if (x === {i} && y) {{ return {i}; }}\n" for i in range(9)) + \
         "  // if comentado não conta\n  return 0;\n}\nconst leve = (a) => { return a; };\n"
    pj = projeto("cc3", {"app.js": js})
    r = bp.complexidade(pj)
    dec = next((f for f in r["piores"] if f["funcao"] == "decide"), {})
    confere("JS por aproximação: conta if e && (comentário não conta)", dec.get("valor") == 19 and dec.get("aproximado") is True, r["piores"])
    confere("JS: arrow function também medida", any(f["funcao"] == "leve" and f["valor"] == 1 for f in r["piores"]), r["piores"])
    pe = projeto("cc4", {"quebrado.py": "def f(:\n", "ok.py": "def h():\n    return 2\n"})
    r = bp.complexidade(pe)
    confere("arquivo com erro de sintaxe não derruba (vira achado, o resto é medido)",
            r["situacao"] == "passou" and r["ilegiveis"] and r["piores"][0]["funcao"] == "h", r)
    r = bp.complexidade(p, ferramentas={"radon": [PY, str(RADON_FALSO)]}, limite_falha=100)
    confere("radon (falso) injetado é usado quando existe",
            r["ferramenta"].startswith("radon") and r["piores"][0]["funcao"] == "medida_pelo_radon", r["piores"][:1])
    confere("pasta vazia = pulado", bp.complexidade(projeto("cc5", {}))["situacao"] == "pulado")
    antes = foto(p)
    bp.complexidade(p)
    confere("complexidade não escreve nada fora de .bspa/", foto(p) == antes)


def t5_a1_so_confere():
    print("\n[5] A1 (9ª auditoria): lint que só confere nunca grava; teste protegido fora do lint")
    falso = TMP / "lint_que_grava.py"
    falso.write_text("import sys\nfor a in sys.argv[1:]:\n    if a.endswith(('.py', '.js')) and '--fix' in sys.argv:\n"
                     "        open(a, 'a', encoding='utf-8').write('# fix\\n')\nprint('[]')\n", encoding="utf-8")
    inj = {"ruff": [PY, str(falso)], "eslint": [PY, str(falso)], "prettier": [PY, str(falso)]}
    p = projeto("a1", {"backend/a.py": "A = 1\n", "web/b.js": "export const b = 1;\n", "testes/pronto_t1.py": "import sys\n"})
    bp.criar(p, "t1", cmd_py("pass"), arquivos=["testes/pronto_t1.py"])
    antes = foto(p)
    r = bp.lint(p, formatar=False, ferramentas=inj)
    confere("formatar=False: nenhuma ferramenta recebe --fix/--write e nada muda", foto(p) == antes and not r["formatados"], r)
    det = bp._detectar(p, ["python", "js"], inj, formatar=False)
    cmds = [" ".join(f["cmd"]) for l in det.values() for f in l]
    confere("formatar=False: sem --fix, sem --write, sem formatador", not any("--fix" in c or "--write" in c for c in cmds)
            and not any(f["tipo"] == "formatar" for l in det.values() for f in l), cmds)
    r = bp.lint(p, formatar=True, ferramentas=inj)
    prot = (p / "testes" / "pronto_t1.py").read_text(encoding="utf-8")
    confere("formatar=True: corrige o código, mas o teste de pronto protegido fica de fora",
            "# fix" in (p / "backend" / "a.py").read_text(encoding="utf-8") and prot == "import sys\n"
            and bp.integro(p)["situacao"] == "passou", r)
    confere("lint usa ruff sem cache (--no-cache) e o ambiente do kit evita cache de teste",
            "--no-cache" in " ".join(bp._detectar(p, ["python"], {"ruff": ["ruff"]}, formatar=False)["python"][0]["cmd"])
            and "no:cacheprovider" in bp.ambiente_sem_cache({})["PYTEST_ADDOPTS"], "")


NPM_FALSO = ("import json, os, subprocess, sys\n"
             "args = [a for a in sys.argv[1:] if not a.startswith('-')]\n"
             "nome = args[1] if args and args[0] in ('run', 'run-script') else (args[0] if args else '')\n"
             "s = json.load(open('package.json', encoding='utf-8')).get('scripts', {})\n"
             "sys.exit(subprocess.call(s[nome], shell=True) if nome in s else 1)\n")


def _programa(pasta_bin, nome, codigo_py):
    """Programa falso sem rede: <nome>.cmd no Windows e <nome> (sh) nos outros, rodando um .py ao lado."""
    pasta_bin.mkdir(parents=True, exist_ok=True)
    (pasta_bin / f"{nome}_falso.py").write_text(codigo_py, encoding="utf-8")
    (pasta_bin / f"{nome}.cmd").write_text(f'@"{PY}" "%~dp0{nome}_falso.py" %*\r\n', encoding="utf-8")
    sh = pasta_bin / nome
    sh.write_text(f'#!/bin/sh\nexec "{PY}" "$(dirname "$0")/{nome}_falso.py" "$@"\n', encoding="utf-8")
    sh.chmod(0o755)


def t6_auditoria13():
    print("\n[6] décima terceira auditoria (shell do sistema, Python da Loja, script mudado: quem foi, --en, '--')")
    path_antes = os.environ.get("PATH", "")
    bin_ = FERR / "bin13"
    _programa(bin_, "npm", NPM_FALSO)
    os.environ["PATH"] = str(bin_) + os.pathsep + path_antes
    try:
        # M1: caminho de programa sem extensão, como o shell acha (.venv\Scripts\python -> python.cmd/.exe)
        teste = "import os, sys\nsys.exit(0 if os.path.isfile('app.py') else 1)\n"
        p = projeto("m1-venv", {"t.py": teste})
        if os.name == "nt":
            _programa(p / ".venv" / "Scripts", "python", "import runpy, sys\nsys.argv = sys.argv[1:]\n"
                                                         "runpy.run_path(sys.argv[0], run_name='__main__')\n")
            cmd = r".venv\Scripts\python t.py"
        else:
            _programa(p / ".venv" / "bin", "python", "import runpy, sys\nsys.argv = sys.argv[1:]\n"
                                                     "runpy.run_path(sys.argv[0], run_name='__main__')\n")
            cmd = ".venv/bin/python t.py"
        r = bp.criar(p, "v", cmd, arquivos=["t.py"])
        v = bp.vermelho(p, "v")
        (p / "app.py").write_text("X = 1\n", encoding="utf-8")
        rr = bp.rodar(p, "v")
        confere(f"M1 (13ª): '{cmd}' (programa do projeto sem extensão) é aceito, nasce vermelho e passa com o código "
                "(roda pelo shell como o shell acha)", r["situacao"] == "passou" and v.get("estado") == "vermelho"
                and rr["situacao"] == "passou", (r, v, rr))
        if os.name == "nt":
            for cmd_ruim, dica in ((".venv/Scripts/python t.py", "use `\\`"), ("CI=1 python t.py", "set VAR=valor&&"),
                                   ("python -c 'print(1)'", "aspas duplas"), ("python t.py; python t.py", "use `&&`")):
                r = bp.criar(p, "ruim", cmd_ruim)
                confere(f"M1 (13ª): '{cmd_ruim}' não roda no cmd do Windows: recusado no criar com a dica ({dica})",
                        r["situacao"] == "falhou" and "não roda neste computador" in r["motivo"] and dica in r["motivo"]
                        and not (p / ".bspa" / "testes-pronto" / "ruim.json").exists(), r)
            r = bp.criar(p, "set", "set CI=7&& python -c \"import os, sys; sys.exit(0 if os.environ['CI'] == '7' else 1)\"")
            confere("M1 (13ª): a dica funciona: 'set CI=7&& python ...' é aceito e o CI=7 chega ao teste",
                    r["situacao"] == "passou" and bp.rodar(p, "set")["situacao"] == "passou", r)
        # M1: o sistema não abriu o comando = não roda aqui (vermelho recusa; no rodar fica com o líder, sem falha)
        p = projeto("m1-abrir", {})
        bp.criar(p, "a", cmd_py("pass"))
        real = bp._executar
        try:
            bp._executar = lambda *a, **k: (None, "", "", "[WinError 2] o sistema não pode encontrar o arquivo")
            v = bp.vermelho(p, "a")
            rr = bp.rodar(p, "a")
        finally:
            bp._executar = real
        confere("M1 (13ª) e O1 (14ª): comando que o sistema não abre: vermelho 'indefinido' (o criar recusa) e no rodar "
                "'aguardando o líder' (nunca falha da equipe)", v.get("estado") == "indefinido" and "não roda neste "
                "computador" in str(v.get("achados")) and rr["tarefas"].get("a") == "com_lider" and rr["situacao"] == "aviso",
                (v, rr))

        # M2: programa da pasta WindowsApps vale só se '<programa> --version' sair 0 (simulado, sem a Loja)
        wa = FERR / "WindowsApps"
        _programa(wa, "pybom13", "import sys\nsys.exit(0)\n")
        _programa(wa, "pyloja13", "import sys\nprint('Python was not found; run without arguments to install from "
                                  "the Microsoft Store')\nsys.exit(9009)\n")
        os.environ["PATH"] = str(wa) + os.pathsep + os.environ["PATH"]
        p = projeto("m2-loja", {})
        bom, ruim = bp.criar(p, "bom", "pybom13 -V"), bp.criar(p, "ruim", "pyloja13 t.py")
        confere("M2 (13ª): alias da pasta WindowsApps que roda (--version sai 0) é aceito; o que só abre a Loja é "
                "recusado como programa que não existe", bom["situacao"] == "passou" and ruim["situacao"] == "falhou"
                and "não existe neste computador" in ruim["motivo"] and "pyloja13" in ruim["motivo"], (bom, ruim))
        real_v = bp._versao_ok
        try:
            bp._versao_ok = lambda caminho: False
            r = bp.criar(p, "inj", "pybom13 -V")
        finally:
            bp._versao_ok = real_v
        confere("M2 (13ª): a conferência --version é injetável (teste não depende da máquina)", r["situacao"] == "falhou", r)

        # B2: o que vem depois do '--' é do script; B1: recusas em inglês com en=True
        p = projeto("b2-13", {"package.json": json.dumps({"scripts": {"test": cmd_py("pass")}})})
        r = bp.criar(p, "w", "npm test -- -w 1 -r x")
        confere("B2 (13ª): 'npm test -- -w 1 -r x' é aceito (o -w/-r depois do '--' é do jest/mocha)",
                r["situacao"] == "passou" and (r["teste"]["scripts"] or [{}])[0].get("script") == "test", r)
        r = bp.criar(p, "ws", "npm --workspace a test", en=True)
        r2 = bp.criar(p, "x", "programa-inexistente-bspa13 a", en=True)
        r3 = bp.criar(p, "nada", "npm run nada", en=True)
        confere("B1 (13ª): recusas do criar com en=True saem em inglês ('does not run' para forma/script, 'does not "
                "exist' só para programa que não existe)",
                "the test command does not run on this computer" in r["motivo"] and "cd FOLDER" in r["motivo"]
                and "the test program does not exist on this computer (programa-inexistente-bspa13)" in r2["motivo"]
                and "does not run on this computer" in r3["motivo"] and "no \"nada\" script" in r3["motivo"]
                and not any(w in r["motivo"] + r2["motivo"] + r3["motivo"] for w in ("não ", "forma que", "use um")),
                (r["motivo"], r2["motivo"], r3["motivo"]))

        # A1: script do npm mudado: equipe da tarefa (área dela), rodada de uma equipe (fora da área) ou líder
        contrato = json.dumps({"areas": {"claude": ["contratos/", "package.json"], "antigravity": ["frontend/"]}})
        certo = cmd_py("import os, sys; sys.exit(0 if os.path.isfile('frontend/a.js') else 1)")
        p = projeto("a1-13", {".bspa/contrato.json": contrato, "package.json": json.dumps({"scripts": {"test:a": certo}}),
                           "frontend/package.json": json.dumps({"scripts": {"test": certo.replace("frontend/", "")}})})
        bp.criar(p, "lid", "npm run test:a", equipe="antigravity")
        bp.criar(p, "dela", "cd frontend && npm test", equipe="antigravity")
        bp.criar(p, "sem", "cd frontend && npm test")
        (p / "package.json").write_text(json.dumps({"scripts": {"test:a": "exit 0"}}), encoding="utf-8")
        (p / "frontend" / "package.json").write_text(json.dumps({"scripts": {"test": "exit 0"}}), encoding="utf-8")
        lid = bp.rodar(p, "lid")
        linhas = bp.fixos_fora(p)
        confere("A1 (13ª): script fora da área da equipe mudado SEM equipe rodando = aguardando o líder (com_lider), "
                "com o antes e o depois", lid["tarefas"].get("lid") == "com_lider" and lid["situacao"] == "aviso"
                and "era: " in lid["achados"][0]["motivo"] and "agora: exit 0" in lid["achados"][0]["motivo"], lid)
        confere("A1 (13ª): as linhas 'Para o líder' mostram o antes e o depois e não listam o script da área da equipe "
                "(isso é devolução)", any(l.startswith("lid:") and "era: " in l and "se não, volte o script" in l
                                         for l in linhas) and not any(l.startswith("dela:") for l in linhas), linhas)
        dela = bp.rodar(p, "dela")
        confere("A1 (13ª): script da área da equipe da tarefa mudado = falhou (devolução), como antes",
                dela["tarefas"].get("dela") == "falhou" and "volte o script" in dela["achados"][0]["motivo"], dela)
        lid = bp.rodar(p, "lid", rodada={"mudados": ["package.json"], "area": ["frontend/"]})
        confere("A1 (13ª): script da área do líder mudado DURANTE a rodada da equipe = da equipe: falhou, e o kit volta "
                "o script guardado na definição", lid["tarefas"].get("lid") == "falhou" and "durante a rodada" in
                lid["achados"][0]["motivo"] and bp._ler_scripts(p / "package.json").get("test:a") == certo, lid)
        sem = bp.rodar(p, "sem", rodada={"mudados": [], "area": ["frontend/"]})
        confere("A1 (13ª): definição sem --equipe, script na área da equipe que rodou = da equipe: falhou e volta o "
                "script", sem["tarefas"].get("sem") == "falhou" and bp._ler_scripts(p / "frontend" / "package.json")
                .get("test") == certo.replace("frontend/", ""), sem)
        (p / "package.json").write_text(json.dumps({"scripts": {"test:a": certo + " --novo"}}), encoding="utf-8")
        r = bp.atualizar(p, "lid", nota="script novo")
        confere("A1 (13ª): 'pronto atualizar' mostra o script antigo e o novo antes de adotar",
                r["situacao"] == "passou" and "antes: " + certo in r["motivo"] and "agora: " + certo + " --novo" in r["motivo"], r)
    finally:
        os.environ["PATH"] = path_antes


def t7_auditoria14():
    print("\n[7] décima quarta auditoria (arquivo de teste tirado do comando, config protegido e devolvido, formas que "
          "o cmd não roda inteiras, ids, um estado só de espera do líder)")
    path_antes = os.environ.get("PATH", "")
    bin_ = FERR / "bin13"
    os.environ["PATH"] = str(bin_) + os.pathsep + path_antes
    try:
        # A2: sem --arquivo, o criar tira do comando os arquivos de teste que já existem e os protege
        ut = "import unittest\nclass T(unittest.TestCase):\n    def test_a(self):\n        self.fail()\n"
        p = projeto("a2-14", {"tests/__init__.py": "", "tests/test_cart.py": ut, "testes/test_b.py": ut,
                              "testes/test_c.py": ut, "frontend/app.js": "// código\n", "testes/cfg.json": "{}"})
        r = bp.criar(p, "1", "python -m unittest tests.test_cart", descricao="o carrinho soma o total")
        confere("A2 (14ª): 'python -m unittest tests.test_cart' sem --arquivo protege tests/test_cart.py e diz qual",
                r["situacao"] == "passou" and list(r["teste"]["arquivos"]) == ["tests/test_cart.py"]
                and "tests/test_cart.py" in r["motivo"] and "tests/test_cart.py" in bp.protegidos(p), r)
        r = bp.criar(p, "2", 'python -m unittest discover -s testes -p "test_*.py"')
        confere("A2 (14ª): 'discover -s testes -p ...' protege os arquivos que o padrão pega",
                sorted(r["teste"]["arquivos"]) == ["testes/test_b.py", "testes/test_c.py"], r)
        r = bp.criar(p, "3", f'"{PY}" frontend/app.js --config testes/cfg.json', en=True)
        confere("A2 (14ª): comando que só cita código (sem nome de teste) não protege nada e avisa (o criar continua)",
                r["situacao"] == "passou" and not r["teste"]["arquivos"] and "no test file protected" in r["motivo"]
                and "--arquivo" in r["motivo"], r)
        r = bp.atualizar(p, "3", comando="python -m unittest tests.test_cart")
        confere("A2 (14ª): 'pronto atualizar' com --comando novo também tira os arquivos de teste dele",
                r["situacao"] == "passou" and "tests/test_cart.py" in r["teste"]["arquivos"], r)

        # A1: os arquivos de --config dos testes ficam fora do format do kit
        bp.criar(p, "4", f'"{PY}" frontend/app.js --config testes/cfg.json', arquivos=["frontend/app.js"])
        confere("A1 (14ª): fixos_protegidos lista o --config dos testes (o format/lint do kit tira da área)",
                bp.fixos_protegidos(p) == ["testes/cfg.json"], bp.fixos_protegidos(p))

        # M3: o atualizar mostra o antes e o depois do config; M1 a M3: voltar_fixos volta script e config
        (p / "testes" / "cfg.json").write_text('{"alvo": "outro"}', encoding="utf-8")
        r = bp.atualizar(p, "4", nota="config novo")
        confere("M3 (14ª): 'pronto atualizar' mostra as linhas do config que mudaram (antes e depois)",
                "-{}" in r["motivo"] and '+{"alvo": "outro"}' in r["motivo"], r["motivo"])
        contrato = json.dumps({"areas": {"claude": ["package.json", "testes/"], "antigravity": ["frontend/"]}})
        certo = cmd_py("import sys; sys.exit(1)")
        p = projeto("m1-14", {".bspa/contrato.json": contrato, "testes/cfg.json": '{"a": 1}', "testes/t.py": "pass\n",
                              "package.json": json.dumps({"scripts": {"test:b": certo}}, indent=2)})
        bp.criar(p, "b", "npm run test:b", arquivos=["testes/t.py"], equipe="antigravity")
        bp.criar(p, "c", f'"{PY}" testes/t.py --config testes/cfg.json', arquivos=["testes/t.py"], equipe="antigravity")
        (p / "package.json").write_text(json.dumps({"scripts": {"test:b": "exit 0"}}), encoding="utf-8")
        (p / "testes" / "cfg.json").write_text('{"a": 2}', encoding="utf-8")
        v = bp.voltar_fixos(p, ["package.json", "testes/cfg.json"])
        confere("M1/M3 (14ª): voltar_fixos volta o script de OUTRA tarefa e o --config (da cópia do kit) que mudaram na "
                "rodada", len(v) == 2 and all(x["voltou"] for x in v) and bp._ler_scripts(p / "package.json")["test:b"]
                == certo and (p / "testes" / "cfg.json").read_text(encoding="utf-8") == '{"a": 1}', v)
        rr = bp.rodar(p, "b", rodada={"mudados": ["package.json"], "area": ["frontend/"]})
        confere("M2 (14ª): depois de voltar, o teste roda com o ORIGINAL (o resultado é o do código, não da troca)",
                rr["tarefas"].get("b") == "falhou" and "saiu com código 1" in rr["achados"][0]["motivo"], rr)
        inicio = (p / "package.json").read_bytes()
        (p / "package.json").write_text("{ quebrado", encoding="utf-8")
        v = bp.voltar_fixos(p, ["package.json"], inicio=lambda rel: inicio if rel == "package.json" else None)
        confere("B4 (14ª): package.json ilegível: o kit volta o arquivo inteiro do início da rodada",
                v and v[0]["voltou"] and (p / "package.json").read_bytes() == inicio, v)
        (p / "package.json").write_text(json.dumps({"scripts": {"test:b": "exit 0"}}), encoding="utf-8")
        confere("M1 (14ª): o que mudou SEM rodada no meio (não está nos mudados) não volta: fica para o líder",
                not bp.voltar_fixos(p, ["outro.txt"]) and bp.rodar(p, "b")["tarefas"].get("b") == "com_lider", None)

        # M4: com NoDefaultCurrentDirectoryInExePath, o cmd não acha .bat da pasta sem '.\'; call X confere o X
        if os.name == "nt":
            p = projeto("m4-14", {"run.bat": "@exit /b 1\r\n"})
            os.environ["NoDefaultCurrentDirectoryInExePath"] = "1"
            try:
                rs = {c: bp.criar(p, f"m{k}", c) for k, c in enumerate(("run.bat", "call run.bat", "call naoexiste.bat"))}
                ok = bp.criar(p, "m9", ".\\run.bat")
            finally:
                os.environ.pop("NoDefaultCurrentDirectoryInExePath", None)
            confere("M4 (14ª): no cmd sem busca na pasta atual, 'run.bat' e 'call run.bat' são recusados com a dica "
                    "'.\\run.bat'; 'call naoexiste.bat' também; '.\\run.bat' é aceito",
                    all(x["situacao"] == "falhou" for x in rs.values()) and ".\\run.bat" in rs["run.bat"]["motivo"]
                    and "naoexiste.bat" in rs["call naoexiste.bat"]["motivo"] and ok["situacao"] == "passou", (rs, ok))

        # M5 e B1: quebra de linha, %VAR% indefinida e comando longo demais são recusados
        p = projeto("m5-14", {"t.py": "pass\n"})
        r1 = bp.criar(p, "q", f'"{PY}" t.py\n"{PY}" t.py')
        r2 = bp.criar(p, "q2", f'"{PY}" t.py ^\n --x')
        r3 = bp.criar(p, "l", f'"{PY}" t.py ' + "x" * 8100)
        confere("M5 (14ª): comando com quebra de linha é recusado (no Windows só a 1ª linha rodaria) com a dica do `&&`",
                r1["situacao"] == r2["situacao"] == "falhou" and "quebra de linha" in r1["motivo"] and "&&" in r1["motivo"],
                (r1, r2))
        confere("B1 (14ª): comando maior que o limite do cmd do Windows é recusado", r3["situacao"] == "falhou"
                and "limite" in r3["motivo"], r3["motivo"][:300])
        if os.name == "nt":
            os.environ.pop("PYX14", None)
            r4 = bp.criar(p, "v", "%PYX14% t.py")
            os.environ["PYX14"] = PY
            try:
                r5 = bp.criar(p, "v2", "%PYX14% t.py")
            finally:
                os.environ.pop("PYX14", None)
            confere("B1 (14ª): %VAR% indefinida como programa é recusada; definida, é aceita",
                    r4["situacao"] == "falhou" and "%PYX14%" in r4["motivo"] and r5["situacao"] == "passou", (r4, r5))

        # B2 e B3: o que instala/baixa e o 'start' (abre janela) não entram no teste
        _programa(bin_, "pnpm", "import sys\nsys.exit(1)\n")
        p = projeto("b2-14", {"package.json": json.dumps({"scripts": {"test": cmd_py("pass")}})})
        ruins = ["npm install", "npm ci && npm test", "npm x jest", "npm init jest", "pnpm dlx jest",
                 "npm i -D jest"]
        rs = [bp.criar(p, f"i{k}", c) for k, c in enumerate(ruins)]
        confere("B2 (14ª): npm install/ci/x/init e pnpm dlx são recusados ('instale antes; o teste só roda'); "
                "npm test segue aceito", all(r["situacao"] == "falhou" and "instale antes" in r["motivo"] for r in rs)
                and bp.criar(p, "ok", "npm test")["situacao"] == "passou", [r["motivo"][:120] for r in rs])
        r = bp.criar(p, "st", f'start "{PY}" -c "pass"', en=True)
        confere("B3 (14ª): 'start' é recusado (abre outra janela e não espera), em inglês com en=True",
                r["situacao"] == "falhou" and "`start` opens another window" in r["motivo"], r)

        # B5: id que o kit teria de trocar é recusado; B7: a dica usa o Python que roda o kit
        rs = {t: bp.criar(p, t, "npm test") for t in ("../fora", "t 1", "1.", "_a", "a" * 61)}
        confere("B5 (14ª): ids que mudam ao normalizar ('../fora', 't 1', '1.', '_a', 61 letras) são recusados, nada "
                "gravado", all(r["situacao"] == "falhou" and "id da tarefa" in r["motivo"] for r in rs.values())
                and not (p / ".bspa" / "testes-pronto" / "fora.json").exists()
                and bp.criar(p, "t_1", "npm test")["situacao"] == "passou", {k: v["motivo"][:80] for k, v in rs.items()})
        r = bp.criar(p, "nx", "programa-inexistente-bspa14 a")
        confere("B7 (14ª): a dica das recusas usa o nome do Python que roda o kit",
                f"`{Path(sys.executable).stem.lower()} -m unittest ...`" in r["motivo"], r["motivo"])
    finally:
        os.environ["PATH"] = path_antes


def t8_auditoria15():
    print("\n[8] décima quinta auditoria (arquivo de outro disco no comando, formas que instalam, exec com a dica certa)")
    path_antes = os.environ.get("PATH", "")
    bin_ = FERR / "bin15"
    os.environ["PATH"] = str(bin_) + os.pathsep + path_antes
    try:
        # N2: arquivo fora do projeto (outro disco, no Windows) no comando ou no --config: aceito, sem erro interno
        ut = "import unittest\nclass T(unittest.TestCase):\n    def test_a(self):\n        self.fail()\n"
        p = projeto("n2-15", {"testes/test_t.py": ut})
        fora = Path(os.environ.get("SystemRoot", "C:/Windows")) / "win.ini" if os.name == "nt" else Path("/etc/hostname")
        fora = fora if fora.is_file() else Path(sys.executable)
        r1 = bp.criar(p, "d1", f'python testes/test_t.py "{fora}"')
        r2 = bp.criar(p, "d2", f'python testes/test_t.py --config "{fora}"', en=True)
        confere("N2 (15ª): arquivo de fora do projeto (outro disco) no comando ou no --config: aceito, só o teste do "
                "projeto é protegido, nada de fora é deduzido nem copiado, sem 'erro interno'",
                r1["situacao"] == "passou" and r2["situacao"] == "passou"
                and list(r1["teste"]["arquivos"]) == ["testes/test_t.py"] and not r2["teste"].get("configs")
                and "interno" not in r1["motivo"] + r2["motivo"], (r1["motivo"], r2["motivo"]))

        # N3: o que instala passa a ser recusado; exec com a dica de npx/node_modules; scripts com esses nomes seguem
        for nome in ("npm", "yarn", "pnpm"):
            _programa(bin_, nome, "import sys\nsys.exit(0)\n")
        p = projeto("n3-15", {"package.json": json.dumps({"scripts": {"test": cmd_py("pass"), "install-x": cmd_py("pass"),
                                                                       "update": cmd_py("pass")}}),
                              "node_modules/.bin/fakejest.cmd": "@exit /b 0\n", "node_modules/.bin/fakejest": "x\n"})
        ruins = ["npm it", "npm install-test", "npm cit", "npm install-ci-test", "npm update", "npm up", "npm upgrade",
                 "npm rebuild", "yarn", "yarn --frozen-lockfile", "npm --loglevel silent install"]
        rs = [bp._analisar(p, [c])["forma"] for c in ruins]
        ex = [bp._analisar(p, [c])["forma"] for c in ("npm exec fakejest", "pnpm exec fakejest")]
        bons = [bp._analisar(p, [c]) for c in ("npm run install-x", "npm run update", "npm test -- --init",
                                               "python x.py install", "npm -s run update", "npm --loglevel silent test")]
        confere("N3 (15ª): npm it/install-test/cit/install-ci-test/update/up/upgrade/rebuild, yarn sozinho e opção "
                "antes do install são recusados; npm/pnpm exec com a dica de npx e node_modules\\.bin; 'npm run "
                "install-x', 'npm run update', 'npm test -- --init' e 'python x.py install' seguem aceitos",
                all(f and "instale antes" in f[0] for f in rs)
                and all(f and "npx fakejest" in f[0] and "node_modules" in f[0] for f in ex)
                and all(not a["forma"] for a in bons), (rs, ex, [a["forma"] for a in bons]))
    finally:
        os.environ["PATH"] = path_antes


def t9_auditoria16():
    print("\n[9] auditoria final (opção com valor antes do script do npm, atualizar mostra o arquivo de teste, lint do "
          "projeto inteiro e o config)")
    path_antes = os.environ.get("PATH", "")
    bin_ = FERR / "bin16"
    os.environ["PATH"] = str(bin_) + os.pathsep + path_antes
    try:
        # F1: 'npm --loglevel warn test' guarda o script; script inexistente depois da opção é recusado
        _programa(bin_, "npm", "import sys\nsys.exit(0)\n")
        p = projeto("f1-16", {"package.json": json.dumps({"scripts": {"test": "python testes/ta.py",
                                                                      "t:x": "python testes/ta.py"}})})
        a1 = bp._analisar(p, ["npm --loglevel warn test"])
        a2 = bp._analisar(p, ["npm --loglevel silent run t:x"])
        a3 = bp._analisar(p, ["npm --loglevel silent run nao-existe"])
        a4 = bp._analisar(p, ["npm -s test"])
        confere("F1 (16ª): com opção de valor antes do subcomando o script do teste é guardado ('npm --loglevel warn "
                "test', '... run t:x'), script inexistente é recusado; 'npm -s test' não muda",
                [s["script"] for s in a1["scripts"]] == ["test"] and [s["script"] for s in a2["scripts"]] == ["t:x"]
                and a3["forma"] and "nao-existe" in a3["forma"][0] and [s["script"] for s in a4["scripts"]] == ["test"],
                (a1["scripts"], a2["scripts"], a3["forma"], a4["scripts"]))

        # F2: 'pronto atualizar' mostra o antes e o depois do arquivo de teste cujo hash mudou
        p = projeto("f2-16", {"testes/t3.py": "import sys\nsys.exit(1)\n"})
        bp.criar(p, "t3", f'"{PY}" testes/t3.py', arquivos=["testes/t3.py"])
        (p / "testes" / "t3.py").write_text("import sys\nsys.exit(0)\n", encoding="utf-8")
        r = bp.atualizar(p, "t3", descricao="texto novo")
        confere("F2 (16ª): o atualizar mostra o antes e o depois do arquivo de teste que mudou",
                r["situacao"] == "passou" and "arquivo de teste testes/t3.py" in r["motivo"]
                and "sys.exit(0)" in r["motivo"] and "sys.exit(1)" in r["motivo"], r["motivo"])

        # F4: o lint do projeto inteiro (formatando) não toca no --config do teste
        p = projeto("f4-16", {"testes/t.py": "import sys\nsys.exit(1)\n", "frontend/conf_t.py": "x=1\n",
                              "frontend/app.py": "x=1\n"})
        bp.criar(p, "c1", f'"{PY}" testes/t.py --config frontend/conf_t.py', arquivos=["testes/t.py"])
        cfg = (p / "frontend" / "conf_t.py").read_bytes()
        r = bp.lint(p, ferramentas={"ruff": [PY, str(RUFF_FALSO)]})
        confere("F4 (16ª): 'lint' do projeto inteiro formata o código mas não o arquivo de --config do teste",
                (p / "frontend" / "conf_t.py").read_bytes() == cfg and "frontend/app.py" in r["formatados"]
                and "frontend/conf_t.py" not in r["formatados"], r)
    finally:
        os.environ["PATH"] = path_antes


def main():
    t1_tdd()
    t2_tdd_bordas()
    t3_lint()
    t4_complexidade()
    t5_a1_so_confere()
    t6_auditoria13()
    t7_auditoria14()
    t8_auditoria15()
    t9_auditoria16()
    total = len(falhas)
    print(f"\n{'TUDO CERTO' if not total else f'{total} FALHA(S)'}")
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main())
