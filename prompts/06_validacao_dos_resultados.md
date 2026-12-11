# 06 — Registro da Validação Científica pelo Pesquisador / Recording Researcher Scientific Validation

**Categoria:** 3. Desenvolvimento de instrumentos computacionais circunstanciais  
**Finalidade / Purpose:** Registrar a aprovação, ressalva ou rejeição científica diretamente pelo próprio pesquisador no terminal após revisão local do resultado liberado.  
**Requisitos / Requirements:** Artefato revisado localmente pelo pesquisador (e, se aplicável, liberado via Explorador Visual ou CLI `release`).  
**Funcionalidades acionadas / Triggered tools:** CLI `researchtrace record --observed-by researcher_declared` (executado pelo próprio pesquisador no terminal — **não via MCP**).  
**Por que o agente não registra a validação em nome do pesquisador:** ferramentas de IA podem auxiliar na verificação computacional, mas não assumem a autoridade de validar cientificamente resultados. Por projeto, o servidor MCP (`researchtrace_record_activity`) **rebaixa automaticamente** qualquer solicitação com `observed_by="researcher_declared"` para `observed_by="agent_reported"` (e prefixa o estado com `agent_reported_claim:`), justamente para evitar que um agente atribua ao pesquisador uma decisão tomada pelo próprio agente.  
**Limitações conhecidas / Known limitations:** `researcher_declared` identifica que o registro foi efetuado por canal destinado ao pesquisador (CLI ou Explorador Visual), sem verificação criptográfica de identidade humana; o comando `record` não verifica terminal interativo.

## Português

**1. Registro direto pelo pesquisador no terminal (recomendado):**

Após revisar localmente o resultado em `<results/released/arquivo>`, execute no seu próprio terminal:

```bash
python3 -m researchtrace --root . record \
  --event-type researcher_validation \
  --observed-by researcher_declared \
  --stage "<etapa_da_pesquisa>" \
  --purpose "validação científica do resultado <arquivo>: <observacao_metodologica>" \
  --validation "researcher_approved"
```

*(Para registrar ressalva ou rejeição, substitua `researcher_approved` por `researcher_approved_with_notes` ou `researcher_rejected`.)*

**2. Caso queira que o agente apenas lhe prepare o comando (sem registrá-lo por você):**

```text
Já revisei localmente o resultado liberado em `<results/released/arquivo>` na etapa `<etapa>` com a seguinte observação metodológica: "<observacao>". Não registre essa validação via MCP (pois ela seria rebaixada a `agent_reported`); apenas me devolva o comando pronto `python3 -m researchtrace --root . record --observed-by researcher_declared ...` para que eu mesmo execute no terminal.
```

## English

**1. Direct recording by the researcher in the terminal (recommended):**

After locally reviewing the released output at `<results/released/file>`, run in your own terminal:

```bash
python3 -m researchtrace --root . record \
  --event-type researcher_validation \
  --observed-by researcher_declared \
  --stage "<research_stage>" \
  --purpose "scientific validation of <file>: <methodological_note>" \
  --validation "researcher_approved"
```

*(Use `researcher_approved_with_notes` or `researcher_rejected` when appropriate. Do not ask the MCP agent to record `researcher_declared` on your behalf, as the MCP server downgrades it to `agent_reported`.)*

**2. Asking the agent only to draft the terminal command for you:**

```text
I have locally reviewed the released output at `<results/released/file>` for stage `<stage>` with the following methodological note: "<note>". Do not record this validation via MCP (as it would be downgraded to `agent_reported`); instead, provide the ready-to-run `python3 -m researchtrace --root . record --observed-by researcher_declared ...` command for me to execute in my terminal.
```
