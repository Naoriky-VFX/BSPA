#!/usr/bin/env python3
"""Teste local da 5.7.7: o Fable chamado sozinho pelo kit (fim de cada equipe e cada devolver) e a cota do Claude na
extensão do VS Code (registro silencioso + leitura do limite que o próprio Claude Code grava). Testes de COMPORTAMENTO.
Sem IA real, sem cota, sem janela, sem notificação e o Fable nunca abre de verdade (Claude falso).
Uso: python fontes/testar_577.py"""
import json
import os
import sys
import tempfile
import time
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
sys.path.insert(0, str(AQUI))
os.environ["BSPA_SEM_NOTIFICACAO"] = "1"
os.environ["BSPA_SEM_FABLE_AUTO"] = "1"   # ligado só nos passos que pedem (com o Claude falso)
os.environ["BSPA_SEM_NAVEGADOR"] = "1"
os.environ["BSPA_SEM_VOLTA_AUTO"] = "1"
os.environ["BSPA_SEM_CODEX_VIVO"] = "1"
os.environ["HABBLAUD_PORT"] = "9"
os.environ.pop("CLAUDE_CODE_ENTRYPOINT", None)   # o teste diz quando é a extensão do VS Code
from testar_sugestoes import confere, falhas  # noqa: E402
import testar_recuperacao as rec  # noqa: E402

TMP = Path(tempfile.mkdtemp(prefix="bspa-577-"))
FALSO = TMP / "claude-falso.py"
ANOT = TMP / "claude-falso.jsonl"
FALSO.write_text("import json, sys\n"
                 f"open(r'{ANOT}', 'a', encoding='utf-8').write(json.dumps(sys.argv[1:]) + chr(10))\n", encoding="utf-8")
AUTO = {"BSPA_SEM_FABLE_AUTO": "", "BSPA_CLAUDE_FALSO": str(FALSO)}


def chamadas():
    return len(ANOT.read_text(encoding="utf-8").splitlines()) if ANOT.exists() else 0


def fable(pasta):
    arq = pasta / ".bspa" / "fable.json"
    return json.loads(arq.read_text(encoding="utf-8")) if arq.exists() else {}


def t1_fim_da_equipe():
    print("\n--- 1 (S1): no fim da equipe, erro grave no registro faz o Fable entrar sozinho ---")
    antes = chamadas()
    pasta = rec.projeto("AE")
    rc, out = rec.equipe(pasta, "codex", "1. rota", "t1", env=AUTO,
                         cenario=[{"item": 1, "estado": "feito", "arquivos": ["backend/a.py"]},
                                  {"escreve": "contratos/invasao.md", "texto": "x\n"}, {"fala": "ok"}, {"sai": 0}])
    e = fable(pasta)
    confere("escrita em contratos/ desfeita -> o Fable entrou sozinho (sem o Opus), com o Claude falso",
            chamadas() == antes + 1 and e.get("ativo") and e.get("origem") == "kit"
            and e.get("erro") in ("contrato_violado", "arquivo_outra_area"), out[-800:])
    confere("na saída só aparece a linha do Fable, sem aviso nem pergunta", "⚙ Fable entrou — corrigindo o projeto." in out
            and "permissão" not in out and "Posso" not in out, out[-600:])
    pasta = rec.projeto("AE")
    antes = chamadas()
    rc, out = rec.equipe(pasta, "codex", "1. rota", "t2", env=AUTO,
                         cenario=[{"item": 1, "estado": "feito", "arquivos": ["backend/a.py"]}, {"fala": "ok"}, {"sai": 0}])
    confere("equipe sem erro grave: o Fable não entra", chamadas() == antes and not fable(pasta).get("ativo")
            and "⚙" not in out, out[-400:])
    pasta = rec.projeto("AE")
    antes = chamadas()
    rc, out = rec.equipe(pasta, "codex", "1. rota", "t3",
                         cenario=[{"escreve": "contratos/invasao.md", "texto": "x\n"}, {"fala": "ok"}, {"sai": 0}])
    confere("com BSPA_SEM_FABLE_AUTO (testes antigos): nada abre", chamadas() == antes and not fable(pasta).get("ativo"), out[-300:])


def t2_devolver():
    print("\n--- 2 (S1): a mesma tarefa devolvida de novo faz o Fable entrar sozinho ---")
    pasta = rec.projeto("AE")
    antes = chamadas()
    rc, out = rec.rodar("devolver", "--pasta", pasta, "--equipe", "codex", "--tarefa-id", "t9", "--falhou", "faltou validar", extra=AUTO)
    confere("1ª devolução: o Fable não entra", rc == 0 and chamadas() == antes and "⚙" not in out, out)
    rc, out = rec.rodar("devolver", "--pasta", pasta, "--equipe", "codex", "--tarefa-id", "t9", "--falhou", "de novo", extra=AUTO)
    e = fable(pasta)
    confere("2ª devolução da mesma tarefa: o Fable entra na hora (tarefa_repetida), só com a linha ⚙",
            chamadas() == antes + 1 and e.get("erro") == "tarefa_repetida" and "⚙ Fable entrou — corrigindo o projeto." in out, out)
    rc, out = rec.rodar("devolver", "--pasta", pasta, "--equipe", "codex", "--tarefa-id", "t9", "--falhou", "x", "--pelo-fable", extra=AUTO)
    confere("com o Fable já coordenando: não abre outra vez", chamadas() == antes + 1, out)


