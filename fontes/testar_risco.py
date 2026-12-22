#!/usr/bin/env python3
"""Teste local da 5.4.0: risco de pausa por cota no cardápio, volta automática das 4 IAs e a leitura do OpenCode.
Não chama nenhuma IA e não gasta cota: as cotas vêm de arquivos de exemplo (statusline do Claude, rollout do Codex,
'agy usage' do Antigravity e um banco do OpenCode criado aqui), as equipes rodam no simulador e o Claude é um
comando falso. Uso: python fontes/testar_risco.py"""
import datetime
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
sys.path.insert(0, str(AQUI))
sys.path.insert(0, str(RAIZ / "kit"))
from testar_sugestoes import BSPA, SIM, confere, eventos, falhas  # noqa: E402
from testar_recuperacao import exemplos  # noqa: E402
import bspa  # noqa: E402
os.environ["BSPA_SEM_NOTIFICACAO"] = "1"  # testes: nenhuma notificação do Windows de verdade (vale para os subprocessos)
os.environ["BSPA_SEM_FABLE_AUTO"] = "1"  # 5.7.7: o checar automático do Fable só onde o teste pede (com Claude falso)

pastas = []


def rodar(*args, env=None, timeout=120):
    e = dict(os.environ, PYTHONIOENCODING="utf-8", BSPA_SEM_NOTIFICACAO="1", BSPA_SEM_VOLTA_AUTO="1")
    e.pop("BSPA_LANG", None)
    e.pop("BSPA_SIM_CENARIO", None)
    e.update(env or {})
    p = subprocess.run([sys.executable, str(BSPA)] + [str(a) for a in args], env=e, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0), capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=timeout)
    return p.returncode, p.stdout + p.stderr


def agora():
    return datetime.datetime.now().astimezone()


def projeto(cat="AE", contrato=True):
    pasta = Path(tempfile.mkdtemp(prefix="bspa-risco-"))
    pastas.append(pasta)
    for d in ("backend", "frontend", "testes", "contratos"):
        (pasta / d).mkdir()
    if contrato:
        rodar("contrato", "criar", "--pasta", pasta, "--metodo", "08", "--categoria", cat)
        arq = pasta / ".bspa" / "contrato.json"
        c = json.loads(arq.read_text(encoding="utf-8"))
        c["areas"] = {"claude": ["contratos/"], "codex": ["backend/"], "antigravity": ["frontend/"], "opencode": ["testes/"]}
        arq.write_text(json.dumps(c, ensure_ascii=False, indent=2), encoding="utf-8")
    return pasta


def banco_opencode(arq, pedidos_hoje=0, erro_ms=None, modelo="deepseek-v4.1-flash-free"):
    """Banco no formato do OpenCode (tabela session_message) com N respostas hoje e, se pedido, um erro de limite."""
    con = sqlite3.connect(arq)
    con.execute("create table session_message (id text primary key, session_id text, type text, seq integer, "
                "time_created integer, time_updated integer, data text)")
    base = int(time.time() * 1000) - 60_000
    for i in range(pedidos_hoje):
        d = {"model": {"id": modelo, "providerID": "opencode"}, "finish": "stop", "tokens": {"input": 100, "output": 20}}
        con.execute("insert into session_message values (?,?,?,?,?,?,?)", (f"m{i}", "s", "assistant", i, base + i, base + i, json.dumps(d)))
    if erro_ms is not None:
        d = {"model": {"id": modelo, "providerID": "opencode"}, "finish": "error",
             "error": {"type": "provider.free-limit", "message": "Free usage limit reached.", "status": 429, "retryAfterMs": erro_ms}}
        t = int(time.time() * 1000)
        con.execute("insert into session_message values (?,?,?,?,?,?,?)", ("erro", "s", "assistant", 9999, t, t, json.dumps(d)))
    con.commit()
    con.close()
    return str(arq)


