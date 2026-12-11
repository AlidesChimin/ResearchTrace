# 09 — Geração de Relatórios e Declaração de Uso da IA / Reports & AI Usage Statement

**Categoria:** 2. Acionamento de funcionalidades existentes do ResearchTrace  
**Finalidade / Purpose:** Produzir o relatório de auditoria (`audit_report.md`), as exportações abertas (JSON/CSV) e o rascunho revisável da declaração de utilização da IA (`ai_usage_statement.md`).  
**Requisitos / Requirements:** Eventos registrados no `AuditStore`.  
**Funcionalidades acionadas / Triggered tools:** `researchtrace_generate_report`, recurso `researchtrace://audit/statement`.  
**Limitações conhecidas / Known limitations:** A declaração gerada é um rascunho revisável, não certifica conformidade jurídica/ética automática e depende de revisão humana antes de compartilhamento (expressões regulares não detectam toda informação confidencial possível).

## Português
```text
Gere os relatórios e a declaração revisável de uso da inteligência artificial usando `researchtrace_generate_report`. Leia `researchtrace://audit/statement` e destaque para mim quais informações de ferramenta, modelo, versão, etapa e validação humana precisam da minha revisão final.
```

## English
```text
Generate the audit report and draft AI usage statement using `researchtrace_generate_report`. Read `researchtrace://audit/statement` and highlight which tool, model, version, stage, and human validation fields require my final review.
```
