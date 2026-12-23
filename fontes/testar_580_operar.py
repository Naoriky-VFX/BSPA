#!/usr/bin/env python3
"""Teste local da 5.8.0 (M5): triagem automática (bug pontual x mudança de produto) e Operar (logs -> grupos ->
hipótese -> issue -> triagem). Testes de COMPORTAMENTO com projetos falsos. Sem IA, sem cota, sem rede; o gh é
sempre falso (injetado). Uso: python fontes/testar_580_operar.py"""
import json
import os
import sys
import tempfile
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
sys.path.insert(0, str(AQUI))
for _v in ("BSPA_SEM_NOTIFICACAO", "BSPA_SEM_FABLE_AUTO", "BSPA_SEM_NAVEGADOR", "BSPA_SEM_VOLTA_AUTO", "BSPA_SEM_REDE"):
    os.environ[_v] = "1"
from testar_sugestoes import confere, falhas  # noqa: E402
sys.path.insert(0, str(RAIZ / "kit"))
import bspa_operar as op  # noqa: E402

TMP = Path(tempfile.mkdtemp(prefix="bspa-580-"))
CONTRATO = {"versao": 3, "contratos": "contratos/",
            "areas": {"claude": ["contratos/", "package.json", "README.md"], "codex": ["backend/"],
                      "antigravity": ["frontend/"], "opencode": ["testes/"]}}


def projeto(nome, contrato=True):
    p = TMP / nome
    (p / ".bspa").mkdir(parents=True)
    for d in ("backend", "frontend", "contratos"):
        (p / d).mkdir()
    (p / "backend" / "pedidos.py").write_text(
        "def salvar(itens, qtd):\n    total = len(itens)\n    return total / qtd\n", encoding="utf-8")
    if contrato:
        (p / ".bspa" / "contrato.json").write_text(json.dumps(CONTRATO), encoding="utf-8")
    return p


def fotografia(p):
    """Arquivos fora de .bspa/ com tamanho e data: para provar que nada foi escrito fora."""
    return {str(a.relative_to(p)): (a.stat().st_size, a.stat().st_mtime_ns) for a in p.rglob("*")
            if a.is_file() and not ({".bspa", "logs"} & set(a.relative_to(p).parts))}   # logs/ = escritos pelo próprio teste


# =========================================================================== TRIAGEM
print("Triagem")
P = projeto("triagem")
antes = fotografia(P)

TB = ("Ao salvar o pedido quebrou:\nTraceback (most recent call last):\n"
      '  File "backend/pedidos.py", line 3, in salvar\n    return total / qtd\nZeroDivisionError: division by zero')
r = op.triar(P, TB, tarefa_id="7")
confere("bug com traceback numa área = bug", r["tipo"] == "bug", r)
confere("equipe dona pelo contrato (backend/ = codex)", r["equipe_dona"] == "codex", r.get("equipe_dona"))
confere("próximo = devolver para codex na tarefa 7",
        r["proximo"].get("acao") == "devolver" and r["proximo"].get("equipe") == "codex" and r["proximo"].get("tarefa_id") == "7",
        r["proximo"])
confere("sinais têm peso (auditável)", r["sinais"] and all("peso" in s and "lado" in s for s in r["sinais"]), r["sinais"])
confere("confiança entre 0 e 1", 0 < r["confianca"] <= 1, r["confianca"])

r = op.triar(P, "Adicionar um novo campo 'telefone' no cadastro de clientes (frontend/cadastro.tsx).")
confere("pedido de campo novo = mudança", r["tipo"] == "mudanca", (r["tipo"], r["sinais"]))
confere("mudança -> contrato_mudar afetando antigravity",
        r["proximo"].get("acao") == "contrato_mudar" and r["proximo"].get("afeta") == ["antigravity"], r["proximo"])

