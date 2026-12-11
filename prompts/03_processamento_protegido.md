# 03 — Execução Protegida, Consulta de Registros e Retenção / Protected Execution, Log Lookup & Retention

**Categoria:** 2. Acionamento de funcionalidades existentes do ResearchTrace  
**Finalidade / Purpose:** Executar scripts em isolamento computacional `bubblewrap`, consultar eventos já registrados e orientar a liberação explícita de saídas ou limpeza por retenção.  
**Requisitos / Requirements:** `bubblewrap` (`bwrap`) disponível no Ubuntu Linux; script Python previamente verificado em dados sintéticos.  
**Funcionalidades acionadas / Triggered tools:** `researchtrace_run_script`, `researchtrace_verify_audit`, recurso `researchtrace://audit/report`, CLI `runs`, `release` e `cleanup`.  
**Limitações conhecidas / Known limitations:** No mesmo usuário Unix (UID), permissões `0700` fora do workspace reduzem exposição inadvertida, mas não impedem leitura direta por processos do mesmo UID; o campo `network_isolated` deriva da configuração do isolamento de namespace de rede (`--unshare-all`) quando inicializado com sucesso, não de um teste ativo de conectividade externa; a verificação de canários examina apenas conteúdo textual não comprimido; o agente MCP recebe apenas identificadores opacos (`art_001`) e não pode executar `release` (que exige ação explícita do pesquisador no terminal ou Explorador Visual).

## Português

**Execução protegida e consulta de registros:**
```text
Execute o script `<script.py>` sobre `<entrada_ou_source_id>` utilizando `researchtrace_run_script`. Verifique se `isolation_established` é `true` e se `network_isolated` indica isolamento configurado pelo namespace de rede (`--unshare-all`), além de `canary_check_status`. Em seguida, consulte o resumo dos registros disponíveis no recurso `researchtrace://audit/report` e informe quais identificadores opacos de saída foram produzidos para minha revisão local no Explorador Visual.
```

**Limpeza controlada por retenção:**
```text
Explique-me como simular e aplicar a política de retenção (`python3 -m researchtrace --root . cleanup --keep-last 10`) sem apagar artefatos sem registro prévio.
```

## English

**Protected execution and audit log lookup:**
```text
Run `<script.py>` on `<input_or_source_id>` using `researchtrace_run_script`. Check whether `isolation_established` is `true` and whether `network_isolated` reflects the configured network namespace isolation (`--unshare-all`), along with `canary_check_status`. Then read `researchtrace://audit/report` and report the opaque output artifact IDs created for my local review in the Visual Explorer.
```

**Controlled retention cleanup:**
```text
Show me how to preview and run the retention policy (`python3 -m researchtrace --root . cleanup --keep-last 10`) so purged artifacts are properly recorded.
```
