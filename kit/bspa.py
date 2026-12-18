#!/usr/bin/env python3
"""Metodologia BSPA 5.0. Leituras locais sob demanda. Python 3.9+.
Só 'conectar --provar' e 'equipe' chamam outra ferramenta (Codex, Antigravity, OpenCode), e apenas quando você pede.
'equipe' e 'escritorio' avisam o escritório dos robôs, se ele estiver ligado neste computador (127.0.0.1)."""
from __future__ import annotations
from collections import deque
from pathlib import Path
import argparse
import codecs
import io
import os
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
HEADERS = ("Objetivo", "Método e modo", "Limites", "Critérios", "Estado e versão",
           "Decisões", "Evidências", "Pendências e próxima ação")

# Indícios de erro e aviso. NEGACAO tira da linha os casos de 'zero erro' ("0 errors", "no failures",
# "sem erros", "failed: 0") antes da busca, para eles não contarem como erro.
ERROR = re.compile(r"\b(?:error(?:s)?|erro(?:s)?|fail(?:s|ed|ure|ures)?|falh(?:a|ou|as)|"
                   r"fatal|exception|traceback|panic|assertionerror|critical|crítico|timeout)\b", re.I)
WARNING = re.compile(r"\b(?:warn(?:ing|ings)?|aviso(?:s)?|alerta(?:s)?|atenção)\b", re.I)
_ALVO = r"(?:errors?|erros?|failures?|falhas?|failed|warnings?|avisos?|alertas?)"
NEGACAO = re.compile(r"\b(?:0|zero|no|sem|nenhum(?:a)?)\s+" + _ALVO + r"\b|\b" + _ALVO + r"\s*[:=]\s*0\b", re.I)
ANSI = re.compile(r"\x1b(?:\[[0-?]*[ -/]*[@-~]|\][^\x07]*(?:\x07|\x1b\\))")

# Dados sensíveis: esconde SÓ o valor, nunca a linha inteira (4.0 apagava a linha e o erro sumia junto).
_CHAVE = (r"authorization|cookie|set-cookie|senha|password|passwd|pwd|secret|client[_-]?secret|"
          r"access[_-]?token|refresh[_-]?token|token|api[_-]?key|chave[_-]?api|private[_-]?key")
CHAVE_VALOR = re.compile(r"(?i)\b(" + _CHAVE + r")\b(\s*[\x22\x27]?\s*[=:]\s*[\x22\x27]?)([^\s\x22\x27,;&]+)")
CABECALHO = re.compile(r"(?i)\b(bearer|basic)\s+([A-Za-z0-9._~+/=-]{8,})")
PREFIXOS = re.compile(r"(?:sk-|sk_live_|gh[pousr]_|github_pat_|xox[bpa]-|AIza)[A-Za-z0-9_-]{8,}")
URL_SENHA = re.compile(r"(://)[^ /:@]+:[^ /@]+@")
PRIVSTART = re.compile(r"-----BEGIN (?:[A-Z0-9 ]+ )?PRIVATE KEY-----")
PRIVEND = re.compile(r"-----END (?:[A-Z0-9 ]+ )?PRIVATE KEY-----")
OCULTO = "[oculto]"

# Métodos: número, identificador estável e apelidos antigos aceitos.
IDS = {"01": ("bspa",), "02": ("bspa_plus",), "03": ("bspa_plus_essencial", "bspa_plus_extenso"),
       "04": ("bspa_mais_plus",), "05": ("bspa_om_plus",), "06": ("bspa_om_plus_mais",),
       "07": ("bspa_om_plus_mais_multi_ia",), "08": ("bspa_om_plus_mais_multi_ia_mais",),
       "09": ("bspa_om_plus_mais_duo",), "10": ("bspa_om_plus_mais_duo_mais",),
       "11": ("bspa_om_plus_mais_multi_ia_oc",), "12": ("bspa_om_plus_mais_multi_ia_mais_oc",)}
# Multi-IA: (IAs da equipe, Claude primeiro; True = cada IA coordena os próprios subagentes).
MULTI = {"07": (("Claude", "Codex", "Antigravity"), False), "08": (("Claude", "Codex", "Antigravity"), True),
         "09": (("Claude", "Antigravity"), False), "10": (("Claude", "Antigravity"), True),
         "11": (("Claude", "Antigravity", "OpenCode"), False), "12": (("Claude", "Antigravity", "OpenCode"), True)}
AUTONOMOS = ("03", "04", "05", "06")
CATEGORIAS = ("G", "GE", "A", "AE")
MODO_ANTIGO = {"N": "G", "A": "A", "E": "AE"}   # códigos da 4.0 continuam aceitos
NATURAL = {"01": "G", "02": "G", "03": "A", "04": "A", "05": "A", "06": "AE"}


# Idioma da saída: --en em qualquer posição do comando ou BSPA_LANG=en. Vale para metodo, sugerir, estado e contar.
EN = os.environ.get("BSPA_LANG", "").lower().startswith("en")
if "--en" in sys.argv:
    sys.argv.remove("--en")
    EN = True


def tr(pt, en):
    return en if EN else pt


def regras():
    import json
    data = json.loads((ROOT/"regras.json").read_text(encoding="utf-8"))
    if EN and "en" in data:
        data.update(data["en"])
    return data


def ler_kit(*partes):
    """Lê um arquivo do kit; em inglês usa a versão .en.md quando ela existe."""
    alvo = ROOT.joinpath(*partes)
    if EN:
        en = alvo.with_name(alvo.stem + ".en.md")
        if en.exists():
            alvo = en
    return alvo.read_text(encoding="utf-8").strip()


def categoria(valor):
    v = str(valor).strip().upper()
    v = MODO_ANTIGO.get(v, v) if v in ("N", "E") else v
    if v not in CATEGORIAS:
        raise argparse.ArgumentTypeError("Use G, GE, A ou AE (ou N, A, E da 4.0).")
    return v


def aplicar(mid, cat, data):
    """Método e categoria finais, seguindo os pares do padrão BSPA (01/03, 02/04, 05/06)."""
    if cat is None:
        if mid in data.get("default_cat", {}):
            return mid, data["default_cat"][mid], ""
        if mid in MULTI:
            raise ValueError("Para %s, escolha --categoria G, GE, A ou AE." % mid)
        return mid, NATURAL[mid], ""
    rota = data["route"][mid]
    if cat not in rota:
        raise ValueError("A %s é equipe autônoma: use A ou AE. Para equipe com aprovação do plano, use 07 ou 08 com G." % mid)
    final = rota[cat]
    aviso = "" if final == mid else tr("%s com %s vira %s (padrão BSPA).", "%s with %s becomes %s (BSPA default).") % (mid, data["categories"][cat]["name"], final)
    return final, cat, aviso


def teto(mid, modo=None):
    """Teto de agentes ativos (None = variável). modo: categoria G/GE/A/AE ou N/A/E antigo."""
    modo = MODO_ANTIGO.get(modo, modo) if modo in ("N", "E") else modo
    if mid in ("01", "02", "03", "04"):
        return 1
    if mid == "05":
        return None
    if mid == "06":
        return 3
    ias, subs = MULTI[mid]
    if not subs:
        return len(ias)
    return len(ias) * (1 + (1 if modo in ("GE", "AE") else 2))


