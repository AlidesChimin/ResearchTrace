# Princípios metodológicos e modalidades de utilização do ResearchTrace

O **ResearchTrace** é uma sistemática de instrumentação científica assistida por inteligência artificial, orientada pela transparência e pela auditabilidade dos procedimentos. A proposta tem por eixo os **instrumentos computacionais circunstanciais** e **não constitui um método científico universal**, um gerenciador de projetos ou uma plataforma de automação integral da investigação.

A auditabilidade orienta a própria maneira de empregar ferramentas de IA durante a pesquisa, e o **ResearchTrace Workspace** constitui uma implementação computacional facultativa dessa sistemática, não condição necessária para adotá-la.

## 1. Dez princípios metodológicos

Os princípios a seguir mantêm a nomenclatura e a ordem consolidadas da sistemática e são aplicados em medida proporcional à relevância de cada instrumento para os resultados da pesquisa:

1. **Autonomia científica:** cabe ao pesquisador definir os referenciais, os critérios metodológicos e a interpretação dos resultados. A IA pode auxiliar, sem assumir essas decisões.
2. **Instrumentação circunstancial:** construir instrumentos delimitados à necessidade concreta da investigação, em condições que permitam sua compreensão e conferência.
3. **Transparência procedimental:** documentar a finalidade, as ferramentas utilizadas, a participação da IA, os critérios e os procedimentos relevantes, distinguindo o código sugerido do efetivamente executado e a interpretação do resultado.
4. **Auditabilidade:** organizar o percurso instrumental de maneira que possa ser examinado posteriormente, reconhecendo a origem e os limites de cobertura dos registros. Este princípio orienta os demais.
5. **Verificação computacional:** conferir o funcionamento dos instrumentos, preferencialmente com dados sintéticos de resposta conhecida antes da aplicação aos dados reais. A verificação computacional não equivale à validação científica.
6. **Proveniência:** associar instrumentos, entradas, condições de execução e saídas, na medida em que esses elementos puderem ser identificados e registrados.
7. **Preservação documental:** conservar a versão dos instrumentos relevantes, mesmo depois de encerrada sua utilização, bem como os registros necessários à compreensão do procedimento.
8. **Proteção da informação:** limitar a exposição à IA, considerando as permissões e normas éticas, jurídicas e institucionais aplicáveis. A execução local não assegura ausência de transmissão externa.
9. **Independência tecnológica:** utilizar os princípios e protocolos independentemente do fornecedor de IA ou de um software específico, respeitadas as condições técnicas das ferramentas adotadas.
10. **Economia operacional:** estabelecer registros proporcionais à relevância dos procedimentos, sem impor documentação burocrática de interações triviais.

## 2. Três modalidades facultativas de utilização

A sistemática pode ser utilizada em três modalidades facultativas. A escolha depende dos recursos computacionais, das condições de acesso aos dados e das necessidades da pesquisa. O pesquisador pode alternar entre elas, sem que uma modalidade constitua requisito para outra ou represente maior rigor científico. Linha de comando (CLI), servidor MCP e hooks são formas de operação, não gradações de rigor.

| Recurso ou prática | Modalidade 1: princípios e protocolos sem Workspace | Modalidade 2: Workspace sem agentes especializados (CLI, Explorador ou agente único via MCP) | Modalidade 3: Workspace com agentes especializados (delegação facultativa) |
|---|---|---|---|
| Construção de instrumentos com IA | Sim, em qualquer interface ou assistente | Sim, com agente único (inclusive via MCP) ou por linha de comando | Sim, com delegação facultativa aos sete perfis no Antigravity |
| Exposição limitada aos dados | Por disciplina do pesquisador (estrutura e dados sintéticos) | Ferramentas MCP retornam metadados por padrão; Explorador com prévia local | Igual à Modalidade 2 |
| Verificação com dados sintéticos de resposta conhecida | Manual (execução local pelo pesquisador) | Manual ou assistida; execução registrada (`run` ou `researchtrace_run_script`) | Assistida por perfil validador; execução registrada |
| Execução isolada com `bubblewrap` (Ubuntu Linux) | Não depende do Workspace (a critério do pesquisador) | Sim (`bubblewrap` em Ubuntu Linux) | Sim (`bubblewrap` em Ubuntu Linux) |
| Preservação do instrumento executado | Manual (cópia datada, registro de ambiente/dependências e SHA-256) | Automática (`instruments/` + `executed_script_sha256`) | Automática (`instruments/` + `executed_script_sha256`) |
| Registro de proveniência | Diário manual de instrumentação | Cadeia JSONL (`AuditStore`) com estatuto de origem (`observed_by`) | Cadeia JSONL, com hooks de ciclo de vida do Antigravity |
| Liberação explícita de resultados | Por disciplina do pesquisador | Sim, via Explorador Visual ou linha de comando (`release`) | Igual à Modalidade 2 |
| Rascunho revisável de declaração de uso da IA | Redigido manualmente com base no diário | Gerado por `report` / `researchtrace_generate_report` | Gerado por `report` / `researchtrace_generate_report` |
| Requisitos | Nenhum além das ferramentas escolhidas (Linux, macOS ou Windows) | Ubuntu Linux, Python `3.11+` e `bubblewrap` | Requisitos da Modalidade 2 e Google Antigravity |

## 3. Exemplo resumido da Modalidade 1 (sem o Workspace)

Um pesquisador em Windows, macOS ou Linux que trabalhe com qualquer interface de IA pode aplicar a sistemática sem instalar o ResearchTrace Workspace:

1. **Descreve apenas a estrutura dos dados** (nomes das colunas, tipos e unidade de observação) sem enviar registros originais confidenciais.
2. **Solicita um instrumento computacional circunstancial** acompanhado de um pequeno conjunto sintético (por exemplo, 5 ou 6 linhas) cujo resultado possa ser conferido manualmente.
3. **Executa o script localmente** sobre o conjunto sintético, compara o resultado com o cálculo manual e só depois aplica o mesmo arquivo aos dados reais.
4. **Preserva os arquivos, o ambiente, as dependências relevantes e registra os hashes SHA-256** com comandos do sistema operacional (`sha256sum` no Linux, `shasum -a 256` no macOS ou `Get-FileHash -Algorithm SHA256` no PowerShell do Windows), lembrando que um hash identifica a sequência exata de bytes de um arquivo, mas não garante por si só a reprodução sem preservação das dependências e condições de execução.
5. **Mantém um diário sucinto de instrumentação** (ou a ficha facultativa) para fundamentar a declaração de utilização da inteligência artificial.

Consulte o protocolo completo da Modalidade 1 em [`prompts/10_utilizacao_sem_workspace.md`](../prompts/10_utilizacao_sem_workspace.md).
