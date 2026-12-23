#!/usr/bin/env python3
"""BSPA 5.8.0 (M5): triagem automática (item 5) e Operar (item 11). Só biblioteca padrão, sem IA, sem cota.
Triagem: porta única de tudo o que volta (gate, devolução do Opus, achado do Fable, issue do Operar); separa
"bug pontual" (volta para a equipe dona) de "mudança de produto" (vira mudança de contrato com o líder).
Operar: lê os logs do app (só o que é novo), agrupa erros iguais, levanta hipótese por script e abre issue.
Funções públicas nunca levantam exceção: devolvem {"situacao", "motivo", "achados", "relatorio", ...}."""
from __future__ import annotations

import datetime
import fnmatch
import hashlib
import json
import itertools
import os
import re
import shutil
import subprocess
import sys
import time
import uuid
from pathlib import Path

PASTA_BSPA = ".bspa"
LIDER = "claude"
PULAR = {".git", "node_modules", ".venv", "venv", "__pycache__", "dist", "build", ".bspa"}
LIMIAR = 2.0            # diferença mínima de pontos entre bug e mudança para decidir sem perguntar
MAX_BYTES_LEITURA = 8 * 1024 * 1024   # log enorme: lê só o fim (do fim para trás)
CRIAR = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def _t(pt, en, en_flag=False):
    return en if en_flag else pt


# ---- máscara de segredo: mesmas regras do bspa.mascarar (cópia local para o módulo não importar o kit inteiro)
_CHAVE = (r"authorization|cookie|set-cookie|senha|password|passwd|pwd|secret|client[_-]?secret|"
          r"access[_-]?token|refresh[_-]?token|token|api[_-]?key|chave[_-]?api|private[_-]?key")
CHAVE_VALOR = re.compile(r"(?i)\b(" + _CHAVE + r")\b(\s*[\x22\x27]?\s*[=:]\s*[\x22\x27]?)([^\s\x22\x27,;&]+)")
CABECALHO = re.compile(r"(?i)\b(bearer|basic)\s+([A-Za-z0-9._~+/=-]{8,})")
PREFIXOS = re.compile(r"(?:sk-|sk_live_|gh[pousr]_|github_pat_|xox[bpa]-|AIza)[A-Za-z0-9_-]{8,}")
URL_SENHA = re.compile(r"(://)[^ /:@]+:[^ /@]+@")
PRIV = re.compile(r"-----BEGIN (?:[A-Z0-9 ]+ )?PRIVATE KEY-----.*?(?:-----END (?:[A-Z0-9 ]+ )?PRIVATE KEY-----|$)", re.S)
OCULTO = "[oculto]"
ERROR = re.compile(r"\b(?:error(?:s)?|erro(?:s)?|fail(?:s|ed|ure|ures)?|falh(?:a|ou|as)|"
                   r"fatal|exception|traceback|panic|critical|crítico)\b", re.I)
_ALVO = r"(?:errors?|erros?|failures?|falhas?|failed)"
NEGACAO = re.compile(r"\b(?:0|zero|no|sem|nenhum(?:a)?)\s+" + _ALVO + r"\b|\b" + _ALVO + r"\s*[:=]\s*0\b", re.I)


def mascarar(texto):
    """Texto com os valores sensíveis trocados por [oculto] (só o valor; a linha continua legível)."""
    texto = PRIV.sub(OCULTO, str(texto or ""))
    texto = CHAVE_VALOR.sub(lambda m: m.group(1) + m.group(2) + OCULTO, texto)
    texto = CABECALHO.sub(lambda m: m.group(1) + " " + OCULTO, texto)
    texto = PREFIXOS.sub(OCULTO, texto)
    return URL_SENHA.sub(lambda m: m.group(1) + OCULTO + "@", texto)


# ---- utilidades de gravação (atômica, UTF-8, sempre dentro de .bspa/)
def _bspa(pasta, *partes):
    return Path(pasta).joinpath(PASTA_BSPA, *partes)


_SEQ_TMP = itertools.count(1)


def _trocar_atomico(arq, escrever):
    """5.8.0 (B2 da 9ª auditoria): grava numa cópia de nome único (PID + contador, como o kit), vai ao disco e troca;
    repete no Windows se outro processo segura o arquivo; se der errado, a cópia não fica para trás."""
    arq = Path(arq)
    arq.parent.mkdir(parents=True, exist_ok=True)
    tmp = arq.with_name(f"{arq.name}.{os.getpid()}.{next(_SEQ_TMP)}.tmp")
    try:
        with open(tmp, "w", encoding="utf-8", newline="") as f:
            escrever(f)
            f.flush()
            os.fsync(f.fileno())
        for n in range(20):
            try:
                os.replace(tmp, arq)
                return
            except PermissionError:
                time.sleep(0.05 * (n + 1))
        os.replace(tmp, arq)
    finally:
        if tmp.exists():
            try:
                tmp.unlink()
            except OSError:
                pass


def _gravar(arq, texto):
    """Grava numa cópia e troca no fim (os.replace): arquivo nunca fica pela metade."""
    _trocar_atomico(arq, lambda f: f.write(texto.replace("\r\n", "\n")))


def _gravar_json(arq, dados):
    _gravar(arq, json.dumps(dados, ensure_ascii=False, indent=1))


def _ler_json(arq, padrao):
    try:
        dados = json.loads(Path(arq).read_text(encoding="utf-8-sig"))
        return dados if isinstance(dados, type(padrao)) else padrao
    except (OSError, ValueError):
        return padrao


def _acrescentar(arq, linha):
    arq = Path(arq)
    arq.parent.mkdir(parents=True, exist_ok=True)
    with open(arq, "a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(linha, ensure_ascii=False) + "\n")


def _agora():
    return datetime.datetime.now().isoformat(timespec="seconds")


def _base(situacao, motivo, achados=None, relatorio="", **extra):
    d = {"situacao": situacao, "motivo": motivo, "achados": list(achados or []), "relatorio": relatorio}
    d.update(extra)
    return d


def _rel(pasta, arq):
    try:
        return Path(arq).resolve().relative_to(Path(pasta).resolve()).as_posix()
    except (ValueError, OSError):
        return str(arq)


def _rodar(cmd, cwd=None, timeout=20):
    """subprocess sem janela, sem entrada, com timeout. (código, saída) ou (None, motivo)."""
    try:
        p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace",
                           timeout=timeout, stdin=subprocess.DEVNULL, creationflags=CRIAR)
        return p.returncode, (p.stdout or "") + (p.stderr or "")
    except (OSError, subprocess.SubprocessError, ValueError) as exc:
        return None, str(exc)


def _ferramenta(nome, ferramentas):
    """Comando da ferramenta: o injetado (testes) ou o do PATH; None se não existe."""
    if ferramentas and nome in ferramentas:
        v = ferramentas[nome]
        return list(v) if v else None
    achado = shutil.which(nome)
    return [achado] if achado else None


# =====================================================================================================
# 1) TRIAGEM (item 5)
# =====================================================================================================
def _rel_norm(rel):
    rel = str(rel or "").replace("\\", "/").strip()
    while rel.startswith("./"):
        rel = rel[2:]
    return rel.lower() if os.name == "nt" else rel


def _casa(rel, item):
    """Mesma regra do bspa._casa: 'rel' está dentro do item (pasta/, arquivo ou curinga)?"""
    rel, item = _rel_norm(rel), _rel_norm(item).rstrip("/")
    if item in ("", "."):
        return True
    if any(c in item for c in "*?["):
        return fnmatch.fnmatch(rel, item) or fnmatch.fnmatch(rel, item + "/*")
    return rel == item or rel.startswith(item + "/")


def _na_area(rel, lista):
    lista = [str(i) for i in (lista or [])]
    pos = [i for i in lista if not i.startswith("!")]
    neg = [i[1:] for i in lista if i.startswith("!")]
    return any(_casa(rel, i) for i in pos) and not any(_casa(rel, n) for n in neg)


def _contrato(pasta, contrato):
    """O contrato já lido, ou .bspa/contrato.json; None se não houver ou estiver quebrado."""
    if isinstance(contrato, dict) and isinstance(contrato.get("areas"), dict):
        return contrato
    c = _ler_json(_bspa(pasta, "contrato.json"), {})
    return c if isinstance(c.get("areas"), dict) else None


def _dono(rel, c):
    """'contratos', a equipe dona, ou None."""
    if _casa(rel, c.get("contratos") or "contratos/"):
        return "contratos"
    for eq, itens in c["areas"].items():
        if _na_area(rel, itens):
            return eq
    return None


_ARQ_RE = re.compile(r"(?<![\w/.-])((?:[\w.-]+[/\\])*[\w.-]+\.(?:py|js|mjs|cjs|ts|tsx|jsx|vue|svelte|css|scss|html|json|"
                     r"ya?ml|toml|sql|go|rs|java|kt|rb|php|cs|md))\b")