def cotas_env(pasta, claude=10, codex=10, gemini_resto=0.9, pedidos=0, erro_ms=None):
    tmp = pasta.parent / (pasta.name + "-ex")
    env = exemplos(tmp, claude_pct=claude, codex_pct=codex, gemini_resto=gemini_resto, outro_resto=gemini_resto)
    db = tmp / "opencode.db"
    db.unlink(missing_ok=True)
    env["BSPA_OPENCODE_DB"] = banco_opencode(db, pedidos, erro_ms)
    return env


def esperar(cond, seg=45):
    fim = time.time() + seg
    while time.time() < fim:
        if cond():
            return True
        time.sleep(0.3)
    return False


def t1_risco_baixo_medio_alto():
    print("\n--- 1: linha do risco sempre presente, com cota disponível, renovação e gasto em faixa ---")
    pasta = projeto()
    env = cotas_env(pasta, claude=10, codex=10, gemini_resto=0.9)
    rc, out = rodar("risco", "--pasta", pasta, "--metodo", "08", "--peso", "leve", "--sem-real", "--ias",
                    "claude,codex,antigravity,opencode", env=env)
    import re
    sem = json.loads(Path(env["BSPA_STATUSLINE"]).read_text(encoding="utf-8"))["seven_day"]["utilization"]
    esperado = f"Claude {100 - max(10, sem):.0f}%"
    confere("cota DISPONÍVEL = 100 - a janela mais cheia, de cada IA (" + esperado + ")",
            re.search(r"Cota disponível agora: Claude \d+% · Codex \d+% · Antigravity \d+%$", out, re.M)  # 5.7.2 (#21): só as IAs da 08
            and "Cota disponível agora: " + esperado in out, out)
    confere("linha de renovação com data e hora de cada IA", "Renova: Claude " in out and "(5h)" in out and "Codex " in out, out)
    confere("gasto estimado em faixa, calibrado (08 leve: Claude 2 a 4%, Codex 1 a 3%)",
            "Claude 2 a 4%" in out and "Codex 1 a 3%" in out and "não é exato" in out, out)
    confere("🟢 Risco de pausa: baixo", "🟢 Risco de pausa: baixo" in out and "pode pausar" not in out, out)
    env = cotas_env(pasta, claude=83, codex=10, gemini_resto=0.9)
    rc, out = rodar("risco", "--pasta", pasta, "--metodo", "08", "--peso", "medio", "--sem-real", env=env)
    confere("médio (Claude 83%, gasto 5 a 10%: cabe só em parte)", "🟡 Risco de pausa: médio" in out, out)
    confere("aviso certo: IA, tudo salvo, volta sozinho e a data/hora",
            "pode pausar por limite de cota do Claude" in out and "tudo fica salvo e ele continua sozinho" in out
            and "(Claude: " in out, out)
    env = cotas_env(pasta, claude=88, codex=10, gemini_resto=0.9)
    rc, out = rodar("risco", "--pasta", pasta, "--metodo", "03", "--peso", "medio", "--sem-real", env=env)
    confere("alto (Claude 88%, a 03 gasta 10 a 17,5%)", "🔴 Risco de pausa: alto" in out and "Claude 10 a 17,5%" in out, out)
    env = cotas_env(pasta, claude=10, codex=91, gemini_resto=0.9)
    rc, out = rodar("risco", "--pasta", pasta, "--metodo", "08", "--peso", "leve", "--sem-real", env=env)
    # 5.7.2 (regra do dono): 90% ou mais = zerada: fica FORA da divisão (0%) e o kit sugere a mais próxima sem ela.
    confere("equipe também conta: Codex em 91% fica FORA da 08 (0%), com a sugestão sem ele",
            "⛔ Codex fica FORA da divisão (0% do trabalho)" in out and "a mais próxima sem ela é a 09" in out, out)
    env = cotas_env(pasta, claude=10, codex=89, gemini_resto=0.9)
    rc, out = rodar("risco", "--pasta", pasta, "--metodo", "08", "--peso", "medio", "--sem-real", env=env)
    confere("Codex em 89% (baixo, não zerado): risco pelo Codex", "limite de cota do Codex" in out, out)
    env = cotas_env(pasta, claude=10)
    env["BSPA_STATUSLINE"] = str(pasta / "nao-existe.json")
    rc, out = rodar("risco", "--pasta", pasta, "--metodo", "03", "--peso", "leve", "--sem-real", env=env)
    # 5.7.2 (regra do dono): o Claude é o pilar; sem leitura, "considerado disponível" e não piora o risco.
    confere("leitura que falhou é dita, sem inventar número (Claude: sem leitura, considerado disponível)",
            "Claude sem leitura (considerado disponível)" in out and "Claude 100%" not in out, out)
    confere("Claude sem leitura não deixa o risco 🟡", "🟢 Risco de pausa: baixo" in out, out)
    env = cotas_env(pasta, claude=10, codex=10)
    env["BSPA_CODEX_HOME"] = str(pasta / "nao-existe")
    rc, out = rodar("risco", "--pasta", pasta, "--metodo", "08", "--peso", "leve", "--sem-real", env=env)
    confere("outra IA sem leitura (Codex): nunca vale como livre (médio, com cautela)",
            "🟡 Risco de pausa: médio" in out and "Codex desconhecida" in out, out)
    ev = [e for e in eventos(pasta) if e.get("evento") == "risco"]
    confere("registro guarda o risco e a foto das cotas do começo", ev and ev[0].get("cotas_inicio", {}).get("claude"), ev[:1])


