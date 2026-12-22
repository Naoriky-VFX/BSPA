#!/usr/bin/env python3
"""Teste local da 5.7.0: divisão do trabalho pela cota (risco --metodo NN) e rebalanceamento automático (cotas e
rebalancear). Sem IA real, sem cota: as cotas vêm dos exemplos (statusline, rollout do Codex, agy usage, banco do
OpenCode). Nada abre janela nem notificação.
Uso: python fontes/testar_divisao.py"""
import json
import os
import re
import shutil
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
os.environ["BSPA_SEM_NOTIFICACAO"] = "1"   # testes: nenhuma notificação do Windows de verdade
os.environ["BSPA_SEM_FABLE_AUTO"] = "1"  # 5.7.7: o checar automático do Fable só onde o teste pede (com Claude falso)
from testar_sugestoes import confere, eventos, falhas  # noqa: E402
from testar_risco import rodar, projeto, cotas_env, pastas  # noqa: E402

LINHA = re.compile(r"Divisão do trabalho pela cota: (.*)")


def fatias_da_saida(out):
    m = LINHA.search(out)
    if not m:
        return {}
    return {nome: int(pct) for nome, pct in re.findall(r"(Claude|Codex|Antigravity|OpenCode) (\d+)%", m.group(1).split(" (")[0])}


def montar(cat, codex_inicio=10):
    """Projeto 08 com contrato, a divisão gravada pelo risco e o Codex com 4 itens (1 feito, 1 pela metade, 2 não começados)."""
    pasta = projeto(cat)
    for nome in ("a", "b", "c", "d"):
        (pasta / "backend" / f"{nome}.py").write_text("# x\n", encoding="utf-8")
    env = cotas_env(pasta, claude=10, codex=codex_inicio, gemini_resto=0.9)
    rodar("risco", "--pasta", pasta, "--metodo", "08", "--peso", "medio", "--categoria", cat, "--sem-real", env=env)
    itens = [{"n": 1, "texto": "rotas de login", "estado": "feito", "arquivos": ["backend/a.py"]},
             {"n": 2, "texto": "cadastro de imóveis", "estado": "metade", "arquivos": ["backend/b.py"]},
             {"n": 3, "texto": "busca", "estado": "nao", "arquivos": ["backend/c.py"]},
             {"n": 4, "texto": "relatórios", "estado": "nao", "arquivos": ["backend/d.py"]}]
    (pasta / ".bspa" / "itens-codex.json").write_text(json.dumps({"equipe": "codex", "itens": itens}, ensure_ascii=False), encoding="utf-8")
    return pasta


def t1_divisao_inicial():
    print("\n--- 1: no começo, a fatia de cada IA em % pela cota livre e pelo gasto estimado ---")
    pasta = projeto()
    env = cotas_env(pasta, claude=10, codex=10, gemini_resto=0.9)
    rc, out = rodar("risco", "--pasta", pasta, "--metodo", "08", "--peso", "medio", "--sem-real", env=env)
    f = fatias_da_saida(out)
    confere("cota de sobra em todas: as três aparecem e somam 100%", set(f) == {"Claude", "Codex", "Antigravity"}
            and sum(f.values()) == 100, out[-500:])
    fat = json.loads((pasta / ".bspa" / "fatias.json").read_text(encoding="utf-8"))
    confere("grava .bspa/fatias.json com a cota do começo e o gasto previsto de cada IA",
            fat["metodo"] == "08" and fat["ias"]["codex"]["inicio"] == 10.0 and fat["ias"]["codex"]["gasto"] == [2.5, 7.5], str(fat)[:300])
    env = cotas_env(pasta, claude=10, codex=86, gemini_resto=0.9)
    rc, out = rodar("risco", "--pasta", pasta, "--metodo", "08", "--peso", "medio", "--sem-real", env=env)
    g = fatias_da_saida(out)
    confere("Codex com pouca cota (86%): fatia menor e o motivo em palavras", g.get("Codex", 99) < f["Codex"]
            and g["Codex"] < g["Antigravity"] and "Codex está com pouca cota (14% livre na janela de 5 h): fica com as partes menores e rápidas" in out, out[-500:])
    confere("quem tem mais cota fica com as partes grandes", "Antigravity tem folga (90% livre na semana): fica com as partes grandes" in out, out[-500:])
    env = cotas_env(pasta, claude=10, codex=10, gemini_resto=0.9, pedidos=10, erro_ms=3_600_000)
    rc, out = rodar("risco", "--pasta", pasta, "--metodo", "12", "--peso", "medio", "--sem-real", env=env)
    h = fatias_da_saida(out)
    confere("12 com o OpenCode no limite grátis: OpenCode 0% e Claude + Antigravity ficam com tudo",
            h.get("OpenCode") == 0 and h.get("Claude", 0) + h.get("Antigravity", 0) == 100, out[-500:])
    rc, out = rodar("risco", "--pasta", pasta, "--metodo", "03", "--peso", "medio", "--sem-real", env=env)
    confere("uma IA só (03): nada muda, sem linha de divisão", "Divisão do trabalho" not in out, out[-300:])
    rc, out = rodar("risco", "--pasta", pasta, "--metodo", "08", "--peso", "medio", "--sem-real", env=dict(env, BSPA_LANG="en"))
    confere("inglês: 'Work split by quota'", "Work split by quota: Claude" in out, out[-300:])


