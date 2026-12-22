#!/usr/bin/env python3
"""Teste local da 5.7.1 (correções da auditoria de 22/12): testes de COMPORTAMENTO, não de texto no código.
Nenhuma IA real, nenhuma cota gasta, nenhuma janela e nenhuma notificação: as cotas vêm de arquivos de exemplo, o
Codex "ao vivo" é um programa falso, o escritório é um servidor local de mentira e as equipes rodam no simulador.
Uso: python fontes/testar_571.py"""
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

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
sys.path.insert(0, str(AQUI))
sys.path.insert(0, str(RAIZ / "kit"))
os.environ["BSPA_SEM_NOTIFICACAO"] = "1"
os.environ["BSPA_SEM_FABLE_AUTO"] = "1"  # 5.7.7: o checar automático do Fable só onde o teste pede (com Claude falso)
os.environ["BSPA_SEM_NAVEGADOR"] = "1"
os.environ["BSPA_SEM_VOLTA_AUTO"] = "1"
os.environ["BSPA_SEM_CODEX_VIVO"] = "1"      # nenhuma leitura real do Codex nos subprocessos
CASA = Path(tempfile.mkdtemp(prefix="bspa-casa571-"))
os.environ["BSPA_CASA"] = str(CASA)           # nada do usuário de verdade (maquina.json, medidor, settings)
from testar_sugestoes import confere, eventos, falhas  # noqa: E402
from testar_risco import rodar, cotas_env, banco_opencode, pastas  # noqa: E402
from testar_recuperacao import equipe as equipe_sim  # noqa: E402
import bspa  # noqa: E402


def projeto(metodo="12", cat="AE"):
    pasta = Path(tempfile.mkdtemp(prefix="bspa-571-"))
    pastas.append(pasta)
    for d in ("backend", "frontend", "testes", "contratos"):
        (pasta / d).mkdir()
    rodar("contrato", "criar", "--pasta", pasta, "--metodo", metodo, "--categoria", cat)
    return pasta


def contrato(pasta):
    return json.loads((pasta / ".bspa" / "contrato.json").read_text(encoding="utf-8"))


def gravar(pasta, c):
    (pasta / ".bspa" / "contrato.json").write_text(json.dumps(c, ensure_ascii=False, indent=2), encoding="utf-8")


def t1_claude_desconhecida():
    print("\n--- 1 (item 2): cota do Claude sem leitura = DESCONHECIDA, nunca 0% livre de risco ---")
    pasta = projeto()
    env = cotas_env(pasta, claude=10)
    env["BSPA_STATUSLINE"] = str(pasta / "nao-existe.json")
    rc, out = rodar("cotas", "--pasta", pasta, "--ias", "claude", "--sem-rebalancear", env=env)
    # 5.7.2 (regra do dono): o Claude é o pilar; sem leitura ele é 'considerado disponível', sem número inventado.
    confere("cotas: Claude sem leitura (considerado disponível), sem número inventado",
            "sem leitura (considerado disponível)" in out and "0.0%" not in out, out)
    rc, out = rodar("lider", "cota", "--pasta", pasta, env=dict(env, HABBLAUD_PORT="9"))
    confere("pausa do líder sem leitura: não pausa às cegas", rc == 1 and "considerado disponível" in out
            and not (pasta / ".bspa" / "pausa.json").exists(), out)
    m = bspa._medida("claude", [], "desconhecida")
    r = bspa._risco_ia(m, (2, 4)) if bspa._risco_ia.__code__.co_argcount >= 2 else None
    confere("Claude sem leitura: risco baixo (pilar, considerado disponível)", r is None or r[0] == "baixo", str(r))
    r = bspa._risco_ia(bspa._medida("codex", [], "desconhecida"), (2, 4))
    confere("outra IA sem leitura: risco médio (cautela)", r[0] == "medio", str(r))
    lugar = pasta.parent / (pasta.name + "-sl.json")
    lugar.write_text(json.dumps({"hora": bspa._hora(), "rate_limits": {"five_hour": {"used_percentage": 0}}}), encoding="utf-8")
    m = bspa._medida("claude", bspa._janelas_claude(json.loads(lugar.read_text(encoding="utf-8"))), "x", bspa._hora())
    confere("janela sem hora de renovar não vale (0% sem data não vira cota livre)", m["pct"] is None, str(m))


