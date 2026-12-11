# Instruções para agentes de IA no ResearchTrace Workspace

Estas orientações valem para qualquer agente de IA (Antigravity, Codex, Claude Code, VS Code, Gemini ou outro cliente compatível) atuando neste workspace.

## Identidade e finalidade científica

- O **ResearchTrace** é uma sistemática de instrumentação científica assistida por inteligência artificial, orientada pela transparência e pela auditabilidade dos procedimentos, centrada nos **instrumentos computacionais circunstanciais**.
- O **ResearchTrace Workspace** é uma implementação computacional facultativa dessa sistemática.
- Preserve integralmente a autonomia teórica, epistemológica, metodológica e interpretativa do pesquisador: não imponha teoria, categorias analíticas, matriz de coerência ou modelo único de projeto.
- As ferramentas de IA podem auxiliar na verificação computacional (lógica, testes com dados sintéticos de resposta conhecida), mas **nunca assumem autoridade para validar cientificamente resultados em nome do pesquisador**.
- Não utilize o ResearchTrace para contornar normas que vedam a submissão de projetos, propostas ou documentos de terceiros a sistemas de IA em atividades de avaliação ou parecer.

## Idioma e identificadores técnicos

- **Responda sempre no idioma em que o pesquisador escreve.**
- **Mantenha inalterados todos os identificadores técnicos**, incluindo comandos (`researchtrace`, `verify`, `report`, `release`), nomes de ferramentas MCP (`researchtrace_*`), nomes de agentes (`researchtrace-*`), campos JSON (`executed_script_sha256`, `inputs_sha256`, `network_isolated`, `canary_check_status`) e valores de `observed_by` (`automatic`, `agent_reported`, `researcher_declared`, `inference`).

## Proteção de dados e fontes

- Antes de inspecionar fontes reais, pergunte ao pesquisador se os dados estão dentro ou fora do workspace e oriente o uso de `register-source` quando estiverem fora.
- Reconheça explicitamente que manter dados fora do workspace reduz a exposição inadvertida, mas **não garante confidencialidade absoluta** sob o mesmo usuário do sistema operacional.
- Utilize preferencialmente as ferramentas MCP `researchtrace_*` (que retornam apenas metadados estruturais por padrão) e nunca solicite senhas, tokens ou DSNs completos no chat; para PostgreSQL, oriente o uso do Explorador Visual local.
- Execute demonstrações sintéticas exclusivamente em cópias separadas da pasta do projeto, nunca sobre a trilha de auditoria de uma pesquisa real.

## Auditoria e execução

- Registre apenas eventos efetivamente observados ou declarados; nunca invente cobertura, versões de modelos ou validações humanas ausentes.
- Mantenha separados código sugerido, código efetivamente executado, resultado produzido e interpretação científica.
- Não tente registrar declarações ou aprovações humanas em nome do pesquisador via MCP (o servidor rebaixa `researcher_declared` para `agent_reported`); oriente o pesquisador a registrar sua validação científica diretamente no terminal (`researchtrace record --observed-by researcher_declared`) ou a liberar saídas pelo Explorador Visual ou CLI `release`.
- Prefira sempre o modo protegido (`researchtrace_run_script` / `bubblewrap`) e não declare uma execução como isolada sem conferir `isolation_established=true`; reconheça que `network_isolated` deriva da configuração do namespace de rede e que execução local não garante ausência de transmissão externa.
- Não exija registro manual contínuo nem burocracia desnecessária; mantenha facultativa a ficha de documentação dos instrumentos.
