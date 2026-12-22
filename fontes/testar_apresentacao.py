#!/usr/bin/env python3
"""Teste local da 5.5.0: apresentação do projeto em PDF, com custo zero.
Não chama nenhuma IA e não gasta cota: as cotas vêm de arquivos de exemplo. O PDF é impresso pelo Edge ou Chrome já
instalado, INVISÍVEL (--headless, CREATE_NO_WINDOW, perfil próprio numa pasta temporária); nenhum visualizador é aberto.
Uso: python fontes/testar_apresentacao.py"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
sys.path.insert(0, str(AQUI))
sys.path.insert(0, str(RAIZ / "kit"))
from testar_sugestoes import confere, eventos, falhas  # noqa: E402
from testar_risco import rodar, projeto, cotas_env, pastas  # noqa: E402
import apresentacao  # noqa: E402
os.environ["BSPA_SEM_NOTIFICACAO"] = "1"  # testes: nenhuma notificação do Windows de verdade (vale para os subprocessos)
os.environ["BSPA_SEM_FABLE_AUTO"] = "1"  # 5.7.7: o checar automático do Fable só onde o teste pede (com Claude falso)

FICHA = {
    "nome": "Central de Bots", "tipo": "dashboard",
    "resumo": "Uma dashboard para administrar 50 bots de IA ao mesmo tempo.",
    "para_quem": "Quem cuida de muitos bots.",
    "partes": [{"titulo": "Painel geral", "texto": "Todos os bots numa tela."}, {"titulo": "Custos", "texto": "Gasto por bot."}],
    "indicadores": [{"rotulo": "Bots no ar", "valor": "47", "detalhe": "de 50"}],
    "itens": "Bots", "exemplos": ["Atendimento", "Vendas", "Suporte"], "fluxo": ["Bots", "API", "Dashboard"],
    "chaves": ["Chave da IA dos bots"],
}
TIPO_DE_CADA_MODELO = {"dashboard": "dashboard", "site": "site", "loja": "loja", "sistema": "crm", "app": "android",
                       "bot": "bot", "api": "api"}


def com_ficha(pasta, ficha=None):
    (pasta / ".bspa").mkdir(exist_ok=True)
    (pasta / ".bspa" / "apresentacao.json").write_text(json.dumps(ficha or FICHA, ensure_ascii=False), encoding="utf-8")


def paginas_pdf(arq):
    dados = Path(arq).read_bytes()
    n = len(re.findall(rb"/Type\s*/Page[^s]", dados))
    caixa = re.search(rb"/MediaBox\s*\[\s*0\s+0\s+([\d.]+)\s+([\d.]+)\s*\]", dados)
    return n, (float(caixa.group(1)), float(caixa.group(2))) if caixa else None


def t1_sem_ficha():
    print("\n--- 1: sem a ficha, o kit mostra o formato curto (não inventa) ---")
    pasta = projeto()
    rc, out = rodar("apresentar", "--pasta", pasta, "--sem-real")
    confere("sem ficha: código 1 e o formato com nome, resumo, partes, exemplos e chaves",
            rc == 1 and all(k in out for k in ('"nome"', '"resumo"', '"partes"', '"exemplos"', '"chaves"')), out[-500:])
    com_ficha(pasta, {"resumo": "sem nome"})
    rc, out = rodar("apresentar", "--pasta", pasta, "--sem-real")
    confere("ficha sem nome: recusa", rc == 1 and "nome" in out, out[-300:])


def t2_kit_preenche():
    print("\n--- 2: o kit preenche sozinho o que já calcula ---")
    pasta = projeto()
    com_ficha(pasta)
    env = cotas_env(pasta, claude=20, codex=88, gemini_resto=0.9)  # 5.7.2: 90% ou mais = fora
    rc, out = rodar("apresentar", "--pasta", pasta, "--metodo", "08", "--peso", "medio", "--sem-real", "--mostrar-ficha", env=env)
    try:
        f = json.loads(out[out.index("{"):])
    except ValueError:
        f = {}
    confere("tipo, peso, metodologia e modo vêm do kit", f.get("tipo") == "Dashboard" and f.get("peso") == "Médio"
            and f.get("metodologia", {}).get("numero") == "08" and "MULTI-IA+" in f.get("metodologia", {}).get("nome", "")
            and f.get("metodologia", {}).get("modo") == "Autônomo Econômico", json.dumps(f, ensure_ascii=False)[:600])
    confere("equipes e papéis da 08: Claude líder, Codex e Antigravity",
            [q["ia"] for q in f.get("equipes", [])] == ["Claude", "Codex", "Antigravity"] and "Líder" in f["equipes"][0]["papel"], str(f.get("equipes")))
    g = {x["ia"]: x for x in f.get("gasto", [])}
    confere("gasto estimado em faixa e cota disponível lida (Codex 88% usado = 12% disponível)",
            set(g) == {"Claude", "Codex", "Antigravity"} and " a " in g["Codex"]["faixa"] and g["Codex"].get("disponivel") == 12, str(g))
    confere("risco de pausa alto pelo Codex, com a hora da renovação",
            f.get("risco", {}).get("nivel") == "alto" and "Codex" in f["risco"]["texto"] and "renovar" in f["risco"]["texto"], str(f.get("risco")))
    env91 = cotas_env(pasta, claude=20, codex=91, gemini_resto=0.9)
    rc, out91 = rodar("apresentar", "--pasta", pasta, "--metodo", "08", "--peso", "medio", "--sem-real", "--mostrar-ficha", env=env91)
    f91 = json.loads(out91[out91.index("{"):]) if "{" in out91 else {}
    g91 = {x["ia"]: x for x in f91.get("gasto", [])}
    confere("5.7.2: Codex 91% = fora agora (0% do trabalho), sem travar o risco",
            "fora agora" in g91.get("Codex", {}).get("disponivel_txt", ""), str(g91))
    confere("o que o Opus escreveu fica igual (nome, partes, exemplos)", f.get("nome") == FICHA["nome"] and f.get("partes") == FICHA["partes"]
            and f.get("exemplos") == FICHA["exemplos"], "")
    rc, out = rodar("risco", "--pasta", pasta, "--metodo", "01", "--peso", "leve", "--sem-real", "--ias", "claude", env=env)
    rc, out = rodar("apresentar", "--pasta", pasta, "--sem-real", "--mostrar-ficha", "--categoria", "G", env=dict(env))
    f = json.loads(out[out.index("{"):]) if "{" in out else {}
    # sem --metodo: o contrato (08) vem antes da última avaliação do risco
    confere("sem --metodo: usa a metodologia do contrato", f.get("metodologia", {}).get("numero") == "08", str(f.get("metodologia")))
    (pasta / ".bspa" / "contrato.json").unlink()
    rc, out = rodar("apresentar", "--pasta", pasta, "--sem-real", "--mostrar-ficha", env=env)
    f = json.loads(out[out.index("{"):]) if "{" in out else {}
    confere("sem contrato: usa a última avaliação do risco (01, leve) e o Claude faz tudo",
            f.get("metodologia", {}).get("numero") == "01" and f.get("peso") == "Leve" and len(f.get("equipes", [])) == 1
            and "constrói" in f["equipes"][0]["papel"] and f.get("risco", {}).get("nivel") == "baixo", json.dumps(f, ensure_ascii=False)[:500])


def t3_sem_navegador():
    print("\n--- 3: sem Edge, Chrome ou Playwright: avisa numa linha e o projeto segue ---")
    pasta = projeto()
    com_ficha(pasta)
    env = dict(cotas_env(pasta), BSPA_NAVEGADOR="", BSPA_SEM_PLAYWRIGHT="1")
    rc, out = rodar("apresentar", "--pasta", pasta, "--metodo", "08", "--sem-real", env=env)
    linhas = [l for l in out.strip().splitlines() if l.strip()]
    confere("código 0, uma linha de aviso e nenhum PDF", rc == 0 and len(linhas) == 1 and "segue normalmente" in out
            and not (pasta / ".bspa" / "apresentacao.pdf").exists(), out)
    confere("registro: apresentacao sem_navegador", any(e.get("evento") == "apresentacao" and e.get("detalhe") == "sem_navegador"
                                                        for e in eventos(pasta)), "")


def t4_modelos_em_pdf():
    print("\n--- 4: cada modelo de tela vira um PDF de 5 páginas, A4 paisagem, no navegador invisível ---")
    nav = apresentacao.achar_navegador()
    if not nav:
        confere("navegador encontrado (Edge ou Chrome)", False, "sem navegador nesta máquina: teste 4 não roda")
        return
    print(f"  (navegador: {nav})")
    longa = dict(FICHA, nome="Sistema de Gestão Integrada de Clínicas Veterinárias do Brasil",
                 partes=[{"titulo": f"Parte número {i} com um título comprido demais", "texto": "Texto bem longo " * 20} for i in range(8)],
                 fluxo=["Passo com nome comprido " + str(i) for i in range(7)], exemplos=["Nome de exemplo muito comprido " + str(i) for i in range(15)])
    for modelo, tipo in TIPO_DE_CADA_MODELO.items():
        pasta = projeto()
        com_ficha(pasta, dict(FICHA, tipo=tipo))
        env = cotas_env(pasta)
        rc, out = rodar("apresentar", "--pasta", pasta, "--metodo", "08", "--sem-real", env=env, timeout=180)
        pdf = pasta / ".bspa" / "apresentacao.pdf"
        n, caixa = paginas_pdf(pdf) if pdf.exists() else (0, None)
        confere(f"{modelo}: PDF com 5 páginas A4 paisagem (modelo certo)", rc == 0 and n == 5 and caixa and abs(caixa[0] - 842) < 3
                and abs(caixa[1] - 595) < 3 and f"modelo de tela: {modelo}" in out, f"rc={rc} páginas={n} caixa={caixa} {out[-300:]}")
    pasta = projeto()
    com_ficha(pasta, longa)
    rc, out = rodar("apresentar", "--pasta", pasta, "--metodo", "12", "--peso", "super", "--sem-real", env=cotas_env(pasta), timeout=180)
    n, _ = paginas_pdf(pasta / ".bspa" / "apresentacao.pdf") if (pasta / ".bspa" / "apresentacao.pdf").exists() else (0, None)
    confere("ficha com textos longos demais: continua com 5 páginas (corta, não transborda)", rc == 0 and n == 5, out[-300:])
    confere("registro: apresentacao com o navegador usado", any(e.get("evento") == "apresentacao" and e.get("navegador") for e in eventos(pasta)), "")


def t5_ingles_e_html():
    print("\n--- 5: inglês e o HTML (sem navegador) ---")
    for modelo in apresentacao.MODELOS:
        html = apresentacao.montar(dict(FICHA, modelo=modelo, gasto=[{"ia": "Claude", "faixa": "2 a 4%", "uso_max": 4, "disponivel": 80}],
                                        risco={"nivel": "baixo", "texto": "cabe"}), en=False)
        confere(f"{modelo}: 5 páginas no HTML, A4 paisagem com fundo", html.count('<section class="pg') == 5
                and "size:A4 landscape;margin:0" in html and "-webkit-print-color-adjust:exact" in html, "")
    html = apresentacao.montar(dict(FICHA, modelo="loja"), en=True)
    confere("inglês: títulos das páginas em inglês", all(t in html for t in ("What will be built", "The main screen", "Other screens", "How it will be done")), "")
    pasta = projeto()
    com_ficha(pasta)
    rc, out = rodar("apresentar", "--pasta", pasta, "--metodo", "08", "--sem-real", "--mostrar-ficha",
                    env=dict(cotas_env(pasta, codex=88), BSPA_LANG="en"))
    f = json.loads(out[out.index("{"):]) if "{" in out else {}
    confere("inglês: o kit preenche em inglês (Medium, high, quota renews)", f.get("peso") == "Medium" and f.get("risco", {}).get("nivel") == "high"
            and "quota renews" in f.get("risco", {}).get("texto", ""), json.dumps(f, ensure_ascii=False)[:400])


def t6_sem_janela():
    print("\n--- 6: nada abre janela; o PDF só abre quando a pessoa pede ---")
    fonte = (RAIZ / "kit" / "apresentacao.py").read_text(encoding="utf-8")
    kit = (RAIZ / "kit" / "bspa.py").read_text(encoding="utf-8")
    confere("navegador: --headless, CREATE_NO_WINDOW e perfil próprio", "--headless" in fonte and "creationflags=SEM_JANELA" in fonte
            and "--user-data-dir=" in fonte and "--no-pdf-header-footer" in fonte, "")
    confere("Playwright só se já estiver instalado (headless)", "headless=True" in fonte and "except Exception" in fonte, "")
    # 5.7.2 (#19): comportamento: roda o 'apresentar' com um PDF falso e conta quantas vezes tentou abrir.
    import argparse
    import bspa
    abertos = []
    antes = (bspa._abrir_arquivo, apresentacao.gerar_pdf)
    bspa._abrir_arquivo = lambda arq: abertos.append(arq) or True
    apresentacao.gerar_pdf = lambda ficha, saida, en=False: (Path(saida), "teste")
    pasta = projeto()
    (pasta / ".bspa").mkdir(exist_ok=True)
    (pasta / ".bspa" / "apresentacao.json").write_text(json.dumps({"nome": "Teste"}), encoding="utf-8")
    try:
        for abrir in (False, True):
            ns = argparse.Namespace(pasta=str(pasta), ficha=None, mostrar_ficha=False, saida=None, abrir=abrir, metodo="03",
                                    peso="leve", categoria=None, sem_real=True, porta=None, tipo=None)
            bspa.present_run(ns)
            if not abrir:
                sem = len(abertos)
    finally:
        bspa._abrir_arquivo, apresentacao.gerar_pdf = antes
    confere("abrir o PDF só com --abrir (sem: 0 vezes; com: 1 vez)", sem == 0 and len(abertos) == 1, str(abertos))
    restos = []
    if os.name == "nt":
        p = subprocess.run(["powershell", "-NoProfile", "-Command",
                            "Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like '*bspa-apres-*' -and $_.Name -notlike 'powershell*' } "
                            "| Measure-Object | Select-Object -ExpandProperty Count"],
                           capture_output=True, text=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        restos = [x for x in p.stdout.split() if x.strip() not in ("", "0")]
    confere("nenhum navegador do teste ficou aberto", not restos, str(restos))


def main():
    try:
        for t in (t1_sem_ficha, t2_kit_preenche, t3_sem_navegador, t4_modelos_em_pdf, t5_ingles_e_html, t6_sem_janela):
            t()
    finally:
        for p in pastas:
            shutil.rmtree(p, ignore_errors=True)
            shutil.rmtree(p.parent / (p.name + "-ex"), ignore_errors=True)
    print("\nRESULTADO: " + ("tudo passou" if not falhas else f"{len(falhas)} falha(s): " + "; ".join(falhas)))
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(main())
