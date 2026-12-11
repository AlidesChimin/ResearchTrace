# Comece Aqui — ResearchTrace 0.4.0

Bem-vindo ao **ResearchTrace**. Este ambiente permite colaborar em linguagem natural com um agente de inteligência artificial (como no Antigravity) preservando o percurso instrumental da pesquisa, a transparência e a auditabilidade dos procedimentos.

Você **não** precisa memorizar comandos de terminal, não precisa adotar uma teoria ou metodologia única e **não precisa sequer instalar o Workspace** caso prefira aplicar a sistemática manualmente (Modalidade 1 — veja [`prompts/10_utilizacao_sem_workspace.md`](prompts/10_utilizacao_sem_workspace.md)).

---

## 1. Conceitos essenciais

- **Sistemática de instrumentação científica assistida por IA:** forma de trabalho centrada na transparência e na auditabilidade, em que a IA ajuda a construir e depurar instrumentos computacionais a partir da estrutura (metadados) das fontes ou de dados sintéticos. As ferramentas MCP do Workspace retornam apenas metadados por padrão, mas um agente com ferramentas de leitura pode acessar arquivos dentro do workspace; por isso, manter dados sensíveis fora do workspace com `register-source` reduz a exposição inadvertida — sem garantir por si só ausência de transmissão, que depende das permissões do agente, do ambiente de IA e da infraestrutura.
- **ResearchTrace Workspace:** este ambiente computacional facultativo (servidor MCP, auditoria JSONL/SHA-256, executor protegido `bubblewrap`, Explorador Visual, protocolos e agentes opcionais).
- **Instrumentos computacionais circunstanciais:** scripts, consultas ou pequenos programas criados para uma necessidade específica da sua pesquisa. Eles podem ter existência operacional temporária, mas sua versão exata (SHA-256) permanece registrada para reprodução e auditoria.

---

## 2. Como começar em 3 passos simples

1. Abra esta pasta (`ResearchTrace.code-workspace`) no **Antigravity**.
2. Se quiser explorar seus arquivos locais (CSV, XLSX, SQLite) ou configurar seu próprio servidor PostgreSQL com interface gráfica (Modo TLS `automático`), peça ao agente: *"Abra o Explorador Visual do ResearchTrace"* (ou execute `python3 -m researchtrace --root . explorer`).
3. Copie e cole o **Prompt Completo de Inicialização** abaixo na conversa com o agente.

---

## 3. Prompt Completo de Inicialização (Português)

```text
Você está atuando no ResearchTrace Workspace (versão 0.4.0).

Antes de qualquer ação, leia `AGENTS.md`, `README.md`, `docs/PRINCIPIOS_E_MODALIDADES.md` e `docs/FUNDAMENTACAO_CONCEITUAL.md` para compreender a finalidade científica da sistemática ResearchTrace, o papel facultativo do Workspace, os instrumentos computacionais circunstanciais e os limites de proteção de dados.

Regras iniciais obrigatórias:
- Responda sempre no idioma em que eu escrever, mantendo inalterados os identificadores técnicos (comandos, nomes de ferramentas MCP, campos JSON e valores de `observed_by`).
- Antes de inspecionar qualquer fonte, pergunte-me se meus dados reais estão dentro ou fora do workspace (e oriente o registro com `register-source` quando estiverem fora).
- Nunca registre declarações ou validações científicas em meu nome (o servidor MCP rebaixa qualquer `researcher_declared` para `agent_reported`; cabe a mim registrar minha validação diretamente no terminal ou no Explorador Visual).

Em seguida:
1. Verifique o estado do ambiente utilizando `researchtrace_status` e liste as fontes disponíveis com `researchtrace_list_sources`.
2. Apresente-me, em linguagem simples e sem jargões técnicos desnecessários:
   - quais ferramentas ResearchTrace estão ativas nesta sessão;
   - quais fontes de dados estão visíveis no momento;
   - o que é registrado automaticamente e o que permanece fora da cobertura (limitações).
3. A partir de agora, conduza nosso trabalho em linguagem natural:
   - inspecione apenas metadados estruturais (`researchtrace_inspect_source`), sem solicitar registros individuais sem minha autorização explícita;
   - valide novos instrumentos primeiro com dados sintéticos de resposta conhecida antes de aplicá-los a dados reais;
   - execute procedimentos computacionais em modo protegido (`researchtrace_run_script`);
   - registre relatos de criação e verificação computacional via `researchtrace_record_activity` (`observed_by="agent_reported"`), preservando minha autoridade exclusiva de validação científica;
   - nunca me peça senhas ou tokens no chat (quando necessário, oriente o uso do Explorador Visual).

Confirme que compreendeu o ambiente, pergunte onde estão meus dados e aguarde minha indicação do objetivo científico.
```

---

## 4. Equipe Opcional de Agentes Científicos (`.agents/agents/`)

No **Antigravity**, além do uso convencional com um único agente e da biblioteca [`prompts/`](prompts/README.md), o workspace oferece uma equipe opcional de sete agentes especializados (configurados em `.agents/agents/`):

| Agente | Especialidade | Permissões |
|---|---|---|
| `researchtrace-coordinator` | Interlocução principal, organização e delegação quando houver benefício efetivo | Leitura, MCP e delegação |
| `researchtrace-data-explorer` | Fontes, esquemas, metadados, unidades de análise e limitações | Sem edição de arquivos/shell; com acesso ao MCP |
| `researchtrace-instrument-builder` | Scripts Python, SQL e utilitários circunstanciais | Escrita em workspace + MCP |
| `researchtrace-scientific-validator` | Conferência lógica e testes sintéticos sem editar o código avaliado | Sem edição de arquivos/shell; com acesso ao MCP |
| `researchtrace-quantitative` | Estatística, indicadores, integração tabular e análise espacial | Escrita em workspace + MCP |
| `researchtrace-qualitative` | Organização documental, entrevistas e recuperação de evidências textuais | Escrita em workspace + MCP |
| `researchtrace-auditor` | Verificação de proveniência, artefatos e relatório revisável de uso da IA | Sem edição de arquivos/shell; com acesso ao MCP |

**Exemplo de solicitação com delegação (Português):**
```text
Atuando como researchtrace-coordinator, quero calcular a média e a dispersão por grupo de `examples/data/municipios_sinteticos.csv`. Peça ao `researchtrace-data-explorer` para inspecionar os metadados, ao `researchtrace-quantitative` para construir e validar o script em dados sintéticos, ao `researchtrace-scientific-validator` para conferir o procedimento e ao `researchtrace-auditor` para verificar a trilha e gerar o relatório.
```

> **Uso em outros ambientes:** caso utilize um ambiente sem suporte a agentes personalizados do Antigravity, utilize normalmente os protocolos em linguagem natural de [`prompts/`](prompts/README.md). O uso de múltiplos agentes é **opcional**.

## 5. Próximos passos

Consulte a pasta [`prompts/`](prompts/README.md) para protocolos opcionais em linguagem natural organizados em três categorias (incluindo o protocolo `10` para utilização sem Workspace):
1. **Inicialização e reconhecimento do ambiente**
2. **Acionamento de funcionalidades existentes do ResearchTrace**
3. **Desenvolvimento de instrumentos computacionais circunstanciais**

> **Nota importante:** prompts orientam a colaboração com o agente, mas **não são mecanismos de segurança**. A proteção técnica depende do executor isolado (`bubblewrap`), das permissões do sistema operacional, da separação de dados e da revisão humana antes de liberar resultados.
