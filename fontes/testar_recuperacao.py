#!/usr/bin/env python3
"""Teste local da recuperação de emergência e cota: queda no meio (processo morto), reinício simulado, cota acabada
(aviso de cada IA), internet, itens e fotos, retomar, divisão do que sobrou, líder (aviso 85%, pausa 90%), vigia de
volta com comando falso, interino, medidor de cotas (80%/90%) e substituição.
Não chama nenhuma IA e não gasta cota: usa fontes/simulador_ia.py e os dados de exemplo de fontes/exemplos/.
Uso: python fontes/testar_recuperacao.py"""
import datetime
import http.server
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path
os.environ["BSPA_SEM_NOTIFICACAO"] = "1"  # testes: nenhuma notificação do Windows de verdade (vale para os subprocessos)
os.environ["BSPA_SEM_FABLE_AUTO"] = "1"  # 5.7.7: o checar automático do Fable só onde o teste pede (com Claude falso)

RAIZ = Path(__file__).resolve().parent.parent
BSPA = RAIZ / "kit" / "bspa.py"
SIM = RAIZ / "fontes" / "simulador_ia.py"
EXEMPLOS = RAIZ / "fontes" / "exemplos"
falhas = []
pastas = []
ENV_LIMPO = ("BSPA_LANG", "BSPA_SIM_CENARIO", "BSPA_SIM_ECO", "BSPA_BOOT", "BSPA_STATUSLINE", "BSPA_CODEX_HOME",
             "BSPA_AGY_USAGE")


def ambiente(cenario=None, eco=None, extra=None):
    env = dict(os.environ, PYTHONIOENCODING="utf-8", HABBLAUD_PORT="9")   # escritório: porta fechada
    env.setdefault("BSPA_SEM_VOLTA_AUTO", "1")     # 5.4.0: sem vigia de volta em segundo plano nestes testes
    env.setdefault("BSPA_SEM_NOTIFICACAO", "1")
    for k in ENV_LIMPO:
        env.pop(k, None)
    if cenario is not None:
        env["BSPA_SIM_CENARIO"] = json.dumps(cenario)
    if eco:
        env["BSPA_SIM_ECO"] = str(eco)
    env.update(extra or {})
    return env


def rodar(*args, cenario=None, eco=None, extra=None, pasta=None, esperar=True):
    cmd = [sys.executable, str(BSPA)] + [str(a) for a in args]
    env = ambiente(cenario, eco, extra)
    if not esperar:
        return subprocess.Popen(cmd, env=env, cwd=pasta, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0), stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                text=True, encoding="utf-8", errors="replace")
    p = subprocess.run(cmd, env=env, cwd=pasta, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0), capture_output=True, text=True, encoding="utf-8", errors="replace",
                       timeout=180)
    return p.returncode, p.stdout + p.stderr


def confere(nome, ok, detalhe=""):
    print(("  ok    " if ok else "  FALHA ") + nome + ("" if ok else f"  -> {str(detalhe)[-900:]}"))
    if not ok:
        falhas.append(nome)


def eventos(pasta):
    arq = pasta / ".bspa" / "registro.jsonl"
    return [json.loads(l) for l in arq.read_text(encoding="utf-8").splitlines()] if arq.exists() else []


def contrato(pasta):
    return json.loads((pasta / ".bspa" / "contrato.json").read_text(encoding="utf-8"))


def gravar_contrato(pasta, c):
    (pasta / ".bspa" / "contrato.json").write_text(json.dumps(c, ensure_ascii=False, indent=2), encoding="utf-8")


def projeto(categoria="G"):
    pasta = Path(tempfile.mkdtemp(prefix="bspa-recup-"))
    pastas.append(pasta)
    for d in ("backend", "frontend", "testes", "outra", "contratos"):
        (pasta / d).mkdir()
    (pasta / "contratos" / "tipos.md").write_text("# tipos\n", encoding="utf-8")
    (pasta / "README.md").write_text("# projeto\n", encoding="utf-8")
    rodar("contrato", "criar", "--pasta", pasta, "--forcar")
    c = contrato(pasta)
    c["categoria"] = categoria
    gravar_contrato(pasta, c)
    return pasta


def equipe(pasta, ia, tarefa, tid, *extra, cenario=None, eco=None, env=None, esperar=True):
    return rodar("equipe", "--ia", ia, "--pasta", pasta, "--tarefa", tarefa, "--aqui", "--fechar", "--sem-codigo",
                 "--simulador", SIM, "--tarefa-id", tid, *extra, cenario=cenario, eco=eco, extra=env, esperar=esperar)


def matar(proc):
    if os.name == "nt":
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(proc.pid)], capture_output=True)
    else:
        proc.kill()
    try:
        proc.communicate(timeout=20)
    except subprocess.TimeoutExpired:
        pass


def esperar_ate(cond, seg=20):
    fim = time.time() + seg
    while time.time() < fim:
        if cond():
            return True
        time.sleep(0.25)
    return False


def agora():
    return datetime.datetime.now().astimezone()


def ultimo(pasta, tid, evento=None):
    for e in reversed(eventos(pasta)):
        if e.get("tarefa_id") == tid and (evento is None or e.get("evento") == evento):
            return e
    return {}


