# 07 — Consulta de Proveniência e Reprodução / Provenance Lookup & Reproduction

**Categoria:** 2. Acionamento de funcionalidades existentes do ResearchTrace  
**Finalidade / Purpose:** Conferir o vínculo entre código executado (`executed_script_sha256`), entradas (`inputs_sha256`) e saídas, e reproduzir um procedimento em dados sintéticos.  
**Requisitos / Requirements:** Execução anterior registrada no `AuditStore`.  
**Funcionalidades acionadas / Triggered tools:** `researchtrace_verify_audit`, `researchtrace_run_script`, recurso `researchtrace://audit/report`.  
**Limitações conhecidas / Known limitations:** A reprodutibilidade depende de disponibilidade das mesmas entradas e versões de bibliotecas; alterações em dependências externas podem afetar saídas numéricas ou gráficas.

## Português
```text
Consulte `researchtrace_verify_audit` e os registros de proveniência para identificar `executed_script_sha256` e `inputs_sha256` do procedimento `<nome_ou_run_id>`. Em seguida, reproduza a execução sobre o conjunto sintético correspondente via `researchtrace_run_script` para confirmar a consistência do resultado.
```

## English
```text
Check `researchtrace_verify_audit` and provenance records to identify `executed_script_sha256` and `inputs_sha256` for `<name_or_run_id>`. Then reproduce the run on the corresponding synthetic dataset via `researchtrace_run_script` to confirm result consistency.
```