def t2_ideal_pelo_risco():
    print("\n--- 2: a ideal leva o risco em conta (pouca cota no Claude = dividir com as outras IAs) ---")
    pasta = projeto()
    env = cotas_env(pasta, claude=80, codex=10, gemini_resto=0.9)
    rc, out = rodar("risco", "--pasta", pasta, "--metodo", "03", "--peso", "medio", "--todas", "--sem-real", "--ias",
                    "claude,codex,antigravity,opencode", env=env)
    ideal = next((l.split(":")[1].split()[0] for l in out.splitlines() if l.startswith("Ideal pelo risco")), "")
    confere("sugerida 03 (só o Claude) não cabe: a ideal vira uma multi-IA", ideal in ("07", "08", "09", "10", "11", "12"), out)
    confere("o Claude continua liderando (dito na linha)", "o Claude/Opus continua liderando" in out, out)
    confere("lista marca 🔴 'não cabe na cota agora' nas só-Claude", "🟡 03 · pode pausar" in out and
            "🔴 05 · não cabe na cota agora" in out, out)
    rc, out = rodar("risco", "--pasta", pasta, "--metodo", "03", "--peso", "medio", "--todas", "--sem-real", "--ias", "claude", env=env)
    confere("sem outras IAs instaladas: ⚪ e a ideal fica a possível", "⚪ 08 · falta instalar Codex, Antigravity" in out, out)
    env = cotas_env(pasta, claude=10)
    rc, out = rodar("risco", "--pasta", pasta, "--metodo", "03", "--peso", "leve", "--todas", "--sem-real", "--ias",
                    "claude,codex,antigravity,opencode", env=env)
    confere("com cota sobrando, a sugerida continua a ideal", "Ideal pelo risco: 03" in out, out)