def niveis(mid, economico):
    """Metas de palavras só dos níveis que existem no método (igual ao Seletor)."""
    sub, coord, glob = (40, 70, 120) if economico else (60, 100, 180)
    if mid in MULTI and MULTI[mid][1]:
        return [(tr("subagente", "subagent"), sub), (tr("equipe", "team"), coord), (tr("registro global", "global record"), glob)]
    if mid in ("05", "06"):
        return [(tr("especialista", "specialist"), sub), (tr("registro global", "global record"), glob)]
    if mid in MULTI:
        return [(tr("retorno direto", "direct return"), sub), (tr("registro global", "global record"), glob)]
    return [(tr("registro global", "global record"), glob)]


def numero_do_metodo(valor):
    v = str(valor).strip().lower()
    if v.isdigit() and 1 <= int(v) <= 12:
        return v.zfill(2)
    for num, nomes in IDS.items():
        if v in nomes:
            return num
    raise argparse.ArgumentTypeError("Use 01 a 12 ou um identificador estável (ex.: bspa_mais_plus).")


def local_path(arg):
    path = Path(arg).resolve(strict=True)
    try:
        path.relative_to(Path.cwd().resolve())
    except ValueError as exc:
        raise ValueError("Use um arquivo dentro da pasta de trabalho atual.") from exc
    if not path.is_file():
        raise ValueError("Indique um arquivo de texto local.")
    return path


def source(path):
    raw = path.open("rb")
    start = raw.peek(512)[:512]
    if start.startswith((codecs.BOM_UTF16_BE, codecs.BOM_UTF16_LE)):
        enc = "utf-16"
    elif b"\0" in start:
        raw.close()
        raise ValueError("Arquivo binário ou sem codificação reconhecida. Use UTF-8.")
    else:
        enc = "utf-8-sig"
    return io.TextIOWrapper(raw, encoding=enc, errors="replace")


def excerpt(s, cap):
    if len(s) <= cap:
        return s
    return s[:cap-24] + " [...] " + s[-17:]


def mascarar(linha):
    """(linha com os valores sensíveis trocados por [oculto], quantos trechos foram escondidos)."""
    n = 0
    for padrao, troca in ((CHAVE_VALOR, lambda m: m.group(1) + m.group(2) + OCULTO),
                          (CABECALHO, lambda m: m.group(1) + " " + OCULTO),
                          (PREFIXOS, lambda m: OCULTO),
                          (URL_SENHA, lambda m: m.group(1) + OCULTO + "@")):
        linha, k = padrao.subn(troca, linha)
        n += k
    return linha, n


def classificar(linha):
    """'erro', 'aviso' ou ''. Os casos de 'zero erro' não contam."""
    resto = NEGACAO.sub(" ", linha)
    if ERROR.search(resto):
        return "erro"
    if WARNING.search(resto):
        return "aviso"
    return ""


