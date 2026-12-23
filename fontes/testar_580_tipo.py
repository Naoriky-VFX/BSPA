#!/usr/bin/env python3
"""Teste local da 5.8.0, módulo M1 (kit/bspa_tipo.py): detecção do tipo do projeto (liga os passos por tipo, com
motivo) e índice do projeto (item 12). Testes de COMPORTAMENTO com projetos falsos. Sem IA, sem rede, sem janela.
Uso: python fontes/testar_580_tipo.py"""
import json
import os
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
import bspa_tipo as bt  # noqa: E402

TMP = Path(tempfile.mkdtemp(prefix="bspa-580-"))


def projeto(nome, arquivos):
    """Cria um projeto falso: {caminho: texto ou bytes}."""
    p = TMP / nome
    p.mkdir(parents=True, exist_ok=True)
    for rel, cont in arquivos.items():
        a = p / rel
        a.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(cont, bytes):
            a.write_bytes(cont)
        else:
            a.write_text(cont, encoding="utf-8")
    return p


def fotografia(pasta):
    """Arquivos fora de .bspa/ com tamanho e mtime (para provar que nada foi escrito fora)."""
    out = {}
    for atual, dirs, arqs in os.walk(pasta):
        dirs[:] = [d for d in dirs if d != ".bspa"]
        for n in arqs:
            a = Path(atual) / n
            st = a.stat()
            out[a.relative_to(pasta).as_posix()] = (st.st_size, st.st_mtime_ns)
    return out


def lig(r, passo):
    return r["passos"][passo]["ligado"]


LOJA = {
    "package.json": json.dumps({"dependencies": {"express": "4", "stripe": "14", "bcrypt": "5"},
                                "devDependencies": {"jest": "29"}}),
    "server.js": "const express = require('express');\nconst bcrypt = require('bcrypt');\nconst app = express();\n"
                 "app.post('/login', async (req, res) => { const ok = await bcrypt.compare(req.body.password, h); });\n"
                 "app.listen(3000);\n",
    "db/schema.sql": "CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY, email TEXT, senha TEXT);\n",
}
FLASK = {
    "requirements.txt": "flask==3.0\nrequests>=2\n",
    "app.py": "from flask import Flask\napp = Flask(__name__)\n\n@app.route('/')\ndef inicio():\n    return 'oi'\n\n"
              "if __name__ == '__main__':\n    app.run(port=5000)\n",
}
BOT = {
    "package.json": json.dumps({"dependencies": {"@whiskeysockets/baileys": "6"}}),
    "index.js": "const { default: makeWASocket } = require('@whiskeysockets/baileys');\nconst sock = makeWASocket({});\n",
}


def t1_pedido_so():
    print("\n--- 1: pasta vazia, vale só o pedido ---")
    p = projeto("vazio", {})
    r = bt.detectar(p, "Quero uma loja virtual com login e pagamento por Pix, no ar 24h")
    confere("pedido com login + pagamento liga segurança", lig(r, "seguranca"), r["passos"]["seguranca"])
    confere("pedido de loja no ar liga carga e operar", lig(r, "carga") and lig(r, "operar"), r["passos"]["operar"])
    confere("pasta vazia: dependências, complexidade, ci e rag desligados",
            not any(lig(r, x) for x in ("dependencias", "complexidade", "ci", "rag")), r["passos"])
    confere("plugins sugeridos com os nomes exatos do plugins.json",
            {"Security Guidance", "Claude Security plugin", "sentry"} <= set(r["plugins_sugeridos"]),
            r["plugins_sugeridos"])
    confere("tipos no vocabulário do plugins.json (Segurança, Pagamentos, Web / visual)",
            {"Segurança", "Pagamentos", "Web / visual"} <= set(r["tipos"]), r["tipos"])
    r = bt.detectar(p, "")
    confere("pasta vazia e pedido vazio: tudo desligado, sem erro", r["situacao"] == "passou"
            and not any(lig(r, x) for x in bt.PASSOS) and r["sempre"] == bt.SEMPRE, r)
    r = bt.detectar(p, "um ERP com vários módulos")
    confere("pedido de sistema grande com pasta vazia liga complexidade (com motivo de medir depois)",
            lig(r, "complexidade") and "pedido" in r["passos"]["complexidade"]["motivo"], r["passos"]["complexidade"])


