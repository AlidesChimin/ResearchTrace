# Iniciativas correlatas e contexto acadêmico

## 1. Disseminação contemporânea da IA generativa na pesquisa

A incorporação de modelos de inteligência artificial generativa às rotinas de pesquisa científica ocorre simultaneamente em diferentes áreas do conhecimento e em diversos países. Pesquisadores, laboratórios, universidades e comunidades de código aberto têm buscado formas concretas de aproveitar essas tecnologias no apoio à programação, à organização documental e ao tratamento de dados sem abrir mão de seus fundamentos epistemológicos, de seu rigor metodológico e dos princípios éticos aplicáveis a cada campo.

Nesse cenário dinâmico, é natural que existam trabalhos anteriores, contemporâneos ou em desenvolvimento que enfrentem preocupações semelhantes e que ainda sejam desconhecidos pelo autor. O ResearchTrace **não reivindica pioneirismo absoluto, exclusividade conceitual nem originalidade exaustivamente comprovada**. O levantamento sintetizado abaixo tem caráter exploratório, registra contribuições relevantes identificadas em dezembro de 2026 e não atribui influência histórica a iniciativas conhecidas posteriormente à concepção da proposta.

## 2. Contribuições correlatas por eixo de problema

O uso complementar de qualquer uma das ferramentas abaixo é inteiramente facultativo e depende das necessidades de cada pesquisa.

### 2.1. Proveniência computacional e empacotamento reprodutível

- **PROV-DM (W3C — Moreau; Missier, 2013):** modelo de dados de referência para representação formal de entidades, atividades e agentes na proveniência científica.
- **noWorkflow (Murta et al., 2015; Pimentel et al., 2017):** ferramenta desenvolvida na Universidade Federal Fluminense (UFF) para captura e análise automática da proveniência de scripts Python.
- **DfAnalyzer (Silva et al., 2018):** sistema de análise em tempo de execução de fluxos de dados científicos com captura de proveniência.
- **DataLad (Halchenko et al., 2021):** plataforma baseada em Git e git-annex para versionamento conjunto de código, dados e relações de derivação.
- **RO-Crate (Leo et al., 2024):** especificação aberta para empacotamento estruturado de objetos de pesquisa e proveniência de execuções.
- **Flowcept (Souza et al., 2023) e PROV-AGENT (Souza et al., 2025):** soluções voltadas à observabilidade de dados e à extensão do modelo PROV para rastrear interações de agentes de IA em fluxos científicos.

### 2.2. Processamento local com redução de exposição de dados sensíveis

- **OpenSAFELY (Williamson et al., 2020):** infraestrutura de referência em epidemiologia clínica que permite desenvolver código contra dados sintéticos e executá-lo em ambiente institucional controlado sem extração dos registros originais.
- **LADAL (Language Data Commons of Australia):** tutoriais voltados à análise com preservação de privacidade usando dados sintéticos substitutos (*synthetic data proxies*).
- **Metadata-driven AI (Pawlak; Sulejmani; Cabot, 2026):** padrão arquitetural que organiza a análise de dados assistida por LLMs a partir de metadados estruturais.

### 2.3. Declaração transparente do uso de IA e ambientes científicos com agentes

- **AID Framework (Weaver, 2024):** proposta estruturada de declaração de uso de inteligência artificial em trabalhos acadêmicos e científicos.
- **Agent Laboratory (Schmidgall et al., 2025), AIPOCH Open-Science (Ouyang et al., 2026) e Lightcone Research Stack / ASTRA:** iniciativas voltadas a bancadas de pesquisa assistidas por agentes de IA, empacotamento reprodutível e especificação de artefatos.
- **Crítica à automação excessiva (Luo; Kasirzadeh; Shah, 2026):** análise dos riscos metodológicos e epistêmicos quando a automação reduz a visibilidade e o controle crítico do pesquisador sobre o processo científico.

### 2.4. Produção brasileira sobre IA na metodologia científica

No Brasil, o debate metodológico e institucional tem contado com contribuições em diversas áreas, incluindo as diretrizes práticas para uso ético e responsável de IA generativa (Sampaio; Sabbatini; Limongi, 2024; Sampaio et al., 2024; Sampaio, 2026), estudos empíricos sobre IA generativa na análise qualitativa e em administração (Marcolin et al., 2025; Ribeiro; Kawachi-Furlan; Rocha, 2026), protocolos aplicados à análise espacial e sensoriamento remoto (Pacheco, 2025), análises sobre metodologia científica e institucionalização universitária da IA generativa (Monteiro; Assis, 2025; Moreira, 2026), além das normativas do CNPq, da Inaep e das universidades públicas.

## 3. Posicionamento específico do ResearchTrace

Em vez de substituir sistemas consolidados de proveniência científica ou propor agentes autônomos que conduzam a pesquisa em lugar do pesquisador, o ResearchTrace concentra-se em uma sistemática leve e na sua implementação local opcional voltada a **instrumentos computacionais circunstanciais** — scripts e pequenos programas criados sob demanda para etapas específicas da pesquisa — preservando a autonomia interpretativa do pesquisador e a transparência sobre o que foi efetivamente executado e o que permanece fora da cobertura automática.
