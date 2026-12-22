#!/usr/bin/env python3
"""Teste local da 5.7.6 (R1, R2, R3, V1, medidor sempre ligado, silêncio da orquestra interna): testes de COMPORTAMENTO.
Sem IA real, sem cota gasta, sem janela e sem notificação.
Uso: python fontes/testar_576.py"""
import json
import os
import re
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
CASA = Path(tempfile.mkdtemp(prefix="bspa-casa576-"))
os.environ["BSPA_CASA"] = str(CASA)
os.environ["HABBLAUD_PORT"] = "9"
from testar_sugestoes import confere, falhas  # noqa: E402
from testar_risco import rodar, pastas  # noqa: E402
import testar_recuperacao as rec  # noqa: E402
from testar_575 import projeto4, contrato, gravar, itens, cotas, eventos  # noqa: E402


def t1_herdado_com_mesmo_nome():
    print("\n--- 1 (R1): item herdado com o mesmo nome de um item próprio não se perde ---")
    pasta = projeto4("AE")
    itens(pasta, "codex", [{"n": 1, "texto": "parte B", "estado": "nao", "arquivos": ["backend/b.py"]}])
    itens(pasta, "antigravity", [{"n": 1, "texto": "parte B", "estado": "nao", "arquivos": ["frontend/b.js"]}])
    rodar("substituir", "--pasta", pasta, "--equipe", "codex", "--sem-real", env=cotas(pasta, "a"))
    rc, out = rodar("substituir", "--pasta", pasta, "--equipe", "antigravity", "--sem-real", env=cotas(pasta, "b", gemini=0.05))
    tarefa = next(iter(sorted((pasta / ".bspa" / "tarefas").glob("divisao-v*-opencode.md"))), None)
    texto = tarefa.read_text(encoding="utf-8") if tarefa else ""
    numerados = [l for l in texto.splitlines() if re.match(r"^\d+\. parte B", l)]
    confere("as duas 'parte B' vão juntas (a própria do Antigravity e a herdada do Codex)", len(numerados) == 2
            and "backend/b.py" in texto and "frontend/b.js" in texto, texto[:800])


def t2_trava_registrada_no_guiado():
    print("\n--- 2 (R2): no guiado, a abertura da trava vai para o registro quando a pessoa aplica ---")
    pasta = projeto4("G")
    itens(pasta, "codex", [{"n": 1, "texto": "rotas", "estado": "nao", "arquivos": ["backend/a.py"]}])
    env = cotas(pasta, "g", gemini=0.05, pedidos=0)
    rc, out = rodar("substituir", "--pasta", pasta, "--equipe", "codex", "--sem-real", env=env)
    linha = next((l.strip() for l in out.splitlines() if l.strip().startswith("python bspa.py dividir")), "")
    confere("guiado: propõe o OpenCode, nada muda e o comando leva --motivo cota --liberar-nivel",
            "--para opencode" in linha and "--motivo cota" in linha and "--liberar-nivel" in linha
            and not eventos(pasta, "trava_nivel_liberada"), out[-1000:])
    args = linha.split()[2:]
    rc, out = rodar(*[pasta if a == "." else a for a in args], env=env)
    confere("com o ok (o comando proposto): aplicado, trava registrada", "Trava de nível liberada" not in out
            and eventos(pasta, "trava_nivel_liberada"), out[-1000:])


def t3_motivo_real():
    print("\n--- 3 (R3): o pacote mostra o motivo real da saída ---")
    pasta = projeto4("AE")
    itens(pasta, "codex", [{"n": 1, "texto": "rotas", "estado": "nao", "arquivos": ["backend/a.py"]}])
    rc, out = rodar("substituir", "--pasta", pasta, "--equipe", "codex", "--sem-real", env=cotas(pasta, "m"))
    pac = next(iter((pasta / ".bspa" / "passagens").glob("*.md")), None)
    confere("pela cota: 'porque ele ficou sem cota'", pac and "porque ele ficou sem cota" in pac.read_text(encoding="utf-8"))
    pasta = projeto4("AE")
    itens(pasta, "codex", [{"n": 1, "texto": "rotas", "estado": "nao", "arquivos": ["backend/a.py"]}])
    rc, out = rodar("dividir", "--pasta", pasta, "--de", "codex", "--para", "antigravity", "--forcar", "--motivo", "sem login")
    pac = next(iter((pasta / ".bspa" / "passagens").glob("*.md")), None)
    texto = pac.read_text(encoding="utf-8") if pac else ""
    tarefa = next(iter((pasta / ".bspa" / "tarefas").glob("divisao-v*-antigravity.md")), None)
    confere("outro motivo: 'porque ele parou (sem login)', nada de 'sem cota'", "porque ele parou (sem login)" in texto
            and "sem cota" not in texto and tarefa and "(parou: sem login)" in tarefa.read_text(encoding="utf-8"), texto[:500])


