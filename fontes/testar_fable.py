#!/usr/bin/env python3
"""Teste local da 5.3.0 (atualizado na 5.7.6: autonomia total, erro comum x grave, silêncio): o Fable como reserva
automática do Opus.
Não chama nenhuma IA, não gasta cota e NUNCA abre o Fable de verdade: o Claude é trocado por um comando falso
(--claude-falso) que só anota os argumentos que receberia. As equipes rodam no simulador (fontes/simulador_ia.py).
Uso: python fontes/testar_fable.py"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
sys.path.insert(0, str(AQUI))
from testar_sugestoes import BSPA, rodar, confere, equipe, eventos, falhas  # noqa: E402
os.environ["BSPA_SEM_NOTIFICACAO"] = "1"  # testes: nenhuma notificação do Windows de verdade (vale para os subprocessos)
os.environ["BSPA_SEM_FABLE_AUTO"] = "1"  # 5.7.7: o checar automático do Fable só onde o teste pede (com Claude falso)

COMUNS = ("--sem-notificacao", "--porta", "9")
LINHA_ENTROU = "⚙ Fable entrou — corrigindo o projeto."
LINHA_DEVOLVEU = "⚙ Fable devolveu a coordenação ao Opus."
ARQUIVOS = []  # Claude falso e anotações, apagados no fim


def projeto(contrato=True):
    pasta = Path(tempfile.mkdtemp(prefix="bspa-fable-"))
    for d in ("backend", "frontend", "testes", "contratos"):
        (pasta / d).mkdir()
    if contrato:
        rc, out = rodar("contrato", "criar", "--pasta", pasta, "--metodo", "08", "--categoria", "AE")
        assert rc == 0, out
        arq = pasta / ".bspa" / "contrato.json"
        c = json.loads(arq.read_text(encoding="utf-8"))
        c["areas"] = {"claude": ["contratos/"], "codex": ["backend/"], "antigravity": ["frontend/"], "opencode": ["testes/"]}
        arq.write_text(json.dumps(c, ensure_ascii=False, indent=2), encoding="utf-8")
    falso = pasta.parent / (pasta.name + "-claude-falso.py")
    ARQUIVOS.extend([falso, pasta.parent / (pasta.name + "-claude-falso.jsonl")])
    anotado = pasta.parent / (pasta.name + "-claude-falso.jsonl")
    falso.write_text("import json, os, sys\n"
                     f"with open(r'{anotado}', 'a', encoding='utf-8') as f:\n"
                     "    f.write(json.dumps({'argv': sys.argv[1:], 'coord': os.environ.get('BSPA_COORDENADOR'), "
                     "'cwd': os.getcwd()}) + '\\n')\n", encoding="utf-8")
    return pasta, falso, anotado


def chamadas(anotado):
    return [json.loads(l) for l in anotado.read_text(encoding="utf-8").splitlines()] if anotado.exists() else []


def estado(pasta):
    arq = pasta / ".bspa" / "fable.json"
    return json.loads(arq.read_text(encoding="utf-8")) if arq.exists() else {}


def evs(pasta, nome):
    return [e for e in eventos(pasta) if e.get("evento") == nome]


def alertar(pasta, falso, motivo="mesma rota falhou 3 vezes por caminhos diferentes", *extra):
    return rodar("fable", "alertar", "--pasta", pasta, "--motivo", motivo, "--claude-falso", falso, *COMUNS, *extra)


def orientar(pasta, texto=None):
    (pasta / ".bspa" / "orientacao-fable.md").write_text(texto or (
        "# Orientação do Fable\n\n## O que estava errado\nA rota /api/pedidos estava na área de duas equipes.\n\n"
        "## O que corrigi\nContrato v3: a rota ficou só com o codex.\n\n## Como o Opus deve seguir\n"
        "Reabra o codex na tarefa 3 e rode o teste integrado.\n"), encoding="utf-8")


def devolver_e_ler(pasta):
    orientar(pasta)
    rc1, o1 = rodar("fable", "devolver", "--pasta", pasta, *COMUNS)
    rc2, o2 = rodar("fable", "lida", "--pasta", pasta)
    return rc1 == 0 and rc2 == 0, o1 + o2


def t1_alerta_abre_o_fable():
    print("\n--- 1: o Opus emite um alerta ao Fable: o kit abre o Fable sem pedir permissão (autonomia total) ---")
    pasta, falso, anotado = projeto()
    try:
        rc, out = rodar("fable", "alertar", "--pasta", pasta, "--claude-falso", falso, *COMUNS)
        confere("alertar sem --motivo é recusado", rc != 0 and "--motivo" in out, out)
        confere("recusado não abre nada", not chamadas(anotado) and not estado(pasta).get("ativo"), out)
        rc, out = alertar(pasta, falso, "equipe desorganizada: codex e antigravity mexendo no mesmo arquivo",
                          "--tentativas", "1) devolvi; 2) mudei o contrato; 3) dividi por arquivo")
        ch = chamadas(anotado)
        confere("abriu o Claude (falso) uma vez", rc == 0 and len(ch) == 1, out)
        argv = ch[0]["argv"] if ch else []
        confere("com --model fable", argv[:2] == ["--model", "fable"], argv)
        pedido = argv[-1] if argv else ""
        confere("pedido manda ler o alerta, lider.md, registro e devoluções",
                all(x in pedido for x in (".bspa/fable-alerta.md", ".bspa/lider.md", ".bspa/registro.jsonl",
                                          ".bspa/devolucoes/", "retomar --pasta .")), pedido)
        confere("pedido manda assumir, corrigir, reorganizar, gravar a orientação e devolver",
                all(x in pedido for x in ("ASSUME a coordenação", "--pelo-fable", ".bspa/orientacao-fable.md",
                                          "fable devolver --pasta .", "AUTONOMIA TOTAL")), pedido)
        confere("pedido traz a ordem do dono: avaliar, achar onde quebrou, recuperar, reorganizar a equipe, devolver",
                all(x in pedido for x in ("1) avalie o estado do projeto inteiro e da equipe", "2) ache onde o projeto quebrou e por quê",
                                          "3) recupere o projeto", "4) realinhe e reorganize a equipe", "5) devolva a coordenação ao Opus")), pedido)
        confere("sem --erro vale erro grave (o Opus não consegue): intervenção completa",
                "opus_travou" in pedido and "intervenção completa" in pedido, pedido)
        confere("o motivo vai no pedido", "mesmo arquivo" in pedido, pedido)
        confere("a conversa do Fable sabe que é o Fable (BSPA_COORDENADOR) e abre na pasta do projeto",
                ch and ch[0]["coord"] == "fable" and Path(ch[0]["cwd"]).resolve() == pasta.resolve(), ch)
        e = estado(pasta)
        confere("fable.json: ativo, entrada 1, sem limite, erro grave, motivo e tentativas",
                e.get("ativo") is True and e.get("entrada") == 1 and "maximo" not in e and e.get("tipo") == "grave"
                and "mesmo arquivo" in e.get("motivo", "") and "dividi" in e.get("tentativas", ""), e)
        confere("registro: alerta_fable, fable_entrou e fable_aberto",
                evs(pasta, "alerta_fable") and evs(pasta, "fable_entrou") and evs(pasta, "fable_entrou")[0].get("tipo") == "grave"
                and evs(pasta, "fable_aberto"), eventos(pasta)[-4:])
        alerta = (pasta / ".bspa" / "fable-alerta.md").read_text(encoding="utf-8")
        confere("fable-alerta.md com motivo, tentativas, entrada 1 sem limite e a ordem do trabalho",
                "mesmo arquivo" in alerta and "dividi por arquivo" in alerta and "1 neste projeto (autonomia total, sem limite)" in alerta
                and "Recuperar o projeto" in alerta, alerta)
        lider = (pasta / ".bspa" / "lider.md").read_text(encoding="utf-8")
        confere("lider.md anota que o Fable assumiu", "FABLE assumiu a coordenação" in lider, lider[-400:])
        confere("na conversa aparece SÓ a linha '⚙ Fable entrou — corrigindo o projeto.'", out.strip() == LINHA_ENTROU, out)
        rc, out = alertar(pasta, falso, "outro problema")
        confere("segundo alerta com o Fable já coordenando: nada novo", rc == 0 and "já está coordenando" in out and
                len(chamadas(anotado)) == 1 and len(evs(pasta, "fable_entrou")) == 1, out)
    finally:
        shutil.rmtree(pasta, ignore_errors=True)


def t2_pausa_enquanto_coordena():
    print("\n--- 2: enquanto o Fable coordena, o Opus não lança tarefa nem muda o contrato ---")
    pasta, falso, anotado = projeto()
    try:
        alertar(pasta, falso)
        rc, out = equipe(pasta, "codex", "--tarefa-id", "t1", cenario=[{"fala": "ok"}])
        confere("equipe nova do Opus é recusada", rc == 1 and "O Fable está coordenando" in out and
                not any(e.get("evento") == "reservou" for e in eventos(pasta)), out[-300:])
        rc, out = rodar("contrato", "mudar", "--pasta", pasta, "--nota", "x", "--afeta", "codex")
        confere("contrato mudar do Opus é recusado (versão igual)", rc == 1 and json.loads(
            (pasta / ".bspa" / "contrato.json").read_text(encoding="utf-8"))["versao"] == 1, out)
        rc, out = rodar("devolver", "--pasta", pasta, "--equipe", "codex", "--tarefa-id", "t1", "--falhou", "x")
        confere("devolver do Opus é recusado", rc == 1 and not evs(pasta, "devolvida"), out)
        rc, out = rodar("retomar", "--checar", "--pasta", pasta)
        confere("retomar --checar mostra FABLE COORDENANDO", "FABLE COORDENANDO" in out, out)
        rc, out = equipe(pasta, "codex", "--tarefa-id", "t1", "--pelo-fable", cenario=[{"escreve": "backend/a.js", "texto": "1"}, {"fala": "ok"}])
        confere("o Fable lança equipe com --pelo-fable", rc == 0 and (pasta / "backend" / "a.js").exists(), out[-300:])
        env = dict(os.environ, BSPA_COORDENADOR="fable", PYTHONIOENCODING="utf-8")
        p = subprocess.run([sys.executable, str(BSPA), "contrato", "mudar", "--pasta", str(pasta), "--nota", "rota só do codex",
                            "--afeta", "codex"], env=env, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0), capture_output=True, text=True, encoding="utf-8")
        confere("o Fable muda o contrato (BSPA_COORDENADOR=fable herdado da conversa dele)", p.returncode == 0 and json.loads(
            (pasta / ".bspa" / "contrato.json").read_text(encoding="utf-8"))["versao"] == 2, p.stdout + p.stderr)
        rc, out = rodar("devolver", "--pasta", pasta, "--equipe", "codex", "--tarefa-id", "t1", "--falhou", "faltou validar", "--pelo-fable")
        confere("o Fable devolve tarefa com --pelo-fable", rc == 0 and evs(pasta, "devolvida"), out)
    finally:
        shutil.rmtree(pasta, ignore_errors=True)


def t3_orientacao_e_devolucao():
    print("\n--- 3: o Fable grava a orientação e devolve; o Opus lê antes de continuar ---")
    pasta, falso, anotado = projeto()
    try:
        rc, out = rodar("fable", "devolver", "--pasta", pasta, *COMUNS)
        confere("devolver sem o Fable coordenando: nada a devolver", rc == 1, out)
        alertar(pasta, falso)
        rc, out = rodar("fable", "devolver", "--pasta", pasta, *COMUNS)
        confere("devolver sem orientação é recusado (continua coordenando)", rc != 0 and "orientacao-fable.md" in out
                and estado(pasta).get("ativo") is True, out)
        orientar(pasta, "curta")
        rc, out = rodar("fable", "devolver", "--pasta", pasta, *COMUNS)
        confere("orientação vazia/curta demais é recusada", rc != 0 and estado(pasta).get("ativo") is True, out)
        orientar(pasta)
        rc, out = rodar("fable", "devolver", "--pasta", pasta, *COMUNS)
        e = estado(pasta)
        confere("devolver com a orientação: Fable sai, orientação ainda não lida", rc == 0 and e.get("ativo") is False and
                e.get("orientacao_lida") is False and len(e.get("historico", [])) == 1, out)
        confere("registro fable_devolveu + SÓ a linha '⚙ Fable devolveu a coordenação ao Opus.'", evs(pasta, "fable_devolveu")
                and out.strip() == LINHA_DEVOLVEU, out)
        lider = (pasta / ".bspa" / "lider.md").read_text(encoding="utf-8")
        confere("lider.md: próximo passo é ler a orientação", "FABLE devolveu" in lider and "fable lida" in lider, lider[-400:])
        rc, out = equipe(pasta, "codex", "--tarefa-id", "t2", cenario=[{"fala": "ok"}])
        confere("antes de ler a orientação o Opus não lança tarefa", rc == 1 and "leia .bspa/orientacao-fable.md" in out, out[-300:])
        rc, out = rodar("retomar", "--checar", "--pasta", pasta)
        confere("retomar --checar lembra de ler a orientação", "o Fable devolveu" in out, out)
        rc, out = rodar("fable", "lida", "--pasta", pasta)
        confere("fable lida mostra a orientação e confirma", rc == 0 and "Como o Opus deve seguir" in out and
                estado(pasta).get("orientacao_lida") is True and evs(pasta, "fable_orientacao_lida"), out)
        rc, out = equipe(pasta, "codex", "--tarefa-id", "t2", cenario=[{"fala": "ok"}])
        confere("depois de lida, o Opus volta a lançar tarefa", rc == 0, out[-300:])
        rc, out = rodar("fable", "estado", "--pasta", pasta)
        confere("estado: na reserva, 1 entrada, sem limite", "na reserva" in out and "neste projeto: 1 (autonomia total, sem limite)" in out, out)
    finally:
        shutil.rmtree(pasta, ignore_errors=True)


def t4_sem_limite():
    print("\n--- 4: sem limite de entradas: o Fable entra quantas vezes precisar, sem pedir permissão ---")
    pasta, falso, anotado = projeto()
    try:
        oks = []
        for i in range(4):
            rc, out = alertar(pasta, falso, f"problema {i + 1}")
            oks.append(rc == 0 and estado(pasta).get("ativo") is True and out.strip() == LINHA_ENTROU)
            ok, o = devolver_e_ler(pasta)
            oks.append(ok)
            time.sleep(1.1)
        confere("4 entradas seguidas, todas sem pedir permissão", all(oks) and len(chamadas(anotado)) == 4
                and len(evs(pasta, "fable_entrou")) == 4, oks)
        confere("nenhum pedido de permissão no registro", not evs(pasta, "fable_pedido"), eventos(pasta)[-3:])
        rc, out = alertar(pasta, falso, "problema 5", "--permitido")
        confere("--permitido antigo é aceito e ignorado (entra igual)", rc == 0 and estado(pasta).get("entrada") == 5, out)
    finally:
        shutil.rmtree(pasta, ignore_errors=True)


def t5_configuracao():
    print("\n--- 5: contrato configura o modelo (max_entradas antigo é ignorado); permissoes_retomada vale para o Fable ---")
    pasta, falso, anotado = projeto()
    try:
        arq = pasta / ".bspa" / "contrato.json"
        c = json.loads(arq.read_text(encoding="utf-8"))
        confere("contrato novo já vem com fable {modelo fable} (sem limite)", c.get("fable") == {"modelo": "fable"}, c.get("fable"))
        rc, out = rodar("contrato", "conferir", "--pasta", pasta)
        confere("contrato conferir aceita o bloco fable", rc == 0, out[-400:])
        c["fable"] = {"max_entradas": 0, "modelo": "claude-fable-5-2"}
        arq.write_text(json.dumps(c, ensure_ascii=False), encoding="utf-8")
        c["permissoes_retomada"] = True
        arq.write_text(json.dumps(c, ensure_ascii=False), encoding="utf-8")
        rc, out = alertar(pasta, falso)
        confere("max_entradas 0 de contrato antigo: ignorado, entra sem pedir", rc == 0 and len(chamadas(anotado)) == 1
                and "permissão" not in out, out)
        argv = (chamadas(anotado) or [{"argv": []}])[-1]["argv"]
        confere("modelo do contrato vai no --model", argv[:2] == ["--model", "claude-fable-5-2"], argv)
        confere("permissoes_retomada true: só --permission-mode acceptEdits (nunca pula tudo)",
                "acceptEdits" in argv and not any("dangerously" in a for a in argv), argv)
        c["fable"] = {"max_entradas": "muitas", "modelo": ""}
        arq.write_text(json.dumps(c, ensure_ascii=False), encoding="utf-8")
        rc, out = rodar("fable", "estado", "--pasta", pasta)
        confere("valor inválido no contrato volta ao padrão (fable)", "modelo: fable" in out and "sem limite" in out, out)
    finally:
        shutil.rmtree(pasta, ignore_errors=True)


def t6_esperar_sem_contrato_e_ingles():
    print("\n--- 6: esperar, projeto sem contrato, dois alertas ao mesmo tempo e saída em inglês ---")
    pasta, falso, anotado = projeto()
    try:
        alertar(pasta, falso)
        rc, out = rodar("fable", "esperar", "--pasta", pasta, "--max-min", "0.005", "--intervalo", "0.2")
        confere("esperar com tempo máximo: sai com 1 se o Fable ainda coordena", rc == 1, out)
        p = rodar("fable", "esperar", "--pasta", pasta, "--intervalo", "0.2", "--max-min", "1", esperar=False)
        time.sleep(1.0)
        orientar(pasta)
        rodar("fable", "devolver", "--pasta", pasta, *COMUNS)
        saida = p.communicate(timeout=60)[0]
        confere("esperar volta sozinho quando o Fable devolve", p.returncode == 0 and "fable lida" in saida, saida)
    finally:
        shutil.rmtree(pasta, ignore_errors=True)
    pasta, falso, anotado = projeto(contrato=False)
    try:
        rc, out = alertar(pasta, falso, "projeto de um agente só travou")
        confere("sem contrato (metodologias 01 a 06) o alerta também abre o Fable", rc == 0 and len(chamadas(anotado)) == 1
                and estado(pasta).get("ativo"), out)
    finally:
        shutil.rmtree(pasta, ignore_errors=True)
    pasta, falso, anotado = projeto()
    try:
        procs = [rodar("fable", "alertar", "--pasta", pasta, "--motivo", f"ao mesmo tempo {i}", "--claude-falso", falso, *COMUNS,
                       esperar=False) for i in range(3)]
        for pr in procs:
            pr.communicate(timeout=60)
        confere("3 alertas ao mesmo tempo: o Fable entra uma vez só (trava)", len(evs(pasta, "fable_entrou")) == 1 and
                len(chamadas(anotado)) == 1, eventos(pasta)[-6:])
    finally:
        shutil.rmtree(pasta, ignore_errors=True)
    pasta, falso, anotado = projeto()
    try:
        env = dict(os.environ, BSPA_LANG="en", PYTHONIOENCODING="utf-8")
        p = subprocess.run([sys.executable, str(BSPA), "fable", "alertar", "--pasta", str(pasta), "--motivo", "stuck",
                            "--claude-falso", str(falso), *COMUNS], env=env, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0), capture_output=True, text=True, encoding="utf-8")
        argv = (chamadas(anotado) or [{"argv": [""]}])[-1]["argv"]
        confere("em inglês: a linha e o pedido do Fable em inglês", p.stdout.strip() == "⚙ Fable came in — fixing the project." and
                "You are FABLE" in argv[-1] and "TAKE OVER" in argv[-1], p.stdout + p.stderr)
    finally:
        shutil.rmtree(pasta, ignore_errors=True)


def registro_add(pasta, **linha):
    from datetime import datetime
    arq = pasta / ".bspa" / "registro.jsonl"
    linha = dict({"hora": datetime.now().astimezone().isoformat(timespec="seconds")}, **linha)
    with open(arq, "a", encoding="utf-8") as f:
        f.write(json.dumps(linha, ensure_ascii=False) + "\n")


def t7_erro_comum_e_grave():
    print("\n--- 7 (5.7.6): erro GRAVE entra na hora; erro COMUM deixa o Fable em alerta e entra se afetar ou repetir ---")
    for codigo in ("teste_quebrou", "arquivo_outra_area", "contrato_violado", "equipe_parada", "tarefa_repetida"):
        pasta, falso, anotado = projeto()
        try:
            rc, out = alertar(pasta, falso, f"caso {codigo}", "--erro", codigo)
            pedido = (chamadas(anotado) or [{"argv": [""]}])[-1]["argv"][-1]
            confere(f"grave {codigo}: entra na hora, intervenção completa", rc == 0 and len(chamadas(anotado)) == 1
                    and estado(pasta).get("tipo") == "grave" and "intervenção completa" in pedido
                    and "agentes e os subagentes" in pedido and out.strip() == LINHA_ENTROU, out)
        finally:
            shutil.rmtree(pasta, ignore_errors=True)
    pasta, falso, anotado = projeto()
    try:
        rc, out = alertar(pasta, falso, "dividiu mal a tarefa 2", "--erro", "divisao_errada")
        e = estado(pasta)
        confere("comum 1ª vez: o Fable fica em ALERTA, não abre nada", rc == 0 and not chamadas(anotado) and not e.get("ativo")
                and (e.get("vigia") or {}).get("erros", {}).get("divisao_errada") == 1 and evs(pasta, "fable_em_alerta")
                and LINHA_ENTROU not in out, out)
        rc, out = rodar("fable", "estado", "--pasta", pasta)
        confere("estado mostra o Fable em alerta", "Fable em alerta" in out and "divisao_errada x1" in out, out)
        rc, out = alertar(pasta, falso, "outro tipo", "--erro", "atraso")
        confere("comum de outro tipo: continua só em alerta", rc == 0 and not chamadas(anotado), out)
        rc, out = alertar(pasta, falso, "dividiu mal de novo", "--erro", "divisao_errada")
        pedido = (chamadas(anotado) or [{"argv": [""]}])[-1]["argv"][-1]
        confere("comum que se repete: o Fable entra (correção) e devolve ao Opus", rc == 0 and len(chamadas(anotado)) == 1
                and estado(pasta).get("ativo") and "correção (o erro se repetiu)" in pedido and out.strip() == LINHA_ENTROU, out)
    finally:
        shutil.rmtree(pasta, ignore_errors=True)
    pasta, falso, anotado = projeto()
    try:
        rc, out = alertar(pasta, falso, "comando errado apagou o plano", "--erro", "comando_errado", "--afeta")
        pedido = (chamadas(anotado) or [{"argv": [""]}])[-1]["argv"][-1]
        confere("comum que afeta o projeto (--afeta): entra logo", rc == 0 and len(chamadas(anotado)) == 1
                and "correção (afeta o projeto)" in pedido, out)
        rc, out = alertar(pasta, falso, "x", "--erro", "nao_existe")
        confere("código desconhecido é recusado com a lista", rc != 0 and "teste_quebrou" in out and "teste_falhou" in out, out)
    finally:
        shutil.rmtree(pasta, ignore_errors=True)
    pasta, falso, anotado = projeto()
    try:
        rc, out = rodar("fable", "checar", "--pasta", pasta, "--claude-falso", falso, *COMUNS)
        confere("checar sem erro grave no registro: não entra", rc == 0 and not chamadas(anotado), out)
        registro_add(pasta, evento="devolvida", equipe="codex", tarefa_id="t9", detalhe="faltou validar")
        rc, out = rodar("fable", "checar", "--pasta", pasta, "--claude-falso", falso, *COMUNS)
        confere("uma devolução só não é grave", not chamadas(anotado), out)
        registro_add(pasta, evento="devolvida", equipe="codex", tarefa_id="t9", detalhe="de novo")
        rc, out = rodar("fable", "checar", "--pasta", pasta, "--claude-falso", falso, *COMUNS)
        confere("a mesma tarefa falhando de novo: checar faz o Fable entrar sozinho", rc == 0 and len(chamadas(anotado)) == 1
                and estado(pasta).get("erro") == "tarefa_repetida" and estado(pasta).get("origem") == "kit"
                and out.strip() == LINHA_ENTROU, out)
        devolver_e_ler(pasta)
        rc, out = rodar("fable", "checar", "--pasta", pasta, "--claude-falso", falso, *COMUNS)
        confere("depois que o Fable devolve, o mesmo erro antigo não volta a chamar", len(chamadas(anotado)) == 1, out)
        for ev, cod in (("barrado", "contrato_violado"), ("desfeito_fora", "arquivo_outra_area")):
            registro_add(pasta, evento=ev, equipe="antigravity", arquivo="backend/a.py", detalhe="backend/a.py")
            rc, out = rodar("fable", "checar", "--pasta", pasta, "--claude-falso", falso, *COMUNS)
            confere(f"registro {ev}: checar acha '{cod}' e o Fable entra", estado(pasta).get("erro") == cod
                    and estado(pasta).get("ativo"), out)
            devolver_e_ler(pasta)
            time.sleep(1.1)
        registro_add(pasta, evento="liberada", equipe="codex", tarefa_id="t3", motivo_fim="sem sinal")
        rc, out = rodar("fable", "checar", "--pasta", pasta, "--claude-falso", falso, *COMUNS)
        confere("equipe parada (sem sinal): checar faz o Fable entrar", estado(pasta).get("erro") == "equipe_parada", out)
    finally:
        shutil.rmtree(pasta, ignore_errors=True)


def main():
    for teste in (t1_alerta_abre_o_fable, t2_pausa_enquanto_coordena, t3_orientacao_e_devolucao, t4_sem_limite,
                  t5_configuracao, t6_esperar_sem_contrato_e_ingles, t7_erro_comum_e_grave):
        teste()
    for a in ARQUIVOS:
        Path(a).unlink(missing_ok=True)
    print("\nRESULTADO: " + ("tudo passou" if not falhas else f"{len(falhas)} falha(s): " + "; ".join(falhas)))
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(main())
