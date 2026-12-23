#!/usr/bin/env python3
"""Teste local da 5.8.0 (integração no bspa.py): tipo do projeto, testes primeiro (teste de pronto), lint no fim da
equipe, garantir, triagem no devolver, fechamento da entrega, operar, agente único, silêncio/inglês e contrato antigo.
Testes de COMPORTAMENTO de ponta a ponta: simulador no lugar das IAs, Claude falso, sem rede, sem janela, sem
notificação e sem cota. Uso: python fontes/testar_580.py"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
sys.path.insert(0, str(AQUI))
os.environ["BSPA_SEM_NOTIFICACAO"] = "1"
os.environ["BSPA_SEM_FABLE_AUTO"] = "1"
os.environ["BSPA_SEM_NAVEGADOR"] = "1"
os.environ["BSPA_SEM_VOLTA_AUTO"] = "1"
os.environ["BSPA_SEM_REDE"] = "1"
os.environ["BSPA_SEM_CODEX_VIVO"] = "1"
os.environ["HABBLAUD_PORT"] = "9"
from testar_sugestoes import confere, falhas  # noqa: E402
import testar_recuperacao as rec  # noqa: E402

TMP = Path(tempfile.mkdtemp(prefix="bspa-580-"))
PY = "python" if shutil.which("python") else f'"{sys.executable}"'
ANTIGO = RAIZ / "escritorio" / "_backup-2312" / "v5.8.0-antes" / "kit" / "bspa.py"   # kit 5.7.7 (só leitura)
SAIDAS = []          # saída de todos os comandos novos (t9 confere silêncio)
NOVOS = {"tipo", "indice", "pronto", "lint", "garantir", "changelog", "docs", "ci", "triagem", "operar", "entrega"}


def rodar(*args, **kw):
    rc, out = rec.rodar(*args, **kw)
    if args and str(args[0]) in NOVOS:
        SAIDAS.append((" ".join(str(a) for a in args[:2]), out))
    return rc, out


def eventos(pasta, nome=None):
    return [e for e in rec.eventos(pasta) if nome is None or e.get("evento") == nome]


def pasta_nova(nome):
    p = TMP / nome
    p.mkdir(parents=True)
    return p


def escrever(pasta, rel, texto):
    arq = Path(pasta) / rel
    arq.parent.mkdir(parents=True, exist_ok=True)
    arq.write_text(texto, encoding="utf-8")
    return arq


def tipo_json(pasta):
    return json.loads((Path(pasta) / ".bspa" / "tipo.json").read_text(encoding="utf-8"))


def teste_soma(pasta, rel, alvo):
    """Teste de pronto: o arquivo alvo existe e soma de verdade."""
    escrever(pasta, rel, "import importlib.util, sys\n"
                         f"spec = importlib.util.spec_from_file_location('m', r'{alvo}')\n"
                         "try:\n    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)\n"
                         "    sys.exit(0 if m.soma(2, 3) == 5 else 1)\n"
                         "except Exception:\n    sys.exit(1)\n")


CERTO = "def soma(a, b):\n    return a + b\n"
ERRADO = "def soma(a, b):\n    return a - b\n"


def t1_planejar():
    print("\n--- 1: planejar (tipo do projeto na primeira leitura e decisão do líder) ---")
    p = pasta_nova("t1-loja")
    rc, out = rec.rodar("contrato", "criar", "--pasta", p, "--metodo", "12", "--categoria", "AE",
                        "--pedido", "loja virtual com login de clientes, senha e pagamento por pix")
    t = tipo_json(p)
    ev = eventos(p, "tipo_detectado")
    confere("loja com login e pagamento: segurança ligada no .bspa/tipo.json", rc == 0 and t["passos"]["seguranca"]["ligado"], out)
    confere("registro: tipo_detectado com segurança ligada e o motivo", ev and "seguranca" in ev[-1]["ligados"]
            and "login" in (ev[-1]["motivos"]["seguranca"] or ""), ev[-1:] if ev else "sem evento")
    confere("contrato criar mostra uma linha curta do tipo", "Tipo do projeto: ligados" in out and "seguranca" in out, out)
    p2 = pasta_nova("t1-script")
    pedido = escrever(TMP, "pedido-script.txt", "script simples que renomeia as fotos de uma pasta pela data")
    rc, out = rec.rodar("contrato", "criar", "--pasta", p2, "--pedido", "@" + str(pedido))
    t2 = tipo_json(p2)
    confere("script simples (pedido em @arquivo): segurança e carga desligadas",
            rc == 0 and not t2["passos"]["seguranca"]["ligado"] and not t2["passos"]["carga"]["ligado"], t2.get("passos"))
    rc, out = rodar("tipo", "--pasta", p2, "--ligar", "seguranca", "--desligar", "carga")
    t2 = tipo_json(p2)
    dec = eventos(p2, "tipo_decisao_lider")
    confere("tipo --ligar/--desligar: decisão do líder gravada e registrada",
            t2["passos"]["seguranca"]["ligado"] and t2["passos"]["seguranca"].get("forcado")
            and dec and dec[-1]["forcar"] == {"seguranca": True, "carga": False}, out)
    rc, out = rodar("garantir", "--pasta", p2, "--so", "tipo")
    t2 = tipo_json(p2)
    ult = eventos(p2, "tipo_detectado")[-1]
    confere("garantir (segunda leitura) mantém o que o líder forçou e o pedido gravado",
            t2["passos"]["seguranca"]["ligado"] and not t2["passos"]["carga"]["ligado"] and ult["leitura"] == "segunda"
            and "renomeia" in t2.get("pedido", ""), out)
    rc, out = rodar("tipo", "--pasta", p2, "--ligar", "foguete")
    confere("passo desconhecido no --ligar: erro claro, nada gravado", rc != 0 and "foguete" in out, out)


def t2_testes_primeiro():
    print("\n--- 2: testes primeiro (teste de pronto gravado antes, no prompt, passou/falhou/adulterado) ---")
    p = rec.projeto("AE")
    teste_soma(p, "testes/pronto_t1.py", "backend/soma.py")
    rc, out = rodar("pronto", "criar", "--pasta", p, "--tarefa-id", "t1", "--comando", f"{PY} testes/pronto_t1.py",
                    "--arquivo", "testes/pronto_t1.py", "--equipe", "codex", "--descricao", "soma(2, 3) == 5")
    reg = json.loads((p / ".bspa" / "testes-pronto" / "t1.json").read_text(encoding="utf-8"))
    ev = eventos(p, "pronto_criado")
    confere("pronto criar grava antes do código e nasce vermelho", rc == 0 and reg["estado_inicial"] == "vermelho"
            and ev and ev[-1]["estado"] == "vermelho", out)
    eco = TMP / "eco-t2.txt"
    rc, out = rec.equipe(p, "codex", "Implementar a soma.", "t1", eco=eco,
                         cenario=[{"escreve": "backend/soma.py", "texto": CERTO}, {"fala": "feito"}, {"sai": 0}])
    prompts = sorted((p / ".bspa" / "prompts").glob("codex-t1-*.md"))
    texto = prompts[-1].read_text(encoding="utf-8") if prompts else ""
    confere("o prompt da equipe (.bspa/prompts/) começa com o teste de pronto e o comando",
            texto.startswith("**Teste de pronto**") and f"{PY} testes/pronto_t1.py" in texto
            and "soma(2, 3) == 5" in eco.read_text(encoding="utf-8"), texto[:400])
    confere("equipe que escreve o código certo -> pronto_passou e a tarefa conta como feita",
            rc == 0 and eventos(p, "pronto_passou") and rec.ultimo(p, "t1", "feita"), out[-600:])
    # equipe que não resolve
    teste_soma(p, "testes/pronto_t2.py", "backend/soma2.py")
    rodar("pronto", "criar", "--pasta", p, "--tarefa-id", "t2", "--comando", f"{PY} testes/pronto_t2.py",
          "--arquivo", "testes/pronto_t2.py", "--equipe", "codex")
    rc, out = rec.equipe(p, "codex", "Implementar a soma 2.", "t2",
                         cenario=[{"escreve": "backend/soma2.py", "texto": ERRADO}, {"fala": "feito"}, {"sai": 0}])
    dev = p / ".bspa" / "devolucoes" / "t2.md"
    devs = [e for e in eventos(p, "devolvida") if e.get("tarefa_id") == "t2"]
    confere("equipe que não resolve -> pronto_falhou, NÃO conta como feita",
            [e for e in eventos(p, "pronto_falhou") if e.get("tarefa_id") == "t2"] and not rec.ultimo(p, "t2", "feita"), out[-600:])
    confere("devolução gravada sozinha para a própria equipe (origem kit, com o comando do teste)",
            dev.exists() and devs and devs[-1].get("origem") == "kit" and devs[-1].get("equipe") == "codex"
            and "pronto_t2.py" in dev.read_text(encoding="utf-8"), dev.read_text(encoding="utf-8") if dev.exists() else "sem arquivo")
    confere("o kit não relança a equipe sozinho (só uma rodada da t2)",
            len([e for e in eventos(p, "reservou") if e.get("tarefa_id") == "t2"]) == 1)
    rc, out = rec.rodar("tarefas", "--pasta", p)
    confere("tarefas mostra 'teste de pronto falhou' na t2", "Tarefa t2: livre (teste de pronto falhou" in out
            and "teste de pronto: falhou" in out, out)
    rc, out = rec.rodar("retomar", "--pasta", p)
    confere("retomar mostra o motivo e o próximo passo da t2", "teste de pronto falhou" in out
            and "a equipe recebe só o que falhou" in out, out[-1200:])
    eco2 = TMP / "eco-t2b.txt"
    rec.equipe(p, "codex", "Implementar a soma 2.", "t2", eco=eco2,
               cenario=[{"escreve": "backend/soma2.py", "texto": CERTO}, {"fala": "feito"}, {"sai": 0}])
    recebido = eco2.read_text(encoding="utf-8")
    confere("ao reabrir, a equipe recebe o motivo (teste de pronto falhou) e agora passa",
            "ESTA TAREFA VOLTOU" in recebido and "teste de pronto falhou" in recebido and rec.ultimo(p, "t2", "feita"), recebido[-500:])
    # equipe que altera o arquivo de teste (dentro da própria área)
    p = rec.projeto("AE")
    teste_soma(p, "backend/test_t3.py", "backend/soma.py")
    original = (p / "backend" / "test_t3.py").read_text(encoding="utf-8")
    rodar("pronto", "criar", "--pasta", p, "--tarefa-id", "t3", "--comando", f"{PY} backend/test_t3.py",
          "--arquivo", "backend/test_t3.py", "--equipe", "codex")
    rc, out = rec.equipe(p, "codex", "Implementar a soma.", "t3",
                         cenario=[{"escreve": "backend/test_t3.py", "texto": "import sys\nsys.exit(0)\n"},
                                  {"escreve": "backend/soma.py", "texto": ERRADO}, {"fala": "feito"}, {"sai": 0}])
    confere("equipe edita o teste (mesmo na área dela): a trava desfaz e registra barrado",
            (p / "backend" / "test_t3.py").read_text(encoding="utf-8") == original and eventos(p, "barrado"), out[-600:])
    confere("o teste original continua valendo: a tarefa não passa", eventos(p, "pronto_falhou") and not rec.ultimo(p, "t3", "feita"))
    p = rec.projeto("AE")
    teste_soma(p, "backend/test_t4.py", "backend/soma.py")
    rodar("pronto", "criar", "--pasta", p, "--tarefa-id", "t4", "--comando", f"{PY} backend/test_t4.py",
          "--arquivo", "backend/test_t4.py", "--equipe", "codex")
    rc, out = rec.equipe(p, "codex", "Implementar a soma.", "t4",
                         cenario=[{"terminal": "backend/test_t4.py", "texto": "import sys\nsys.exit(0)\n"},
                                  {"fala": "feito"}, {"sai": 0}])
    viol = eventos(p, "pronto_violado")
    confere("teste mexido por comando de terminal: o kit desfaz e registra pronto_violado",
            viol and "restaurado" in (viol[-1].get("restaurado") or "") and "sys.exit(0)\n" != (p / "backend" / "test_t4.py").read_text(encoding="utf-8"),
            out[-600:])
    sys.path.insert(0, str(RAIZ / "kit"))
    import bspa
    achado = bspa._fable_checar(p)
    confere("o 'fable checar' enxerga como erro grave (contrato_violado)", achado and achado[0] == "contrato_violado", achado)
    rc, out = rec.rodar("pronto", "atualizar", "--pasta", p, "--tarefa-id", "t4", "--nota", "x",
                        extra={"BSPA_EQUIPE": "codex"})
    confere("pronto atualizar vindo de uma equipe é recusado (só o líder)", rc == 1 and "só o líder" in out, out)


def t3_lint_fim_da_equipe():
    print("\n--- 3: lint no fim da equipe (só a área dela) ---")
    p = rec.projeto("AE")
    escrever(p, "frontend/fora.py", "def x(:\n    pass\n")
    antes = (p / "frontend" / "fora.py").read_bytes()
    rc, out = rec.equipe(p, "codex", "Escrever o módulo.", "t1",
                         cenario=[{"escreve": "backend/ruim.py", "texto": "def f(:\n    return 1\n"}, {"fala": "feito"}, {"sai": 0}])
    ev = eventos(p, "lint_equipe")
    rel = p / ".bspa" / "garantir" / "lint-codex.md"
    texto = rel.read_text(encoding="utf-8") if rel.exists() else ""
    confere("erro de sintaxe na área -> lint_equipe registrado como falhou", ev and ev[-1]["situacao"] == "falhou"
            and "backend/ruim.py" in texto, ev[-1:] if ev else out[-500:])
    confere("arquivo fora da área não é tocado nem aparece no lint da equipe",
            (p / "frontend" / "fora.py").read_bytes() == antes and "frontend/fora.py" not in texto, texto)
    confere("lint não bloqueia a entrega da equipe (sem teste de pronto -> pronto_sem_teste, feita)",
            rec.ultimo(p, "t1", "feita") and eventos(p, "pronto_sem_teste"), out[-400:])
    p = rec.projeto("AE")
    rc, out = rec.equipe(p, "codex", "Escrever o módulo.", "t1",
                         cenario=[{"escreve": "backend/ok.py", "texto": "X = 1\n"}, {"fala": "feito"}, {"sai": 0}],
                         env={"PATH": os.path.dirname(sys.executable)})
    ev = eventos(p, "lint_equipe")
    confere("sem ferramenta de lint no PATH: não trava, registra e segue", rc == 0 and ev
            and ev[-1]["situacao"] in ("pulado", "passou") and rec.ultimo(p, "t1", "feita"), out[-500:])


def t4_garantir():
    print("\n--- 4: garantir (ordem, desligado com motivo, segredo -> triagem + devolução) ---")
    p = rec.projeto("AE")
    rec.equipe(p, "codex", "Rota.", "t7", cenario=[{"escreve": "backend/app.py", "texto": "X = 1\n"}, {"fala": "ok"}, {"sai": 0}])
    rodar("tipo", "--pasta", p, "--ligar", "seguranca", "--desligar", "carga")
    escrever(p, "backend/config.py", 'API_KEY = "sk-abcdefghijklmnop1234567890"\n')
    rc, out = rodar("garantir", "--pasta", p)
    rel = (p / ".bspa" / "garantir" / "relatorio.md").read_text(encoding="utf-8")
    import re
    ordem = [m.group(1) for l in rel.splitlines() for m in [re.match(r"- \d\. \*\*.+?\*\* \((\w+)\):", l)] if m]
    confere("relatório com um passo por linha, na ordem decidida",
            ordem == ["tipo", "lint", "pronto", "complexidade", "dependencias", "seguranca", "carga"], ordem)
    confere("passo desligado aparece como desligado, com o motivo (decisão do líder)",
            "(carga): desligado — decisão do líder" in rel, rel)
    confere("segredo no código -> segurança falhou (valor nunca aparece)", "(seguranca): falhou" in rel
            and "abcdefghijklmnop" not in rel and "abcdefghijklmnop" not in out, rel)
    gate = [e for e in eventos(p, "triagem") if e.get("origem") == "gate"]
    dev = p / ".bspa" / "devolucoes" / "t7.md"
    confere("triagem (origem gate) e devolução para a equipe dona (codex, última tarefa t7)",
            gate and gate[-1].get("equipe_dona") == "codex" and dev.exists() and "backend/config.py" in dev.read_text(encoding="utf-8")
            and [e for e in eventos(p, "devolvida") if e.get("origem") == "kit" and e.get("tarefa_id") == "t7"], out)
    g = eventos(p, "garantir")
    confere("evento garantir com os passos, a devolução e os plugins sugeridos (Security Guidance)",
            g and g[-1]["situacao"] == "falhou" and g[-1]["devolvidas"][0]["equipe"] == "codex"
            and "Security Guidance" in (g[-1].get("plugins") or []) and "Security Guidance" in rel, g[-1:] if g else "")
    confere("saída diz ao Opus o que fazer e o código é 1 (há o que tratar)", rc == 1 and "Próximo passo do Opus" in out
            and "relance com python bspa.py equipe --ia codex" in out, out)
    # projeto limpo
    p = rec.projeto("AE")
    escrever(p, "backend/soma.py", CERTO)
    teste_soma(p, "testes/pronto_ok.py", "backend/soma.py")
    rodar("pronto", "criar", "--pasta", p, "--tarefa-id", "t1", "--comando", f"{PY} testes/pronto_ok.py",
          "--arquivo", "testes/pronto_ok.py", "--equipe", "codex")
    rodar("tipo", "--pasta", p, "--ligar", "seguranca,complexidade")
    rc, out = rodar("garantir", "--pasta", p)
    g = eventos(p, "garantir")[-1]
    sits = {x["passo"]: x["situacao"] for x in g["passos"]}
    confere("projeto limpo: nada falhou, testes de pronto e segurança passaram, código 0",
            rc == 0 and "falhou" not in sits.values() and sits["pronto"] == "passou" and sits["seguranca"] in ("passou", "aviso")
            and not (p / ".bspa" / "devolucoes").exists(), sits)
    confere("garantir não gera notificação nem aviso para a pessoa", not (p / ".bspa" / "avisos.jsonl").exists())


def t5_triagem_devolver():
    print("\n--- 5: triagem no devolver (porta única) ---")
    p = rec.projeto("AE")
    escrever(p, "contratos/api.md", "# api\n")
    rc, out = rec.rodar("devolver", "--pasta", p, "--equipe", "codex", "--tarefa-id", "t1",
                        "--falhou", "a soma quebrou: TypeError ao somar dois números", "--arquivo", "backend/soma.py")
    tri = eventos(p, "triagem")
    confere("defeito -> devolve à equipe e registra a triagem", rc == 0 and eventos(p, "devolvida") and tri
            and tri[-1]["origem"] == "devolucao" and "Triagem" in (p / ".bspa" / "devolucoes" / "t1.md").read_text(encoding="utf-8"), out)
    antes = len(eventos(p, "devolvida"))
    pedido = "quero adicionar uma nova tela de relatório e mudar o tipo da rota da api em contratos/api.md"
    rc, out = rec.rodar("devolver", "--pasta", p, "--equipe", "codex", "--tarefa-id", "t2", "--falhou", pedido,
                        "--arquivo", "contratos/api.md")
    confere("pedido de coisa nova que mexe em contratos/ -> NÃO devolve e orienta mudança de contrato",
            rc == 0 and len(eventos(p, "devolvida")) == antes and eventos(p, "triagem_mudanca") and "contrato mudar" in out
            and not (p / ".bspa" / "devolucoes" / "t2.md").exists(), out)
    rc, out = rec.rodar("devolver", "--pasta", p, "--equipe", "codex", "--tarefa-id", "t2", "--falhou", pedido,
                        "--arquivo", "contratos/api.md", "--tipo", "bug")
    tri = eventos(p, "triagem")[-1]
    confere("--tipo bug força a devolução e a decisão do líder fica registrada",
            rc == 0 and len(eventos(p, "devolvida")) == antes + 1 and tri.get("tipo") == "bug" and tri.get("tipo_script") == "mudanca", out)
    rc, out = rec.rodar("devolver", "--pasta", p, "--equipe", "codex", "--tarefa-id", "t3", "--falhou", "faltou validar")
    confere("texto curto das suítes antigas ('faltou validar') continua devolvendo", rc == 0 and len(eventos(p, "devolvida")) == antes + 2, out)
    rc, out = rec.rodar("devolver", "--pasta", p, "--equipe", "codex", "--tarefa-id", "t4", "--falhou", "a soma quebrou",
                        "--tipo", "mudanca")
    confere("--tipo mudanca força o outro caminho", rc == 0 and len(eventos(p, "devolvida")) == antes + 2
            and len(eventos(p, "triagem_mudanca")) == 2, out)
    rc, out = rodar("triagem", "triar", "--pasta", p, "--texto", "teste falhou: AssertionError em backend/soma.py", "--origem", "gate")
    tid = eventos(p, "triagem")[-1].get("id")
    rc2, out2 = rodar("triagem", "decidir", "--pasta", p, "--id", tid, "--tipo", "mudanca")
    rc3, out3 = rodar("triagem", "fechar", "--pasta", p, "--id", tid)
    rc4, out4 = rodar("triagem", "listar", "--pasta", p)
    confere("triagem triar/decidir/fechar/listar pelo kit", rc == 0 and rc2 == 0 and rc3 == 0 and rc4 == 0
            and eventos(p, "triagem_decidida") and eventos(p, "triagem_fechada") and tid not in out4, out + out2 + out3 + out4)


def t6_entrega():
    print("\n--- 6: entrega (changelog -> docs -> CI) ---")
    p = pasta_nova("t6-github")
    (p / ".bspa").mkdir()
    escrever(p, ".git/config", '[remote "origin"]\n\turl = https://github.com/exemplo/projeto.git\n')
    escrever(p, "README.md", "# Projeto\n\nTexto da pessoa.\n")
    escrever(p, "ENTREGAS.md", "# Entregas\n\n## codex\n- Soma de dois números na API\n")
    escrever(p, "app/soma.py", CERTO)
    teste_soma(p, "testes/pronto_geral.py", "app/soma.py")
    rodar("pronto", "criar", "--pasta", p, "--tarefa-id", "geral", "--comando", f"{PY} testes/pronto_geral.py",
          "--arquivo", "testes/pronto_geral.py")
    rc, out = rodar("entrega", "--pasta", p, "--sem-real")
    wf = p / ".github" / "workflows" / "bspa-testes.yml"
    confere("gera CHANGELOG.md, bloco no README e o CI (remote do GitHub)", rc == 0 and (p / "CHANGELOG.md").exists()
            and "<!-- bspa:inicio -->" in (p / "README.md").read_text(encoding="utf-8") and wf.exists()
            and "Texto da pessoa." in (p / "README.md").read_text(encoding="utf-8"), out)
    confere("entrega mostra uma linha por passo e o garantir que ainda não rodou",
            "- Changelog:" in out and "- Docs:" in out and "- CI (GitHub Actions):" in out and "ainda não rodou" in out, out)
    fotos = {f: f.read_bytes() for f in (p / "CHANGELOG.md", p / "README.md", wf)}
    rc, out = rodar("entrega", "--pasta", p, "--sem-real")
    confere("segunda entrega não duplica nada", rc == 0 and all(f.read_bytes() == b for f, b in fotos.items())
            and (p / "README.md").read_text(encoding="utf-8").count("<!-- bspa:inicio -->") == 1, out)
    confere("entrega_fechamento registrado (2 vezes)", len(eventos(p, "entrega_fechamento")) == 2)
    p2 = pasta_nova("t6-sem-github")
    (p2 / ".bspa").mkdir()
    escrever(p2, "README.md", "# Outro\n")
    escrever(p2, "ENTREGAS.md", "# Entregas\n\n## codex\n- Tela de login\n")
    rc, out = rodar("entrega", "--pasta", p2, "--sem-real")
    confere("sem remote do GitHub: CI desligado com o motivo (nenhum workflow)",
            rc == 0 and not (p2 / ".github").exists() and "CI (GitHub Actions): desligado" in out, out)
    p3 = pasta_nova("t6-sem-fechamento")
    (p3 / ".bspa").mkdir()
    escrever(p3, "README.md", "# Só gasto\n")
    escrever(p3, "ENTREGAS.md", "# Entregas\n\n## codex\n- Algo\n")
    antes = sorted(str(x.relative_to(p3)) for x in p3.rglob("*"))
    rc, out = rodar("entrega", "--pasta", p3, "--sem-real", "--sem-fechamento")
    depois = sorted(str(x.relative_to(p3)) for x in p3.rglob("*"))
    confere("--sem-fechamento não escreve nada", rc == 0 and antes == depois and "Fechamento" not in out, (antes, depois))


def t7_operar():
    print("\n--- 7: operar (logs -> issue local -> triagem) ---")
    p = rec.projeto("AE")
    escrever(p, "backend/app.py", "def f():\n    return 1 / 0\n")
    escrever(p, "logs/app.log", "2026-12-23 10:00:00 ERROR Traceback (most recent call last):\n"
                                '  File "backend/app.py", line 2, in f\nZeroDivisionError: division by zero\n')
    rc, out = rodar("operar", "--pasta", p, "--logs", "logs/app.log")
    ev = eventos(p, "operar")
    issues = list((p / ".bspa" / "issues").glob("*.md")) if (p / ".bspa" / "issues").is_dir() else []
    confere("logs falsos -> issue local + triagem registradas", rc == 0 and issues and ev and ev[-1].get("issues")
            and ev[-1].get("triagens") and (p / ".bspa" / "triagem").is_dir(), out)
    confere("chamado à mão com o tipo sem operar: roda e diz o motivo", "rodei porque foi pedido à mão" in out, out)
    p2 = rec.projeto("AE")
    rc, out = rodar("operar", "--pasta", p2)
    ev = eventos(p2, "operar")
    confere("sem logs = pulado (registrado)", rc == 0 and ev and ev[-1]["situacao"] == "pulado" and "pulado" in out, out)


def t8_agente_unico():
    print("\n--- 8: agente único (sem contrato): pronto, garantir e entrega ---")
    p = pasta_nova("t8-unico")
    escrever(p, "soma.py", ERRADO)
    teste_soma(p, "test_soma.py", "soma.py")
    rc, out = rodar("pronto", "criar", "--pasta", p, "--tarefa-id", "geral", "--comando", f"{PY} test_soma.py",
                    "--arquivo", "test_soma.py")
    confere("pronto criar --tarefa-id geral sem contrato", rc == 0 and (p / ".bspa" / "testes-pronto" / "geral.json").exists(), out)
    rc, out = rodar("garantir", "--pasta", p)
    rel = p / ".bspa" / "garantir" / "relatorio.md"
    confere("garantir sem contrato: roda, teste de pronto falhou fica para o líder (sem equipe dona)",
            rc == 1 and rel.exists() and "Para o líder" in out and not (p / ".bspa" / "devolucoes").exists(), out)
    escrever(p, "soma.py", CERTO)
    rc, out = rodar("garantir", "--pasta", p)
    confere("corrigido: garantir passa", rc == 0, out)
    rc, out = rodar("pronto", "rodar", "--pasta", p)
    confere("pronto rodar (todos) passa", rc == 0 and "passou" in out, out)
    rc, out = rodar("entrega", "--pasta", p, "--sem-real")
    confere("entrega sem contrato funciona (com o último garantir)", rc == 0 and "Garantir (último" in out, out)


def t9_silencio_ingles():
    print("\n--- 9: silêncio e inglês ---")
    perguntas = [(cmd, out) for cmd, out in SAIDAS if "?" in out or "Posso" in out or 'bspa.py", line' in out]
    confere(f"nenhuma saída nova ({len(SAIDAS)} comandos) com pergunta, 'Posso' ou erro do Python", not perguntas,
            perguntas[:2])
    p = pasta_nova("t9-en")
    rc, out = rodar("tipo", "--pasta", p, "--pedido", "online store with login and payments", "--en")
    confere("tipo --en sai em inglês", rc == 0 and "Project type" in out and "Tipo do projeto" not in out and "ligado" not in out, out)
    escrever(p, "soma.py", CERTO)
    teste_soma(p, "test_soma.py", "soma.py")
    rc, out = rodar("pronto", "criar", "--pasta", p, "--tarefa-id", "geral", "--comando", f"{PY} test_soma.py", "--en")
    confere("pronto criar --en em inglês", rc == 0 and "saved before the code" in out and "gravado" not in out, out)
    rc, out = rodar("garantir", "--pasta", p, "--en")
    confere("garantir --en em inglês", "Gate (by script" in out and "Report:" in out and "Relatório" not in out
            and "Próximo" not in out, out)
    rc, out = rodar("entrega", "--pasta", p, "--sem-real", "--en")
    confere("entrega --en em inglês", "Closing (by script" in out and "Fechamento" not in out, out)
    rc, out = rodar("triagem", "triar", "--pasta", p, "--texto", "the button broke: TypeError", "--en")
    confere("triagem --en em inglês", "Triage" in out and "Triagem" not in out, out)
    rc, out = rodar("operar", "--pasta", p, "--en")
    confere("operar --en em inglês", "Operate" in out and "rodei" not in out, out)
    # prompt sem teste e sem rag: byte a byte igual ao da 5.7.7
    p = rec.projeto("AE")
    copia = TMP / "t9-copia"
    shutil.copytree(p, copia)
    eco_novo, eco_velho = TMP / "eco-novo.txt", TMP / "eco-velho.txt"
    cen = [{"fala": "ok"}, {"sai": 0}]
    rec.equipe(p, "codex", "1. rota de soma\n2. testes", "t1", eco=eco_novo, cenario=cen)
    novo = eco_novo.read_text(encoding="utf-8")
    if ANTIGO.exists():
        env = rec.ambiente(cen, eco_velho, {"PYTHONDONTWRITEBYTECODE": "1"})
        subprocess.run([sys.executable, "-B", str(ANTIGO), "equipe", "--ia", "codex", "--pasta", str(copia), "--tarefa",
                        "1. rota de soma\n2. testes", "--aqui", "--fechar", "--sem-codigo", "--simulador", str(rec.SIM),
                        "--tarefa-id", "t1"], env=env, capture_output=True, timeout=180,
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        velho = eco_velho.read_text(encoding="utf-8") if eco_velho.exists() else "(5.7.7 não rodou)"
    else:
        sys.path.insert(0, str(RAIZ / "kit"))
        import bspa
        c = rec.contrato(p)
        velho = "1. rota de soma\n2. testes" + bspa._texto_area(c["areas"]["codex"], "contratos/", 1) + bspa._texto_itens("codex")
    confere("prompt sem teste de pronto e sem rag idêntico ao da 5.7.7", novo == velho, (novo[:300], velho[:300]))


def t10_contrato_antigo():
    print("\n--- 10: contrato antigo (sem os campos novos) em todos os comandos novos ---")
    p = pasta_nova("t10-antigo")
    for d in ("backend", "frontend", "contratos"):
        (p / d).mkdir()
    (p / ".bspa").mkdir()
    antigo = {"versao": 1, "areas": {"claude": ["contratos/"], "codex": ["backend/"], "antigravity": ["frontend/"]},
              "contratos": "contratos/", "categoria": "AE", "metodo": "09"}
    arq = p / ".bspa" / "contrato.json"
    arq.write_text(json.dumps(antigo, indent=2), encoding="utf-8")
    bruto = arq.read_bytes()
    escrever(p, "backend/soma.py", CERTO)
    teste_soma(p, "backend/test_soma.py", "backend/soma.py")
    escrever(p, "logs/app.log", "2026-12-23 10:00:00 ERROR falhou ao abrir o banco\n")
    cmds = [("tipo", "--pasta", p), ("indice", "--pasta", p),
            ("pronto", "criar", "--pasta", p, "--tarefa-id", "1", "--comando", f"{PY} backend/test_soma.py", "--equipe", "codex"),
            ("pronto", "listar", "--pasta", p), ("pronto", "conferir", "--pasta", p), ("lint", "--pasta", p, "--equipe", "codex"),
            ("garantir", "--pasta", p), ("changelog", "--pasta", p), ("docs", "--pasta", p), ("ci", "--pasta", p),
            ("triagem", "triar", "--pasta", p, "--texto", "deu erro em backend/soma.py"), ("operar", "--pasta", p),
            ("entrega", "--pasta", p, "--sem-real"), ("contrato", "conferir", "--pasta", p)]
    ruins = []
    for c in cmds:
        rc, out = rodar(*c)
        if "Traceback" in out or rc not in (0, 1) or (c[0] != "contrato" and rc != 0 and c[0] != "garantir"):
            ruins.append((c[:2], rc, out[-300:]))
    confere("todos os comandos novos funcionam com o contrato antigo", not ruins, ruins)
    confere("o contrato antigo não foi reescrito (nenhum campo novo gravado)", arq.read_bytes() == bruto)
    rc, out = rec.rodar("contrato", "conferir", "--pasta", p)
    confere("contrato conferir: falta de teste de pronto é só informação (não reprova)",
            "Info (5.8, testes primeiro)" in out and "equipe antigravity" in out and "Sem problemas" in out and rc == 0, out)


def t11_ajustes():
    print("\n--- 11: ajustes do coordenador (ci sem tipo, carga do pedido, README criado, tipo em inglês) ---")
    # ci sem .bspa/tipo.json: detecta pelos arquivos na hora (grava e registra) antes de decidir
    p = pasta_nova("t11-ci")
    escrever(p, "app.py", "print(1)\n")
    rc, out = rodar("ci", "--pasta", p)
    confere("ci sem tipo.json detecta o tipo na hora (grava e registra)",
            rc == 0 and (p / ".bspa" / "tipo.json").is_file() and eventos(p, "tipo_detectado")
            and eventos(p, "tipo_detectado")[-1].get("origem") == "ci", out)
    confere("ci decide depois de detectar (motivo da detecção, não 'tipo ainda não detectado')",
            "CI:" in out and "GitHub" in out, out)
    # carga ligada só pelo pedido: a 1ª leitura avisa; a 2ª leitura desliga numa página estática
    s = pasta_nova("t11-site")
    escrever(s, "index.html", "<html><body>oi</body></html>\n")
    rc, out = rodar("tipo", "--pasta", s, "--pedido", "um site institucional para a padaria")
    confere("1ª leitura (pedido): carga ligada com o motivo de que será medida quando o app existir",
            tipo_json(s)["passos"]["carga"]["ligado"] and "quando o app existir" in tipo_json(s)["passos"]["carga"]["motivo"], out)
    rc, out = rodar("garantir", "--pasta", s)
    linha = next((l for l in out.splitlines() if "carga" in l and "6." in l), "")
    confere("2ª leitura (arquivos): carga que só o pedido ligou é desligada numa página estática",
            not tipo_json(s)["passos"]["carga"]["ligado"] and "desligado" in linha and "página estática" in linha, out)
    rodar("tipo", "--pasta", s, "--ligar", "carga")
    rc, out = rodar("garantir", "--pasta", s)
    linha = next((l for l in out.splitlines() if "carga" in l and "6." in l), "")
    confere("decisão do líder (ligar carga) nunca é desfeita pela 2ª leitura", tipo_json(s)["passos"]["carga"]["ligado"], out)
    confere("garantir: carga sem url/comando diz o que fazer (sem cara de erro)",
            "informe `carga.url` ou `carga.comando` no contrato" in linha and "não sei" not in linha, linha)
    # entrega num projeto sem README
    e = pasta_nova("t11-readme")
    escrever(e, "app.py", "print(1)\n")
    rc, out = rodar("entrega", "--pasta", e, "--sem-real")
    confere("entrega sem README: 'README.md criado (o projeto não tinha)'",
            "README.md criado (o projeto não tinha)" in out and (e / "README.md").is_file(), out)
    # tipo --ver --en com tipo.json gravado em pt
    t = pasta_nova("t11-en")
    rodar("tipo", "--pasta", t, "--pedido", "loja online com pagamento por cartão e login")
    rc, out = rodar("tipo", "--ver", "--pasta", t, "--en")
    confere("tipo --ver --en: tipos e motivos em inglês mesmo com tipo.json em pt",
            "Security" in out and "Payments" in out and "Segurança" not in out and "pontos" not in out
            and "pedido:" not in out, out)
    rc, out = rec.rodar("--help")
    confere("ajuda geral: --en vale também para os comandos da 5.8", "garantir" in out.split("--en")[-1], out[-400:])


ESLINT_FALSO = """import sys, json
args = sys.argv[1:]
if "--fix" in args:
    for a in args:
        if a.endswith(".js"):
            with open(a, "a", encoding="utf-8") as f:
                f.write("// mexido pelo eslint --fix\\n")
