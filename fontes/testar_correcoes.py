#!/usr/bin/env python3
"""Teste local das correções de 20/12 (C1 a C6, auditoria do PDF "Plano de Evolução & Correções") e dos
acabamentos de 23/12 (A1 a A6, PDF v2).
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
os.environ["BSPA_SEM_NOTIFICACAO"] = "1"  # testes: nenhuma notificação do Windows de verdade (vale para os subprocessos)
os.environ["BSPA_SEM_FABLE_AUTO"] = "1"  # 5.7.7: o checar automático do Fable só onde o teste pede (com Claude falso)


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
        # 5.7.2 (#19): comportamento, não contagem de texto: sem codex no PATH, a equipe e a leitura de cota
        # (_exe_codex) e o conectar (achar com CODEX_LUGARES) acham o MESMO Codex da extensão.
        antigo_which = bspa.shutil.which
        bspa.shutil.which = lambda *a, **k: None
        Path.home = classmethod(lambda cls: casa)
        try:
            da_equipe = bspa._exe_codex()
            do_conectar = bspa.achar("codex", bspa.CODEX_LUGARES)
        finally:
            Path.home = antigo
            bspa.shutil.which = antigo_which
        confere("conectar, equipe e leitura de cota acham o mesmo Codex", da_equipe == do_conectar == str(exe), (da_equipe, do_conectar))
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
        procs = [subprocess.Popen([sys.executable, "-c", codigo, str(RAIZ / "kit"), str(pasta), f"p{k}"], creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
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


# ---- 23/12: acabamentos A1-A5 (PDF v2) -----------------------------------------------------------------------------
def ns_de(nome_func, *argv):
    """Monta os argumentos do comando como o kit monta (pelo main), sem rodar o comando."""
    pego = {}
    antigo, antigo_argv = getattr(bspa, nome_func), sys.argv
    setattr(bspa, nome_func, lambda a: pego.setdefault("ns", a) and 0)
    try:
        sys.argv = ["bspa.py"] + [str(a) for a in argv]
        bspa.main()
    finally:
        setattr(bspa, nome_func, antigo)
        sys.argv = antigo_argv
    return pego["ns"]


def a1():
    print("\n--- A1: equipe sem --aqui e prova de ajudantes abrem a janela por _abrir_terminal ---")
    import inspect
    pasta = Path(tempfile.mkdtemp(prefix="bspa-a1-"))
    pegos = []
    antigo = bspa._abrir_terminal
    try:
        bspa._abrir_terminal = lambda cmd, p: pegos.append((cmd, str(p))) or True
        rc = bspa.team_run(ns_de("team_run", "equipe", "--ia", "codex", "--pasta", pasta, "--tarefa", "x",
                                 "--teto-min", "5"))
        confere("equipe sem --aqui: abre pela _abrir_terminal com --aqui, na pasta do projeto",
                rc == 0 and len(pegos) == 1 and "--aqui" in pegos[0][0] and "--teto-min" in pegos[0][0]
                and pegos[0][1] == str(pasta.resolve()), pegos)
        bspa._abrir_terminal = lambda cmd, p: False
        rc = bspa.team_run(ns_de("team_run", "equipe", "--ia", "codex", "--pasta", pasta, "--tarefa", "x"))
        confere("sem terminal para abrir: devolve erro em vez de dizer que abriu", rc == 1, rc)
        fonte_sub = inspect.getsource(bspa._provar_subagentes)
        fonte_bar = inspect.getsource(bspa._provar_barreira)
        confere("prova de ajudantes usa _abrir_terminal; prova da barreira fica com Popen (precisa esperar o processo)",
                "_abrir_terminal(" in fonte_sub and "CREATE_NEW_CONSOLE" not in fonte_sub
                and "proc = subprocess.Popen(" in fonte_bar and "proc.wait" in fonte_bar, "")
    finally:
        bspa._abrir_terminal = antigo
        shutil.rmtree(pasta, ignore_errors=True)


def a2():
    print("\n--- A2: permissão da retomada autônoma (campo opcional, desligado por padrão) ---")
    p = "ler .bspa/lider.md"
    confere("sem o campo: comando igual a antes", bspa._cmd_retomada("claude", p, {}) == ["claude", p]
            and bspa._cmd_retomada("claude", p, None) == ["claude", p], "")
    confere("campo false ou com valor estranho: desligado",
            all(bspa._cmd_retomada("claude", p, {"permissoes_retomada": v}) == ["claude", p]
                for v in (False, "true", 1, "--dangerously-skip-permissions")), "")
    ligado = bspa._cmd_retomada("claude", p, {"permissoes_retomada": True})
    confere("campo true: só '--permission-mode acceptEdits', nunca --dangerously-skip-permissions",
            ligado == ["claude", "--permission-mode", "acceptEdits", p]
            and not any("dangerously" in c for c in ligado), ligado)
    # De ponta a ponta: aguardar-cota no modo AE com a pausa já vencida, sem abrir nada de verdade.
    for valor, espera in ((None, ["claude"]), (True, ["claude", "--permission-mode", "acceptEdits"])):
        pasta = projeto()
        pegos = []
        antigo_t, antigo_a = bspa._abrir_terminal, bspa.achar
        try:
            if valor is not None:
                arq = pasta / ".bspa" / "contrato.json"
                c = json.loads(arq.read_text(encoding="utf-8"))
                c["permissoes_retomada"] = valor
                arq.write_text(json.dumps(c, ensure_ascii=False, indent=2), encoding="utf-8")
            (pasta / ".bspa" / "pausa.json").write_text(json.dumps(
                {"desde": "2026-01-01T10:00:00-03:00", "volta": "2026-01-01T10:01:00-03:00", "janela": "5h"}),
                encoding="utf-8")
            bspa._abrir_terminal = lambda cmd, pp: pegos.append(cmd) or True
            bspa.achar = lambda nome, extras: "claude"
            rc = bspa.wait_quota_run(ns_de("wait_quota_run", "aguardar-cota", "--pasta", pasta, "--modo", "AE",
                                           "--sem-notificacao", "--max-min", "1"))
            cmd = pegos[0] if pegos else []
            confere(f"aguardar-cota AE com o campo {'ligado' if valor else 'ausente'}: reabre o Claude com o comando certo",
                    rc == 0 and cmd[:len(espera)] == espera and len(cmd) == len(espera) + 1
                    and "lider.md" in cmd[-1], pegos)
        finally:
            bspa._abrir_terminal, bspa.achar = antigo_t, antigo_a
            shutil.rmtree(pasta, ignore_errors=True)


def a3():
    print("\n--- A3: itens, pausa e cotas gravados numa cópia trocada no fim; cotas.json com trava ---")
    pasta = projeto()
    gravados = []
    antigo = bspa._gravar_atomico

    def gravar(arq, texto):
        gravados.append(Path(arq).name)
        return antigo(arq, texto)
    try:
        bspa._gravar_atomico = gravar
        bspa._preparar_itens(pasta, "codex", "t-a3", "abc", [{"n": 1, "texto": "item", "feito": False}])
        bspa._gravar_cache_cotas(pasta, "codex", pct=10)
        c = json.loads((pasta / ".bspa" / "contrato.json").read_text(encoding="utf-8"))
        import argparse
        rc = bspa._lider_cota(pasta, c, argparse.Namespace(volta=None, janela=None, valor="95", porta=None, conta=None))
        confere("itens-<ia>.json, cotas.json e pausa.json passam por _gravar_atomico",
                {"itens-codex.json", "cotas.json", "pausa.json"} <= set(gravados) and rc == 0, gravados)
        pausa = json.loads((pasta / ".bspa" / "pausa.json").read_text(encoding="utf-8"))
        confere("pausa.json inteiro e sem .tmp sobrando", pausa.get("cota") == 95.0
                and not list((pasta / ".bspa").glob("*.tmp")), pausa)
    finally:
        bspa._gravar_atomico = antigo
        shutil.rmtree(pasta, ignore_errors=True)
    # Duas (aqui quatro) equipes gravando cotas.json ao mesmo tempo: ninguém apaga a parte do outro.
    pasta = Path(tempfile.mkdtemp(prefix="bspa-cotas-"))
    try:
        codigo = ("import sys; sys.path.insert(0, sys.argv[1]); import bspa\n"
                  "for i in range(40): bspa._gravar_cache_cotas(sys.argv[2], f'{sys.argv[3]}-{i}', pct=i)\n")
        procs = [subprocess.Popen([sys.executable, "-c", codigo, str(RAIZ / "kit"), str(pasta), f"p{k}"], creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
                 for k in range(4)]
        for pr in procs:
            pr.wait(timeout=180)
        cache = json.loads((pasta / ".bspa" / "cotas.json").read_text(encoding="utf-8"))
        confere("4 processos x 40 gravações em cotas.json: as 160 partes ficaram", len(cache) == 160
                and not list((pasta / ".bspa").glob("*.tmp")), f"{len(cache)} partes")
    finally:
        shutil.rmtree(pasta, ignore_errors=True)


def a4():
    print("\n--- A4: cópia com PID + fsync; trava só destrava se travou; open com nova tentativa ---")
    import time as _time
    pasta = Path(tempfile.mkdtemp(prefix="bspa-a4-"))
    antigo_replace, antigo_fsync, antigo_sleep = os.replace, os.fsync, _time.sleep
    trocas, discos = [], []
    try:
        arq = pasta / "x.json"
        os.replace = lambda a, b: trocas.append(Path(a).name) or antigo_replace(a, b)
        os.fsync = lambda fd: discos.append(fd) or antigo_fsync(fd)
        bspa._gravar_atomico(arq, '{"a": 1}\n')
        os.replace, os.fsync = antigo_replace, antigo_fsync
        confere("cópia com o PID no nome e fsync antes da troca",
                trocas == [f"x.json.{os.getpid()}.tmp"] and len(discos) == 1
                and arq.read_text(encoding="utf-8") == '{"a": 1}\n', (trocas, discos))

        def sempre_ocupado(a, b):
            raise PermissionError("ocupado")
        os.replace, _time.sleep = sempre_ocupado, (lambda s: None)
        try:
            bspa._gravar_atomico(arq, '{"a": 2}\n')
            deu_erro = False
        except PermissionError:
            deu_erro = True
        os.replace = antigo_replace
        confere("troca impossível: erro claro, arquivo antigo inteiro e a cópia não sobra",
                deu_erro and arq.read_text(encoding="utf-8") == '{"a": 1}\n' and not list(pasta.glob("*.tmp")), "")

        trava = pasta / "t.lock"
        with bspa._TravaArquivo(trava) as primeira:
            with bspa._TravaArquivo(trava) as segunda:      # não consegue (a primeira segura): segue sem trava
                pass
            with bspa._TravaArquivo(trava) as terceira:     # a segunda não destravou a da primeira
                pass
            confere("sem conseguir a trava: travado=False, segue sem parar e não solta a trava de quem tem",
                    primeira.travado and not segunda.travado and not terceira.travado, "")
        with bspa._TravaArquivo(trava) as quarta:
            ok4 = quarta.travado
        confere("solta a trava no fim e a próxima consegue", ok4 and not quarta.travado and quarta.f is None, "")

        tentativas = []

        def open_ocupado(*a, **k):
            tentativas.append(1)
            if len(tentativas) <= 2:
                raise PermissionError("arquivo ocupado")
            return open(*a, **k)
        bspa.open = open_ocupado
        try:
            with bspa._TravaArquivo(pasta / "u.lock") as t:
                ok5 = t.travado
        finally:
            del bspa.open
        confere("open com PermissionError: tenta de novo e consegue a trava", ok5 and len(tentativas) == 3, tentativas)
    finally:
        os.replace, os.fsync, _time.sleep = antigo_replace, antigo_fsync, antigo_sleep
        shutil.rmtree(pasta, ignore_errors=True)


def a5():
    print("\n--- A5: o .bspa-tarefa-agy.md nunca sobra na pasta do projeto ---")
    grande = ("Especificação longa. " * 2600) + "FIM-DA-TAREFA"
    pasta = Path(tempfile.mkdtemp(prefix="bspa-a5-"))
    anexo = pasta / bspa.AGY_ANEXO
    antigo_achar, antigo_popen, antigo_avisar = bspa.achar, subprocess.Popen, bspa.avisar
    try:
        bspa.avisar = lambda *a, **k: None
        bspa.achar = lambda nome, extras: None
        ns = ns_de("team_run", "equipe", "--ia", "antigravity", "--pasta", pasta, "--tarefa", grande, "--aqui",
                   "--fechar", "--sem-codigo")
        rc = bspa.team_run(ns)
        confere("sem o agy instalado: sai com erro e nem cria o arquivo", rc == 1 and not anexo.exists(), rc)
        visto = {}

        def queda(cmd, **kw):
            if len(cmd) < 3 or cmd[1] != "-p":       # versão e cota do agy falso: como programa que não existe
                raise FileNotFoundError(cmd[0])
            visto["existia"] = anexo.exists()
            visto["pedido"] = cmd[2]
            raise RuntimeError("queda simulada no meio")
        bspa.achar = lambda nome, extras: str(pasta / "agy-falso.exe")
        subprocess.Popen = queda
        try:
            bspa.team_run(ns)
            caiu = False
        except RuntimeError:
            caiu = True
        confere("erro no meio: o arquivo existia durante a rodada e foi apagado no fim",
                caiu and visto.get("existia") and bspa.AGY_ANEXO in (visto.get("pedido") or "") and not anexo.exists(),
                visto)
    finally:
        bspa.achar, subprocess.Popen, bspa.avisar = antigo_achar, antigo_popen, antigo_avisar
        shutil.rmtree(pasta, ignore_errors=True)


def a6():
    print("\n--- A6: a cota do Antigravity procura o agy nos mesmos lugares ---")
    import inspect
    fonte = inspect.getsource(bspa._cota_agy)
    confere("_cota_agy usa AGY_LUGARES (sem lista repetida)", "AGY_LUGARES" in fonte and ".gemini/bin" not in fonte, "")


def main():
    for teste in (c1, c2, c3, c4, c5, c6, a1, a2, a3, a4, a5, a6):
        teste()
    print("\nRESULTADO: " + ("tudo passou" if not falhas else f"{len(falhas)} falha(s): " + "; ".join(falhas)))
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(main())