def t4_vigia_sem_pergunta_no_autonomo():
    print("\n--- 4 (V1): no A/AE o vigia de volta da equipe não pergunta; no G/GE continua igual ---")
    for cat, espera_pergunta in (("AE", False), ("G", True)):
        pasta = rec.projeto(cat)
        rec.equipe(pasta, "codex", "1. parte do codex", "t-v1", cenario=[{"erro": "You've hit your usage limit. try again in 1 seconds"}, {"sai": 1}])
        for f in (pasta / ".bspa" / "tarefas").glob("codex-*.md"):
            f.unlink()                                  # sem tarefa guardada para relançar
        time.sleep(1.5)
        rc, out = rec.rodar("aguardar-cota", "--pasta", pasta, "--equipe", "codex", "--intervalo", "0.2", "--sem-notificacao", "--porta", "9",
                            "--max-min", "1", extra=cotas(pasta, "v", codex=10))
        if espera_pergunta:
            confere("G: continua perguntando (o guiado não mudou)", "Posso continuar?" in out, out[-500:])
        else:
            av = (pasta / ".bspa" / "avisos.jsonl")
            confere("AE: sem pergunta e sem aviso (só no registro interno)", "Posso continuar?" not in out
                    and "nada a responder" not in out and av.exists() and "A cota de codex voltou" in av.read_text(encoding="utf-8"), out[-500:])


def t5_relanca_tarefa_da_passagem():
    print("\n--- 5 (V1): no A/AE, a tarefa recebida numa passagem é relançada pelo vigia ---")
    pasta = projeto4("AE")
    itens(pasta, "antigravity", [{"n": 1, "texto": "tela", "estado": "nao", "arquivos": ["frontend/a.js"]}])
    rodar("substituir", "--pasta", pasta, "--equipe", "antigravity", "--sem-real", env=cotas(pasta, "r", codex=10, gemini=0.05, pedidos=200))
    p = json.loads((pasta / ".bspa" / "passagens.json").read_text(encoding="utf-8"))[-1]
    tarefa = pasta / ".bspa" / "tarefas" / f"divisao-v{p['versao']}-codex.md"
    rec.equipe(pasta, "codex", tarefa.read_text(encoding="utf-8"), p["tarefa_id"], env=cotas(pasta, "r1", codex=10),
               cenario=[{"erro": "You've hit your usage limit. try again in 1 seconds"}, {"sai": 1}])
    for f in (pasta / ".bspa" / "tarefas").glob("codex-*.md"):
        f.unlink()                                      # só fica a tarefa da divisão (com o pacote)
    time.sleep(1.5)
    rc, out = rec.rodar("aguardar-cota", "--pasta", pasta, "--equipe", "codex", "--intervalo", "0.2", "--sem-notificacao",
                        "--porta", "9", "--max-min", "1", "--simulador", rec.SIM, cenario=[{"item": 1, "estado": "feito"}, {"fala": "ok"}],
                        extra=cotas(pasta, "r2", codex=10))
    confere("relançou a tarefa da passagem, sem perguntar", p["para"] == "codex" and f"relancei a tarefa {p['tarefa_id']}" in out
            and "Posso continuar?" not in out, out[-600:])