class _Escritorio(http.server.BaseHTTPRequestHandler):
    snapshot = {}

    def do_GET(self):
        corpo = json.dumps(self.snapshot).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(corpo)))
        self.end_headers()
        self.wfile.write(corpo)

    def log_message(self, *a):
        pass


def t2_escritorio_velho():
    print("\n--- 2 (item 2 + leitura velha): o escritório com 0% sem data, ou lido há 59 h, não entra como atual ---")
    srv = http.server.HTTPServer(("127.0.0.1", 0), _Escritorio)
    porta = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        velho = int((time.time() - 59 * 3600) * 1000)
        _Escritorio.snapshot = {"accounts": [{"provider": "claude", "id": bspa._conta_claude(), "usage": {"fiveHour": {"utilization": 0},
                                                                                        "fetchedAt": velho}}]}
        confere("escritório com 0% sem hora de renovar: descartado", bspa._cota_do_escritorio(porta) is None)
        volta = int((time.time() + 3600) * 1000)
        _Escritorio.snapshot = {"accounts": [{"provider": "claude", "id": bspa._conta_claude(), "usage": {
            "fiveHour": {"utilization": 30, "resetsAt": volta}, "fetchedAt": velho}}]}
        lido = bspa._cota_do_escritorio(porta)
        m = bspa._medida("claude", [{"pct": lido[0], "janela": lido[2], "volta": lido[1]}], "escritório", lido[4]) if lido else {}
        confere("escritório lido há 59 h: marcado como VELHO, com a idade", m.get("velha") is True and m.get("idade_min", 0) > 3000, str(m))
        confere("a pausa do líder não usa leitura velha", bspa._leitura_lider(porta, bspa._conta_claude()) is None)
        _Escritorio.snapshot["accounts"][0]["usage"]["fetchedAt"] = int(time.time() * 1000)
        confere("escritório lido agora: vale para a pausa do líder", (bspa._leitura_lider(porta, bspa._conta_claude()) or [None])[0] == 30)
    finally:
        srv.shutdown()


def t3_codex_velho_e_ao_vivo():
    print("\n--- 3 (Codex): rollout velho aparece como VELHO; a leitura ao vivo (app-server) vem primeiro ---")
    pasta = projeto("08")
    env = cotas_env(pasta, codex=90)
    rol = next(Path(env["BSPA_CODEX_HOME"]).rglob("rollout-*.jsonl"))
    linhas = rol.read_text(encoding="utf-8").splitlines()
    ev = json.loads(linhas[1])
    ev["timestamp"] = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=40)).strftime("%Y-%m-%dT%H:%M:%S.000Z")
    rol.write_text(linhas[0] + "\n" + json.dumps(ev) + "\n", encoding="utf-8")
    rc, out = rodar("cotas", "--pasta", pasta, "--ias", "codex", "--sem-rebalancear", env=env)
    confere("cotas mostra a hora da leitura e marca VELHA (há 40 h)", "VELHA" in out and "há 40 h" in out, out)
    rc, out = rodar("risco", "--pasta", pasta, "--metodo", "08", "--peso", "medio", "--sem-real", env=env)
    confere("risco com leitura velha: cautela, com a idade", "leitura velha" in out and "trate com cautela" in out, out[-600:])
    # Codex falso: responde ao initialize e ao account/rateLimits/read como o app-server de verdade.
    falso = pasta.parent / (pasta.name + "-codex.py")
    falso.write_text(
        "import json, sys\n"
        "for l in sys.stdin:\n"
        "    m = json.loads(l)\n"
        "    if m.get('id') == 1: print(json.dumps({'id': 1, 'result': {}}), flush=True)\n"
        "    if m.get('id') == 2:\n"
        "        print(json.dumps({'id': 2, 'result': {'rateLimits': {'primary': {'usedPercent': 100, 'windowDurationMins': 10080,"
        " 'resetsAt': %d}, 'secondary': {'usedPercent': 0, 'windowDurationMins': 300, 'resetsAt': %d}}}}), flush=True)\n"
        % (int(time.time()) + 4 * 86400, int(time.time()) + 3600), encoding="utf-8")
    popen = subprocess.Popen
    antes = (bspa._exe_codex, os.environ.pop("BSPA_SEM_CODEX_VIVO", None), os.environ.pop("BSPA_CODEX_HOME", None))
    bspa._exe_codex = lambda: "codex-falso"
    bspa.subprocess.Popen = lambda cmd, **kw: popen([sys.executable, str(falso)], **kw)
    try:
        m = bspa._cota_codex(None, real=True)
    finally:
        bspa.subprocess.Popen = popen
        bspa._exe_codex = antes[0]
        os.environ["BSPA_SEM_CODEX_VIVO"] = "1"
    confere("Codex ao vivo: 100% na semana (a janela cheia vale), fonte 'ao vivo', lida agora",
            m["pct"] == 100.0 and m["janela"] == "semana" and "ao vivo" in m["fonte"] and not m["velha"], str(m))
    confere("semana e 5 h lidas separadas", sorted((j["janela"], j["pct"]) for j in m["janelas"]) == [("5h", 0.0), ("semana", 100.0)], str(m["janelas"]))


