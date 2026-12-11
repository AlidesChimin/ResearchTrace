# 00 — Inicialização e Reconhecimento do Ambiente / Initialization & Discovery

**Categoria:** 1. Inicialização e reconhecimento do ambiente  
**Finalidade / Purpose:** Apresentar ao agente a finalidade científica da sistemática ResearchTrace e do Workspace, verificar ferramentas e fontes disponíveis e estabelecer regras iniciais de idioma, localização de dados e autonomia do pesquisador.  
**Requisitos / Requirements:** Workspace aberto no Antigravity com servidor MCP `researchtrace` ativo (Modalidade 3).  
**Funcionalidades acionadas / Triggered tools:** `researchtrace_status`, `researchtrace_list_sources`.  
**Limitações conhecidas / Known limitations:** O agente não observa conversas externas nem arquivos fora dos canais instrumentados; manter dados fora do workspace reduz exposição inadvertida, mas não garante confidencialidade absoluta; prompts não substituem mecanismos técnicos de segurança.

## Português
```text
Leia `COMECE_AQUI.md`, `AGENTS.md`, `README.md`, `docs/PRINCIPIOS_E_MODALIDADES.md` e `docs/FUNDAMENTACAO_CONCEITUAL.md`. Responda sempre no idioma em que eu escrever, mantendo inalterados os identificadores técnicos. Antes de inspecionar qualquer fonte, pergunte-me se os dados reais estão dentro ou fora do workspace. Nunca registre declarações ou validações científicas em meu nome (o servidor MCP rebaixa `researcher_declared` para `agent_reported`). Em seguida, verifique o estado do ambiente com `researchtrace_status`, liste as fontes disponíveis com `researchtrace_list_sources` e explique o que está ativo, o que é registrado automaticamente e quais são as limitações de cobertura.
```

## English
```text
Read `START_HERE.md`, `AGENTS.md`, `README.en.md`, `docs/PRINCIPIOS_E_MODALIDADES.md`, and `docs/FUNDAMENTACAO_CONCEITUAL.md`. Always reply in the language I write in, keeping technical identifiers unchanged. Before inspecting any source, ask me whether my real data are stored inside or outside the workspace. Never record declarations or scientific validations on my behalf (the MCP server downgrades `researcher_declared` to `agent_reported`). Then check the environment status via `researchtrace_status`, list available sources via `researchtrace_list_sources`, and explain what is active, what is recorded automatically, and what coverage limitations apply.
```