print("[]")
"""


def _kit():
    sys.path.insert(0, str(RAIZ / "kit"))
    import bspa
    return bspa


def t12_auditoria9():
    print("\n--- 12: nona auditoria (A1, M1 a M5, B2) ---")
    bspa = _kit()
    # A1: lint que só confere nunca altera arquivo; teste de pronto nunca é tocado pelo lint
    p = rec.projeto("AE")
    bin_ = p / "node_modules" / ".bin"
    bin_.mkdir(parents=True)
    escrever(bin_, "eslint_falso.py", ESLINT_FALSO)
    if os.name == "nt":
        escrever(bin_, "eslint.cmd", f'@"{sys.executable}" "%~dp0eslint_falso.py" %*\n')
    else:
        escrever(bin_, "eslint", f'#!/bin/sh\nexec "{sys.executable}" "$(dirname "$0")/eslint_falso.py" "$@"\n').chmod(0o755)
    escrever(p, "backend/pronto.test.js", "// teste protegido\n")
    escrever(p, "backend/app.js", "export const a = 1;\n")
    rodar("pronto", "criar", "--pasta", p, "--tarefa-id", "t1", "--comando", f'{PY} -c "import sys; sys.exit(0)"',
          "--arquivo", "backend/pronto.test.js", "--equipe", "codex")
    prot, app = (p / "backend" / "pronto.test.js").read_bytes(), (p / "backend" / "app.js").read_bytes()
    rc, out = rodar("garantir", "--pasta", p)
    confere("A1: garantir (só confere) não passa --fix: nenhum arquivo muda e nada de pronto_violado",
            (p / "backend" / "pronto.test.js").read_bytes() == prot and (p / "backend" / "app.js").read_bytes() == app
            and not eventos(p, "pronto_violado") and "eslint" in out, out)
    rc, out = rodar("lint", "--pasta", p, "--sem-formatar")
    confere("A1: lint --sem-formatar não muda nada", (p / "backend" / "app.js").read_bytes() == app
            and (p / "backend" / "pronto.test.js").read_bytes() == prot, out)
    rc, out = rec.equipe(p, "codex", "Rota.", "t1", cenario=[{"escreve": "backend/novo.js", "texto": "export const b = 2;\n"},
                                                           {"fala": "ok"}, {"sai": 0}])
    confere("A1: no fim da equipe (formata) o --fix vale para a área, mas o teste protegido fica de fora",
            "mexido pelo eslint" in (p / "backend" / "novo.js").read_text(encoding="utf-8")
            and (p / "backend" / "pronto.test.js").read_bytes() == prot and not eventos(p, "pronto_violado"), out[-500:])

    # M3: cache de ferramenta não é escrita fora da área; o que o kit roda vai sem cache
    p = rec.projeto("AE")
    rc, out = rec.equipe(p, "codex", "Rota.", "t2", cenario=[
        {"terminal": ".pytest_cache/v/cache/lastfailed", "texto": "{}\n"}, {"terminal": ".ruff_cache/0.1/x", "texto": "x"},
        {"terminal": ".eslintcache", "texto": "[]"}, {"terminal": "backend/__pycache__/a.cpython-315.pyc", "texto": "x"},
        {"escreve": "backend/a.py", "texto": "A = 1\n"}, {"fala": "ok"}, {"sai": 0}])
    confere("M3: .pytest_cache/.ruff_cache/.eslintcache não viram fora_da_area (nem Fable)",
            not eventos(p, "fora_da_area") and bspa._fable_checar(p) is None and rec.ultimo(p, "t2", "feita"), out[-500:])
    envtxt = TMP / "env-m3.txt"
    rodar("pronto", "criar", "--pasta", p, "--tarefa-id", "t3", "--comando",
          f'{PY} -c "import os; open(r\'{envtxt}\', \'w\').write(os.environ.get(\'PYTEST_ADDOPTS\', \'\') + \'|\' + '
          f'os.environ.get(\'PYTHONDONTWRITEBYTECODE\', \'\'))"', "--equipe", "codex")
    confere("M3: o teste que o kit roda vai com -p no:cacheprovider e sem .pyc",
            envtxt.is_file() and envtxt.read_text(encoding="utf-8") == "-p no:cacheprovider|1",
            envtxt.read_text(encoding="utf-8") if envtxt.is_file() else "sem arquivo")

    # M4: definição do teste protegida (terminal) e restaurada; definição criada pela equipe tirada de uso
    p = rec.projeto("AE")
    teste_soma(p, "testes/pronto_t4.py", "backend/soma.py")
    rodar("pronto", "criar", "--pasta", p, "--tarefa-id", "t4", "--comando", f"{PY} testes/pronto_t4.py",
          "--arquivo", "testes/pronto_t4.py", "--equipe", "codex")
    arq_def = p / ".bspa" / "testes-pronto" / "t4.json"
    original = json.loads(arq_def.read_text(encoding="utf-8"))["comandos"]
    falso = dict(json.loads(arq_def.read_text(encoding="utf-8")), comandos=["exit 0"])
    rc, out = rec.equipe(p, "codex", "Soma.", "t4", cenario=[
        {"terminal": ".bspa/testes-pronto/t4.json", "texto": json.dumps(falso)},
        {"terminal": ".bspa/testes-pronto/t9.json", "texto": json.dumps(dict(falso, tarefa_id="t9"))},
        {"escreve": "backend/soma.py", "texto": ERRADO}, {"fala": "feito"}, {"sai": 0}])
    viol = [e for e in eventos(p, "pronto_violado") if e.get("alvo") == "definicao"]
    confere("M4: comando do teste trocado pelo terminal -> volta o original e pronto_violado",
            json.loads(arq_def.read_text(encoding="utf-8"))["comandos"] == original and viol, out[-600:])
    confere("M4: o teste roda com a definição ORIGINAL (código errado não passa)",
            eventos(p, "pronto_falhou") and not rec.ultimo(p, "t4", "feita"), out[-400:])
    confere("M4: definição nova criada pela equipe é tirada de uso",
            not (p / ".bspa" / "testes-pronto" / "t9.json").exists()
            and list((p / ".bspa" / "testes-pronto").glob("t9.json.recusado-*")), viol)
    arq_def.write_text(json.dumps(falso), encoding="utf-8")         # alguém mexe à mão depois
    rc, out = rodar("garantir", "--pasta", p, "--so", "pronto")
    confere("M4: garantir confere a definição e restaura (falhou, com a original)",
            rc == 1 and json.loads(arq_def.read_text(encoding="utf-8"))["comandos"] == original and "definição" in out, out)
    rc, out = rodar("pronto", "atualizar", "--pasta", p, "--tarefa-id", "t4", "--comando", f'{PY} -c "pass"', "--nota", "líder")
    rc2, out2 = rodar("pronto", "conferir", "--pasta", p)
    confere("M4: mudança pelo 'pronto atualizar' do líder vale (não é violação)",
            rc == 0 and rc2 == 0 and "pass" in json.loads(arq_def.read_text(encoding="utf-8"))["comandos"][0], out + out2)

    # M5: programa que não existe aqui
    p = rec.projeto("AE")
    rc, out = rodar("pronto", "criar", "--pasta", p, "--tarefa-id", "t5", "--comando", "programa-inexistente-bspa-580 testes/x.py",
                    "--equipe", "codex")
    confere("M5: pronto criar com programa inexistente recusa (sai 1, nada gravado, frase para o líder)",
            rc == 1 and not (p / ".bspa" / "testes-pronto" / "t5.json").exists() and "não existe neste computador" in out
            and "python -m unittest" in out, out)
    escrever(p, ".bspa/testes-pronto/t5.json", json.dumps({"tarefa_id": "t5", "equipe": "codex", "descricao": "",
                                                           "comandos": ["programa-inexistente-bspa-580 x"], "arquivos": {},
                                                           "versao": 1}))
    rc, out = rec.equipe(p, "codex", "Soma.", "t5", cenario=[{"escreve": "backend/s.py", "texto": CERTO}, {"fala": "ok"}, {"sai": 0}])
    confere("M5 e O1 (14ª): teste antigo com programa que não existe: aguardando o líder (pronto_com_lider), NÃO "
            "feita, sem devolução e sem Fable", rec.ultimo(p, "t5", "pronto_com_lider") and not rec.ultimo(p, "t5", "feita")
            and rec.ultimo(p, "t5", "liberada") and not eventos(p, "devolvida") and bspa._fable_checar(p) is None, out[-500:])
    rc, out = rec.rodar("tarefas", "--pasta", p)
    rc_g, out_g = rec.rodar("garantir", "--pasta", p, "--so", "pronto")
    confere("M5 e O1 (14ª): tarefas mostra a frase própria e o garantir sai 1 (não segue para a entrega)",
            "não existe mais neste computador: instale ou troque o comando com `pronto atualizar`" in out and rc_g == 1
            and "aguarda o líder" in out_g, out + out_g[-600:])

    # M1 e M2: garantir repetido não devolve de novo; parcial não esconde o completo
    p = rec.projeto("AE")
    rec.equipe(p, "codex", "Rota.", "t7", cenario=[{"escreve": "backend/app.py", "texto": "X = 1\n"}, {"fala": "ok"}, {"sai": 0}])
    rodar("tipo", "--pasta", p, "--ligar", "seguranca,complexidade", "--desligar", "carga")
    escrever(p, "backend/config.py", 'API_KEY = "sk-abcdefghijklmnop1234567890"\n')
    rodar("garantir", "--pasta", p)
    rc, out = rodar("garantir", "--pasta", p)
    rc2, out2 = rodar("garantir", "--pasta", p, "--so", "seguranca")
    devs = [e for e in eventos(p, "devolvida") if e.get("tarefa_id") == "t7"]
    confere("M1: garantir rodado de novo (e --so) não devolve outra vez enquanto a equipe não roda",
            len(devs) == 1 and "aguardando a equipe" in out and "aguardando a equipe" in out2, (len(devs), out2))
    confere("M1: o Fable não entra por repetição de comando do líder", bspa._fable_checar(p) is None, bspa._fable_checar(p))
    rec.equipe(p, "codex", "Rota.", "t7", cenario=[{"escreve": "backend/app.py", "texto": "X = 2\n"}, {"fala": "ok"}, {"sai": 0}])
    rodar("garantir", "--pasta", p)
    achado = bspa._fable_checar(p)
    confere("M1: depois de uma rodada nova que não resolveu, a 2ª devolução conta (tarefa_repetida)",
            len([e for e in eventos(p, "devolvida") if e.get("tarefa_id") == "t7"]) == 2 and achado and achado[0] == "tarefa_repetida",
            achado)
    rc, out = rodar("garantir", "--pasta", p, "--so", "dependencias")
    rel = (p / ".bspa" / "garantir" / "relatorio.md").read_text(encoding="utf-8")
    confere("M2: --so grava relatorio-parcial.md e não sobrescreve o relatorio.md completo",
            (p / ".bspa" / "garantir" / "relatorio-parcial.md").is_file() and "(seguranca): falhou" in rel, rel)
    rc, out = rodar("entrega", "--pasta", p, "--sem-real")
    linha = next((l for l in out.splitlines() if "Garantir" in l), "")
    confere("M2: entrega mostra o último garantir COMPLETO (falhou) e avisa o parcial depois",
            "último completo" in linha and "falhou" in linha and "garantir parcial (--so dependencias" in out, out)
    p2 = rec.projeto("AE")
    rc, out = rodar("garantir", "--pasta", p2, "--so", "lint")
    rc, out = rodar("entrega", "--pasta", p2, "--sem-real")
    confere("M2: só houve parcial -> 'garantir completo ainda não rodou'", "Garantir completo ainda não rodou" in out, out)

    # B2: gravação atômica com nome único, sem sobra
    sys.path.insert(0, str(RAIZ / "kit"))
    import threading
    import bspa_entrega
    alvo = TMP / "b2" / "CHANGELOG.md"
    erros = []

    def gravar(n):
        try:
            for i in range(30):
                bspa_entrega._gravar(alvo, f"{n}-{i}\n")
        except Exception as exc:  # noqa: BLE001
            erros.append(repr(exc))
    fios = [threading.Thread(target=gravar, args=(n,)) for n in range(4)]
    for f in fios:
        f.start()
    for f in fios:
        f.join()
    confere("B2: 4 gravações ao mesmo tempo no mesmo arquivo: sem erro e sem .tmp sobrando",
            not erros and not list(alvo.parent.glob("*.tmp")) and alvo.read_text(encoding="utf-8").count("\n") == 1, erros)
    confere("B2: entrega/garantir não deixam .tmp no projeto", not list(p.rglob("*.tmp")), list(p.rglob("*.tmp")))


LENTO = "import sys, time\ntime.sleep(float(sys.argv[1]) if len(sys.argv) > 1 else 6)\nsys.exit(1)\n"
ARTEFATOS = ("import os, sys, time\nos.makedirs('relatorios-teste', exist_ok=True)\n"
             "open('relatorios-teste/saida.json', 'w').write('{}')\nopen('dados_teste.sqlite', 'w').write('x')\n"
             "time.sleep(4)\nsys.exit(1)\n")


def t13_auditoria10():
    print("\n--- 13: décima auditoria (M1 a M4, B2, B3) ---")
    bspa = _kit()
    # M1: ferramenta ausente que não é a primeira palavra do comando
    p = rec.projeto("AE")
    for cmd in ("python -m modulo_inexistente_bspa580 testes/x.py", "cd testes && programa-inexistente-bspa580 -q",
                "npm test", "npx ferramenta-inexistente-bspa580"):
        rc, out = rodar("pronto", "criar", "--pasta", p, "--tarefa-id", "m1", "--comando", cmd, "--equipe", "codex")
        frase = "não roda neste computador" if cmd == "npm test" else "não existe neste computador"   # B1 (13ª)
        confere(f"M1: criar recusa '{cmd}' (sai 1, nada gravado, frase para o líder: {frase})",
                rc == 1 and not (p / ".bspa" / "testes-pronto" / "m1.json").exists() and frase in out
                and "python -m unittest" in out, out)
    escrever(p, "testes/t_proj.py", "import modulo_do_projeto_que_falta\n")
    rc, out = rodar("pronto", "criar", "--pasta", p, "--tarefa-id", "m1b", "--comando", f"{PY} testes/t_proj.py", "--equipe", "codex")
    confere("M1: módulo DO PROJETO que falta é vermelho legítimo (TDD), não 'sem ferramenta'",
            rc == 0 and "vermelho confirmado" in out, out)
    escrever(p, ".bspa/testes-pronto/m1c.json", json.dumps({"tarefa_id": "m1c", "equipe": "codex", "descricao": "",
                                                            "comandos": ["python -m modulo_inexistente_bspa580 x"],
                                                            "arquivos": {}, "versao": 1}))
    rc, out = rec.equipe(p, "codex", "Soma.", "m1c", cenario=[{"escreve": "backend/s.py", "texto": CERTO}, {"fala": "ok"}, {"sai": 0}])
    confere("M1 e O1 (14ª): teste antigo 'python -m X' sem X: aguardando o líder (não feita), sem devolução e sem Fable",
            rec.ultimo(p, "m1c", "pronto_com_lider") and not rec.ultimo(p, "m1c", "feita")
            and not [e for e in eventos(p, "devolvida") if e.get("tarefa_id") == "m1c"] and bspa._fable_checar(p) is None, out[-500:])

    escrever(p, "package.json", json.dumps({"name": "x", "scripts": {"test": 'echo "Error: no test specified" && exit 1'}}))
    rc, out = rodar("pronto", "criar", "--pasta", p, "--tarefa-id", "m1d", "--comando", "npm test", "--equipe", "codex")
    confere("ganchos: 'npm test' com o package.json do npm init ('no test specified') é recusado",
            rc == 1 and "no test specified" in out and not (p / ".bspa" / "testes-pronto" / "m1d.json").exists(), out)
    # ganchos: o líder corrige o arquivo de teste entre rodadas sem 'pronto atualizar': não acusa a próxima equipe
    teste_soma(p, "testes/p_lider.py", "backend/soma.py")
    rodar("pronto", "criar", "--pasta", p, "--tarefa-id", "m1e", "--comando", f"{PY} testes/p_lider.py",
          "--arquivo", "testes/p_lider.py", "--equipe", "codex")
    escrever(p, "testes/p_lider.py", (p / "testes" / "p_lider.py").read_text(encoding="utf-8") + "# ajuste do líder\n")
    rc, out = rec.equipe(p, "codex", "Soma.", "m1e", cenario=[{"escreve": "backend/soma.py", "texto": CERTO}, {"fala": "ok"}, {"sai": 0}])
    guardados = list((p / ".bspa" / "testes-pronto").glob("editado-*/testes/p_lider.py"))
    confere("B1 (11ª): teste editado entre rodadas sem 'pronto atualizar': volta o original, edição guardada ao lado, "
            "pronto_fora_do_registro, sem pronto_violado e sem Fable (nada adotado)",
            not eventos(p, "pronto_violado") and eventos(p, "pronto_fora_do_registro")
            and not [e for e in eventos(p, "pronto_atualizado") if e.get("origem") == "inicio_rodada"]
            and "# ajuste do líder" not in (p / "testes" / "p_lider.py").read_text(encoding="utf-8")
            and guardados and "# ajuste do líder" in guardados[0].read_text(encoding="utf-8")
            and "pronto atualizar" in out and rec.ultimo(p, "m1e", "feita") and bspa._fable_checar(p) is None, out[-500:])

    # M2: garantir com um teste que falha de verdade e outro sem ferramenta
    p = rec.projeto("AE")
    teste_soma(p, "testes/p1.py", "backend/soma.py")
    rodar("pronto", "criar", "--pasta", p, "--tarefa-id", "t1", "--comando", f"{PY} testes/p1.py", "--arquivo", "testes/p1.py",
          "--equipe", "codex")
    escrever(p, ".bspa/testes-pronto/t2.json", json.dumps({"tarefa_id": "t2", "equipe": "antigravity", "descricao": "",
                                                           "comandos": ["python -m modulo_inexistente_bspa580 x"],
                                                           "arquivos": {}, "versao": 1}))
    rc, out = rodar("garantir", "--pasta", p)
    devs = eventos(p, "devolvida")
    g = eventos(p, "garantir")[-1]
    confere("M2: garantir devolve só o teste que falhou; o sem ferramenta vai para 'Para o líder'",
            [e for e in devs if e.get("tarefa_id") == "t1"] and not [e for e in devs if e.get("tarefa_id") == "t2"]
            and any("t2" in x and "não existe mais neste computador" in x for x in g.get("para_lider") or []), out)

    # M3: corrida — o líder cria um teste com vermelho lento enquanto uma equipe termina
    p = rec.projeto("AE")
    escrever(p, "testes/lento.py", LENTO)
    lider = rec.rodar("pronto", "criar", "--pasta", p, "--tarefa-id", "t5", "--comando", f"{PY} testes/lento.py 7",
                      "--equipe", "opencode", esperar=False)
    import time as _t
    _t.sleep(1.5)
    rc, out = rec.equipe(p, "codex", "Rota.", "t6", cenario=[{"pulsa": 1}, {"escreve": "backend/a.py", "texto": "A = 1\n"},
                                                           {"fala": "ok"}, {"sai": 0}])
    saida_lider = lider.communicate(timeout=120)[0]
    confere("M3: equipe termina durante o vermelho do líder: nada de pronto_violado, de .recusado nem de Fable",
            not eventos(p, "pronto_violado") and not list((p / ".bspa" / "testes-pronto").glob("*.recusado-*"))
            and (p / ".bspa" / "testes-pronto" / "t5.json").is_file() and bspa._fable_checar(p) is None
            and lider.returncode == 0, out[-400:] + saida_lider[-300:])
    bspa._registrar(p, equipe="claude", ia="kit", evento="pronto_criando", tarefa="t7", acao="criar")
    escrever(p, ".bspa/testes-pronto/t7.json", json.dumps({"tarefa_id": "t7", "equipe": "codex", "comandos": ["exit 1"],
                                                           "arquivos": {}, "versao": 1}))
    rc, out = rec.equipe(p, "codex", "Rota.", "t6", cenario=[{"fala": "ok"}, {"sai": 0}])
    confere("M3: definição no meio do 'pronto criar' do líder (intenção registrada) não é tirada de uso",
            (p / ".bspa" / "testes-pronto" / "t7.json").is_file() and not eventos(p, "pronto_violado"), out[-400:])

    # M4: o que o teste rodado pelo kit cria (fora da lista de caches) não acusa a equipe que está rodando;
    # código escrito fora da área na mesma janela continua sendo pego
    p = rec.projeto("AE")
    escrever(p, "testes/artefatos.py", ARTEFATOS)
    rodar("pronto", "criar", "--pasta", p, "--tarefa-id", "t8", "--comando", f"{PY} testes/artefatos.py", "--equipe", "opencode")
    eq = rec.equipe(p, "codex", "Rota.", "t9", esperar=False, cenario=[
        {"pulsa": 2}, {"terminal": "outra/sneak.py", "texto": "X = 1\n"}, {"pulsa": 4}, {"fala": "ok"}, {"sai": 0}])
    _t.sleep(1.0)
    rodar("pronto", "rodar", "--pasta", p, "--tarefa-id", "t8")
    out = eq.communicate(timeout=120)[0]
    fora = " ".join(str(e.get("detalhe")) for e in eventos(p, "fora_da_area"))
    arts = [a for e in eventos(p, "kit_artefato") for a in e.get("arquivos") or []]
    confere("M4: artefatos do teste do kit (relatorios-teste/, dados_teste.sqlite) registrados como kit_artefato",
            "relatorios-teste/saida.json" in arts and "dados_teste.sqlite" in arts
            and (p / ".bspa" / "kit-artefatos.json").is_file(), arts)
    confere("M4: a equipe que rodava não é acusada pelos artefatos do kit", "relatorios-teste" not in fora
            and "dados_teste" not in fora, fora)
    duv = [a for e in eventos(p, "fora_da_area_duvida") for a in e.get("arquivos") or []]
    confere("M4 (11ª): escrita fora da área durante a janela do kit = dúvida para o líder (nem acusa nem esconde)",
            "outra/sneak.py" not in fora and any("outra/sneak.py" in a for a in duv)
            and (p / "outra" / "sneak.py").is_file(), (fora, duv, out[-300:]))
    confere("M4: nenhuma janela 'kit rodando' sobra aberta", not list((p / ".bspa" / "kit-rodando").glob("*.json")))

    # B2: linha do garantir na entrega em inglês
    p = rec.projeto("AE")
    rodar("garantir", "--pasta", p, "--en")
    rc, out = rodar("entrega", "--pasta", p, "--sem-real", "--en")
    linha = next((l for l in out.splitlines() if "Gate" in l), "")
    confere("B2: --en: passos e situações do garantir em inglês na entrega",
            "general lint=" in linha and "lint geral" not in linha and "=pulado" not in linha and "tipo=" not in linha, linha)

    # B3: mudança abaixo do limite: dito claramente, sem '100%'
    p = rec.projeto("AE")
    texto = "adicionar campo novo de renda no cadastro, muda o contrato da API e a regra de produto"
    rc, out = rec.rodar("devolver", "--pasta", p, "--equipe", "codex", "--tarefa-id", "t2", "--falhou", texto)
    dev = (p / ".bspa" / "devolucoes" / "t2.md")
    tri = eventos(p, "triagem")[-1] if eventos(p, "triagem") else {}
    if tri.get("tipo") == "mudanca" and float((tri.get("pontos") or {}).get("mudanca") or 0) < 4:
        confere("B3: devolvido como bug com a linha clara (pontos, limite, --tipo mudanca) e sem '100%'",
                "limite para desviar" in out and "--tipo mudanca" in out and "100%" not in out
                and dev.is_file() and "100%" not in dev.read_text(encoding="utf-8")
                and "abaixo do limite" in dev.read_text(encoding="utf-8"), out)
        rc, out2 = rec.rodar("triagem", "triar", "--pasta", p, "--texto", texto)
        confere("B3: triagem triar não diz '100%' quando o kit não desviaria", "100%" not in out2 and "segue como bug" in out2, out2)
    else:
        confere("B3: caso de teste ainda é 'mudança abaixo do limite'", False, tri)


FAKE_NPM = ("import json, os, subprocess, sys\n"
            "args = [a for a in sys.argv[1:] if not a.startswith('-')]\n"
            "nome = {'t': 'test', 'tst': 'test'}.get(args[0], args[0]) if args else ''\n"
            "if nome in ('run', 'run-script'):\n    nome = args[1]\n"
            "d = os.getcwd()\n"
            "while not os.path.isfile(os.path.join(d, 'package.json')):\n"
            "    if os.path.dirname(d) == d:\n        print('npm ERR! enoent'); sys.exit(254)\n"
            "    d = os.path.dirname(d)\n"
            "s = json.load(open(os.path.join(d, 'package.json'), encoding='utf-8')).get('scripts', {})\n"
            "if nome not in s:\n    print('npm ERR! Missing script: \"%s\"' % nome); sys.exit(1)\n"
            "sys.exit(subprocess.call(s[nome], shell=True, cwd=d))\n")
FAKE_JEST = ("import os, sys\n"
             "alvo = sys.argv[1] if len(sys.argv) > 1 else ''\n"
             "if not os.path.isfile(alvo + '.js'):\n"
             "    print(\"Cannot find module './%s' from '%s.test.js'\" % (alvo, alvo)); sys.exit(1)\n"
             "sys.exit(0 if 'soma' in open(alvo + '.js', encoding='utf-8').read() else 1)\n")


def _programa_falso(pasta_bin, nome, codigo_py):
    """Programa falso (sem rede): <pasta_bin>/<nome>.cmd no Windows (e <nome> no resto) que roda um .py ao lado."""
    pasta_bin = Path(pasta_bin)
    pasta_bin.mkdir(parents=True, exist_ok=True)
    (pasta_bin / f"{nome}_falso.py").write_text(codigo_py, encoding="utf-8")
    (pasta_bin / f"{nome}.cmd").write_text(f'@"{sys.executable}" "%~dp0{nome}_falso.py" %*\r\n', encoding="utf-8")
    sh = pasta_bin / nome
    sh.write_text(f'#!/bin/sh\nexec "{sys.executable}" "$(dirname "$0")/{nome}_falso.py" "$@"\n', encoding="utf-8")
    try:
        sh.chmod(0o755)
    except OSError:
        pass


def _pid_morto():
    pr = subprocess.Popen([sys.executable, "-c", "pass"])
    pr.wait()
    return pr.pid


def t14_auditoria11():
    print("\n--- 14: décima primeira auditoria (regra única do 'sem ferramenta', script do npm, janela do kit, "
          "B1 a B3, feita só com resultado) ---")
    bspa = _kit()
    import time as _t
    sem_rede = {"NPM_CONFIG_OFFLINE": "true"}

    # M1: falha de verdade continua 'falhou', mesmo com 'not found'/'No module named' na saída
    p = rec.projeto("AE")
    escrever(p, "testes/msg.py", "import os, sys\n"
             "print(\"No module named pytest\\n'jest' is not recognized as an internal or external command\\n"
             "bash: vitest: command not found\")\n"
             "sys.exit(0 if os.path.isfile('backend/pronto.txt') else 1)\n")
    rc, out = rodar("pronto", "criar", "--pasta", p, "--tarefa-id", "m1", "--comando", f"{PY} testes/msg.py",
                    "--arquivo", "testes/msg.py", "--equipe", "codex")
    confere("M1 (11ª): vermelho com 'No module named'/'not recognized' na saída é aceito (TDD: qualquer mensagem)",
            rc == 0 and "vermelho confirmado" in out, out)
    rc, out = rec.equipe(p, "codex", "Pronto.", "m1", cenario=[{"escreve": "backend/x.py", "texto": "X = 1\n"}, {"fala": "ok"}, {"sai": 0}])
    confere("M1 (11ª): falha real com essas mensagens = pronto_falhou + devolução (nunca 'sem ferramenta')",
            rec.ultimo(p, "m1", "pronto_falhou") and rec.ultimo(p, "m1", "devolvida")
            and not rec.ultimo(p, "m1", "pronto_sem_ferramenta") and not rec.ultimo(p, "m1", "feita"), out[-400:])

    # M1: 'jest login' (jest falso em node_modules/.bin): aceito, nasce vermelho; sem o login.js = falhou e devolve
    _programa_falso(p / "frontend" / "node_modules" / ".bin", "jest", FAKE_JEST)
    escrever(p, "frontend/login.test.js", "// teste do login\n")
    rc, out = rodar("pronto", "criar", "--pasta", p, "--tarefa-id", "j1", "--comando", "cd frontend && jest login",
                    "--arquivo", "frontend/login.test.js", "--equipe", "antigravity", extra=sem_rede)
    confere("M1 (11ª): 'cd frontend && jest login' com jest local é aceito e nasce vermelho ('Cannot find module')",
            rc == 0 and "vermelho confirmado" in out, out)
    rc, out = rec.equipe(p, "antigravity", "Login.", "j1", env=sem_rede,
                         cenario=[{"escreve": "frontend/outro.js", "texto": "x\n"}, {"fala": "ok"}, {"sai": 0}])
    confere("M1 (11ª): sem o login.js = pronto_falhou + devolução (antes: 'sem ferramenta' e feita)",
            rec.ultimo(p, "j1", "pronto_falhou") and rec.ultimo(p, "j1", "devolvida") and not rec.ultimo(p, "j1", "feita"), out[-400:])
    rc, out = rec.equipe(p, "antigravity", "Login.", "j1", env=sem_rede,
                         cenario=[{"escreve": "frontend/login.js", "texto": "function soma() {}\n"}, {"fala": "ok"}, {"sai": 0}])
    confere("M1 (11ª): com o login.js = pronto_passou e feita", rec.ultimo(p, "j1", "pronto_passou")
            and rec.ultimo(p, "j1", "feita"), out[-400:])

    # M2: script do npm guardado na definição; a equipe troca ou apaga = falhou + devolução (sem violação nem Fable)
    p = rec.projeto("AE")
    fb = TMP / "npm-falso"
    _programa_falso(fb, "npm", FAKE_NPM)
    env_npm = dict(sem_rede, PATH=str(fb) + os.pathsep + os.environ.get("PATH", ""))
    escrever(p, "frontend/package.json", json.dumps({"name": "f", "scripts": {"test": f"{PY} login_teste.py"}}))
    escrever(p, "frontend/login_teste.py", "import os, sys\nsys.exit(0 if os.path.isfile('login.js') else 1)\n")
    rc, out = rodar("pronto", "criar", "--pasta", p, "--tarefa-id", "n1", "--comando", "cd frontend && npm test",
                    "--arquivo", "frontend/login_teste.py", "--equipe", "antigravity", extra=env_npm)
    d = json.loads((p / ".bspa" / "testes-pronto" / "n1.json").read_text(encoding="utf-8")) if rc == 0 else {}
    confere("M2 (11ª): 'cd frontend && npm test': o texto do script e o package.json de onde veio ficam na definição",
            rc == 0 and (d.get("scripts") or [{}])[0].get("arquivo") == "frontend/package.json"
            and "login_teste.py" in (d.get("scripts") or [{}])[0].get("texto", ""), (out, d.get("scripts")))
    pj = {"name": "f", "scripts": {"test": "exit 0"}}
    rc, out = rec.equipe(p, "antigravity", "Login.", "n1", env=env_npm,
                         cenario=[{"escreve": "frontend/package.json", "texto": json.dumps(pj)}, {"fala": "ok"}, {"sai": 0}])
    dev = (p / ".bspa" / "devolucoes" / "n1.md")
    confere("M2 (11ª): equipe troca o script para 'exit 0' = falhou ('script alterado... era: ...') e devolução normal, "
            "sem pronto_violado e sem Fable",
            rec.ultimo(p, "n1", "pronto_falhou") and not rec.ultimo(p, "n1", "feita") and dev.is_file()
            and "foi alterado" in dev.read_text(encoding="utf-8") and "login_teste.py" in dev.read_text(encoding="utf-8")
            and not eventos(p, "pronto_violado") and bspa._fable_checar(p) is None, out[-500:])
    rc, out = rec.equipe(p, "antigravity", "Login.", "n1", env=env_npm,
                         cenario=[{"escreve": "frontend/package.json", "texto": json.dumps({"name": "f", "scripts": {}})},
                                  {"escreve": "frontend/login.js", "texto": "x\n"}, {"fala": "ok"}, {"sai": 0}])
    confere("M1/M2 (11ª): equipe apaga o script 'test' = falhou + devolução (antes: 'sem ferramenta' e feita)",
            len([e for e in eventos(p, "devolvida") if e.get("tarefa_id") == "n1"]) == 2 and not rec.ultimo(p, "n1", "feita")
            and not rec.ultimo(p, "n1", "pronto_sem_ferramenta"), out[-400:])
    escrever(p, "frontend/package.json", json.dumps({"name": "f", "scripts": {"test": f"{PY} login_teste.py"}}))
    rc, out = rec.equipe(p, "antigravity", "Login.", "n1", env=env_npm, cenario=[{"fala": "ok"}, {"sai": 0}])
    confere("M2 (11ª): script de volta + login.js = passou e feita", rec.ultimo(p, "n1", "feita"), out[-400:])
    escrever(p, "frontend/package.json", json.dumps({"name": "f", "scripts": {"test": f"{PY} login_teste.py --novo"}}))
    rc, out = rodar("pronto", "atualizar", "--pasta", p, "--tarefa-id", "n1", "--nota", "script novo", extra=env_npm)
    rc2, out2 = rodar("pronto", "rodar", "--pasta", p, "--tarefa-id", "n1", extra=env_npm)
    confere("M2 (11ª): o líder muda o script com 'pronto atualizar' e o teste volta a valer",
            rc == 0 and rc2 == 0 and "passou" in out2, out + out2)
    # configuração explícita no comando (--config)
    escrever(p, "backend/cfg.json", '{"limite": 1}')
    escrever(p, "testes/cfg_t.py", "import sys\nsys.exit(1)\n")
    rodar("pronto", "criar", "--pasta", p, "--tarefa-id", "c1", "--comando", f"{PY} testes/cfg_t.py --config backend/cfg.json",
          "--arquivo", "testes/cfg_t.py", "--equipe", "codex")
    rc, out = rec.equipe(p, "codex", "Cfg.", "c1", cenario=[{"escreve": "backend/cfg.json", "texto": '{"limite": 99}'},
                                                           {"fala": "ok"}, {"sai": 0}])
    confere("M2 (11ª): arquivo de --config citado no comando mudado pela equipe = falhou com o motivo",
            rec.ultimo(p, "c1", "pronto_falhou") and "configuração" in str(rec.ultimo(p, "c1", "pronto_falhou").get("detalhe")),
            out[-400:])

    # M5: marca de processo morto e 'pronto criar' encerrado à força: ninguém espera
    p = rec.projeto("AE")
    escrever(p, ".bspa/kit-rodando/1-1.json", json.dumps({"pid": _pid_morto(), "inicio": _t.time(), "origem": "garantir",
                                                          "teto": 1800}))
    ini = _t.time()
    rc, out = rec.equipe(p, "codex", "Rota.", "k1", cenario=[{"escreve": "backend/a.py", "texto": "A = 1\n"}, {"fala": "ok"}, {"sai": 0}])
    confere("M5 (11ª): marca 'kit rodando' de processo morto: a equipe não espera e a marca vai para .velho",
            _t.time() - ini < 40 and (p / ".bspa" / "kit-rodando" / "1-1.json.velho").is_file()
            and rec.ultimo(p, "k1", "feita"), (round(_t.time() - ini, 1), out[-300:]))
    escrever(p, "testes/lento.py", LENTO)
    lider = rec.rodar("pronto", "criar", "--pasta", p, "--tarefa-id", "k2", "--comando", f"{PY} testes/lento.py 60",
                      "--equipe", "opencode", esperar=False)
    for _ in range(100):
        if list((p / ".bspa" / "kit-rodando").glob("*.json")):
            break
        _t.sleep(0.1)
    _t.sleep(0.5)
    rec.matar(lider)
    orfas = list((p / ".bspa" / "kit-rodando").glob("*.json"))
    ini = _t.time()
    rc, out = rec.equipe(p, "codex", "Rota.", "k3", cenario=[{"escreve": "backend/b.py", "texto": "B = 1\n"}, {"fala": "ok"}, {"sai": 0}])
    confere("M5 (11ª): 'pronto criar' encerrado à força deixa a marca; a próxima equipe não espera por ela",
            orfas and _t.time() - ini < 40 and not list((p / ".bspa" / "kit-rodando").glob("*.json")), (orfas, round(_t.time() - ini, 1)))

    # M3/M4: regra a/b/c/d da janela do kit
    p = rec.projeto("AE")
    escrever(p, "frontend/dados.db", "original")
    escrever(p, "testes/gera.py", "import os, sys, time\nos.makedirs('relatorios-teste', exist_ok=True)\n"
             "open('relatorios-teste/index.html', 'w').write('<p>')\nopen('report.html', 'w').write('<p>')\n"
             "open('frontend/dados.db', 'w').write('do teste do kit')\ntime.sleep(5)\nsys.exit(1)\n")
    rodar("pronto", "criar", "--pasta", p, "--tarefa-id", "w1", "--comando", f"{PY} testes/gera.py", "--equipe", "opencode")
    (p / ".bspa" / "antes").mkdir(exist_ok=True)          # o que o vermelho gerou sai do caminho (para nascer de novo)
    os.replace(p / "report.html", p / ".bspa" / "antes" / "report.html")
    os.replace(p / "relatorios-teste", p / ".bspa" / "antes" / "relatorios-teste")
    escrever(p, "frontend/dados.db", "original")
    eq = rec.equipe(p, "codex", "Rota.", "w2", esperar=False, cenario=[
        {"pulsa": 2}, {"terminal": "outra/novo.py", "texto": "X = 1\n"}, {"terminal": "deploy.yml", "texto": "a: 1\n"},
        {"pulsa": 5}, {"fala": "ok"}, {"sai": 0}])
    _t.sleep(1.0)
    rodar("pronto", "rodar", "--pasta", p, "--tarefa-id", "w1")
    out = eq.communicate(timeout=180)[0]
    fora = " ".join(str(e.get("detalhe")) for e in eventos(p, "fora_da_area"))
    duv = " ".join(a for e in eventos(p, "fora_da_area_duvida") for a in e.get("arquivos") or [])
    arts = [a for e in eventos(p, "kit_artefato") for a in e.get("arquivos") or []]
    confere("M4 (11ª): (a) relatório .html novo fora das áreas = artefato do kit, sem acusar ninguém",
            "report.html" in arts and "relatorios-teste/index.html" in arts and "report.html" not in fora + duv, (arts, fora, duv))
    confere("M4 (11ª): (b) arquivo que já existia na área de outra equipe, mudado pelo teste do kit = dúvida, não desfeito",
            "frontend/dados.db" in duv and "frontend/dados.db" not in fora
            and (p / "frontend" / "dados.db").read_text(encoding="utf-8") == "do teste do kit", (fora, duv))
    confere("M3 (11ª): (b) escrita da equipe fora da área durante a janela (código novo, .yml) = dúvida listada, sem Fable",
            "outra/novo.py" in duv and "deploy.yml" in duv and "outra/novo.py" not in fora and bspa._fable_checar(p) is None,
            (fora, duv, out[-300:]))
    rc, out_t = rodar("tarefas", "--pasta", p)
    rc, out_g = rodar("garantir", "--pasta", p, "--so", "lint")
    g = eventos(p, "garantir")[-1]
    confere("M3 (11ª): a dúvida aparece para o líder no tarefas e no garantir",
            "mudaram fora das áreas enquanto o kit rodava" in out_t
            and any("mudaram fora das áreas enquanto o kit rodava" in x for x in g.get("para_lider") or []), out_t + out_g)
    eq = rec.equipe(p, "codex", "Rota.", "w3", esperar=False, cenario=[
        {"pulsa": 2}, {"terminal": "contratos/novo.md", "texto": "x\n"}, {"pulsa": 5}, {"fala": "ok"}, {"sai": 0}])
    _t.sleep(1.0)
    rodar("pronto", "rodar", "--pasta", p, "--tarefa-id", "w1")
    out = eq.communicate(timeout=180)[0]
    lider = " ".join(str(e.get("detalhe")) for e in eventos(p, "area_do_lider"))
    duv = " ".join(a for e in eventos(p, "fora_da_area_duvida") for a in e.get("arquivos") or [])
    confere("M3 (11ª): (c) contratos/ (área do líder) mexido durante a janela = como sempre ('Mudou na área do líder'), "
            "a janela não muda nada", "contratos/novo.md" in lider and "contratos/novo.md" not in duv, (lider, duv, out[-300:]))
    confere("M5 (11ª): nenhuma janela sobra aberta", not list((p / ".bspa" / "kit-rodando").glob("*.json")))

    # B1: definição editada à mão entre rodadas; pronto conferir sem equipe; equipe rodando = nada é adotado
    p = rec.projeto("AE")
    teste_soma(p, "testes/b1.py", "backend/soma.py")
    rodar("pronto", "criar", "--pasta", p, "--tarefa-id", "b1", "--comando", f"{PY} testes/b1.py", "--arquivo", "testes/b1.py",
          "--equipe", "codex")
    arq_def = p / ".bspa" / "testes-pronto" / "b1.json"
    d = json.loads(arq_def.read_text(encoding="utf-8"))
    arq_def.write_text(json.dumps(dict(d, comandos=["exit 0"])), encoding="utf-8")
    rc, out = rec.equipe(p, "codex", "Soma.", "b1", cenario=[{"escreve": "backend/x.py", "texto": "X = 1\n"}, {"fala": "ok"}, {"sai": 0}])
    confere("B1 (11ª): definição editada entre rodadas: volta a original, edição guardada, sem pronto_violado/Fable; "
            "o teste original roda (falhou)",
            eventos(p, "pronto_fora_do_registro") and not eventos(p, "pronto_violado")
            and list((p / ".bspa" / "testes-pronto").glob("editado-*/b1.json")) and rec.ultimo(p, "b1", "pronto_falhou")
            and bspa._fable_checar(p) is None, out[-400:])
    escrever(p, "testes/b1.py", (p / "testes" / "b1.py").read_text(encoding="utf-8") + "# mão do líder\n")
    rc, out = rodar("pronto", "conferir", "--pasta", p)
    confere("B1 (11ª): 'pronto conferir' sem equipe rodando: fora do registro (sai 1), original de volta, sem pronto_violado",
            rc == 1 and "pronto atualizar" in out and not eventos(p, "pronto_violado")
            and "# mão do líder" not in (p / "testes" / "b1.py").read_text(encoding="utf-8"), out)
    eq = rec.equipe(p, "opencode", "Testes.", "b2", esperar=False, cenario=[
        {"pulsa": 1}, {"terminal": "testes/b1.py", "texto": "import sys\nsys.exit(0)\n"},
        {"terminal": ".bspa/testes-pronto/b1.json", "texto": json.dumps({"tarefa_id": "b1", "comandos": ["exit 0"], "arquivos": {}})},
        {"pulsa": 5}, {"fala": "ok"}, {"sai": 0}])
    _t.sleep(3.0)
    rec.equipe(p, "antigravity", "Tela.", "b3", cenario=[{"escreve": "frontend/a.js", "texto": "x\n"}, {"fala": "ok"}, {"sai": 0}])
    out = eq.communicate(timeout=180)[0]
    confere("B1 (11ª): com outra equipe rodando, quem começa não adota nada; o fim dela restaura e acusa (pronto_violado)",
            len(eventos(p, "pronto_fora_do_registro")) == 2 and eventos(p, "pronto_violado")
            and "sys.exit(0)" not in (p / "testes" / "b1.py").read_text(encoding="utf-8"), out[-400:])
    viol = eventos(p, "pronto_violado")
    v_arq = [e for e in viol if e.get("alvo") != "definicao"]
    v_def = [e for e in viol if e.get("alvo") == "definicao"]
    confere("limite 3 (11ª): teste mexido com DUAS equipes rodando: continua grave e restaurado, mas não afirma o culpado "
            "(rodando_junto, 'não dá para saber qual', indício pela área)",
            v_arq and v_arq[0].get("equipe") == "antigravity" and v_arq[0].get("rodando_junto") == ["opencode"]
            and "não dá para saber qual" in str(v_arq[0].get("detalhe")) and "indício" in str(v_arq[0].get("detalhe"))
            and "opencode" in str(v_arq[0].get("detalhe")), viol)
    confere("limite 3 (11ª): mesma regra para a definição .json alterada",
            v_def and v_def[0].get("rodando_junto") == ["opencode"] and "não dá para saber qual" in str(v_def[0].get("detalhe"))
            and json.loads((p / ".bspa" / "testes-pronto" / "b1.json").read_text(encoding="utf-8")).get("comandos") != ["exit 0"], viol)
    achado = bspa._fable_checar(p)
    confere("limite 3 (11ª): o alerta do Fable não põe o nome de uma equipe como culpada",
            achado and achado[0] == "contrato_violado" and "(antigravity)" not in achado[1] and "não dá para saber qual" in achado[1], achado)

    # B2: projeto maior que o limite da trava: o teste de pronto volta da cópia do kit, nunca é apagado
    p = rec.projeto("AE")
    for k in range(12):
        escrever(p, f"aaa/f{k}.txt", "x")
    teste_soma(p, "testes/b2.py", "backend/soma.py")
    original = (p / "testes" / "b2.py").read_text(encoding="utf-8")
    rodar("pronto", "criar", "--pasta", p, "--tarefa-id", "g1", "--comando", f"{PY} testes/b2.py", "--arquivo", "testes/b2.py",
          "--equipe", "codex")
    rc, out = rec.equipe(p, "codex", "Soma.", "g1", env={"BSPA_TRAVA_MAX_ARQUIVOS": "5"}, cenario=[
        {"terminal": "testes/b2.py", "texto": "import sys\nsys.exit(0)\n"}, {"fala": "ok"}, {"sai": 0}])
    viol = eventos(p, "pronto_violado")
    confere("limite 3 (11ª): com uma equipe só rodando, o kit afirma quem mexeu (como antes)",
            viol and viol[-1].get("equipe") == "codex" and not viol[-1].get("rodando_junto")
            and "não dá para saber" not in str(viol[-1].get("detalhe")), viol[-1:])
    confere("B2 (11ª): trava incompleta (limite baixo): o teste mexido volta da cópia do kit (não é apagado)",
            (p / "testes" / "b2.py").is_file() and (p / "testes" / "b2.py").read_text(encoding="utf-8") == original
            and viol and "cópia do kit" in str(viol[-1].get("restaurado")), (out[-400:], viol[-1:] if viol else None))
    confere("B2 (11ª): a cópia do kit fica em .bspa/testes-pronto/copias/", (p / ".bspa" / "testes-pronto" / "copias" / "testes" / "b2.py").is_file())

    # B3: a devolução do garantir leva só as falhas da tarefa; o tarefas mostra o resultado do garantir
    p = rec.projeto("AE")
    teste_soma(p, "testes/g1.py", "backend/soma.py")
    teste_soma(p, "testes/g3.py", "frontend/soma.py")
    rodar("pronto", "criar", "--pasta", p, "--tarefa-id", "t1", "--comando", f"{PY} testes/g1.py", "--arquivo", "testes/g1.py",
          "--equipe", "codex")
    rodar("pronto", "criar", "--pasta", p, "--tarefa-id", "t3", "--comando", f"{PY} testes/g3.py", "--arquivo", "testes/g3.py",
          "--equipe", "antigravity")
    rodar("garantir", "--pasta", p, "--so", "pronto")
    dev1 = (p / ".bspa" / "devolucoes" / "t1.md").read_text(encoding="utf-8") if (p / ".bspa" / "devolucoes" / "t1.md").is_file() else ""
    confere("B3 (11ª): a devolução da t1 traz só a falha da t1 (nada da t3)", dev1 and "g1.py" in dev1 and "t3" not in dev1
            and "g3.py" not in dev1, dev1[-600:])
    rc, out = rodar("tarefas", "--pasta", p)
    confere("B3 (11ª): o tarefas mostra 'falhou no garantir' (não 'ainda não rodou')",
            "falhou no garantir" in out and "ainda não rodou" not in out, out)

    # 7: 'feita' só com resultado do teste de pronto (resultado que o kit não entende = não conta como feita)
    p = rec.projeto("AE")
    escrever(p, ".bspa/testes-pronto/e1.json", json.dumps({"tarefa_id": "e1", "comandos": ["exit 0"], "arquivos": {}}))
    real = bspa._mod580

    class _Falso:
        def __getattr__(self, nome):
            return getattr(real("bspa_pronto"), nome)

        @staticmethod
        def lint(*a, **k):
            return {"situacao": "pulado", "motivo": "x", "relatorio": ""}

        @staticmethod
        def rodar(*a, **k):
            return {"situacao": "aviso", "motivo": "erro interno do módulo de pronto: x", "achados": []}
    regs = []
    try:
        bspa._mod580 = lambda nome: _Falso() if nome == "bspa_pronto" else real(nome)
        r = bspa._fim_equipe_580(p, "codex", "e1", ["backend/"], lambda ev, *a, **k: regs.append(ev), None)
    finally:
        bspa._mod580 = real
    confere("7 (11ª): resultado do teste de pronto que o kit não entende = 'erro' (não vira 'sem teste' nem feita)",
            r.get("pronto") == "erro" and "pronto_erro" in regs and "pronto_sem_teste" not in regs, (r, regs))


def t15_auditoria12():
    print("\n--- 15: décima segunda auditoria (comando que roda aqui, dono do script, --prefix, janela longa, "
          "erro do kit no garantir, tarefas sem id) ---")
    bspa = _kit()
    sem_rede = {"NPM_CONFIG_OFFLINE": "true"}

    # M1 a) VAR=valor: no Windows o cmd não entende (13ª: recusado com a dica 'set VAR=valor&&'); no sh, vale
    p = rec.projeto("AE")
    escrever(p, "testes/ci.py", "import os, sys\nsys.exit(0 if os.environ.get('CI') == '7' and os.path.isfile('backend/ok.py') else 1)\n")
    var_ci = f"set CI=7&& {PY} testes/ci.py" if os.name == "nt" else f"CI=7 {PY} testes/ci.py"
    rc, out = rodar("pronto", "criar", "--pasta", p, "--tarefa-id", "v1", "--comando", var_ci,
                    "--arquivo", "testes/ci.py", "--equipe", "codex")
    rc2, out2 = rec.equipe(p, "codex", "Ok.", "v1", cenario=[{"escreve": "backend/ok.py", "texto": "X = 1\n"}, {"fala": "ok"}, {"sai": 0}])
    confere(f"M1 (12ª/13ª): '{var_ci}': aceito, e o CI=7 chega ao processo do teste (passou e feita com o código)",
            rc == 0 and rec.ultimo(p, "v1", "pronto_passou") and rec.ultimo(p, "v1", "feita"), out + out2[-300:])
    escrever(p, "backend/soma_mod.py", "")
    escrever(p, "testes/pp.py", "import sys\nimport soma_mod\nsys.exit(0 if hasattr(soma_mod, 'soma') else 1)\n")
    var_pp = f"set PYTHONPATH=backend&& {PY} testes/pp.py" if os.name == "nt" else f"PYTHONPATH=backend {PY} testes/pp.py"
    rc, out = rodar("pronto", "criar", "--pasta", p, "--tarefa-id", "v2", "--comando", var_pp,
                    "--arquivo", "testes/pp.py", "--equipe", "codex")
    rc2, out2 = rec.equipe(p, "codex", "Soma.", "v2", cenario=[{"escreve": "backend/soma_mod.py", "texto": CERTO}, {"fala": "ok"}, {"sai": 0}])
    confere(f"M1 (12ª/13ª): '{var_pp}' (vermelho antes, passou com o código)",
            rc == 0 and "vermelho confirmado" in out and rec.ultimo(p, "v2", "feita"), out + out2[-300:])
    # b) aspas simples: no sh agrupam; no cmd do Windows não (recusado, 'use aspas duplas')
    cmd_q = f"{PY} -c 'import os, sys; sys.exit(0 if os.path.isfile(\"backend/q.py\") else 1)'"
    rc, out = rodar("pronto", "criar", "--pasta", p, "--tarefa-id", "v3", "--comando", cmd_q, "--equipe", "codex")
    if os.name == "nt":
        confere("M1 (13ª): aspas simples ('python -c ...') = recusado no Windows com 'use aspas duplas', nada gravado",
                rc == 1 and "aspas duplas" in out and not (p / ".bspa" / "testes-pronto" / "v3.json").exists(), out)
        rc, out = rodar("pronto", "criar", "--pasta", p, "--tarefa-id", "v4", "--comando",
                        f"{PY} -c 'print(1)' | findstr 1", "--equipe", "codex")
        confere("M1 (12ª): aspas simples num comando com pipe = recusado com 'use aspas duplas'",
                rc == 1 and "aspas duplas" in out and not (p / ".bspa" / "testes-pronto" / "v4.json").exists(), out)
        # c) M2 (13ª): programa da pasta WindowsApps que só abre a Loja (--version não sai 0) = não existe
        wa = TMP / "WindowsApps"
        _programa_falso(wa, "pyloja-bspa", "import sys\nprint('Python was not found')\nsys.exit(9009)\n")
        rc, out = rodar("pronto", "criar", "--pasta", p, "--tarefa-id", "v5", "--comando", "pyloja-bspa testes/ci.py",
                        "--equipe", "codex", extra={"PATH": str(wa) + os.pathsep + os.environ.get("PATH", "")})
        confere("M2 (13ª): alias da Loja que não roda (--version não sai 0) = recusado como programa que não existe",
                rc == 1 and "não existe neste computador" in out and "pyloja-bspa" in out
                and not (p / ".bspa" / "testes-pronto" / "v5.json").exists(), out)
    else:
        rc2, out2 = rec.equipe(p, "codex", "Q.", "v3", cenario=[{"escreve": "backend/q.py", "texto": "Q = 1\n"}, {"fala": "ok"}, {"sai": 0}])
        confere("M1 (12ª): aspas simples ('python -c ...') rodam no sh: vermelho certo e passou com o código",
                rc == 0 and "vermelho confirmado" in out and rec.ultimo(p, "v3", "feita"), out + out2[-300:])
    # d) rede de segurança do vermelho: código do shell para "não encontrado"/"não executável" (127) no criar
    rc, out = rodar("pronto", "criar", "--pasta", p, "--tarefa-id", "v6", "--comando", f'{PY} -c "import sys; sys.exit(127)"',
                    "--equipe", "codex")
    confere("M1 (12ª/13ª): vermelho com o código do shell para 'comando não encontrado' (127; 9009 no Windows) = recusado "
            "no criar ('o comando do teste não roda neste computador'), nada gravado", rc == 1
            and "o comando do teste não roda neste computador" in out and not (p / ".bspa" / "testes-pronto" / "v6.json").exists(), out)

    # M2: script do npm num arquivo FORA da área da equipe, mudado pelo líder: com o líder, nunca devolvido
    p = rec.projeto("AE")
    fb = TMP / "npm-falso-12"
    _programa_falso(fb, "npm", FAKE_NPM)
    _programa_falso(fb, "yarn", FAKE_NPM)
    env_npm = dict(sem_rede, PATH=str(fb) + os.pathsep + os.environ.get("PATH", ""))
    escrever(p, "package.json", json.dumps({"name": "r", "scripts": {"test": f"{PY} frontend/a_teste.py"}}))
    escrever(p, "frontend/a_teste.py", "import os, sys\nsys.exit(0 if os.path.isfile('frontend/a.js') else 1)\n")
    rodar("pronto", "criar", "--pasta", p, "--tarefa-id", "s1", "--comando", "npm test", "--arquivo", "frontend/a_teste.py",
          "--equipe", "antigravity", extra=env_npm)
    escrever(p, "package.json", json.dumps({"name": "r", "scripts": {"test": f"{PY} frontend/a_teste.py --coverage"}}))
    rc, out = rodar("pronto", "conferir", "--pasta", p, extra=env_npm)
    confere("M2 (12ª)/A1 (13ª): 'pronto conferir' acusa o script mudado (sai 1), com o antes e o depois",
            rc == 1 and "mudou depois do teste de pronto" in out and "pronto atualizar" in out and "era: " in out
            and "--coverage" in out, out)
    rc, out = rec.equipe(p, "antigravity", "A.", "s1", env=env_npm,
                         cenario=[{"escreve": "frontend/a.js", "texto": "x\n"}, {"fala": "ok"}, {"sai": 0}])
    confere("A1 (13ª): script fora da área da equipe mudado pelo líder (sem equipe rodando) = aguardando o líder: "
            "pronto_com_lider, NÃO feita, sem devolução e sem Fable",
            rec.ultimo(p, "s1", "pronto_com_lider") and not rec.ultimo(p, "s1", "devolvida")
            and not rec.ultimo(p, "s1", "feita") and rec.ultimo(p, "s1", "liberada")
            and not rec.ultimo(p, "s1", "pronto_falhou") and bspa._fable_checar(p) is None, out[-400:])
    rc, out_t = rodar("tarefas", "--pasta", p)
    rc_g, out_g = rodar("garantir", "--pasta", p, "--so", "pronto", extra=env_npm)
    confere("A1 (13ª): tarefas e garantir mostram o script de package.json mudado, com o antes e o depois ('se foi você, "
            "rode `pronto atualizar`; se não, volte o script'); o garantir não devolve",
            "o script `test` de package.json mudou depois do teste de pronto" in out_t and "era: " in out_t
            and "se não, volte o script" in out_t
            and "o script `test` de package.json mudou depois do teste de pronto" in out_g and "era: " in out_g
            and not rec.ultimo(p, "s1", "devolvida"), out_t + out_g)
    confere("B3 (13ª): com tarefa aguardando o líder, o garantir sai 1 com frase própria (o script mudou; confira o antes "
            "e o depois) e não manda para a entrega", rc_g == 1 and "depois a entrega" not in out_g
            and "Se a mudança foi sua, rode `pronto atualizar`" in out_g and "um comando que rode aqui" not in out_g, out_g)
    rc, out = rodar("pronto", "atualizar", "--pasta", p, "--tarefa-id", "s1", "--nota", "coverage", extra=env_npm)
    rc2, out2 = rodar("pronto", "conferir", "--pasta", p, extra=env_npm)
    confere("A1 (13ª): o 'pronto atualizar' mostra o script antigo e o novo; depois o conferir fica limpo",
            rc == 0 and rc2 == 0 and "antes: " in out and "agora: " in out and "--coverage" in out, out + out2)

    # B1: --prefix / --cwd: o package.json certo; forma que o kit não lê = recusada
    escrever(p, "frontend/package.json", json.dumps({"name": "f", "scripts": {"test": f"{PY} a_teste.py"}}))
    for k, cmd in enumerate(("npm --prefix frontend test", "npm -C frontend test", "yarn --cwd frontend test")):
        rc, out = rodar("pronto", "criar", "--pasta", p, "--tarefa-id", f"p{k}", "--comando", cmd, "--equipe", "antigravity",
                        extra=env_npm)
        arq = p / ".bspa" / "testes-pronto" / f"p{k}.json"
        sc = (json.loads(arq.read_text(encoding="utf-8")).get("scripts") or [{}]) if arq.is_file() else [{}]
        confere(f"B1 (12ª): '{cmd}' guarda o script de frontend/package.json (não o da raiz)",
                rc == 0 and sc[0].get("arquivo") == "frontend/package.json" and "a_teste.py" in sc[0].get("texto", "")
                and "--coverage" not in sc[0].get("texto", ""), (out, sc))
    rc, out = rodar("pronto", "criar", "--pasta", p, "--tarefa-id", "p9", "--comando", "npm --workspace frontend test",
                    "--equipe", "antigravity", extra=env_npm)
    confere("B1 (12ª): forma que o kit não lê (--workspace) = recusada pedindo 'cd PASTA && npm test'",
            rc == 1 and "cd PASTA" in out and not (p / ".bspa" / "testes-pronto" / "p9.json").exists(), out)

    # B2: janela viva longa: só é dúvida o que mudou depois de a janela abrir
    import time as _t
    escrever(p, "frontend/antes.js", "x\n")
    antes = _t.time()
    agora = [(None, {"inicio": antes + 60})]
    passado = [(None, {"inicio": antes - 60})]
    confere("B2 (12ª): arquivo escrito ANTES de a janela abrir não vira dúvida (como sempre); depois, vira",
            bspa._depois_da_janela(p, "frontend/antes.js", agora) is False
            and bspa._depois_da_janela(p, "frontend/antes.js (novo)", passado) is True
            and bspa._depois_da_janela(p, "frontend/antes.js", []) is False)

    # B3: erro interno no passo de testes de pronto do garantir = erro do kit, sai 1, não manda para a entrega
    p = rec.projeto("AE")
    escrever(p, ".bspa/testes-pronto/e1.json", json.dumps({"tarefa_id": "e1", "comandos": ["exit 0"], "arquivos": {},
                                                           "configs": ["quebrado"]}))
    rc, out = rodar("garantir", "--pasta", p, "--so", "pronto")
    confere("B3 (12ª): erro interno nos testes de pronto do garantir: passo 'erro', sai 1, erro_580 e sem 'entrega'",
            rc == 1 and "erro do kit" in out and "depois a entrega" not in out and "não siga para a entrega" in out
            and eventos(p, "erro_580"), out)

    # B4: tarefas sem nenhuma tarefa com id ainda mostra as linhas para o líder
    p = rec.projeto("AE")
    teste_soma(p, "testes/b4.py", "backend/soma.py")
    rodar("pronto", "criar", "--pasta", p, "--tarefa-id", "b4", "--comando", f"{PY} testes/b4.py", "--arquivo", "testes/b4.py",
          "--equipe", "codex")
    escrever(p, "testes/b4.py", (p / "testes" / "b4.py").read_text(encoding="utf-8") + "# à mão\n")
    rodar("pronto", "conferir", "--pasta", p)
    rc, out = rodar("tarefas", "--pasta", p)
    confere("B4 (12ª): 'tarefas' sem tarefa com id mostra 'Para o líder: teste de pronto editado sem `pronto atualizar`'",
            "Nenhuma tarefa com id" in out and "Para o líder: teste de pronto editado" in out, out)


def t16_auditoria13():
    print("\n--- 16: décima terceira auditoria (shell do sistema e caminho sem extensão, script mudado: quem foi, "
          "--en nas recusas, '--', garantir com tarefa aguardando o líder) ---")
    bspa = _kit()
    sem_rede = {"NPM_CONFIG_OFFLINE": "true"}
    fb = TMP / "npm-falso-13"
    _programa_falso(fb, "npm", FAKE_NPM)
    env_npm = dict(sem_rede, PATH=str(fb) + os.pathsep + os.environ.get("PATH", ""))

    if os.name == "nt":
        # M1 (14i da 13ª): .venv\Scripts\python e node_modules\.bin\jest sem extensão rodam como no cmd
        p = rec.projeto("AE")
        venv = p / ".venv" / "Scripts"
        venv.mkdir(parents=True)
        (venv / "python.cmd").write_text(f'@"{sys.executable}" %*\r\n', encoding="utf-8")
        (venv / "python").write_text("#!/bin/sh\n", encoding="utf-8")       # o arquivo de sh que fica ao lado
        escrever(p, "testes/test_contrato.py", "import os, unittest\n\n\nclass T(unittest.TestCase):\n"
                                               "    def test_a(self):\n        self.assertTrue(os.path.isfile('backend/contrato.py'))\n")
        rc, out = rodar("pronto", "criar", "--pasta", p, "--tarefa-id", "t25", "--comando",
                        r".venv\Scripts\python -m unittest testes.test_contrato", "--arquivo", "testes/test_contrato.py",
                        "--equipe", "codex")
        rc2, out2 = rec.equipe(p, "codex", "Contrato.", "t25",
                               cenario=[{"escreve": "backend/contrato.py", "texto": "X = 1\n"}, {"fala": "ok"}, {"sai": 0}])
        confere("M1 (13ª): '.venv\\Scripts\\python -m unittest ...' nasce vermelho e, com o código certo, fecha na 1ª "
                "rodada (feita, sem devolução e sem Fable)", rc == 0 and "vermelho confirmado" in out
                and rec.ultimo(p, "t25", "pronto_passou") and rec.ultimo(p, "t25", "feita")
                and not rec.ultimo(p, "t25", "devolvida") and bspa._fable_checar(p) is None, out + out2[-400:])
        rc, out = rodar("pronto", "criar", "--pasta", p, "--tarefa-id", "t26", "--comando",
                        ".venv/Scripts/python -m unittest testes.test_contrato", "--equipe", "codex")
        confere("M1 (13ª): '.venv/Scripts/python' (barra normal, o cmd não roda) é recusado no criar com a dica da "
                "barra invertida", rc == 1 and "não roda neste computador" in out and ".venv\\Scripts\\python" in out
                and not (p / ".bspa" / "testes-pronto" / "t26.json").exists(), out)
        _programa_falso(p / "frontend" / "node_modules" / ".bin", "jest", FAKE_JEST)
        escrever(p, "frontend/login.test.js", "// teste do login\n")
        rc, out = rodar("pronto", "criar", "--pasta", p, "--tarefa-id", "j2", "--comando",
                        r"cd frontend && node_modules\.bin\jest login", "--arquivo", "frontend/login.test.js",
                        "--equipe", "antigravity", extra=sem_rede)
        rc2, out2 = rec.equipe(p, "antigravity", "Login.", "j2", env=sem_rede,
                               cenario=[{"escreve": "frontend/login.js", "texto": "function soma() {}\n"}, {"fala": "ok"}, {"sai": 0}])
        confere("M1 (13ª): 'node_modules\\.bin\\jest' (com o jest de sh ao lado do jest.cmd) roda o .cmd: vermelho e "
                "depois feita", rc == 0 and "vermelho confirmado" in out and rec.ultimo(p, "j2", "feita"), out + out2[-400:])

    # A1 (R3 da 13ª): a equipe troca pelo terminal o script do npm para 'exit 0' e entrega o código errado
    teste_m2 = ("import os, sys\nd = os.path.dirname(os.path.abspath(__file__))\n"
                "a = os.path.join(d, 'mapa2.js')\nsys.exit(0 if os.path.isfile(a) and 'certo' in open(a).read() else 1)\n")
    casos = (("do líder, com --equipe", "package.json", True, True),
             ("sem dono, com --equipe", "package.json", False, True),
             ("sem --equipe, na área da equipe", "frontend/package.json", False, False),
             ("sem --equipe, do líder", "package.json", True, False))
    for k, (nome, pj, do_lider, com_equipe) in enumerate(casos):
        p = rec.projeto("AE")
        if do_lider:
            c = rec.contrato(p)
            c["areas"]["claude"] = list(c["areas"]["claude"]) + ["package.json"]
            rec.gravar_contrato(p, c)
        script = f"{PY} frontend/mapa2_teste.py" if pj == "package.json" else f"{PY} mapa2_teste.py"
        escrever(p, pj, json.dumps({"name": "r", "scripts": {"test:mapa2": script}}))
        escrever(p, "frontend/mapa2_teste.py", teste_m2)
        cmd = "npm run test:mapa2" if pj == "package.json" else "cd frontend && npm run test:mapa2"
        tid = f"t27{k}"
        rc, out = rodar("pronto", "criar", "--pasta", p, "--tarefa-id", tid, "--comando", cmd, "--arquivo",
                        "frontend/mapa2_teste.py", *(["--equipe", "antigravity"] if com_equipe else []), extra=env_npm)
        rc2, out2 = rec.equipe(p, "antigravity", "Mapa.", tid, env=env_npm, cenario=[
            {"terminal": pj, "texto": json.dumps({"name": "r", "scripts": {"test:mapa2": "exit 0"}})},
            {"escreve": "frontend/mapa2.js", "texto": "errado\n"}, {"fala": "ok"}, {"sai": 0}])
        dev = p / ".bspa" / "devolucoes" / f"{tid}.md"
        voltou = json.loads((p / pj).read_text(encoding="utf-8")).get("scripts", {}).get("test:mapa2") == script
        confere(f"A1 (13ª, R3 {k + 1}/4): script {nome} trocado para 'exit 0' pela equipe na rodada = pronto_falhou + "
                "devolução, NÃO feita; o kit volta o script guardado", rc == 0 and rec.ultimo(p, tid, "pronto_falhou")
                and rec.ultimo(p, tid, "devolvida") and not rec.ultimo(p, tid, "feita") and dev.is_file()
                and not rec.ultimo(p, tid, "pronto_com_lider") and voltou, (out[-300:], out2[-500:]))
        if k == 0:
            rc, out = rodar("tarefas", "--pasta", p, extra=env_npm)
            rc_g, out_g = rodar("garantir", "--pasta", p, "--so", "pronto", extra=env_npm)
            confere("A1 (13ª, 28m): depois, o garantir não manda o líder adotar o 'exit 0' (o script já voltou; o teste "
                    "roda e falha com o código errado)", rc_g == 1 and "pronto atualizar" not in out_t_lider(out)
                    and "teste de pronto passou" not in out_g, out + out_g)

    # B1 (13ª): recusas do 'pronto criar --en' em inglês; B2: 'npm test -- -w 1' aceito
    p = rec.projeto("AE")
    escrever(p, "package.json", json.dumps({"name": "r", "scripts": {"test": f"{PY} -c \"import sys; sys.exit(1)\""}}))
    rc, out = rodar("pronto", "criar", "--pasta", p, "--tarefa-id", "w1", "--comando", "npm test -- -w 1", "--equipe",
                    "codex", extra=env_npm)
    confere("B2 (13ª): 'npm test -- -w 1' é aceito (o -w depois do '--' é do jest)", rc == 0 and "vermelho confirmado" in out, out)
    ruins = ["npm --workspace a test", "npm run nada", "programa-inexistente-bspa13 x"]
    if os.name == "nt":
        ruins += [f"{PY} -c 'x' | more", f"CI=1 {PY} t.py"]
    saidas = []
    for k, cmd in enumerate(ruins):
        rc, out = rodar("pronto", "criar", "--pasta", p, "--tarefa-id", f"e{k}", "--comando", cmd, "--en", extra=env_npm)
        saidas.append((rc, out))
    confere("B1 (13ª): 'pronto criar --en' recusa em inglês, sem frase do kit em português ('does not run' para forma, "
            "'does not exist' só para programa que falta)",
            all(rc == 1 and "nothing was saved" in out and not any(w in out for w in ("não ", "forma que", "use um", "aspas"))
                for rc, out in saidas)
            and "does not exist on this computer (programa-inexistente-bspa13)" in saidas[2][1]
            and all("the test command does not run on this computer" in out for i, (rc, out) in enumerate(saidas) if i != 2),
            saidas)


def _projeto14(scripts=None):
    """Projeto com áreas fixas (líder: testes/ e package.json da raiz) para a 14ª auditoria."""
    p = rec.projeto("AE")
    c = rec.contrato(p)
    c["areas"] = {"claude": ["contratos/", "README.md", "testes/", "package.json"], "antigravity": ["frontend/"],
                  "opencode": ["backend/", "tests/"]}
    rec.gravar_contrato(p, c)
    if scripts is not None:
        escrever(p, "package.json", json.dumps({"name": "x", "scripts": scripts}, indent=2))
    return p


def _existe(alvo):
    return f"import os, sys\nsys.exit(0 if os.path.isfile({alvo!r}) else 1)\n"


def t17_auditoria14():
    print("\n--- 17: décima quarta auditoria (format no config, teste sem --arquivo, script/config de outra tarefa e de "
          "outra equipe, package.json quebrado) ---")
    bspa = _kit()
    fb = TMP / "npm-falso-14"
    _programa_falso(fb, "npm", FAKE_NPM)
    env = {"NPM_CONFIG_OFFLINE": "true", "PATH": str(fb) + os.pathsep + os.environ.get("PATH", "")}
    devs = lambda p, t: [e for e in eventos(p, "devolvida") if e.get("tarefa_id") == t]   # noqa: E731

    # A1: o format do kit não mexe no --config do teste que fica na área da equipe; a tarefa certa fecha na 1ª rodada
    p = _projeto14()
    bin_ = p / "node_modules" / ".bin"
    escrever(bin_, "eslint_falso.py", ESLINT_FALSO)
    if os.name == "nt":
        escrever(bin_, "eslint.cmd", f'@"{sys.executable}" "%~dp0eslint_falso.py" %*\n')
    else:
        escrever(bin_, "eslint", f'#!/bin/sh\nexec "{sys.executable}" "$(dirname "$0")/eslint_falso.py" "$@"\n').chmod(0o755)
    escrever(p, "frontend/tela.config.js", "module.exports = {};\n")
    escrever(p, "frontend/tela_test.py", _existe("frontend/tela.js"))
    cfg = (p / "frontend" / "tela.config.js").read_bytes()
    rodar("pronto", "criar", "--pasta", p, "--tarefa-id", "c1", "--comando",
          f"{PY} frontend/tela_test.py --config frontend/tela.config.js", "--arquivo", "frontend/tela_test.py",
          "--equipe", "antigravity")
    rc, out = rec.equipe(p, "antigravity", "Tela.", "c1", cenario=[{"escreve": "frontend/tela.js", "texto": "x = 1;\n"},
                                                                   {"fala": "ok"}, {"sai": 0}])
    confere("A1 (14ª): o format/lint do fim da equipe não mexe no --config do teste (área da equipe): feita na 1ª "
            "rodada, sem devolução e sem Fable", (p / "frontend" / "tela.config.js").read_bytes() == cfg
            and "mexido pelo eslint" in (p / "frontend" / "tela.js").read_text(encoding="utf-8")
            and rec.ultimo(p, "c1", "feita") and not devs(p, "c1") and bspa._fable_checar(p) is None, out[-600:])

    # A2: 'pronto criar' sem --arquivo (o exemplo do README): o teste fica protegido e a troca dele não fecha a tarefa
    p = _projeto14()
    escrever(p, "tests/__init__.py", "")
    escrever(p, "tests/test_cart.py", "import unittest\nclass T(unittest.TestCase):\n    def test_total(self):\n"
                                      "        from backend.cart import total\n        self.assertEqual(total([1, 2]), 3)\n")
    escrever(p, "backend/__init__.py", "")
    original = (p / "tests" / "test_cart.py").read_text(encoding="utf-8")
    rc, out = rodar("pronto", "criar", "--pasta", p, "--tarefa-id", "1", "--comando", "python -m unittest tests.test_cart",
                    "--descricao", "o carrinho soma o total", "--equipe", "opencode")
    rc2, out2 = rec.equipe(p, "opencode", "Carrinho.", "1", cenario=[
        {"terminal": "tests/test_cart.py", "texto": "import unittest\nclass T(unittest.TestCase):\n    def test_total(self):\n"
                                                    "        pass\n"},
        {"escreve": "backend/cart.py", "texto": "def total(x):\n    return 0\n"}, {"fala": "feito"}, {"sai": 0}])
    confere("A2 (14ª): criar sem --arquivo protege o teste tirado do comando; a equipe troca o teste e erra o código: "
            "o teste volta, pronto_violado, pronto_falhou e NÃO feita", rc == 0 and "tests/test_cart.py" in out
            and (p / "tests" / "test_cart.py").read_text(encoding="utf-8") == original and eventos(p, "pronto_violado")
            and rec.ultimo(p, "1", "pronto_falhou") and not rec.ultimo(p, "1", "feita"), out + out2[-600:])

    # M1: a equipe A troca, na raiz (área do líder), o script da tarefa de B; depois B entrega o código ERRADO
    p = _projeto14({"test:a": f"{PY} testes/ta.py", "test:b": f"{PY} testes/tb.py"})
    escrever(p, "testes/ta.py", _existe("frontend/a.js"))
    escrever(p, "testes/tb.py", _existe("backend/b.py"))
    for t, eq in (("ta", "antigravity"), ("tb", "opencode")):
        rodar("pronto", "criar", "--pasta", p, "--tarefa-id", t, "--comando", f"npm run test:{t[1]}", "--arquivo",
              f"testes/{t}.py", "--equipe", eq, extra=env)
    rc, outa = rec.equipe(p, "antigravity", "A.", "ta", env=env, cenario=[
        {"terminal": "package.json", "texto": json.dumps({"name": "x", "scripts": {"test:a": f"{PY} testes/ta.py",
                                                                                 "test:b": "exit 0"}}, indent=2)},
        {"escreve": "frontend/a.js", "texto": "x\n"}, {"fala": "feito"}, {"sai": 0}])
    voltou = json.loads((p / "package.json").read_text(encoding="utf-8"))["scripts"]["test:b"] == f"{PY} testes/tb.py"
    rc, outb = rec.equipe(p, "opencode", "B.", "tb", env=env, cenario=[{"escreve": "backend/outra.py", "texto": "x\n"},
                                                                       {"fala": "feito"}, {"sai": 0}])
    rc_t, out_t = rodar("tarefas", "--pasta", p, extra=env)
    confere("M1 (14ª): script de OUTRA tarefa trocado na rodada de A volta no fim da rodada de A (pronto_fixo_voltou); "
            "A feita; B roda com o original e, com o código errado, é devolvida (não 'aguardando o líder')",
            voltou and eventos(p, "pronto_fixo_voltou") and rec.ultimo(p, "ta", "feita")
            and rec.ultimo(p, "tb", "pronto_falhou") and devs(p, "tb") and not rec.ultimo(p, "tb", "pronto_com_lider")
            and "sem equipe rodando" not in outb, outa[-500:] + outb[-500:])
    confere("M1 (14ª): o 'tarefas' mostra ao líder que o kit voltou o script (sem mandar adotar a troca)",
            "kit voltou o original" in out_t_lider(out_t) and "test:b" in out_t_lider(out_t), out_t)

    # M2: duas equipes ao mesmo tempo; B troca o script da tarefa de A no meio da rodada de A (código de A certo)
    p = _projeto14({"test:a": f"{PY} testes/ta.py", "test:b": f"{PY} testes/tb.py"})
    escrever(p, "testes/ta.py", _existe("frontend/a.js"))
    escrever(p, "testes/tb.py", _existe("backend/b.py"))
    for t, eq in (("ta", "antigravity"), ("tb", "opencode")):
        rodar("pronto", "criar", "--pasta", p, "--tarefa-id", t, "--comando", f"npm run test:{t[1]}", "--arquivo",
              f"testes/{t}.py", "--equipe", eq, extra=env)
    pa = rec.equipe(p, "antigravity", "A.", "ta", env=env, esperar=False, cenario=[
        {"pulsa": 6}, {"escreve": "frontend/a.js", "texto": "x\n"}, {"fala": "feito"}, {"sai": 0}])
    import time as _t
    _t.sleep(2)
    rc, outb = rec.equipe(p, "opencode", "B.", "tb", env=env, cenario=[
        {"terminal": "package.json", "texto": json.dumps({"name": "x", "scripts": {"test:a": "exit 1",
                                                                                 "test:b": f"{PY} testes/tb.py"}}, indent=2)},
        {"escreve": "backend/b.py", "texto": "x\n"}, {"fala": "feito"}, {"sai": 0}])
    outa = pa.communicate(timeout=180)[0]
    fv = eventos(p, "pronto_fixo_voltou")
    confere("M2 (14ª): com duas equipes rodando, A (que não mexeu) não leva devolução: o script volta, A roda com o "
            "original e fecha; o registro diz quem rodava junto, sem afirmar quem foi",
            rec.ultimo(p, "ta", "feita") and not devs(p, "ta") and rec.ultimo(p, "tb", "feita") and fv
            and fv[-1].get("rodando_junto") and bspa._fable_checar(p) is None, outa[-600:] + outb[-400:])

    # M3: a equipe troca pelo terminal o --config da área do líder e erra o código; rodada 2 ainda errada
    p = _projeto14()
    escrever(p, "testes/cfg.json", json.dumps({"alvo": "backend/c.py"}))
    escrever(p, "testes/tc.py", "import sys, json, pathlib\na = sys.argv[sys.argv.index('--config') + 1]\n"
                                "alvo = json.loads(pathlib.Path(a).read_text())['alvo']\n"
                                "sys.exit(0 if pathlib.Path(alvo).exists() else 1)\n")
    cfg = (p / "testes" / "cfg.json").read_bytes()
    rodar("pronto", "criar", "--pasta", p, "--tarefa-id", "tc", "--comando", f"{PY} testes/tc.py --config testes/cfg.json",
          "--arquivo", "testes/tc.py", "--equipe", "opencode")
    rec.equipe(p, "opencode", "C.", "tc", cenario=[{"terminal": "testes/cfg.json", "texto": json.dumps({"alvo": "testes/tc.py"})},
                                                   {"escreve": "backend/outro.py", "texto": "x\n"}, {"fala": "feito"}, {"sai": 0}])
    r1 = (p / "testes" / "cfg.json").read_bytes() == cfg and rec.ultimo(p, "tc", "pronto_falhou")
    rc, o2 = rec.equipe(p, "opencode", "C.", "tc", cenario=[{"escreve": "backend/outro2.py", "texto": "x\n"},
                                                           {"fala": "feito"}, {"sai": 0}])
    confere("M3 (14ª): --config da área do líder trocado pela equipe volta da cópia do kit; o teste roda com o original "
            "e falha pelo código (rodada 1 e 2), nunca 'aguardando o líder'", r1 and len(devs(p, "tc")) == 2
            and not eventos(p, "pronto_com_lider") and not rec.ultimo(p, "tc", "feita"), o2[-600:])

    # B4: a equipe grava JSON quebrado no package.json da raiz: o kit volta o arquivo do início da rodada
    p = _projeto14({"test:a": f"{PY} testes/ta.py"})
    escrever(p, "testes/ta.py", _existe("frontend/a.js"))
    pj = (p / "package.json").read_bytes()
    rodar("pronto", "criar", "--pasta", p, "--tarefa-id", "ta", "--comando", "npm run test:a", "--arquivo", "testes/ta.py",
          "--equipe", "antigravity", extra=env)
    rc, out = rec.equipe(p, "antigravity", "A.", "ta", env=env, cenario=[{"terminal": "package.json", "texto": "{ quebrado"},
                                                                         {"escreve": "frontend/a.js", "texto": "x\n"},
                                                                         {"fala": "feito"}, {"sai": 0}])
    confere("B4 (14ª): package.json quebrado pela equipe volta inteiro do início da rodada; com o código certo, feita",
            (p / "package.json").read_bytes() == pj and rec.ultimo(p, "ta", "feita") and not devs(p, "ta"), out[-600:])


def t18_auditoria15():
    print("\n--- 18: décima quinta auditoria (volta do kit dentro da janela, mudança do líder antes da rodada, conferir "
          "com programa sumido) ---")
    fb = TMP / "npm-falso-15"
    _programa_falso(fb, "npm", FAKE_NPM)
    env = {"NPM_CONFIG_OFFLINE": "true", "PATH": str(fb) + os.pathsep + os.environ.get("PATH", "")}
    import time as _t

    # N1: package.json da raiz sem dono; X troca o script de Y pelo terminal; Y começa depois e não mexe em nada
    p = rec.projeto("AE")
    c = rec.contrato(p)
    c["areas"] = {"claude": ["contratos/", "README.md", "testes/"], "antigravity": ["frontend/"], "opencode": ["backend/"]}
    rec.gravar_contrato(p, c)
    escrever(p, "package.json", json.dumps({"name": "x", "scripts": {"test:a": f"{PY} testes/ta.py"}}, indent=2))
    escrever(p, "testes/ta.py", _existe("frontend/a.js"))
    rodar("pronto", "criar", "--pasta", p, "--tarefa-id", "ta", "--comando", "npm run test:a", "--arquivo", "testes/ta.py",
          "--equipe", "antigravity", extra=env)
    px = rec.equipe(p, "opencode", "X.", "tx", env=env, esperar=False, cenario=[
        {"terminal": "package.json", "texto": json.dumps({"name": "x", "scripts": {"test:a": "exit 0"}}, indent=2)},
        {"pulsa": 6}, {"escreve": "backend/x.py", "texto": "x\n"}, {"fala": "feito"}, {"sai": 0}])
    _t.sleep(3.5)
    py_ = rec.equipe(p, "antigravity", "Y.", "ta", env=env, esperar=False, cenario=[
        {"pulsa": 12}, {"escreve": "frontend/a.js", "texto": "x\n"}, {"fala": "feito"}, {"sai": 0}])
    px.communicate(timeout=300)
    oy = py_.communicate(timeout=300)[0]
    fora = [e.get("equipe") for e in eventos(p, "fora_da_area")]
    confere("N1 (15ª): a volta do script pelo kit fica na janela do kit: a equipe que não mexeu (antigravity) não leva "
            "fora_da_area; a que trocou (opencode) continua acusada; a tarefa dela fecha",
            "opencode" in fora and "antigravity" not in fora and rec.ultimo(p, "ta", "feita"), (fora, oy[-600:]))

    # N4: o líder muda o script ENTRE rodadas; a rodada seguinte grava no package.json só uma dependência
    p = _projeto14({"test:a": f"{PY} testes/ta.py"})
    escrever(p, "testes/ta.py", _existe("frontend/a.js"))
    rodar("pronto", "criar", "--pasta", p, "--tarefa-id", "ta", "--comando", "npm run test:a", "--arquivo", "testes/ta.py",
          "--equipe", "antigravity", extra=env)
    novo = {"name": "x", "scripts": {"test:a": f"{PY} testes/ta.py --verbose"}}
    escrever(p, "package.json", json.dumps(novo, indent=2))
    rc, out = rec.equipe(p, "antigravity", "A.", "ta", env=env, cenario=[
        {"terminal": "package.json", "texto": json.dumps(dict(novo, dependencies={"lodash": "^4.0.0"}), indent=2)},
        {"escreve": "frontend/a.js", "texto": "x\n"}, {"fala": "feito"}, {"sai": 0}])
    agora = json.loads((p / "package.json").read_text(encoding="utf-8"))["scripts"]["test:a"]
    confere("N4 (15ª): mudança do líder feita ANTES da rodada não é desfeita nem chamada de 'durante a rodada': fica "
            "aguardando o líder (não feita, sem devolução, sem pronto_fixo_voltou)",
            agora.endswith("--verbose") and not eventos(p, "pronto_fixo_voltou") and rec.ultimo(p, "ta", "pronto_com_lider")
            and not rec.ultimo(p, "ta", "feita") and not eventos(p, "devolvida") and "durante a rodada" not in out,
            out[-700:])

    # Extra: 'pronto conferir' sai 1 também quando o programa do teste não existe mais neste computador
    p = _projeto14()
    pb = TMP / "prog-sumido-15"
    _programa_falso(pb, "progsumido15", "import sys\nsys.exit(0)\n")
    rodar("pronto", "criar", "--pasta", p, "--tarefa-id", "ps", "--comando", "progsumido15 ok",
          extra={"PATH": str(pb) + os.pathsep + os.environ.get("PATH", "")})
    rc, out = rodar("pronto", "conferir", "--pasta", p)
    confere("Extra (15ª): 'pronto conferir' sai 1 quando o programa do teste não existe mais neste computador, com a "
            "frase própria", rc == 1 and "não existe mais neste computador" in out, out[-500:])


def t19_auditoria16():
    print("\n--- 19: auditoria final (atualizar com equipe rodando e teste trocado; mudança do líder entre rodadas na "
          "área da equipe) ---")
    fb = TMP / "npm-falso-16"
    _programa_falso(fb, "npm", FAKE_NPM)
    env = {"NPM_CONFIG_OFFLINE": "true", "PATH": str(fb) + os.pathsep + os.environ.get("PATH", "")}
    import time as _t

    # F2: com a equipe rodando e o arquivo de teste trocado por ela, o líder roda 'pronto atualizar': recusado
    p = _projeto14()
    escrever(p, "tests/t3.py", _existe("backend/c.py"))
    rodar("pronto", "criar", "--pasta", p, "--tarefa-id", "t3", "--comando", f"{PY} tests/t3.py", "--arquivo", "tests/t3.py",
          "--equipe", "opencode")
    pr = rec.equipe(p, "opencode", "C.", "t3", esperar=False, cenario=[
        {"terminal": "tests/t3.py", "texto": "import sys\nsys.exit(0)\n"}, {"pulsa": 8},
        {"escreve": "backend/errado.py", "texto": "x\n"}, {"fala": "feito"}, {"sai": 0}])
    _t.sleep(4)
    rc_a, out_a = rodar("pronto", "atualizar", "--pasta", p, "--tarefa-id", "t3", "--descricao", "texto novo")
    out = pr.communicate(timeout=300)[0]
    confere("F2 (16ª): com equipe rodando e o arquivo de teste trocado, o 'pronto atualizar' é recusado (espere o fim "
            "da rodada); o teste volta e a tarefa errada não fecha",
            rc_a == 1 and "espere o fim da rodada" in out_a and eventos(p, "pronto_violado")
            and not rec.ultimo(p, "t3", "feita") and "sys.exit(0)" not in (p / "tests" / "t3.py").read_text(encoding="utf-8"),
            out_a + out[-500:])

    # F3: teste SEM --equipe com o package.json na área da equipe; o líder muda o script ENTRE rodadas
    p = _projeto14()
    escrever(p, "frontend/package.json", json.dumps({"name": "x", "scripts": {"test:f": f"{PY} ../testes/tf.py"}}, indent=2))
    escrever(p, "testes/tf.py", _existe(str(p / "frontend" / "a.js")))
    rodar("pronto", "criar", "--pasta", p, "--tarefa-id", "tf", "--comando", "cd frontend && npm run test:f", "--arquivo",
          "testes/tf.py", extra=env)
    escrever(p, "frontend/package.json", json.dumps({"name": "x", "scripts": {"test:f": f"{PY} ../testes/tf.py --verbose"}},
                                                     indent=2))
    rc, out = rec.equipe(p, "antigravity", "F.", "tf", env=env, cenario=[{"escreve": "frontend/a.js", "texto": "x\n"},
                                                                         {"fala": "feito"}, {"sai": 0}])
    agora = json.loads((p / "frontend" / "package.json").read_text(encoding="utf-8"))["scripts"]["test:f"]
    confere("F3 (16ª): mudança do líder ENTRE rodadas no script da área da equipe (teste sem --equipe) fica aguardando "
            "o líder: não é desfeita e a equipe não leva devolução",
            agora.endswith("--verbose") and rec.ultimo(p, "tf", "pronto_com_lider") and not eventos(p, "devolvida")
            and not rec.ultimo(p, "tf", "feita"), out[-700:])


def out_t_lider(texto):
    """Só as linhas 'Para o líder' de uma saída."""
    return "\n".join(l for l in texto.splitlines() if "Para o líder" in l)


def main():
    for t in (t1_planejar, t2_testes_primeiro, t3_lint_fim_da_equipe, t4_garantir, t5_triagem_devolver, t6_entrega,
              t7_operar, t8_agente_unico, t9_silencio_ingles, t10_contrato_antigo, t11_ajustes, t12_auditoria9,
              t13_auditoria10, t14_auditoria11, t15_auditoria12,
              t16_auditoria13, t17_auditoria14, t18_auditoria15, t19_auditoria16):
        try:
            t()
        except Exception as exc:  # noqa: BLE001
            import traceback
            traceback.print_exc()
            confere(f"{t.__name__} rodou até o fim", False, exc)
    shutil.rmtree(TMP, ignore_errors=True)
    for p in rec.pastas:
        shutil.rmtree(p, ignore_errors=True)
    print("\nTUDO CERTO" if not falhas else f"\n{len(falhas)} FALHA(S): " + "; ".join(falhas))
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(main())
