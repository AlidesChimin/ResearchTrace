"""Servidor MCP (Model Context Protocol) local do ResearchTrace via stdio.

Implementado em Python padrão (sem dependência obrigatória de pacotes externos)
com suporte a JSON-RPC 2.0 delimitado por quebra de linha ou Content-Length.
Nunca aceita credenciais, nunca retorna linhas brutas de dados por padrão e
executa scripts apenas em modo protegido com saída restritiva e identificadores opacos.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import shutil
import subprocess
import sys
from dataclasses import asdict
from pathlib import Path
from typing import Any, BinaryIO

from . import __version__
from .audit import AuditStore
from .report import generate_report
from .reused.autenticacao_gui import sanitizar_mensagem_erro
from .runner import load_local_canaries, run_script
from .sources import infer_source_type, inspect_source

PROTOCOL_VERSION = "2024-11-05"
FORBIDDEN_CREDENTIAL_KEYS = {
    "usuario",
    "user",
    "username",
    "login",
    "senha",
    "password",
    "passwd",
    "pwd",
    "dsn",
    "conninfo",
}

TOOL_DEFINITIONS: list[dict[str, Any]] = [
    {
        "name": "researchtrace_status",
        "description": (
            "Verifica o estado do ResearchTrace no workspace, integridade da cadeia SHA-256, "
            "disponibilidade de bubblewrap e dependências opcionais (openpyxl, psycopg, tkinter)."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {},
            "additionalProperties": False,
        },
    },
    {
        "name": "researchtrace_list_sources",
        "description": (
            "Lista fontes de dados no workspace e fontes externas registradas (com identificadores "
            "opacos para fontes fora do workspace), sem ler seus conteúdos."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "directory": {
                    "type": "string",
                    "description": "Subdiretório relativo ao workspace (padrão: raiz do workspace).",
                }
            },
            "additionalProperties": False,
        },
    },
    {
        "name": "researchtrace_inspect_source",
        "description": (
            "Inspeciona apenas metadados estruturais de uma fonte local ou de um source_id "
            "externo registrado (colunas, tabelas, abas, SHA-256). Nunca retorna registros individuais."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "Caminho relativo ao workspace ou source_id opaco (ex: src_001).",
                }
            },
            "required": ["path"],
            "additionalProperties": False,
        },
    },
    {
        "name": "researchtrace_record_activity",
        "description": (
            "Registra atividade relatada pelo agente ou declarada pelo pesquisador (solicitação, "
            "etapa, finalidade, script sugerido ou validação). Distingue relatos de observação automática."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "event_type": {"type": "string"},
                "tool": {"type": "string"},
                "model": {"type": "string"},
                "tool_version": {"type": "string"},
                "research_stage": {"type": "string"},
                "purpose": {"type": "string"},
                "request": {"type": "string"},
                "scripts_suggested": {
                    "type": "array",
                    "items": {"type": "string"},
                },
                "observed_by": {
                    "type": "string",
                    "enum": ["agent_reported", "researcher_declared", "inference"],
                    "default": "agent_reported",
                },
                "validation": {"type": "string", "default": "not_recorded"},
                "coverage": {
                    "type": "array",
                    "items": {"type": "string"},
                },
            },
            "required": ["event_type", "purpose"],
            "additionalProperties": False,
        },
    },
    {
        "name": "researchtrace_run_script",
        "description": (
            "Executa um script Python do workspace no modo protegido (bubblewrap, rede isolada, "
            "área protegida fora do workspace e retorno estritamente opaco sem vazar nomes ou contagens)."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "script": {
                    "type": "string",
                    "description": "Caminho relativo ao workspace do script Python.",
                },
                "inputs": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Caminhos relativos ou source_ids opacos das entradas autorizadas.",
                },
                "timeout": {"type": "integer", "default": 60},
            },
            "required": ["script"],
            "additionalProperties": False,
        },
    },
    {
        "name": "researchtrace_verify_audit",
        "description": "Verifica a cadeia SHA-256, sequência dos eventos e integridade dos artefatos.",
        "inputSchema": {
            "type": "object",
            "properties": {},
            "additionalProperties": False,
        },
    },
    {
        "name": "researchtrace_generate_report",
        "description": "Gera o relatório Markdown de auditoria e a declaração revisável de uso de IA.",
        "inputSchema": {
            "type": "object",
            "properties": {},
            "additionalProperties": False,
        },
    },
    {
        "name": "researchtrace_open_explorer",
        "description": (
            "Abre o Explorador Visual local para o pesquisador selecionar fontes, revisar saídas "
            "protegidas ou configurar autenticação PostgreSQL fora do chat."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {},
            "additionalProperties": False,
        },
    },
]


class ResearchTraceMCPServer:
    """Servidor MCP local sem credenciais em contexto e com contenção opaca por padrão."""

    def __init__(
        self,
        root: Path | str,
        *,
        protected_runs_dir: Path | str | None = None,
    ) -> None:
        self.root = Path(root).resolve()
        self.store = AuditStore(self.root)
        self.protected_runs_dir = protected_runs_dir

    def _load_external_sources(self) -> dict[str, str]:
        registry = self.root / "config" / "external_sources.json"
        if not registry.is_file():
            return {}
        try:
            data = json.loads(registry.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return {str(k): str(v) for k, v in data.items()}
        except Exception:
            pass
        return {}

    def _resolve_source_or_workspace(self, ref: str) -> tuple[Path, str | None]:
        ext_map = self._load_external_sources()
        if ref in ext_map:
            target = Path(ext_map[ref]).resolve()
            if not target.is_file():
                raise FileNotFoundError(f"Fonte externa registrada não encontrada: {ref}")
            return target, ref
        candidate = self._resolve_in_workspace(ref)
        return candidate, None

    def _load_local_canaries(self) -> list[str]:
        return load_local_canaries(self.root)

    def _sanitize_client_error(self, message: str) -> str:
        """Remove caminhos absolutos e credenciais das mensagens de erro devolvidas ao agente."""
        cleaned = sanitizar_mensagem_erro(message)
        cleaned = cleaned.replace(str(self.root), "<workspace>")
        cleaned = cleaned.replace(str(Path.home()), "<home>")
        return cleaned

    def _record_refusal(self, tool_name: str, reason: str, attempted: str | None = None) -> None:
        params: dict[str, Any] = {"execution_phase": "refused", "refused_tool": tool_name}
        if attempted:
            params["attempted_target"] = Path(attempted).name
        self.store.append_event(
            "operation_refused",
            observed_by="automatic",
            actor="mcp_server",
            tool=tool_name,
            purpose=f"operação recusada: {reason}",
            parameters=params,
            results={"execution_status": "refused", "execution_phase": "refused"},
            errors=[reason],
            validation="not_recorded",
            coverage=["operação bloqueada pela política do servidor MCP; nenhum código foi executado"],
        )

    def _is_header_confirmed_locally(self, target: Path) -> bool:
        reg_path = self.root / "config" / "confirmed_headers.json"
        if not reg_path.is_file():
            return False
        try:
            data = json.loads(reg_path.read_text(encoding="utf-8"))
            if isinstance(data, list):
                resolved = str(target.resolve())
                return resolved in {str(Path(p).resolve()) for p in data}
        except Exception:
            pass
        return False

    def _resolve_in_workspace(self, relative_path: str) -> Path:
        candidate = (self.root / relative_path).resolve()
        try:
            candidate.relative_to(self.root)
        except ValueError as exc:
            raise PermissionError("Acesso fora do diretório do workspace não é permitido.") from exc
        return candidate

    def _check_no_credentials(self, args: dict[str, Any]) -> None:
        for key in args:
            if key.lower() in FORBIDDEN_CREDENTIAL_KEYS:
                raise PermissionError(
                    f"Parâmetro '{key}' proibido no MCP: credenciais nunca devem ser enviadas ao agente."
                )

    def _call_tool(self, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        self._check_no_credentials(arguments)

        if name == "researchtrace_status":
            verification = self.store.verify_chain(protected_runs_dir=self.protected_runs_dir)
            return {
                "version": __version__,
                "bwrap_available": shutil.which("bwrap") is not None,
                "openpyxl_available": importlib.util.find_spec("openpyxl") is not None,
                "psycopg_available": importlib.util.find_spec("psycopg") is not None,
                "tkinter_available": importlib.util.find_spec("tkinter") is not None,
                "audit": {
                    "valid": verification["valid"],
                    "chain_valid": verification["chain_valid"],
                    "artifacts_all_intact": verification["artifacts_all_intact"],
                    "events": verification["events"],
                },
                "coverage_note": (
                    "O servidor MCP observa apenas chamadas feitas às suas próprias ferramentas. "
                    "Conversas externas no modelo e edições diretas fora dos hooks não são capturadas automaticamente."
                ),
            }

        if name == "researchtrace_list_sources":
            sub = arguments.get("directory") or "."
            base = self._resolve_in_workspace(sub)
            if not base.is_dir():
                raise FileNotFoundError("Diretório não encontrado no workspace.")
            items: list[dict[str, str]] = []
            for path in sorted(base.rglob("*")):
                if not path.is_file():
                    continue
                if any(part.startswith(".") or part in ("runs", "__pycache__") for part in path.relative_to(self.root).parts):
                    continue
                stype = infer_source_type(path)
                if stype in ("csv", "xlsx", "sqlite"):
                    items.append(
                        {
                            "path": path.relative_to(self.root).as_posix(),
                            "source_type": stype,
                        }
                    )
            for src_id, raw_path in sorted(self._load_external_sources().items()):
                items.append(
                    {
                        "path": src_id,
                        "source_type": infer_source_type(raw_path),
                        "external": "true",
                    }
                )
            return {"sources": items, "count": len(items)}

        if name == "researchtrace_inspect_source":
            target, opaque_id = self._resolve_source_or_workspace(str(arguments["path"]))
            confirmed_locally = self._is_header_confirmed_locally(target)
            info = inspect_source(
                target,
                project_root=self.root,
                include_samples=False,
                opaque_id=opaque_id,
                confirm_header=confirmed_locally,
            )
            self.store.append_event(
                "source_inspection",
                observed_by="automatic",
                actor="mcp_server",
                tool="researchtrace_inspect_source",
                purpose=f"inspeção de metadados de {info.location}",
                sources=[{"path": info.location, "sha256": info.sha256, "source_type": info.source_type}],
                coverage=["inspeção restrita a metadados estruturais; registros não retornados"],
            )
            return asdict(info)

        if name == "researchtrace_record_activity":
            raw_obs = str(arguments.get("observed_by") or "agent_reported")
            # Via MCP, o agente nunca pode registrar 'automatic' nem 'researcher_declared' direto
            observed_by = "inference" if raw_obs == "inference" else "agent_reported"
            raw_val = str(arguments.get("validation") or "not_recorded")
            if raw_obs == "researcher_declared" or raw_val in {
                "researcher_approved",
                "researcher_approved_observed",
                "gui_action_unverified_identity",
                "interactive_confirmation_unverified_identity",
            }:
                validation = f"agent_reported_claim:{raw_val}"
                extra_cov = [
                    "relato do agente sobre declaração/aprovação do pesquisador; não constitui declaração direta nem aprovação humana verificada"
                ]
            else:
                validation = raw_val
                extra_cov = []
            event = self.store.append_event(
                str(arguments["event_type"]),
                observed_by=observed_by,
                actor="agent_via_mcp",
                tool=arguments.get("tool"),
                model=arguments.get("model"),
                tool_version=arguments.get("tool_version"),
                research_stage=arguments.get("research_stage"),
                request=arguments.get("request"),
                purpose=arguments.get("purpose"),
                scripts_suggested=arguments.get("scripts_suggested"),
                validation=validation,
                coverage=(arguments.get("coverage") or ["evento relatado via MCP; conteúdo integral da conversa não observado"]) + extra_cov,
            )
            return {
                "recorded": True,
                "event_id": event["event_id"],
                "sequence_number": event["sequence_number"],
                "observed_by": event["observed_by"],
                "event_hash": event["event_hash"],
            }

        if name == "researchtrace_run_script":
            script_path = self._resolve_in_workspace(str(arguments["script"]))
            raw_inputs = arguments.get("inputs") or []
            resolved_inputs: list[Path] = []
            rel_sources: list[dict[str, str]] = []
            for idx, item in enumerate(raw_inputs, 1):
                path_obj, opaque_id = self._resolve_source_or_workspace(str(item))
                resolved_inputs.append(path_obj)
                rel_sources.append(
                    {
                        "path": f"source://{opaque_id}" if opaque_id else path_obj.relative_to(self.root).as_posix(),
                        "role": "authorized_input",
                        "input_id": f"in_{idx:03d}",
                    }
                )
            timeout = int(arguments.get("timeout") or 60)
            local_canaries = self._load_local_canaries()
            result = run_script(
                script_path,
                project_root=self.root,
                authorized_inputs=resolved_inputs,
                protected=True,
                canary_tokens=local_canaries,
                timeout=timeout,
                authorize_terminal_output=False,
                protected_runs_dir=self.protected_runs_dir,
            )
            rel_script = script_path.relative_to(self.root).as_posix()

            # Grava registro no AuditStore sem expor sha256/local_name/size_bytes de conteúdos protegidos
            opaque_artifacts = [
                {
                    "artifact_id": a.get("artifact_id"),
                    "path": a.get("artifact_id"),
                    "role": a.get("role"),
                    "accessible_to_agent": False,
                    "protected_location": True,
                    "canary_detected": a.get("canary_detected", False),
                }
                for a in result.artifacts
            ]
            ev_type = "script_execution" if result.execution_started else "operation_refused"
            exec_list = [rel_script] if result.execution_started else []
            self.store.append_event(
                ev_type,
                observed_by="automatic",
                actor="mcp_server",
                tool="researchtrace_run_script",
                sources=rel_sources,
                scripts_executed=exec_list,
                parameters={
                    "attempted_script": rel_script,
                    "execution_phase": result.execution_phase,
                    "executed_script_sha256": result.executed_script_sha256,
                    "executed_instrument_ref": result.executed_instrument_ref,
                    "inputs_sha256": result.inputs_sha256,
                    "python_version": result.python_version,
                    "relevant_libraries": result.relevant_libraries,
                    "isolation_mechanism_version": result.isolation_mechanism_version,
                },
                results={
                    "execution_status": result.execution_status,
                    "execution_phase": result.execution_phase,
                    "run_id": result.run_id,
                    "isolation": result.isolation,
                    "isolation_requested": result.isolation_requested,
                    "isolation_established": result.isolation_established,
                    "execution_started": result.execution_started,
                    "initialization_failed": result.initialization_failed,
                    "network_isolated": result.network_isolated,
                    "canary_check_status": result.canary_check_status,
                    "canary_detected": result.canary_detected,
                    "output_policy": result.output_policy,
                },
                artifacts=opaque_artifacts,
                validation="not_recorded",
                coverage=result.coverage_limitations,
            )

            # Resposta estritamente opaca devolvida ao agente MCP
            return {
                "execution_status": result.execution_status,
                "execution_phase": result.execution_phase,
                "run_id": result.run_id,
                "isolation": result.isolation,
                "isolation_established": result.isolation_established,
                "execution_started": result.execution_started,
                "initialization_failed": result.initialization_failed,
                "network_isolated": result.network_isolated,
                "canary_check_status": result.canary_check_status,
                "canary_detected": result.canary_detected,
                "output_policy": result.output_policy,
                "executed_script_sha256": result.executed_script_sha256,
                "executed_instrument_ref": result.executed_instrument_ref,
                "artifacts": opaque_artifacts,
                "coverage_limitations": result.coverage_limitations,
            }

        if name == "researchtrace_verify_audit":
            return self.store.verify_chain(protected_runs_dir=self.protected_runs_dir)

        if name == "researchtrace_generate_report":
            report_path = generate_report(self.root)
            exported = self.store.export(report_path.parent)
            return {
                "report": report_path.relative_to(self.root).as_posix(),
                "exports": {
                    k: Path(v).relative_to(self.root).as_posix()
                    for k, v in exported.items()
                },
            }

        if name == "researchtrace_open_explorer":
            if not (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):
                return {
                    "opened": False,
                    "reason": "Display gráfico indisponível neste ambiente.",
                }
            subprocess.Popen(
                [sys.executable, "-m", "researchtrace", "--root", str(self.root), "explorer"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                start_new_session=True,
            )
            return {"opened": True, "message": "Explorador Visual iniciado em janela local."}

        raise ValueError(f"Ferramenta MCP desconhecida: {name}")

    def handle_message(self, message: dict[str, Any]) -> dict[str, Any] | None:
        method = message.get("method")
        msg_id = message.get("id")
        params = message.get("params") or {}

        if msg_id is None and method and method.startswith("notifications/"):
            return None

        try:
            if method == "initialize":
                return {
                    "jsonrpc": "2.0",
                    "id": msg_id,
                    "result": {
                        "protocolVersion": PROTOCOL_VERSION,
                        "capabilities": {
                            "tools": {"listChanged": False},
                            "resources": {"listChanged": False},
                            "prompts": {"listChanged": False},
                        },
                        "serverInfo": {
                            "name": "researchtrace",
                            "version": __version__,
                        },
                    },
                }

            if method == "ping":
                return {"jsonrpc": "2.0", "id": msg_id, "result": {}}

            if method == "tools/list":
                return {"jsonrpc": "2.0", "id": msg_id, "result": {"tools": TOOL_DEFINITIONS}}

            if method == "tools/call":
                tool_name = str(params.get("name") or "")
                arguments = params.get("arguments") or {}
                if not isinstance(arguments, dict):
                    raise ValueError("Argumentos da ferramenta devem ser um objeto JSON.")
                try:
                    result_data = self._call_tool(tool_name, arguments)
                except (PermissionError, FileNotFoundError, ValueError) as exc:
                    safe_msg = self._sanitize_client_error(f"{type(exc).__name__}: {exc}")
                    attempted = str(arguments.get("script") or arguments.get("path") or "") or None
                    self._record_refusal(tool_name, safe_msg, attempted=attempted)
                    return {
                        "jsonrpc": "2.0",
                        "id": msg_id,
                        "error": {"code": -32603, "message": safe_msg},
                    }
                return {
                    "jsonrpc": "2.0",
                    "id": msg_id,
                    "result": {
                        "content": [
                            {
                                "type": "text",
                                "text": json.dumps(result_data, ensure_ascii=False, indent=2),
                            }
                        ],
                        "isError": False,
                    },
                }

            if method == "resources/list":
                return {
                    "jsonrpc": "2.0",
                    "id": msg_id,
                    "result": {
                        "resources": [
                            {
                                "uri": "researchtrace://audit/report",
                                "name": "Relatório de Auditoria",
                                "mimeType": "text/markdown",
                            },
                            {
                                "uri": "researchtrace://audit/statement",
                                "name": "Declaração de Uso de IA",
                                "mimeType": "text/markdown",
                            },
                            {
                                "uri": "researchtrace://config/project",
                                "name": "Configuração do Projeto",
                                "mimeType": "application/json",
                            },
                        ]
                    },
                }

            if method == "resources/read":
                uri = str(params.get("uri") or "")
                resource_map = {
                    "researchtrace://audit/report": (self.root / "results" / "audit_report.md", "text/markdown"),
                    "researchtrace://audit/statement": (self.root / "results" / "ai_usage_statement.md", "text/markdown"),
                    "researchtrace://config/project": (self.root / "config" / "project.json", "application/json"),
                }
                if uri not in resource_map:
                    raise ValueError(f"Recurso MCP não encontrado: {uri}")
                target, mime = resource_map[uri]
                text = target.read_text(encoding="utf-8") if target.is_file() else ""
                return {
                    "jsonrpc": "2.0",
                    "id": msg_id,
                    "result": {
                        "contents": [{"uri": uri, "mimeType": mime, "text": text}]
                    },
                }

            if method == "prompts/list":
                return {"jsonrpc": "2.0", "id": msg_id, "result": {"prompts": []}}

            return {
                "jsonrpc": "2.0",
                "id": msg_id,
                "error": {"code": -32601, "message": f"Método MCP não suportado: {method}"},
            }
        except Exception as exc:
            return {
                "jsonrpc": "2.0",
                "id": msg_id,
                "error": {
                    "code": -32603,
                    "message": self._sanitize_client_error(f"{type(exc).__name__}: {exc}"),
                },
            }


def _read_stdio_message(stream: BinaryIO) -> tuple[dict[str, Any] | None, bool]:
    while True:
        line = stream.readline()
        if not line:
            return None, False
        text = line.decode("utf-8", errors="replace").strip()
        if not text:
            continue
        if text.lower().startswith("content-length:"):
            length = int(text.split(":", 1)[1].strip())
            while True:
                header = stream.readline()
                if not header or header in (b"\r\n", b"\n"):
                    break
            body = stream.read(length)
            if not body:
                return None, True
            return json.loads(body.decode("utf-8")), True
        return json.loads(text), False


def _write_stdio_message(stream: BinaryIO, payload: dict[str, Any], *, use_content_length: bool) -> None:
    raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    if use_content_length:
        header = f"Content-Length: {len(raw)}\r\n\r\n".encode("ascii")
        stream.write(header + raw)
    else:
        stream.write(raw + b"\n")
    stream.flush()


def run_stdio_server(root: Path | str | None = None) -> int:
    server = ResearchTraceMCPServer(root or Path.cwd())
    stdin = sys.stdin.buffer
    stdout = sys.stdout.buffer
    try:
        while True:
            msg, used_cl = _read_stdio_message(stdin)
            if msg is None:
                break
            response = server.handle_message(msg)
            if response is not None:
                _write_stdio_message(stdout, response, use_content_length=used_cl)
    except KeyboardInterrupt:
        pass
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Servidor MCP local do ResearchTrace")
    default_root = Path(__file__).resolve().parents[1]
    parser.add_argument("--root", type=Path, default=default_root)
    args = parser.parse_args()
    return run_stdio_server(args.root)


if __name__ == "__main__":
    raise SystemExit(main())
