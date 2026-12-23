#!/usr/bin/env python3
"""Teste local da 5.7.3 (correções da terceira auditoria, 23/12): testes de COMPORTAMENTO.
Nenhuma IA real, nenhuma cota gasta, nenhuma janela e nenhuma notificação: cotas de exemplo, escritório falso,
gancho rodado com um 'cotas' de exemplo e as equipes no simulador.
Uso: python fontes/testar_573.py"""
import json
import os
import subprocess
import sys
import tempfile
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
CASA = Path(tempfile.mkdtemp(prefix="bspa-casa573-"))
os.environ["BSPA_CASA"] = str(CASA)
os.environ["HABBLAUD_PORT"] = "9"
from testar_sugestoes import confere, falhas  # noqa: E402
from testar_risco import rodar, cotas_env, pastas  # noqa: E402
import bspa  # noqa: E402

SIM = AQUI / "simulador_ia.py"
GANCHO = RAIZ / "plugin" / "bspa" / "hooks" / "sessao.py"


def projeto(metodo="12", areas=None):
    pasta = Path(tempfile.mkdtemp(prefix="bspa-573-"))
    pastas.append(pasta)
    for d in ("backend", "frontend", "testes", "contratos"):
        (pasta / d).mkdir()
    rodar("contrato", "criar", "--pasta", pasta, "--metodo", metodo, "--categoria", "AE")
    if areas:
        arq = pasta / ".bspa" / "contrato.json"
        c = json.loads(arq.read_text(encoding="utf-8"))
        c["areas"] = areas
        arq.write_text(json.dumps(c, ensure_ascii=False), encoding="utf-8")
    return pasta


def statusline_velha(pasta, pct=34, horas=2):
    """Leitura do Claude feita há 'horas' (velha), com as duas janelas e a hora de renovar."""
    arq = pasta.parent / (pasta.name + "-sl-velha.json")
    s = json.loads((AQUI / "exemplos" / "claude-statusline.json").read_text(encoding="utf-8"))
    s["five_hour"].update(utilization=pct, resets_at=time.time() + 3600)
    s["seven_day"].update(utilization=9, resets_at=time.time() + 5 * 86400)
    s["fetchedAt"] = int((time.time() - horas * 3600) * 1000)
    arq.write_text(json.dumps(s), encoding="utf-8")
    return str(arq)


def t1_retomar_depois_do_interino():
    print("\n--- 1 (M1): depois do interino, o retomar mostra o que falta da equipe E do interino ---")
    pasta = projeto("12", {"claude": ["contratos/"], "antigravity": ["frontend/"], "opencode": ["backend/"]})
    env = cotas_env(pasta, claude=20, codex=10, gemini_resto=0.7)
    cen = [{"item": 1, "estado": "feito", "arquivos": ["frontend/a.js"]}, {"escreve": "frontend/a.js", "texto": "x"}, {"sai": 0}]
    rodar("equipe", "--ia", "antigravity", "--pasta", pasta, "--tarefa", "1. tela A\n2. tela B", "--tarefa-id", "t-ag", "--aqui",
          "--fechar", "--sem-codigo", "--simulador", SIM, env=dict(env, BSPA_SIM_CENARIO=json.dumps(cen)))
    rodar("lider", "interino", "--pasta", pasta, "--aqui", "--fechar", "--sem-codigo", "--simulador", SIM,
          env=dict(env, BSPA_SIM_CENARIO=json.dumps([{"item": 1, "estado": "feito"}, {"fala": "ok"}, {"sai": 0}])))
    rc, out = rodar("retomar", "--pasta", pasta, env=env)
    bloco = out.split("Detalhe da tarefa t-ag:")[-1].split("Detalhe da tarefa interino")[0] if "Detalhe da tarefa t-ag:" in out else ""
    confere("a tarefa da equipe tem o próprio detalhe (item 2 não começado)", "não começado: 2" in bloco, out)
    confere("e o próximo passo de relançar o que falta", "relançar a mesma tarefa só com o que falta" in bloco
            and "--tarefa-id t-ag" in bloco, out)
    confere("o interino também aparece, com o próprio próximo passo", "Detalhe da tarefa interino (líder interino):" in out
            and "relançar o interino" in out, out)