def t2_loja_e_script():
    print("\n--- 2: loja com login+stripe x script pequeno ---")
    p = projeto("loja", LOJA)
    r = bt.detectar(p, "")
    s = r["passos"]["seguranca"]
    confere("loja (stripe + bcrypt + tabela users + login no código) liga segurança sem pedido",
            s["ligado"] and any("stripe" in x for x in s["sinais"]) and any("bcrypt" in x for x in s["sinais"]), s)
    confere("loja: carga ligada (express + listen)", lig(r, "carga"), r["passos"]["carga"])
    confere("loja: 4 bibliotecas não ligam dependências", not lig(r, "dependencias")
            and r["medidas"]["dependencias"] == 4, r["passos"]["dependencias"])
    confere("loja: tipos Segurança, Pagamentos e Banco de dados", {"Segurança", "Pagamentos", "Banco de dados"}
            <= set(r["tipos"]), r["tipos"])
    p = projeto("script", {"conta.py": "def soma(a, b):\n    return a + b\n\nprint(soma(1, 2))\n"})
    r = bt.detectar(p, "")
    confere("script pequeno sem nada: nenhum passo por tipo ligado", not any(lig(r, x) for x in bt.PASSOS)
            and r["plugins_sugeridos"] == [], r["motivo"])


def t3_flask_bot_operar():
    print("\n--- 3: API flask, bot e sinais de produção ---")
    p = projeto("flask", FLASK)
    r = bt.detectar(p, "")
    confere("API flask: carga ligada, segurança desligada", lig(r, "carga") and not lig(r, "seguranca"), r["passos"])
    confere("API flask sem produção: operar desligado com motivo", not lig(r, "operar")
            and "produção" in r["passos"]["operar"]["motivo"], r["passos"]["operar"])
    projeto("flask", {"Dockerfile": "FROM python:3.12\n", "logs/.gitkeep": ""})
    r = bt.detectar(p, "")
    confere("com Dockerfile + logs/: operar liga e sugere sentry", lig(r, "operar") and "sentry" in r["plugins_sugeridos"],
            r["passos"]["operar"])
    p = projeto("bot", BOT)
    r = bt.detectar(p, "")
    confere("bot baileys: carga ligada com sinal de bot", lig(r, "carga")
            and any("baileys" in x for x in r["passos"]["carga"]["sinais"]), r["passos"]["carga"])