def t2_rebalanceia_no_autonomo():
    print("\n--- 2: autônomo (AE): o Codex gasta mais rápido que o previsto e o cotas rebalanceia sozinho ---")
    pasta = montar("AE")
    env = cotas_env(pasta, claude=10, codex=75, gemini_resto=0.9)
    rc, out = rodar("cotas", "--pasta", pasta, "--sem-real", env=env)
    confere("avisa REBALANCEADO com o motivo (gastou x, previsto y)", "REBALANCEADO (autônomo): o Codex gastou" in out
            and "não chega ao fim da parte dela" in out, out[-700:])
    c = json.loads((pasta / ".bspa" / "contrato.json").read_text(encoding="utf-8"))
    recebidos = [a for eq in ("claude", "antigravity") for a in c["areas"][eq] if a.startswith("backend/")]
    confere("os itens NÃO começados (c, d) saíram do Codex; o feito e o pela metade ficam com ele",
            sorted(recebidos) == ["backend/c.py", "backend/d.py"]
            # 5.7.1: a área do Codex continua a pasta, só com a exclusão do que saiu (não vira lista fixa de arquivos)
            and sorted(c["areas"]["codex"]) == ["!backend/c.py", "!backend/d.py", "backend/"], str(c["areas"]))
    confere("só vai para IAs da metodologia (o OpenCode da pasta não recebe)", c["areas"]["opencode"] == ["testes/"], str(c["areas"]))
    rc, conf = rodar("contrato", "conferir", "--pasta", pasta)
    confere("o contrato continua sem sobreposição", "sobreposição" not in conf, conf[-400:])
    it = json.loads((pasta / ".bspa" / "itens-codex.json").read_text(encoding="utf-8"))["itens"]
    confere("o arquivo de itens do Codex fica só com o que ele já começou", [i["n"] for i in it] == [1, 2], str(it))
    tarefas = list((pasta / ".bspa" / "tarefas").glob("rebalanceio-v*-*.md"))
    confere("quem recebe ganha a tarefa pronta em .bspa/tarefas/", tarefas and any("busca" in t.read_text(encoding="utf-8")
                                                                                     or "relatórios" in t.read_text(encoding="utf-8") for t in tarefas), str(tarefas))
    ev = [e for e in eventos(pasta) if e["evento"] == "rebalanceou"]
    confere("registra o evento 'rebalanceou' (de, cota, usado, previsto)", len(ev) == 1 and ev[0]["de"] == "codex"
            and ev[0]["cota"] == 75.0 and ev[0]["usado"] == 65.0, str(ev))
    rc, out = rodar("cotas", "--pasta", pasta, "--sem-real", env=env)
    confere("não fica em loop: a mesma checagem de novo não rebalanceia", "REBALANCE" not in out
            and len([e for e in eventos(pasta) if e["evento"] == "rebalanceou"]) == 1, out[-300:])