def t4_equipe_incompleta():
    print("\n--- 4 (item 3): equipe que sai com código 0 e deixa item sem começar NÃO vira feita ---")
    pasta = projeto()
    (pasta / "frontend" / "a.js").write_text("//\n", encoding="utf-8")
    tarefa = "Faça:\n1. tela de login\n2. tela de cadastro"
    cen = [{"item": 1, "estado": "feito", "arquivos": ["frontend/a.js"]}, {"fala": "terminei"}]
    rc, out = equipe_sim(pasta, "antigravity", tarefa, "t1", cenario=cen)
    ev = [e for e in eventos(pasta) if e.get("tarefa_id") == "t1" and e["evento"] in ("feita", "liberada")]
    confere("fica liberada como INCOMPLETA (não feita)", ev and ev[-1]["evento"] == "liberada" and ev[-1].get("motivo") == "incompleta", str(ev))
    rc, out = rodar("retomar", "--pasta", pasta)
    confere("o retomar manda relançar só o que falta ou dividir", "relançar a mesma tarefa só com o que falta" in out
            and "dividir" in out and "antigravity-t1.md" in out, out[-800:])
    cen = [{"item": 1, "estado": "feito", "arquivos": ["frontend/a.js"]}, {"item": 2, "estado": "feito", "arquivos": ["frontend/a.js"]},
           {"fala": "terminei"}]
    rc, out = equipe_sim(pasta, "antigravity", tarefa, "t2", cenario=cen)
    ev = [e for e in eventos(pasta) if e.get("tarefa_id") == "t2" and e["evento"] in ("feita", "liberada")]
    confere("com todos os itens feitos: feita", ev and ev[-1]["evento"] == "feita", str(ev))


def t5_contrato_da_metodologia():
    print("\n--- 5 (itens 4 e 5): o contrato nasce só com as IAs da metodologia; interino sai delas ---")
    p12 = projeto("12")
    c = contrato(p12)
    confere("12: áreas só de Claude, Antigravity e OpenCode (nunca o Codex)", sorted(c["areas"]) == ["antigravity", "claude", "opencode"], str(c["areas"]))
    confere("12: líder interino padrão = Antigravity", c["lider_interino"] == "antigravity", c["lider_interino"])
    p08 = projeto("08")
    confere("08: líder interino padrão = Codex", contrato(p08)["lider_interino"] == "codex")
    c["lider_interino"] = "opencode"
    gravar(p12, c)
    rc, out = rodar("contrato", "conferir", "--pasta", p12)
    confere("OpenCode aceito como interino", "lider_interino aceita" not in out, out[-400:])
    rc, out = rodar("dividir", "--pasta", p12, "--de", "antigravity", "--para", "codex", "--aplicar")
    confere("dividir nunca manda trabalho para IA fora da metodologia", rc != 0 and "fora da metodologia" in out
            and "codex" not in contrato(p12)["areas"], out[-400:])
    c["areas"]["codex"] = ["backend/"]
    gravar(p12, c)
    confere("as 'outras equipes' do retomar/dividir ignoram IA fora da metodologia",
            "codex" not in bspa._outras_equipes(contrato(p12), "antigravity"))


