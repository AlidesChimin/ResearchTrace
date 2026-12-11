# Sistema de auditoria do ResearchTrace Workspace

## Evento

Cada linha de `audit/events.jsonl` é um objeto JSON sanitizado com:

- `sequence_number`, `event_id`, `activity_id`, `timestamp_utc`;
- `event_type`, `observed_by` e `actor`;
- ferramenta de IA, modelo e versão quando disponíveis (separados de componentes internos do ResearchTrace e do ambiente);
- solicitação, etapa da pesquisa e finalidade declaradas;
- fontes, scripts sugeridos e scripts efetivamente executados (diferenciados de operações recusadas `operation_refused`);
- parâmetros (incluindo `executed_script_sha256`, `executed_instrument_ref`, `inputs_sha256`, versão do Python, bibliotecas relevantes e versão do mecanismo de isolamento), resultados, erros e artefatos;
- estado de validação registrado (computacional ou humana, conforme o valor);
- limitações de cobertura;
- `previous_event_hash` e `event_hash`.

## Estatutos de origem dos registros (`observed_by`)

O campo `observed_by` distingue quatro estatutos:

- `automatic`: evento gerado diretamente por componente instrumentado (executor, servidor MCP, hook ou Explorador Visual);
- `agent_reported`: relato fornecido pelo agente de IA (inclusive solicitações enviadas via MCP mesmo quando o chamador informa `researcher_declared`, pois o servidor MCP rebaixa o estatuto para `agent_reported`);
- `researcher_declared`: registro efetuado por canal destinado ao pesquisador (linha de comando `researchtrace record`, `release`, `cleanup` ou Explorador Visual). Trata-se de identificação do **canal de registro**, **sem verificação criptográfica ou biométrica de identidade humana**; em particular, o comando `researchtrace record` na CLI não verifica terminal interativo (`isatty()`), e mesmo um terminal interativo pode ser operado por pseudoterminal;
- `inference`: inferência metodológica ou registro classificado explicitamente como inferido.

Relatos do agente e inferências nunca são convertidos em observações automáticas.

## Integridade, concorrência e escopo da verificação

- `AuditStore` utiliza `fcntl.flock` para serializar gravações concorrentes entre CLI, servidor MCP e hooks do Antigravity, além de `os.fsync()`.
- `python3 -m researchtrace --root . verify` verifica:
  1. consistência interna da cadeia SHA-256;
  2. monotonicidade de `sequence_number`;
  3. integridade sintática das linhas JSON;
  4. estado dos artefatos acessíveis, classificados em cinco categorias: `intact`, `modified`, `missing`, `purged_by_retention` e `unverifiable`.
- **Limites da verificação automática:** `verify` **não** re-hasheia automaticamente as cópias preservadas de instrumentos em `instruments/` (`instrument_copies_checked=false`) nem os arquivos originais de entrada referenciados em `inputs_sha256` (`inputs_checked=false`). Uma cadeia válida não implica automaticamente que todos os artefatos estejam íntegros.
- **Propriedade da cadeia SHA-256:** a cadeia local detecta corrupção ou edição parcial no meio do arquivo, mas **não garante imutabilidade**, **não detecta remoção dos eventos finais sem marcador externo** e **não impede a reescrita integral** de `audit/events.jsonl` por quem possua permissão de escrita no disco.
- **Campo `network_isolated`:** o valor `true` em `network_isolated` deriva da configuração do isolamento de namespace de rede (`bubblewrap --unshare-all`) quando confirmada a inicialização do sandbox, não de um teste ativo de conectividade de rede a cada execução.

## Cobertura não automática

Mesmo com o servidor MCP e os hooks do Antigravity ativos, o sistema não observa: conteúdo integral de raciocínios ou mensagens internas no provedor de IA, retenção ou treinamento pelo fornecedor, comandos executados em terminais externos sem hooks ou decisões humanas não declaradas.
