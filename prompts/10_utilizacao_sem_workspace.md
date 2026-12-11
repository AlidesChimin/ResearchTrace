# 10 — Utilização da Sistemática sem o ResearchTrace Workspace (Modalidade 1)

**Categoria:** 3. Desenvolvimento de instrumentos computacionais circunstanciais  
**Modalidade:** Modalidade 1 — Sistemática de instrumentação independente do ResearchTrace Workspace (não requer MCP, hooks, `bubblewrap` ou instalação do pacote Python).  
**Finalidade:** Aplicar os princípios do ResearchTrace em qualquer interface de inteligência artificial (web ou local) e em qualquer sistema operacional (Linux, macOS ou Windows), construindo instrumentos a partir da estrutura dos dados, verificando-os em dados sintéticos de resposta conhecida e mantendo registro verificável de hashes e decisões.  
**Requisitos:** Ambiente local para executar o script (por exemplo, Python ou R instalado na máquina do pesquisador) e utilitário padrão de cálculo de SHA-256 do sistema operacional.  
**Funcionalidades acionadas do Workspace:** Nenhuma (operação independente do Workspace).  
**Limitações conhecidas:** Os registros de proveniência dependem de disciplina documental do pesquisador; não há captura automática de eventos, isolamento por `bubblewrap` nem verificação automatizada de cadeia JSONL. Prompts não substituem controles técnicos de privacidade ou segurança.

## Português

### 1. Prompt para construção e verificação sintética (em qualquer chat de IA)

```text
Estou trabalhando segundo a sistemática ResearchTrace sem utilizar o ResearchTrace Workspace.

Não vou enviar meus dados originais para esta conversa. Em vez disso, descrevo abaixo apenas a estrutura da fonte (colunas, tipos de dados e formato):
- Formato: <CSV / XLSX / SQLite / texto>
- Colunas ou estrutura: <descrever colunas/campos>
- Objetivo específico do instrumento computacional circunstancial: <descrever o cálculo ou organização desejada>

Por favor:
1. Escreva um script Python autocontido e comentando premissas, unidades e eventuais valores ausentes.
2. Crie um pequeno conjunto de dados sintéticos (5 a 10 registros) cuja resposta esperada eu possa conferir manualmente antes de aplicar o script aos dados reais.
3. Indique exatamente qual resultado numérico ou estrutural o script deve produzir sobre esse conjunto sintético.
4. Não imponha categorias teóricas ou interpretações substantivas; mantenha a validação científica e a interpretação sob minha responsabilidade.
```

### 2. Registro local de hashes (comandos do sistema operacional)

Após validar o script com os dados sintéticos e executá-lo localmente sobre os dados reais da pesquisa, calcule e guarde os hashes SHA-256 do instrumento efetivamente executado, das entradas e das saídas:

- **Linux:**
  ```bash
  sha256sum instrumento.py entrada_real.csv resultado.csv
  ```
- **macOS:**
  ```bash
  shasum -a 256 instrumento.py entrada_real.csv resultado.csv
  ```
- **Windows (PowerShell):**
  ```powershell
  Get-FileHash instrumento.py, entrada_real.csv, resultado.csv -Algorithm SHA256
  ```

### 3. Ficha facultativa do instrumento / diário de instrumentação

Esta ficha é **opcional** e pode ser simplificada conforme a escala da pesquisa:

```markdown
- Identificador da etapa / data:
- Ferramenta de IA, modelo e versão (quando disponíveis):
- Finalidade do instrumento computacional circunstancial:
- Arquivo do instrumento efetivamente executado e SHA-256:
- Entradas utilizadas e SHA-256 (ou referência institucional):
- Resultado da verificação com dados sintéticos de resposta conhecida:
- Saídas produzidas e SHA-256:
- Observações da validação científica pelo pesquisador:
- Limitações conhecidas do procedimento:
```

> Nota editorial: as versões em inglês, espanhol e francês deste protocolo serão incorporadas após a aprovação da redação definitiva em português.
