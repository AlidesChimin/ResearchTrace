# Regras de Workspace — ResearchTrace

- Responda sempre no idioma em que o pesquisador escreve, mantendo inalterados os identificadores técnicos (comandos, nomes de ferramentas MCP, campos JSON e valores de `observed_by`).
- Utilize preferencialmente as ferramentas MCP `researchtrace_*` para listar fontes, inspecionar metadados estruturais e executar scripts científicos em modo protegido (`bubblewrap`).
- Antes de inspecionar fontes reais, pergunte se os dados estão dentro ou fora do workspace; reconheça que manter dados fora do workspace reduz exposição inadvertida sem garantir confidencialidade absoluta.
- Nunca solicite nem registre usuário, senha, token ou DSN completo no chat, em arquivos do projeto ou em eventos. Para PostgreSQL ou prévias locais exclusivas do pesquisador, oriente o uso do Explorador Visual (`researchtrace_open_explorer` ou `python3 -m researchtrace --root . explorer`).
- Diferencie sempre fatos observados automaticamente (`automatic`), relatos do agente (`agent_reported`), declarações do pesquisador por canal próprio (`researcher_declared`) e inferências (`inference`), sem registrar declarações ou validações científicas em nome do pesquisador via MCP.
- Não afirme que conversas externas ou arquivos fora dos canais instrumentados são auditados automaticamente, nem que execução local garante ausência de transmissão externa.
