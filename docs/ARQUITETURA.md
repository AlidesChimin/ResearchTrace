# Arquitetura do ResearchTrace Workspace

## Escopo

O **ResearchTrace Workspace** é a implementação computacional facultativa da sistemática ResearchTrace de transparência e auditabilidade do uso de inteligência artificial na pesquisa científica. Ele não é um gerenciador universal de projetos, não impõe referencial teórico ou modelo metodológico e não substitui avaliação humana.

```text
Fonte autorizada ──> adaptador (somente metadados por padrão) ──> pesquisador / MCP
       │                                                               │
       └──── metadados + hash ─────────────────────────────────────────┤
                                                                       ▼
Antigravity (.agents/ MCP + hooks) ──────────────────────> AuditStore (JSONL + flock + SHA-256)
                                                                       │
Script Python ──> Runner Protegido (bwrap --unshare-all)               ▼
                  └──> área protegida (0700, fora do workspace) ──> release explícito ──> results/released/
```

## Componentes

- `researchtrace.audit`: eventos JSONL com `sequence_number`, bloqueio `fcntl.flock`, sanitização, preservação de vínculos de artefatos, verificação de cadeia e exportação em formatos abertos (JSON, CSV e Markdown);
- `researchtrace.sources`: inspeção por metadados (`include_samples=False` por padrão) de SQLite, CSV e XLSX, com política conservadora de confirmação de cabeçalho e validador SQL somente leitura;
- `researchtrace.adapters.postgres`: acesso opcional a PostgreSQL somente leitura com `CredenciaisSessao` em memória volátil e política TLS automática (`verify-full` para servidores remotos e `prefer` para `localhost`);
- `researchtrace.reused.seguranca_sql` e `researchtrace.reused.autenticacao_gui`: validador SQL e autenticação gráfica generalizados a partir de configuração didática anterior preparada pelo próprio autor (`Workspace_GEPES`, ver [`docs/ORIGENS_COMPONENTES.md`](ORIGENS_COMPONENTES.md));
- `researchtrace.runner`: execução protegida via `bubblewrap` (`--unshare-all --cap-drop ALL --clearenv`) fora do workspace (`0700`), carregamento centralizado de canários locais (`config/canaries.local.json`), preservação de cópia do instrumento executado (`instruments/`), política restritiva de terminal e liberação explícita de saídas (`release_protected_artifact`);
- `researchtrace.mcp_server`: servidor MCP local em Python puro via `stdio`, implementando a **revisão `2024-11-05` da especificação Model Context Protocol** (JSON-RPC 2.0, 8 ferramentas e recursos de leitura);
- `researchtrace.gui_explorer`: Explorador Visual local (Tkinter/ttk) para fontes locais, prévia exclusiva para o pesquisador, liberação explícita de saídas protegidas com checagem de canários locais e configuração opcional de PostgreSQL com modo TLS `automático`;
- `researchtrace.report` e `researchtrace.cli`: relatórios legíveis, declaração revisável de utilização de IA e interface de linha de comando.

## Interface gráfica local (Explorador Visual)

![Explorador Visual — Fontes Locais e Metadados](screenshots/explorador_fontes_locais.png)

![Explorador Visual — Configuração Opcional de PostgreSQL com TLS Automático](screenshots/explorador_postgresql_config.png)

## Fronteiras de confiança e execução local

O sistema observa apenas eventos que passam pelo seu núcleo, pelo servidor MCP ou pelos hooks do Antigravity (que registram metadados de ciclo de vida e chamadas de ferramentas). Ele não captura o conteúdo interno de conversas fora dos canais instrumentados.

A execução local em `bubblewrap` isola o subprocesso do script, mas **não isola o próprio agente de IA nem garante por si só ausência de transmissão externa** por outros meios do host. O campo `network_isolated` registrado nos eventos deriva da configuração do isolamento de namespace de rede (`--unshare-all`) quando a inicialização do `bubblewrap` é confirmada, e não de um teste ativo de conectividade externa a cada execução.
