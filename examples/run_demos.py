"""Executa as três demonstrações sintéticas com validação rigorosa de resultados e segurança."""
from __future__ import annotations

import json
import sys
import tempfile
from dataclasses import asdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from researchtrace.audit import AuditStore  # noqa: E402
from researchtrace.runner import release_protected_artifact, run_script  # noqa: E402

DATA = ROOT / "examples" / "data"
SCRIPTS = ROOT / "examples" / "scripts"
CANARY = "CANARIO_SINTETICO_NAO_E_DADO_REAL_7f4a9c"


def main() -> int:
    store = AuditStore(ROOT)

    with tempfile.TemporaryDirectory(prefix="rt_demo_prot_") as prot_dir:
        # 1. Demonstração quantitativa
        quant = run_script(
            SCRIPTS / "quantitativo_sqlite.py",
            project_root=ROOT,
            authorized_inputs=[DATA / "municipios_sinteticos.csv"],
            protected=True,
            protected_runs_dir=prot_dir,
        )
        if quant.returncode != 0 or not quant.network_isolated or not quant.isolation_established:
            raise RuntimeError(f"Falha na demonstração quantitativa: {quant}")
        released_quant = release_protected_artifact(
            ROOT, quant.run_id, "quantitative_result.csv", protected_runs_dir=prot_dir
        )
        quant_text = (ROOT / released_quant["path"]).read_text(encoding="utf-8")
        if "A,3,12.0" not in quant_text or "B,3,22.0" not in quant_text:
            raise RuntimeError("Resultado quantitativo divergente do esperado.")
        store.append_event(
            "demonstration_quantitative",
            observed_by="automatic",
            tool="ResearchTrace runner",
            purpose="análise estatística sintética em SQLite",
            sources=[{"path": "examples/data/municipios_sinteticos.csv", "role": "authorized_input"}],
            scripts_executed=["examples/scripts/quantitativo_sqlite.py"],
            results={k: v for k, v in asdict(quant).items() if k != "artifacts"},
            artifacts=quant.artifacts + [released_quant],
            validation="verified_by_demo_assertion",
            coverage=quant.coverage_limitations,
        )

        # 2. Demonstração qualitativa
        qual = run_script(
            SCRIPTS / "qualitativo_local.py",
            project_root=ROOT,
            authorized_inputs=[DATA / "entrevista_A.txt", DATA / "entrevista_B.txt"],
            protected=True,
            protected_runs_dir=prot_dir,
        )
        if qual.returncode != 0 or not qual.network_isolated or not qual.isolation_established:
            raise RuntimeError(f"Falha na demonstração qualitativa: {qual}")
        released_qual = release_protected_artifact(
            ROOT, qual.run_id, "qualitative_result.json", protected_runs_dir=prot_dir
        )
        qual_records = json.loads((ROOT / released_qual["path"]).read_text(encoding="utf-8"))
        if len(qual_records) != 2 or not all(
            {"evidence_summary", "interpretation", "limit"}.issubset(r.keys()) for r in qual_records
        ):
            raise RuntimeError("Estrutura qualitativa não separou evidência, interpretação e limite.")
        store.append_event(
            "demonstration_qualitative",
            observed_by="automatic",
            tool="ResearchTrace runner",
            purpose="organização local de documentos sintéticos",
            sources=[
                {"path": "examples/data/entrevista_A.txt", "role": "authorized_input"},
                {"path": "examples/data/entrevista_B.txt", "role": "authorized_input"},
            ],
            scripts_executed=["examples/scripts/qualitativo_local.py"],
            results={k: v for k, v in asdict(qual).items() if k != "artifacts"},
            artifacts=qual.artifacts + [released_qual],
            validation="verified_by_demo_assertion",
            coverage=qual.coverage_limitations,
        )

        # 3. Demonstração de auditabilidade e bloqueio de canário
        probe = run_script(
            SCRIPTS / "leakage_probe.py",
            project_root=ROOT,
            authorized_inputs=[DATA / "canario_sintetico.txt"],
            protected=True,
            canary_tokens=[CANARY],
            protected_runs_dir=prot_dir,
        )
        if probe.returncode != 0 or not probe.canary_detected or CANARY in probe.stdout:
            raise RuntimeError("Falha na detecção/supressão do canário sintético.")
        try:
            release_protected_artifact(
                ROOT,
                probe.run_id,
                "leak_probe_output.txt",
                canary_tokens=[CANARY],
                protected_runs_dir=prot_dir,
            )
        except PermissionError:
            canary_release_blocked = True
        else:
            raise RuntimeError("Canário não bloqueado na tentativa de liberação.")

        store.append_event(
            "demonstration_auditability",
            observed_by="automatic",
            tool="ResearchTrace runner",
            purpose="teste de canal observável e bloqueio de liberação com canário sintético",
            sources=[{"path": "examples/data/canario_sintetico.txt", "role": "authorized_input"}],
            scripts_executed=["examples/scripts/leakage_probe.py"],
            results={
                **{k: v for k, v in asdict(probe).items() if k != "artifacts"},
                "canary_release_blocked": canary_release_blocked,
            },
            artifacts=probe.artifacts,
            validation="verified_by_demo_assertion",
            coverage=probe.coverage_limitations,
        )

    verification = store.verify_chain()
    if not verification["valid"]:
        raise RuntimeError(f"Cadeia de auditoria inválida: {verification['errors']}")

    print(
        json.dumps(
            {
                "quantitative": asdict(quant),
                "qualitative": asdict(qual),
                "leakage_probe": asdict(probe),
                "canary_release_blocked": True,
                "verification": verification,
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
