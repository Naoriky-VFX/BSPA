#!/usr/bin/env python3
"""Teste local da 5.7.2 (correções da segunda auditoria, 23/12): testes de COMPORTAMENTO.
Nenhuma IA real, nenhuma cota gasta, nenhuma janela e nenhuma notificação: as cotas vêm de arquivos de exemplo, o
escritório é um servidor local de mentira, o Codex é um programa falso e as equipes rodam no simulador.
Uso: python fontes/testar_572.py"""
import http.server
import json
import os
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
os.environ["BSPA_SEM_CODEX_VIVO"] = "1"
CASA = Path(tempfile.mkdtemp(prefix="bspa-casa572-"))
os.environ["BSPA_CASA"] = str(CASA)
os.environ["HABBLAUD_PORT"] = "9"
from testar_sugestoes import confere, falhas  # noqa: E402
from testar_risco import rodar, cotas_env, banco_opencode, pastas  # noqa: E402
from testar_recuperacao import exemplos  # noqa: E402
import bspa  # noqa: E402

SIM = AQUI / "simulador_ia.py"


def projeto(metodo="12", cat="AE", areas=None):
    pasta = Path(tempfile.mkdtemp(prefix="bspa-572-"))
    pastas.append(pasta)
    for d in ("backend", "frontend", "testes", "contratos"):
        (pasta / d).mkdir()
    rodar("contrato", "criar", "--pasta", pasta, "--metodo", metodo, "--categoria", cat)
    if areas:
        arq = pasta / ".bspa" / "contrato.json"
        c = json.loads(arq.read_text(encoding="utf-8"))
        c["areas"] = areas
        arq.write_text(json.dumps(c, ensure_ascii=False), encoding="utf-8")
    return pasta


def sem_claude(env, pasta):
    env = dict(env)
    env["BSPA_STATUSLINE"] = str(pasta / "nao-existe.json")
    return env


def t1_claude_pilar():
    print("\n--- 1 (N6): Claude sem leitura = considerado disponível; não piora risco nem metodologia ---")
    pasta = projeto("08")
    env = sem_claude(cotas_env(pasta, claude=10, codex=10, gemini_resto=0.9), pasta)
    rc, out = rodar("cotas", "--pasta", pasta, "--ias", "claude", "--sem-rebalancear", env=env)
    confere("cotas: 'sem leitura (considerado disponível)', sem número inventado",
            "sem leitura (considerado disponível)" in out and "0.0%" not in out and "DESCONHECIDA" not in out, out)
    rc, out = rodar("risco", "--pasta", pasta, "--metodo", "08", "--peso", "leve", "--sem-real", env=env)
    confere("risco 08 leve com Claude sem leitura e o resto livre: 🟢 baixo, sem 🟡", "🟢 Risco de pausa: baixo" in out
            and "🟡" not in out and "considerado disponível" in out, out)
    rc, out = rodar("lider", "cota", "--pasta", pasta, env=env)
    confere("pausa do líder sem leitura: não pausa e diz 'considerado disponível'",
            rc == 1 and "considerado disponível" in out and not (pasta / ".bspa" / "pausa.json").exists(), out)
    env = cotas_env(pasta, claude=92, codex=10, gemini_resto=0.9)
    rc, out = rodar("lider", "cota", "--pasta", pasta, env=env)
    confere("com leitura real de 92% a pausa do líder continua valendo", (pasta / ".bspa" / "pausa.json").exists(), out)
    rc, out = rodar("risco", "--pasta", pasta, "--metodo", "03", "--peso", "leve", "--sem-real", "--en", env=sem_claude(env, pasta))
    confere("em inglês: 'no reading, considered available'", "considered available" in out, out)