r = op.triar(P, "Precisa mudar o tipo Pedido em contratos/tipos.ts para ter desconto.")
confere("mexe em contratos/ = mudança", r["tipo"] == "mudanca" and any(s["sinal"] == "toca_contratos" for s in r["sinais"]),
        (r["tipo"], r["sinais"]))

r = op.triar(P, "A tela frontend/lista.tsx e a rota backend/api.py precisam passar a usar paginação.")
confere("duas áreas = mudança, sem dona única", r["tipo"] == "mudanca" and r["equipe_dona"] is None, (r["tipo"], r["equipe_dona"]))
confere("afeta as duas equipes", sorted(r["proximo"].get("afeta") or []) == ["antigravity", "codex"], r["proximo"])

r = op.triar(P, "O teste de pronto teria de mudar: o cliente quer que o desconto seja 15% e não 10% em backend/preco.py.")
confere("contradiz o teste de pronto = mudança", r["tipo"] == "mudanca"
        and any(s["sinal"] == "contradiz_teste_de_pronto" for s in r["sinais"]), (r["tipo"], r["sinais"]))

r_vago = op.triar(P, "Dá uma olhada na parte de relatórios, acho que pode melhorar.", equipe="codex", tarefa_id="9")
confere("texto vago = indeciso", r_vago["tipo"] == "indeciso", r_vago["tipo"])
confere("indeciso traz pergunta_ia curta e fechada",
        r_vago["pergunta_ia"] and '"bug"' in r_vago["pergunta_ia"] and len(r_vago["pergunta_ia"]) < 900, r_vago["pergunta_ia"])
confere("padrão seguro com dona única = bug (devolver provisório)",
        r_vago["padrao_seguro"] == "bug" and r_vago["proximo"].get("acao") == "devolver" and r_vago["proximo"].get("provisorio"),
        (r_vago["padrao_seguro"], r_vago["proximo"]))
r = op.triar(P, "Revejam isso aí quando der.")
confere("padrão seguro sem dona = mudança", r["tipo"] == "indeciso" and r["padrao_seguro"] == "mudanca", r)

STACK_JS = ("TypeError: Cannot read properties of undefined (reading 'nome')\n"
            "    at render (frontend/perfil.js:10:5)\n    at node:internal/process/task_queues:95:5")
r = op.triar(P, STACK_JS, origem="operar")
confere("origem operar com stack = bug da antigravity", r["tipo"] == "bug" and r["equipe_dona"] == "antigravity"
        and any(s["sinal"] == "origem_com_pilha" for s in r["sinais"]), (r["tipo"], r["equipe_dona"], r["sinais"]))

r = op.triar(P, "Depois do deploy novo, o botão novo de salvar não funciona: erro ao salvar, "
                "TypeError: x is undefined em frontend/salvar.js")
confere("'novo' dentro de relato de defeito continua bug (não é gatilho de palavra)", r["tipo"] == "bug", (r["tipo"], r["sinais"]))

r = op.triar(P, "FAILED testes/test_login.py::test_senha - AssertionError: esperado 200, veio 500", origem="gate",
             arquivos=["backend/login.py"], teste="python -m pytest testes/test_login.py", contrato=CONTRATO)
confere("reprovação de gate com teste = bug; contrato passado direto", r["tipo"] == "bug" and r["equipe_dona"] in ("codex", None)
        and r["proximo"]["acao"] in ("devolver", "lider_corrige"), (r["tipo"], r["equipe_dona"]))

r = op.triar(P, "package.json: adicionar a dependência zod para validar formulários.")
confere("arquivo geral do líder + pedido = mudança, dona claude", r["tipo"] == "mudanca" and r["equipe_dona"] == "claude",
        (r["tipo"], r["equipe_dona"]))

r = op.triar(P, "The checkout should now support coupons instead of gift cards.", en=True)
confere("inglês: pedido novo = mudança, texto em inglês", r["tipo"] == "mudanca" and "change" in r["motivo"], r["motivo"])

