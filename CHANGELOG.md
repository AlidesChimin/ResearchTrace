# Changelog — ResearchTrace

> **Nota sobre o histórico de versões:** as versões `0.1.0` a `0.3.5` corresponderam a iterações internas de desenvolvimento, avaliação técnica e consolidação executadas em sequência rápida nos commits locais de `2026-12-11` (não publicadas publicamente). A versão `0.4.0` é a candidata preparada para a primeira distribuição pública.

## 0.4.0 — 2026-12-11 (candidata à primeira publicação — atualizada pós-auditoria do Codex)
- **Dependências científicas e isolamento de `sys.path` no sandbox (pós-Codex `A-01`/`B-03`):** adicionado o extra `scientific` (`numpy>=1.26.0`, `pandas>=2.1.0`, `matplotlib>=3.8.0`) e incluído no extra `all` em `pyproject.toml`, garantindo instalação limpa reprodutível com bibliotecas nativas autocontidas no `.venv`; atualizado o bootstrap do executor (`researchtrace/runner.py`) para filtrar `dist-packages` do sistema quando um `.venv` está montado, evitando importação acidental de pacotes do sistema dependentes de `/etc/alternatives/libblas.so.3`.
- **Ciclo de vida de conexões SQLite (`C-01`):** substituído `with sqlite3.connect(...)` por `contextlib.closing(sqlite3.connect(...))` em `researchtrace/gui_explorer.py`, `examples/scripts/quantitativo_sqlite.py` e `tests/test_core.py`, preservando a semântica de transações e eliminando `ResourceWarning`.
- **Vinculação bibliográfica ao manual publicado e harmonização de licenças (pós-Codex `A-02`/`B-01`/`B-02`):** incluído o DOI definitivo da 1ª edição do Manual Técnico (`10.5281/zenodo.25098556`, DOI conceitual `10.5281/zenodo.25098555`) em `README.md`, `docs/GUIA_INICIAL.md`, `CITATION.cff` (`references`) e `.zenodo.json` (`isDocumentedBy`); harmonizados `LICENSE`, `pyproject.toml`, `CITATION.cff`, `.zenodo.json`, `THIRD_PARTY_NOTICES.md` e `docs/ORIGENS_COMPONENTES.md` para não declarar MIT definitiva antes das confirmações pendentes de titularidade/distribuição.
- **Canários centralizados (`A-01` / `CP-01`):** centralização da leitura de `config/canaries.local.json` (`load_local_canaries` / `merge_canary_tokens` em `researchtrace/runner.py`) aplicada de forma uniforme no servidor MCP, na CLI (`run` e `release`, somando aos tokens de `--canary`) e no Explorador Visual (`ExplorerController.authorize_release`), com testes de regressão dedicados.
- **Modo TLS automático no Explorador Visual (`A-02` / `CP-13`):** o formulário PostgreSQL inicia o campo de modo TLS em `automático` (mapeado para `None`), permitindo que `build_postgres_conn_kwargs` aplique `verify-full` a hosts remotos e `prefer` a `localhost`.
- **Rótulos, empacotamento e metadados (`A-03` a `A-06`):** título dinâmico da janela do Explorador via `__version__`; ajuste dos rótulos de artefatos em `report.py` (*Artefatos ausentes ou eliminados por retenção*) e validação em `audit.py` (*Estados de validação registrados (computacional ou humana, conforme o valor)*); declaração de `setuptools>=77` em `pyproject.toml`; remoção de versões antigas das docstrings.
- **Consolidação metodológica e documental em português (`Blocos B, C e D`):** reescrita da abertura com a identidade da sistemática de instrumentação científica assistida por IA; criação de `docs/PRINCIPIOS_E_MODALIDADES.md`, `docs/INICIATIVAS_CORRELATAS.md`, `docs/GLOSSARIO.md`, `DECLARACAO_USO_IA_DESENVOLVIMENTO.md` e `prompts/10_utilizacao_sem_workspace.md`; revisão de protocolos, regras, agentes (incluindo regra de idioma de resposta) e limites documentais (incompatibilidade com Windows por `fcntl`, escopo de detecção de canários em texto não comprimido, atualização da sigla da Instância Nacional de Ética em Pesquisa para `Inaep`, explicação de `verify` após demonstrações, especificação MCP `2024-11-05` e capturas regeneradas da GUI `0.4.0`).

## 0.3.5 — 2026-12-11 (iteração interna)
- Detecção de canários pelo MCP via configuração local (`config/canaries.local.json`, CLI `register-canary` / `clear-canaries`), diferenciando explicitamente `checked_detected`, `checked_not_detected` e `not_checked` (`canary_detected: null` quando não verificado).
- Registro obrigatório de operações recusadas (`operation_refused`) no servidor MCP e na CLI, diferenciando tentativa, recusa, falha de inicialização, execução iniciada e execução concluída, sem classificar recusas como `scripts_executed`.
- Fidelidade dos relatórios: separação rigorosa entre ambientes/modelos de IA e componentes internos (`run_command`, `call_mcp_tool`, `ResearchTrace runner`, `antigravity_hook`), com contagem separada de scripts sugeridos, executados e recusados.
- Correção do schema YAML dos 7 agentes em `.agents/agents/*.md` (`tools` com nomes válidos do registry, `subagent: true`, `mainAgent: true`, `commandExecutionPolicy: off`, herdando `.agents/mcp_config.json`), confirmados nativamente via `agy agents` (`agy 1.5.28`) em verificação operacional realizada com auxílio do Antigravity sob orientação do autor.
- Sincronização de metadados do pacote no `.venv`, sanitização de caminhos absolutos em erros MCP, esclarecimento ilustrativo na demonstração qualitativa e documentação de independência tecnológica (Codex / Claude Code via MCP e CLI).

