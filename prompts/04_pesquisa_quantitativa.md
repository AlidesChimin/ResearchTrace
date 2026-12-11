# 04 — Instrumentos Quantitativos, Estatísticos e Geográficos / Quantitative, Statistical & Geographical Instruments

**Categoria:** 3. Desenvolvimento de instrumentos computacionais circunstanciais  
**Finalidade / Purpose:** Criar scripts reproduzíveis para análises quantitativas, estatísticas e geográficas (Estatística Geográfica e outras áreas) a partir de tabelas CSV, XLSX, SQLite ou PostgreSQL, verificando-os com dados sintéticos de resposta conhecida antes dos dados reais.  
**Requisitos / Requirements:** Fonte tabular/relacional inspecionada por metadados. O núcleo do ResearchTrace funciona apenas com a biblioteca padrão do Python e SQLite; bibliotecas científicas como `numpy`, `pandas` e `matplotlib` (além de `openpyxl`) são **opcionais** e devem ser instaladas previamente pelo pesquisador no `.venv` do projeto quando necessárias.  
**Funcionalidades acionadas / Triggered tools:** `researchtrace_inspect_source`, `researchtrace_record_activity`, `researchtrace_run_script`.  
**Limitações conhecidas / Known limitations:** A execução protegida não possui acesso à rede nem a servidores externos; gráficos ou tabelas gerados ficam na área protegida até liberação explícita pelo pesquisador; arquivos binários/comprimidos (como PNG, PDF ou XLSX) não são inspecionados internamente pelo detector de canários e devem ser examinados localmente pelo pesquisador antes da liberação.

## Português

**Exemplo Quantitativo / Estatístico (geral):**
```text
A partir dos metadados de `<tabela.csv_ou_sqlite>`, crie um instrumento computacional circunstancial em Python para calcular estatísticas descritivas (média, mediana, desvio-padrão e quartis) agrupadas por `<coluna_grupo>`, salvando o resultado em CSV. Utilize apenas a biblioteca padrão ou bibliotecas opcionais que já estejam instaladas no meu `.venv` (`numpy`, `pandas`, `matplotlib` são opcionais e instaladas por mim quando necessárias). Verifique primeiro com 6 linhas sintéticas de resposta conhecida e execute via `researchtrace_run_script`.
```

**Exemplo de Estatística Geográfica:**
```text
A partir dos metadados de `<indicadores_municipais.csv>`, crie um instrumento computacional circunstancial em Python para calcular a densidade populacional, a média ponderada por população e o quociente locacional por microrregião ou unidade territorial, gerando uma tabela agregada sem expor registros individuais. Verifique primeiro com municípios sintéticos de resposta conhecida e execute via `researchtrace_run_script`.
```

## English

**Quantitative / Statistical Example (general):**
```text
From the metadata of `<table.csv_or_sqlite>`, create a task-specific computational instrument in Python (built for a particular research need, possibly short-lived in operation, yet of lasting documentary relevance) to compute descriptive statistics (mean, median, standard deviation, and quartiles) grouped by `<group_column>`, saving the summary to CSV. Use only the standard library or optional packages already installed in my `.venv` (`numpy`, `pandas`, and `matplotlib` are optional and installed by the researcher when needed). Verify first on 6 synthetic rows with known expected results and execute via `researchtrace_run_script`.
```

**Geographical Statistics Example:**
```text
From the metadata of `<municipal_indicators.csv>`, create a task-specific Python instrument to compute population density, population-weighted averages, and location quotients by microregion or territorial unit, outputting an aggregated table without exposing individual records. Verify first on synthetic municipalities with known expected output and run via `researchtrace_run_script`.
```