def t2_gancho_coerente():
    print("\n--- 2 (M2): o gancho nunca põe o Claude na lista de 80% nem manda substituir; IA zerada = fora da divisão ---")
    pasta = projeto("12")
    env = cotas_env(pasta, claude=20, codex=100, gemini_resto=0.15)
    env["BSPA_STATUSLINE"] = statusline_velha(pasta)
    e = dict(os.environ, PYTHONIOENCODING="utf-8", **env)
    p = subprocess.run([sys.executable, str(GANCHO)], input=json.dumps({"cwd": str(pasta)}), capture_output=True, text=True,
                       encoding="utf-8", env=e, timeout=90, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    ctx = json.loads(p.stdout or "{}").get("hookSpecificOutput", {}).get("additionalContext", "")
    fim = ctx.split("O que fazer:")[-1]
    confere("Claude velho fora da lista de 80% e sem 'substituir'", "claude" not in fim.lower().split("use /bspa")[0].replace("bspa", "")
            and "substitui" not in fim, fim)
    confere("Antigravity 85%: atenção, em 90% sai da divisão", "antigravity 85" in fim and "em 90% ela sai da divisão" in fim, fim)
    pasta2 = projeto("08")
    env2 = cotas_env(pasta2, claude=20, codex=100, gemini_resto=0.9)
    p = subprocess.run([sys.executable, str(GANCHO)], input=json.dumps({"cwd": str(pasta2)}), capture_output=True, text=True,
                       encoding="utf-8", env=dict(os.environ, PYTHONIOENCODING="utf-8", **env2), timeout=90,
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    ctx = json.loads(p.stdout or "{}").get("hookSpecificOutput", {}).get("additionalContext", "")
    fim = ctx.split("O que fazer:")[-1]
    confere("Codex 100% na 08: 'Fora da divisão agora (0% do trabalho)', sem substituir",
            "Fora da divisão agora (0% do trabalho" in fim and "codex" in fim and "substitui" not in fim, fim)
    env3 = cotas_env(pasta2, claude=88, codex=10, gemini_resto=0.9)
    p = subprocess.run([sys.executable, str(GANCHO)], input=json.dumps({"cwd": str(pasta2)}), capture_output=True, text=True,
                       encoding="utf-8", env=dict(os.environ, PYTHONIOENCODING="utf-8", **env3), timeout=90,
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    fim = json.loads(p.stdout or "{}").get("hookSpecificOutput", {}).get("additionalContext", "").split("O que fazer:")[-1]
    confere("Claude com leitura REAL de 88%: lembra a pausa do líder (nunca 'substituir')",
            "A sua própria cota (líder) está em 88" in fim and "substitui" not in fim, fim)


def t3_cotas_e_alertas():
    print("\n--- 3 (M3, M4): cotas e alertas coerentes com o pilar e com a IA fora ---")
    pasta = projeto("08")
    env = cotas_env(pasta, claude=20, codex=100, gemini_resto=0.9)
    env["BSPA_STATUSLINE"] = statusline_velha(pasta, pct=95)
    rc, out = rodar("cotas", "--pasta", pasta, "--sem-rebalancear", env=env)
    linha_c = next((l for l in out.splitlines() if l.strip().startswith("claude")), "")
    confere("cotas: Claude velho = 'sem leitura atual (considerado disponível)', sem VELHA/cautela",
            "considerado disponível" in linha_c and "VELHA" not in linha_c and "ignorada" in linha_c, out)
    linha_x = next((l for l in out.splitlines() if l.strip().startswith("codex")), "")
    confere("cotas: Codex 100% marcado 'FORA DA DIVISÃO (0% do trabalho)'", "FORA DA DIVISÃO" in linha_x, out)
    alertas = (pasta / ".bspa" / "alertas.jsonl").read_text(encoding="utf-8") if (pasta / ".bspa" / "alertas.jsonl").exists() else ""
    confere("alerta do Codex: 'fica FORA da divisão', nunca 'substituir'", "fica FORA da divisão (0% do trabalho)" in alertas
            and "substituir" not in alertas, alertas)
    confere("leitura velha do Claude (95%) não gera alerta", '"ia": "claude"' not in alertas, alertas)
    rc, out = rodar("equipe", "--ia", "codex", "--pasta", pasta, "--tarefa", "1. api", "--tarefa-id", "t-cx", "--aqui", "--fechar",
                    "--sem-codigo", "--simulador", SIM, env=env)
    confere("equipe Codex zerada: não lança, 'fica FORA da divisão' e manda dividir (sem 'substituir')",
            rc == 1 and "fica FORA da divisão" in out and "dividir --pasta . --de codex" in out and "substituir" not in out, out[-500:])


def t4_renova():
    print("\n--- 4 (M5): a linha 'Renova' não usa a leitura ignorada do Claude ---")
    pasta = projeto("03")
    env = cotas_env(pasta, claude=20, codex=10, gemini_resto=0.9)
    env["BSPA_STATUSLINE"] = statusline_velha(pasta)
    rc, out = rodar("risco", "--pasta", pasta, "--metodo", "03", "--peso", "leve", "--sem-real", env=env)
    renova = next((l for l in out.splitlines() if l.startswith("Renova:")), "")
    confere("Renova: Claude 'sem leitura atual (considerado disponível)'", "Claude sem leitura atual (considerado disponível)" in renova, out)


def t5_medidor_antigo():
    print("\n--- 5 (M6): o medidor antigo (5.7.1) é atualizado sozinho ---")
    casa = CASA / "med"
    (casa / ".bspa").mkdir(parents=True)
    (casa / ".claude").mkdir()
    med = casa / ".bspa" / "medidor.py"
    med.write_text("# medidor da 5.7.1\nprint('BSPA')\n", encoding="utf-8")
    (casa / ".claude" / "settings.json").write_text(json.dumps({"statusLine": {"type": "command", "command": f'python "{med}" bspa'}}),
                                                     encoding="utf-8")
    antes = os.environ["BSPA_CASA"]
    os.environ["BSPA_CASA"] = str(casa)
    try:
        estado = bspa._estado_medidor()
    finally:
        os.environ["BSPA_CASA"] = antes
    confere("estado 'ok' e o script do BSPA trocado pelo novo (por conta)", estado == "ok" and med.read_text(encoding="utf-8") == bspa.MEDIDOR_PY)


def t6_apresentacao_sem_login():
    print("\n--- 6 (M7): a apresentação não mostra IA sem login como disponível ---")
    casa = CASA / "login"
    (casa / ".bspa").mkdir(parents=True)
    estados = {"codex": ["aviso", "Codex: sem login"], "antigravity": ["ok", "ok"], "opencode": ["ok", "ok"]}
    (casa / ".bspa" / "maquina.json").write_text(json.dumps({"data": "2026-12-23 10:00", "resultado": "pronto", "estados": estados}),
                                                 encoding="utf-8")
    antes = os.environ["BSPA_CASA"]
    os.environ["BSPA_CASA"] = str(casa)
    try:
        sem = bspa._ias_sem_login()
    finally:
        os.environ["BSPA_CASA"] = antes
    confere("_ias_sem_login lê a última checagem (Codex sem login)", sem == {"codex"}, str(sem))
    pasta = projeto("08")
    (pasta / ".bspa" / "apresentacao.json").write_text(json.dumps({"nome": "Teste"}), encoding="utf-8")
    env = dict(cotas_env(pasta, claude=20, codex=10, gemini_resto=0.9), BSPA_CASA=str(casa))
    rc, out = rodar("apresentar", "--pasta", pasta, "--metodo", "08", "--peso", "medio", "--sem-real", "--mostrar-ficha", env=env)
    f = json.loads(out[out.index("{"):]) if "{" in out else {}
    g = {x["ia"]: x for x in f.get("gasto", [])}
    confere("ficha: Codex sem login = 'fora agora'", "fora agora" in g.get("Codex", {}).get("disponivel_txt", ""), str(g))


def t7_rebalancear_sem_leitura():
    print("\n--- 7 (M8): no rebalanceamento, outra IA sem leitura não recebe às cegas ---")
    pasta = projeto("12", {"claude": ["contratos/"], "antigravity": ["frontend/"], "opencode": ["backend/"]})
    env = cotas_env(pasta, claude=10, codex=0, gemini_resto=0.95)
    rodar("risco", "--pasta", pasta, "--metodo", "12", "--peso", "medio", "--sem-real", env=env)
    itens = [{"n": 1, "texto": "a", "estado": "feito", "arquivos": ["backend/a.py"]},
             {"n": 2, "texto": "b", "estado": "nao", "arquivos": ["backend/b.py"]}]
    (pasta / ".bspa" / "itens-opencode.json").write_text(json.dumps({"equipe": "opencode", "itens": itens}), encoding="utf-8")
    hora = bspa._hora()
    contrato = json.loads((pasta / ".bspa" / "contrato.json").read_text(encoding="utf-8"))
    med = {"claude": bspa._medida("claude", [{"pct": 10, "janela": "5h", "volta": None}], "t", hora),
           "antigravity": bspa._medida("antigravity", [], "sem leitura"),
           "opencode": dict(bspa._medida("opencode", [], "t"), uso={"pedidos": 240, "limitado": False, "volta": None}),
           "codex": bspa._medida("codex", [], "t")}
    feitos = bspa._rebalancear(pasta, contrato, med, aplicar=False)
    texto = " ".join(feitos)
    confere("Antigravity sem leitura não recebe itens (só quem tem leitura ou o Claude)", "antigravity:" not in texto.lower()
            and "Antigravity" not in texto.split("para")[-1] if texto else True, texto)


def t8_opencode_teto():
    print("\n--- 8 (M9): o OpenCode grátis não fica com fatia grande demais ---")
    hora = bspa._hora()
    from datetime import datetime, timedelta, timezone
    _am = datetime.now(timezone(timedelta(hours=-3))) + timedelta(days=1)  # sempre no futuro (data fixa vencia)
    v18, v19 = _am.isoformat(timespec="seconds"), (_am + timedelta(hours=1)).isoformat(timespec="seconds")
    med = {"claude": bspa._medida("claude", [{"pct": 20, "janela": "5h", "volta": v18}], "t", hora),
           "codex": bspa._medida("codex", [], "t"),
           "antigravity": bspa._medida("antigravity", [{"pct": 95, "janela": "5h", "volta": v19}], "t", hora),
           "opencode": dict(bspa._medida("opencode", [], "t"), uso={"pedidos": 20, "limitado": False, "volta": None})}
    av = bspa._avaliar_risco(None, "12", "medio", medidas=med)
    fat = bspa._fatias(av)
    linha = bspa._linha_fatias(fat)
    confere("Antigravity fora: o OpenCode é limitado pela estimativa do limite grátis (não 70%)",
            fat["opencode"]["fatia"] < 70 and fat["antigravity"]["fatia"] == 0, linha)
    confere("com aviso claro e a soma em 100%", "limitado a" in linha and "estimativa do limite grátis" in linha
            and sum(v["fatia"] for v in fat.values()) == 100, linha)
    confere("o Claude diz que faz o resto com a própria equipe", "o que as outras não aguentam" in linha, linha)


def t9_readme():
    print("\n--- 9 (M10): a regra antiga do Claude no README está marcada como mudada ---")
    pt = (RAIZ / "README.pt-BR.md").read_text(encoding="utf-8")
    en = (RAIZ / "README.md").read_text(encoding="utf-8")
    confere("README pt e en: 'Mudou na 5.7.2' / 'Changed in 5.7.2'", "Mudou na 5.7.2" in pt and "Changed in 5.7.2" in en)


def main():
    t1_retomar_depois_do_interino()
    t2_gancho_coerente()
    t3_cotas_e_alertas()
    t4_renova()
    t5_medidor_antigo()
    t6_apresentacao_sem_login()
    t7_rebalancear_sem_leitura()
    t8_opencode_teto()
    t9_readme()
    total = len(falhas)
    print(f"\n{'TUDO CERTO' if not total else f'{total} FALHA(S)'}")
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main())