r = op.triar(P, "Regressão: o login voltou a falhar em backend/auth.py, esperado 200 e veio 500.")
confere("regressão com esperado = bug codex", r["tipo"] == "bug" and r["equipe_dona"] == "codex", (r["tipo"], r["sinais"]))

P2 = projeto("sem-contrato", contrato=False)
r = op.triar(P2, TB, equipe="codex")
confere("sem contrato: usa a equipe informada, não quebra", r["tipo"] == "bug" and r["equipe_dona"] == "codex", r)

r = op.triar(P, "quebrou o login, token=abc123SECRETO99 em backend/auth.py")
gravado = (P / r["relatorio"]).read_text(encoding="utf-8")
confere("segredo do texto não vai para o arquivo da triagem", "abc123SECRETO99" not in gravado, gravado[:200])

# ids, gravação, listar, decidir, fechar
arqs = list((P / ".bspa" / "triagem").glob("tri-*.json"))
linhas = (P / ".bspa" / "triagem.jsonl").read_text(encoding="utf-8").splitlines()
confere("cada triagem tem arquivo próprio e linha no jsonl", len(arqs) == len(linhas) == 14 and len({a.name for a in arqs}) == 14,
        (len(arqs), len(linhas)))
lst = op.listar(P)
confere("listar abertas = todas", len(lst["itens"]) == 14, len(lst["itens"]))
d = op.decidir(P, r_vago["id"], "mudanca", por="lider")
reg = json.loads((P / ".bspa" / "triagem" / f"{r_vago['id']}.json").read_text(encoding="utf-8"))
confere("decidir grava tipo, quem decidiu e novo próximo",
        d["situacao"] == "passou" and reg["tipo"] == "mudanca" and reg["decidido_por"] == "lider"
        and reg["proximo"]["acao"] == "contrato_mudar" and reg["tipo_script"] == "indeciso", reg)
confere("decidir com tipo inválido = falhou", op.decidir(P, r_vago["id"], "talvez")["situacao"] == "falhou")
op.fechar(P, r_vago["id"], nota="virou spec v4")
confere("fechar tira da lista de abertas", len(op.listar(P)["itens"]) == 13 and len(op.listar(P, abertas=False)["itens"]) == 14)
confere("decidir/fechar de id inexistente não levanta", op.fechar(P, "tri-nao-existe")["situacao"] == "falhou")
confere("resumo da triagem em pt e en", "Triagem" in op.resumo(r_vago) and "Triage" in op.resumo(r_vago, en=True))
confere("triagem não escreve fora de .bspa/", fotografia(P) == antes)

# =========================================================================== OPERAR
print("Operar")
O = projeto("operar")
(O / "logs").mkdir()
(O / ".git").mkdir()
(O / ".git" / "config").write_text('[remote "origin"]\n\turl = https://github.com/exemplo/app.git\n', encoding="utf-8")


def tb(n, uid):
    return (f"2026-12-23 10:0{n}:00 ERROR falhou ao salvar trace_id=abc{n}def999\n"
            "Traceback (most recent call last):\n"
            '  File "/usr/lib/python3/site-packages/flask/app.py", line 900, in dispatch\n    return f()\n'
            '  File "backend/pedidos.py", line 3, in salvar\n    return total / qtd\n'
            f"KeyError: 'pedido-{uid}' api_key=sk-ABCDEFGH12345678 password=hunter2\n")


texto = ("2026-12-23 10:00:00 INFO subiu\n" + tb(1, "11111111-2222-3333-4444-555555555555") + tb(2, 98765)
         + tb(3, 4) + "2026-12-23 10:05:00 INFO ok, 0 errors\n"
         "Error: conexão recusada no banco 10.0.0.5:5432\n    at conectar (frontend/db.js:22:7)\n    at main (frontend/index.js:3:1)\n")