_PY_QUADRO = re.compile(r'File "([^"]+)", line (\d+)(?:, in (\S+))?')
_JS_QUADRO = re.compile(r"^\s*at (?:(.+?) \()?((?:[A-Za-z]:)?[^():\s]+):(\d+)(?::\d+)?\)?\s*$")


def _arquivos_do_texto(pasta, texto):
    """Arquivos citados no texto (caminhos e quadros de pilha) que existem no projeto ou parecem do projeto."""
    achados = []
    pasta = Path(pasta)
    for m in _PY_QUADRO.finditer(texto):
        achados.append(m.group(1))
    for linha in texto.splitlines():
        m = _JS_QUADRO.match(linha)
        if m:
            achados.append(m.group(2))
    achados += [m.group(1) for m in _ARQ_RE.finditer(texto)]
    saida = []
    for a in achados:
        rel = _rel_projeto(pasta, a)
        if rel and rel not in saida:
            saida.append(rel)
    return saida


def _rel_projeto(pasta, caminho):
    """Caminho relativo ao projeto se o arquivo é do projeto (não de biblioteca); senão ''."""
    c = str(caminho or "").strip().replace("\\", "/")
    if c.startswith("file://"):
        c = c[7:]
    if not c or c.startswith(("node:", "internal/", "<")):
        return ""
    if any(p in c for p in ("node_modules/", "site-packages/", "dist-packages/", "/lib/python", "/usr/lib/")):
        return ""
    p = Path(c)
    try:
        if p.is_absolute():
            return p.resolve().relative_to(Path(pasta).resolve()).as_posix()
    except (ValueError, OSError):
        return ""
    rel = c[2:] if c.startswith("./") else c
    if ".." in Path(rel).parts:
        return ""
    return rel


# Sinais por contexto. Cada um tem lado (bug/mudanca), peso e o trecho que o acendeu.
_PILHA = re.compile(r"Traceback \(most recent call last\)|^\s*at \S.*:\d+|File \"[^\"]+\", line \d+|"
                    r"\b[A-Z]\w*(?:Error|Exception)\b(?::|\s)|\b(?:exit|exited with|saída|saiu com)\s*(?:code|código)?\s*[1-9]\d*\b|"
                    r"código de saída\s*[1-9]|status\s+[1-9]\d*\b", re.M)
_TESTE_FALHOU = re.compile(r"\bFAILED\b|\bAssertionError\b|\bassert\b.*\bfail|\btests?\b[^.\n]{0,40}\b(?:failed|failing|falh\w+)|"
                           r"\bteste\w*\b[^.\n]{0,40}\b(?:falh\w+|quebr\w+|vermelho)", re.I)
_DEFEITO = re.compile(r"\b(?:quebr(?:ou|ado|ada|a)|n[ãa]o funciona\w*|parou de funcionar|deixou de funcionar|erro ao|"
                      r"falh(?:a|ou|ando)\b|regress\w*|voltou a (?:dar|quebrar|falhar|aparecer)|trav(?:ou|a)\b|"
                      r"crash\w*|broke(?:n)?|doesn'?t work|does not work|stopped working|fails?\b|failing|regression|"
                      r"throws?|lan[çc]a (?:uma )?exce[çc][ãa]o|d[áa] erro|deu erro|bug)\b", re.I)
_ESPERADO = re.compile(r"\b(?:esperado|esperava|expected|deveria [^.\n]{0,60}\bmas\b|should [^.\n]{0,60}\bbut\b|"
                       r"conforme (?:a |o )?(?:spec|contrato|teste)|como (?:diz|manda|pede) (?:a |o )?(?:spec|contrato)|"
                       r"(?:a spec|o contrato|o teste de pronto) (?:j[áa] )?(?:diz|pede|manda|exige)|according to the spec|"
                       r"as (?:the )?spec says)", re.I)
_PEDIDO = re.compile(r"\b(?:adicionar|acrescentar|incluir|criar uma? nov[oa]|passar a|passe a|agora (?:deve|tem que|precisa)|"
                     r"em vez de|ao inv[ée]s de|trocar (?:o|a|os|as)? ?\w+ (?:por|para)|quero que|queremos que|quer que|precisamos de um|"
                     r"permitir que|dar suporte|suporte a|novo requisito|nova funcionalidade|"
                     r"\badd (?:a |an )?(?:new )?|should now|must now|instead of|support for|new feature|feature request)", re.I)
_NOVO_ALGO = re.compile(r"\b(?:nov[oa]s? (?:campo|tela|rota|regra|endpoint|p[áa]gina|bot[ãa]o|coluna|filtro|relat[óo]rio)|"
                        r"(?:campo|tela|rota|regra|endpoint|p[áa]gina|bot[ãa]o|coluna|filtro|relat[óo]rio)s? nov[oa]s?|"
                        r"new (?:field|screen|route|rule|endpoint|page|button|column|filter|report))\b", re.I)
_COMPARTILHADO = re.compile(r"\b(?:mudar|alterar|trocar|renomear|change|alter|rename|migrar|migrate)\b[^.\n]{0,40}"
                            r"\b(?:tipo|tipos|rota|rotas|esquema|schema|api|interface|endpoint|tabela|contrato|payload|"
                            r"formato|type|types|route|routes|table|contract)\b", re.I)
# 5.8.0 (integrador): defeito por CONTEXTO (sintoma descrito, não palavra solta): código HTTP de erro junto de um verbo
# de resposta no presente/passado ("devolve 500", "returns 404"; "passar a devolver 404" é pedido e não casa), tela
# branca, travar/congelar, "não abre/carrega/salva", e "quando X ... dá errado".
_DEFEITO_CTX = re.compile(
    r"\b(?:devolve|devolveu|retorna|retornou|responde|respondeu|d[áa]|deu|volta|voltou|returns|returned|responds|"
    r"responded|gives|gave|throws|threw)\s+(?:(?:um|uma|o|a|com|an?|the|with|status|erro|error|c[óo]digo|code|http)\s+){0,3}"
    r"[45]\d\d\b|"
    r"\btela (?:branca|em branco)\b|\b(?:blank|white) (?:screen|page)\b|"
    r"\b(?:congel(?:a|ou|ando)|travando|freez(?:es|ing)|froze|hangs|hung)\b|"
    r"\bn[ãa]o (?:abre|carrega|salva|envia|aparece|responde|loga|entra|grava|atualiza|conecta)\b|"
    r"\b(?:doesn'?t|does not|won'?t|fails to|failed to) (?:open|load|save|send|show|respond|log ?in|connect|update)\b|"
    r"\bquando\b[^.\n]{3,80}?\b(?:errad[oa]s?|d[áa] erro|deu erro|some|sumiu|duplica|duplicou|quebra|quebrou|[45]\d\d)\b|"
    r"\bwhen\b[^.\n]{3,80}?\b(?:wrong|errors? out|crash(?:es|ed)?|breaks|broke|disappears|duplicates|[45]\d\d)\b", re.I)
_CONTRADIZ = re.compile(r"\b(?:contradiz\w*|o teste (?:de pronto )?(?:teria|tem|precisa|precisaria) (?:de |que )?mudar|"
                        r"mudar o teste|o teste (?:de pronto )?est[áa] errado|diferente do que o teste (?:de pronto )?(?:espera|pede)|"
                        r"the test (?:would have to|must|needs to) change|contradicts|change the (?:done )?test)\b", re.I)


def _sinal(lado, nome, peso, detalhe):
    return {"lado": lado, "sinal": nome, "peso": round(float(peso), 2), "detalhe": str(detalhe)[:160]}


def _trecho(m):
    return m.group(0).strip()[:80] if m else ""