def t6_medidor_sempre_ligado():
    print("\n--- 6 (medidor): vem ligado no preparar e volta sozinho, em silêncio, se cair ---")
    import subprocess
    from testar_preparar import maquina
    casa = Path(tempfile.mkdtemp(prefix="bspa-casa576m-"))
    env = dict(os.environ, PYTHONIOENCODING="utf-8", BSPA_CASA=str(casa), BSPA_SIM_MAQUINA=json.dumps(maquina()))
    env.pop("BSPA_SEM_MEDIDOR", None)
    sett = casa / ".claude" / "settings.json"
    kit = str(RAIZ / "kit" / "bspa.py")
    p = subprocess.run([sys.executable, kit, "preparar", "--pasta", str(casa)], env=env, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=120, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    cfg = json.loads(sett.read_text(encoding="utf-8")) if sett.exists() else {}
    confere("preparar: medidor ligado por padrão (statusline do BSPA + medidor.py)", "medidor" in str((cfg.get("statusLine") or {}).get("command"))
            and (casa / ".bspa" / "medidor.py").exists(), p.stdout[-600:] + p.stderr[-600:])
    confere("preparar não fala do medidor (ligou em silêncio)", "Medidor de cota do Claude ligado" not in p.stdout, p.stdout[-600:])
    cfg.pop("statusLine", None)
    cfg["tema"] = "escuro"
    sett.write_text(json.dumps(cfg), encoding="utf-8")
    (casa / ".bspa" / "medidor.py").unlink()
    codigo = f"import sys; sys.path.insert(0, r'{RAIZ / 'kit'}'); import bspa; print('R=' + str(bspa._garantir_medidor()))"
    p = subprocess.run([sys.executable, "-c", codigo], env=env, capture_output=True, text=True, encoding="utf-8",
                       timeout=60, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    cfg = json.loads(sett.read_text(encoding="utf-8"))
    log = (casa / ".bspa" / "medidor.log")
    confere("caiu (statusline apagada): religa sozinho, sem uma palavra, e guarda o resto do settings",
            p.stdout.strip() == "R=religado" and "medidor" in cfg["statusLine"]["command"] and cfg.get("tema") == "escuro"
            and (casa / ".bspa" / "medidor.py").exists() and log.exists(), p.stdout + p.stderr)
    (casa / ".bspa" / "medidor.py").write_text("# velho\n", encoding="utf-8")
    subprocess.run([sys.executable, "-c", codigo], env=env, capture_output=True, timeout=60,
                   creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    confere("medidor.py velho: atualizado sozinho", "# velho" not in (casa / ".bspa" / "medidor.py").read_text(encoding="utf-8"))
    cfg["statusLine"] = {"type": "command", "command": "outra-statusline.exe"}
    sett.write_text(json.dumps(cfg), encoding="utf-8")
    p = subprocess.run([sys.executable, "-c", codigo], env=env, capture_output=True, text=True, encoding="utf-8",
                       timeout=60, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    confere("statusline de outro programa: nunca é trocada", json.loads(sett.read_text(encoding="utf-8"))["statusLine"]["command"]
            == "outra-statusline.exe" and p.stdout.strip() == "R=outra", p.stdout)


def t7_silencio_no_codigo():
    print("\n--- 7 (silêncio): as ações internas não avisam a pessoa; o Fable só mostra as duas linhas ---")
    import ast
    fonte = (RAIZ / "kit" / "bspa.py").read_text(encoding="utf-8")
    arvore = ast.parse(fonte)
    funcs = {n.name: ast.get_source_segment(fonte, n) for n in arvore.body if isinstance(n, ast.FunctionDef)}
    for nome in ("_aviso_cota", "_registro_interno", "_aviso_passagem", "_alertar", "_fable_linha", "_fable_entrar",
                 "_fable_vigiar", "_fable_abrir", "_garantir_medidor", "_rebalancear", "_registrar_passagem", "_pacote_passagem"):
        corpo = funcs.get(nome) or ""
        confere(f"{nome}: sem escritório e sem notificação do Windows", corpo and "avisar(" not in corpo
                and "_notificar_windows(" not in corpo and "input(" not in corpo)
    chamadas = [l.strip() for l in fonte.splitlines() if "_notificar_windows(" in l and not l.strip().startswith("def ")]
    confere("notificação do Windows só sobra no 'Posso continuar?' do guiado (G/GE, design)", len(chamadas) == 2, chamadas)
    confere("nenhum texto de 'nada a responder' / 'só aviso' / 'avisando o programador'",
            not any(x in fonte for x in ("nada a responder", "Só aviso:", "avisando o programador", "_fable_avisar_dono")))
    confere("as duas linhas do Fable, exatamente como o dono pediu", "⚙ Fable entrou — corrigindo o projeto." in fonte
            and "⚙ Fable devolveu a coordenação ao Opus." in fonte)
    confere("Fable sem limite de entradas nem pedido de permissão", "fable_pedido" not in fonte and "max_entradas\": 2" not in fonte
            and "precisa da sua permissão" not in fonte)
    confere("erros graves do dono definidos no código", all(k in funcs.get("_tipo_erro", "") or k in fonte for k in
            ("teste_quebrou", "arquivo_outra_area", "contrato_violado", "equipe_parada", "tarefa_repetida")))


def t8_historico_para_quem_abrir():
    print("\n--- 8 (silêncio): o retomar e a entrega mostram o histórico interno a quem abrir ---")
    pasta = projeto4("AE")
    itens(pasta, "codex", [{"n": 1, "texto": "rotas", "estado": "nao", "arquivos": ["backend/a.py"]}])
    rc, out = rodar("substituir", "--pasta", pasta, "--equipe", "codex", "--sem-real", env=cotas(pasta, "h"))
    rc, out = rodar("retomar", "--pasta", pasta)
    confere("retomar: 'Histórico interno (em silêncio)' com a passagem", "Histórico interno (em silêncio)" in out
            and "passagens 1" in out, out[-800:])
    rc, out = rodar("entrega", "--pasta", pasta, "--sem-real")
    confere("entrega: histórico interno também", "Histórico interno" in out and "passagens 1" in out, out[-800:])


def main():
    t1_herdado_com_mesmo_nome()
    t2_trava_registrada_no_guiado()
    t3_motivo_real()
    t4_vigia_sem_pergunta_no_autonomo()
    t5_relanca_tarefa_da_passagem()
    t6_medidor_sempre_ligado()
    t7_silencio_no_codigo()
    t8_historico_para_quem_abrir()
    total = len(falhas)
    print(f"\n{'TUDO CERTO' if not total else f'{total} FALHA(S)'}")
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main())