class _Escritorio(http.server.BaseHTTPRequestHandler):
    snapshot = {}

    def do_GET(self):
        corpo = json.dumps(self.snapshot).encode("utf-8")
        self.send_response(200)
        self.send_header("content-type", "application/json")
        self.end_headers()
        self.wfile.write(corpo)

    def log_message(self, *a):
        pass


def teste_queda_reinicio():
    print("\n[1] Itens, fotos, queda no meio (processo morto) e reinício simulado")
    pasta = projeto()
    eco = pasta.parent / (pasta.name + "-eco.txt")
    tarefa = "Backend:\n1. criar backend/a.py\n2. criar backend/b.py\n3. criar backend/d.py"
    cen = [{"item": 1, "estado": "metade", "arquivos": ["backend/a.py"]},
           {"escreve": "backend/a.py", "texto": "a = 1\n"},
           {"item": 1, "estado": "feito"},
           {"item": 2, "estado": "metade", "arquivos": ["backend/b.py"]},
           {"escreve": "backend/b.py", "texto": "b = 2\n"},
           {"pulsa": 90}]
    bg = equipe(pasta, "codex", tarefa, "t-queda", "--foto-seg", "1", cenario=cen, eco=eco, esperar=False)
    achou = esperar_ate(lambda: any("backend/b.py" in f.read_text(encoding="utf-8")
                                    for f in (pasta / ".bspa" / "fotos").glob("codex-t-queda-*.json")), 30)
    confere("foto automática grava os arquivos mudados", achou)
    texto = eco.read_text(encoding="utf-8") if eco.exists() else ""
    confere("tarefa recebe a instrução de itens e pausa", "ITENS E PAUSA" in texto and ".bspa/itens-codex.json" in texto
            and ".bspa/pausa.json" in texto, texto[-400:])
    matar(bg)
    confere("processo morto: sem 'feita' nem 'liberada' no registro",
            not any(e.get("tarefa_id") == "t-queda" and e["evento"] in ("feita", "liberada") for e in eventos(pasta)))
    itens = json.loads((pasta / ".bspa" / "itens-codex.json").read_text(encoding="utf-8"))["itens"]
    confere("itens numerados criados pelo kit e marcados pela equipe", len(itens) == 3 and
            [i["estado"] for i in itens] == ["feito", "metade", "nao"], itens)
    confere("tarefa guardada para relançar", (pasta / ".bspa" / "tarefas" / "codex-t-queda.md").exists())
    rc, out = rodar("retomar", "--pasta", pasta)
    print("--- retomar ---\n" + out.rstrip())
    confere("retomar: parada, motivo caiu", "Tarefa t-queda: PARADA · motivo: a IA caiu" in out, out)
    confere("retomar: feito / pela metade / não começado", "feito: 1 (backend/a.py)" in out and
            "pela metade: 2 (backend/b.py)" in out and "não começado: 3" in out, out)
    confere("retomar: foto e próximo passo", "foto de" in out and "backend/b.py" in out and "relançar a mesma tarefa" in out
            and "--tarefa-id t-queda" in out and "item pela metade (2)" in out, out)
    rc, out = rodar("tarefas", "--pasta", pasta)
    confere("tarefas: livre (processo morto)", "t-queda: livre (processo do kit morreu" in out, out)
    boot = {"BSPA_BOOT": agora().isoformat(timespec="seconds")}
    rc, out = rodar("retomar", "--pasta", pasta, extra=boot)
    confere("reinício simulado: motivo energia/reinício", "motivo: energia ou reinício do computador" in out, out)
    rc, out = rodar("retomar", "--pasta", pasta, "--checar", extra=boot)
    print("--- retomar --checar ---\n" + out.rstrip())
    confere("retomar --checar curto", out.count("\n") <= 2 and "codex t-queda (energia" in out, out)
    rc, out = rodar("retomar", "--pasta", pasta, "--en", extra=boot)
    confere("retomar --en", "STOPPED" in out and "power loss" in out and "half-done: 2" in out, out)
    # A mesma tarefa relançada continua com os itens marcados (retomada).
    rc, out = equipe(pasta, "codex", tarefa, "t-queda", cenario=[{"item": 2, "estado": "feito"}, {"item": 3, "estado": "feito"},
                                                                 {"fala": "pronto"}])
    itens = json.loads((pasta / ".bspa" / "itens-codex.json").read_text(encoding="utf-8"))["itens"]
    confere("relançada: itens mantidos e terminados", rc == 0 and [i["estado"] for i in itens] == ["feito"] * 3, out)
    rc, out = rodar("retomar", "--pasta", pasta, "--checar")
    confere("depois de relançar: nada parado", "nada parado" in out, out)