def _sinais(texto, origem, arquivos_donos, teste, c):
    """Lista de sinais com peso. Contexto: um sinal pode valer menos quando outro já explica o texto."""
    s = []
    m_pilha = _PILHA.search(texto)
    m_teste = _TESTE_FALHOU.search(texto)
    m_def = _DEFEITO.search(texto)
    if m_pilha:
        s.append(_sinal("bug", "pilha_ou_excecao", 3, _trecho(m_pilha)))
    if m_teste or (teste and (m_def or m_pilha)):
        s.append(_sinal("bug", "teste_falhou", 2, _trecho(m_teste) or teste))
    if m_def:
        s.append(_sinal("bug", "verbo_de_defeito", 2, _trecho(m_def)))
    m_ctx = _DEFEITO_CTX.search(texto)
    if m_ctx:   # sintoma descrito; com verbo de defeito junto vale menos (o mesmo defeito não conta duas vezes inteiro)
        s.append(_sinal("bug", "sintoma_de_defeito", 1 if m_def else 2, _trecho(m_ctx)))
    m_esp = _ESPERADO.search(texto)
    if m_esp:
        s.append(_sinal("bug", "esperado_ja_na_spec", 1.5, _trecho(m_esp)))
    if origem in ("gate", "operar") and m_pilha:
        s.append(_sinal("bug", "origem_com_pilha", 1.5, origem))
    elif origem == "gate":
        s.append(_sinal("bug", "reprovacao_de_gate", 1, origem))
    defeito = bool(m_pilha or m_def or m_teste or m_ctx)
    m_ped = _PEDIDO.search(texto)
    if m_ped:
        # pedido explícito de comportamento novo; num relato de defeito ("voltou a funcionar em vez de...") vale menos
        s.append(_sinal("mudanca", "pede_comportamento_novo", 1.5 if defeito else 2.5, _trecho(m_ped)))
    m_novo = _NOVO_ALGO.search(texto)
    if m_novo:
        # "campo novo" num relato de defeito é só onde o defeito está, não um pedido: peso cai pela metade
        s.append(_sinal("mudanca", "cita_algo_novo", 0.75 if defeito else (1 if m_ped else 1.5), _trecho(m_novo)))
    m_comp = _COMPARTILHADO.search(texto)
    if m_comp:
        s.append(_sinal("mudanca", "altera_algo_compartilhado", 2, _trecho(m_comp)))
    m_contra = _CONTRADIZ.search(texto)
    if m_contra:
        s.append(_sinal("mudanca", "contradiz_teste_de_pronto", 3, _trecho(m_contra)))
    if c is not None:
        donos = {d for d in arquivos_donos.values() if d}
        equipes = sorted(d for d in donos if d not in ("contratos", LIDER))
        if "contratos" in donos:
            s.append(_sinal("mudanca", "toca_contratos", 3, ", ".join(a for a, d in arquivos_donos.items() if d == "contratos")))
        if LIDER in donos:
            s.append(_sinal("mudanca", "arquivo_geral_do_lider", 1.5, ", ".join(a for a, d in arquivos_donos.items() if d == LIDER)))
        if len(equipes) >= 2:
            s.append(_sinal("mudanca", "varias_areas", 2.5, ", ".join(equipes)))
        elif len(equipes) == 1 and not ({"contratos", LIDER} & donos):
            # uma área só reforça defeito quando há contexto de defeito; num pedido só diz onde mexer
            s.append(_sinal("bug", "uma_area_so", 2 if defeito else 1, equipes[0]))
    return s


def _arq_triagem(pasta, tid):
    return _bspa(pasta, "triagem", f"{tid}.json")


def _proximo(tipo, dona, tarefa_id, afeta, texto, en=False):
    """Ação recomendada em campos e em texto."""
    linha = " ".join(texto.split())[:200].replace('"', "'")
    if tipo == "bug" and dona and dona != LIDER:
        tid = tarefa_id or "<id>"
        return {"acao": "devolver", "equipe": dona, "tarefa_id": tarefa_id,
                "comando": f'python bspa.py devolver --pasta . --equipe {dona} --tarefa-id {tid} --falhou "{linha}"',
                "texto": _t(f"Bug pontual: devolver para a equipe {dona} corrigir na área dela.",
                            f"Point bug: return it to team {dona} to fix in its own area.", en)}
    if tipo == "bug":
        return {"acao": "lider_corrige", "equipe": LIDER, "tarefa_id": tarefa_id, "comando": "",
                "texto": _t("Bug pontual num arquivo geral (área do líder) ou sem dono no contrato: o líder corrige.",
                            "Point bug in a general file (leader's area) or with no owner in the contract: the leader fixes it.", en)}
    af = ",".join(afeta) if afeta else "nenhuma"
    return {"acao": "contrato_mudar", "afeta": list(afeta),
            "comando": f'python bspa.py contrato mudar --pasta . --nota "{linha}" --afeta {af}',
            "texto": _t("Mudança de produto: o líder muda o contrato/spec (e o teste de pronto) antes de alguém codar.",
                        "Product change: the leader changes the contract/spec (and the done test) before anyone codes.", en)}


def triar(pasta, texto, origem="devolucao", arquivos=(), equipe="", tarefa_id="", teste="", contrato=None, en=False):
    """5.8.0: separa bug pontual de mudança de produto por pontos de vários sinais; grava em .bspa/triagem/."""
    try:
        return _triar(pasta, texto, origem, arquivos, equipe, tarefa_id, teste, contrato, en)
    except Exception as exc:   # nunca derruba quem chama
        return _base("aviso", _t(f"triagem não concluída: {exc}", f"triage not finished: {exc}", en),
                     tipo="indeciso", confianca=0.0, sinais=[], equipe_dona=None, padrao_seguro="mudanca", id="")


def _triar(pasta, texto, origem, arquivos, equipe, tarefa_id, teste, contrato, en):
    pasta = Path(pasta)
    bruto = str(texto or "")
    texto_m = mascarar(bruto)
    origem = (origem or "devolucao").strip().lower()
    c = _contrato(pasta, contrato)
    citados = []
    for a in list(arquivos or []) + _arquivos_do_texto(pasta, bruto):
        r = _rel_projeto(pasta, a) or ""
        if r and r not in citados:
            citados.append(r)
    donos = {a: (_dono(a, c) if c else None) for a in citados}
    sinais = _sinais(bruto + ("\n" + teste if teste else ""), origem, donos, teste, c)
    bug = sum(x["peso"] for x in sinais if x["lado"] == "bug")
    mud = sum(x["peso"] for x in sinais if x["lado"] == "mudanca")
    total = bug + mud
    dif = abs(bug - mud)
    if total == 0 or dif < LIMIAR:
        tipo = "indeciso"
        confianca = round(0.5 * dif / total, 2) if total else 0.0
    else:
        tipo = "bug" if bug > mud else "mudanca"
        confianca = round(min(1.0, 0.5 + 0.5 * dif / total), 2)
    equipes = sorted({d for d in donos.values() if d and d not in ("contratos", LIDER)})
    eq_param = (equipe or "").strip().lower()
    if len(equipes) == 1:
        dona = equipes[0]
    elif not equipes and eq_param and not any(donos.values()):
        dona = eq_param            # sem arquivo citado: a equipe informada por quem chamou
    elif not equipes and any(d == LIDER for d in donos.values()):
        dona = LIDER
    else:
        dona = None                # nenhuma ou várias: não há dona única
    afeta = equipes or ([eq_param] if eq_param and eq_param != LIDER else [])
    # Padrão seguro do autônomo (ninguém decide): com dona única o defeito volta para ela, que conhece a área e só mexe
    # nela; sem dona única, mexer em várias áreas sem o líder quebraria o contrato, então vira mudança com o líder.
    padrao = "bug" if (dona and dona != LIDER) else "mudanca"
    efetivo = padrao if tipo == "indeciso" else tipo
    proximo = _proximo(efetivo, dona, tarefa_id, afeta, texto_m, en)
    if tipo == "indeciso":
        proximo["provisorio"] = True
    tid = f"tri-{datetime.datetime.now().strftime('%Y%m%d-%H%M%S')}-{uuid.uuid4().hex[:6]}"
    pergunta = ""
    if tipo == "indeciso":
        lista = "; ".join(f"{x['sinal']}({x['lado']},{x['peso']})" for x in sinais) or _t("nenhum", "none", en)
        pergunta = _t(
            f"Triagem BSPA. Texto: \"{' '.join(texto_m.split())[:400]}\". Arquivos: {', '.join(citados) or 'nenhum'}. "
            f"Sinais: {lista}. É bug pontual (corrigir sem mudar o combinado) ou mudança de produto (muda contrato/spec)? "
            f"Responda só \"bug\" ou \"mudanca\" e uma frase. Depois: python bspa.py triagem decidir --id {tid} --tipo <resposta>",
            f"BSPA triage. Text: \"{' '.join(texto_m.split())[:400]}\". Files: {', '.join(citados) or 'none'}. "
            f"Signals: {lista}. Is it a point bug (fix without changing what was agreed) or a product change (changes "
            f"contract/spec)? Answer only \"bug\" or \"mudanca\" and one sentence. Then: python bspa.py triagem decidir "
            f"--id {tid} --tipo <answer>", en)
    rel = _rel(pasta, _arq_triagem(pasta, tid))
    reg = {"id": tid, "data": _agora(), "origem": origem, "texto": texto_m[:4000], "arquivos": citados,
           "donos": donos, "equipe_informada": eq_param, "tarefa_id": str(tarefa_id or ""), "teste": mascarar(teste)[:500],
           "tipo": tipo, "confianca": confianca, "pontos": {"bug": round(bug, 2), "mudanca": round(mud, 2)},
           "sinais": sinais, "equipe_dona": dona, "padrao_seguro": padrao,
           "padrao_porque": _t("dona única: volta para a equipe dona" if padrao == "bug" else
                               "sem dona única: vira mudança com o líder (não mexe em várias áreas sem ele)",
                               "single owner: back to the owner team" if padrao == "bug" else
                               "no single owner: becomes a change with the leader (no multi-area edits without it)", en),
           "proximo": proximo, "pergunta_ia": pergunta, "aberta": True, "decidido_por": "" if tipo == "indeciso" else "script",
           "contrato_versao": (c or {}).get("versao")}
    if not pasta.is_dir():       # pasta inexistente: decide, mas não cria pasta de projeto nenhuma
        return _base("aviso", _t("pasta não encontrada: triagem não gravada", "folder not found: triage not saved", en),
                     [x["sinal"] for x in sinais], "", **reg)
    _gravar_json(_arq_triagem(pasta, tid), reg)
    _acrescentar(_bspa(pasta, "triagem.jsonl"), {"evento": "triada", "id": tid, "data": reg["data"], "origem": origem,
                                                 "tipo": tipo, "confianca": confianca, "equipe_dona": dona})
    motivo = {"bug": _t(f"bug pontual ({confianca:.0%})", f"point bug ({confianca:.0%})", en),
              "mudanca": _t(f"mudança de produto ({confianca:.0%})", f"product change ({confianca:.0%})", en),
              "indeciso": _t(f"script não decidiu; padrão seguro: {padrao}", f"script did not decide; safe default: {padrao}", en)}[tipo]
    return _base("passou" if tipo != "indeciso" else "aviso", motivo, [x["sinal"] for x in sinais], rel, **reg)


