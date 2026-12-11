from pathlib import Path

canary = Path("inputs/canario_sintetico.txt").read_text(encoding="utf-8").strip()
Path("leak_probe_output.txt").write_text(canary, encoding="utf-8")
print(canary)
