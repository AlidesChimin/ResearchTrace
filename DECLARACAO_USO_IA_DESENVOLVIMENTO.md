# Declaração de utilização de inteligência artificial no desenvolvimento do ResearchTrace

Esta declaração registra, de modo transparente, a participação de ferramentas de inteligência artificial no desenvolvimento do código, dos testes, das auditorias e da documentação do **ResearchTrace** até a versão candidata `0.4.0`. O texto abaixo foi consolidado para revisão e aprovação final pelo autor, **Alides Baptista Chimin Junior**, que assume responsabilidade integral pelas decisões técnicas, conceituais, metodológicas e editoriais do projeto.

As ferramentas de inteligência artificial listadas a seguir atuaram como assistentes operacionais sob direção do autor e **não são coautoras** do software nem da documentação.

## Ferramentas, modelos, etapas e finalidades registradas

| Ferramenta / Ambiente de IA | Modelo / Versão | Etapa do trabalho | Finalidade principal |
|---|---|---|---|
| ChatGPT (OpenAI) | Não registrado nas etapas iniciais | Concepção operacional, revisões técnicas, minuta inicial (`rev01`), revisão autoral/editorial da `rev05` e análise do parecer final | Apoio à estruturação conceitual, revisões críticas de segurança e escopo, levantamento bibliográfico exploratório, revisão da voz acadêmica e parecer editorial da `rev05` |
| Codex (OpenAI, via VS Code) | Não registrado | Implementação inicial do núcleo (`0.1.0`), avaliações técnicas (`0.3.4`) e conferência técnica final prevista para `0.4.0` | Escrita inicial dos módulos do núcleo (`AuditStore`, executor protegido e demonstrações sintéticas) e conferência técnica independente |
| Claude / Claude Code (Anthropic) | Não registrado (`0.3.0`–`0.3.5` e `rev02`–`04`); **Claude Opus 5.5** (auditoria final de 11 dez. 2026) | Avaliações independentes (`0.3.0` a `0.3.5`), revisões `02` a `04` do manual, especificação de ajustes finais e **auditoria final independente da `0.4.0` / `rev06`** | Revisão crítica do código e da documentação, levantamento independente de iniciativas correlatas e da produção brasileira, especificação de ajustes e auditoria final pré-publicação em cópia separada |
| Antigravity (Google) | **Gemini 4 Neon (High / Medium)** (consolidação `0.4.0` e `ed01`); versões anteriores não registradas | Desenvolvimento e consolidação (`0.2.0` a `0.4.0`), integração MCP/hooks/agentes, testes automatizados, diagramas vetoriais SVG e preparação editorial (`rev05`, `rev06` e `1ª edição`) | Implementação das correções `A-01` a `A-06`, adaptação dos módulos reaproveitados, verificação operacional do servidor MCP/hooks/agentes, elaboração dos diagramas vetoriais, organização gráfica, preparação das ilustrações e quadros, formatação ABNT e incorporação das correções dos pareceres |

## Limitações desta declaração

1. **Cobertura das conversas externas:** trocas realizadas em interfaces web ou ambientes externos fora do `AuditStore` não são registradas automaticamente pelo próprio ResearchTrace; o quadro acima resulta de declaração consolidada a partir dos registros de desenvolvimento do projeto.
2. **Responsabilidade e conferência humana:** a identificação das versões exatas de modelos utilizados em etapas anteriores não foi registrada em todos os momentos históricos (marcadas como *Não registrado*). Todo código, dado bibliográfico, referência normativa e texto destinado à publicação permanece sujeito à conferência e aprovação expressa do autor.
3. **Continuidade autoral de código reaproveitado:** os módulos `researchtrace/reused/seguranca_sql.py` e `researchtrace/reused/autenticacao_gui.py` derivam de configuração didática anterior preparada pelo próprio autor (`Workspace_GEPES`), com proveniência técnica preservada internamente em [`docs/ORIGENS_COMPONENTES.md`](docs/ORIGENS_COMPONENTES.md) e [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md), licenciados sob a licença MIT (`LICENSE`) por confirmação expressa do autor.