def summary(args):
    path = local_path(args.arquivo)
    cap = args.limite
    first = []
    last = deque(maxlen=cap)
    warnings = deque(maxlen=cap)
    tail = deque(maxlen=cap)
    count = err = warn = hidden = 0
    inkey = False
    with source(path) as src:
        for count, raw in enumerate(src, 1):
            line = " ".join(ANSI.sub("", raw).split())
            if PRIVSTART.search(line):
                inkey = True
            if inkey:
                if PRIVEND.search(line):
                    inkey = False
                hidden += 1
                line = "[trecho de chave privada omitido]"
                tipo = ""
            else:
                tipo = classificar(line)          # classifica ANTES de esconder o dado sensível
                line, n = mascarar(line)
                if n:
                    hidden += 1
            if not line:
                continue
            item = (count, excerpt(line, args.largura))
            tail.append(item)
            if tipo == "erro":
                err += 1
                if len(first) < max(1, cap//3):
                    first.append(item)
                last.append(item)
            elif tipo == "aviso":
                warn += 1
                warnings.append(item)
    selected = {}
    seen = set()

    def add(items, repetir=False):
        for n, line in items:
            if len(selected) >= cap:
                break
            if n in selected or (line in seen and not repetir):
                continue
            seen.add(line)
            selected[n] = line
    add(first, repetir=True)
    add(list(tail)[-2:])
    add(reversed(last))
    add(reversed(warnings))
    add(reversed(tail))
    code = args.codigo
    tag = "não informado" if code is None else str(code) + (" (falha)" if code else " (saída zero)")
    print(f"Linhas lidas: {count} | Exibidas: {len(selected)} | Código de origem: {tag}")
    print(f"Indícios textuais de erro: {err} | Avisos: {warn} | Linhas com dado sensível escondido: {hidden}")
    for n, line in sorted(selected.items()):
        print(f"L{n} | {line}")
    print("Recorte parcial. Verifique as linhas no original antes de concluir. Revise dados sensíveis.")
    return 0 if code in (None, 0) else (code if 0 < code <= 255 else 1)


ATIVOS = re.compile(r"(?i)\b(?:participantes\s+ativos|agentes\s+ativos|ativos)\s*[:=]?\s*(\d+)")


def status(args):
    path = local_path(args.arquivo)
    if path.stat().st_size > 131072:
        raise ValueError("Registro grande demais para revisão rápida. Preserve o original e separe os detalhes.")
    with source(path) as src:
        data = src.read()
    n = len(data.split())
    issues = []
    if n > args.palavras:
        issues.append(f"{n} palavras. Meta sugerida: {args.palavras}. Mova detalhes para referências.")
    for label in HEADERS:
        pattern = r"^[ \t]*(?:[-*][ \t]*)?" + re.escape(label) + r"[ \t]*:[ \t]*(.*)$"
        hits = re.findall(pattern, data, re.I | re.M)
        if len(hits) != 1 or not hits[0].strip() or hits[0].strip().startswith(("[", "<", "{")):
            issues.append("Preencha uma vez, na mesma linha: " + label)
    if args.metodo:
        limite = teto(args.metodo, args.modo)
        achado = ATIVOS.search(data)
        if limite is not None and not achado:
            issues.append("Informe 'ativos: N' em Estado e versão para conferir o teto do método %s." % args.metodo)
        elif limite is not None and int(achado.group(1)) > limite:
            issues.append("Ativos: %s. O teto do método %s%s é %d. Libere vagas antes de continuar."
                          % (achado.group(1), args.metodo, "-" + args.modo if args.modo else "", limite))
    if any(mascarar(line)[1] or PRIVSTART.search(line) for line in data.splitlines()):
        issues.append("Revise possíveis dados sensíveis antes de compartilhar o registro.")
    print(tr(f"{n} palavras. Conferência de estrutura, sem validação dos fatos.", f"{n} words. Structure check only; facts are not validated."))
    if issues:
        print("\n".join(issues))
        return 1
    print(tr("Oito campos presentes. Confira o estado real, as versões e as evidências.",
             "All eight fields present. Check the real state, the versions and the evidence."))
    return 0


def count_words(args):
    path = local_path(args.arquivo)
    with source(path) as src:
        n = len(src.read().split())
    eco = args.perfil == "economico"
    metas = {"subagente": 40 if eco else 60, "especialista": 40 if eco else 60, "retorno": 40 if eco else 60,
             "equipe": 70 if eco else 100, "coordenacao": 70 if eco else 100, "global": 120 if eco else 180}
    meta = metas[args.nivel]
    print(tr(f"{n} palavras | nível {args.nivel} | perfil {args.perfil} | meta {meta}.",
             f"{n} words | level {args.nivel} | profile {args.perfil} | target {meta}."))
    if n > meta:
        print(tr("Acima da meta. Mantenha objetivo, decisões, versão, provas e próxima ação; mova o resto para referências.",
                 "Above the target. Keep goal, decisions, version, evidence and next action; move the rest to references."))
        return 1
    print(tr("Dentro da meta.", "Within the target."))
    return 0


def method(args):
    data = regras()
    pedido = args.numero
    mid, cat, aviso = aplicar(pedido, args.categoria, data)
    print(ler_kit("NUCLEO.md")+"\n")
    print(ler_kit("metodos", mid+".md")+"\n")
    nome = data["categories"][cat]["name"]
    top = teto(mid, cat)
    codigo = mid + ("-" + cat if mid in MULTI or cat in ("GE", "AE") and mid not in ("06",) else "")
    if aviso:
        print(aviso)
    print(f"{codigo} | {data['methods'][int(mid)-1]['name']} | {nome} | " + tr("Claude Code com Opus | ", "Claude Code with Opus | ")
          + (tr("teto conforme a necessidade.", "cap as needed.") if top is None
             else tr(f"teto de {top} ativo{'s' if top > 1 else ''}.", f"cap of {top} active agent{'s' if top > 1 else ''}.")))
    print(data["categories"][cat]["policy"])
    if mid in MULTI:
        ias, subs = MULTI[mid]
        fora = [x for x in ("Codex", "Antigravity", "OpenCode") if x not in ias]
        print(tr("Equipe desta execução: %s, com o Claude como líder. Trabalhe só com essas IAs%s.",
                 "Team for this run: %s, with Claude as leader. Work only with these AIs%s.")
              % (" + ".join(ias), (tr("; não chame ", "; do not call ") + tr(" nem ", " or ").join(fora)) if fora else ""))
        if subs:
            eco1 = cat in ("GE", "AE")
            print(tr("Cada coordenador (%s) coordena até %s. Conte o Claude uma vez. Subagentes não delegam.",
                     "Each coordinator (%s) handles up to %s. Count Claude once. Subagents do not delegate.")
                  % (", ".join(ias), tr("um subagente" if eco1 else "dois subagentes", "one subagent" if eco1 else "two subagents")))
        print(tr("Antes de distribuir: ", "Before handing out work: ") + "python bspa.py conectar --metodo %s --provar%s"
              % (mid, " --subagentes" if subs else ""))
    if cat in ("A", "AE"):
        print(data["autonomy"])
    print(data["leader"])
    print(data["plugins_rule"])
    eco = cat in ("GE", "AE") or mid == "06"
    print(tr("Metas de resumo em palavras: ", "Summary targets in words: ") + ", ".join("%s %d" % (n, v) for n, v in niveis(mid, eco)) + ".")
    tarefas = list(args.tarefa)
    if args.projeto:
        proj = {p[0]: p for p in data["projects"]}[args.projeto]
        print(tr(f"Projeto: {proj[1]}. Chaves típicas (pedidas no fim): {proj[6]}.",
                 f"Project: {proj[1]}. Typical keys (asked at the end): {proj[6]}."))
        tarefas += [t for t in proj[5] if t not in tarefas]
    for tag, name, _, advice in data["topics"]:
        if tag in tarefas:
            print(name+" | "+advice)
    print(data["final_review"])
    return 0


def suggest(args):
    data = regras()
    proj = {p[0]: p for p in data["projects"]}
    if not args.projeto:
        print(tr("Tipos de projeto (use --projeto TIPO --tamanho pequeno|medio|grande):",
                 "Project types (use --projeto TYPE --tamanho pequeno|medio|grande = small|medium|large):"))
        for p in data["projects"]:
            print(f"  {p[0]:<11} {p[1]} | " + tr(f"pequeno {p[3][0]}, médio {p[3][1]}, grande {p[3][2]}",
                                                   f"small {p[3][0]}, medium {p[3][1]}, large {p[3][2]}"))
        return 0
    p = proj[args.projeto]
    base = p[3][("pequeno", "medio", "grande").index(args.tamanho)]
    tam = data["sizes"][args.tamanho].lower()
    print(f"{p[1]} ({tam}): " + tr("indicada a ", "suggested ") + f"{base} | {data['methods'][int(base)-1]['name']}. {p[4]}")
    for cat in CATEGORIAS:
        rota = data["route"][base]
        if cat in rota:
            final = rota[cat]
            print(f"  {data['categories'][cat]['name']:<19} -> {final}" + ("" if final == base else tr(" (par da %s)", " (pair of %s)") % base))
        else:
            print(f"  {data['categories'][cat]['name']:<19} -> " + tr(f"não se aplica (equipe autônoma); use 07 a 12 com {cat}",
                                                                      f"does not apply (autonomous team); use 07 to 12 with {cat}"))
    if base in ("07", "08"):
        print(tr("  Sem o Codex: 09 ou 10 (Claude + Antigravity). Com o OpenCode: 11 ou 12 (Claude + Antigravity + OpenCode).",
                 "  Without Codex: 09 or 10 (Claude + Antigravity). With OpenCode: 11 or 12 (Claude + Antigravity + OpenCode)."))
    print(tr("Qualquer metodologia serve para qualquer projeto; esta é só a sugestão de partida.",
             "Any methodology works for any project; this is only the suggested starting point."))
    print(tr(f"Chaves típicas (pedidas no fim): {p[6]}.", f"Typical keys (asked at the end): {p[6]}."))
    return 0


def _rodar(cmd, timeout):
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, errors="replace",
                           stdin=subprocess.DEVNULL)
        return p.returncode, (p.stdout or "") + (p.stderr or "")
    except (OSError, subprocess.TimeoutExpired) as exc:
        return None, str(exc)


def achar(nome, extras):
    """Procura o programa no PATH e depois nos lugares conhecidos de instalação."""
    caminho = shutil.which(nome)
    if caminho:
        return caminho
    for padrao in extras:
        achados = sorted(Path.home().glob(padrao)) if not Path(padrao).is_absolute() else             sorted(Path(padrao).parent.glob(Path(padrao).name))
        if achados:
            return str(achados[-1])
    return None