def t2_ia_zerada_fora():
    print("\n--- 2 (regra do dono): IA zerada fica FORA da divisão, 0% do trabalho, e sugere a metodologia mais próxima ---")
    pasta = projeto("08")
    env = cotas_env(pasta, claude=20, codex=100, gemini_resto=0.9)
    rc, out = rodar("risco", "--pasta", pasta, "--metodo", "08", "--peso", "medio", "--sem-real", "--todas", env=env)
    confere("--todas: 07/08 ficam ⚪ com o motivo e a ideal não usa o Codex",
            "⚪ 08 · Codex sem cota" in out and "Ideal com as IAs que você tem: 09" in out, out)
    rc, out = rodar("risco", "--pasta", pasta, "--metodo", "08", "--peso", "medio", "--sem-real", env=env)
    confere("Codex 100%: '⛔ Codex fica FORA da divisão (0% do trabalho)'", "⛔ Codex fica FORA da divisão (0% do trabalho)" in out, out)
    confere("o projeto não trava: diz que segue com as outras", "O projeto segue com as outras" in out, out)
    confere("sugere a metodologia mais próxima sem o Codex", "a mais próxima sem ela é a 09" in out, out)
    hora = bspa._hora()
    med = {m["ia"]: m for m in [bspa._medida("claude", [{"pct": 20, "janela": "5h", "volta": "18:00"}], "teste", hora),
           bspa._medida("codex", [{"pct": 100, "janela": "semana", "volta": "27/12 04:51"}], "teste", hora),
           bspa._medida("antigravity", [{"pct": 10, "janela": "semana", "volta": "28/12 10:00"}], "teste", hora),
           bspa._medida("opencode", [], "teste")]}
    av = bspa._avaliar_risco(pasta, "08", "medio", real=False, medidas=med)
    fat = bspa._fatias(av) or {}
    confere("divisão: Codex com 0% do trabalho", round(fat.get("codex", {}).get("fatia", -1)) == 0, json.dumps(fat, ensure_ascii=False)[:600])
    confere("divisão soma 100% entre Claude e as outras", abs(sum(v.get("fatia", 0) for v in fat.values()) - 100) < 1.5,
            json.dumps(fat, ensure_ascii=False)[:600])
    sug = bspa._metodo_sem("08", {"codex"}, "medio")
    confere("metodologia mais próxima sem o Codex não usa o Codex", sug and "codex" not in bspa.GASTO_BASE[sug], str(sug))
    env = cotas_env(pasta, claude=20, codex=86, gemini_resto=0.9)
    rc, out = rodar("risco", "--pasta", pasta, "--metodo", "08", "--peso", "medio", "--sem-real", env=env)
    confere("Codex 86% (baixa, não zerada): continua na divisão", "fica FORA" not in out, out)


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


