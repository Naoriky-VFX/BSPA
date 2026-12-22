#!/usr/bin/env python3
"""Teste local da 5.7.5 (passagem de trabalho em cascata, coordenada pelo Opus): testes de COMPORTAMENTO.
Quatro IAs zerando uma a uma, sem IA real, sem cota gasta, sem janela e sem notificação.
Uso: python fontes/testar_575.py"""
import json
import os
import sys
import tempfile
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
CASA = Path(tempfile.mkdtemp(prefix="bspa-casa575-"))
os.environ["BSPA_CASA"] = str(CASA)
os.environ["HABBLAUD_PORT"] = "9"
from testar_sugestoes import confere, falhas  # noqa: E402
from testar_risco import rodar, pastas, banco_opencode  # noqa: E402
from testar_recuperacao import exemplos  # noqa: E402
import bspa  # noqa: E402


def projeto4(categoria="G"):
    """Projeto com as 4 IAs (contrato sem metodologia), no modo pedido."""
    pasta = Path(tempfile.mkdtemp(prefix="bspa-575-"))
    pastas.append(pasta)
    for d in ("backend", "frontend", "testes", "contratos"):
        (pasta / d).mkdir()
    rodar("contrato", "criar", "--pasta", pasta, "--forcar")
    c = contrato(pasta)
    c["categoria"] = categoria
    gravar(pasta, c)
    return pasta


def contrato(pasta):
    return json.loads((pasta / ".bspa" / "contrato.json").read_text(encoding="utf-8"))


def gravar(pasta, c):
    (pasta / ".bspa" / "contrato.json").write_text(json.dumps(c, ensure_ascii=False), encoding="utf-8")


def itens(pasta, ia, lista):
    (pasta / ".bspa" / f"itens-{ia}.json").write_text(json.dumps({"equipe": ia, "itens": lista}, ensure_ascii=False),
                                                      encoding="utf-8")


def cotas(pasta, nome, claude=20, codex=95, gemini=0.6, pedidos=150, limitado=False):
    env = exemplos(pasta.parent / (pasta.name + "-" + nome), claude_pct=claude, codex_pct=codex, gemini_resto=gemini,
                   outro_resto=gemini)
    env["BSPA_OPENCODE_DB"] = banco_opencode(pasta.parent / (pasta.name + f"-{nome}.db"), pedidos,
                                             3_600_000 if limitado else None)
    return env


def eventos(pasta, nome):
    arq = pasta / ".bspa" / "registro.jsonl"
    return [json.loads(l) for l in arq.read_text(encoding="utf-8").splitlines() if nome in l] if arq.exists() else []