def t6_substituir_com_motivo():
    print("\n--- 6 (item 6): substituir confere a cota antes de agir e não passa área sem motivo ---")
    pasta = projeto("12")
    env = cotas_env(pasta, claude=10, gemini_resto=0.7)
    antes = contrato(pasta)
    rc, out = rodar("substituir", "--pasta", pasta, "--equipe", "antigravity", "--sem-real", env=env)
    confere("Antigravity com 30% usada: 'sem motivo', nada muda", "Sem motivo para substituir" in out
            and contrato(pasta) == antes, out[-500:])
    (pasta / "frontend" / "a.js").write_text("//\n", encoding="utf-8")
    equipe_sim(pasta, "antigravity", "Faça:\n1. tela", "t9",
               cenario=[{"item": 1, "estado": "feito", "arquivos": ["frontend/a.js"]}, {"fala": "ok"}])
    env = cotas_env(pasta, claude=10, gemini_resto=0.05)
    rc, out = rodar("substituir", "--pasta", pasta, "--equipe", "antigravity", "--sem-real", env=env)
    confere("tarefa FEITA e nada pendente: nada a substituir, mesmo com a cota em 95%", "nada a substituir" in out
            and contrato(pasta)["versao"] == antes["versao"], out[-500:])


def t7_dividir_sem_versao_vazia():
    print("\n--- 7 (item 7): dividir de novo uma área já vazia não cria versão vazia ---")
    pasta = projeto("12")
    rc, out = rodar("dividir", "--pasta", pasta, "--de", "antigravity", "--para", "claude,opencode", "--aplicar", "--forcar")
    v = contrato(pasta)["versao"]
    rc, out = rodar("dividir", "--pasta", pasta, "--de", "antigravity", "--para", "claude,opencode", "--aplicar", "--forcar")
    confere("segunda divisão: 'nada a dividir' e a versão não sobe", "nada a dividir" in out and contrato(pasta)["versao"] == v, out[-400:])


def t8_motivos_e_exclusoes():
    print("\n--- 8 (itens 8 a 11): o motivo diz o número e não contradiz a fatia; área com exclusão ---")
    pasta = projeto("12")
    env = cotas_env(pasta, claude=10, gemini_resto=0.15, pedidos=10)
    rc, out = rodar("risco", "--pasta", pasta, "--metodo", "12", "--peso", "medio", "--sem-real", env=env)
    linha = next((l for l in out.splitlines() if l.startswith("Divisão do trabalho")), "")
    import re
    motivos = re.findall(r"(?:Claude|Antigravity|OpenCode) [^;()]*\(([^)]*)\)", linha.split(" (", 1)[1] if " (" in linha else "")
    confere("todo motivo dito traz o número da IA (x% livre / pedidos)", "Antigravity está com pouca cota (15% livre na janela de 5 h)" in linha
            and motivos and all("livre" in m or "pedidos" in m or "desconhecida" in m for m in motivos), linha)
    confere("ninguém com menos cota aparece como 'tem mais cota'", "tem mais cota" not in linha, linha)
    confere("exclusão: 'backend/' + '!backend/c.py' não inclui c.py", not bspa._na_area("backend/c.py", ["backend/", "!backend/c.py"])
            and bspa._na_area("backend/a.py", ["backend/", "!backend/c.py"]))
    c = contrato(pasta)
    c["areas"]["antigravity"] = ["frontend/", "!frontend/x.js"]
    c["areas"]["opencode"] = ["testes/", "frontend/x.js"]
    gravar(pasta, c)
    rc, out = rodar("contrato", "conferir", "--pasta", pasta)
    confere("conferir: a parte tirada com '!' e recebida pela outra não é sobreposição", "sobreposição" not in out
            and "não existe: !" not in out, out[-500:])
    confere("o texto da área para a IA diz o que ficou de fora", "EXCETO frontend/x.js" in bspa._texto_area(c["areas"]["antigravity"], "contratos/", 2))