AVISOS = {
    "codex": "You've hit your usage limit. Upgrade to Pro (https://chatgpt.com/explore/pro), visit "
             "https://chatgpt.com/settings/usage to purchase more credits or try again at 11:59 PM.",
    "antigravity": "You've reached your Gemini 3.5 Pro quota limit. Resets in 2h 10m.",
    "opencode": "Free usage limit reached. Connect a provider or subscribe to OpenCode Go to keep going, or switch models.",
}
REDE = {
    "codex": "stream disconnected before completion: error sending request for url (https://chatgpt.com/backend-api/codex/responses)",
    "antigravity": "dial tcp: lookup generativelanguage.googleapis.com: no such host",
    "opencode": "Unable to connect. Is the computer able to access the url?",
}


def teste_cota_internet():
    print("\n[2] Cota acabada e internet (aviso simulado de cada IA)")
    pasta = projeto()
    for ia, aviso in AVISOS.items():
        rc, out = equipe(pasta, ia, "1. parte", f"t-cota-{ia}", cenario=[{"fala": "comecei"}, {"erro": aviso}, {"sai": 1}])
        e = ultimo(pasta, f"t-cota-{ia}", "liberada")
        confere(f"{ia}: liberada (cota)", rc == 1 and e.get("motivo") == "cota", (e, out))
        if ia == "codex":
            confere("codex: volta às 23:59 (try again at 11:59 PM)", "T23:59:00" in str(e.get("volta")), e)
        elif ia == "antigravity":
            falta = (datetime.datetime.fromisoformat(e["volta"]) - agora()).total_seconds() / 60 if e.get("volta") else 0
            confere("antigravity: volta em ~2h10 (Resets in 2h 10m)", 125 < falta < 131, e)
        else:
            confere("opencode: sem hora de volta (a IA não diz)", e.get("volta") is None, e)
    for ia, aviso in REDE.items():
        rc, out = equipe(pasta, ia, "1. parte", f"t-rede-{ia}", cenario=[{"erro": aviso}, {"sai": 1}])
        e = ultimo(pasta, f"t-rede-{ia}", "liberada")
        confere(f"{ia}: liberada (internet)", e.get("motivo") == "internet", (e, out))
    rc, out = equipe(pasta, "codex", "1. parte", "t-fala", cenario=[{"fala": "implementei o rate limit exceeded e a usage limit reached"}, {"sai": 3}])
    confere("fala da IA citando limite não vira cota", ultimo(pasta, "t-fala", "liberada").get("motivo") == "caiu",
            ultimo(pasta, "t-fala"))
    rc, out = rodar("retomar", "--pasta", pasta)
    print("--- retomar ---\n" + out.rstrip())
    confere("retomar: internet sugere conferir e relançar", "conferir a internet e relançar" in out, out)
    return pasta


def teste_dividir():
    print("\n[3] Divisão do que sobrou (cota acabou e volta em 3 h)")
    pasta = projeto("G")
    tarefa = "1. a\n2. b e c\n3. d\n4. c e e\n5. f"
    cen = [{"item": 1, "estado": "feito", "arquivos": ["backend/a.py"]},
           {"item": 2, "estado": "metade", "arquivos": ["backend/b.py", "backend/c.py"]},
           {"item": 3, "estado": "nao", "arquivos": ["backend/d.py"]},
           {"item": 4, "estado": "nao", "arquivos": ["backend/c.py", "backend/e.py"]},
           {"item": 5, "estado": "nao", "arquivos": ["backend/f.py"]},
           {"erro": "You've hit your usage limit. Try again in 3 hours."}, {"sai": 1}]
    equipe(pasta, "codex", tarefa, "t-div", cenario=cen)
    v0 = contrato(pasta)["versao"]
    rc, out = rodar("retomar", "--pasta", pasta)
    confere("retomar: cota que volta em 3 h sugere dividir", "python bspa.py dividir --pasta . --de codex --para" in out, out)
    rc, out = rodar("dividir", "--pasta", pasta, "--de", "codex", "--para", "claude,antigravity")
    print("--- dividir (guiado) ---\n" + out.rstrip())
    linhas = [l for l in out.splitlines() if l.strip().startswith(("claude:", "antigravity:"))]
    confere("guiado: só propõe, contrato igual", "Modo guiado: nada foi mudado" in out and contrato(pasta)["versao"] == v0, out)
    confere("itens 2 e 4 (mesmo arquivo c.py) juntos e pela metade numa equipe só",
            sum("itens 2, 4" in l and "pela metade" in l for l in linhas) == 1, linhas)
    arquivos = [a.strip() for l in linhas for a in l.split("->", 1)[1].split("[")[0].split(",")]
    confere("nenhum arquivo para duas equipes", len(arquivos) == len(set(arquivos)) and "backend/a.py" not in arquivos, arquivos)
    rc, out = rodar("dividir", "--pasta", pasta, "--de", "codex", "--para", "claude,antigravity", "--aplicar")
    c = contrato(pasta)
    todos = [a for eq in c["areas"] for a in c["areas"][eq]]
    confere("aplicado: versão sobe, codex fica sem área", c["versao"] == v0 + 1 and c["areas"]["codex"] == [] and
            c["historico"][-1]["mudou"].startswith("divisão da parte de codex"), c)
    confere("aplicado: arquivos só numa área", len(todos) == len(set(todos)) and "backend/c.py" in todos, c["areas"])
    tarefas = list((pasta / ".bspa" / "tarefas").glob(f"divisao-v{v0 + 1}-*.md"))
    confere("tarefas prontas com o item pela metade avisado", tarefas and
            any("ESTAVA PELA METADE" in t.read_text(encoding="utf-8") for t in tarefas), out)
    rc, out = rodar("contrato", "conferir", "--pasta", pasta)
    confere("contrato conferir: sem sobreposição depois da divisão", "sobreposição" not in out, out)
    # Cota volta em 20 min: recomenda esperar e não muda nada.
    p2 = projeto("AE")
    equipe(p2, "antigravity", "1. x", "t-curta", cenario=[{"erro": "You've reached your Gemini quota limit. Resets in 20m."}, {"sai": 1}])
    v = contrato(p2)["versao"]
    rc, out = rodar("dividir", "--pasta", p2, "--de", "antigravity")
    confere("volta em < 30 min: recomenda esperar", "recomendo ESPERAR" in out and contrato(p2)["versao"] == v, out)
    # Autônomo: aplica e avisa sem --aplicar.
    equipe(p2, "opencode", "1. y", "t-longa", cenario=[{"erro": "Rate limit exceeded. try again in 2 hours"}, {"sai": 1}])
    rc, out = rodar("dividir", "--pasta", p2, "--de", "opencode", "--para", "codex")
    confere("autônomo: aplica em silêncio (item sem arquivo: divide pela área)", "Autônomo: aplicado" in out and
            contrato(p2)["versao"] == v + 1 and "testes/" in contrato(p2)["areas"]["codex"] and "itens 1 -> testes/" in out, out)
    return pasta


