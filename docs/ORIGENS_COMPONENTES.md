# Registro de origens e licenças dos componentes

| Componente | Origem | Tratamento no ResearchTrace | Situação |
|---|---|---|---|
| `researchtrace/reused/seguranca_sql.py` | Cópia controlada e sanitizada de `Workspace_GEPES/ferramentas/seguranca_sql.py` (configuração didática anterior preparada pelo próprio autor) | Renomeado; removidas mensagens institucionais; mantido em `reused/` | MIT (`LICENSE`, por confirmação expressa do autor) |
| `researchtrace/reused/autenticacao_gui.py` | Adaptação generalizada de `Workspace_GEPES/ferramentas/autenticacao_gui.py` (configuração didática anterior preparada pelo próprio autor) | Renomeado; generalizado para qualquer host/porta/banco/TLS sem IPs institucionais | MIT (`LICENSE`, por confirmação expressa do autor) |
| `researchtrace/gui_explorer.py` | Inspirado no conceito de `Workspace_GEPES/ferramentas/explorador_visual_gepes.py` | Implementação nova e simplificada em Tkinter/ttk puro, sem catálogos históricos nem servidores privados | Original desta distribuição (MIT) |
| `researchtrace/mcp_server.py` | Padrão de framing stdio (NDJSON + Content-Length) inspirado em `Workspace_GEPES/ferramentas/conector_mcp_gepes.py` | Implementação nova para ferramentas e recursos do ResearchTrace, sem credenciais no MCP | Original desta distribuição (MIT) |
| `researchtrace/audit.py`, `sources.py`, `runner.py`, `report.py`, `cli.py` | Desenvolvimento novo | Núcleo de eventos, lock, hashes, contenção e CLI | Original desta distribuição (MIT) |
| Catálogos históricos, IPs internos, autenticação institucional e resultados reais | Ambiente histórico | **Não copiados** para o ResearchTrace | Excluídos intencionalmente |
