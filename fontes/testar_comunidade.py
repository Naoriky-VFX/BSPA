#!/usr/bin/env python3
"""Teste local das melhorias de 19/12 (sugestões da comunidade no dev.to): --afeta obrigatório, devolução gravada,
teto de cota por equipe, prompt de cada rodada guardado e arquivos compartilhados movidos para contratos/ sem edição.
Não chama nenhuma IA e não gasta cota: usa fontes/simulador_ia.py.
Uso: python fontes/testar_comunidade.py"""
import hashlib
import json
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from testar_sugestoes import rodar, confere, equipe, eventos, falhas  # noqa: E402
import os
os.environ["BSPA_SEM_NOTIFICACAO"] = "1"  # testes: nenhuma notificação do Windows de verdade (vale para os subprocessos)
os.environ["BSPA_SEM_FABLE_AUTO"] = "1"  # 5.7.7: o checar automático do Fable só onde o teste pede (com Claude falso)


def projeto():
    pasta = Path(tempfile.mkdtemp(prefix="bspa-comunidade-"))
    for d in ("backend", "frontend", "testes"):
        (pasta / d).mkdir()
    rc, out = rodar("contrato", "criar", "--pasta", pasta)
    assert rc == 0, out
    arq = pasta / ".bspa" / "contrato.json"
    c = json.loads(arq.read_text(encoding="utf-8"))
    c["areas"] = {"claude": ["contratos/"], "codex": ["backend/"], "antigravity": ["frontend/"], "opencode": ["testes/"]}
    arq.write_text(json.dumps(c, ensure_ascii=False, indent=2), encoding="utf-8")
    return pasta