def teste_interino(pasta):
    print("\n[4] Líder: lider.md e líder interino")
    rc, out = rodar("lider", "atualizar", "--pasta", pasta, "--nota", "codex sem cota, parte dividida", "--proximo", "juntar as partes")
    lider = (pasta / ".bspa" / "lider.md").read_text(encoding="utf-8")
    confere("lider.md: decisão, próximo passo e quem está com o quê", "codex sem cota, parte dividida" in lider and
            "juntar as partes" in lider and "- codex:" in lider and "Atualizado em: 20" in lider, lider)
    eco = pasta.parent / (pasta.name + "-eco-interino.txt")
    cen = [{"escreve": "README.md", "texto": "# projeto integrado\n"},
           {"escreve": ".bspa/interino.md", "texto": "teste de integração: ok\n"},
           {"escreve": "contratos/tipos.md", "texto": "INVADIDO\n"},
           {"item": 1, "estado": "feito"}, {"item": 2, "estado": "feito"}, {"item": 3, "estado": "feito"},
           {"fala": "pronto"}]
    rc, out = rodar("lider", "interino", "--pasta", pasta, "--aqui", "--fechar", "--sem-codigo", "--simulador", SIM,
                    cenario=cen, eco=eco, pasta=pasta)
    texto = eco.read_text(encoding="utf-8") if eco.exists() else ""
    confere("interino: tarefa restrita (não muda plano, não divide, sem revisão final)", "LÍDER INTERINO" in texto and
            "PROIBIDO: mudar o plano; dividir área nova" in texto and "revisão final" in texto and "juntar as partes" in texto, texto[:600])
    confere("interino: junta as partes na área do líder", (pasta / "README.md").read_text(encoding="utf-8") == "# projeto integrado\n"
            and (pasta / ".bspa" / "interino.md").exists(), out)
    confere("interino: pasta de contratos continua barrada", (pasta / "contratos" / "tipos.md").read_text(encoding="utf-8") == "# tipos\n", out)
    e = ultimo(pasta, "interino", "reservou")
    confere("interino no registro (papel interino, feita)", e.get("papel") == "interino" and
            ultimo(pasta, "interino", "feita").get("evento") == "feita", e)
    c = contrato(pasta)
    c["lider_interino"] = "nenhum"
    gravar_contrato(pasta, c)
    rc, out = rodar("lider", "interino", "--pasta", pasta)
    confere("lider_interino nenhum: ninguém assume", rc == 0 and "ninguém assume" in out, out)