def decidir(pasta, id, tipo, por="lider", nota="", en=False):
    """Grava a decisão (bug/mudanca) de uma triagem indecisa ou corrige a do script."""
    try:
        tipo = (tipo or "").strip().lower().replace("ç", "c").replace("ã", "a")
        if tipo not in ("bug", "mudanca"):
            return _base("falhou", _t("tipo precisa ser bug ou mudanca", "type must be bug or mudanca", en))
        arq = _arq_triagem(pasta, id)
        reg = _ler_json(arq, {})
        if not reg:
            return _base("falhou", _t(f"triagem {id} não encontrada", f"triage {id} not found", en))
        reg["tipo_script"] = reg.get("tipo_script", reg.get("tipo"))
        reg.update(tipo=tipo, decidido_por=por, decidido_em=_agora(), nota_decisao=mascarar(nota)[:500])
        afeta = (reg.get("proximo") or {}).get("afeta") or sorted({d for d in (reg.get("donos") or {}).values()
                                                                     if d and d not in ("contratos", LIDER)})
        reg["proximo"] = _proximo(tipo, reg.get("equipe_dona"), reg.get("tarefa_id"), afeta, reg.get("texto", ""), en)
        _gravar_json(arq, reg)
        _acrescentar(_bspa(pasta, "triagem.jsonl"), {"evento": "decidida", "id": id, "data": reg["decidido_em"],
                                                     "tipo": tipo, "por": por})
        return _base("passou", _t(f"triagem {id}: {tipo} (por {por})", f"triage {id}: {tipo} (by {por})", en),
                     relatorio=_rel(pasta, arq), **{k: reg[k] for k in ("id", "tipo", "proximo", "equipe_dona")})
    except Exception as exc:
        return _base("aviso", str(exc))


def fechar(pasta, id, nota="", en=False):
    """Fecha uma triagem (resolvida)."""
    try:
        arq = _arq_triagem(pasta, id)
        reg = _ler_json(arq, {})
        if not reg:
            return _base("falhou", _t(f"triagem {id} não encontrada", f"triage {id} not found", en))
        reg.update(aberta=False, fechada_em=_agora(), nota_fechamento=mascarar(nota)[:500])
        _gravar_json(arq, reg)
        _acrescentar(_bspa(pasta, "triagem.jsonl"), {"evento": "fechada", "id": id, "data": reg["fechada_em"]})
        return _base("passou", _t(f"triagem {id} fechada", f"triage {id} closed", en), relatorio=_rel(pasta, arq), id=id)
    except Exception as exc:
        return _base("aviso", str(exc))


def listar(pasta, abertas=True, en=False):
    """Triagens gravadas (só as abertas por padrão), da mais antiga para a mais nova."""
    try:
        pasta_t = _bspa(pasta, "triagem")
        itens = []
        for arq in sorted(pasta_t.glob("tri-*.json")) if pasta_t.is_dir() else []:
            reg = _ler_json(arq, {})
            if reg and (not abertas or reg.get("aberta", True)):
                itens.append({k: reg.get(k) for k in ("id", "data", "origem", "tipo", "confianca", "equipe_dona",
                                                       "padrao_seguro", "aberta", "decidido_por", "proximo")})
        return _base("passou", _t(f"{len(itens)} triagem(ns)", f"{len(itens)} triage(s)", en), itens=itens)
    except Exception as exc:
        return _base("aviso", str(exc), itens=[])


# =====================================================================================================
# 2) OPERAR (item 11): logs -> grupos -> hipótese -> issue -> triagem
# =====================================================================================================
_TS = re.compile(r"\d{4}-\d\d-\d\d[T ]\d\d:\d\d:\d\d(?:[.,]\d+)?(?:Z|[+-]\d\d:?\d\d)?")
_TRACE = re.compile(r"\btrace[_-]?id\b[\"']?\s*[=:]\s*[\"']?([\w-]{6,})", re.I)
_EXC_LINHA = re.compile(r"^((?:[A-Za-z_][\w.]*\.)?[A-Z]\w*(?:Error|Exception|Exit|Interrupt|Warning|Fault)|Error)(?::\s*(.*))?$")
_TRACEBACK = re.compile(r"^\s*Traceback \(most recent call last\):\s*$")
_DERRUBA = re.compile(r"\b(?:unhandled|uncaught|process exited|exited with code|fatal|panic|crash\w*|segmentation fault|"
                      r"out of memory|oom|killed|SystemExit|derrubou|caiu)\b", re.I)
_GRAVE = re.compile(r"\b(?:fatal|critical|cr[íi]tico|panic|segmentation fault|out of memory|corrupt\w*|data loss|"
                    r"perda de dados|security|seguran[çc]a|unauthorized|forbidden)\b", re.I)
_NIVEL_ERRO = {"error", "err", "fatal", "critical", "crit", "alert", "emerg", "emergency", "panic", "erro"}


def _config_logs(pasta):
    """Caminhos de log configurados: .bspa/operar/config.json {"logs": [...]} ou contrato {"operar": {"logs": [...]}}."""
    cfg = _ler_json(_bspa(pasta, "operar", "config.json"), {})
    logs = cfg.get("logs") if isinstance(cfg.get("logs"), list) else []
    if not logs:
        c = _ler_json(_bspa(pasta, "contrato.json"), {})
        op = c.get("operar") if isinstance(c.get("operar"), dict) else {}
        logs = op.get("logs") if isinstance(op.get("logs"), list) else []
    return [str(x) for x in logs]


def _descobrir_logs(pasta):
    """Só dentro da pasta do projeto: logs/, log/ (até 2 níveis) e *.log na raiz."""
    pasta = Path(pasta)
    achados = []
    for nome in ("logs", "log"):
        d = pasta / nome
        if d.is_dir():
            for raiz, pastas, arqs in os.walk(d):
                pastas[:] = [p for p in pastas if p not in PULAR]
                if len(Path(raiz).relative_to(d).parts) > 2:
                    pastas[:] = []
                    continue
                for a in arqs:
                    if a.lower().endswith((".log", ".jsonl", ".txt", ".out", ".err")) or ".log." in a.lower():
                        achados.append(Path(raiz) / a)
    for a in pasta.glob("*.log"):
        if a.is_file():
            achados.append(a)
    return sorted(set(achados))


def _resolver_caminhos(pasta, caminhos):
    pasta = Path(pasta)
    saida = []
    for c in caminhos:
        p = Path(c)
        p = p if p.is_absolute() else pasta / p
        if p.is_dir():
            saida += sorted(x for x in p.rglob("*") if x.is_file() and not (PULAR & set(x.relative_to(p).parts))
                            and (x.suffix.lower() in (".log", ".jsonl", ".txt", ".out", ".err") or ".log." in x.name.lower()))
        elif p.is_file():
            saida.append(p)
    return saida


def _cabeca(arq):
    try:
        with open(arq, "rb") as f:
            return hashlib.sha1(f.read(128)).hexdigest()[:12]
    except OSError:
        return ""


