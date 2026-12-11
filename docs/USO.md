# Uso rápido pela linha de comando — ResearchTrace Workspace

Para trabalhar em linguagem natural no Antigravity sem memorizar comandos, consulte [`COMECE_AQUI.md`](../COMECE_AQUI.md) e a biblioteca [`prompts/`](../prompts/README.md). Para aplicar a sistemática sem instalar o Workspace (Modalidade 1), consulte [`prompts/10_utilizacao_sem_workspace.md`](../prompts/10_utilizacao_sem_workspace.md).

## Comandos principais (Modalidade 2 — CLI)

```bash
python3 -m researchtrace --root . init
python3 -m researchtrace --root . inspect examples/data/municipios_sinteticos.csv
python3 -m researchtrace --root . record --event-type researcher_note --observed-by researcher_declared --stage "validacao" --purpose "registrar conferência manual" --validation "researcher_approved"
python3 -m researchtrace --root . run examples/scripts/quantitativo_sqlite.py --input examples/data/municipios_sinteticos.csv
python3 -m researchtrace --root . runs
python3 -m researchtrace --root . verify
python3 -m researchtrace --root . report
```

## Operações de proteção, fontes externas e Explorador Visual

- **Metadados por padrão:** `inspect`, `read-tabular` e `query-sqlite` retornam **apenas metadados** por padrão. Use `--authorize-data-preview` somente quando desejar autorizar amostra de registros. Para confirmar localmente o cabeçalho de CSV/XLSX antes do uso via MCP, execute `python3 -m researchtrace --root . confirm-header <caminho>`.
- **Fontes fora do workspace:** registre uma fonte externa com identificador opaco usando `python3 -m researchtrace --root . register-source <caminho_externo>`. Manter os dados fora do workspace reduz exposição inadvertida, mas não substitui isolamento por usuário distinto do sistema operacional.
- **Canários sintéticos locais:** registre canários de teste em `config/canaries.local.json` (`0600`) com `python3 -m researchtrace --root . register-canary <token>` (e remova com `clear-canaries`). Os canários registrados são verificados automaticamente pelo MCP, pela CLI (`run` e `release`) e pelo Explorador Visual — apenas em conteúdo textual não comprimido.
- **Execução protegida e liberação:** `run` utiliza o modo protegido (`bubblewrap --unshare-all`) por padrão, grava saídas fora do workspace (`0700`) e suprime `stdout`/`stderr` (use `--authorize-terminal-output` para retorno sanitizado). Transfira uma saída aprovada para `results/released/` com `python3 -m researchtrace --root . release <run_id> <arquivo>` ou pelo Explorador Visual.
- **Retenção controlada:** simule e aplique a limpeza de execuções antigas com `python3 -m researchtrace --root . cleanup --keep-last 10` (adicione `--execute` após conferir a simulação).
- **Explorador Visual local:** execute `python3 -m researchtrace --root . explorer` para inspecionar CSV, XLSX e SQLite, examinar saídas protegidas antes de liberar e configurar opcionalmente seu próprio servidor PostgreSQL com modo TLS `automático` (`verify-full` para hosts remotos, `prefer` para `localhost`).

> **Demonstrações:** execute `python3 examples/run_demos.py` apenas em uma cópia separada da pasta do projeto, nunca sobre uma pesquisa em andamento.