def t3_opencode():
    print("\n--- 3: OpenCode grátis: uso de hoje pelo banco local e o limite com a hora de volta ---")
    pasta = projeto()
    env = cotas_env(pasta, claude=10, pedidos=220)
    rc, out = rodar("cotas", "--pasta", pasta, "--sem-real", "--ias", "opencode", env=env)
    confere("cotas mostra pedidos e tokens de hoje, marcado como estimado", "hoje 220 pedidos, 26400 tokens (estimado" in out, out)
    rc, out = rodar("risco", "--pasta", pasta, "--metodo", "11", "--peso", "leve", "--sem-real", env=env)
    confere("220 pedidos + 20 a 60 da 11: médio pelo OpenCode (estimado)", "🟡" in out and "OpenCode" in out and "estimado" in out, out)
    env = cotas_env(pasta, claude=10, pedidos=5, erro_ms=3_600_000)
    rc, out = rodar("risco", "--pasta", pasta, "--metodo", "12", "--peso", "leve", "--sem-real", env=env)
    confere("erro de limite com retryAfterMs: NO LIMITE agora, com a hora de volta, e fica FORA da divisão",
            "NO LIMITE agora (volta" in out and "⛔ OpenCode fica FORA da divisão" in out, out)
    env = cotas_env(pasta, claude=10, pedidos=5, erro_ms=1)
    rc, out = rodar("risco", "--pasta", pasta, "--metodo", "12", "--peso", "leve", "--sem-real", env=env)
    confere("limite que já passou não conta", "🟢 Risco de pausa: baixo" in out, out)
    v = bspa._hora_volta('{"type":"FreeUsageLimitError","retryAfterMs":120000}')
    confere("aviso da IA com retryAfterMs vira a hora da volta", v and 100 < -bspa._segundos_desde(v) <= 121, v)
    confere("FreeUsageLimitError e GoUsageLimitError reconhecidos como cota",
            bspa._detectar_parada("opencode", "GoUsageLimitError: usage limit reached") is not None and
            bspa._detectar_parada("opencode", "Free usage exceeded, subscribe to Go") is not None, "")


def t4_adiar():
    print("\n--- 4: resposta 'não': plano pronto e começa sozinho na renovação ---")
    pasta = projeto()
    falso = pasta.parent / (pasta.name + "-claude.py")
    anot = pasta.parent / (pasta.name + "-claude.txt")
    falso.write_text(f"import sys\nopen(r'{anot}', 'a', encoding='utf-8').write(' '.join(sys.argv[1:]) + '\\n')\n", encoding="utf-8")
    volta = (agora() + datetime.timedelta(seconds=3)).isoformat(timespec="seconds")
    env = {"BSPA_SEM_VOLTA_AUTO": "", "BSPA_VIGIA_EXTRA": f'--claude-falso "{falso}" --intervalo 0.2 --sem-notificacao'}
    rc, out = rodar("risco", "--pasta", pasta, "--adiar", "--volta", volta, "--sem-real", env=env)
    pausa = json.loads((pasta / ".bspa" / "pausa.json").read_text(encoding="utf-8")) if (pasta / ".bspa" / "pausa.json").exists() else {}
    confere("não começa: pausa de início gravada e lider.md com o próximo passo", rc == 0 and pausa.get("inicio") and
            "começar o projeto pelo plano" in (pasta / ".bspa" / "lider.md").read_text(encoding="utf-8"), out)
    confere("diz a data/hora em que começa sozinho e liga o vigia", "começa sozinho quando a cota do Claude renovar" in out and
            "Vigia de volta ligado" in out, out)
    ok = esperar(lambda: anot.exists())
    log = (pasta / ".bspa" / "vigia-volta-lider.log").read_text(encoding="utf-8", errors="replace") if (pasta / ".bspa" / "vigia-volta-lider.log").exists() else ""
    confere("na renovação, o Claude (falso) abre sozinho numa conversa nova", ok and "conversa NOVA" in anot.read_text(encoding="utf-8"), log)
    esperar(lambda: "RENOVOU" in ((pasta / ".bspa" / "vigia-volta-lider.log").read_text(encoding="utf-8", errors="replace")), 10)
    log = (pasta / ".bspa" / "vigia-volta-lider.log").read_text(encoding="utf-8", errors="replace")
    confere("aviso: A COTA DO CLAUDE RENOVOU. Projeto começou automaticamente.", "A COTA DO CLAUDE RENOVOU. Projeto começou automaticamente." in log, log)


