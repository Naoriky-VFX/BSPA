#!/usr/bin/env python3
"""Teste local das correções de 20/12 (C1 a C6, auditoria do PDF "Plano de Evolução & Correções").
Não chama nenhuma IA e não gasta cota: usa fontes/simulador_ia.py e chama as funções do kit direto.
Uso: python fontes/testar_correcoes.py"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
sys.path.insert(0, str(AQUI))
sys.path.insert(0, str(RAIZ / "kit"))
from testar_sugestoes import rodar, confere, equipe, eventos, falhas  # noqa: E402
import bspa  # noqa: E402


def projeto():
    pasta = Path(tempfile.mkdtemp(prefix="bspa-correcoes-"))
    for d in ("backend", "frontend", "testes"):
        (pasta / d).mkdir()
    rc, out = rodar("contrato", "criar", "--pasta", pasta)
    assert rc == 0, out
    arq = pasta / ".bspa" / "contrato.json"
    c = json.loads(arq.read_text(encoding="utf-8"))
    c["areas"] = {"claude": ["contratos/"], "codex": ["backend/"], "antigravity": ["frontend/"], "opencode": ["testes/"]}
    arq.write_text(json.dumps(c, ensure_ascii=False, indent=2), encoding="utf-8")
    return pasta


def c1():
    print("\n--- C1: o que mudou pelo terminal na área de outra equipe volta ---")
    pasta = projeto()
    try:
        (pasta / "frontend" / "app.js").write_text("// original do antigravity\n", encoding="utf-8")
        (pasta / "frontend" / "apagar.js").write_text("// vai ser apagado pelo terminal\n", encoding="utf-8")
        cen = [{"terminal": "frontend/app.js", "texto": "// estragado pelo codex\n"},
               {"terminal": "frontend/novo.js", "texto": "// criado pelo codex\n"},
               {"terminal": "solto.txt", "texto": "fora de todas as áreas\n"},
               {"escreve": "backend/ok.js", "texto": "// área do codex\n"},
               {"fala": "ok"}]
        # O simulador não sabe apagar: apago à mão durante a rodada não dá; confiro o apagado com a função direto (abaixo).
        rc, out = equipe(pasta, "codex", "--tarefa-id", "t-c1", cenario=cen)
        confere("arquivo de outra equipe mudado pelo terminal voltou ao original",
                (pasta / "frontend" / "app.js").read_text(encoding="utf-8") == "// original do antigravity\n", out[-600:])
        confere("arquivo novo criado pelo terminal na área de outra equipe foi apagado",
                not (pasta / "frontend" / "novo.js").exists(), out[-600:])
        confere("arquivo fora de todas as áreas só é avisado (pode ser do líder), como antes",
                (pasta / "solto.txt").exists(), out[-600:])
        confere("a escrita da própria equipe ficou", (pasta / "backend" / "ok.js").exists(), out[-600:])
        ev = eventos(pasta)
        confere("registro tem o aviso (fora_da_area) e o desfeito (desfeito_fora)",
                any(e.get("evento") == "fora_da_area" for e in ev) and
                any(e.get("evento") == "desfeito_fora" and "frontend/app.js" in e.get("detalhe", "") for e in ev), ev[-4:])
        # Apagado pelo terminal: a trava tem a cópia e devolve o arquivo.
        c = json.loads((pasta / ".bspa" / "contrato.json").read_text(encoding="utf-8"))
        trava = bspa._Trava(pasta, "codex", c)
        (pasta / "frontend" / "apagar.js").unlink()
        voltou = trava.restaurar_de_outras(trava.mudados_fora())
        confere("arquivo apagado pelo terminal na área de outra equipe volta",
                (pasta / "frontend" / "apagar.js").read_text(encoding="utf-8") == "// vai ser apagado pelo terminal\n", voltou)
        # Área de outra equipe rodando ao mesmo tempo: não mexe (pode ser dela).
        (pasta / "frontend" / "app.js").write_text("// mudado pelo antigravity rodando junto\n", encoding="utf-8")
        trava2 = bspa._Trava(pasta, "codex", c)
        (pasta / "frontend" / "app.js").write_text("// segunda mudança do antigravity\n", encoding="utf-8")
        fora = trava2.mudados_fora([c["areas"]["antigravity"], c["areas"]["claude"]])
        voltou2 = trava2.restaurar_de_outras(fora)
        confere("área de outra equipe rodando ao mesmo tempo não é desfeita",
                not voltou2 and (pasta / "frontend" / "app.js").read_text(encoding="utf-8")
                == "// segunda mudança do antigravity\n", voltou2)
    finally:
        shutil.rmtree(pasta, ignore_errors=True)


def c2():
    print("\n--- C2: o Codex da extensão é achado também no Mac/Linux, igual no conectar e na equipe ---")
    casa = Path(tempfile.mkdtemp(prefix="bspa-casa-"))
    try:
        exe = casa / ".vscode" / "extensions" / "openai.chatgpt-9.9.9" / "bin" / "linux-x86_64" / "codex"
        exe.parent.mkdir(parents=True)
        exe.write_text("", encoding="utf-8")
        antigo = Path.home
        Path.home = classmethod(lambda cls: casa)
        try:
            achado = bspa.achar("codex-que-nao-existe-no-path", bspa.CODEX_LUGARES)
        finally:
            Path.home = antigo
        confere("acha o codex da extensão fora do Windows (bin/<sistema>/codex)", achado == str(exe), achado)
        fonte = (RAIZ / "kit" / "bspa.py").read_text(encoding="utf-8")
        confere("conectar e equipe usam a mesma lista (CODEX_LUGARES)",
                fonte.count('achar("codex", CODEX_LUGARES)') == 1 and fonte.count("achar(args.codex, CODEX_LUGARES)") == 1
                and "windows-x86_64/codex.exe\"])" not in fonte, "")
    finally:
        shutil.rmtree(casa, ignore_errors=True)


def c3():
    print("\n--- C3: tarefa grande do Antigravity vai num arquivo ---")
    pasta = Path(tempfile.mkdtemp(prefix="bspa-agy-"))
    try:
        curta = "Faça o item 1 do frontend."
        confere("tarefa normal vai igual a antes (texto no -p)", bspa._pedido_agy(pasta, curta) == curta
                and not (pasta / bspa.AGY_ANEXO).exists(), "")
        grande = ("Especificação longa. " * 2600) + "FIM-DA-TAREFA"      # ~55 mil caracteres
        pedido = bspa._pedido_agy(pasta, grande)
        anexo = pasta / bspa.AGY_ANEXO
        confere("tarefa de ~55 mil caracteres: o -p leva só a ordem de ler o arquivo (curta)",
                len(pedido) < 300 and bspa.AGY_ANEXO in pedido, len(pedido))
        confere("o arquivo tem a tarefa inteira, sem cortar",
                anexo.read_text(encoding="utf-8") == grande, anexo.stat().st_size if anexo.exists() else "sem arquivo")
        confere("a trava trata o arquivo como do kit (não restaura)", bspa.AGY_ANEXO in bspa.INTERNOS, bspa.INTERNOS)
    finally:
        shutil.rmtree(pasta, ignore_errors=True)


def c4():
    print("\n--- C4: líder e equipes gravando o registro ao mesmo tempo ---")
    pasta = Path(tempfile.mkdtemp(prefix="bspa-lock-"))
    try:
        codigo = ("import sys; sys.path.insert(0, sys.argv[1]); import bspa\n"
                  "for i in range(200): bspa._registrar(sys.argv[2], equipe=sys.argv[3], evento='teste', n=i, "
                  "detalhe='x' * 300)\n")
        procs = [subprocess.Popen([sys.executable, "-c", codigo, str(RAIZ / "kit"), str(pasta), f"p{k}"])
                 for k in range(4)]
        for p in procs:
            p.wait(timeout=120)
        linhas = (pasta / ".bspa" / "registro.jsonl").read_text(encoding="utf-8").splitlines()
        validas = 0
        for l in linhas:
            try:
                d = json.loads(l)
                validas += d.get("evento") == "teste"
            except ValueError:
                pass
        confere("4 processos x 200 linhas = 800 linhas, todas inteiras", len(linhas) == 800 and validas == 800,
                f"{len(linhas)} linhas, {validas} válidas")
        bspa._gravar_contrato(pasta, {"versao": 7, "areas": {}})
        dados = json.loads(bspa._arquivo_contrato(pasta).read_text(encoding="utf-8"))
        sobra = list((pasta / ".bspa").glob("*.tmp"))
        confere("contrato gravado inteiro numa cópia trocada no fim (sem .tmp sobrando)",
                dados["versao"] == 7 and not sobra, sobra)
    finally:
        shutil.rmtree(pasta, ignore_errors=True)


def c5():
    print("\n--- C5: aguardar-cota abre um terminal de verdade em qualquer sistema ---")
    pegos = []

    class Falso:
        def __init__(self, cmd, **kw):
            pegos.append((cmd, kw))

    antigo_popen, antigo_nome, antigo_plat, antigo_which = subprocess.Popen, os.name, sys.platform, shutil.which
    try:
        subprocess.Popen = Falso
        ok = bspa._abrir_terminal(["claude", "pedido"], "C:/proj")
        if antigo_nome == "nt":
            confere("Windows: console novo, como antes",
                    ok and pegos[-1][1].get("creationflags") == subprocess.CREATE_NEW_CONSOLE, pegos[-1:])
        os.name = "posix"
        sys.platform = "linux"
        shutil.which = lambda n: "/usr/bin/" + n if n == "xterm" else None
        ok = bspa._abrir_terminal(["claude", "ler .bspa/lider.md"], "/home/x/proj")
        confere("Linux: abre o terminal que existir com o comando na pasta",
                ok and pegos[-1][0][:3] == ["xterm", "-e", "sh"] and "cd /home/x/proj" in pegos[-1][0][-1]
                and "'ler .bspa/lider.md'" in pegos[-1][0][-1], pegos[-1:])
        sys.platform = "darwin"
        shutil.which = lambda n: "/usr/bin/osascript" if n == "osascript" else None
        ok = bspa._abrir_terminal(["claude", "pedido"], "/Users/x/proj")
        confere("Mac: abre no Terminal", ok and pegos[-1][0][0] == "osascript" and "Terminal" in pegos[-1][0][2], pegos[-1:])
        sys.platform = "linux"
        shutil.which = lambda n: None
        n = len(pegos)
        ok = bspa._abrir_terminal(["claude", "pedido"], "/home/x/proj")
        confere("sem terminal: não trava, avisa o comando para rodar à mão", not ok and len(pegos) == n, "")
    finally:
        subprocess.Popen, os.name, sys.platform, shutil.which = antigo_popen, antigo_nome, antigo_plat, antigo_which


def c6():
    print("\n--- C6: FAQ do GUIDE igual à licença ---")
    guia = (RAIZ / "docs" / "GUIDE.md").read_text(encoding="utf-8")
    licenca = (RAIZ / "LICENSE").read_text(encoding="utf-8")
    confere("o FAQ não pede mais permissão para uso comercial", "written permission" not in guia, "")
    confere("o FAQ diz o mesmo que a licença (livre, o que você cria é seu, só não pode vender o BSPA)",
            "sell BSPA itself" in guia and "including professional work" in licenca and "CAN NEVER BE SOLD" in licenca, "")


def main():
    for teste in (c1, c2, c3, c4, c5, c6):
        teste()
    print("\nRESULTADO: " + ("tudo passou" if not falhas else f"{len(falhas)} falha(s): " + "; ".join(falhas)))
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(main())