def t3_propoe_no_guiado():
    print("\n--- 3: guiado (G): só propõe; aplica com o ok; anti-loop com margem ---")
    pasta = montar("G")
    env = cotas_env(pasta, claude=10, codex=75, gemini_resto=0.9)
    antes = (pasta / ".bspa" / "contrato.json").read_text(encoding="utf-8")
    rc, out = rodar("cotas", "--pasta", pasta, "--sem-real", env=env)
    confere("propõe e mostra o comando para aplicar; o contrato não muda", "REBALANCEAR (proposta, modo guiado)" in out
            and "bspa.py rebalancear --pasta . --aplicar" in out
            and (pasta / ".bspa" / "contrato.json").read_text(encoding="utf-8") == antes, out[-500:])
    rodar("cotas", "--pasta", pasta, "--sem-real", env=env)
    env2 = cotas_env(pasta, claude=10, codex=80, gemini_resto=0.9)
    rodar("cotas", "--pasta", pasta, "--sem-real", env=env2)
    n = len([e for e in eventos(pasta) if e["evento"] == "rebalanceio_proposto"])
    confere("não repete a proposta: nem na mesma cota, nem 5 pontos acima (margem de 10)", n == 1, str(n))
    env3 = cotas_env(pasta, claude=10, codex=86, gemini_resto=0.9)
    rc, out = rodar("cotas", "--pasta", pasta, "--sem-real", env=env3)
    confere("11 pontos acima da última proposta: propõe de novo", "REBALANCEAR (proposta" in out, out[-300:])
    rc, out = rodar("rebalancear", "--pasta", pasta, "--aplicar", "--sem-real", env=env3)
    confere("com o ok da pessoa (--aplicar): aplica", "REBALANCEADO" in out and
            len([e for e in eventos(pasta) if e["evento"] == "rebalanceou"]) == 1, out[-400:])


def t4_dentro_do_previsto():
    print("\n--- 4: dentro do previsto (com margem): nada muda ---")
    pasta = montar("AE")
    env = cotas_env(pasta, claude=10, codex=18, gemini_resto=0.9)
    rc, out = rodar("rebalancear", "--pasta", pasta, "--sem-real", env=env)
    confere("Codex 8 pontos acima do começo (margem 10): 'dentro do previsto'", rc == 0 and "dentro do previsto" in out
            and not [e for e in eventos(pasta) if e["evento"] in ("rebalanceou", "rebalanceio_proposto")], out)
    rc, out = rodar("cotas", "--pasta", pasta, "--sem-real", "--sem-rebalancear", env=cotas_env(pasta, claude=10, codex=75, gemini_resto=0.9))
    confere("cotas --sem-rebalancear só mede", "REBALANCE" not in out, out[-300:])
    vazio = projeto("AE")
    rc, out = rodar("rebalancear", "--pasta", vazio, "--sem-real", env=env)
    confere("sem divisão gravada: explica e não muda nada (código 1)", rc == 1 and "nada a rebalancear" in out, out)


def t5_skill_ligado():
    print("\n--- 5: o SKILL manda o Opus informar a divisão e seguir o rebalanceamento (pt e en) ---")
    raiz = AQUI.parent
    sk = (raiz / "plugin" / "bspa" / "skills" / "bspa" / "SKILL.md").read_text(encoding="utf-8")
    confere("pt: informar a divisão antes de começar, áreas pelas porcentagens e o rebalanceamento no cotas",
            "Informe essa linha à pessoa antes de começar" in sk and "seguindo as porcentagens da divisão pela cota" in sk
            and "bspa.py rebalancear --pasta . --aplicar" in sk, "")
    confere("en: the same", "Tell the person this line before starting" in sk and "following the percentages of the split by quota" in sk, "")


def main():
    try:
        for t in (t1_divisao_inicial, t2_rebalanceia_no_autonomo, t3_propoe_no_guiado, t4_dentro_do_previsto, t5_skill_ligado):
            t()
    finally:
        for p in pastas:
            shutil.rmtree(p, ignore_errors=True)
            shutil.rmtree(p.parent / (p.name + "-ex"), ignore_errors=True)
    print("\nRESULTADO: " + ("tudo passou" if not falhas else f"{len(falhas)} falha(s): " + "; ".join(falhas)))
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(main())