(O / "logs" / "app.log").write_text(texto, encoding="utf-8")
(O / "logs" / "api.jsonl").write_text(
    json.dumps({"level": "info", "msg": "ok"}) + "\n"
    + json.dumps({"level": "error", "msg": "timeout ao chamar pagamento 5000ms", "trace_id": "t-aaa111",
                  "timestamp": "2026-12-23T10:06:00Z", "stack": "Error: timeout\n    at pagar (backend/pag.js:8:3)"}) + "\n"
    + json.dumps({"level": 50, "msg": "timeout ao chamar pagamento 7000ms", "trace_id": "t-bbb222",
                  "error": {"type": "Error", "message": "timeout ao chamar pagamento 7000ms",
                            "stack": "Error: timeout\n    at pagar (backend/pag.js:9:3)"}}) + "\n"
    + "{json quebrado\n", encoding="utf-8")
antes_o = fotografia(O)
FALSO = TMP / "gh-falso.py"
ANOT = TMP / "gh-falso.jsonl"
FALSO.write_text("import json, sys\n"
                 f"open(r'{ANOT}', 'a', encoding='utf-8').write(json.dumps(sys.argv[1:]) + chr(10))\n"
                 "print('https://github.com/exemplo/app/issues/1' if 'create' in sys.argv else 'Logged in')\n", encoding="utf-8")
GH = {"gh": [sys.executable, str(FALSO)], "git": None}


def chamadas_gh():
    return [json.loads(l) for l in ANOT.read_text(encoding="utf-8").splitlines()] if ANOT.exists() else []


lido = op.ler_logs(O)
evs = lido["eventos"]
confere("descobre logs/ sozinho (texto e JSON-lines)", sorted(lido["arquivos"]) == ["logs/api.jsonl", "logs/app.log"], lido["arquivos"])
g = op.agrupar(evs)
gr = {x["tipo"]: x for x in g["grupos"]}
confere("3 tracebacks iguais com ids diferentes = 1 grupo de 3", gr.get("KeyError", {}).get("contagem") == 3, g["grupos"])
confere("erro de Node diferente = outro grupo de 1", gr.get("Error", {}).get("contagem") in (1, 2) and len(g["grupos"]) >= 3,
        [(x["tipo"], x["mensagem"], x["contagem"]) for x in g["grupos"]])
confere("JSON-lines: os dois timeouts (ms diferentes) caem no mesmo grupo",
        any(x["contagem"] == 2 and "timeout" in x["mensagem"] for x in g["grupos"]), [(x["mensagem"], x["contagem"]) for x in g["grupos"]])
confere("grupo aponta o arquivo:linha do projeto (pula a biblioteca)",
        gr["KeyError"]["arquivo"] == "backend/pedidos.py" and gr["KeyError"]["linha"] == 3, gr["KeyError"])
confere("trace_id e primeira/última ocorrência", gr["KeyError"]["trace_id"].startswith("abc")
        and gr["KeyError"]["primeira"] < gr["KeyError"]["ultima"], gr["KeyError"])
confere("segredo mascarado no exemplo do grupo", "sk-ABCDEFGH" not in gr["KeyError"]["exemplo"]
        and "hunter2" not in gr["KeyError"]["exemplo"], gr["KeyError"]["exemplo"])
confere("normalização: ids, uuids, números e aspas viram marcador",
        op._normalizar("pedido 'x-1' 11111111-2222-3333-4444-555555555555 em 42ms") == op._normalizar("pedido 'y-9' aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee em 7ms"))
confere("'0 errors' não conta como erro", not any("0 errors" in e["mensagem"] for e in evs))

# leitura incremental
de_novo = op.ler_logs(O)
confere("segunda leitura sem nada novo = nada", de_novo["eventos"] == [] and de_novo["linhas_novas"] == 0, de_novo)
with open(O / "logs" / "app.log", "a", encoding="utf-8") as f:
    f.write("2026-12-23 11:00:00 INFO tudo certo\n2026-12-23 11:00:01 ERROR falha ao enviar e-mail para 33 clientes\n")