def t5_lider_volta_sozinho():
    print("\n--- 5: Claude (líder): pausa em 90% e volta sozinho, com os avisos ---")
    pasta = projeto("AE")
    falso = pasta.parent / (pasta.name + "-claude.py")
    anot = pasta.parent / (pasta.name + "-claude.txt")
    falso.write_text(f"import sys\nopen(r'{anot}', 'a', encoding='utf-8').write(' '.join(sys.argv[1:]) + '\\n')\n", encoding="utf-8")
    envc = cotas_env(pasta, claude=20)
    rodar("risco", "--pasta", pasta, "--metodo", "08", "--peso", "leve", "--sem-real", env=envc)
    volta = (agora() + datetime.timedelta(seconds=3)).isoformat(timespec="seconds")
    env = {"BSPA_SEM_VOLTA_AUTO": "", "BSPA_VIGIA_EXTRA": f'--claude-falso "{falso}" --intervalo 0.2 --sem-notificacao'}
    rc, out = rodar("lider", "cota", "92", "--volta", volta, "--pasta", pasta, "--porta", "9", env=env)
    confere("pausa com o aviso combinado", "PROJETO PAUSADO: a cota do Claude chegou a 92%. Progresso salvo. Volta sozinho em" in out, out)
    confere("o vigia de volta liga sozinho (sem ninguém rodar aguardar-cota)", "Vigia de volta ligado" in out, out)
    ok = esperar(lambda: anot.exists() and not (pasta / ".bspa" / "pausa.json").exists())
    confere("na renovação: pausa encerrada e o Claude (falso) reaberto", ok, out)
    esperar(lambda: "RENOVOU" in (pasta / ".bspa" / "vigia-volta-lider.log").read_text(encoding="utf-8", errors="replace"), 10)
    log = (pasta / ".bspa" / "vigia-volta-lider.log").read_text(encoding="utf-8", errors="replace")
    confere("aviso: A COTA DO CLAUDE RENOVOU. Projeto retomado automaticamente.", "A COTA DO CLAUDE RENOVOU. Projeto retomado automaticamente." in log, log)
    envc2 = dict(envc)
    s = json.loads(Path(envc["BSPA_STATUSLINE"]).read_text(encoding="utf-8"))
    s["five_hour"]["utilization"] = 31
    Path(envc["BSPA_STATUSLINE"]).write_text(json.dumps(s), encoding="utf-8")
    rc, out = rodar("entrega", "--pasta", pasta, "--sem-real", env=envc2)
    confere("entrega: gasto real pela mesma janela (Claude 5h +11%)", "Gasto real: " in out and "Claude 5h +11% (20% → 31%)" in out, out)
    confere("entrega: Pausas: 1 (motivo, duração, retomada automática)", "Pausas: 1 (" in out and "retomada automática" in out, out)


