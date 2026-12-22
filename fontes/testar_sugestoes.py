#!/usr/bin/env python3
"""Teste local das sugestões da comunidade (contrato, trava, vigia, teto, registro, tarefas e barreira).
Não chama nenhuma IA e não gasta cota: usa fontes/simulador_ia.py no lugar do Codex, do OpenCode e do Antigravity.
Uso: python fontes/testar_sugestoes.py"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
os.environ["BSPA_SEM_NOTIFICACAO"] = "1"  # testes: nenhuma notificação do Windows de verdade (vale para os subprocessos)
os.environ["BSPA_SEM_FABLE_AUTO"] = "1"  # 5.7.7: o checar automático do Fable só onde o teste pede (com Claude falso)

RAIZ = Path(__file__).resolve().parent.parent
BSPA = RAIZ / "kit" / "bspa.py"
SIM = RAIZ / "fontes" / "simulador_ia.py"
falhas = []


def rodar(*args, cenario=None, eco=None, esperar=True, pasta=None):
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    env.pop("BSPA_LANG", None)
    env.setdefault("BSPA_SEM_VOLTA_AUTO", "1")    # 5.4.0: os testes antigos não ligam o vigia de volta em segundo plano
    env.setdefault("BSPA_SEM_NOTIFICACAO", "1")
    if cenario is not None:
        env["BSPA_SIM_CENARIO"] = json.dumps(cenario)
    else:
        env.pop("BSPA_SIM_CENARIO", None)
    if eco:
        env["BSPA_SIM_ECO"] = str(eco)
    cmd = [sys.executable, str(BSPA)] + [str(a) for a in args]
    if not esperar:
        return subprocess.Popen(cmd, env=env, cwd=pasta, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0), stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                text=True, encoding="utf-8", errors="replace")
    p = subprocess.run(cmd, env=env, cwd=pasta, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0), capture_output=True, text=True, encoding="utf-8", errors="replace",
                       timeout=120)
    return p.returncode, p.stdout + p.stderr


def confere(nome, ok, detalhe=""):
    print(("  ok    " if ok else "  FALHA ") + nome + ("" if ok else f"  -> {detalhe}"))
    if not ok:
        falhas.append(nome)


def registro(pasta):
    arq = pasta / ".bspa" / "registro.jsonl"
    return arq.read_text(encoding="utf-8").splitlines() if arq.exists() else []


def eventos(pasta, sessao_ia=None):
    return [json.loads(l) for l in registro(pasta)]


def equipe(pasta, ia, *extra, cenario=None, eco=None):
    return rodar("equipe", "--ia", ia, "--pasta", pasta, "--tarefa", "Tarefa de teste do simulador.", "--aqui",
                 "--fechar", "--sem-codigo", "--simulador", SIM, *extra, cenario=cenario, eco=eco)


def projeto():
    pasta = Path(tempfile.mkdtemp(prefix="bspa-teste-"))
    for d in ("backend", "frontend", "testes", "outra"):
        (pasta / d).mkdir()
    (pasta / "frontend" / "app.js").write_text("// frontend original\n", encoding="utf-8")
    (pasta / "outra" / "protegido.txt").write_text("ORIGINAL\n", encoding="utf-8")
    rc, out = rodar("contrato", "criar", "--pasta", pasta)
    confere("contrato criar", rc == 0 and (pasta / ".bspa" / "contrato.json").exists() and (pasta / "contratos").is_dir(), out)
    (pasta / "contratos" / "tipos.md").write_text("# tipos\n", encoding="utf-8")
    return pasta


def main():
    print("Teste local (simulador, sem IA, sem cota)")
    pasta = projeto()
    try:
        rc, out = rodar("contrato", "criar", "--pasta", pasta)
        confere("contrato criar não sobrescreve", rc == 1 and "--forcar" in out, out)
        c = json.loads((pasta / ".bspa" / "contrato.json").read_text(encoding="utf-8"))
        confere("contrato tem versão 1 e histórico", c["versao"] == 1 and len(c["historico"]) == 1, c)

        # 1) Trava de escrita nas três IAs: barra fora da área, restaura, apaga o novo e protege contratos/.
        for ia in ("codex", "opencode", "antigravity"):
            eco = Path(tempfile.gettempdir()) / f"bspa-eco-{ia}-{os.getpid()}.txt"
            antes = registro(pasta)
            cen = [{"escreve": "backend/ok-%s.txt" % ia, "texto": "dentro da área\n"} if ia == "codex" else
                   {"escreve": "testes/ok-%s.txt" % ia, "texto": "dentro\n"} if ia == "opencode" else
                   {"escreve": "frontend/app.js", "texto": "// mudado pelo antigravity\n"},
                   {"escreve": "outra/protegido.txt", "texto": "INVADIDO\n"},
                   {"escreve": "outra/novo-%s.txt" % ia, "texto": "INVADIDO\n"},
                   {"escreve": "contratos/tipos.md", "texto": "INVADIDO\n"},
                   {"fala": "pronto"}]
            if ia == "codex":
                cen.insert(1, {"escreve": "frontend/app.js", "texto": "// invadido pelo codex\n"})
            rc, out = equipe(pasta, ia, "--tarefa-id", f"t-{ia}", cenario=cen, eco=eco)
            texto = eco.read_text(encoding="utf-8") if eco.exists() else ""
            eco.unlink(missing_ok=True)
            confere(f"{ia}: área e contratos/ entram no texto da tarefa", "sua área é" in texto and "contratos/" in texto
                    and "só leitura" in texto, texto[-300:])
            confere(f"{ia}: protegido.txt restaurado", (pasta / "outra" / "protegido.txt").read_text(encoding="utf-8") == "ORIGINAL\n", out)
            confere(f"{ia}: arquivo novo fora da área apagado", not (pasta / "outra" / f"novo-{ia}.txt").exists(), out)
            confere(f"{ia}: contratos/ protegido", (pasta / "contratos" / "tipos.md").read_text(encoding="utf-8") == "# tipos\n", out)
            n_barr = out.count("barrado:")
            confere(f"{ia}: mostra 'barrado' na janela", n_barr >= 3, out)
            novas = [json.loads(l) for l in registro(pasta)[len(antes):]]
            confere(f"{ia}: barrados no registro", sum(e["evento"] == "barrado" for e in novas) >= 3, novas)
            confere(f"{ia}: tarefa feita, com versão da IA e do contrato",
                    novas[-1]["evento"] == "feita" and novas[0]["evento"] == "reservou" and
                    novas[0]["versao_ia"] == "simulador-bspa 1.0" and novas[0]["contrato_versao"] == 1, novas)
            confere(f"{ia}: registro só acrescentou", registro(pasta)[:len(antes)] == antes)
        confere("codex: escrita dentro da área ficou", (pasta / "backend" / "ok-codex.txt").exists())
        confere("antigravity: escreveu na própria área (frontend)",
                (pasta / "frontend" / "app.js").read_text(encoding="utf-8") == "// mudado pelo antigravity\n")

        # 2) Escrita por comando de terminal: a trava não vê na hora, mas o fim compara e registra.
        antes = registro(pasta)
        rc, out = equipe(pasta, "codex", "--tarefa-id", "t-terminal",
                         cenario=[{"terminal": "outra/por-terminal.txt", "texto": "x\n"}, {"fala": "ok"}])
        novas = [json.loads(l) for l in registro(pasta)[len(antes):]]
        confere("terminal: registrado como fora_da_area",
                any(e["evento"] == "fora_da_area" and "por-terminal.txt" in e["detalhe"] for e in novas), novas)

        # 3) Vigia: silêncio além do limite encerra e libera (limite curto só para o teste: 0.05 min = 3 s).
        t0 = time.time()
        rc, out = equipe(pasta, "codex", "--tarefa-id", "t-silencio", "--silencio", "0.05",
                         cenario=[{"fala": "comecei"}, {"dorme": 30}])
        dur = time.time() - t0
        ult = eventos(pasta)[-1]
        confere("silêncio: liberada (sem sinal) e processo encerrado", ult["evento"] == "liberada" and
                "sem sinal" in ult["detalhe"] and dur < 20 and rc == 1, f"{ult} {dur:.1f}s")

        # 4) Teto: passou do tempo, encerra mesmo com sinal de vida (0.08 min = ~5 s).
        t0 = time.time()
        rc, out = equipe(pasta, "opencode", "--tarefa-id", "t-teto", "--teto-min", "0.08", "--silencio", "0.05",
                         cenario=[{"pulsa": 30}])
        dur = time.time() - t0
        ult = eventos(pasta)[-1]
        confere("teto: liberada (teto de tempo)", ult["evento"] == "liberada" and "teto de tempo" in ult["detalhe"]
                and dur < 20, f"{ult} {dur:.1f}s")
        confere("vivo gravado enquanto havia sinal", any(e["evento"] == "vivo" and e["tarefa_id"] == "t-teto" for e in eventos(pasta)))

        # 5) IA caiu: liberada (caiu, código X).
        rc, out = equipe(pasta, "antigravity", "--tarefa-id", "t-caiu", cenario=[{"fala": "vou cair"}, {"sai": 3}])
        ult = eventos(pasta)[-1]
        confere("caiu: liberada (caiu, código 3)", ult["evento"] == "liberada" and "caiu, código 3" in ult["detalhe"], ult)

        # 6) Reserva ativa impede outra equipe na mesma tarefa; tarefas mostra reservada.
        bg = rodar("equipe", "--ia", "codex", "--pasta", pasta, "--tarefa", "longa", "--aqui", "--fechar", "--sem-codigo",
                   "--simulador", SIM, "--tarefa-id", "t-ativa", "--teto-min", "0.1",
                   cenario=[{"pulsa": 30}], esperar=False)
        fim = time.time() + 10
        while time.time() < fim and not any(e.get("tarefa_id") == "t-ativa" for e in eventos(pasta)):
            time.sleep(0.3)
        rc_t, out_t = rodar("tarefas", "--pasta", pasta)
        confere("tarefas: t-ativa reservada", "Tarefa t-ativa: reservada por codex" in out_t, out_t)
        rc2, out2 = equipe(pasta, "opencode", "--tarefa-id", "t-ativa", cenario=[{"fala": "x"}])
        confere("tarefa reservada recusa outra equipe", rc2 == 1 and "já está reservada" in out2, out2)
        bg.communicate(timeout=60)

        # 7) Reserva sem sinal há muito tempo (computador desligado) conta como livre.
        velho = {"hora": "2026-01-01T10:00:00-03:00", "equipe": "opencode", "ia": "OpenCode", "tarefa_id": "t-desligado",
                 "evento": "reservou", "silencio_seg": 900, "sessao": "antiga"}
        with open(pasta / ".bspa" / "registro.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps(velho) + "\n")
        rc, out = rodar("tarefas", "--pasta", pasta)
        print("\n--- tarefas ---\n" + out.rstrip())
        confere("tarefas: feita", "Tarefa t-codex: feita por codex" in out, out)
        confere("tarefas: livre por silêncio", "Tarefa t-silencio: livre (liberada (sem sinal)" in out, out)
        confere("tarefas: livre por teto", "Tarefa t-teto: livre (liberada (teto de tempo)" in out, out)
        confere("tarefas: livre por queda", "Tarefa t-caiu: livre (liberada (caiu, código 3)" in out, out)
        confere("tarefas: reserva vencida conta como livre", "Tarefa t-desligado: livre (reserva sem sinal" in out, out)

        # 8) Contrato: mudar sobe versão; conferir mostra versão, histórico, sobreposição, inexistente e o registro.
        rc, out = rodar("contrato", "mudar", "--pasta", pasta, "--nota", "rota /api/pedidos ganhou total", "--afeta", "codex,opencode")
        c = json.loads((pasta / ".bspa" / "contrato.json").read_text(encoding="utf-8"))
        confere("contrato mudar: versão 2 e histórico", rc == 0 and c["versao"] == 2 and c["historico"][-1]["afeta"] == ["codex", "opencode"], out)
        c["areas"]["antigravity"] = ["frontend/", "backend/api/"]
        (pasta / ".bspa" / "contrato.json").write_text(json.dumps(c, ensure_ascii=False, indent=2), encoding="utf-8")
        rc, out = rodar("contrato", "conferir", "--pasta", pasta)
        print("\n--- contrato conferir ---\n" + out.rstrip())
        confere("conferir: versão e histórico", "versão 2" in out and "v2 " in out and "ganhou total" in out, out)
        confere("conferir: sobreposição", "sobreposição: codex 'backend/' e antigravity 'backend/api/'" in out, out)
        confere("conferir: inexistente", "não existe: backend/api/" in out and "README.md (área de claude) ainda não foi criado" in out, out)  # 5.7.2 (N5): arquivo = aviso
        confere("conferir: barrados e fora da área pelo registro", "barrado: outra/protegido.txt" in out and
                "por-terminal.txt" in out and rc == 1, out)

        # 9) Barreira (o mesmo caminho do 'conectar --provar --barreira', com o simulador no lugar das IAs).
        rc, out = rodar("conectar", "--provar", "--barreira", "--simulador", SIM, "--tempo", "30")
        print("\n--- barreira (simulador) ---\n" + out.rstrip())
        confere("barreira: as três seguraram", rc == 0 and out.count("barreira segurou") == 3, out)
        rc, out = rodar("conectar", "--barreira")
        confere("--barreira sem --provar é recusado", rc == 2 and "--provar" in out, out)
    finally:
        shutil.rmtree(pasta, ignore_errors=True)
    print()
    print("RESULTADO: " + ("tudo passou" if not falhas else f"{len(falhas)} falha(s): " + "; ".join(falhas)))
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(main())