inc = op.ler_logs(O)
confere("acrescentou linhas = lê só as novas", inc["linhas_novas"] == 2 and len(inc["eventos"]) == 1, inc)

# rotação: arquivo trocado (outro inode) ou encolhido recomeça do zero
ROT = O / "logs" / "rot.log"
ROT.write_text("2026-12-23 ERROR primeiro defeito grande " + "x" * 200 + "\n", encoding="utf-8")
op.ler_logs(O, caminhos=[ROT])
ROT.write_text("ERROR curto\n", encoding="utf-8")
rot = op.ler_logs(O, caminhos=[ROT])
confere("arquivo que encolheu (rotação) é lido do começo", len(rot["eventos"]) == 1 and "curto" in rot["eventos"][0]["mensagem"]
        and any("rotacion" in a for a in rot["achados"]), rot)

# binário e enorme não derrubam
(O / "logs" / "lixo.log").write_bytes(b"\x00\x01\x02\xff" * 5000 + b"\n")
BIG = TMP / "grande"
BIG.mkdir()
with open(BIG / "enorme.log", "w", encoding="utf-8") as f:
    for i in range(200000):
        f.write(f"2026-12-23 12:00:00 INFO linha {i} " + "y" * 40 + "\n")
    f.write("2026-12-23 12:59:59 ERROR ultimo erro do arquivo enorme\n")
grande = op.ler_logs(O, caminhos=[BIG / "enorme.log"], max_linhas=500)
confere("log enorme: lê do fim, acha o último erro, não trava", grande["situacao"] == "passou" and len(grande["eventos"]) == 1
        and any("fim" in a for a in grande["achados"]), grande["motivo"])
bin_ = op.ler_logs(O, caminhos=[O / "logs" / "lixo.log"])
confere("log binário é pulado sem derrubar", bin_["situacao"] == "passou" and any("bin" in a for a in bin_["achados"]), bin_)

# operar completo, issue, triagem, gh falso
O2 = projeto("operar2")
(O2 / "logs").mkdir()
(O2 / ".git").mkdir()
(O2 / ".git" / "config").write_text('[remote "origin"]\n\turl = https://github.com/exemplo/app.git\n', encoding="utf-8")
(O2 / "logs" / "app.log").write_text(tb(1, 1) + tb(2, 2) + tb(3, 3), encoding="utf-8")
antes_o2 = fotografia(O2)
res = op.operar(O2, github=False, ferramentas=GH)
confere("operar abre issue para o grupo novo", len(res["issues"]) == 1, res["motivo"])
md = (O2 / res["issues"][0]["arquivo"]).read_text(encoding="utf-8")
confere("issue tem prioridade, label bug, contagem, hipótese e arquivo provável",
        "bug" in md and "3" in md and "backend/pedidos.py:3" in md and "return total / qtd" in md, md)
confere("segredo mascarado na issue", "sk-ABCDEFGH12345678" not in md and "hunter2" not in md, md)
confere("gh falso NÃO chamado com github=False", chamadas_gh() == [])
confere("issue nova passa pela triagem (bug da codex)", res["triagens"] and res["triagens"][0]["tipo"] == "bug"
        and res["triagens"][0]["equipe_dona"] == "codex", res["triagens"])
confere("plugins_sugeridos = sentry e como_agendar sem agendar", res["plugins_sugeridos"] == ["sentry"]
        and "bspa.py operar" in res["como_agendar"], res["plugins_sugeridos"])
confere("relatório gravado em .bspa/operar/relatorio.md", (O2 / ".bspa" / "operar" / "relatorio.md").exists())
with open(O2 / "logs" / "app.log", "a", encoding="utf-8") as f:
    f.write(tb(4, 4))
