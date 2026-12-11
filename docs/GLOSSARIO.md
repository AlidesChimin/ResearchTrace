# Glossário terminológico em quatro idiomas — ResearchTrace

Este glossário estabelece a correspondência terminológica oficial do ResearchTrace entre o português (referência autoral) e as versões em inglês, espanhol e francês.

| Português (referência) | Inglês | Espanhol | Francês |
|---|---|---|---|
| Sistemática de instrumentação científica assistida por inteligência artificial | Systematic approach to AI-assisted scientific instrumentation | Sistemática de instrumentación científica asistida por inteligencia artificial | Démarche systématique d'instrumentation scientifique assistée par l'intelligence artificielle |
| Instrumentos computacionais circunstanciais | Task-specific computational instruments | Instrumentos computacionales circunstanciales | Instruments informatiques de circonstance |
| ResearchTrace Workspace | ResearchTrace Workspace | ResearchTrace Workspace | ResearchTrace Workspace |
| Protocolos de interação científica | Scientific interaction protocols | Protocolos de interacción científica | Protocoles d'interaction scientifique |
| Agentes especializados | Specialized agents | Agentes especializados | Agents spécialisés |
| Proveniência computacional | Computational provenance | Procedencia computacional | Provenance computationnelle |
| Registros de proveniência | Provenance records | Registros de procedencia | Enregistrements de provenance |
| Auditabilidade científica | Scientific auditability | Auditabilidad científica | Auditabilité scientifique |
| Existência operacional | Operational lifespan | Existencia operativa | Durée de vie opérationnelle |
| Existência documental | Documentary persistence | Persistencia documental | Pérennité documentaire |
| Execução protegida | Protected execution | Ejecución protegida | Exécution protégée |
| Isolamento computacional | Computational isolation (sandboxing) | Aislamiento computacional | Isolement computationnel (bac à sable) |
| Verificação computacional | Computational verification | Verificación computacional | Vérification computationnelle |
| Validação científica | Scientific validation | Validación científica | Validation scientifique |
| Evidências científicas | Scientific evidence | Evidencia científica | Éléments de preuve scientifiques |
| Declaração de utilização da IA | AI use statement | Declaración de uso de la IA | Déclaration d'utilisation de l'IA |

## Regras de uso terminológico

1. **Primeira ocorrência em inglês:** na primeira ocorrência de *"task-specific computational instruments"* em cada documento em inglês, incluir a definição: *built for a particular research need, possibly short-lived in operation, yet of lasting documentary relevance*.
2. **Termos a evitar:** nas traduções para o inglês, evitar *framework*, *workflow* (quando se referir à sistemática) e *circumstantial* (como tradução de *circunstancial*). Em francês, **não** usar *évidence* (falso cognato) para *evidências científicas*; usar *éléments de preuve scientifiques*.
3. **Verificação e validação:** a distinção entre *verificação computacional* (*computational verification*) e *validação científica* (*scientific validation*) segue a convenção consolidada em computação científica (Oberkampf; Roy, 2010), preservando *validação científica* exclusivamente para o juízo substantivo do pesquisador.
4. **Identificadores técnicos inalterados:** nunca traduzir comandos (`researchtrace`, `verify`, `report`, `release`), nomes de ferramentas MCP (`researchtrace_*`), nomes de agentes (`researchtrace-*`), campos JSON (`executed_script_sha256`, `inputs_sha256`, `network_isolated`, `canary_check_status`) ou valores de `observed_by` (`automatic`, `agent_reported`, `researcher_declared`, `inference`).