def t9_fatias_e_gancho():
    print("\n--- 9 (itens 12 e 13): o risco não regrava a base; a abertura de sessão não rebalanceia ---")
    pasta = projeto("12")
    env = cotas_env(pasta, claude=10, gemini_resto=0.9)
    rodar("risco", "--pasta", pasta, "--metodo", "12", "--peso", "medio", "--sem-real", env=env)
    base = json.loads((pasta / ".bspa" / "fatias.json").read_text(encoding="utf-8"))
    env = cotas_env(pasta, claude=60, gemini_resto=0.3)
    rc, out = rodar("risco", "--pasta", pasta, "--metodo", "12", "--peso", "medio", "--sem-real", env=env)
    depois = json.loads((pasta / ".bspa" / "fatias.json").read_text(encoding="utf-8"))
    confere("segundo risco: fatias.json igual (a base do rebalanceamento fica)", depois == base and "--refazer-divisao" in out, out[-300:])
    rodar("risco", "--pasta", pasta, "--metodo", "12", "--peso", "medio", "--sem-real", "--refazer-divisao", env=env)
    novo = json.loads((pasta / ".bspa" / "fatias.json").read_text(encoding="utf-8"))
    confere("com --refazer-divisao: regrava", novo["ias"]["antigravity"]["inicio"] != base["ias"]["antigravity"]["inicio"], str(novo)[:300])
    # o gancho de abertura chama o cotas sem rebalancear: um 'bspa.py' falso grava os argumentos recebidos
    gancho = RAIZ / "plugin" / "bspa" / "hooks" / "sessao.py"
    falso_kit = pasta.parent / (pasta.name + "-kit")
    (falso_kit / "kit").mkdir(parents=True)
    log = falso_kit / "args.txt"
    (falso_kit / "kit" / "bspa.py").write_text(
        "import sys\nopen(%r, 'a', encoding='utf-8').write(' '.join(sys.argv[1:]) + '\\n')\n" % str(log), encoding="utf-8")
    copia = falso_kit / "hooks" / "sessao.py"
    copia.parent.mkdir()
    shutil.copy2(gancho, copia)
    subprocess.run([sys.executable, str(copia)], input=json.dumps({"cwd": str(pasta)}), capture_output=True, text=True,
                   encoding="utf-8", timeout=60, env=dict(os.environ, CLAUDE_PLUGIN_ROOT=str(falso_kit)),
                   creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    chamadas = log.read_text(encoding="utf-8") if log.exists() else ""
    confere("gancho de abertura: 'cotas ... --sem-rebalancear'", "cotas" in chamadas and "--sem-rebalancear" in chamadas, chamadas)


def t10_login_no_cardapio():
    print("\n--- 10: IA instalada sem login não aparece como disponível no cardápio ---")
    pasta = projeto("12")
    (CASA / ".bspa").mkdir(parents=True, exist_ok=True)
    (CASA / ".bspa" / "maquina.json").write_text(json.dumps({"data": "x", "resultado": "pronto", "estados": {
        "opencode": ["aviso", "OpenCode 2.5.1 · instalado, sem login"]}}), encoding="utf-8")
    env = cotas_env(pasta, claude=10, gemini_resto=0.9)
    rc, out = rodar("risco", "--pasta", pasta, "--todas", "--metodo", "12", "--peso", "medio", "--sem-real", env=env)
    l12 = next((l for l in out.splitlines() if l.strip().startswith("⚪ 12") or " 12 · " in l), "")
    confere("a 12 aparece ⚪ 'falta login no OpenCode'", "⚪" in l12 and "falta login no OpenCode" in l12, out[-900:])
    (CASA / ".bspa" / "maquina.json").unlink()


def t11_opencode_alerta():
    print("\n--- 11: OpenCode com alerta de 80/90% pela estimativa do limite grátis ---")
    pasta = projeto("12")
    env = cotas_env(pasta, claude=10, gemini_resto=0.9, pedidos=230)
    rc, out = rodar("cotas", "--pasta", pasta, "--sem-rebalancear", "--sem-real", env=env)
    al = [json.loads(l) for l in (pasta / ".bspa" / "alertas.jsonl").read_text(encoding="utf-8").splitlines()] \
        if (pasta / ".bspa" / "alertas.jsonl").exists() else []
    confere("230 de ~250 pedidos: QUASE NO MÁXIMO (estimado)", any(a["ia"] == "opencode" and a["nivel"] == "maximo"
                                                                   and "estimado" in a["mensagem"] for a in al), out)
    rc, out = equipe_sim(pasta, "opencode", "Faça:\n1. testes", "t-oc", env={"BSPA_OPENCODE_DB": env["BSPA_OPENCODE_DB"]})
    confere("a equipe OpenCode não é lançada em 90% estimado", rc == 1 and "não lanço" in out, out[-400:])


def t12_medidor():
    print("\n--- 12: medidor de cota do Claude (statusline) ---")
    casa = CASA / "m"
    casa.mkdir()
    env = {"BSPA_CASA": str(casa)}
    rc, out = rodar("preparar", "--ligar-medidor", env=env)
    cfg = json.loads((casa / ".claude" / "settings.json").read_text(encoding="utf-8"))
    confere("liga a statusline com o medidor do BSPA", rc == 0 and "medidor.py" in cfg["statusLine"]["command"], out)
    volta = int(time.time()) + 3600
    p = subprocess.run([sys.executable, str(casa / ".bspa" / "medidor.py")], capture_output=True, text=True, encoding="utf-8",
                       input=json.dumps({"rate_limits": {"five_hour": {"used_percentage": 42, "resets_at": volta}}}),
                       env=dict(os.environ, BSPA_CASA=str(casa)), creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    confere("o medidor grava a cota e responde uma linha curta", "5h 42%" in p.stdout and any((casa / ".bspa").glob("claude-uso-*.json")), p.stdout + p.stderr)
    pasta = projeto("12")
    rc, out = rodar("cotas", "--pasta", pasta, "--ias", "claude", "--sem-rebalancear", env=dict(env, HABBLAUD_PORT="9"))
    confere("cotas lê o medidor: 42%, lida agora", "42.0%" in out and "medidor do BSPA" in out and "lida agora" in out, out)
    outra = CASA / "o"
    (outra / ".claude").mkdir(parents=True)
    (outra / ".claude" / "settings.json").write_text(json.dumps({"statusLine": {"type": "command", "command": "minha.sh"}}), encoding="utf-8")
    rc, out = rodar("preparar", "--ligar-medidor", env={"BSPA_CASA": str(outra)})
    cfg = json.loads((outra / ".claude" / "settings.json").read_text(encoding="utf-8"))
    confere("já existe outra statusline: não troca a da pessoa", rc == 1 and cfg["statusLine"]["command"] == "minha.sh", out)


def t13_textos_publicos():
    print("\n--- 13: textos públicos (comando que existe; nada da metodologia 13) ---")
    skill = (RAIZ / "plugin" / "bspa" / "skills" / "bspa" / "SKILL.md").read_text(encoding="utf-8")
    confere("SKILL cita /bspa:bspa configurar (o comando de verdade)", "/bspa:bspa configurar" in skill
            and '"/bspa configurar"' not in skill)
    for nome in ("README.md", "README.pt-BR.md"):
        txt = (RAIZ / nome).read_text(encoding="utf-8")
        confere(f"{nome}: sem 'Metodologia 13 / Methodology 13'", "Metodologia 13" not in txt and "Methodology 13" not in txt)


def main():
    try:
        for t in (t1_claude_desconhecida, t2_escritorio_velho, t3_codex_velho_e_ao_vivo, t4_equipe_incompleta,
                  t5_contrato_da_metodologia, t6_substituir_com_motivo, t7_dividir_sem_versao_vazia, t8_motivos_e_exclusoes,
                  t9_fatias_e_gancho, t10_login_no_cardapio, t11_opencode_alerta, t12_medidor, t13_textos_publicos):
            t()
    finally:
        for p in pastas:
            shutil.rmtree(p, ignore_errors=True)
            shutil.rmtree(p.parent / (p.name + "-ex"), ignore_errors=True)
            shutil.rmtree(p.parent / (p.name + "-kit"), ignore_errors=True)
        shutil.rmtree(CASA, ignore_errors=True)
    print()
    print("RESULTADO: " + ("tudo passou" if not falhas else f"{len(falhas)} falha(s): " + "; ".join(falhas)))
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(main())
