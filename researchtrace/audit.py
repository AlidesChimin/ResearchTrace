"""Núcleo local de registro, hash e exportação da trilha de auditoria.

O módulo não tenta inferir atividades que não observa. Campos declarados pelo
pesquisador, relatos de agentes e eventos observados automaticamente são
marcados separadamente. Os estatutos indicam a origem do registro e não
constituem garantia criptográfica de identidade ou autoria.
"""
from __future__ import annotations

import csv
import fcntl
import hashlib
import json
import os
import re
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Iterator

SENSITIVE_KEY_RE = re.compile(
    r"(?:pass(word)?|senha|secret|token|api[_-]?key|credential|credencial|private[_-]?key|access[_-]?key|dsn|conninfo)",
    re.IGNORECASE,
)
SENSITIVE_VALUE_RE = re.compile(
    r"(?:-----BEGIN .* PRIVATE KEY-----|sk-[A-Za-z0-9_-]{12,}|postgresql://[^\s@]+@[^\s]+)",
    re.IGNORECASE,
)
REDACTED = "[REDACTED]"
VALID_OBSERVED_BY = {"automatic", "researcher_declared", "agent_reported", "inference"}
RESEARCHTRACE_TOOLS = {
    "ResearchTrace runner",
    "ResearchTrace Explorer",
    "mcp_server",
    "researchtrace_status",
    "researchtrace_list_sources",
    "researchtrace_inspect_source",
    "researchtrace_record_activity",
    "researchtrace_run_script",
    "researchtrace_verify_audit",
    "researchtrace_generate_report",
    "researchtrace_open_explorer",
    "antigravity_hook",
    "run_command",
    "write_file",
    "edit_file",
    "read_file",
    "call_mcp_tool",
}


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def sanitize_value(value: Any, key: str = "") -> Any:
    """Sanitiza estruturas JSON sem ocultar campos científicos comuns."""
    if SENSITIVE_KEY_RE.search(key):
        return REDACTED
    if isinstance(value, dict):
        return {str(k): sanitize_value(v, str(k)) for k, v in value.items()}
    if isinstance(value, list):
        return [sanitize_value(v, key) for v in value]
    if isinstance(value, tuple):
        return [sanitize_value(v, key) for v in value]
    if isinstance(value, str) and SENSITIVE_VALUE_RE.search(value):
        return SENSITIVE_VALUE_RE.sub(REDACTED, value)
    if isinstance(value, (str, int, float, bool)) or value is None:
        return value
    return str(value)


def _canonical(value: dict[str, Any]) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


