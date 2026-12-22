# Plugin BSPA · abertura da sessão (hook SessionStart do Claude Code).
# Só age em pasta de projeto BSPA (com .bspa/). Roda `bspa.py retomar --checar` e `bspa.py cotas`, que não gastam
# cota de nenhuma IA, e entrega o resultado ao Claude como contexto. Em qualquer outra pasta não faz nada.
# BSPA plugin · session start hook. Acts only in a BSPA project folder (with .bspa/). Never spends any AI quota.
import json
import os
import re
import subprocess
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent / "kit" / "bspa.py"
EN = os.environ.get("BSPA_LANG", "").lower().startswith("en")


def rodar(args, limite):
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
    try:
        r = subprocess.run([sys.executable, str(KIT)] + args, capture_output=True, timeout=limite, env=env,
                           stdin=subprocess.DEVNULL, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        return r.stdout.decode("utf-8", "replace").strip()
    except Exception:
        return ""


def main():
    try:
        dados = json.loads(sys.stdin.read() or "{}")
    except Exception:
        dados = {}
    pasta = Path(dados.get("cwd") or os.getcwd())
    bspa = pasta / ".bspa"
    if not ((bspa / "contrato.json").exists() or (bspa / "registro.jsonl").exists()):
        return  # não é projeto BSPA: silêncio
    retomar = rodar(["retomar", "--checar", "--pasta", str(pasta)], 18)
    # 5.7.1: a abertura de sessão só lê as cotas; rebalancear exige a checagem de verdade (bspa.py cotas).
    cotas = rodar(["cotas", "--pasta", str(pasta), "--sem-rebalancear"], 15)   # 5.7.2 (N2): 18 + 15 < 40 do gancho
    altas = []
    for linha in cotas.splitlines():
        # 5.7.2 (N8): também o OpenCode estimado ("~ 92%") e a leitura VELHA/OLD de qualquer IA.
        m = re.match(r"\s*(claude|codex|antigravity|opencode)\s+~?\s*(\d+(?:\.\d+)?)%", linha)
        if m and float(m.group(2)) >= 80:
            altas.append(f"{m.group(1)} {m.group(2)}%" + (" (estimado)" if "~" in linha.split("%")[0] else ""))
        elif m and re.search(r"VELHA|OLD", linha):
            altas.append(f"{m.group(1)}: leitura velha")
    parado = bool(retomar) and not re.search(r"nada parado|nothing stopped", retomar, re.I)
    lider = bspa / "lider.md"
    if EN:
        ctx = ["BSPA project in this folder (.bspa/). Startup check by the BSPA plugin (no quota spent):", retomar or "(retomar gave no output)"]
        if cotas:
            ctx += ["", cotas]
        ctx += ["", "What to do: you are the BSPA leader. "
                + ("Read .bspa/lider.md first. " if lider.exists() else "")
                + ("Something stopped mid-task: tell the programmer what stopped and why, then follow the next step shown by `retomar` "
                   "(guided categories G/GE: ask before acting; autonomous A/AE: act and report). " if parado else "Nothing stopped. ")
                + ("Quota at or above 80%: " + ", ".join(altas) + ". Follow the replacement order (model, another AI, split by file, pause). " if altas else "")
                + "Use /bspa:bspa to start or change the plan."]
        aviso = "BSPA: " + ("work stopped mid-task, see the check" if parado else "nothing stopped") + (" · quota " + ", ".join(altas) if altas else "")
    else:
        ctx = ["Projeto BSPA nesta pasta (.bspa/). Conferência de abertura do plugin BSPA (não gastou cota):", retomar or "(retomar não respondeu)"]
        if cotas:
            ctx += ["", cotas]
        ctx += ["", "O que fazer: você é o líder BSPA. "
                + ("Leia primeiro .bspa/lider.md. " if lider.exists() else "")
                + ("Algo parou no meio: conte ao programador o que parou e por quê e siga o próximo passo que o `retomar` mostrou "
                   "(categorias guiadas G/GE: pergunte antes; autônomas A/AE: faça e avise). " if parado else "Nada parado. ")
                + ("Cota em 80% ou mais: " + ", ".join(altas) + ". Siga a ordem de substituição (modelo, outra IA, dividir por arquivo, pausar). " if altas else "")
                + "Use /bspa:bspa para começar ou mudar o plano."]
        aviso = "BSPA: " + ("trabalho parado no meio, veja a conferência" if parado else "nada parado") + (" · cota " + ", ".join(altas) if altas else "")
    saida = {"systemMessage": aviso,
             "hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": "\n".join(ctx)}}
    sys.stdout.write(json.dumps(saida, ensure_ascii=True))


try:
    main()
except Exception:
    pass  # a abertura da sessão nunca pode quebrar por causa do plugin
sys.exit(0)