def teste_cota_lider():
    print("\n[5] Cota do líder: aviso 85%, pausa 90%, retomar e escritório")
    pasta = projeto()
    rc, out = rodar("lider", "cota", "50", "--pasta", pasta)
    confere("50%: só informa", "Cota do líder: 50%" in out and not (pasta / ".bspa" / "pausa.json").exists(), out)
    rc, out = rodar("lider", "cota", "85", "--volta", "23:50", "--pasta", pasta)
    confere("85%: registrado com a hora da volta, sem aviso à pessoa (5.7.6)", "Cota do líder: 85%, volta" in out and "23:50" in out
            and "AVISO" not in out and
            any(e["evento"] == "lider_aviso" for e in eventos(pasta)), out)
    cen = [{"item": 1, "estado": "metade", "arquivos": ["backend/x.py"]}, {"pulsa": 6}, {"item": 1, "estado": "feito"},
           {"item": 2, "estado": "metade"}, {"pulsa": 60}]
    t0 = time.time()
    bg = equipe(pasta, "codex", "1. x\n2. y\n3. z", "t-pausa", cenario=cen, esperar=False)
    esperar_ate(lambda: ultimo(pasta, "t-pausa", "reservou"), 15)
    time.sleep(1)
    rc, out = rodar("lider", "cota", "90", "--volta", "23:50", "--pasta", pasta)
    print("--- lider cota 90 ---\n" + out.rstrip())
    pausa = json.loads((pasta / ".bspa" / "pausa.json").read_text(encoding="utf-8")) if (pasta / ".bspa" / "pausa.json").exists() else {}
    confere("90%: salva lider.md e foto de todas as equipes", (pasta / ".bspa" / "lider.md").exists() and
            list((pasta / ".bspa" / "fotos").glob("geral-*.json")), out)
    confere("90%: pausa com hora da volta e janela", pausa.get("janela") == "5h" and "T23:50" in str(pausa.get("volta")), pausa)
    confere("90%: registro 'pausado (cota do líder 90%)'", any(e["evento"] == "pausado" and
            e["detalhe"] == "pausado (cota do líder 90%)" and e.get("janela") == "5h" for e in eventos(pasta)))
    try:
        bg.communicate(timeout=40)
    except subprocess.TimeoutExpired:
        matar(bg)
    e = ultimo(pasta, "t-pausa", "liberada")
    itens = json.loads((pasta / ".bspa" / "itens-codex.json").read_text(encoding="utf-8"))["itens"]
    confere("equipe em andamento termina só o item atual e para", e.get("motivo") == "pausa" and itens[0]["estado"] == "feito"
            and time.time() - t0 < 35, (e, itens))
    rc, out = equipe(pasta, "opencode", "1. nova", "t-nova", cenario=[{"fala": "x"}])
    confere("pausado: nenhuma tarefa nova", rc == 1 and "Projeto pausado" in out, out)
    rc, out = rodar("retomar", "--pasta", pasta)
    confere("retomar mostra a pausa", "PROJETO PAUSADO" in out and "pausa do líder" in out and "aguardar-cota" in out, out)
    rc, out = rodar("retomar", "--pasta", pasta, "--checar")
    confere("retomar --checar mostra a pausa", "PROJETO PAUSADO" in out, out)
    rc, out = rodar("lider", "cota", "40", "--pasta", pasta)
    confere("cota voltou (40%): pausa encerrada", "pausa encerrada" in out and not (pasta / ".bspa" / "pausa.json").exists()
            and eventos(pasta)[-1]["evento"] == "retomado", out)
    dia = (agora() + datetime.timedelta(days=3)).strftime("%Y-%m-%d")
    rc, out = rodar("lider", "cota", "95", "--janela", "semana", "--volta", f"{dia} 10:00", "--pasta", pasta)
    confere("limite da semana: aviso com a data e sugestão", "limite da SEMANA" in out and
            datetime.date.fromisoformat(dia).strftime("%d/%m/%Y") in out and "outras IAs" in out, out)
    rc, out = rodar("retomar", "--pasta", pasta, "--continuar")
    confere("retomar --continuar encerra a pausa", not (pasta / ".bspa" / "pausa.json").exists() and "Pausa encerrada" in out, out)
    # Escritório falso: /api/snapshot com a janela de 5 h do Claude em 87%.
    volta_ms = (time.time() + 3600) * 1000
    _Escritorio.snapshot = {"accounts": [{"id": Path((os.environ.get("CLAUDE_CONFIG_DIR") or str(Path.home() / ".claude")).rstrip("/\\")).name, "name": "Conta C", "sessions": 1, "usageStatus": "ok",
                                          "usage": {"source": "statusline", "fetchedAt": int(time.time() * 1000),
                                                    "fiveHour": {"utilization": 87, "resetsAt": volta_ms},
                                                    "sevenDay": {"utilization": 20, "resetsAt": volta_ms + 86400000}}},
                                         {"id": ".codex", "provider": "codex", "usage": {"fiveHour": {"utilization": 99}}}]}
    srv = http.server.HTTPServer(("127.0.0.1", 0), _Escritorio)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        rc, out = rodar("lider", "cota", "--porta", srv.server_address[1], "--pasta", pasta)
        hora = datetime.datetime.fromtimestamp(volta_ms / 1000).strftime("%H:%M")
        confere("escritório: lê 87% do Claude (não do Codex) e a volta", "Cota do líder: 87%" in out and hora in out, out)
    finally:
        srv.shutdown()
    rc, out = rodar("lider", "cota", "--porta", "9", "--pasta", pasta)
    confere("escritório desligado: pede o valor à mão", rc == 1 and "lider cota 87 --volta" in out, out)