def connect(args):
    """Confere Claude Code, Codex, Antigravity e OpenCode. Com --metodo, só as IAs daquela metodologia (07 a 12).
    Com --provar, manda uma tarefa curta (consome um pouco de cota). OpenCode responde com 'opencode run'.
    Codex responde pelo terminal ('codex exec'). O Antigravity IDE não devolve resposta no terminal: a tarefa é aberta
    com 'antigravity-ide chat -m agent' e a resposta volta por arquivo, que o Claude lê."""
    import os
    import time
    local = os.environ.get("LOCALAPPDATA", "")
    codex = achar(args.codex, [".vscode/extensions/openai.chatgpt-*/bin/windows-x86_64/codex.exe",
                               ".vscode/extensions/openai.chatgpt-*/bin/*/codex"])
    agy = achar(args.antigravity, [".gemini/bin/agy.exe", ".gemini/bin/agy"]) or achar("antigravity-ide", [
        str(Path(local) / "Programs" / "Antigravity IDE" / "bin" / "antigravity-ide.cmd")] if local else [])
    claude = achar(args.claude, [])
    opencode = achar(args.opencode, [])
    ok_total = True
    linhas = []
    quer = set(MULTI[args.metodo][0]) if args.metodo else {"Claude", "Codex", "Antigravity", "OpenCode"}
    todas = (("Claude Code", claude), ("Codex", codex), ("Antigravity", agy), ("OpenCode", opencode))
    for nome, caminho in [x for x in todas if x[0].split()[0] in quer]:
        if not caminho:
            ok_total = False
            linhas.append(f"{nome}: não encontrado. Instale ou indique o caminho (--{nome.split()[0].lower()}).")
            continue
        rc, saida = _rodar([caminho, "--version"], 30)
        versao = " ".join(saida.split())[:60] if rc == 0 else "versão não informada"
        linha = f"{nome}: instalado ({versao}) em {caminho}."
        if nome == "OpenCode":
            linha += f" Modelo: {modelo_opencode(args.modelo)}."
        if args.provar and nome == "Codex":
            rc, saida = _rodar([caminho, "exec", "--skip-git-repo-check", "Responda apenas a palavra BSPA-OK. Não altere arquivos."], args.tempo)
            ok = rc == 0 and "BSPA-OK" in saida
            ok_total &= ok
            linha += " Prova: respondeu BSPA-OK." if ok else " Prova: falhou (%s)." % ("sem resposta" if rc is None else "código %s" % rc)
        if args.provar and nome == "Antigravity":
            alvo = Path.cwd() / "bspa-prova-antigravity.txt"
            if alvo.exists():
                alvo.unlink()
            if Path(caminho).name.lower().startswith("agy"):
                cmd = [caminho, "-p", "Responda apenas a palavra BSPA-OK. Não altere arquivos."]
                rc, saida = _rodar(cmd, args.tempo)
                ok = rc == 0 and "BSPA-OK" in saida
            else:
                _rodar([caminho, "chat", "-m", "agent", "-r",
                        f"Crie o arquivo {alvo.name} nesta pasta contendo apenas BSPA-OK. Não altere mais nada."], 60)
                fim = time.time() + args.tempo
                while time.time() < fim and not alvo.exists():
                    time.sleep(3)
                ok = alvo.exists() and "BSPA-OK" in alvo.read_text(encoding="utf-8", errors="replace")
            ok_total &= ok
            linha += " Prova: BSPA-OK recebido." if ok else " Prova: sem BSPA-OK no tempo (confira a janela do Antigravity)."
        if args.provar and nome == "OpenCode":
            rc, saida = _rodar([caminho, "run", "-m", modelo_opencode(args.modelo),
                                "Responda apenas a palavra BSPA-OK. Não altere arquivos."], args.tempo)
            ok = rc == 0 and "BSPA-OK" in saida
            ok_total &= ok
            linha += " Prova: respondeu BSPA-OK." if ok else " Prova: falhou (%s)." % ("sem resposta" if rc is None else "código %s" % rc)
        linhas.append(linha)
    print("\n".join(linhas))
    if args.subagentes:
        ok_total &= _provar_subagentes(quer, claude, args)
    if not args.provar:
        print("Sem --provar: só conferi a instalação. A delegação real não foi testada.")
    resultado = "completa" if ok_total and args.provar else "parcial"
    alvo = args.metodo or "07 a 12"
    print(f"Para o CHECKPOINT: conexão {alvo} {resultado}. Declare a metodologia completa só com a prova de cada IA da equipe.")
    return 0 if ok_total else 1


PROVA_SUB = ("Teste de prontidão do BSPA. Use a sua ferramenta de subagentes ({ferr}) para chamar 1 ajudante com esta "
             "tarefa: Responda apenas SUB-OK. Não altere arquivos. Quando ele responder, responda apenas BSPA-SUB-OK. "
             "Não altere arquivos e não faça mais nada.")


def _provar_subagentes(quer, claude, args):
    """Cada IA da equipe chama 1 ajudante que só responde SUB-OK. Codex, Antigravity e OpenCode trabalham nas janelas
    deles (o programador vê e grava); o Claude é provado aqui mesmo. Devolve True se todos chamaram o ajudante."""
    import json
    import tempfile
    import time
    ok_total = True
    pasta = Path.cwd()
    esperar = {}
    tmp = Path(tempfile.gettempdir())
    for ia, nome in (("codex", "Codex"), ("antigravity", "Antigravity"), ("opencode", "OpenCode")):
        if nome not in quer:
            continue
        arq = tmp / f"bspa-prontidao-{ia}-{int(time.time())}.json"
        arq.unlink(missing_ok=True)
        cmd = [sys.executable, str(Path(__file__).resolve()), "equipe", "--ia", ia, "--pasta", str(pasta),
               "--tarefa", PROVA_SUB.format(ferr=FERRAMENTA_SUB[ia]), "--titulo", f"Prontidão {nome}",
               "--resultado", str(arq), "--sem-codigo", "--aqui"]
        if ia == "opencode" and args.modelo:
            cmd += ["--modelo", args.modelo]
        subprocess.Popen(cmd, creationflags=getattr(subprocess, "CREATE_NEW_CONSOLE", 0), cwd=str(pasta))
        esperar[nome] = arq
    if esperar:
        print("Janelas abertas: " + ", ".join(esperar) + ". Esperando os ajudantes...", flush=True)
    if "Claude" in quer and claude:
        rc, saida = _rodar([claude, "-p", PROVA_SUB.format(ferr="Agent"), "--output-format", "stream-json", "--verbose"],
                           args.tempo)
        chamou = bool(re.search(r'"name":\s*"(Agent|Task)"', saida))
        ok = rc == 0 and chamou and "BSPA-SUB-OK" in saida
        ok_total &= ok
        print(f"Claude Code: ajudante {'respondeu ✅' if ok else 'não foi chamado ❌' if not chamou else 'chamado, mas sem resposta ❌'}",
              flush=True)
    fim = time.time() + args.tempo * 2
    while esperar and time.time() < fim:
        for nome, arq in list(esperar.items()):
            if arq.exists():
                r = json.loads(arq.read_text(encoding="utf-8"))
                ok = r["codigo"] == 0 and r["ajudantes"] >= 1 and "BSPA-SUB-OK" in r["fala"]
                ok_total &= ok
                motivo = "respondeu ✅" if ok else "não foi chamado ❌" if not r["ajudantes"] else "chamado, mas sem resposta ❌"
                print(f"{nome}: ajudante {motivo}", flush=True)
                arq.unlink(missing_ok=True)
                del esperar[nome]
        time.sleep(2)
    for nome in esperar:
        ok_total = False
        print(f"{nome}: sem resultado no tempo ❌ (confira a janela)")
    return ok_total


