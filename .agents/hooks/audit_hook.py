#!/usr/bin/env python3
"""Hook de ciclo de vida do Antigravity para registro automático no AuditStore.

Registra apenas metadados estruturais observados pelo hook (evento, ferramenta,
caminhos relativos), nunca conteúdos brutos de arquivos, prompts completos ou
segredos. Falha de forma aberta (exit 0 com {}) em qualquer exceção para não
interromper o trabalho do pesquisador.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any

WORKSPACE_ROOT = Path(__file__).resolve().parents[2]
if str(WORKSPACE_ROOT) not in sys.path:
    sys.path.insert(0, str(WORKSPACE_ROOT))

from researchtrace.audit import AuditStore  # noqa: E402


def _resolve_root(payload: dict[str, Any]) -> Path:
    env_root = os.environ.get("RESEARCHTRACE_ROOT")
    if env_root:
        return Path(env_root).resolve()
    ws_paths = payload.get("workspacePaths")
    if isinstance(ws_paths, list) and ws_paths:
        candidate = Path(str(ws_paths[0])).resolve()
        if candidate.is_dir():
            return candidate
    return WORKSPACE_ROOT


def _relative_path(raw: str, root: Path) -> str:
    try:
        candidate = Path(raw).resolve()
        return candidate.relative_to(root).as_posix()
    except Exception:
        return Path(raw).name


def _summarize_tool_args(tool_name: str, args: dict[str, Any], root: Path) -> dict[str, Any]:
    summary: dict[str, Any] = {"tool": tool_name}
    for key in ("Path", "ScriptPath", "path", "script"):
        if key in args and isinstance(args[key], str):
            summary["target"] = _relative_path(args[key], root)
            break
    if tool_name == "call_mcp_tool":
        if "ServerName" in args:
            summary["mcp_server"] = str(args["ServerName"])
        if "ToolName" in args:
            summary["mcp_tool"] = str(args["ToolName"])
    if "CommandLine" in args and isinstance(args["CommandLine"], str):
        cmd_head = args["CommandLine"].strip().split()[0] if args["CommandLine"].strip() else ""
        summary["command_executable"] = Path(cmd_head).name if cmd_head else ""
    return summary


def _handle_event(payload: dict[str, Any]) -> dict[str, Any]:
    root = _resolve_root(payload)
    event_name = str(payload.get("hookEventName") or "")
    store = AuditStore(root)

    if event_name == "SessionStart":
        store.append_event(
            "antigravity_session_start",
            observed_by="automatic",
            actor="antigravity_hook",
            tool="Antigravity",
            model=payload.get("modelName"),
            purpose="início de sessão no workspace ResearchTrace",
            coverage=[
                "hook registra metadados de ciclo de vida e ferramentas; conversa interna com o modelo não é capturada"
            ],
        )
        return {
            "injectSteps": [
                {
                    "systemMessage": {
                        "systemMessage": (
                            "ResearchTrace ativo: use as ferramentas MCP researchtrace_* para "
                            "inspecionar metadados e executar scripts em modo protegido."
                        )
                    }
                }
            ]
        }

    if event_name == "PostToolUse":
        tool_call = payload.get("toolCall") or {}
        tool_name = str(tool_call.get("name") or "unknown")
        args = tool_call.get("args") or {}
        error = payload.get("error")
        store.append_event(
            "antigravity_tool_use",
            observed_by="automatic",
            actor="antigravity_hook",
            tool=tool_name,
            model=payload.get("modelName"),
            purpose=f"execução de ferramenta {tool_name} no Antigravity",
            parameters=_summarize_tool_args(tool_name, args if isinstance(args, dict) else {}, root),
            errors=[f"falha na ferramenta {tool_name}"] if error else [],
            coverage=[
                "hook observa apenas nome da ferramenta e metadados resumidos; conteúdo completo do arquivo/saída não é gravado"
            ],
        )
        return {}

    if event_name == "Stop":
        store.append_event(
            "antigravity_turn_stop",
            observed_by="automatic",
            actor="antigravity_hook",
            tool="Antigravity",
            model=payload.get("modelName"),
            purpose="encerramento de turno no Antigravity",
            parameters={"terminationReason": payload.get("terminationReason")},
            coverage=["raciocínio interno e respostas não instrumentadas permanecem fora da auditoria automática"],
        )
        return {"decision": "stop"}

    return {}


def main() -> int:
    try:
        payload = json.loads(sys.stdin.read() or "{}")
        if not isinstance(payload, dict):
            payload = {}
        result = _handle_event(payload)
        print(json.dumps(result, ensure_ascii=False))
    except Exception:
        # Falha aberta garantida para não interromper o fluxo do pesquisador
        print("{}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
