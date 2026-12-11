# 05 — Instrumentos Qualitativos e Documentais / Qualitative & Documentary Instruments

**Categoria:** 3. Desenvolvimento de instrumentos computacionais circunstanciais  
**Finalidade / Purpose:** Construir scripts locais para organizar documentos textuais, entrevistas fictícias ou acervos documentais, mantendo separação estrita entre evidência literal, organização descritiva e interpretação humana.  
**Requisitos / Requirements:** Arquivos textuais autorizados; nenhuma categoria teórica prévia imposta pelo sistema.  
**Funcionalidades acionadas / Triggered tools:** `researchtrace_record_activity`, `researchtrace_run_script`.  
**Limitações conhecidas / Known limitations:** O script organiza trechos e frequências localmente, mas não realiza interpretação científica nem substitui a leitura crítica do pesquisador.

## Português

**Exemplo Qualitativo:**
```text
Crie um instrumento computacional circunstancial em Python local para organizar os arquivos de `<pasta_documentos>` em um JSON estruturado contendo, para cada documento, os campos separados `material_id`, `evidence_summary` (trechos literais selecionados por critério descritivo), `researcher_notes` (vazio para preenchimento humano) e `limit`. Verifique primeiro com dois documentos fictícios e execute via `researchtrace_run_script`.
```

**Exemplo Documental (Acervo / Legislação / Atas):**
```text
Desenvolva um instrumento computacional circunstancial em Python para indexar ocorrências de termos-chave, datas e referências normativas em um conjunto de documentos `.txt` locais, produzindo uma tabela de frequência e localização por arquivo (linha/documento), sem enviar o conteúdo integral dos documentos ao chat. Verifique primeiro com textos sintéticos e execute via `researchtrace_run_script`.
```

## English

**Qualitative Example:**
```text
Create a local task-specific computational instrument in Python (built for a particular research need, possibly short-lived in operation, yet of lasting documentary relevance) to organize files in `<documents_folder>` into structured JSON with separate fields for `material_id`, `evidence_summary` (literal excerpts selected by descriptive criteria), `researcher_notes` (empty for human completion), and `limit`. Verify first on two synthetic documents and run via `researchtrace_run_script`.
```

**Documentary Example (Archives / Legislation / Minutes):**
```text
Develop a task-specific Python script to index keyword occurrences, dates, and normative references across local `.txt` documents, producing a frequency and document/line location table without sending full document contents to chat. Verify first on synthetic texts and run via `researchtrace_run_script`.
```
