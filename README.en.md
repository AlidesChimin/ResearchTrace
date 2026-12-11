# ResearchTrace

> **Translation notice:** Portuguese ([`README.md`](README.md)) is the authoritative reference for candidate version `0.4.0`. Complete English, Spanish, and French documentation will be produced and submitted for independent linguistic review after the author's approval of the final Portuguese text.

**Preserve the instrumental path of research, not only its results.**

**ResearchTrace** is a systematic approach to AI-assisted scientific instrumentation oriented toward transparency and auditability, centered on **task-specific computational instruments** (*built for a particular research need, possibly short-lived in operation, yet of lasting documentary relevance*).

**ResearchTrace Workspace** (candidate version `0.4.0`) is an optional local computational implementation of this systematic approach. Adopting the Workspace is not required to apply the systematic approach (see Modality 1 in [`docs/PRINCIPIOS_E_MODALIDADES.md`](docs/PRINCIPIOS_E_MODALIDADES.md) and [`prompts/10_utilizacao_sem_workspace.md`](prompts/10_utilizacao_sem_workspace.md)).

> This candidate distribution (`0.4.0`) is a methodological and technical prototype. It is not a compliance certification, does not constitute a universal scientific method, and does not replace human review, institutional policies, or ethics boards.

## Key Capabilities (`0.4.0`)

- Sanitized JSONL provenance records (`AuditStore`) with SHA-256 chaining, monotonic `sequence_number`, POSIX file locking (`fcntl.flock`), five artifact verification states (`intact`, `modified`, `missing`, `purged_by_retention`, `unverifiable`), refusal logging (`operation_refused`), and open exports (JSON, CSV, Markdown audit report, and editable AI use statement draft).
- Protected local runner using `bubblewrap` (`--unshare-all --cap-drop ALL --clearenv`) on Ubuntu Linux, preserving an identifiable copy and SHA-256 of the executed script and inputs, storing outputs outside the agent workspace (`0700`), applying centralized local canary checking (`config/canaries.local.json`) across MCP, CLI, and the Visual Explorer, and refusing silent fallback to conventional mode.
- Metadata-only default inspection for CSV, XLSX, SQLite, and optional PostgreSQL, with conservative header confirmation and optional registration of external sources via opaque identifiers (`register-source`).
- Local Tkinter Visual Explorer working offline with CSV, XLSX, and SQLite, plus optional PostgreSQL setup with credentials kept only in volatile session memory and automatic TLS mode (`verify-full` for remote hosts, `prefer` for `localhost`).
- Pure-Python stdio MCP server implementing **MCP specification revision `2024-11-05`**, lifecycle hooks (`SessionStart`, `PostToolUse`, `Stop`), workspace rules, and an optional team of seven specialized agents under `.agents/agents/`.

## Operating Systems, Compatibility, and Limitations

- **Operating systems:** candidate version `0.4.0` was tested exclusively on **Ubuntu Linux** (with `bubblewrap`). On **macOS**, components not depending on `bubblewrap` may work but have **not been tested**. On **Windows**, the package is **not usable** in version `0.4.0` because `researchtrace/audit.py` imports POSIX `fcntl` at module level.
- **AI platforms:** the core is platform-independent; Antigravity (`agy 1.5.28`) integration underwent operational verification by the author, while independent evaluations in Codex (VS Code) and Claude Code (VS Code) demonstrated core usage via MCP and CLI (not equivalent to full native integration).
- **Functional language:** the Visual Explorer UI, CLI/MCP messages, audit reports, and AI use statement draft are generated in Portuguese only in version `0.4.0`.
- **Coverage and security boundaries:** local execution does not guarantee the absence of external transmission; keeping sources outside the workspace reduces inadvertent exposure without guaranteeing confidentiality under the same OS user; canary and pattern checks inspect uncompressed text only (not XLSX, ZIP, PNG, or PDF); and the local SHA-256 chain does not guarantee immutability. See [`docs/LIMITACOES.md`](docs/LIMITACOES.md).

## Quick Start

See [`START_HERE.md`](START_HERE.md) (provisional summary) or [`COMECE_AQUI.md`](COMECE_AQUI.md) (authoritative Portuguese guide), [`prompts/README.md`](prompts/README.md), and [`docs/GUIA_INICIAL.md`](docs/GUIA_INICIAL.md). Always run synthetic demonstrations only inside a separate copy of the folder, never inside an active research directory.
