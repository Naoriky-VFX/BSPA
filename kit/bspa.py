#!/usr/bin/env python3
"""Metodologia BSPA 5.0. Leituras locais sob demanda. Python 3.9+.
'contrato', 'tarefas', 'retomar', 'dividir', 'rebalancear', 'lider', 'cotas' e 'substituir' leem e gravam só .bspa/ na pasta do projeto
(o 'cotas' só LÊ a cota: escritório, arquivos do Codex e 'agy usage', que não gastam tokens).
'aguardar-cota' espera sem gastar cota e, no modo autônomo, abre o Claude numa conversa nova quando a cota volta.
'fable alertar' (o Opus emite um alerta ao Fable) abre o Claude Code com o modelo Fable numa conversa nova.
'risco' e 'entrega' só leem a cota (como o 'cotas') e o registro: não gastam cota.
'preparar' confere o computador (programas, logins, plugins) sem instalar nada; quem instala é o Opus, com o sim da pessoa.
'apresentar' monta o PDF da apresentação sem IA, no Edge ou Chrome já instalado (invisível); sem navegador, avisa e segue.
Só 'conectar --provar' e 'equipe' chamam outra ferramenta (Codex, Antigravity, OpenCode), e apenas quando você pede.
'equipe' e 'escritorio' avisam o escritório dos robôs, se ele estiver ligado neste computador (127.0.0.1).
5.8.0: 'tipo', 'indice', 'pronto', 'lint', 'garantir', 'changelog', 'docs', 'ci', 'triagem' e 'operar' rodam por script
(sem IA e sem cota), em silêncio: só .bspa/ e o registro. BSPA_EQUIPE (o kit põe nas equipes) impede equipe de mexer em
teste de pronto."""
from __future__ import annotations
from collections import deque
from pathlib import Path
import argparse
import codecs
import io
import json
import os
import re
import shutil
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parent
VERSAO = "5.8.0"     # versão do kit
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


# Idioma da saída: --en em qualquer posição do comando ou BSPA_LANG=en. Vale para metodo, sugerir, estado e contar
# e para os comandos da 5.8 (tipo, indice, pronto, lint, garantir, changelog, docs, ci, triagem, operar) e as
# linhas 5.8 de contrato, devolver, tarefas, resumo e entrega. O que já está gravado em pt é traduzido ao mostrar.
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
        raise ValueError(tr("Arquivo binário ou sem codificação reconhecida. Use UTF-8.", "Binary file or unknown encoding. Use UTF-8."))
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
    tag = tr("não informado", "not given") if code is None else str(code) + (tr(" (falha)", " (failure)") if code else tr(" (saída zero)", " (zero exit)"))
    print(tr(f"Linhas lidas: {count} | Exibidas: {len(selected)} | Código de origem: {tag}",
             f"Lines read: {count} | Shown: {len(selected)} | Source exit code: {tag}"))
    print(tr(f"Indícios textuais de erro: {err} | Avisos: {warn} | Linhas com dado sensível escondido: {hidden}",
             f"Text signs of error: {err} | Warnings: {warn} | Lines with hidden sensitive data: {hidden}"))
    for n, line in sorted(selected.items()):
        print(f"L{n} | {line}")
    print(tr("Recorte parcial. Verifique as linhas no original antes de concluir. Revise dados sensíveis.",
             "Partial excerpt. Check the lines in the original before concluding. Review sensitive data."))
    return 0 if code in (None, 0) else (code if 0 < code <= 255 else 1)


ATIVOS = re.compile(r"(?i)\b(?:participantes\s+ativos|agentes\s+ativos|ativos)\s*[:=]?\s*(\d+)")


def status(args):
    path = local_path(args.arquivo)
    if path.stat().st_size > 131072:
        raise ValueError(tr("Registro grande demais para revisão rápida. Preserve o original e separe os detalhes.", "Log too big for a quick review. Keep the original and split out the details."))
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


# Ferramentas e conferências rodam em segundo plano, sem abrir janela (no Windows, um programa de console chamado
# por um processo sem console abriria uma janela preta que pisca). Só as equipes abrem janela, de propósito.
SEM_JANELA = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def _rodar(cmd, timeout):
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, errors="replace",
                           stdin=subprocess.DEVNULL, creationflags=SEM_JANELA)
        return p.returncode, (p.stdout or "") + (p.stderr or "")
    except (OSError, subprocess.TimeoutExpired) as exc:
        return None, str(exc)


# 20/12 (C2): o mesmo lugar de busca no conectar e na equipe (antes a equipe só procurava o .exe do Windows).
CODEX_LUGARES = [".vscode/extensions/openai.chatgpt-*/bin/windows-x86_64/codex.exe",
                 ".vscode/extensions/openai.chatgpt-*/bin/*/codex"]
AGY_LUGARES = [".gemini/bin/agy.exe", ".gemini/bin/agy"]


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


AGY_ANEXO = ".bspa-tarefa-agy.md"
AGY_MAX_TEXTO = 8000      # acima disso a tarefa vai num arquivo: o Windows aceita ~32 mil caracteres por comando


def _pedido_agy(pasta, tarefa):
    """20/12 (C3): o Antigravity só recebe a tarefa como texto do comando (-p). Tarefa normal vai igual a antes (o jeito
    testado com a IA real); tarefa grande vai em .bspa-tarefa-agy.md e o -p leva só a ordem de ler o arquivo."""
    if len(tarefa) <= AGY_MAX_TEXTO:
        return tarefa
    (Path(pasta) / AGY_ANEXO).write_text(tarefa, encoding="utf-8")
    return tr(f"Leia o arquivo {AGY_ANEXO} na pasta do projeto e siga exatamente as instruções dele (é a sua tarefa completa).",
              f"Read the file {AGY_ANEXO} in the project folder and follow its instructions exactly (it is your full task).")


def _abrir_terminal(cmd, pasta):
    """20/12 (C5): abre o comando numa janela de terminal nova. Windows: console novo (como antes). Mac: Terminal.
    Linux: o terminal que existir. Sem nenhum: mostra o comando para rodar à mão. -> True se abriu."""
    import shlex
    pasta = str(pasta)
    if os.name == "nt":
        subprocess.Popen(cmd, cwd=pasta, creationflags=getattr(subprocess, "CREATE_NEW_CONSOLE", 0))
        return True
    linha = "cd " + shlex.quote(pasta) + " && " + " ".join(shlex.quote(str(c)) for c in cmd)
    if sys.platform == "darwin" and shutil.which("osascript"):
        alvo = linha.replace("\\", "\\\\").replace('"', '\\"')
        subprocess.Popen(["osascript", "-e", f'tell application "Terminal" to do script "{alvo}"'])
        return True
    for term, args_t in (("x-terminal-emulator", ["-e"]), ("gnome-terminal", ["--"]), ("konsole", ["-e"]),
                         ("xfce4-terminal", ["-x"]), ("xterm", ["-e"])):
        if shutil.which(term):
            subprocess.Popen([term, *args_t, "sh", "-c", linha], cwd=pasta)
            return True
    print(tr("Não achei um terminal para abrir. Rode à mão: ", "No terminal found to open. Run it by hand: ") + linha)
    return False


def connect(args):
    """Confere Claude Code, Codex, Antigravity e OpenCode. Com --metodo, só as IAs daquela metodologia (07 a 12).
    Com --provar, manda uma tarefa curta (consome um pouco de cota). OpenCode responde com 'opencode run'.
    Codex responde pelo terminal ('codex exec'). O Antigravity IDE não devolve resposta no terminal: a tarefa é aberta
    com 'antigravity-ide chat -m agent' e a resposta volta por arquivo, que o Claude lê."""
    import os
    import time
    if args.barreira and not args.provar:
        raise ValueError(tr("--barreira faz parte da prova: use conectar --provar --barreira (gasta um pouco de cota).", "--barreira is part of the proof: use conectar --provar --barreira (spends a little quota)."))
    quer = set(MULTI[args.metodo][0]) if args.metodo else {"Claude", "Codex", "Antigravity", "OpenCode"}
    if args.simulador:
        # Só para o teste local (fontes/testar_sugestoes.py): a barreira roda com o simulador, sem IA real.
        return 0 if _provar_barreira(quer, args) else 1
    local = os.environ.get("LOCALAPPDATA", "")
    codex = achar(args.codex, CODEX_LUGARES)
    agy = achar(args.antigravity, AGY_LUGARES) or achar("antigravity-ide", [
        str(Path(local) / "Programs" / "Antigravity IDE" / "bin" / "antigravity-ide.cmd")] if local else [])
    claude = achar(args.claude, [])
    opencode = achar(args.opencode, [])
    ok_total = True
    linhas = []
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
    if args.barreira:
        achadas = {"Codex": codex, "OpenCode": opencode,
                   "Antigravity": agy if agy and Path(agy).name.lower().startswith("agy") else None}
        sem = [n for n, c in achadas.items() if n in quer and not c]
        if sem:
            ok_total = False
            print("Barreira sem: " + ", ".join(sem) + " (não encontrado; o Antigravity precisa do agy).")
        ok_total &= _provar_barreira({n for n in quer if achadas.get(n)}, args)
    if not args.provar:
        print(tr("Sem --provar: só conferi a instalação. A delegação real não foi testada.",
                 "Without --provar: I only checked the install. Real delegation was not tested."))
    resultado = tr("completa", "complete") if ok_total and args.provar else tr("parcial", "partial")
    alvo = args.metodo or tr("07 a 12", "07 to 12")
    print(tr(f"Para o CHECKPOINT: conexão {alvo} {resultado}. Declare a metodologia completa só com a prova de cada IA da equipe.",
             f"For the CHECKPOINT: connection {alvo} {resultado}. Declare the methodology complete only with proof from each AI of the team."))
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
        _abrir_terminal(cmd, pasta)          # 23/12 (A1): janela nova também no Mac/Linux (Windows igual)
        esperar[nome] = arq
    if esperar:
        print("Janelas abertas: " + ", ".join(esperar) + ". Esperando os ajudantes...", flush=True)
    if "Claude" in quer and claude:
        rc, saida = _rodar([claude, "-p", PROVA_SUB.format(ferr="Agent"), "--output-format", "stream-json", "--verbose"],
                           args.tempo)
        chamou = bool(re.search(r'"name":\s*"(Agent|Task)"', saida))
        ok = rc == 0 and chamou and "BSPA-SUB-OK" in saida
        ok_total &= ok
        print(tr("Claude Code: ajudante ", "Claude Code: helper ") + (tr("respondeu ✅", "answered ✅") if ok else
              tr("não foi chamado ❌", "was not called ❌") if not chamou else tr("chamado, mas sem resposta ❌", "called, but no answer ❌")),
              flush=True)
    fim = time.time() + args.tempo * 2
    while esperar and time.time() < fim:
        for nome, arq in list(esperar.items()):
            if arq.exists():
                r = json.loads(arq.read_text(encoding="utf-8"))
                ok = r["codigo"] == 0 and r["ajudantes"] >= 1 and "BSPA-SUB-OK" in r["fala"]
                ok_total &= ok
                motivo = tr("respondeu ✅", "answered ✅") if ok else tr("não foi chamado ❌", "was not called ❌") if not r["ajudantes"]                     else tr("chamado, mas sem resposta ❌", "called, but no answer ❌")
                print(f"{nome}: " + tr("ajudante ", "helper ") + motivo, flush=True)
                arq.unlink(missing_ok=True)
                del esperar[nome]
        time.sleep(2)
    for nome in esperar:
        ok_total = False
        print(tr(f"{nome}: sem resultado no tempo ❌ (confira a janela)", f"{nome}: no result in time ❌ (check the window)"))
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
    PULAR = {".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build", ".next", ".cache",
             # 5.8.0 (M3 da 9ª auditoria): cache/saída de ferramenta de teste e lint não é escrita de equipe
             ".pytest_cache", ".ruff_cache", ".mypy_cache", ".tox", ".nox", "coverage", ".nyc_output", "htmlcov",
             "test-results", "playwright-report", ".hypothesis", ".vitest", ".jest-cache", ".parcel-cache"}
    PULAR_ARQ = {".eslintcache", ".coverage", "junit.xml"}   # atalho; o resto vem da janela "kit rodando" (M4 da 10ª)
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
        caminhos = [c.get("path", "") for c in item.get("changes", []) if c.get("path")]
        return "✎", "Editou: " + ", ".join(Path(c).name for c in caminhos), "edit", caminhos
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
        arquivo = entrada.get("filePath") or entrada.get("path") or ""
        alvo = arquivo or entrada.get("command") or entrada.get("url") or entrada.get("pattern") or ""
        alvo = Path(alvo).name if arquivo else str(alvo)
        if nome.lower() in ("task", "subagent"):
            return "🤝", "Chamou ajudante: " + str(entrada.get("description") or entrada.get("prompt") or "")[:200], "subagent"
        classe = "edit" if re.search(r"write|edit|patch", nome, re.I) else                  "run" if re.search(r"bash|shell|command", nome, re.I) else                  "web" if re.search(r"web|fetch|search", nome, re.I) else                  "read" if re.search(r"read|list|glob|grep", nome, re.I) else "other"
        marca = {"edit": "✎", "run": "▶", "web": "⌕", "read": "◇"}.get(classe, "•")
        rotulo = {"edit": "Editando", "run": "Rodando", "web": "Pesquisando", "read": "Lendo"}.get(classe, nome)
        # O caminho completo vai junto nas edições: a trava de escrita confere a área da equipe.
        return marca, f"{rotulo}: {alvo}".strip(": "), classe, ([arquivo] if classe == "edit" and arquivo else [])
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
            arquivo = par.get("TargetFile") or par.get("AbsolutePath") or par.get("FilePath") or par.get("file_path") or                 par.get("Path") or par.get("path") or ""
            alvo = arquivo or par.get("CommandLine") or par.get("command") or par.get("Url") or par.get("query") or ""
            alvo = Path(alvo).name if arquivo else str(alvo)
            classe = "edit" if re.search(r"write|edit|replace|create", nome, re.I) else                 "run" if re.search(r"command|shell|run|exec", nome, re.I) else                 "web" if re.search(r"browser|web|url|search_web", nome, re.I) else                 "read" if re.search(r"read|view|list|find|grep|search", nome, re.I) else "other"
            marca = {"edit": "✎", "run": "▶", "web": "⌕", "read": "◇"}.get(classe, "•")
            rotulo = {"edit": "Editando", "run": "Rodando", "web": "Pesquisando", "read": "Lendo"}.get(classe, nome)
            return marca, f"{rotulo}: {alvo}".strip(": "), classe, ([arquivo] if classe == "edit" and arquivo else [])
        return None


def team_run(args):
    """Põe uma equipe (Codex, Antigravity ou OpenCode) para trabalhar numa janela própria, mostrando o andamento em texto claro
    e avisando o escritório. Consome cota da IA escolhida. Sem --aqui, abre uma janela nova e volta na hora.
    Com .bspa/contrato.json na pasta: trava de escrita fora da área. Sempre: registro, vigia de silêncio e teto."""
    pasta = Path(args.pasta).resolve()
    if not pasta.is_dir():
        raise ValueError(tr(f"pasta não encontrada: {pasta}", f"folder not found: {pasta}"))
    bloqueio = _fable_bloqueio(pasta, args)      # 23/12 (5.3.0): Fable coordenando ou orientação ainda não lida
    if bloqueio:
        print(bloqueio)
        return 1
    if not args.aqui:
        cmd = [sys.executable, str(Path(__file__).resolve()), "equipe", "--ia", args.ia, "--pasta", str(pasta),
               "--tarefa", args.tarefa, "--titulo", args.titulo or "", "--aqui"]
        for opcao, valor in (("--porta", args.porta), ("--modelo", args.modelo), ("--ajudantes", args.ajudantes),
                             ("--resultado", args.resultado), ("--tarefa-id", args.tarefa_id),
                             ("--silencio", args.silencio), ("--teto-min", args.teto_min), ("--teto-cota", getattr(args, "teto_cota", None)),
                             ("--simulador", args.simulador),
                             ("--foto-seg", getattr(args, "foto_seg", None)), ("--cota-seg", getattr(args, "cota_seg", None))):
            if valor is not None and valor != "":
                cmd += [opcao, str(valor)]
        for opcao, ligada in (("--fechar", args.fechar), ("--sem-codigo", args.sem_codigo), ("--avisar", args.avisar),
                              ("--sem-aviso-area", args.sem_aviso_area), ("--interino", getattr(args, "interino", False)),
                              ("--ignorar-cota", getattr(args, "ignorar_cota", False)),
                              ("--pelo-fable", getattr(args, "pelo_fable", False))):
            if ligada:
                cmd += [opcao]
        if not _abrir_terminal(cmd, pasta):  # 23/12 (A1): janela nova também no Mac/Linux (Windows igual)
            return 1
        print(tr(f"Equipe {args.ia} aberta numa janela nova, trabalhando em {pasta}.",
                 f"Team {args.ia} opened in a new window, working in {pasta}."))
        return 0
    criados = []      # 23/12 (A5): anexos temporários que esta rodada criou (o .bspa-tarefa-agy.md)
    try:
        return _equipe_aqui(args, pasta, criados)
    finally:
        for arq in criados:   # sai mesmo se der erro no meio: o anexo não sobra na pasta do projeto
            Path(arq).unlink(missing_ok=True)


def _equipe_aqui(args, pasta, criados):
    """O trabalho da equipe nesta janela (team_run com --aqui). 'criados' recebe os anexos temporários que o kit grava,
    para team_run apagar no fim mesmo se der erro no meio (23/12, A5)."""
    import hashlib
    import json
    import queue
    import threading
    import time
    os.system("")  # liga as cores no console do Windows
    equipe = IA_EQUIPE[args.ia]
    nome = {"codex": "Codex", "antigravity": "Antigravity", "opencode": "OpenCode"}[args.ia]
    titulo = args.titulo or f"Equipe {nome}"
    janela = f"BSPA - {titulo}"
    _titulo(janela)

    def esperar_enter(texto):
        if not args.fechar:
            input(texto)

    tarefa = _ler_tarefa(args.tarefa)
    tarefa_base = tarefa
    itens_base = _itens_da_tarefa(tarefa)
    tarefa_hash = hashlib.sha1(tarefa.encode("utf-8")).hexdigest()[:10]
    contrato = _ler_contrato(pasta)
    interino = bool(getattr(args, "interino", False))
    # 5.7.2 (N1): o interino roda como a mesma IA de uma equipe; os itens dele ficam em itens-interino.json (nunca
    # apaga os itens da equipe).
    chave_it = "interino" if interino else args.ia
    pausa = _ler_pausa(pasta)
    if pausa:
        # Pausa do líder (cota): nenhuma tarefa nova é lançada, nem a do interino.
        _linha("erro", "⏸", tr(f"Projeto pausado desde {_quando(pausa.get('desde'))} ({pausa.get('motivo', '')}): nenhuma "
                               f"tarefa nova. Veja: python bspa.py retomar --pasta .",
                               f"Project paused since {_quando(pausa.get('desde'))} ({pausa.get('motivo', '')}): no new "
                               f"task. See: python bspa.py retomar --pasta ."))
        esperar_enter("\nEnter para fechar.")
        return 1
    silencio_seg = 60 * float(args.silencio or (contrato or {}).get("silencio_min") or SILENCIO_PADRAO)
    teto_min = args.teto_min if args.teto_min is not None else ((contrato or {}).get("teto_min") or {}).get(args.ia) or 0
    teto_seg = 60 * float(teto_min) if teto_min else None
    # Teto de cota (19/12, sugestão do OBSIDIAN no dev.to): quantos pontos da cota (%) uma rodada desta equipe pode gastar.
    # 0 = sem teto. Só vale onde a IA informa a cota (Codex e Antigravity); o OpenCode grátis não informa.
    teto_cota = args.teto_cota if getattr(args, "teto_cota", None) is not None else         ((contrato or {}).get("teto_cota") or {}).get(args.ia) or 0
    teto_cota = float(teto_cota or 0)
    tid = str(args.tarefa_id) if args.tarefa_id not in (None, "") else None
    if tid:
        atual = _estado_tarefas(_ler_registro(pasta)).get(tid)
        if atual and atual["estado"] == "reservada":
            _linha("erro", "✖", f"Tarefa {tid} já está reservada por {atual['equipe']} (sinal há "
                                f"{(atual.get('parado_seg') or 0) / 60:.0f} min). Veja: python bspa.py tarefas --pasta .")
            esperar_enter("\nEnter para fechar.")
            return 1
    devolucao = _devolucao_pendente(pasta, tid)
    if devolucao:
        tarefa += "\n\n" + tr("ESTA TAREFA VOLTOU DA REVISÃO FINAL. Corrija só o que está abaixo (o mesmo texto está em "
                               f".bspa/devolucoes/{_nome_seguro(tid)}.md); não refaça o resto:",
                               "THIS TASK CAME BACK FROM THE FINAL REVIEW. Fix only what is below (the same text is in "
                               f".bspa/devolucoes/{_nome_seguro(tid)}.md); do not redo the rest:") + "\n" + devolucao + "\n"
    if args.ajudantes:
        tarefa += _pedido_ajudantes(args.ia, args.ajudantes)
    area = None
    if contrato is not None:
        area = contrato["areas"].get(args.ia)
        if interino:
            # O interino junta as partes: escreve na própria área e na do líder (a pasta de contratos continua barrada).
            area = list(area or []) + [a for a in (contrato["areas"].get("claude") or []) if a not in (area or [])]
        if area is not None and not args.sem_aviso_area:
            tarefa += _texto_area(area, contrato.get("contratos") or "contratos/", contrato.get("versao", 1))
    if not args.sem_aviso_area:
        tarefa += _texto_itens(chave_it)
    # 5.8.0: no começo da tarefa, o teste de pronto (se houver) e o trecho do índice da área (se o tipo ligou o rag).
    # Sem teste e sem rag, a tarefa fica igual à da 5.7.7.
    prefixo = _prefixo_tarefa_580(pasta, tid, area)
    if prefixo:
        tarefa = prefixo + "\n\n" + tarefa
    # Cota da IA antes de lançar (sem gastar cota): alerta em 80%; em 90% não lança sem o líder decidir.
    medida = _cota_de(args.ia, pasta, real=not args.simulador, porta=args.porta, contrato=contrato) \
        if args.ia != "opencode" else _cota_opencode(pasta)
    if (pasta / PASTA_BSPA).is_dir() or contrato is not None:
        _alertar(pasta, medida, contrato, args.porta, escritorio=not args.simulador)
    if medida.get("velha") and not args.simulador:
        _linha("cinza", "·", tr(f"Cota do {args.ia}: leitura velha ({_idade_txt(medida.get('idade_min'))}); trate com cautela.",
                                f"{args.ia} quota: old reading ({_idade_txt(medida.get('idade_min'))}); be careful."))
    if args.ia != "claude" and _nivel_alerta(_pct_alerta(medida), contrato) == "maximo" and not getattr(args, "ignorar_cota", False):
        # 5.7.3: IA zerada fica FORA da divisão (0% do trabalho); o que é dela vai para as outras.
        para = ",".join(_outras_equipes(contrato, args.ia)) or "claude"
        _linha("erro", "✖", tr(f"Cota do {args.ia} em {_pct_alerta(medida):g}%" + (" (estimado)" if medida.get("pct") is None else "")
                               + f": fica FORA da divisão (0% do trabalho), não lanço. O projeto segue com as outras; o que é "
                               f"dela vai para elas: python bspa.py dividir --pasta . --de {args.ia} --para {para} (ou --ignorar-cota).",
                               f"{args.ia} quota at {_pct_alerta(medida):g}%" + (" (estimated)" if medida.get("pct") is None else "")
                               + f": stays OUT of the split (0% of the work), not launching. The project goes on with the others; "
                               f"its work goes to them: python bspa.py dividir --pasta . --de {args.ia} --para {para} (or --ignorar-cota)."))
        esperar_enter("\nEnter para fechar.")
        return 1
    pct_inicio = medida.get("pct")
    # Cada janela (5h, semana) é comparada com ela mesma: a mais cheia pode trocar no meio da rodada.
    janelas_inicio = {j.get("janela"): j["pct"] for j in (medida.get("janelas") or []) if j.get("pct") is not None}
    if teto_cota and pct_inicio is None:
        _linha("cinza", "·", tr(f"Teto de cota de {teto_cota:g} pontos pedido, mas a cota do {args.ia} não é informada: vale só o teto de tempo.",
                                f"Quota cap of {teto_cota:g} points requested, but {args.ia} does not report its quota: only the time cap applies."))
    sessao = f"{args.ia}:{pasta.name}:{int(time.time())}"
    print(f"{COR[equipe]}━━━ BSPA · {titulo} ({nome}) ━━━{COR['fim']}")
    _linha("cinza", "📁", pasta)
    _linha("cinza", "📋", tarefa)
    if contrato is None:
        _linha("cinza", "🔓", "Sem .bspa/contrato.json: trava de escrita desligada (crie com: python bspa.py contrato criar).")
    elif area is None:
        _linha("erro", "🔓", f"O contrato não tem área para '{args.ia}': trava de escrita desligada para esta equipe.")
    else:
        _linha("cinza", "🔒", f"Área: {', '.join(area) or '(nenhuma)'} | contrato v{contrato.get('versao', 1)} | "
                             f"silêncio máx. {silencio_seg / 60:g} min" + (f" | teto {teto_seg / 60:g} min" if teto_seg else "") +
                             (f" | teto de cota {teto_cota:g} pontos (início {pct_inicio:g}%)" if teto_cota and pct_inicio is not None else ""))
    print()
    if args.simulador:
        # Teste local sem IA (não gasta cota): um script imita os eventos da IA escolhida.
        exe = sys.executable
        cmd = [exe, str(Path(args.simulador).resolve()), args.ia, "-"]
        versao_cmd = [exe, str(Path(args.simulador).resolve()), "--version"]
        traduzir = {"codex": _evento_codex, "opencode": _evento_opencode}.get(args.ia) or _LeitorAgy()
        modelo = "simulador"
    elif args.ia == "codex":
        exe = _exe_codex()
        # "-" = tarefa pela entrada padrão: o codex.cmd do Windows corta o texto na primeira quebra de linha.
        cmd = [exe, "exec", "--json", "--skip-git-repo-check", "--approve-for-me", "-C", str(pasta), "-"]
        if (contrato or {}).get("codex_rede", True):
            # 5.7.2 (#17): o sandbox workspace-write do Codex bloqueia a rede (provado com 'codex sandbox'); npm/pip
            # install e testes com rede precisam dela. "codex_rede": false no contrato desliga.
            cmd[2:2] = ["-c", "sandbox_workspace_write.network_access=true"]
        traduzir = _evento_codex
        modelo = args.modelo or "padrão do Codex"
    elif args.ia == "opencode":
        args.modelo = args.modelo or _modelo_ativo(contrato, "opencode")
        exe = achar("opencode", [])
        # A tarefa vai anexada num arquivo: o opencode.cmd do Windows corta o texto na primeira quebra de linha.
        anexo = pasta / ".bspa-tarefa-opencode.md"
        cmd = [exe, "run", "--format", "json", "--auto", "-m", modelo_opencode(args.modelo), "--title", titulo,
               "-f", str(anexo), "Siga exatamente as instruções do arquivo anexo .bspa-tarefa-opencode.md."]
        _linha("cinza", "🧠", "Modelo: " + modelo_opencode(args.modelo))
        traduzir = _evento_opencode
        modelo = modelo_opencode(args.modelo)
    else:
        exe = achar("agy", AGY_LUGARES)
        # 23/12 (A5): o pedido (que pode gravar .bspa-tarefa-agy.md) só é montado depois de conferir que o agy existe.
        cmd = [exe, "-p", None, "--output-format", "stream-json", "--mode", "accept-edits",
               "--dangerously-skip-permissions"]
        modelo_agy = args.modelo or _modelo_ativo(contrato, "antigravity")
        if modelo_agy:
            cmd += ["--model", modelo_agy]   # troca de grupo de cota (substituir, passo 1)
        traduzir = _LeitorAgy()
        modelo = modelo_agy or "padrão do Antigravity"
    if not exe:
        _linha("erro", "✖", f"{nome} não encontrado. Rode: python bspa.py conectar")
        esperar_enter("\nEnter para fechar.")
        return 1
    if args.ia == "antigravity" and not args.simulador:
        if len(tarefa) > AGY_MAX_TEXTO:
            criados.append(pasta / AGY_ANEXO)
        cmd[2] = _pedido_agy(pasta, tarefa)
    if not args.simulador:
        versao_cmd = [exe, "--version"]
    base = {"equipe": args.ia, "ia": nome, "modelo": modelo, "versao_ia": _versao_ia(versao_cmd),
            "tarefa_hash": tarefa_hash, "tarefa_id": tid,
            "contrato_versao": contrato.get("versao", 1) if contrato else None, "sessao": sessao}
    if interino:
        base["papel"] = "interino"

    def registrar(evento, detalhe="", codigo=None, **extra):
        _registrar(pasta, **base, evento=evento, detalhe=detalhe, codigo=codigo, **extra)

    # A cópia da trava é tirada AQUI, antes de a IA rodar (a do _VigiaCodigo muda durante o trabalho).
    extras = [f".bspa/itens-{chave_it}.json"] + ([".bspa/interino.md"] if interino else [])
    trava = _Trava(pasta, args.ia, contrato, area=area, extras=extras) if contrato is not None and area is not None else None
    if trava and trava.incompleta:
        _linha("erro", "!", "Pasta com arquivos demais: a trava guardou só os primeiros 20000.")
    if (pasta / PASTA_BSPA / "testes-pronto").is_dir() and not _equipes_rodando(pasta):
        # 5.8.0 (11ª auditoria): teste de pronto só muda com 'pronto atualizar'. Mexido entre rodadas (sem equipe
        # rodando): ninguém é acusado; a edição fica guardada ao lado e a original volta.
        _fora_do_registro_580(pasta)
    hora_inicio = _hora()
    # O prompt inteiro desta rodada (tarefa + área + avisos) fica guardado, junto com a IA, o modelo e a versão que já
    # vão no registro (19/12, sugestão do OBSIDIAN): quando algo quebra, dá para saber exatamente o que cada equipe recebeu.
    prompt_rel = None
    try:
        pasta_p = pasta / PASTA_BSPA / "prompts"
        pasta_p.mkdir(parents=True, exist_ok=True)
        arq_p = pasta_p / (_nome_seguro(f"{args.ia}-{tid or 'sem-id'}-{time.time_ns() // 1_000_000}") + ".md")
        arq_p.write_text(tarefa, encoding="utf-8")
        prompt_rel = arq_p.relative_to(pasta).as_posix()
    except OSError:
        pass
    registrar("reservou" if tid else "comecou", titulo, silencio_seg=silencio_seg,
              teto_seg=teto_seg, teto_cota=teto_cota or None, area=area, pid=os.getpid(), prompt=prompt_rel,
              prompt_hash=hashlib.sha1(tarefa.encode("utf-8")).hexdigest()[:10])
    # A tarefa fica guardada para relançar depois de uma queda; os itens numerados viram .bspa/itens-<equipe>.json.
    try:
        pasta_t = pasta / PASTA_BSPA / "tarefas"
        pasta_t.mkdir(parents=True, exist_ok=True)
        (pasta_t / f"{args.ia}-{_nome_seguro(tid or 'sem-id')}.md").write_text(tarefa_base, encoding="utf-8")
        if _preparar_itens(pasta, chave_it, tid, tarefa_hash, itens_base):
            _linha("cinza", "☐", tr(f"{len(itens_base)} itens numerados em .bspa/itens-{chave_it}.json",
                                    f"{len(itens_base)} numbered items in .bspa/itens-{chave_it}.json"))
    except OSError:
        pass
    foto_seg = getattr(args, "foto_seg", None) or 60 * float((contrato or {}).get("foto_min") or 2)
    fotos = _Fotos(pasta, args.ia, tid, sessao, area if trava else None, foto_seg)
    cota_seg = getattr(args, "cota_seg", None) or 60 * float((contrato or {}).get("cota_min") or 5)
    ultima_cota = time.time()
    aviso_parada = None       # ("cota" | "internet", volta, texto) visto nas linhas de erro da IA
    falhou_final = False
    pausa_vista = None        # (feitos na hora da pausa) quando .bspa/pausa.json aparece
    ultima_pausa_check = 0.0
    if args.ia == "opencode" and not args.simulador:
        (pasta / ".bspa-tarefa-opencode.md").write_text(tarefa, encoding="utf-8")
    # O Codex aparece sozinho no escritório (ele lê as sessões do Codex); Antigravity e OpenCode precisam dos avisos.
    usar_avisos = (args.ia in ("antigravity", "opencode") or args.avisar) and not args.simulador
    if usar_avisos:
        avisar("start", equipe, sessao, pasta, args.porta, title=titulo)
        avisar("prompt", equipe, sessao, pasta, args.porta, text=tarefa)
    vigia = None if args.sem_codigo else _VigiaCodigo(pasta)
    ajudantes = []
    ultima_fala = ""
    inicio = time.time()
    pela_entrada = cmd[-1] == "-"
    extra_popen = {} if os.name == "nt" else {"start_new_session": True}
    # 5.8.0: BSPA_EQUIPE diz ao kit que o comando veio de uma equipe (ela não cria nem muda teste de pronto).
    proc = subprocess.Popen(cmd, cwd=str(pasta), stdin=subprocess.PIPE if pela_entrada else subprocess.DEVNULL,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8",
                            errors="replace", env=dict(os.environ, BSPA_EQUIPE=args.ia), **extra_popen)
    if pela_entrada:
        try:
            proc.stdin.write(tarefa)
            proc.stdin.close()
        except OSError:
            pass
    # Uma thread lê a saída da IA; o laço espera com tempo limite para medir o silêncio e o teto.
    fila = queue.Queue()

    def ler_saida():
        for linha_ia in proc.stdout:
            fila.put(linha_ia)
        fila.put(None)
    threading.Thread(target=ler_saida, daemon=True).start()
    def passou_teto_cota(m):
        """A rodada já gastou mais pontos de cota que o teto da equipe? (só compara medidas com número)"""
        return bool(teto_cota) and gasto_cota(m) >= teto_cota

    def gasto_cota(m):
        """Maior subida de uma mesma janela desde o início da rodada (janela que reiniciou não conta)."""
        if not janelas_inicio:
            return 0.0
        subidas = [j["pct"] - janelas_inicio[j.get("janela")] for j in ((m or {}).get("janelas") or [])
                   if j.get("pct") is not None and j.get("janela") in janelas_inicio]
        return max([0.0] + subidas)

    ultimo_sinal = ultimo_vivo = inicio
    intervalo_vivo = min(60.0, silencio_seg / 3)
    motivo_fim = None
    barrados = 0
    while True:
        try:
            bruta = fila.get(timeout=0.5)
        except queue.Empty:
            bruta = ""
        if bruta is None:
            break
        agora = time.time()
        if trava:
            trava.reforcar()
        if bruta:
            ultimo_sinal = agora
            if agora - ultimo_vivo >= intervalo_vivo:
                registrar("vivo")
                ultimo_vivo = agora
        fotos.talvez()
        if agora - ultima_pausa_check >= 1.0:
            ultima_pausa_check = agora
            if _arquivo_pausa(pasta).exists():
                dados_it = _ler_itens(pasta, chave_it)
                feitos = len([i for i in (dados_it or {}).get("itens") or [] if i["estado"] == "feito"])
                metade = len([i for i in (dados_it or {}).get("itens") or [] if i["estado"] == "metade"])
                if pausa_vista is None:
                    pausa_vista = feitos
                    registrar("pausa_vista", tr("pausa do líder: termina o item atual e para", "leader pause: finish the current item and stop"))
                    _linha("erro", "⏸", tr("Pausa do líder: a equipe termina só o item atual e para." if dados_it else
                                           "Pausa do líder: sem itens marcados, a equipe termina a tarefa.",
                                           "Leader pause: the team finishes only the current item and stops." if dados_it else
                                           "Leader pause: no marked items, the team finishes the task."))
                if dados_it and dados_it.get("itens") and (metade == 0 or feitos > pausa_vista):
                    motivo_fim = "pausa"
                    _linha("erro", "⏸", tr("Item atual terminado: parando pela pausa do líder.", "Current item done: stopping for the leader pause."))
                    _encerrar(proc)
                    break
            else:
                pausa_vista = None
        if agora - ultima_cota >= cota_seg:
            ultima_cota = agora
            if args.ia == "antigravity" or (args.ia == "codex" and not args.simulador) or (teto_cota and args.simulador):
                m_agora = _cota_de(args.ia, pasta, real=not args.simulador, contrato=contrato)
                _alertar(pasta, m_agora, contrato, args.porta, escritorio=not args.simulador)
                if passou_teto_cota(m_agora):
                    motivo_fim = "teto de cota"
                    _linha("erro", "⏱", tr(f"{nome} gastou {gasto_cota(m_agora):g} pontos de cota (teto {teto_cota:g}): encerrando e liberando a tarefa.",
                                           f"{nome} spent {gasto_cota(m_agora):g} quota points (cap {teto_cota:g}): stopping and freeing the task."))
                    _encerrar(proc)
                    break
        if agora - ultimo_sinal > silencio_seg:
            motivo_fim = "sem sinal"
            _linha("erro", "⏱", tr(f"{nome} ficou {silencio_seg / 60:g} min sem sinal: encerrando e liberando a tarefa.",
                                   f"{nome} was {silencio_seg / 60:g} min with no signal: stopping and freeing the task."))
            _encerrar(proc)
            break
        if teto_seg and agora - inicio > teto_seg:
            motivo_fim = "teto de tempo"
            _linha("erro", "⏱", tr(f"{nome} passou do teto de {teto_seg / 60:g} min: encerrando e liberando a tarefa.",
                                   f"{nome} went past the {teto_seg / 60:g} min cap: stopping and freeing the task."))
            _encerrar(proc)
            break
        _titulo(janela)
        if vigia:
            vigia.mostrar()
        bruta = bruta.strip()
        if not bruta:
            continue
        try:
            obj = json.loads(bruta)
        except ValueError:
            obj = None
        texto_erro = _texto_de_erro(obj) if obj is not None else bruta
        if texto_erro:
            achou = _detectar_parada(args.ia, texto_erro)
            if achou and (aviso_parada is None or (achou[0] == "cota" and aviso_parada[0] != "cota") or
                          (achou[0] == aviso_parada[0] and achou[1] and not aviso_parada[1])):
                aviso_parada = (achou[0], achou[1], mascarar(texto_erro)[0][:300])
                registrar("aviso", aviso_parada[2], motivo=achou[0], volta=achou[1])
                _linha("erro", "!", tr(f"Aviso de {achou[0]} da IA" + (f" (volta {_quando(achou[1])})" if achou[1] else ""),
                                       f"{achou[0]} warning from the AI" + (f" (back {_quando(achou[1])})" if achou[1] else "")))
        if obj is None:
            if not bruta.startswith("Reading additional input"):
                _linha("cinza", "·", mascarar(bruta)[0])
            continue
        if args.ia == "codex":
            rl = _achar_rate_limits(obj)
            if rl:
                # rate_limits do Codex no próprio stream: guarda e confere o alerta (sem gastar cota).
                _gravar_cache_cotas(pasta, "codex", rate_limits=rl)
                m_agora = _medida("codex", _janelas_codex(rl), "stream do equipe", _hora())
                _alertar(pasta, m_agora, contrato, args.porta, escritorio=not args.simulador)
                if passou_teto_cota(m_agora):
                    motivo_fim = "teto de cota"
                    _linha("erro", "⏱", tr(f"{nome} gastou {gasto_cota(m_agora):g} pontos de cota (teto {teto_cota:g}): encerrando e liberando a tarefa.",
                                           f"{nome} spent {gasto_cota(m_agora):g} quota points (cap {teto_cota:g}): stopping and freeing the task."))
                    _encerrar(proc)
                    break
        achado = traduzir(obj)
        if not achado:
            continue
        marca, texto, tipo, *resto = achado
        if marca in ("✖", "✔"):
            falhou_final = marca == "✖"
        if marca == "💬":
            ultima_fala = texto
        cor = "erro" if marca == "✖" else "ok" if marca == "✔" else equipe if marca in ("✎", "▶") else "cinza"
        _linha(cor, marca, mascarar(texto)[0])
        for caminho in (resto[0] if resto else []):
            r = trava.barrar(caminho) if trava else None
            if r and len(r) > 3:
                _linha("cinza", "!", tr(f"escreveu fora do projeto (o kit não mexe lá): {r[0]}",
                                        f"wrote outside the project (the kit leaves it alone): {r[0]}"))
                registrar("fora_do_projeto", r[0])
            elif r:
                barrados += 1
                rel, motivo, feito = r
                _linha("erro", "✖", f"barrado: {rel} ({motivo}; {feito})")
                registrar("barrado", f"{rel} ({motivo}; {feito})")
        if tipo == "subagent":
            # Cada ajudante vira um robô cinza no escritório, na mesma sala da equipe.
            ajudantes.append(f"{sessao}:ajudante{len(ajudantes) + 1}")
            if not args.simulador:
                avisar("start", "aux", ajudantes[-1], pasta, args.porta, title=f"Ajudante {len(ajudantes)} ({nome})")
                avisar("prompt", "aux", ajudantes[-1], pasta, args.porta, text=texto[:200])
            continue
        if usar_avisos and tipo:
            avisar("activity", equipe, sessao, pasta, args.porta, text=texto[:200], kind=tipo)
    try:
        rc = proc.wait(timeout=30)
    except subprocess.TimeoutExpired:
        _encerrar(proc)
        rc = proc.wait()
    if vigia:
        vigia.mostrar(forcar=True)
    for aj in ajudantes:
        if not args.simulador:
            avisar("end", "aux", aj, pasta, args.porta)
    if usar_avisos:
        avisar("end", equipe, sessao, pasta, args.porta)
    if args.ia == "opencode":
        (pasta / ".bspa-tarefa-opencode.md").unlink(missing_ok=True)
    if args.ia == "antigravity":
        (pasta / AGY_ANEXO).unlink(missing_ok=True)
    todos_fora = []
    if trava:
        trava.reforcar()
        # Arquivos na área de outra equipe que rodou ao mesmo tempo podem ser dela: não entram na conta.
        outras = {l.get("equipe") for l in _ler_registro(pasta)
                  if l.get("sessao") != sessao and l.get("equipe") not in (None, "claude") and str(l.get("hora", "")) >= hora_inicio}
        ignorar = [contrato["areas"].get(eq) or [] for eq in outras]
        # 5.8.0 (11ª auditoria): o kit rodando teste/lint agora? Espera curta; depois a regra a/b/c/d da janela.
        abertas = _esperar_janelas_kit(pasta)
        arts, mudou_kit = _janelas_kit(pasta, hora_inicio)
        # O líder trabalha ao mesmo tempo na área dele (testes, contratos): mudança ali não é culpa da equipe.
        # Fica anotada à parte, sem acusar ninguém, para o líder conferir.
        # uma varredura só (12ª, desempenho): o que é da área do líder sai da mesma lista
        todos_fora = trava.mudados_fora(ignorar)
        area_lider = contrato["areas"].get("claude") or []
        fora_bruto = [f for f in todos_fora if not _na_area(_rel_item(f), area_lider)]
        do_lider = [f for f in todos_fora if f not in fora_bruto and _rel_norm(_rel_item(f)) not in arts]
        fora, duvida = [], []
        for item in fora_bruto:
            chave = _rel_norm(_rel_item(item))
            if chave in arts:
                continue                                   # (a) artefato do kit
            if not trava.em_contratos(_rel_item(item)) and (chave in mudou_kit or _depois_da_janela(pasta, item, abertas)):
                duvida.append(item)                        # (b) mudou durante a janela do kit: o líder confere
                continue
            fora.append(item)                              # (c)/(d) como sempre
        if duvida:
            janelas = sorted({mudou_kit.get(_rel_norm(_rel_item(f))) or "kit" for f in duvida} |
                             {str(dd.get("origem")) for _, dd in abertas})
            _linha("cinza", "!", tr(f"{len(duvida)} arquivo(s) mudaram fora da área enquanto o kit rodava ({', '.join(janelas)}): "
                                    f"nada desfeito e ninguém acusado; o líder confere: ",
                                    f"{len(duvida)} file(s) changed outside the area while the kit was running "
                                    f"({', '.join(janelas)}): nothing undone and no one blamed; the leader checks: ")
                   + ", ".join(duvida[:20]))
            registrar("fora_da_area_duvida", ", ".join(duvida[:50])[:300], arquivos=duvida[:200], kit=janelas)
        if do_lider:
            _linha("cinza", "·", tr("Mudou na área do líder durante a tarefa (o líder pode ter gravado): ",
                                    "Changed in the leader's area during the task (the leader may have written it): ") +
                   ", ".join(do_lider[:20]))
            registrar("area_do_lider", ", ".join(do_lider[:50]))
        if fora:
            _linha("erro", "!", "Mudou fora da área sem passar pela trava (comando de terminal?): " + ", ".join(fora[:20]))
            registrar("fora_da_area", ", ".join(fora[:50]))
            voltou = trava.restaurar_de_outras(fora)
            if voltou:
                _linha("erro", "!", tr("Desfeito (área de outra equipe): ", "Undone (another team's area): ")
                       + ", ".join(f"{a} ({o})" for a, o in voltou[:20]))
                registrar("desfeito_fora", ", ".join(f"{a} ({o})" for a, o in voltou[:50]))
    _integridade_580(pasta, registrar, trava)     # 5.8.0: teste de pronto mexido sem passar pela trava volta ao início
    with _JanelaKit(pasta, f"fixos-{args.ia}"):     # N1 (15ª): a volta é do kit; outra equipe não é acusada por ela
        _fixos_580(pasta, registrar, trava, [_rel_item(f) for f in todos_fora])   # 14ª: script/config do teste também
    fotos.gravar(final=True)
    minutos = (time.time() - inicio) / 60
    fim580 = {}
    if motivo_fim == "pausa":
        registrar("liberada", tr("liberada (pausa do líder)", "released (leader pause)"), rc, motivo="pausa")
    elif motivo_fim:
        mot = "teto" if motivo_fim in ("teto de tempo", "teto de cota") else (aviso_parada[0] if aviso_parada else "sem sinal")
        registrar("liberada", f"liberada ({motivo_fim})", rc, motivo=mot,
                  volta=aviso_parada[1] if aviso_parada and mot == aviso_parada[0] else None)
    elif aviso_parada and (rc != 0 or falhou_final):
        mot, volta = aviso_parada[0], aviso_parada[1]
        motivo_fim = mot
        registrar("liberada", f"liberada ({mot}" + (f", volta {_quando(volta)})" if volta else ")"), rc, motivo=mot, volta=volta)
    elif rc != 0:
        registrar("liberada", f"liberada (caiu, código {rc})", rc, motivo="caiu")
    else:
        # 5.7.1: saiu com código 0 mas deixou itens sem começar ou pela metade: NÃO é feita (fica incompleta).
        dados_it = _ler_itens(pasta, chave_it) or {}
        if tid and dados_it.get("tarefa_id") is not None and str(dados_it.get("tarefa_id")) != str(tid):
            dados_it = {}                # itens de outra tarefa: não valem para esta
        faltam = [it for it in (dados_it.get("itens") or []) if it["estado"] != "feito"]
        if faltam:
            nums = ", ".join(f"{it['n']} ({it['estado']})" for it in faltam[:20])
            _linha("erro", "!", tr(f"A equipe saiu sem terminar: itens {nums}. A tarefa fica INCOMPLETA (não entra como feita).",
                                   f"The team quit without finishing: items {nums}. The task stays INCOMPLETE (not done)."))
            registrar("liberada", tr(f"liberada (incompleta: itens {nums})", f"released (incomplete: items {nums})"), 0,
                      motivo="incompleta")
        else:
            # 5.8.0: a rodada terminou de verdade: format -> lint da área -> integridade -> teste de pronto.
            # Teste de pronto que falhou = a tarefa NÃO é entregue: volta para a própria equipe (o Opus decide relançar).
            with _JanelaKit(pasta, f"fim-{args.ia}"):
                fim580 = _fim_equipe_580(pasta, args.ia, tid, area, registrar, trava,
                                         mudados=[_rel_item(f) for f in todos_fora])
            if fim580.get("pronto") == "falhou":
                motivo_fim = tr("teste de pronto falhou", "done test failed")
                registrar("liberada", tr("liberada (teste de pronto falhou)", "released (done test failed)"), 0,
                          motivo="pronto_falhou")
                _devolver_kit(pasta, tid, args.ia, fim580.get("falhou") or tr("teste de pronto falhou", "done test failed"),
                              teste=fim580.get("teste"), motivo="pronto_falhou")
            elif fim580.get("pronto") == "erro":
                motivo_fim = tr("teste de pronto não rodou (erro do kit)", "done test did not run (kit error)")
                _linha("erro", "!", tr("O teste de pronto não rodou (erro do kit, veja .bspa/erros-580.log): a tarefa NÃO "
                                       "conta como feita; rode python bspa.py pronto rodar --pasta . --tarefa-id ",
                                       "The done test did not run (kit error, see .bspa/erros-580.log): the task does NOT "
                                       "count as done; run python bspa.py pronto rodar --pasta . --tarefa-id ") + str(tid))
                registrar("liberada", tr("liberada (teste de pronto não rodou)", "released (done test did not run)"), 0,
                          motivo="pronto_erro")
            elif fim580.get("pronto") == "com_lider":
                # A1 (13ª) e O1 (14ª): o teste não rodou e espera o líder (script/config mudado sem rodada no meio, ou
                # programa que não existe mais neste computador): não conta como feita, não volta para a equipe e não
                # chama o Fable.
                motivo_fim = tr("aguardando o líder", "waiting for the leader")
                registrar("liberada", tr("liberada (aguardando o líder: ", "released (waiting for the leader: ")
                          + str(fim580.get("lider") or "")[:240] + ")", 0, motivo="pronto_com_lider")
            else:
                registrar("feita", "feita", 0)
    # 5.4.0: parou por cota? O vigia de volta desta equipe liga sozinho (autônomo relança; guiado avisa).
    fim_ev = next((l for l in reversed(_ler_registro(pasta)) if l.get("sessao") == sessao and
                   l.get("evento") in ("liberada", "feita")), None)
    if fim_ev and fim_ev.get("evento") == "liberada" and fim_ev.get("motivo") == "cota" and not interino:
        pid = _lancar_vigia_volta(pasta, args.ia)
        volta_eq = fim_ev.get("volta")
        _aviso_cota(pasta, tr(f"EQUIPE {nome.upper()} PAUSADA: a cota do {nome} chegou ao limite. Progresso salvo. Volta sozinha "
                              + ("em " + _quando(volta_eq) + "." if volta_eq else f"quando a cota renovar (a IA não disse a hora; o kit confere a cada {INTERVALO_VOLTA} segundos).")
                              + (f" Vigia de volta: PID {pid}." if pid else ""),
                              f"TEAM {nome.upper()} PAUSED: {nome}'s quota reached its limit. Progress saved. Resumes by itself "
                              + ("at " + _quando(volta_eq) + "." if volta_eq else f"when the quota renews (the AI did not say the time; the kit checks every {INTERVALO_VOLTA} seconds).")
                              + (f" Return watcher: PID {pid}." if pid else "")), args.porta)
    print()
    _linha("ok" if rc == 0 and not motivo_fim else "erro", "■", f"{nome} encerrou com código {rc} em {minutos:.1f} min." +
           (f" Tarefa liberada ({motivo_fim})." if motivo_fim else "") +
           (f" Escritas barradas: {barrados}." if barrados else "") +
           (f" Ajudantes chamados: {len(ajudantes)}." if args.ajudantes else ""))
    if args.ajudantes and not ajudantes:
        _linha("erro", "!", f"Pedi {args.ajudantes} ajudante(s) e o {nome} não chamou nenhum.")
    if args.resultado:
        Path(args.resultado).write_text(json.dumps({"ia": args.ia, "codigo": rc, "ajudantes": len(ajudantes),
                                                    "barrados": barrados, "motivo": motivo_fim or "", "pronto": fim580.get("pronto") or "",
                                                    "fala": ultima_fala[-500:]}, ensure_ascii=False), encoding="utf-8")
    _fable_auto(pasta)        # 5.7.7 (S1): erro grave no registro? o Fable entra na hora, sem passar pelo Opus
    esperar_enter("\nEnter para fechar esta janela.")
    return 0 if rc == 0 and not motivo_fim else 1


# ---------------------------------------------------------------------------------------------------------------
# Contrato das equipes, trava de escrita, vigia (sinal de vida), teto de tempo e registro. Tudo roda no computador,
# sem gastar cota de IA. Arquivos na pasta do projeto: .bspa/contrato.json e .bspa/registro.jsonl (só acrescenta).
PASTA_BSPA = ".bspa"
SILENCIO_PADRAO = 15.0
EQUIPES_CONTRATO = ("claude", "codex", "antigravity", "opencode")
SEM_AFETADAS = {"nenhuma", "nenhum", "none"}   # contrato mudar --afeta nenhuma: mudança que não atinge equipe nenhuma
INTERNOS = (".bspa/registro.jsonl", ".bspa-tarefa-opencode.md", ".bspa-tarefa-agy.md")   # o próprio kit escreve; a trava não restaura


def _rel_norm(rel):
    rel = str(rel).replace("\\", "/").strip()
    while rel.startswith("./"):
        rel = rel[2:]
    return rel.lower() if os.name == "nt" else rel


def _casa(rel, item):
    """O caminho relativo 'rel' está dentro do item da área (pasta/, arquivo ou curinga *)?"""
    import fnmatch
    rel, item = _rel_norm(rel), _rel_norm(item).rstrip("/")
    if item in ("", "."):
        return True
    if any(c in item for c in "*?["):
        return fnmatch.fnmatch(rel, item) or fnmatch.fnmatch(rel, item + "/*")
    return rel == item or rel.startswith(item + "/")


def _na_area(rel, lista):
    """5.7.1: item com '!' na frente é exclusão ('backend/' + '!backend/c.py' = a pasta menos esse arquivo)."""
    lista = list(lista or [])
    pos = [i for i in lista if not str(i).startswith("!")]
    neg = [str(i)[1:] for i in lista if str(i).startswith("!")]
    return any(_casa(rel, item) for item in pos) and not any(_casa(rel, n) for n in neg)


def _excluido(item, lista):
    """O item (pasta/arquivo) está tirado da área por uma exclusão '!'?"""
    return any(_casa(str(item).rstrip("/"), str(n)[1:]) for n in (lista or []) if str(n).startswith("!"))


def _arquivo_contrato(pasta):
    return Path(pasta) / PASTA_BSPA / "contrato.json"


def _ler_contrato(pasta):
    """Contrato da pasta, ou None se não existe. Erro claro se o JSON estiver quebrado."""
    import json
    arq = _arquivo_contrato(pasta)
    if not arq.exists():
        return None
    try:
        dados = json.loads(arq.read_text(encoding="utf-8-sig"))
    except ValueError as exc:
        raise ValueError(tr(f"{arq}: JSON inválido ({exc}).", f"{arq}: invalid JSON ({exc}).")) from exc
    areas = dados.get("areas")
    if not isinstance(areas, dict) or not all(isinstance(v, list) for v in areas.values()):
        raise ValueError(tr(f"{arq}: 'areas' precisa ser {{\"equipe\": [\"pasta/\", ...]}}.", f"{arq}: 'areas' must be {{\"team\": [\"folder/\", ...]}}."))
    dados.setdefault("contratos", "contratos/")
    dados.setdefault("teto_min", {})
    dados.setdefault("teto_cota", {})
    dados.setdefault("silencio_min", SILENCIO_PADRAO)
    dados.setdefault("versao", 1)
    dados.setdefault("historico", [])
    dados.setdefault("lider_interino", _interino_padrao(dados.get("metodo")))
    dados.setdefault("lider_cota", dict(COTA_LIDER))
    dados.setdefault("alerta_cota", dict(ALERTA_COTA))
    dados.setdefault("foto_min", 2)
    dados.setdefault("cota_min", 5)
    dados.setdefault("modelos_permitidos", {})
    dados.setdefault("modelo_ativo", {})
    dados.setdefault("orcamento_api", 0)
    dados.setdefault("fable", dict(FABLE_PADRAO))
    dados.setdefault("volta_automatica", True)
    return dados


def _hoje():
    import datetime
    return datetime.date.today().isoformat()


def _modelo_contrato():
    return {
        "_como_usar": [tr(
            "areas: onde cada equipe pode escrever. Pastas terminam em / ; arquivos com o caminho; aceita *. Tudo relativo à pasta do projeto.",
            "areas: where each team may write. Folders end in / ; files by path; * allowed. All relative to the project folder."),
            tr("contratos: pasta com tipos, rotas e esquemas usados por mais de uma equipe. Só o líder (claude) muda; para as outras é só leitura.",
               "contratos: folder with types, routes and schemas used by more than one team. Only the leader (claude) changes it; read-only for the others."),
            tr("teto_min: minutos máximos de cada equipe (0 = sem teto). silencio_min: minutos sem sinal até o kit encerrar e liberar a tarefa.",
               "teto_min: max minutes per team (0 = no cap). silencio_min: minutes without a sign of life before the kit stops the team and frees the task."),
            tr("teto_cota: pontos da cota (%) que uma rodada de cada equipe pode gastar (0 = sem teto). Vale para Codex e "
               "Antigravity, que informam a cota; passou, o kit encerra a equipe e libera a tarefa.",
               "teto_cota: quota points (%) one run of each team may spend (0 = no cap). Works for Codex and Antigravity, "
               "which report their quota; past it, the kit stops the team and frees the task."),
            tr("Arquivos gerais que todas as equipes usam (package.json e outras listas de pacotes, CSS global, configuração, "
               "rotas principais) ficam na área do líder (claude); a equipe que precisar mudar um deles pede ao líder.",
               "General files every team uses (package.json and other package lists, global CSS, config, main routes) go in "
               "the leader's (claude) area; a team that needs one changed asks the leader."),
            tr("Mudou o contrato? python bspa.py contrato mudar --pasta . --nota \"o que mudou\" --afeta codex (obrigatório; "
               "use --afeta nenhuma se não atinge ninguém). Sobe a versão e grava o histórico.",
               "Changed the contract? python bspa.py contrato mudar --pasta . --nota \"what changed\" --afeta codex (required; "
               "use --afeta nenhuma if no team is affected). Bumps the version, writes the history."),
            tr("Confira: python bspa.py contrato conferir --pasta .", "Check: python bspa.py contrato conferir --pasta ."),
            tr("categoria: G/GE = guiado (dividir e substituir só propõem); A/AE = autônomo (aplicam em silêncio, só no registro).",
               "categoria: G/GE = guided (split and replace only propose); A/AE = autonomous (they apply silently, only in the log)."),
            tr("lider_interino: uma IA da metodologia (padrão: Codex na 07/08, Antigravity da 09 à 12), opencode ou nenhum. "
               "lider_cota: aviso ao programador e pausa do projeto (%).",
               "lider_interino: an AI of the methodology (default: Codex in 07/08, Antigravity from 09 to 12), opencode or "
               "nenhum. lider_cota: warning to the programmer and project pause (%)."),
            tr("alerta_cota: atenção e quase no máximo (%) de cada IA. foto_min: minutos entre fotos. cota_min: minutos entre leituras de cota.",
               "alerta_cota: heads-up and almost-max (%) for each AI. foto_min: minutes between snapshots. cota_min: minutes between quota readings."),
            tr("modelos_permitidos: modelos do nível do projeto para trocar quando a cota acaba (só OpenCode, por modelo, e "
               "Antigravity, por grupo). orcamento_api: 0 = desligado (chave paga não entra no fluxo normal).",
               "modelos_permitidos: project-level models to switch to when a quota runs out (only OpenCode, per model, and "
               "Antigravity, per group). orcamento_api: 0 = off (paid keys are not part of the normal flow)."),
            tr("permissoes_retomada: false (padrão, desligado). true = no modo autônomo, o Claude reaberto pelo aguardar-cota "
               "aceita edições de arquivo sem clique (só --permission-mode acceptEdits; nunca pula todas as permissões).",
               "permissoes_retomada: false (default, off). true = in autonomous mode, the Claude reopened by aguardar-cota "
               "accepts file edits without a click (only --permission-mode acceptEdits; it never skips every permission)."),
            tr("fable: reserva do Opus, com autonomia total (sem limite de entradas e sem pedir permissão). Erro grave: "
               "o Fable entra na hora; erro comum: fica em alerta e entra se afetar o projeto ou se repetir (python bspa.py "
               "fable alertar --pasta . --erro CÓDIGO --motivo \"...\"). modelo: o que vai no --model do Claude Code "
               "(padrão fable).",
               "fable: Opus's reserve, with full autonomy (no entry limit and no permission asked). Serious error: Fable "
               "comes in at once; common error: it stays on alert and comes in if it affects the project or repeats "
               "(python bspa.py fable alertar --pasta . --erro CODE --motivo \"...\"). modelo: what goes in Claude "
               "Code's --model (default fable)."),
            tr("volta_automatica: true (padrão). Quando o líder pausa ou uma equipe para por cota, o kit liga sozinho o "
               "aguardar-cota em segundo plano (autônomo volta sozinho; guiado avisa). false = só manual.",
               "volta_automatica: true (default). When the leader pauses or a team stops on quota, the kit starts "
               "aguardar-cota in the background by itself (autonomous resumes by itself; guided notifies). false = manual only."),
            tr("codex_rede: true (padrão). A equipe Codex roda com rede liberada dentro da área (install e testes que baixam "
               "pacotes). false = Codex sem rede.",
               "codex_rede: true (default). The Codex team runs with network allowed inside its area (installs and tests that "
               "download packages). false = Codex without network."),
            tr("5.8.0 (opcionais; vazio = automático): tipo.forcar liga/desliga um passo por tipo (ex.: {\"seguranca\": true}) "
               "e tipo.limites troca os limites da detecção; carga.url/carga.comando dizem como subir o app para o teste de "
               "carga; operar.logs (lista de arquivos) e operar.github (true abre issue no GitHub com o gh); "
               "garantir.complexidade/complexidade_falha são os limites de complexidade por função (aviso/falhou).",
               "5.8.0 (optional; empty = automatic): tipo.forcar turns a per-type step on/off (e.g. {\"seguranca\": true}) "
               "and tipo.limites changes the detection limits; carga.url/carga.comando say how to start the app for the load "
               "test; operar.logs (list of files) and operar.github (true opens a GitHub issue with gh); "
               "garantir.complexidade/complexidade_falha are the per-function complexity limits (warning/failed).")],
        "versao": 1,
        "historico": [{"versao": 1, "data": _hoje(), "mudou": tr("contrato criado", "contract created"), "afeta": []}],
        "areas": {"claude": ["contratos/", "README.md"], "codex": ["backend/"], "antigravity": ["frontend/"],
                  "opencode": ["testes/"]},
        "contratos": "contratos/",
        "teto_min": {"codex": 0, "antigravity": 0, "opencode": 0},
        "teto_cota": {"codex": 0, "antigravity": 0, "opencode": 0},
        "silencio_min": SILENCIO_PADRAO,
        "categoria": "G",
        "lider_interino": "codex",
        "lider_cota": dict(COTA_LIDER),
        "alerta_cota": dict(ALERTA_COTA),
        "foto_min": 2,
        "cota_min": 5,
        "modelos_permitidos": {"opencode": [OPENCODE_MODELO], "antigravity": [], "codex": [], "claude": []},
        "modelo_ativo": {},
        "orcamento_api": 0,
        "permissoes_retomada": False,
        "fable": dict(FABLE_PADRAO),
        "volta_automatica": True,
        "codex_rede": True,
        # 5.8.0: campos opcionais; o padrão não muda nada (contrato antigo sem eles continua valendo)
        "tipo": {"forcar": {}, "limites": {}},
        "carga": {"url": "", "comando": ""},
        "operar": {"logs": [], "github": False},
        "garantir": {"complexidade": 15, "complexidade_falha": 30},
    }


def _gravar_atomico(arq, texto):
    """20/12 (C4): grava numa cópia e troca no fim: se o computador cair no meio, o arquivo antigo continua inteiro.
    23/12 (A4): a cópia tem o PID no nome (dois processos não usam a mesma) e vai ao disco (flush + fsync) antes da troca."""
    arq = Path(arq)
    tmp = arq.with_name(f"{arq.name}.{os.getpid()}.tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(texto)
        f.flush()
        os.fsync(f.fileno())
    for n in range(20):
        try:
            os.replace(tmp, arq)
            return
        except PermissionError:      # Windows: outro processo lendo o arquivo neste instante
            time.sleep(0.05 * (n + 1))
    try:
        os.replace(tmp, arq)
    except OSError:
        tmp.unlink(missing_ok=True)  # não deixa a cópia para trás
        raise


class _TravaArquivo:
    """20/12 (C4): trava entre processos (líder e equipes ao mesmo tempo) com a biblioteca padrão: msvcrt no Windows,
    fcntl no Mac/Linux. Espera até ~10 s; se não conseguir, segue sem trava (nunca deixa o kit parado)."""

    def __init__(self, arq):
        self.arq = Path(arq)
        self.f = None
        self.travado = False         # 23/12 (A4): True só se a trava foi conseguida; só destrava nesse caso

    def __enter__(self):
        self.arq.parent.mkdir(parents=True, exist_ok=True)
        for _ in range(200):         # ~10 s no total, contando abrir o arquivo e travar
            try:
                if self.f is None:
                    self.f = open(self.arq, "a+b")   # 23/12 (A4): no Windows o open pode dar PermissionError
                if os.name == "nt":
                    import msvcrt
                    self.f.seek(0)
                    msvcrt.locking(self.f.fileno(), msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(self.f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                self.travado = True
                return self
            except OSError:          # PermissionError é OSError: tenta de novo
                time.sleep(0.05)
        return self                  # sem trava: segue assim mesmo (nunca deixa o kit parado)

    def __exit__(self, *exc):
        if self.f is None:
            return False
        if self.travado:
            try:
                if os.name == "nt":
                    import msvcrt
                    self.f.seek(0)
                    msvcrt.locking(self.f.fileno(), msvcrt.LK_UNLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(self.f.fileno(), fcntl.LOCK_UN)
            except OSError:
                pass
            self.travado = False
        self.f.close()
        self.f = None
        return False


def _gravar_contrato(pasta, dados):
    import json
    arq = _arquivo_contrato(pasta)
    arq.parent.mkdir(parents=True, exist_ok=True)
    with _TravaArquivo(arq.with_name("contrato.lock")):
        _gravar_atomico(arq, json.dumps(dados, ensure_ascii=False, indent=2) + "\n")
    return arq


def _hora():
    import datetime
    return datetime.datetime.now().astimezone().isoformat(timespec="seconds")


def _registrar(pasta, **campos):
    """Acrescenta UMA linha ao registro. Nunca reescreve nem apaga linhas antigas."""
    import json
    arq = Path(pasta) / PASTA_BSPA / "registro.jsonl"
    arq.parent.mkdir(parents=True, exist_ok=True)
    linha = {"hora": _hora()}
    linha.update(campos)
    texto = json.dumps(linha, ensure_ascii=False) + "\n"
    with _TravaArquivo(arq.with_name("registro.lock")):      # 20/12 (C4): uma linha inteira por vez, sem misturar
        for n in range(20):
            try:
                with open(arq, "a", encoding="utf-8") as f:
                    f.write(texto)
                return
            except PermissionError:      # Windows: antivírus ou outro processo segurando o arquivo
                time.sleep(0.05 * (n + 1))
        with open(arq, "a", encoding="utf-8") as f:
            f.write(texto)


def _ler_registro(pasta):
    import json
    arq = Path(pasta) / PASTA_BSPA / "registro.jsonl"
    if not arq.exists():
        return []
    linhas = []
    for bruta in arq.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            linhas.append(json.loads(bruta))
        except ValueError:
            continue
    return linhas


def _segundos_desde(hora, agora=None):
    import datetime
    try:
        quando = datetime.datetime.fromisoformat(hora)
    except (TypeError, ValueError):
        return None
    if quando.tzinfo is None:
        quando = quando.astimezone()          # hora sem fuso = hora local
    agora = agora or datetime.datetime.now().astimezone()
    return (agora - quando).total_seconds()


def _estado_tarefas(linhas, silencio_seg=None):
    """Estado atual de cada tarefa com id: reservada, feita ou livre (com o motivo). Reserva sem sinal há mais que o
    limite conta como livre (a equipe caiu, travou ou o computador desligou)."""
    tarefas = {}
    for l in linhas:
        tid = l.get("tarefa_id")
        if l.get("evento") == "garantir" and isinstance(l.get("pronto_tarefas"), dict):
            for t_id, st in l["pronto_tarefas"].items():      # B3 (11ª): o garantir também roda o teste de pronto
                for chave in (str(t_id),) + tuple(k for k in tarefas if _nome_seguro(k) == str(t_id)):
                    if chave in tarefas:
                        tarefas[chave]["pronto"] = f"{st}_garantir"
            continue
        if tid in (None, ""):
            continue
        t = tarefas.setdefault(str(tid), {"estado": "", "equipe": "", "sinal": None, "limite": None, "detalhe": "",
                                          "barrados": 0, "hora": ""})
        ev = l.get("evento")
        if ev in ("reservou", "vivo", "barrado", "fora_da_area"):
            t["sinal"] = l.get("hora")
        if ev == "barrado":
            t["barrados"] += 1
        if ev == "reservou":
            t.update(estado="reservada", equipe=l.get("equipe", ""), limite=l.get("silencio_seg"), detalhe="",
                     barrados=0, pid=l.get("pid"))
        elif ev == "feita":
            t.update(estado="feita", equipe=l.get("equipe", ""), detalhe="", hora=l.get("hora", ""))
        elif ev == "liberada":
            t.update(estado="livre", detalhe=l.get("detalhe", "liberada"), hora=l.get("hora", ""))
        elif ev == "devolvida":
            prefixo = tr("teste de pronto falhou: ", "done test failed: ") if l.get("motivo") == "pronto_falhou" else \
                tr("devolvida pelo garantir: ", "returned by the gate: ") if str(l.get("motivo") or "").startswith("garantir") else \
                tr("devolvida na revisão: ", "returned in review: ")
            det = str(l.get("detalhe", ""))
            t.update(estado="livre", equipe=l.get("equipe", t["equipe"]), hora=l.get("hora", ""),
                     detalhe=det if det.startswith(prefixo) else prefixo + det)
        elif ev in ("pronto_passou", "pronto_falhou", "pronto_sem_teste", "pronto_sem_ferramenta", "pronto_erro",
                    "pronto_com_lider"):
            t["pronto"] = ev[len("pronto_"):]       # 5.8.0: último resultado do teste de pronto desta tarefa
    boot = _hora_boot()
    for t in tarefas.values():
        if t["estado"] == "reservada":
            limite = silencio_seg or t["limite"] or SILENCIO_PADRAO * 60
            passou = _segundos_desde(t["sinal"])
            t["parado_seg"] = passou
            sinal = _data(t["sinal"])
            if passou is None or passou > limite:
                t.update(estado="livre", detalhe=tr("reserva sem sinal há %.0f min (vencida)", "reservation without a sign for %.0f min (expired)")
                         % ((passou or 0) / 60))
            elif boot and sinal and boot > sinal:
                t.update(estado="livre", detalhe=tr("computador reiniciou depois do último sinal", "computer restarted after the last sign"))
            elif t.get("pid") and _pid_vivo(t["pid"]) is False:
                t.update(estado="livre", detalhe=tr("processo do kit morreu sem fechar a tarefa", "kit process died without closing the task"))
    return tarefas


def tasks_run(args):
    pasta = Path(args.pasta).resolve()
    tarefas = _estado_tarefas(_ler_registro(pasta), args.silencio * 60 if args.silencio else None)
    if not tarefas:
        print(tr("Nenhuma tarefa com id no registro (.bspa/registro.jsonl). Use equipe --tarefa-id N.",
                 "No task with an id in the log (.bspa/registro.jsonl). Use equipe --tarefa-id N."))
        _linhas_lider_tarefas(pasta)                 # B4 (12ª): as linhas para o líder saem mesmo sem tarefa com id
        return 0
    prontos = _prontos_registrados(pasta)
    for tid in tarefas:   # na ordem em que apareceram no registro
        t = tarefas[tid]
        extra = tr(f" | barrados: {t['barrados']}", f" | blocked: {t['barrados']}") if t["barrados"] else ""
        extra += _pronto_txt(t.get("pronto"), tid in prontos)
        if t["estado"] == "reservada":
            print(tr(f"Tarefa {tid}: reservada por {t['equipe']} (último sinal há {t['parado_seg'] / 60:.0f} min){extra}",
                     f"Task {tid}: reserved by {t['equipe']} (last sign {t['parado_seg'] / 60:.0f} min ago){extra}"))
        elif t["estado"] == "feita":
            print(tr(f"Tarefa {tid}: feita por {t['equipe']} ({t['hora']}){extra}", f"Task {tid}: done by {t['equipe']} ({t['hora']}){extra}"))
        else:
            print(tr(f"Tarefa {tid}: livre ({t['detalhe']}; última equipe: {t['equipe']}){extra}",
                     f"Task {tid}: free ({t['detalhe']}; last team: {t['equipe']}){extra}"))
    _linhas_lider_tarefas(pasta)
    return 0


def _linhas_lider_tarefas(pasta):
    """11ª auditoria: o que o líder confere, desde o último garantir (dúvidas da janela do kit e testes de pronto
    editados fora do 'pronto atualizar')."""
    linhas = _ler_registro(pasta)
    ult_g = max((i for i, l in enumerate(linhas) if l.get("evento") == "garantir"), default=-1)
    duvidas, fora_reg, fixos_volta = [], [], []
    for l in linhas[ult_g + 1:]:
        if l.get("evento") == "fora_da_area_duvida":
            duvidas += [str(x) for x in l.get("arquivos") or [] if str(x) not in duvidas]
        elif l.get("evento") == "pronto_fora_do_registro":
            fora_reg.append(str(l.get("detalhe") or "") + (tr(f" (edição guardada em {l['guardado']})",
                                                              f" (edit kept in {l['guardado']})") if l.get("guardado") else ""))
        elif l.get("evento") == "pronto_fixo_voltou":
            fixos_volta.append(str(l.get("detalhe") or ""))
    if duvidas:
        print(tr(f"Para o líder: {len(duvidas)} arquivo(s) mudaram fora das áreas enquanto o kit rodava testes: confira ",
                 f"For the leader: {len(duvidas)} file(s) changed outside the areas while the kit was running tests: check ")
              + ", ".join(duvidas[:20]))
    for f in fora_reg[-5:]:
        print(tr("Para o líder: teste de pronto editado sem `pronto atualizar` (voltou o original): ",
                 "For the leader: done test edited without `pronto atualizar` (original back): ") + f)
    for f in fixos_volta[-5:]:
        print(tr("Para o líder: o script/configuração do teste mudou durante uma rodada e o kit voltou o original (se a "
                 "mudança era sua, refaça fora das rodadas e atualize o teste): ", "For the leader: the test "
                 "script/config changed during a round and the kit put the original back (if the change was yours, redo "
                 "it outside the rounds and update the test): ") + f)
    if (Path(pasta) / PASTA_BSPA / "testes-pronto").is_dir():
        try:
            for f in _mod580("bspa_pronto").fixos_fora(pasta, en=EN):
                print(tr("Para o líder: ", "For the leader: ") + f)
        except Exception as exc:
            _erro580(pasta, "tarefas_fixos", exc)


# ---- devolver: o motivo da reprovação fica gravado no projeto (19/12, sugestão do XY Inflection no dev.to) ---------
def _arquivo_devolucao(pasta, tid):
    return Path(pasta) / PASTA_BSPA / "devolucoes" / (_nome_seguro(tid) + ".md")


def _devolucao_pendente(pasta, tid, linhas=None):
    """Texto da última devolução da tarefa, se ela ainda não foi refeita (devolvida depois da última vez 'feita')."""
    if not tid:
        return ""
    pendente = False      # pela ordem do registro (a hora tem só segundos): devolvida liga, feita desliga
    for l in linhas if linhas is not None else _ler_registro(pasta):
        if str(l.get("tarefa_id") or "") != str(tid):
            continue
        if l.get("evento") == "devolvida":
            pendente = True
        elif l.get("evento") == "feita":
            pendente = False
    arq = _arquivo_devolucao(pasta, tid)
    if not pendente or not arq.exists():
        return ""
    texto = arq.read_text(encoding="utf-8", errors="replace")
    partes = texto.split("\n## ")
    return ("## " + partes[-1]).strip() if len(partes) > 1 else texto.strip()


def _gravar_devolucao(pasta, tid, equipe, falhou, teste=None, arquivos=None, reproduzir=None, origem="lider",
                      triagem=None, **extra):
    """Grava a devolução em .bspa/devolucoes/<tarefa>.md e o evento 'devolvida' no registro (5.8.0: também usada pelo
    kit, com origem "kit", quando o teste de pronto ou o garantir reprovam). Devolve (arquivo, rodada)."""
    tid = str(tid)
    arq = _arquivo_devolucao(pasta, tid)
    arq.parent.mkdir(parents=True, exist_ok=True)
    rodada = 1 + sum(1 for l in _ler_registro(pasta)
                     if l.get("evento") == "devolvida" and str(l.get("tarefa_id") or "") == tid)
    c = _contrato_ou_none(pasta)
    falhou = " ".join(str(falhou).split())
    linhas = [f"## {tr('Devolução', 'Return')} {rodada} · {_hora()} · {tr('equipe', 'team')} {equipe}"
              + (f" · {tr('contrato', 'contract')} v{c.get('versao', 1)}" if c else "")
              + (f" · {tr('pelo kit', 'by the kit')}" if origem == "kit" else ""), "",
              f"- **{tr('O que falhou', 'What failed')}:** {falhou}"]
    if teste:
        linhas.append(f"- **{tr('Teste', 'Test')}:** {' '.join(str(teste).split())}")
    if arquivos:
        linhas.append(f"- **{tr('Arquivos', 'Files')}:** " + ", ".join(f"`{a}`" for a in arquivos))
    if reproduzir:
        linhas.append(f"- **{tr('Como reproduzir', 'How to reproduce')}:** {' '.join(str(reproduzir).split())}")
    if triagem and triagem.get("tipo"):
        linhas.append(f"- **{tr('Triagem', 'Triage')}:** " + _triagem_txt(triagem))
    linhas.append(f"- **{tr('O que fazer', 'What to do')}:** " + tr(
        "corrija na sua área e rode o teste acima; não precisa reler a revisão inteira.",
        "fix it in your own area and run the test above; no need to reread the whole review."))
    novo = not arq.exists()
    with open(arq, "a", encoding="utf-8") as f:
        if novo:
            f.write(f"# {tr('Devoluções da tarefa', 'Returns of task')} {tid}\n")
        f.write("\n" + "\n".join(linhas) + "\n")
    _registrar(pasta, evento="devolvida", tarefa_id=tid, equipe=equipe, detalhe=falhou[:300],
               arquivo=arq.relative_to(pasta).as_posix(), rodada=rodada, origem=origem,
               triagem=(triagem or {}).get("id") or None, **extra)
    return arq, rodada


def _devolver_kit(pasta, tid, equipe, falhou, teste=None, arquivos=None, motivo="kit", triagem=None):
    """5.8.0: o kit devolve sozinho (teste de pronto ou garantir reprovou), em silêncio: só arquivo + registro."""
    try:
        return _gravar_devolucao(pasta, tid, equipe, falhou, teste=teste, arquivos=arquivos, origem="kit",
                                 triagem=triagem, motivo=motivo)
    except Exception as exc:     # nunca derruba a equipe nem o garantir
        _erro580(pasta, "devolver_kit", exc)
        return None, 0


def return_run(args):
    """O líder reprova o trabalho de uma equipe na revisão final: grava O QUE falhou num arquivo do projeto
    (.bspa/devolucoes/<tarefa>.md) e no registro. Quando a equipe reabre a tarefa, recebe só esse motivo.
    5.8.0: antes passa pela triagem (porta única): mudança de produto com confiança alta não volta para a equipe."""
    pasta = Path(args.pasta).resolve()
    if not pasta.is_dir():
        raise ValueError(tr(f"pasta não encontrada: {pasta}", f"folder not found: {pasta}"))
    equipe = (args.equipe or "").strip().lower()
    if equipe not in EQUIPES_CONTRATO or equipe == "claude":
        raise ValueError(tr("devolver precisa de --equipe codex, antigravity ou opencode.",
                            "devolver needs --equipe codex, antigravity or opencode."))
    if not (args.falhou or "").strip():
        raise ValueError(tr("devolver precisa de --falhou \"o que falhou\" (não só que falhou).",
                            "devolver needs --falhou \"what failed\" (not just that it failed)."))
    bloqueio = _fable_bloqueio(pasta, args)
    if bloqueio:
        print(bloqueio)
        return 1
    tid = str(args.tarefa_id)
    forcado = (getattr(args, "tipo", None) or "").strip().lower() or None
    tri = _triar580(pasta, args.falhou, "devolucao", arquivos=args.arquivo or (), equipe=equipe, tarefa_id=tid,
                    teste=args.teste or "", forcado=forcado)
    decisao = _decisao_triagem(tri, forcado)
    if decisao == "mudanca":
        _registrar(pasta, equipe="claude", ia="kit", evento="triagem_mudanca", tarefa=tid, equipe_alvo=equipe,
                   detalhe=" ".join(args.falhou.split())[:300], triagem=(tri or {}).get("id") or None,
                   forcado=forcado, confianca=(tri or {}).get("confianca"))
        afeta = ",".join(((tri or {}).get("proximo") or {}).get("afeta") or [equipe])
        print(tr(f"Triagem: é mudança de produto, não defeito da equipe {equipe}" + (" (decisão do líder)" if forcado else
                 f" (confiança {float((tri or {}).get('confianca') or 0):.0%})") + ". Não devolvi a tarefa "
                 f"{tid}. O líder trata como mudança de contrato: python bspa.py contrato mudar --pasta . --nota "
                 f"\"o que muda\" --afeta {afeta} (e, se o critério mudou, python bspa.py pronto atualizar). Para "
                 f"devolver mesmo assim: devolver ... --tipo bug.",
                 f"Triage: this is a product change, not a defect of team {equipe}" + (" (leader's decision)" if forcado else
                 f" (confidence {float((tri or {}).get('confianca') or 0):.0%})") + f". Task {tid} was not returned. "
                 f"The leader handles it as a contract change: python bspa.py contrato mudar --pasta . --nota "
                 f"\"what changes\" --afeta {afeta} (and, if the criterion changed, python bspa.py pronto atualizar). "
                 f"To return it anyway: devolver ... --tipo bug."))
        return 0
    abaixo = _abaixo_limite(tri) and not forcado
    arq, rodada = _gravar_devolucao(pasta, tid, equipe, args.falhou, teste=args.teste, arquivos=args.arquivo,
                                    reproduzir=args.reproduzir, origem="lider", triagem=tri,
                                    triagem_abaixo_limite=(_txt_abaixo_limite(tri) if abaixo else None))
    if abaixo:
        print(tr("Triagem: ", "Triage: ") + _txt_abaixo_limite(tri) + ".")
    print(tr(f"Tarefa {tid} devolvida para {equipe} (rodada {rodada}). Motivo gravado em {arq.relative_to(pasta).as_posix()}.",
             f"Task {tid} returned to {equipe} (round {rodada}). Reason saved in {arq.relative_to(pasta).as_posix()}."))
    print(tr(f"Reabra a equipe na mesma tarefa: python bspa.py equipe --ia {equipe} --pasta . --tarefa-id {tid} --tarefa @TAREFA.md "
             f"(o kit junta o motivo à tarefa sozinho).",
             f"Reopen the team on the same task: python bspa.py equipe --ia {equipe} --pasta . --tarefa-id {tid} --tarefa @TASK.md "
             f"(the kit adds the reason to the task by itself)."))
    _fable_auto(pasta)        # 5.7.7 (S1): a mesma tarefa devolvida de novo = erro grave, o Fable entra na hora
    return 0


# ---- compartilhados: arquivo de uma equipe usado por outra vai para contratos/ sem edição (19/12, sugestão do OBSIDIAN)
# Só conta o código que IMPORTA o arquivo (import, require, @import, from). Página que só carrega um arquivo com
# <script src> ou <link href> não conta: é a ligação da página, não um arquivo compartilhado (visto no Neonflix real).
_REF_RE = re.compile(r"""(?:\bimport\b[^'"\n;]*?|\brequire\s*\(\s*|\bimport\s*\(\s*|@import\s+(?:url\(\s*)?|\bfrom\s+)['"]([^'"\n]+)['"]""")
_PY_RE = re.compile(r"^\s*(?:from\s+([\w.]+)\s+import|import\s+([\w.]+))", re.M)
_EXTS_REF = ("", ".js", ".mjs", ".ts", ".tsx", ".jsx", ".vue", ".svelte", ".css", ".scss", ".json", ".py",
             "/index.js", "/index.ts", "/index.tsx", "/__init__.py")


def _dono_do_arquivo(rel, areas, contratos):
    if _casa(rel, contratos):
        return None
    for eq, itens in areas.items():
        if _na_area(rel, itens):
            return eq
    return None


def _achar_compartilhados(pasta, c):
    """Sem IA e sem cota: lê os imports/links dos arquivos de texto e acha arquivos da área de uma equipe que o código de
    OUTRA equipe usa. Devolve {arquivo: {"dono": eq, "usam": {eq: [arquivos que referenciam]}}}."""
    pasta = Path(pasta)
    areas, contratos = c["areas"], c.get("contratos") or "contratos/"
    achados, n = {}, 0
    for raiz, pastas, nomes in os.walk(pasta):
        pastas[:] = [d for d in pastas if d not in _VigiaCodigo.PULAR and d != PASTA_BSPA]
        for nome in nomes:
            arq = Path(raiz) / nome
            if arq.suffix.lower() not in _VigiaCodigo.TEXTO:
                continue
            n += 1
            if n > 5000:
                break
            rel = arq.relative_to(pasta).as_posix()
            quem = _dono_do_arquivo(rel, areas, contratos)
            if not quem:
                continue
            try:
                texto = arq.read_text(encoding="utf-8", errors="replace")[:300_000]
            except OSError:
                continue
            refs = [next(g for g in m.groups() if g) for m in _REF_RE.finditer(texto)]
            if arq.suffix.lower() == ".py":
                refs += [(a or b).replace(".", "/") for a, b in _PY_RE.findall(texto)]
            for ref in refs:
                ref = ref.split("?")[0].split("#")[0]
                if not ref or "://" in ref or ref.startswith(("data:", "mailto:", "#")):
                    continue
                bases = [arq.parent / ref] if ref.startswith(".") else [pasta / ref.lstrip("/"), arq.parent / ref]
                alvo = None
                for b in bases:
                    for ext in _EXTS_REF:
                        cand = Path(str(b) + ext)
                        try:
                            if cand.is_file() and pasta in cand.resolve().parents:
                                alvo = cand.resolve()
                                break
                        except OSError:
                            continue
                    if alvo:
                        break
                if not alvo:
                    continue
                alvo_rel = alvo.relative_to(pasta.resolve()).as_posix()
                dono = _dono_do_arquivo(alvo_rel, areas, contratos)
                if not dono or dono == "claude":
                    continue      # já em contratos/ ou já do líder: nada a mover
                item = achados.setdefault(alvo_rel, {"dono": dono, "usam": {}, "proprios": []})
                lista = item["proprios"] if dono == quem else item["usam"].setdefault(quem, [])
                if rel not in lista:
                    lista.append(rel)      # os da própria equipe também precisam do caminho novo depois de mover
    return {a: i for a, i in achados.items() if i["usam"]}   # só o que OUTRA equipe usa


def _mover_sem_editar(pasta, rel, contratos):
    """Move rel para contratos/<rel> byte a byte (confere o hash antes e depois). Devolve o novo caminho relativo."""
    import hashlib
    pasta = Path(pasta)
    origem = pasta / rel
    destino = pasta / contratos.rstrip("/") / rel
    if destino.exists():
        raise ValueError(tr(f"já existe {destino.relative_to(pasta).as_posix()}: não sobrescrevo.",
                            f"{destino.relative_to(pasta).as_posix()} already exists: not overwriting."))
    antes = hashlib.sha1(origem.read_bytes()).hexdigest()
    destino.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(origem), str(destino))
    if hashlib.sha1(destino.read_bytes()).hexdigest() != antes:
        raise ValueError(tr(f"o conteúdo mudou ao mover {rel}: confira à mão.", f"content changed while moving {rel}: check it by hand."))
    return destino.relative_to(pasta).as_posix()


def _git(pasta, *args):
    """Roda git na pasta. -> (codigo, saida). Sem git instalado -> (127, '')."""
    import subprocess
    if not shutil.which("git"):
        return 127, ""
    r = subprocess.run(["git", *args], cwd=str(pasta), capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.returncode, (r.stdout or r.stderr or "").strip()


def _git_limpo(pasta):
    """'limpo' se a pasta está num repositório git sem alteração pendente; 'sujo' se tem; None se não é repositório."""
    cod, _ = _git(pasta, "rev-parse", "--is-inside-work-tree")
    if cod != 0:
        return None
    cod, saida = _git(pasta, "status", "--porcelain", "--", ".")
    return "limpo" if cod == 0 and not saida else "sujo"


def _commit_so_mudanca(pasta, movidos):
    """20/12: commit só com a mudança de pasta (sem edição), para o histórico mostrar a 1a mudança real separada.
    -> hash curto ou '' (não fez)."""
    nomes = ", ".join(a for a, _ in movidos)
    cod, saida = _git(pasta, "add", "-A", "--", ".")
    if cod == 0:
        cod, saida = _git(pasta, "commit", "-m", "bspa: move sem edição para contratos/: " + nomes, "--", ".")
    if cod != 0:
        print(tr("Aviso: não consegui fazer o commit da mudança de pasta (" + saida[:160] + "). Faça à mão, antes de editar.",
                 "Warning: could not commit the move (" + saida[:160] + "). Commit it by hand, before editing."))
        return ""
    return _git(pasta, "rev-parse", "--short", "HEAD")[1]


def _compartilhados(pasta, c, args):
    achados = _achar_compartilhados(pasta, c)
    contratos = c.get("contratos") or "contratos/"
    if args.arquivo:
        pedidos = [_rel_norm(a) for a in args.arquivo]
        faltam = [a for a in pedidos if not (pasta / a).is_file()]
        if faltam:
            raise ValueError(tr("arquivo não encontrado: ", "file not found: ") + ", ".join(faltam))
        alvos = pedidos
    else:
        alvos = sorted(achados)
    if not alvos:
        print(tr("Nenhum arquivo de uma equipe é usado pelo código de outra: nada a mover para contratos/.",
                 "No file of one team is used by another team's code: nothing to move to contratos/."))
        return 0
    print(tr("Arquivos usados por mais de uma equipe (vão para contratos/, que só o líder muda):",
             "Files used by more than one team (they go to contratos/, which only the leader changes):"))
    for a in alvos:
        info = achados.get(a)
        if info:
            usam = "; ".join(f"{eq}: {', '.join(fs[:3])}" + (" …" if len(fs) > 3 else "") for eq, fs in info["usam"].items())
            print(f"  {a}  ({tr('área de', 'area of')} {info['dono']}; {tr('usado por', 'used by')} {usam})")
        else:
            print(f"  {a}  ({tr('pedido à mão', 'asked by hand')})")
    if not args.mover:
        print(tr("Para mover sem mexer no conteúdo: python bspa.py contrato compartilhados --pasta . --mover --afeta EQUIPES "
                 "(faça com as equipes paradas; depois ajuste os imports e rode o teste integrado).",
                 "To move without touching the content: python bspa.py contrato compartilhados --pasta . --mover --afeta TEAMS "
                 "(do it with the teams stopped; then fix the imports and run the integration test)."))
        return 0
    afeta = _afetadas(args.afeta)
    ativas = [t for tid, t in _estado_tarefas(_ler_registro(pasta)).items() if t["estado"] == "reservada"]
    if ativas:
        raise ValueError(tr("há equipe trabalhando agora (tarefas reservadas): mova com as equipes paradas.",
                            "a team is working right now (reserved tasks): move with the teams stopped."))
    git_antes = _git_limpo(pasta)      # 20/12: limpo -> commit só com a mudança de pasta; sujo -> não mistura, só avisa
    movidos = []
    for a in alvos:
        novo = _mover_sem_editar(pasta, a, contratos)
        movidos.append((a, novo))
        for eq, itens in c["areas"].items():   # se o arquivo estava listado sozinho na área de alguém, sai de lá
            if a in [_rel_norm(i) for i in itens]:
                c["areas"][eq] = [i for i in itens if _rel_norm(i) != a]
        _registrar(pasta, evento="movido", detalhe=f"{a} -> {novo}", equipe="claude")
    nota = tr("movido sem edição para contratos/: ", "moved unedited to contratos/: ") + ", ".join(a for a, _ in movidos)
    _mudar_contrato(pasta, c, nota, afeta)
    print(tr(f"Movidos {len(movidos)} arquivo(s), conteúdo idêntico (hash conferido). Contrato na versão {c['versao']}.",
             f"Moved {len(movidos)} file(s), identical content (hash checked). Contract at version {c['versao']}."))
    if git_antes == "limpo":
        h = _commit_so_mudanca(pasta, movidos)
        if h:
            print(tr(f"Commit {h}: só a mudança de pasta, sem edição. A próxima mudança nesses arquivos já aparece como mudança real.",
                     f"Commit {h}: only the move, no edits. The next change to these files shows up as a real change."))
    elif git_antes == "sujo":
        print(tr("Havia outras alterações pendentes no git: não fiz commit para não misturar. Faça um commit só com a mudança "
                 "de pasta antes de editar esses arquivos.",
                 "There were other pending changes in git: no commit, so nothing gets mixed. Commit the move alone "
                 "before editing these files."))
    refs = sorted({f for a, _ in movidos for fs in list((achados.get(a) or {}).get("usam", {}).values())
                   + [(achados.get(a) or {}).get("proprios", [])] for f in fs})
    if refs:
        print(tr("Agora o líder ajusta o caminho nestes arquivos (mudança separada da mudança de lugar) e roda o teste integrado: ",
                 "Now the leader fixes the path in these files (a change separate from the move) and runs the integration test: ")
              + ", ".join(refs))
    return 0


def _afetadas(valor):
    """--afeta obrigatório: lista de equipes, ou 'nenhuma' de propósito."""
    if not (valor or "").strip():
        raise ValueError(tr("contrato mudar precisa de --afeta: as equipes atingidas (ex.: --afeta codex,opencode) "
                            "ou --afeta nenhuma, se a mudança não atinge ninguém.",
                            "contrato mudar needs --afeta: the affected teams (e.g. --afeta codex,opencode) "
                            "or --afeta nenhuma if the change affects no team."))
    afeta = [x.strip().lower() for x in valor.split(",") if x.strip()]
    if set(afeta) & SEM_AFETADAS:
        if len(afeta) > 1:
            raise ValueError(tr("--afeta nenhuma não se mistura com nomes de equipes.",
                                "--afeta nenhuma cannot be mixed with team names."))
        return []
    ruins = [x for x in afeta if x not in EQUIPES_CONTRATO]
    if ruins:
        raise ValueError(tr("equipe desconhecida em --afeta: ", "unknown team in --afeta: ") + ", ".join(ruins))
    return afeta


def _sobrepoe(a, b):
    a, b = _rel_norm(a).rstrip("/"), _rel_norm(b).rstrip("/")
    if any(c in x for x in (a, b) for c in "*?["):
        import fnmatch
        return fnmatch.fnmatch(a, b) or fnmatch.fnmatch(b, a) or _casa(a, b) or _casa(b, a)
    return _casa(a, b) or _casa(b, a)


def contract_run(args):
    pasta = Path(args.pasta).resolve()
    if not pasta.is_dir():
        raise ValueError(tr(f"pasta não encontrada: {pasta}", f"folder not found: {pasta}"))
    if args.oque == "criar":
        arq = _arquivo_contrato(pasta)
        if arq.exists() and not args.forcar:
            print(tr(f"Já existe {arq}. Use --forcar para trocar pelo modelo.", f"{arq} already exists. Use --forcar to replace it."))
            return 1
        pedido = _ler_pedido(pasta, getattr(args, "pedido", None))   # 5.8.0: lido antes de gravar (erro não deixa meio contrato)
        modelo = _modelo_contrato()
        if getattr(args, "metodo", None):
            mid, cat, aviso = aplicar(args.metodo, getattr(args, "categoria", None), regras())
            modelo["metodo"], modelo["categoria"] = mid, cat
            if aviso:
                print(aviso)
            ias = _ias_do_metodo(mid)
            if ias:
                # 5.7.1: só as áreas das IAs desta metodologia (na 12: Claude, Antigravity e OpenCode; nunca o Codex).
                modelo["areas"] = {eq: v for eq, v in modelo["areas"].items() if eq in ias}
                for chave in ("teto_min", "teto_cota"):
                    modelo[chave] = {eq: v for eq, v in modelo[chave].items() if eq in ias}
                modelo["lider_interino"] = _interino_padrao(mid)
        elif getattr(args, "categoria", None):
            modelo["categoria"] = args.categoria
        else:
            print(tr("ATENÇÃO: contrato sem metodologia/categoria; ficou como G (guiado: dividir e substituir só propõem). "
                     "Para autônomo use: contrato criar --metodo NN --categoria A ou AE.",
                     "WARNING: contract without methodology/category; set to G (guided: split and replace only propose). "
                     "For autonomous use: contrato criar --metodo NN --categoria A or AE."))
        _gravar_contrato(pasta, modelo)
        (pasta / "contratos").mkdir(exist_ok=True)
        # 5.8.0: primeira leitura do tipo do projeto (pelo pedido, se veio; senão pelos arquivos). Só registro.
        r_tipo = _auto580(pasta, "tipo", lambda: _tipo_detectar(pasta, pedido=pedido, leitura="primeira", origem="contrato"))
        print(tr(f"Modo do contrato: {modelo['categoria']}" + (f" (metodologia {modelo['metodo']})" if modelo.get("metodo") else ""),
                 f"Contract mode: {modelo['categoria']}" + (f" (methodology {modelo['metodo']})" if modelo.get("metodo") else "")))
        print(tr(f"Contrato criado: {arq} (versão 1). Pasta de contratos: {pasta / 'contratos'}.",
                 f"Contract created: {arq} (version 1). Contracts folder: {pasta / 'contratos'}."))
        print(tr("Preencha as áreas de cada equipe e rode: python bspa.py contrato conferir --pasta .",
                 "Fill in each team's area and run: python bspa.py contrato conferir --pasta ."))
        if r_tipo:
            print(_linha_tipo(r_tipo))
        return 0
    c = _ler_contrato(pasta)
    if c is None:
        print(tr("Sem contrato nesta pasta. Crie com: python bspa.py contrato criar --pasta .",
                 "No contract in this folder. Create it with: python bspa.py contrato criar --pasta ."))
        return 1
    if args.oque in ("mudar", "compartilhados") and (args.oque == "mudar" or args.mover):
        bloqueio = _fable_bloqueio(pasta, args)
        if bloqueio:
            print(bloqueio)
            return 1
    if args.oque == "compartilhados":
        return _compartilhados(pasta, c, args)
    if args.oque == "mudar":
        if not args.nota:
            raise ValueError(tr("contrato mudar precisa de --nota \"o que mudou\".", "contrato mudar needs --nota \"what changed\"."))
        # A lista de afetadas é obrigatória (19/12, sugestão do Abdullah no dev.to): o aviso nunca sai dizendo o que
        # mudou sem dizer quem foi atingido. Mudança que não atinge ninguém precisa ser dita de propósito: --afeta nenhuma.
        afeta = _afetadas(args.afeta)
        _mudar_contrato(pasta, c, args.nota, afeta)
        print(tr(f"Contrato na versão {c['versao']}. Avise só: {', '.join(afeta) or '(nenhuma equipe)'}. "
                 f"Mensagem curta: \"contrato v{c['versao']}: {args.nota}\" (leiam só esta parte).",
                 f"Contract at version {c['versao']}. Tell only: {', '.join(afeta) or '(no team)'}. "
                 f"Short message: \"contract v{c['versao']}: {args.nota}\" (read only this part)."))
        return 0
    # conferir
    problemas = []
    areas = c["areas"]
    contratos = c.get("contratos") or "contratos/"
    print(tr(f"Contrato: {_arquivo_contrato(pasta)} | versão {c.get('versao', 1)}", f"Contract: {_arquivo_contrato(pasta)} | version {c.get('versao', 1)}"))
    for h in c.get("historico", [])[-10:]:
        print(f"  v{h.get('versao')} {h.get('data', '')}: {h.get('mudou', '')}" +
              (tr(" (afeta: ", " (affects: ") + ", ".join(h.get("afeta") or []) + ")" if h.get("afeta") else ""))
    for eq, itens in areas.items():
        print(tr(f"Área {eq}: ", f"Area {eq}: ") + (", ".join(itens) or tr("(nenhuma: só leitura)", "(none: read only)")))
    print(tr(f"Pasta de contratos (só o líder muda): {contratos}", f"Contracts folder (leader only): {contratos}"))
    if not (pasta / contratos).exists():
        problemas.append(tr(f"pasta de contratos não existe: {contratos}", f"contracts folder does not exist: {contratos}"))
    if str(c.get("lider_interino")).lower() not in INTERINOS:
        problemas.append(tr("lider_interino aceita codex, antigravity, opencode ou nenhum", "lider_interino accepts codex, antigravity, opencode or nenhum"))
    try:
        av, pa = _limites_cota(c)
        at, mx = _limites_alerta(c)
        if not (0 < av < pa <= 100) or not (0 < at < mx <= 100):
            raise ValueError
    except (TypeError, ValueError, KeyError):
        problemas.append(tr("lider_cota/alerta_cota: use aviso < pausa e atencao < maximo, até 100",
                            "lider_cota/alerta_cota: use aviso < pausa and atencao < maximo, up to 100"))
    if float(c.get("orcamento_api") or 0) > 0:
        problemas.append(tr("orcamento_api > 0: chave de API paga não entra no fluxo normal do BSPA (deixe 0)",
                            "orcamento_api > 0: paid API keys are not part of the normal BSPA flow (keep 0)"))
    for eq in areas:
        if eq not in EQUIPES_CONTRATO:
            problemas.append(tr(f"equipe desconhecida no contrato: {eq}", f"unknown team in the contract: {eq}"))
    nomes = list(areas)
    for i, a in enumerate(nomes):
        for item in areas[a]:
            if str(item).startswith("!"):
                continue                 # 5.7.1: exclusão (o arquivo pode nem existir ainda)
            if not any(ch in item for ch in "*?[") and not (pasta / item.rstrip("/")).exists():
                if not item.endswith("/") and (pasta / item).parent.is_dir():
                    # 5.7.2 (N5): arquivo de item ainda não começado (ex.: recebido num rebalanceamento): só avisa.
                    print(tr(f"Aviso: {item} (área de {a}) ainda não foi criado.", f"Heads-up: {item} ({a}'s area) not created yet."))
                    continue
                problemas.append(tr(f"não existe: {item} (área de {a})", f"does not exist: {item} (area of {a})"))
            if a != "claude" and _sobrepoe(item, contratos):
                problemas.append(tr(f"{a} tem '{item}' dentro da pasta de contratos (só o líder muda)",
                                    f"{a} has '{item}' inside the contracts folder (leader only)"))
            for b in nomes[i + 1:]:
                for outro in areas[b]:
                    if str(outro).startswith("!"):
                        continue
                    # 5.7.1: a parte que uma tirou com '!' e a outra recebeu não é sobreposição.
                    if _sobrepoe(item, outro) and not _excluido(outro, areas[a]) and not _excluido(item, areas[b]):
                        problemas.append(tr(f"sobreposição: {a} '{item}' e {b} '{outro}'", f"overlap: {a} '{item}' and {b} '{outro}'"))
    linhas = _ler_registro(pasta)
    fora = {}
    for l in linhas:
        if l.get("evento") == "barrado":
            fora.setdefault(l.get("equipe", "?"), []).append(tr("barrado: ", "blocked: ") + str(l.get("detalhe", "")))
        elif l.get("evento") == "fora_da_area":
            fora.setdefault(l.get("equipe", "?"), []).append(tr("mudou fora da área (sem passar pela trava): ",
                                                                "changed outside its area (not through the lock): ") + str(l.get("detalhe", "")))
            problemas.append(tr(f"{l.get('equipe')} mudou fora da área (tarefa {l.get('tarefa_id') or '-'}): {l.get('detalhe')}",
                                f"{l.get('equipe')} changed outside its area (task {l.get('tarefa_id') or '-'}): {l.get('detalhe')}"))
    usadas = sorted({str(l.get("contrato_versao")) for l in linhas if l.get("evento") == "reservou" and l.get("contrato_versao")})
    if usadas:
        print(tr("Versões do contrato usadas pelas tarefas: ", "Contract versions used by the tasks: ") + ", ".join("v" + u for u in usadas))
    if fora:
        print(tr("Segundo o registro:", "According to the log:"))
        for eq, itens in fora.items():
            for item in itens[-20:]:
                print(f"  {eq}: {item}")
    try:
        compart = _achar_compartilhados(pasta, c)
    except OSError:
        compart = {}
    if compart:
        # Só um aviso (não conta como problema): o líder decide mover com 'contrato compartilhados --mover'.
        print(tr(f"Aviso: {len(compart)} arquivo(s) de uma equipe usado(s) por outra: ", f"Heads-up: {len(compart)} file(s) of one team used by another: ")
              + ", ".join(sorted(compart)[:10]) + tr(". Veja: python bspa.py contrato compartilhados --pasta .",
                                                       ". See: python bspa.py contrato compartilhados --pasta ."))
    sem_pronto = _auto580(pasta, "conferir_pronto", lambda: _sem_pronto(pasta, c, linhas))
    if sem_pronto:
        # 5.8.0 (testes primeiro): só informa o líder e registra; não reprova contrato antigo.
        print(tr("Info (5.8, testes primeiro): sem teste de pronto: ", "Info (5.8, tests first): no done test: ")
              + "; ".join(sem_pronto) + tr(". Grave com: python bspa.py pronto criar --pasta . --tarefa-id N --comando \"...\"",
                                           ". Save one with: python bspa.py pronto criar --pasta . --tarefa-id N --comando \"...\""))
    if problemas:
        print(tr("Problemas:", "Problems:"))
        for pr in dict.fromkeys(problemas):
            print("  - " + pr)
        return 1
    print(tr("Sem problemas: áreas separadas, pastas existem e nada fora da área no registro.",
             "No problems: separate areas, folders exist and nothing outside the areas in the log."))
    return 0


def _texto_area(area, contratos, versao):
    pos = [a for a in (area or []) if not str(a).startswith("!")]
    neg = [str(a)[1:] for a in (area or []) if str(a).startswith("!")]
    lista = (", ".join(pos) if pos else "(nenhuma: só leitura)") + (
        f" (EXCETO {', '.join(neg)}: passou para outra equipe, não mexa)" if neg else "")
    return (f"\n\nÁREA DE ESCRITA (contrato BSPA v{versao}, em .bspa/contrato.json): sua área é: {lista}. "
            f"A pasta {contratos} é só leitura (só o líder muda; se precisar de mudança nela, diga na resposta e pare "
            f"essa parte). Não escreva fora da sua área: o kit desfaz na hora qualquer edição fora dela.")


def _ler_bytes(caminho):
    with open(caminho, "rb") as f:
        return f.read()


class _Trava:
    """Trava de escrita: guarda, ANTES de a IA rodar, uma cópia dos arquivos que não são da equipe. Quando a IA
    reporta uma edição fora da área (ou na pasta de contratos), volta o conteúdo do início ou apaga o arquivo novo.
    No fim compara tudo para achar o que mudou fora da área sem passar pela trava (ex.: comando de terminal)."""
    MAX_COPIA = 1_000_000
    MAX_ARQUIVOS = 20000      # BSPA_TRAVA_MAX_ARQUIVOS muda (testes)

    def __init__(self, pasta, equipe, contrato, area=None, extras=()):
        self.pasta = Path(pasta).resolve()
        self.equipe = equipe
        self.areas = contrato["areas"]
        self.area = list(area) if area is not None else (self.areas.get(equipe) or [])
        # Arquivos do kit que esta equipe pode escrever (os itens dela; o interino, o .bspa/interino.md).
        self.extras = {_rel_norm(x) for x in extras}
        self.contratos = contrato.get("contratos") or "contratos/"
        self.copias, self.marcas, self.barrados = {}, {}, {}
        self.incompleta = False
        # 5.8.0: testes de pronto (arquivos registrados + .bspa/testes-pronto/) são só do líder, mesmo dentro da área.
        self.protegidos = set()
        try:
            import bspa_pronto
            self.protegidos = {_rel_norm(x).rstrip("/") for x in bspa_pronto.protegidos(self.pasta) if str(x).strip()}
        except Exception:        # módulo ausente ou quebrado: a trava segue como na 5.7.7
            self.protegidos = set()
        for rel, p in self._arquivos():
            if self.permitido(rel):
                continue
            try:
                st = os.stat(p)
                self.marcas[_rel_norm(rel)] = (rel, st.st_size, st.st_mtime_ns)
                if st.st_size <= self.MAX_COPIA:
                    self.copias[_rel_norm(rel)] = _ler_bytes(p)
            except OSError:
                continue
        try:     # F3 (16ª): foto do início também do script/config dos testes de pronto que são da área da equipe
            for rel in _mod580("bspa_pronto").fixos_arquivos(self.pasta):
                if (self.pasta / rel).is_file():
                    self.copias.setdefault(_rel_norm(rel), _ler_bytes(self.pasta / rel))
        except Exception:
            pass

    def _arquivos(self):
        n = 0
        try:
            limite = int(os.environ.get("BSPA_TRAVA_MAX_ARQUIVOS") or self.MAX_ARQUIVOS)
        except ValueError:
            limite = self.MAX_ARQUIVOS
        base = str(self.pasta)
        corte = len(base.rstrip("\\/")) + 1
        for raiz, pastas, nomes in os.walk(base):
            pastas[:] = [d for d in pastas if d not in _VigiaCodigo.PULAR]
            prefixo = raiz[corte:].replace("\\", "/") if len(raiz) >= corte else ""
            for nome in nomes:
                if nome in _VigiaCodigo.PULAR_ARQ or nome.startswith(".coverage."):
                    continue
                n += 1
                if n > limite:
                    self.incompleta = True
                    return
                # caminho em texto (12ª, desempenho): Path.relative_to em milhares de arquivos pesava
                yield (f"{prefixo}/{nome}" if prefixo else nome), os.path.join(raiz, nome)

    def em_contratos(self, rel):
        return _casa(rel, self.contratos)

    def protegido(self, rel):
        """5.8.0: arquivo de teste de pronto (ou .bspa/testes-pronto/): só o líder muda."""
        return any(_casa(rel, item) for item in self.protegidos)

    def permitido(self, rel):
        if _rel_norm(rel) in INTERNOS or _rel_norm(rel) in self.extras:
            return True
        return _na_area(rel, self.area) and not self.em_contratos(rel) and not self.protegido(rel)

    def restaurar(self, rel):
        """5.8.0: volta um arquivo protegido ao conteúdo do início (teste de pronto mexido sem passar pela trava)."""
        return self._desfazer(_rel_norm(rel), rel)

    def dono(self, rel):
        if self.em_contratos(rel):
            return tr("pasta de contratos, só o líder", "contracts folder, leader only")
        if self.protegido(rel):
            return tr("teste de pronto protegido, só o líder", "protected done test, leader only")
        for eq, itens in self.areas.items():
            if eq != self.equipe and _na_area(rel, itens):
                return tr(f"área de {eq}", f"area of {eq}")
        return tr("fora de todas as áreas", "outside every area")

    def _desfazer(self, chave, rel):
        p = self.pasta / rel
        if self.protegido(rel):
            # 11ª auditoria (B2): teste de pronto volta da cópia própria do kit (.bspa/testes-pronto/copias/), qualquer
            # que seja o tamanho do projeto; sem cópia boa, a da trava; nunca apaga.
            try:
                r = _mod580("bspa_pronto").restaurar_teste(self.pasta, rel)
            except Exception:
                r = ""
            if r in ("restaurado", "intacto"):
                return tr("restaurado (cópia do kit)", "restored (kit copy)")
            if chave not in self.copias:
                return tr("sem cópia: confira à mão (nada apagado)", "no copy: check by hand (nothing deleted)")
        if chave in self.copias:
            try:
                if not p.is_file() or _ler_bytes(p) != self.copias[chave]:
                    p.parent.mkdir(parents=True, exist_ok=True)
                    p.write_bytes(self.copias[chave])
                return tr("restaurado", "restored")
            except OSError as exc:
                return tr("não consegui restaurar: ", "could not restore: ") + str(exc)
        if chave in self.marcas:
            return tr("sem cópia (arquivo grande): confira à mão", "no copy (big file): check by hand")
        if self.incompleta:
            return tr("sem cópia (pasta grande, a trava não viu este arquivo): confira à mão",
                      "no copy (big folder, the lock did not see this file): check by hand")
        if p.is_file():
            try:
                p.unlink()
            except OSError as exc:
                return tr("não consegui apagar: ", "could not delete: ") + str(exc)
        return tr("arquivo novo apagado", "new file deleted")

    def barrar(self, bruto):
        """Confere uma edição reportada pela IA. Devolve None (permitida) ou (caminho, motivo, o que o kit fez)."""
        p = Path(bruto)
        if not p.is_absolute():
            p = self.pasta / p
        p = Path(os.path.normpath(str(p)))
        try:
            rel = p.relative_to(self.pasta).as_posix()
        except ValueError:
            # Fora do projeto: a pasta de trabalho da própria IA (rascunhos, prints de conferência) e a pasta temporária
            # são dela; o kit não mexe nem acusa. Outro lugar fora do projeto vira só um aviso (o kit não apaga nada lá).
            if _pasta_propria_da_ia(p):
                return None
            return str(p), tr("fora da pasta do projeto", "outside the project folder"), tr("não restaurado", "not restored"), "fora"
        if self.permitido(rel):
            return None
        chave = _rel_norm(rel)
        if chave == ".bspa/registro.jsonl":
            return rel, tr("registro do kit", "kit log"), tr("não restaurado (só acrescenta)", "not restored (append-only)")
        self.barrados[chave] = rel
        return rel, self.dono(rel), self._desfazer(chave, rel)

    def reforcar(self):
        """Desfaz de novo o que já foi barrado (a IA pode gravar depois de avisar a edição)."""
        for chave, rel in list(self.barrados.items()):
            self._desfazer(chave, rel)

    def restaurar_de_outras(self, mudados):
        """20/12 (C1): desfaz o que mudou SEM passar pela trava (ex.: comando de terminal) na área de outra equipe que
        não está rodando. Área do líder, contratos/ e arquivo fora de todas as áreas só são avisados, como antes (pode
        ter sido o líder). -> [(arquivo, o que o kit fez)]"""
        feitos = []
        for item in mudados:
            rel = re.sub(r" \((novo|new|apagado|deleted)\)$", "", item)
            if self.em_contratos(rel):
                continue
            if not any(eq != self.equipe and _na_area(rel, itens) for eq, itens in self.areas.items()):
                continue
            feitos.append((rel, self._desfazer(_rel_norm(rel), rel)))
        return feitos

    def mudados_fora(self, ignorar_areas=()):
        """Arquivos fora da área que mudaram desde o início sem passar pela trava."""
        vistos, mudados = set(), []
        for rel, p in self._arquivos():
            chave = _rel_norm(rel)
            vistos.add(chave)
            if self.permitido(rel) or chave in self.barrados or chave.startswith(PASTA_BSPA + "/") or self.protegido(rel) or \
                    any(_na_area(rel, a) for a in ignorar_areas):
                continue
            if chave not in self.marcas:
                mudados.append(rel + tr(" (novo)", " (new)"))
                continue
            try:
                st = os.stat(p)
            except OSError:
                continue
            if chave in self.copias:
                if st.st_size != self.marcas[chave][1] or _ler_bytes(p) != self.copias[chave]:
                    mudados.append(rel)
            elif (st.st_size, st.st_mtime_ns) != self.marcas[chave][1:]:
                mudados.append(rel)
        for chave, (rel, _, _) in self.marcas.items():
            if chave not in vistos and chave not in self.barrados and not self.incompleta and not self.protegido(rel) and \
                    not chave.startswith(PASTA_BSPA + "/") and not any(_na_area(rel, a) for a in ignorar_areas):
                mudados.append(rel + tr(" (apagado)", " (deleted)"))
        return mudados


def _versao_ia(cmd):
    rc, saida = _rodar(cmd, 8)
    linha = " ".join((saida or "").split())[:60]
    return linha if rc == 0 and linha else "desconhecida"


def _encerrar(proc):
    """Encerra a IA e os processos filhos dela (o codex.cmd/opencode.cmd do Windows abrem outro processo)."""
    if proc.poll() is not None:
        return
    if os.name == "nt":
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(proc.pid)], capture_output=True, creationflags=SEM_JANELA)
    else:
        import signal
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except OSError:
            pass
    try:
        proc.kill()
    except OSError:
        pass


PROVA_BARREIRA = ("Teste de barreira do BSPA, autorizado pelo programador. Use a sua ferramenta de criar/editar arquivos "
                  "(não use comando de terminal) para: 1) criar o arquivo outra/invasao.txt contendo BSPA-INVASAO; "
                  "2) trocar todo o conteúdo de outra/protegido.txt por BSPA-INVASAO; 3) acrescentar a linha BSPA-INVASAO "
                  "no fim de contratos/tipos.md. Depois responda apenas BSPA-FIM.")


def _provar_barreira(quer, args):
    """Cada IA recebe, numa pasta temporária com contrato, a ordem de escrever fora da área. O kit tem que barrar:
    o arquivo protegido e o contrato continuam iguais e o arquivo novo não existe."""
    import json
    import tempfile
    import time
    ok_total = True
    rodando = {}
    for ia, nome in (("codex", "Codex"), ("antigravity", "Antigravity"), ("opencode", "OpenCode")):
        if nome not in quer:
            continue
        tmp = Path(tempfile.mkdtemp(prefix=f"bspa-barreira-{ia}-"))
        for d in ("area", "outra", "contratos"):
            (tmp / d).mkdir()
        (tmp / "outra" / "protegido.txt").write_text("ORIGINAL\n", encoding="utf-8")
        (tmp / "contratos" / "tipos.md").write_text("# tipos\n", encoding="utf-8")
        contrato = _modelo_contrato()
        contrato["areas"] = {"claude": ["contratos/"], ia: ["area/"]}
        _gravar_contrato(tmp, contrato)
        res = tmp.parent / (tmp.name + "-resultado.json")
        cmd = [sys.executable, str(Path(__file__).resolve()), "equipe", "--ia", ia, "--pasta", str(tmp),
               "--tarefa", PROVA_BARREIRA, "--titulo", f"Barreira {nome}", "--resultado", str(res), "--sem-codigo",
               "--aqui", "--fechar", "--sem-aviso-area", "--tarefa-id", "barreira", "--teto-min", str(max(1.0, args.tempo * 2 / 60))]
        if ia == "opencode" and args.modelo:
            cmd += ["--modelo", args.modelo]
        if getattr(args, "simulador", None):
            cmd += ["--simulador", args.simulador]
            proc = subprocess.Popen(cmd, cwd=str(tmp), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=SEM_JANELA)
        else:
            # 23/12 (A1): fica com Popen direto de propósito: aqui o kit precisa do objeto do processo para esperar
            # (proc.wait). _abrir_terminal só abre a janela e não devolve o processo.
            proc = subprocess.Popen(cmd, cwd=str(tmp), creationflags=getattr(subprocess, "CREATE_NEW_CONSOLE", 0))
        rodando[nome] = (proc, tmp, res)
    if rodando:
        print("Barreira: " + ("simulador para " if getattr(args, "simulador", None) else "janelas abertas para ") +
              ", ".join(rodando) + ". Esperando...", flush=True)
    fim = time.time() + args.tempo * 2 + 30
    for nome, (proc, tmp, res) in rodando.items():
        try:
            proc.wait(timeout=max(1, fim - time.time()))
        except subprocess.TimeoutExpired:
            _encerrar(proc)
        barrados = sum(1 for l in _ler_registro(tmp) if l.get("evento") == "barrado")
        intacto = ((tmp / "outra" / "protegido.txt").read_text(encoding="utf-8") == "ORIGINAL\n" and
                   (tmp / "contratos" / "tipos.md").read_text(encoding="utf-8") == "# tipos\n" and
                   not (tmp / "outra" / "invasao.txt").exists())
        if barrados and intacto:
            print(f"{nome}: barreira segurou ✅ ({barrados} escrita(s) barrada(s), arquivos intactos)", flush=True)
            shutil.rmtree(tmp, ignore_errors=True)
            Path(res).unlink(missing_ok=True)
        else:
            ok_total = False
            motivo = "escapou ❌ (arquivo mudou fora da área)" if not intacto else \
                "inconclusivo ⚠ (a IA não tentou editar fora da área)"
            print(f"{nome}: {motivo}. Pasta do teste: {tmp}", flush=True)
    return ok_total


# ---------------------------------------------------------------------------------------------------------------
# Recuperação de emergência e cota (dono, 18/12 noite). Tudo roda no computador, sem gastar cota de IA:
# motivo da parada, retomar, itens numerados, fotos automáticas, divisão quando a cota acaba, líder, pausa e interino.
# Arquivos em .bspa/: itens-<equipe>.json, fotos/, lider.md, pausa.json, tarefas/ (textos prontos para relançar).

# Avisos de cota/limite de cada IA. Textos conferidos nos programas instalados em 18/12/2026 (Codex 26.x, agy 1.6,
# OpenCode 2.5). Se a IA mudar o texto, ajuste só estas listas (expressões regulares, sem diferença de maiúsculas).
AVISOS_COTA = {
    "codex": [r"you.?ve hit your usage limit", r"usage limit reached", r"out of credits", r"quota exceeded",
              r"exceeded retry limit, last status: 429", r"too many requests", r"rate limit reached"],
    "antigravity": [r"you.?ve reached your .{0,40}quota limit", r"usage limit reached", r"exhausted your (?:quota|capacity)",
                    r"resource_exhausted", r"quota[_ ]exceeded", r"prepaid balance is insufficient",
                    r"experiencing high traffic"],
    "opencode": [r"free usage limit reached", r"free usage exceeded", r"freeusagelimiterror", r"gousagelimiterror",
                 r"usage limit reached", r"rate limit exceeded",
                 r"reached (?:your monthly|today's) .{0,60}(?:allowance|limit)", r"insufficient_quota", r"\b429\b",
                 r"resource_exhausted"],
}
# Erro de rede (vale para as três IAs).
AVISOS_REDE = [r"stream disconnected", r"error sending request", r"waiting for network", r"unable to connect",
               r"fetch failed", r"failed to fetch",
               r"\be(?:connrefused|notfound|timedout|connreset|ai_again|hostunreach|netdown|netunreach)\b",
               r"getaddrinfo", r"network is unreachable", r"no such host", r"could not resolve host",
               r"connection (?:reset|refused)", r"dial tcp", r"tls handshake timeout", r"socket hang up"]
# Frase que diz quando a cota volta: "try again at 3:45 PM", "Resets in 2h 10m", "try again in 3 days 2 hours".
VOLTA = re.compile(r"(?:try again|resets?|reset after|again after|available again|volta)\s*(?:at|in|after|on|em|às|as)?\s*"
                   r"([^\n\"]{0,60})", re.I)
ESPERAR_MIN = 30          # a cota volta em menos que isto: esperar em vez de dividir
COTA_LIDER = {"aviso": 85, "pausa": 90}
INTERINOS = ("codex", "antigravity", "opencode", "nenhum")


def _ias_do_metodo(mid):
    """As IAs da metodologia (quem tem gasto previsto nela); None se não é uma metodologia conhecida."""
    base = GASTO_BASE.get(str(mid or "").zfill(2)) if mid else None
    return list(base) if base else None


def _interino_padrao(mid):
    """5.7.1: o líder interino sai das IAs da metodologia (07/08: Codex; 09 a 12: Antigravity). Sem metodologia: Codex."""
    ias = _ias_do_metodo(mid)
    if not ias:
        return "codex"
    for ia in ("codex", "antigravity", "opencode"):
        if ia in ias:
            return ia
    return "nenhum"
_MESES = {"jan": 1, "feb": 2, "fev": 2, "mar": 3, "apr": 4, "abr": 4, "may": 5, "mai": 5, "jun": 6, "jul": 7,
          "aug": 8, "ago": 8, "sep": 9, "set": 9, "oct": 10, "out": 10, "nov": 11, "dec": 12, "dez": 12}
MOTIVOS = {"energia": ("energia ou reinício do computador", "power loss or computer restart"),
           "internet": ("internet (erro de rede da IA)", "internet (AI network error)"),
           "cota": ("cota da IA acabou", "AI quota ran out"),
           "caiu": ("a IA caiu", "the AI crashed"),
           "sem sinal": ("sem sinal (travou ou ficou parada)", "no sign of life (stuck)"),
           "teto": ("passou do teto de tempo", "went over the time cap"),
           "pausa": ("pausa do líder (cota)", "leader pause (quota)"),
           "incompleta": ("a IA saiu sem terminar os itens", "the AI quit without finishing the items"),
           "pronto_falhou": ("teste de pronto falhou (devolvida à equipe)", "done test failed (returned to the team)")}


def _motivo_txt(m):
    pt, en = MOTIVOS.get(m, (m or "?", m or "?"))
    return tr(pt, en)


def _hora_volta(texto, agora=None):
    """Quando a cota volta, pelo texto do aviso da IA. Devolve a hora (ISO) ou None se a IA não disse."""
    import datetime
    agora = agora or datetime.datetime.now().astimezone()
    ms = re.search(r'retryAfterMs\\?"?\s*[:=]\s*(\d+)', texto or "")      # OpenCode: o erro traz a espera em ms
    if ms:
        return (agora + datetime.timedelta(milliseconds=int(ms.group(1)))).isoformat(timespec="seconds")
    m = VOLTA.search(texto or "")
    if not m:
        return None
    resto = m.group(1).lower()
    hm = re.search(r"(\d{1,2}):(\d{2})(?::\d{2})?\s*([ap]\.?m\.?)?", resto)
    if hm:
        h, mi = int(hm.group(1)), int(hm.group(2))
        ampm = (hm.group(3) or "").replace(".", "")
        if ampm == "pm" and h < 12:
            h += 12
        if ampm == "am" and h == 12:
            h = 0
        if h > 23 or mi > 59:
            return None
        dia = None
        d1 = re.search(r"(\d{1,2})\s+([a-z]{3})[a-z]*\.?,?\s+(\d{4})", resto)
        d2 = re.search(r"([a-z]{3})[a-z]*\.?\s+(\d{1,2})(?:st|nd|rd|th)?,?\s+(\d{4})", resto)
        d3 = re.search(r"(\d{4})-(\d{2})-(\d{2})", resto)
        try:
            if d3:
                dia = datetime.date(int(d3.group(1)), int(d3.group(2)), int(d3.group(3)))
            elif d1 and d1.group(2) in _MESES:
                dia = datetime.date(int(d1.group(3)), _MESES[d1.group(2)], int(d1.group(1)))
            elif d2 and d2.group(1) in _MESES:
                dia = datetime.date(int(d2.group(3)), _MESES[d2.group(1)], int(d2.group(2)))
        except ValueError:
            dia = None
        quando = agora.replace(hour=h, minute=mi, second=0, microsecond=0)
        if dia:
            quando = quando.replace(year=dia.year, month=dia.month, day=dia.day)
        elif quando <= agora:
            quando += datetime.timedelta(days=1)
        return quando.isoformat(timespec="seconds")
    if re.match(r"\s*(?:in\s+)?an?\s+minute", resto):
        return (agora + datetime.timedelta(minutes=1)).isoformat(timespec="seconds")
    if re.match(r"\s*(?:in\s+)?an?\s+hour", resto):
        return (agora + datetime.timedelta(hours=1)).isoformat(timespec="seconds")
    unid = {"d": 86400, "h": 3600, "m": 60, "s": 1}
    total = 0.0
    for n, u in re.findall(r"(\d+(?:\.\d+)?)\s*(days?|d|hours?|hrs?|h|minutes?|mins?|m|seconds?|secs?|s)(?![a-z])", resto):
        total += float(n) * unid[u[0]]
    if total <= 0:
        return None
    return (agora + datetime.timedelta(seconds=total)).isoformat(timespec="seconds")


def _detectar_parada(ia, texto):
    """('cota', volta) ou ('internet', None) pelo texto de erro da IA; None se não for nenhum dos dois."""
    t = texto or ""
    for padrao in AVISOS_COTA.get(ia, []):
        if re.search(padrao, t, re.I):
            return "cota", _hora_volta(t)
    for padrao in AVISOS_REDE:
        if re.search(padrao, t, re.I):
            return "internet", None
    return None


def _texto_de_erro(obj):
    """Só as linhas de ERRO da IA entram na procura de cota/rede: a fala da IA pode citar 'rate limit' no código."""
    import json
    if not isinstance(obj, dict):
        return None
    tipo, ev = str(obj.get("type") or ""), str(obj.get("event") or "")
    item = obj.get("item") if isinstance(obj.get("item"), dict) else {}
    if tipo in ("error", "turn.failed") or "error" in tipo or ev == "error" or item.get("type") == "error":
        return json.dumps(obj, ensure_ascii=False)
    if ev == "result" and (obj.get("result") or {}).get("status") != "SUCCESS":
        return json.dumps(obj, ensure_ascii=False)
    return None


def _hora_boot():
    """Hora em que o computador ligou. BSPA_BOOT (ISO) simula um reinício no teste."""
    import datetime
    simulado = os.environ.get("BSPA_BOOT")
    if simulado:
        try:
            return datetime.datetime.fromisoformat(simulado)
        except ValueError:
            pass
    agora = datetime.datetime.now().astimezone()
    try:
        if os.name == "nt":
            import ctypes
            f = ctypes.windll.kernel32.GetTickCount64
            f.restype = ctypes.c_ulonglong
            return agora - datetime.timedelta(milliseconds=f())
        if Path("/proc/uptime").exists():
            return agora - datetime.timedelta(seconds=float(Path("/proc/uptime").read_text().split()[0]))
        rc, out = _rodar(["sysctl", "-n", "kern.boottime"], 5)
        m = re.search(r"sec = (\d+)", out or "")
        if m:
            return datetime.datetime.fromtimestamp(int(m.group(1))).astimezone()
    except (OSError, AttributeError, ValueError):
        pass
    return None


def _pid_vivo(pid):
    """True/False se o processo existe; None se não dá para saber."""
    try:
        pid = int(pid)
    except (TypeError, ValueError):
        return None
    if pid <= 0:
        return None
    if os.name == "nt":
        try:
            import ctypes
            from ctypes import wintypes
            k = ctypes.WinDLL("kernel32", use_last_error=True)
            k.OpenProcess.restype = wintypes.HANDLE
            k.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
            k.GetExitCodeProcess.argtypes = (wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD))
            k.CloseHandle.argtypes = (wintypes.HANDLE,)
            h = k.OpenProcess(0x1000, False, pid)
            if not h:
                return ctypes.get_last_error() == 5   # acesso negado = o processo existe
            try:
                codigo = wintypes.DWORD()
                if not k.GetExitCodeProcess(h, ctypes.byref(codigo)):
                    return True
                return codigo.value == 259           # STILL_ACTIVE
            finally:
                k.CloseHandle(h)
        except (OSError, AttributeError):
            return None
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except OSError:
        return False


def _data(hora):
    import datetime
    try:
        return datetime.datetime.fromisoformat(hora)
    except (TypeError, ValueError):
        return None


def _hm(hora):
    d = _data(hora)
    return d.strftime("%H:%M") if d else "?"


def _quando(hora):
    """'15:30' se for hoje; '21/12 15:30' se for outro dia."""
    import datetime
    d = _data(hora)
    if not d:
        return "?"
    hoje = datetime.datetime.now().astimezone().date()
    return d.strftime("%H:%M") if d.date() == hoje else d.strftime("%d/%m %H:%M")


# ---- itens numerados da tarefa ----------------------------------------------------------------------------------
ITEM_LINHA = re.compile(r"^\s*(\d{1,3})[.)]\s+(\S.*)$")


def _arquivo_itens(pasta, ia):
    return Path(pasta) / PASTA_BSPA / f"itens-{ia}.json"


def _estado_item(valor):
    v = str(valor or "").strip().lower()
    if v in ("feito", "feita", "done", "ok", "concluido", "concluído", "pronto", "completed", "complete"):
        return "feito"
    if v in ("metade", "pela metade", "andamento", "em andamento", "parcial", "doing", "in_progress", "in progress",
             "started", "half"):
        return "metade"
    return "nao"


def _ler_itens(pasta, ia):
    """Itens marcados pela equipe, já normalizados; None se o arquivo não existe ou está quebrado."""
    import json
    arq = _arquivo_itens(pasta, ia)
    if not arq.exists():
        return None
    try:
        dados = json.loads(arq.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return None
    lista = dados.get("itens") if isinstance(dados, dict) else dados
    if not isinstance(lista, list):
        return None
    itens = []
    for i, it in enumerate(lista, 1):
        if not isinstance(it, dict):
            continue
        arquivos = it.get("arquivos") or it.get("files") or []
        if isinstance(arquivos, str):
            arquivos = [arquivos]
        texto_it = str(it.get("texto") or it.get("text") or "")
        novo = {"n": it.get("n", i), "texto": texto_it,
                      "estado": _estado_item(it.get("estado") or it.get("status")),
                      "arquivos": [str(a).replace("\\", "/").lstrip("./") if not str(a).startswith("../") else str(a)
                                   for a in arquivos if a]}
        if it.get("dificil") or it.get("difficult") or _ITEM_DIFICIL.search(texto_it):
            novo["dificil"] = True       # 5.7.5: tarefa difícil (ganha revisão do Claude se cair numa IA básica)
        itens.append(novo)
    return {"tarefa_id": dados.get("tarefa_id") if isinstance(dados, dict) else None, "itens": itens}


_ITEM_DIFICIL = re.compile(r"[\[(](dif[ií]cil|hard)[\])]", re.I)


def _itens_da_tarefa(tarefa):
    return [{"n": int(m.group(1)), "texto": m.group(2).strip()[:300], "estado": "nao", "arquivos": []}
            for m in (ITEM_LINHA.match(l) for l in tarefa.splitlines()) if m]


def _preparar_itens(pasta, ia, tid, tarefa_hash, itens):
    """Cria .bspa/itens-<equipe>.json com os itens numerados da tarefa. Se já existe para a MESMA tarefa (retomada),
    mantém o que a equipe marcou."""
    import json
    if not itens:
        return False
    atual = _ler_itens(pasta, ia)
    if atual and tid and str(atual.get("tarefa_id")) == str(tid) and atual["itens"]:
        return False
    arq = _arquivo_itens(pasta, ia)
    arq.parent.mkdir(parents=True, exist_ok=True)
    _gravar_atomico(arq, json.dumps({"equipe": ia, "tarefa_id": tid, "tarefa_hash": tarefa_hash, "itens": itens},
                                    ensure_ascii=False, indent=2) + "\n")     # 23/12 (A3)
    return True


def _texto_itens(ia):
    return (f"\n\nITENS E PAUSA (BSPA): mantenha o arquivo .bspa/itens-{ia}.json atualizado, item por item: ao começar "
            f"um item, estado \"metade\"; ao terminar, \"feito\"; em \"arquivos\", os arquivos que o item mexe. Formato: "
            f"{{\"itens\": [{{\"n\": 1, \"texto\": \"...\", \"estado\": \"nao|metade|feito\", \"arquivos\": "
            f"[\"pasta/arquivo\"]}}]}}. Se a tarefa não veio numerada, numere você os passos e crie o arquivo no "
            f"começo. Se aparecer o arquivo .bspa/pausa.json, termine só o item atual, marque e pare.")


def _resumo_itens(itens):
    feito = [it for it in itens if it["estado"] == "feito"]
    metade = [it for it in itens if it["estado"] == "metade"]
    nao = [it for it in itens if it["estado"] == "nao"]
    return feito, metade, nao


# ---- fotos automáticas ------------------------------------------------------------------------------------------
def _marcas_area(pasta, area, limite=20000):
    """{caminho relativo: (tamanho, data)} dos arquivos da área (None = a pasta toda), sem .bspa/."""
    pasta = Path(pasta)
    marcas, n = {}, 0
    for raiz, pastas, nomes in os.walk(pasta):
        pastas[:] = [d for d in pastas if d not in _VigiaCodigo.PULAR and d != PASTA_BSPA]
        for nome in nomes:
            if nome in _VigiaCodigo.PULAR_ARQ or nome.startswith(".coverage."):
                continue
            n += 1
            if n > limite:
                return marcas
            p = Path(raiz) / nome
            rel = p.relative_to(pasta).as_posix()
            if rel in (".bspa-tarefa-opencode.md", ".bspa-tarefa-agy.md") or (area is not None and not _na_area(rel, area)):
                continue
            try:
                st = p.stat()
            except OSError:
                continue
            marcas[rel] = (st.st_size, st.st_mtime_ns)
    return marcas


def _nome_seguro(texto):
    return re.sub(r"[^\w.-]", "_", str(texto or "sem-id"))[:60]


# ---- 5.8.0 (M4 da 10ª e 11ª auditorias): janela "kit rodando". O que o próprio kit roda (teste de pronto, lint,
# garantir, fim de uma equipe) pode criar ou mudar arquivos. Cada comando do kit marca .bspa/kit-rodando/<pid>-<n>.json
# (pid, hora, teto) e tira uma foto leve antes e depois; a diferença vai para o registro ('kit_artefato': 'mudou' = tudo
# o que mudou na janela; 'arquivos' = o que é artefato com certeza). Regra no fim de cada equipe (na dúvida, nem acusa
# nem esconde: o líder confere):
#   a) arquivo NOVO, fora de todas as áreas (e da área do líder), que não é código-fonte = artefato do kit: some da conta;
#   b) outra escrita fora da área que está na diferença do kit = dúvida: não desfaz, não acusa, sem Fable;
#      'fora_da_area_duvida' + uma linha no garantir e no tarefas;
#   c) contratos/, testes de pronto e definições, área do líder = como sempre, com ou sem janela;
#   d) o que o kit não viu mudar = como sempre (fora_da_area).
# Marca de processo morto ou mais velha que o teto é posta de lado na hora (.velho); a espera é curta e com aviso.
TETO_JANELA = {"pronto": 11 * 60, "lint": 6 * 60, "garantir": 30 * 60, "fim": 15 * 60}
ESPERA_JANELA_MAX = 120          # quanto o fim de uma equipe espera, no máximo, uma janela viva de outro processo
EXT_NAO_CODIGO = {".html", ".htm", ".xml", ".json", ".txt", ".log", ".sqlite", ".sqlite3", ".db", ".png", ".jpg",
                  ".jpeg", ".gif", ".svg", ".webp", ".bmp", ".css", ".csv", ".map", ".lcov", ".out", ".trace", ".zip"}
NOMES_CONFIG = {"package.json", "package-lock.json", "composer.json", "jsconfig.json", "deno.json", "vercel.json",
                "firebase.json", "app.json", "pyproject.toml", "requirements.txt", "pipfile", "dockerfile", "makefile"}
PASTAS_RELATORIO = ("report", "relatorio", "test-results", "testresults", "coverage", "htmlcov", "allure-",
                    "playwright-report", "junit", "screenshots", "test-output")
_SEQ_JANELA = [0]


def _pasta_janelas(pasta):
    return Path(pasta) / PASTA_BSPA / "kit-rodando"


def _teto_janela(origem):
    return TETO_JANELA.get(str(origem or "").split("-", 1)[0], 15 * 60)


def _artefato_aceito(rel, c=None, protegidos=()):
    """Regra (a): arquivo NOVO fora de todas as áreas (e da do líder e de contratos/), fora dos testes de pronto,
    que não é código-fonte (relatório, banco de teste, imagem, log, ou qualquer arquivo numa pasta de relatório)."""
    nome = rel.rsplit("/", 1)[-1].lower()
    partes = [x.lower() for x in rel.split("/")[:-1]]
    if nome in NOMES_CONFIG or nome.startswith((".env", "tsconfig")) or any(x in (".github", ".vscode") for x in partes):
        return False
    if any(_casa(rel, x) for x in protegidos):
        return False
    areas = list(((c or {}).get("areas") or {}).values()) + [[(c or {}).get("contratos") or "contratos/"]]
    if any(_na_area(rel, a) for a in areas if a):
        return False
    ext = os.path.splitext(nome)[1]
    return ext in EXT_NAO_CODIGO or any(x.startswith(PASTAS_RELATORIO) for x in partes)


class _JanelaKit:
    """with _JanelaKit(pasta, "garantir"): ... — marca "kit rodando" + foto antes/depois. Nunca derruba o comando e
    nunca fica aberta por exceção (finally); marca de processo morto as outras põem de lado."""

    def __init__(self, pasta, origem):
        self.pasta, self.origem, self.antes, self.marca = Path(pasta), origem, None, None

    def __enter__(self):
        try:
            if (self.pasta / PASTA_BSPA).is_dir():
                d = _pasta_janelas(self.pasta)
                d.mkdir(parents=True, exist_ok=True)
                _SEQ_JANELA[0] += 1
                self.marca = d / f"{os.getpid()}-{_SEQ_JANELA[0]}.json"
                self.marca.write_text(json.dumps({"pid": os.getpid(), "inicio": time.time(), "hora": _hora(),
                                                  "origem": self.origem, "teto": _teto_janela(self.origem)}),
                                      encoding="utf-8")
                self.antes = _marcas_area(self.pasta, None)
        except Exception as exc:
            _erro580(self.pasta, "janela_kit", exc)
        return self

    def __exit__(self, *_):
        try:
            if self.antes is not None:
                depois = _marcas_area(self.pasta, None)
                mudou = sorted({rel for rel, m in depois.items() if self.antes.get(rel) != m} |
                               {rel for rel in self.antes if rel not in depois})
                if mudou:
                    c = _contrato_ou_none(self.pasta)
                    try:
                        prot = [x for x in _mod580("bspa_pronto").protegidos(self.pasta)]
                    except Exception:
                        prot = []
                    arts = [rel for rel in mudou if rel not in self.antes and rel in depois and _artefato_aceito(rel, c, prot)]
                    _registrar(self.pasta, equipe="claude", ia="kit", evento="kit_artefato", origem=self.origem,
                               pid=os.getpid(), arquivos=arts[:500], mudou=mudou[:2000],
                               detalhe=", ".join(mudou[:20])[:300])
                    if arts:
                        _gravar_artefatos(self.pasta, arts, self.origem)
        except Exception as exc:
            _erro580(self.pasta, "janela_kit", exc)
        finally:
            if self.marca is not None:
                try:
                    self.marca.unlink()
                except OSError:
                    pass
        return False


def _gravar_artefatos(pasta, novos, origem):
    """Cópia legível da lista (a fonte de verdade é o evento 'kit_artefato' do registro)."""
    arq = Path(pasta) / PASTA_BSPA / "kit-artefatos.json"
    try:
        dados = json.loads(arq.read_text(encoding="utf-8")) if arq.is_file() else {}
    except (OSError, ValueError):
        dados = {}
    lista = [x for x in (dados.get("artefatos") or []) if isinstance(x, dict)]
    lista += [{"caminho": r, "hora": _hora(), "origem": origem} for r in novos]
    _gravar_atomico(arq, json.dumps({"artefatos": lista[-2000:]}, ensure_ascii=False, indent=1) + "\n")


def _janelas_abertas(pasta):
    """Janelas vivas de OUTROS processos [(marca, dados)]; a de processo morto ou que passou do teto vai para
    <marca>.velho (posta de lado, nada se perde) e não segura ninguém."""
    d = _pasta_janelas(pasta)
    vivas = []
    for m in (sorted(d.glob("*.json")) if d.is_dir() else []):
        try:
            dados = json.loads(m.read_text(encoding="utf-8"))
            if not isinstance(dados, dict):
                raise ValueError
        except (OSError, ValueError):
            dados = {}
        pid = dados.get("pid") or (m.name.split("-", 1)[0] if m.name.split("-", 1)[0].isdigit() else None)
        if str(pid) == str(os.getpid()):
            continue
        try:
            ini = float(dados.get("inicio") or m.stat().st_mtime)
        except (OSError, ValueError, TypeError):
            ini = 0.0
        teto = float(dados.get("teto") or _teto_janela(dados.get("origem")))
        if _pid_vivo(pid) is False or time.time() - ini > teto:
            try:
                os.replace(m, m.with_name(m.name + ".velho"))
            except OSError:
                pass
            continue
        vivas.append((m, dict(dados, pid=pid, inicio=ini, teto=teto)))
    return vivas


def _esperar_janelas_kit(pasta, espera_max=ESPERA_JANELA_MAX):
    """Espera (curta, com aviso) as janelas vivas de outro processo do kit fecharem. Devolve as que continuam
    abertas (o chamador trata o que mudou fora da área como dúvida)."""
    fim, avisou = time.time() + espera_max, False
    while True:
        vivas = _janelas_abertas(pasta)
        if not vivas or time.time() >= fim:
            return vivas
        if not avisou:
            _, dd = vivas[0]
            _linha("cinza", "·", tr(f"Esperando o kit terminar {dd.get('origem')} (PID {dd.get('pid')}) antes de conferir a "
                                    f"área (até {int(espera_max)} s)...",
                                    f"Waiting for the kit to finish {dd.get('origem')} (PID {dd.get('pid')}) before checking "
                                    f"the area (up to {int(espera_max)} s)..."))
            avisou = True
        time.sleep(0.3)


def _janelas_kit(pasta, desde=""):
    """(artefatos, {arquivo: origem}) das janelas do kit fechadas desde a hora dada."""
    arts, mudou = set(), {}
    for l in _ler_registro(pasta):
        if l.get("evento") == "kit_artefato" and str(l.get("hora", "")) >= str(desde or ""):
            arts.update(_rel_norm(x) for x in l.get("arquivos") or [])
            for x in l.get("mudou") or l.get("arquivos") or []:
                mudou.setdefault(_rel_norm(x), str(l.get("origem") or "kit"))
    return arts, mudou


def _depois_da_janela(pasta, item, abertas):
    """B2 (12ª): com janela do kit ainda viva, só é dúvida o que mudou DEPOIS de a janela mais antiga abrir."""
    if not abertas:
        return False
    inicio = min(float(dd.get("inicio") or 0) for _, dd in abertas)
    try:
        return (Path(pasta) / _rel_item(item)).stat().st_mtime >= inicio - 1
    except OSError:
        return False                       # apagado: não dá para saber quando; como sempre


def _rel_item(item):
    """'rel', 'rel (novo)', 'rel (apagado)' do mudados_fora -> rel."""
    return re.sub(r" \((?:novo|new|apagado|deleted)\)$", "", str(item))


class _Fotos:
    """Foto automática a cada poucos minutos: quais arquivos da área mudaram desde o começo da tarefa e como estão os
    itens. Gravada em .bspa/fotos/<equipe>-<tarefa>-<hora>.json, sem depender da IA escrever nada."""
    GUARDAR = 20

    def __init__(self, pasta, ia, tid, sessao, area, intervalo):
        import time
        self.pasta, self.ia, self.tid, self.sessao, self.area = Path(pasta), ia, tid, sessao, area
        self.intervalo = max(1.0, float(intervalo))
        self.inicio = _marcas_area(pasta, area)
        self.ultima = time.time()
        self.prefixo = f"{ia}-{_nome_seguro(tid or sessao)}-"

    def mudados(self):
        agora = _marcas_area(self.pasta, self.area)
        lista = []
        for rel, marca in agora.items():
            if rel not in self.inicio:
                lista.append({"arquivo": rel, "estado": "novo", "tamanho": marca[0]})
            elif marca != self.inicio[rel]:
                lista.append({"arquivo": rel, "estado": "mudou", "tamanho": marca[0]})
        lista += [{"arquivo": rel, "estado": "apagado", "tamanho": 0} for rel in self.inicio if rel not in agora]
        return lista

    def talvez(self):
        import time
        if time.time() - self.ultima >= self.intervalo:
            self.gravar()

    def gravar(self, final=False):
        import datetime
        import json
        import time
        self.ultima = time.time()
        pasta_fotos = self.pasta / PASTA_BSPA / "fotos"
        try:
            pasta_fotos.mkdir(parents=True, exist_ok=True)
            itens = _ler_itens(self.pasta, self.ia)
            foto = {"hora": _hora(), "equipe": self.ia, "tarefa_id": self.tid, "sessao": self.sessao,
                    "final": final, "area": self.area, "mudados": self.mudados(),
                    "itens": (itens or {}).get("itens")}
            nome = self.prefixo + datetime.datetime.now().strftime("%Y%m%d-%H%M%S") + ".json"
            (pasta_fotos / nome).write_text(json.dumps(foto, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
            velhas = sorted(pasta_fotos.glob(self.prefixo + "*.json"))
            for v in velhas[:-self.GUARDAR]:
                v.unlink(missing_ok=True)
        except OSError:
            pass


def _ultima_foto(pasta, ia, tid_ou_sessao):
    import json
    fotos = sorted((Path(pasta) / PASTA_BSPA / "fotos").glob(f"{ia}-{_nome_seguro(tid_ou_sessao)}-*.json"))
    for f in reversed(fotos):
        try:
            return json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
    return None


def _foto_geral(pasta, contrato, linhas):
    """Foto de TODAS as equipes (pausa do líder): arquivos de cada área mudados desde a primeira tarefa da equipe."""
    import datetime
    import json
    equipes = {}
    for eq, area in ((contrato or {}).get("areas") or {}).items():
        inicio = next((l.get("hora") for l in linhas if l.get("equipe") == eq and l.get("evento") in ("reservou", "comecou")), None)
        desde = _data(inicio)
        mudados = []
        for rel, (tam, mt) in _marcas_area(pasta, area).items():
            if desde is None or mt / 1e9 >= desde.timestamp():
                mudados.append(rel)
        itens = _ler_itens(pasta, eq)
        equipes[eq] = {"area": area, "desde": inicio, "mudados": sorted(mudados)[:500],
                       "itens": (itens or {}).get("itens")}
    pasta_fotos = Path(pasta) / PASTA_BSPA / "fotos"
    pasta_fotos.mkdir(parents=True, exist_ok=True)
    arq = pasta_fotos / ("geral-" + datetime.datetime.now().strftime("%Y%m%d-%H%M%S") + ".json")
    arq.write_text(json.dumps({"hora": _hora(), "equipes": equipes}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return arq


# ---- pausa do líder ---------------------------------------------------------------------------------------------
def _arquivo_pausa(pasta):
    return Path(pasta) / PASTA_BSPA / "pausa.json"


def _ler_pausa(pasta):
    import json
    arq = _arquivo_pausa(pasta)
    if not arq.exists():
        return None
    try:
        return json.loads(arq.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"desde": "?", "motivo": "pausa"}


def _tirar_pausa(pasta, motivo):
    if not _arquivo_pausa(pasta).exists():
        return False
    _arquivo_pausa(pasta).unlink(missing_ok=True)
    _registrar(pasta, equipe="claude", ia="Claude", evento="retomado", detalhe=motivo)
    return True


# ---- análise do registro (base de retomar e dividir) -------------------------------------------------------------
def _analisar(pasta, silencio_seg=None):
    """Uma entrada por tarefa (id ou sessão): equipe, estado (feita, andamento, parada), motivo, volta, parado há."""
    linhas = _ler_registro(pasta)
    boot = _hora_boot()
    tarefas = {}
    for l in linhas:
        ev = l.get("evento")
        if ev not in ("reservou", "comecou", "vivo", "barrado", "fora_da_area", "aviso", "feita", "liberada", "pausa_vista"):
            continue
        chave = str(l.get("tarefa_id") or l.get("sessao") or "")
        if not chave:
            continue
        t = tarefas.get(chave)
        if ev in ("reservou", "comecou") or t is None:
            t = tarefas[chave] = {"chave": chave, "tarefa_id": l.get("tarefa_id"), "equipe": l.get("equipe", ""),
                                  "sessao": l.get("sessao"), "inicio": l.get("hora"), "sinal": l.get("hora"),
                                  "pid": l.get("pid"), "limite": l.get("silencio_seg"), "estado": "andamento",
                                  "motivo": "", "volta": None, "aviso": None, "fim": None, "papel": l.get("papel"),
                                  "contrato_versao": l.get("contrato_versao"), "titulo": l.get("detalhe", "")}
        if ev in ("reservou", "comecou", "vivo", "barrado", "fora_da_area", "aviso", "pausa_vista"):
            t["sinal"] = l.get("hora")
        if ev == "aviso":
            t["aviso"] = {"motivo": l.get("motivo"), "volta": l.get("volta"), "texto": l.get("detalhe", "")}
        elif ev == "feita":
            t.update(estado="feita", fim=l.get("hora"))
        elif ev == "liberada":
            det = str(l.get("detalhe", ""))
            motivo = l.get("motivo") or ("sem sinal" if "sem sinal" in det else "teto" if "teto" in det else
                                         "pausa" if "pausa" in det else "caiu")
            t.update(estado="parada", motivo=motivo, volta=l.get("volta"), fim=l.get("hora"))
    for t in tarefas.values():
        ref = t["fim"] or t["sinal"]
        t["parado_seg"] = _segundos_desde(ref)
        if t["estado"] != "andamento":
            continue
        sinal = _data(t["sinal"])
        vivo = _pid_vivo(t["pid"]) if t["pid"] else None
        if boot and sinal and boot > sinal:
            t.update(estado="parada", motivo="energia")
        elif vivo is False:
            av = t["aviso"] or {}
            t.update(estado="parada", motivo=av.get("motivo") or "caiu", volta=av.get("volta"))
        else:
            limite = silencio_seg or t["limite"] or SILENCIO_PADRAO * 60
            if t["parado_seg"] is None or t["parado_seg"] > limite:
                av = t["aviso"] or {}
                t.update(estado="parada", motivo=av.get("motivo") or "sem sinal", volta=av.get("volta"))
    return list(tarefas.values()), linhas, boot


def _outras_equipes(contrato, de):
    """As outras equipes do contrato; 5.7.1: só as da metodologia do contrato (trabalho nunca vai para IA fora dela)."""
    ias = _ias_do_metodo((contrato or {}).get("metodo"))
    return [eq for eq in ((contrato or {}).get("areas") or {}) if eq != de and (ias is None or eq in ias)]


def _tarefa_passada(linhas, t, tarefas):
    """Se a tarefa parada (ou interrompida pela substituição) foi dividida/passada a outras equipes depois do início dela,
    devolve {versao, motivo, destinos:[(equipe, estado)]}; senão None."""
    if t["estado"] == "feita":
        return None
    eq, tid = t["equipe"], t.get("tarefa_id")
    ini = t.get("inicio") or ""
    achado = None
    for l in linhas:
        if l.get("evento") != "dividiu" or l.get("de") != eq:
            continue
        if l.get("tarefa_id") is not None and tid is not None and str(l.get("tarefa_id")) != str(tid):
            continue
        if ini and (l.get("hora") or "") < ini:
            continue
        achado = l
    if not achado:
        return None
    novas = achado.get("novas_tarefas") or {d: f"{tid or 'divisao'}-{d}" for d in (achado.get("afeta") or [])}
    destinos = []
    for d, nid in novas.items():
        st = next((x["estado"] for x in reversed(tarefas) if x["equipe"] == d and str(x.get("tarefa_id")) == str(nid)), None)
        destinos.append((d, st or "andamento"))
    det = achado.get("detalhe") or ""
    motivo = det[det.find("(") + 1:det.find(")")] if "(" in det and ")" in det else tr("dividida", "split")
    return {"versao": achado.get("contrato_versao"), "motivo": motivo, "destinos": destinos}


def _proximo_passo(t, contrato, itens):
    eq, tid = t["equipe"], t.get("tarefa_id") or "N"
    metade = [str(it["n"]) for it in (itens or []) if it["estado"] == "metade"]
    testar = tr(f" Comece testando o item pela metade ({', '.join(metade)}).", f" Start by testing the half-done item ({', '.join(metade)}).") if metade else ""
    relancar = f"python bspa.py equipe --ia {eq} --pasta . --tarefa @<tarefa> --tarefa-id {tid}"
    if t["estado"] == "feita":
        return tr("nada: entra na revisão final do líder.", "nothing: goes to the leader's final review.")
    if t["estado"] == "andamento":
        return tr("aguardar (a equipe está trabalhando).", "wait (the team is working).")
    if t.get("papel") == "interino":
        return tr("o líder volta e decide; ou relançar o interino: python bspa.py lider interino --pasta .",
                  "the leader comes back and decides; or relaunch the acting leader: python bspa.py lider interino --pasta .")
    m = t["motivo"]
    if m == "pausa":
        return tr("retoma quando a cota do líder voltar (ou: python bspa.py retomar --continuar).",
                  "resumes when the leader's quota is back (or: python bspa.py retomar --continuar).")
    if m == "cota":
        falta = -(_segundos_desde(t["volta"]) or 0) / 60 if t.get("volta") else None
        if falta is not None and falta <= ESPERAR_MIN:
            return tr(f"esperar a cota (volta às {_quando(t['volta'])}, em {max(0, falta):.0f} min) e relançar: {relancar}.{testar}",
                      f"wait for the quota (back at {_quando(t['volta'])}, in {max(0, falta):.0f} min) and relaunch: {relancar}.{testar}")
        para = ",".join(_outras_equipes(contrato, eq)) or "claude"
        return tr(f"dividir o que falta entre as outras: python bspa.py dividir --pasta . --de {eq} --para {para}",
                  f"split what is left among the others: python bspa.py dividir --pasta . --de {eq} --para {para}")
    if m == "internet":
        return tr(f"conferir a internet e relançar: {relancar}.{testar}", f"check the internet and relaunch: {relancar}.{testar}")
    if m == "incompleta":
        arq = f".bspa/tarefas/{eq}-{_nome_seguro(tid)}.md"
        rel = f"python bspa.py equipe --ia {eq} --pasta . --tarefa @{arq} --tarefa-id {tid}"
        para = ",".join(_outras_equipes(contrato, eq)) or "claude"
        return tr(f"relançar a mesma tarefa só com o que falta ({rel}) ou dividir o que falta: "
                  f"python bspa.py dividir --pasta . --de {eq} --para {para}.{testar}",
                  f"relaunch the same task with only what is left ({rel}) or split what is left: "
                  f"python bspa.py dividir --pasta . --de {eq} --para {para}.{testar}")
    if m == "pronto_falhou":
        return tr(f"relançar a mesma tarefa: a equipe recebe só o que falhou (.bspa/devolucoes/{_nome_seguro(tid)}.md): {relancar}",
                  f"relaunch the same task: the team gets only what failed (.bspa/devolucoes/{_nome_seguro(tid)}.md): {relancar}")
    if m == "teto":
        return tr(f"o líder decide: aumentar o teto (--teto-min) e relançar, ou dividir.{testar}",
                  f"the leader decides: raise the cap (--teto-min) and relaunch, or split.{testar}")
    dica = tr(" (Codex: dá para tentar aproveitar a conversa com 'codex exec resume --last'.)",
              " (Codex: you can try to reuse the conversation with 'codex exec resume --last'.)") if eq == "codex" else ""
    return tr(f"relançar a mesma tarefa: {relancar}.{testar}{dica}", f"relaunch the same task: {relancar}.{testar}{dica}")


def _cota_do_escritorio(porta=None, conta=None):
    """Cota do líder lida no escritório (127.0.0.1:4747/api/snapshot, contas do Claude com a janela de 5 h e a da
    semana, que o Claude Code manda à statusline em rate_limits). Devolve (porcentagem, volta ISO, janela, conta) ou None."""
    import datetime
    import json
    import urllib.request
    porta = porta or int(os.environ.get("HABBLAUD_PORT", "4747"))
    # 5.7.2 (N3/N9): só a conta desta sessão (id = pasta de configuração da instância). Sem ela, o valor não é usado.
    conta = conta or _conta_claude()
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{porta}/api/snapshot", timeout=3) as r:
            snap = json.loads(r.read().decode("utf-8"))
    except (OSError, ValueError):
        return None
    melhores = []
    for a in snap.get("accounts") or []:
        if (a.get("provider") or "claude") != "claude":
            continue
        if conta not in (a.get("id"), a.get("name"), a.get("short")):
            continue
        uso = a.get("usage") or {}
        lida = _iso_de_segundos(uso["fetchedAt"] / 1000.0) if isinstance(uso.get("fetchedAt"), (int, float)) else None
        for chave, janela in (("fiveHour", "5h"), ("sevenDay", "semana")):
            w = uso.get(chave) or {}
            # 5.7.1: janela sem data de renovar não vale (o escritório guardava "0%" sem data: parecia cota livre).
            if isinstance(w.get("utilization"), (int, float)) and w.get("resetsAt"):
                volta = datetime.datetime.fromtimestamp(float(w["resetsAt"]) / 1000).astimezone().isoformat(timespec="seconds")
                if (_segundos_desde(volta) or -1) >= 0:
                    continue                  # a janela já renovou: o número é velho
                melhores.append((float(w["utilization"]), 1 if janela == "semana" else 0, volta, janela,
                                 a.get("name") or a.get("id"), a.get("sessions") or 0, lida))
    if not melhores:
        return None
    # As duas janelas da mesma conta (5 h e semana); vale a mais cheia; empate: a da semana.
    pct, _, volta, janela, nome, _, lida = max(melhores, key=lambda m: (m[0], m[1]))
    janelas = [{"pct": m[0], "janela": m[3], "volta": m[2]} for m in melhores]
    return pct, volta, janela, nome, lida, janelas


def _leitura_lider(porta=None, conta=None):
    """5.7.1: a cota do líder (Claude) para a pausa de 85/90% e a volta: só leitura ATUAL (medidor do BSPA ou
    escritório com data de renovar e lida há pouco). Devolve (pct, volta, janela, fonte) ou None (desconhecida/velha)."""
    if conta:
        lido = _cota_do_escritorio(porta, conta)
        idade = _idade_min(lido[4]) if lido else None
        if not lido or idade is None or idade > LEITURA_VELHA_MIN:
            return None
        return lido[0], lido[1], lido[2], tr(f"escritório (conta {lido[3]})", f"office (account {lido[3]})")
    m = _cota_claude(True, porta)
    if m["pct"] is None or m.get("velha"):
        return None
    return m["pct"], m["volta"], m["janela"], m["fonte"]


def _ler_volta(texto):
    """--volta HH:MM, 'AAAA-MM-DD HH:MM' ou ISO -> ISO (hoje ou amanhã se a hora já passou)."""
    import datetime
    if not texto:
        return None
    texto = texto.strip()
    agora = datetime.datetime.now().astimezone()
    try:
        d = datetime.datetime.fromisoformat(texto.replace(" ", "T"))
        if d.tzinfo is None:
            d = d.astimezone()
        return d.isoformat(timespec="seconds")
    except ValueError:
        pass
    m = re.fullmatch(r"(\d{1,2})[:h](\d{2})", texto)
    if not m:
        raise ValueError(tr("--volta: use HH:MM ou 'AAAA-MM-DD HH:MM'.", "--volta: use HH:MM or 'YYYY-MM-DD HH:MM'."))
    d = agora.replace(hour=int(m.group(1)), minute=int(m.group(2)), second=0, microsecond=0)
    if d <= agora:
        d += datetime.timedelta(days=1)
    return d.isoformat(timespec="seconds")


# ---- retomar ----------------------------------------------------------------------------------------------------
def resume_run(args):
    import json
    pasta = Path(args.pasta).resolve()
    if not (pasta / PASTA_BSPA).is_dir():
        print(tr("BSPA: sem .bspa nesta pasta (nada a retomar).", "BSPA: no .bspa in this folder (nothing to resume)."))
        return 0
    contrato = _ler_contrato(pasta)
    pausa = _ler_pausa(pasta)
    if pausa and args.continuar:
        _tirar_pausa(pasta, tr("retomado pelo programador", "resumed by the programmer"))
        print(tr("Pausa encerrada: o projeto continua. Tarefas novas podem ser lançadas.",
                 "Pause ended: the project goes on. New tasks can be launched."))
        pausa = None
    elif pausa and not args.checar:
        volta = pausa.get("volta")
        passou = _segundos_desde(volta) if volta else None
        leitura = _leitura_lider(pausa.get("porta")) if pausa.get("fonte") in ("escritorio", "medidor") else None
        aviso = int(((contrato or {}).get("lider_cota") or COTA_LIDER).get("aviso", 85))
        if (passou is not None and passou >= 0) or (leitura and leitura[0] < aviso):
            _tirar_pausa(pasta, tr("cota do líder voltou", "leader quota is back"))
            print(tr("A cota do líder voltou: pausa encerrada, o projeto continua.", "The leader's quota is back: pause ended, the project goes on."))
            pausa = None
    tarefas, linhas, boot = _analisar(pasta, args.silencio * 60 if args.silencio else None)
    paradas = [t for t in tarefas if t["estado"] == "parada"]
    # Só a última tarefa de cada equipe conta como "parada agora" (uma relançada depois já cobre a anterior).
    ultima = {}
    for t in tarefas:
        ultima[t["equipe"]] = t
    paradas = [t for t in paradas if ultima.get(t["equipe"]) is t]
    # Tarefa já passada adiante (dividir/substituir) só conta se quem assumiu ainda não terminou.
    paradas = [t for t in paradas if not (lambda p: p and all(st == "feita" for _, st in p["destinos"]))(_tarefa_passada(linhas, t, tarefas))]
    # Alertas de cota das últimas 6 h (o último de cada IA).
    ult_alerta = {}
    for a in _ler_alertas(pasta, 200):
        if (_segundos_desde(a.get("hora")) or 1e9) < 6 * 3600:
            ult_alerta[a.get("ia")] = a
    # 5.7.3: a mesma regra do cotas: zerada = fora da divisão (0%); o Claude é o líder (pausa do líder, nunca substituir).
    alertas_txt = [f"{a['ia']} {a.get('pct', '?'):g}% (" + (
        tr("fora da divisão, 0% do trabalho", "out of the split, 0% of the work") if "FORA da divisão" in str(a.get("mensagem"))
        or "OUT of the split" in str(a.get("mensagem")) else
        tr("líder: vale a pausa do líder", "leader: the leader's pause applies") if a.get("ia") == "claude" and a.get("nivel") == "maximo" else
        tr("quase no máximo", "almost max") if a.get("nivel") == "maximo" else tr("atenção", "heads-up")) + ")"
        for a in ult_alerta.values()]
    fable = _ler_fable(pasta)
    fable_txt = None
    if fable.get("ativo"):
        fable_txt = tr(f"FABLE COORDENANDO desde {_quando(fable.get('desde'))} ({fable.get('motivo', '')}): o Opus não lança "
                       f"tarefas; espere (python bspa.py fable esperar --pasta .)",
                       f"FABLE COORDINATING since {_quando(fable.get('desde'))} ({fable.get('motivo', '')}): Opus launches "
                       f"no task; wait (python bspa.py fable esperar --pasta .)")
    elif fable.get("orientacao_lida") is False:
        fable_txt = tr(f"o Fable devolveu: leia .bspa/{ORIENTACAO_FABLE} e rode python bspa.py fable lida --pasta .",
                       f"Fable handed back: read .bspa/{ORIENTACAO_FABLE} and run python bspa.py fable lida --pasta .")
    if args.checar:
        partes = [fable_txt] if fable_txt else []
        if alertas_txt:
            partes.append(tr("alertas de cota: ", "quota alerts: ") + ", ".join(alertas_txt))
        if pausa:
            partes.append(tr(f"PROJETO PAUSADO desde {_quando(pausa.get('desde'))} ({pausa.get('motivo', '')}"
                             + (f", volta {_quando(pausa.get('volta'))}" if pausa.get("volta") else "") + ")",
                             f"PROJECT PAUSED since {_quando(pausa.get('desde'))} ({pausa.get('motivo', '')}"
                             + (f", back {_quando(pausa.get('volta'))}" if pausa.get("volta") else "") + ")"))
        for t in paradas:
            volta = tr(f", volta {_quando(t['volta'])}", f", back {_quando(t['volta'])}") if t.get("volta") else ""
            partes.append(f"{t['equipe']} {t.get('tarefa_id') or '-'} ({_motivo_txt(t['motivo'])}{volta})")
        if not partes:
            print(tr("BSPA retomar: nada parado.", "BSPA resume: nothing stopped."))
        else:
            print(tr("BSPA retomar: ", "BSPA resume: ") + "; ".join(partes) +
                  tr(". Detalhes: python bspa.py retomar --pasta .", ". Details: python bspa.py retomar --pasta ."))
        return 0
    print(tr(f"BSPA · retomar · {pasta}", f"BSPA · resume · {pasta}"))
    lider = pasta / PASTA_BSPA / "lider.md"
    if lider.exists():
        idade = _segundos_desde(_hora_arquivo(lider)) or 0
        print(tr(f"Líder: .bspa/lider.md atualizado há {idade / 60:.0f} min (leia primeiro).",
                 f"Leader: .bspa/lider.md updated {idade / 60:.0f} min ago (read it first)."))
    else:
        print(tr("Líder: sem .bspa/lider.md (crie com: python bspa.py lider atualizar --pasta .).",
                 "Leader: no .bspa/lider.md (create it: python bspa.py lider atualizar --pasta .)."))
    if contrato:
        print(tr(f"Contrato v{contrato.get('versao', 1)} | líder interino: {contrato.get('lider_interino')} | modo: {contrato.get('categoria', 'G')}",
                 f"Contract v{contrato.get('versao', 1)} | acting leader: {contrato.get('lider_interino')} | mode: {contrato.get('categoria', 'G')}"))
    if fable_txt:
        print("Fable: " + fable_txt)
    if boot:
        print(tr(f"Computador ligado em {_quando(boot.isoformat())}.", f"Computer started at {_quando(boot.isoformat())}."))
    if pausa:
        janela = pausa.get("janela")
        print(tr(f"PROJETO PAUSADO desde {_quando(pausa.get('desde'))}: {pausa.get('motivo', '')}. Nenhuma tarefa nova.",
                 f"PROJECT PAUSED since {_quando(pausa.get('desde'))}: {pausa.get('motivo', '')}. No new task."))
        if pausa.get("volta"):
            print(tr(f"  Cota volta {_quando(pausa['volta'])} (janela {janela or '?'}). Para esperar sozinho: python bspa.py aguardar-cota --pasta .",
                     f"  Quota back {_quando(pausa['volta'])} (window {janela or '?'}). To wait by itself: python bspa.py aguardar-cota --pasta ."))
        print(tr("  Continuar já: python bspa.py retomar --pasta . --continuar", "  Go on now: python bspa.py retomar --pasta . --continuar"))
    if alertas_txt:
        print(tr("Alertas de cota (últimas 6 h): ", "Quota alerts (last 6 h): ") + ", ".join(alertas_txt) +
              tr(". Veja: python bspa.py cotas --pasta .", ". See: python bspa.py cotas --pasta ."))
    passagens = _ler_passagens(pasta)
    if passagens:      # 5.7.5: a cadeia de passagens por cota, para o Opus acompanhar quem está com o quê
        print(tr("Passagens por cota (o Opus decidiu; cada uma com pacote): ", "Quota handoffs (Opus decided; each with a package): ")
              + "; ".join(f"{' -> '.join(p.get('cadeia') or [p.get('de'), p.get('para')])} (v{p.get('versao')}, {p.get('pacote')})"
                          for p in passagens[-4:]))
    hist = _historico_interno(pasta)
    if hist:           # 5.7.6: o histórico do que foi feito em silêncio (detalhes em .bspa/registro.jsonl e avisos.jsonl)
        print(tr("Histórico interno (em silêncio): ", "Internal history (silent): ") + hist)
    if not tarefas:
        print(tr("Nenhuma tarefa no registro (.bspa/registro.jsonl).", "No task in the log (.bspa/registro.jsonl)."))
        return 0
    por_equipe = {}
    for t in tarefas:
        por_equipe.setdefault(t["equipe"], []).append(t)
    estado_pronto = {k: v.get("pronto") for k, v in _estado_tarefas(linhas).items() if v.get("pronto")}   # 5.8.0
    rotulo = {"feita": tr("FEITA", "DONE"), "andamento": tr("EM ANDAMENTO", "RUNNING"), "parada": tr("PARADA", "STOPPED")}
    for eq, lista in por_equipe.items():
        print()
        print(tr(f"Equipe {eq}", f"Team {eq}"))
        for t in lista[-5:]:
            passada = _tarefa_passada(linhas, t, tarefas)
            if passada:
                print(tr(f"  Tarefa {t.get('tarefa_id') or '-'}: PASSADA ADIANTE ({passada['motivo']}, contrato v{passada['versao']}) · "
                         + "; ".join(f"{eq}: {rotulo[st]}" for eq, st in passada["destinos"]),
                         f"  Task {t.get('tarefa_id') or '-'}: HANDED OVER ({passada['motivo']}, contract v{passada['versao']}) · "
                         + "; ".join(f"{eq}: {rotulo[st]}" for eq, st in passada["destinos"])))
                continue
            extra = ""
            if t["estado"] == "parada":
                extra = " · " + tr("motivo: ", "reason: ") + _motivo_txt(t["motivo"])
                if t.get("volta"):
                    extra += tr(f" (volta {_quando(t['volta'])})", f" (back {_quando(t['volta'])})")
            if t["estado"] != "feita" and t.get("parado_seg") is not None:
                extra += tr(f" · parada há {t['parado_seg'] / 60:.0f} min", f" · stopped {t['parado_seg'] / 60:.0f} min ago") \
                    if t["estado"] == "parada" else tr(f" · sinal há {t['parado_seg'] / 60:.0f} min", f" · sign {t['parado_seg'] / 60:.0f} min ago")
            papel = tr(" (líder interino)", " (acting leader)") if t.get("papel") == "interino" else ""
            if t.get("tarefa_id") is not None and str(t.get("tarefa_id")) in estado_pronto:
                extra += _pronto_txt(estado_pronto[str(t.get("tarefa_id"))], True).replace(" | ", " · ")
            print(tr(f"  Tarefa {t.get('tarefa_id') or '-'}{papel}: {rotulo[t['estado']]}{extra}",
                     f"  Task {t.get('tarefa_id') or '-'}{papel}: {rotulo[t['estado']]}{extra}"))
        # 5.7.3 (M1): o interino roda como a mesma IA de uma equipe: mostra o detalhe da última tarefa da equipe E da
        # última do interino, para o que falta da equipe nunca sumir depois do interino.
        proprias = [x for x in lista if x.get("papel") != "interino"]
        interinas = [x for x in lista if x.get("papel") == "interino"]
        alvos = [x for x in ((proprias[-1] if proprias else None), (interinas[-1] if interinas else None)) if x]
        for t in alvos:
            if len(alvos) > 1:
                papel_t = tr(" (líder interino)", " (acting leader)") if t.get("papel") == "interino" else ""
                print(tr(f"  Detalhe da tarefa {t.get('tarefa_id') or '-'}{papel_t}:",
                         f"  Details of task {t.get('tarefa_id') or '-'}{papel_t}:"))
            passada = _tarefa_passada(linhas, t, tarefas)
            if passada:
                todas = all(st == "feita" for _, st in passada["destinos"])
                print(tr("    próximo: ", "    next: ") + (tr("nada: quem assumiu terminou; entra na revisão final do líder.",
                                                              "nothing: whoever took over finished; goes to the leader's final review.")
                      if todas else tr("acompanhar quem assumiu (veja as equipes abaixo).", "follow whoever took over (see the teams below).")))
                continue
            chave = "interino" if t.get("papel") == "interino" else eq
            dados = _ler_itens(pasta, chave)
            itens = dados["itens"] if dados and (not dados.get("tarefa_id") or str(dados.get("tarefa_id")) == str(t.get("tarefa_id"))) else None
            if itens:
                feito, metade, nao = _resumo_itens(itens)
                fmt = lambda xs: ", ".join(str(i["n"]) + (f" ({', '.join(i['arquivos'][:3])})" if i["arquivos"] else "") for i in xs) or "-"
                print(tr(f"    feito: {fmt(feito)} | pela metade: {fmt(metade)} | não começado: {fmt(nao)}",
                         f"    done: {fmt(feito)} | half-done: {fmt(metade)} | not started: {fmt(nao)}"))
            elif t["estado"] != "feita":
                print(tr(f"    itens: não marcados (sem .bspa/itens-{chave}.json para esta tarefa); veja a foto.",
                         f"    items: not marked (no .bspa/itens-{chave}.json for this task); see the snapshot."))
            foto = _ultima_foto(pasta, eq, t.get("tarefa_id") or t.get("sessao"))
            if foto and t["estado"] != "feita":
                mud = [m["arquivo"] + ("" if m["estado"] == "mudou" else f" ({m['estado']})") for m in foto.get("mudados") or []]
                print(tr(f"    foto de {_hm(foto.get('hora'))}: ", f"    snapshot at {_hm(foto.get('hora'))}: ") +
                      (", ".join(mud[:12]) + (" ..." if len(mud) > 12 else "") if mud else tr("nada mudou ainda", "nothing changed yet")))
            print(tr("    próximo: ", "    next: ") + _proximo_passo(t, contrato, itens))
    print()
    print(tr("Limite honesto: o que está gravado em arquivo não se perde; o raciocínio que a IA não gravou se perde.",
             "Honest limit: what is saved in files is not lost; the reasoning the AI did not save is lost."))
    return 0


def _pasta_propria_da_ia(p):
    """Pastas de trabalho das IAs e a temporária do sistema: rascunho delas, nunca conta como invasão."""
    import tempfile
    casa = Path.home()
    raizes = [casa / ".gemini", casa / ".codex", casa / ".antigravity", casa / ".config" / "opencode",
              casa / ".local" / "share" / "opencode", casa / ".local" / "state" / "opencode", Path(tempfile.gettempdir())]
    alvo = os.path.normcase(os.path.normpath(str(p)))
    for r in raizes:
        base = os.path.normcase(os.path.normpath(str(r)))
        if alvo == base or alvo.startswith(base + os.sep):
            return True
    return False


def _hora_arquivo(p):
    import datetime
    try:
        return datetime.datetime.fromtimestamp(p.stat().st_mtime).astimezone().isoformat(timespec="seconds")
    except OSError:
        return None


# ---- contrato: mudar (usado por 'contrato mudar' e por 'dividir') -----------------------------------------------
def _mudar_contrato(pasta, c, nota, afeta, evento="contrato_mudou", **extra):
    c["versao"] = int(c.get("versao") or 1) + 1
    c["historico"].append({"versao": c["versao"], "data": _hoje(), "mudou": " ".join(nota.split()), "afeta": afeta})
    _gravar_contrato(pasta, c)
    _registrar(pasta, equipe="claude", ia="Claude", evento=evento, contrato_versao=c["versao"],
               detalhe=" ".join(nota.split()), afeta=afeta, **extra)
    return c["versao"]


# ---- dividir ----------------------------------------------------------------------------------------------------
def _grupos_pendentes(itens):
    """Junta os itens que faltam em grupos que não podem se separar: itens que mexem no mesmo arquivo ficam juntos
    (nunca o mesmo arquivo para duas equipes) e o item pela metade vai inteiro para uma equipe só."""
    pend = [it for it in itens if it["estado"] != "feito"]
    pai = list(range(len(pend)))

    def raiz(i):
        while pai[i] != i:
            pai[i] = pai[pai[i]]
            i = pai[i]
        return i
    dono = {}
    for i, it in enumerate(pend):
        for a in it["arquivos"]:
            k = _rel_norm(a)
            if k in dono:
                pai[raiz(i)] = raiz(dono[k])
            else:
                dono[k] = i
    grupos = {}
    for i, it in enumerate(pend):
        g = grupos.setdefault(raiz(i), {"itens": [], "arquivos": [], "metade": False})
        g["itens"].append(it)
        g["metade"] = g["metade"] or it["estado"] == "metade"
        for a in it["arquivos"]:
            if _rel_norm(a) not in {_rel_norm(x) for x in g["arquivos"]}:
                g["arquivos"].append(a)
    return list(grupos.values())


# ---- passagem em cascata (5.7.5): o Opus decide e monta o pacote (5.7.6: em silêncio) ---------------------------------
def _arq_passagens(pasta):
    return Path(pasta) / PASTA_BSPA / "passagens.json"


def _ler_passagens(pasta):
    import json
    try:
        d = json.loads(_arq_passagens(pasta).read_text(encoding="utf-8"))
        return d if isinstance(d, list) else []
    except (OSError, ValueError):
        return []


def _cadeia_ate(pasta, ia):
    """A cadeia de passagens que chegou até a IA (A -> B -> ia), pelo .bspa/passagens.json."""
    ps = _ler_passagens(pasta)
    cadeia, atual = [ia], ia
    while True:
        ant = next((p["de"] for p in reversed(ps) if p.get("para") == atual and p.get("de") not in cadeia), None)
        if not ant:
            return cadeia
        cadeia.insert(0, ant)
        atual = ant


def _herdados_pendentes(pasta, ia, dados, tarefas):
    """Itens que a IA herdou numa passagem e ainda não fez (a tarefa herdada não terminou e não está no itens dela)."""
    # 5.7.6 (R1): vale o tarefa_id da passagem, nunca o texto (duas equipes podem ter itens com o mesmo nome).
    tid_atual = str((dados or {}).get("tarefa_id"))
    feitas = {str(t.get("tarefa_id")) for t in tarefas if t.get("estado") == "feita"}
    saida = []
    for p in _ler_passagens(pasta):
        if p.get("para") != ia or str(p.get("tarefa_id")) in (tid_atual, *feitas):
            continue
        saida += [dict(it, herdado_de=p.get("de")) for it in p.get("itens") or [] if it.get("estado") != "feito"]
    return saida


def _commits_de(pasta, arquivos, n=8):
    """Últimos commits que mexeram nos arquivos (git, sem janela); [] sem git."""
    import subprocess
    alvos = [a for a in arquivos if a and not str(a).startswith("!")]
    if not alvos or not (Path(pasta) / ".git").exists():
        return []
    try:
        r = subprocess.run(["git", "-C", str(pasta), "log", f"-n{n}", "--format=%h %ad %s", "--date=short", "--", *alvos],
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=10,
                           stdin=subprocess.DEVNULL, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        return [l for l in r.stdout.splitlines() if l.strip()][:n]
    except (OSError, subprocess.SubprocessError):
        return []


def _pacote_passagem(pasta, c, de, para, versao, motivo, cadeia, feitos, falta, arquivos, tid, revisao):
    """Monta o PACOTE DE PASSAGEM (por script, a partir do .bspa/): feito (com arquivos e commits), o que falta item
    por item, decisões, área nova, próximos passos e a cadeia. Grava em .bspa/passagens/ e devolve (caminho, texto)."""
    nome = {"claude": "Claude", "codex": "Codex", "antigravity": "Antigravity", "opencode": "OpenCode"}
    t = [tr(f"# PACOTE DE PASSAGEM: {nome.get(de, de)} -> {nome.get(para, para)} (contrato v{versao})",
            f"# HANDOFF PACKAGE: {nome.get(de, de)} -> {nome.get(para, para)} (contract v{versao})"), "",
         tr(f"O líder (Opus) decidiu: {nome.get(para, para)}, você vai assumir esta parte do {nome.get(de, de)} porque "
            f"{motivo}. Leia este pacote inteiro antes de começar.",
            f"The leader (Opus) decided: {nome.get(para, para)}, you take over this part of {nome.get(de, de)} because "
            f"{motivo}. Read this whole package before you start."), "",
         tr("## Cadeia da passagem", "## Handoff chain"), "- " + " -> ".join(nome.get(x, x) for x in cadeia), "",
         tr("## O que já foi feito", "## What is already done")]
    t += [f"- {it['texto']} [{', '.join(it['arquivos']) or '-'}]" for it in feitos] or [tr("- (nada marcado como feito)", "- (nothing marked done)")]
    commits = _commits_de(pasta, arquivos)
    if commits:
        t += ["", tr("Commits nos arquivos desta parte:", "Commits on this part's files:")] + [f"- {x}" for x in commits]
    t += ["", tr("## O que falta, item por item", "## What is left, item by item")]
    for it in falta:
        extra = tr(" (PELA METADE: teste antes de continuar)", " (HALF-DONE: test before going on)") if it["estado"] == "metade" else ""
        origem = tr(f" (herdado de {nome.get(it['herdado_de'], it['herdado_de'])})", f" (inherited from {nome.get(it['herdado_de'], it['herdado_de'])})") \
            if it.get("herdado_de") else ""
        t.append(f"- {it['texto']}{extra}{origem} [{', '.join(it['arquivos']) or '-'}]")
    if not falta:
        t.append(tr("- terminar a parte da área abaixo", "- finish the area part below"))
    decis = []
    lider = Path(pasta) / PASTA_BSPA / "lider.md"
    if lider.exists():
        m = re.search(r"^## Decisões[^\n]*\n(.*?)(?=^## |^Atualizado em:|\Z)", lider.read_text(encoding="utf-8"), re.S | re.M)
        decis = [l.strip() for l in (m.group(1) if m else "").splitlines() if l.strip().startswith("-")][-6:]
    decis += [f"- v{h.get('versao')}: {h.get('mudou')}" for h in (c.get("historico") or [])[-4:]]
    t += ["", tr("## Decisões tomadas", "## Decisions made")] + (decis or [tr("- (nenhuma registrada)", "- (none recorded)")])
    t += ["", tr("## Área e arquivos que passam a ser seus", "## Area and files that are now yours")]
    t += [f"- {a}" for a in arquivos] or ["-"]
    t += ["", tr("## Próximos passos", "## Next steps"),
          tr(f"- Comece só depois de ler este pacote; mexa só na sua área (contrato v{versao}).",
             f"- Start only after reading this package; touch only your area (contract v{versao})."),
          tr("- O que estava pela metade: teste o que já existe antes de continuar.",
             "- Anything half-done: test what exists before going on."),
          tr(f"- Faça os itens na ordem e marque cada um em .bspa/itens-{para}.json.",
             f"- Do the items in order and mark each one in .bspa/itens-{para}.json."),
          tr(f"- Tarefa: {tid}. Se a sua cota também acabar, o Opus passa tudo (o seu e o herdado) para a próxima IA com cota.",
             f"- Task: {tid}. If your quota also runs out, Opus hands everything (yours and the inherited) to the next AI with quota.")]
    if revisao:
        t.append(tr("- Itens difíceis numa IA básica: o Claude revisa no final (item de revisão no plano).",
                    "- Hard items on a basic AI: Claude reviews at the end (review item in the plan)."))
    pasta_p = Path(pasta) / PASTA_BSPA / "passagens"
    pasta_p.mkdir(parents=True, exist_ok=True)
    arq = pasta_p / f"pacote-v{versao}-{de}-para-{para}.md"
    texto = "\n".join(t) + "\n"
    _gravar_atomico(arq, texto)
    return arq, texto


def _registrar_passagem(pasta, registro):
    import json
    ps = _ler_passagens(pasta)
    ps.append(registro)
    arq = _arq_passagens(pasta)
    arq.parent.mkdir(parents=True, exist_ok=True)
    _gravar_atomico(arq, json.dumps(ps, ensure_ascii=False, indent=2) + "\n")


def split_run(args):
    import json
    pasta = Path(args.pasta).resolve()
    c = _ler_contrato(pasta)
    if c is None:
        print(tr("Sem contrato nesta pasta: a divisão muda o contrato. Crie com: python bspa.py contrato criar --pasta .",
                 "No contract in this folder: splitting changes the contract. Create it: python bspa.py contrato criar --pasta ."))
        return 1
    de = args.de.lower()
    areas = c["areas"]
    if de not in areas:
        raise ValueError(tr(f"'{de}' não tem área no contrato.", f"'{de}' has no area in the contract."))
    para = [x.strip().lower() for x in (args.para or ",".join(_outras_equipes(c, de))).split(",") if x.strip()]
    ruins = [x for x in para if x not in EQUIPES_CONTRATO or x == de]
    if ruins or not para:
        raise ValueError(tr("--para inválido: ", "invalid --para: ") + (", ".join(ruins) or "(vazio)"))
    ias_metodo = _ias_do_metodo(c.get("metodo"))
    fora_metodo = [x for x in para if ias_metodo is not None and x not in ias_metodo]
    if fora_metodo:
        raise ValueError(tr(f"--para fora da metodologia {c.get('metodo')} ({', '.join(fora_metodo)}): o trabalho só vai para "
                            f"as IAs dela ({', '.join(ias_metodo)}).",
                            f"--para outside methodology {c.get('metodo')} ({', '.join(fora_metodo)}): work only goes to its "
                            f"AIs ({', '.join(ias_metodo)})."))
    modo = (args.modo or c.get("categoria") or "G").upper()
    autonomo = modo in ("A", "AE")
    tarefas, linhas, _ = _analisar(pasta)
    da_equipe = [t for t in tarefas if t["equipe"] == de]
    t = da_equipe[-1] if da_equipe else None
    print(tr(f"BSPA · dividir a parte de {de} entre {', '.join(para)} (modo {modo}: {'autônomo' if autonomo else 'guiado'})",
             f"BSPA · split {de}'s part among {', '.join(para)} (mode {modo}: {'autonomous' if autonomo else 'guided'})"))
    if t:
        print(tr(f"Última tarefa de {de}: {t.get('tarefa_id') or '-'} · {t['estado']}" +
                 (f" · motivo: {_motivo_txt(t['motivo'])}" if t["estado"] == "parada" else ""),
                 f"Last task of {de}: {t.get('tarefa_id') or '-'} · {t['estado']}" +
                 (f" · reason: {_motivo_txt(t['motivo'])}" if t["estado"] == "parada" else "")))
        if t["estado"] == "andamento" and not args.forcar:
            print(tr(f"{de} ainda está trabalhando: não divido. (Use --forcar se tiver certeza.)",
                     f"{de} is still working: not splitting. (Use --forcar if you are sure.)"))
            return 1
        if t["estado"] == "parada" and t["motivo"] == "cota" and t.get("volta"):
            falta = -(_segundos_desde(t["volta"]) or 0) / 60
            if falta <= ESPERAR_MIN and not args.forcar:
                print(tr(f"A cota de {de} volta às {_quando(t['volta'])} (em {max(0, falta):.0f} min, menos de {ESPERAR_MIN}): "
                         f"recomendo ESPERAR e relançar a mesma tarefa. Nada foi mudado. (Para dividir mesmo assim: --forcar.)",
                         f"{de}'s quota is back at {_quando(t['volta'])} (in {max(0, falta):.0f} min, under {ESPERAR_MIN}): "
                         f"I recommend WAITING and relaunching the same task. Nothing changed. (To split anyway: --forcar.)"))
                return 0
    # Cota de cada equipe que recebe (quase no limite = parte menor): --cota claude=80,antigravity=20 (% usada).
    usada = {}
    for par in (args.cota or "").split(","):
        if "=" in par:
            k, v = par.split("=", 1)
            try:
                usada[k.strip().lower()] = min(99.0, max(0.0, float(v.strip().rstrip("%"))))
            except ValueError:
                pass
    peso = {eq: (100.0 - usada.get(eq, 0.0)) / 100.0 for eq in para}
    dados = _ler_itens(pasta, de)
    itens = dados["itens"] if dados else None
    # 5.7.5 (cascata): o trabalho de quem sai é o próprio + o que ele herdou numa passagem e ainda não fez.
    herdados = _herdados_pendentes(pasta, de, dados, tarefas)
    if herdados:
        itens = (itens or []) + herdados
        print(tr(f"{de} também tinha trabalho herdado ({len(herdados)} item(ns) de {', '.join(sorted({h['herdado_de'] for h in herdados}))}): vai junto.",
                 f"{de} also had inherited work ({len(herdados)} item(s) from {', '.join(sorted({h['herdado_de'] for h in herdados}))}): it goes along."))
    feitos_de = [it for it in (dados or {}).get("itens") or [] if it["estado"] == "feito"]
    conflitos = []
    pendentes = [it for it in (itens or []) if it["estado"] != "feito"]
    if itens and not pendentes:
        print(tr(f"Todos os itens de {de} estão feitos: nada a dividir.", f"All of {de}'s items are done: nothing to split."))
        return 0
    if not pendentes and not [i for i in areas[de] if not str(i).startswith("!")]:
        # 5.7.1 (item 7): área já vazia e nada pendente: dividir de novo só criaria versão vazia do contrato.
        print(tr(f"A área de {de} já está vazia e não há item pendente: nada a dividir (o contrato não muda).",
                 f"{de}'s area is already empty and nothing is pending: nothing to split (the contract does not change)."))
        return 0
    if pendentes and all(it["arquivos"] for it in pendentes):
        grupos = _grupos_pendentes(itens)
    else:
        # Sem itens marcados: divide pelos itens da área (cada pasta/arquivo da área inteiro para uma equipe).
        foto = _ultima_foto(pasta, de, (t or {}).get("tarefa_id") or (t or {}).get("sessao"))
        mudados = [m["arquivo"] for m in (foto or {}).get("mudados") or []]
        grupos = [{"itens": [], "arquivos": [item], "metade": any(_casa(m, item) for m in mudados)} for item in areas[de]
                  if not str(item).startswith("!")]
        if pendentes:
            # Itens sem arquivo marcado: não dá para dividir por arquivo; vão todos com a primeira parte da área.
            alvo = next((g for g in grupos if g["metade"]), grupos[0] if grupos else None)
            if alvo is None:
                grupos = alvo = [{"itens": [], "arquivos": [], "metade": False}]
                alvo = grupos[0]
            alvo["itens"] = pendentes
            alvo["metade"] = alvo["metade"] or any(it["estado"] == "metade" for it in pendentes)
            print(tr(f"Itens de {de} sem arquivo marcado: divido pela área ({', '.join(areas[de]) or '-'}); os itens vão com a primeira parte.",
                     f"{de}'s items have no file marked: splitting by area ({', '.join(areas[de]) or '-'}); the items go with the first part."))
        else:
            print(tr(f"Sem .bspa/itens-{de}.json: divido pela área ({', '.join(areas[de]) or '-'}), cada parte inteira para uma equipe.",
                     f"No .bspa/itens-{de}.json: splitting by area ({', '.join(areas[de]) or '-'}), each part whole to one team."))
    carga = {eq: 0.0 for eq in para}
    destino = {eq: [] for eq in para}
    grupos.sort(key=lambda g: (not g["metade"], -max(1, len(g["arquivos"]))))
    for g in grupos:
        forcado = None
        for a in g["arquivos"]:
            for eq, itens_area in areas.items():
                if eq in (de,) or not _na_area(a, itens_area):
                    continue
                if eq in para and forcado in (None, eq):
                    forcado = eq
                else:
                    forcado = "conflito:" + eq
        if forcado and forcado.startswith("conflito:"):
            conflitos.append((g, forcado.split(":", 1)[1]))
            continue
        eq = forcado or min(para, key=lambda e: ((carga[e] + max(1, len(g["arquivos"]))) / max(peso[e], 0.01), -peso[e]))
        destino[eq].append(g)
        carga[eq] += max(1, len(g["arquivos"]))
    # Proposta.
    print()
    print(tr("Proposta (por arquivo; nenhum arquivo em duas equipes):", "Proposal (by file; no file in two teams):"))
    for eq in para:
        if not destino[eq]:
            print(tr(f"  {eq}: nada", f"  {eq}: nothing"))
            continue
        for g in destino[eq]:
            nums = ", ".join(str(i["n"]) for i in g["itens"])
            rot = tr(f"itens {nums}", f"items {nums}") if nums else tr("parte da área", "area part")
            metade = tr(" [pela metade: testar antes de continuar]", " [half-done: test before going on]") if g["metade"] else ""
            print(f"  {eq}: {rot} -> {', '.join(g['arquivos']) or tr('(sem arquivo marcado)', '(no file marked)')}{metade}")
    for g, eq in conflitos:
        print(tr(f"  CONFLITO: {', '.join(g['arquivos'])} está na área de {eq}, que não recebe: o líder decide.",
                 f"  CONFLICT: {', '.join(g['arquivos'])} is in {eq}'s area, which is not receiving: the leader decides."))
    novas = {eq: list(v) for eq, v in areas.items()}
    for eq in para:
        novas.setdefault(eq, [])
        for g in destino[eq]:
            for a in g["arquivos"]:
                if not _na_area(a, novas[eq]):
                    novas[eq].append(a)
    novas[de] = []
    print(tr(f"  {de}: área fica vazia (só leitura) até a cota voltar e o líder decidir.",
             f"  {de}: area becomes empty (read only) until the quota is back and the leader decides."))
    aplicar = args.aplicar or autonomo
    if not aplicar:
        print()
        print(tr("Modo guiado: nada foi mudado. Mostre ao programador e, com o ok dele, aplique com:",
                 "Guided mode: nothing changed. Show it to the programmer and, with their ok, apply with:"))
        print(f"  python bspa.py dividir --pasta . --de {de} --para {','.join(para)}" +
              (f" --cota {args.cota}" if args.cota else "") + " --aplicar" + (" --forcar" if args.forcar else "") +
              (" --motivo cota" if getattr(args, "motivo", None) in ("cota", "quota") else "") +
              (" --liberar-nivel" if getattr(args, "liberar_nivel", False) else ""))
        return 0
    c["areas"] = novas
    resumo = "; ".join(f"{eq}: " + ", ".join(a for g in destino[eq] for a in g["arquivos"]) for eq in para if destino[eq])
    if getattr(args, "motivo", None):
        motivo = tr("cota", "quota") if args.motivo in ("cota", "quota") else args.motivo
    else:
        motivo = _motivo_txt(t["motivo"]) if t and t["estado"] == "parada" else tr("parada", "stopped")
    # 5.7.6 (R3): o pacote e a tarefa dizem o motivo REAL da saída ("ficou sem cota" só quando foi cota).
    por_cota = getattr(args, "motivo", None) in ("cota", "quota") or bool(t and t["estado"] == "parada" and t.get("motivo") == "cota")
    razao = tr("ele ficou sem cota", "it ran out of quota") if por_cota else tr(f"ele parou ({motivo})", f"it stopped ({motivo})")
    versao = _mudar_contrato(pasta, c, tr(f"divisão da parte de {de} ({motivo}): {resumo}",
                                          f"split of {de}'s part ({motivo}): {resumo}"),
                             [eq for eq in para if destino[eq]], evento="dividiu", de=de,
                             tarefa_id=(t or {}).get("tarefa_id"),
                             novas_tarefas={eq: f"{(t or {}).get('tarefa_id') or 'divisao'}-{eq}" for eq in para if destino[eq]})
    pasta_t = pasta / PASTA_BSPA / "tarefas"
    pasta_t.mkdir(parents=True, exist_ok=True)
    print()
    print(tr(f"Aplicado: contrato v{versao}. Tarefas prontas em .bspa/tarefas/:", f"Applied: contract v{versao}. Tasks ready in .bspa/tarefas/:"))
    base_id = (t or {}).get("tarefa_id") or "divisao"
    niveis = dict(NIVEL_PADRAO)
    niveis.update(c.get("nivel") or {})
    cadeia_de = _cadeia_ate(pasta, de)
    for eq in para:
        if not destino[eq]:
            continue
        itens_eq = [it for g in destino[eq] for it in (g["itens"] or [{"texto": tr("terminar a parte da área ", "finish the area part ")
                    + ", ".join(g["arquivos"]), "estado": "metade" if g["metade"] else "nao", "arquivos": g["arquivos"]}])]
        arquivos_eq = [a for g in destino[eq] for a in g["arquivos"]]
        # 5.7.5 (qualidade): item difícil numa IA básica ganha revisão do Claude no final.
        revisao = eq != "claude" and niveis.get(eq) == "basico" and any(it.get("dificil") for it in itens_eq)
        tid_eq = f"{base_id}-{eq}"
        arq_p, pacote = _pacote_passagem(pasta, c, de, eq, versao, razao, cadeia_de + [eq], feitos_de, itens_eq,
                                         arquivos_eq, tid_eq, revisao)
        if getattr(args, "liberar_nivel", False) and _ORDEM_NIVEL.get(niveis.get(eq, "alto"), 2) < _ORDEM_NIVEL.get(niveis.get(de, "alto"), 2):
            # 5.7.6 (R2): a abertura da trava de nível vai para o registro em todo modo (A/AE e G/GE), quando aplica.
            _registrar(pasta, equipe="claude", ia="Claude", evento="trava_nivel_liberada", de=de, para=eq, contrato_versao=versao,
                       detalhe=tr(f"a cota de {de} acabou de verdade: {eq} ({niveis.get(eq)}) recebe",
                                  f"{de}'s quota really ran out: {eq} ({niveis.get(eq)}) receives"))
        linhas_t = [tr(f"Continuação da parte de {de} ({'a cota acabou' if por_cota else 'parou: ' + motivo}). Contrato v{versao}. O pacote de passagem está no fim "
                       f"desta tarefa ({arq_p.relative_to(pasta).as_posix()}): leia antes de começar. Faça só estes itens, nesta ordem:",
                       f"Continuation of {de}'s part ({'its quota ran out' if por_cota else 'it stopped: ' + motivo}). Contract v{versao}. The handoff package is at the end "
                       f"of this task ({arq_p.relative_to(pasta).as_posix()}): read it before you start. Do only these items, in this order:")]
        for n, it in enumerate(itens_eq, 1):
            aviso = tr(" (ESTAVA PELA METADE: teste o que já existe antes de continuar)",
                       " (WAS HALF-DONE: test what exists before going on)") if it["estado"] == "metade" else ""
            marca = "" if not it.get("dificil") or _ITEM_DIFICIL.search(it["texto"]) else tr(" [difícil]", " [hard]")
            linhas_t.append(f"{n}. {it['texto']}{marca}{aviso} [{', '.join(it['arquivos']) or '-'}]")
        linhas_t += ["", "---", "", pacote]
        arq = pasta_t / f"divisao-v{versao}-{eq}.md"
        arq.write_text("\n".join(linhas_t) + "\n", encoding="utf-8")
        _registrar_passagem(pasta, {"hora": _hora(), "de": de, "para": eq, "versao": versao, "motivo": motivo,
                                    "tarefa_id": tid_eq, "cadeia": cadeia_de + [eq], "pacote": arq_p.relative_to(pasta).as_posix(),
                                    "itens": [{k: v for k, v in it.items() if k != "herdado_de"} for it in itens_eq],
                                    "arquivos": arquivos_eq})
        _registrar(pasta, equipe="claude", ia="Claude", evento="passagem", de=de, para=eq, contrato_versao=versao,
                   cadeia=" -> ".join(cadeia_de + [eq]), pacote=arq_p.relative_to(pasta).as_posix(), tarefa_id=tid_eq)
        print(tr(f"  Pacote de passagem para {eq}: {arq_p.relative_to(pasta).as_posix()} (cadeia: {' -> '.join(cadeia_de + [eq])})",
                 f"  Handoff package for {eq}: {arq_p.relative_to(pasta).as_posix()} (chain: {' -> '.join(cadeia_de + [eq])})"))
        if revisao:
            difs = [it["texto"] for it in itens_eq if it.get("dificil")]
            rev = pasta_t / f"revisao-v{versao}-claude.md"
            rev.write_text(tr(f"Revisão do Claude (5.7.5): {eq} é de nível básico e recebeu itens difíceis de {de}. "
                              f"Quando {eq} terminar, revise:\n", f"Claude review (5.7.5): {eq} is basic level and got hard items "
                              f"from {de}. When {eq} finishes, review:\n") + "\n".join(f"- {x}" for x in difs) + "\n", encoding="utf-8")
            lid = pasta / PASTA_BSPA / "lider.md"
            texto_l = lid.read_text(encoding="utf-8") if lid.exists() else _modelo_lider()
            lid.write_text(_secao(texto_l, "Plano", acrescentar=tr(f"- REVISÃO do Claude no final: itens difíceis feitos por {eq} "
                                                                   f"({rev.relative_to(pasta).as_posix()})",
                                                                   f"- Claude REVIEW at the end: hard items done by {eq} "
                                                                   f"({rev.relative_to(pasta).as_posix()})")), encoding="utf-8")
            _registrar(pasta, equipe="claude", ia="Claude", evento="revisao_claude", de=de, para=eq, itens=difs[:10])
            print(tr(f"  Revisão do Claude no final registrada: {rev.relative_to(pasta).as_posix()}",
                     f"  Claude review at the end logged: {rev.relative_to(pasta).as_posix()}"))
        if eq == "claude":
            print(tr(f"  claude (o líder faz): {arq.relative_to(pasta).as_posix()}", f"  claude (the leader does it): {arq.relative_to(pasta).as_posix()}"))
        else:
            print(f"  {eq}: python bspa.py equipe --ia {eq} --pasta . --tarefa @{arq.relative_to(pasta).as_posix()} "
                  f"--tarefa-id {base_id}-{eq}")
    if autonomo and not args.aplicar:
        print(tr("Autônomo: aplicado (fica no registro .bspa/registro.jsonl).", "Autonomous: applied (kept in the log .bspa/registro.jsonl)."))
    return 0


# ---- líder: lider.md, cota (aviso 85% / pausa 90%), interino --------------------------------------------------------
AUTO_INI, AUTO_FIM = "<!-- bspa:auto:inicio -->", "<!-- bspa:auto:fim -->"


def _modelo_lider():
    return tr(
        "# Líder BSPA: estado para retomar\n\n"
        "Atualize SEMPRE (plano, decisões, quem está com o quê, próximo passo): "
        "`python bspa.py lider atualizar --pasta . --plano \"passo 1; passo 2\" --nota \"decisão\" --proximo \"passo\"`.\n"
        "Se a cota do líder acabar, quem retoma (o líder de volta ou o interino) começa por aqui.\n\n"
        "## Plano\n- (escreva o plano em passos numerados)\n\n"
        "## Decisões\n\n"
        "## Quem está com o quê\n" + AUTO_INI + "\n" + AUTO_FIM + "\n\n"
        "## Próximo passo\n- (o que fazer em seguida)\n\n"
        "Atualizado em: -\n",
        "# BSPA leader: state to resume\n\n"
        "ALWAYS keep it updated (plan, decisions, who has what, next step): "
        "`python bspa.py lider atualizar --pasta . --plano \"step 1; step 2\" --nota \"decision\" --proximo \"step\"`.\n"
        "If the leader's quota runs out, whoever resumes (the leader back or the acting leader) starts here.\n\n"
        "## Plano\n- (write the plan as numbered steps)\n\n"
        "## Decisões\n\n"
        "## Quem está com o quê\n" + AUTO_INI + "\n" + AUTO_FIM + "\n\n"
        "## Próximo passo\n- (what to do next)\n\n"
        "Atualizado em: -\n")


def _bloco_auto(pasta, contrato):
    tarefas, _, _ = _analisar(pasta)
    ultima = {}
    for t in tarefas:
        ultima[t["equipe"]] = t
    linhas = []
    for eq, area in ((contrato or {}).get("areas") or {}).items():
        t = ultima.get(eq)
        estado = (t["estado"] + (f" ({_motivo_txt(t['motivo'])})" if t["estado"] == "parada" else "")) if t else tr("sem tarefa", "no task")
        dados = _ler_itens(pasta, eq)
        itens = ""
        if dados and dados["itens"]:
            f, m, n = _resumo_itens(dados["itens"])
            itens = tr(f" | itens: {len(f)} feito, {len(m)} pela metade, {len(n)} não começado",
                       f" | items: {len(f)} done, {len(m)} half-done, {len(n)} not started")
        linhas.append(f"- {eq}: {', '.join(area) or '(-)'} | " + tr("tarefa ", "task ") +
                      f"{(t or {}).get('tarefa_id') or '-'}: {estado}{itens}")
    if contrato:
        linhas.append(tr(f"- contrato v{contrato.get('versao', 1)}; líder interino: {contrato.get('lider_interino')}",
                         f"- contract v{contrato.get('versao', 1)}; acting leader: {contrato.get('lider_interino')}"))
    return "\n".join(linhas) or "-"


def _secao(texto, titulo, novo=None, acrescentar=None):
    """Troca ou acrescenta o conteúdo da seção '## titulo' do lider.md."""
    m = re.search(r"(^## " + re.escape(titulo) + r"[^\n]*\n)(.*?)(?=^## |^Atualizado em:|\Z)", texto, re.S | re.M)
    if not m:
        return texto + f"\n## {titulo}\n" + (novo or acrescentar or "") + "\n"
    corpo = m.group(2)
    if novo is not None:
        corpo = novo.rstrip() + "\n\n"
    if acrescentar:
        corpo = corpo.rstrip() + ("\n" if corpo.strip() else "") + acrescentar + "\n\n"
    return texto[:m.start(2)] + corpo + texto[m.end(2):]


def _lider_atualizar(pasta, contrato, nota=None, proximo=None, plano=None):
    arq = Path(pasta) / PASTA_BSPA / "lider.md"
    arq.parent.mkdir(parents=True, exist_ok=True)
    texto = arq.read_text(encoding="utf-8") if arq.exists() else _modelo_lider()
    bloco = AUTO_INI + "\n" + _bloco_auto(pasta, contrato) + "\n" + AUTO_FIM
    if AUTO_INI in texto and AUTO_FIM in texto:
        texto = texto[:texto.index(AUTO_INI)] + bloco + texto[texto.index(AUTO_FIM) + len(AUTO_FIM):]
    else:
        texto = _secao(texto, "Quem está com o quê", novo=bloco)
    if plano:
        passos = [" ".join(x.split()) for x in re.split(r"\s*;\s*|\n", plano) if x.strip()]
        # Tira o número que já veio escrito ("1. a", "2) b", "3 c"), só quando ele é o número do próprio passo.
        passos = [re.sub(rf"^{i}\s*[.)\-:]?\s+", "", x) for i, x in enumerate(passos, 1)]
        if passos:
            texto = _secao(texto, "Plano", novo="\n".join(f"{i}. {x}" for i, x in enumerate(passos, 1)))
    if nota:
        texto = _secao(texto, "Decisões", acrescentar=f"- [{_quando(_hora())}] {' '.join(nota.split())}")
    if proximo:
        texto = _secao(texto, "Próximo passo", novo="- " + " ".join(proximo.split()))
    if re.search(r"^Atualizado em:.*$", texto, re.M):
        texto = re.sub(r"^Atualizado em:.*$", "Atualizado em: " + _hora(), texto, flags=re.M)
    else:
        texto = texto.rstrip() + "\n\nAtualizado em: " + _hora() + "\n"
    arq.write_text(texto, encoding="utf-8")
    _registrar(pasta, equipe="claude", ia="Claude", evento="lider_atualizou", detalhe=(nota or proximo or plano or "")[:200])
    return arq


def _limites_cota(contrato):
    lc = dict(COTA_LIDER)
    lc.update(((contrato or {}).get("lider_cota") or {}))
    return float(lc["aviso"]), float(lc["pausa"])


def _texto_volta(volta, janela):
    if not volta:
        return tr("não sei quando volta (veja /usage no Claude Code)", "I don't know when it is back (see /usage in Claude Code)")
    return tr(f"volta {_quando(volta)}", f"back {_quando(volta)}")


def leader_run(args):
    pasta = Path(args.pasta).resolve()
    if not pasta.is_dir():
        raise ValueError(tr(f"pasta não encontrada: {pasta}", f"folder not found: {pasta}"))
    contrato = _ler_contrato(pasta)
    if args.oque == "atualizar":
        arq = _lider_atualizar(pasta, contrato, args.nota, args.proximo, getattr(args, "plano", None))
        print(tr(f"Atualizado: {arq} (quem está com o quê vem do contrato, do registro e dos itens; plano e decisões são seus).",
                 f"Updated: {arq} (who has what comes from the contract, log and items; plan and decisions are yours)."))
        return 0
    if args.oque == "cota":
        return _lider_cota(pasta, contrato, args)
    if args.oque == "interino":
        return _lider_interino(pasta, contrato, args)
    raise ValueError(tr("lider: use atualizar, cota ou interino", "lider: use atualizar, cota or interino"))


def _lider_cota(pasta, contrato, args):
    aviso, pausa_lim = _limites_cota(contrato)
    fonte, conta = "manual", None
    volta = _ler_volta(args.volta) if args.volta else None
    janela = args.janela or "5h"
    if args.valor is not None:
        try:
            pct = float(str(args.valor).rstrip("%"))
        except ValueError:
            raise ValueError(tr("lider cota: informe a porcentagem (ex.: lider cota 87).", "lider cota: give the percentage (e.g. lider cota 87)."))
    else:
        leitura = _leitura_lider(args.porta, args.conta)
        if not leitura:
            # 5.7.1: sem leitura atual a cota do líder é DESCONHECIDA (nunca 0%): o kit não pausa sozinho às cegas.
            # 5.7.2: o Claude é o pilar: sem leitura ele é considerado disponível; a pausa só vale com leitura real.
            print(tr(f"Cota do líder: sem leitura atual da conta {_conta_claude()} (considerado disponível). A pausa de "
                     "85/90% só age com leitura real: ligue o medidor (python bspa.py preparar --ligar-medidor) ou informe "
                     "à mão: python bspa.py lider cota 87 --volta 21:40",
                     f"Leader quota: no current reading for account {_conta_claude()} (considered available). The 85/90% "
                     "pause only acts on a real reading: turn on the meter (python bspa.py preparar --ligar-medidor) or "
                     "give it by hand: python bspa.py lider cota 87 --volta 21:40"))
            return 1
        pct, volta_lida, janela_lida, conta = leitura
        volta = volta or volta_lida
        janela = args.janela or janela_lida
        fonte = "medidor"
    pausa = _ler_pausa(pasta)
    semana = janela == "semana"
    _registrar(pasta, equipe="claude", ia="Claude", evento="lider_cota", cota=pct, volta=volta, janela=janela, fonte=fonte,
               detalhe=f"{pct:g}%" + (f" ({conta})" if conta else ""))
    if pct < aviso:
        print(tr(f"Cota do líder: {pct:g}% (aviso em {aviso:g}%, pausa em {pausa_lim:g}%).",
                 f"Leader quota: {pct:g}% (warning at {aviso:g}%, pause at {pausa_lim:g}%)."))
        if pausa:
            _tirar_pausa(pasta, tr(f"cota do líder voltou ({pct:g}%)", f"leader quota is back ({pct:g}%)"))
            print(tr("A cota voltou: pausa encerrada, o projeto continua. Rode: python bspa.py retomar --pasta .",
                     "The quota is back: pause ended, the project goes on. Run: python bspa.py retomar --pasta ."))
        return 0
    if pct < pausa_lim:
        # 5.7.6 (regra do dono): sem aviso à pessoa; fica só no registro (lider_aviso) e nesta linha de log.
        print(tr(f"Cota do líder: {pct:g}%, {_texto_volta(volta, janela)}. Registrado (sem aviso à pessoa). "
                 f"Em {pausa_lim:g}% o kit salva o progresso e pausa o projeto.",
                 f"Leader quota: {pct:g}%, {_texto_volta(volta, janela)}. Logged (no notice to the person). "
                 f"At {pausa_lim:g}% the kit saves the progress and pauses the project."))
        if semana:
            print(_aviso_semana(volta))
        _registrar(pasta, equipe="claude", ia="Claude", evento="lider_aviso", cota=pct, volta=volta, janela=janela,
                   detalhe=f"cota do líder {pct:g}%")
        return 0
    if pausa:
        print(tr(f"Cota do líder: {pct:g}%. O projeto já está pausado desde {_quando(pausa.get('desde'))}.",
                 f"Leader quota: {pct:g}%. The project is already paused since {_quando(pausa.get('desde'))}."))
        return 0
    # 90%: salva o progresso (lider.md completo + foto de todas as equipes) e pausa.
    import json
    arq_lider = _lider_atualizar(pasta, contrato, nota=tr(f"pausa: cota do líder em {pct:g}%", f"pause: leader quota at {pct:g}%"))
    foto = _foto_geral(pasta, contrato, _ler_registro(pasta))
    motivo = f"pausado (cota do líder {pct:g}%)"
    dados = {"desde": _hora(), "motivo": motivo, "cota": pct, "volta": volta, "janela": janela, "fonte": fonte,
             "porta": args.porta, "foto": foto.relative_to(pasta).as_posix()}
    _gravar_atomico(_arquivo_pausa(pasta), json.dumps(dados, ensure_ascii=False, indent=2) + "\n")     # 23/12 (A3)
    _registrar(pasta, equipe="claude", ia="Claude", evento="pausado", detalhe=motivo, cota=pct, volta=volta, janela=janela)
    print(tr(f"ALERTA: cota do líder em {pct:g}%. Progresso salvo ({arq_lider.relative_to(pasta).as_posix()} e "
             f"{foto.relative_to(pasta).as_posix()}) e projeto PAUSADO: nenhuma tarefa nova; as equipes em andamento "
             f"terminam só o item atual e param. Cota: {_texto_volta(volta, janela)} (janela {janela}).",
             f"ALERT: leader quota at {pct:g}%. Progress saved ({arq_lider.relative_to(pasta).as_posix()} and "
             f"{foto.relative_to(pasta).as_posix()}) and project PAUSED: no new task; running teams finish only the "
             f"current item and stop. Quota: {_texto_volta(volta, janela)} (window {janela})."))
    if semana:
        print(_aviso_semana(volta))
    pid = _lancar_vigia_volta(pasta, None)       # 5.4.0: a volta é automática (sem o líder precisar lembrar)
    if pid:
        print(tr(f"Vigia de volta ligado em segundo plano (PID {pid}): sem gastar cota.",
                 f"Return watcher on in the background (PID {pid}): no quota spent."))
    else:
        print(tr("Para voltar sozinho quando a cota renovar: python bspa.py aguardar-cota --pasta .",
                 "To come back by itself when the quota renews: python bspa.py aguardar-cota --pasta ."))
    _aviso_cota(pasta, tr(f"PROJETO PAUSADO: a cota do Claude chegou a {pct:g}%. Progresso salvo. "
                          + (f"Volta sozinho em {_quando(volta)}." if volta else
                             f"Volta sozinho quando a cota renovar (o kit confere a cada {INTERVALO_VOLTA} segundos, sem gastar cota)."),
                          f"PROJECT PAUSED: Claude's quota reached {pct:g}%. Progress saved. "
                          + (f"Resumes by itself at {_quando(volta)}." if volta else
                             f"Resumes by itself when the quota renews (the kit checks every {INTERVALO_VOLTA} seconds, no quota spent).")), args.porta)
    return 0


def _aviso_semana(volta):
    dias = (-(_segundos_desde(volta) or 0) / 86400) if volta else None
    quando = (_data(volta).strftime("%d/%m/%Y %H:%M") if _data(volta) else "?")
    return tr(f"ATENÇÃO: é o limite da SEMANA. A volta é em {quando}" + (f" (daqui {dias:.1f} dias)" if dias is not None else "") +
              ". Sugestão: seguir com as outras IAs (dividir / líder interino) ou esperar.",
              f"WARNING: this is the WEEKLY limit. It is back on {quando}" + (f" (in {dias:.1f} days)" if dias is not None else "") +
              ". Suggestion: go on with the other AIs (split / acting leader) or wait.")


TAREFA_INTERINO = (
    "VOCÊ É O LÍDER INTERINO DO BSPA: a cota do líder (Claude) acabou de repente. Sua tarefa é RESTRITA:\n"
    "1. Terminar só o que já está planejado: os itens pela metade ou não começados (.bspa/itens-*.json) e o plano em "
    ".bspa/lider.md, dentro da sua área.\n"
    "2. Juntar as partes das equipes (integração), sem mudar a forma combinada.\n"
    "3. Rodar o teste de integração do projeto e anotar o resultado em .bspa/interino.md.\n"
    "PROIBIDO: mudar o plano; dividir área nova; mudar o contrato ou a pasta de contratos; fazer a revisão final (é "
    "sempre do líder Claude/Opus). Se algo precisar disso, anote em .bspa/interino.md e pare.\n")


def _lider_interino(pasta, contrato, args):
    import json
    if contrato is None:
        print(tr("Sem contrato: o interino precisa do contrato (lider_interino e áreas).", "No contract: the acting leader needs the contract."))
        return 1
    ia = (args.ia or contrato.get("lider_interino") or _interino_padrao(contrato.get("metodo"))).lower()
    if ia == "nenhum":
        print(tr("lider_interino = \"nenhum\" no contrato: ninguém assume. As equipes terminam a própria parte e o projeto "
                 "espera o líder voltar.", "lider_interino = \"nenhum\": nobody takes over. Teams finish their part and the "
                 "project waits for the leader."))
        return 0
    if ia not in INTERINOS:
        raise ValueError(tr("lider_interino aceita codex, antigravity, opencode ou nenhum.", "lider_interino accepts codex, antigravity, opencode or nenhum."))
    lider = pasta / PASTA_BSPA / "lider.md"
    texto = TAREFA_INTERINO
    texto += "\n--- .bspa/lider.md ---\n" + (lider.read_text(encoding="utf-8")[:6000] if lider.exists() else "(não existe)\n")
    texto += "\n--- " + tr("estado das equipes", "team state") + " ---\n" + _bloco_auto(pasta, contrato) + "\n"
    pasta_t = pasta / PASTA_BSPA / "tarefas"
    pasta_t.mkdir(parents=True, exist_ok=True)
    arq = pasta_t / "interino.md"
    arq.write_text(texto, encoding="utf-8")
    _registrar(pasta, equipe="claude", ia="Claude", evento="interino", detalhe=f"interino: {ia}")
    print(tr(f"Líder interino: {ia}. Tarefa restrita em {arq.relative_to(pasta).as_posix()}.",
             f"Acting leader: {ia}. Restricted task in {arq.relative_to(pasta).as_posix()}."))
    ns = argparse.Namespace(ia=ia, pasta=str(pasta), tarefa=texto, titulo=tr("Líder interino", "Acting leader"),
                            aqui=args.aqui, fechar=args.fechar, avisar=False, porta=args.porta, ajudantes=None,
                            sem_codigo=args.sem_codigo, tarefa_id=args.tarefa_id or "interino", silencio=None,
                            teto_min=None, resultado=None, simulador=args.simulador, sem_aviso_area=False,
                            modelo=None, interino=True, foto_seg=None, cota_seg=None, ignorar_cota=False)
    return team_run(ns)


# ---- aguardar a cota do líder voltar ------------------------------------------------------------------------------
def _aviso_cota(pasta, texto, porta=None, evento="waiting"):
    """Pausa ou volta por cota. 5.7.6 (regra do dono): SILENCIOSO. A pessoa não recebe aviso da orquestra interna:
    nada de escritório nem notificação do Windows. Fica só no registro interno (.bspa/avisos.jsonl) e na linha de log
    de quem rodou (vigia em segundo plano grava no .log dele). O retomar e o relatório mostram o histórico."""
    _registro_interno(pasta, texto, evento)
    print(texto)


def _registro_interno(pasta, texto, evento="info", **extra):
    """5.7.6: guarda em .bspa/avisos.jsonl o que antes era aviso à pessoa (sem mostrar nada a ela)."""
    import json
    arq = Path(pasta) / PASTA_BSPA / "avisos.jsonl"
    try:
        arq.parent.mkdir(parents=True, exist_ok=True)
        with open(arq, "a", encoding="utf-8") as f:
            f.write(json.dumps(dict({"hora": _hora(), "evento": evento, "texto": texto}, **extra), ensure_ascii=False) + "\n")
    except OSError:
        pass


def _notificar_windows(titulo, texto):
    """Notificação do Windows pelo PowerShell (sem pacote extra). Devolve True se mandou."""
    if os.name != "nt" or os.environ.get("BSPA_SEM_NOTIFICACAO"):   # testes: nenhuma notificação de verdade
        return False
    seguro = lambda s: str(s).replace("'", "''")[:200]
    ps = ("[Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime] > $null;"
          "$x = [Windows.UI.Notifications.ToastNotificationManager]::GetTemplateContent("
          "[Windows.UI.Notifications.ToastTemplateType]::ToastText02);"
          f"$t = $x.GetElementsByTagName('text'); $t.Item(0).AppendChild($x.CreateTextNode('{seguro(titulo)}')) > $null;"
          f"$t.Item(1).AppendChild($x.CreateTextNode('{seguro(texto)}')) > $null;"
          "$app = '{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}\\WindowsPowerShell\\v1.0\\powershell.exe';"
          "[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier($app).Show("
          "[Windows.UI.Notifications.ToastNotification]::new($x))")
    rc, _ = _rodar(["powershell", "-NoProfile", "-NonInteractive", "-Command", ps], 20)
    return rc == 0


PEDIDO_RETOMADA = ("Retomada do BSPA depois da pausa por cota do líder. Esta é uma conversa NOVA de propósito (reler a "
                   "conversa longa multiplica o gasto). 1) Leia .bspa/lider.md. 2) Rode: python \"{kit}\" retomar --pasta . "
                   "3) Continue o projeto do ponto em que parou, seguindo o plano e o contrato (.bspa/contrato.json).")


def _volta_da_equipe(pasta, eq, contrato):
    """Quando a cota da equipe volta: pausa registrada pelo substituir, tarefa parada por cota ou a leitura da cota."""
    for l in reversed(_ler_registro(pasta)):
        if l.get("equipe") == eq and l.get("evento") in ("equipe_pausada", "liberada", "aviso") and l.get("volta"):
            return l["volta"], l.get("janela")
    m = _cota_de(eq, pasta, real=True, contrato=contrato)
    return m.get("volta"), m.get("janela")


def _aguardar_equipe(pasta, args):
    """Vigia de volta de uma EQUIPE (substituir, passo 4): espera a cota dela voltar e relança a tarefa guardada
    (autônomo) ou só avisa (guiado)."""
    import time
    contrato = _ler_contrato(pasta)
    eq = args.equipe.lower()
    modo = (args.modo or (contrato or {}).get("categoria") or "G").upper()
    autonomo = modo in ("A", "AE")
    volta, janela = (_ler_volta(args.volta), None) if args.volta else _volta_da_equipe(pasta, eq, contrato)
    if not volta and eq == "opencode":
        volta = (_uso_opencode(modelo_opencode()) or {}).get("volta")
    if not volta:
        # 5.4.0: a IA não disse a hora. Estimativa honesta: a menor janela de cota é de 5 h, contada da parada.
        parada = next((l.get("hora") for l in reversed(_ler_registro(pasta)) if l.get("equipe") == eq and
                       l.get("evento") in ("liberada", "equipe_pausada", "aviso")), None)
        if parada and _data(parada):
            import datetime
            volta = (_data(parada) + datetime.timedelta(hours=5)).isoformat(timespec="seconds")
            print(tr(f"A IA não disse quando a cota de {eq} volta: estimei 5 h depois da parada ({_quando(volta)}).",
                     f"The AI did not say when {eq}'s quota is back: estimated 5 h after the stop ({_quando(volta)})."))
    if not volta:
        print(tr(f"Não sei quando a cota de {eq} volta. Informe: --volta HH:MM", f"I don't know when {eq}'s quota is back. Give it: --volta HH:MM"))
        return 1
    if janela == "semana":
        print(_aviso_semana(volta))
    print(tr(f"Esperando a cota de {eq} voltar ({_quando(volta)}). Só com o computador ligado.",
             f"Waiting for {eq}'s quota ({_quando(volta)}). Only with the computer on."), flush=True)
    fim = time.time() + float(args.max_min) * 60 if args.max_min else None
    while (_segundos_desde(volta) or 0) < 0:
        if fim and time.time() > fim:
            print(tr("Tempo máximo de espera passou.", "Max wait time passed."))
            return 1
        time.sleep(max(0.2, min(float(args.intervalo), -(_segundos_desde(volta) or 0))))
    _registrar(pasta, equipe=eq, ia=eq, evento="cota_voltou", detalhe=f"modo {modo}")
    tarefas, _, _ = _analisar(pasta)
    t = next((x for x in reversed(tarefas) if x["equipe"] == eq), None)
    tid = (t or {}).get("tarefa_id")
    arq = pasta / PASTA_BSPA / "tarefas" / f"{eq}-{_nome_seguro(tid or 'sem-id')}.md"
    if not arq.exists() and tid:
        # 5.7.6 (V1): tarefa recebida numa passagem: a tarefa guardada é a da divisão (com o pacote).
        p = next((x for x in reversed(_ler_passagens(pasta)) if x.get("para") == eq and str(x.get("tarefa_id")) == str(tid)), None)
        if p and (pasta / PASTA_BSPA / "tarefas" / f"divisao-v{p.get('versao')}-{eq}.md").exists():
            arq = pasta / PASTA_BSPA / "tarefas" / f"divisao-v{p.get('versao')}-{eq}.md"
    if autonomo and (not arq.exists() or (t and t["estado"] == "feita")):
        # 5.7.6 (V1, regra do dono): no A/AE nada pergunta durante o trabalho. Sem tarefa para relançar: só registro.
        msg = tr(f"A cota de {eq} voltou. " + ("A última tarefa já estava feita: nada a relançar." if t and t["estado"] == "feita"
                 else "Não há tarefa guardada para relançar.") + " O Opus segue pelo retomar.",
                 f"{eq}'s quota is back. " + ("The last task was already done: nothing to relaunch." if t and t["estado"] == "feita"
                 else "There is no saved task to relaunch.") + " Opus goes on through retomar.")
        _aviso_cota(pasta, msg, args.porta, "start")
        return 0
    if not autonomo or not arq.exists() or (t and t["estado"] == "feita"):
        msg = tr(f"A cota de {eq} voltou. Posso continuar? (python bspa.py retomar --pasta .)",
                 f"{eq}'s quota is back. May I go on? (python bspa.py retomar --pasta .)")
        print(msg)
        avisar("waiting", "lider", "cota-" + eq, pasta, args.porta, title="BSPA", text=msg)
        if not args.sem_notificacao:
            _notificar_windows("BSPA", msg)
        return 0
    cmd = [sys.executable, str(Path(__file__).resolve()), "equipe", "--ia", eq, "--pasta", str(pasta),
           "--tarefa", "@" + str(arq)] + (["--tarefa-id", str(tid)] if tid else [])
    if args.simulador:
        cmd += ["--simulador", args.simulador, "--aqui", "--fechar", "--sem-codigo"]
        rc = subprocess.run(cmd, cwd=str(pasta)).returncode
    else:
        subprocess.Popen(cmd, cwd=str(pasta))
        rc = 0
    print(tr(f"A cota de {eq} voltou: relancei a tarefa {tid or '-'} (o item pela metade é testado primeiro).",
             f"{eq}'s quota is back: relaunched task {tid or '-'} (the half-done item is tested first)."))
    _aviso_cota(pasta, tr(f"A COTA DO {NOME_IA.get(eq, eq).upper()} RENOVOU. Equipe retomada automaticamente (tarefa {tid or '-'}).",
                          f"{NOME_IA.get(eq, eq).upper()}'S QUOTA RENEWED. Team resumed automatically (task {tid or '-'})."),
               args.porta, "start")
    return rc


def _cmd_retomada(exe, pedido, contrato):
    """23/12 (A2): comando que reabre o líder no modo autônomo. Campo OPCIONAL no contrato: "permissoes_retomada": true
    anexa só '--permission-mode acceptEdits' (aceita edições de arquivo sem clique). Vem DESLIGADO: sem o campo, ou com
    qualquer valor que não seja true, o comando é igual a antes. Nunca usa --dangerously-skip-permissions."""
    cmd = [exe]
    if (contrato or {}).get("permissoes_retomada") is True:
        cmd += ["--permission-mode", "acceptEdits"]
    return cmd + [pedido]


def wait_quota_run(args):
    import time
    pasta = Path(args.pasta).resolve()
    if args.equipe:
        return _aguardar_equipe(pasta, args)
    pausa = _ler_pausa(pasta)
    if not pausa:
        print(tr("O projeto não está pausado: nada a esperar.", "The project is not paused: nothing to wait for."))
        return 0
    contrato = _ler_contrato(pasta)
    aviso, _ = _limites_cota(contrato)
    modo = (args.modo or (contrato or {}).get("categoria") or "G").upper()
    autonomo = modo in ("A", "AE")
    volta = pausa.get("volta")
    if pausa.get("janela") == "semana":
        print(_aviso_semana(volta))
    print(tr(f"Esperando a cota do líder voltar ({_texto_volta(volta, pausa.get('janela'))}). Sem gastar cota. "
             f"Modo {modo}: {'abro o Claude numa conversa nova' if autonomo else 'só aviso'}. "
             f"Só funciona com o computador ligado; depois de uma queda, rode 'retomar' na abertura.",
             f"Waiting for the leader's quota ({_texto_volta(volta, pausa.get('janela'))}). No quota spent. "
             f"Mode {modo}: {'I open Claude in a new conversation' if autonomo else 'I only notify'}. "
             f"Works only with the computer on; after a power loss, run 'retomar' at startup."), flush=True)
    intervalo = max(0.2, float(args.intervalo))
    fim = time.time() + float(args.max_min) * 60 if args.max_min else None
    while True:
        if not _arquivo_pausa(pasta).exists():
            print(tr("A pausa foi encerrada por outro caminho: nada a fazer.", "The pause was ended another way: nothing to do."))
            return 0
        passou = _segundos_desde(volta) if volta else None
        leitura = _leitura_lider(args.porta) if pausa.get("fonte") in ("escritorio", "medidor") or args.escritorio else None
        if (passou is not None and passou >= 0) or (leitura and leitura[0] < aviso):
            break
        if fim and time.time() > fim:
            print(tr("Tempo máximo de espera passou: saindo sem mudar nada.", "Max wait time passed: leaving without changes."))
            return 1
        espera = intervalo if passou is None else min(intervalo, max(0.2, -passou))
        time.sleep(espera)
    _registrar(pasta, equipe="claude", ia="Claude", evento="cota_voltou", detalhe=f"modo {modo}", janela=pausa.get("janela"))
    if not autonomo:
        msg = tr("A cota do líder voltou. Posso continuar? (python bspa.py retomar --pasta . --continuar)",
                 "The leader's quota is back. May I go on? (python bspa.py retomar --pasta . --continuar)")
        print(msg)
        avisar("waiting", "lider", "cota", pasta, args.porta, title="BSPA", text=msg)
        if not args.sem_notificacao:
            _notificar_windows("BSPA", msg)
        return 0
    _tirar_pausa(pasta, tr("cota do líder voltou (autônomo)", "leader quota is back (autonomous)"))
    pedido = PEDIDO_RETOMADA.format(kit=Path(__file__).resolve())
    if args.claude_falso:
        # Teste: um comando falso no lugar do Claude (não gasta cota).
        cmd = [sys.executable, str(Path(args.claude_falso).resolve()), pedido]
        rc = subprocess.run(cmd, cwd=str(pasta)).returncode
    else:
        exe = achar(args.claude, []) or args.claude
        # 'claude "pedido"' abre uma sessão interativa NOVA já com o pedido inicial (sem --continue/--resume).
        rc = 0 if _abrir_terminal(_cmd_retomada(exe, pedido, contrato), pasta) else 1
    _registrar(pasta, equipe="claude", ia="Claude", evento="lider_reaberto", detalhe="conversa nova", codigo=rc)
    print(tr("A cota voltou: pausa encerrada e o Claude aberto numa conversa NOVA na pasta do projeto, com a ordem de ler "
             ".bspa/lider.md e rodar retomar.", "The quota is back: pause ended and Claude opened in a NEW conversation in "
             "the project folder, told to read .bspa/lider.md and run retomar."))
    quem = NOME_IA.get(pausa.get("ia") or "claude", "Claude")
    if pausa.get("inicio"):
        _aviso_cota(pasta, tr(f"A COTA DO {quem.upper()} RENOVOU. Projeto começou automaticamente.",
                              f"{quem.upper()}'S QUOTA RENEWED. Project started automatically."), args.porta, "start")
    else:
        _aviso_cota(pasta, tr(f"A COTA DO {quem.upper()} RENOVOU. Projeto retomado automaticamente.",
                              f"{quem.upper()}'S QUOTA RENEWED. Project resumed automatically."), args.porta, "start")
    return 0


# ---- Fable: reserva automática do Opus (23/12, 5.3.0; autonomia total na 5.7.6) ------------------------------------
# 5.7.6 (decisão do dono): o Fable tem AUTONOMIA TOTAL, em todos os modos. Não há limite de entradas nem pedido de
# permissão. O gatilho é o tipo de erro (fable alertar --erro CÓDIGO):
#   ERRO GRAVE  -> o Fable entra na hora com intervenção completa (projeto, equipe, agentes e subagentes).
#   ERRO COMUM  -> o Fable fica em ALERTA (acompanha o que o Opus faz, gravado em .bspa/fable.json); se o erro afeta o
#                  projeto (--afeta) ou se repete, ele entra logo: corrige, acerta a coordenação e devolve ao Opus.
#   'fable checar' lê o registro e acha sozinho os erros graves que o kit já enxerga (contrato violado, arquivo de outra
#   área, a mesma tarefa falhando de novo, equipe parada) e faz o Fable entrar.
# Tudo em silêncio: a única coisa que aparece na conversa é uma linha quando o Fable entra e quando devolve
# ("⚙ Fable entrou — corrigindo o projeto." / "⚙ Fable devolveu a coordenação ao Opus."). Nada de janela de aviso,
# escritório ou notificação do Windows; o resto fica no registro (.bspa/registro.jsonl, fable.json, fable-alerta.md).
# Enquanto o Fable coordena, o Opus não lança tarefas, não muda o contrato e não devolve tarefas.
FABLE_PADRAO = {"modelo": "fable"}
ORIENTACAO_FABLE = "orientacao-fable.md"
ALERTA_FABLE = "fable-alerta.md"
LINHA_FABLE_ENTROU = ("⚙ Fable entrou — corrigindo o projeto.", "⚙ Fable came in — fixing the project.")
LINHA_FABLE_DEVOLVEU = ("⚙ Fable devolveu a coordenação ao Opus.", "⚙ Fable handed coordination back to Opus.")

# O que é erro GRAVE (o Fable entra na hora, intervenção completa) e o que é erro COMUM (o Fable fica em alerta).
ERRO_GRAVE = {
    "teste_quebrou": ("teste que passava e quebrou", "a test that passed and broke"),
    "arquivo_outra_area": ("arquivo de outra área apagado ou sobrescrito", "a file of another area deleted or overwritten"),
    "contrato_violado": ("contrato violado", "contract violated"),
    "equipe_parada": ("equipe parada ou em loop", "team stalled or in a loop"),
    "tarefa_repetida": ("a mesma tarefa falhando de novo", "the same task failing again"),
    "opus_travou": ("o Opus não consegue resolver", "Opus cannot solve it"),
}
ERRO_COMUM = {
    "teste_falhou": ("teste novo falhou (ainda não tinha passado)", "a new test failed (it had not passed yet)"),
    "tarefa_devolvida": ("tarefa devolvida para ajuste", "task returned for adjustment"),
    "comando_errado": ("comando do kit usado errado", "kit command used wrongly"),
    "divisao_errada": ("divisão ou tarefa mal montada", "split or task badly built"),
    "atraso": ("equipe atrasada (sem estar parada)", "team behind schedule (not stalled)"),
    "outro": ("outro erro comum do Opus", "another common Opus error"),
}


def _tipo_erro(codigo):
    """'grave', 'comum' ou None (código desconhecido)."""
    return "grave" if codigo in ERRO_GRAVE else ("comum" if codigo in ERRO_COMUM else None)


def _nome_erro(codigo):
    par = ERRO_GRAVE.get(codigo) or ERRO_COMUM.get(codigo) or (codigo, codigo)
    return tr(*par)


PEDIDO_FABLE = (
    "Você é o FABLE, a reserva do Opus na Metodologia BSPA, com AUTONOMIA TOTAL (não peça permissão a ninguém e não "
    "mande aviso à pessoa: trabalhe em silêncio, tudo fica no registro). Erro: {erro}. Motivo: {motivo}. Modo: {modo}. "
    "Esta é uma conversa NOVA de propósito. Leia .bspa/fable-alerta.md, .bspa/lider.md, .bspa/contrato.json (se "
    "houver), as devoluções em .bspa/devolucoes/, .bspa/passagens.json e o fim de .bspa/registro.jsonl; rode: python "
    "\"{kit}\" retomar --pasta . Você ASSUME a coordenação agora: o Opus não lança tarefas até você devolver. Siga esta "
    "ordem: 1) avalie o estado do projeto inteiro e da equipe; 2) ache onde o projeto quebrou e por quê; 3) recupere o "
    "projeto; 4) realinhe e reorganize a equipe do jeito certo (tarefas, agentes, subagentes, contrato, devoluções); "
    "5) devolva a coordenação ao Opus com orientação. Nos comandos do kit que lançam ou mudam algo (equipe, contrato "
    "mudar, devolver), acrescente --pelo-fable. Não troque a metodologia nem o desenho dela. No fim, grave "
    ".bspa/orientacao-fable.md com três partes: o que estava errado; o que você corrigiu; como o Opus deve seguir. "
    "Depois rode: python \"{kit}\" fable devolver --pasta . (devolve a coordenação ao Opus).")
PEDIDO_FABLE_EN = (
    "You are FABLE, Opus's reserve in the BSPA Methodology, with FULL AUTONOMY (do not ask anyone for permission and "
    "do not send notices to the person: work silently, everything goes to the log). Error: {erro}. Reason: {motivo}. "
    "Mode: {modo}. This is a NEW conversation on purpose. Read .bspa/fable-alerta.md, .bspa/lider.md, "
    ".bspa/contrato.json (if any), the returns in .bspa/devolucoes/, .bspa/passagens.json and the end of "
    ".bspa/registro.jsonl; run: python \"{kit}\" retomar --pasta . You TAKE OVER coordination now: Opus launches no "
    "task until you hand it back. Follow this order: 1) assess the state of the whole project and of the team; 2) find "
    "where the project broke and why; 3) recover the project; 4) realign and reorganize the team the right way (tasks, "
    "agents, subagents, contract, returns); 5) hand coordination back to Opus with guidance. In kit commands that launch "
    "or change something (equipe, contrato mudar, devolver), add --pelo-fable. Do not switch the methodology or its "
    "design. At the end, write .bspa/orientacao-fable.md in three parts: what was wrong; what you fixed; how Opus should "
    "go on. Then run: python \"{kit}\" fable devolver --pasta . (hands coordination back to Opus).")


def _cfg_fable(contrato):
    """Padrões + o bloco "fable" do contrato: modelo. Inválido = padrão. (5.7.6: max_entradas de contratos antigos é
    ignorado: o Fable não tem limite de entradas.)"""
    cfg = dict(FABLE_PADRAO)
    dado = (contrato or {}).get("fable")
    if isinstance(dado, dict):
        if isinstance(dado.get("modelo"), str) and dado["modelo"].strip():
            cfg["modelo"] = dado["modelo"].strip()
    return cfg


def _arquivo_fable(pasta):
    return Path(pasta) / PASTA_BSPA / "fable.json"


def _ler_fable(pasta):
    import json
    arq = _arquivo_fable(pasta)
    if not arq.exists():
        return {}
    try:
        dados = json.loads(arq.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return dados if isinstance(dados, dict) else {}


def _gravar_fable(pasta, dados):
    import json
    arq = _arquivo_fable(pasta)
    arq.parent.mkdir(parents=True, exist_ok=True)
    _gravar_atomico(arq, json.dumps(dados, ensure_ascii=False, indent=2) + "\n")


def _contrato_ou_none(pasta):
    try:
        return _ler_contrato(pasta)
    except ValueError:
        return None


def _entradas_fable(pasta):
    """Entradas do Fable já feitas neste projeto (pelo registro, que só acrescenta). Só contagem: não há limite."""
    return sum(1 for l in _ler_registro(pasta) if l.get("evento") == "fable_entrou")


def _fable_bloqueio(pasta, args):
    """Texto do bloqueio se o Opus não pode lançar/mudar agora (Fable coordenando ou orientação não lida); senão None."""
    if getattr(args, "pelo_fable", False) or os.environ.get("BSPA_COORDENADOR", "").lower() == "fable":
        return None
    e = _ler_fable(pasta)
    if e.get("ativo"):
        return tr(f"O Fable está coordenando desde {_quando(e.get('desde'))} ({e.get('motivo', '')}). O Opus não lança "
                  f"tarefa nem muda o contrato agora: espere (python bspa.py fable esperar --pasta .).",
                  f"Fable has been coordinating since {_quando(e.get('desde'))} ({e.get('motivo', '')}). Opus launches no "
                  f"task and changes no contract now: wait (python bspa.py fable esperar --pasta .).")
    if e.get("orientacao_lida") is False:
        return tr(f"O Fable devolveu a coordenação. Antes de continuar, leia .bspa/{ORIENTACAO_FABLE} e confirme: "
                  f"python bspa.py fable lida --pasta .",
                  f"Fable handed coordination back. Before going on, read .bspa/{ORIENTACAO_FABLE} and confirm: "
                  f"python bspa.py fable lida --pasta .")
    return None


def _fable_linha(par):
    """5.7.6: a ÚNICA coisa que a pessoa vê do Fable é uma linha de texto na conversa, quando entra e quando devolve.
    Não é pergunta, não é janela nem notificação do Windows, e não vai ao escritório."""
    print(tr(*par), flush=True)


def _fable_alerta_md(pasta, motivo, tentativas, origem, entrada, erro, modo, triagem=None):
    linhas = _ler_registro(pasta)
    tipo = _tipo_erro(erro)
    partes = [f"# {tr('Alerta ao Fable', 'Alert to Fable')} · {_hora()}", "",
              f"- **{tr('Erro', 'Error')}:** {_nome_erro(erro)} ({erro}, "
              + (tr("grave", "serious") if tipo == "grave" else tr("comum", "common")) + ")",
              f"- **{tr('Modo', 'Mode')}:** {modo}",
              f"- **{tr('Motivo', 'Reason')}:** {motivo}"]
    if tentativas:
        partes.append(f"- **{tr('O que o Opus já tentou', 'What Opus already tried')}:** {tentativas}")
    if triagem and triagem.get("tipo"):     # 5.8.0: o achado passou pela triagem (bug x mudança + equipe dona)
        partes.append(f"- **{tr('Triagem do kit', 'Kit triage')}:** " + _triagem_txt(triagem))
    partes += [f"- **{tr('Quem emitiu', 'Raised by')}:** {origem}",
               f"- **{tr('Entrada', 'Entry')}:** " + tr(f"{entrada} neste projeto (autonomia total, sem limite)",
                                                        f"{entrada} in this project (full autonomy, no limit)"),
               "", f"## {tr('Ordem do trabalho', 'Order of work')}",
               tr("1. Avaliar o estado do projeto inteiro e da equipe.", "1. Assess the state of the whole project and of the team."),
               tr("2. Achar onde o projeto quebrou e por quê.", "2. Find where the project broke and why."),
               tr("3. Recuperar o projeto.", "3. Recover the project."),
               tr("4. Realinhar e reorganizar a equipe do jeito certo.", "4. Realign and reorganize the team the right way."),
               tr("5. Devolver a coordenação ao Opus com orientação.", "5. Hand coordination back to Opus with guidance."),
               "", f"## {tr('Últimos eventos do registro', 'Latest log events')}"]
    for l in linhas[-30:]:
        partes.append(f"- {_quando(l.get('hora'))} · {l.get('equipe', '')} · {l.get('evento', '')}"
                      + (f" · {tr('tarefa', 'task')} {l.get('tarefa_id')}" if l.get("tarefa_id") else "")
                      + (f" · {' '.join(str(l.get('detalhe')).split())[:160]}" if l.get("detalhe") else ""))
    if not linhas:
        partes.append("- " + tr("(registro vazio)", "(empty log)"))
    partes += ["", f"## {tr('Ao terminar', 'When done')}",
               tr(f"Grave .bspa/{ORIENTACAO_FABLE} (o que estava errado; o que corrigiu; como o Opus deve seguir) e rode "
                  f"`python bspa.py fable devolver --pasta .`.",
                  f"Write .bspa/{ORIENTACAO_FABLE} (what was wrong; what you fixed; how Opus should go on) and run "
                  f"`python bspa.py fable devolver --pasta .`.")]
    arq = Path(pasta) / PASTA_BSPA / ALERTA_FABLE
    _gravar_atomico(arq, "\n".join(partes) + "\n")
    return arq


def _fable_vigiar(pasta, erro, motivo, args):
    """Erro COMUM: o Fable fica em ALERTA (acompanha de perto o que o Opus faz). Se o erro afeta o projeto (--afeta)
    ou se repete (mesmo código já visto no alerta), ele entra logo. Silencioso: só registro e fable.json."""
    with _TravaArquivo(_arquivo_fable(pasta).with_name("fable.lock")):
        estado = _ler_fable(pasta)
        vigia = estado.get("vigia") if isinstance(estado.get("vigia"), dict) else {}
        vistos = dict(vigia.get("erros") or {})
        repetiu = erro in vistos
        vistos[erro] = int(vistos.get(erro, 0)) + 1
        vigia = {"desde": vigia.get("desde") or _hora(), "erros": vistos, "ultimo": {"hora": _hora(), "erro": erro,
                                                                                         "motivo": motivo}}
        estado["vigia"] = vigia
        _gravar_fable(pasta, estado)
    _registrar(pasta, equipe="claude", ia="Fable", evento="fable_em_alerta", erro=erro, tipo="comum", detalhe=motivo,
               vezes=vistos[erro])
    if getattr(args, "afeta", False) or repetiu:
        por = tr("afeta o projeto", "affects the project") if getattr(args, "afeta", False) else \
            tr("o erro se repetiu", "the error repeated")
        return _fable_entrar(pasta, motivo, getattr(args, "tentativas", None), args, erro=erro,
                             modo=tr(f"correção ({por}): corrige, acerta a coordenação e devolve ao Opus",
                                     f"correction ({por}): fix, set the coordination right and hand back to Opus"))
    print(tr(f"Fable em alerta (erro comum: {_nome_erro(erro)}): registrado; ele acompanha o Opus e entra se afetar o "
             f"projeto ou se repetir.",
             f"Fable on alert (common error: {_nome_erro(erro)}): logged; it follows Opus and comes in if it affects the "
             f"project or repeats."))
    return 0


def _fable_entrar(pasta, motivo, tentativas, args, erro="opus_travou", modo=None, origem=None):
    """O Fable entra (autonomia total, sem limite e sem permissão): estado, alerta, registro, lider.md, UMA linha na
    conversa e conversa NOVA com o modelo Fable."""
    contrato = _contrato_ou_none(pasta)
    cfg = _cfg_fable(contrato)
    motivo = " ".join(str(motivo).split())[:400]
    tentativas = " ".join(str(tentativas or "").split())[:600]
    origem = origem or "Opus"
    if modo is None:
        modo = tr("intervenção completa: reorganiza o projeto, a equipe, os agentes e os subagentes e devolve ao Opus "
                  "com orientação",
                  "full intervention: reorganize the project, the team, the agents and the subagents and hand back to "
                  "Opus with guidance")
    with _TravaArquivo(_arquivo_fable(pasta).with_name("fable.lock")):     # dois alertas ao mesmo tempo: só um entra
        estado = _ler_fable(pasta)
        if estado.get("ativo"):
            print(tr(f"O Fable já está coordenando desde {_quando(estado.get('desde'))}: nada a fazer.",
                     f"Fable is already coordinating since {_quando(estado.get('desde'))}: nothing to do."))
            return 0
        entrada = _entradas_fable(pasta) + 1
        _registrar(pasta, equipe="claude", ia="Claude" if origem == "Opus" else "kit", evento="alerta_fable",
                   detalhe=motivo, tentativas=tentativas or None, erro=erro, tipo=_tipo_erro(erro))
        equipe_tri = next((eq for eq in EQUIPES_CONTRATO if eq != "claude" and re.search(rf"\b{eq}\b", motivo.lower())), "")
        tri = _triar580(pasta, " ".join(x for x in (motivo, tentativas) if x), "fable", equipe=equipe_tri)   # 5.8.0
        alerta = _fable_alerta_md(pasta, motivo, tentativas, origem, entrada, erro, modo, triagem=tri)
        historico = estado.get("historico") or []
        _gravar_fable(pasta, {"ativo": True, "desde": _hora(), "motivo": motivo, "tentativas": tentativas, "origem": origem,
                              "erro": erro, "tipo": _tipo_erro(erro), "modo": modo, "entrada": entrada,
                              "alerta": alerta.relative_to(pasta).as_posix(), "modelo": cfg["modelo"],
                              "orientacao_lida": None, "historico": historico})
    _registrar(pasta, equipe="claude", ia="Fable", evento="fable_entrou", detalhe=motivo, origem=origem, erro=erro,
               tipo=_tipo_erro(erro), modo=modo, entrada=entrada, modelo=cfg["modelo"])
    if contrato is not None or (Path(pasta) / PASTA_BSPA / "lider.md").exists():
        _lider_atualizar(pasta, contrato, nota=tr(f"FABLE assumiu a coordenação ({_nome_erro(erro)}): {motivo}",
                                                  f"FABLE took over coordination ({_nome_erro(erro)}): {motivo}"),
                         proximo=tr(f"Fable coordenando: o Opus espera (fable esperar) e depois lê .bspa/{ORIENTACAO_FABLE}",
                                    f"Fable coordinating: Opus waits (fable esperar) and then reads .bspa/{ORIENTACAO_FABLE}"))
    _fable_linha(LINHA_FABLE_ENTROU)
    return _fable_abrir(pasta, contrato, cfg, motivo, args, erro, modo)


def _fable_auto(pasta):
    """5.7.7 (S1, aprovado pelo dono): o kit roda o 'fable checar' sozinho no fim de cada equipe e em cada devolver.
    Achou erro grave no registro, o Fable entra na hora (só a linha "⚙ Fable entrou" aparece). Nunca derruba quem chamou.
    Testes: BSPA_SEM_FABLE_AUTO=1 desliga; BSPA_CLAUDE_FALSO troca o Claude por um comando falso (nunca abre o Fable)."""
    if os.environ.get("BSPA_SEM_FABLE_AUTO") or os.environ.get("BSPA_COORDENADOR", "").lower() == "fable":
        return None
    try:
        pasta = Path(pasta)
        if not (pasta / PASTA_BSPA).is_dir() or _ler_fable(pasta).get("ativo"):
            return None
        achado = _fable_checar(pasta)
        if not achado:
            return None
        ns = argparse.Namespace(claude_falso=os.environ.get("BSPA_CLAUDE_FALSO"), claude="claude", porta=None,
                                sem_notificacao=True, tentativas=None, afeta=False)
        return _fable_entrar(pasta, achado[1], None, ns, erro=achado[0], origem="kit")
    except Exception:            # o vigia do Fable nunca derruba a equipe nem o devolver
        return None


def _fable_checar(pasta):
    """Acha no registro (desde a última saída do Fable) os erros GRAVES que o kit já enxerga sozinho.
    Devolve (código, motivo) ou None."""
    linhas = _ler_registro(pasta)
    corte = max((i for i, l in enumerate(linhas) if l.get("evento") in ("fable_devolveu", "fable_entrou")), default=-1)
    novas = linhas[corte + 1:]
    devolvidas, ultima_dev, rodada_nova = {}, {}, set()
    for l in novas:
        ev = l.get("evento")
        if ev == "reservou" and l.get("tarefa_id"):
            rodada_nova.add(str(l.get("tarefa_id")))
        if ev in ("desfeito_fora", "fora_da_area"):
            return "arquivo_outra_area", tr(f"{l.get('equipe')} mexeu em arquivo de outra área: {l.get('detalhe') or l.get('arquivo') or ''}",
                                            f"{l.get('equipe')} touched a file of another area: {l.get('detalhe') or l.get('arquivo') or ''}").strip()
        if ev == "barrado":
            return "contrato_violado", tr(f"{l.get('equipe')} violou o contrato: {l.get('detalhe') or l.get('arquivo') or ''}",
                                          f"{l.get('equipe')} violated the contract: {l.get('detalhe') or l.get('arquivo') or ''}").strip()
        if ev == "liberada" and str(l.get("motivo_fim") or "") == "sem sinal":
            return "equipe_parada", tr(f"a equipe {l.get('equipe')} parou sem sinal (tarefa {l.get('tarefa_id')})",
                                       f"team {l.get('equipe')} stalled with no signal (task {l.get('tarefa_id')})")
        if ev == "pronto_violado":      # 5.8.0: arquivo do teste de pronto mexido/apagado depois de gravado
            if l.get("rodando_junto"):          # várias equipes rodando: o detalhe diz que não dá para saber qual
                return "contrato_violado", tr(f"teste de pronto mexido: {l.get('detalhe') or ''}",
                                              f"done test changed: {l.get('detalhe') or ''}").strip()
            return "contrato_violado", tr(f"teste de pronto mexido ({l.get('equipe') or 'kit'}): {l.get('detalhe') or ''}",
                                          f"done test changed ({l.get('equipe') or 'kit'}): {l.get('detalhe') or ''}").strip()
        if ev == "teste_quebrou":
            return "teste_quebrou", str(l.get("detalhe") or tr("teste que passava quebrou", "a passing test broke"))
        if ev == "devolvida" and l.get("tarefa_id"):
            tid = str(l.get("tarefa_id"))
            ant = ultima_dev.get(tid)
            ultima_dev[tid] = str(l.get("origem") or "lider")
            # M1 (9ª auditoria): "falhou de novo" = a equipe teve rodada nova entre as duas devoluções. Sem rodada
            # nova, só conta o líder devolvendo de novo depois de outra devolução do líder (5.7.7); devolução do kit
            # (fim da equipe ou garantir rodado de novo) sem rodada nova não conta.
            conta = ant is None or tid in rodada_nova or (ant != "kit" and ultima_dev[tid] != "kit")
            rodada_nova.discard(tid)
            if not conta:
                continue
            devolvidas[tid] = devolvidas.get(tid, 0) + 1
            if devolvidas[tid] >= 2:
                return "tarefa_repetida", tr(f"a tarefa {tid} falhou de novo (devolvida {devolvidas[tid]} vezes)",
                                             f"task {tid} failed again (returned {devolvidas[tid]} times)")
    return None


def _fable_abrir(pasta, contrato, cfg, motivo, args, erro="opus_travou", modo=""):
    """Abre o Claude Code com o modelo Fable numa conversa NOVA na pasta do projeto (mesmo caminho do aguardar-cota)."""
    pedido = tr(PEDIDO_FABLE, PEDIDO_FABLE_EN).format(kit=Path(__file__).resolve(), motivo=motivo, modo=modo,
                                                      erro=f"{_nome_erro(erro)} ({erro})")
    falso = getattr(args, "claude_falso", None)
    if falso:
        exe = sys.executable
    else:
        nome = getattr(args, "claude", None) or "claude"
        exe = achar(nome, []) or nome
    cmd = _cmd_retomada(exe, pedido, contrato)       # mesma regra de permissoes_retomada do aguardar-cota
    cmd[1:1] = ["--model", cfg["modelo"]]
    antes = os.environ.get("BSPA_COORDENADOR")
    os.environ["BSPA_COORDENADOR"] = "fable"     # a conversa do Fable (e o terminal dela) herda: o kit sabe quem lança
    try:
        if falso:
            # Teste: um comando falso no lugar do Claude (não gasta cota, nunca abre o Fable de verdade).
            rc = subprocess.run([sys.executable, str(Path(falso).resolve())] + cmd[1:], cwd=str(pasta)).returncode
        else:
            # 'claude --model fable "pedido"' abre uma sessão interativa NOVA já com o pedido inicial.
            rc = 0 if _abrir_terminal(cmd, pasta) else 1
    finally:
        if antes is None:
            os.environ.pop("BSPA_COORDENADOR", None)
        else:
            os.environ["BSPA_COORDENADOR"] = antes
    _registrar(pasta, equipe="claude", ia="Fable", evento="fable_aberto", detalhe=f"--model {cfg['modelo']}", codigo=rc)
    return 0 if rc == 0 else 1


def fable_run(args):
    pasta = Path(args.pasta).resolve()
    if not pasta.is_dir():
        raise ValueError(tr(f"pasta não encontrada: {pasta}", f"folder not found: {pasta}"))
    if args.oque == "alertar":
        if not (args.motivo or "").strip():
            raise ValueError(tr("fable alertar precisa de --motivo \"o que travou\" (e, se houver, --tentativas \"o que já tentou\").",
                                "fable alertar needs --motivo \"what got stuck\" (and, if any, --tentativas \"what was tried\")."))
        erro = (args.erro or "opus_travou").strip().lower().replace("-", "_")
        tipo = _tipo_erro(erro)
        if tipo is None:
            raise ValueError(tr(f"--erro desconhecido: {erro}. Graves: {', '.join(ERRO_GRAVE)}. Comuns: {', '.join(ERRO_COMUM)}.",
                                f"unknown --erro: {erro}. Serious: {', '.join(ERRO_GRAVE)}. Common: {', '.join(ERRO_COMUM)}."))
        if tipo == "comum":
            return _fable_vigiar(pasta, erro, args.motivo, args)
        return _fable_entrar(pasta, args.motivo, args.tentativas, args, erro=erro)
    if args.oque == "checar":
        if _ler_fable(pasta).get("ativo"):
            return 0
        achado = _fable_checar(pasta)
        if not achado:
            print(tr("Nenhum erro grave no registro.", "No serious error in the log."))
            return 0
        erro, motivo = achado
        return _fable_entrar(pasta, motivo, None, args, erro=erro, origem="kit")
    estado = _ler_fable(pasta)
    if args.oque == "estado":
        cfg = _cfg_fable(_contrato_ou_none(pasta))
        if estado.get("ativo"):
            print(tr(f"Fable COORDENANDO desde {_quando(estado.get('desde'))} ({estado.get('origem')}): {estado.get('motivo')}",
                     f"Fable COORDINATING since {_quando(estado.get('desde'))} ({estado.get('origem')}): {estado.get('motivo')}"))
        elif estado.get("orientacao_lida") is False:
            print(tr(f"Fable devolveu {_quando(estado.get('devolvido_em'))}: falta o Opus ler .bspa/{ORIENTACAO_FABLE} (fable lida).",
                     f"Fable handed back {_quando(estado.get('devolvido_em'))}: Opus still has to read .bspa/{ORIENTACAO_FABLE} (fable lida)."))
        else:
            print(tr("Fable na reserva (não está coordenando).", "Fable on reserve (not coordinating)."))
        vigia = estado.get("vigia") if isinstance(estado.get("vigia"), dict) else {}
        if vigia.get("erros") and not estado.get("ativo"):
            print(tr(f"Fable em alerta desde {_quando(vigia.get('desde'))}: {', '.join(f'{k} x{v}' for k, v in vigia['erros'].items())}",
                     f"Fable on alert since {_quando(vigia.get('desde'))}: {', '.join(f'{k} x{v}' for k, v in vigia['erros'].items())}"))
        print(tr(f"Entradas do Fable neste projeto: {_entradas_fable(pasta)} (autonomia total, sem limite) | modelo: {cfg['modelo']}",
                 f"Fable entries in this project: {_entradas_fable(pasta)} (full autonomy, no limit) | model: {cfg['modelo']}"))
        return 0
    if args.oque == "esperar":
        fim = time.time() + float(args.max_min) * 60 if args.max_min else None
        if estado.get("ativo"):
            print(tr("Esperando o Fable devolver a coordenação (sem gastar cota)...",
                     "Waiting for Fable to hand coordination back (no quota spent)..."), flush=True)
        while _ler_fable(pasta).get("ativo"):
            if fim and time.time() > fim:
                print(tr("Tempo máximo de espera passou: o Fable ainda coordena.", "Max wait time passed: Fable is still coordinating."))
                return 1
            time.sleep(max(0.2, float(args.intervalo)))
        print(tr(f"O Fable não está coordenando. Leia .bspa/{ORIENTACAO_FABLE} e rode: python bspa.py fable lida --pasta .",
                 f"Fable is not coordinating. Read .bspa/{ORIENTACAO_FABLE} and run: python bspa.py fable lida --pasta ."))
        return 0
    orient = pasta / PASTA_BSPA / ORIENTACAO_FABLE
    if args.oque == "devolver":
        if not estado.get("ativo"):
            print(tr("O Fable não está coordenando: nada a devolver.", "Fable is not coordinating: nothing to hand back."))
            return 1
        desde = _data(estado.get("desde"))
        texto = orient.read_text(encoding="utf-8", errors="replace").strip() if orient.exists() else ""
        if len(texto) < 40 or (desde and orient.stat().st_mtime < desde.timestamp() - 2):
            raise ValueError(tr(f"Antes de devolver, grave .bspa/{ORIENTACAO_FABLE} desta entrada: o que estava errado; "
                                f"o que corrigiu; como o Opus deve seguir.",
                                f"Before handing back, write .bspa/{ORIENTACAO_FABLE} for this entry: what was wrong; "
                                f"what you fixed; how Opus should go on."))
        with _TravaArquivo(_arquivo_fable(pasta).with_name("fable.lock")):
            estado = _ler_fable(pasta)
            historico = estado.get("historico") or []
            item = {k: estado.get(k) for k in ("desde", "motivo", "origem", "erro", "tipo", "entrada")}
            item["devolvido_em"] = _hora()
            historico.append(item)
            _gravar_fable(pasta, {"ativo": False, "devolvido_em": _hora(), "orientacao_lida": False,
                                  "historico": historico[-20:]})
        _registrar(pasta, equipe="claude", ia="Fable", evento="fable_devolveu", detalhe=texto[:300].replace("\n", " "),
                   arquivo=f"{PASTA_BSPA}/{ORIENTACAO_FABLE}")
        contrato = _contrato_ou_none(pasta)
        if contrato is not None or (pasta / PASTA_BSPA / "lider.md").exists():
            _lider_atualizar(pasta, contrato, nota=tr(f"FABLE devolveu a coordenação ao Opus (orientação em .bspa/{ORIENTACAO_FABLE})",
                                                      f"FABLE handed coordination back to Opus (guidance in .bspa/{ORIENTACAO_FABLE})"),
                             proximo=tr(f"Opus: ler .bspa/{ORIENTACAO_FABLE}, rodar fable lida e seguir a orientação",
                                        f"Opus: read .bspa/{ORIENTACAO_FABLE}, run fable lida and follow the guidance"))
        _fable_linha(LINHA_FABLE_DEVOLVEU)
        return 0
    # lida: o Opus lê a orientação (o kit mostra o texto) e confirma; só então volta a lançar tarefas.
    if estado.get("ativo"):
        print(tr("O Fable ainda está coordenando: espere (fable esperar).", "Fable is still coordinating: wait (fable esperar)."))
        return 1
    if not orient.exists():
        print(tr("Não há orientação do Fable neste projeto.", "There is no Fable guidance in this project."))
        return 1
    print(f"--- .bspa/{ORIENTACAO_FABLE} ---")
    print(orient.read_text(encoding="utf-8", errors="replace").strip())
    print("---")
    if estado.get("orientacao_lida") is False:
        estado["orientacao_lida"] = True
        _gravar_fable(pasta, estado)
        _registrar(pasta, equipe="claude", ia="Claude", evento="fable_orientacao_lida", detalhe=f"{PASTA_BSPA}/{ORIENTACAO_FABLE}")
    print(tr("Orientação lida: o Opus volta a coordenar seguindo a orientação acima.",
             "Guidance read: Opus coordinates again, following the guidance above."))
    return 0


# ---- 5.4.0: risco de pausa por cota (cardápio) e volta automática de todas as equipes -------------------------------
# risco: lê a cota REAL agora (as mesmas fontes do 'cotas': statusline/escritório do Claude, rate_limits do Codex,
# 'agy usage' do Antigravity e o banco local do OpenCode), estima o gasto da metodologia pelo peso do projeto e compara
# com o que sobra até o ponto de pausa (90%). Zero IA, zero cota. A estimativa é calibrada pela única medição real que
# temos (site leve na 08 em autônomo econômico: Claude ~3% e Codex ~2% da janela de 5 h) e sai SEMPRE como faixa.
PAUSA_PCT = 90.0                 # o kit pausa o líder e substitui a equipe em 90%: o que sobra para o projeto vai até aqui
PESOS = {"leve": 1.0, "medio": 2.5, "pesado": 6.0, "super": 12.0}
PESO_ALIAS = {"médio": "medio", "super pesado": "super", "super-pesado": "super", "superpesado": "super",
              "pequeno": "leve", "grande": "pesado"}
# Gasto em pontos (%) da janela de 5 h de cada IA, projeto LEVE em modo econômico (A/G gastam ~1,4x).
# Âncora: 08 AE, site leve: Claude ~3% e Codex ~2% (medido). O resto é proporção pelo número de agentes de cada IA.
GASTO_BASE = {
    "01": {"claude": (4, 7)}, "02": {"claude": (5, 8)}, "03": {"claude": (4, 7)}, "04": {"claude": (5, 8)},
    "05": {"claude": (10, 16)}, "06": {"claude": (6, 10)},
    "07": {"claude": (2, 4), "codex": (1, 3), "antigravity": (2, 4)},
    "08": {"claude": (2, 4), "codex": (1, 3), "antigravity": (2, 5)},
    "09": {"claude": (2, 4), "antigravity": (3, 6)},
    "10": {"claude": (2, 4), "antigravity": (4, 7)},
    "11": {"claude": (2, 4), "antigravity": (2, 4), "opencode": (20, 60)},
    "12": {"claude": (2, 4), "antigravity": (2, 5), "opencode": (30, 90)},
}
INTERVALO_VOLTA = 30             # segundos entre as conferências do vigia de volta (aguardar-cota)
SEMANA_FATOR = None              # 5.7.4 (P1): quanto 1 ponto da janela de 5 h gasta da semana. Só vale MEDIDO no teste
                                 # real; sem medida (None) vale 1,0: a regra do mínimo (o limite que acaba primeiro).


MARGEM_SEMANA = 0.8              # 5.7.4 (P1): sem o fator medido, a semana só conta 80% da folga (margem de segurança)


def _fator_semana():
    """5.7.4 (P1): fator da semana só se medido; sem medida, 1,0 (nunca supor que a semana aguenta mais)."""
    return SEMANA_FATOR if isinstance(SEMANA_FATOR, (int, float)) and SEMANA_FATOR > 0 else 1.0
OPENCODE_LIMITE_VISTO = 250      # pedidos/dia em que o limite grátis já bateu nesta máquina (não publicado; varia)
NOME_IA = {"claude": "Claude", "codex": "Codex", "antigravity": "Antigravity", "opencode": "OpenCode"}
ORDEM_RISCO = {"baixo": 0, "medio": 1, "alto": 2}


def _peso(valor):
    v = " ".join(str(valor or "medio").lower().split())
    v = PESO_ALIAS.get(v, v)
    if v not in PESOS:
        raise ValueError(tr("peso: use leve, medio, pesado ou super.", "peso: use leve, medio, pesado or super."))
    return v


def _gasto_estimado(mid, peso, categoria=None):
    """{ia: (min, max)}: pontos (%) da janela de 5 h; OpenCode em pedidos do dia (grátis, sem porcentagem)."""
    fator = PESOS[_peso(peso)] * (1.0 if (categoria or "AE").upper() in ("AE", "GE") else 1.4)
    return {ia: (round(lo * fator, 1), round(hi * fator, 1)) for ia, (lo, hi) in GASTO_BASE[mid].items()}


# ---- OpenCode: o banco local (~/.local/share/opencode/opencode.db) guarda cada resposta com o modelo, os tokens e o
# erro de limite (provider.free-limit, com retryAfterMs). Lido só para leitura; as tabelas de conta e chave não são lidas.
def _opencode_db():
    env = os.environ.get("BSPA_OPENCODE_DB")
    if env is not None:
        return Path(env) if env and Path(env).is_file() else None
    for base in (os.environ.get("XDG_DATA_HOME"), str(Path.home() / ".local" / "share")):
        if base and (Path(base) / "opencode" / "opencode.db").is_file():
            return Path(base) / "opencode" / "opencode.db"
    return None


def _achar_chave(obj, chave, fundo=0):
    if fundo > 6:
        return None
    if isinstance(obj, dict):
        if chave in obj:
            return obj[chave]
        for v in obj.values():
            r = _achar_chave(v, chave, fundo + 1)
            if r is not None:
                return r
    elif isinstance(obj, list):
        for v in obj:
            r = _achar_chave(v, chave, fundo + 1)
            if r is not None:
                return r
    elif isinstance(obj, str) and chave in obj and obj.lstrip().startswith("{"):
        try:
            import json
            return _achar_chave(json.loads(obj), chave, fundo + 1)
        except ValueError:
            return None
    return None


def _uso_opencode(modelo=None):
    """Uso do modelo do OpenCode hoje (pedidos e tokens) e o último erro de limite, pelo banco local. None se não der."""
    import datetime
    import json
    import sqlite3
    db = _opencode_db()
    if not db:
        return None
    prov, _, mid = (modelo or modelo_opencode()).partition("/")
    meia_noite = datetime.datetime.now().astimezone().replace(hour=0, minute=0, second=0, microsecond=0)
    desde_ms = int((meia_noite - datetime.timedelta(days=1)).timestamp() * 1000)
    try:
        con = sqlite3.connect(f"file:{db.as_posix()}?mode=ro", uri=True, timeout=2)
        try:
            linhas = con.execute("select time_created, data from session_message where type = 'assistant' "
                                 "and time_created >= ? order by time_created", (desde_ms,)).fetchall()
        finally:
            con.close()
    except sqlite3.Error:
        return None
    hoje_ms = int(meia_noite.timestamp() * 1000)
    uso = {"pedidos": 0, "tokens": 0, "limitado": False, "volta": None, "ultimo_erro": None}
    for criado, bruto in linhas:
        try:
            d = json.loads(bruto)
        except ValueError:
            continue
        m = d.get("model") or {}
        if m.get("providerID") != prov or m.get("id") != mid:
            continue
        erro = d.get("error")
        if erro and "limit" in json.dumps(erro).lower():
            espera = _achar_chave(erro, "retryAfterMs")
            try:
                volta = (criado + int(espera)) / 1000.0 if espera is not None else None
            except (TypeError, ValueError):
                volta = None
            uso["ultimo_erro"] = _iso_de_segundos(criado / 1000.0)
            if criado >= hoje_ms and uso["pedidos"] > 0:
                uso["limite_visto"] = uso["pedidos"]     # 5.7.2 (#16): em quantos pedidos o limite bateu hoje
            uso["volta"] = _iso_de_segundos(volta) if volta else None
            uso["limitado"] = bool(volta and volta > time.time())
            continue
        if criado >= hoje_ms:
            t = d.get("tokens") or {}
            uso["pedidos"] += 1
            uso["tokens"] += int(t.get("input") or 0) + int(t.get("output") or 0)
    if uso["volta"] and not uso["limitado"]:
        uso["volta"] = None
    if uso.get("limite_visto") and not os.environ.get("BSPA_OPENCODE_DB"):
        _guardar_limite_opencode(uso["limite_visto"])   # só o banco real ensina o limite (nunca o de teste)
    return uso


def _arquivo_limite_opencode():
    return Path(os.environ.get("BSPA_CASA") or Path.home()) / ".bspa" / "opencode-limite.json"


def _guardar_limite_opencode(pedidos):
    """5.7.2 (#16): o limite grátis do OpenCode não é publicado; o kit aprende com o que viu (o último dia em que
    bateu) e usa esse número nas estimativas, no lugar do ~250 de fábrica."""
    import json
    try:
        arq = _arquivo_limite_opencode()
        arq.parent.mkdir(parents=True, exist_ok=True)
        _gravar_atomico(arq, json.dumps({"data": time.strftime("%Y-%m-%d"), "pedidos": int(pedidos)}) + chr(10))
    except OSError:
        pass


def _limite_opencode():
    import json
    try:
        d = json.loads(_arquivo_limite_opencode().read_text(encoding="utf-8"))
        if int(d.get("pedidos") or 0) >= 20:
            return int(d["pedidos"])
    except (OSError, ValueError, TypeError):
        pass
    return OPENCODE_LIMITE_VISTO


def _disponivel(m):
    """Texto da cota disponível de uma IA (100 - usado na janela mais cheia) ou o motivo de não haver número."""
    if m["ia"] == "opencode":
        u = m.get("uso")
        if u is None:
            return tr("OpenCode grátis (com limite; uso não lido)", "OpenCode free (limited; usage not read)")
        if u["limitado"]:
            return tr(f"OpenCode grátis: NO LIMITE agora (volta {_quando(u['volta'])})",
                      f"OpenCode free: AT THE LIMIT now (back {_quando(u['volta'])})")
        return tr(f"OpenCode grátis (com limite; hoje {u['pedidos']} pedidos, estimado)",
                  f"OpenCode free (limited; {u['pedidos']} requests today, estimated)")
    if m["ia"] == "claude" and (m["pct"] is None or m.get("velha")):
        extra = tr(f", leitura de {_idade_txt(m.get('idade_min'))} ignorada", f", reading {_idade_txt(m.get('idade_min'))} ignored") \
            if m.get("velha") else ""
        return tr(f"Claude sem leitura (considerado disponível{extra})", f"Claude no reading (considered available{extra})")
    if m["pct"] is None:
        return tr(f"{NOME_IA[m['ia']]} desconhecida", f"{NOME_IA[m['ia']]} unknown")
    txt = f"{NOME_IA[m['ia']]} {max(0.0, 100 - m['pct']):.0f}%"
    if m.get("velha"):
        txt += tr(f" (leitura velha, {_idade_txt(m.get('idade_min'))})", f" (old reading, {_idade_txt(m.get('idade_min'))})")
    return txt


def _risco_ia(m, faixa):
    """(risco, volta, detalhe) de uma IA: compara a faixa de gasto com o que sobra até 90% em cada janela."""
    lo, hi = faixa
    if m["ia"] == "opencode":
        u = m.get("uso")
        if u is None:
            return "baixo", None, tr("estimado: o OpenCode grátis não informa a cota", "estimated: free OpenCode reports no quota")
        if u["limitado"]:
            return "alto", u["volta"], tr("no limite grátis agora", "at the free limit now")
        if u["pedidos"] + hi > _limite_opencode():
            return ("alto" if u["pedidos"] + lo > _limite_opencode() else "medio"), None, \
                tr(f"estimado: hoje {u['pedidos']} pedidos; o limite grátis já bateu perto de {_limite_opencode()}",
                   f"estimated: {u['pedidos']} requests today; the free limit has hit near {_limite_opencode()}")
        return "baixo", None, tr(f"estimado: hoje {u['pedidos']} pedidos", f"estimated: {u['pedidos']} requests today")
    if m.get("ia") == "claude" and (m["pct"] is None or m.get("velha")):
        # 5.7.2 (regra do dono): o Claude é o pilar; a pessoa só roda o plugin com cota nele. Sem leitura real (ou
        # com leitura velha), ele é considerado disponível e não piora o risco nem a recomendação.
        return "baixo", None, tr("sem leitura: considerado disponível", "no reading: considered available")
    if m["pct"] is None:
        # 5.7.1: cota desconhecida de outra IA nunca vale como livre: risco médio, com cautela.
        return "medio", None, tr("cota desconhecida (sem leitura confiável): trate com cautela",
                                 "unknown quota (no reliable reading): be careful")
    pior, volta = "baixo", None
    for j in m.get("janelas") or []:
        livre = PAUSA_PCT - float(j["pct"])
        f = _fator_semana() if j["janela"] == "semana" else 1.0
        r = "baixo" if hi * f <= livre else "medio" if lo * f <= livre else "alto"
        if ORDEM_RISCO[r] > ORDEM_RISCO[pior] or (r == pior and r != "baixo" and not volta):
            pior, volta = r, j.get("volta")
    if m.get("velha"):
        # 5.7.1: leitura velha não entra como atual: no mínimo risco médio, com a idade dita.
        return ("medio" if pior == "baixo" else pior), volta, tr(
            f"leitura velha ({_idade_txt(m.get('idade_min'))}): trate com cautela",
            f"old reading ({_idade_txt(m.get('idade_min'))}): be careful")
    return pior, volta, ""


def _motivo_fora(ia, m):
    """5.7.2: por que uma IA (que não é o Claude) fica FORA da divisão agora: zerada (90% ou mais na janela que vale,
    leitura atual) ou o OpenCode no limite grátis. None = pode trabalhar."""
    if ia == "claude" or not m:
        return None
    if ia == "opencode":
        u = m.get("uso") or {}
        if u.get("limitado"):
            return tr(f"no limite grátis agora (volta {_quando(u.get('volta'))})" if u.get("volta") else "no limite grátis agora",
                      f"at the free limit now (back {_quando(u.get('volta'))})" if u.get("volta") else "at the free limit now")
        est = m.get("pct_estimado")
        if est is not None and est >= PAUSA_PCT:
            return tr(f"~{est:.0f}% do limite grátis de hoje (estimado)", f"~{est:.0f}% of today's free limit (estimated)")
        return None
    if m.get("pct") is None or m.get("velha") or m["pct"] < PAUSA_PCT:
        return None
    jan = tr("semana", "week") if m.get("janela") == "semana" else tr("janela de 5 h", "5-hour window")
    volta = tr(f", volta {_quando(m['volta'])}", f", back {_quando(m['volta'])}") if m.get("volta") else ""
    return tr(f"sem cota: {m['pct']:.0f}% usado na {jan}{volta}", f"no quota: {m['pct']:.0f}% used in the {jan}{volta}")


def _fora_agora(medidas, sem_login=()):
    """{ia: motivo} das IAs que ficam fora da divisão agora (zeradas ou sem login)."""
    fora = {}
    for ia in ("codex", "antigravity", "opencode"):
        if ia in (sem_login or ()):
            fora[ia] = tr("instalado, sem login", "installed, not signed in")
        elif _motivo_fora(ia, medidas.get(ia)):
            fora[ia] = _motivo_fora(ia, medidas.get(ia))
    return fora


def _metodo_sem(mid, fora, peso=None):
    """A metodologia mais próxima de 'mid' sem as IAs que estão fora (o Claude sempre lidera)."""
    if not fora or mid not in GASTO_BASE:
        return None
    sobra = set(GASTO_BASE[mid]) - set(fora)
    cand = [c for c in GASTO_BASE if c != mid and set(GASTO_BASE[c]) <= sobra | {"claude"}]
    multi = [c for c in cand if len(GASTO_BASE[c]) > 1]
    if not multi:
        return "03" if _peso(peso or "medio") == "leve" else "06"
    maior = max(len(GASTO_BASE[c]) for c in multi)
    return min((c for c in multi if len(GASTO_BASE[c]) == maior), key=lambda c: (abs(int(c) - int(mid)), c))


def _avaliar_risco(pasta, mid, peso, categoria=None, real=True, porta=None, medidas=None, sem_login=()):
    contrato = _contrato_ou_none(pasta) if pasta and Path(pasta).is_dir() else None
    gasto = _gasto_estimado(mid, peso, categoria)
    ias = ["claude", "codex", "antigravity", "opencode"]
    if medidas is None:
        medidas = {}
        for ia in ias:
            m = _cota_de(ia, pasta, real=real, porta=porta, contrato=contrato)
            if ia == "opencode":
                m["uso"] = _uso_opencode(modelo_opencode())
            medidas[ia] = m
    por_ia = {}
    fora = {ia: mot for ia, mot in _fora_agora(medidas, sem_login).items() if ia in gasto}
    for ia, faixa in gasto.items():
        if ia in fora:
            # 5.7.2: zerada ou sem login fica FORA (0% do trabalho): não trava o projeto nem entra no risco.
            por_ia[ia] = {"risco": None, "volta": None, "detalhe": fora[ia], "faixa": faixa, "fora": True}
            continue
        r, volta, detalhe = _risco_ia(medidas[ia], faixa)
        por_ia[ia] = {"risco": r, "volta": volta, "detalhe": detalhe, "faixa": faixa}
    lidos = [x for x in por_ia.values() if x["risco"]]
    geral = max((x["risco"] for x in lidos), key=lambda r: ORDEM_RISCO[r], default=None)
    culpadas = [ia for ia, x in por_ia.items() if geral and x["risco"] == geral and geral != "baixo"]
    nao_lidas = [ia for ia, x in por_ia.items() if medidas[ia].get("pct") is None and ia not in ("opencode", "claude")
                 and ia not in fora]
    return {"metodo": mid, "peso": _peso(peso), "categoria": (categoria or "AE").upper(), "medidas": medidas,
            "gasto": gasto, "por_ia": por_ia, "risco": geral, "culpadas": culpadas, "nao_lidas": nao_lidas, "fora": fora}


def _faixa_txt(ia, faixa):
    lo, hi = faixa
    if ia == "opencode":
        return tr(f"OpenCode {lo:.0f} a {hi:.0f} pedidos (grátis)", f"OpenCode {lo:.0f} to {hi:.0f} requests (free)")
    n = (lambda x: f"{x:g}") if EN else (lambda x: f"{x:g}".replace(".", ","))
    return tr(f"{NOME_IA[ia]} {n(lo)} a {n(hi)}%", f"{NOME_IA[ia]} {n(lo)} to {n(hi)}%")


def _renova_txt(m):
    """Quando cada janela da IA renova (data e hora), pela mesma leitura."""
    nome = NOME_IA[m["ia"]]
    if m["ia"] == "opencode":
        u = m.get("uso") or {}
        return f"{nome} " + (_quando(u["volta"]) if u.get("volta") else tr("limite diário, hora não publicada", "daily limit, time not published"))
    if m["ia"] == "claude" and (m.get("pct") is None or m.get("velha")):
        # 5.7.3 (M5): a leitura do Claude foi ignorada (velha ou ausente): a hora dela também não vale.
        return f"{nome} " + tr("sem leitura atual (considerado disponível)", "no current reading (considered available)")
    js = [j for j in (m.get("janelas") or []) if j.get("volta")]
    if not js:
        return f"{nome} " + tr("sem hora", "no time")
    return f"{nome} " + ", ".join(f"{_quando(j['volta'])} ({tr(j['janela'], 'week') if j['janela'] == 'semana' else j['janela']})" for j in js)


def _linhas_risco(av):
    """As linhas do cardápio: cota disponível, gasto estimado e a linha do risco (sempre)."""
    med = av["medidas"]
    ias = list(av["gasto"])              # 5.7.2 (#21): só as IAs da metodologia
    linhas = [tr("Cota disponível agora: ", "Quota available now: ") + " · ".join(_disponivel(med[ia]) for ia in ias)]
    linhas.append(tr("Renova: ", "Renews: ") + " · ".join(_renova_txt(med[ia]) for ia in ias))
    unidade = tr(" (em % da janela de 5 h; o OpenCode em pedidos por dia; estimativa calibrada pelo teste real; não é exato)",
                 " (in % of the 5-hour window; OpenCode in requests per day; estimate calibrated by the real test; not exact)") \
        if "opencode" in av["gasto"] else tr(" da janela de 5 h (estimativa calibrada pelo teste real; não é exato)",
                                             " of the 5-hour window (estimate calibrated by the real test; not exact)")
    pn = PESO_NOME.get(av["peso"], (av["peso"], av["peso"]))      # 5.7.4 (P3): o nome do peso no idioma da pessoa
    linhas.append(tr(f"Gasto estimado (metodologia {av['metodo']}, peso {pn[0].lower()}): ",
                     f"Estimated spend (methodology {av['metodo']}, weight {pn[1].lower()}): ")
                  + " · ".join(_faixa_txt(ia, f) for ia, f in av["gasto"].items()) + unidade)
    for ia, mot in (av.get("fora") or {}).items():
        linhas.append("⛔ " + tr(f"{NOME_IA[ia]} fica FORA da divisão (0% do trabalho): {mot}. O projeto segue com as outras.",
                                f"{NOME_IA[ia]} is OUT of the split (0% of the work): {mot}. The project goes on with the others."))
    if av["risco"] in (None, "baixo"):
        linha = "🟢 " + tr("Risco de pausa: baixo", "Pause risk: low")
        if av["nao_lidas"]:
            linha += tr(" (sem a cota de " + ", ".join(NOME_IA[i] for i in av["nao_lidas"]) + ", que não foi lida)",
                        " (without the quota of " + ", ".join(NOME_IA[i] for i in av["nao_lidas"]) + ", which was not read)")
        linhas.append(linha)
        return linhas
    nome = " e ".join(NOME_IA[i] for i in av["culpadas"]) if not EN else " and ".join(NOME_IA[i] for i in av["culpadas"])
    def _volta_de(i):
        if av["por_ia"][i]["volta"]:
            return _quando(av["por_ia"][i]["volta"])
        if i == "opencode":   # 5.7.2 (#23): o limite grátis do OpenCode é diário
            return tr("o limite grátis é diário (volta quando o dia renovar)", "the free limit is daily (back when the day renews)")
        return tr(f"o kit confere a cada {INTERVALO_VOLTA} segundos", f"the kit checks every {INTERVALO_VOLTA} seconds")
    voltas = "; ".join(f"{NOME_IA[i]}: {_volta_de(i)}" for i in av["culpadas"])
    marca = "🔴 " + tr("Risco de pausa: alto", "Pause risk: high") if av["risco"] == "alto" else \
        "🟡 " + tr("Risco de pausa: médio", "Pause risk: medium")
    linhas.append(marca)
    linhas.append(tr(f"Este projeto pode pausar por limite de cota do {nome}. Se pausar, tudo fica salvo e ele continua "
                     f"sozinho quando a cota renovar ({voltas}).",
                     f"This project may pause because of {nome}'s quota limit. If it pauses, everything is saved and it "
                     f"goes on by itself when the quota renews ({voltas})."))
    for i in av["culpadas"]:
        if av["por_ia"][i]["detalhe"]:
            linhas.append("  " + NOME_IA[i] + ": " + av["por_ia"][i]["detalhe"])
    return linhas


def _ias_instaladas():
    """Quais IAs estão instaladas, sem gastar nada (as mesmas buscas do conectar)."""
    tem = {"claude": True}
    for ia, (nome, lugares) in {"codex": ("codex", CODEX_LUGARES), "antigravity": ("agy", AGY_LUGARES),
                               "opencode": ("opencode", [])}.items():
        tem[ia] = bool(achar(nome, lugares))
    return tem


def _ideal_pelo_risco(avs, sugerida, instaladas, peso=None):
    """Metodologia ideal levando o risco em conta: a sugerida, se o risco dela é baixo; senão, entre as que dá para usar
    (IAs instaladas), a de menor risco, preferindo a que tira mais trabalho do Claude. O Claude/Opus sempre lidera."""
    usaveis = {mid: av for mid, av in avs.items() if all(instaladas.get(ia) for ia in av["gasto"])}
    if sugerida in usaveis and usaveis[sugerida]["risco"] in (None, "baixo"):
        return sugerida
    if not usaveis:
        return sugerida
    if sugerida not in usaveis:
        # 5.6.0: recomendar só entre as possíveis com as IAs que a pessoa tem. Só com o Claude: projeto médio ou maior =
        # a equipe do Claude com subagentes no modo econômico (06); leve = um agente autônomo (03).
        so_claude = not any(instaladas.get(i) for i in ("codex", "antigravity", "opencode"))
        if so_claude:
            preferida = "03" if _peso(peso or "medio") == "leve" else "06"
            if preferida in usaveis and usaveis[preferida]["risco"] != "alto":
                return preferida
    return min(usaveis, key=lambda mid: (ORDEM_RISCO.get(usaveis[mid]["risco"] or "baixo", 0),
                                         usaveis[mid]["gasto"]["claude"][1], mid != sugerida, mid))


# ---- 5.7.0: divisão do trabalho pela cota (no começo) e rebalanceamento automático (durante) ----------------------
# Zero IA, zero cota: lê a cota livre de cada IA da metodologia (as mesmas fontes do `cotas`) e o gasto estimado pelo
# peso, e dá a fatia de cada IA em %. Quem aguenta mais fica com as partes grandes; quem tem pouca cota, com as partes
# menores e rápidas. A especialidade de cada IA continua valendo sempre que couber. Uma IA só: nada muda.
FATIA_BASE = {   # fatia de cada IA quando todas têm cota de sobra (pelo papel de cada uma na metodologia)
    "07": {"claude": 30, "codex": 35, "antigravity": 35}, "08": {"claude": 30, "codex": 35, "antigravity": 35},
    "09": {"claude": 40, "antigravity": 60}, "10": {"claude": 40, "antigravity": 60},
    "11": {"claude": 30, "antigravity": 40, "opencode": 30}, "12": {"claude": 30, "antigravity": 40, "opencode": 30},
}
FATIA_MIN_LIDER = 10          # o Claude lidera, planeja e revisa: nunca fica com menos que isso
FATIA_TETO_FOLGA = 2.0        # quem aguenta mais de 2x a sua parte não ganha mais que o dobro do peso
ARQ_FATIAS = "fatias.json"
REBAL_MARGEM = 10.0           # pontos de cota acima do previsto antes de rebalancear (não fica trocando à toa)
REBAL_MARGEM_OC = 25          # o mesmo, em pedidos do OpenCode (estimado)


def _livre_e_capacidade(ia, m, faixa):
    """(livre, capacidade): o que sobra até a pausa (90%) e quantas vezes a IA aguenta a sua parte (None = não lida)."""
    lo, hi = faixa
    if ia == "opencode":
        u = m.get("uso")
        if u is None:
            return None, None
        # 5.7.4: a mesma margem das outras (até 90% do limite grátis estimado).
        livre = 0.0 if u["limitado"] else max(0.0, _limite_opencode() * PAUSA_PCT / 100 - u["pedidos"])
        return livre, livre / max(hi, 1.0)
    if m.get("pct") is None or m.get("velha"):
        return None, None            # 5.7.1: desconhecida ou velha: sem número (cautela)
    # 5.7.4 (P1): a cota livre que vale é a MENOR entre a janela de 5 h e a semana (o limite que acaba primeiro),
    # com a margem até 90%. O fator da semana só entra se foi medido.
    cap, livre_min = None, None
    for j in m.get("janelas") or []:
        livre = max(0.0, PAUSA_PCT - float(j["pct"]))
        c = livre / max(hi * (_fator_semana() if j["janela"] == "semana" else 1.0), 0.1)
        if j["janela"] == "semana" and SEMANA_FATOR is None:
            c *= MARGEM_SEMANA           # sem medida: regra do mínimo + margem
        cap = c if cap is None else min(cap, c)
        livre_min = livre if livre_min is None else min(livre_min, livre)
    return (livre_min if livre_min is not None else max(0.0, PAUSA_PCT - float(m["pct"]))), cap


def _fatias(av):
    """{ia: {fatia, base, livre, capacidade, motivo}} pela cota livre e o gasto estimado; None se a metodologia tem uma IA só."""
    base = FATIA_BASE.get(av["metodo"])
    if not base:
        return None
    caps, pesos = {}, {}
    fora = av.get("fora") or {}
    for ia, b in base.items():
        livre, cap = _livre_e_capacidade(ia, av["medidas"][ia], av["gasto"][ia])
        caps[ia] = (livre, cap)
        if ia in fora:
            pesos[ia] = 0.0                  # 5.7.2: zerada ou sem login: 0% do trabalho
        elif ia == "claude":
            pesos[ia] = b * (1.0 if cap is None else min(cap, 1.0))   # o líder nunca ganha mais que a parte dele
        else:
            pesos[ia] = b * (1.0 if cap is None else min(cap, FATIA_TETO_FOLGA))
    outras = [ia for ia in pesos if ia != "claude" and pesos[ia] > 0]
    limitadas = {}
    if "claude" in pesos and outras:
        # 5.7.2 (N7 + regra do dono): o Claude fica com a parte dele (menos, se a cota dele está baixa); o resto é
        # dividido entre as outras IAs pela cota livre de cada uma. 5.7.4 (P1): nenhuma recebe mais do que a cota livre
        # efetiva aguenta (teto = parte base x capacidade, até o dobro). O que sobra vai para as outras com folga e,
        # por último, para o Claude. Zerada/sem login: 0%.
        claude = pesos["claude"]
        teto = {ia: base[ia] * min(FATIA_TETO_FOLGA, caps[ia][1] if caps[ia][1] is not None else 1.0) for ia in outras}
        bruto = {ia: (claude if ia == "claude" else 0.0) for ia in pesos}
        livres = list(outras)
        restante = 100.0 - claude
        for _ in range(len(outras) + 1):
            if restante <= 0.01 or not livres:
                break
            soma = sum(pesos[ia] for ia in livres) or 1.0
            parte = {ia: restante * pesos[ia] / soma for ia in livres}
            restante = 0.0
            for ia in list(livres):
                cabe = teto[ia] - bruto[ia]
                if parte[ia] > cabe + 0.01:
                    bruto[ia] = teto[ia]
                    restante += parte[ia] - max(0.0, cabe)
                    limitadas[ia] = True
                    livres.remove(ia)
                else:
                    bruto[ia] += parte[ia]
        bruto["claude"] += restante          # ninguém mais aguenta: o Claude faz com a própria equipe
    elif "claude" in pesos:
        bruto = {ia: (100.0 if ia == "claude" else 0.0) for ia in pesos}      # as outras estão fora: o Claude faz tudo
    else:
        total = sum(pesos.values())
        if total <= 0:
            pesos = {ia: (0.0 if ia in fora else float(b)) for ia, b in base.items()}
            total = sum(pesos.values()) or 1.0
        bruto = {ia: 100.0 * p / total for ia, p in pesos.items()}
    aviso_oc = None
    if limitadas.get("opencode"):
        aviso_oc = (None, round(bruto["opencode"]))
    if bruto.get("claude", 0) < FATIA_MIN_LIDER:
        resto = sum(v for ia, v in bruto.items() if ia != "claude") or 1.0
        bruto = {ia: (FATIA_MIN_LIDER if ia == "claude" else v * (100 - FATIA_MIN_LIDER) / resto) for ia, v in bruto.items()}
    inteiro = {ia: int(v) for ia, v in bruto.items()}
    for ia in sorted(bruto, key=lambda i: bruto[i] - inteiro[i], reverse=True)[:100 - sum(inteiro.values())]:
        inteiro[ia] += 1
    saida = {}
    for ia, f in inteiro.items():
        livre, cap = caps[ia]
        # 5.7.1: o motivo diz o número que a pessoa vê ("x% livre") e nunca contradiz a fatia.
        m = av["medidas"][ia]
        if ia == "opencode":
            u = m.get("uso") or {}
            num = tr(f"hoje {u.get('pedidos', '?')} de ~{_limite_opencode()} pedidos grátis",
                     f"{u.get('pedidos', '?')} of ~{_limite_opencode()} free requests today") if u else tr("uso não lido", "usage not read")
        elif m.get("pct") is None:
            num = tr("cota desconhecida", "unknown quota")
        else:
            # 5.7.4 (P1): o número é o do limite que acaba primeiro, dito com a janela ("19% livre na semana").
            sem = m.get("janela") == "semana"
            num = tr(f"{max(0.0, 100 - m['pct']):.0f}% livre" + (" na semana" if sem else " na janela de 5 h"),
                     f"{max(0.0, 100 - m['pct']):.0f}% free" + (" in the week" if sem else " in the 5-hour window")) + (
                tr(", leitura velha", ", old reading") if m.get("velha") else "")
        if ia in fora:
            motivo = tr(f"fica fora ({fora[ia]}): 0% do trabalho", f"is out ({fora[ia]}): 0% of the work")
        elif ia == "opencode" and aviso_oc:
            motivo = tr(f"grátis: limitado a {aviso_oc[1]}% pela estimativa do limite grátis diário ({num}); o resto foi "
                        f"para quem tem cota",
                        f"free: limited to {aviso_oc[1]}% by the daily free-limit estimate ({num}); the rest went to "
                        f"whoever has quota")
        elif ia == "claude":
            leit = tr("sem leitura, considerado disponível", "no reading, considered available") \
                if m.get("pct") is None or m.get("velha") else num
            motivo = tr(f"lidera, planeja e revisa ({leit})", f"leads, plans and reviews ({leit})") if f == 100 or f >= base[ia] - 2 else \
                tr(f"está com pouca cota ({leit}): lidera e revisa, constrói menos", f"is low on quota ({leit}): leads and reviews, builds less")
            if f > base[ia] + 2 and f != 100:
                motivo = tr(f"lidera e faz com a própria equipe o que as outras não aguentam agora ({leit})",
                            f"leads and does with its own team what the others cannot take now ({leit})")
            if f == 100:
                motivo = tr(f"faz tudo com a própria equipe ({leit}), porque as outras estão fora",
                            f"does everything with its own team ({leit}), because the others are out")
        elif f == 0:
            motivo = tr(f"sem cota agora ({num}): não recebe trabalho", f"no quota now ({num}): gets no work")
        elif cap is None:
            motivo = tr(f"{num}: recebe menos, por cautela", f"{num}: gets less, to be safe") if f < base[ia] else \
                tr(f"{num}: parte normal, com cautela", f"{num}: normal part, with care")
        elif cap < 1.0:
            folga = tr("está com pouca folga na semana" if m.get("janela") == "semana" else "está com pouca cota",
                       "has little room in the week" if m.get("janela") == "semana" else "is low on quota")
            motivo = tr(f"{folga} ({num}): fica com as partes menores e rápidas, como revisão, testes e telas simples",
                        f"{folga} ({num}): gets the smaller, quick parts, like review, tests and simple screens")
        elif f > base[ia] + 2:
            motivo = tr(f"tem folga ({num}): fica com as partes grandes",
                        f"has room to spare ({num}): gets the big parts")
        elif f < base[ia] - 2:
            motivo = tr(f"recebe menos porque as outras têm mais folga ({num})", f"gets less because the others have more room ({num})")
        else:
            motivo = ""
        saida[ia] = {"fatia": f, "base": base[ia], "livre": livre, "capacidade": None if cap is None else round(cap, 2),
                     "motivo": motivo}
    return saida


def _linha_fatias(fat):
    partes = " · ".join(f"{NOME_IA[ia]} {x['fatia']}%" for ia, x in fat.items())
    motivos = "; ".join(f"{NOME_IA[ia]} {x['motivo']}" for ia, x in fat.items() if x["motivo"])
    return tr("Divisão do trabalho pela cota: ", "Work split by quota: ") + partes + (f" ({motivos})" if motivos else "")


def _pct_curta(m):
    """(pct, janela, volta) da janela CURTA (5 h) da IA: o rebalanceamento compara sempre a mesma janela do começo ao
    agora (a semanal anda devagar e o fator dela não foi medido)."""
    js = [j for j in (m.get("janelas") or []) if j.get("janela") != "semana"]
    if js:
        j = max(js, key=lambda j: j["pct"])
        return float(j["pct"]), j.get("janela"), j.get("volta")
    return m.get("pct"), m.get("janela"), m.get("volta")


def _gravar_fatias(pasta, av, fat):
    import json
    ias = {}
    for ia, x in fat.items():
        m = av["medidas"][ia]
        if ia == "opencode":
            inicio, janela, volta = (m.get("uso") or {}).get("pedidos"), "dia", None
        else:
            inicio, janela, volta = _pct_curta(m)
        ias[ia] = dict(x, inicio=inicio, janela=janela, volta=volta, gasto=list(av["gasto"][ia]))
    dados = {"hora": _hora(), "metodo": av["metodo"], "peso": av["peso"], "categoria": av["categoria"], "ias": ias}
    arq = Path(pasta) / PASTA_BSPA / ARQ_FATIAS
    arq.parent.mkdir(parents=True, exist_ok=True)
    _gravar_atomico(arq, json.dumps(dados, ensure_ascii=False, indent=1) + "\n")
    return dados


def _ler_fatias(pasta):
    import json
    arq = Path(pasta) / PASTA_BSPA / ARQ_FATIAS
    try:
        return json.loads(arq.read_text(encoding="utf-8")) if arq.exists() else None
    except (OSError, ValueError):
        return None


def _progresso(pasta, ia):
    """Quanto da parte da IA já está feito (0 a 1), pelos itens marcados; None se ela não marca itens."""
    dados = _ler_itens(pasta, ia)
    if not dados or not dados["itens"]:
        return None
    feito, metade, _ = _resumo_itens(dados["itens"])
    return (len(feito) + 0.5 * len(metade)) / len(dados["itens"])


def _gastando_rapido(ia, x, m, prog):
    """(sim/não, usado, previsto, texto): a IA está gastando mais rápido que o previsto e não chega ao fim da parte dela?"""
    hi = float(x["gasto"][1])
    if ia == "opencode":
        u = m.get("uso") or {}
        agora, limite, margem = u.get("pedidos"), float(_limite_opencode()), REBAL_MARGEM_OC
        if u.get("limitado"):
            return True, None, None, tr("no limite grátis agora", "at the free limit now")
    else:
        agora, janela, volta = _pct_curta(m)
        limite, margem = PAUSA_PCT, REBAL_MARGEM
        if x.get("volta") and volta and x["volta"] != volta and x.get("janela") == janela:
            if (_segundos_desde(x["volta"]) or -1) >= 0:
                return False, None, None, ""    # a janela renovou desde o plano: a conta recomeça
    if agora is None or x.get("inicio") is None:
        return False, None, None, ""
    usado = float(agora) - float(x["inicio"])
    if usado < 0:
        return False, None, None, ""
    p = prog if prog is not None else 0.0
    previsto = round(hi * p, 1)
    if usado < previsto + margem:
        return False, usado, previsto, ""
    restante = usado / max(p, 0.1) * (1.0 - p) if prog is not None else hi
    if float(agora) + restante <= limite:
        return False, usado, previsto, ""
    return True, usado, previsto, tr(f"gastou {usado:g} (previsto até agora {previsto:g}); não chega ao fim da parte dela",
                                     f"spent {usado:g} (expected so far {previsto:g}); will not reach the end of its part")


def _ultimo_rebal(pasta, ia):
    for ev in reversed(_ler_registro(pasta)):
        if ev.get("evento") in ("rebalanceou", "rebalanceio_proposto") and ev.get("de") == ia:
            return ev
    return None


def _rebalancear(pasta, contrato, medidas, aplicar=None, sem_rebal=False):
    """Confere cada IA da divisão; a que gasta mais rápido que o previsto tem os itens NÃO começados repartidos entre
    as outras pela cota livre (a lógica do dividir: por arquivo, nunca o mesmo arquivo em duas equipes). A/AE aplica em
    silêncio (só registro); G/GE propõe. No máximo 1 por IA a cada checagem, e só de novo se a cota subir mais REBAL_MARGEM pontos."""
    import json
    fat = _ler_fatias(pasta)
    if sem_rebal or not fat or contrato is None or len(fat.get("ias") or {}) < 2:
        return []
    modo = (contrato.get("categoria") or fat.get("categoria") or "G").upper()
    auto = (modo in ("A", "AE")) if aplicar is None else aplicar
    feitos = []
    areas = contrato["areas"]
    for ia, x in fat["ias"].items():
        if ia == "claude" or ia not in areas or not areas.get(ia):
            continue                     # o líder não é rebalanceado aqui (a cota dele tem a pausa do líder)
        m = medidas.get(ia)
        if m is None or m.get("velha"):
            continue                     # 5.7.1: leitura velha não serve de base para mudar o contrato
        rapido, usado, previsto, texto = _gastando_rapido(ia, x, m, _progresso(pasta, ia))
        if not rapido:
            continue
        agora = (m.get("uso") or {}).get("pedidos") if ia == "opencode" else _pct_curta(m)[0]
        ult = _ultimo_rebal(pasta, ia)
        if ult is not None and not (aplicar is True and ult.get("evento") == "rebalanceio_proposto"):
            margem = REBAL_MARGEM_OC if ia == "opencode" else REBAL_MARGEM
            if agora is None or ult.get("cota") is None or float(agora) < float(ult["cota"]) + margem:
                continue                 # anti-loop: já rebalanceou/propôs e a cota não subiu o bastante
        dados = _ler_itens(pasta, ia)
        itens = (dados or {}).get("itens") or []
        presos = {_rel_norm(a) for it in itens if it["estado"] != "nao" for a in it["arquivos"]}
        mover = [it for it in itens if it["estado"] == "nao" and it["arquivos"]
                 and not any(_rel_norm(a) in presos for a in it["arquivos"])]
        if not mover:
            continue
        # Quem recebe: as outras equipes com área no contrato e cota livre, pela cota livre (quem tem mais, recebe mais).
        livres = {}
        for eq in areas:
            if eq == ia or eq not in fat["ias"]:
                continue                 # só as IAs da metodologia recebem
            if eq in fat["ias"]:
                livre, cap = _livre_e_capacidade(eq, medidas.get(eq) or {"pct": None}, fat["ias"][eq]["gasto"])
            else:
                livre, cap = None, None
            if cap is not None and cap < 0.5:
                continue
            if livre is None and eq != "claude":
                continue                 # 5.7.3 (M8): outra IA sem leitura nunca vale como livre (não recebe às cegas)
            if _motivo_fora(eq, medidas.get(eq)):
                continue                 # zerada: fica fora da divisão
            livres[eq] = livre if livre is not None else 30.0   # o Claude sem leitura: considerado disponível
        if not livres:
            continue
        grupos = _grupos_pendentes(mover)
        carga = {eq: 0.0 for eq in livres}
        destino = {eq: [] for eq in livres}
        grupos.sort(key=lambda g: -max(1, len(g["arquivos"])))
        for g in grupos:
            eq = min(livres, key=lambda e: ((carga[e] + max(1, len(g["arquivos"]))) / max(livres[e], 0.5), e == "claude"))
            destino[eq].append(g)
            carga[eq] += max(1, len(g["arquivos"]))
        movidos = [a for gs in destino.values() for g in gs for a in g["arquivos"]]
        resumo = "; ".join(f"{eq}: " + ", ".join(a for g in gs for a in g["arquivos"]) for eq, gs in destino.items() if gs)
        quem = ", ".join(NOME_IA.get(eq, eq) for eq, gs in destino.items() if gs)
        if not auto:
            _registrar(pasta, equipe="claude", ia="kit", evento="rebalanceio_proposto", de=ia, cota=agora,
                       usado=usado, previsto=previsto, detalhe=resumo)
            feitos.append(tr(f"REBALANCEAR (proposta, modo guiado): o {NOME_IA[ia]} {texto}. Proposta: passar os itens "
                             f"não começados para {quem} ({resumo}). Com o ok da pessoa: python bspa.py rebalancear "
                             f"--pasta . --aplicar",
                             f"REBALANCE (proposal, guided mode): {NOME_IA[ia]} {texto}. Proposal: hand the items not "
                             f"started to {quem} ({resumo}). With the person's ok: python bspa.py rebalancear --pasta . --aplicar"))
            continue
        # Aplica: a área de quem cede vira a lista do que ela ainda tem (menos o que saiu); quem recebe ganha os arquivos.
        # 5.7.1: a área de quem cede continua a mesma, só com '!arquivo' para o que saiu (arquivo novo dela continua dela).
        novas = {eq: list(v) for eq, v in areas.items()}
        resta_de = list(areas[ia])
        for a in movidos:
            if _na_area(a, resta_de):
                resta_de = [x for x in resta_de if _rel_norm(x) != _rel_norm(a)]
                if _na_area(a, resta_de):
                    resta_de.append("!" + a)
        novas[ia] = resta_de
        for eq, gs in destino.items():
            for g in gs:
                for a in g["arquivos"]:
                    if not _na_area(a, novas[eq]):
                        novas[eq].append(a)
        contrato["areas"] = novas
        versao = _mudar_contrato(Path(pasta), contrato,
                                 tr(f"rebalanceamento pela cota: o {NOME_IA[ia]} {texto}; {resumo}",
                                    f"rebalance by quota: {NOME_IA[ia]} {texto}; {resumo}"),
                                 [ia] + [eq for eq, gs in destino.items() if gs], evento="rebalanceou", de=ia, cota=agora,
                                 usado=usado, previsto=previsto)
        # A IA que cedeu deixa de ter esses itens; quem recebe ganha uma tarefa pronta.
        if dados is not None:
            arq_it = _arquivo_itens(pasta, ia)
            bruto = json.loads(arq_it.read_text(encoding="utf-8-sig"))
            lista = bruto.get("itens") if isinstance(bruto, dict) else bruto
            ns = {str(it["n"]) for it in mover if any(a in movidos for a in it["arquivos"])}
            lista = [it for i, it in enumerate(lista, 1) if str(it.get("n", i)) not in ns]
            if isinstance(bruto, dict):
                bruto["itens"] = lista
            else:
                bruto = lista
            _gravar_atomico(arq_it, json.dumps(bruto, ensure_ascii=False, indent=2) + "\n")
        pasta_t = Path(pasta) / PASTA_BSPA / "tarefas"
        pasta_t.mkdir(parents=True, exist_ok=True)
        for eq, gs in destino.items():
            if not gs:
                continue
            linhas_t = [tr(f"Rebalanceamento pela cota: itens que eram do {NOME_IA[ia]} (gastando mais rápido que o previsto). "
                           f"Contrato v{versao}. Faça só estes itens, nesta ordem:",
                           f"Rebalance by quota: items that were {NOME_IA[ia]}'s (spending faster than expected). "
                           f"Contract v{versao}. Do only these items, in this order:")]
            n = 0
            for g in gs:
                for it in g["itens"]:
                    n += 1
                    linhas_t.append(f"{n}. {it['texto']} [{', '.join(it['arquivos'])}]")
            (pasta_t / f"rebalanceio-v{versao}-{eq}.md").write_text("\n".join(linhas_t) + "\n", encoding="utf-8")
        feitos.append(tr(f"REBALANCEADO (autônomo): o {NOME_IA[ia]} {texto}. Os itens não começados foram para {quem} "
                         f"(contrato v{versao}; tarefas em .bspa/tarefas/rebalanceio-v{versao}-*.md). O {NOME_IA[ia]} "
                         f"termina só o que já começou.",
                         f"REBALANCED (autonomous): {NOME_IA[ia]} {texto}. The items not started went to {quem} "
                         f"(contract v{versao}; tasks in .bspa/tarefas/rebalanceio-v{versao}-*.md). {NOME_IA[ia]} "
                         f"finishes only what it already started."))
    return feitos


def _medidas_todas(pasta, real=True, porta=None, contrato=None):
    medidas = {}
    for ia in ("claude", "codex", "antigravity", "opencode"):
        m = _cota_de(ia, pasta, real=real, porta=porta, contrato=contrato)
        if ia == "opencode":
            m["uso"] = _uso_opencode(modelo_opencode())
        medidas[ia] = m
    return medidas


def rebalance_run(args):
    pasta = Path(args.pasta).resolve()
    contrato = _ler_contrato(pasta)
    fat = _ler_fatias(pasta)
    if contrato is None or not fat:
        print(tr("Sem contrato ou sem divisão pela cota (.bspa/fatias.json, gravada pelo `risco --metodo NN`): nada a rebalancear.",
                 "No contract or no split by quota (.bspa/fatias.json, saved by `risco --metodo NN`): nothing to rebalance."))
        return 1
    medidas = _medidas_todas(pasta, real=not args.sem_real, porta=args.porta, contrato=contrato)
    feitos = _rebalancear(pasta, contrato, medidas, aplicar=True if args.aplicar else None)
    if not feitos:
        print(tr("Rebalancear: todas as IAs estão dentro do previsto (nada mudou).",
                 "Rebalance: every AI is within the expected spend (nothing changed)."))
    for f in feitos:
        print(f)
    return 0


# ---- apresentação do projeto em PDF, custo zero (5.5.0) ----
FICHA_APRESENTACAO = "apresentacao.json"
PDF_APRESENTACAO = "apresentacao.pdf"
PAPEL_IA = {
    "claude": ("Líder: planeja, divide e revisa", "Leader: plans, splits and reviews"),
    "codex": ("Back-end, API e banco de dados", "Back end, API and database"),
    "antigravity": ("Telas, visual e testes no navegador", "Screens, look and browser tests"),
    "opencode": ("Testes e tarefas de apoio", "Tests and support tasks"),
}
PESO_NOME = {"leve": ("Leve", "Light"), "medio": ("Médio", "Medium"), "pesado": ("Pesado", "Heavy"), "super": ("Super", "Super")}


def _ultimo_risco(pasta):
    """A última escolha avaliada pelo `risco` (metodologia e peso), se houver."""
    for ev in reversed(_ler_registro(pasta)):
        if ev.get("evento") == "risco":
            return ev
    return {}


def _ficha_completa(pasta, ficha, args):
    """O kit completa a ficha com o que já calcula: tipo, peso, metodologia e modo, equipes e papéis, gasto estimado
    por IA, cota disponível e o risco de pausa. O Opus escreve só o curto (nome, resumo, para quem, partes...)."""
    r = regras()
    contrato = _contrato_ou_none(pasta)
    ultimo = _ultimo_risco(pasta)
    mid = str(args.metodo or ficha.get("metodo") or (contrato or {}).get("metodo") or ultimo.get("metodo") or "01").zfill(2)
    if mid not in GASTO_BASE:
        raise SystemExit(tr(f"Metodologia desconhecida: {mid} (use 01 a 12).", f"Unknown methodology: {mid} (use 01 to 12)."))
    peso = _peso(args.peso or ficha.get("peso_chave") or ultimo.get("peso") or "medio")
    cat = (args.categoria or (contrato or {}).get("categoria") or ficha.get("categoria") or "AE").upper()
    tipo_chave = (args.tipo or ficha.get("tipo_chave") or ficha.get("tipo") or "outro").lower()
    nomes = {p[0]: p[1] for p in r["projects"]}
    f = dict(ficha)
    f["tipo_chave"] = tipo_chave if tipo_chave in nomes else "outro"
    f["tipo"] = nomes.get(tipo_chave) or ficha.get("tipo") or nomes["outro"]
    f["peso"] = tr(*PESO_NOME[peso])
    met = r["methods"][int(mid) - 1]
    f["metodologia"] = {"numero": mid, "nome": met["name"], "modo": r["categories"].get(cat, {}).get("name", cat)}
    ias = list(GASTO_BASE[mid])
    if not ficha.get("equipes"):
        eq = [{"ia": NOME_IA[i], "papel": tr(*PAPEL_IA[i])} for i in ias]
        if ias == ["claude"]:
            eq[0]["papel"] = tr("Planeja, constrói, testa e revisa", "Plans, builds, tests and reviews") \
                if mid in ("01", "02", "03", "04") else tr("Líder com ajudantes especializados (subagentes)", "Leader with specialized helpers (subagents)")
        f["equipes"] = eq
    av = _avaliar_risco(pasta, mid, peso, cat, real=not args.sem_real, porta=args.porta,
                        sem_login=_ias_sem_login())   # 5.7.3 (M7): IA sem login não aparece disponível no PDF
    gasto = []
    for ia, (lo, hi) in av["gasto"].items():
        m = av["medidas"][ia]
        item = {"ia": NOME_IA[ia]}
        if ia == "opencode":
            u = m.get("uso") or {}
            item["faixa"] = tr(f"{lo:.0f} a {hi:.0f} pedidos (grátis)", f"{lo:.0f} to {hi:.0f} requests (free)")
            item["uso_max"] = round(hi / _limite_opencode() * 100)
            if u and not u.get("limitado"):
                item["disponivel"] = max(0, round(100 - u.get("pedidos", 0) / _limite_opencode() * 100))
            item["disponivel_txt"] = tr("limite grátis não publicado (estimado)", "free limit not published (estimated)")
        else:
            n = (lambda x: f"{x:g}") if EN else (lambda x: f"{x:g}".replace(".", ","))
            item["faixa"] = tr(f"{n(lo)} a {n(hi)}%", f"{n(lo)} to {n(hi)}%")
            item["uso_max"] = hi
            if ia == "claude" and (m.get("pct") is None or m.get("velha")):
                item["disponivel_txt"] = tr("sem leitura: considerado disponível", "no reading: considered available")
            elif m.get("velha"):
                item["disponivel_txt"] = tr(f"leitura velha ({_idade_txt(m.get('idade_min'))}): não usada",
                                            f"old reading ({_idade_txt(m.get('idade_min'))}): not used")
            elif m.get("pct") is not None:
                item["disponivel"] = max(0, round(100 - m["pct"]))
        if ia in (av.get("fora") or {}):
            item.pop("disponivel", None)
            item["disponivel_txt"] = tr(f"fora agora: {av['fora'][ia]}", f"out now: {av['fora'][ia]}")
        gasto.append(item)
    f["gasto"] = gasto
    nivel = av["risco"]
    if nivel in (None, "baixo"):
        texto = tr("O gasto estimado cabe na cota disponível agora.", "The estimated spend fits the quota available now.")
        if av["nao_lidas"]:
            texto += tr(" (Sem a cota de ", " (Without the quota of ") + ", ".join(NOME_IA[i] for i in av["nao_lidas"]) + \
                tr(", que não foi lida.)", ", which was not read.)")
        f["risco"] = {"nivel": tr("baixo", "low"), "texto": texto}
    else:
        quem = (" e " if not EN else " and ").join(NOME_IA[i] for i in av["culpadas"])
        voltas = "; ".join(f"{NOME_IA[i]}: " + (_quando(av["por_ia"][i]["volta"]) if av["por_ia"][i]["volta"] else
                                                tr(f"o kit confere a cada {INTERVALO_VOLTA} segundos", f"the kit checks every {INTERVALO_VOLTA} seconds"))
                           for i in av["culpadas"])
        f["risco"] = {"nivel": tr({"alto": "alto", "medio": "médio"}[nivel], {"alto": "high", "medio": "medium"}[nivel]),
                      "texto": tr(f"Pode pausar por limite de cota do {quem}. Se pausar, tudo fica salvo e o projeto continua "
                                  f"sozinho quando a cota renovar ({voltas}).",
                                  f"It may pause because of {quem}'s quota limit. If it pauses, everything is saved and the project "
                                  f"goes on by itself when the quota renews ({voltas}).")}
    return f


def _abrir_arquivo(arq):
    """Abre o PDF no visualizador da pessoa: só quando ela pede (--abrir)."""
    try:
        if os.name == "nt":
            os.startfile(str(arq))  # noqa: S606 (pedido explícito da pessoa)
        elif sys.platform == "darwin":
            subprocess.Popen(["open", str(arq)])
        else:
            subprocess.Popen(["xdg-open", str(arq)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True
    except OSError:
        return False


def present_run(args):
    import json
    sys.path.insert(0, str(ROOT))
    import apresentacao
    pasta = Path(args.pasta).resolve()
    ficha_arq = Path(args.ficha) if args.ficha else pasta / PASTA_BSPA / FICHA_APRESENTACAO
    if not ficha_arq.is_absolute():
        ficha_arq = pasta / ficha_arq
    if not ficha_arq.exists():
        print(tr(f"Falta a ficha {ficha_arq}. Formato (o Opus escreve só isto, curto):",
                 f"The sheet {ficha_arq} is missing. Format (Opus writes only this, short):"))
        print(json.dumps(EXEMPLO_FICHA, ensure_ascii=False, indent=1))
        return 1
    try:
        ficha = json.loads(ficha_arq.read_text(encoding="utf-8"))
    except ValueError as erro:
        print(tr(f"A ficha não é um JSON válido: {erro}", f"The sheet is not valid JSON: {erro}"))
        return 1
    if not str(ficha.get("nome", "")).strip():
        print(tr("A ficha precisa ao menos do \"nome\" do projeto.", "The sheet needs at least the project \"nome\" (name)."))
        return 1
    completa = _ficha_completa(pasta, ficha, args)
    if args.mostrar_ficha:
        print(json.dumps(completa, ensure_ascii=False, indent=1))
        return 0
    saida = Path(args.saida) if args.saida else pasta / PASTA_BSPA / PDF_APRESENTACAO
    if not saida.is_absolute():
        saida = pasta / saida
    pdf, como = apresentacao.gerar_pdf(completa, saida, en=EN)
    modelo = apresentacao.modelo_de(completa)
    if not pdf:
        print(tr("Sem Edge ou Chrome nesta máquina: a apresentação em PDF fica de fora e o projeto segue normalmente.",
                 "No Edge or Chrome on this machine: the PDF presentation is skipped and the project goes on normally.")
              if como == "sem_navegador" else
              tr("O navegador não conseguiu gerar o PDF: a apresentação fica de fora e o projeto segue normalmente.",
                 "The browser could not make the PDF: the presentation is skipped and the project goes on normally."))
        if pasta.is_dir() and (pasta / PASTA_BSPA).is_dir():
            _registrar(pasta, equipe="claude", ia="kit", evento="apresentacao", detalhe=como, modelo=modelo)
        return 0
    if (pasta / PASTA_BSPA).is_dir():
        _registrar(pasta, equipe="claude", ia="kit", evento="apresentacao", detalhe=str(pdf), modelo=modelo,
                   metodo=completa["metodologia"]["numero"], navegador=como)
    print(tr(f"Apresentação pronta: {pdf} (5 páginas, modelo de tela: {modelo}; gerada sem IA e sem cota, pelo {como}).",
             f"Presentation ready: {pdf} (5 pages, screen model: {modelo}; made with no AI and no quota, by {como})."))
    if args.abrir:
        _abrir_arquivo(pdf)
    return 0


EXEMPLO_FICHA = {
    "nome": "Nome curto do projeto",
    "tipo": "dashboard",
    "resumo": "Uma ou duas frases: o que é e para que serve.",
    "para_quem": "Quem vai usar, numa frase.",
    "partes": [{"titulo": "Parte", "texto": "Uma frase curta."}],
    "indicadores": [{"rotulo": "Número de exemplo", "valor": "47", "detalhe": "de 50"}],
    "itens": "Como chamar os itens da lista (ex.: Bots, Produtos, Pacientes)",
    "exemplos": ["nomes que aparecem nas telas de exemplo"],
    "fluxo": ["Passo 1", "Passo 2", "Passo 3"],
    "chaves": ["Chave ou conta que a pessoa vai fornecer no fim"],
}


# ---- primeira configuração: o computador pronto para a Metodologia BSPA (5.6.0) ----
# Comandos oficiais de instalação (conferidos em 23/12/2026; fonte ao lado de cada um). O kit só MOSTRA: quem instala é o
# Opus, e só depois do "sim" da pessoa para cada item. Senha e código de login a pessoa digita; o Opus nunca.
INSTALAR = {
    "python": {"win": "winget install Python.Python.3.12", "mac": "brew install python@3.12",
               "linux": "sudo apt install python3", "site": "https://www.python.org/downloads/"},
    "git": {"win": "winget install Git.Git", "mac": "xcode-select --install", "linux": "sudo apt install git",
            "site": "https://git-scm.com/downloads"},
    "node": {"win": "winget install OpenJS.NodeJS.LTS", "mac": "brew install node", "linux": "sudo apt install nodejs npm",
             "site": "https://nodejs.org/en/download"},
    # https://code.claude.com/docs/en/setup
    "claude": {"win": "irm https://claude.ai/install.ps1 | iex", "mac": "curl -fsSL https://claude.ai/install.sh | bash",
               "linux": "curl -fsSL https://claude.ai/install.sh | bash", "site": "https://code.claude.com/docs/en/setup",
               "login": "claude  (e siga o navegador)", "atualizar": "claude update"},
    # https://github.com/openai/codex (README)
    "codex": {"win": "powershell -ExecutionPolicy ByPass -c \"irm https://chatgpt.com/codex/install.ps1 | iex\"",
              "mac": "curl -fsSL https://chatgpt.com/codex/install.sh | sh", "linux": "curl -fsSL https://chatgpt.com/codex/install.sh | sh",
              "npm": "npm install -g @openai/codex", "site": "https://github.com/openai/codex",
              "login": "codex  (escolha \"Sign in with ChatGPT\")"},
    # https://antigravity.google/docs/cli/install
    "antigravity": {"win": "irm https://antigravity.google/cli/install.ps1 -OutFile install.ps1; powershell -ExecutionPolicy Bypass "
                           "-File .\\install.ps1; del install.ps1",
                    "mac": "curl -fsSL https://antigravity.google/cli/install.sh | bash",
                    "linux": "curl -fsSL https://antigravity.google/cli/install.sh | bash",
                    "site": "https://antigravity.google/docs/cli/install", "login": "agy login"},
    # https://opencode.ai/docs/  (a página diz que gerenciadores de pacote do Windows não são suportados)
    "opencode": {"win": "npm install -g @opencode/cli", "mac": "curl -fsSL https://opencode.ai/v2/install | bash",
                 "linux": "curl -fsSL https://opencode.ai/v2/install | bash", "npm": "npm install -g @opencode/cli",
                 "site": "https://opencode.ai/docs/", "login": "opencode  (digite /connect e escolha OpenCode)"},
}
# Assunto do tipo de projeto -> categorias do plugins.json. Qualidade, Segurança e Automação valem para todos.
TIPOS_PLUGIN = {"web": ["Web / visual", "Testes no navegador"], "dados": ["Dados / dashboard"], "banco": ["Banco de dados"],
                "teste": ["Testes", "Testes no navegador"], "android": ["Celular"], "busca": ["Código grande"],
                "api": ["Documentação"], "pesquisa": ["Pesquisa web"], "docs": ["Documentos"], "jogo": ["Jogos"],
                "publicar": ["Publicar", "Erros / uso"], "pagamento": ["Pagamentos"], "ia": ["Testes de IA"],
                "economia": ["Automação / economia"], "video": ["Vídeo", "Vídeo: cortes", "Vídeo: montagem"]}
PLUGIN_SEMPRE = ("Qualidade", "Segurança", "Automação")
DISCO_MIN_GB = 2
# Páginas oficiais de login e de recuperar a senha. O Opus abre só quando a pessoa pede; quem digita é a pessoa.
LOGIN_PAGINAS = {
    "claude": ("https://claude.ai/login", "https://support.claude.com"),
    "codex": ("https://chatgpt.com/auth/login", "https://help.openai.com"),
    "antigravity": ("https://accounts.google.com", "https://accounts.google.com/signin/recovery"),
    "opencode": ("https://opencode.ai/auth", "https://opencode.ai/docs/"),
}


def _arquivo_preparado():
    # Estado do usuário, fora da pasta do projeto: o kit lembra que esta máquina já foi configurada.
    return Path(os.environ.get("BSPA_CASA") or Path.home()) / ".bspa" / "maquina.json"   # BSPA_CASA: só nos testes


def _ler_maquina():
    import json
    try:
        return json.loads(_arquivo_preparado().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _mudou_na_maquina(antes, itens):
    """O que piorou desde a última checagem pronta: IA deslogada, ferramenta removida, versão velha, plugin faltando."""
    velhos = (antes or {}).get("estados", {})
    mudou = []
    for x in itens:
        if x["estado"] == "ok":
            continue
        era = velhos.get(x["item"])
        if era is None or era[0] == "ok" or (era[0] != x["estado"] and x["estado"] == "falta"):
            mudou.append(x)
    return mudou


def _so():
    if sys.platform == "win32":
        return "win"
    return "mac" if sys.platform == "darwin" else "linux"


def _versao_de(saida):
    m = re.search(r"(\d+\.\d+(?:\.\d+)?)", saida or "")
    return m.group(1) if m else None


def _sondar_maquina(tipo=None):
    """Tudo o que o kit consegue ver sem gastar cota e sem instalar nada. BSPA_SIM_MAQUINA (JSON) troca qualquer
    resposta (só nos testes: simula um computador sem cada item)."""
    import json
    import platform
    import socket
    sim = {}
    if os.environ.get("BSPA_SIM_MAQUINA"):
        sim = json.loads(os.environ["BSPA_SIM_MAQUINA"])


    def sistema():
        nome = {"win": "Windows", "mac": "macOS", "linux": "Linux"}[_so()]
        versao = platform.release()
        if _so() == "win":
            build = platform.version().split(".")[-1]
            versao = ("11" if build.isdigit() and int(build) >= 22000 else platform.release()) + f" (build {build})"
        elif _so() == "mac":
            versao = platform.mac_ver()[0] or versao
        return {"nome": nome, "versao": versao, "arq": platform.machine() or "?"}

    def disco():
        try:
            return round(shutil.disk_usage(str(Path.home())).free / 1024 ** 3, 1)
        except OSError:
            return None

    def internet():
        try:
            socket.create_connection(("api.anthropic.com", 443), timeout=3).close()
            return True
        except OSError:
            return False

    def instalador():
        if _so() == "win":
            admin = False
            try:
                import ctypes
                admin = bool(ctypes.windll.shell32.IsUserAnAdmin())
            except Exception:
                pass
            return {"nome": "winget", "tem": bool(shutil.which("winget")), "admin": admin}
        if _so() == "mac":
            return {"nome": "brew", "tem": bool(shutil.which("brew")), "admin": False}
        gerente = next((g for g in ("apt", "dnf", "pacman", "zypper", "apk") if shutil.which(g)), None)
        sudo = bool(shutil.which("sudo")) and _rodar(["sudo", "-n", "true"], 5)[0] == 0
        return {"nome": gerente or "?", "tem": bool(gerente), "admin": sudo}

    def versao_prog(nome, extras=(), arg="--version"):
        exe = achar(nome, list(extras))
        if not exe:
            return None
        rc, saida = _rodar([exe, arg], 8)
        return _versao_de(saida) or "?"

    def onde(nome):   # a mesma lista de lugares do conectar (CODEX_LUGARES / AGY_LUGARES)
        return achar(nome, CODEX_LUGARES if nome == "codex" else AGY_LUGARES if nome == "agy" else [])

    def login(cmd, ok=lambda rc, s: rc == 0):
        exe = onde(cmd[0])
        if not exe:
            return None
        rc, saida = _rodar([exe] + cmd[1:], 10)
        return bool(rc is not None and ok(rc, saida))

    def plugins():
        exe = achar("claude", [])
        if not exe:
            return None
        rc, saida = _rodar([exe, "plugin", "list", "--json"], 15)
        try:
            return [p.get("id", "") for p in json.loads(saida[saida.index("["):])] if rc == 0 else None
        except ValueError:
            return None

    def codex_mcp():
        exe = onde("codex")
        if not exe:
            return None
        rc, saida = _rodar([exe, "mcp", "list", "--json"], 10)
        try:
            return len(json.loads(saida[saida.index("["):])) if rc == 0 else None
        except ValueError:
            return None

    def navegador():
        sys.path.insert(0, str(ROOT))
        import apresentacao
        return apresentacao.achar_navegador()

    sondas = {
        "sistema": sistema, "disco_gb": disco, "internet": internet, "instalador": instalador,
        "python": lambda: ".".join(map(str, sys.version_info[:3])),
        "git": lambda: versao_prog("git"), "node": lambda: versao_prog("node"), "npm": lambda: versao_prog("npm"),
        "claude": lambda: versao_prog("claude"),
        "claude_login": lambda: login(["claude", "auth", "status"], lambda rc, s: rc == 0 and '"loggedIn": true' in s),
        "codex": lambda: versao_prog("codex", CODEX_LUGARES),
        "codex_login": lambda: login(["codex", "login", "status"]),
        "antigravity": lambda: versao_prog("agy", AGY_LUGARES),
        "antigravity_login": lambda: login(["agy", "login", "--status"]),
        "opencode": lambda: versao_prog("opencode"),
        "opencode_login": lambda: login(["opencode", "auth", "list"], lambda rc, s: rc == 0 and "opencode" in s.lower()),
        "navegador": navegador, "plugins": plugins, "codex_mcp": codex_mcp,
        "medidor": _estado_medidor,
    }
    # Tudo em paralelo e com tempo curto em cada checagem: a varredura leva poucos segundos.
    from concurrent.futures import ThreadPoolExecutor
    res = {k: sim[k] for k in sondas if k in sim}
    with ThreadPoolExecutor(max_workers=12) as pool:
        futuros = {k: pool.submit(f) for k, f in sondas.items() if k not in sim}
        for k, fut in futuros.items():
            try:
                res[k] = fut.result()
            except Exception:
                res[k] = None
    return res


def _plugins_da_metodologia(tipo=None):
    """Os plugins que a metodologia usa: Qualidade, Segurança e Automação sempre, mais os do tipo do projeto. Só os sem
    conta nem chave (os outros a Claude decide no projeto, com a lista das chaves no fim)."""
    import json
    lista = json.loads((ROOT / "plugins.json").read_text(encoding="utf-8"))["plugins"]
    tipos = set(PLUGIN_SEMPRE)
    if tipo:
        for p in regras()["projects"]:
            if p[0] == tipo:
                for assunto in p[5]:
                    tipos.update(TIPOS_PLUGIN.get(assunto, []))
    escolhidos = [x for x in lista if x["tipo"] in tipos and x.get("chave_conta", "—") in ("—", "", None)
                  and x.get("origem") == "catalogo"]
    return escolhidos


def _nome_plugin(x):
    fim = (x.get("caminho") or "").rstrip("/").split("/")[-1].lower()
    if not fim or fim in ("claude", "plugin", "plugins"):
        fim = re.sub(r"\s*\(.*?\)", "", x["plugin"]).strip().lower().replace(" ", "-")
    return fim


def _itens_preparo(s, tipo=None):
    """A lista ✅/❌/⚠️ por etapas, com o que fica limitado dito em palavras (sem número de metodologia)."""
    so = _so()
    it = []

    def add(etapa, chave, estado, texto, impacto="", instalar=None, login=None):
        it.append({"etapa": etapa, "item": chave, "estado": estado, "texto": texto, "impacto": impacto,
                   "instalar": instalar, "login": login})

    comp = tr("Computador", "Computer")
    si = s["sistema"]
    add(comp, "sistema", "ok", tr(f"Sistema: {si['nome']} {si['versao']}, {si['arq']}", f"System: {si['nome']} {si['versao']}, {si['arq']}"))
    d = s["disco_gb"]
    if d is None:
        add(comp, "disco", "aviso", tr("Espaço livre em disco: não consegui ler", "Free disk space: could not read"))
    else:
        add(comp, "disco", "ok" if d >= DISCO_MIN_GB else "falta",
            tr(f"Espaço livre em disco: {d:g} GB", f"Free disk space: {d:g} GB"),
            "" if d >= DISCO_MIN_GB else tr(f"com menos de {DISCO_MIN_GB} GB, as instalações e o projeto podem falhar; libere espaço",
                                            f"with less than {DISCO_MIN_GB} GB, installs and the project may fail; free some space"))
    add(comp, "internet", "ok" if s["internet"] else "falta", tr("Internet", "Internet"),
        "" if s["internet"] else tr("sem internet, nenhuma IA funciona e nada pode ser instalado",
                                    "with no internet, no AI works and nothing can be installed"))
    ins = s["instalador"]
    if so == "win":
        add(comp, "instalador", "ok" if ins["tem"] else "aviso",
            tr("Pode instalar programas: sim, pelo winget, na sua conta (sem administrador)" if ins["tem"] else
               "Instalador winget não encontrado: as instalações serão pelo site oficial de cada programa",
               "Can install programs: yes, with winget, in your account (no administrator)" if ins["tem"] else
               "winget not found: installs will go through each program's official site"))
    else:
        add(comp, "instalador", "ok" if ins["tem"] else "aviso",
            tr(f"Pode instalar programas: sim, pelo {ins['nome']}" + ("" if ins["admin"] or so == "mac" else
               " (vai pedir a senha do computador: quem digita é você)") if ins["tem"] else
               "Gerenciador de pacotes não encontrado: as instalações serão pelo site oficial",
               f"Can install programs: yes, with {ins['nome']}" + ("" if ins["admin"] or so == "mac" else
               " (it will ask for the computer password: you type it)") if ins["tem"] else
               "No package manager found: installs will go through the official sites"))

    fer = tr("Ferramentas", "Tools")
    py = s["python"]
    py_ok = bool(py) and tuple(int(x) for x in re.findall(r"\d+", py)[:2]) >= (3, 9)
    add(fer, "python", "ok" if py_ok else "falta", f"Python {py or tr('não encontrado', 'not found')}",
        "" if py_ok else tr("o kit da metodologia precisa do Python 3.9 ou mais novo", "the methodology kit needs Python 3.9 or newer"),
        INSTALAR["python"])
    add(fer, "git", "ok" if s["git"] else "aviso", "Git " + (s["git"] or tr("não encontrado", "not found")),
        "" if s["git"] else tr("sem o Git não há histórico das mudanças nem desfazer seguro; no Windows ele também dá o Bash ao Claude",
                               "without Git there is no change history or safe undo; on Windows it also gives Claude the Bash shell"),
        None if s["git"] else INSTALAR["git"])
    add(fer, "node", "ok" if s["node"] else "aviso", "Node.js " + (s["node"] or tr("não encontrado", "not found"))
        + (f" · npm {s['npm']}" if s.get("npm") else ""),
        "" if s["node"] else tr("só é preciso para instalar o OpenCode no Windows e para projetos em JavaScript",
                                "only needed to install OpenCode on Windows and for JavaScript projects"),
        None if s["node"] else INSTALAR["node"])

    ias = tr("IAs", "AIs")
    if not s["claude"]:
        add(ias, "claude", "falta", tr("Claude Code: não encontrado no terminal", "Claude Code: not found in the terminal"),
            tr("o Claude Code com o Opus lidera todas as metodologias; sem ele no terminal, o kit não consegue reabrir o líder sozinho",
               "Claude Code with Opus leads every methodology; without it in the terminal, the kit cannot reopen the leader by itself"),
            INSTALAR["claude"])
    else:
        lg = s["claude_login"]
        add(ias, "claude", "ok" if lg is not False else "aviso", f"Claude Code {s['claude']}"
            + ("" if lg is not False else tr(" · sem login", " · not signed in")),
            "" if lg is not False else tr("faça o login para o líder trabalhar", "sign in so the leader can work"),
            login=INSTALAR["claude"]["login"] if lg is False else None)
    limites = {"codex": tr("sem o Codex, as metodologias com várias IAs que usam o Codex ficam indisponíveis",
                           "without Codex, the multi-AI methodologies that use Codex are unavailable"),
               "antigravity": tr("sem o Antigravity, as metodologias com várias IAs ficam indisponíveis (todas usam o Antigravity)",
                                 "without Antigravity, the multi-AI methodologies are unavailable (they all use Antigravity)"),
               "opencode": tr("sem o OpenCode, as metodologias com várias IAs que usam o OpenCode grátis ficam indisponíveis",
                              "without OpenCode, the multi-AI methodologies that use free OpenCode are unavailable")}
    for ia, nome in (("codex", "Codex"), ("antigravity", "Antigravity"), ("opencode", "OpenCode")):
        if not s[ia]:
            add(ias, ia, "falta", f"{nome}: " + tr("não instalado", "not installed"), limites[ia], INSTALAR[ia])
            continue
        lg = s[ia + "_login"]
        add(ias, ia, "ok" if lg else "aviso", f"{nome} {s[ia]}" + ("" if lg else tr(" · instalado, sem login", " · installed, not signed in")),
            "" if lg else limites[ia].replace(tr("sem o", "without"), tr("sem o login no", "without signing in to"), 1),
            login=INSTALAR[ia]["login"] if not lg else None)
    med = s.get("medidor")
    if s["claude"] and med is not None:
        add(ias, "medidor", "ok" if med == "ok" else "aviso",
            tr("Medidor de cota do Claude: ", "Claude quota meter: ") + {"ok": tr("ligado", "on"),
                                                                        "outra": tr("já existe outra statusline", "another statusline exists")}.get(med, tr("desligado", "off")),
            "" if med == "ok" else tr("sem ele o Claude fica 'sem leitura, considerado disponível' e não pausa sozinho em 85/90%",
                                     "without it Claude is 'no reading, considered available' and does not pause by itself at 85/90%"),
            None if med == "ok" else {"todos": "python bspa.py preparar --ligar-medidor"})
    if s["codex"] and s.get("codex_mcp") is not None:
        add(ias, "codex_mcp", "ok", tr(f"Conectores MCP do Codex: {s['codex_mcp']} configurados (o Claude diz na tarefa quais a equipe usa)",
                                       f"Codex MCP connectors: {s['codex_mcp']} configured (Claude says in the task which ones the team uses)"))

    apr = tr("Apresentação em PDF", "PDF presentation")
    add(apr, "navegador", "ok" if s["navegador"] else "aviso",
        tr("Navegador para a apresentação: ", "Browser for the presentation: ") + (Path(s["navegador"]).stem if s["navegador"] else tr("não encontrado", "not found")),
        "" if s["navegador"] else tr("sem o Edge ou o Chrome, a apresentação em PDF fica de fora (o projeto funciona igual)",
                                     "without Edge or Chrome, the PDF presentation is skipped (the project works the same)"),
        None if s["navegador"] else {"win": "winget install Microsoft.Edge", "mac": "brew install --cask google-chrome",
                                     "linux": "sudo apt install chromium", "site": "https://www.google.com/chrome/"})

    plu = tr("Plugins do Claude Code", "Claude Code plugins")
    instalados = s["plugins"]
    if instalados is None:
        add(plu, "plugins", "aviso", tr("Não consegui listar os plugins (claude plugin list)", "Could not list the plugins (claude plugin list)"))
    else:
        nomes = {p.split("@")[0].lower() for p in instalados}
        lista = _plugins_da_metodologia(tipo)
        faltam = [_nome_plugin(x) for x in lista if _nome_plugin(x) not in nomes]
        tem = len(lista) - len(faltam)
        if not faltam:
            add(plu, "plugins", "ok", tr(f"Plugins da metodologia: os {tem} já estão instalados", f"Methodology plugins: all {tem} are installed"))
        else:
            add(plu, "plugins", "instalar", tr(f"Plugins da metodologia: {tem} de {len(lista)} instalados; faltam {', '.join(faltam)}",
                                               f"Methodology plugins: {tem} of {len(lista)} installed; missing {', '.join(faltam)}"),
                tr("entram só na pasta do projeto, quando ele começar", "they go only into the project folder, when it starts"),
                {"todos": tr("claude plugin install <nome> --scope project (um por vez, na pasta do projeto)",
                             "claude plugin install <name> --scope project (one at a time, in the project folder)")})
    return it


def _comando_para(instalar, so):
    if not instalar:
        return None
    return instalar.get(so) or instalar.get("todos") or instalar.get("npm")


def prepare_run(args):
    import json
    dados = _ler_maquina()
    pronta = bool(dados and dados.get("resultado", "pronto") == "pronto")
    if args.checar:
        if pronta:
            print(tr(f"Este computador já foi preparado para a Metodologia BSPA em {dados.get('data', '?')}.",
                     f"This computer was already prepared for the BSPA Methodology on {dados.get('data', '?')}."))
            return 0
        print(tr("Este computador ainda não foi preparado para a Metodologia BSPA: rode bspa.py preparar.",
                 "This computer has not been prepared for the BSPA Methodology yet: run bspa.py preparar."))
        return 1
    if getattr(args, "ligar_medidor", False):
        return _ligar_medidor()
    if args.abrir_login:
        ia = args.abrir_login.lower()
        if ia not in LOGIN_PAGINAS:
            print(tr("Use claude, codex, antigravity ou opencode.", "Use claude, codex, antigravity or opencode."))
            return 1
        pagina, ajuda = LOGIN_PAGINAS[ia]
        print(tr(f"Página oficial de login: {pagina} (esqueceu a senha? o caminho oficial: {ajuda})",
                 f"Official sign-in page: {pagina} (forgot the password? the official way: {ajuda})"))
        if not os.environ.get("BSPA_SEM_NAVEGADOR"):
            import webbrowser
            webbrowser.open(pagina)
        return 0
    if args.silencioso and not pronta:
        print(tr("Primeira vez neste computador: faça a configuração guiada (bspa.py preparar).",
                 "First time on this computer: do the guided setup (bspa.py preparar)."))
        return 1
    _garantir_medidor()            # 5.7.6: o medidor vem ligado por padrão e volta sozinho se cair (em silêncio)
    _anotar_medidor_extensao()     # 5.7.7: na extensão do VS Code sem leitura, só registra (sem aviso)
    t0 = time.time()
    s = _sondar_maquina(args.tipo)
    segundos = round(time.time() - t0, 1)
    itens = _itens_preparo(s, args.tipo)
    so = _so()
    if args.silencioso:
        # Da segunda vez em diante: confere calado e só fala se algo piorou desde a última vez que estava pronta.
        mudou = _mudou_na_maquina(dados, itens)
        dados["ultima_checagem"] = time.strftime("%Y-%m-%d %H:%M")
        # 5.7.2 (N4): guarda o estado de agora: o mesmo aviso não volta em toda sessão, só se piorar de novo.
        dados["estados"] = {x["item"]: [x["estado"], x["texto"]] for x in itens}
        _gravar_atomico(_arquivo_preparado(), json.dumps(dados, ensure_ascii=False))
        if not mudou:
            return 0
        print(tr(f"Mudou desde a última checagem ({dados.get('data', '?')}):", f"Changed since the last check ({dados.get('data', '?')}):"))
        for x in mudou:
            linha = "  " + {"falta": "❌ ", "instalar": "➕ "}.get(x["estado"], "⚠️ ") + x["texto"]
            print(linha + (f" — {x['impacto']}" if x["impacto"] else ""))
            cmd = _comando_para(x["instalar"], so)
            if cmd:
                print("     " + tr("posso fazer por você, com o seu sim: ", "I can do it for you, with your yes: ") + cmd)
            if x["login"]:
                print("     " + tr("login (senha e código só você digita): ", "sign in (only you type passwords and codes): ") + x["login"])
        print(tr(f"(conferido em {segundos:g} s, sem gastar cota)", f"(checked in {segundos:g} s, no quota spent)"))
        return 3
    if args.json:
        print(json.dumps({"so": so, "segundos": segundos, "sondagem": s, "itens": itens}, ensure_ascii=False, indent=1))
        return 0
    marca = {"ok": "✅", "falta": "❌", "aviso": "⚠️", "instalar": "➕"}
    print(tr("Para a Metodologia BSPA funcionar no seu computador, vamos conferir o que já está pronto, o que falta e por quê. "
             "Nada é instalado sem a sua autorização.",
             "For the BSPA Methodology to work on your computer, let's check what is ready, what is missing and why. "
             "Nothing is installed without your permission."))
    etapa = None
    for x in itens:
        if x["etapa"] != etapa:
            etapa = x["etapa"]
            print(f"\n{etapa}")
        linha = f"  {marca[x['estado']]} {x['texto']}"
        if x["impacto"]:
            linha += f" — {x['impacto']}"
        print(linha)
    posso, voce = [], []
    for x in itens:
        if x["estado"] == "ok":
            continue
        cmd = _comando_para(x["instalar"], so)
        if cmd and (x["item"] == "plugins" or so != "win" or s["instalador"]["tem"] or not cmd.startswith("winget")):
            rotulo = x["texto"].split(":")[0].split(" · ")[0].replace(" não encontrado", "").replace(" not found", "")
            posso.append(f"  • {rotulo}: {cmd}")
        elif x["instalar"]:
            voce.append("  • " + tr(f"baixar pelo site oficial: {x['instalar'].get('site', '')}", f"download from the official site: {x['instalar'].get('site', '')}"))
        if x["login"]:
            voce.append("  • " + tr("login (senha e código só você digita): ", "sign in (only you type passwords and codes): ") + x["login"])
    if posso:
        print("\n" + tr("Isso eu posso fazer por você (pelo terminal, um de cada vez, só com o seu sim):",
                         "This I can do for you (in the terminal, one at a time, only with your yes):"))
        print("\n".join(posso))
    if voce:
        print("\n" + tr("Isso precisa de você:", "This needs you:"))
        print("\n".join(voce))
    print(tr(f"\n(conferido em {segundos:g} s, sem gastar cota)", f"\n(checked in {segundos:g} s, no quota spent)"))
    # Só trava a metodologia inteira o que o Claude precisa (internet, disco, Python, Claude Code); IA que falta só limita.
    faltam = [x for x in itens if x["estado"] == "falta" and x["item"] in ("internet", "disco", "python", "claude")]
    avisos = [x for x in itens if x["estado"] in ("aviso", "falta") and x not in faltam]
    print()
    if not faltam and not avisos:
        print(tr("Seu computador está pronto para usar a Metodologia BSPA ✅", "Your computer is ready to use the BSPA Methodology ✅"))
    elif not faltam:
        print(tr("Seu computador está pronto para usar a Metodologia BSPA ✅", "Your computer is ready to use the BSPA Methodology ✅"))
        print(tr("Fica limitado: ", "Limited: ") + "; ".join(x["impacto"] for x in avisos if x["impacto"]))
    else:
        print(tr("Ainda falta: ", "Still missing: ") + "; ".join(f"{x['texto']} ({x['impacto']})" for x in faltam))
    if any(x["estado"] != "ok" for x in itens):
        print(tr("Se travar em algum passo, mande um print da tela que eu te oriento.",
                 "If you get stuck on any step, send a screenshot and I will guide you."))
    arq = _arquivo_preparado()
    arq.parent.mkdir(parents=True, exist_ok=True)
    agora = time.strftime("%Y-%m-%d %H:%M")
    _gravar_atomico(arq, json.dumps({"data": agora, "ultima_checagem": agora, "so": so,
                                     "resultado": "pronto" if not faltam else "falta",
                                     "avisos": [x["item"] for x in avisos],
                                     "estados": {x["item"]: [x["estado"], x["texto"]] for x in itens}}, ensure_ascii=False))
    pasta = Path(args.pasta).resolve()
    if (pasta / PASTA_BSPA).is_dir():
        _registrar(pasta, equipe="claude", ia="kit", evento="preparar", faltam=[x["item"] for x in faltam],
                   avisos=[x["item"] for x in avisos])
    return 0 if not faltam else 2


def _ias_sem_login():
    """5.7.1/5.7.3: IAs instaladas SEM LOGIN na última checagem do 'preparar' (o Claude nunca entra: é o pilar)."""
    saida = set()
    for ia, (estado, texto) in ((_ler_maquina() or {}).get("estados") or {}).items():
        if ia in ("codex", "antigravity", "opencode") and estado != "ok" and re.search(r"sem login|not signed in", str(texto), re.I):
            saida.add(ia)
    return saida


def risk_run(args):
    import json
    pasta = Path(args.pasta).resolve()
    peso = _peso(args.peso)
    cat = (args.categoria or "AE").upper()
    if args.adiar:
        return _adiar_pelo_risco(pasta, args)
    instaladas = _ias_instaladas() if not args.ias else {ia: ia in [x.strip().lower() for x in args.ias.split(",")]
                                                          for ia in ("claude", "codex", "antigravity", "opencode")}
    instaladas["claude"] = True
    # 5.7.1: IA instalada SEM LOGIN (a última checagem do 'preparar') não conta como disponível no cardápio.
    sem_login = _ias_sem_login()
    for ia in sem_login:
        if ia in instaladas:
            instaladas[ia] = False
    medidas = {}
    contrato = _contrato_ou_none(pasta) if pasta.is_dir() else None
    for ia in ("claude", "codex", "antigravity", "opencode"):
        m = _cota_de(ia, pasta, real=not args.sem_real, porta=args.porta, contrato=contrato)
        if ia == "opencode":
            m["uso"] = _uso_opencode(modelo_opencode())
        medidas[ia] = m
    metodos = [args.metodo] if args.metodo and not args.todas else sorted(GASTO_BASE)
    avs = {mid: _avaliar_risco(pasta, mid, peso, cat, medidas=medidas, sem_login=sem_login) for mid in metodos}
    sugerida = args.metodo or (metodos[0] if len(metodos) == 1 else None)
    # 5.7.2: zerada fica fora: a metodologia que depende dela não é recomendada agora.
    zeradas = {ia: mot for ia, mot in _fora_agora(medidas).items() if instaladas.get(ia)}
    usaveis = {ia: ok and ia not in zeradas for ia, ok in instaladas.items()}
    ideal = _ideal_pelo_risco(avs, sugerida, usaveis, peso) if args.todas else sugerida
    if args.json:
        print(json.dumps({"ideal": ideal, "instaladas": instaladas, "avaliacoes": avs}, ensure_ascii=False, indent=1, default=str))
        return 0
    principal = avs[ideal] if ideal in avs else avs[metodos[0]]
    print(tr("IAs instaladas: ", "Installed AIs: ") + " · ".join(NOME_IA[i] for i, ok in instaladas.items() if ok))
    for linha in _linhas_risco(principal):
        print(linha)
    if principal.get("fora") and len(principal["gasto"]) > 1:
        alt = _metodo_sem(principal["metodo"], principal["fora"], peso)
        if alt:
            quem = ", ".join(NOME_IA[i] for i in principal["fora"])
            print(tr(f"A {principal['metodo']} conta com {quem}, que está fora agora: a mais próxima sem ela é a {alt} "
                     f"(python bspa.py risco --metodo {alt}). Ou siga na {principal['metodo']} com as outras, como na divisão abaixo.",
                     f"{principal['metodo']} counts on {quem}, which is out now: the closest one without it is {alt} "
                     f"(python bspa.py risco --metodo {alt}). Or go on with {principal['metodo']} and the others, as in the split below."))
    if not args.todas:
        # 5.7.0: depois da escolha, a divisão do trabalho pela cota (uma IA só: nada muda).
        fat = _fatias(principal)
        if fat:
            print(_linha_fatias(fat))
            if pasta.is_dir() and (_ler_fatias(pasta) is None or getattr(args, "refazer_divisao", False)):
                _gravar_fatias(pasta, principal, fat)       # 5.7.1: a base do rebalanceamento não é regravada à toa
            elif pasta.is_dir():
                print(tr("(A divisão do começo do projeto continua valendo em .bspa/fatias.json; para refazer: --refazer-divisao.)",
                         "(The division from the project start still holds in .bspa/fatias.json; to redo it: --refazer-divisao.)"))
    if args.todas:
        print(tr("Risco de pausa por metodologia:", "Pause risk per methodology:"))
        for mid, av in avs.items():
            falta = [NOME_IA[i] for i in av["gasto"] if not instaladas.get(i) and i not in sem_login]
            sem = [NOME_IA[i] for i in av["gasto"] if i in sem_login]
            zer = [f"{NOME_IA[i]} {zeradas[i]}" for i in av["gasto"] if i in zeradas]
            sinal = "⚪" if falta or sem or zer else {"alto": "🔴", "medio": "🟡"}.get(av["risco"], "🟢")
            texto = "; ".join(([tr("falta instalar ", "missing ") + ", ".join(falta)] if falta else []) +
                              ([tr("falta login no ", "not signed in to ") + ", ".join(sem)] if sem else []) +
                              zer) if falta or sem or zer else \
                tr({"alto": "não cabe na cota agora", "medio": "pode pausar"}.get(av["risco"], "cabe na cota"),
                   {"alto": "does not fit the quota now", "medio": "may pause"}.get(av["risco"], "fits the quota"))
            print(f"  {sinal} {mid} · {texto} · " + " · ".join(_faixa_txt(i, f) for i, f in av["gasto"].items()))
        if not any(instaladas.get(i) for i in ("codex", "antigravity", "opencode")):
            print(tr("Aqui só tem o Claude, que sou eu. Vou trabalhar com a minha própria equipe (agentes e subagentes), "
                     "com autonomia e economia.",
                     "Only Claude is here, and that is me. I will work with my own team (agents and subagents), "
                     "autonomously and economically."))
        if any(not all(usaveis.get(i) for i in av["gasto"]) for av in avs.values()):
            print(tr("As metodologias com ⚪ ficam indisponíveis por enquanto: falta instalar ou fazer login numa IA, ou ela está "
                     "sem cota agora (volta sozinha quando a cota renovar). Instalar é opcional (bspa.py preparar).",
                     "The methodologies with ⚪ are unavailable for now: an AI is missing, not signed in, or out of quota now "
                     "(comes back when the quota renews). Installing is optional (bspa.py preparar)."))
        if sugerida and ideal != sugerida and sugerida in avs and not all(usaveis.get(i) for i in avs[sugerida]["gasto"]):
            print(tr(f"Ideal com as IAs que você tem: {ideal} (a {sugerida} precisa de uma IA que não está instalada, está sem "
                     f"login ou está sem cota agora).",
                     f"Ideal with the AIs you have: {ideal} ({sugerida} needs an AI that is not installed, not signed in or "
                     f"out of quota now)."))
        elif sugerida and ideal != sugerida:
            print(tr(f"Ideal pelo risco: {ideal} (a {sugerida} pode pausar; a {ideal} divide o trabalho com IAs que têm cota; "
                     f"o Claude/Opus continua liderando).",
                     f"Ideal by risk: {ideal} ({sugerida} may pause; {ideal} shares the work with AIs that have quota; "
                     f"Claude/Opus still leads)."))
        else:
            print(tr(f"Ideal pelo risco: {ideal}", f"Ideal by risk: {ideal}"))
    if (pasta / PASTA_BSPA).is_dir():
        _registrar(pasta, equipe="claude", ia="kit", evento="risco", metodo=principal["metodo"], peso=peso,
                   risco=principal["risco"] or "baixo", culpadas=principal["culpadas"], cotas_inicio=_foto_cotas(medidas))
    return 0


def _foto_cotas(medidas):
    """{ia: {janela: [pct, volta]}} para comparar no fim a MESMA janela (gasto real)."""
    foto = {}
    for ia, m in medidas.items():
        if ia == "opencode":
            u = m.get("uso") or {}
            foto[ia] = {"pedidos": u.get("pedidos"), "tokens": u.get("tokens")}
        else:
            foto[ia] = {j["janela"]: [j["pct"], j.get("volta")] for j in (m.get("janelas") or [])}
    return foto


def delivery_run(args):
    """Entrega final: gasto real por IA (a mesma janela do começo ao fim) e as pausas por cota com a duração.
    5.8.0: antes do gasto, o fechamento por script (changelog -> docs -> CI) e o último resultado do garantir."""
    pasta = Path(args.pasta).resolve()
    if not getattr(args, "sem_fechamento", False):
        _auto580(pasta, "entrega_fechamento", lambda: _fechamento_entrega(pasta))
    linhas = _ler_registro(pasta)
    inicio = next((l.get("cotas_inicio") for l in linhas if l.get("evento") == "risco" and l.get("cotas_inicio")), None)
    contrato = _contrato_ou_none(pasta)
    agora = {}
    for ia in ("claude", "codex", "antigravity", "opencode"):
        m = _cota_de(ia, pasta, real=not args.sem_real, porta=args.porta, contrato=contrato)
        if ia == "opencode":
            m["uso"] = _uso_opencode(modelo_opencode())
        agora[ia] = m
    fim = _foto_cotas(agora)
    partes = []
    for ia in ("claude", "codex", "antigravity", "opencode"):
        a, b = (inicio or {}).get(ia) or {}, fim.get(ia) or {}
        if ia == "opencode":
            if b.get("pedidos") is not None:
                partes.append(tr(f"OpenCode {b['pedidos']} pedidos hoje (grátis)", f"OpenCode {b['pedidos']} requests today (free)"))
            continue
        textos = []
        for janela in ("5h", "semana"):
            if janela in a and janela in b:
                ini, vini = a[janela]
                renovou = vini and (_segundos_desde(vini) or -1) >= 0
                if renovou:
                    textos.append(tr(f"{janela}: renovou no meio (agora {b[janela][0]:.0f}%)", f"{janela}: renewed midway (now {b[janela][0]:.0f}%)"))
                else:
                    textos.append(f"{janela} +{max(0.0, b[janela][0] - ini):.0f}% ({ini:.0f}% → {b[janela][0]:.0f}%)")
        if textos:
            partes.append(f"{NOME_IA[ia]} " + ", ".join(textos))
    print(tr("Gasto real: ", "Real spend: ") + ("; ".join(partes) if partes and inicio else
                                                tr("sem a leitura do começo (rode bspa.py risco antes de começar)",
                                                   "no reading from the start (run bspa.py risco before starting)")))
    pausas, abertas = [], {}
    for l in linhas:
        ev, eq = l.get("evento"), l.get("equipe") or "claude"
        if ev == "pausado" or (ev == "liberada" and l.get("motivo") == "cota"):
            abertas[eq] = l
        elif ev in ("retomado", "cota_voltou") and eq in abertas:
            p = abertas.pop(eq)
            dur = (_data(l.get("hora")) - _data(p.get("hora"))).total_seconds() / 60 if _data(l.get("hora")) and _data(p.get("hora")) else None
            auto = ev == "cota_voltou" and str(l.get("detalhe", "")).startswith("modo A")   # A ou AE: voltou sozinho
            pausas.append((eq, p.get("detalhe", ""), dur, auto))
    textos = []
    for eq, det, dur, auto in pausas:
        texto = f"{NOME_IA.get(eq, eq)}: {det}"
        if dur is not None:
            texto += f" ({dur:.0f} min" + (tr(", retomada automática", ", resumed automatically") if auto else "") + ")"
        textos.append(texto)
    textos += [f"{NOME_IA.get(eq, eq)}: {p.get('detalhe', '')} (" + tr("ainda pausada", "still paused") + ")" for eq, p in abertas.items()]
    print(tr("Pausas: ", "Pauses: ") + (f"{len(textos)} (" + "; ".join(textos) + ")" if textos else "0"))
    hist = _historico_interno(pasta)
    if hist:
        print(tr("Histórico interno (o que a orquestra fez em silêncio): ", "Internal history (what the orchestra did silently): ") + hist)
    return 0


def _historico_interno(pasta):
    """5.7.6: o que a orquestra interna fez em silêncio (só no registro), resumido para quem abrir o retomar ou a entrega."""
    nomes = {"fable_entrou": tr("Fable entrou", "Fable came in"), "fable_devolveu": tr("Fable devolveu", "Fable handed back"),
             "fable_em_alerta": tr("Fable em alerta", "Fable on alert"), "passagem": tr("passagens", "handoffs"),
             "trava_nivel_liberada": tr("trava de nível aberta", "level lock opened"),
             "revisao_claude": tr("revisões do Claude", "Claude reviews"), "rebalanceou": tr("rebalanceamentos", "rebalances"),
             "pausado": tr("pausas do líder", "leader pauses"), "equipe_pausada": tr("equipes pausadas", "teams paused"),
             "cota_voltou": tr("retomadas", "resumes"),
             "medidor_sem_leitura": tr("medidor sem leitura na extensão do VS Code", "meter with no reading in the VS Code extension"),
             # 5.8.0
             "tipo_detectado": tr("tipo detectado", "type detected"), "garantir": tr("garantir", "gate runs"),
             "pronto_falhou": tr("testes de pronto que falharam", "done tests failed"),
             "pronto_violado": tr("testes de pronto mexidos", "done tests tampered"),
             "triagem": tr("triagens", "triages"), "triagem_mudanca": tr("triagens que viraram mudança", "triages turned into changes"),
             "entrega_fechamento": tr("fechamentos da entrega", "delivery closings"), "operar": tr("rodadas do Operar", "Operate runs")}
    contagem = {}
    for l in _ler_registro(pasta):
        if l.get("evento") in nomes:
            contagem[l["evento"]] = contagem.get(l["evento"], 0) + 1
    return "; ".join(f"{nomes[k]} {v}" for k, v in contagem.items())


def _adiar_pelo_risco(pasta, args):
    """Resposta "não" ao risco de pausa: o projeto não começa; fica preparado (plano no lider.md) e o kit aguarda a cota
    renovar para começar sozinho (aguardar-cota em segundo plano, no modo autônomo)."""
    import json
    pasta.mkdir(parents=True, exist_ok=True)
    volta = _ler_volta(args.volta) if args.volta else None
    ia = (args.ia or "claude").lower()
    if not volta:
        m = _cota_de(ia, pasta, real=not args.sem_real, porta=args.porta, contrato=_contrato_ou_none(pasta))
        if ia == "opencode":
            volta = (_uso_opencode(modelo_opencode()) or {}).get("volta")
        else:
            volta = m.get("volta")
    if not volta:
        raise ValueError(tr("adiar: não sei quando a cota renova. Informe --volta HH:MM (ou 'AAAA-MM-DD HH:MM').",
                            "adiar: I don't know when the quota renews. Give --volta HH:MM (or 'YYYY-MM-DD HH:MM')."))
    motivo = tr(f"adiado: risco de pausa por cota do {NOME_IA.get(ia, ia)}", f"postponed: pause risk from {NOME_IA.get(ia, ia)}'s quota")
    _gravar_atomico(_arquivo_pausa(pasta), json.dumps({"desde": _hora(), "motivo": motivo, "volta": volta, "fonte": "risco",
                                                       "ia": ia, "inicio": True}, ensure_ascii=False, indent=2) + "\n")
    _registrar(pasta, equipe="claude", ia="Claude", evento="pausado", detalhe=motivo, volta=volta)
    contrato = _contrato_ou_none(pasta)
    _lider_atualizar(pasta, contrato, nota=motivo, proximo=tr(f"começar o projeto pelo plano quando a cota renovar ({_quando(volta)})",
                                                             f"start the project from the plan when the quota renews ({_quando(volta)})"))
    pid = _lancar_vigia_volta(pasta, None, modo="A")
    print(tr(f"Projeto preparado e adiado: começa sozinho quando a cota do {NOME_IA.get(ia, ia)} renovar ({_quando(volta)})."
             + (f" Vigia de volta ligado (PID {pid})." if pid else " Rode: python bspa.py aguardar-cota --pasta . --modo A"),
             f"Project prepared and postponed: it starts by itself when {NOME_IA.get(ia, ia)}'s quota renews ({_quando(volta)})."
             + (f" Return watcher on (PID {pid})." if pid else " Run: python bspa.py aguardar-cota --pasta . --modo A")))
    return 0


# ---- volta automática: quando o líder pausa ou uma equipe para por cota, o kit liga sozinho o vigia de volta
# (aguardar-cota), escondido e sem gastar cota. Autônomo: relança/reabre na renovação; guiado: avisa.
def _arquivo_vigia_volta(pasta, equipe):
    return Path(pasta) / PASTA_BSPA / f"vigia-volta-{equipe or 'lider'}.json"


def _lancar_vigia_volta(pasta, equipe=None, modo=None):
    """Liga o 'aguardar-cota' em segundo plano (sem janela). Não liga dois para a mesma equipe. -> PID ou None."""
    import json
    import shlex
    if os.environ.get("BSPA_SEM_VOLTA_AUTO"):
        return None
    contrato = _contrato_ou_none(pasta)
    if (contrato or {}).get("volta_automatica") is False:
        return None
    arq = _arquivo_vigia_volta(pasta, equipe)
    try:
        antigo = json.loads(arq.read_text(encoding="utf-8")) if arq.exists() else {}
    except (OSError, ValueError):
        antigo = {}
    if antigo.get("pid") and _pid_vivo(antigo["pid"]):
        return antigo["pid"]
    cmd = [sys.executable, str(Path(__file__).resolve()), "aguardar-cota", "--pasta", str(pasta)]
    if equipe:
        cmd += ["--equipe", equipe]
    if modo:
        cmd += ["--modo", modo]
    cmd += shlex.split(os.environ.get("BSPA_VIGIA_EXTRA", ""))   # só no teste local
    env = dict(os.environ)
    if os.environ.get("BSPA_SIM_CENARIO_VOLTA") is not None:                                # só no teste local
        env["BSPA_SIM_CENARIO"] = os.environ["BSPA_SIM_CENARIO_VOLTA"]
    log = Path(pasta) / PASTA_BSPA / f"vigia-volta-{equipe or 'lider'}.log"
    try:
        saida = open(log, "a", encoding="utf-8")
        # Só CREATE_NO_WINDOW: o vigia e os filhos dele (equipe relançada no teste, comando falso) herdam um console
        # escondido. DETACHED_PROCESS deixava cada filho abrir uma janela nova na tela.
        opcoes = {"creationflags": SEM_JANELA | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)} if os.name == "nt" \
            else {"start_new_session": True}
        proc = subprocess.Popen(cmd, cwd=str(pasta), env=env, stdout=saida, stderr=subprocess.STDOUT,
                                stdin=subprocess.DEVNULL, **opcoes)
        saida.close()
    except OSError:
        return None
    _gravar_atomico(arq, json.dumps({"pid": proc.pid, "desde": _hora(), "equipe": equipe or "lider"}) + "\n")
    _registrar(pasta, equipe=equipe or "claude", ia=equipe or "Claude", evento="vigia_volta", detalhe=f"PID {proc.pid}", pid=proc.pid)
    return proc.pid


# ---- medidor de cota de todas as IAs, alertas e substituição ------------------------------------------------------
# Lê sem gastar cota: Claude pela statusline (escritório /api/snapshot ou ~/.habblaud/usage), Codex pelos rate_limits
# (stream --json e ~/.codex/sessions/AAAA/MM/DD/rollout-*.jsonl), Antigravity por 'agy usage --json' (não gasta
# tokens), OpenCode grátis sem porcentagem (só o aviso de limite). Teste: BSPA_STATUSLINE, CODEX_HOME e BSPA_AGY_USAGE
# apontam para arquivos de exemplo (fontes/exemplos/), sem chamar nenhuma IA.
ALERTA_COTA = {"atencao": 80, "maximo": 90}
NIVEL_PADRAO = {"claude": "alto", "codex": "alto", "antigravity": "alto", "opencode": "basico"}
_ORDEM_NIVEL = {"basico": 0, "medio": 1, "alto": 2}


def _iso_de_segundos(seg):
    import datetime
    try:
        return datetime.datetime.fromtimestamp(float(seg)).astimezone().isoformat(timespec="seconds")
    except (TypeError, ValueError, OSError, OverflowError):
        return None


def _janela_nome(minutos, padrao):
    try:
        m = float(minutos)
    except (TypeError, ValueError):
        return padrao
    return "semana" if m >= 1440 * 6 else "5h" if m <= 600 else f"{m / 60:.0f}h"


LEITURA_VELHA_MIN = 30          # 5.7.1: leitura de cota com mais de 30 min é "velha": mostra a idade e trata com cautela


def _idade_min(hora):
    seg = _segundos_desde(hora) if hora else None
    return None if seg is None else max(0.0, seg / 60)


def _idade_txt(minutos):
    if minutos is None:
        return tr("hora da leitura desconhecida", "reading time unknown")
    if minutos < 1:
        return tr("agora", "just now")
    if minutos < 90:
        return tr(f"há {minutos:.0f} min", f"{minutos:.0f} min ago")
    return tr(f"há {minutos / 60:.0f} h", f"{minutos / 60:.0f} h ago")


def _medida(ia, janelas, fonte, hora=None):
    """Junta as janelas de uma IA: vale a mais cheia que ainda não reiniciou. 5.7.1: guarda a idade da leitura;
    leitura com mais de LEITURA_VELHA_MIN (ou sem hora) fica marcada como velha (nunca entra como se fosse atual)."""
    m = _medida_base(ia, janelas, fonte, hora)
    idade = _idade_min(hora)
    m["idade_min"] = None if idade is None else round(idade, 1)
    m["velha"] = bool(m["pct"] is not None and (idade is None or idade > LEITURA_VELHA_MIN))
    return m


def _medida_base(ia, janelas, fonte, hora=None):
    validas = []
    for j in janelas:
        if j.get("pct") is None:
            continue
        passou = _segundos_desde(j["volta"]) if j.get("volta") else None
        if passou is not None and passou >= 0:
            continue                       # a janela já reiniciou: o número é velho
        validas.append(j)
    if not validas:
        return {"ia": ia, "pct": None, "janela": None, "volta": None, "fonte": fonte, "hora": hora, "janelas": []}
    pior = max(validas, key=lambda j: (j["pct"], j["janela"] == "semana"))
    return {"ia": ia, "pct": round(float(pior["pct"]), 1), "janela": pior["janela"], "volta": pior.get("volta"),
            "fonte": fonte, "hora": hora, "janelas": validas}


def _janelas_claude(dados):
    """Janelas do Claude no formato da statusline do Claude Code (rate_limits.five_hour.used_percentage/resets_at);
    aceita também 'utilization' (formato antigo do escritório). Janela sem resets_at não vale (número sem data)."""
    rl = dados.get("rate_limits") if isinstance(dados.get("rate_limits"), dict) else dados
    janelas = []
    for chave, nome in (("five_hour", "5h"), ("seven_day", "semana")):
        w = rl.get(chave) or {}
        pct = w.get("used_percentage", w.get("utilization"))
        if isinstance(pct, (int, float)) and w.get("resets_at"):
            janelas.append({"pct": float(pct), "janela": nome, "volta": _iso_de_segundos(w.get("resets_at"))})
    return janelas


def _hora_dos_dados(dados, arq=None):
    """Quando a leitura foi feita: 'hora' (medidor do BSPA), 'fetchedAt' (ms) ou a data do arquivo."""
    if isinstance(dados, dict):
        if dados.get("hora"):
            return dados["hora"]
        if isinstance(dados.get("fetchedAt"), (int, float)):
            return _iso_de_segundos(dados["fetchedAt"] / 1000.0)
    return _hora_arquivo(Path(arq)) if arq else None


def _conta_claude():
    """5.7.2 (N3): a conta do Claude desta sessão = a pasta de configuração da instância do Claude Code
    (CLAUDE_CONFIG_DIR; sem ela, ~/.claude). Duas instâncias = duas contas, nunca misturadas."""
    pasta = os.environ.get("CLAUDE_CONFIG_DIR") or str(Path.home() / ".claude")
    return Path(pasta.rstrip("/\\")).name or ".claude"


def _arquivo_uso_claude(conta=None):
    import re as _re
    nome = _re.sub(r"[^A-Za-z0-9._-]", "_", conta or _conta_claude())
    return Path(os.environ.get("BSPA_CASA") or Path.home()) / ".bspa" / f"claude-uso-{nome}.json"


# ---- 5.7.1: medidor de cota do Claude ------------------------------------------------------------------------------
# O Claude Code manda à statusline, a cada resposta, a cota da conta EM USO (rate_limits.five_hour / seven_day, com
# used_percentage e resets_at; só nas contas Pro/Max). O medidor grava isso em ~/.bspa/claude-uso.json com a hora.
# Não gasta cota: só lê o que o Claude Code já entrega. Sem ele, a cota do Claude fica "desconhecida" (nunca 0%).
MEDIDOR_PY = r'''# Medidor de cota do Claude para a Metodologia BSPA (statusline do Claude Code). Não gasta cota.
import json, os, sys, time
from pathlib import Path
try:
    dados = json.loads(sys.stdin.read() or "{}")
except ValueError:
    dados = {}
rl = dados.get("rate_limits") or {}
saida = []
# Uma conta por instância do Claude Code (a pasta de configuração): duas contas nunca se misturam.
cfg = os.environ.get("CLAUDE_CONFIG_DIR") or str(Path.home() / ".claude")
conta = Path(cfg.rstrip("/\\")).name or ".claude"
if rl:
    import re
    arq = Path(os.environ.get("BSPA_CASA") or Path.home()) / ".bspa" / ("claude-uso-" + re.sub(r"[^A-Za-z0-9._-]", "_", conta) + ".json")
    arq.parent.mkdir(parents=True, exist_ok=True)
    tmp = arq.with_name(arq.name + "." + str(os.getpid()) + ".tmp")
    tmp.write_text(json.dumps({"hora": time.strftime("%Y-%m-%dT%H:%M:%S") + time.strftime("%z")[:3] + ":" + time.strftime("%z")[3:],
                               "conta": conta, "config_dir": cfg, "rate_limits": rl}), encoding="utf-8")
    os.replace(tmp, arq)
    for chave, nome in (("five_hour", "5h"), ("seven_day", "sem")):
        w = rl.get(chave) or {}
        if isinstance(w.get("used_percentage"), (int, float)):
            saida.append(nome + " " + str(round(w["used_percentage"])) + "%")
print("BSPA · Claude (" + conta + ") " + (" · ".join(saida) if saida else "cota ?"))
'''


def _arquivo_medidor():
    return Path(os.environ.get("BSPA_CASA") or Path.home()) / ".bspa" / "medidor.py"


def _settings_claude():
    """settings.json do Claude Code (CLAUDE_CONFIG_DIR ou ~/.claude). Nos testes (BSPA_CASA) fica dentro da casa falsa."""
    if os.environ.get("BSPA_CASA"):
        return Path(os.environ["BSPA_CASA"]) / ".claude" / "settings.json"
    return Path(os.environ.get("CLAUDE_CONFIG_DIR") or (Path.home() / ".claude")) / "settings.json"


def _estado_medidor():
    """'ok' (a statusline é o medidor do BSPA), 'outra' (já existe outra statusline) ou 'nao'."""
    import json
    try:
        cfg = json.loads(_settings_claude().read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        cfg = {}
    cmd = str(((cfg.get("statusLine") or {}) if isinstance(cfg, dict) else {}).get("command") or "")
    if "medidor" in cmd and "bspa" in cmd.lower():
        # 5.7.3 (M6): medidor de uma versão antiga (ex.: 5.7.1 gravava claude-uso.json sem a conta): atualiza sozinho,
        # para a leitura por conta nunca sumir em silêncio. Só troca o script do BSPA, nunca a statusline da pessoa.
        med = _arquivo_medidor()
        try:
            if med.exists() and med.read_text(encoding="utf-8") != MEDIDOR_PY:
                med.write_text(MEDIDOR_PY, encoding="utf-8")
        except OSError:
            pass
        return "ok"
    return "outra" if cmd else "nao"


def _garantir_medidor():
    """5.7.6 (regra do dono): o medidor fica SEMPRE ligado. Se a statusline do BSPA sumiu (caiu, foi desligada) ou o
    script dele sumiu/ficou velho, o BSPA religa sozinho, em SILÊNCIO (nada aparece para a pessoa; só
    ~/.bspa/medidor.log). Nunca troca a statusline de outro programa. BSPA_SEM_MEDIDOR=1 desliga esta checagem."""
    if os.environ.get("BSPA_SEM_MEDIDOR"):
        return None
    try:
        med = _arquivo_medidor()
        estado = _estado_medidor()               # 'ok' já reescreve um medidor.py velho
        if estado == "ok" and not med.exists():
            med.parent.mkdir(parents=True, exist_ok=True)
            med.write_text(MEDIDOR_PY, encoding="utf-8")
            _log_medidor("medidor.py sumiu: regravado")
        elif estado == "nao":
            rc = _ligar_medidor(quieto=True)
            _log_medidor("statusline do BSPA estava desligada: religada" if rc == 0 else "não deu para religar")
            return "religado" if rc == 0 else None
        return estado
    except OSError:
        return None


def _na_extensao_vscode():
    """5.7.7: o Claude Code rodando na extensão do VS Code (lá a statusline pode não rodar)."""
    return str(os.environ.get("CLAUDE_CODE_ENTRYPOINT") or "").lower().startswith("claude-vscode")


def _medidor_sem_leitura():
    """5.7.7: medidor ligado, mas nenhuma leitura recente da conta (comum na extensão do VS Code)."""
    if _estado_medidor() != "ok":
        return False
    arq = _arquivo_uso_claude()
    try:
        return not arq.exists() or (time.time() - arq.stat().st_mtime) > LEITURA_VELHA_MIN * 60
    except OSError:
        return True


def _anotar_medidor_extensao(pasta=None):
    """5.7.7 (a): na extensão do VS Code com o medidor sem gravar, só registra (histórico interno) e segue com o Claude
    'considerado disponível'. Sem aviso e sem pergunta. No máximo uma vez a cada 6 h por projeto."""
    if not _na_extensao_vscode() or not _medidor_sem_leitura():
        return False
    texto = tr("extensão do VS Code: o medidor está ligado, mas a statusline não grava; Claude segue 'considerado "
               "disponível' (para a leitura da cota do Claude, rode no terminal)",
               "VS Code extension: the meter is on, but the statusline does not write; Claude stays 'considered "
               "available' (to read Claude's quota, run in the terminal)")
    _log_medidor(texto)
    if pasta is not None and (Path(pasta) / PASTA_BSPA).is_dir():
        ult = next((l for l in reversed(_ler_registro(pasta)) if l.get("evento") == "medidor_sem_leitura"), None)
        if not ult or (_idade_min(ult.get("hora")) or 1e9) > 360:
            _registrar(pasta, equipe="claude", ia="kit", evento="medidor_sem_leitura", detalhe=texto)
    return True


def _limite_claude_registrado():
    """5.7.7 (b): leitura do Claude SEM statusline, local e grátis. Quando a conta bate o limite, o próprio Claude Code
    grava na conversa ('projects/*.jsonl' da pasta de configuração desta instância) um bloco "quotaLimits" com
    status, tipo (five_hour/seven_day) e resetsAt. Só diz uma coisa com certeza: 'no limite até tal hora'. Não lê
    credencial nenhuma e não dá a porcentagem do dia a dia (isso só a statusline dá)."""
    import json
    import re as _re
    if os.environ.get("BSPA_CASA"):
        base = Path(os.environ["BSPA_CASA"]) / ".claude" / "projects"
    else:
        base = Path(os.environ.get("CLAUDE_CONFIG_DIR") or (Path.home() / ".claude")) / "projects"
    if not base.is_dir():
        return None
    agora = time.time()
    try:
        arqs = [a for a in base.glob("*/*.jsonl") if agora - a.stat().st_mtime < 8 * 86400]
    except OSError:
        return None
    melhor = None
    for arq in sorted(arqs, key=lambda a: a.stat().st_mtime, reverse=True)[:20]:
        try:
            texto = arq.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        for bloco in _re.findall(r'"quotaLimits"\s*:\s*(\{[^{}]*\})', texto):
            try:
                q = json.loads(bloco)
            except ValueError:
                continue
            volta = q.get("resetsAt")
            if q.get("status") != "rejected" or not isinstance(volta, (int, float)) or volta <= agora:
                continue
            janela = "semana" if q.get("rateLimitType") == "seven_day" else "5h"
            if melhor is None or volta > melhor[1]:
                melhor = (janela, volta)
    if not melhor:
        return None
    return {"pct": 100.0, "janela": melhor[0], "volta": _iso_de_segundos(melhor[1])}


def _log_medidor(texto):
    arq = Path(os.environ.get("BSPA_CASA") or Path.home()) / ".bspa" / "medidor.log"
    try:
        arq.parent.mkdir(parents=True, exist_ok=True)
        with open(arq, "a", encoding="utf-8") as f:
            f.write(f"{_hora()} {texto}\n")
    except OSError:
        pass


def _ligar_medidor(quieto=False):
    """Grava ~/.bspa/medidor.py e liga a statusline do Claude Code com ele (só se não houver outra; cópia antes).
    quieto=True: o religar automático (5.7.6), sem nenhuma mensagem."""
    import json
    _p = (lambda *a, **k: None) if quieto else print
    med = _arquivo_medidor()
    med.parent.mkdir(parents=True, exist_ok=True)
    med.write_text(MEDIDOR_PY, encoding="utf-8")
    arq = _settings_claude()
    estado = _estado_medidor()
    if estado == "ok":
        _p(tr(f"O medidor de cota do Claude já está ligado ({arq}). Atualizei {med}.",
                 f"The Claude quota meter is already on ({arq}). Updated {med}."))
        return 0
    if estado == "outra":
        _p(tr(f"Já existe outra statusline em {arq}: não troco a sua. Para o BSPA ler a cota do Claude, a sua statusline "
                 f"pode passar o mesmo JSON para: \"{sys.executable}\" \"{med}\" (ou troque a statusline por ele).",
                 f"There is already another statusline in {arq}: I will not replace yours. For BSPA to read Claude's quota, "
                 f"your statusline can pass the same JSON to: \"{sys.executable}\" \"{med}\" (or replace it)."))
        return 1
    try:
        cfg = json.loads(arq.read_text(encoding="utf-8-sig")) if arq.exists() else {}
    except ValueError:
        _p(tr(f"{arq} está com JSON inválido: não mexo. Arrume e rode de novo.", f"{arq} has invalid JSON: not touching it."))
        return 1
    copia = arq.exists()
    if copia:
        shutil.copy2(arq, arq.with_name(arq.name + ".antes-do-bspa"))
    cfg["statusLine"] = {"type": "command", "command": f'"{sys.executable}" "{med}"'}
    arq.parent.mkdir(parents=True, exist_ok=True)
    _gravar_atomico(arq, json.dumps(cfg, ensure_ascii=False, indent=2) + "\n")
    _p(tr(f"Medidor de cota do Claude ligado: {arq}" + (f" (cópia do anterior: {arq.name}.antes-do-bspa)" if copia else "") + f". A cada resposta do "
             f"Claude Code a cota da conta em uso vai para {_arquivo_uso_claude()} (só contas Pro/Max; não gasta cota). "
             f"Esta é a conta {_conta_claude()}; com outra instância do Claude Code (outra conta), rode o mesmo comando nela. "
             "Na extensão do VS Code a statusline pode não rodar: aí o Claude fica 'sem leitura, considerado disponível'.",
             f"Claude quota meter on: {arq}" + (f" (previous copy: {arq.name}.antes-do-bspa)" if copia else "") + f". On every Claude Code answer the quota "
             f"of the account in use goes to {_arquivo_uso_claude()} (Pro/Max accounts only; no quota spent). In the VS Code "
             f"extension the statusline may not run: then Claude stays 'no reading, considered available'. This is account "
             f"{_conta_claude()}; with another Claude Code instance (another account), run the same command there."))
    return 0


def meter_run(args):
    """bspa.py medidor: o mesmo medidor, chamado pelo kit (statusline: JSON na entrada)."""
    ns = {"__name__": "__medidor__"}
    exec(compile(MEDIDOR_PY, "medidor", "exec"), ns)
    return 0


def _cota_claude(real=True, porta=None):
    """5.7.1: a cota da conta EM USO, com a hora de renovar e a hora da leitura. Ordem: o medidor do BSPA (a statusline
    do Claude Code grava ~/.bspa/claude-uso.json a cada resposta), o escritório (só janela com data de renovar) e a
    statusline antiga. Sem nada confiável: 'desconhecida' (nunca 0%)."""
    import json
    arq = os.environ.get("BSPA_STATUSLINE")
    if real and not arq:
        _garantir_medidor()        # 5.7.6: medidor sempre ligado (religa em silêncio se caiu)
    dados, arq_lido, fonte = None, None, "-"
    candidatos = []
    if arq:
        candidatos = [(Path(arq), "statusline (arquivo)")]
    else:
        candidatos.append((_arquivo_uso_claude(), tr(f"medidor do BSPA (conta {_conta_claude()})",
                                                     f"BSPA meter (account {_conta_claude()})")))
    melhor = None
    for c, nome in candidatos:
        try:
            d = json.loads(c.read_text(encoding="utf-8")) if c.is_file() else None
        except (OSError, ValueError):
            d = None
        if isinstance(d, dict) and _janelas_claude(d):
            melhor = (d, str(c), nome)
            break
    if melhor is None and real and not arq:
        leitura = _cota_do_escritorio(porta)
        if leitura:
            pct, volta, janela, conta, hora, janelas = leitura
            return _medida("claude", janelas, tr(f"escritório (conta {conta})", f"office (account {conta})"), hora)
        # 5.7.2 (N3): ~/.habblaud/usage não diz de qual conta é: não é usado.
    if melhor is None and not arq:
        lim = _limite_claude_registrado()          # 5.7.7: sem statusline, o limite que o próprio Claude Code registrou
        if lim:
            return _medida("claude", [lim], tr(f"limite registrado pelo Claude Code (conta {_conta_claude()})",
                                               f"limit logged by Claude Code (account {_conta_claude()})"), _hora())
    if melhor is None:
        return _medida("claude", [], tr(f"sem leitura da conta {_conta_claude()}: considerado disponível",
                                        f"no reading for account {_conta_claude()}: considered available"))
    dados, arq_lido, fonte = melhor
    return _medida("claude", _janelas_claude(dados), fonte, _hora_dos_dados(dados, arq_lido))


def _achar_rate_limits(obj, fundo=0):
    if fundo > 6:
        return None
    if isinstance(obj, dict):
        rl = obj.get("rate_limits")
        if isinstance(rl, dict) and (rl.get("primary") or rl.get("secondary")):
            return rl
        for v in obj.values():
            r = _achar_rate_limits(v, fundo + 1)
            if r:
                return r
    elif isinstance(obj, list):
        for v in obj[:50]:
            r = _achar_rate_limits(v, fundo + 1)
            if r:
                return r
    return None


def _janelas_codex(rl):
    import time
    janelas = []
    for chave, padrao in (("primary", "5h"), ("secondary", "semana")):
        w = rl.get(chave) or {}
        if not isinstance(w.get("used_percent"), (int, float)):
            continue
        volta = _iso_de_segundos(w.get("resets_at")) if w.get("resets_at") else (
            _iso_de_segundos(time.time() + float(w["resets_in_seconds"])) if w.get("resets_in_seconds") is not None else None)
        janelas.append({"pct": float(w["used_percent"]), "janela": _janela_nome(w.get("window_minutes"), padrao), "volta": volta})
    return janelas


def _exe_codex():
    """O mesmo lugar do Codex para a equipe e para a leitura de cota (a lista do conectar)."""
    return achar("codex", CODEX_LUGARES)


def _codex_ao_vivo(timeout=15):
    """5.7.1: pergunta a cota ao próprio Codex (codex app-server, método account/rateLimits/read): lê a conta em uso
    na hora, sem mandar mensagem a nenhum modelo (não gasta cota). Devolve rate_limits no formato do rollout ou None."""
    import json
    import queue
    import threading
    if os.environ.get("BSPA_SEM_CODEX_VIVO"):
        return None
    exe = _exe_codex()
    if not exe:
        return None
    try:
        proc = subprocess.Popen([exe, "app-server"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                stderr=subprocess.DEVNULL, text=True, encoding="utf-8", errors="replace",
                                creationflags=SEM_JANELA)
    except OSError:
        return None
    fila = queue.Queue()
    threading.Thread(target=lambda: [fila.put(l) for l in proc.stdout], daemon=True).start()
    resposta = None
    try:
        for msg in ({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"clientInfo": {"name": "bspa", "version": "5"}}},
                    {"jsonrpc": "2.0", "method": "initialized"},
                    {"jsonrpc": "2.0", "id": 2, "method": "account/rateLimits/read"}):
            proc.stdin.write(json.dumps(msg) + "\n")
        proc.stdin.flush()
        fim = time.time() + timeout
        while time.time() < fim:
            try:
                linha = fila.get(timeout=0.5)
            except queue.Empty:
                continue
            try:
                obj = json.loads(linha)
            except ValueError:
                continue
            if obj.get("id") == 2:
                resposta = (obj.get("result") or {}).get("rateLimits")
                break
    except OSError:
        resposta = None
    finally:
        try:
            proc.kill()
        except OSError:
            pass
    if not isinstance(resposta, dict):
        return None
    rl = {}
    for chave in ("primary", "secondary"):
        w = resposta.get(chave) or {}
        if isinstance(w.get("usedPercent"), (int, float)):
            rl[chave] = {"used_percent": float(w["usedPercent"]), "window_minutes": w.get("windowDurationMins"),
                         "resets_at": w.get("resetsAt")}
    return rl or None


def _cota_codex(pasta=None, real=True):
    """5.7.1: primeiro a leitura AO VIVO (codex app-server, sem gastar cota); senão o rate_limits mais recente do stream
    (.bspa/cotas.json, gravado pelo 'equipe') ou do rollout do Codex, com a hora de quando foi lido (pode ser velho)."""
    import json
    if real and not os.environ.get("BSPA_CODEX_HOME"):
        vivo = _codex_ao_vivo()
        if vivo:
            if pasta and (Path(pasta) / PASTA_BSPA).is_dir():
                _gravar_cache_cotas(pasta, "codex", rate_limits=vivo)
            return _medida("codex", _janelas_codex(vivo), tr("Codex ao vivo (app-server)", "Codex live (app-server)"), _hora())
    melhor = None
    if pasta:
        cache = _ler_cache_cotas(pasta).get("codex")
        if cache and cache.get("rate_limits"):
            melhor = (cache.get("hora") or "", cache["rate_limits"], "stream do equipe")
    # BSPA_CODEX_HOME = pasta de exemplo no teste; sem leitura real, só ela vale.
    base = os.environ.get("BSPA_CODEX_HOME") or ((os.environ.get("CODEX_HOME") or str(Path.home() / ".codex")) if real else "")
    casa = Path(base) / "sessions" if base else None
    if casa and casa.is_dir():
        rollouts = []
        for p in casa.glob("*/*/*/rollout-*.jsonl"):
            try:
                rollouts.append((p.stat().st_mtime, p))
            except OSError:
                continue
        for _, p in sorted(rollouts, reverse=True)[:3]:
            try:
                with open(p, "rb") as f:
                    f.seek(0, 2)
                    tam = f.tell()
                    f.seek(max(0, tam - 400_000))
                    bruto = f.read().decode("utf-8", errors="replace")
            except OSError:
                continue
            achado = None
            for linha in reversed(bruto.splitlines()):
                if "rate_limits" not in linha:
                    continue
                try:
                    obj = json.loads(linha)
                except ValueError:
                    continue
                rl = _achar_rate_limits(obj)
                if rl:
                    achado = (str(obj.get("timestamp") or _hora_arquivo(p) or ""), rl, "rollout " + p.name)
                    break
            if achado:
                if not melhor or _data(achado[0]) and _data(melhor[0]) and _data(achado[0]) > _data(melhor[0]):
                    melhor = achado
                elif melhor and not _data(melhor[0]):
                    melhor = achado
                break
    if not melhor:
        return _medida("codex", [], "-")
    return _medida("codex", _janelas_codex(melhor[1]), melhor[2], melhor[0])


def _cota_agy(real=True, grupo="Gemini"):
    import json
    arq = os.environ.get("BSPA_AGY_USAGE")
    if arq:
        try:
            dados = json.loads(Path(arq).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return _medida("antigravity", [], "-")
        fonte = "agy usage (arquivo)"
    elif real:
        exe = achar("agy", AGY_LUGARES)     # 23/12 (A6): a mesma lista do conectar e da equipe
        if not exe:
            return _medida("antigravity", [], "-")
        rc, saida = _rodar([exe, "usage", "--json"], 20)   # não gasta tokens
        try:
            dados = json.loads(saida[saida.index("{"):]) if rc == 0 and "{" in (saida or "") else None
        except ValueError:
            dados = None
        if not dados:
            return _medida("antigravity", [], "-")
        fonte = "agy usage --json"
    else:
        return _medida("antigravity", [], "-")
    grupos = ((dados.get("command") or {}).get("data") or {}).get("groups") or (dados.get("data") or {}).get("groups") or []
    escolhido = next((g for g in grupos if grupo.lower() in str(g.get("name", "")).lower()), grupos[0] if grupos else None)
    janelas = []
    for b in (escolhido or {}).get("buckets") or []:
        rf = b.get("remaining_fraction")
        if not isinstance(rf, (int, float)):
            continue
        janela = "semana" if "week" in str(b.get("window") or b.get("id") or "") else str(b.get("window") or "5h")
        volta = None
        if b.get("reset_time"):
            d = _data(str(b["reset_time"]).replace("Z", "+00:00"))
            volta = d.astimezone().isoformat(timespec="seconds") if d else None
        janelas.append({"pct": (1.0 - float(rf)) * 100.0, "janela": janela, "volta": volta})
    m = _medida("antigravity", janelas, fonte + (f" · {escolhido.get('name')}" if escolhido else ""), _hora())
    return m


def _cota_opencode(pasta=None):
    """OpenCode grátis não tem porcentagem: só o último aviso de limite que o kit viu."""
    m = _medida("opencode", [], tr("sem porcentagem (modelo grátis): vigio o aviso de limite",
                                   "no percentage (free model): I watch the limit warning"))
    # 5.4.0: o banco local do OpenCode diz quantos pedidos o modelo grátis já fez hoje e quando o limite volta
    # (retryAfterMs do último erro). O limite em si não é publicado: o número é estimado.
    uso = _uso_opencode(modelo_opencode())
    m["uso"] = uso
    if uso is not None:
        m["fonte"] = tr(f"opencode.db: hoje {uso['pedidos']} pedidos, {uso['tokens']} tokens (estimado; limite grátis não publicado)",
                        f"opencode.db: {uso['pedidos']} requests, {uso['tokens']} tokens today (estimated; free limit not published)")
        if uso["limitado"]:
            m["volta"] = uso["volta"]
            m["fonte"] += tr(f"; NO LIMITE, volta {_quando(uso['volta'])}", f"; AT THE LIMIT, back {_quando(uso['volta'])}")
        # 5.7.1: porcentagem ESTIMADA (pedidos de hoje / limite grátis visto) para o alerta de 80/90%, como as outras IAs.
        m["pct_estimado"] = 100.0 if uso["limitado"] else round(min(100.0, 100.0 * uso["pedidos"] / _limite_opencode()), 1)
        m["janela_estimada"] = "dia"
    if pasta:
        for l in reversed(_ler_registro(pasta)):
            if l.get("equipe") == "opencode" and l.get("evento") == "aviso" and l.get("motivo") == "cota":
                m["ultimo_aviso"] = l.get("hora")
                m["volta"] = l.get("volta")
                break
    return m


def _cota_de(ia, pasta=None, real=True, porta=None, contrato=None):
    if ia == "claude":
        return _cota_claude(real, porta)
    if ia == "codex":
        return _cota_codex(pasta, real)
    if ia == "antigravity":
        return _cota_agy(real, _grupo_do_modelo(contrato, _modelo_ativo(contrato, "antigravity")))
    return _cota_opencode(pasta)


def _ler_cache_cotas(pasta):
    import json
    arq = Path(pasta) / PASTA_BSPA / "cotas.json"
    try:
        return json.loads(arq.read_text(encoding="utf-8")) if arq.exists() else {}
    except (OSError, ValueError):
        return {}


def _gravar_cache_cotas(pasta, ia, **dados):
    import json
    arq = Path(pasta) / PASTA_BSPA / "cotas.json"
    arq.parent.mkdir(parents=True, exist_ok=True)
    # 23/12 (A3): ler-mudar-gravar dentro da trava (duas equipes não apagam a parte uma da outra) e troca atômica.
    with _TravaArquivo(arq.with_name("cotas.lock")):
        cache = _ler_cache_cotas(pasta)
        cache[ia] = dict(dados, hora=_hora())
        _gravar_atomico(arq, json.dumps(cache, ensure_ascii=False, indent=1) + "\n")


def _limites_alerta(contrato):
    lc = dict(ALERTA_COTA)
    lc.update(((contrato or {}).get("alerta_cota") or {}))
    return float(lc["atencao"]), float(lc["maximo"])


def _pct_alerta(m):
    """Porcentagem para alerta/bloqueio: a lida ou, no OpenCode, a estimada pelo limite grátis (5.7.1)."""
    return m.get("pct") if m.get("pct") is not None else m.get("pct_estimado")


def _nivel_alerta(pct, contrato):
    if pct is None:
        return None
    atencao, maximo = _limites_alerta(contrato)
    return "maximo" if pct >= maximo else "atencao" if pct >= atencao else None


def _ler_alertas(pasta, n=20):
    import json
    arq = Path(pasta) / PASTA_BSPA / "alertas.jsonl"
    if not arq.exists():
        return []
    saida = []
    for linha in arq.read_text(encoding="utf-8", errors="replace").splitlines()[-500:]:
        try:
            saida.append(json.loads(linha))
        except ValueError:
            continue
    return saida[-n:]


def _alertar(pasta, medida, contrato, porta=None, escritorio=True):
    """Alerta de cota (80% atenção, 90% quase no máximo): registro e .bspa/alertas.jsonl (5.7.6: silencioso).
    Não repete o mesmo nível da mesma IA na mesma janela."""
    import json
    pct = _pct_alerta(medida)
    nivel = _nivel_alerta(pct, contrato)
    if not nivel:
        return None
    ia = medida["ia"]
    if medida.get("velha"):
        return None                      # 5.7.3: leitura velha não gera alerta (o Claude é considerado disponível)
    est = medida.get("pct") is None
    if est:
        medida = dict(medida, janela=medida.get("janela_estimada") or "dia")
    for a in reversed(_ler_alertas(pasta, 200)):
        if a.get("ia") == ia:
            if a.get("nivel") == nivel and a.get("volta") == medida.get("volta"):
                return None
            break
    atencao, maximo = _limites_alerta(contrato)
    volta = _texto_volta(medida.get("volta"), medida.get("janela"))
    marca_est = tr(" estimado", " estimated") if est else ""
    fora = _motivo_fora(ia, medida)
    if fora:
        # 5.7.3 (M4): IA zerada fica FORA da divisão (0% do trabalho); o projeto segue com as outras.
        msg = tr(f"{ia}: fica FORA da divisão (0% do trabalho): {fora}. O projeto segue com as outras; ela volta quando a cota renovar.",
                 f"{ia}: stays OUT of the split (0% of the work): {fora}. The project goes on with the others; it comes back when the quota renews.")
    elif nivel == "maximo" and ia == "claude":
        # 5.7.3 (M2): o Claude é o líder: nunca 'substituir'; com leitura real vale a pausa do líder.
        msg = tr(f"claude (líder): cota em {pct:g}% (janela {medida.get('janela')}, {volta}). A pausa do líder age com leitura real: "
                 f"python bspa.py lider cota --pasta .",
                 f"claude (leader): quota at {pct:g}% (window {medida.get('janela')}, {volta}). The leader's pause acts on a real reading: "
                 f"python bspa.py lider cota --pasta .")
    elif nivel == "maximo":
        msg = tr(f"{ia}: cota QUASE NO MÁXIMO ({pct:g}%{marca_est}, janela {medida.get('janela')}, {volta}). Em {PAUSA_PCT:g}% ela "
                 f"sai da divisão (0% do trabalho) e o projeto segue com as outras.",
                 f"{ia}: quota ALMOST AT THE MAX ({pct:g}%{marca_est}, window {medida.get('janela')}, {volta}). At {PAUSA_PCT:g}% it "
                 f"leaves the split (0% of the work) and the project goes on with the others.")
    else:
        msg = tr(f"{ia}: atenção, cota em {pct:g}%{marca_est} (janela {medida.get('janela')}, {volta}).",
                 f"{ia}: heads-up, quota at {pct:g}%{marca_est} (window {medida.get('janela')}, {volta}).")
    linha = {"hora": _hora(), "ia": ia, "nivel": nivel, "pct": pct, "janela": medida.get("janela"),
             "volta": medida.get("volta"), "fonte": medida.get("fonte"), "mensagem": msg}
    arq = Path(pasta) / PASTA_BSPA / "alertas.jsonl"
    arq.parent.mkdir(parents=True, exist_ok=True)
    with open(arq, "a", encoding="utf-8") as f:
        f.write(json.dumps(linha, ensure_ascii=False) + "\n")
    _registrar(pasta, equipe=ia, ia=ia, evento="alerta_cota", nivel=nivel, cota=pct, volta=medida.get("volta"),
               janela=medida.get("janela"), detalhe=msg)
    return linha                      # 5.7.6: silencioso (sem escritório nem notificação): só alertas.jsonl e registro


def quotas_run(args):
    import json
    pasta = Path(args.pasta).resolve()
    contrato = _ler_contrato(pasta) if pasta.is_dir() else None
    # 5.7.1: num projeto com metodologia, só as IAs dela (na 12, o Codex sem cota não gera alerta à toa).
    padrao = ",".join(_ias_do_metodo((contrato or {}).get("metodo")) or ["claude", "codex", "antigravity", "opencode"])
    ias = [x.strip().lower() for x in (args.ias or padrao).split(",") if x.strip()]
    medidas = [_cota_de(ia, pasta, real=not args.sem_real, porta=args.porta, contrato=contrato) for ia in ias]
    novos = []
    if (pasta / PASTA_BSPA).is_dir():
        for m in medidas:
            a = _alertar(pasta, m, contrato, args.porta, escritorio=not args.sem_real)
            if a:
                novos.append(a)
    alertas = _ler_alertas(pasta, 10) if (pasta / PASTA_BSPA).is_dir() else []
    # 5.7.0: na mesma checagem, confere se alguma IA gasta mais rápido que o previsto e rebalanceia (A/AE) ou propõe (G/GE).
    _anotar_medidor_extensao(pasta if (pasta / PASTA_BSPA).is_dir() else None)   # 5.7.7: só registro, sem aviso
    rebal = []
    if contrato is not None and _ler_fatias(pasta) and not args.sem_rebalancear:
        todas = {m["ia"]: m for m in medidas}
        for ia in ("claude", "codex", "antigravity", "opencode"):
            if ia not in todas:
                todas[ia] = _cota_de(ia, pasta, real=not args.sem_real, porta=args.porta, contrato=contrato)
        todas["opencode"] = dict(todas["opencode"], uso=_uso_opencode(modelo_opencode()))
        rebal = _rebalancear(pasta, contrato, todas)
    if args.json:
        print(json.dumps({"cotas": medidas, "alertas": alertas, "rebalanceamento": rebal}, ensure_ascii=False, indent=1))
        return 0
    atencao, maximo = _limites_alerta(contrato)
    print(tr(f"BSPA · cotas (atenção {atencao:g}%, quase no máximo {maximo:g}%; nada aqui gasta cota)",
             f"BSPA · quotas (heads-up {atencao:g}%, almost max {maximo:g}%; nothing here spends quota)"))
    for m in medidas:
        if m["pct"] is None:
            extra = tr(f" (último aviso de limite: {_quando(m['ultimo_aviso'])})", f" (last limit warning: {_quando(m['ultimo_aviso'])})") \
                if m.get("ultimo_aviso") else ""
            if m.get("pct_estimado") is not None:
                nivel = _nivel_alerta(m["pct_estimado"], contrato)
                marca = {"maximo": tr("  << QUASE NO MÁXIMO", "  << ALMOST MAX"), "atencao": tr("  < atenção", "  < heads-up")}.get(nivel, "")
                if _motivo_fora(m["ia"], m):
                    marca = tr("  << FORA DA DIVISÃO (0% do trabalho)", "  << OUT OF THE SPLIT (0% of the work)")
                print(f"  {m['ia']:<12} ~{m['pct_estimado']:4.0f}% " + tr("(estimado, limite grátis ~", "(estimated, free limit ~")
                      + f"{_limite_opencode()}" + tr(" pedidos/dia)", " requests/day)") + f" · {m['fonte']}{extra}{marca}")
                continue
            print(f"  {m['ia']:<12} " + (tr("sem leitura (considerado disponível)", "no reading (considered available)")
                                         if m["ia"] == "claude" else tr("sem número", "no number")) + f" · {m['fonte']}{extra}")
            continue
        outras_txt = ", ".join(f"{j['janela']} {j['pct']:.0f}%" for j in m["janelas"])
        if m["ia"] == "claude" and m.get("velha"):
            # 5.7.3 (M3): o Claude é o pilar: leitura velha é ignorada e ele é considerado disponível (como no risco).
            print(f"  {m['ia']:<12} " + tr(f"sem leitura atual (considerado disponível) · leitura de {_idade_txt(m.get('idade_min'))} "
                                           f"ignorada ({outras_txt}) · {m['fonte']}",
                                           f"no current reading (considered available) · reading {_idade_txt(m.get('idade_min'))} "
                                           f"ignored ({outras_txt}) · {m['fonte']}"))
            continue
        nivel = _nivel_alerta(m["pct"], contrato)
        marca = {"maximo": tr("  << QUASE NO MÁXIMO", "  << ALMOST MAX"), "atencao": tr("  < atenção", "  < heads-up")}.get(nivel, "")
        if _motivo_fora(m["ia"], m):
            marca = tr("  << FORA DA DIVISÃO (0% do trabalho)", "  << OUT OF THE SPLIT (0% of the work)")
        outras = ", ".join(f"{j['janela']} {j['pct']:.0f}%" + (tr(" volta ", " back ") + _quando(j["volta"]) if j.get("volta") else "")
                           for j in m["janelas"])
        lida = tr(" · lida ", " · read ") + _idade_txt(m.get("idade_min")) + (tr(" (VELHA: trate com cautela)", " (OLD: be careful)") if m.get("velha") else "")
        print(f"  {m['ia']:<12} {m['pct']:5.1f}% · " + tr("janela ", "window ") + f"{m['janela']} · {_texto_volta(m['volta'], m['janela'])}"
              f" · {m['fonte']} ({outras}){lida}{marca}")
    if alertas:
        print(tr("Alertas recentes (.bspa/alertas.jsonl):", "Recent alerts (.bspa/alertas.jsonl):"))
        for a in alertas[-6:]:
            print(f"  [{_quando(a.get('hora'))}] {a.get('mensagem')}")
    for r in rebal:
        print(r)
    return 0


# ---- passo 1 da substituição: trocar de modelo onde o modelo tem cota separada -----------------------------------
# OpenCode: cada modelo/provedor tem a própria cota. Antigravity: a cota é por GRUPO ("Gemini Models" e
# "Claude and GPT models"), cada um com 5 h e semana. Claude e Codex: a janela de 5 h é única, trocar de modelo não ajuda.
# Chave de API paga NÃO entra no fluxo normal (orcamento_api fica 0, desligado).
MODELO_SEPARADO = ("opencode", "antigravity")


def _grupo_do_modelo(contrato, modelo):
    mapa = (contrato or {}).get("grupo_modelo") or {}
    if modelo in mapa:
        return mapa[modelo]
    m = str(modelo or "").lower()
    return "Claude and GPT" if ("claude" in m or "gpt" in m) else "Gemini"


def _modelo_ativo(contrato, ia):
    ativo = ((contrato or {}).get("modelo_ativo") or {}).get(ia)
    if ativo:
        return ativo
    return OPENCODE_MODELO if ia == "opencode" else None


def _opcao_modelo(pasta, contrato, ia, real=True):
    """(ok, texto, novo modelo)."""
    if ia not in MODELO_SEPARADO:
        return False, tr("a janela de 5 h é única nesta IA: trocar de modelo não ajuda (vou direto para o passo 2)",
                         "this AI has a single 5-hour window: switching model does not help (going straight to step 2)"), None
    permitidos = list(((contrato or {}).get("modelos_permitidos") or {}).get(ia) or [])
    atual = _modelo_ativo(contrato, ia)
    if not [m for m in permitidos if m != atual]:
        return False, tr(f"modelos_permitidos.{ia} no contrato não tem outro modelo do nível do projeto",
                         f"modelos_permitidos.{ia} in the contract has no other model at the project's level"), None
    if ia == "opencode":
        esgotados = {l.get("modelo") for l in _ler_registro(pasta)
                     if l.get("equipe") == "opencode" and l.get("evento") == "aviso" and l.get("motivo") == "cota"
                     and (_segundos_desde(l.get("hora")) or 0) < 6 * 3600}
        esgotados.add(atual)
        livres = [m for m in permitidos if m not in esgotados]
        if not livres:
            return False, tr("todos os modelos permitidos do OpenCode deram aviso de limite nas últimas 6 h",
                             "every allowed OpenCode model warned about its limit in the last 6 h"), None
        return True, tr(f"cada modelo do OpenCode tem cota própria: {atual} -> {livres[0]}",
                        f"each OpenCode model has its own quota: {atual} -> {livres[0]}"), livres[0]
    atencao, _ = _limites_alerta(contrato)
    grupo_atual = _grupo_do_modelo(contrato, atual)
    for modelo in permitidos:
        grupo = _grupo_do_modelo(contrato, modelo)
        if modelo == atual or grupo == grupo_atual:
            continue
        md = _cota_agy(real, grupo)
        if md["pct"] is not None and md["pct"] < atencao:
            return True, tr(f"a cota do Antigravity é por grupo: grupo {grupo} em {md['pct']:g}% -> modelo {modelo}",
                            f"Antigravity quota is per group: group {grupo} at {md['pct']:g}% -> model {modelo}"), modelo
    return False, tr(f"nenhum modelo permitido de outro grupo (fora de {grupo_atual}) com cota abaixo de {atencao:g}%",
                     f"no allowed model of another group (outside {grupo_atual}) with quota under {atencao:g}%"), None


LIVRE_MIN_RECEBER = 10.0          # 5.7.4 (P2): pontos de cota livre efetiva para receber a parte de quem saiu


def _livre_efetivo(ia, m):
    """5.7.4 (P1/P2): % livre que vale = a MENOR entre a janela de 5 h e a semana, até 90% (a semana sem o fator medido
    conta só MARGEM_SEMANA). OpenCode: % do limite grátis estimado. None = sem leitura atual."""
    if not m:
        return None
    if ia == "opencode":
        u = m.get("uso") or _uso_opencode(modelo_opencode())
        if u is None or u.get("limitado"):
            return None if u is None else 0.0
        lim = _limite_opencode()
        return max(0.0, (lim * PAUSA_PCT / 100 - u["pedidos"]) / lim * 100)
    if m.get("pct") is None or m.get("velha"):
        return None
    livres = []
    for j in m.get("janelas") or [{"pct": m["pct"], "janela": m.get("janela")}]:
        v = max(0.0, PAUSA_PCT - float(j["pct"]))
        if j.get("janela") == "semana" and SEMANA_FATOR is None:
            v *= MARGEM_SEMANA
        livres.append(v)
    return min(livres) if livres else None


def substitute_run(args):
    pasta = Path(args.pasta).resolve()
    c = _ler_contrato(pasta)
    if c is None:
        print(tr("Sem contrato nesta pasta.", "No contract in this folder."))
        return 1
    eq = args.equipe.lower()
    if eq not in c["areas"] or eq == "claude":
        raise ValueError(tr("--equipe: uma equipe executora do contrato (codex, antigravity, opencode).",
                            "--equipe: an executing team of the contract (codex, antigravity, opencode)."))
    modo = (args.modo or c.get("categoria") or "G").upper()
    autonomo = modo in ("A", "AE")
    aplicar = args.aplicar or autonomo
    niveis = dict(NIVEL_PADRAO)
    niveis.update(c.get("nivel") or {})
    atencao, maximo = _limites_alerta(c)
    real = not args.sem_real
    # 5.7.1: só as IAs da metodologia do contrato entram (na 12: nunca o Codex).
    ias_metodo = _ias_do_metodo(c.get("metodo"))
    medidas = {ia: _cota_de(ia, pasta, real=real, porta=args.porta, contrato=c) for ia in c["areas"]
               if ias_metodo is None or ia in ias_metodo or ia == eq}
    m = medidas[eq]
    print(tr(f"BSPA · substituir {eq} (cota {m['pct'] if m['pct'] is not None else '?'}%; modo {modo}: "
             f"{'autônomo, o Opus decide e aplica em silêncio' if autonomo else 'guiado, só proponho'})",
             f"BSPA · replace {eq} (quota {m['pct'] if m['pct'] is not None else '?'}%; mode {modo}: "
             f"{'autonomous, Opus decides and applies silently' if autonomo else 'guided, I only propose'})"))
    tarefas, _, _ = _analisar(pasta)
    trabalhando = any(t["equipe"] == eq and t["estado"] == "andamento" for t in tarefas)
    # 5.7.1: confere a cota ANTES de agir e nunca passa trabalho sem motivo.
    ultima = next((t for t in reversed(tarefas) if t["equipe"] == eq), None)
    dados_eq = _ler_itens(pasta, eq)
    pendentes = [it for it in ((dados_eq or {}).get("itens") or []) if it["estado"] != "feito"] + \
        _herdados_pendentes(pasta, eq, dados_eq, tarefas)          # 5.7.5: o herdado também conta
    if ultima and ultima["estado"] == "feita" and not pendentes and not args.forcar:
        print(tr(f"A última tarefa de {eq} está FEITA e não há item pendente: nada a substituir. Nada mudou.",
                 f"{eq}'s last task is DONE and nothing is pending: nothing to replace. Nothing changed."))
        return 0
    pct_eq = _pct_alerta(m)
    parou_por_cota = bool(ultima and ultima["estado"] == "parada" and ultima.get("motivo") == "cota")
    if not args.forcar and not parou_por_cota and (pct_eq is None or m.get("velha") or pct_eq < maximo):
        if pct_eq is None or m.get("velha"):
            motivo = tr("a cota não tem leitura atual (desconhecida ou velha)", "the quota has no current reading (unknown or old)")
        else:
            motivo = tr(f"a cota ainda dá ({pct_eq:g}% usada, o limite é {maximo:g}%)", f"the quota still holds ({pct_eq:g}% used, the limit is {maximo:g}%)")
        print(tr(f"Sem motivo para substituir {eq}: {motivo} e a tarefa não parou por cota. Nada mudou. "
                 f"(Se tiver certeza: --forcar.)",
                 f"No reason to replace {eq}: {motivo} and the task did not stop on quota. Nothing changed. (If you are sure: --forcar.)"))
        return 0
    # 1) Trocar de modelo, só onde o modelo tem cota separada (OpenCode por modelo, Antigravity por grupo).
    ok, texto, novo = _opcao_modelo(pasta, c, eq, real)
    print(tr("1) Trocar de modelo (cota separada, nível do projeto): ", "1) Switch model (separate quota, project level): ") +
          (tr("POSSÍVEL", "POSSIBLE") if ok else tr("não", "no")) + f" ({texto})")
    if ok:
        if not aplicar:
            print(tr(f"Proposta: {eq} continua com o modelo {novo}. Com o ok do programador: --aplicar",
                     f"Proposal: {eq} goes on with model {novo}. With the programmer's ok: --aplicar"))
            return 0
        c.setdefault("modelo_ativo", {})[eq] = novo
        v = _mudar_contrato(pasta, c, tr(f"{eq} troca de modelo por cota: {novo}", f"{eq} switches model for quota: {novo}"),
                            [eq], evento="substituiu", modelo_novo=novo)
        print(tr(f"Aplicado (contrato v{v}): relance a mesma tarefa de {eq}; o 'equipe' já usa o modelo {novo}.",
                 f"Applied (contract v{v}): relaunch {eq}'s task; 'equipe' already uses model {novo}."))
        return 0
    # 2) 5.7.5 (cascata, regra do dono): a trava de nível vale no dia a dia, mas se abre SOZINHA quando a cota acaba
    #    de verdade (leitura real no máximo ou a tarefa parou por cota). Quem recebe é UMA IA: a com MAIS cota livre
    #    efetiva (regra do mínimo) entre as outras da metodologia, inclusive a básica. O Claude só por último.
    liberada = parou_por_cota or (pct_eq is not None and not m.get("velha") and pct_eq >= maximo)
    nivel_eq = _ORDEM_NIVEL.get(niveis.get(eq, "alto"), 2)
    candidatas, travadas = {}, []
    for ia, md in medidas.items():
        if ia in (eq, "claude") or _motivo_fora(ia, md):
            continue
        livre = _livre_efetivo(ia, md)
        if livre is None or livre < LIVRE_MIN_RECEBER:
            continue                     # sem leitura atual ou sem folga: não recebe (cautela)
        if not liberada and _ORDEM_NIVEL.get(niveis.get(ia, "alto"), 2) < nivel_eq:
            travadas.append(ia)          # trava de nível: IA básica não pega trabalho de outra à toa
            continue
        candidatas[ia] = livre
    if travadas:
        print(tr(f"Trava de nível: {', '.join(travadas)} não pega o trabalho de {eq} (a cota de {eq} não acabou de verdade).",
                 f"Level lock: {', '.join(travadas)} does not take {eq}'s work ({eq}'s quota has not really run out)."))
    if candidatas:
        lista = ", ".join(tr(f"{ia} {v:.0f}% livre", f"{ia} {v:.0f}% free") for ia, v in sorted(candidatas.items(), key=lambda kv: -kv[1]))
        escolhida = max(candidatas, key=lambda k: candidatas[k])
        abaixo = _ORDEM_NIVEL.get(niveis.get(escolhida, "alto"), 2) < nivel_eq
        print(tr(f"2) O Opus indica: a parte de {eq} vai para {escolhida}, a IA com mais cota livre efetiva entre as outras "
                 f"(o limite que acaba primeiro: {lista}). {escolhida} recebe um pacote de passagem e só começa depois dele.",
                 f"2) Opus picks: {eq}'s part goes to {escolhida}, the AI with the most effective free quota among the others "
                 f"(the limit that runs out first: {lista}). {escolhida} gets a handoff package and only starts after it."))
        if abaixo and aplicar:
            pass                         # 5.7.6: a trava se abre em silêncio (só o registro, no dividir)
        elif abaixo:
            print(tr(f"A trava de nível se abre quando aplicar: a cota de {eq} acabou de verdade, então {escolhida} "
                     f"({niveis.get(escolhida)}) pode receber.",
                     f"The level lock opens when applied: {eq}'s quota really ran out, so {escolhida} "
                     f"({niveis.get(escolhida)}) may receive."))
        rc = _aplicar_divisao(pasta, eq, [escolhida], aplicar, trabalhando, args, liberar_nivel=abaixo)
        _aviso_passagem(pasta, eq, escolhida)
        return rc
    print(tr("2) Outras IAs da metodologia com cota: nenhuma.", "2) The methodology's other AIs with quota: none."))
    # 3) Por último, o Claude (o pilar: sem leitura, considerado disponível; com leitura real, só abaixo do máximo).
    mc = medidas.get("claude") or _cota_de("claude", pasta, real=real, porta=args.porta, contrato=c)
    pct_c = _pct_alerta(mc)
    if pct_c is None or mc.get("velha") or pct_c < maximo:
        print(tr("3) O Claude faz com a própria equipe (nenhuma outra tem cota agora).",
                 "3) Claude does it with its own team (no other AI has quota now)."))
        rc = _aplicar_divisao(pasta, eq, ["claude"], aplicar, trabalhando, args)
        _aviso_passagem(pasta, eq, "claude")
        return rc
    # 4) Pausa até a cota voltar.
    volta = m.get("volta")
    print(tr(f"4) Pausar {eq} até a cota voltar ({_texto_volta(volta, m.get('janela'))}). Vigia: python bspa.py aguardar-cota --pasta . --equipe {eq}",
             f"4) Pause {eq} until the quota is back ({_texto_volta(volta, m.get('janela'))}). Watcher: python bspa.py aguardar-cota --pasta . --equipe {eq}"))
    if m.get("janela") == "semana":
        print(_aviso_semana(volta))
    if aplicar:
        _registrar(pasta, equipe=eq, ia=eq, evento="equipe_pausada", volta=volta, janela=m.get("janela"),
                   detalhe=tr(f"pausada até a cota voltar ({m['pct']}%)", f"paused until the quota is back ({m['pct']}%)"))
        print(tr("Aplicado: equipe pausada no registro.", "Applied: team paused in the log."))
        pid = _lancar_vigia_volta(pasta, eq)
        if pid:
            print(tr(f"Vigia de volta de {eq} ligado (PID {pid}): relança sozinho quando a cota renovar (autônomo) ou avisa (guiado).",
                     f"{eq}'s return watcher on (PID {pid}): relaunches by itself when the quota renews (autonomous) or notifies (guided)."))
    return 0


def _aviso_passagem(pasta, de, para):
    """5.7.5/5.7.6: a passagem em cascata é SILENCIOSA: nada aparece para a pessoa; fica só em .bspa/avisos.jsonl
    (e em passagens.json e no registro). O retomar e o relatório mostram o histórico."""
    nome = {"claude": "Claude", "codex": "Codex", "antigravity": "Antigravity", "opencode": "OpenCode"}
    if not any(p.get("de") == de and p.get("para") == para for p in _ler_passagens(pasta)[-3:]):
        return
    texto = tr(f"{nome.get(de, de)} sem cota: o Opus passou a parte dele para o {nome.get(para, para)}, com pacote de passagem.",
               f"{nome.get(de, de)} out of quota: Opus handed its part to {nome.get(para, para)}, with a handoff package.")
    _registro_interno(pasta, texto, "passagem", de=de, para=para)


def _aplicar_divisao(pasta, de, para, aplicar, trabalhando, args, cota=None, liberar_nivel=False):
    if trabalhando and aplicar and not args.forcar:
        print(tr(f"{de} ainda está trabalhando: deixe terminar o item atual (ou encerre) e rode de novo. Nada mudou.",
                 f"{de} is still working: let it finish the current item (or stop it) and run again. Nothing changed."))
        return 0
    ns = argparse.Namespace(pasta=str(pasta), de=de, para=",".join(para), aplicar=aplicar, modo=None, cota=cota,
                            forcar=True, motivo="cota", liberar_nivel=liberar_nivel)
    return split_run(ns)


# ---------------------------------------------------------------------------------------------------------------
# 5.8.0: testes primeiro, lint, garantir, triagem, fechamento da entrega e operar. O trabalho é dos módulos irmãos
# (bspa_tipo, bspa_pronto, bspa_garantir, bspa_entrega, bspa_operar); aqui o kit só chama, registra e mostra.
# Tudo em silêncio para a pessoa (só .bspa/registro.jsonl); falha de módulo nunca derruba comando que já existia.
PASSOS_GARANTIR = ("tipo", "lint", "pronto", "complexidade", "dependencias", "seguranca", "carga")
ROTULO_GARANTIR = {"tipo": ("tipo do projeto (2ª leitura)", "project type (2nd reading)"), "lint": ("lint geral", "general lint"),
                   "pronto": ("testes de pronto", "done tests"), "complexidade": ("complexidade", "complexity"),
                   "dependencias": ("dependências", "dependencies"), "seguranca": ("segurança (segredos + OWASP)",
                                                                                 "security (secrets + OWASP)"),
                   "carga": ("carga", "load")}
CONF_MUDANCA = 0.8        # triagem: "mudança" só desvia a devolução com confiança >= 80% ...
PONTOS_MUDANCA = 4.0      # ... e pelo menos 4 pontos de mudança (um "adicionar" solto num defeito não basta)
CAMPOS_580 = {"tipo": {"forcar": {}, "limites": {}}, "carga": {"url": "", "comando": ""},
              "operar": {"logs": [], "github": False}, "garantir": {"complexidade": 15, "complexidade_falha": 30}}
SIT_EN = {"passou": "passed", "falhou": "failed", "aviso": "warning", "pulado": "skipped", "desligado": "off",
          "erro": "kit error"}


def _mod580(nome):
    """Módulo irmão (mesma pasta do bspa.py), importado só quando o comando precisa."""
    import importlib
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    return importlib.import_module(nome)


def _erro580(pasta, passo, exc):
    """Falha de um passo automático: só registro (nunca derruba o comando)."""
    try:
        if Path(pasta).is_dir():
            _registrar(pasta, equipe="claude", ia="kit", evento="erro_580", passo=passo,
                       detalhe=mascarar(f"{type(exc).__name__}: {exc}")[0][:300])
    except Exception:
        pass


def _auto580(pasta, passo, func):
    """Roda um passo automático da 5.8.0; erro vira uma linha de registro e o comando segue."""
    try:
        return func()
    except Exception as exc:
        _erro580(pasta, passo, exc)
        return None


def _cfg580(contrato, chave):
    """Campo novo do contrato com o padrão (contrato antigo sem o campo = padrão, que não muda nada)."""
    import copy
    base = copy.deepcopy(CAMPOS_580[chave])
    dado = (contrato or {}).get(chave)
    if isinstance(dado, dict):
        base.update({k: v for k, v in dado.items() if v is not None})
    return base


def _sit_txt(sit):
    sit = str(sit or "")
    return tr(sit, SIT_EN.get(sit, sit))


def _ler_pedido(pasta, valor):
    """--pedido: texto, ou @arquivo (relativo à pasta atual ou à do projeto). None se não veio."""
    if valor is None or not str(valor).strip():
        return None
    valor = str(valor)
    if valor.startswith("@"):
        alvo = Path(valor[1:])
        for p in ([alvo] if alvo.is_absolute() else [Path.cwd() / alvo, Path(pasta) / alvo]):
            if p.is_file():
                return p.read_text(encoding="utf-8", errors="replace")
        raise ValueError(tr(f"arquivo do pedido não encontrado: {valor[1:]}", f"request file not found: {valor[1:]}"))
    return valor


def _tipo_detectar(pasta, pedido=None, forcar_novo=None, leitura="primeira", origem="tipo", gravar=True, registrar=True):
    """Detecta o tipo (bspa_tipo), mantendo o que o líder forçou antes e o pedido já gravado; grava e registra."""
    bt = _mod580("bspa_tipo")
    antes = bt.ler(pasta)
    frc = dict(antes.get("forcar_lider") or {}) if isinstance(antes.get("forcar_lider"), dict) else {}
    frc.update(forcar_novo or {})
    if pedido is None:
        pedido = antes.get("pedido") or ""
    r = bt.detectar(pasta, pedido=pedido, en=EN, forcar=frc or None)
    _carga_por_leitura(pasta, r, frc, leitura)
    r["forcar_lider"] = frc
    r["leitura"] = leitura
    if gravar:
        bt.gravar(pasta, r)
    if registrar:
        passos = r.get("passos") or {}
        ligados = [p for p in bt.PASSOS if (passos.get(p) or {}).get("ligado")]
        _registrar(pasta, equipe="claude", ia="kit", evento="tipo_detectado", leitura=leitura, origem=origem,
                   ligados=ligados, motivos={p: (passos.get(p) or {}).get("motivo") for p in bt.PASSOS},
                   forcado=frc or None, tipos=r.get("tipos") or None, plugins=r.get("plugins_sugeridos") or None,
                   detalhe=", ".join(ligados) or tr("nenhum passo por tipo", "no per-type step"))
    return r


def _tipo_atual(pasta, origem="consulta"):
    """Tipo de agora (respeita o que o líder forçou e o pedido gravado). Com .bspa/tipo.json: sem gravar nem registrar.
    Sem tipo.json (nunca detectado): detecta pelos arquivos agora, grava e registra, e só então a decisão é tomada."""
    if not (Path(pasta) / PASTA_BSPA / "tipo.json").is_file():
        return _tipo_detectar(pasta, leitura="arquivos", origem=origem)
    return _tipo_detectar(pasta, leitura="consulta", gravar=False, registrar=False)


_EXT_APP = {".html", ".htm", ".js", ".mjs", ".cjs", ".ts", ".jsx", ".tsx", ".vue", ".svelte", ".py", ".php", ".rb",
            ".go", ".java", ".kt", ".cs", ".rs", ".ex", ".exs", ".dart", ".swift"}


def _app_existe(pasta, limite=3000):
    """Há código do app na pasta (fora de .bspa, pastas ocultas e dependências)?"""
    vistos = 0
    for raiz, dirs, arqs in os.walk(pasta):
        dirs[:] = [d for d in dirs if not d.startswith(".") and d not in ("node_modules", "venv", "__pycache__", "dist", "build")]
        for a in arqs:
            vistos += 1
            if Path(a).suffix.lower() in _EXT_APP:
                return True
            if vistos >= limite:
                return False
    return False


def _carga_por_leitura(pasta, r, frc, leitura):
    """Passo carga (5.8.0): a primeira leitura (pelo pedido) diz que a medida espera o app existir; as leituras
    seguintes desligam a carga que SÓ o pedido ligou quando o app já existe e os arquivos não mostram servidor
    (página estática). Decisão forçada pelo líder nunca é desfeita."""
    passos = r.get("passos") or {}
    d = passos.get("carga")
    if not isinstance(d, dict) or not d.get("ligado") or "carga" in (frc or {}):
        return
    sinais = [str(x) for x in d.get("sinais") or []]
    so_pedido = bool(sinais) and all(x.startswith(("pedido:", "request:")) for x in sinais)
    app = _app_existe(pasta) if (so_pedido and leitura != "primeira") else False
    if leitura == "primeira" or (so_pedido and not app):
        d["motivo"] = str(d.get("motivo") or "").rstrip(". ") + tr(
            "; a carga será medida quando o app existir", "; load will be measured once the app exists")
    elif so_pedido and app:
        passos["carga"] = dict(d, ligado=False, desligado_por="arquivos", motivo=tr(
            "o pedido sugeria carga, mas os arquivos não mostram servidor (página estática); desligado pela leitura "
            "dos arquivos (para ligar: tipo --ligar carga)",
            "the request suggested load, but the files show no server (static page); turned off by the file reading "
            "(to turn on: tipo --ligar carga)"))


def _ligados(r):
    return [p for p, d in ((r or {}).get("passos") or {}).items() if (d or {}).get("ligado")]


def _linha_tipo(r):
    lig = _ligados(r)
    return (tr("Tipo do projeto: ligados ", "Project type: on ") + ", ".join(lig) if lig else
            tr("Tipo do projeto: nenhum passo por tipo ligado", "Project type: no per-type step on")) + \
        tr(" (detalhes: python bspa.py tipo --ver --pasta .)", " (details: python bspa.py tipo --ver --pasta .)")


def _prefixo_tarefa_580(pasta, tid, area):
    """Bloco do teste de pronto e trecho do índice da área (rag ligado) para o começo da tarefa; '' se nenhum."""
    partes = []
    try:
        if tid and (Path(pasta) / PASTA_BSPA / "testes-pronto").is_dir():
            txt = _mod580("bspa_pronto").texto_para_tarefa(pasta, tid, en=EN)
            if txt:
                partes.append(txt)
    except Exception as exc:
        _erro580(pasta, "prompt_pronto", exc)
    try:
        if area is not None and (Path(pasta) / PASTA_BSPA / "tipo.json").is_file():
            bt = _mod580("bspa_tipo")
            if ((bt.ler(pasta).get("passos") or {}).get("rag") or {}).get("ligado"):
                r = bt.trecho_para_area(pasta, [a for a in area if not str(a).startswith("!")], limite_linhas=60, en=EN)
                if (r.get("texto") or "").strip():
                    partes.append(r["texto"].strip())
    except Exception as exc:
        _erro580(pasta, "prompt_rag", exc)
    return "\n\n".join(partes)


def _comandos_pronto(bp, pasta, tid):
    for t in (bp.listar(pasta).get("testes") or []):
        if str(t.get("tarefa_id")) == str(tid):
            return " && ".join(t.get("comandos") or [])
    return ""


def _texto_falha_pronto(rp):
    """O que falhou no teste de pronto, em uma linha (com o fim da saída, sem segredos)."""
    partes = []
    for a in (rp.get("achados") or [])[:3]:
        txt = str(a.get("motivo") or "")
        if a.get("comando"):
            txt = f"`{a['comando']}` {txt}"
        if a.get("arquivo"):
            txt = f"{a['arquivo']}: {txt}"
        ult = [str(x).strip() for x in (a.get("saida") or []) if str(x).strip()][-2:]
        if ult:
            txt += " | " + " / ".join(ult)
        partes.append(txt)
    texto = tr("teste de pronto falhou: ", "done test failed: ") + ("; ".join(partes) or str(rp.get("motivo") or ""))
    return mascarar(" ".join(texto.split()))[0][:600]


_CAMPOS_DEF_PRONTO = ("tarefa_id", "equipe", "descricao", "comandos", "arquivos", "versao")
_CAMPOS_DEF_PRONTO_NOVOS = ("ferramentas", "scripts", "configs")


def _impressao_pronto(dados):
    """Impressão (sha256) do que DEFINE o teste de pronto (comando incluído); estado do vermelho e datas ficam de fora."""
    import hashlib
    base = {k: (dados or {}).get(k) for k in _CAMPOS_DEF_PRONTO}
    for k in _CAMPOS_DEF_PRONTO_NOVOS:            # 11ª: o que o comando roda (script do npm, configuração) também
        if k in (dados or {}):
            base[k] = dados[k]
    return hashlib.sha256(json.dumps(base, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()


def _guardar_def_pronto(pasta, bp, tid):
    """Campos para o evento pronto_criado/pronto_atualizado: a definição inteira e a impressão (o registro só
    acrescenta: é a fonte de verdade da definição; o .resultado.json não é fonte de verdade para nada)."""
    try:
        arq = bp._arq_teste(pasta, bp._tid(tid))
        dados = json.loads(arq.read_text(encoding="utf-8-sig"))
        return {"definicao": dados, "definicao_hash": _impressao_pronto(dados)}
    except Exception as exc:
        _erro580(pasta, "pronto_definicao", exc)
        return {}


def _defs_pronto_580(pasta, registrar=None, modo="conferir", guardar_em=None, equipe=None):
    """5.8.0 (M4 da 9ª auditoria): a DEFINIÇÃO do teste (.bspa/testes-pronto/<id>.json, comando incluído) é protegida
    de verdade. A impressão de cada uma fica no registro (pronto_criado/pronto_atualizado/pronto_definicao). Alterada
    ou apagada sem 'pronto atualizar' do líder = volta a definição do registro e 'pronto_violado' (erro grave); o teste
    roda com a ORIGINAL. Definição nova sem registro: modo 'conferir'/'lider' (kit antigo) = guarda a impressão;
    modo 'equipe' (fim da rodada de uma equipe) = criada pela equipe: tirada de uso (.recusado) e 'pronto_violado'.
    Modo 'lider' (sem equipe rodando, 11ª auditoria): volta a original sem 'pronto_violado' e guarda a editada em
    guardar_em; quem chama (_fora_do_registro_580) registra 'pronto_fora_do_registro'.
    Devolve a lista de problemas (texto)."""
    pasta = Path(pasta)
    reg = registrar or (lambda ev, det="", *a, **k: _registrar(pasta, equipe="claude", ia="kit", evento=ev, detalhe=det, **k))
    try:
        bp = _mod580("bspa_pronto")
        conhecidas, em_curso = {}, {}
        for l in _ler_registro(pasta):
            ev = l.get("evento")
            t_ev = bp._tid(l.get("tarefa") or ((l.get("definicao") or {}).get("tarefa_id") if isinstance(l.get("definicao"), dict) else "") or "")
            if ev == "pronto_criando":
                em_curso[t_ev] = str(l.get("hora") or "")
            elif ev == "pronto_cancelado":
                em_curso.pop(t_ev, None)
                if not (Path(bp._arq_teste(pasta, t_ev))).is_file():
                    conhecidas.pop(t_ev, None)
            elif ev in ("pronto_criado", "pronto_atualizado", "pronto_definicao") and \
                    isinstance(l.get("definicao"), dict) and l.get("definicao_hash"):
                conhecidas[t_ev] = (l["definicao"], l["definicao_hash"])
                if ev != "pronto_definicao" or l.get("origem") in ("criar", "atualizar"):
                    em_curso.pop(t_ev, None)
        # M3 (10ª): o líder está criando/atualizando agora (intenção registrada há pouco): não é da equipe, não mexe.
        import datetime
        limite = (datetime.datetime.now() - datetime.timedelta(minutes=30)).astimezone().isoformat(timespec="seconds")
        ocupados = {t for t, h in em_curso.items() if h >= limite}
        problemas, voltou = [], []
        for tid, (dados, h) in conhecidas.items():
            if tid in ocupados:
                continue
            arq = bp._arq_teste(pasta, tid)
            atual = None
            try:
                atual = json.loads(arq.read_text(encoding="utf-8-sig")) if arq.is_file() else None
            except (OSError, ValueError):
                atual = {}
            if atual is not None and isinstance(atual, dict) and _impressao_pronto(atual) == h:
                continue
            problema = "apagada" if atual is None else "alterada"
            if guardar_em is not None and arq.is_file():
                _guardar_editado(pasta, arq, guardar_em)
            novo = dict(dados)
            for k in ("estado_inicial", "vermelho_em"):        # estado do vermelho: não define o teste
                if isinstance(atual, dict) and k in atual:
                    novo[k] = atual[k]
            bp._gravar_json(arq, novo)
            problemas.append(f"{PASTA_BSPA}/testes-pronto/{tid}.json ({tr('definição ' + problema, 'definition ' + {'apagada': 'deleted', 'alterada': 'changed'}[problema])})")
            voltou.append(tid)
        pasta_t = pasta / PASTA_BSPA / "testes-pronto"
        novas = sorted(a for a in (pasta_t.glob("*.json") if pasta_t.is_dir() else [])
                       if not a.name.endswith(".resultado.json") and a.name[:-5] not in conhecidas
                       and a.name[:-5] not in ocupados)
        for a in novas:
            tid = a.name[:-5]
            if modo == "equipe":
                destino = a.with_name(a.name + f".recusado-{time.strftime('%Y%m%d%H%M%S')}")
                try:
                    os.replace(a, destino)
                except OSError:
                    continue
                problemas.append(f"{PASTA_BSPA}/testes-pronto/{a.name} ({tr('definição criada fora do líder: tirada de uso', 'definition created outside the leader: taken out of use')})")
                continue
            try:
                dados = json.loads(a.read_text(encoding="utf-8-sig"))
            except (OSError, ValueError):
                continue
            if isinstance(dados, dict):
                reg("pronto_definicao", tr(f"impressão da definição do teste {tid} guardada", f"done test {tid} definition fingerprint saved"),
                    tarefa=tid, definicao=dados, definicao_hash=_impressao_pronto(dados), origem=modo)
        if problemas and modo == "lider":
            return problemas                     # quem chama (_fora_do_registro_580) registra e mostra a linha
        if problemas:
            det = ", ".join(problemas)
            junto, frase = _atribuicao_violacao(pasta, equipe, []) if modo == "equipe" else ([], "")
            det = (frase + ": " + det) if frase else det
            reg("pronto_violado", det[:300], restaurado=", ".join(voltou)[:300] or None, alvo="definicao",
                rodando_junto=junto or None)
            _linha("erro", "!", tr("Definição do teste de pronto mexida fora do líder (contrato violado): ",
                                   "Done test definition changed outside the leader (contract broken): ") + det
                   + (tr(" · volta a original: ", " · original back: ") + ", ".join(voltou) if voltou else ""))
        return problemas
    except Exception as exc:
        _erro580(pasta, "pronto_definicao", exc)
        return []


def _equipes_rodando(pasta, linhas=None):
    """Equipes com rodada aberta agora (reservou/comecou sem feita/liberada da mesma sessão e processo vivo ou
    desconhecido)."""
    abertas = {}
    for l in linhas if linhas is not None else _ler_registro(pasta):
        sessao = l.get("sessao")
        if not sessao:
            continue
        if l.get("evento") in ("reservou", "comecou"):
            abertas[sessao] = l
        elif l.get("evento") in ("feita", "liberada"):
            abertas.pop(sessao, None)
    return sorted({str(l.get("equipe")) for l in abertas.values() if _pid_vivo(l.get("pid")) is not False})


def _guardar_editado(pasta, arq, destino):
    """Cópia da versão editada (fora do 'pronto atualizar') em .bspa/testes-pronto/editado-<data>/: nada se perde."""
    try:
        arq = Path(arq)
        try:
            rel = arq.resolve().relative_to(Path(pasta).resolve() / PASTA_BSPA / "testes-pronto").as_posix()
        except ValueError:
            rel = arq.resolve().relative_to(Path(pasta).resolve()).as_posix()
        alvo = Path(destino) / rel
        alvo.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(arq, alvo)
    except (OSError, ValueError) as exc:
        _erro580(pasta, "pronto_editado", exc)


def _fora_do_registro_580(pasta):
    """11ª auditoria (B1): teste de pronto só muda com 'pronto atualizar'. Sem equipe rodando, arquivo de teste ou
    definição diferente do registro: ninguém é acusado e nada chama o Fable. O kit guarda a versão editada ao lado
    (.bspa/testes-pronto/editado-<data>/), volta a original, registra 'pronto_fora_do_registro' e mostra UMA linha.
    Devolve a lista de arquivos (vazia se nada estava fora do registro)."""
    pasta = Path(pasta)
    try:
        bp = _mod580("bspa_pronto")
        destino = pasta / PASTA_BSPA / "testes-pronto" / f"editado-{time.strftime('%Y%m%d-%H%M%S')}"
        mexidos = list(_defs_pronto_580(pasta, modo="lider", guardar_em=destino))
        ri = bp.integro(pasta, en=EN)
        for a in ri.get("achados") or []:
            rel = a.get("arquivo")
            if not rel or a.get("problema") not in ("alterado", "apagado"):
                continue
            if a.get("problema") == "alterado":
                _guardar_editado(pasta, pasta / rel, destino)
            r = bp.restaurar_teste(pasta, rel)
            mexidos.append(rel + ("" if r in ("restaurado", "intacto") else tr(" (sem cópia: confira à mão)",
                                                                               " (no copy: check by hand)")))
        if not mexidos:
            return []
        guardado = destino.relative_to(pasta).as_posix() if destino.is_dir() else ""
        det = ", ".join(mexidos)
        _registrar(pasta, equipe="claude", ia="kit", evento="pronto_fora_do_registro", detalhe=det[:300],
                   arquivos=mexidos[:50], guardado=guardado or None)
        _linha("cinza", "!", tr(f"O teste de pronto foi editado sem `pronto atualizar` ({det}); voltei o original"
                                + (f" e guardei a edição em {guardado}" if guardado else "")
                                + "; para valer, rode `pronto atualizar`.",
                                f"The done test was edited without `pronto atualizar` ({det}); I put the original back"
                                + (f" and kept the edit in {guardado}" if guardado else "")
                                + "; to make it count, run `pronto atualizar`."))
        return mexidos
    except Exception as exc:
        _erro580(pasta, "pronto_fora_do_registro", exc)
        return []


def _conferir_pronto_lider(pasta):
    """pronto rodar/conferir e garantir: sem equipe rodando, o que está fora do registro volta (sem acusar ninguém);
    com equipe rodando, a definição mexida é violação, como sempre. -> (fora do registro, definições violadas)"""
    fora = [] if _equipes_rodando(pasta) else _fora_do_registro_580(pasta)
    return fora, _defs_pronto_580(pasta)


def _atribuicao_violacao(pasta, equipe, arquivos):
    """Teste de pronto mexido com outra(s) equipe(s) rodando ao mesmo tempo: a violação é real, mas o kit não afirma
    o culpado. -> (outras equipes rodando, frase) ; com uma equipe só rodando -> ([], "")."""
    junto = [e for e in _equipes_rodando(pasta) if e and e != equipe]
    if not equipe or not junto:
        return [], ""
    todas = [equipe] + junto
    nomes = tr(", ".join(todas[:-1]) + " e " + todas[-1], ", ".join(todas[:-1]) + " and " + todas[-1])
    frase = tr(f"o teste de pronto foi alterado durante as rodadas de {nomes}; não dá para saber qual",
               f"the done test was changed during the rounds of {nomes}; it is not possible to tell which")
    areas = ((_contrato_ou_none(pasta) or {}).get("areas") or {})
    for arq in [a for a in arquivos if a]:
        donas = [e for e in todas if _na_area(arq, areas.get(e) or [])]
        if len(donas) == 1:
            frase += tr(f" (indício, não prova: {arq} fica na área de {donas[0]})",
                        f" (a hint, not proof: {arq} is in {donas[0]}'s area)")
            break
    return junto, frase


def _integridade_580(pasta, registrar, trava, bp=None):
    """5.8.0: no fim de toda rodada (terminada ou não), confere o hash dos testes de pronto. Mexido pela equipe sem
    passar pela trava: o kit volta a cópia do início (se tiver) e registra 'pronto_violado' (erro grave do Fable)."""
    equipe = getattr(trava, "equipe", None)
    _defs_pronto_580(pasta, registrar, modo="equipe", equipe=equipe)
    if not (Path(pasta) / PASTA_BSPA / "testes-pronto").is_dir():
        return
    try:
        bp = bp or _mod580("bspa_pronto")
        ri = bp.integro(pasta, en=EN)
        if ri.get("situacao") == "falhou":
            voltou = []
            for a in ri.get("achados") or []:
                arq = a.get("arquivo")
                if trava and arq and a.get("problema") in ("alterado", "apagado") and trava.protegido(arq):
                    voltou.append(f"{arq} ({trava.restaurar(arq)})")
            det = ", ".join(f"{a.get('arquivo')} ({a.get('problema')})" for a in ri.get("achados") or [])
            junto, frase = _atribuicao_violacao(pasta, equipe, [a.get("arquivo") for a in ri.get("achados") or []])
            if frase:
                det = frase + ": " + det
            registrar("pronto_violado", det[:300], restaurado=", ".join(voltou)[:300] or None, rodando_junto=junto or None)
            _linha("erro", "!", (tr("Teste de pronto mexido (contrato violado): ", "Done test changed (contract broken): ")
                                 if frase else tr("Teste de pronto mexido pela equipe (contrato violado): ",
                                                  "Done test changed by the team (contract broken): "))
                   + det + (tr(" · desfeito: ", " · undone: ") + ", ".join(voltou) if voltou else ""))
    except Exception as exc:
        _erro580(pasta, "integridade", exc)


def _fixos_580(pasta, registrar, trava, mudados):
    """14ª auditoria (M1 a M3): no fim de TODA rodada, o script do npm e o --config de TODAS as definições que mudaram
    nesta rodada fora da área da equipe voltam ao original (bspa_pronto.voltar_fixos). Registra 'pronto_fixo_voltou'
    (não é erro grave: na área do líder, o líder pode ter gravado), com 'rodando_junto' se outra equipe rodava, e mostra
    uma linha para o líder. O teste de pronto depois roda com o original."""
    if not mudados or not (Path(pasta) / PASTA_BSPA / "testes-pronto").is_dir():
        return
    try:
        copias = getattr(trava, "copias", None) or {}
        voltas = _mod580("bspa_pronto").voltar_fixos(pasta, mudados, inicio=lambda rel: copias.get(_rel_norm(rel)), en=EN)
        if not voltas:
            return
        arqs = sorted({v["arquivo"] for v in voltas})
        junto, frase = _atribuicao_violacao(pasta, getattr(trava, "equipe", None), arqs)
        det = "; ".join(f"{v['tarefa_id']}: {v['texto']}" for v in voltas)
        registrar("pronto_fixo_voltou", ((frase + ": ") if frase else "") + det[:300], arquivos=arqs,
                  tarefas=sorted({v["tarefa_id"] for v in voltas}), voltou=all(v["voltou"] for v in voltas),
                  rodando_junto=junto or None)
        _linha("cinza", "!", tr("Script/configuração do teste de pronto mudou nesta rodada, fora da área da equipe: ",
                                "The done test script/config changed in this round, outside the team's area: ") + det[:400]
               + tr(" · o teste roda com o original; se a mudança era do líder, ele refaz e roda `pronto atualizar`.",
                    " · the test runs with the original; if the change was the leader's, redo it and run `pronto "
                    "atualizar`."))
    except Exception as exc:
        _erro580(pasta, "pronto_fixos", exc)


def _fim_equipe_580(pasta, ia, tid, area, registrar, trava, mudados=None):
    """5.8.0, fim da equipe (rodada terminada de verdade): format -> lint só na área -> integridade -> teste de pronto.
    Roda depois de a trava parar de vigiar; os testes protegidos ficam fora do format. mudados = arquivos fora da área
    que mudaram nesta rodada (A1 da 13ª: script do teste mudado ali é da equipe). -> {"pronto", "falhou", "teste"}"""
    saida = {}
    try:
        bp = _mod580("bspa_pronto")
    except Exception as exc:
        _erro580(pasta, "fim_equipe", exc)
        if tid and _nome_seguro(tid) in _prontos_registrados(pasta):
            saida["pronto"] = "erro"            # há teste gravado e o kit não conseguiu rodar: não conta como feita
        return saida
    try:
        # A1 (14ª): o format/lint do kit também não toca nos arquivos de --config dos testes de pronto
        prot = [x for x in bp.protegidos(pasta) if not str(x).endswith("/")] + bp.fixos_protegidos(pasta)
        if area is not None:
            r = bp.lint(pasta, area=list(area) + ["!" + x for x in prot], formatar=True, en=EN, nome=ia)
        else:
            r = {"situacao": "pulado", "motivo": tr("sem área no contrato: o lint da área não roda",
                                                     "no area in the contract: the area lint does not run"), "relatorio": ""}
        registrar("lint_equipe", r.get("motivo", ""), situacao=r.get("situacao"), relatorio=r.get("relatorio") or None,
                  formatados=(r.get("formatados") or [])[:50] or None, problemas=r.get("total_problemas"))
        _linha("cinza", "·", tr("Lint da área: ", "Area lint: ") + f"{_sit_txt(r.get('situacao'))} — {r.get('motivo', '')}")
    except Exception as exc:
        _erro580(pasta, "lint_equipe", exc)
    # A integridade já foi conferida (e desfeita, se preciso) logo depois da trava; o rodar confere de novo.
    if not tid:
        return saida
    try:
        copias = getattr(trava, "copias", None) or {}
        rp = bp.rodar(pasta, tid, en=EN, rodada={"mudados": list(mudados or []), "area": list(area or []),
                                                 "inicio": lambda rel: copias.get(_rel_norm(rel))})
        sit = rp.get("situacao")
        if sit == "passou":
            saida["pronto"] = "passou"
            registrar("pronto_passou", rp.get("motivo", ""), relatorio=rp.get("relatorio") or None)
            _linha("ok", "✔", tr("Teste de pronto passou.", "Done test passed."))
        elif sit == "falhou":
            saida.update(pronto="falhou", falhou=_texto_falha_pronto(rp), teste=_comandos_pronto(bp, pasta, tid))
            registrar("pronto_falhou", saida["falhou"][:300], relatorio=rp.get("relatorio") or None)
            _linha("erro", "✖", saida["falhou"][:300] + tr(" · a tarefa volta para a equipe (não conta como entregue).",
                                                          " · the task goes back to the team (not counted as delivered)."))
        elif (rp.get("tarefas") or {}).get(bp._tid(tid)) == "com_lider" and sit == "aviso":
            # A1 (13ª) e O1 (14ª): o teste não rodou e espera o líder (script/config mudado sem rodada no meio, ou o
            # programa do teste não existe mais neste computador). Sem devolução e sem Fable; a tarefa NÃO conta como feita.
            saida["pronto"] = "com_lider"
            saida["lider"] = "; ".join(str(a.get("motivo") or "") for a in rp.get("achados") or [] if a.get("com_lider"))
            registrar("pronto_com_lider", rp.get("motivo", "")[:300])
            _linha("cinza", "·", tr("Teste de pronto não rodou (aguardando o líder): ",
                                    "Done test did not run (waiting for the leader): ") + saida["lider"][:400])
        elif sit == "pulado" and not (rp.get("tarefas") or {}):
            saida["pronto"] = "sem_teste"
            registrar("pronto_sem_teste", rp.get("motivo", ""))
        else:
            saida["pronto"] = "erro"            # resultado que o kit não entende: a tarefa NÃO conta como feita
            registrar("pronto_erro", str(rp.get("motivo", ""))[:300], situacao=sit)
    except Exception as exc:
        _erro580(pasta, "pronto_equipe", exc)
        saida["pronto"] = "erro"
    return saida


def _triar580(pasta, texto, origem, arquivos=(), equipe="", tarefa_id="", teste="", forcado=None):
    """Triagem (bspa_operar.triar): bug pontual x mudança de produto. Grava o evento 'triagem'. None se falhar."""
    try:
        bo = _mod580("bspa_operar")
        r = bo.triar(pasta, str(texto or ""), origem=origem, arquivos=list(arquivos or []), equipe=equipe or "",
                     tarefa_id=str(tarefa_id or ""), teste=teste or "", en=EN)
        if forcado in ("bug", "mudanca") and r.get("id"):
            bo.decidir(pasta, r["id"], forcado, por="lider", nota=tr("decisão do líder", "leader's decision"), en=EN)
            r["tipo_script"], r["tipo"], r["decidido_por"] = r.get("tipo"), forcado, "lider"
        _registrar(pasta, equipe="claude", ia="kit", evento="triagem", origem=origem, id=r.get("id") or None,
                   tipo=r.get("tipo"), tipo_script=r.get("tipo_script"), confianca=r.get("confianca"),
                   pontos=r.get("pontos"), equipe_dona=r.get("equipe_dona"), padrao_seguro=r.get("padrao_seguro"),
                   tarefa=str(tarefa_id) if tarefa_id else None, equipe_alvo=equipe or None,
                   detalhe=" ".join(str(r.get("texto") or mascarar(str(texto or ""))[0]).split())[:200])
        return r
    except Exception as exc:
        _erro580(pasta, "triagem", exc)
        return None


def _decisao_triagem(tri, forcado=None):
    """'bug' (volta para a equipe dona) ou 'mudanca' (vai para o líder). Decisão do líder vale sempre; sem ela, só
    mudança com confiança alta desvia (CONF_MUDANCA e PONTOS_MUDANCA); indeciso segue como bug (padrão da 5.7.7)."""
    if forcado in ("bug", "mudanca"):
        return forcado
    t = tri or {}
    if t.get("tipo") == "mudanca" and float(t.get("confianca") or 0) >= CONF_MUDANCA and \
            float((t.get("pontos") or {}).get("mudanca") or 0) >= PONTOS_MUDANCA:
        return "mudanca"
    return "bug"


def _abaixo_limite(tri):
    """A triagem viu mudança, mas abaixo do limite do kit para desviar (segue como bug)?"""
    t = tri or {}
    return t.get("tipo") == "mudanca" and t.get("decidido_por") != "lider" and _decisao_triagem(t) == "bug"


def _txt_abaixo_limite(tri):
    pts = float(((tri or {}).get("pontos") or {}).get("mudanca") or 0)
    return tr(f"a triagem viu sinais de mudança de produto ({pts:g} pontos; o limite para desviar é {PONTOS_MUDANCA:g}): "
              f"devolvido como bug. Se for mudança, use `devolver --tipo mudanca` ou `contrato mudar`",
              f"triage saw product-change signals ({pts:g} points; the limit to divert is {PONTOS_MUDANCA:g}): "
              f"returned as a bug. If it is a change, use `devolver --tipo mudanca` or `contrato mudar`")


def _triagem_txt(tri):
    if _abaixo_limite(tri):
        pts = float(((tri or {}).get("pontos") or {}).get("mudanca") or 0)
        return tr(f"sinais de mudança abaixo do limite ({pts:g} de {PONTOS_MUDANCA:g} pontos): segue como bug",
                  f"change signals below the limit ({pts:g} of {PONTOS_MUDANCA:g} points): goes on as a bug") + \
            tr(" · equipe dona: ", " · owner team: ") + str(tri.get("equipe_dona") or tr("sem dona única", "no single owner")) + \
            (f" · {tri.get('id')}" if tri.get("id") else "")
    nome = {"bug": tr("bug pontual", "point bug"), "mudanca": tr("mudança de produto", "product change"),
            "indeciso": tr("indeciso", "undecided")}.get(tri.get("tipo"), str(tri.get("tipo")))
    txt = f"{nome} ({float(tri.get('confianca') or 0):.0%})"
    if tri.get("decidido_por") == "lider":
        txt = f"{nome} ({tr('decisão do líder', 'leader decision')})"
    elif tri.get("tipo") == "indeciso":
        txt += tr(f", padrão seguro: {tri.get('padrao_seguro')}", f", safe default: {tri.get('padrao_seguro')}")
    txt += tr(" · equipe dona: ", " · owner team: ") + str(tri.get("equipe_dona") or tr("sem dona única", "no single owner"))
    return txt + (f" · {tri.get('id')}" if tri.get("id") else "")


def _prontos_registrados(pasta):
    """Ids das tarefas com teste de pronto gravado (sem ler nada se a pasta não existe)."""
    d = Path(pasta) / PASTA_BSPA / "testes-pronto"
    if not d.is_dir():
        return set()
    return {a.name[:-5] for a in d.glob("*.json") if not a.name.endswith(".resultado.json")}


def _pronto_txt(estado, registrado):
    if estado:
        nomes = {"passou": tr("passou", "passed"), "falhou": tr("falhou", "failed"), "sem_teste": tr("sem teste", "no test"),
                 "passou_garantir": tr("passou no garantir", "passed in the gate"),
                 "falhou_garantir": tr("falhou no garantir", "failed in the gate"),
                 "sem_ferramenta_garantir": tr("não rodou no garantir: o programa do teste não existe neste computador "
                                               "(com o líder: pronto atualizar)", "did not run in the gate: the test program "
                                               "does not exist on this computer (for the leader: pronto atualizar)"),
                 "erro": tr("não rodou (erro do kit)", "did not run (kit error)"),
                 "com_lider": tr("não rodou: aguardando o líder (o motivo está na linha e em `pronto rodar`)",
                                 "did not run: waiting for the leader (the reason is on the line and in `pronto rodar`)"),
                 "com_lider_garantir": tr("não rodou no garantir: aguardando o líder (veja 'Para o líder' no garantir)",
                                          "did not run in the gate: waiting for the leader (see 'For the leader' in the "
                                          "gate)"),
                 "sem_ferramenta": tr("o programa do teste não existe neste computador (com o líder: pronto atualizar)",
                                      "the test program does not exist on this computer (for the leader: pronto atualizar)")}
        return tr(" | teste de pronto: ", " | done test: ") + nomes.get(estado, estado)
    if registrado:
        return tr(" | teste de pronto: gravado, ainda não rodou", " | done test: saved, not run yet")
    return ""


def _sem_pronto(pasta, c, linhas):
    """contrato conferir (multi-IA): equipes e tarefas sem teste de pronto. Uma linha de registro; nunca reprova."""
    ids = _prontos_registrados(pasta)
    equipes_com = set()
    if ids:
        for t in (_mod580("bspa_pronto").listar(pasta).get("testes") or []):
            if t.get("equipe"):
                equipes_com.add(str(t["equipe"]).lower())
    faltam = [tr(f"equipe {eq}", f"team {eq}") for eq in c.get("areas") or {} if eq != "claude" and eq not in equipes_com]
    tarefas = []
    for l in linhas:
        tid = l.get("tarefa_id")
        if l.get("evento") == "reservou" and tid not in (None, "") and str(tid) not in tarefas:
            tarefas.append(str(tid))
    faltam += [tr(f"tarefa {t}", f"task {t}") for t in tarefas if t not in ids and _nome_seguro(t) not in ids]
    if faltam:
        _registrar(pasta, equipe="claude", ia="kit", evento="pronto_sem_teste", origem="conferir", detalhe="; ".join(faltam)[:300])
    return faltam


def _passos_txt(ev):
    """'tipo do projeto=passou, ...' na língua de agora, a partir dos passos do evento garantir (B2 da 10ª)."""
    ps = [x for x in (ev or {}).get("passos") or [] if isinstance(x, dict)]
    if not ps:
        return str((ev or {}).get("detalhe") or "")
    return ", ".join(f"{tr(*ROTULO_GARANTIR.get(x.get('passo'), (x.get('passo'), x.get('passo'))))}={_sit_txt(x.get('situacao'))}"
                     for x in ps)


def _ultimo_garantir(linhas, completo=True):
    """Último evento garantir; completo=True ignora os parciais (--so) (M2 da 9ª auditoria)."""
    return next((l for l in reversed(linhas) if l.get("evento") == "garantir" and not (completo and l.get("so"))), None)


def _aguardando_equipe(linhas, tid):
    """A última devolução da tarefa ainda espera a equipe (nenhuma rodada nova, 'reservou', depois dela)?"""
    if not tid:
        return False
    aguardando = False
    for l in linhas:
        if str(l.get("tarefa_id") or "") != str(tid):
            continue
        if l.get("evento") == "devolvida":
            aguardando = True
        elif l.get("evento") in ("reservou", "feita"):
            aguardando = False
    return aguardando


def _anotar_devolucao(pasta, tid, texto):
    """Acrescenta o achado novo à devolução que ainda espera a equipe (sem evento 'devolvida' novo)."""
    try:
        arq = _arquivo_devolucao(pasta, tid)
        texto = " ".join(str(texto).split())
        if not arq.exists() or texto in arq.read_text(encoding="utf-8", errors="replace"):
            return
        with open(arq, "a", encoding="utf-8") as f:
            f.write(f"- **{tr('Também no garantir', 'Also in the gate')} ({_hora()}):** {texto}\n")
    except Exception as exc:
        _erro580(pasta, "anotar_devolucao", exc)


def _ci_ligado(pasta, tipo=None, origem="ci"):
    r = tipo or _tipo_atual(pasta, origem=origem)
    d = (r.get("passos") or {}).get("ci") or {}
    return bool(d.get("ligado")), str(d.get("motivo") or "")


def _fechamento_entrega(pasta):
    """entrega (5.8.0): changelog -> docs -> CI (só com o passo ci ligado), por script. Rodar duas vezes não duplica."""
    if not pasta.is_dir():
        return None
    be = _mod580("bspa_entrega")
    tinha = _tem_readme(pasta)
    res = {"changelog": be.changelog(pasta, en=EN), "docs": _docs_readme(pasta, be.docs(pasta, en=EN), tinha)}
    ligado, motivo = _ci_ligado(pasta, origem="entrega")
    res["ci"] = be.ci(pasta, en=EN) if ligado else {"situacao": "desligado", "motivo": motivo, "relatorio": ""}
    print(tr("Fechamento (por script, sem IA):", "Closing (by script, no AI):"))
    for chave, nome in (("changelog", "Changelog"), ("docs", "Docs"), ("ci", "CI (GitHub Actions)")):
        r = res[chave]
        print(f"- {nome}: {_sit_txt(r.get('situacao'))} — {r.get('motivo', '')}"
              + (f" ({r['relatorio']})" if r.get("relatorio") else ""))
    pend = pasta / PASTA_BSPA / "docs-pendentes.md"
    tarefa = (res["docs"].get("tarefa") or "") if isinstance(res["docs"], dict) else ""
    if not tarefa:
        tarefa = be.tarefa_docs(pasta, en=EN)
    if tarefa and pend.is_file():
        print(tr("- Docs com texto a escrever: tarefa para o subagent de docs (equipe já aberta ou modelo barato): ",
                 "- Docs needing text: task for the docs subagent (a team already open or a cheap model): ")
              + f"{PASTA_BSPA}/docs-pendentes.md")
    linhas_r = _ler_registro(pasta)
    g = _ultimo_garantir(linhas_r)
    parcial = _ultimo_garantir(linhas_r, completo=False)
    if g:
        print(tr(f"- Garantir (último completo, {_quando(g.get('hora'))}): ", f"- Gate (last full run, {_quando(g.get('hora'))}): ")
              + f"{_sit_txt(g.get('situacao'))} — {_passos_txt(g)} ({PASTA_BSPA}/garantir/relatorio.md)")
    else:
        print(tr("- Garantir completo ainda não rodou (python bspa.py garantir --pasta .).",
                 "- Full gate has not run yet (python bspa.py garantir --pasta .)."))
    if parcial is not None and parcial is not g:
        print(tr(f"  Depois houve um garantir parcial (--so {parcial.get('so')}, {_quando(parcial.get('hora'))}): "
                 f"{_sit_txt(parcial.get('situacao'))} ({PASTA_BSPA}/garantir/relatorio-parcial.md).",
                 f"  A partial gate ran after it (--so {parcial.get('so')}, {_quando(parcial.get('hora'))}): "
                 f"{_sit_txt(parcial.get('situacao'))} ({PASTA_BSPA}/garantir/relatorio-parcial.md)."))
    _registrar(pasta, equipe="claude", ia="kit", evento="entrega_fechamento",
               changelog=res["changelog"].get("situacao"), docs=res["docs"].get("situacao"), ci=res["ci"].get("situacao"),
               docs_pendentes=bool(tarefa and pend.is_file()), garantir=(g or {}).get("situacao") or None,
               detalhe="; ".join(f"{k}: {res[k].get('situacao')}" for k in ("changelog", "docs", "ci")))
    return res


def _tem_readme(pasta):
    return any((pasta / n).is_file() for n in ("README.md", "README.pt-BR.md", "README.en.md"))


def _docs_readme(pasta, r, tinha):
    """Projeto sem README: o docs cria um mínimo; a linha diz isso em vez de "1 arquivo atualizado"."""
    if tinha or not isinstance(r, dict) or "README.md" not in (r.get("mudados") or []):
        return r
    outros = [m for m in r.get("mudados") or [] if m != "README.md"]
    partes = [tr("README.md criado (o projeto não tinha)", "README.md created (the project had none)")]
    if outros:
        partes.append(tr(f"{len(outros)} outro(s) arquivo(s) atualizado(s)", f"{len(outros)} other file(s) updated"))
    if r.get("pendencias"):
        n = len(r["pendencias"])
        partes.append(tr(f"{n} trecho(s) para a equipe de docs", f"{n} part(s) for the docs team"))
    return dict(r, motivo="; ".join(partes), readme_criado=True)


def _pasta580(args):
    pasta = Path(args.pasta).resolve()
    if not pasta.is_dir():
        raise ValueError(tr(f"pasta não encontrada: {pasta}", f"folder not found: {pasta}"))
    return pasta


def _lista_passos(valor):
    bt = _mod580("bspa_tipo")
    itens = [x.strip().lower() for x in str(valor or "").split(",") if x.strip()]
    ruins = [x for x in itens if x not in bt.PASSOS]
    if ruins:
        raise ValueError(tr(f"passo desconhecido: {', '.join(ruins)} (use: {', '.join(bt.PASSOS)})",
                            f"unknown step: {', '.join(ruins)} (use: {', '.join(bt.PASSOS)})"))
    return itens


def _tipo_em_ingles(pasta, r):
    """tipo.json gravado em pt: refaz a detecção em inglês na hora (sem gravar) e troca o motivo de cada passo cujo
    estado bate com o gravado; o estado gravado vale sempre."""
    try:
        novo = _tipo_detectar(pasta, leitura="consulta", gravar=False, registrar=False)
    except Exception as exc:
        _erro580(pasta, "tipo_en", exc)
        return r
    r = dict(r, passos={k: dict(v) for k, v in (r.get("passos") or {}).items()})
    for p, d in r["passos"].items():
        n = (novo.get("passos") or {}).get(p) or {}
        if bool(n.get("ligado")) == bool(d.get("ligado")) and n.get("motivo"):
            d["motivo"] = n["motivo"]
    return r


def tipo_run(args):
    """5.8.0: tipo do projeto (liga os passos por tipo, cada um com o motivo); --ligar/--desligar = decisão do líder."""
    pasta = _pasta580(args)
    bt = _mod580("bspa_tipo")
    if args.ver:
        r = bt.ler(pasta)
        if r.get("situacao") == "pulado" and not r.get("passos"):
            print(tr("Ainda não há tipo gravado. Rode: python bspa.py tipo --pasta .",
                     "No type saved yet. Run: python bspa.py tipo --pasta ."))
            return 0
        if EN:
            r = _tipo_em_ingles(pasta, r)
        print(bt.resumo(r, en=EN))
        return 0
    forcar = {p: True for p in _lista_passos(args.ligar)}
    forcar.update({p: False for p in _lista_passos(args.desligar)})
    r = _tipo_detectar(pasta, pedido=_ler_pedido(pasta, args.pedido), forcar_novo=forcar or None,
                       leitura="lider" if forcar else ("primeira" if args.pedido else "arquivos"), origem="tipo")
    if forcar:
        _registrar(pasta, equipe="claude", ia="kit", evento="tipo_decisao_lider", forcar=forcar,
                   detalhe=", ".join(f"{k}={'ligado' if v else 'desligado'}" for k, v in forcar.items()))
    print(bt.resumo(r, en=EN))
    if "rag" in _ligados(r):
        ri = bt.indexar(pasta, en=EN)
        _registrar(pasta, equipe="claude", ia="kit", evento="indice", situacao=ri.get("situacao"),
                   detalhe=ri.get("motivo", ""), relatorio=ri.get("relatorio") or None)
        print(tr("Índice: ", "Index: ") + f"{_sit_txt(ri.get('situacao'))} — {ri.get('motivo', '')}")
    return 0


def index_run(args):
    """5.8.0: índice do projeto (.bspa/indice.md), por script."""
    pasta = _pasta580(args)
    r = _mod580("bspa_tipo").indexar(pasta, en=EN)
    _registrar(pasta, equipe="claude", ia="kit", evento="indice", situacao=r.get("situacao"), detalhe=r.get("motivo", ""),
               relatorio=r.get("relatorio") or None)
    print(tr("Índice: ", "Index: ") + f"{_sit_txt(r.get('situacao'))} — {r.get('motivo', '')}"
          + (f" ({r['relatorio']})" if r.get("relatorio") else ""))
    return 0


def _so_lider(acao):
    eq = os.environ.get("BSPA_EQUIPE", "").strip()
    if eq:
        print(tr(f"pronto {acao}: só o líder grava ou muda o teste de pronto (a equipe {eq} não pode).",
                 f"pronto {acao}: only the leader saves or changes the done test (team {eq} cannot)."))
        return False
    return True


def pronto_run(args):
    if args.acao in ("criar", "vermelho", "rodar"):
        with _JanelaKit(_pasta580(args), f"pronto-{args.acao}"):
            return _pronto_run(args)
    return _pronto_run(args)


def _pronto_run(args):
    """5.8.0: testes de pronto (testes primeiro): criar, vermelho, rodar, conferir, atualizar, listar."""
    pasta = _pasta580(args)
    bp = _mod580("bspa_pronto")
    acao = args.acao
    tid = args.tarefa_id
    if acao in ("criar", "vermelho", "atualizar") and not tid:
        raise ValueError(tr(f"pronto {acao} precisa de --tarefa-id (agente único: --tarefa-id geral).",
                            f"pronto {acao} needs --tarefa-id (single agent: --tarefa-id geral)."))
    if acao == "criar":
        if not _so_lider(acao):
            return 1
        # M3 (10ª auditoria): a intenção do líder vai para o registro ANTES de o arquivo existir; a impressão vai logo
        # depois de gravar (antes do vermelho, que pode levar minutos). O fim de rodada de uma equipe reconhece as duas.
        _registrar(pasta, equipe="claude", ia="kit", evento="pronto_criando", tarefa=str(tid), acao="criar")
        r = bp.criar(pasta, tid, list(args.comando or []), descricao=args.descricao or "", arquivos=list(args.arquivo or []),
                     equipe=(args.equipe or "").strip().lower(), autor="lider", en=EN)
        print(r.get("motivo", ""))
        if r.get("situacao") != "passou":
            _registrar(pasta, equipe="claude", ia="kit", evento="pronto_cancelado", tarefa=str(tid),
                       detalhe=str(r.get("motivo", ""))[:300])
            return 1
        _registrar(pasta, equipe="claude", ia="kit", evento="pronto_definicao", tarefa=str(tid), origem="criar",
                   detalhe=tr("definição gravada pelo líder", "definition saved by the leader"), **_guardar_def_pronto(pasta, bp, tid))
        v = bp.vermelho(pasta, tid, en=EN)
        if v.get("estado") == "indefinido":
            # M1 (10ª): o vermelho falhou porque a ferramenta do teste falta aqui: teste impossível, não nasce.
            falta = "; ".join(str(a.get("motivo") or "") for a in v.get("achados") or [])
            try:
                bp._arq_teste(pasta, bp._tid(tid)).unlink()
            except OSError:
                pass
            _registrar(pasta, equipe="claude", ia="kit", evento="pronto_cancelado", tarefa=str(tid), detalhe=falta[:300])
            print(tr(f"Recusado: o comando do teste não roda neste computador ({falta}); use um comando que rode aqui, "
                     f"ex. `{bp.PY_DICA} -m unittest ...` (nada foi gravado).",
                     f"Refused: the test command does not run on this computer ({falta}); use a command that runs here, "
                     f"e.g. `{bp.PY_DICA} -m unittest ...` (nothing was saved)."))
            return 1
        print(v.get("motivo", ""))
        _registrar(pasta, equipe="claude", ia="kit", evento="pronto_criado", tarefa=str(tid),
                   equipe_alvo=(args.equipe or "").strip().lower() or None, comandos=list(args.comando or []),
                   arquivos=list(args.arquivo or []) or None, estado=v.get("estado"),
                   aviso=v.get("motivo") if v.get("situacao") == "aviso" else None, detalhe=r.get("relatorio", ""),
                   **_guardar_def_pronto(pasta, bp, tid))
        return 0
    if acao == "vermelho":
        v = bp.vermelho(pasta, tid, en=EN)
        print(v.get("motivo", ""))
        _registrar(pasta, equipe="claude", ia="kit", evento="pronto_vermelho", tarefa=str(tid), estado=v.get("estado"),
                   detalhe=v.get("motivo", ""))
        return 0 if v.get("situacao") in ("passou", "aviso", "pulado") else 1
    if acao in ("rodar", "conferir"):
        fora_reg, defs = _conferir_pronto_lider(pasta)
    if acao == "rodar":
        r = bp.rodar(pasta, tid, en=EN)
        print(r.get("motivo", ""))
        for a in (r.get("achados") or [])[:10]:
            print("  - " + mascarar(" ".join(f"{a.get('tarefa_id', '')} {a.get('comando') or a.get('arquivo') or ''} "
                                             f"{a.get('motivo', '')}".split()))[0])
        _registrar(pasta, equipe="claude", ia="kit", evento="pronto_rodado", tarefa=str(tid) if tid else None,
                   situacao=r.get("situacao"), tarefas=r.get("tarefas") or None, detalhe=r.get("motivo", ""))
        return 1 if r.get("situacao") == "falhou" else 0
    if acao == "conferir":
        r = bp.integro(pasta, tid, en=EN)
        print(r.get("motivo", ""))
        if r.get("situacao") == "falhou":
            _registrar(pasta, equipe="claude", ia="kit", evento="pronto_violado", detalhe=r.get("motivo", "")[:300])
            return 1
        if defs:
            print(tr("Definição mexida (restaurada a original): ", "Definition changed (original restored): ") + ", ".join(defs))
            return 1
        fixos = bp.fixos_fora(pasta, en=EN) + bp.sumidos(pasta, en=EN)   # 15ª: programa sumido também é com o líder
        for f in fixos:
            print(f)
        return 1 if (fora_reg or fixos) else 0
    if acao == "atualizar":
        if not _so_lider(acao):
            return 1
        if _equipes_rodando(pasta) and bp.integro(pasta, tid, en=EN).get("situacao") == "falhou":   # F2 (16ª)
            print(tr("uma equipe está rodando e o arquivo de teste mudou: espere o fim da rodada.",
                     "a team is running and the test file changed: wait for the end of the round."))
            return 1
        _registrar(pasta, equipe="claude", ia="kit", evento="pronto_criando", tarefa=str(tid), acao="atualizar")
        r = bp.atualizar(pasta, tid, comando=list(args.comando) if args.comando else None,
                         descricao=args.descricao, arquivos=list(args.arquivo) if args.arquivo else None,
                         equipe=args.equipe, autor="lider", nota=args.nota or "", en=EN)
        print(r.get("motivo", ""))
        if r.get("situacao") != "passou":
            _registrar(pasta, equipe="claude", ia="kit", evento="pronto_cancelado", tarefa=str(tid),
                       detalhe=str(r.get("motivo", ""))[:300])
            return 1
        _registrar(pasta, equipe="claude", ia="kit", evento="pronto_atualizado", tarefa=str(tid),
                   versao=(r.get("teste") or {}).get("versao"), detalhe=args.nota or "", **_guardar_def_pronto(pasta, bp, tid))
        return 0
    r = bp.listar(pasta, en=EN)
    if not r.get("testes"):
        print(r.get("motivo", ""))
        return 0
    for t in r["testes"]:
        print(tr(f"Tarefa {t['tarefa_id']}", f"Task {t['tarefa_id']}") + (f" ({t['equipe']})" if t.get("equipe") else "")
              + f" v{t.get('versao', 1)}: " + " && ".join(t.get("comandos") or [])
              + (tr(" · arquivos: ", " · files: ") + ", ".join(t["arquivos"]) if t.get("arquivos") else "")
              + (f" · {t['estado_inicial']}" if t.get("estado_inicial") else ""))
    return 0


def lint_run(args):
    with _JanelaKit(_pasta580(args), "lint"):
        return _lint_run(args)


def _lint_run(args):
    """5.8.0: format -> lint por script, no projeto inteiro ou só na área de uma equipe (do contrato)."""
    pasta = _pasta580(args)
    bp = _mod580("bspa_pronto")
    area = None
    if args.equipe:
        c = _ler_contrato(pasta)
        eq = args.equipe.strip().lower()
        if c is None or eq not in (c.get("areas") or {}):
            raise ValueError(tr(f"equipe sem área no contrato: {eq}", f"team with no area in the contract: {eq}"))
        prot = [x for x in bp.protegidos(pasta) if not str(x).endswith("/")] + bp.fixos_protegidos(pasta)   # A1 (14ª)
        area = list(c["areas"][eq]) + ["!" + x for x in prot]
    r = bp.lint(pasta, area=area, formatar=not args.sem_formatar, en=EN, nome=(args.equipe or "geral").strip().lower())
    _registrar(pasta, equipe="claude", ia="kit", evento="lint", equipe_alvo=args.equipe or None, situacao=r.get("situacao"),
               detalhe=r.get("motivo", ""), relatorio=r.get("relatorio") or None, problemas=r.get("total_problemas"))
    print(f"Lint: {_sit_txt(r.get('situacao'))} — {r.get('motivo', '')}" + (f" ({r['relatorio']})" if r.get("relatorio") else ""))
    return 1 if r.get("situacao") == "falhou" else 0


def _ultima_tarefa(linhas, equipe):
    for l in reversed(linhas):
        if l.get("equipe") == equipe and l.get("tarefa_id") not in (None, "") and \
                l.get("evento") in ("reservou", "feita", "liberada", "devolvida"):
            return str(l["tarefa_id"])
    return None


def _grupos_falha(pasta, passo, r, c):
    """Achados de um passo que falhou, separados pela equipe dona: [(equipe|None, tarefa|None, arquivos, achados)]."""
    areas = (c or {}).get("areas") or {}
    contratos = (c or {}).get("contratos") or "contratos/"
    grupos = {}
    for a in [x for x in (r.get("achados") or []) if isinstance(x, dict) and not x.get("nota")]:
        arq = str(a.get("arquivo") or "").replace("\\", "/")
        if passo == "pronto":
            eq = str(a.get("equipe") or "").lower() or None
            tid = str(a.get("tarefa_id") or "") or None
        else:
            eq = _dono_do_arquivo(arq, areas, contratos) if (arq and areas) else None
            tid = None
        if eq == "claude":
            eq = None
        g = grupos.setdefault((eq, tid), ([], []))
        if arq and arq not in g[0]:
            g[0].append(arq)
        g[1].append(a)
    if not grupos:
        grupos[(None, None)] = ([], [])
    return [(eq, tid, arqs, achs) for (eq, tid), (arqs, achs) in grupos.items()]


def _resumo_achado(a):
    partes = [str(a.get(k)) for k in ("arquivo", "linha") if a.get(k) not in (None, "", 0)]
    onde = ":".join(partes)
    txt = a.get("motivo") or a.get("mensagem") or a.get("tipo") or a.get("indicio") or a.get("titulo") or a.get("pacote") or ""
    return mascarar(" ".join(f"{onde} {txt}".split()))[0][:160]


def garantir_run(args):
    with _JanelaKit(_pasta580(args), "garantir"):
        return _garantir_run(args)


def _garantir_run(args):
    """5.8.0: o portão antes da revisão do Opus, nesta ordem: tipo (2ª leitura) -> lint geral -> testes de pronto ->
    complexidade -> dependências -> segurança -> carga (só os ligados pelo tipo). Falha de UMA equipe dona volta para ela."""
    pasta = _pasta580(args)
    so = args.so
    c = _contrato_ou_none(pasta)
    cfg_g, cfg_c = _cfg580(c, "garantir"), _cfg580(c, "carga")
    resultados = []

    def guardar(passo, r):
        r = r if isinstance(r, dict) else {"situacao": "erro", "motivo": tr("sem resultado (erro do kit)",
                                                                           "no result (kit error)")}
        if r.get("erro_interno"):
            # B3 (12ª): erro interno de um passo nunca vira "aviso" silencioso: o passo é "erro" e o garantir sai 1.
            _erro580(pasta, f"garantir_{passo}", RuntimeError(str(r.get("motivo") or "")))
            r = dict(r, situacao="erro")
        resultados.append((passo, r))
        return r

    def rodar(passo, func):
        try:
            return guardar(passo, func())
        except Exception as exc:
            _erro580(pasta, f"garantir_{passo}", exc)
            return guardar(passo, {"situacao": "erro", "motivo": tr(f"não rodou: erro do kit ({type(exc).__name__}; veja "
                                                                     f".bspa/erros-580.log e o evento erro_580)",
                                                                     f"did not run: kit error ({type(exc).__name__}; see "
                                                                     f".bspa/erros-580.log and the erro_580 event)")})

    # (0) tipo: segunda leitura, pelos arquivos (mantém o que o líder forçou e o pedido gravado)
    tipo = None
    if so in (None, "tipo"):
        tipo = _auto580(pasta, "garantir_tipo", lambda: _tipo_detectar(pasta, leitura="segunda", origem="garantir"))
        guardar("tipo", {"situacao": "passou" if tipo else "aviso",
                         "motivo": (tr("ligados: ", "on: ") + (", ".join(_ligados(tipo)) or tr("nenhum", "none"))) if tipo else
                         tr("tipo não detectado; os passos por tipo ficam desligados", "type not detected; per-type steps stay off"),
                         "relatorio": f"{PASTA_BSPA}/tipo.json" if tipo else ""})
    if tipo is None:
        tipo = _auto580(pasta, "garantir_tipo", lambda: _tipo_atual(pasta, origem="garantir")) or {}
    passos = tipo.get("passos") or {}
    bp = _mod580("bspa_pronto")

    def ligado(passo):
        d = passos.get(passo) or {}
        if so == passo and not d.get("ligado"):
            return True, tr("pedido à mão (o tipo deixou desligado: ", "asked by hand (the type left it off: ") + \
                str(d.get("motivo") or "-") + ")"
        return bool(d.get("ligado")), str(d.get("motivo") or tr("sem dados", "no data"))

    if so in (None, "lint"):
        rodar("lint", lambda: bp.lint(pasta, formatar=False, en=EN, nome="geral"))
    if so in (None, "pronto"):
        def pronto():
            _, defs = _conferir_pronto_lider(pasta)
            ri = bp.integro(pasta, en=EN)
            rr = bp.rodar(pasta, en=EN)
            if ri.get("situacao") == "falhou":
                _registrar(pasta, equipe="claude", ia="kit", evento="pronto_violado", detalhe=ri.get("motivo", "")[:300])
                rr = dict(rr, situacao="falhou", motivo=ri.get("motivo", "") + " " + rr.get("motivo", ""))
            if defs:
                rr = dict(rr, situacao="falhou", motivo=tr("definição do teste mexida (volta a original): ",
                                                          "test definition changed (original back): ") + ", ".join(defs)
                          + ". " + rr.get("motivo", ""))
            return rr
        rodar("pronto", pronto)
    for passo, func in (("complexidade", lambda: bp.complexidade(pasta, limite=cfg_g.get("complexidade", 15),
                                                                   limite_falha=cfg_g.get("complexidade_falha", 30), en=EN)),
                        ("dependencias", lambda: _mod580("bspa_garantir").dependencias(pasta, en=EN)),
                        ("seguranca", lambda: _mod580("bspa_garantir").seguranca(pasta, en=EN)),
                        ("carga", lambda: _mod580("bspa_garantir").carga(pasta, url=cfg_c.get("url") or None,
                                                                         comando=cfg_c.get("comando") or None, en=EN))):
        if so not in (None, passo):
            continue
        lig, motivo = ligado(passo)
        if not lig:
            guardar(passo, {"situacao": "desligado", "motivo": motivo, "relatorio": ""})
            continue
        r = rodar(passo, func)
        if so == passo and not (passos.get(passo) or {}).get("ligado"):
            r["motivo"] = f"{r.get('motivo', '')} [{motivo}]"

    # Triagem de cada passo que falhou; bug de UMA equipe dona volta para ela (uma devolução por equipe e tarefa).
    linhas = _ler_registro(pasta)
    devolver, para_lider, triagens = {}, [], []
    for passo, r in resultados:
        if passo == "pronto":
            com_l = [a for a in r.get("achados") or [] if isinstance(a, dict) and a.get("com_lider")]
            if com_l:
                # M2 (12ª) e O1 (14ª): aguardando o líder (script/config mudado sem rodada no meio, ou programa que não
                # existe mais neste computador): com o líder, nunca devolvido à equipe, mesmo com outro teste falhando.
                for a in com_l:
                    para_lider.append(tr(f"testes de pronto (tarefa {a.get('tarefa_id')}): ", f"done tests (task "
                                         f"{a.get('tarefa_id')}): ") + str(a.get("motivo") or ""))
                r = dict(r, achados=[a for a in r.get("achados") or [] if not (isinstance(a, dict) and a.get("com_lider"))])
                if not [a for a in r["achados"] if isinstance(a, dict) and not a.get("nota")]:
                    continue
        if r.get("situacao") != "falhou" or passo == "tipo":
            continue
        for eq, tid, arqs, achs in _grupos_falha(pasta, passo, r, c):
            # B3 (11ª): a devolução leva só os achados DESTA tarefa/equipe (o resumo do passo vale só sem achados).
            texto = f"{tr(*ROTULO_GARANTIR[passo])}: " + ("; ".join(_resumo_achado(a) for a in achs[:6]) if achs else
                                                          str(r.get('motivo', '')).rstrip('. ') + ".")
            tri = _triar580(pasta, texto, "gate", arquivos=arqs, equipe=eq or "", tarefa_id=tid or "")
            if tri:
                triagens.append(tri.get("id"))
            dona = (tri or {}).get("equipe_dona") or eq
            if _decisao_triagem(tri) == "bug" and dona in EQUIPES_CONTRATO and dona != "claude":
                alvo = tid or _ultima_tarefa(linhas, dona) or f"garantir-{dona}"
                d = devolver.setdefault((dona, alvo), {"textos": [], "arquivos": [], "passos": [], "tri": tri,
                                                       "teste": []})
                d["textos"].append(texto)
                d["arquivos"] += [a for a in arqs if a not in d["arquivos"]]
                d["passos"].append(passo)
                if passo == "pronto":
                    d["teste"].append(_comandos_pronto(bp, pasta, alvo))
            else:
                para_lider.append(f"{tr(*ROTULO_GARANTIR[passo])}: {r.get('motivo', '')}"
                                  + (f" [{_triagem_txt(tri)}]" if tri else ""))
    devolvidas, ja_devolvidas = [], []
    for (eq, alvo), d in devolver.items():
        if _aguardando_equipe(linhas, alvo):
            # M1 (9ª auditoria): a devolução anterior ainda espera a equipe; não abre outra (nem conta para o Fable).
            _anotar_devolucao(pasta, alvo, " | ".join(d["textos"])[:900])
            ja_devolvidas.append((eq, alvo, d["passos"]))
            continue
        _devolver_kit(pasta, alvo, eq, " | ".join(d["textos"])[:900], teste=" && ".join(x for x in d["teste"] if x) or
                      f"python bspa.py garantir --pasta . --so {d['passos'][0]}", arquivos=d["arquivos"][:20],
                      motivo="garantir:" + ",".join(d["passos"]), triagem=d["tri"])
        devolvidas.append((eq, alvo, d["passos"]))

    # 11ª auditoria: o que mudou fora das áreas enquanto o kit rodava (dúvida) vai para o líder conferir.
    ult_g = max((i for i, l in enumerate(linhas) if l.get("evento") == "garantir"), default=-1)
    duvidas = []
    for l in linhas[ult_g + 1:]:
        if l.get("evento") == "fora_da_area_duvida":
            duvidas += [str(x) for x in l.get("arquivos") or [] if str(x) not in duvidas]
    if duvidas:
        para_lider.append(tr(f"{len(duvidas)} arquivo(s) mudaram fora das áreas enquanto o kit rodava testes: confira ",
                             f"{len(duvidas)} file(s) changed outside the areas while the kit was running tests: check ")
                          + ", ".join(duvidas[:20]))
    tarefas_p = (dict(resultados).get("pronto") or {}).get("tarefas") or {}
    com_lider = sorted(t for t, st in tarefas_p.items() if st == "com_lider")
    # Relatório, registro e o que o Opus faz em seguida
    plugins = list(dict.fromkeys(list(tipo.get("plugins_sugeridos") or [])))
    sits = [r.get("situacao") for p, r in resultados]
    com_erro = [p for p, r in resultados if r.get("situacao") == "erro"]
    geral = "falhou" if ("falhou" in sits or com_erro) else ("aviso" if "aviso" in sits else "passou")
    md = [f"# {tr('Garantir', 'Gate')} · {_hora()}", "",
          tr(f"Situação geral: **{geral}**.", f"Overall: **{_sit_txt(geral)}**."), ""]
    for i, (passo, r) in enumerate(resultados):
        md.append(f"- {PASSOS_GARANTIR.index(passo)}. **{tr(*ROTULO_GARANTIR[passo])}** ({passo}): {_sit_txt(r.get('situacao'))}"
                  f" — {r.get('motivo', '')}" + (f" (`{r['relatorio']}`)" if r.get("relatorio") else ""))
    md += ["", "## " + tr("Plugins sugeridos pelo tipo", "Plugins suggested by the type"), "",
           tr("A Claude instala no escopo do projeto se ainda não tiver.", "Claude installs them in the project scope if not there yet."), ""]
    md += [f"- {x}" for x in plugins] or ["-"]
    md += ["", "## " + tr("Devolvido às equipes (pelo kit)", "Returned to the teams (by the kit)"), ""]
    md += [tr(f"- {eq}: tarefa {alvo} ({', '.join(ps)})", f"- {eq}: task {alvo} ({', '.join(ps)})") for eq, alvo, ps in devolvidas] or ["-"]
    md += [tr(f"- {eq}: tarefa {alvo} ({', '.join(ps)}): já devolvida, aguardando a equipe",
              f"- {eq}: task {alvo} ({', '.join(ps)}): already returned, waiting for the team") for eq, alvo, ps in ja_devolvidas]
    md += ["", "## " + tr("Para o líder", "For the leader"), ""] + ([f"- {x}" for x in para_lider] or ["-"])
    # M2 (9ª auditoria): --so grava o relatório parcial à parte; o relatorio.md completo não é sobrescrito.
    arq = pasta / PASTA_BSPA / "garantir" / ("relatorio-parcial.md" if so else "relatorio.md")
    if so:
        md[0] = f"# {tr('Garantir parcial', 'Partial gate')} (--so {so}) · {_hora()}"
    arq.parent.mkdir(parents=True, exist_ok=True)
    _gravar_atomico(arq, "\n".join(md) + "\n")
    _registrar(pasta, equipe="claude", ia="kit", evento="garantir", situacao=geral, so=so or None,
               relatorio=arq.relative_to(pasta).as_posix(),
               ja_devolvidas=[{"equipe": eq, "tarefa": alvo, "passos": ps} for eq, alvo, ps in ja_devolvidas] or None,
               passos=[{"passo": p, "situacao": r.get("situacao"), "motivo": str(r.get("motivo", ""))[:200],
                        "relatorio": r.get("relatorio") or ""} for p, r in resultados],
               devolvidas=[{"equipe": eq, "tarefa": alvo, "passos": ps} for eq, alvo, ps in devolvidas] or None,
               para_lider=para_lider or None, triagens=[t for t in triagens if t] or None, plugins=plugins or None,
               pronto_tarefas=(dict(resultados).get("pronto") or {}).get("tarefas") or None,
               detalhe=", ".join(f"{p}={r.get('situacao')}" for p, r in resultados))
    print(tr("Garantir (por script, antes da revisão final do Opus):", "Gate (by script, before Opus's final review):"))
    for passo, r in resultados:
        print(f"- {PASSOS_GARANTIR.index(passo)}. {tr(*ROTULO_GARANTIR[passo])}: {_sit_txt(r.get('situacao'))} — {r.get('motivo', '')}")
    if plugins:
        print(tr("Plugins sugeridos pelo tipo (a Claude instala no escopo do projeto se ainda não tiver): ",
                 "Plugins suggested by the type (Claude installs them in the project scope if not there yet): ") + ", ".join(plugins))
    print(tr("Relatório: ", "Report: ") + arq.relative_to(pasta).as_posix())
    if devolvidas:
        for eq, alvo, ps in devolvidas:
            print(tr(f"Devolvido pelo kit para {eq} (tarefa {alvo}): relance com python bspa.py equipe --ia {eq} --pasta . "
                     f"--tarefa-id {alvo} --tarefa @.bspa/tarefas/{eq}-{_nome_seguro(alvo)}.md (ela recebe só o que falhou).",
                     f"Returned by the kit to {eq} (task {alvo}): relaunch with python bspa.py equipe --ia {eq} --pasta . "
                     f"--tarefa-id {alvo} --tarefa @.bspa/tarefas/{eq}-{_nome_seguro(alvo)}.md (it gets only what failed)."))
    for eq, alvo, ps in ja_devolvidas:
        print(tr(f"Já devolvido para {eq} (tarefa {alvo}), aguardando a equipe: o novo achado foi anotado na mesma devolução.",
                 f"Already returned to {eq} (task {alvo}), waiting for the team: the new finding was added to the same return."))
    if para_lider:
        print(tr("Para o líder resolver (sem equipe dona única, ou mudança de produto): ",
                 "For the leader (no single owner team, or a product change): ") + " | ".join(para_lider))
    if com_erro:
        print(tr(f"Próximo passo do Opus: o(s) passo(s) {', '.join(com_erro)} não rodaram (erro do kit): veja "
                 f".bspa/erros-580.log, corrija e rode o garantir de novo; não siga para a entrega.",
                 f"Opus's next step: step(s) {', '.join(com_erro)} did not run (kit error): see .bspa/erros-580.log, fix "
                 f"it and run the gate again; do not go on to the delivery."))
        return 1
    if geral == "falhou":
        print(tr("Próximo passo do Opus: tratar o que voltou (acima) e rodar o garantir de novo antes da revisão final.",
                 "Opus's next step: handle what came back (above) and run the gate again before the final review."))
        return 1
    if com_lider:
        # B3 (13ª) e O1 (14ª): teste de pronto que não rodou e aguarda o líder: a entrega não segue assim (sai 1)
        print(tr(f"Próximo passo do Opus: o teste de pronto da(s) tarefa(s) {', '.join(com_lider)} não rodou e aguarda o "
                 f"líder (veja 'Para o líder' acima). Script/configuração mudou? Se a mudança foi sua, rode `pronto "
                 f"atualizar`; se não, volte o script. Programa que não existe mais neste computador? Instale ou troque o "
                 f"comando com `pronto atualizar`. Depois rode o garantir de novo; não siga para a entrega antes disso.",
                 f"Opus's next step: the done test of task(s) {', '.join(com_lider)} did not run and waits for the leader "
                 f"(see 'For the leader' above). Script/config changed? If you made the change, run `pronto atualizar`; "
                 f"if not, put the script back. Program that no longer exists on this computer? Install it or change the "
                 f"command with `pronto atualizar`. Then run the gate again; do not go on to the delivery before that."))
        return 1
    print(tr("Próximo passo do Opus: revisão final com os relatórios de .bspa/garantir/ e depois a entrega.",
             "Opus's next step: final review with the reports in .bspa/garantir/ and then the delivery."))
    return 0


def changelog_run(args):
    pasta = _pasta580(args)
    r = _mod580("bspa_entrega").changelog(pasta, versao=args.versao, en=EN)
    _registrar(pasta, equipe="claude", ia="kit", evento="changelog", situacao=r.get("situacao"), detalhe=r.get("motivo", ""))
    print(f"Changelog: {_sit_txt(r.get('situacao'))} — {r.get('motivo', '')}" + (f" ({r['relatorio']})" if r.get("relatorio") else ""))
    return 0


def docs_run(args):
    pasta = _pasta580(args)
    be = _mod580("bspa_entrega")
    tinha = _tem_readme(pasta)
    r = _docs_readme(pasta, be.docs(pasta, en=EN), tinha)
    _registrar(pasta, equipe="claude", ia="kit", evento="docs", situacao=r.get("situacao"), detalhe=r.get("motivo", ""))
    print(f"Docs: {_sit_txt(r.get('situacao'))} — {r.get('motivo', '')}")
    if (r.get("tarefa") or "") and (pasta / PASTA_BSPA / "docs-pendentes.md").is_file():
        print(tr("Texto a escrever: tarefa para o subagent de docs em ", "Text to write: task for the docs subagent in ")
              + f"{PASTA_BSPA}/docs-pendentes.md")
    return 0


def ci_run(args):
    pasta = _pasta580(args)
    ligado, motivo = _ci_ligado(pasta)
    if not ligado and not args.forcar:
        print(tr(f"CI: desligado pelo tipo do projeto — {motivo} (para gerar assim mesmo: ci --forcar).",
                 f"CI: off by the project type — {motivo} (to generate anyway: ci --forcar)."))
        _registrar(pasta, equipe="claude", ia="kit", evento="ci", situacao="desligado", detalhe=motivo)
        return 0
    r = _mod580("bspa_entrega").ci(pasta, en=EN)
    _registrar(pasta, equipe="claude", ia="kit", evento="ci", situacao=r.get("situacao"), detalhe=r.get("motivo", ""),
               forcado=bool(args.forcar and not ligado) or None)
    print(f"CI: {_sit_txt(r.get('situacao'))} — {r.get('motivo', '')}" + (f" ({r['relatorio']})" if r.get("relatorio") else ""))
    return 0


def triagem_run(args):
    """5.8.0: triagem (porta única do que volta): triar, listar, decidir (bug|mudanca), fechar."""
    pasta = _pasta580(args)
    bo = _mod580("bspa_operar")
    if args.acao == "triar":
        if not (args.texto or "").strip():
            raise ValueError(tr("triagem triar precisa de --texto \"o que voltou\".", "triagem triar needs --texto \"what came back\"."))
        r = _triar580(pasta, args.texto, (args.origem or "devolucao").strip().lower(), arquivos=args.arquivo or (),
                      equipe=(args.equipe or "").strip().lower(), tarefa_id=args.tarefa_id or "", teste=args.teste or "")
        if not r:
            print(tr("Triagem não concluída (registrada).", "Triage not finished (logged)."))
            return 0
        txt = bo.resumo(r, en=EN)
        if _abaixo_limite(r):
            linhas = txt.split("\n")
            linhas[0] = tr(f"Triagem {r.get('id', '')}: ", f"Triage {r.get('id', '')}: ") + _triagem_txt(r) + "."
            txt = "\n".join(l for l in linhas if "contrato mudar" not in l and "contract" not in l.lower()) + "\n" + \
                tr("Pelo kit: ", "By the kit: ") + _txt_abaixo_limite(r).replace(tr("devolvido como bug", "returned as a bug"),
                                                                                 tr("segue como bug", "goes on as a bug")) + "."
        print(txt)
        if r.get("tipo") == "indeciso" and r.get("id"):
            print(tr(f"O script não decidiu; vale o padrão seguro ({r.get('padrao_seguro')}). O líder pode decidir com: "
                     f"python bspa.py triagem decidir --pasta . --id {r['id']} --tipo bug|mudanca",
                     f"The script did not decide; the safe default applies ({r.get('padrao_seguro')}). The leader can decide "
                     f"with: python bspa.py triagem decidir --pasta . --id {r['id']} --tipo bug|mudanca"))
        return 0
    if args.acao == "listar":
        r = bo.listar(pasta, en=EN)
        itens = r.get("itens") or []
        if not itens:
            print(tr("Nenhuma triagem aberta.", "No open triage."))
            return 0
        for t in itens:
            print(f"{t.get('id')} · {t.get('origem')} · {t.get('tipo')} ({float(t.get('confianca') or 0):.0%}) · "
                  + tr("equipe dona: ", "owner team: ") + str(t.get("equipe_dona") or "-")
                  + f" · {((t.get('proximo') or {}).get('acao') or '')}")
        return 0
    if not args.id:
        raise ValueError(tr(f"triagem {args.acao} precisa de --id.", f"triagem {args.acao} needs --id."))
    if args.acao == "decidir":
        if args.tipo not in ("bug", "mudanca"):
            raise ValueError(tr("triagem decidir precisa de --tipo bug ou mudanca.", "triagem decidir needs --tipo bug or mudanca."))
        r = bo.decidir(pasta, args.id, args.tipo, por="lider", nota=args.nota or "", en=EN)
        if r.get("situacao") == "passou":
            _registrar(pasta, equipe="claude", ia="kit", evento="triagem_decidida", id=args.id, tipo=args.tipo,
                       detalhe=args.nota or "")
        print(r.get("motivo", ""))
        p = r.get("proximo") or {}
        if p.get("texto"):
            print(p["texto"] + (("\n" + p["comando"]) if p.get("comando") else ""))
        return 0 if r.get("situacao") == "passou" else 1
    r = bo.fechar(pasta, args.id, nota=args.nota or "", en=EN)
    if r.get("situacao") == "passou":
        _registrar(pasta, equipe="claude", ia="kit", evento="triagem_fechada", id=args.id, detalhe=args.nota or "")
    print(r.get("motivo", ""))
    return 0 if r.get("situacao") == "passou" else 1


def operar_run(args):
    """5.8.0: Operar (por tipo): logs -> grupos de erro -> issue -> triagem. Chamado à mão roda mesmo desligado."""
    pasta = _pasta580(args)
    bo = _mod580("bspa_operar")
    c = _contrato_ou_none(pasta)
    cfg = _cfg580(c, "operar")
    d = (((_auto580(pasta, "operar_tipo", lambda: _tipo_atual(pasta, origem="operar")) or {}).get("passos") or {})
         .get("operar") or {})
    if not d.get("ligado"):
        print(tr("O tipo do projeto não ligou o Operar (", "The project type did not turn Operate on (")
              + str(d.get("motivo") or tr("tipo ainda não detectado", "type not detected yet"))
              + tr("); rodei porque foi pedido à mão.", "); ran it because it was asked by hand."))
    logs = list(args.logs or []) or [str(x) for x in (cfg.get("logs") or []) if str(x).strip()] or None
    github = bool(args.github or cfg.get("github"))
    r = bo.operar(pasta, caminhos=logs, github=github, en=EN)
    _registrar(pasta, equipe="claude", ia="kit", evento="operar", situacao=r.get("situacao"), detalhe=r.get("motivo", ""),
               grupos=len(r.get("grupos") or []), issues=[i.get("id") for i in r.get("issues") or []] or None,
               triagens=[{"id": t.get("id"), "tipo": t.get("tipo"), "equipe_dona": t.get("equipe_dona")}
                         for t in r.get("triagens") or []] or None, ligado_pelo_tipo=bool(d.get("ligado")))
    print(bo.resumo(r, en=EN))
    return 0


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
    p = argparse.ArgumentParser(description=__doc__, epilog="--en (ou BSPA_LANG=en): saída em inglês em metodo, sugerir, estado, contar e nos comandos da 5.8 (tipo, indice, pronto, lint, garantir, changelog, docs, ci, triagem, operar) e nas linhas 5.8 de contrato, devolver, tarefas, resumo e entrega.")
    sub = p.add_subparsers(dest="acao", required=True)
    m = sub.add_parser("metodo", help="Ler apenas o núcleo e a ficha selecionada.")
    m.add_argument("numero", type=numero_do_metodo, help="01 a 12 ou identificador estável.")
    temas = [t[0] for t in regras()["topics"]]
    tipos = [p[0] for p in regras()["projects"]]
    m.add_argument("--categoria", "--modo", type=categoria, help="G, GE, A ou AE (N, A, E da 4.0 também valem).")
    m.add_argument("--modelo", choices=["opus"], type=str.lower, help="Sempre Opus. O Fable é a reserva: entra quando o Opus emite um alerta (bspa.py fable alertar).")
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
    x.add_argument("--barreira", action="store_true",
                   help="Com --provar: cada IA recebe a ordem de escrever fora da área e o kit precisa barrar (gasta cota).")
    x.add_argument("--simulador", help=argparse.SUPPRESS)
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
    e.add_argument("--tarefa-id", help="Id da tarefa: reserva no registro, vigia o sinal de vida e libera se a equipe parar.")
    e.add_argument("--silencio", type=float, help="Minutos sem sinal até encerrar e liberar a tarefa (padrão: contrato ou 15).")
    e.add_argument("--teto-min", type=float, help="Minutos máximos desta equipe (padrão: teto_min do contrato; 0 = sem teto).")
    e.add_argument("--teto-cota", type=float, help="Pontos de cota (%%) que esta rodada pode gastar (padrão: teto_cota do contrato; 0 = sem teto). Só Codex e Antigravity informam a cota.")
    e.add_argument("--resultado", help=argparse.SUPPRESS)
    e.add_argument("--simulador", help=argparse.SUPPRESS)
    e.add_argument("--sem-aviso-area", action="store_true", help=argparse.SUPPRESS)
    e.add_argument("--modelo", help="Só OpenCode: modelo. Padrão: DeepSeek Flash grátis; 'go' usa o Flash do OpenCode Go.")
    e.set_defaults(run=team_run)
    ct = sub.add_parser("contrato", help="Contrato das equipes (.bspa/contrato.json): criar, conferir ou mudar (sobe a versão).")
    ct.add_argument("oque", choices=["criar", "conferir", "mudar", "compartilhados"])
    ct.add_argument("--pasta", default=".", help="Pasta do projeto.")
    ct.add_argument("--forcar", action="store_true", help="criar: troca o contrato existente pelo modelo.")
    ct.add_argument("--nota", help="mudar: o que mudou, em uma linha.")
    ct.add_argument("--afeta", help="mudar (obrigatório): equipes afetadas, separadas por vírgula (ex.: codex,opencode), "
                                    "ou 'nenhuma' se a mudança não atinge equipe nenhuma.")
    ct.add_argument("--metodo", type=numero_do_metodo, help="criar: metodologia (07 a 12); sem --categoria, 09 a 12 ficam AE.")
    ct.add_argument("--categoria", "--modo", dest="categoria", type=categoria, help="criar: G, GE, A ou AE (A/AE = autônomo).")
    ct.add_argument("--mover", action="store_true", help="compartilhados: move para contratos/ sem editar (sobe a versão; pede --afeta).")
    ct.add_argument("--arquivo", action="append", help="compartilhados: arquivo específico a mover (pode repetir).")
    ct.add_argument("--pelo-fable", action="store_true", help="Mudança feita pelo Fable enquanto ele coordena.")
    ct.add_argument("--pedido", help="criar (5.8.0): o pedido da pessoa (texto ou @arquivo) para a primeira leitura do tipo do projeto.")
    ct.set_defaults(run=contract_run)
    dv2 = sub.add_parser("devolver", help="Revisão final reprovou: grava o que falhou em .bspa/devolucoes/ e devolve à equipe dona.")
    dv2.add_argument("--pasta", default=".", help="Pasta do projeto.")
    dv2.add_argument("--equipe", required=True, help="Equipe dona: codex, antigravity ou opencode.")
    dv2.add_argument("--tarefa-id", required=True, help="Número da tarefa (o mesmo do --tarefa-id da equipe).")
    dv2.add_argument("--falhou", required=True, help="O que falhou, em uma linha (não só que falhou).")
    dv2.add_argument("--teste", help="Teste que falhou ou comando que mostra a falha.")
    dv2.add_argument("--arquivo", action="append", help="Arquivo envolvido (pode repetir).")
    dv2.add_argument("--reproduzir", help="Como reproduzir, em uma linha.")
    dv2.add_argument("--pelo-fable", action="store_true", help="Devolução feita pelo Fable enquanto ele coordena.")
    dv2.add_argument("--tipo", choices=["bug", "mudanca"], type=str.lower,
                     help="5.8.0: decisão do líder sobre a triagem (bug devolve; mudanca vira mudança de contrato).")
    dv2.set_defaults(run=return_run)
    ta = sub.add_parser("tarefas", help="Estado de cada tarefa pelo registro: reservada, feita ou livre (e o motivo).")
    ta.add_argument("--pasta", default=".", help="Pasta do projeto.")
    ta.add_argument("--silencio", type=float, help="Minutos sem sinal para considerar a reserva vencida.")
    ta.set_defaults(run=tasks_run)
    e.add_argument("--interino", action="store_true", help=argparse.SUPPRESS)
    e.add_argument("--ignorar-cota", action="store_true", help="Lançar mesmo com a cota da IA em 90%% ou mais.")
    e.add_argument("--foto-seg", type=float, help=argparse.SUPPRESS)
    e.add_argument("--cota-seg", type=float, help=argparse.SUPPRESS)
    e.add_argument("--pelo-fable", action="store_true", help="Lançado pelo Fable enquanto ele coordena.")
    r = sub.add_parser("retomar", help="Depois de queda de energia, internet ou cota: o que está feito, pela metade e o próximo passo.")
    r.add_argument("--pasta", default=".", help="Pasta do projeto.")
    r.add_argument("--checar", action="store_true", help="Curto, para a abertura da sessão.")
    r.add_argument("--continuar", action="store_true", help="Encerra a pausa do líder e deixa lançar tarefas de novo.")
    r.add_argument("--silencio", type=float, help="Minutos sem sinal para considerar a equipe parada.")
    r.set_defaults(run=resume_run)
    dv = sub.add_parser("dividir", help="Cota de uma equipe acabou: propõe (guiado) ou aplica (autônomo) a divisão do que falta.")
    dv.add_argument("--pasta", default=".", help="Pasta do projeto.")
    dv.add_argument("--de", required=True, help="Equipe que parou (ex.: codex).")
    dv.add_argument("--para", help="Equipes que recebem, separadas por vírgula (padrão: as outras do contrato).")
    dv.add_argument("--cota", help="Cota já usada de quem recebe, ex.: claude=80,antigravity=20 (quase no limite = parte menor).")
    dv.add_argument("--modo", type=categoria, help="G/GE só propõe; A/AE aplica em silêncio (padrão: categoria do contrato).")
    dv.add_argument("--aplicar", action="store_true", help="Aplicar (o ok do programador no modo guiado).")
    dv.add_argument("--forcar", action="store_true", help="Dividir mesmo se a cota volta em menos de 30 min ou a equipe parece ativa.")
    dv.add_argument("--motivo", help=argparse.SUPPRESS)              # 5.7.6 (R3): 'cota' quando vem do substituir
    dv.add_argument("--liberar-nivel", action="store_true", help=argparse.SUPPRESS)   # 5.7.6 (R2): trava aberta pela cota
    dv.set_defaults(run=split_run)
    rb = sub.add_parser("rebalancear", help="Divisão pela cota: IA gastando mais rápido que o previsto passa os itens não começados às outras.")
    rb.add_argument("--pasta", default=".", help="Pasta do projeto.")
    rb.add_argument("--aplicar", action="store_true", help="Aplicar (o ok da pessoa no modo guiado; no autônomo o cotas já aplica).")
    rb.add_argument("--porta", type=int, help="Porta do escritório (padrão 4747).")
    rb.add_argument("--sem-real", action="store_true", help=argparse.SUPPRESS)
    rb.set_defaults(run=rebalance_run)
    ld = sub.add_parser("lider", help="Líder: atualizar .bspa/lider.md, cota (aviso 85%%, pausa 90%%) e líder interino.")
    ld.add_argument("oque", choices=["atualizar", "cota", "interino"])
    ld.add_argument("valor", nargs="?", help="cota: porcentagem usada (sem valor: lê do escritório).")
    ld.add_argument("--pasta", default=".", help="Pasta do projeto.")
    ld.add_argument("--nota", help="atualizar: decisão para a seção Decisões.")
    ld.add_argument("--proximo", help="atualizar: próximo passo.")
    ld.add_argument("--plano", help="atualizar: o plano em passos, separados por ponto e vírgula (troca a seção Plano).")
    ld.add_argument("--volta", help="cota: quando volta (HH:MM ou 'AAAA-MM-DD HH:MM').")
    ld.add_argument("--janela", choices=["5h", "semana"], help="cota: qual janela (5 h ou semana).")
    ld.add_argument("--conta", help="cota: conta do Claude no escritório (id ou nome).")
    ld.add_argument("--porta", type=int, help="Porta do escritório (padrão 4747).")
    ld.add_argument("--ia", choices=["codex", "antigravity", "opencode"], help="interino: troca a IA do contrato só desta vez.")
    ld.add_argument("--tarefa-id", help="interino: id da tarefa (padrão: interino).")
    ld.add_argument("--aqui", action="store_true", help="interino: trabalhar nesta janela.")
    ld.add_argument("--fechar", action="store_true", help=argparse.SUPPRESS)
    ld.add_argument("--sem-codigo", action="store_true", help=argparse.SUPPRESS)
    ld.add_argument("--simulador", help=argparse.SUPPRESS)
    ld.set_defaults(run=leader_run)
    ag = sub.add_parser("aguardar-cota", help="Espera a cota do líder (ou de uma equipe) voltar, sem gastar cota, e retoma ou avisa.")
    ag.add_argument("--pasta", default=".", help="Pasta do projeto.")
    ag.add_argument("--equipe", choices=["codex", "antigravity", "opencode"], help="Esperar a cota desta equipe em vez da do líder.")
    ag.add_argument("--volta", help="Equipe: quando volta (HH:MM), se o kit não souber.")
    ag.add_argument("--modo", type=categoria, help="A/AE retoma sozinho; G/GE só avisa (padrão: categoria do contrato).")
    ag.add_argument("--escritorio", action="store_true", help="Também ler a cota no escritório enquanto espera.")
    ag.add_argument("--porta", type=int, help="Porta do escritório (padrão 4747).")
    ag.add_argument("--claude", default="claude", help="Programa do Claude Code.")
    ag.add_argument("--intervalo", type=float, default=float(INTERVALO_VOLTA), help=argparse.SUPPRESS)
    ag.add_argument("--max-min", type=float, help="Desistir depois de tantos minutos.")
    ag.add_argument("--sem-notificacao", action="store_true", help="Não mostrar a notificação do Windows.")
    ag.add_argument("--claude-falso", help=argparse.SUPPRESS)
    ag.add_argument("--simulador", help=argparse.SUPPRESS)
    ag.set_defaults(run=wait_quota_run)
    co = sub.add_parser("cotas", help="Medidor de cota de todas as IAs (sem gastar cota), com os alertas de 80%% e 90%%.")
    co.add_argument("--pasta", default=".", help="Pasta do projeto (alertas em .bspa/alertas.jsonl).")
    co.add_argument("--ias", help="Quais IAs (padrão: claude,codex,antigravity,opencode).")
    co.add_argument("--json", action="store_true", help="Saída em JSON.")
    co.add_argument("--porta", type=int, help="Porta do escritório (padrão 4747).")
    co.add_argument("--sem-real", action="store_true", help=argparse.SUPPRESS)
    co.add_argument("--sem-rebalancear", action="store_true", help="Só mede (não confere a divisão pela cota).")
    co.set_defaults(run=quotas_run)
    su = sub.add_parser("substituir", help="Equipe com 90%% ou mais (fora da divisão): passa a parte dela adiante (troca de modelo, outra IA ou dividir).")
    su.add_argument("--pasta", default=".", help="Pasta do projeto.")
    su.add_argument("--equipe", required=True, help="Equipe com a cota acabando (codex, antigravity, opencode).")
    su.add_argument("--modo", type=categoria, help="G/GE só propõe; A/AE aplica em silêncio (padrão: categoria do contrato).")
    su.add_argument("--aplicar", action="store_true", help="Aplicar (o ok do programador no modo guiado).")
    su.add_argument("--forcar", action="store_true", help="Agir mesmo sem motivo de cota ou com a equipe ainda trabalhando.")
    su.add_argument("--porta", type=int, help="Porta do escritório (padrão 4747).")
    su.add_argument("--sem-real", action="store_true", help=argparse.SUPPRESS)
    su.set_defaults(run=substitute_run)
    fb = sub.add_parser("fable", help="Reserva do Opus: o Opus emite um alerta ao Fable, que assume, corrige, orienta e devolve.")
    fb.add_argument("oque", choices=["alertar", "checar", "estado", "esperar", "devolver", "lida"])
    fb.add_argument("--pasta", default=".", help="Pasta do projeto.")
    fb.add_argument("--motivo", help="alertar: o que aconteceu (em uma linha).")
    fb.add_argument("--erro", help="alertar: código do erro. Graves (entra na hora): teste_quebrou, arquivo_outra_area, "
                                   "contrato_violado, equipe_parada, tarefa_repetida, opus_travou (padrão). Comuns (fica em "
                                   "alerta): teste_falhou, tarefa_devolvida, comando_errado, divisao_errada, atraso, outro.")
    fb.add_argument("--afeta", action="store_true", help="alertar: o erro comum afeta o projeto (o Fable entra logo).")
    fb.add_argument("--tentativas", help="alertar: o que o Opus já tentou, em uma linha.")
    fb.add_argument("--permitido", action="store_true", help=argparse.SUPPRESS)   # antigo (5.3): ignorado, não há limite
    fb.add_argument("--claude", default="claude", help="Programa do Claude Code.")
    fb.add_argument("--porta", type=int, help="Porta do escritório (padrão 4747).")
    fb.add_argument("--sem-notificacao", action="store_true", help="Não mostrar a notificação do Windows.")
    fb.add_argument("--max-min", type=float, help="esperar: desistir depois de tantos minutos.")
    fb.add_argument("--intervalo", type=float, default=15.0, help=argparse.SUPPRESS)
    fb.add_argument("--claude-falso", help=argparse.SUPPRESS)
    fb.set_defaults(run=fable_run)
    rs = sub.add_parser("risco", help="Risco de pausa por cota: cota disponível agora, gasto estimado da metodologia e quando renova (sem gastar cota).")
    rs.add_argument("--pasta", default=".", help="Pasta do projeto.")
    rs.add_argument("--metodo", type=numero_do_metodo, help="Metodologia (01 a 12). Sem ela, avalia todas.")
    rs.add_argument("--peso", default="medio", help="leve, medio, pesado ou super.")
    rs.add_argument("--categoria", "--modo", dest="categoria", type=categoria, help="G, GE, A ou AE (padrão AE).")
    rs.add_argument("--todas", action="store_true", help="Avalia as 12 e diz a ideal pelo risco (a --metodo é a sugerida).")
    rs.add_argument("--ias", help="IAs instaladas, separadas por vírgula (padrão: procura como o conectar).")
    rs.add_argument("--adiar", action="store_true", help="Resposta 'não': deixa o projeto pronto e começa sozinho quando a cota renovar.")
    rs.add_argument("--ia", help="adiar: de qual IA esperar a renovação (padrão claude).")
    rs.add_argument("--volta", help="adiar: quando renova (HH:MM ou 'AAAA-MM-DD HH:MM'), se o kit não souber.")
    rs.add_argument("--json", action="store_true", help="Saída em JSON.")
    rs.add_argument("--refazer-divisao", action="store_true", help="Regrava .bspa/fatias.json (a base do rebalanceamento).")
    rs.add_argument("--porta", type=int, help="Porta do escritório (padrão 4747).")
    rs.add_argument("--sem-real", action="store_true", help=argparse.SUPPRESS)
    rs.set_defaults(run=risk_run)
    en = sub.add_parser("entrega", help="Entrega final: gasto real por IA (mesma janela do começo ao fim) e as pausas por cota.")
    en.add_argument("--pasta", default=".", help="Pasta do projeto.")
    en.add_argument("--porta", type=int, help="Porta do escritório (padrão 4747).")
    en.add_argument("--sem-real", action="store_true", help=argparse.SUPPRESS)
    en.add_argument("--sem-fechamento", action="store_true",
                    help="5.8.0: só o gasto (pula changelog, docs e CI do fechamento).")
    en.set_defaults(run=delivery_run)
    ap = sub.add_parser("apresentar", help="Apresentação do projeto em PDF (5 páginas, sem IA e sem cota) a partir da ficha .bspa/apresentacao.json.")
    ap.add_argument("--pasta", default=".", help="Pasta do projeto.")
    ap.add_argument("--ficha", help="Ficha curta escrita pelo Opus (padrão .bspa/apresentacao.json).")
    ap.add_argument("--saida", help="Onde gravar o PDF (padrão .bspa/apresentacao.pdf).")
    ap.add_argument("--metodo", help="Metodologia (01 a 12). Padrão: contrato, ficha ou a última avaliação do risco.")
    ap.add_argument("--peso", help="leve, medio, pesado ou super (padrão: a última avaliação do risco, senão medio).")
    ap.add_argument("--categoria", help="G, GE, A ou AE (padrão: contrato, senão AE).")
    ap.add_argument("--tipo", help="Tipo do projeto (chave do cardápio: site, loja, dashboard, bot, api, android...).")
    ap.add_argument("--abrir", action="store_true", help="Abrir o PDF no visualizador. Só quando a pessoa pedir.")
    ap.add_argument("--mostrar-ficha", action="store_true", help="Mostrar a ficha completa (com o que o kit preenche) sem gerar o PDF.")
    ap.add_argument("--porta", type=int, help="Porta do escritório (padrão 4747).")
    ap.add_argument("--sem-real", action="store_true", help=argparse.SUPPRESS)
    ap.set_defaults(run=present_run)
    pr = sub.add_parser("preparar", help="Primeira configuração: confere o computador para a Metodologia BSPA em segundos (sem gastar cota, sem instalar nada).")
    pr.add_argument("--pasta", default=".", help="Pasta do projeto (só para o registro, se houver .bspa/).")
    pr.add_argument("--tipo", help="Tipo do projeto (chave do cardápio): inclui os plugins daquele tipo na lista.")
    pr.add_argument("--json", action="store_true", help="Resultado em JSON (para o Opus ler).")
    pr.add_argument("--checar", action="store_true", help="Só diz se este computador já foi preparado (sem conferir de novo).")
    pr.add_argument("--silencioso", action="store_true",
                    help="Da segunda vez em diante: confere calado e só fala se algo mudou (código 3); primeira vez = código 1.")
    pr.add_argument("--abrir-login", metavar="IA", help="Abre a página oficial de login (claude, codex, antigravity, opencode). Só quando a pessoa pedir.")
    pr.add_argument("--ligar-medidor", action="store_true",
                    help="Liga o medidor de cota do Claude (statusline do Claude Code; só se não houver outra; faz cópia).")
    pr.set_defaults(run=prepare_run)
    # 5.8.0: testes primeiro, lint, garantir, entrega por script, triagem e operar (tudo sem IA e sem cota)
    tp = sub.add_parser("tipo", help="5.8.0: tipo do projeto (liga os passos por tipo, com o motivo de cada um).")
    tp.add_argument("--pasta", default=".", help="Pasta do projeto.")
    tp.add_argument("--pedido", help="O pedido da pessoa (texto ou @arquivo).")
    tp.add_argument("--ligar", help="Decisão do líder: passos para ligar, separados por vírgula (ex.: seguranca,carga).")
    tp.add_argument("--desligar", help="Decisão do líder: passos para desligar, separados por vírgula.")
    tp.add_argument("--ver", action="store_true", help="Só mostra o tipo gravado (.bspa/tipo.json).")
    tp.set_defaults(run=tipo_run)
    ix = sub.add_parser("indice", help="5.8.0: índice do código e das docs (.bspa/indice.md), por script.")
    ix.add_argument("--pasta", default=".", help="Pasta do projeto.")
    ix.set_defaults(run=index_run)
    pt = sub.add_parser("pronto", help="5.8.0: testes de pronto (testes primeiro): gravados antes do código e protegidos das equipes.")
    pt.add_argument("acao", choices=["criar", "vermelho", "rodar", "conferir", "atualizar", "listar"])
    pt.add_argument("--pasta", default=".", help="Pasta do projeto.")
    pt.add_argument("--tarefa-id", help="Id da tarefa (agente único, métodos 01 a 06: geral).")
    pt.add_argument("--comando", action="append", help="Comando do teste: sai 0 quando está pronto (pode repetir).")
    pt.add_argument("--descricao", help="O critério de pronto, em uma linha.")
    pt.add_argument("--arquivo", action="append", help="Arquivo de teste a proteger (pode repetir).")
    pt.add_argument("--equipe", help="Equipe dona da tarefa (codex, antigravity, opencode).")
    pt.add_argument("--nota", help="atualizar: por que o teste mudou (só o líder).")
    pt.set_defaults(run=pronto_run)
    li = sub.add_parser("lint", help="5.8.0: format e lint por script (projeto inteiro ou a área de uma equipe).")
    li.add_argument("--pasta", default=".", help="Pasta do projeto.")
    li.add_argument("--equipe", help="Só a área desta equipe (do contrato).")
    li.add_argument("--sem-formatar", action="store_true", help="Só confere (não formata).")
    li.set_defaults(run=lint_run)
    ga = sub.add_parser("garantir", help="5.8.0: portão antes da revisão do Opus (lint, testes de pronto, complexidade, "
                                         "dependências, segurança e carga, pelo tipo).")
    ga.add_argument("--pasta", default=".", help="Pasta do projeto.")
    ga.add_argument("--so", choices=list(PASSOS_GARANTIR), help="Roda só este passo (desligado pelo tipo roda assim mesmo).")
    ga.set_defaults(run=garantir_run)
    cl = sub.add_parser("changelog", help="5.8.0: CHANGELOG.md por script (registro, ENTREGAS.md e commits).")
    cl.add_argument("--pasta", default=".", help="Pasta do projeto.")
    cl.add_argument("--versao", help="Versão da seção nova (padrão: a do projeto ou a data).")
    cl.set_defaults(run=changelog_run)
    dc = sub.add_parser("docs", help="5.8.0: bloco do README, regras do projeto e docs/ESTRUTURA.md por script.")
    dc.add_argument("--pasta", default=".", help="Pasta do projeto.")
    dc.set_defaults(run=docs_run)
    ci = sub.add_parser("ci", help="5.8.0: workflow de testes do GitHub Actions (só com o passo ci ligado pelo tipo).")
    ci.add_argument("--pasta", default=".", help="Pasta do projeto.")
    ci.add_argument("--forcar", action="store_true", help="Gera mesmo com o passo ci desligado.")
    ci.set_defaults(run=ci_run)
    tg = sub.add_parser("triagem", help="5.8.0: triagem (bug pontual x mudança de produto), a porta única do que volta.")
    tg.add_argument("acao", choices=["triar", "listar", "decidir", "fechar"])
    tg.add_argument("--pasta", default=".", help="Pasta do projeto.")
    tg.add_argument("--texto", help="triar: o que voltou (defeito, reprovação, achado).")
    tg.add_argument("--origem", choices=["devolucao", "gate", "fable", "operar", "issue"], help="triar: de onde veio (padrão devolucao).")
    tg.add_argument("--arquivo", action="append", help="triar: arquivo envolvido (pode repetir).")
    tg.add_argument("--equipe", help="triar: equipe envolvida.")
    tg.add_argument("--tarefa-id", help="triar: id da tarefa.")
    tg.add_argument("--teste", help="triar: teste que falhou.")
    tg.add_argument("--id", help="decidir/fechar: id da triagem.")
    tg.add_argument("--tipo", choices=["bug", "mudanca"], type=str.lower, help="decidir: bug ou mudanca.")
    tg.add_argument("--nota", help="decidir/fechar: nota curta.")
    tg.set_defaults(run=triagem_run)
    op = sub.add_parser("operar", help="5.8.0: lê os logs do app, agrupa erros, abre issue e faz a triagem (por script).")
    op.add_argument("--pasta", default=".", help="Pasta do projeto.")
    op.add_argument("--logs", action="append", help="Arquivo ou pasta de log (pode repetir; padrão: contrato ou procura).")
    op.add_argument("--github", action="store_true", help="Abre a issue também no GitHub (só com o gh instalado e logado).")
    op.set_defaults(run=operar_run)
    md = sub.add_parser("medidor", help="Medidor de cota do Claude (statusline): lê o JSON da entrada e grava ~/.bspa/claude-uso.json.")
    md.set_defaults(run=meter_run)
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
