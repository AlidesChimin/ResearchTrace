# 01 — Diagnóstico, Fontes, Exploração Visual e Metadados / Diagnostics, Sources, Explorer & Metadata

**Categoria:** 2. Acionamento de funcionalidades existentes do ResearchTrace  
**Finalidade / Purpose:** Diagnosticar dependências, registrar fontes externas sem expor caminhos ao agente, abrir o Explorador Visual local (inclusive para PostgreSQL opcional) e inspecionar metadados estruturais.  
**Requisitos / Requirements:** Fontes locais (CSV, XLSX, SQLite) ou servidor PostgreSQL do próprio pesquisador; `python3-tk` para o Explorador Visual.  
**Funcionalidades acionadas / Triggered tools:** `researchtrace_status`, `researchtrace_open_explorer`, `researchtrace_list_sources`, `researchtrace_inspect_source`, CLI `register-source`.  
**Limitações conhecidas / Known limitations:** `inspect_source` opera em `metadata_only` e não lê registros individuais; nomes de colunas e abas são exibidos como metadados estruturais (não coloque dados confidenciais nesses títulos); PostgreSQL requer configuração pelo pesquisador na GUI sem envio de credenciais ao agente.

## Português

**Diagnóstico e exploração visual:**
```text
Verifique as dependências e a integridade atual com `researchtrace_status` e abra a janela gráfica local usando `researchtrace_open_explorer` para que eu selecione minhas fontes ou configure meu servidor PostgreSQL fora do chat.
```

**Configuração de fonte externa e inspeção de metadados:**
```text
Oriente-me sobre como registrar minha fonte externa com identificador opaco (`python3 -m researchtrace --root . register-source <caminho>`), liste as fontes com `researchtrace_list_sources` e inspecione apenas a estrutura de `<caminho_ou_source_id>` via `researchtrace_inspect_source`, sem exibir linhas individuais.
```

## English

**Diagnostics and visual explorer:**
```text
Check available dependencies and current audit integrity using `researchtrace_status`, and launch the local GUI via `researchtrace_open_explorer` so I can select local sources or configure my PostgreSQL server outside the chat.
```

**External source registration and metadata inspection:**
```text
Guide me on registering my external source with an opaque identifier (`python3 -m researchtrace --root . register-source <path>`), list sources via `researchtrace_list_sources`, and inspect only the schema of `<path_or_source_id>` via `researchtrace_inspect_source` without displaying individual records.
```