def teste_aguardar():
    print("\n[6] Vigia de volta (aguardar-cota) com comando falso")
    pasta = projeto("AE")
    falso = pasta.parent / (pasta.name + "-claude-falso.py")
    saida = pasta.parent / (pasta.name + "-claude-falso.txt")
    falso.write_text("import sys, pathlib\npathlib.Path(r'%s').write_text(' '.join(sys.argv[1:]), encoding='utf-8')\n" % saida,
                     encoding="utf-8")
    passado = (agora() - datetime.timedelta(minutes=1)).isoformat(timespec="seconds")
    rodar("lider", "cota", "92", "--volta", passado, "--pasta", pasta)
    rc, out = rodar("aguardar-cota", "--pasta", pasta, "--claude-falso", falso, "--intervalo", "0.2", "--sem-notificacao")
    pedido = saida.read_text(encoding="utf-8") if saida.exists() else ""
    confere("autônomo: abre o Claude (falso) numa conversa nova com a ordem certa", rc == 0 and "conversa NOVA" in pedido and
            ".bspa/lider.md" in pedido and "retomar --pasta ." in pedido, out + pedido)
    confere("autônomo: pausa encerrada e registro", not (pasta / ".bspa" / "pausa.json").exists() and
            any(e["evento"] == "lider_reaberto" for e in eventos(pasta)), out)
    c = contrato(pasta)
    c["categoria"] = "G"
    gravar_contrato(pasta, c)
    perto = (agora() + datetime.timedelta(seconds=3)).isoformat(timespec="seconds")
    rodar("lider", "cota", "91", "--volta", perto, "--pasta", pasta)
    t0 = time.time()
    rc, out = rodar("aguardar-cota", "--pasta", pasta, "--intervalo", "0.2", "--sem-notificacao", "--porta", "9")
    confere("guiado: espera a volta e só pergunta", "Posso continuar?" in out and (pasta / ".bspa" / "pausa.json").exists()
            and time.time() - t0 >= 1.5, out)
    rodar("retomar", "--pasta", pasta, "--continuar")
    # Vigia de uma EQUIPE: cota do codex voltou -> relança a tarefa guardada (autônomo).
    c["categoria"] = "AE"
    gravar_contrato(pasta, c)
    equipe(pasta, "codex", "1. parte do codex", "t-volta", cenario=[{"erro": "You've hit your usage limit. try again in 1 seconds"}, {"sai": 1}])
    time.sleep(1.5)
    rc, out = rodar("aguardar-cota", "--pasta", pasta, "--equipe", "codex", "--intervalo", "0.2", "--simulador", SIM,
                    cenario=[{"item": 1, "estado": "feito"}, {"fala": "terminei"}])
    confere("equipe: cota voltou, tarefa relançada e feita", "relancei a tarefa t-volta" in out and
            ultimo(pasta, "t-volta").get("evento") == "feita", out)


def exemplos(tmp, claude_pct, codex_pct, gemini_resto, outro_resto=0.95, codex_passado=False):
    """Copia os exemplos de fontes/exemplos com os números do teste (nada de IA real)."""
    tmp.mkdir(parents=True, exist_ok=True)
    s = json.loads((EXEMPLOS / "claude-statusline.json").read_text(encoding="utf-8"))
    s["five_hour"].update(utilization=claude_pct, resets_at=time.time() + 3600)
    s["seven_day"].update(resets_at=time.time() + 5 * 86400)
    s["fetchedAt"] = int(time.time() * 1000)   # 5.7.1: leitura de agora
    (tmp / "statusline.json").write_text(json.dumps(s), encoding="utf-8")
    linhas = (EXEMPLOS / "codex-rollout.jsonl").read_text(encoding="utf-8").splitlines()
    ev = json.loads(linhas[1])
    rl = ev["payload"]["rate_limits"]
    rl["primary"].update(used_percent=codex_pct, resets_at=time.time() + (-60 if codex_passado else 7200))
    rl["secondary"].update(resets_at=time.time() + 5 * 86400)
    # 5.7.1: a leitura do exemplo é de agora (leitura velha vira "cautela", e isso tem teste próprio)
    ev["timestamp"] = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")
    sess = tmp / "codex" / "sessions" / "2026" / "12" / "18"
    sess.mkdir(parents=True, exist_ok=True)
    (sess / "rollout-exemplo.jsonl").write_text(linhas[0] + "\n" + json.dumps(ev) + "\n", encoding="utf-8")
    a = json.loads((EXEMPLOS / "agy-usage.json").read_text(encoding="utf-8"))
    futuro = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=2)).strftime("%Y-%m-%dT%H:%M:%SZ")
    for g in a["command"]["data"]["groups"]:
        for b in g["buckets"]:
            b["reset_time"] = futuro
            b["remaining_fraction"] = (gemini_resto if g["name"].startswith("Gemini") else outro_resto) if b["window"] == "5h" else 0.9
    (tmp / "agy.json").write_text(json.dumps(a), encoding="utf-8")
    return {"BSPA_STATUSLINE": str(tmp / "statusline.json"), "BSPA_CODEX_HOME": str(tmp / "codex"),
            "BSPA_AGY_USAGE": str(tmp / "agy.json")}