def t4_grande_deps_ci():
    print("\n--- 4: projeto grande, muitas bibliotecas e GitHub ---")
    arqs = {f"pacote/mod{i:03d}.py": "".join(f"def f{j}(x):\n    return x + {j}\n" for j in range(50))
            for i in range(90)}
    arqs["requirements.txt"] = "\n".join(f"lib{i}==1.0" for i in range(20)) + "\n"
    p = projeto("grande", arqs)
    r = bt.detectar(p, "")
    confere("90 arquivos / 9000 linhas: complexidade e rag ligados, serena sugerido",
            lig(r, "complexidade") and lig(r, "rag") and "serena" in r["plugins_sugeridos"]
            and "Código grande" in r["tipos"], (r["passos"]["complexidade"], r["passos"]["rag"]))
    confere("20 bibliotecas no requirements: dependências ligadas", lig(r, "dependencias")
            and "20" in r["passos"]["dependencias"]["motivo"], r["passos"]["dependencias"])
    r2 = bt.detectar(p, "", limites={"dependencias": 30, "linhas_complexidade": 99999, "arquivos_complexidade": 999})
    confere("limites= por parâmetro desligam dependências e complexidade", not lig(r2, "dependencias")
            and not lig(r2, "complexidade"), r2["passos"]["dependencias"])
    (p / ".bspa").mkdir(exist_ok=True)
    (p / ".bspa" / "contrato.json").write_text(json.dumps({"areas": {}, "tipo": {"limites": {"dependencias": 25}}}),
                                               encoding="utf-8")
    r3 = bt.detectar(p, "")
    confere("campo tipo do contrato muda o limite de dependências", not lig(r3, "dependencias")
            and r3["limites"]["dependencias"] == 25, r3["passos"]["dependencias"])
    p = projeto("pyproj", {"pyproject.toml": '[project]\nname = "x"\ndependencies = [\n  "requests[socks]>=2",\n'
                                             '  "fastapi",\n]\n[tool.poetry.dependencies]\npython = "^3.9"\nbcrypt = "4"\n'})
    r = bt.detectar(p, "")
    confere("pyproject: lê lista de [project] e poetry (sem contar python); fastapi liga carga, bcrypt liga segurança",
            r["medidas"]["dependencias"] == 3 and lig(r, "carga") and lig(r, "seguranca"), r["passos"])
    p = projeto("github", {"a.py": "print(1)\n", ".git/config": '[core]\n\tbare = false\n[remote "origin"]\n'
                           '\turl = https://usuario:ghp_SEGREDO123@github.com/dono/repo.git\n'})
    r = bt.detectar(p, "")
    texto = json.dumps(r["passos"]["ci"], ensure_ascii=False)
    confere("remote github.com no .git/config liga ci", lig(r, "ci"), r["passos"]["ci"])
    confere("credencial da URL do remote não aparece", "ghp_SEGREDO123" not in texto and "usuario" not in texto, texto)
    p = projeto("gitlab", {"a.py": "print(1)\n", ".git/config": '[remote "origin"]\n\turl = git@gitlab.com:d/r.git\n'})
    confere("remote do GitLab não liga ci", not lig(bt.detectar(p, ""), "ci"))


def t5_readme_e_forcar():
    print("\n--- 5: README que só cita login e força do líder ---")
    p = projeto("readme", {"README.md": "# Ferramenta\n\nExemplo: para fazer login no site, digite a senha.\n"
                                        "Use a API e o listen( do servidor.\n", "util.py": "def x():\n    return 1\n"})
    r = bt.detectar(p, "")
    confere("README citando login/senha/API não liga segurança nem carga", not lig(r, "seguranca")
            and not lig(r, "carga") and r["passos"]["seguranca"]["pontos"] <= 1, r["passos"]["seguranca"])
    r = bt.detectar(p, "", forcar={"seguranca": True})
    s = r["passos"]["seguranca"]
    confere("forcar liga o passo e o motivo vira decisão do líder", s["ligado"] and s.get("forcado")
            and "decisão do líder" in s["motivo"], s)
    pf = projeto("flask2", FLASK)
    r = bt.detectar(pf, "", forcar={"carga": False})
    confere("forcar desliga carga detectada", not lig(r, "carga") and "decisão do líder" in r["passos"]["carga"]["motivo"])
    r = bt.detectar(pf, "", forcar={"nao_existe": True, "ci": True}, en=True)
    confere("chave desconhecida ignorada; motivo em inglês com en=True", "nao_existe" not in r["passos"]
            and r["passos"]["ci"]["motivo"].startswith("leader's decision"), r["passos"]["ci"])


