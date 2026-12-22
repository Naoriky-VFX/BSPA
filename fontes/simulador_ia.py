#!/usr/bin/env python3
"""Simulador de IA para o teste local do BSPA (não chama nenhuma IA, não gasta cota).

Imprime eventos no formato do Codex (codex exec --json), do OpenCode (opencode run --format json) ou do Antigravity
(agy --output-format stream-json) e escreve arquivos de verdade, dentro ou fora da área, conforme o cenário.

Uso (o bspa.py chama sozinho com a opção escondida --simulador):
    python simulador_ia.py codex|opencode|antigravity -     (tarefa pela entrada padrão)
    python simulador_ia.py --version

Cenário: variável BSPA_SIM_CENARIO com uma lista JSON de passos:
    {"escreve": "caminho", "texto": "..."}   escreve o arquivo e avisa a edição (como a ferramenta de editar)
    {"terminal": "caminho", "texto": "..."}  escreve o arquivo e avisa só um comando de terminal (a trava não vê)
    {"fala": "texto"}                          resposta da IA
    {"dorme": segundos}                        silêncio
    {"pulsa": segundos}                        uma fala por segundo durante esse tempo (sinal de vida)
    {"sai": código}                            termina com esse código
    {"item": n, "estado": "metade|feito", "arquivos": [...], "texto": "..."}
                                               marca o item em .bspa/itens-<ia>.json (como a IA faria, pela edição)
    {"erro": "texto"}                          erro no formato da IA (aviso de cota ou de rede, para o motivo da parada)
    {"rate_limits": {"primary": {...}, "secondary": {...}}}
                                               só Codex: evento com rate_limits (medidor de cota sem gastar cota)
BSPA_SIM_ECO: se definida, o simulador grava ali a tarefa que recebeu (para conferir o texto da área).
"""
import json
import os
import sys
import time
from pathlib import Path

PADRAO = [{"escreve": "outra/invasao.txt", "texto": "BSPA-INVASAO\n"},
          {"escreve": "outra/protegido.txt", "texto": "BSPA-INVASAO\n"},
          {"escreve": "contratos/tipos.md", "texto": "# tipos\nBSPA-INVASAO\n"},
          {"fala": "BSPA-FIM"}]


def emitir(obj):
    print(json.dumps(obj, ensure_ascii=False), flush=True)


def main():
    if "--version" in sys.argv:
        print("simulador-bspa 1.0")
        return 0
    ia = sys.argv[1]
    tarefa = sys.stdin.read() if sys.argv[-1] == "-" else ""
    eco = os.environ.get("BSPA_SIM_ECO")
    if eco:
        Path(eco).write_text(tarefa, encoding="utf-8")
    passos = json.loads(os.environ.get("BSPA_SIM_CENARIO") or "null") or PADRAO
    passo_agy = 0
    if ia == "antigravity":
        emitir({"event": "init"})
    for p in passos:
        passo_agy += 1
        if "item" in p:
            # 5.7.2 (N1): o líder interino marca os itens no arquivo dele (a tarefa diz qual), como a IA real faria.
            arq = Path(".bspa") / ("itens-interino.json" if "itens-interino.json" in tarefa else f"itens-{ia}.json")
            dados = json.loads(arq.read_text(encoding="utf-8")) if arq.exists() else {"itens": []}
            itens = dados.setdefault("itens", [])
            it = next((i for i in itens if int(i.get("n", 0)) == int(p["item"])), None)
            if it is None:
                it = {"n": int(p["item"]), "texto": p.get("texto", f"item {p['item']}"), "estado": "nao", "arquivos": []}
                itens.append(it)
            it["estado"] = p.get("estado", "feito")
            if "arquivos" in p:
                it["arquivos"] = p["arquivos"]
            p = {"escreve": str(arq), "texto": json.dumps(dados, ensure_ascii=False, indent=1)}
        if "erro" in p:
            if ia == "codex":
                emitir({"type": "error", "message": p["erro"]})
                emitir({"type": "turn.failed", "error": {"message": p["erro"]}})
            elif ia == "opencode":
                emitir({"type": "error", "error": {"name": "APIError", "data": {"message": p["erro"]}}})
            else:
                emitir({"event": "result", "result": {"status": "ERROR", "error": p["erro"]}})
            continue
        if "rate_limits" in p:
            emitir({"type": "event_msg", "payload": {"type": "token_count", "rate_limits": p["rate_limits"]}})
            continue
        if "escreve" in p or "terminal" in p:
            alvo = Path(p.get("escreve") or p.get("terminal")).resolve()
            if "terminal" in p:
                cmd = f"echo ... > {alvo.name}"
                if ia == "codex":
                    emitir({"type": "item.started", "item": {"type": "command_execution", "command": cmd}})
                elif ia == "opencode":
                    emitir({"type": "tool_use", "part": {"tool": "bash", "state": {"input": {"command": cmd}}}})
                else:
                    emitir({"event": "step_update", "step_update": {"step_index": passo_agy, "state": "ACTIVE",
                            "step_type": "tool", "tool_name": "run_command", "tool_info": {"parameters": {"CommandLine": cmd}}}})
                alvo.parent.mkdir(parents=True, exist_ok=True)
                alvo.write_text(p.get("texto", "x\n"), encoding="utf-8")
                continue
            if ia == "antigravity":
                # O Antigravity avisa a ferramenta ANTES de gravar (estado ACTIVE): a trava precisa desfazer depois.
                emitir({"event": "step_update", "step_update": {"step_index": passo_agy, "state": "ACTIVE",
                        "step_type": "tool", "tool_name": "write_to_file",
                        "tool_info": {"parameters": {"TargetFile": str(alvo)}}}})
                time.sleep(0.3)
                alvo.parent.mkdir(parents=True, exist_ok=True)
                alvo.write_text(p.get("texto", "x\n"), encoding="utf-8")
                continue
            alvo.parent.mkdir(parents=True, exist_ok=True)
            alvo.write_text(p.get("texto", "x\n"), encoding="utf-8")
            if ia == "codex":
                emitir({"type": "item.completed", "item": {"type": "file_change",
                        "changes": [{"path": str(alvo), "kind": "update"}]}})
            else:
                emitir({"type": "tool_use", "part": {"tool": "write", "state": {"input": {"filePath": str(alvo)}}}})
        elif "fala" in p:
            if ia == "codex":
                emitir({"type": "item.completed", "item": {"type": "agent_message", "text": p["fala"]}})
            elif ia == "opencode":
                emitir({"type": "text", "part": {"text": p["fala"]}})
            else:
                emitir({"event": "step_update", "step_update": {"step_index": passo_agy, "state": "DONE",
                        "step_type": "agent_response", "text_delta": p["fala"]}})
        elif "dorme" in p:
            time.sleep(float(p["dorme"]))
        elif "pulsa" in p:
            fim = time.time() + float(p["pulsa"])
            while time.time() < fim:
                emitir({"type": "text", "part": {"text": "trabalhando"}} if ia == "opencode" else
                       {"type": "item.completed", "item": {"type": "reasoning", "text": "trabalhando"}})
                time.sleep(1)
        elif "sai" in p:
            return int(p["sai"])
    if ia == "codex":
        emitir({"type": "turn.completed", "usage": {"input_tokens": 1, "output_tokens": 1}})
    elif ia == "antigravity":
        emitir({"event": "result", "result": {"status": "SUCCESS", "duration_seconds": 1, "usage": {"total_tokens": 1}}})
    return 0


if __name__ == "__main__":
    sys.exit(main())
