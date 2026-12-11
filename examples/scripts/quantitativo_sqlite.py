from __future__ import annotations

import csv
import sqlite3
from contextlib import closing
from pathlib import Path

input_csv = Path("inputs/municipios_sinteticos.csv")
database = Path("quantitative.sqlite")
output = Path("quantitative_result.csv")

with closing(sqlite3.connect(database)) as connection:
    with connection:
        connection.execute("CREATE TABLE municipios (codigo TEXT, grupo TEXT, valor REAL)")
        with input_csv.open(encoding="utf-8", newline="") as stream:
            rows = list(csv.DictReader(stream))
        connection.executemany(
            "INSERT INTO municipios VALUES (?, ?, ?)",
            [(r["codigo"], r["grupo"], float(r["valor"])) for r in rows],
        )
        result = connection.execute(
            "SELECT grupo, COUNT(*) AS n, AVG(valor) AS media FROM municipios GROUP BY grupo ORDER BY grupo"
        ).fetchall()

with output.open("w", encoding="utf-8", newline="") as stream:
    writer = csv.writer(stream)
    writer.writerow(["grupo", "n", "media"])
    writer.writerows(result)

print(f"Resultado quantitativo salvo em {output}; grupos={len(result)}")