# ---------------------------------------------------------------------------------------------------------------
# Escritório dos robôs (habblaud, opcional). Os avisos vão só para o computador local (127.0.0.1) e nunca travam
# o trabalho: com o escritório desligado, o aviso é ignorado em silêncio.
EQUIPES = {"lider": ("bspa-lider", "BSPA Claude (líder)"), "t2": ("bspa-t2", "BSPA Codex"),
           "t3": ("bspa-t3", "BSPA Antigravity"), "t4": ("bspa-t4", "BSPA OpenCode"), "aux": ("bspa-aux", "BSPA Ajudante")}
# OpenCode no BSPA (dono, 18/12): sempre o DeepSeek Flash grátis do OpenCode Zen; no plano OpenCode Go, o Flash do Go.
# Outro modelo só se o programador pedir (--modelo ou a variável BSPA_OPENCODE_MODELO).
OPENCODE_MODELO = "opencode/deepseek-v4.1-flash-free"
OPENCODE_GO = "opencode-go/deepseek-v4.1-flash"


def modelo_opencode(pedido=None):
    import os
    escolha = (pedido or os.environ.get("BSPA_OPENCODE_MODELO") or "").strip()
    if escolha.lower() == "go":
        return OPENCODE_GO
    return escolha or OPENCODE_MODELO


# Cor do robô de cada IA: Codex verde-água (t2), Antigravity roxo (t3), OpenCode azul (t4).
IA_EQUIPE = {"codex": "t2", "antigravity": "t3", "opencode": "t4"}


def avisar(evento, equipe, sessao, pasta, porta=None, **extra):
    """Manda um evento ao escritório (POST /api/external/events). Devolve True se ele recebeu."""
    import json
    import os
    import urllib.request
    tool, rotulo = EQUIPES[equipe]
    corpo = {"event": evento, "tool": tool, "toolLabel": rotulo, "session": f"{tool}:{sessao}"[:200],
             "cwd": str(Path(pasta).resolve())}
    corpo.update({k: str(v)[:500] for k, v in extra.items() if v})
    porta = porta or int(os.environ.get("HABBLAUD_PORT", "4747"))
    pedido = urllib.request.Request(f"http://127.0.0.1:{porta}/api/external/events", method="POST",
                                    data=json.dumps(corpo).encode("utf-8"),
                                    headers={"content-type": "application/json"})
    try:
        with urllib.request.urlopen(pedido, timeout=3) as r:
            return 200 <= r.status < 300
    except OSError:
        return False


def office(args):
    """Aviso manual ao escritório: o líder e os ajudantes do Claude, que o escritório não vê sozinho."""
    ok = avisar(args.evento, args.equipe, args.id, args.pasta, args.porta, title=args.titulo, text=args.texto,
                kind=args.tipo if args.evento == "activity" else None)
    print("Escritório: aviso recebido." if ok else "Escritório desligado ou fora do ar: aviso ignorado.")
    return 0


# Cores do terminal (Windows 10+ entende ANSI depois do os.system('')).
COR = {"t2": "\x1b[38;2;95;211;176m", "t3": "\x1b[38;2;169;139;255m", "t4": "\x1b[38;2;79;163;255m", "lider": "\x1b[38;2;242;166;90m",
       "cinza": "\x1b[38;2;157;179;198m", "ok": "\x1b[38;2;120;220;120m", "erro": "\x1b[38;2;255;110;110m",
       "fim": "\x1b[0m"}


def _linha(cor, marca, texto):
    texto = " ".join(str(texto).split())
    print(f"{COR.get(cor, '')}{marca}{COR['fim']} {texto[:300]}", flush=True)


def _titulo(texto):
    """Mantém o nome da janela: o codex.cmd troca o título para 'cmd.exe' quando começa."""
    if os.name == "nt":
        try:
            import ctypes
            ctypes.windll.kernel32.SetConsoleTitleW(texto)
        except (OSError, AttributeError):
            pass


class _VigiaCodigo:
    """Mostra na janela o código que a IA escreveu: guarda uma cópia de cada arquivo de texto da pasta e, quando um
    muda, imprime a diferença (+ verde, - vermelho). Roda no computador, sem gastar cota de nenhuma IA."""
    PULAR = {".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build", ".next", ".cache"}
    TEXTO = {".html", ".htm", ".css", ".scss", ".js", ".mjs", ".cjs", ".jsx", ".ts", ".tsx", ".json", ".md", ".py",
             ".txt", ".yml", ".yaml", ".toml", ".sql", ".sh", ".ps1", ".bat", ".cmd", ".vue", ".svelte", ".xml", ".svg",
             ".java", ".kt", ".go", ".rs", ".php", ".rb", ".cs", ".c", ".h", ".cpp", ".lua", ".ini", ".env.example"}
    MAX_LINHAS = 40

    def __init__(self, pasta):
        self.pasta = Path(pasta)
        self.copias, self.marcas, self.ultima = {}, {}, 0.0
        self._varrer(inicial=True)

    def _arquivos(self):
        n = 0
        for raiz, pastas, nomes in os.walk(self.pasta):
            pastas[:] = [p for p in pastas if p not in self.PULAR]
            for nome in nomes:
                p = Path(raiz) / nome
                if p.suffix.lower() in self.TEXTO:
                    n += 1
                    if n > 3000:
                        return
                    yield p

    def _varrer(self, inicial=False):
        mudou = []
        for p in self._arquivos():
            try:
                st = p.stat()
            except OSError:
                continue
            marca = (st.st_mtime_ns, st.st_size)
            if self.marcas.get(p) == marca:
                continue
            self.marcas[p] = marca
            if st.st_size > 400_000:
                continue
            try:
                novo = p.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            antigo = self.copias.get(p)
            self.copias[p] = novo
            if not inicial and antigo != novo:
                mudou.append((p, antigo, novo))
        return mudou

    def mostrar(self, forcar=False):
        import difflib
        import time
        if not forcar and time.time() - self.ultima < 1.0:
            return
        self.ultima = time.time()
        for p, antigo, novo in self._varrer():
            rel = p.relative_to(self.pasta).as_posix()
            linhas = list(difflib.unified_diff((antigo or "").splitlines(), novo.splitlines(), lineterm="", n=1))[2:]
            mais = sum(1 for l in linhas if l.startswith("+"))
            menos = sum(1 for l in linhas if l.startswith("-"))
            cab = "arquivo novo" if antigo is None else f"+{mais} -{menos}"
            print(f"{COR['cinza']}   ┌ {rel} ({cab}){COR['fim']}", flush=True)
            for l in linhas[:self.MAX_LINHAS]:
                l = mascarar(l)[0][:170]
                cor = COR["ok"] if l.startswith("+") else COR["erro"] if l.startswith("-") else COR["cinza"]
                print(f"{COR['cinza']}   │{COR['fim']} {cor}{l}{COR['fim']}", flush=True)
            if len(linhas) > self.MAX_LINHAS:
                print(f"{COR['cinza']}   └ ... mais {len(linhas) - self.MAX_LINHAS} linhas{COR['fim']}", flush=True)
            else:
                print(f"{COR['cinza']}   └{COR['fim']}", flush=True)