def t6_gravar_ler_resumo():
    print("\n--- 6: gravar, ler e resumo ---")
    p = projeto("loja2", LOJA)
    confere("ler sem arquivo: pulado, sem exceção", bt.ler(p)["situacao"] == "pulado")
    r = bt.detectar(p, "loja")
    g = bt.gravar(p, r)
    lido = bt.ler(p)
    confere("gravar grava .bspa/tipo.json e ler devolve o mesmo resultado",
            g["situacao"] == "passou" and g["relatorio"] == ".bspa/tipo.json" and lido["passos"] == r["passos"]
            and "gravado_em" in lido, g)
    confere("gravação atômica: nenhum .tmp sobrando", not list((p / ".bspa").glob("*.tmp")))
    (p / ".bspa" / "tipo.json").write_text("{quebrado", encoding="utf-8")
    confere("tipo.json quebrado: ler devolve pulado", bt.ler(p)["situacao"] == "pulado")
    txt = bt.resumo(r)
    linhas = [x for x in txt.splitlines() if x.startswith("- ")]
    confere("resumo: uma linha por passo (7), com ligado/desligado e a lista dos sempre ligados",
            len(linhas) == 7 and all(("ligado" in x) for x in linhas) and "testes primeiro" in txt, txt)
    txt_en = bt.resumo(r, en=True)
    confere("resumo em inglês", "Always on:" in txt_en and ": on" in txt_en and "ligado" not in txt_en, txt_en)
    confere("resumo de entrada estranha não quebra", isinstance(bt.resumo(None), str) and isinstance(bt.resumo({"passos": 3}), str))


def t7_indice():
    print("\n--- 7: índice do projeto ---")
    p = projeto("idx", {
        "main.py": "from backend import servico\nimport util\n\nclass App:\n    pass\n\ndef iniciar():\n    servico.rodar()\n",
        "backend/servico.py": "import util\n\nclass Servico:\n    def metodo(self):\n        pass\n\n"
                              "async def rodar():\n    pass\n\ndef _interna():\n    pass\n",
        "backend/util.py": "def ajuda():\n    return 1\n",
        "util.py": "def ajuda():\n    return 2\n",
        "frontend/app.js": "import { x } from './lib.js';\nexport function montar() {}\nexport class Tela {}\n"
                           "const clicar = (e) => e;\nexport const VERSAO = 1;\n",
        "frontend/lib.js": "export function x() { return 1 }\n",
        "contratos/api.md": "# Contrato da API\n## Rotas\n",
        "docs/guia.md": "# Guia\n```\n# não é título\n```\n## Instalação\n",
        "README.md": "# Projeto Idx\n",
        "quebrado.py": "def ok():\n    pass\nclass Falta(:\n  def ruim(\n",
        "lixo.py": b"\xff\xfe\x00\x00binario\x00\x01",
        "imagem.png": b"\x89PNG\r\n\x1a\n\x00\x00",
        "ruim.js": b"function \xff\xfe quebra() {\n export class Ok {}\n",
    })
    antes = fotografia(p)
    r = bt.indexar(p)
    md = (p / ".bspa" / "indice.md").read_text(encoding="utf-8")
    js = json.loads((p / ".bspa" / "indice.json").read_text(encoding="utf-8"))
    confere("indexar grava indice.md e indice.json", r["situacao"] == "passou" and r["relatorio"] == ".bspa/indice.md",
            r)
    confere("Python pelo ast: classes e funções de topo (sem métodos)", "App" in md and "iniciar" in md
            and "Servico" in md and "rodar" in md and "metodo" not in md, md)
    confere("JS por regex: function, class, arrow e export", all(x in md for x in ("montar", "Tela", "clicar", "VERSAO")),
            md)
    confere("docs .md: títulos (ignora # dentro de bloco de código)", "Instalação" in md and "não é título" not in md, md)
    confere("entrada do app (main.py) vem primeiro", js["arquivos"][0]["caminho"] == "main.py", js["arquivos"][:2])
    confere("arquivo que não compila usa regex (função ok aparece) e binário não derruba",
            any(a["caminho"] == "quebrado.py" and any(s["nome"] == "ok" for s in a["simbolos"]) for a in js["arquivos"])
            and not any(a["caminho"] == "imagem.png" for a in js["arquivos"]), [a["caminho"] for a in js["arquivos"]])
    confere("importado_por conta quem importa (util)", any(a["caminho"] == "util.py" and a["importado_por"] >= 1
                                                            for a in js["arquivos"]))
    r2 = bt.indexar(p)
    confere("incremental: nada mudou -> pulado, índice em dia", r2["situacao"] == "pulado"
            and r2["motivo"] == "índice em dia", r2)
    (p / "util.py").write_text("def ajuda():\n    return 22222\n\ndef nova():\n    pass\n", encoding="utf-8")
    r3 = bt.indexar(p)
    confere("arquivo mudou -> refaz o índice", r3["situacao"] == "passou"
            and "nova" in (p / ".bspa" / "indice.md").read_text(encoding="utf-8"), r3)
    t = bt.trecho_para_area(p, ["backend/"], limite_linhas=120)
    confere("trecho da área: arquivos dela + contratos, sem os de outra área",
            t["situacao"] == "passou" and "backend/servico.py" in t["texto"] and "contratos/api.md" in t["texto"]
            and "frontend/app.js" not in t["texto"], t.get("texto"))
    t = bt.trecho_para_area(p, "frontend/*.js", limite_linhas=3)
    confere("trecho com glob e corte por limite", len(t["texto"].splitlines()) <= 3 and "frontend/" in t["texto"], t)
    depois = fotografia(p)
    depois.pop("util.py")
    antes.pop("util.py")
    confere("nada escrito fora de .bspa/ (fora o arquivo que o teste mudou)", antes == depois)
    r = bt.detectar(p, "")
    confere("detectar com binário e arquivo corrompido não derruba", r["situacao"] == "passou", r["motivo"])