def teste_cotas():
    print("\n[7] Medidor de cotas (80% atenção, 90% quase no máximo) e alertas")
    pasta = projeto()
    env = exemplos(pasta.parent / (pasta.name + "-ex"), claude_pct=82, codex_pct=91, gemini_resto=0.15)
    rc, out = rodar("cotas", "--pasta", pasta, "--sem-real", extra=env)
    print("--- cotas ---\n" + out.rstrip())
    confere("claude 82% atenção (statusline)", "claude" in out and "82.0%" in out and "atenção" in out, out)
    confere("codex 91%: fica fora da divisão (rate_limits do rollout; 5.7.3)", "91.0%" in out and "FORA DA DIVISÃO" in out, out)
    confere("antigravity 85% (agy usage, grupo Gemini)", "85.0%" in out and "Gemini Models" in out, out)
    confere("opencode: porcentagem só estimada (5.7.1), dita como estimada", "opencode" in out and "(estimado, limite grátis" in out, out)
    alertas = (pasta / ".bspa" / "alertas.jsonl").read_text(encoding="utf-8").splitlines()
    confere("3 alertas em .bspa/alertas.jsonl e no registro", len(alertas) == 3 and
            sum(e["evento"] == "alerta_cota" for e in eventos(pasta)) == 3, alertas)
    rodar("cotas", "--pasta", pasta, "--sem-real", extra=env)
    confere("não repete o mesmo alerta", len((pasta / ".bspa" / "alertas.jsonl").read_text(encoding="utf-8").splitlines()) == 3)
    rc, out = rodar("cotas", "--pasta", pasta, "--sem-real", "--json", extra=env)
    dados = json.loads(out)
    confere("cotas --json", {m["ia"]: m["pct"] for m in dados["cotas"]}.get("codex") == 91.0, out[:300])
    rc, out = rodar("retomar", "--pasta", pasta, "--checar", extra=env)
    confere("retomar --checar mostra os alertas", "alertas de cota" in out and "codex 91% (fora da divisão, 0% do trabalho)" in out, out)
    rc, out = rodar("cotas", "--pasta", pasta, "--sem-real", "--en", extra=env)
    confere("cotas --en", "OUT OF THE SPLIT" in out and "window" in out, out)
    env_velho = exemplos(pasta.parent / (pasta.name + "-ex2"), 10, 95, 0.9, codex_passado=True)
    rc, out = rodar("cotas", "--pasta", pasta, "--sem-real", "--ias", "codex", extra=env_velho)
    confere("janela que já reiniciou não conta (vale a da semana)", "12.0% · janela semana" in out and "95" not in out.split("Alertas")[0], out)
    # equipe confere a cota antes de lançar: codex em 91% não lança sem --ignorar-cota.
    rc, out = equipe(pasta, "codex", "1. x", "t-c91", cenario=[{"fala": "x"}], env=env)
    confere("equipe: codex em 91% não lança", rc == 1 and "não lanço" in out, out)
    rc, out = equipe(pasta, "codex", "1. x", "t-c91", "--ignorar-cota", cenario=[{"fala": "x"}], env=env)
    confere("equipe --ignorar-cota lança", rc == 0, out)
    # rate_limits no próprio stream do Codex: alerta enquanto roda.
    p2 = projeto()
    rc, out = equipe(p2, "codex", "1. x", "t-stream", cenario=[
        {"rate_limits": {"primary": {"used_percent": 83, "window_minutes": 300, "resets_at": time.time() + 3000}}},
        {"fala": "ok"}])
    al = [json.loads(l) for l in (p2 / ".bspa" / "alertas.jsonl").read_text(encoding="utf-8").splitlines()] \
        if (p2 / ".bspa" / "alertas.jsonl").exists() else []
    confere("equipe: rate_limits do stream viram alerta de atenção", al and al[-1]["ia"] == "codex" and
            al[-1]["nivel"] == "atencao" and al[-1]["fonte"] == "stream do equipe", (al, out))
    # agy em 85% enquanto roda (leitura periódica sem gastar cota).
    env_agy = exemplos(p2.parent / (p2.name + "-ex"), 10, 10, 0.08)
    rc, out = equipe(p2, "antigravity", "1. y", "t-agy", "--cota-seg", "1", "--ignorar-cota",
                     cenario=[{"pulsa": 3}, {"fala": "ok"}], env=env_agy)
    al = [json.loads(l) for l in (p2 / ".bspa" / "alertas.jsonl").read_text(encoding="utf-8").splitlines()]
    confere("antigravity 92%: alerta quase no máximo", any(a["ia"] == "antigravity" and a["nivel"] == "maximo" for a in al), al)