# Ferramenta de subagentes de cada IA (conferido em 18/12): o Codex tem spawn_agent (recurso multi_agent), o
# Antigravity tem invoke_subagent e o OpenCode tem a ferramenta subagent (era task antes da versão 2.5).
FERRAMENTA_SUB = {"codex": "spawn_agent", "antigravity": "invoke_subagent", "opencode": "subagent"}
PADRAO_SUB = re.compile(r"spawn_agent|invoke_subagent|collab|subagent|\btask\b", re.I)


def _pedido_ajudantes(ia, n):
    return (f"\n\nAJUDANTES (obrigatório nesta metodologia): use {n} ajudante(s) de verdade com a sua ferramenta de "
            f"subagentes ({FERRAMENTA_SUB[ia]}). Dê a cada ajudante uma parte delimitada desta tarefa, com os arquivos que "
            f"ele pode mexer; ajudante não chama outro ajudante. Você confere e junta o que eles entregarem.")


def _ler_tarefa(valor):
    if valor.startswith("@"):
        return local_path(valor[1:]).read_text(encoding="utf-8")
    return valor


def _evento_codex(obj):
    """Traduz uma linha do 'codex exec --json' para (marca, texto, tipo para o escritório)."""
    item = obj.get("item") or {}
    tipo, fase = item.get("type"), obj.get("type")
    if tipo == "agent_message" and fase == "item.completed":
        return "💬", item.get("text", ""), "respond"
    if tipo == "command_execution" and fase == "item.started":
        comando = re.sub(r'^"?[A-Z]:\\[^"]*?powershell\.exe"?\s+-Command\s+', "", item.get("command", ""), flags=re.I)
        return "▶", "Rodando: " + comando.strip('"'), "run"
    if tipo == "file_change" and fase == "item.completed":
        arquivos = ", ".join(c.get("path", "") for c in item.get("changes", []))
        return "✎", "Editou: " + arquivos, "edit"
    if tipo == "reasoning" and fase == "item.completed":
        return "…", item.get("text", ""), "think"
    if tipo and tipo != "agent_message" and fase == "item.started" and PADRAO_SUB.search(
            tipo + " " + str(item.get("tool") or item.get("name") or "")):
        return "🤝", "Chamou ajudante: " + str(item.get("prompt") or item.get("description") or item.get("tool") or tipo), "subagent"
    if tipo in ("web_search", "mcp_tool_call") and fase == "item.started":
        return "⌕", item.get("query") or item.get("tool") or tipo, "web"
    if fase == "turn.completed":
        u = obj.get("usage", {})
        return "✔", f"Terminou. Tokens: {u.get('input_tokens', 0)} de entrada, {u.get('output_tokens', 0)} de saída.", None
    if fase in ("turn.failed", "error"):
        return "✖", (obj.get("error") or {}).get("message") or obj.get("message") or "falhou", None
    return None


def _evento_opencode(obj):
    """Traduz uma linha do 'opencode run --format json' (eventos text, tool_use, step_finish, error)."""
    tipo = obj.get("type", "")
    parte = obj.get("part") or {}
    if tipo == "text":
        texto = parte.get("text") or obj.get("text") or ""
        return ("💬", texto, "respond") if texto.strip() else None
    if tipo in ("tool_use", "tool"):
        nome = parte.get("tool") or obj.get("tool") or "ferramenta"
        entrada = ((parte.get("state") or {}).get("input") or {})
        alvo = entrada.get("filePath") or entrada.get("path") or entrada.get("command") or entrada.get("url") or                entrada.get("pattern") or ""
        alvo = Path(alvo).name if (entrada.get("filePath") or entrada.get("path")) else str(alvo)
        if nome.lower() in ("task", "subagent"):
            return "🤝", "Chamou ajudante: " + str(entrada.get("description") or entrada.get("prompt") or "")[:200], "subagent"
        classe = "edit" if re.search(r"write|edit|patch", nome, re.I) else                  "run" if re.search(r"bash|shell|command", nome, re.I) else                  "web" if re.search(r"web|fetch|search", nome, re.I) else                  "read" if re.search(r"read|list|glob|grep", nome, re.I) else "other"
        marca = {"edit": "✎", "run": "▶", "web": "⌕", "read": "◇"}.get(classe, "•")
        rotulo = {"edit": "Editando", "run": "Rodando", "web": "Pesquisando", "read": "Lendo"}.get(classe, nome)
        return marca, f"{rotulo}: {alvo}".strip(": "), classe
    if tipo == "step_finish" and (parte.get("reason") in ("stop", None)) and parte.get("tokens"):
        tk = parte.get("tokens") or {}
        return "✔", f"Passo concluído. Tokens: {tk.get('input', 0)} de entrada, {tk.get('output', 0)} de saída.", None
    if tipo == "error":
        erro = obj.get("error") or {}
        return "✖", (erro.get("data") or {}).get("message") or erro.get("name") or obj.get("message") or "falhou", None
    return None


class _LeitorAgy:
    """Traduz o 'agy -p --output-format stream-json' (eventos init, step_update e result).
    O texto chega em pedaços (text_delta): junta por passo e mostra quando o passo termina."""

    def __init__(self):
        self.textos = {}
        self.ajudantes = set()

    def __call__(self, obj):
        ev = obj.get("event", "")
        if ev == "result":
            r = obj.get("result") or {}
            if r.get("status") != "SUCCESS":
                return "✖", r.get("error") or r.get("status") or "falhou", None
            u = r.get("usage") or {}
            return "✔", f"Terminou em {r.get('duration_seconds', 0):.0f} s. Tokens: {u.get('total_tokens', 0)}.", None
        if ev != "step_update":
            return None
        st = obj.get("step_update") or {}
        passo, estado, tipo = st.get("step_index"), st.get("state"), st.get("step_type")
        if tipo == "agent_response":
            self.textos[passo] = self.textos.get(passo, "") + (st.get("text_delta") or "")
            if estado == "DONE":
                texto = self.textos.pop(passo, "").strip()
                return ("💬", texto, "respond") if texto else None
            return None
        nome_ferr = str(st.get("tool_name") or "").lower()
        if "invoke_subagent" in nome_ferr or "subagent" in str(tipo or "").lower():
            # O Antigravity nem sempre manda o estado ACTIVE desta ferramenta: conta uma vez por passo, em qualquer estado.
            if passo in self.ajudantes:
                return None
            self.ajudantes.add(passo)
            par = (st.get("tool_info") or {}).get("parameters") or {}
            return "🤝", "Chamou ajudante: " + str(par.get("Role") or par.get("Prompt") or par.get("prompt") or "")[:200], "subagent"
        if tipo == "tool" and estado == "ACTIVE":
            nome = st.get("tool_name") or "ferramenta"
            par = (st.get("tool_info") or {}).get("parameters") or {}
            if "subagent" in nome.lower() and "invoke" in nome.lower():
                return "🤝", "Chamou ajudante: " + str(par.get("Task") or par.get("task") or par.get("Prompt") or
                                                     par.get("prompt") or par.get("Name") or par.get("name") or "")[:200], "subagent"
            alvo = par.get("Path") or par.get("path") or par.get("CommandLine") or par.get("command") or                 par.get("Url") or par.get("query") or ""
            alvo = Path(alvo).name if (par.get("Path") or par.get("path")) else str(alvo)
            classe = "edit" if re.search(r"write|edit|replace|create", nome, re.I) else                 "run" if re.search(r"command|shell|run|exec", nome, re.I) else                 "web" if re.search(r"browser|web|url|search_web", nome, re.I) else                 "read" if re.search(r"read|view|list|find|grep|search", nome, re.I) else "other"
            marca = {"edit": "✎", "run": "▶", "web": "⌕", "read": "◇"}.get(classe, "•")
            rotulo = {"edit": "Editando", "run": "Rodando", "web": "Pesquisando", "read": "Lendo"}.get(classe, nome)
            return marca, f"{rotulo}: {alvo}".strip(": "), classe
        return None