def t8_corte_e_estranhos():
    print("\n--- 8: corte por limite e entradas estranhas ---")
    arqs = {f"m/a{i:03d}.py": f"class C{i}:\n    pass\n\ndef f{i}():\n    pass\n" for i in range(120)}
    arqs.update({f"docs/d{i}.md": f"# Doc {i}\n" for i in range(30)})
    p = projeto("corte", arqs)
    antes = fotografia(p)
    r = bt.indexar(p, limite_linhas=30)
    md = (p / ".bspa" / "indice.md").read_text(encoding="utf-8").splitlines()
    confere("corte: indice.md com no máximo limite_linhas e marcado cortado", len(md) <= 30 and r["cortado"]
            and "indice.json" in md[-1], (len(md), md[-1:]))
    js = json.loads((p / ".bspa" / "indice.json").read_text(encoding="utf-8"))
    confere("json guarda todos os arquivos mesmo com corte", len(js["arquivos"]) == 120 and len(js["docs"]) == 30)
    confere("indexar só escreveu em .bspa/", fotografia(p) == antes)
    r = bt.indexar(p, limite_linhas=30)
    confere("mesmo limite: pulado; limite novo: refaz", r["situacao"] == "pulado"
            and bt.indexar(p, limite_linhas=50)["situacao"] == "passou")
    inex = TMP / "nao-existe"
    ok = True
    try:
        a = bt.detectar(inex, "")
        b = bt.detectar(None, None)
        c = bt.indexar(inex)
        d = bt.trecho_para_area(inex, ["x/"])
        e = bt.detectar(TMP / "corte" / "m" / "a000.py", "api")
        ok = a["situacao"] == "pulado" and b["situacao"] == "pulado" and c["situacao"] == "pulado" \
            and d["situacao"] == "pulado" and e["situacao"] == "passou" and not inex.exists()
    except Exception as exc:  # noqa: BLE001
        ok = False
        print("   exceção:", exc)
    confere("pasta inexistente, None e arquivo no lugar da pasta: sem exceção e nada criado", ok)
    v = projeto("vazio2", {"imagem.png": b"\x89PNG\x00"})
    confere("projeto sem código: indexar pulado e sem .bspa criado", bt.indexar(v)["situacao"] == "pulado"
            and not (v / ".bspa").exists())


def main():
    for t in (t1_pedido_so, t2_loja_e_script, t3_flask_bot_operar, t4_grande_deps_ci, t5_readme_e_forcar,
              t6_gravar_ler_resumo, t7_indice, t8_corte_e_estranhos):
        try:
            t()
        except Exception as exc:  # noqa: BLE001
            import traceback
            traceback.print_exc()
            confere(f"{t.__name__} sem exceção", False, repr(exc))
    print()
    print("TUDO CERTO" if not falhas else f"{len(falhas)} FALHA(S): " + "; ".join(falhas))
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(main())
