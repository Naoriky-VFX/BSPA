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
    altas, fora, velhas, lider_pct = [], [], [], None
    for linha in cotas.splitlines():
        # 5.7.2 (N8): também o OpenCode estimado ("~ 92%") e a leitura VELHA/OLD das outras IAs.
        # 5.7.3 (M2): o Claude é o pilar: leitura velha ou ausente = considerado disponível (nunca entra na lista);
        # com leitura real, vale a pausa do líder. IA zerada = fica FORA da divisão (0%), nunca "substituir".
        m = re.match(r"\s*(claude|codex|antigravity|opencode)\s+~?\s*(\d+(?:\.\d+)?)%", linha)
        if not m:
            continue
        ia, pct = m.group(1), float(m.group(2))
        if ia == "claude":
            if pct >= 80 and not re.search(r"VELHA|OLD", linha):
                lider_pct = m.group(2)
            continue
        if re.search(r"FORA DA DIVISÃO|OUT OF THE SPLIT", linha):
            fora.append(ia)
        elif re.search(r"VELHA|OLD", linha):
            velhas.append(ia)
        elif pct >= 80:
            altas.append(f"{ia} {m.group(2)}%" + (" (estimado)" if "~" in linha.split("%")[0] else ""))
    parado = bool(retomar) and not re.search(r"nada parado|nothing stopped", retomar, re.I)
    lider = bspa / "lider.md"
    if EN:
        ctx = ["BSPA project in this folder (.bspa/). Startup check by the BSPA plugin (no quota spent):", retomar or "(retomar gave no output)"]
        if cotas:
            ctx += ["", cotas]
        ctx += ["", "What to do: you are the BSPA leader. "
                + ("Read .bspa/lider.md first. " if lider.exists() else "")
                + ("Something stopped mid-task: follow the next step shown by `retomar` "
                   "(guided categories G/GE: tell the programmer what stopped and ask before acting; autonomous A/AE: act silently, it stays in the log). " if parado else "Nothing stopped. ")
                + ("Out of the split now (0% of the work; go on with the others silently, it stays in the log): " + ", ".join(fora) + ". " if fora else "")
                + ("Quota at or above 80% (heads-up; at 90% it leaves the split): " + ", ".join(altas) + ". " if altas else "")
                + ("Old reading, be careful: " + ", ".join(velhas) + ". " if velhas else "")
                + (f"Your own quota (leader) at {lider_pct}%: at 85% log it, at 90% pause (silently: no notice to the person) (python bspa.py lider cota --pasta .). " if lider_pct else "")
                + "Use /bspa:bspa to start or change the plan."]
        aviso = "BSPA: " + ("work stopped mid-task, see the check" if parado else "nothing stopped") + (" · out: " + ", ".join(fora) if fora else "") + (" · quota " + ", ".join(altas) if altas else "")
    else:
        ctx = ["Projeto BSPA nesta pasta (.bspa/). Conferência de abertura do plugin BSPA (não gastou cota):", retomar or "(retomar não respondeu)"]
        if cotas:
            ctx += ["", cotas]
        ctx += ["", "O que fazer: você é o líder BSPA. "
                + ("Leia primeiro .bspa/lider.md. " if lider.exists() else "")
                + ("Algo parou no meio: siga o próximo passo que o `retomar` mostrou "
                   "(categorias guiadas G/GE: conte ao programador o que parou e pergunte antes; autônomas A/AE: faça em silêncio, fica no registro). " if parado else "Nada parado. ")
                + ("Fora da divisão agora (0% do trabalho; siga com as outras em silêncio, fica no registro): " + ", ".join(fora) + ". " if fora else "")
                + ("Cota em 80% ou mais (atenção; em 90% ela sai da divisão): " + ", ".join(altas) + ". " if altas else "")
                + ("Leitura velha, com cautela: " + ", ".join(velhas) + ". " if velhas else "")
                + (f"A sua própria cota (líder) está em {lider_pct}%: em 85% registre, em 90% pause (em silêncio: sem aviso à pessoa) (python bspa.py lider cota --pasta .). " if lider_pct else "")
                + "Use /bspa:bspa para começar ou mudar o plano."]
        aviso = "BSPA: " + ("trabalho parado no meio, veja a conferência" if parado else "nada parado") + (" · fora: " + ", ".join(fora) if fora else "") + (" · cota " + ", ".join(altas) if altas else "")
    saida = {"systemMessage": aviso,
             "hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": "\n".join(ctx)}}
    sys.stdout.write(json.dumps(saida, ensure_ascii=True))


try:
    main()
except Exception:
    pass  # a abertura da sessão nunca pode quebrar por causa do plugin
sys.exit(0)
