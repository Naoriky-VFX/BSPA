#!/usr/bin/env python3
"""Teste local da 5.6.0: primeira configuração (bspa.py preparar) e a recomendação só entre as metodologias possíveis.
Não instala nada, não chama nenhuma IA e não gasta cota. A máquina sem cada item é SIMULADA (BSPA_SIM_MAQUINA troca a
resposta de cada checagem); uma rodada lê o computador de verdade só para medir o tempo. Nada abre janela nem navegador.
Uso: python fontes/testar_preparar.py"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
sys.path.insert(0, str(AQUI))
from testar_sugestoes import BSPA, confere, falhas  # noqa: E402
os.environ["BSPA_SEM_NOTIFICACAO"] = "1"  # testes: nenhuma notificação do Windows de verdade (vale para os subprocessos)
os.environ["BSPA_SEM_FABLE_AUTO"] = "1"  # 5.7.7: o checar automático do Fable só onde o teste pede (com Claude falso)
os.environ["BSPA_SEM_NAVEGADOR"] = "1"    # testes: nunca abre página de login

CASA = Path(tempfile.mkdtemp(prefix="bspa-casa-"))
PRONTA = {"sistema": {"nome": "Windows", "versao": "11 (build 26300)", "arq": "AMD64"}, "disco_gb": 80.0, "internet": True,
          "instalador": {"nome": "winget", "tem": True, "admin": False}, "python": "3.12.1", "git": "2.47.0",
          "node": "22.1.0", "npm": "10.2.0", "claude": "2.1.336", "claude_login": True, "codex": "0.178.0",
          "codex_login": True, "antigravity": "1.6.2", "antigravity_login": True, "opencode": "2.5.1",
          "opencode_login": True, "navegador": "C:/Edge/msedge.exe", "plugins": None, "codex_mcp": 2, "medidor": "ok"}
NUMERO_METODOLOGIA = re.compile(r"(?<![\d.])(0[1-9]|1[0-2])(?![\d.%])")


def rodar(*args, sim=None, env=None, timeout=90):
    e = dict(os.environ, PYTHONIOENCODING="utf-8", BSPA_CASA=str(CASA))
    e.pop("BSPA_LANG", None)
    if sim is not None:
        e["BSPA_SIM_MAQUINA"] = json.dumps(sim)
    e.update(env or {})
    p = subprocess.run([sys.executable, str(BSPA)] + [str(a) for a in args], env=e, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=timeout, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    return p.returncode, p.stdout + p.stderr


def maquina(**troca):
    m = json.loads(json.dumps(PRONTA))
    m.update(troca)
    return m


def todos_plugins():
    sys.path.insert(0, str(RAIZ / "kit"))
    import bspa
    return [bspa._nome_plugin(x) + "@x" for x in bspa._plugins_da_metodologia(None)]


def t1_maquina_real_rapida():
    print("\n--- 1: o computador de verdade, conferido em poucos segundos (sem instalar nada) ---")
    t = time.time()
    rc, out = rodar("preparar", "--pasta", CASA)
    seg = time.time() - t
    medido = re.search(r"conferido em [0-9.]+ s", out)
    print(f"  (tempo total do comando: {seg:.1f} s; {medido.group(0) if medido else ''})")
    confere("roda as 5 etapas e diz o tempo", all(k in out for k in ("Computador", "Ferramentas", "IAs", "Apresentação em PDF",
                                                                      "Plugins do Claude Code", "conferido em")), out[-600:])
    confere(f"rápido: menos de 15 s ({seg:.1f} s)", seg < 15, f"{seg:.1f} s")
    confere("começa explicando que nada é instalado sem autorização", "Nada é instalado sem a sua autorização." in out, out[:300])
    confere("termina com o resultado do script", "Seu computador está pronto para usar a Metodologia BSPA ✅" in out or "Ainda falta:" in out, out[-400:])


def t2_maquina_crua():
    print("\n--- 2: máquina crua (sem nada): o que falta, por quê e o que fica limitado ---")
    crua = maquina(python="3.8.10", git=None, node=None, npm=None, claude=None, claude_login=None, codex=None,
                   codex_login=None, antigravity=None, antigravity_login=None, opencode=None, opencode_login=None,
                   navegador=None, internet=False, plugins=None, codex_mcp=None)
    (CASA / ".bspa" / "maquina.json").unlink(missing_ok=True)   # a rodada real do teste 1 pode ter marcado
    rc, out = rodar("preparar", "--pasta", CASA, sim=crua)
    confere("código 2 e 'Ainda falta' com internet, Python e Claude Code", rc == 2 and "Ainda falta:" in out and "Internet" in out
            and "Python 3.8.10" in out and "Claude Code" in out, out[-700:])
    confere("sem número de metodologia nos textos", not NUMERO_METODOLOGIA.search(out.replace("3.8.10", "").replace("Windows 11", "")), NUMERO_METODOLOGIA.findall(out))
    confere("comando oficial para o sistema detectado (Windows: winget e o instalador do Claude)",
            "winget install Python.Python.3.12" in out and "irm https://claude.ai/install.ps1 | iex" in out, out[-900:])
    confere("divide em 'Isso eu posso fazer por você' e lista o que precisa da pessoa", "Isso eu posso fazer por você" in out, "")
    confere("convida a mandar um print", "mande um print da tela" in out, "")
    rc, out = rodar("preparar", "--checar")
    confere("não marca o computador como preparado (anota 'falta' e o --checar continua pedindo a configuração)",
            rc == 1 and json.loads((CASA / ".bspa" / "maquina.json").read_text(encoding="utf-8"))["resultado"] == "falta", out)


def t3_cada_item():
    print("\n--- 3: sem cada item, um de cada vez ---")
    casos = [
        ("codex", dict(codex=None, codex_login=None), "❌ Codex", "https://chatgpt.com/codex/install.ps1", "usam o Codex ficam indisponíveis"),
        ("antigravity", dict(antigravity=None, antigravity_login=None), "❌ Antigravity", "https://antigravity.google/cli/install.ps1", "todas usam o Antigravity"),
        ("opencode", dict(opencode=None, opencode_login=None), "❌ OpenCode", "npm install -g @opencode/cli", "OpenCode grátis ficam indisponíveis"),
        ("git", dict(git=None), "⚠️ Git", "winget install Git.Git", "desfazer seguro"),
        ("node", dict(node=None, npm=None), "⚠️ Node.js", "winget install OpenJS.NodeJS.LTS", "instalar o OpenCode"),
        ("navegador", dict(navegador=None), "⚠️ Navegador", "winget install Microsoft.Edge", "apresentação em PDF fica de fora"),
    ]
    for nome, troca, marca, cmd, impacto in casos:
        rc, out = rodar("preparar", "--pasta", CASA, sim=maquina(**troca))
        confere(f"sem {nome}: {marca}, comando oficial e o impacto em palavras; continua pronto", rc == 0 and marca in out and cmd in out
                and impacto in out and "Seu computador está pronto para usar a Metodologia BSPA ✅" in out and "Fica limitado:" in out, out[-900:])
    for nome, chave, login in (("Codex", "codex_login", "codex"), ("Antigravity", "antigravity_login", "agy login"),
                               ("OpenCode", "opencode_login", "/connect")):
        rc, out = rodar("preparar", "--pasta", CASA, sim=maquina(**{chave: False}))
        bloco = out.split("Isso precisa de você:")[-1] if "Isso precisa de você:" in out else ""
        confere(f"{nome} sem login: ⚠️ e o login vai para 'Isso precisa de você'", f"⚠️ {nome}" in out and "sem login" in out
                and login in bloco and "só você digita" in bloco, out[-600:])
    rc, out = rodar("preparar", "--pasta", CASA, sim=maquina(claude_login=False))
    confere("Claude Code sem login: ⚠️ e pede o login", "⚠️ Claude Code" in out and "claude  (e siga o navegador)" in out, out[-500:])
    rc, out = rodar("preparar", "--pasta", CASA, sim=maquina(disco_gb=0.8))
    confere("disco com menos de 2 GB: ❌ e trava", rc == 2 and "❌ Espaço livre em disco: 0.8 GB" in out, out[-400:])
    rc, out = rodar("preparar", "--pasta", CASA, sim=maquina(instalador={"nome": "apt", "tem": True, "admin": False},
                                                                  sistema={"nome": "Linux", "versao": "6.8", "arq": "x86_64"}))
    confere("o sistema detectado aparece (Linux de exemplo)", "Linux 6.8, x86_64" in out, out[:400])


def t4_pronta_e_marca():
    print("\n--- 4: tudo pronto: só o script confirma, e o computador fica marcado ---")
    (CASA / ".bspa" / "maquina.json").unlink(missing_ok=True)
    rc, out = rodar("preparar", "--checar")
    confere("antes: --checar diz que ainda não foi preparado (código 1)", rc == 1 and "ainda não foi preparado" in out, out)
    rc, out = rodar("preparar", "--pasta", CASA, sim=maquina(plugins=todos_plugins()))
    confere("tudo ✅: 'Seu computador está pronto para usar a Metodologia BSPA ✅', sem 'Fica limitado'",
            rc == 0 and "Seu computador está pronto para usar a Metodologia BSPA ✅" in out and "Fica limitado" not in out
            and "❌" not in out and "⚠️" not in out, out[-500:])
    rc, out = rodar("preparar", "--checar")
    confere("depois: --checar diz que já foi preparado (código 0)", rc == 0 and "já foi preparado" in out, out)
    rc, out = rodar("preparar", "--pasta", CASA, "--json", sim=maquina())
    d = json.loads(out)
    confere("--json traz a sondagem e os itens (para o Opus ler)", d["sondagem"]["codex"] == "0.178.0" and any(i["item"] == "codex" for i in d["itens"]), "")
    rc, out = rodar("preparar", "--pasta", CASA, sim=maquina(), env={"BSPA_LANG": "en"})
    confere("inglês: 'Your computer is ready to use the BSPA Methodology ✅'", "Your computer is ready to use the BSPA Methodology ✅" in out
            and "Nothing is installed without your permission." in out, out[-400:])


def t5_login_e_nada_instalado():
    print("\n--- 5: login pela página oficial (só quando pedir) e o kit nunca instala ---")
    rc, out = rodar("preparar", "--abrir-login", "codex")
    confere("página oficial de login e o caminho oficial de recuperar a senha", rc == 0 and "https://chatgpt.com/auth/login" in out
            and "https://help.openai.com" in out, out)
    rc, out = rodar("preparar", "--abrir-login", "outra")
    confere("IA desconhecida: recusa", rc == 1, out)
    fonte = (RAIZ / "kit" / "bspa.py").read_text(encoding="utf-8")
    trecho = fonte[fonte.index("def _sondar_maquina"):fonte.index("def risk_run")]
    chamadas = re.findall(r"_rodar\(\[[^\]]*\]", trecho)
    confere("a checagem só lê (versão, login, listas): nenhum _rodar instala nada",
            chamadas and not any(re.search(r"install|winget|npm|curl|irm|brew|apt", c) for c in chamadas), str(chamadas))
    confere("checagens em paralelo e com tempo curto", "ThreadPoolExecutor" in trecho and "_rodar([exe, arg], 8)" in trecho, "")
    confere("abrir página só com --abrir-login (webbrowser só ali)", trecho.count("webbrowser.open(") == 1, "")


def t6_so_entre_as_possiveis():
    print("\n--- 6: o cardápio recomenda só entre as metodologias possíveis com as IAs que a pessoa tem ---")
    pasta = Path(tempfile.mkdtemp(prefix="bspa-prep-"))
    try:
        for peso, esperado in (("leve", "03"), ("medio", "06"), ("pesado", "06")):
            rc, out = rodar("risco", "--pasta", pasta, "--metodo", "08", "--peso", peso, "--todas", "--ias", "claude", "--sem-real")
            confere(f"só o Claude, {peso}: ideal {esperado} e a frase do Claude com a própria equipe",
                    f"Ideal com as IAs que você tem: {esperado}" in out and "Aqui só tem o Claude, que sou eu." in out
                    and "indisponíveis por enquanto" in out and "bspa.py preparar" in out, out[-600:])
        rc, out = rodar("risco", "--pasta", pasta, "--metodo", "08", "--peso", "medio", "--todas", "--ias", "claude,antigravity", "--sem-real")
        ideal = re.search(r"Ideal com as IAs que você tem: (\d\d)", out)
        confere("Claude + Antigravity: ideal entre as possíveis (nada com Codex ou OpenCode)", ideal and ideal.group(1) in
                ("01", "02", "03", "04", "05", "06", "09", "10") and "Aqui só tem o Claude" not in out, out[-500:])
    finally:
        shutil.rmtree(pasta, ignore_errors=True)


def t7_lembra_a_maquina():
    print("\n--- 7: da segunda vez em diante o kit lembra a máquina, confere calado e só fala se algo mudou ---")
    arq = CASA / ".bspa" / "maquina.json"
    arq.unlink(missing_ok=True)
    rc, out = rodar("preparar", "--silencioso", sim=maquina())
    confere("primeira vez: --silencioso pede a configuração guiada (código 1)", rc == 1 and "Primeira vez" in out, out)
    rc, out = rodar("preparar", "--pasta", CASA, sim=maquina(plugins=todos_plugins()))
    d = json.loads(arq.read_text(encoding="utf-8"))
    confere("grava ~/.bspa/maquina.json com data, resultado e o estado de cada item", d.get("resultado") == "pronto"
            and d.get("data") and d["estados"].get("codex", [""])[0] == "ok", str(d)[:300])
    t = time.time()
    rc, out = rodar("preparar", "--silencioso", sim=maquina(plugins=todos_plugins()))
    confere(f"nada mudou: silêncio total e código 0 ({time.time() - t:.1f} s)", rc == 0 and out.strip() == "", out)
    for nome, troca, sinal in (("IA deslogada", dict(codex_login=False), "⚠️ Codex"),
                               ("ferramenta removida", dict(antigravity=None, antigravity_login=None), "❌ Antigravity"),
                               ("versão desatualizada", dict(python="3.8.2"), "❌ Python 3.8.2")):
        rc, out = rodar("preparar", "--silencioso", sim=maquina(plugins=todos_plugins(), **troca))
        confere(f"{nome}: fala só o que mudou (código 3)", rc == 3 and "Mudou desde a última checagem" in out and sinal in out
                and "Nada é instalado" not in out and "Etapa" not in out, out)
    rc, out = rodar("preparar", "--silencioso", "--tipo", "dashboard", sim=maquina(plugins=[]))
    confere("plugin faltando para o tipo de projeto: avisa com o comando", rc == 3 and "plugin" in out.lower(), out)
    rc, out = rodar("preparar", "--checar")
    confere("--checar continua dizendo que já foi preparado", rc == 0 and "já foi preparado" in out, out)
    d = json.loads(arq.read_text(encoding="utf-8"))
    confere("o silencioso não apaga a última configuração pronta (só anota a hora)", d["estados"]["codex"][0] == "ok"
            and d.get("ultima_checagem"), str(d)[:200])


def t8_formato_do_cardapio():
    print("\n--- 8: o cardápio do SKILL no formato fixo aprovado pelo dono (pt e en) ---")
    sk = (RAIZ / "plugin" / "bspa" / "skills" / "bspa" / "SKILL.md").read_text(encoding="utf-8")
    pt, en = sk[sk.index("## 3. O cardápio"):sk.index("## 3. The menu")], sk[sk.index("## 3. The menu"):]
    modelo_pt = pt[pt.index("```"):pt.index("```", pt.index("```") + 3)]
    modelo_en = en[en.index("```"):en.index("```", en.index("```") + 3)]
    ordem_pt = ["O que entendi:", "IAs instaladas:", "Cota disponível agora:", "Renova:", "⭐ METODOLOGIA IDEAL",
                "<bolinha> NN · NOME   [<modo>]   Gasto <nível>", "IAs que vão trabalhar:", "<texto fixo da metodologia>", "Por quê:",
                "Gasto estimado:", "Risco de pausa", "Um agente só", "Equipe do Claude", "Várias IAs juntas",
                "Os modos, explicados:", "responda: ok", "responda o número",
                "Para outro modo (ex.: guiado), escreva também o nome do modo. Exemplo: 12 guiado"]
    pos = [modelo_pt.find(x) for x in ordem_pt]
    confere("pt: cabeçalho, ideal com bolinha/[modo]/gasto, lista, modos explicados e instruções, nesta ordem",
            -1 not in pos and pos == sorted(pos), str(list(zip(ordem_pt, pos))))
    confere("pt: cada linha das outras 11 é 'bolinha NN · NOME [modo] texto fixo. Gasto <nível>' (e 'Não cabe na cota agora')",
            modelo_pt.count("<bolinha> NN · NOME   [<modo>]  <texto fixo>. Gasto <nível>") == 3
            and "🟢 08 · MULTI-IA+   [Autônomo e econômico]" in modelo_pt and "Não cabe na cota agora" in modelo_pt, "")
    confere("pt: o modo de cada metodologia quando só digita o número", "01 [Guiado] · 02 [Guiado] · 03 [Autônomo e econômico] · "
            "04 [Autônomo e econômico] · 05 [Autônomo] · 06 [Autônomo e econômico] · 07 a 12 [Autônomo e econômico]" in pt, "")
    ordem_en = ["What I understood:", "Installed AIs:", "Quota available now:", "Renews:", "⭐ IDEAL METHODOLOGY",
                "<dot> NN · NAME   [<mode>]   Spend <level>", "AIs that will work:", "Why:", "Estimated spend:", "Pause risk",
                "A single agent", "Claude's team", "Several AIs together", "The modes, explained:", "reply: ok",
                "For another mode (e.g.: guided), also write the mode's name. Example: 12 guided"]
    pos = [modelo_en.find(x) for x in ordem_en]
    confere("en: the same order and the [mode] on every line", -1 not in pos and pos == sorted(pos)
            and modelo_en.count("<dot> NN · NAME   [<mode>]  <fixed text>. Spend <level>") == 3
            and "[Autonomous and economical]" in modelo_en, str(list(zip(ordem_en, pos))))
    confere("en: modes [Guided], [Autonomous], [Autonomous and economical]", "01 [Guided]" in en and "05 [Autonomous]" in en
            and "07 to 12 [Autonomous and economical]" in en, "")


def main():
    try:
        for t in (t1_maquina_real_rapida, t2_maquina_crua, t3_cada_item, t4_pronta_e_marca, t5_login_e_nada_instalado,
                  t6_so_entre_as_possiveis, t7_lembra_a_maquina,
                  t8_formato_do_cardapio):
            t()
    finally:
        shutil.rmtree(CASA, ignore_errors=True)
    print("\nRESULTADO: " + ("tudo passou" if not falhas else f"{len(falhas)} falha(s): " + "; ".join(falhas)))
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(main())
