# Start Here — ResearchTrace 0.4.0

> **Translation notice:** Portuguese ([`COMECE_AQUI.md`](COMECE_AQUI.md)) is the authoritative reference for candidate version `0.4.0`. Complete English, Spanish, and French guides will be finalized after approval of the Portuguese text and independent linguistic review.

Welcome to **ResearchTrace**. This environment allows you to collaborate in natural language with an AI agent (such as in Antigravity) while keeping the instrumental path of your research transparent and auditable.

You do **not** need to memorize terminal commands, adopt a single theory or method, or even install the Workspace if you prefer applying the systematic approach manually (Modality 1 — see [`prompts/10_utilizacao_sem_workspace.md`](prompts/10_utilizacao_sem_workspace.md)).

---

## 1. Core concepts

- **Systematic approach to AI-assisted scientific instrumentation:** a way of working in which AI helps build and debug computational scripts from data structure (metadata) or synthetic datasets. The Workspace MCP tools return only metadata by default, though an agent with file-reading tools can read files inside the workspace; keeping real data outside the workspace with `register-source` reduces inadvertent exposure without guaranteeing the absence of external transmission, which depends on agent permissions, the AI environment, and local infrastructure.
- **ResearchTrace Workspace:** this optional local computational environment (MCP server, SHA-256 JSONL provenance trail, `bubblewrap` protected runner, Visual Explorer, protocols, and optional specialized agents).
- **Task-specific computational instruments** (*built for a particular research need, possibly short-lived in operation, yet of lasting documentary relevance*): scripts, SQL queries, or small programs created for a specific research step whose exact executed version (SHA-256) remains documented for reproduction and audit.

---

## 2. Get started in 3 simple steps

1. Open this folder (`ResearchTrace.code-workspace`) in **Antigravity**.
2. To browse local files (CSV, XLSX, SQLite) or configure your own PostgreSQL server via GUI (automatic TLS mode), ask the agent: *"Open the ResearchTrace Visual Explorer"* (or run `python3 -m researchtrace --root . explorer`).
3. Copy and paste the **Full Initialization Prompt** below into your chat with the agent.

---

## 3. Full Initialization Prompt (English)

```text
You are operating inside the ResearchTrace Workspace (version 0.4.0).

Before taking any action, read `AGENTS.md`, `README.en.md`, `docs/PRINCIPIOS_E_MODALIDADES.md`, and `docs/FUNDAMENTACAO_CONCEITUAL.md` to understand the scientific purpose of the ResearchTrace systematic approach, the optional role of the Workspace, task-specific computational instruments, and the data protection boundaries.

Mandatory initial rules:
- Always reply in the language I write in, keeping technical identifiers unchanged (commands, MCP tool names, JSON fields, and `observed_by` values).
- Before inspecting any source, ask me whether my real data are stored inside or outside the workspace (and guide me on using `register-source` if they are outside).
- Never record researcher declarations or scientific validations on my behalf (the MCP server downgrades any `researcher_declared` request to `agent_reported`; I will record my own scientific validation directly in the terminal or Visual Explorer).

Next:
1. Check the environment status using `researchtrace_status` and list available sources with `researchtrace_list_sources`.
2. Summarize for me in plain language:
   - which ResearchTrace tools are active in this session;
   - which data sources are currently visible;
   - what is automatically recorded and what remains outside coverage (limitations).
3. From now on, let us collaborate in natural language:
   - inspect only structural metadata (`researchtrace_inspect_source`), without requesting individual records without my explicit authorization;
   - verify new scripts first with synthetic data of known expected output before applying them to real data;
   - execute computational procedures in protected mode (`researchtrace_run_script`);
   - record script suggestions and computational verification via `researchtrace_record_activity` (`observed_by="agent_reported"`), preserving my sole authority for scientific validation;
   - never ask me for passwords or tokens in chat (direct me to the Visual Explorer when needed).

Confirm that you understand the workspace, ask where my data are stored, and wait for my research goal.
```

---

## 4. Optional Team of Specialized Agents (`.agents/agents/`)

In **Antigravity**, alongside single-agent usage and the [`prompts/`](prompts/README.md) library, this workspace provides an optional team of seven specialized agents under `.agents/agents/`:

| Agent | Specialty | Permissions |
|---|---|---|
| `researchtrace-coordinator` | Main interlocutor, task organization, and selective delegation | Read, MCP, and delegation |
| `researchtrace-data-explorer` | Sources, schemas, metadata, units of analysis, and limitations | No file-edit/shell tools; has MCP access |
| `researchtrace-instrument-builder` | Task-specific Python scripts, SQL queries, and utilities | Workspace write + MCP |
| `researchtrace-scientific-validator` | Logic review and synthetic verification without editing evaluated scripts | No file-edit/shell tools; has MCP access |
| `researchtrace-quantitative` | Statistics, indicators, tabular integration, and spatial analysis | Workspace write + MCP |
| `researchtrace-qualitative` | Documentary organization, interviews, and textual evidence retrieval | Workspace write + MCP |
| `researchtrace-auditor` | Provenance verification, artifact checks, and AI use statement draft | No file-edit/shell tools; has MCP access |

> **Other environments:** if your environment does not support Antigravity custom subagents, use the natural-language protocols in [`prompts/`](prompts/README.md). Multi-agent delegation is **optional**.

> **Note:** Prompts guide collaboration, **not** technical security enforcement. Technical containment relies on the isolated runner (`bubblewrap`), OS permissions, data separation, and human review before releasing outputs.