## 0.3.4 — 2026-12-11 (iteração interna)
- Correção da sintaxe dos 7 agentes em `.agents/agents/*.md`: remoção de `call_mcp_tool` da lista `tools`.
- Correção de `.agents/hooks.json`: ajuste do caminho de execução relativo ao diretório `.agents/` (`bash ./run_python.sh ./hooks/audit_hook.py`), inclusão de `call_mcp_tool` no matcher de `PostToolUse` e garantia de falha aberta integral em `audit_hook.py`.
- Reforço em `.agents/run_python.sh`, `.agents/mcp_config.json` e `mcp_server.py` para priorizar o `.venv` do workspace e resolver a raiz do projeto independentemente do diretório de trabalho inicial.

## 0.3.3 — 2026-12-11 (iteração interna)
- `researchtrace_record_activity` no MCP impede registro de aprovação humana verificada ou `researcher_declared` direto pelo agente (rebaixando para `agent_reported` com `agent_reported_claim:...`).
- Remoção do booleano `confirm_header=true` via MCP; cabeçalhos CSV/XLSX no MCP dependem exclusivamente de confirmação local prévia (`confirm-header` / `config/confirmed_headers.json`).
- Omissão de `sha256` de artefatos protegidos no retorno MCP e no `events.jsonl` gerado pelo MCP, preservando a verificabilidade local via `.researcher_details.json` (`0600`).
- `report.py` passa a apresentar separadamente consistência da cadeia, integridade dos artefatos verificáveis, artefatos ausentes/eliminados por retenção e elementos não verificáveis (incluindo `instrument_copies_checked=false` e `inputs_checked=false`).
- Esclarecimento documental sobre acesso MCP de agentes sem ferramentas de edição e limites de cobertura da verificação de cópias preservadas.

## 0.3.2 — 2026-12-11 (iteração interna)
- Equipe opcional de 7 agentes científicos especializados em `.agents/agents/` com permissões proporcionais e documentação atualizada em `COMECE_AQUI.md` e `START_HERE.md`.
- Separação estrita entre detalhes reservados ao pesquisador (`.researcher_details.json` e `.artifact_index.json` em `0600` na área protegida) e registros opacos no `audit/events.jsonl` e MCP, incluindo detecção de canários em nomes de arquivos.
- Correção da atribuição de confirmações via terminal (`interactive_confirmation_unverified_identity`, reconhecendo que `isatty()` não comprova identidade humana contra pseudoterminal).
- Política conservadora de confirmação de cabeçalho (`confirm_header=False` no MCP) para CSV e XLSX.
- Verificação padrão `verify_chain()` localizando artefatos protegidos via `default_protected_runs_dir` e `.artifact_index.json` sem expor nomes locais ao agente.
- Revisão de `docs/LIMITACOES.md` e verificação operacional realizada com auxílio do Antigravity sob orientação do autor em sessão nova com delegação quantitativa e qualitativa sintética.

## 0.3.1 — 2026-12-11 (iteração interna)
- Preservação do instrumento efetivamente executado (`executed_script_sha256`, cópia em `instruments/`, `inputs_sha256`, versão Python/bibliotecas/bwrap).
- Verificação de artefatos em 5 estados (`intact`, `modified`, `missing`, `purged_by_retention`, `unverifiable`) sem confundir cadeia válida com integridade de artefatos.
- Respostas MCP estritamente opacas no modo restritivo.
- Registro de fontes externas ao workspace com identificadores opacos (`register-source` / `source://src_XXX`).
- Correção de autorização no `release` e bloqueio de `--observed-by automatic` em `record`.
- Detecção explícita de falha de inicialização do `bubblewrap` e suporte somente leitura às bibliotecas do `.venv` no sandbox.
- Política de retenção e limpeza controlada (`cleanup` / `retention_cleanup`).
- Correção de identificadores SQLite acentuados, falsos positivos SQL em nomes de colunas, fechamento explícito de conexões SQLite (`closing`) e parâmetros estruturados + `verify-full` padrão para PostgreSQL remoto.
- Biblioteca `prompts/` (`00` a `09`), `COMECE_AQUI.md`, `START_HERE.md` e revisão normativa brasileira (CNPq 2.664/2026 e 3.004/2026, LGPD, Lei 14.874/2024, Decreto 12.651/2025, CNS 510/2016, Inaep, UNICENTRO).

## 0.3.0 — 2026-12-11 (iteração interna)
- Sanitização institucional, renomeação dos módulos em `researchtrace/reused/`, suporte `.venv` com `openpyxl` e `psycopg`, verificação operacional do servidor MCP no Antigravity (realizada com auxílio do Antigravity sob orientação do autor) e capturas iniciais da GUI.

## 0.2.0 — 2026-12-11 (iteração interna)
- Integração nativa Antigravity (`.agents/`), área protegida `0700` fora do workspace, inspeção por metadados e Explorador Visual local.

## 0.1.0 — 2026-12-11 (iteração interna)
- Núcleo inicial com `AuditStore` JSONL/SHA-256, executor protegido básico e três demonstrações sintéticas.
