---
name: researchtrace-workflow
description: Fluxo assistido para inspecionar metadados, executar scripts científicos em modo protegido, verificar a cadeia de auditoria e gerar relatórios no ResearchTrace.
---

# Fluxo ResearchTrace no Antigravity

1. Verifique o estado do ambiente com `researchtrace_status` ou liste fontes disponíveis com `researchtrace_list_sources`.
2. Inspecione apenas metadados estruturais com `researchtrace_inspect_source` (nunca tente ler registros individuais protegidos sem autorização explícita).
3. Registre a solicitação e o script sugerido via `researchtrace_record_activity` (marcado como `agent_reported`).
4. Execute scripts científicos com `researchtrace_run_script` (modo protegido `bubblewrap` e saída restritiva por padrão).
5. Caso o pesquisador precise autorizar a liberação de uma saída protegida ou configurar PostgreSQL, oriente-o a usar o Explorador Visual (`researchtrace_open_explorer`) ou `python3 -m researchtrace --root . release <run_id> <arquivo>`.
6. Ao concluir, verifique a integridade com `researchtrace_verify_audit` e gere os relatórios com `researchtrace_generate_report`.
