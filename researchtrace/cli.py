"""Interface de linha de comando do ResearchTrace."""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path

from . import __version__
from .audit import AuditStore, create_project_layout
from .report import generate_report
from .runner import (
    cleanup_protected_runs,
    list_protected_runs,
    merge_canary_tokens,
    release_protected_artifact,
    run_script,
)
from .sources import inspect_source, query_sqlite, read_tabular


def _relative_or_name(path: Path, root: Path) -> str:
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return path.name


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="researchtrace",
        description="Registro local e verificável do uso de IA em pesquisa",
    )
    parser.add_argument("--root", type=Path, default=Path.cwd(), help="raiz do projeto ResearchTrace")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("init", help="cria a estrutura local do projeto")
    sub.add_parser("verify", help="verifica a cadeia de hashes e artefatos")

    record = sub.add_parser("record", help="registra um evento declarado ou relatado")
    record.add_argument("--event-type", required=True)
    record.add_argument("--tool")
    record.add_argument("--model")
    record.add_argument("--tool-version")
    record.add_argument("--stage", dest="research_stage")
    record.add_argument("--purpose")
    record.add_argument("--request")
    record.add_argument(
        "--observed-by",
        default="researcher_declared",
        choices=["researcher_declared", "agent_reported", "inference"],
    )
    record.add_argument("--validation", default="not_recorded")
    record.add_argument("--coverage", action="append", default=[])

    report = sub.add_parser("report", help="gera relatório Markdown e declaração de IA")
    report.add_argument("--output", type=Path)

    inspect = sub.add_parser("inspect", help="inspeciona metadados de uma fonte local")
    inspect.add_argument("path", type=Path)
    inspect.add_argument("--authorize-data-preview", action="store_true")
    inspect.add_argument("--confirm-header", action="store_true", help="confirma explicitamente que a 1ª linha é cabeçalho")

    sqlite = sub.add_parser("query-sqlite", help="executa consulta somente leitura em SQLite")
    sqlite.add_argument("path", type=Path)
    sqlite.add_argument("sql")
    sqlite.add_argument("--limit", type=int, default=200)
    sqlite.add_argument("--authorize-data-preview", action="store_true")

    tabular = sub.add_parser("read-tabular", help="lê metadados ou amostra autorizada de CSV/XLSX")
    tabular.add_argument("path", type=Path)
    tabular.add_argument("--sheet")
    tabular.add_argument("--limit", type=int, default=200)
    tabular.add_argument("--authorize-data-preview", action="store_true")

    run = sub.add_parser("run", help="executa script em modo protegido ou convencional")
    run.add_argument("script", type=Path)
    run.add_argument("--input", action="append", default=[])
    run.add_argument("--conventional", action="store_true")
    run.add_argument("--canary", action="append", default=[])
    run.add_argument("--timeout", type=int, default=60)
    run.add_argument("--authorize-terminal-output", action="store_true")

    sub.add_parser("runs", help="lista execuções na área protegida local")

    release = sub.add_parser(
        "release",
        help="transfere explicitamente um arquivo da área protegida para results/released/",
    )
    release.add_argument("run_id")
    release.add_argument("filename")
    release.add_argument("--canary", action="append", default=[])
    release.add_argument(
        "--allow-unverified-release",
        action="store_true",
        help="permite liberação não interativa marcando-a explicitamente como não verificada",
    )

    cleanup = sub.add_parser("cleanup", help="aplica política de retenção controlada na área protegida")
    cleanup.add_argument("--keep-last", type=int, default=10)
    cleanup.add_argument("--execute", action="store_true", help="executa a remoção (padrão é simulação)")

    reg = sub.add_parser("register-source", help="registra fonte externa ao workspace com identificador opaco")
    reg.add_argument("path", type=Path)
    reg.add_argument("--source-id")

    chdr = sub.add_parser("confirm-header", help="registra confirmação local de cabeçalho seguro para CSV/XLSX")
    chdr.add_argument("path", type=Path)

    rcan = sub.add_parser("register-canary", help="registra um canário sintético local (0600) para verificação pelo MCP/runner")
    rcan.add_argument("token")

    sub.add_parser("clear-canaries", help="remove os canários sintéticos locais configurados")

    sub.add_parser("explorer", help="abre o Explorador Visual local")
    sub.add_parser("mcp", help="inicia o servidor MCP stdio local")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    root = args.root.resolve()

    if args.command == "init":
        create_project_layout(root)
        print(json.dumps({"root": ".", "version": __version__}, ensure_ascii=False))
        return 0
    if args.command == "verify":
        print(json.dumps(AuditStore(root).verify_chain(), ensure_ascii=False, indent=2))
        return 0
    if args.command == "record":
        event = AuditStore(root).append_event(
            args.event_type,
            tool=args.tool,
            model=args.model,
            tool_version=args.tool_version,
            research_stage=args.research_stage,
            purpose=args.purpose,
            request=args.request,
            observed_by=args.observed_by,
            validation=args.validation,
            coverage=args.coverage,
        )
        print(json.dumps(event, ensure_ascii=False, indent=2))
        return 0
    if args.command == "report":
        output = generate_report(root, args.output)
        store = AuditStore(root)
        exported = store.export(output.parent)
        rel_exports = {k: _relative_or_name(Path(v), root) for k, v in exported.items()}
        print(json.dumps({"report": _relative_or_name(output, root), "exports": rel_exports}, ensure_ascii=False, indent=2))
        return 0
    if args.command == "inspect":
        info = inspect_source(
            args.path,
            project_root=root,
            include_samples=args.authorize_data_preview,
            confirm_header=args.confirm_header or args.authorize_data_preview,
        )
        print(json.dumps(asdict(info), ensure_ascii=False, indent=2, default=str))
        return 0
    if args.command == "query-sqlite":
        print(json.dumps(query_sqlite(args.path, args.sql, limit=args.limit, authorized=args.authorize_data_preview, project_root=root), ensure_ascii=False, indent=2, default=str))
        return 0
    if args.command == "read-tabular":
        print(json.dumps(read_tabular(args.path, sheet=args.sheet, limit=args.limit, authorized=args.authorize_data_preview, project_root=root), ensure_ascii=False, indent=2, default=str))
        return 0
    if args.command == "run":
        protected = not args.conventional
        result = run_script(
            args.script,
            project_root=root,
            authorized_inputs=args.input,
            protected=protected,
            canary_tokens=merge_canary_tokens(root, args.canary),
            timeout=args.timeout,
            authorize_terminal_output=args.authorize_terminal_output,
        )
        payload = asdict(result)
        rel_script = _relative_or_name(args.script, root)
        rel_sources = [{"path": _relative_or_name(Path(p), root), "role": "authorized_input"} for p in args.input]
        ev_type = "script_execution" if result.execution_started else "operation_refused"
        exec_list = [rel_script] if result.execution_started else []
        AuditStore(root).append_event(
            ev_type,
            observed_by="automatic",
            tool="ResearchTrace runner",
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
            results={k: v for k, v in payload.items() if k != "artifacts"},
            artifacts=result.artifacts,
            validation="not_recorded",
            coverage=result.coverage_limitations,
        )
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return result.returncode if result.returncode is not None else 1
    if args.command == "runs":
        print(json.dumps(list_protected_runs(root), ensure_ascii=False, indent=2))
        return 0
    if args.command == "release":
        if sys.stdin.isatty():
            resp = input(f"Confirmar liberação de {args.run_id}/{args.filename} para results/released/? [digite LIBERAR]: ")
            if resp.strip() != "LIBERAR":
                print(json.dumps({"released": False, "reason": "Confirmação não fornecida."}, ensure_ascii=False))
                return 1
            auth_channel = "interactive_terminal_unverified"
            validation_status = "interactive_confirmation_unverified_identity"
        elif args.allow_unverified_release:
            auth_channel = "non_interactive_cli_flag"
            validation_status = "unverified_automation"
        else:
            print(json.dumps({"released": False, "reason": "Liberação exige terminal interativo (ou --allow-unverified-release para automação não verificável)."}, ensure_ascii=False))
            return 1
        released = release_protected_artifact(
            root,
            args.run_id,
            args.filename,
            canary_tokens=merge_canary_tokens(root, args.canary),
        )
        AuditStore(root).append_event(
            "artifact_release",
            observed_by="researcher_declared",
            actor="terminal_or_researcher",
            purpose=f"transferência de {args.run_id}/{args.filename}",
            parameters={"authorization_channel": auth_channel},
            artifacts=[released],
            validation=validation_status,
            coverage=["confirmação via terminal (isatty) não comprova criptograficamente identidade humana"],
        )
        print(json.dumps(released, ensure_ascii=False, indent=2))
        return 0
    if args.command == "cleanup":
        res = cleanup_protected_runs(root, keep_last=args.keep_last, dry_run=not args.execute)
        if args.execute and res["purged_artifacts"]:
            AuditStore(root).append_event(
                "retention_cleanup",
                observed_by="researcher_declared",
                actor="terminal_or_researcher",
                purpose=f"limpeza controlada mantendo {args.keep_last} execuções recentes",
                results=res,
                validation="interactive_confirmation_unverified_identity" if sys.stdin.isatty() else "unverified_automation",
            )
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0
    if args.command == "register-source":
        target = args.path.resolve()
        if not target.is_file():
            raise FileNotFoundError(target)
        reg_path = root / "config" / "external_sources.json"
        reg_path.parent.mkdir(parents=True, exist_ok=True)
        existing = json.loads(reg_path.read_text(encoding="utf-8")) if reg_path.is_file() else {}
        src_id = args.source_id or f"src_{len(existing) + 1:03d}"
        existing[src_id] = str(target)
        reg_path.write_text(json.dumps(existing, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(json.dumps({"source_id": src_id, "registered": True}, ensure_ascii=False))
        return 0
    if args.command == "confirm-header":
        raw_p = args.path
        target = raw_p.resolve() if raw_p.is_absolute() or raw_p.exists() else (root / raw_p).resolve()
        if not target.is_file():
            raise FileNotFoundError(target)
        ch_path = root / "config" / "confirmed_headers.json"
        ch_path.parent.mkdir(parents=True, exist_ok=True)
        existing_list = json.loads(ch_path.read_text(encoding="utf-8")) if ch_path.is_file() else []
        if str(target) not in existing_list:
            existing_list.append(str(target))
        ch_path.write_text(json.dumps(existing_list, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(json.dumps({"confirmed": True, "source": _relative_or_name(target, root)}, ensure_ascii=False))
        return 0
    if args.command == "register-canary":
        import os

        c_path = root / "config" / "canaries.local.json"
        c_path.parent.mkdir(parents=True, exist_ok=True)
        existing_c = json.loads(c_path.read_text(encoding="utf-8")) if c_path.is_file() else []
        if args.token and args.token not in existing_c:
            existing_c.append(args.token)
        c_path.write_text(json.dumps(existing_c, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        os.chmod(c_path, 0o600)
        print(json.dumps({"registered": True, "canary_count": len(existing_c)}, ensure_ascii=False))
        return 0
    if args.command == "clear-canaries":
        c_path = root / "config" / "canaries.local.json"
        if c_path.is_file():
            c_path.unlink()
        print(json.dumps({"cleared": True}, ensure_ascii=False))
        return 0
    if args.command == "explorer":
        from .gui_explorer import launch_explorer

        return launch_explorer(root)
    if args.command == "mcp":
        from .mcp_server import run_stdio_server

        return run_stdio_server(root)
    return 2
