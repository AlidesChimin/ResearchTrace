# Relatório técnico das demonstrações sintéticas — ResearchTrace Workspace

**Dados utilizados:** exclusivamente sintéticos (sem registros reais e sem servidor externo)  
**Regra operacional:** execute as demonstrações **exclusivamente em uma cópia separada da pasta do projeto** (por exemplo, `/tmp/rt_demo`), nunca sobre o diretório de uma pesquisa em andamento. Não remova `audit/` ou `results/` de pesquisas reais.

## 1. Demonstração quantitativa

`examples/scripts/quantitativo_sqlite.py` recebe `examples/data/municipios_sinteticos.csv` em área protegida (`bubblewrap-unshare-all`, `network_isolated=true` derivado da configuração do namespace de rede, `output_policy="restrictive"`), calcula `COUNT(*)` e `AVG(valor)` por grupo via SQLite em memória e grava `quantitative_result.csv` na área protegida. Após liberação explícita para `results/released/`, as asserções do script demonstrativo confirmam exatamente `A,3,12.0` e `B,3,22.0`.

## 2. Demonstração qualitativa

`examples/scripts/qualitativo_local.py` processa duas entrevistas fictícias e produz `qualitative_result.json`, liberado explicitamente para `results/released/` e conferido quanto à separação entre `evidence_summary`, `interpretation` e `limit`. As categorias de exemplo empregadas no script são puramente ilustrativas e não representam taxonomia imposta pelo ResearchTrace.

## 3. Demonstração de auditabilidade e bloqueio de canário

`examples/scripts/leakage_probe.py` recebe o canário sintético `CANARIO_SINTETICO_NAO_E_DADO_REAL_7f4a9c`. O executor marca `canary_check_status="checked_detected"` e `canary_detected=true`, suprime `stdout` na política restritiva, mantém a saída fora do workspace e bloqueia (`PermissionError`) a tentativa de liberação via `release_protected_artifact`.

## 4. Interpretação esperada do comando `verify` após as demonstrações

Após executar `examples/run_demos.py` em uma cópia separada e rodar `python3 -m researchtrace --root . verify`, o resultado esperado é:

- `valid: true` e `chain_valid: true`, com **3 eventos** encadeados;
- **2 artefatos `intact`**: os arquivos explicitamente liberados em `results/released/` (`quantitative_result.csv` e `qualitative_result.json`), cujos hashes SHA-256 são conferidos no workspace;
- **4 artefatos `unverifiable`** e **`artifacts_all_intact: false`**: para não deixar resíduos na área protegida real do pesquisador (`~/.local/share/researchtrace/protected_runs/`), `examples/run_demos.py` executa as sondas em um diretório temporário próprio (`tempfile.TemporaryDirectory`), que é removido ao término da demonstração. Consequentemente, ao conferir a trilha fora do contexto temporário, o verificador classifica os artefatos intermediários da área protegida como `unverifiable` (e não como `intact`), resultando em `artifacts_all_intact: false`. Esse comportamento reflete fielmente a distinção entre **cadeia de eventos válida** e **integridade verificável de todos os artefatos**.

## 5. Comandos de reprodução (em extração limpa)

```bash
mkdir -p /tmp/rt_demo
unzip -q ResearchTrace_0.4.0_publicacao_candidata_PT_final.zip -d /tmp/rt_demo
cd /tmp/rt_demo/ResearchTrace-0.4.0-candidate
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade "setuptools>=77"
pip install -e ".[all]"
python3 -m researchtrace --root . init
python3 -m unittest discover -s tests -v
python3 examples/run_demos.py
python3 -m researchtrace --root . verify
python3 -m researchtrace --root . report
```