def team_run(args):
    """Põe uma equipe (Codex, Antigravity ou OpenCode) para trabalhar numa janela própria, mostrando o andamento em texto claro
    e avisando o escritório. Consome cota da IA escolhida. Sem --aqui, abre uma janela nova e volta na hora."""
    import json
    import os
    import time
    pasta = Path(args.pasta).resolve()
    if not pasta.is_dir():
        raise ValueError(f"pasta não encontrada: {pasta}")
    if not args.aqui:
        cmd = [sys.executable, str(Path(__file__).resolve()), "equipe", "--ia", args.ia, "--pasta", str(pasta),
               "--tarefa", args.tarefa, "--titulo", args.titulo or "", "--aqui"]
        if args.porta:
            cmd += ["--porta", str(args.porta)]
        if args.modelo:
            cmd += ["--modelo", args.modelo]
        if args.ajudantes:
            cmd += ["--ajudantes", str(args.ajudantes)]
        if args.resultado:
            cmd += ["--resultado", args.resultado]
        if args.fechar:
            cmd += ["--fechar"]
        if args.sem_codigo:
            cmd += ["--sem-codigo"]
        subprocess.Popen(cmd, creationflags=getattr(subprocess, "CREATE_NEW_CONSOLE", 0), cwd=str(pasta))
        print(f"Equipe {args.ia} aberta numa janela nova, trabalhando em {pasta}.")
        return 0
    os.system("")  # liga as cores no console do Windows
    equipe = IA_EQUIPE[args.ia]
    nome = {"codex": "Codex", "antigravity": "Antigravity", "opencode": "OpenCode"}[args.ia]
    titulo = args.titulo or f"Equipe {nome}"
    janela = f"BSPA - {titulo}"
    _titulo(janela)
    tarefa = _ler_tarefa(args.tarefa)
    if args.ajudantes:
        tarefa += _pedido_ajudantes(args.ia, args.ajudantes)
    sessao = f"{args.ia}:{pasta.name}:{int(time.time())}"
    print(f"{COR[equipe]}━━━ BSPA · {titulo} ({nome}) ━━━{COR['fim']}")
    _linha("cinza", "📁", pasta)
    _linha("cinza", "📋", tarefa)
    print()
    if args.ia == "codex":
        exe = achar("codex", [".vscode/extensions/openai.chatgpt-*/bin/windows-x86_64/codex.exe"])
        # "-" = tarefa pela entrada padrão: o codex.cmd do Windows corta o texto na primeira quebra de linha.
        cmd = [exe, "exec", "--json", "--skip-git-repo-check", "--approve-for-me", "-C", str(pasta), "-"]
        traduzir = _evento_codex
    elif args.ia == "opencode":
        exe = achar("opencode", [])
        # A tarefa vai anexada num arquivo: o opencode.cmd do Windows corta o texto na primeira quebra de linha.
        anexo = pasta / ".bspa-tarefa-opencode.md"
        anexo.write_text(tarefa, encoding="utf-8")
        cmd = [exe, "run", "--format", "json", "--auto", "-m", modelo_opencode(args.modelo), "--title", titulo,
               "-f", str(anexo), "Siga exatamente as instruções do arquivo anexo .bspa-tarefa-opencode.md."]
        _linha("cinza", "🧠", "Modelo: " + modelo_opencode(args.modelo))
        traduzir = _evento_opencode
    else:
        exe = achar("agy", [".gemini/bin/agy.exe", ".gemini/bin/agy"])
        cmd = [exe, "-p", tarefa, "--output-format", "stream-json", "--mode", "accept-edits",
               "--dangerously-skip-permissions"]
        traduzir = _LeitorAgy()
    if not exe:
        _linha("erro", "✖", f"{nome} não encontrado. Rode: python bspa.py conectar")
        input("\nEnter para fechar.")
        return 1
    # O Codex aparece sozinho no escritório (ele lê as sessões do Codex); Antigravity e OpenCode precisam dos avisos.
    usar_avisos = args.ia in ("antigravity", "opencode") or args.avisar
    if usar_avisos:
        avisar("start", equipe, sessao, pasta, args.porta, title=titulo)
        avisar("prompt", equipe, sessao, pasta, args.porta, text=tarefa)
    vigia = None if args.sem_codigo else _VigiaCodigo(pasta)
    ajudantes = []
    ultima_fala = ""
    inicio = time.time()
    pela_entrada = cmd[-1] == "-"
    proc = subprocess.Popen(cmd, cwd=str(pasta), stdin=subprocess.PIPE if pela_entrada else subprocess.DEVNULL,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
    if pela_entrada:
        proc.stdin.write(tarefa)
        proc.stdin.close()
    for bruta in proc.stdout:
        _titulo(janela)
        if vigia:
            vigia.mostrar()
        bruta = bruta.strip()
        if not bruta:
            continue
        try:
            obj = json.loads(bruta)
        except ValueError:
            if not bruta.startswith("Reading additional input"):
                _linha("cinza", "·", mascarar(bruta)[0])
            continue
        achado = traduzir(obj)
        if not achado:
            continue
        marca, texto, tipo = achado
        if marca == "💬":
            ultima_fala = texto
        cor = "erro" if marca == "✖" else "ok" if marca == "✔" else equipe if marca in ("✎", "▶") else "cinza"
        _linha(cor, marca, mascarar(texto)[0])
        if tipo == "subagent":
            # Cada ajudante vira um robô cinza no escritório, na mesma sala da equipe.
            ajudantes.append(f"{sessao}:ajudante{len(ajudantes) + 1}")
            avisar("start", "aux", ajudantes[-1], pasta, args.porta, title=f"Ajudante {len(ajudantes)} ({nome})")
            avisar("prompt", "aux", ajudantes[-1], pasta, args.porta, text=texto[:200])
            continue
        if usar_avisos and tipo:
            avisar("activity", equipe, sessao, pasta, args.porta, text=texto[:200], kind=tipo)
    rc = proc.wait()
    if vigia:
        vigia.mostrar(forcar=True)
    for aj in ajudantes:
        avisar("end", "aux", aj, pasta, args.porta)
    if usar_avisos:
        avisar("end", equipe, sessao, pasta, args.porta)
    if args.ia == "opencode":
        (pasta / ".bspa-tarefa-opencode.md").unlink(missing_ok=True)
    minutos = (time.time() - inicio) / 60
    print()
    _linha("ok" if rc == 0 else "erro", "■", f"{nome} encerrou com código {rc} em {minutos:.1f} min." +
           (f" Ajudantes chamados: {len(ajudantes)}." if args.ajudantes else ""))
    if args.ajudantes and not ajudantes:
        _linha("erro", "!", f"Pedi {args.ajudantes} ajudante(s) e o {nome} não chamou nenhum.")
    if args.resultado:
        Path(args.resultado).write_text(json.dumps({"ia": args.ia, "codigo": rc, "ajudantes": len(ajudantes),
                                                    "fala": ultima_fala[-500:]}, ensure_ascii=False), encoding="utf-8")
    if not args.fechar:
        input("\nEnter para fechar esta janela.")
    return 0 if rc == 0 else 1


def between(lo, hi):
    def parse(value):
        v = int(value)
        if not lo <= v <= hi:
            raise argparse.ArgumentTypeError(f"Use valor entre {lo} e {hi}.")
        return v
    return parse


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    p = argparse.ArgumentParser(description=__doc__, epilog="--en (ou BSPA_LANG=en): saída em inglês em metodo, sugerir, estado e contar.")
    sub = p.add_subparsers(dest="acao", required=True)
    m = sub.add_parser("metodo", help="Ler apenas o núcleo e a ficha selecionada.")
    m.add_argument("numero", type=numero_do_metodo, help="01 a 12 ou identificador estável.")
    temas = [t[0] for t in regras()["topics"]]
    tipos = [p[0] for p in regras()["projects"]]
    m.add_argument("--categoria", "--modo", type=categoria, help="G, GE, A ou AE (N, A, E da 4.0 também valem).")
    m.add_argument("--modelo", choices=["opus"], type=str.lower, help="Sempre Opus. Fable só pelo pedido de permissão.")
    m.add_argument("--projeto", choices=tipos, help="Tipo de projeto: acrescenta os assuntos e as chaves típicas.")
    m.add_argument("--tarefa", action="append", choices=temas, default=[])
    m.set_defaults(run=method)
    g = sub.add_parser("sugerir", help="Sugerir a metodologia pelo tipo e tamanho do projeto.")
    g.add_argument("--projeto", choices=tipos)
    g.add_argument("--tamanho", choices=["pequeno", "medio", "grande"], default="medio")
    g.set_defaults(run=suggest)
    s = sub.add_parser("resumo", help="Selecionar indícios de erro, avisos e o final de um log local.")
    s.add_argument("arquivo")
    s.add_argument("--codigo", type=int, help="Código original do processo. Omita se desconhecido.")
    s.add_argument("--limite", type=between(4, 100), default=12, help="Linhas de trecho, de 4 a 100.")
    s.add_argument("--largura", type=between(60, 500), default=180, help="Caracteres por trecho.")
    s.set_defaults(run=summary)
    k = sub.add_parser("estado", help="Conferir o formato do registro de retomada e o teto de agentes.")
    k.add_argument("arquivo", nargs="?", default="CHECKPOINT.md")
    k.add_argument("--palavras", type=between(60, 1000), default=180)
    k.add_argument("--metodo", type=numero_do_metodo, help="Confere 'ativos: N' contra o teto do método.")
    k.add_argument("--categoria", "--modo", dest="modo", type=categoria)
    k.set_defaults(run=status)
    c = sub.add_parser("contar", help="Contar as palavras de um resumo e comparar com a meta do nível.")
    c.add_argument("arquivo")
    c.add_argument("--nivel", choices=["subagente", "especialista", "retorno", "equipe", "coordenacao", "global"],
                   default="global")
    c.add_argument("--perfil", choices=["padrao", "economico"], default="padrao")
    c.set_defaults(run=count_words)
    x = sub.add_parser("conectar", help="Conferir Claude Code, Codex, Antigravity e OpenCode antes das multi-IA (07 a 12).")
    x.add_argument("--metodo", type=numero_do_metodo, choices=sorted(MULTI), help="Conferir só as IAs desta metodologia.")
    x.add_argument("--provar", action="store_true",
                   help="Manda uma tarefa curta a cada IA executora. Consome um pouco de cota. Só com autorização.")
    x.add_argument("--subagentes", action="store_true",
                   help="Prontidão: cada IA chama 1 ajudante que só responde SUB-OK (abre as janelas; gasta pouca cota).")
    x.add_argument("--claude", default="claude")
    x.add_argument("--codex", default="codex")
    x.add_argument("--antigravity", default="agy")
    x.add_argument("--opencode", default="opencode")
    x.add_argument("--modelo", help="Modelo do OpenCode. Padrão: DeepSeek Flash grátis; 'go' usa o Flash do OpenCode Go.")
    x.add_argument("--tempo", type=between(10, 600), default=120, help="Segundos de espera por prova.")
    x.set_defaults(run=connect)
    e = sub.add_parser("equipe", help="Multi-IA: pôr a equipe do Codex, do Antigravity ou do OpenCode para trabalhar numa janela própria.")
    e.add_argument("--ia", required=True, choices=sorted(IA_EQUIPE), help="Qual IA comanda a equipe.")
    e.add_argument("--pasta", required=True, help="Pasta do projeto onde a equipe trabalha.")
    e.add_argument("--tarefa", required=True, help="Texto da tarefa, ou @arquivo.md com a tarefa.")
    e.add_argument("--titulo", help="Nome da equipe na janela e no escritório.")
    e.add_argument("--aqui", action="store_true", help="Trabalhar nesta janela em vez de abrir outra.")
    e.add_argument("--fechar", action="store_true", help="Fechar a janela sozinha ao terminar.")
    e.add_argument("--avisar", action="store_true", help="Avisar o escritório também para o Codex (ele já se mostra sozinho).")
    e.add_argument("--porta", type=int, help="Porta do escritório (padrão 4747).")
    e.add_argument("--ajudantes", type=between(1, 3), help="Quantos subagentes a IA deve chamar (metodologias com subagentes).")
    e.add_argument("--sem-codigo", action="store_true", help="Não mostrar o código mudando na janela.")
    e.add_argument("--resultado", help=argparse.SUPPRESS)
    e.add_argument("--modelo", help="Só OpenCode: modelo. Padrão: DeepSeek Flash grátis; 'go' usa o Flash do OpenCode Go.")
    e.set_defaults(run=team_run)
    o = sub.add_parser("escritorio", help="Avisar o escritório dos robôs: líder e ajudantes do Claude.")
    o.add_argument("evento", choices=["start", "prompt", "activity", "waiting", "idle", "end"])
    o.add_argument("--equipe", choices=sorted(EQUIPES), default="lider")
    o.add_argument("--id", required=True, help="Um id por agente; o mesmo do início ao fim.")
    o.add_argument("--pasta", default=".", help="Pasta do projeto (define a sala).")
    o.add_argument("--titulo")
    o.add_argument("--texto")
    o.add_argument("--tipo", default="other", help="activity: read, edit, write, run, test, think, respond...")
    o.add_argument("--porta", type=int)
    o.set_defaults(run=office)
    args = p.parse_args()
    try:
        return args.run(args)
    except (OSError, ValueError) as exc:
        print(tr("Não foi possível concluir a leitura: ", "Could not finish: ")+str(exc), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
