"""Adaptadores de fontes locais (SQLite, CSV, XLSX) com inspeção segura por metadados.

No modo protegido (padrão), inspect_source(), read_tabular() e query_sqlite()
não retornam registros individuais sem autorização explícita do pesquisador.
"""
from __future__ import annotations

import csv
import json
import sqlite3
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .audit import sha256_file
from .reused.seguranca_sql import validar_identificador_sql, validar_sql_somente_leitura


@dataclass(frozen=True)
class SourceInfo:
    source_id: str
    source_type: str
    location: str
    sha256: str | None
    size_bytes: int | None
    metadata: dict[str, Any]


def _display_path(
    target: Path,
    project_root: Path | str | None = None,
    *,
    opaque_id: str | None = None,
) -> str:
    if opaque_id is not None:
        return f"source://{opaque_id}"
    if project_root is not None:
        try:
            return target.resolve().relative_to(Path(project_root).resolve()).as_posix()
        except ValueError:
            pass
    return target.name


def _looks_like_data_row(row: list[str]) -> bool:
    """Heurística conservadora: detecta linhas numéricas ou valores típicos de dados (emails, textos longos, datas)."""
    if not row:
        return False
    numeric_cells = 0
    for cell in row:
        val = str(cell).strip()
        cleaned = val.replace(",", ".").replace("-", "", 1)
        if cleaned.replace(".", "", 1).isdigit():
            numeric_cells += 1
        elif "@" in val or len(val) > 40 or " " in val:
            return True
    return numeric_cells == len(row)


def validate_read_query(sql: str) -> str:
    """Valida consulta SQL somente leitura usando o validador rigoroso com mascaramento."""
    return validar_sql_somente_leitura(sql).sql_limpo


def infer_source_type(path: Path | str) -> str:
    suffix = Path(path).suffix.lower()
    return {
        ".csv": "csv",
        ".xlsx": "xlsx",
        ".xlsm": "xlsx",
        ".sqlite": "sqlite",
        ".db": "sqlite",
    }.get(suffix, "text")


def inspect_source(
    path: Path | str,
    *,
    project_root: Path | str | None = None,
    include_samples: bool = False,
    opaque_id: str | None = None,
    has_header: bool | None = None,
    confirm_header: bool = True,
) -> SourceInfo:
    """Inspeciona uma fonte local retornando apenas metadados estruturais por padrão."""
    target = Path(path).resolve()
    if not target.is_file():
        raise FileNotFoundError(target)
    source_type = infer_source_type(target)
    metadata: dict[str, Any] = {
        "name": f"source_{opaque_id}" if opaque_id else target.name,
        "data_policy": "authorized_sample" if include_samples else "metadata_only",
        "metadata_exposure_note": (
            "Nomes de colunas e abas são exibidos como metadados estruturais; "
            "não insira dados confidenciais nos títulos de colunas ou abas."
        ),
    }
    if source_type == "csv":
        with target.open("r", encoding="utf-8-sig", newline="") as stream:
            reader = csv.reader(stream)
            first_row = next(reader, [])
            suppress_header = (
                (has_header is False)
                or (not confirm_header and has_header is not True)
                or (has_header is None and _looks_like_data_row(first_row))
            )
            if suppress_header:
                columns = [f"col_{i + 1}" for i in range(len(first_row))]
                metadata["header_detected"] = False
                metadata["header_confirmation_required"] = True
                metadata["columns"] = columns
                remaining = sum(1 for _ in reader)
                metadata["row_count"] = (1 if first_row else 0) + remaining
                if include_samples and first_row:
                    samples = [first_row] + [row for _, row in zip(range(4), reader)]
                    metadata["sample_rows"] = samples
            else:
                metadata["header_detected"] = True
                metadata["header_confirmation_required"] = False
                metadata["columns"] = first_row
                if include_samples:
                    samples = [row for _, row in zip(range(5), reader)]
                    remaining = sum(1 for _ in reader)
                    metadata["sample_rows"] = samples
                    metadata["row_count"] = len(samples) + remaining
                else:
                    metadata["row_count"] = sum(1 for _ in reader)
    elif source_type == "sqlite":
        with closing(sqlite3.connect(f"file:{target}?mode=ro", uri=True)) as connection:
            tables = connection.execute(
                "SELECT name FROM sqlite_master WHERE type IN ('table', 'view') AND name NOT LIKE 'sqlite_%' ORDER BY name"
            ).fetchall()
            table_names = [row[0] for row in tables]
            metadata["tables"] = table_names
            table_columns: dict[str, list[str]] = {}
            for table in table_names:
                ident = validar_identificador_sql(table, tipo="tabela")
                cols = connection.execute(f'PRAGMA table_info("{ident}")').fetchall()
                table_columns[table] = [c[1] for c in cols]
            metadata["table_columns"] = table_columns
    elif source_type == "xlsx":
        try:
            import openpyxl  # type: ignore
        except ImportError:
            metadata["error"] = "openpyxl não instalado"
        else:
            workbook = openpyxl.load_workbook(target, read_only=True, data_only=False)
            try:
                sheets = list(workbook.sheetnames)
                metadata["sheets"] = sheets
                sheet_columns: dict[str, list[str]] = {}
                for name in sheets:
                    ws = workbook[name]
                    first = list(next(ws.iter_rows(min_row=1, max_row=1, values_only=True), ()))
                    raw_cols = [str(v) if v is not None else "" for v in first]
                    suppress_xlsx_hdr = (
                        (has_header is False)
                        or (not confirm_header and has_header is not True)
                        or (has_header is None and _looks_like_data_row(raw_cols))
                    )
                    if suppress_xlsx_hdr:
                        sheet_columns[name] = [f"col_{i + 1}" for i in range(len(raw_cols))]
                        metadata["header_confirmation_required"] = True
                    else:
                        sheet_columns[name] = raw_cols
                metadata["sheet_columns"] = sheet_columns
            finally:
                workbook.close()
    elif source_type == "text":
        with target.open("r", encoding="utf-8", errors="ignore") as stream:
            metadata["line_count"] = sum(1 for _ in stream)

    return SourceInfo(
        opaque_id or target.name,
        source_type,
        _display_path(target, project_root, opaque_id=opaque_id),
        sha256_file(target),
        target.stat().st_size,
        metadata,
    )