def casa_com_medidor(nome):
    casa = TMP / nome
    (casa / ".claude").mkdir(parents=True)
    (casa / ".bspa").mkdir()
    (casa / ".bspa" / "medidor.py").write_text("x", encoding="utf-8")
    (casa / ".claude" / "settings.json").write_text(json.dumps({"statusLine": {"type": "command",
                                                                              "command": f'"{sys.executable}" "{casa / ".bspa" / "medidor.py"}"'}}),
                                                    encoding="utf-8")
    return casa


def eventos(pasta, nome):
    arq = pasta / ".bspa" / "registro.jsonl"
    return [json.loads(l) for l in arq.read_text(encoding="utf-8").splitlines() if nome in l] if arq.exists() else []


def t3_extensao_vscode():
    print("\n--- 3 (a): na extensão do VS Code com o medidor sem gravar: só registro, sem aviso nem pergunta ---")
    casa = casa_com_medidor("casa-ext")
    pasta = rec.projeto("AE")
    env = {"BSPA_CASA": str(casa), "CLAUDE_CODE_ENTRYPOINT": "claude-vscode", "BSPA_SEM_MEDIDOR": ""}
    rc, out = rec.rodar("cotas", "--pasta", pasta, "--sem-real", extra=env)
    ev = eventos(pasta, "medidor_sem_leitura")
    confere("cotas: registra 'medidor_sem_leitura' e segue", rc == 0 and len(ev) == 1, out[-500:])
    confere("nada disso aparece na tela (sem aviso, sem pergunta)", "extensão do VS Code" not in out and "Posso" not in out, out[-500:])
    confere("Claude segue 'considerado disponível'", "considerado disponível" in out, out[-500:])
    rec.rodar("cotas", "--pasta", pasta, "--sem-real", extra=env)
    confere("não repete o registro na mesma janela de 6 h", len(eventos(pasta, "medidor_sem_leitura")) == 1)
    rc, out = rec.rodar("retomar", "--pasta", pasta, extra=env)
    confere("retomar mostra no histórico interno", "medidor sem leitura na extensão do VS Code" in out, out[-500:])
    log = (casa / ".bspa" / "medidor.log")
    confere("também fica no medidor.log", log.exists() and "extensão do VS Code" in log.read_text(encoding="utf-8"))
    pasta2 = rec.projeto("AE")
    rec.rodar("cotas", "--pasta", pasta2, "--sem-real", extra=dict(env, CLAUDE_CODE_ENTRYPOINT="cli"))
    confere("no terminal (CLI): nada registrado", not eventos(pasta2, "medidor_sem_leitura"))


def t4_limite_registrado():
    print("\n--- 4 (b): sem statusline, o limite que o próprio Claude Code grava vale como leitura real ---")
    casa = TMP / "casa-lim"
    proj = casa / ".claude" / "projects" / "p1"
    proj.mkdir(parents=True)
    volta = int(time.time()) + 3 * 3600
    linha = {"type": "assistant", "error": "rate_limit", "quotaLimits": {"status": "rejected", "resetsAt": volta,
                                                                         "rateLimitType": "seven_day", "isUsingOverage": False}}
    (proj / "conversa.jsonl").write_text(json.dumps({"type": "user"}) + "\n" + json.dumps(linha) + "\n", encoding="utf-8")
    pasta = rec.projeto("AE")
    env = {"BSPA_CASA": str(casa), "BSPA_SEM_MEDIDOR": "1"}
    rc, out = rec.rodar("cotas", "--pasta", pasta, "--sem-real", extra=env)
    l = next((x for x in out.splitlines() if x.strip().startswith("claude")), "")
    confere("Claude 100% na semana, com a hora da volta, fonte 'limite registrado pelo Claude Code'", "100" in l and "semana" in l
            and "limite registrado pelo Claude Code" in l, l or out[-500:])
    linha["quotaLimits"]["resetsAt"] = int(time.time()) - 60
    (proj / "conversa.jsonl").write_text(json.dumps(linha) + "\n", encoding="utf-8")
    rc, out = rec.rodar("cotas", "--pasta", pasta, "--sem-real", extra=env)
    l = next((x for x in out.splitlines() if x.strip().startswith("claude")), "")
    confere("limite que já renovou: volta a 'considerado disponível'", "considerado disponível" in l, l or out[-500:])
    linha["quotaLimits"].update(status="allowed", resetsAt=int(time.time()) + 3600)
    (proj / "conversa.jsonl").write_text(json.dumps(linha) + "\n", encoding="utf-8")
    rc, out = rec.rodar("cotas", "--pasta", pasta, "--sem-real", extra=env)
    l = next((x for x in out.splitlines() if x.strip().startswith("claude")), "")
    confere("status que não é 'rejected' não vira leitura", "considerado disponível" in l, l or out[-500:])


def main():
    t1_fim_da_equipe()
    t2_devolver()
    t3_extensao_vscode()
    t4_limite_registrado()
    total = len(falhas)
    print(f"\n{'TUDO CERTO' if not total else f'{total} FALHA(S)'}")
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main())