class AuditStore:
    """Armazena eventos em JSONL com encadeamento SHA-256 local e bloqueio de escrita."""

    def __init__(self, root: Path | str) -> None:
        self.root = Path(root).resolve()
        self.audit_dir = self.root / "audit"
        self.events_path = self.audit_dir / "events.jsonl"
        self.lock_path = self.audit_dir / ".events.lock"
        self.manifest_path = self.audit_dir / "manifest.json"
        self.audit_dir.mkdir(parents=True, exist_ok=True)

    @contextmanager
    def _locked(self) -> Iterator[None]:
        """Serializa acessos concorrentes de escrita/leitura consistente entre processos."""
        with self.lock_path.open("a+", encoding="utf-8") as lock_file:
            fcntl.flock(lock_file.fileno(), fcntl.LOCK_EX)
            try:
                yield
            finally:
                fcntl.flock(lock_file.fileno(), fcntl.LOCK_UN)

    def _relative(self, path: Path) -> str:
        try:
            return path.resolve().relative_to(self.root).as_posix()
        except ValueError:
            return path.name

    def _last_state(self) -> tuple[str | None, int]:
        if not self.events_path.exists():
            return None, 0
        previous: str | None = None
        count = 0
        with self.events_path.open("r", encoding="utf-8") as stream:
            for line_number, line in enumerate(stream, 1):
                if not line.strip():
                    continue
                try:
                    data = json.loads(line)
                except json.JSONDecodeError as exc:
                    raise ValueError(f"Evento JSON inválido na linha {line_number}") from exc
                previous = data.get("event_hash")
                count = int(data.get("sequence_number") or count + 1)
        return previous, count

    def append_event(
        self,
        event_type: str,
        *,
        activity_id: str | None = None,
        observed_by: str = "automatic",
        actor: str = "researcher",
        tool: str | None = None,
        model: str | None = None,
        tool_version: str | None = None,
        research_stage: str | None = None,
        request: str | None = None,
        purpose: str | None = None,
        sources: Iterable[dict[str, Any]] | None = None,
        scripts_suggested: Iterable[str] | None = None,
        scripts_executed: Iterable[str] | None = None,
        parameters: dict[str, Any] | None = None,
        results: dict[str, Any] | None = None,
        errors: Iterable[str] | None = None,
        artifacts: Iterable[dict[str, Any]] | None = None,
        agent_context: dict[str, Any] | None = None,
        validation: str = "not_recorded",
        coverage: Iterable[str] | None = None,
    ) -> dict[str, Any]:
        if observed_by not in VALID_OBSERVED_BY:
            raise ValueError(f"observed_by inválido: {observed_by!r}")
        with self._locked():
            previous_hash, last_seq = self._last_state()
            event: dict[str, Any] = {
                "sequence_number": last_seq + 1,
                "event_id": str(uuid.uuid4()),
                "activity_id": activity_id or str(uuid.uuid4()),
                "timestamp_utc": utc_now(),
                "event_type": event_type,
                "observed_by": observed_by,
                "actor": actor,
                "tool": tool,
                "model": model,
                "tool_version": tool_version,
                "research_stage": research_stage,
                "researcher_request": request,
                "purpose": purpose,
                "sources": list(sources or []),
                "scripts_suggested": list(scripts_suggested or []),
                "scripts_executed": list(scripts_executed or []),
                "parameters": parameters or {},
                "results": results or {},
                "errors": list(errors or []),
                "artifacts": list(artifacts or []),
                "agent_context": agent_context or {},
                "validation": validation,
                "coverage_limitations": list(coverage or []),
            }
            event = sanitize_value(event)
            event["previous_event_hash"] = previous_hash
            event["event_hash"] = hashlib.sha256(_canonical(event).encode("utf-8")).hexdigest()
            with self.events_path.open("a", encoding="utf-8") as stream:
                stream.write(_canonical(event) + "\n")
                stream.flush()
                os.fsync(stream.fileno())
            return event

    def record_artifact(
        self,
        path: Path | str,
        *,
        role: str = "output",
        accessible_to_agent: bool = True,
        protected_location: bool = False,
        artifact_id: str | None = None,
    ) -> dict[str, Any]:
        target = Path(path).resolve()
        if not target.is_file():
            raise FileNotFoundError(target)
        return {
            "artifact_id": artifact_id or f"art_{uuid.uuid4().hex[:8]}",
            "path": target.name if protected_location else self._relative(target),
            "role": role,
            "sha256": sha256_file(target),
            "size_bytes": target.stat().st_size,
            "accessible_to_agent": accessible_to_agent,
            "protected_location": protected_location,
        }

    def read_events(self) -> list[dict[str, Any]]:
        if not self.events_path.exists():
            return []
        events: list[dict[str, Any]] = []
        with self._locked():
            with self.events_path.open("r", encoding="utf-8") as stream:
                for line_number, line in enumerate(stream, 1):
                    if not line.strip():
                        continue
                    try:
                        events.append(json.loads(line))
                    except json.JSONDecodeError as exc:
                        raise ValueError(f"Evento JSON inválido na linha {line_number}") from exc
        return events

    def verify_chain(
        self,
        *,
        check_artifacts: bool = True,
        protected_runs_dir: Path | str | None = None,
    ) -> dict[str, Any]:
        immutability_note = (
            "A cadeia SHA-256 verifica consistência interna e detecta corrupção ou "
            "edição parcial no meio do arquivo; não garante imutabilidade, não detecta "
            "remoção de eventos finais sem marcador externo e não impede reconstrução "
            "integral do arquivo local."
        )
        if not self.events_path.exists():
            return {
                "valid": True,
                "chain_valid": True,
                "artifacts_all_intact": True,
                "events": 0,
                "errors": [],
                "artifact_warnings": [],
                "artifact_statuses": [],
                "immutability_note": immutability_note,
            }

        errors: list[str] = []
        artifact_warnings: list[str] = []
        artifact_statuses: list[dict[str, Any]] = []
        previous: str | None = None
        valid_events = 0

        with self._locked():
            raw_lines = self.events_path.read_text(encoding="utf-8").splitlines()

        parsed_events: list[dict[str, Any]] = []
        purged_keys: set[tuple[str, str]] = set()
        for line_number, line in enumerate(raw_lines, 1):
            if not line.strip():
                continue
            try:
                event = json.loads(line)
            except json.JSONDecodeError as exc:
                errors.append(f"linha {line_number}: JSON corrompido ({exc.msg})")
                continue
            parsed_events.append(event)
            if event.get("event_type") == "retention_cleanup":
                for item in event.get("results", {}).get("purged_artifacts", []):
                    purged_keys.add(
                        (str(item.get("run_id") or ""), str(item.get("sha256") or ""))
                    )

        if protected_runs_dir is not None:
            prot_base: Path | None = Path(protected_runs_dir).resolve()
        else:
            from .runner import default_protected_runs_dir

            default_prot = default_protected_runs_dir(self.root)
            prot_base = default_prot if default_prot.is_dir() else None

        artifact_index: dict[str, dict[str, str]] = {}
        if prot_base is not None:
            idx_file = prot_base / ".artifact_index.json"
            if idx_file.is_file():
                try:
                    loaded_idx = json.loads(idx_file.read_text(encoding="utf-8"))
                    if isinstance(loaded_idx, dict):
                        artifact_index = loaded_idx
                except Exception:
                    artifact_index = {}

        for event in parsed_events:
            valid_events += 1
            seq = event.get("sequence_number")
            if seq is not None and seq != valid_events:
                errors.append(
                    f"evento {valid_events}: sequence_number esperado {valid_events}, encontrado {seq}"
                )
            if event.get("previous_event_hash") != previous:
                errors.append(f"evento {valid_events}: hash anterior divergente")
            supplied = event.get("event_hash")
            unsigned = dict(event)
            unsigned.pop("event_hash", None)
            expected = hashlib.sha256(_canonical(unsigned).encode("utf-8")).hexdigest()
            if supplied != expected:
                errors.append(f"evento {valid_events}: hash do evento divergente")
            previous = supplied

            if check_artifacts:
                run_id = str(event.get("results", {}).get("run_id") or "")
                for artifact in event.get("artifacts", []):
                    expected_sha = str(artifact.get("sha256") or "")
                    art_label = str(artifact.get("artifact_id") or artifact.get("path") or "desconhecido")
                    if not expected_sha and not artifact.get("protected_location"):
                        artifact_statuses.append({"event": valid_events, "artifact": art_label, "status": "unverifiable"})
                        continue
                    if (run_id, expected_sha) in purged_keys or ("", expected_sha) in purged_keys:
                        artifact_statuses.append({"event": valid_events, "artifact": art_label, "status": "purged_by_retention"})
                        continue
                    if artifact.get("protected_location"):
                        art_id = str(artifact.get("artifact_id") or "")
                        rel_name = str(
                            artifact_index.get(run_id, {}).get(art_id)
                            or artifact.get("local_name")
                            or artifact.get("path")
                            or ""
                        )
                        local_sha = expected_sha
                        if prot_base and run_id and not local_sha:
                            det_file = prot_base / run_id / ".researcher_details.json"
                            if det_file.is_file():
                                try:
                                    det_data = json.loads(det_file.read_text(encoding="utf-8"))
                                    for item in det_data.get("artifacts", []):
                                        if item.get("artifact_id") == art_id:
                                            local_sha = str(item.get("sha256") or "")
                                            break
                                except Exception:
                                    local_sha = ""
                        if prot_base and run_id and rel_name and not rel_name.startswith("art_") and local_sha:
                            candidate = (prot_base / run_id / rel_name).resolve()
                            if not candidate.is_file():
                                artifact_statuses.append({"event": valid_events, "artifact": art_label, "status": "missing"})
                                artifact_warnings.append(f"evento {valid_events}: artefato protegido ausente ({art_label})")
                            elif sha256_file(candidate) != local_sha:
                                artifact_statuses.append({"event": valid_events, "artifact": art_label, "status": "modified"})
                                errors.append(f"evento {valid_events}: artefato protegido alterado ({art_label})")
                            else:
                                artifact_statuses.append({"event": valid_events, "artifact": art_label, "status": "intact"})
                        else:
                            artifact_statuses.append({"event": valid_events, "artifact": art_label, "status": "unverifiable"})
                        continue

                    rel = artifact.get("path")
                    if not rel:
                        artifact_statuses.append({"event": valid_events, "artifact": art_label, "status": "unverifiable"})
                        continue
                    candidate = (self.root / str(rel)).resolve()
                    try:
                        candidate.relative_to(self.root)
                    except ValueError:
                        artifact_statuses.append({"event": valid_events, "artifact": art_label, "status": "unverifiable"})
                        continue
                    if not candidate.is_file():
                        artifact_statuses.append({"event": valid_events, "artifact": art_label, "status": "missing"})
                        artifact_warnings.append(f"evento {valid_events}: artefato ausente ({rel})")
                    elif sha256_file(candidate) != expected_sha:
                        artifact_statuses.append({"event": valid_events, "artifact": art_label, "status": "modified"})
                        errors.append(f"evento {valid_events}: artefato alterado após registro ({rel})")
                    else:
                        artifact_statuses.append({"event": valid_events, "artifact": art_label, "status": "intact"})

        chain_valid = not any(
            ("JSON corrompido" in e or "sequence_number" in e or "hash anterior" in e or "hash do evento" in e)
            for e in errors
        )
        all_intact = all(s["status"] in ("intact", "purged_by_retention") for s in artifact_statuses)
        return {
            "valid": not errors,
            "chain_valid": chain_valid,
            "artifacts_all_intact": all_intact,
            "instrument_copies_checked": False,
            "inputs_checked": False,
            "events": valid_events,
            "errors": errors,
            "artifact_warnings": artifact_warnings,
            "artifact_statuses": artifact_statuses,
            "immutability_note": immutability_note,
        }

    def export(self, output_dir: Path | str) -> dict[str, str]:
        destination = Path(output_dir).resolve()
        destination.mkdir(parents=True, exist_ok=True)
        events = self.read_events()
        json_path = destination / "audit_events.json"
        csv_path = destination / "audit_events.csv"
        md_path = destination / "ai_usage_statement.md"
        json_path.write_text(json.dumps(events, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        columns = [
            "sequence_number",
            "event_id",
            "activity_id",
            "timestamp_utc",
            "event_type",
            "observed_by",
            "actor",
            "tool",
            "model",
            "tool_version",
            "research_stage",
            "purpose",
            "validation",
            "event_hash",
        ]
        with csv_path.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=columns)
            writer.writeheader()
            for event in events:
                writer.writerow({key: event.get(key) for key in columns})
        md_path.write_text(self._statement(events), encoding="utf-8")
        return {"json": str(json_path), "csv": str(csv_path), "markdown": str(md_path)}

    def _statement(self, events: list[dict[str, Any]]) -> str:
        ai_tools: set[str] = set()
        rt_components: set[str] = set()
        models: set[str] = set()
        versions: set[str] = set()
        stages: set[str] = set()
        purposes: set[str] = set()
        suggested: set[str] = set()
        executed: set[str] = set()
        refused: list[str] = []
        validations: set[str] = set()
        limitations: set[str] = set()
        by_obs: dict[str, int] = {}

        for e in events:
            tool = str(e.get("tool") or "").strip()
            if tool:
                if tool in RESEARCHTRACE_TOOLS or tool.startswith("researchtrace_"):
                    rt_components.add(tool)
                else:
                    ai_tools.add(tool)
            if e.get("model"):
                models.add(str(e["model"]))
            if e.get("tool_version"):
                versions.add(str(e["tool_version"]))
            if e.get("research_stage"):
                stages.add(str(e["research_stage"]))
            if e.get("purpose"):
                purposes.add(str(e["purpose"]))
            for s in e.get("scripts_suggested", []):
                suggested.add(str(s))
            if e.get("event_type") == "operation_refused":
                refused.append(str(e.get("purpose") or e.get("parameters", {}).get("attempted_script") or "operação recusada"))
            else:
                for s in e.get("scripts_executed", []):
                    executed.add(str(s))
            if e.get("validation"):
                validations.add(str(e["validation"]))
            for item in e.get("coverage_limitations", []):
                limitations.add(str(item))
            obs = str(e.get("observed_by") or "não informado")
            by_obs[obs] = by_obs.get(obs, 0) + 1

        obs_summary = ", ".join(f"{k}: {v}" for k, v in sorted(by_obs.items())) or "nenhum"
        lines = [
            "# Declaração de utilização de inteligência artificial",
            "",
            "Rascunho revisável gerado a partir dos eventos locais do ResearchTrace. O pesquisador deve revisar e validar este texto antes de qualquer submissão ou publicação; este documento não certifica conformidade jurídica automática.",
            "",
            "## Identificação das ferramentas e componentes",
            "",
            f"- Ambientes/ferramentas de IA registrados: **{', '.join(sorted(ai_tools)) if ai_tools else 'não informada nos registros'}**",
            f"- Modelos registrados: **{', '.join(sorted(models)) if models else 'não informado nos registros'}**",
            f"- Versões registradas: **{', '.join(sorted(versions)) if versions else 'não informada nos registros'}**",
            f"- Componentes do ResearchTrace e ferramentas de ambiente: **{', '.join(sorted(rt_components)) if rt_components else 'não registrados'}**",
            "",
            "## Escopo, procedimentos e validação",
            "",
            f"- Etapas da pesquisa informadas: **{'; '.join(sorted(stages)) if stages else 'não informadas nos registros'}**",
            f"- Finalidades registradas: **{'; '.join(sorted(purposes)) if purposes else 'não registradas'}**",
            f"- Procedimentos/scripts sugeridos: **{', '.join(sorted(suggested)) if suggested else 'nenhum registrado'}**",
            f"- Códigos efetivamente executados: **{', '.join(sorted(executed)) if executed else 'nenhum registrado'}**",
            f"- Operações/tentativas recusadas: **{len(refused)}**",
            f"- Estatutos de origem dos registros (`observed_by`): **{obs_summary}** (total: {len(events)} evento(s); indica origem do registro, não prova criptográfica de autoria)",
            f"- Estados de validação registrados (computacional ou humana, conforme o valor): **{', '.join(sorted(validations)) if validations else 'não registrado'}**",
            "- Responsabilidade pelo conteúdo final: **pesquisador responsável**.",
            "",
            "## Limitações de cobertura e revisão",
            "",
            "- As exportações devem ser revisadas pelo pesquisador antes de compartilhamento, pois expressões regulares não garantem detecção de toda informação confidencial.",
        ]
        if limitations:
            lines.extend(f"- {item}" for item in sorted(limitations))
        else:
            lines.append("- Nenhuma limitação específica registrada nos eventos; isso não significa cobertura total.")
        lines.append("")
        return "\n".join(lines)


def create_project_layout(root: Path | str) -> None:
    base = Path(root)
    for relative in ("audit", "results", "results/released", "runs", "config", "prompts"):
        (base / relative).mkdir(parents=True, exist_ok=True)