def t6_equipes_voltam_sozinhas():
    print("\n--- 6: Codex, Antigravity e OpenCode param por cota e VOLTAM SOZINHOS na renovação ---")
    erros = {"codex": "You've hit your usage limit. try again in 2 seconds",
             "antigravity": "You've reached your daily quota limit. try again in 2 seconds",
             "opencode": '{"type":"FreeUsageLimitError","message":"Free usage limit reached.","retryAfterMs":2000}'}
    for ia, erro in erros.items():
        pasta = projeto("AE")
        env = {"BSPA_SEM_VOLTA_AUTO": "", "BSPA_VIGIA_EXTRA": f'--intervalo 0.2 --simulador "{SIM}" --sem-notificacao',
               "BSPA_SIM_CENARIO": json.dumps([{"erro": erro}, {"sai": 1}]),
               # 5.7.1: a equipe relançada marca o item como feito (sem isso a tarefa fica incompleta, não feita)
               "BSPA_SIM_CENARIO_VOLTA": json.dumps([{"item": 1, "estado": "feito"}, {"fala": "terminei"}])}
        env.update(cotas_env(pasta, claude=10, codex=10, gemini_resto=0.9))
        rc, out = rodar("equipe", "--ia", ia, "--pasta", pasta, "--tarefa", "1. parte da equipe", "--tarefa-id", f"t-{ia}",
                        "--aqui", "--fechar", "--sem-codigo", "--simulador", SIM, "--porta", "9", env=env)
        nome = {"codex": "CODEX", "antigravity": "ANTIGRAVITY", "opencode": "OPENCODE"}[ia]
        confere(f"{ia}: parou por cota, avisa e liga o vigia dela", f"EQUIPE {nome} PAUSADA" in out and
                (pasta / ".bspa" / f"vigia-volta-{ia}.json").exists(), out[-700:])
        log = pasta / ".bspa" / f"vigia-volta-{ia}.log"
        # o aviso da volta é escrito depois que a tarefa relançada termina: espera os dois.
        ok = esperar(lambda: any(e.get("evento") == "feita" and e.get("tarefa_id") == f"t-{ia}" for e in eventos(pasta))
                     and log.exists() and "RENOVOU" in log.read_text(encoding="utf-8", errors="replace"), 90)
        texto = log.read_text(encoding="utf-8", errors="replace") if log.exists() else ""
        confere(f"{ia}: na renovação, a tarefa foi relançada sozinha e terminou", ok and f"A COTA DO {nome} RENOVOU. Equipe retomada automaticamente" in texto,
                texto[-600:])
    pasta = projeto("G")
    env = {"BSPA_SEM_VOLTA_AUTO": "", "BSPA_VIGIA_EXTRA": f'--intervalo 0.2 --simulador "{SIM}" --sem-notificacao --porta 9',
           "BSPA_SIM_CENARIO": json.dumps([{"erro": erros["codex"]}, {"sai": 1}])}
    rodar("equipe", "--ia", "codex", "--pasta", pasta, "--tarefa", "1. parte", "--tarefa-id", "t-g", "--aqui", "--fechar",
          "--sem-codigo", "--simulador", SIM, "--porta", "9", env=env)
    log = pasta / ".bspa" / "vigia-volta-codex.log"
    ok = esperar(lambda: log.exists() and "Posso continuar?" in log.read_text(encoding="utf-8", errors="replace"), 30)
    confere("guiado: na renovação só avisa e pergunta (não relança)", ok and not any(
        e.get("evento") == "feita" for e in eventos(pasta)), log.read_text(encoding="utf-8", errors="replace") if log.exists() else "")
    pasta = projeto("AE")
    c = json.loads((pasta / ".bspa" / "contrato.json").read_text(encoding="utf-8"))
    c["volta_automatica"] = False
    (pasta / ".bspa" / "contrato.json").write_text(json.dumps(c), encoding="utf-8")
    env["BSPA_SIM_CENARIO"] = json.dumps([{"erro": erros["codex"]}, {"sai": 1}])
    rodar("equipe", "--ia", "codex", "--pasta", pasta, "--tarefa", "1. parte", "--tarefa-id", "t-off", "--aqui", "--fechar",
          "--sem-codigo", "--simulador", SIM, "--porta", "9", env=env)
    confere("volta_automatica false no contrato: não liga o vigia", not (pasta / ".bspa" / "vigia-volta-codex.json").exists(), "")


def t7_ingles():
    print("\n--- 7: saída em inglês ---")
    pasta = projeto()
    env = cotas_env(pasta, claude=10)
    env["BSPA_LANG"] = "en"
    rc, out = rodar("risco", "--pasta", pasta, "--metodo", "08", "--peso", "leve", "--sem-real", env=env)
    confere("em inglês", "Quota available now: Claude " in out and "(week)" in out and "🟢 Pause risk: low" in out, out)


def main():
    try:
        for t in (t1_risco_baixo_medio_alto, t2_ideal_pelo_risco, t3_opencode, t4_adiar, t5_lider_volta_sozinho,
                  t6_equipes_voltam_sozinhas, t7_ingles):
            t()
    finally:
        time.sleep(1)
        for p in pastas:
            shutil.rmtree(p, ignore_errors=True)
            shutil.rmtree(p.parent / (p.name + "-ex"), ignore_errors=True)
            for fim in ("-claude.py", "-claude.txt"):
                (p.parent / (p.name + fim)).unlink(missing_ok=True)
    print("\nRESULTADO: " + ("tudo passou" if not falhas else f"{len(falhas)} falha(s): " + "; ".join(falhas)))
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(main())