def _ler_novo(arq, pos_ant, max_linhas):
    """(linhas novas, nova posição, cortado, binário). Arquivo que encolheu ou trocou recomeça do zero."""
    st = arq.stat()
    ini = pos_ant
    cortado = False
    with open(arq, "rb") as f:
        if st.st_size - ini > MAX_BYTES_LEITURA:
            ini = st.st_size - MAX_BYTES_LEITURA       # enorme: lê só o fim
            cortado = True
        f.seek(ini)
        dados = f.read(st.st_size - ini)
    fim = ini + len(dados)
    # só até a última quebra de linha: a linha pela metade fica para a próxima leitura
    corte = dados.rfind(b"\n")
    if corte < 0:
        return [], ini, cortado, False
    dados, fim = dados[:corte + 1], ini + corte + 1
    amostra = dados[:8192]
    if amostra and (amostra.count(b"\x00") > len(amostra) // 100):
        return [], fim, cortado, True
    linhas = dados.decode("utf-8", errors="replace").splitlines()
    if cortado and linhas:
        linhas = linhas[1:]          # primeira linha do corte pode estar pela metade
    if len(linhas) > max_linhas:
        linhas = linhas[-max_linhas:]
        cortado = True
    return linhas, fim, cortado, False


def _quadros(texto):
    """Quadros da pilha [(arquivo, linha, função)] de Python e de Node."""
    q = []
    for m in _PY_QUADRO.finditer(texto):
        q.append((m.group(1), int(m.group(2)), m.group(3) or ""))
    for linha in texto.splitlines():
        m = _JS_QUADRO.match(linha)
        if m:
            q.append((m.group(2), int(m.group(3)), (m.group(1) or "").strip()))
    return q


def _evento(arq_log, n, tipo, msg, pilha_txt, nivel, ts, trace):
    tudo = f"{tipo}: {msg}\n{pilha_txt}"
    return {"log": arq_log, "linha_log": n, "tipo": tipo or "Erro", "mensagem": mascarar(msg).strip()[:500],
            "pilha": mascarar(pilha_txt)[:4000], "quadros": _quadros(pilha_txt), "nivel": nivel, "timestamp": ts or "",
            "trace_id": trace or "", "derruba": bool(_DERRUBA.search(tudo)), "grave": bool(_GRAVE.search(tudo + " " + (nivel or "")))}


def _de_json(obj, arq_log, n):
    """Evento de uma linha JSON (level/msg/message/error/stack/trace_id/timestamp), ou None se não é erro."""
    nivel = obj.get("level", obj.get("severity", obj.get("levelname", "")))
    erro = obj.get("error", obj.get("err", obj.get("exception")))
    if isinstance(nivel, (int, float)):
        e_erro = nivel >= 50       # pino/bunyan: 50 = error, 60 = fatal
        nivel = "fatal" if nivel >= 60 else ("error" if nivel >= 50 else str(nivel))
    else:
        nivel = str(nivel or "").lower()
        e_erro = nivel in _NIVEL_ERRO
    pilha = obj.get("stack") or obj.get("stacktrace") or obj.get("exc_info") or ""
    tipo = ""
    msg = str(obj.get("msg") or obj.get("message") or "")
    if isinstance(erro, dict):
        tipo = str(erro.get("type") or erro.get("name") or "")
        msg = str(erro.get("message") or msg)
        pilha = pilha or erro.get("stack") or ""
    elif erro:
        msg = msg or str(erro)
        e_erro = True
    if not (e_erro or pilha):
        return None
    pilha = "\n".join(pilha) if isinstance(pilha, list) else str(pilha)
    if not tipo:
        cab = pilha.strip().splitlines()[-1] if pilha.strip().startswith("Traceback") else (pilha.strip().splitlines() or [""])[0]
        m = _EXC_LINHA.match(cab.strip())
        if m:
            tipo, msg = m.group(1), msg or (m.group(2) or "")
    ts = str(obj.get("timestamp") or obj.get("time") or obj.get("ts") or obj.get("@timestamp") or "")
    trace = str(obj.get("trace_id") or obj.get("traceId") or obj.get("trace") or "")
    return _evento(arq_log, n, tipo or "Erro", msg, pilha, nivel or "error", ts, trace)


def _eventos_de_linhas(linhas, arq_log):
    """Lê texto livre (traceback Python de várias linhas, pilha Node 'at ...', linha de erro) e JSON-lines."""
    eventos = []
    i, total = 0, len(linhas)
    ultimo_ts, ultimo_trace = "", ""
    while i < total:
        linha = linhas[i]
        s = linha.strip()
        if s.startswith("{") and s.endswith("}"):
            try:
                obj = json.loads(s)
            except ValueError:
                obj = None
            if isinstance(obj, dict):
                ev = _de_json(obj, arq_log, i + 1)
                if ev:
                    eventos.append(ev)
                i += 1
                continue
        m_ts = _TS.search(linha)
        if m_ts:
            ultimo_ts = m_ts.group(0)
        m_tr = _TRACE.search(linha)
        if m_tr:
            ultimo_trace = m_tr.group(1)
        if _TRACEBACK.match(linha):
            ini = i
            pilha = [linha]
            i += 1
            while i < total and (linhas[i].startswith((" ", "\t")) or not linhas[i].strip()
                                 or linhas[i].startswith(("During handling", "The above exception"))
                                 or _TRACEBACK.match(linhas[i])):
                pilha.append(linhas[i])
                i += 1
            tipo, msg = "Erro", ""
            if i < total:
                m = _EXC_LINHA.match(linhas[i].strip())
                if m:
                    tipo, msg = m.group(1), m.group(2) or ""
                    pilha.append(linhas[i])
                    i += 1
                else:
                    msg = linhas[i].strip()
                    i += 1
            ev = _evento(arq_log, ini + 1, tipo, msg, "\n".join(pilha), "error", ultimo_ts, ultimo_trace)
            eventos.append(ev)
            continue
        # Node: "Error: msg" / "TypeError: msg" (às vezes com prefixo de data/nível) seguido de "    at ..."
        cab = _TS.sub("", s).strip(" -[]|")
        cab = re.sub(r"^(?:\[?(?:ERROR|ERR|FATAL|CRITICAL)\]?[:\s-]*)", "", cab, flags=re.I).strip()
        m = _EXC_LINHA.match(cab)
        if m and i + 1 < total and _JS_QUADRO.match(linhas[i + 1]):
            ini = i
            pilha = [linha]
            i += 1
            while i < total and _JS_QUADRO.match(linhas[i]):
                pilha.append(linhas[i])
                i += 1
            eventos.append(_evento(arq_log, ini + 1, m.group(1), m.group(2) or "", "\n".join(pilha), "error",
                                   ultimo_ts, ultimo_trace))
            continue
        resto = NEGACAO.sub(" ", s)
        junto = i + 1 < total and _TRACEBACK.match(linhas[i + 1])   # linha de log que só anuncia o traceback seguinte
        if s and not junto and (m or ERROR.search(resto)) and not _JS_QUADRO.match(linha):
            tipo = m.group(1) if m else "Erro"
            msg = (m.group(2) or "") if m else cab
            eventos.append(_evento(arq_log, i + 1, tipo, msg, "", "error", ultimo_ts, ultimo_trace))
        i += 1
    return eventos


def ler_logs(pasta, caminhos=None, desde=None, max_linhas=20000, en=False):
    """5.8.0: lê só o que é novo nos logs do app (posição por arquivo em .bspa/operar/posicao.json) e devolve eventos de erro."""
    try:
        pasta = Path(pasta)
        if caminhos:
            arqs = _resolver_caminhos(pasta, [caminhos] if isinstance(caminhos, (str, Path)) else list(caminhos))
            de_onde = "parametro"
        else:
            cfg = _config_logs(pasta)
            arqs = _resolver_caminhos(pasta, cfg) if cfg else _descobrir_logs(pasta)
            de_onde = "configuracao" if cfg else "descoberta"
        if not arqs:
            return _base("pulado", _t("nenhum log encontrado (logs/, log/, *.log ou caminho informado)",
                                      "no log found (logs/, log/, *.log or given path)", en), eventos=[], arquivos=[],
                         origem=de_onde)
        arq_pos = _bspa(pasta, "operar", "posicao.json")
        posicoes = _ler_json(arq_pos, {})
        eventos, lidos, achados = [], [], []
        linhas_novas = 0
        for arq in arqs:
            chave = _rel(pasta, arq)
            try:
                st = arq.stat()
                ant = posicoes.get(chave) or {}
                cabeca = _cabeca(arq)
                pos = int(ant.get("pos", 0) or 0)
                rodou = bool(ant) and (st.st_size < pos or (ant.get("ino") and ant.get("ino") != st.st_ino)
                                       or (ant.get("cabeca") and ant.get("cabeca") != cabeca and pos >= 128))
                if rodou or not ant:
                    pos = 0
                if rodou:
                    achados.append(_t(f"{chave}: arquivo rotacionado, lido do começo", f"{chave}: file rotated, read from start", en))
                linhas, fim, cortado, binario = _ler_novo(arq, pos, max(1, int(max_linhas)))
                posicoes[chave] = {"pos": fim, "ino": st.st_ino, "tam": st.st_size, "cabeca": cabeca, "lido_em": _agora()}
                if binario:
                    achados.append(_t(f"{chave}: parece binário, pulado", f"{chave}: looks binary, skipped", en))
                    continue
                if cortado:
                    achados.append(_t(f"{chave}: muito grande, lido só o fim", f"{chave}: too big, only the end read", en))
                linhas_novas += len(linhas)
                evs = _eventos_de_linhas(linhas, chave)
                if desde:
                    corte = str(desde.isoformat() if hasattr(desde, "isoformat") else desde)
                    evs = [e for e in evs if not e["timestamp"] or e["timestamp"].replace(" ", "T") >= corte.replace(" ", "T")]
                eventos += evs
                lidos.append(chave)
            except OSError as exc:
                achados.append(f"{chave}: {exc}")
        _gravar_json(arq_pos, posicoes)
        return _base("passou", _t(f"{len(eventos)} erro(s) em {linhas_novas} linha(s) nova(s) de {len(lidos)} log(s)",
                                  f"{len(eventos)} error(s) in {linhas_novas} new line(s) of {len(lidos)} log(s)", en),
                     achados, eventos=eventos, arquivos=lidos, linhas_novas=linhas_novas, origem=de_onde)
    except Exception as exc:
        return _base("aviso", _t(f"leitura dos logs não concluída: {exc}", f"log reading not finished: {exc}", en),
                     eventos=[], arquivos=[])


# ---- assinatura e grupos
_NORM = [
    (re.compile(r"\b(trace[_-]?id|request[_-]?id|req[_-]?id|span[_-]?id)\s*[=:]\s*\S+", re.I), r"\1=<id>"),
    (re.compile(r"\"[^\"\n]*\"|'[^'\n]*'|`[^`\n]*`"), "<str>"),
    (re.compile(r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b", re.I), "<uuid>"),
    (_TS, "<data>"),
    (re.compile(r"\b\d{4}-\d\d-\d\d\b|\b\d\d/\d\d/\d{4}\b|\b\d\d:\d\d(?::\d\d)?\b"), "<data>"),
    (re.compile(r"(?:[A-Za-z]:)?[\\/](?:tmp|temp|var[\\/]folders|[^\s]*?[\\/]AppData[\\/]Local[\\/]Temp)[\\/][^\s,;:)]*", re.I), "<tmp>"),
    (re.compile(r"\b0x[0-9a-f]+\b|\b[0-9a-f]{12,}\b|\b(?=[a-z]*\d)[a-z0-9]{16,}\b", re.I), "<id>"),
    (re.compile(r"\d+(?:\.\d+)?"), "<n>"),
]


def _normalizar(msg):
    """Mensagem sem o que muda a cada ocorrência (números, ids, uuids, datas, caminhos temporários, valores entre aspas)."""
    m = str(msg or "")
    for padrao, troca in _NORM:
        m = padrao.sub(troca, m)
    return " ".join(m.split())[:300]


def _quadro_do_projeto(quadros, pasta=None):
    """(rel, linha, função) do quadro do projeto mais perto do erro (Python: último; Node: primeiro)."""
    if not quadros:
        return None
    candidatos = list(reversed(quadros)) if _parece_python(quadros) else quadros
    for arq, linha, func in candidatos:
        rel = _rel_projeto(pasta if pasta else Path.cwd(), arq)
        if rel:
            return rel, linha, func
    return None


def _parece_python(quadros):
    return any(str(a).endswith(".py") for a, _, _ in quadros)


def _assinatura(ev, pasta=None):
    q = _quadro_do_projeto([tuple(x) for x in ev.get("quadros") or []], pasta)
    local = f"{q[0]}:{q[2]}" if q else ""
    return f"{ev.get('tipo') or 'Erro'}|{_normalizar(ev.get('mensagem'))}|{local}", q


def _pontos_prioridade(g):
    p = 0
    p += 2 if g["contagem"] >= 50 else (1 if g["contagem"] >= 10 else 0)
    p += 1 if g.get("novo") else 0
    p += 2 if g.get("grave") else 0
    p += 2 if g.get("derruba") else 0
    p += 1 if g.get("subiu") else 0
    return p


def agrupar(eventos, pasta=None, en=False):
    """Agrupa erros iguais por assinatura. Com 'pasta', compara com a leitura anterior (.bspa/operar/grupos.json):
    grupo novo ou com taxa 3x maior = anomalia."""
    try:
        if isinstance(eventos, dict):
            eventos = eventos.get("eventos") or []
        grupos = {}
        for ev in eventos or []:
            assin, q = _assinatura(ev, pasta)
            g = grupos.get(assin)
            if g is None:
                g = grupos[assin] = {
                    "assinatura": assin, "id": hashlib.sha1(assin.encode("utf-8")).hexdigest()[:10],
                    "tipo": ev.get("tipo") or "Erro", "mensagem": _normalizar(ev.get("mensagem")),
                    "contagem": 0, "primeira": "", "ultima": "", "exemplo": "", "exemplo_mensagem": ev.get("mensagem", ""),
                    "arquivo": q[0] if q else "", "linha": q[1] if q else 0, "funcao": q[2] if q else "",
                    "trace_id": "", "derruba": False, "grave": False, "logs": []}
            g["contagem"] += 1
            ts = ev.get("timestamp") or ""
            if ts and (not g["primeira"] or ts < g["primeira"]):
                g["primeira"] = ts
            if ts and ts > g["ultima"]:
                g["ultima"] = ts
            if not g["exemplo"]:
                g["exemplo"] = mascarar(f"{ev.get('tipo')}: {ev.get('mensagem')}\n{ev.get('pilha') or ''}").strip()[:3000]
            if not g["trace_id"] and ev.get("trace_id"):
                g["trace_id"] = ev["trace_id"]
            g["derruba"] = g["derruba"] or bool(ev.get("derruba"))
            g["grave"] = g["grave"] or bool(ev.get("grave"))
            if ev.get("log") and ev["log"] not in g["logs"]:
                g["logs"].append(ev["log"])
        hist = _ler_json(_bspa(pasta, "operar", "grupos.json"), {}) if pasta else {}
        agora = _agora()
        for g in grupos.values():
            h = hist.get(g["assinatura"]) or {}
            g["primeira"] = g["primeira"] or h.get("primeira") or agora
            g["ultima"] = g["ultima"] or agora
            if h.get("primeira") and h["primeira"] < g["primeira"]:
                g["primeira"] = h["primeira"]
            g["novo"] = not h
            ant = int(h.get("ultima_contagem") or 0)
            g["contagem_anterior"] = ant
            g["subiu"] = bool(ant) and g["contagem"] >= 3 * ant
            g["anomalia"] = "novo" if g["novo"] else ("taxa_3x" if g["subiu"] else "")
            pts = _pontos_prioridade(g)
            g["prioridade"] = "alta" if pts >= 4 else ("media" if pts >= 2 else "baixa")
        if pasta:
            for g in grupos.values():
                h = hist.setdefault(g["assinatura"], {"primeira": g["primeira"], "total": 0, "leituras": 0})
                h.update(ultima=g["ultima"], ultima_contagem=g["contagem"], leituras=int(h.get("leituras", 0)) + 1,
                         total=int(h.get("total", 0)) + g["contagem"], id=g["id"], tipo=g["tipo"])
            # quem não apareceu nesta leitura volta a contagem a zero (a próxima alta é medida contra zero = sem 3x falso)
            for assin, h in hist.items():
                if assin not in grupos:
                    h["ultima_contagem"] = 0
            _gravar_json(_bspa(pasta, "operar", "grupos.json"), hist)
        lista = sorted(grupos.values(), key=lambda g: ({"alta": 0, "media": 1, "baixa": 2}[g["prioridade"]], -g["contagem"]))
        anom = [g["id"] for g in lista if g["anomalia"]]
        return _base("passou" if not anom else "aviso",
                     _t(f"{len(lista)} grupo(s), {len(anom)} novo(s) ou piorado(s)",
                        f"{len(lista)} group(s), {len(anom)} new or worse", en),
                     anom, grupos=lista)
    except Exception as exc:
        return _base("aviso", str(exc), grupos=[])


def hipotese(grupo, pasta, en=False, ferramentas=None):
    """Causa provável por script: arquivo/função da pilha, a linha do código e o último commit que a tocou."""
    try:
        pasta = Path(pasta)
        arq, linha, func = grupo.get("arquivo") or "", int(grupo.get("linha") or 0), grupo.get("funcao") or ""
        if not arq:
            pergunta = _t(
                f"Erro em produção sem pilha do projeto: {grupo.get('tipo')}: {mascarar(grupo.get('mensagem', ''))[:300]} "
                f"({grupo.get('contagem')}x). Em uma frase, qual a causa provável e onde olhar?",
                f"Production error without a project stack: {grupo.get('tipo')}: {mascarar(grupo.get('mensagem', ''))[:300]} "
                f"({grupo.get('contagem')}x). In one sentence, what is the likely cause and where to look?", en)
            return _base("pulado", _t("hipótese: a confirmar (sem pilha do projeto)", "hypothesis: to be confirmed (no project stack)", en),
                         causa=_t("a confirmar", "to be confirmed", en), confirmada=False, arquivo="", linha=0, funcao="",
                         codigo="", commit="", pergunta_ia=pergunta)
        codigo = ""
        alvo = pasta / arq
        try:
            if alvo.is_file() and alvo.stat().st_size <= 1024 * 1024 and linha > 0:
                txt = alvo.read_text(encoding="utf-8", errors="replace").splitlines()
                if linha <= len(txt):
                    codigo = mascarar(txt[linha - 1].strip())[:200]
        except OSError:
            pass
        commit = ""
        git = _ferramenta("git", ferramentas)
        if git and (pasta / ".git").exists() and alvo.is_file():
            if linha > 0:
                cod, saida = _rodar(git + ["blame", "-L", f"{linha},{linha}", "--porcelain", "--", arq], cwd=pasta, timeout=15)
                if cod == 0 and saida:
                    h = saida.split()[0]
                    if not set(h) <= {"0"}:
                        cod, s2 = _rodar(git + ["log", "-1", "--format=%h %ad %an: %s", "--date=short", h], cwd=pasta, timeout=15)
                        commit = s2.strip().splitlines()[0] if cod == 0 and s2.strip() else ""
            if not commit:
                cod, saida = _rodar(git + ["log", "-1", "--format=%h %ad %an: %s", "--date=short", "--", arq], cwd=pasta, timeout=15)
                commit = saida.strip().splitlines()[0] if cod == 0 and saida.strip() else ""
        commit = mascarar(commit)[:200]
        onde = f"{arq}:{linha}" + (f" ({_t('função', 'function', en)} {func})" if func else "")
        causa = _t(f"{grupo.get('tipo')} levantado em {onde}", f"{grupo.get('tipo')} raised at {onde}", en)
        if codigo:
            causa += f": `{codigo}`"
        if commit:
            causa += _t(f". Última mudança: {commit}", f". Last change: {commit}", en)
        return _base("passou", causa, causa=causa, confirmada=bool(codigo), arquivo=arq, linha=linha, funcao=func,
                     codigo=codigo, commit=commit, pergunta_ia="")
    except Exception as exc:
        return _base("aviso", str(exc), causa=_t("a confirmar", "to be confirmed", en), confirmada=False, pergunta_ia="")


def _remote_github(pasta, ferramentas=None):
    """O projeto tem remote do GitHub? Lê .git/config (sem rodar nada)."""
    cfg = Path(pasta) / ".git" / "config"
    try:
        return "github.com" in cfg.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return False


def _corpo_issue(g, hip, en=False):
    L = [f"# {g['tipo']}: {g['mensagem'][:120]}", "",
         f"- **{_t('Prioridade', 'Priority', en)}:** {g['prioridade']}",
         f"- **Label:** bug",
         f"- **{_t('Ocorrências', 'Occurrences', en)}:** {g['contagem']}"
         + (_t(f" (antes: {g.get('contagem_anterior')})", f" (before: {g.get('contagem_anterior')})", en) if g.get("contagem_anterior") else ""),
         f"- **{_t('Primeira', 'First', en)}:** {g['primeira']}",
         f"- **{_t('Última', 'Last', en)}:** {g['ultima']}",
         f"- **{_t('Anomalia', 'Anomaly', en)}:** {g.get('anomalia') or '-'}",
         f"- **Trace id:** {g.get('trace_id') or '-'}",
         f"- **{_t('Arquivo provável', 'Likely file', en)}:** " + (f"`{g['arquivo']}:{g['linha']}`" if g.get("arquivo") else _t("a confirmar", "to be confirmed", en)),
         f"- **{_t('Hipótese', 'Hypothesis', en)}:** " + (hip.get("causa") if hip.get("confirmada") or hip.get("arquivo")
                                                         else _t("a confirmar", "to be confirmed", en)),
         f"- **{_t('Logs', 'Logs', en)}:** " + ", ".join(g.get("logs") or []), "",
         f"## {_t('Exemplo (valores sensíveis ocultos)', 'Example (sensitive values hidden)', en)}", "", "```",
         mascarar(g.get("exemplo", "")), "```", "",
         f"<!-- bspa-assinatura: {g['id']} -->", ""]
    return "\n".join(L)


def abrir_issues(pasta, grupos, github=False, limite=5, en=False, ferramentas=None, hipoteses=None):
    """Uma issue por grupo novo ou piorado (nunca repete grupo com issue aberta). Arquivo em .bspa/issues/;
    com github=True e gh pronto + remote GitHub, também no GitHub."""
    try:
        pasta = Path(pasta)
        if isinstance(grupos, dict):
            grupos = grupos.get("grupos") or []
        arq_idx = _bspa(pasta, "operar", "issues.json")
        idx = _ler_json(arq_idx, {})
        candidatos = [g for g in grupos or [] if (g.get("novo") or g.get("subiu"))
                      and not (idx.get(g["assinatura"]) or {}).get("aberta")]
        ordem = {"alta": 0, "media": 1, "baixa": 2}
        candidatos.sort(key=lambda g: (ordem.get(g.get("prioridade"), 3), -g.get("contagem", 0)))
        adiados = max(0, len(candidatos) - int(limite))
        candidatos = candidatos[:max(0, int(limite))]
        gh_pronto, gh_motivo, gh = False, "", None
        if github and candidatos:
            gh = _ferramenta("gh", ferramentas)
            if not gh:
                gh_motivo = _t("gh não instalado: issue só no arquivo local", "gh not installed: issue only in the local file", en)
            elif not _remote_github(pasta):
                gh_motivo = _t("projeto sem remote do GitHub: issue só no arquivo local", "project has no GitHub remote: local file only", en)
            else:
                cod, _ = _rodar(gh + ["auth", "status"], cwd=pasta, timeout=20)
                gh_pronto = cod == 0
                if not gh_pronto:
                    gh_motivo = _t("gh sem login: issue só no arquivo local", "gh not logged in: local file only", en)
        novas, achados = [], []
        for g in candidatos:
            hip = (hipoteses or {}).get(g["id"]) or hipotese(g, pasta, en=en, ferramentas=ferramentas)
            anterior = idx.get(g["assinatura"]) or {}
            vez = int(anterior.get("vez", 0)) + 1
            iid = f"op-{g['id']}" + (f"-{vez}" if vez > 1 else "")
            arq = _bspa(pasta, "issues", f"{iid}.md")
            corpo = _corpo_issue(g, hip, en)
            _gravar(arq, corpo)
            titulo = mascarar(f"[{g['prioridade']}] {g['tipo']}: {g['mensagem'][:90]}")
            url = ""
            if gh_pronto:
                base_cmd = gh + ["issue", "create", "--title", titulo, "--body-file", str(arq)]
                cod, saida = _rodar(base_cmd + ["--label", "bug"], cwd=pasta, timeout=60)
                if cod != 0:     # label inexistente no repo: tenta sem label
                    cod, saida = _rodar(base_cmd, cwd=pasta, timeout=60)
                if cod == 0:
                    url = next((p for p in saida.split() if p.startswith("http")), "")
                else:
                    achados.append(_t(f"{iid}: gh falhou, ficou só o arquivo local", f"{iid}: gh failed, local file only", en))
            idx[g["assinatura"]] = {"id": iid, "arquivo": _rel(pasta, arq), "aberta": True, "vez": vez,
                                    "criada_em": _agora(), "github": url, "grupo": g["id"]}
            novas.append({"id": iid, "grupo": g["id"], "titulo": titulo, "prioridade": g["prioridade"],
                          "arquivo": _rel(pasta, arq), "github": url, "hipotese": hip.get("causa", ""),
                          "arquivo_provavel": g.get("arquivo", ""), "exemplo": g.get("exemplo", "")})
        if gh_motivo:
            achados.append(gh_motivo)
        if novas or not arq_idx.exists():
            _gravar_json(arq_idx, idx)
        return _base("passou" if not novas else "aviso",
                     _t(f"{len(novas)} issue(s) nova(s)", f"{len(novas)} new issue(s)", en) +
                     (_t(f", {adiados} adiada(s) pelo limite", f", {adiados} postponed by the limit", en) if adiados else ""),
                     achados, novas=novas, adiados=adiados, github_motivo=gh_motivo,
                     relatorio=_rel(pasta, _bspa(pasta, "issues")) if novas else "")
    except Exception as exc:
        return _base("aviso", str(exc), novas=[], adiados=0)


def fechar_issue(pasta, id_issue, en=False):
    """Marca a issue local como fechada (o grupo pode abrir outra se voltar)."""
    try:
        arq_idx = _bspa(pasta, "operar", "issues.json")
        idx = _ler_json(arq_idx, {})
        for v in idx.values():
            if v.get("id") == id_issue:
                v["aberta"] = False
                v["fechada_em"] = _agora()
                _gravar_json(arq_idx, idx)
                return _base("passou", _t(f"issue {id_issue} fechada", f"issue {id_issue} closed", en))
        return _base("falhou", _t(f"issue {id_issue} não encontrada", f"issue {id_issue} not found", en))
    except Exception as exc:
        return _base("aviso", str(exc))


def _plugin_sentry():
    """Nome exato do plugin de erros no plugins.json (a Claude instala; o módulo só sugere)."""
    dados = _ler_json(Path(__file__).resolve().parent / "plugins.json", [])
    itens = dados if isinstance(dados, list) else (dados.get("plugins") or [] if isinstance(dados, dict) else [])
    for p in itens:
        if isinstance(p, dict) and str(p.get("plugin", "")).lower() == "sentry":
            return p["plugin"]
    return "sentry"


def como_agendar(en=False):
    """Uma linha: como rodar o Operar de tempos em tempos (nada é agendado aqui)."""
    return _t("Para rodar de tempos em tempos, agende no Agendador de Tarefas do Windows (ou no cron) o comando "
              "'python bspa.py operar --pasta .' na pasta do projeto, por exemplo a cada hora.",
              "To run it periodically, schedule 'python bspa.py operar --pasta .' in the project folder with Windows "
              "Task Scheduler (or cron), for example every hour.", en)


def operar(pasta, caminhos=None, github=False, en=False, ferramentas=None, limite=5, max_linhas=20000):
    """5.8.0: ler_logs -> agrupar -> hipotese -> abrir_issues -> triar(origem='operar'). Grava .bspa/operar/relatorio.md."""
    plug = [_plugin_sentry()]
    try:
        pasta = Path(pasta)
        lidos = ler_logs(pasta, caminhos, max_linhas=max_linhas, en=en)
        if lidos["situacao"] == "pulado":
            return _base("pulado", lidos["motivo"], grupos=[], issues=[], triagens=[], plugins_sugeridos=plug,
                         como_agendar=como_agendar(en))
        grp = agrupar(lidos.get("eventos") or [], pasta=pasta, en=en)
        grupos = grp.get("grupos") or []
        hips = {g["id"]: hipotese(g, pasta, en=en, ferramentas=ferramentas) for g in grupos if g.get("novo") or g.get("subiu")}
        iss = abrir_issues(pasta, grupos, github=github, limite=limite, en=en, ferramentas=ferramentas, hipoteses=hips)
        triagens = []
        for nova in iss.get("novas") or []:
            t = triar(pasta, f"{nova['titulo']}\n{nova['exemplo']}", origem="operar",
                      arquivos=[nova["arquivo_provavel"]] if nova.get("arquivo_provavel") else [], en=en)
            nova["triagem"] = t.get("id", "")
            triagens.append({"id": t.get("id", ""), "issue": nova["id"], "tipo": t.get("tipo"),
                             "equipe_dona": t.get("equipe_dona"), "proximo": t.get("proximo")})
        L = [f"# {_t('Operar', 'Operate', en)} · {_agora()}", "",
             f"- {_t('Logs lidos', 'Logs read', en)}: {', '.join(lidos.get('arquivos') or []) or '-'}",
             f"- {_t('Linhas novas', 'New lines', en)}: {lidos.get('linhas_novas', 0)}",
             f"- {_t('Erros', 'Errors', en)}: {len(lidos.get('eventos') or [])} · {_t('grupos', 'groups', en)}: {len(grupos)}",
             f"- {_t('Issues novas', 'New issues', en)}: {len(iss.get('novas') or [])}"
             + (f" ({iss.get('github_motivo')})" if iss.get("github_motivo") else ""), "",
             f"## {_t('Grupos', 'Groups', en)}", ""]
        for g in grupos:
            L.append(f"- [{g['prioridade']}] {g['tipo']}: {mascarar(g['mensagem'])[:100]} · {g['contagem']}x"
                     + (f" · `{g['arquivo']}:{g['linha']}`" if g.get("arquivo") else "")
                     + (f" · {g['anomalia']}" if g.get("anomalia") else ""))
        if triagens:
            L += ["", f"## {_t('Triagem', 'Triage', en)}", ""]
            L += [f"- {t['issue']}: {t['tipo']} -> {(t.get('proximo') or {}).get('acao')}" for t in triagens]
        L += ["", como_agendar(en), ""]
        arq_rel = _bspa(pasta, "operar", "relatorio.md")
        _gravar(arq_rel, "\n".join(L))
        novas = iss.get("novas") or []
        return _base("aviso" if novas else "passou",
                     _t(f"{len(grupos)} grupo(s) de erro, {len(novas)} issue(s) nova(s)",
                        f"{len(grupos)} error group(s), {len(novas)} new issue(s)", en) if grupos else
                     _t("logs lidos, nenhum erro novo", "logs read, no new error", en),
                     (lidos.get("achados") or []) + (iss.get("achados") or []), _rel(pasta, arq_rel),
                     grupos=grupos, issues=novas, triagens=triagens, logs=lidos.get("arquivos") or [],
                     linhas_novas=lidos.get("linhas_novas", 0), plugins_sugeridos=plug, como_agendar=como_agendar(en),
                     github_motivo=iss.get("github_motivo", ""))
    except Exception as exc:
        return _base("aviso", _t(f"operar não concluído: {exc}", f"operate not finished: {exc}", en),
                     grupos=[], issues=[], triagens=[], plugins_sugeridos=plug, como_agendar=como_agendar(en))


def resumo(resultado, en=False):
    """Texto curto para a pessoa, de uma triagem ou de uma rodada do Operar."""
    try:
        r = resultado or {}
        if "sinais" in r and "tipo" in r:
            nome = {"bug": _t("bug pontual", "point bug", en), "mudanca": _t("mudança de produto", "product change", en),
                    "indeciso": _t("indeciso", "undecided", en)}.get(r.get("tipo"), r.get("tipo"))
            sinais = ", ".join(f"{s['sinal']} ({'+' if s['lado'] == 'bug' else '-'}{s['peso']})" for s in r.get("sinais") or [])
            linhas = [_t(f"Triagem {r.get('id', '')}: {nome}, confiança {float(r.get('confianca') or 0):.0%}.",
                         f"Triage {r.get('id', '')}: {nome}, confidence {float(r.get('confianca') or 0):.0%}.", en),
                      _t(f"Sinais: {sinais or 'nenhum'}.", f"Signals: {sinais or 'none'}.", en),
                      _t(f"Equipe dona: {r.get('equipe_dona') or 'sem dona única'}.",
                         f"Owner team: {r.get('equipe_dona') or 'no single owner'}.", en)]
            p = r.get("proximo") or {}
            if p.get("texto"):
                linhas.append(p["texto"] + (_t(" (provisório: padrão seguro)", " (provisional: safe default)", en) if p.get("provisorio") else ""))
            if p.get("comando"):
                linhas.append(p["comando"])
            return "\n".join(linhas)
        if "plugins_sugeridos" in r:
            if r.get("situacao") == "pulado":
                return _t(f"Operar pulado: {r.get('motivo')}.", f"Operate skipped: {r.get('motivo')}.", en)
            linhas = [_t(f"Operar: {r.get('motivo')}.", f"Operate: {r.get('motivo')}.", en)]
            for i in r.get("issues") or []:
                linhas.append(f"- {i['id']} {i['titulo']}" + (f" -> {i['github']}" if i.get("github") else ""))
            if r.get("relatorio"):
                linhas.append(_t(f"Relatório: {r['relatorio']}", f"Report: {r['relatorio']}", en))
            return "\n".join(linhas)
        return str(r.get("motivo") or "")
    except Exception as exc:
        return str(exc)


if __name__ == "__main__":     # uso direto para conferência: python bspa_operar.py operar|triar ...
    if len(sys.argv) >= 3 and sys.argv[1] == "operar":
        print(resumo(operar(sys.argv[2])))
    elif len(sys.argv) >= 4 and sys.argv[1] == "triar":
        print(resumo(triar(sys.argv[2], " ".join(sys.argv[3:]))))
