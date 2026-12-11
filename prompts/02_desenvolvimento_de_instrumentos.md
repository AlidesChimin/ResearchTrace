# 02 — Desenvolvimento de Instrumentos Circunstanciais / Task-Specific Instrument Development

**Categoria:** 3. Desenvolvimento de instrumentos computacionais circunstanciais  
**Finalidade / Purpose:** Construir scripts Python específicos para uma etapa da pesquisa a partir de metadados estruturais, verificando-os em dados sintéticos de resposta conhecida antes da aplicação aos dados reais.  
**Requisitos / Requirements:** Metadados da fonte obtidos via `researchtrace_inspect_source` (ou descritos pelo pesquisador na Modalidade 1); conjunto sintético de teste.  
**Funcionalidades acionadas / Triggered tools:** `researchtrace_inspect_source`, `researchtrace_record_activity`, `researchtrace_run_script` (Modalidade 3).  
**Limitações conhecidas / Known limitations:** Prompts e ferramentas de IA auxiliam na verificação computacional, mas não validam cientificamente o algoritmo; a adequação estatística, conceitual e metodológica pertence exclusivamente ao pesquisador.

## Português
```text
Com base apenas nos metadados estruturais de `<fonte>`, desenvolva um instrumento computacional circunstancial em Python em `<caminho_script.py>` para `<objetivo_especifico>`. Antes de aplicá-lo à fonte real:
1. Crie um pequeno conjunto sintético cuja resposta esperada conhecemos previamente.
2. Registre a sugestão de código via `researchtrace_record_activity` (`observed_by="agent_reported"`).
3. Execute o script sobre os dados sintéticos via `researchtrace_run_script` e aguarde minha conferência.
```

## English
```text
Based solely on the structural metadata of `<source>`, develop a task-specific computational instrument in Python (built for a particular research need, possibly short-lived in operation, yet of lasting documentary relevance) at `<script_path.py>` for `<specific_goal>`. Before applying it to real data:
1. Create a small synthetic dataset with a known expected answer.
2. Record the suggested script via `researchtrace_record_activity` (`observed_by="agent_reported"`).
3. Run the script on the synthetic data via `researchtrace_run_script` and wait for my verification.
```