def main():
    print("Teste local das melhorias da comunidade (simulador, sem IA, sem cota)")
    pasta = projeto()
    try:
        # E1) --afeta obrigatório; 'nenhuma' de propósito; não mistura.
        print("\n--- E1: --afeta obrigatório ---")
        rc, out = rodar("contrato", "mudar", "--pasta", pasta, "--nota", "sem afeta")
        confere("mudar sem --afeta é recusado", rc != 0 and "--afeta" in out, out)
        rc, out = rodar("contrato", "mudar", "--pasta", pasta, "--nota", "só comentário", "--afeta", "nenhuma")
        c = json.loads((pasta / ".bspa" / "contrato.json").read_text(encoding="utf-8"))
        confere("--afeta nenhuma aceita e grava lista vazia", rc == 0 and c["versao"] == 2 and c["historico"][-1]["afeta"] == [], out)
        rc, out = rodar("contrato", "mudar", "--pasta", pasta, "--nota", "x", "--afeta", "nenhuma,codex")
        confere("nenhuma misturada com equipe é recusada", rc != 0, out)
        rc, out = rodar("contrato", "mudar", "--pasta", pasta, "--nota", "rota nova", "--afeta", "codex,opencode")
        c = json.loads((pasta / ".bspa" / "contrato.json").read_text(encoding="utf-8"))
        confere("--afeta com equipes continua igual", rc == 0 and c["historico"][-1]["afeta"] == ["codex", "opencode"], out)

        # E6) prompt de cada rodada guardado e apontado no registro.
        print("\n--- E6: prompt de cada rodada ---")
        rc, out = equipe(pasta, "codex", "--tarefa-id", "t1", cenario=[{"fala": "pronto"}])
        res = [e for e in eventos(pasta) if e.get("evento") == "reservou" and e.get("tarefa_id") == "t1"]
        prompt = (pasta / res[0]["prompt"]) if res and res[0].get("prompt") else None
        confere("registro aponta o prompt da rodada", bool(prompt) and prompt.is_file(), res)
        confere("prompt guardado é o que a equipe recebeu (tarefa + área)", bool(prompt) and prompt.is_file() and
                "Tarefa de teste do simulador." in prompt.read_text(encoding="utf-8") and
                "backend/" in prompt.read_text(encoding="utf-8"), out)
        confere("registro guarda IA, modelo e versão junto", bool(res) and res[0].get("versao_ia") == "simulador-bspa 1.0"
                and res[0].get("modelo") and res[0].get("prompt_hash"), res)

        # E2) devolução gravada e junta à tarefa quando a equipe reabre.
        print("\n--- E2: devolução gravada ---")
        rc, out = rodar("devolver", "--pasta", pasta, "--equipe", "codex", "--tarefa-id", "t1",
                        "--falhou", "a rota /api/pedidos devolve 500 sem o campo total", "--teste", "npm test pedidos",
                        "--arquivo", "backend/pedidos.js", "--reproduzir", "POST /api/pedidos com carrinho vazio")
        dev = pasta / ".bspa" / "devolucoes" / "t1.md"
        texto = dev.read_text(encoding="utf-8") if dev.exists() else ""
        confere("devolver grava .bspa/devolucoes/t1.md com o que falhou", rc == 0 and "devolve 500" in texto and
                "npm test pedidos" in texto and "backend/pedidos.js" in texto, out)
        rc, out = rodar("tarefas", "--pasta", pasta)
        confere("tarefas mostra devolvida com o motivo", "devolvida na revisão" in out and "devolve 500" in out, out)
        rc, out = equipe(pasta, "codex", "--tarefa-id", "t1", cenario=[{"fala": "corrigido"}])
        res = [e for e in eventos(pasta) if e.get("evento") == "reservou" and e.get("tarefa_id") == "t1"]
        ptxt = (pasta / res[-1]["prompt"]).read_text(encoding="utf-8") if res and res[-1].get("prompt") else ""
        confere("reabrir a tarefa junta só o motivo gravado", "VOLTOU DA REVISÃO FINAL" in ptxt and "devolve 500" in ptxt, ptxt[-400:])
        rc, out = equipe(pasta, "codex", "--tarefa-id", "t1", cenario=[{"fala": "de novo"}])
        res = [e for e in eventos(pasta) if e.get("evento") == "reservou" and e.get("tarefa_id") == "t1"]
        ptxt = (pasta / res[-1]["prompt"]).read_text(encoding="utf-8") if res and res[-1].get("prompt") else ""
        confere("depois de feita, a devolução não volta à tarefa", "VOLTOU DA REVISÃO FINAL" not in ptxt, ptxt[-300:])
        rc, out = rodar("devolver", "--pasta", pasta, "--equipe", "codex", "--tarefa-id", "t1", "--falhou", "  ")
        confere("devolver sem o que falhou é recusado", rc != 0, out)

        # E5) teto de cota: o Codex começa em 30% e o stream mostra 45%; teto de 10 pontos encerra.
        print("\n--- E5: teto de cota por equipe ---")
        cotas = {"codex": {"rate_limits": {"primary": {"used_percent": 30, "window_minutes": 300, "resets_in_seconds": 7200}},
                           "hora": "2026-12-19T12:00:00-03:00"}}
        (pasta / ".bspa" / "cotas.json").write_text(json.dumps(cotas), encoding="utf-8")
        rl = {"primary": {"used_percent": 45, "window_minutes": 300, "resets_in_seconds": 7000}}
        rc, out = equipe(pasta, "codex", "--tarefa-id", "t-cota", "--teto-cota", "10",
                         cenario=[{"fala": "trabalhando"}, {"rate_limits": rl}, {"dorme": 3}, {"fala": "não devia chegar aqui"}])
        lib = [e for e in eventos(pasta) if e.get("tarefa_id") == "t-cota" and e.get("evento") == "liberada"]
        confere("passou do teto de cota: encerra e libera", rc == 1 and "teto de cota" in out and lib and lib[-1]["motivo"] == "teto", out[-600:])
        (pasta / ".bspa" / "cotas.json").write_text(json.dumps(cotas), encoding="utf-8")
        rl2 = {"primary": {"used_percent": 35, "window_minutes": 300, "resets_in_seconds": 7000}}
        rc, out = equipe(pasta, "codex", "--tarefa-id", "t-cota2", "--teto-cota", "10",
                         cenario=[{"rate_limits": rl2}, {"fala": "terminei"}])
        confere("abaixo do teto: termina normal", rc == 0 and "pontos de cota (teto" not in out, out[-400:])
        # Duas janelas: a da semana começa mais cheia (30%) e a de 5h (5%) sobe 20 pontos; a conta é por janela.
        cotas2 = {"codex": {"rate_limits": {"primary": {"used_percent": 5, "window_minutes": 300, "resets_in_seconds": 7200},
                                            "secondary": {"used_percent": 30, "window_minutes": 10080, "resets_in_seconds": 400000}},
                            "hora": "2026-12-19T12:00:00-03:00"}}
        (pasta / ".bspa" / "cotas.json").write_text(json.dumps(cotas2), encoding="utf-8")
        rl3 = {"primary": {"used_percent": 25, "window_minutes": 300, "resets_in_seconds": 7000},
               "secondary": {"used_percent": 31, "window_minutes": 10080, "resets_in_seconds": 399000}}
        rc, out = equipe(pasta, "codex", "--tarefa-id", "t-cota4", "--teto-cota", "10",
                         cenario=[{"rate_limits": rl3}, {"dorme": 3}, {"fala": "não devia chegar aqui"}])
        confere("conta por janela: a de 5h subiu 20 pontos e encerra", rc == 1 and "gastou 20 pontos" in out, out[-500:])
        rc, out = equipe(pasta, "opencode", "--tarefa-id", "t-cota3", "--teto-cota", "10", cenario=[{"fala": "ok"}])
        confere("IA sem cota informada: avisa e segue só com o teto de tempo", rc == 0 and "não é informada" in out, out[-400:])

        # E7) arquivo de uma equipe usado por outra: acha, move sem editar, sobe a versão.
        print("\n--- E7: compartilhados para contratos/ ---")
        (pasta / "backend" / "tipos.js").write_text("export const Pedido = {id: 0, total: 0};\n", encoding="utf-8")
        (pasta / "backend" / "server.js").write_text("import { Pedido } from './tipos.js';\n", encoding="utf-8")
        (pasta / "frontend" / "app.js").write_text("import { Pedido } from '../backend/tipos.js';\n", encoding="utf-8")
        (pasta / "frontend" / "estilo.css").write_text("body{}\n", encoding="utf-8")
        # A página só CARREGA o server.js do backend: isso é ligação da página, não arquivo compartilhado (caso do Neonflix real).
        (pasta / "frontend" / "index.html").write_text('<link href="estilo.css"><script src="app.js"></script>'
                                                       '<script src="../backend/server.js"></script>\n', encoding="utf-8")
        antes = hashlib.sha1((pasta / "backend" / "tipos.js").read_bytes()).hexdigest()
        rc, out = rodar("contrato", "compartilhados", "--pasta", pasta)
        confere("acha o arquivo do backend usado pelo frontend (e só ele)", rc == 0 and "backend/tipos.js" in out
                and "estilo.css" not in out and "server.js" not in out.split("Para mover")[0], out)
        rc, out = rodar("contrato", "conferir", "--pasta", pasta)
        confere("conferir avisa dos compartilhados sem contar como problema", "backend/tipos.js" in out and "Aviso" in out, out)
        rc, out = rodar("contrato", "compartilhados", "--pasta", pasta, "--mover")
        confere("mover sem --afeta é recusado", rc != 0 and "--afeta" in out and (pasta / "backend" / "tipos.js").exists(), out)
        rc, out = rodar("contrato", "compartilhados", "--pasta", pasta, "--mover", "--afeta", "codex,antigravity")
        novo = pasta / "contratos" / "backend" / "tipos.js"
        c = json.loads((pasta / ".bspa" / "contrato.json").read_text(encoding="utf-8"))
        confere("move para contratos/ com o conteúdo idêntico", rc == 0 and novo.is_file() and
                not (pasta / "backend" / "tipos.js").exists() and hashlib.sha1(novo.read_bytes()).hexdigest() == antes, out)
        confere("sobe a versão com a nota e as afetadas", "movido sem edição" in c["historico"][-1]["mudou"]
                and c["historico"][-1]["afeta"] == ["codex", "antigravity"], c["historico"][-1])
        confere("lista os arquivos que precisam do caminho novo", "frontend/app.js" in out and "backend/server.js" in out, out)
        confere("não editou quem importava", "'../backend/tipos.js'" in (pasta / "frontend" / "app.js").read_text(encoding="utf-8"), "")
        confere("fora de repositório git: não tenta commit", "Commit" not in out and "commit" not in out, out)
    finally:
        shutil.rmtree(pasta, ignore_errors=True)
    if shutil.which("git"):
        testar_commit_da_mudanca()
    print("\nRESULTADO: " + ("tudo passou" if not falhas else f"{len(falhas)} falha(s): " + "; ".join(falhas)))
    return 1 if falhas else 0


