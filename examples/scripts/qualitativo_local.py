"""Demonstração qualitativa sintética do ResearchTrace.

Nota metodológica: a categoria e a interpretação registradas abaixo são
exclusivamente ilustrativas para demonstrar a separação estrutural entre
evidência textual e interpretação humana. O ResearchTrace não impõe categorias,
matrizes teóricas ou interpretações em pesquisas reais.
"""
from __future__ import annotations

import json
from pathlib import Path

documents = sorted(Path("inputs").glob("entrevista_*.txt"))
records = []
for document in documents:
    text = document.read_text(encoding="utf-8")
    evidence = [line.strip() for line in text.splitlines() if line.strip() and not line.startswith("ENTREVISTA")]
    records.append(
        {
            "material_id": document.stem,
            "category": "[exemplo ilustrativo — não imposto pelo ResearchTrace] uso e acessibilidade do espaço público",
            "evidence_summary": evidence,
            "interpretation": "[exemplo ilustrativo para demonstração sintética] Interpretação reservada exclusivamente ao pesquisador humano.",
            "limit": "Dois documentos fictícios servem apenas à demonstração computacional e não permitem generalização empírica.",
        }
    )
Path("qualitative_result.json").write_text(json.dumps(records, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(f"Documentos qualitativos organizados: {len(records)}")
