# Guia Inicial — ResearchTrace Workspace

## 1. Requisitos e compatibilidade

- **Sistema operacional verificado:** **Ubuntu Linux** com Python `3.11+` e `bubblewrap` (`bwrap`) para o modo protegido.
- **macOS:** componentes que não dependem de `bubblewrap` podem funcionar, mas **não foram testados** nesta versão.
- **Windows:** o pacote **não é utilizável** na versão `0.4.0`, porque `researchtrace/audit.py` importa `fcntl` no nível do módulo. Pesquisadores em Windows podem aplicar integralmente a sistemática sem o Workspace (Modalidade 1 — ver [`prompts/10_utilizacao_sem_workspace.md`](../prompts/10_utilizacao_sem_workspace.md)).
- **Dependências obrigatórias (núcleo):** Python `3.11+` (apenas biblioteca padrão, para CSV e SQLite), `bubblewrap` (`bwrap`) para o modo protegido e `python3-tk` para o Explorador Visual.
- **Extras opcionais (`pyproject.toml`):** `xlsx` (`openpyxl`), `postgres` (`psycopg[binary]`), `scientific` (`numpy`, `pandas`, `matplotlib` via wheels binários autocontidos no `.venv`) e `all` (inclui `xlsx`, `postgres` e `scientific`, recomendado para reproduzir a suíte completa de 32 testes no sandbox).

## 2. Instalação em ambiente virtual (Ubuntu Linux)

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade "setuptools>=77"
pip install -e ".[all]"
```

Para instalar apenas o núcleo sem bibliotecas extras, utilize `pip install -e .` (ou `pip install .` para instalação construída não editável). O manual técnico e metodológico publicado de forma independente está disponível em `https://doi.org/10.5281/zenodo.25098556` (DOI conceitual: `10.5281/zenodo.25098555`).

## 3. Demonstrações sintéticas (sempre em cópia separada)

> **Importante:** execute as demonstrações sintéticas **exclusivamente em um diretório de treinamento limpo**, extraído do pacote de distribuição (por exemplo, em `/tmp/rt_demo`), nunca sobre o diretório de uma pesquisa em andamento nem copiando `audit/`, `config/` ou `.venv` de um projeto ativo.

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

### Resultado esperado de `verify` após as demonstrações

Após executar `examples/run_demos.py`, o comando `python3 -m researchtrace --root . verify` retorna:

- `chain_valid: true` e `valid: true` com 3 eventos encadeados;
- **2 artefatos `intact`**: os arquivos liberados em `results/released/` (`quantitative_result.csv` e `qualitative_result.json`), acessíveis no workspace e conferidos por SHA-256;
- **4 artefatos `unverifiable`** e **`artifacts_all_intact: false`**: as demonstrações executam deliberadamente em um diretório temporário próprio (`tempfile.TemporaryDirectory`) para não deixar resíduos na área protegida real do pesquisador; após o término do script demonstrativo, esse diretório temporário é removido, tornando os artefatos intermediários da área protegida não verificáveis pelo `verify` padrão (o que é o comportamento esperado e transparente, descrito em [`docs/RELATORIO_DEMONSTRACOES.md`](RELATORIO_DEMONSTRACOES.md)).

## 4. Utilização com suas próprias fontes

- **Fontes locais (CSV, XLSX, SQLite):** execute `python3 -m researchtrace --root . explorer` para selecionar arquivos, inspecionar metadados, visualizar prévia local exclusiva do pesquisador e autorizar a liberação de resultados aprovados para `results/released/`.
- **Fontes fora do workspace:** utilize `python3 -m researchtrace --root . register-source /caminho/arquivo.csv` para associar um identificador opaco (`src_001`). Lembre-se de que isso reduz a exposição inadvertida, mas não garante isolamento completo contra processos sob o mesmo usuário do sistema operacional.
- **PostgreSQL (opcional):** na aba *PostgreSQL (Opcional)* do Explorador Visual, informe endereço, porta, banco, usuário e senha. O campo **Modo TLS** inicia em `automático` (`verify-full` para hosts remotos e `prefer` para `localhost`), e as credenciais permanecem apenas na memória volátil da sessão.
- **No Antigravity:** abra `ResearchTrace.code-workspace`, consulte [`COMECE_AQUI.md`](../COMECE_AQUI.md) e utilize linguagem natural com as ferramentas MCP `researchtrace_*`, os protocolos em [`prompts/`](../prompts/README.md) e, se desejar, a equipe opcional de agentes especializados.

![Explorador Visual — Fontes Locais e Metadados](screenshots/explorador_fontes_locais.png)

![Explorador Visual — Configuração Opcional de PostgreSQL](screenshots/explorador_postgresql_config.png)
