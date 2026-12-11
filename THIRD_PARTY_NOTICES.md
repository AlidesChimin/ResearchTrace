# Avisos de componentes, uso de IA e licenciamento

## 1. Classificação de autoria e licenciamento

| Categoria | Arquivos | Autoria / Origem | Licença |
|---|---|---|---|
| Código original do ResearchTrace Workspace | `researchtrace/*.py`, `researchtrace/adapters/*.py`, `tests/*.py`, `examples/*.py`, protocolos e documentação do repositório | Autoria individual de Alides Baptista Chimin Junior (ORCID `0000-0002-7436-390X`), divulgado sob a identidade pública [Território Livre](https://territoriolivre.net) (sem atribuição de titularidade jurídica ao portal), com assistência operacional de ferramentas de IA (ver [`DECLARACAO_USO_IA_DESENVOLVIMENTO.md`](DECLARACAO_USO_IA_DESENVOLVIMENTO.md)) | **MIT** (`LICENSE`) |
| Componentes reaproveitados da produção autoral anterior | `researchtrace/reused/seguranca_sql.py`, `researchtrace/reused/autenticacao_gui.py` | Adaptados de configuração didática anterior preparada pelo próprio autor (`Workspace_GEPES`, proveniência técnica preservada em [`docs/ORIGENS_COMPONENTES.md`](docs/ORIGENS_COMPONENTES.md)) | **MIT** (`LICENSE`), por confirmação expressa de autoria individual e direitos de distribuição |
| Manual Técnico e Metodológico (produto independente já publicado) | Primeira edição (v. 1.0, dez. 2026) no Zenodo (`https://doi.org/10.5281/zenodo.25098556`; DOI conceitual `10.5281/zenodo.25098555`) | Autoria individual de Alides Baptista Chimin Junior | **CC BY 4.0** (`https://creativecommons.org/licenses/by/4.0/`) |
| Dependências externas opcionais | `openpyxl`, `psycopg`, `psycopg-binary`, `numpy`, `pandas`, `matplotlib` (e demais bibliotecas instaladas pelo pesquisador no `.venv`) | Terceiros (instalados via `pip` / `.venv`, não incorporados ao código-fonte) | Regidas por suas próprias licenças |

## 2. Declaração de uso de IA no desenvolvimento

O registro consolidado das ferramentas de inteligência artificial empregadas no desenvolvimento do código e da documentação, com etapas, modelos, finalidades e limitações, encontra-se em [`DECLARACAO_USO_IA_DESENVOLVIMENTO.md`](DECLARACAO_USO_IA_DESENVOLVIMENTO.md).