def teste_substituir():
    print("\n[8] Substituição nos 90% (modelo, outra IA, dividir, pausar)")
    pasta = projeto("G")
    env = exemplos(pasta.parent / (pasta.name + "-ex"), claude_pct=42, codex_pct=91, gemini_resto=0.85)
    from testar_risco import banco_opencode     # 5.7.5: OpenCode com poucos pedidos livres (10%): o Antigravity tem mais
    env["BSPA_OPENCODE_DB"] = banco_opencode(pasta.parent / (pasta.name + "-oc.db"), 200)
    v = contrato(pasta)["versao"]
    rc, out = rodar("substituir", "--pasta", pasta, "--equipe", "codex", "--sem-real", extra=env)
    print("--- substituir codex (guiado) ---\n" + out.rstrip())
    confere("codex: trocar de modelo não ajuda (vai direto ao passo 2)", "1) Trocar de modelo" in out and
            "janela de 5 h é única" in out and "2) O Opus indica: a parte de codex vai para antigravity" in out, out)
    # 5.7.4 (P2): a parte vai para as OUTRAS IAs pela cota livre efetiva (o limite que acaba primeiro), nunca o Claude antes
    confere("codex: passa para a IA com mais cota livre efetiva (antigravity, não o Claude)",
            "antigravity 64% livre" in out and "--para antigravity " in out
            and contrato(pasta)["versao"] == v, out)
    rc, out = rodar("substituir", "--pasta", pasta, "--equipe", "codex", "--sem-real", "--aplicar", extra=env)
    c = contrato(pasta)
    confere("aplicado: antigravity recebe a área do codex, versão sobe", c["versao"] == v + 1 and c["areas"]["codex"] == []
            and "backend/" in c["areas"]["antigravity"], (c["areas"], out))
    # OpenCode: cada modelo tem cota própria -> troca de modelo.
    c["modelos_permitidos"]["opencode"] = ["opencode/deepseek-v4.1-flash-free", "opencode/qwen-coder-free"]
    c["modelos_permitidos"]["antigravity"] = ["gemini-3.5-pro", "claude-sonnet-5"]
    gravar_contrato(pasta, c)
    equipe(pasta, "opencode", "1. t", "t-oc", cenario=[{"erro": AVISOS["opencode"]}, {"sai": 1}])
    rc, out = rodar("substituir", "--pasta", pasta, "--equipe", "opencode", "--sem-real", "--aplicar", extra=env)
    confere("opencode: troca de modelo (cota por modelo)", "1) Trocar de modelo" in out and "POSSÍVEL" in out and
            contrato(pasta)["modelo_ativo"].get("opencode") == "opencode/qwen-coder-free", out)
    eco = pasta.parent / (pasta.name + "-eco-oc.txt")
    # Antigravity: cota por grupo -> modelo do outro grupo (Gemini 92%, Claude and GPT 5%).
    env2 = exemplos(pasta.parent / (pasta.name + "-ex2"), claude_pct=42, codex_pct=91, gemini_resto=0.08, outro_resto=0.95)
    rc, out = rodar("substituir", "--pasta", pasta, "--equipe", "antigravity", "--sem-real", "--modo", "AE", extra=env2)
    confere("antigravity: troca de grupo (Gemini -> Claude and GPT), autônomo aplica", "por grupo" in out and
            contrato(pasta)["modelo_ativo"].get("antigravity") == "claude-sonnet-5", out)
    # Sem outra IA do mesmo nível com cota: dividir entre as que ficaram.
    p2 = projeto("G")
    env3 = exemplos(p2.parent / (p2.name + "-ex"), claude_pct=85, codex_pct=91, gemini_resto=0.15)
    env3["BSPA_OPENCODE_DB"] = banco_opencode(p2.parent / (p2.name + "-oc.db"), 215)    # 5.7.5: OpenCode sem folga (4%)
    rc, out = rodar("substituir", "--pasta", p2, "--equipe", "codex", "--sem-real", extra=env3)
    confere("nenhuma outra IA com folga: passo 3, o Claude (abaixo do máximo) faz por último", "2) Outras IAs da metodologia com cota: nenhuma" in out and
            "3) O Claude faz com a própria equipe" in out and "--para claude " in out and "Proposta" in out, out)
    # Ninguém com cota: pausar até a volta.
    c2 = contrato(p2)
    del c2["areas"]["opencode"]
    gravar_contrato(p2, c2)
    env4 = exemplos(p2.parent / (p2.name + "-ex2"), claude_pct=95, codex_pct=91, gemini_resto=0.05)
    rc, out = rodar("substituir", "--pasta", p2, "--equipe", "codex", "--sem-real", "--aplicar", extra=env4)
    confere("ninguém com cota: passo 4, pausar com vigia", "4) Pausar codex" in out and "aguardar-cota" in out and
            any(e["evento"] == "equipe_pausada" and e.get("volta") for e in eventos(p2)), out)
    # Chave paga fora do fluxo normal: orcamento_api > 0 é apontado no conferir.
    c2["orcamento_api"] = 5
    gravar_contrato(p2, c2)
    rc, out = rodar("contrato", "conferir", "--pasta", p2)
    confere("orcamento_api > 0 é apontado (padrão 0, desligado)", "orcamento_api > 0" in out, out)


def main():
    print("Teste local da recuperação e cota (simulador, sem IA, sem cota)")
    try:
        teste_queda_reinicio()
        teste_cota_internet()
        p = teste_dividir()
        teste_interino(p)
        teste_cota_lider()
        teste_aguardar()
        teste_cotas()
        teste_substituir()
    finally:
        for p in pastas:
            shutil.rmtree(p, ignore_errors=True)
            for extra in p.parent.glob(p.name + "-*"):
                shutil.rmtree(extra, ignore_errors=True) if extra.is_dir() else extra.unlink(missing_ok=True)
    print()
    print("RESULTADO: " + ("tudo passou" if not falhas else f"{len(falhas)} falha(s): " + "; ".join(falhas)))
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(main())
