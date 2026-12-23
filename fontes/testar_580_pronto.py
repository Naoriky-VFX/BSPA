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
    confere("M5: programa inexistente no rodar = sem_ferramenta (aviso para o líder, não falha da equipe)",
            r["situacao"] == "aviso" and r["tarefas"].get("x") == "sem_ferramenta" and "não existe neste computador" in r["achados"][0]["motivo"]
            and "líder" in r["motivo"], r)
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


def main():
    t1_tdd()
    t2_tdd_bordas()
    t3_lint()
    t4_complexidade()
    t5_a1_so_confere()
    total = len(falhas)
    print(f"\n{'TUDO CERTO' if not total else f'{total} FALHA(S)'}")
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main())
