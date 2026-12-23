#!/usr/bin/env python3
"""Teste local da 5.7.4 (correções da quarta auditoria, 23/12): testes de COMPORTAMENTO.
Nenhuma IA real, nenhuma cota gasta, nenhuma janela e nenhuma notificação: cotas de exemplo e equipes no simulador.
Uso: python fontes/testar_574.py"""
from datetime import datetime, timedelta, timezone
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
CASA = Path(tempfile.mkdtemp(prefix="bspa-casa574-"))
os.environ["BSPA_CASA"] = str(CASA)
os.environ["HABBLAUD_PORT"] = "9"
from testar_sugestoes import confere, falhas  # noqa: E402
from testar_risco import rodar, cotas_env, pastas  # noqa: E402
import bspa  # noqa: E402


def projeto(metodo="08"):
    pasta = Path(tempfile.mkdtemp(prefix="bspa-574-"))
    pastas.append(pasta)
    for d in ("backend", "frontend", "testes", "contratos"):
        (pasta / d).mkdir()
    rodar("contrato", "criar", "--pasta", pasta, "--metodo", metodo, "--categoria", "AE")
    return pasta


def medidas_reais_de_hoje():
    """As cotas reais lidas na quarta auditoria (22/12 17:49): Antigravity com 19% livre na semana."""
    hora = bspa._hora()
    volta = (datetime.now(timezone(timedelta(hours=-3))) + timedelta(days=1)).isoformat(timespec="seconds")  # sempre no futuro (data fixa vencia)
    return {"claude": bspa._medida("claude", [{"pct": 48, "janela": "5h", "volta": volta},
                                              {"pct": 11, "janela": "semana", "volta": volta}], "t", hora),
            "codex": bspa._medida("codex", [{"pct": 100, "janela": "semana", "volta": volta},
                                            {"pct": 0, "janela": "5h", "volta": volta}], "t", hora),
            "antigravity": bspa._medida("antigravity", [{"pct": 3.3, "janela": "5h", "volta": volta},
                                                        {"pct": 80.6, "janela": "semana", "volta": volta}], "t", hora),
            "opencode": dict(bspa._medida("opencode", [], "t"), uso={"pedidos": 0, "limitado": False, "volta": None})}


def t1_limite_que_acaba_primeiro():
    print("\n--- 1 (P1): vale o limite que acaba primeiro (5 h ou semana) ---")
    confere("fator da semana sem medida = 1,0 (regra do mínimo)", bspa.SEMANA_FATOR is None and bspa._fator_semana() == 1.0)
    av = bspa._avaliar_risco(None, "12", "medio", medidas=medidas_reais_de_hoje())
    fat = bspa._fatias(av)
    linha = bspa._linha_fatias(fat)
    f = {ia: v["fatia"] for ia, v in fat.items()}
    confere("soma 100%", sum(f.values()) == 100, linha)
    confere("Antigravity (19% livre na semana) fica com a MENOR fatia", f["antigravity"] == min(f.values())
            and f["antigravity"] < f["opencode"], linha)
    confere("ninguém com 19% livre na semana recebe a maior parte", f["antigravity"] < max(f.values()), linha)
    confere("o texto diz a verdade: 'pouca folga na semana (19% livre na semana)'",
            "Antigravity está com pouca folga na semana (19% livre na semana)" in linha, linha)
    confere("o OpenCode respeita a estimativa do limite grátis diário", f["opencode"] <= 30
            and "estimativa do limite grátis diário" in linha, linha)
    confere("o Claude fica com a parte de líder (30% ou mais)", f["claude"] >= 30, linha)
    bspa.SEMANA_FATOR = 0.5
    try:
        confere("fator MEDIDO passa a valer", bspa._fator_semana() == 0.5)
    finally:
        bspa.SEMANA_FATOR = None


def t2_substituir_entre_as_outras():
    print("\n--- 2 (P2): substituir dá a parte de quem saiu às OUTRAS IAs pela cota livre; o Claude por último ---")
    pasta = projeto("08")
    itens = [{"n": 1, "texto": "rotas", "estado": "nao", "arquivos": ["backend/a.py"]}]
    (pasta / ".bspa" / "itens-codex.json").write_text(json.dumps({"equipe": "codex", "itens": itens}), encoding="utf-8")
    env = cotas_env(pasta, claude=20, codex=100, gemini_resto=0.6)
    rc, out = rodar("substituir", "--pasta", pasta, "--equipe", "codex", "--sem-real", env=env)
    confere("Codex 100%: o Antigravity com folga recebe (não o Claude)", "antigravity" in out.lower()
            and "antigravity 50% livre" in out and "3) O Claude faz com a própria equipe" not in out, out[-1200:])
    pasta = projeto("08")
    (pasta / ".bspa" / "itens-codex.json").write_text(json.dumps({"equipe": "codex", "itens": itens}), encoding="utf-8")
    env = cotas_env(pasta, claude=20, codex=100, gemini_resto=0.05)
    rc, out = rodar("substituir", "--pasta", pasta, "--equipe", "codex", "--sem-real", env=env)
    confere("nenhuma outra com folga: o Claude faz com a própria equipe", "O Claude faz com a própria equipe" in out, out[-1200:])
    av = bspa._livre_efetivo("antigravity", medidas_reais_de_hoje()["antigravity"])
    confere("cota livre efetiva = o mínimo até 90%, com a margem da semana ((90 - 80,6) x 0,8 = ~7,5: abaixo de 10, não recebe)",
            av is not None and 7 <= av <= 8 and av < bspa.LIVRE_MIN_RECEBER, str(av))


def t3_ingles():
    print("\n--- 3 (P3): textos traduzidos ---")
    pasta = projeto("08")
    env = cotas_env(pasta, claude=10, codex=10, gemini_resto=0.9)
    rc, out = rodar("risco", "--pasta", pasta, "--metodo", "08", "--peso", "medio", "--sem-real", "--en", env=env)
    confere("--en: 'weight medium' (não 'peso medio')", "weight medium" in out and "peso" not in out, out[-800:])
    for nome in ("NUCLEO.md", "NUCLEO.en.md"):
        t = (RAIZ / "kit" / nome).read_text(encoding="utf-8")
        confere(f"{nome}: OpenCode estimado pelo uso de hoje", "uso de hoje" in t or "today's usage" in t)


def t4_pdfs():
    print("\n--- 4 (P4): os PDFs pt e en trazem as regras atuais ---")
    try:
        from pypdf import PdfReader
    except ImportError:
        confere("pypdf instalado para ler os PDFs", False)
        return
    pt = " ".join(p.extract_text() or "" for p in PdfReader(str(RAIZ / "docs" / "Metodologia_BSPA.pdf")).pages)
    en = " ".join(p.extract_text() or "" for p in PdfReader(str(RAIZ / "docs" / "BSPA_Methodology.en.pdf")).pages)
    pt, en = " ".join(pt.split()), " ".join(en.split())
    confere("PDF pt: limite que acaba primeiro, IA zerada fora (0%), Claude pilar",
            "acaba primeiro" in pt and "fora da divisão (0%)" in pt and "considerado disponível" in pt, pt[:300])
    confere("PDF en: same rules in English", "runs out first" in en and "out of the split (0%)" in en
            and "considered available" in en, en[:300])


def main():
    t1_limite_que_acaba_primeiro()
    t2_substituir_entre_as_outras()
    t3_ingles()
    t4_pdfs()
    total = len(falhas)
    print(f"\n{'TUDO CERTO' if not total else f'{total} FALHA(S)'}")
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main())
