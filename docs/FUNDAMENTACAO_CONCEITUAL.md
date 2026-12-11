# Fundamentação conceitual do ResearchTrace

## 1. Posicionamento diante das normas científicas

O ResearchTrace não se opõe às normas das instituições científicas brasileiras, aos comitês de ética em pesquisa (CEP), à **Instância Nacional de Ética em Pesquisa (Inaep)**, à Lei Geral de Proteção de Dados Pessoais (Lei nº 13.709/2018 — LGPD) ou às diretrizes de agências de fomento como o CNPq. Pelo contrário, reconhece a legitimidade dessas normas e busca oferecer suporte operacional para que o pesquisador documente suas práticas de forma transparente e verificável.

## 2. Problemática central

A problemática que motiva o ResearchTrace reside no possível descompasso entre a velocidade das regulamentações institucionais sobre o uso de inteligência artificial generativa e a investigação sistemática de suas potencialidades metodológicas na pesquisa científica.

Em muitos contextos, a discussão restringe-se à permissão ou vedação genérica de uso de modelos, deixando em aberto como aproveitar a capacidade da IA para construir instrumentos computacionais específicos — como scripts de análise, validadores, extratores e pequenos aplicativos Python — reduzindo a exposição desnecessária de dados sensíveis e preservando a rastreabilidade do percurso científico.

## 3. Distinções conceituais estruturantes

O objeto central do ResearchTrace é a **sistemática de instrumentação científica assistida por inteligência artificial**, e não o software tomado isoladamente. Para evitar confusões entre método de trabalho, ambiente computacional, artefatos produzidos e evidências substantivas da pesquisa, a proposta adota sete distinções operacionais:

1. **Sistemática de instrumentação científica assistida por IA:** o núcleo conceitual e metodológico da proposta — a forma de organizar o trabalho em que a inteligência artificial apoia a concepção e a depuração de procedimentos computacionais a partir de metadados estruturais ou dados sintéticos, orientando o próprio uso da IA pela auditabilidade e preservando a autoria e a decisão científica com o pesquisador.
2. **ResearchTrace Workspace:** uma implementação computacional local e **facultativa** dessa sistemática (núcleo de auditoria, executor protegido, adaptadores de fontes, servidor MCP e explorador visual), não constituindo condição necessária para adotar os princípios do ResearchTrace.
3. **Instrumentos computacionais circunstanciais:** scripts, consultas SQL e pequenos aplicativos desenvolvidos para necessidades específicas de uma pesquisa. Um instrumento desse tipo pode ter **existência operacional temporária** (empregado em uma etapa ou recorte pontual) e **existência documental duradoura** (sua versão exata em SHA-256 precisa permanecer identificável para reprodução e auditoria futura).
4. **Protocolos de interação científica:** roteiros textuais opcionais e adaptáveis (em `prompts/`) que estruturam a colaboração em linguagem natural com ferramentas de IA em qualquer uma das três modalidades de uso, sem substituir mecanismos técnicos de segurança nem impor referenciais teóricos.
5. **Agentes especializados:** perfis opcionais de delegação configurados para o Antigravity (`.agents/agents/`) que organizam responsabilidades como reconhecimento de fontes, construção de instrumentos, conferência computacional e verificação de proveniência, sem assumir autoridade de validação científica em nome do pesquisador.
6. **Registros de proveniência:** os eventos em `audit/events.jsonl` (ou no diário de instrumentação, na Modalidade 1) que vinculam solicitações, versões exatas dos scripts executados, entradas utilizadas, saídas produzidas e registros de validação, distinguindo seu estatuto de origem (`automatic`, `agent_reported`, `researcher_declared`, `inference`).
7. **Evidências científicas efetivamente mobilizadas:** os dados, resultados validados e argumentos empíricos ou teóricos que o pesquisador assume para fundamentar conclusões — responsabilidade que não é transferida ao software nem ao modelo de IA.

## 4. Distinção fundamental sobre execução local

**Execução local não garante automaticamente ausência de transmissão externa.**

Um script executado na máquina do pesquisador pode interagir com bibliotecas, telemetria, variáveis de ambiente, arquivos compartilhados, terminal ou ferramentas de um agente que enviam contexto a provedores externos. Por essa razão, o ResearchTrace Workspace reduz a exposição inadvertida ao operar sobre metadados por padrão, suprimir saídas de terminal no modo protegido, separar saídas em área restrita, exigir ação explícita para liberação e explicitar suas limitações de cobertura.

## 5. Estatuto epistemológico e escopo

Não se apresenta neste documento uma classificação epistemológica definitiva da proposta enquanto ferramenta, técnica ou método, nem se transforma o ResearchTrace em método científico universal. A discussão teórica aprofundada será desenvolvida posteriormente pelo autor em publicação específica, na qual eventual utilização de ferramentas de inteligência artificial será declarada conforme as normas editoriais e institucionais aplicáveis.