def t1_cascata_quatro_ias():
    print("\n--- 1: cascata com 4 IAs zerando uma a uma (autônomo: o Opus decide, aplica e avisa) ---")
    pasta = projeto4("AE")
    itens(pasta, "codex", [{"n": 1, "texto": "rotas", "estado": "feito", "arquivos": ["backend/a.py"]},
                           {"n": 2, "texto": "motor de busca [difícil]", "estado": "nao", "arquivos": ["backend/b.py"]},
                           {"n": 3, "texto": "relatórios", "estado": "nao", "arquivos": ["backend/c.py"]}])
    itens(pasta, "antigravity", [{"n": 1, "texto": "tela inicial", "estado": "feito", "arquivos": ["frontend/i.js"]},
                                 {"n": 2, "texto": "tela de busca", "estado": "nao", "arquivos": ["frontend/b.js"]}])
    v0 = contrato(pasta)["versao"]
    # Passo 1: o Codex zera. Antigravity (50% livre) tem mais cota que o OpenCode (30%): ele recebe.
    rc, out = rodar("substituir", "--pasta", pasta, "--equipe", "codex", "--sem-real", env=cotas(pasta, "c1"))
    c = contrato(pasta)
    confere("Codex zerado: o Opus passa a parte para o Antigravity (a mais cota livre), aplicado",
            "O Opus indica: a parte de codex vai para antigravity" in out and c["versao"] == v0 + 1
            and "backend/b.py" in c["areas"]["antigravity"] and c["areas"]["codex"] == [], out[-1500:])
    confere("autônomo: ninguém pergunta, nada de 'com o ok' para a pessoa", "com o ok" not in out
            and "Modo guiado: nada foi mudado" not in out and "Posso" not in out, out[-1500:])
    avisos = (pasta / ".bspa" / "avisos.jsonl").read_text(encoding="utf-8") if (pasta / ".bspa" / "avisos.jsonl").exists() else ""
    confere("5.7.6: passagem em SILÊNCIO (nada para a pessoa; só no registro interno)", "passou a parte dele" not in out
            and "nada a responder" not in out and "Codex sem cota: o Opus passou a parte dele para o Antigravity" in avisos, out[-800:])
    pac = list((pasta / ".bspa" / "passagens").glob("pacote-v*-codex-para-antigravity.md"))
    texto = pac[0].read_text(encoding="utf-8") if pac else ""
    confere("pacote de passagem com feito, falta item por item, decisões, área, próximos passos e cadeia",
            all(x in texto for x in ("## O que já foi feito", "- rotas [backend/a.py]", "## O que falta, item por item",
                                     "- motor de busca [difícil] [backend/b.py]", "## Decisões tomadas",
                                     "## Área e arquivos que passam a ser seus", "## Próximos passos",
                                     "## Cadeia da passagem", "Codex -> Antigravity", "você vai assumir esta parte do Codex")), texto)
    tarefa = (pasta / ".bspa" / "tarefas" / f"divisao-v{v0 + 1}-antigravity.md").read_text(encoding="utf-8")
    confere("a tarefa do Antigravity traz o pacote (só começa depois de recebê-lo)", "PACOTE DE PASSAGEM" in tarefa
            and "leia antes de começar" in tarefa, tarefa[:400])
    confere("registro: evento 'passagem' com a cadeia", any(e.get("evento") == "passagem" and e.get("cadeia") == "codex -> antigravity"
                                                             for e in eventos(pasta, "passagem")))
    # Passo 2: o Antigravity também zera. Sobra o OpenCode (básico): a trava de nível se abre sozinha.
    rc, out = rodar("substituir", "--pasta", pasta, "--equipe", "antigravity", "--sem-real", env=cotas(pasta, "c2", gemini=0.05))
    c = contrato(pasta)
    confere("Antigravity zerado: o trabalho dele + o herdado do Codex vai para o OpenCode",
            "O Opus indica: a parte de antigravity vai para opencode" in out and "trabalho herdado" in out
            and all(a in c["areas"]["opencode"] for a in ("backend/b.py", "backend/c.py", "frontend/b.js")), out[-1800:])
    confere("trava de nível liberada sozinha e registrada, em silêncio", "Trava de nível liberada" not in out
            and eventos(pasta, "trava_nivel_liberada"), out[-1500:])
    pac = list((pasta / ".bspa" / "passagens").glob("pacote-v*-antigravity-para-opencode.md"))
    texto = pac[0].read_text(encoding="utf-8") if pac else ""
    confere("pacote com a cadeia Codex -> Antigravity -> OpenCode e o item herdado marcado", "Codex -> Antigravity -> OpenCode" in texto
            and "(herdado de Codex)" in texto and "tela de busca" in texto, texto)
    confere("item difícil numa IA básica: revisão do Claude no plano, sem aviso", "Revisão do Claude no final registrada" in out
            and "⚠" not in out
            and list((pasta / ".bspa" / "tarefas").glob("revisao-v*-claude.md"))
            and "REVISÃO do Claude" in (pasta / ".bspa" / "lider.md").read_text(encoding="utf-8"), out[-800:])
    # Passo 3: o OpenCode bate no limite grátis. Ninguém mais tem cota: o Claude (líder) pega tudo, por último.
    rc, out = rodar("substituir", "--pasta", pasta, "--equipe", "opencode", "--sem-real",
                    env=cotas(pasta, "c3", gemini=0.05, limitado=True))
    c = contrato(pasta)
    confere("OpenCode no limite: nenhuma outra com cota, o Claude pega tudo por último", "3) O Claude faz com a própria equipe" in out
            and all(a in c["areas"]["claude"] for a in ("backend/b.py", "backend/c.py", "frontend/b.js")), out[-1800:])
    pac = list((pasta / ".bspa" / "passagens").glob("pacote-v*-opencode-para-claude.md"))
    texto = pac[0].read_text(encoding="utf-8") if pac else ""
    confere("cadeia completa: Codex -> Antigravity -> OpenCode -> Claude", "Codex -> Antigravity -> OpenCode -> Claude" in texto, texto[:600])
    rc, out = rodar("retomar", "--pasta", pasta, env=cotas(pasta, "c4", gemini=0.05, limitado=True))
    confere("retomar mostra as passagens para o Opus acompanhar", "Passagens por cota" in out
            and "codex -> antigravity -> opencode -> claude" in out, out[:1500])


def t1b_guiado_continua_guiado():
    print("\n--- 1b: no G escolhido pela pessoa, o comportamento guiado continua (propõe, sem mudar) ---")
    pasta = projeto4("G")
    itens(pasta, "codex", [{"n": 1, "texto": "rotas", "estado": "nao", "arquivos": ["backend/a.py"]}])
    v0 = contrato(pasta)["versao"]
    rc, out = rodar("substituir", "--pasta", pasta, "--equipe", "codex", "--sem-real", env=cotas(pasta, "g"))
    confere("guiado: o Opus indica a IA, mas nada muda sem o ok", "O Opus indica: a parte de codex vai para antigravity" in out
            and "Modo guiado: nada foi mudado" in out and contrato(pasta)["versao"] == v0
            and not list((pasta / ".bspa").glob("passagens/*.md")), out[-1200:])
    rc, out = rodar("dividir", "--pasta", pasta, "--de", "codex", "--para", "antigravity", "--aplicar", "--forcar", env=cotas(pasta, "g2"))
    confere("com o ok (--aplicar), a passagem sai com o pacote", list((pasta / ".bspa").glob("passagens/pacote-*.md"))
            and "Pacote de passagem para antigravity" in out, out[-800:])


