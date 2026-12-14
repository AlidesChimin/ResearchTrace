# ResearchTrace

**Preservar o percurso instrumental da pesquisa, não apenas seus resultados.**

- **Identidade pública de divulgação do software:** [Território Livre](https://territoriolivre.net)
- **Autoria individual:** Alides Baptista Chimin Junior (ORCID: `0000-0002-7436-390X`)
- **Licença do software:** [MIT](LICENSE) (veja também [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md))
- **DOI do software (`v0.4.0`):** `10.5281/zenodo.25103096` — https://doi.org/10.5281/zenodo.25103096 (DOI conceitual: `10.5281/zenodo.25103095`)

O **ResearchTrace** é uma sistemática de instrumentação científica assistida por inteligência artificial, orientada pela transparência e pela auditabilidade dos procedimentos e centrada nos **instrumentos computacionais circunstanciais** (scripts, consultas e pequenos programas criados para necessidades específicas da investigação).

O **ResearchTrace Workspace** (versão `0.4.0`) é uma implementação computacional local e facultativa dessa sistemática, que oferece registro de proveniência em JSONL encadeado por SHA-256, execução protegida via `bubblewrap`, adaptadores de fontes orientados a metadados, Explorador Visual local, servidor MCP e equipe opcional de agentes especializados para o Antigravity. Adotar o Workspace **não é condição necessária** para aplicar a sistemática (ver Modalidade 1 em [`docs/PRINCIPIOS_E_MODALIDADES.md`](docs/PRINCIPIOS_E_MODALIDADES.md) e [`prompts/10_utilizacao_sem_workspace.md`](prompts/10_utilizacao_sem_workspace.md)).

> Esta versão (`0.4.0`) não constitui certificação de conformidade normativa, não é um método científico universal, não gerencia projetos de pesquisa e não substitui revisão humana, normas institucionais ou comitês de ética.

## Origem e trajetória

A sistemática resulta de experiências desenvolvidas pelo autor ao longo de aproximadamente três anos em suas atividades de pesquisa, ensino e orientação, formalizadas computacionalmente no **ResearchTrace Workspace** em dezembro de 2026 e divulgadas publicamente por meio do portal [Território Livre](https://territoriolivre.net). O desenvolvimento e a distribuição do software são de iniciativa autoral individual, sem atribuição de responsabilidade institucional, financiamento ou distribuição a terceiros. As normativas recentes de agências brasileiras, como as Portarias CNPq nº 2.664/2026 e nº 3.004/2026, compõem o contexto normativo com o qual a proposta dialoga, mas não constituem a origem de sua concepção.

## Princípios, modalidades e distinções conceituais

O ResearchTrace organiza-se em torno de **dez princípios metodológicos** e **três modalidades facultativas de utilização** (Modalidade 1: princípios e protocolos sem Workspace; Modalidade 2: Workspace sem agentes especializados, por CLI, Explorador Visual ou agente único via MCP; ou Modalidade 3: Workspace com equipe opcional de agentes especializados via MCP e hooks), preservando a autonomia teórica, metodológica e interpretativa do pesquisador. Consulte:

- [Princípios metodológicos e modalidades de utilização](docs/PRINCIPIOS_E_MODALIDADES.md)
- [Fundamentação conceitual](docs/FUNDAMENTACAO_CONCEITUAL.md)
- [Integridade científica, ética em pesquisa, proteção de dados e IA](docs/INTEGRIDADE_CIENTIFICA_E_IA.md)
- [Glossário terminológico em quatro idiomas](docs/GLOSSARIO.md)

## Principais capacidades do ResearchTrace Workspace (`0.4.0`)

- **Registros de proveniência (`AuditStore`):** eventos em `audit/events.jsonl` com `sequence_number` monotônico, bloqueio POSIX `fcntl.flock`, encadeamento SHA-256, distinção de origem (`automatic`, `agent_reported`, `researcher_declared`, `inference`), registro de operações recusadas (`operation_refused`), verificação em cinco estados de artefatos (`intact`, `modified`, `missing`, `purged_by_retention`, `unverifiable`) e exportação aberta (JSON, CSV, relatório Markdown e rascunho revisável de declaração de uso da IA).
- **Preservação do instrumento executado e contenção local:** no modo protegido (Linux), scripts executam em diretório restrito (`0700`) fora do workspace via `bubblewrap` (`--unshare-all --cap-drop ALL --clearenv`), preservando cópia identificável e SHA-256 do instrumento executado e das entradas, com suporte somente leitura às bibliotecas do `.venv`, política restritiva de terminal e recusa sem fallback silencioso caso `bubblewrap` falhe.
- **Canários sintéticos e liberação explícita:** `config/canaries.local.json` (`0600`) é consultado de forma centralizada pelo servidor MCP, pela CLI (`run` e `release`) e pelo Explorador Visual; saídas protegidas só passam para `results/released/` por ação explícita do pesquisador (limitado à detecção em conteúdo textual não comprimido).
- **Inspeção orientada a metadados e fontes externas:** `inspect_source`, `read_tabular`, `query_sqlite` e `inspect_postgres_metadata` operam sem retornar registros individuais por padrão, com política conservadora de cabeçalho para CSV/XLSX e registro opcional de fontes fora do workspace com identificadores opacos (`register-source`).
- **Explorador Visual local:** interface Tkinter independente de infraestrutura institucional, operando offline com CSV, XLSX e SQLite, além de configuração gráfica opcional de servidor PostgreSQL com credenciais mantidas apenas em memória volátil e **Modo TLS `automático`** (`verify-full` para hosts remotos, `prefer` para `localhost`).
- **Integração MCP e Antigravity (`.agents/`):** servidor MCP local em Python puro via `stdio` implementando a **revisão `2024-11-05` da especificação MCP**, hooks de ciclo de vida (`SessionStart`, `PostToolUse`, `Stop`), regras de workspace, skill de fluxo e equipe opcional de sete agentes especializados.

![Explorador Visual — Fontes Locais e Metadados](docs/screenshots/explorador_fontes_locais.png)

## Manual técnico publicado e citação

A sistemática **ResearchTrace** dispõe de documentação metodológica e técnica publicada de forma independente no Zenodo em acesso aberto (**CC BY 4.0**), que pode ser citada independentemente da utilização do **ResearchTrace Workspace**:

- **DOI do manual (v. 1.1, 14 dez. 2026):** `10.5281/zenodo.25204205` — https://doi.org/10.5281/zenodo.25204205
- **DOI conceitual (todas as versões):** `10.5281/zenodo.25098555` — https://doi.org/10.5281/zenodo.25098555
- **Referência ABNT:** CHIMIN JUNIOR, Alides Baptista. **ResearchTrace**: sistemática de instrumentação científica assistida por inteligência artificial: manual técnico e metodológico. 1. ed. (v. 1.1). Irati: Edição do autor / Zenodo, dez. 2026. DOI: https://doi.org/10.5281/zenodo.25204205.

A versão 1.1 incorpora orientações da **Portaria CAPES nº 494/2026** sobre declaração de uso de IA, verificação humana e documentação dos procedimentos de pesquisa. A atualização é exclusiva do manual. Para citar a implementação computacional, use o [DOI do ResearchTrace Workspace 0.4.0](https://doi.org/10.5281/zenodo.25103096).

## Instalação e verificação rápida (Ubuntu Linux)

Consulte [`COMECE_AQUI.md`](COMECE_AQUI.md) para iniciar em linguagem natural sem memorizar comandos, [`prompts/`](prompts/README.md) para a biblioteca de protocolos (inclusive sem Workspace) e [`docs/GUIA_INICIAL.md`](docs/GUIA_INICIAL.md) para instalação detalhada.

**Dependências:**
- **Núcleo obrigatório (`pip install .` ou `pip install -e .`):** Python 3.11+ (apenas biblioteca padrão, sem dependências externas) e `bubblewrap` (`bwrap`) para o modo protegido; `python3-tk` para o Explorador Visual.
- **Extras opcionais (`pyproject.toml`):** `xlsx` (`openpyxl`), `postgres` (`psycopg[binary]`) e `scientific` (`numpy`, `pandas`, `matplotlib`, via wheels binários autocontidos com bibliotecas nativas dentro do `.venv`).
- **Instalação completa e reprodução integral da suíte de 32 testes (`pip install -e ".[all]"` ou `pip install ".[all]"`):** inclui `xlsx`, `postgres` e `scientific` em ambiente virtual `.venv` (requer `setuptools>=77`).

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade "setuptools>=77"
pip install -e ".[all]"
```

> **Atenção:** execute as demonstrações sintéticas **apenas em um diretório de treinamento limpo** extraído a partir do pacote de distribuição (por exemplo, `/tmp/rt_demo`), nunca sobre o diretório de uma pesquisa em andamento nem copiando `audit/`, `config/` ou `.venv` de um projeto ativo.

```bash
mkdir -p /tmp/rt_demo
unzip -q ResearchTrace_0.4.0_publicacao_candidata_PT_final.zip -d /tmp/rt_demo
cd /tmp/rt_demo/ResearchTrace-0.4.0-candidate
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade "setuptools>=77"
pip install -e ".[all]"
python3 -m researchtrace --root . init
python3 -m unittest discover -s tests -v
python3 examples/run_demos.py
python3 -m researchtrace --root . verify
python3 -m researchtrace --root . report
```

Após `examples/run_demos.py`, `verify` deve retornar cadeia válida (`chain_valid: true`) com 3 eventos, 2 artefatos `intact` (arquivos liberados em `results/released/`) e 4 artefatos `unverifiable` (`artifacts_all_intact: false`), pois as demonstrações utilizam diretório temporário próprio para não deixar resíduos na área protegida real do pesquisador (ver [`docs/RELATORIO_DEMONSTRACOES.md`](docs/RELATORIO_DEMONSTRACOES.md)).

Para abrir o Explorador Visual local:

```bash
python3 -m researchtrace --root . explorer
```

## Compatibilidade de sistemas operacionais e plataformas de IA

- **Sistemas operacionais:** a versão `0.4.0` foi testada exclusivamente em **Ubuntu Linux** (com `bubblewrap`). Em **macOS**, componentes que não dependem de `bubblewrap` podem funcionar, mas **não foram testados**. Em **Windows**, o pacote **não é utilizável** nesta versão porque `researchtrace/audit.py` importa `fcntl` no nível do módulo. Pesquisadores em Windows ou macOS podem adotar a sistemática sem o Workspace (Modalidade 1).
- **Independência tecnológica:** o núcleo computacional do ResearchTrace Workspace é independente de plataforma de IA. A integração completa com agentes personalizados e hooks (`.agents/`) passou por **verificação operacional realizada pelo autor** no **Antigravity (`agy 1.5.28`)**. Avaliações independentes no **Codex (VS Code)** e no **Claude Code (VS Code)** demonstraram a possibilidade de utilização do núcleo via servidor MCP e CLI, o que não equivale a uma integração nativa completa (agentes, hooks ou adaptadores específicos para essas plataformas ficam registrados como desenvolvimentos futuros).

## Limitações conhecidas

O ResearchTrace não captura automaticamente conversas internas em provedores de IA além das chamadas ao servidor MCP e metadados de hooks. A execução local não garante ausência de transmissão externa; manter fontes fora do workspace reduz exposição inadvertida, mas não substitui isolamento por usuário distinto do sistema operacional; a detecção de canários examina apenas texto não comprimido; a cadeia SHA-256 local detecta adulteração parcial, mas não impede reescrita integral do arquivo; e a interface gráfica e os relatórios são gerados apenas em português nesta versão. Consulte a lista completa em [`docs/LIMITACOES.md`](docs/LIMITACOES.md).

## Iniciativas correlatas

O ResearchTrace insere-se em um movimento contemporâneo e plural de pesquisadores que buscam conciliar o uso de inteligência artificial generativa com rigor metodológico e transparência. Consulte [`docs/INICIATIVAS_CORRELATAS.md`](docs/INICIATIVAS_CORRELATAS.md) para o panorama exploratório de iniciativas correlatas em proveniência computacional, preservação de privacidade e declaração do uso de IA.

## Produtos e identificação persistente (DOI)

A publicação pública do ResearchTrace organiza-se em três produtos complementares:

1. **Manual técnico e metodológico (já publicado no Zenodo, 1ª edição, v. 1.1, CC BY 4.0):** `https://doi.org/10.5281/zenodo.25204205` (DOI conceitual: `https://doi.org/10.5281/zenodo.25098555`);
2. **Distribuição computacional do ResearchTrace Workspace `0.4.0`** (código-fonte, protocolos, agentes opcionais e documentação técnica do repositório; licença **MIT**; identidade pública de divulgação: [Território Livre](https://territoriolivre.net));
3. **Artigo científico futuro** (a ser elaborado posteriormente pelo autor).

Ao utilizar depósitos no Zenodo, distingue-se o **DOI de conceito** (*concept DOI*, que resolve sempre para a versão mais recente de um depósito) do **DOI de versão** (*version DOI*, que identifica de modo imutável uma edição específica citada em uma pesquisa).

## Uso de IA no desenvolvimento, licença e reutilização

A participação de ferramentas de inteligência artificial no desenvolvimento do código e da documentação está registrada em [`DECLARACAO_USO_IA_DESENVOLVIMENTO.md`](DECLARACAO_USO_IA_DESENVOLVIMENTO.md).

A proposta de licenciamento prevê licença MIT (`LICENSE`) para o código original do ResearchTrace, condicionada à confirmação formal pelo autor e à verificação institucional aplicável antes da publicação definitiva. Os dois módulos reaproveitados e sanitizados em `researchtrace/reused/` (`seguranca_sql.py` e `autenticacao_gui.py`) aguardam confirmação formal de direitos e licença pelo autor antes da distribuição pública definitiva. Consulte [`docs/ORIGENS_COMPONENTES.md`](docs/ORIGENS_COMPONENTES.md) e [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md).

> **Idiomas:** o português é a referência autoral desta versão candidata (`0.4.0`). As traduções completas para inglês, espanhol e francês serão consolidadas após a aprovação da redação definitiva em português e submetidas a revisão linguística independente. Consulte o resumo provisório em [`README.en.md`](README.en.md).
