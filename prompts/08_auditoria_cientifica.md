# 08 — Verificação de Integridade e Auditoria / Integrity Verification & Audit

**Categoria:** 2. Acionamento de funcionalidades existentes do ResearchTrace  
**Finalidade / Purpose:** Verificar a consistência da cadeia SHA-256 e o estado dos artefatos (`intact`, `modified`, `missing`, `purged_by_retention`, `unverifiable`), e consultar a distribuição de estatutos de origem (`observed_by`) no relatório e na declaração gerados.  
**Requisitos / Requirements:** Arquivo `audit/events.jsonl` existente no workspace.  
**Funcionalidades acionadas / Triggered tools:** `researchtrace_verify_audit`, `researchtrace_generate_report`, recursos `researchtrace://audit/report` e `researchtrace://audit/statement`.  
**Limitações conhecidas / Known limitations:** Uma cadeia SHA-256 local detecta edição ou corrupção parcial, mas não garante imutabilidade absoluta contra reescrita integral do arquivo nem remoção dos eventos finais sem marcador externo; `verify_chain()` não re-hasheia automaticamente cópias em `instruments/` (`instrument_copies_checked=false`) nem entradas originais (`inputs_checked=false`).

## Português
```text
Execute `researchtrace_verify_audit` para conferir a consistência da cadeia SHA-256 e o estado dos artefatos (`chain_valid`, `artifacts_all_intact`, `instrument_copies_checked`, `inputs_checked` e avisos sobre artefatos ausentes, alterados ou não verificáveis). Em seguida, execute `researchtrace_generate_report` e leia o relatório (`researchtrace://audit/report`) e a declaração (`researchtrace://audit/statement`) para me apresentar a distribuição dos estatutos de origem (`automatic`, `agent_reported`, `researcher_declared`, `inference`) e eventuais operações recusadas.
```

## English
```text
Run `researchtrace_verify_audit` to check SHA-256 chain consistency and artifact statuses (`chain_valid`, `artifacts_all_intact`, `instrument_copies_checked`, `inputs_checked`, and any warnings for missing, modified, or unverifiable artifacts). Then run `researchtrace_generate_report` and read the generated report (`researchtrace://audit/report`) and statement (`researchtrace://audit/statement`) to present the breakdown of record origins (`automatic`, `agent_reported`, `researcher_declared`, `inference`) and any refused operations.
```