def t2_pausa_quando_nem_o_claude_tem():
    print("\n--- 2: se nem o Claude tiver cota (leitura real), vale a pausa com retomada ---")
    pasta = projeto4("A")
    itens(pasta, "codex", [{"n": 1, "texto": "rotas", "estado": "nao", "arquivos": ["backend/a.py"]}])
    rc, out = rodar("substituir", "--pasta", pasta, "--equipe", "codex", "--sem-real",
                    env=cotas(pasta, "p", claude=95, gemini=0.05, limitado=True))
    confere("todas sem cota: pausa (sem pergunta)", "4) Pausar codex" in out and eventos(pasta, "equipe_pausada"), out[-800:])


def t3_trava_no_dia_a_dia():
    print("\n--- 3: a trava de nível continua no dia a dia (cota que não acabou de verdade) ---")
    pasta = projeto4("A")
    itens(pasta, "codex", [{"n": 1, "texto": "rotas", "estado": "nao", "arquivos": ["backend/a.py"]}])
    rc, out = rodar("substituir", "--pasta", pasta, "--equipe", "codex", "--sem-real", "--forcar",
                    env=cotas(pasta, "t", codex=50, gemini=0.05, pedidos=0))
    confere("Codex em 50% (--forcar): o OpenCode básico não pega à toa; o Claude faz", "Trava de nível: opencode" in out
            and "3) O Claude faz com a própria equipe" in out and not eventos(pasta, "trava_nivel_liberada"), out[-1200:])


def t4_metodologia_e_ingles():
    print("\n--- 4: na 12 (Antigravity zerado) o OpenCode recebe; textos em inglês ---")
    pasta = Path(tempfile.mkdtemp(prefix="bspa-575-12-"))
    pastas.append(pasta)
    for d in ("backend", "frontend", "testes", "contratos"):
        (pasta / d).mkdir()
    rodar("contrato", "criar", "--pasta", pasta, "--metodo", "12", "--categoria", "AE")
    itens(pasta, "antigravity", [{"n": 1, "texto": "tela", "estado": "nao", "arquivos": ["frontend/a.js"]}])
    rc, out = rodar("substituir", "--pasta", pasta, "--equipe", "antigravity", "--sem-real", "--en",
                    env=cotas(pasta, "e", gemini=0.05, pedidos=0))
    confere("12: OpenCode recebe a parte do Antigravity (não o Claude)", "Opus picks: antigravity's part goes to opencode" in out
            and "Level lock opened" not in out and "handed its part" not in out, out[-1500:])
    confere("--en sem 'livre' em português", "% livre" not in out and "% free" in out, out[-1500:])
    pac = list((pasta / ".bspa" / "passagens").glob("*.md"))
    confere("pacote em inglês com --en", pac and "# HANDOFF PACKAGE" in pac[0].read_text(encoding="utf-8"))


def t5_documentos():
    print("\n--- 5: a regra da cascata aparece no SKILL, NUCLEO, READMEs e PDFs ---")
    for arq, chave in (("plugin/bspa/skills/bspa/SKILL.md", "pacote de passagem"), ("kit/NUCLEO.md", "pacote de passagem"),
                       ("kit/NUCLEO.en.md", "handoff package"), ("README.pt-BR.md", "pacote de passagem"),
                       ("README.md", "handoff package")):
        confere(f"{arq}: cita a passagem em cascata", chave in (RAIZ / arq).read_text(encoding="utf-8").lower())
    try:
        from pypdf import PdfReader
    except ImportError:
        confere("pypdf instalado", False)
        return
    pt = " ".join(" ".join((p.extract_text() or "").split()) for p in PdfReader(str(RAIZ / "docs" / "Metodologia_BSPA.pdf")).pages)
    en = " ".join(" ".join((p.extract_text() or "").split()) for p in PdfReader(str(RAIZ / "docs" / "BSPA_Methodology.en.pdf")).pages)
    confere("PDFs pt e en: cascata com pacote", "pacote de passagem" in pt and "handoff package" in en)


def main():
    t1_cascata_quatro_ias()
    t1b_guiado_continua_guiado()
    t2_pausa_quando_nem_o_claude_tem()
    t3_trava_no_dia_a_dia()
    t4_metodologia_e_ingles()
    t5_documentos()
    total = len(falhas)
    print(f"\n{'TUDO CERTO' if not total else f'{total} FALHA(S)'}")
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main())
