# Biblioteca de Protocolos de Interação (`prompts/`)

Estes protocolos em linguagem natural são **opcionais e adaptáveis** a qualquer área científica. Eles evitam que o pesquisador precise memorizar comandos de terminal, não impõem abordagens teóricas ou metodológicas gerais, não exigem registro manual contínuo e **não substituem mecanismos técnicos de segurança**.

Recomenda-se verificar todo instrumento computacional com **dados sintéticos de resposta conhecida** antes da aplicação aos dados reais.

## Aplicabilidade às três modalidades do ResearchTrace

Os protocolos desta biblioteca atendem às **três modalidades facultativas** descritas em [`docs/PRINCIPIOS_E_MODALIDADES.md`](../docs/PRINCIPIOS_E_MODALIDADES.md) — Modalidade 1 (princípios e protocolos sem Workspace), Modalidade 2 (Workspace sem agentes especializados, com CLI, Explorador Visual ou agente único via MCP) e Modalidade 3 (Workspace com agentes especializados opcionais). Nenhuma modalidade constitui requisito para outra nem representa maior rigor científico:

| Protocolo | Categoria | Modalidades aplicáveis | Depende de ferramentas MCP do Workspace? |
|---|---|---|---|
| [00_primeiro_comando.md](00_primeiro_comando.md) | 1. Inicialização | Modalidades 2 e 3 (com agente MCP) | Sim (`researchtrace_status`, `researchtrace_list_sources`) |
| [01_reconhecimento_das_fontes.md](01_reconhecimento_das_fontes.md) | 2. Funcionalidades do Workspace | Modalidades 2 e 3 | Sim (MCP) ou CLI/Explorador |
| [02_desenvolvimento_de_instrumentos.md](02_desenvolvimento_de_instrumentos.md) | 3. Instrumentos circunstanciais | Modalidades 1, 2 e 3 | Opcional (com MCP nas Mod. 2/3; adaptável sem MCP na Mod. 1) |
| [03_processamento_protegido.md](03_processamento_protegido.md) | 2. Funcionalidades do Workspace | Modalidades 2 e 3 | Sim (`researchtrace_run_script`) ou CLI `run`/`release`/`cleanup` |
| [04_pesquisa_quantitativa.md](04_pesquisa_quantitativa.md) | 3. Instrumentos circunstanciais | Modalidades 1, 2 e 3 | Opcional (com MCP nas Mod. 2/3; adaptável sem MCP na Mod. 1) |
| [05_pesquisa_qualitativa.md](05_pesquisa_qualitativa.md) | 3. Instrumentos circunstanciais | Modalidades 1, 2 e 3 | Opcional (com MCP nas Mod. 2/3; adaptável sem MCP na Mod. 1) |
| [06_validacao_dos_resultados.md](06_validacao_dos_resultados.md) | 3. Instrumentos circunstanciais | Modalidades 2 e 3 (registro via terminal) | **Não** — executado diretamente pelo pesquisador no terminal (`researchtrace record`) |
| [07_reproducao_computacional.md](07_reproducao_computacional.md) | 2. Funcionalidades do Workspace | Modalidades 2 e 3 | Sim (MCP) ou CLI `verify`/`run` |
| [08_auditoria_cientifica.md](08_auditoria_cientifica.md) | 2. Funcionalidades do Workspace | Modalidades 2 e 3 | Sim (`researchtrace_verify_audit`, `researchtrace_generate_report`) ou CLI |
| [09_declaracao_de_uso_da_ia.md](09_declaracao_de_uso_da_ia.md) | 2. Funcionalidades do Workspace | Modalidades 2 e 3 | Sim (`researchtrace_generate_report`) ou CLI `report` |
| [10_utilizacao_sem_workspace.md](10_utilizacao_sem_workspace.md) | 3. Instrumentos circunstanciais | **Modalidade 1 (sem Workspace)** | **Não** — funciona em qualquer interface de IA e qualquer sistema operacional |

> **Nota sobre idiomas:** o português é a referência autoral desta versão candidata (`0.4.0`). As versões completas em inglês, espanhol e francês em cada arquivo serão consolidadas após a aprovação da redação definitiva em português e submetidas a revisão linguística independente.