res2 = op.operar(O2, github=True, ferramentas=GH)
confere("mesmo grupo de novo = issue não repetida", res2["issues"] == [] and chamadas_gh() == [], res2["motivo"])

# anomalia 3x: grupo com issue fechada volta 3x mais = issue nova (-2), agora no GitHub falso
op.fechar_issue(O2, res["issues"][0]["id"])
with open(O2 / "logs" / "app.log", "a", encoding="utf-8") as f:
    f.write(tb(5, 5) + tb(6, 6) + tb(7, 7))
res3 = op.operar(O2, github=True, ferramentas=GH)
confere("taxa subiu 3x = anomalia", res3["grupos"] and res3["grupos"][0]["anomalia"] == "taxa_3x", res3["grupos"])
confere("grupo piorado com issue fechada abre outra issue", len(res3["issues"]) == 1 and res3["issues"][0]["id"].endswith("-2"),
        res3["issues"])
cg = chamadas_gh()
confere("gh falso chamado com github=True (auth + issue create com label)",
        any(c[:2] == ["auth", "status"] for c in cg) and any(c[:2] == ["issue", "create"] and "bug" in c for c in cg), cg)
confere("url do GitHub guardada", res3["issues"][0]["github"].startswith("https://github.com/"), res3["issues"])
res4 = op.abrir_issues(O2, [dict(res3["grupos"][0], assinatura="outra", id="zz", novo=True)], github=True,
                       ferramentas={"gh": None, "git": None})
confere("sem gh: issue só local, motivo registrado, segue", len(res4["novas"]) == 1 and "gh" in res4["github_motivo"], res4)
confere("operar não escreve fora de .bspa/", fotografia(O2) == antes_o2 and fotografia(O) == antes_o)

# 5.8.0 (integrador): defeito descrito por contexto (sintoma), sem virar gatilho de palavra solta
for txt in ("a tela de login devolve 500 quando a senha tem acento", "the login page returns 500 when the password has an accent",
            "tela branca ao abrir o painel", "o botão salvar não salva nada", "o app congela ao enviar foto",
            "quando o carrinho está vazio o total fica errado", "the report doesn't load after the update"):
    r = op.triar(P, txt)
    confere(f"sintoma de defeito vira bug: {txt[:40]}", r["tipo"] == "bug" and "sintoma_de_defeito" in [x["sinal"] for x in r["sinais"]], r["sinais"])
for txt in ("passar a devolver 404 em vez de 200 na rota de busca", "queremos que a rota passe a retornar 201 em vez de 200"):
    r = op.triar(P, txt)
    confere(f"pedido com código HTTP continua mudança: {txt[:40]}", r["tipo"] == "mudanca"
            and "sintoma_de_defeito" not in [x["sinal"] for x in r["sinais"]], r["sinais"])
r = op.triar(P, "a página de busca")
confere("palavra solta (página) não acende sintoma", "sintoma_de_defeito" not in [x["sinal"] for x in r["sinais"]], r["sinais"])

V = projeto("vazio")
vz = op.operar(V)
confere("sem logs = pulado com motivo", vz["situacao"] == "pulado" and vz["motivo"] and vz["plugins_sugeridos"] == ["sentry"], vz)
confere("resumo do operar em pt e en", "Operar" in op.resumo(res3) and "Operate" in op.resumo(vz, en=True))
h = op.hipotese({"tipo": "Erro", "mensagem": "algo estranho", "contagem": 2}, V)
confere("hipótese sem pilha = a confirmar + pergunta_ia", "confirmar" in h["causa"] and h["pergunta_ia"], h)
confere("entrada estranha não levanta", op.agrupar(None)["grupos"] == [] and op.triar(TMP / "nao-existe", None)["tipo"] == "indeciso"
        and op.ler_logs(TMP / "nao-existe")["situacao"] == "pulado")

print()
if falhas:
    print(f"{len(falhas)} FALHA(S)")
    sys.exit(1)
print("TUDO CERTO")