def query_sqlite(
    path: Path | str,
    sql: str,
    *,
    limit: int = 200,
    authorized: bool = False,
    project_root: Path | str | None = None,
    params: tuple[Any, ...] | list[Any] = (),
) -> dict[str, Any]:
    """Executa consulta somente leitura em SQLite com fechamento explícito da conexão."""
    validated = validate_read_query(sql)
    if limit < 1 or limit > 10000:
        raise ValueError("limit deve estar entre 1 e 10000")
    target = Path(path).resolve()
    with closing(sqlite3.connect(f"file:{target}?mode=ro", uri=True)) as connection:
        connection.row_factory = sqlite3.Row
        cursor = connection.execute(validated, tuple(params))
        rows = [dict(row) for row in cursor.fetchmany(limit)]
        columns = [item[0] for item in cursor.description or []]
    payload: dict[str, Any] = {
        "source": _display_path(target, project_root),
        "sql": validated,
        "columns": columns,
        "row_count": len(rows),
        "truncated": len(rows) == limit,
        "data_policy": "authorized_rows" if authorized else "metadata_only",
    }
    if authorized:
        payload["rows"] = rows
    else:
        payload["rows"] = []
        payload["notice"] = "Registros individuais suprimidos no modo protegido; autorize explicitamente para visualizar linhas."
    return payload


def read_tabular(
    path: Path | str,
    *,
    sheet: str | None = None,
    limit: int = 200,
    authorized: bool = False,
    project_root: Path | str | None = None,
) -> dict[str, Any]:
    """Lê metadados ou amostra autorizada de CSV/XLSX."""
    if limit < 1 or limit > 10000:
        raise ValueError("limit deve estar entre 1 e 10000")
    target = Path(path).resolve()
    source_type = infer_source_type(target)
    if source_type == "csv":
        with target.open("r", encoding="utf-8-sig", newline="") as stream:
            raw_reader = csv.reader(stream)
            first_row = next(raw_reader, [])
            if _looks_like_data_row(first_row):
                columns = [f"col_{i + 1}" for i in range(len(first_row))]
                all_rows = [first_row] + list(raw_reader)
                rows = [dict(zip(columns, r)) for r in all_rows[:limit]] if authorized else []
                row_count = len(rows) if authorized else len(all_rows)
            else:
                columns = first_row
                if authorized:
                    rows = [dict(zip(columns, r)) for _, r in zip(range(limit), raw_reader)]
                    row_count = len(rows)
                else:
                    rows = []
                    row_count = sum(1 for _ in raw_reader)
        payload: dict[str, Any] = {
            "source": _display_path(target, project_root),
            "columns": columns,
            "row_count": row_count,
            "truncated": len(rows) == limit if authorized else False,
            "data_policy": "authorized_rows" if authorized else "metadata_only",
        }
        if authorized:
            payload["rows"] = rows
        else:
            payload["rows"] = []
            payload["notice"] = "Registros individuais suprimidos no modo protegido; autorize explicitamente para visualizar linhas."
        return payload

    if source_type == "xlsx":
        try:
            import openpyxl  # type: ignore
        except ImportError as exc:
            raise RuntimeError("Instale openpyxl para ler XLSX.") from exc
        workbook = openpyxl.load_workbook(target, read_only=True, data_only=True)
        try:
            worksheet = workbook[sheet] if sheet else workbook[workbook.sheetnames[0]]
            values = worksheet.iter_rows(values_only=True)
            headers = [str(value) if value is not None else "" for value in next(values, ())]
            rows = [dict(zip(headers, row)) for _, row in zip(range(limit), values)] if authorized else []
            total_remaining = 0 if authorized else sum(1 for _ in values)
            sheet_title = worksheet.title
        finally:
            workbook.close()
        payload = {
            "source": _display_path(target, project_root),
            "sheet": sheet_title,
            "columns": headers,
            "row_count": len(rows) if authorized else total_remaining,
            "truncated": len(rows) == limit if authorized else False,
            "data_policy": "authorized_rows" if authorized else "metadata_only",
        }
        if authorized:
            payload["rows"] = rows
        else:
            payload["rows"] = []
            payload["notice"] = "Registros individuais suprimidos no modo protegido; autorize explicitamente para visualizar linhas."
        return payload

    raise ValueError("A fonte não é CSV ou XLSX.")


def describe_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, default=str)