def t3_duas_contas():
    print("\n--- 3 (N3): duas contas do Claude nunca se misturam ---")
    srv = http.server.HTTPServer(("127.0.0.1", 0), _Escritorio)
    porta = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        agora = int(time.time() * 1000)
        volta5, volta7 = agora + 3600 * 1000, agora + 4 * 86400 * 1000
        _Escritorio.snapshot = {"accounts": [
            {"provider": "claude", "id": "conta-a", "usage": {"fiveHour": {"utilization": 70, "resetsAt": volta5},
                                                             "sevenDay": {"utilization": 40, "resetsAt": volta7}, "fetchedAt": agora}},
            {"provider": "claude", "id": "conta-b", "usage": {"fiveHour": {"utilization": 12, "resetsAt": volta5},
                                                             "sevenDay": {"utilization": 9, "resetsAt": volta7}, "fetchedAt": agora}}]}
        a = bspa._cota_do_escritorio(porta, "conta-a")
        b = bspa._cota_do_escritorio(porta, "conta-b")
        confere("escritório: cada conta lê o seu número (70% x 12%)", a and b and a[0] == 70 and b[0] == 12, f"{a} | {b}")
        confere("escritório: traz a janela de 5 h e a da semana", b and len(b) >= 6 and len(b[5]) == 2, str(b))
        confere("escritório: conta desconhecida não usa valor de outra", bspa._cota_do_escritorio(porta, "conta-x") is None)
    finally:
        srv.shutdown()
    casa = CASA / "duas"
    casa.mkdir()
    rc, out = rodar("preparar", "--ligar-medidor", env={"BSPA_CASA": str(casa)})
    medidor = casa / ".bspa" / "medidor.py"
    volta = int(time.time()) + 3600
    for conta, pct in (("conta-a", 70), ("conta-b", 12)):
        p = subprocess.run([sys.executable, str(medidor)], capture_output=True, text=True, encoding="utf-8",
                           input=json.dumps({"rate_limits": {"five_hour": {"used_percentage": pct, "resets_at": volta},
                                                             "seven_day": {"used_percentage": 5, "resets_at": volta + 86400}}}),
                           env=dict(os.environ, BSPA_CASA=str(casa), CLAUDE_CONFIG_DIR=str(casa / conta)),
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        confere(f"medidor da {conta}: grava no arquivo da conta e diz a conta",
                (casa / ".bspa" / f"claude-uso-{conta}.json").exists() and conta in p.stdout, p.stdout + p.stderr)
    pasta = projeto("12")
    for conta, num in (("conta-a", "70.0%"), ("conta-b", "12.0%")):
        e = {"BSPA_CASA": str(casa), "CLAUDE_CONFIG_DIR": str(casa / conta)}
        e.pop("BSPA_STATUSLINE", None)
        rc, out = rodar("cotas", "--pasta", pasta, "--ias", "claude", "--sem-rebalancear", env=e)
        confere(f"cotas na {conta}: lê só {num} e diz a conta", num in out and conta in out, out)
    rc, out = rodar("cotas", "--pasta", pasta, "--ias", "claude", "--sem-rebalancear",
                    env={"BSPA_CASA": str(casa), "CLAUDE_CONFIG_DIR": str(casa / "conta-c")})
    confere("conta sem medidor: não pega o número das outras (sem leitura, considerado disponível)",
            "70.0%" not in out and "12.0%" not in out and "considerado disponível" in out, out)


def t4_interino_itens():
    print("\n--- 4 (N1): o interino não apaga os itens da equipe da mesma IA ---")
    pasta = projeto("12", areas={"claude": ["contratos/"], "antigravity": ["frontend/"], "opencode": ["backend/"]})
    env = cotas_env(pasta, claude=20, codex=10, gemini_resto=0.7)
    cen = [{"item": 1, "estado": "feito", "arquivos": ["frontend/a.js"]}, {"escreve": "frontend/a.js", "texto": "x"}, {"sai": 0}]
    e = dict(env, BSPA_SIM_CENARIO=json.dumps(cen))
    rodar("equipe", "--ia", "antigravity", "--pasta", pasta, "--tarefa", "1. tela A\n2. tela B", "--tarefa-id", "t-ag", "--aqui",
          "--fechar", "--sem-codigo", "--simulador", SIM, env=e)
    antes = json.loads((pasta / ".bspa" / "itens-antigravity.json").read_text(encoding="utf-8"))
    rodar("lider", "interino", "--pasta", pasta, "--aqui", "--fechar", "--sem-codigo", "--simulador", SIM,
          env=dict(env, BSPA_SIM_CENARIO=json.dumps([{"fala": "ok"}, {"sai": 0}])))
    depois = json.loads((pasta / ".bspa" / "itens-antigravity.json").read_text(encoding="utf-8"))
    confere("itens-antigravity.json continua o da equipe", depois.get("tarefa_id") == antes.get("tarefa_id")
            and [i["estado"] for i in depois["itens"]] == [i["estado"] for i in antes["itens"]], json.dumps(depois)[:400])
    confere("o interino tem o próprio arquivo de itens", (pasta / ".bspa" / "itens-interino.json").exists())
    rc, out = rodar("retomar", "--pasta", pasta, env=env)
    confere("retomar continua mostrando os itens da equipe", "tela B" in out or "2" in out, out)


def t5_conferir_e_silencioso():
    print("\n--- 5 (N5, N4): arquivo ainda não criado é aviso; --silencioso não repete o aviso ---")
    pasta = projeto("12", areas={"claude": ["contratos/"], "antigravity": ["frontend/"], "opencode": ["backend/"]})
    c = json.loads((pasta / ".bspa" / "contrato.json").read_text(encoding="utf-8"))
    c["areas"]["antigravity"] = ["frontend/a.js", "frontend/novo.js"]
    (pasta / ".bspa" / "contrato.json").write_text(json.dumps(c), encoding="utf-8")
    (pasta / "frontend" / "a.js").write_text("x", encoding="utf-8")
    rc, out = rodar("contrato", "conferir", "--pasta", pasta)
    confere("conferir: 'ainda não foi criado' é aviso, não problema", "ainda não foi criado" in out and rc == 0, out)
    casa = CASA / "sil"
    (casa / ".bspa").mkdir(parents=True)
    sim = {"sistema": {"nome": "Windows", "versao": "11", "arq": "AMD64"}, "disco_gb": 80.0, "internet": True,
           "instalador": {"nome": "winget", "tem": True, "admin": False}, "python": "3.12.1", "git": "2.47.0",
           "node": "22.1.0", "npm": "10.2.0", "claude": "2.1.336", "claude_login": True, "codex": "0.178.0",
           "codex_login": True, "antigravity": "1.6.2", "antigravity_login": True, "opencode": "2.5.1",
           "opencode_login": True, "navegador": "C:/Edge/msedge.exe", "plugins": None, "codex_mcp": 2, "medidor": "nao"}
    estados = {k: ["ok", k] for k in ("sistema", "disco", "internet", "instalador", "python", "git", "node", "claude", "codex",
                                      "antigravity", "opencode", "navegador", "plugins", "codex_mcp")}
    (casa / ".bspa" / "maquina.json").write_text(json.dumps({"data": "2026-12-23 10:00", "resultado": "pronto",
                                                             "estados": estados}), encoding="utf-8")
    e = {"BSPA_CASA": str(casa), "BSPA_SIM_MAQUINA": json.dumps(sim)}
    _, um = rodar("preparar", "--silencioso", env=e)
    _, dois = rodar("preparar", "--silencioso", env=e)
    confere("--silencioso: a segunda vez não repete o mesmo aviso", dois.strip() == "" or dois.strip() != um.strip(),
            f"1: {um[:200]} | 2: {dois[:200]}")


def t6_opencode_limite_aprendido():
    print("\n--- 6 (#16): o limite grátis do OpenCode é aprendido do erro real ---")
    casa = CASA / "oc"
    casa.mkdir()
    antes = os.environ.get("BSPA_CASA")
    os.environ["BSPA_CASA"] = str(casa)
    try:
        confere("sem nada aprendido: 250 pedidos (valor visto)", bspa._limite_opencode() == 250)
        bspa._guardar_limite_opencode(180)
        confere("depois de bater o limite em 180 pedidos: usa 180", bspa._limite_opencode() == 180, str(bspa._limite_opencode()))
        bspa._guardar_limite_opencode(5)
        confere("número absurdo (5) não vale: fica o último bom", bspa._limite_opencode() in (180, 250), str(bspa._limite_opencode()))
    finally:
        os.environ["BSPA_CASA"] = antes


def t7_codex_rede():
    print("\n--- 7 (#17): a equipe Codex roda com rede liberada (e o contrato pode desligar) ---")
    falso = Path(tempfile.mkdtemp(prefix="bspa-codexfalso-"))
    pastas.append(falso)
    log = falso / "args.txt"
    if os.name == "nt":
        (falso / "codex.bat").write_text(f'@echo off\r\necho %* >> "{log}"\r\nexit /b 0\r\n', encoding="utf-8")
    else:
        f = falso / "codex"
        f.write_text(f'#!/bin/sh\necho "$@" >> "{log}"\nexit 0\n', encoding="utf-8")
        f.chmod(0o755)
    for rede in (True, False):
        pasta = projeto("08", areas={"claude": ["contratos/"], "codex": ["backend/"], "antigravity": ["frontend/"]})
        if not rede:
            arq = pasta / ".bspa" / "contrato.json"
            c = json.loads(arq.read_text(encoding="utf-8"))
            c["codex_rede"] = False
            arq.write_text(json.dumps(c), encoding="utf-8")
        log.unlink(missing_ok=True)
        env = cotas_env(pasta, claude=10, codex=10, gemini_resto=0.9)
        env["PATH"] = str(falso) + os.pathsep + os.environ.get("PATH", "")
        rodar("equipe", "--ia", "codex", "--pasta", pasta, "--tarefa", "1. api", "--tarefa-id", "t-cx", "--aqui", "--fechar",
              "--sem-codigo", env=env)
        linhas = log.read_text(encoding="utf-8", errors="replace") if log.exists() else ""
        tem = "sandbox_workspace_write.network_access=true" in linhas
        confere(f"codex_rede {str(rede).lower()}: flag de rede {'presente' if rede else 'ausente'}",
                (tem if rede else (not tem and "exec" in linhas)), linhas[-400:])


def t8_textos():
    print("\n--- 8 (#21, #22, #23, N8, N2): textos do risco e o gancho da sessão ---")
    pasta = projeto("03")
    env = cotas_env(pasta, claude=20, codex=10, gemini_resto=0.9)
    rc, out = rodar("risco", "--pasta", pasta, "--metodo", "03", "--peso", "leve", "--sem-real", env=env)
    confere("#21: método só com Claude não lista as outras IAs na linha de cota",
            "Codex" not in out.split("Cota disponível agora:")[-1].splitlines()[0] if "Cota disponível agora:" in out else True, out)
    pasta = projeto("12")
    env = cotas_env(pasta, claude=20, codex=10, gemini_resto=0.9, pedidos=40)
    rc, out = rodar("risco", "--pasta", pasta, "--metodo", "12", "--peso", "medio", "--sem-real", env=env)
    confere("#22: unidade do OpenCode explicada (pedidos por dia)", "pedidos por dia" in out, out)
    confere("#23: renovação do OpenCode = limite diário", "o limite grátis é diário" in out, out)
    sys.path.insert(0, str(RAIZ / "plugin" / "bspa" / "hooks"))
    import importlib
    import re
    gancho = (RAIZ / "plugin" / "bspa" / "hooks" / "sessao.py").read_text(encoding="utf-8")
    padrao = re.search(r're\.match\(r"(.+?)", linha\)', gancho)
    rx = padrao.group(1) if padrao else ""
    confere("N8: o gancho entende o OpenCode estimado ('~ 92%')", bool(rx) and re.match(rx, "  opencode     ~ 92%") is not None, rx)
    importlib.invalidate_caches()


def main():
    t1_claude_pilar()
    t2_ia_zerada_fora()
    t3_duas_contas()
    t4_interino_itens()
    t5_conferir_e_silencioso()
    t6_opencode_limite_aprendido()
    t7_codex_rede()
    t8_textos()
    total = len(falhas)
    print(f"\n{'TUDO CERTO' if not total else f'{total} FALHA(S)'}")
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main())
