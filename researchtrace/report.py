"""Relatórios legíveis a partir dos eventos do AuditStore."""
from __future__ import annotations

from pathlib import Path

from . import __version__
from .audit import RESEARCHTRACE_TOOLS, AuditStore


def generate_report(root: Path | str, output: Path | str | None = None) -> Path:
    store = AuditStore(root)
    events = store.read_events()
    verification = store.verify_chain()
    output_path = Path(output) if output else Path(root) / "results" / "audit_report.md"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    ai_tools = sorted(
        {
            str(e["tool"])
            for e in events
            if e.get("tool") and str(e["tool"]) not in RESEARCHTRACE_TOOLS and not str(e["tool"]).startswith("researchtrace_")
        }
    )
    rt_tools = sorted(
        {
            str(e["tool"])
            for e in events
            if e.get("tool") and (str(e["tool"]) in RESEARCHTRACE_TOOLS or str(e["tool"]).startswith("researchtrace_"))
        }
    )
    models = sorted({str(e["model"]) for e in events if e.get("model")})
    suggested = sorted({str(s) for e in events for s in e.get("scripts_suggested", [])})
    executed = sorted({str(s) for e in events if e.get("event_type") != "operation_refused" for s in e.get("scripts_executed", [])})
    refused_count = sum(1 for e in events if e.get("event_type") == "operation_refused")

    statuses = verification.get("artifact_statuses", [])
    intact_items = [s for s in statuses if s["status"] == "intact"]
    modified_items = [s for s in statuses if s["status"] == "modified"]
    missing_items = [s for s in statuses if s["status"] == "missing"]
    purged_items = [s for s in statuses if s["status"] == "purged_by_retention"]
    unverifiable_items = [s for s in statuses if s["status"] == "unverifiable"]

    lines = [
        "# Relatório de utilização e auditabilidade da IA",
        "",
        f"Documento gerado pelo ResearchTrace {__version__}. A revisão final e a declaração de responsabilidade pertencem ao pesquisador.",
        "",
        "## 1. Consistência da cadeia de eventos",
        "",
        f"- Eventos registrados: **{verification['events']}**",
        f"- Cadeia SHA-256: **{'válida' if verification.get('chain_valid') else 'inválida'}**",
        f"- Ambientes/ferramentas de IA registrados: **{', '.join(ai_tools) if ai_tools else 'nenhum'}**",
        f"- Modelos de IA registrados: **{', '.join(models) if models else 'não informado'}**",
        f"- Componentes internos/ambiente: **{', '.join(rt_tools) if rt_tools else 'nenhum'}**",
        f"- Scripts sugeridos: **{', '.join(suggested) if suggested else 'nenhum'}**",
        f"- Scripts efetivamente executados: **{', '.join(executed) if executed else 'nenhum'}**",
        f"- Operações/tentativas recusadas: **{refused_count}**",
        f"- Nota de integridade: {verification['immutability_note']}",
        "",
        "## 2. Integridade dos artefatos verificáveis",
        "",
        f"- Todos os artefatos verificados íntegros: **{'sim' if verification.get('artifacts_all_intact') else 'não'}**",
        f"- Artefatos íntegros (`intact`): **{len(intact_items)}**",
        f"- Artefatos alterados (`modified`): **{len(modified_items)}**",
        "",
        "## 3. Artefatos ausentes ou eliminados por retenção",
        "",
        f"- Artefatos ausentes inesperadamente (`missing`): **{len(missing_items)}**",
        f"- Artefatos eliminados por retenção registrada (`purged_by_retention`): **{len(purged_items)}**",
        "",
        "## 4. Elementos não verificáveis e escopo da conferência",
        "",
        f"- Artefatos não verificáveis neste contexto (`unverifiable`): **{len(unverifiable_items)}**",
        "- Cópias preservadas de instrumentos em `instruments/` conferidas automaticamente por `verify`: **não** (`instrument_copies_checked=false`)",
        "- Arquivos originais de entradas (`inputs_sha256`) re-hasheados automaticamente por `verify`: **não** (`inputs_checked=false`)",
        "",
        "## 5. Eventos",
        "",
        "| # | Data UTC | Tipo | Observado por | Finalidade | Ferramenta | Validação |",
        "|---|---|---|---|---|---|---|",
    ]
    for event in events:
        seq = event.get("sequence_number", "-")
        purpose = str(event.get("purpose") or "não declarado").replace("|", "\\|")
        obs = str(event.get("observed_by") or "não informado")
        lines.append(
            f"| {seq} | {event.get('timestamp_utc', '')} | {event.get('event_type', '')} | "
            f"{obs} | {purpose} | {event.get('tool') or 'não registrado'} | {event.get('validation', '')} |"
        )
    if verification["errors"]:
        lines.extend(["", "## Erros de integridade", "", *[f"- {error}" for error in verification["errors"]]])
    if verification.get("artifact_warnings"):
        lines.extend(
            [
                "",
                "## Avisos sobre artefatos",
                "",
                *[f"- {warning}" for warning in verification["artifact_warnings"]],
            ]
        )
    lines.extend(
        [
            "",
            "## Limitações de cobertura",
            "",
            "O relatório só cobre eventos efetivamente registrados. Operações realizadas fora do processo instrumentado, mensagens internas do modelo de IA, armazenamento pelo provedor e canais não observados não são inferidos nem certificados.",
            "",
        ]
    )
    output_path.write_text("\n".join(lines), encoding="utf-8")
    return output_path