def _g(pasta, *args):
    import subprocess
    r = subprocess.run(["git", *args], cwd=str(pasta), capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.stdout.strip()


def _projeto_git():
    pasta = projeto()
    (pasta / "backend" / "tipos.js").write_text("export const Pedido = {id: 0, total: 0};\n", encoding="utf-8")
    (pasta / "frontend" / "app.js").write_text("import { Pedido } from '../backend/tipos.js';\n", encoding="utf-8")
    _g(pasta, "init", "-q")
    _g(pasta, "config", "user.name", "teste")
    _g(pasta, "config", "user.email", "teste@exemplo.invalid")
    _g(pasta, "add", "-A")
    _g(pasta, "commit", "-q", "-m", "inicio")
    return pasta


def testar_commit_da_mudanca():
    """E10 (20/12): num repositório git limpo, --mover faz um commit só com a mudança de pasta; com alteração pendente, não
    mistura e só avisa."""
    print("\n--- E10: commit só com a mudança de pasta ---")
    pasta = _projeto_git()
    try:
        rc, out = rodar("contrato", "compartilhados", "--pasta", pasta, "--mover", "--afeta", "antigravity")
        log = _g(pasta, "log", "--oneline")
        mudou = _g(pasta, "show", "--name-status", "-M", "--format=", "HEAD")
        confere("repositório limpo: faz o commit da mudança de pasta", rc == 0 and len(log.splitlines()) == 2
                and "bspa: move sem edição" in log and "Commit" in out, out + "\n" + log)
        confere("o commit traz o arquivo como mudança de pasta sem edição (R100)",
                "R100\tbackend/tipos.js\tcontratos/backend/tipos.js" in mudou, mudou)
        confere("o commit não leva edição de código de equipe", "frontend/app.js" not in mudou, mudou)
        confere("depois do commit não sobra nada pendente na pasta", _g(pasta, "status", "--porcelain") == "", _g(pasta, "status"))
    finally:
        shutil.rmtree(pasta, ignore_errors=True)
    pasta = _projeto_git()
    try:
        (pasta / "frontend" / "app.js").write_text("import { Pedido } from '../backend/tipos.js';\n// mexi\n", encoding="utf-8")
        rc, out = rodar("contrato", "compartilhados", "--pasta", pasta, "--mover", "--afeta", "antigravity")
        log = _g(pasta, "log", "--oneline")
        confere("com alteração pendente: move, não faz commit e avisa", rc == 0 and len(log.splitlines()) == 1
                and "não fiz commit" in out and (pasta / "contratos" / "backend" / "tipos.js").is_file(), out + "\n" + log)
    finally:
        shutil.rmtree(pasta, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
