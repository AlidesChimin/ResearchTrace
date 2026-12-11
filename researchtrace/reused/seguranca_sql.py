#!/usr/bin/env python3
# Reaproveitado de Workspace_GEPES/ferramentas/seguranca_sql.py.
# Origem registrada em docs/ORIGENS_COMPONENTES.md; adaptação mantida separada
# para permitir revisão independente e não importar o histórico Git anterior.
"""Validação rigorosa de consultas SQL somente de leitura para o ResearchTrace."""
from __future__ import annotations

import re
from dataclasses import dataclass

COMANDOS_INICIAIS_PERMITIDOS = {"SELECT", "WITH", "VALUES", "EXPLAIN"}

PALAVRAS_PROIBIDAS = {
    # Escrita e modificação de dados
    "INSERT",
    "UPDATE",
    "DELETE",
    "TRUNCATE",
    "MERGE",
    "UPSERT",
    # DDL e estrutura
    "CREATE",
    "ALTER",
    "DROP",
    "RENAME",
    "COMMENT",
    # Controle de acesso e segurança
    "GRANT",
    "REVOKE",
    # Execução e cópia
    "COPY",
    "DO",
    "CALL",
    "EXECUTE",
    "PREPARE",
    "DEALLOCATE",
    # Sessão e transação
    "BEGIN",
    "COMMIT",
    "ROLLBACK",
    "SAVEPOINT",
    "DISCARD",
    "LISTEN",
    "NOTIFY",
    "UNLISTEN",
    # Manutenção
    "VACUUM",
    "CLUSTER",
    "REINDEX",
    "REFRESH",
    "CHECKPOINT",
}

FUNCOES_PERIGOSAS = {
    "pg_read_file",
    "pg_read_binary_file",
    "pg_ls_dir",
    "pg_ls_logdir",
    "pg_ls_waldir",
    "pg_ls_tmpdir",
    "pg_stat_file",
    "pg_execute_server_program",
    "lo_import",
    "lo_export",
    "lo_unlink",
    "dblink",
    "dblink_exec",
    "dblink_connect",
    "pg_terminate_backend",
    "pg_cancel_backend",
    "pg_reload_conf",
    "pg_rotate_logfile",
    "set_config",
    "pg_sleep",
    "pg_advisory_lock",
    "pg_try_advisory_lock",
}

LIMITE_PADRAO_LINHAS = 200
LIMITE_MAXIMO_LINHAS = 10000
# Linhas devolvidas ao chat entram no contexto do modelo de IA (saem do computador local)
LIMITE_MAXIMO_LINHAS_CHAT = 500
TIMEOUT_PADRAO_MS = 30000
TIMEOUT_MAXIMO_MS = 120000


class ErroSegurancaSQL(ValueError):
    """Exceção levantada quando uma consulta viola a política somente de leitura."""


@dataclass(frozen=True)
class ConsultaValidada:
    sql_original: str
    sql_limpo: str
    comando_principal: str
    limite_efetivo: int
    tabelas_referenciadas: tuple[str, ...]


def _mascarar_literais_e_comentarios(sql: str) -> str:
    """
    Remove comentários (-- e /* */) e substitui o conteúdo de literais de texto ('...' e $$...$$)
    por espaços, preservando a estrutura sintática externa para inspeção segura de tokens.
    """
    resultado: list[str] = []
    i = 0
    n = len(sql)
    while i < n:
        ch = sql[i]
        # Comentário de linha --
        if ch == "-" and i + 1 < n and sql[i + 1] == "-":
            i += 2
            while i < n and sql[i] != "\n":
                i += 1
            resultado.append(" ")
            continue
        # Comentário de bloco /* ... */
        if ch == "/" and i + 1 < n and sql[i + 1] == "*":
            i += 2
            profundidade = 1
            while i < n and profundidade > 0:
                if sql[i] == "/" and i + 1 < n and sql[i + 1] == "*":
                    profundidade += 1
                    i += 2
                elif sql[i] == "*" and i + 1 < n and sql[i + 1] == "/":
                    profundidade -= 1
                    i += 2
                else:
                    i += 1
            if profundidade > 0:
                raise ErroSegurancaSQL("Comentário de bloco /* ... */ não fechado na consulta SQL.")
            resultado.append(" ")
            continue
        # Literal entre aspas simples '...'
        if ch == "'":
            resultado.append("'")
            i += 1
            while i < n:
                if sql[i] == "'":
                    if i + 1 < n and sql[i + 1] == "'":
                        i += 2
                        continue
                    i += 1
                    break
                i += 1
            else:
                raise ErroSegurancaSQL("Literal de texto (aspas simples) não fechado na consulta SQL.")
            resultado.append("'")
            continue
        # Identificador entre aspas duplas "..."
        if ch == '"':
            resultado.append('"')
            i += 1
            while i < n:
                if sql[i] == '"':
                    if i + 1 < n and sql[i + 1] == '"':
                        i += 2
                        continue
                    i += 1
                    break
                resultado.append(sql[i])
                i += 1
            else:
                raise ErroSegurancaSQL("Identificador entre aspas duplas não fechado na consulta SQL.")
            resultado.append('"')
            continue
        # Dollar-quoting ($tag$...$tag$) bloqueado por segurança em consultas de leitura
        if ch == "$":
            m = re.match(r"^\$[A-Za-z0-9_]*\$", sql[i:])
            if m:
                raise ErroSegurancaSQL(
                    "Construções dollar-quoted ($$) não são permitidas nas consultas de leitura."
                )
        resultado.append(ch)
        i += 1
    return "".join(resultado)


def extrair_tabelas_referenciadas(sql_sem_comentarios: str) -> tuple[str, ...]:
    """Extrai nomes aproximados de tabelas citadas após FROM ou JOIN para registro de procedência."""
    padrao = re.compile(
        r"\b(?:FROM|JOIN)\s+([A-Za-z_][A-Za-z0-9_$]*(?:\.[A-Za-z_][A-Za-z0-9_$]*)?|"
        r'"[^"]+"(?:\."[^"]+")?)',
        re.IGNORECASE,
    )
    encontradas: list[str] = []
    for match in padrao.finditer(sql_sem_comentarios):
        tabela = match.group(1).strip()
        if tabela.upper() not in {"SELECT", "LATERAL", "UNNEST", "GENERATE_SERIES"} and tabela not in encontradas:
            encontradas.append(tabela)
    return tuple(encontradas)


def validar_sql_somente_leitura(
    sql: str,
    limite_linhas: int = LIMITE_PADRAO_LINHAS,
) -> ConsultaValidada:
    """
    Valida se a instrução SQL é estritamente de leitura, sem múltiplos comandos
    e sem cláusulas/funções proibidas.
    """
    if not isinstance(sql, str) or not sql.strip():
        raise ErroSegurancaSQL("A consulta SQL não pode ser vazia.")

    if "\x00" in sql:
        raise ErroSegurancaSQL("Caracteres nulos não são permitidos na consulta SQL.")

    mascarado = _mascarar_literais_e_comentarios(sql).strip()
    if not mascarado:
        raise ErroSegurancaSQL("A consulta SQL contém apenas comentários ou espaços.")

    # Remove um único ponto-e-vírgula final, se existir
    if mascarado.endswith(";"):
        mascarado = mascarado[:-1].strip()

    # Proíbe múltiplas instruções separadas por ';'
    if ";" in mascarado:
        raise ErroSegurancaSQL(
            "Múltiplas instruções SQL (separadas por ';') não são permitidas. Execute uma consulta de leitura por vez."
        )

    # Remove ponto-e-vírgula final também do SQL limpo a ser executado
    sql_limpo = sql.strip()
    while sql_limpo.endswith(";"):
        sql_limpo = sql_limpo[:-1].strip()

    # Remove identificadores entre aspas duplas "..." para evitar falso positivo com nomes de colunas
    tokens_sem_ident = re.sub(r'"[^"]*"', '""', mascarado)
    tokens = re.findall(r"[A-Za-z_][A-Za-z0-9_$]*", tokens_sem_ident)
    if not tokens:
        raise ErroSegurancaSQL("Nenhum comando SQL válido identificado.")

    tokens_upper = [t.upper() for t in tokens]
    comando_principal = tokens_upper[0]

    if comando_principal not in COMANDOS_INICIAIS_PERMITIDOS:
        raise ErroSegurancaSQL(
            f"Comando '{comando_principal}' não permitido. Este ambiente executa apenas consultas de leitura (SELECT/WITH)."
        )

    # Se for EXPLAIN, proíbe EXPLAIN ANALYZE para evitar efeitos colaterais de execução
    if comando_principal == "EXPLAIN" and "ANALYZE" in tokens_upper:
        raise ErroSegurancaSQL(
            "EXPLAIN ANALYZE não é permitido por segurança; utilize apenas EXPLAIN ou SELECT."
        )

    # Verifica palavras-chave proibidas em qualquer posição (inclusive dentro de CTEs)
    for tok in tokens_upper:
        if tok in PALAVRAS_PROIBIDAS:
            raise ErroSegurancaSQL(
                f"Operação '{tok}' bloqueada pela política de segurança somente leitura. "
                "Apenas consultas de leitura são autorizadas."
            )

    # Proíbe SELECT INTO (criação implícita de tabela no PostgreSQL)
    if re.search(r"\bSELECT\b[\s\S]*?\bINTO\b\s+(?:TEMP\b|TEMPORARY\b|UNLOGGED\b|TABLE\b|[A-Za-z_\"])", mascarado, re.IGNORECASE):
        raise ErroSegurancaSQL(
            "A cláusula 'SELECT ... INTO' cria tabelas e não é permitida em modo somente de leitura."
        )

    # Proíbe bloqueios explícitos de linha (FOR UPDATE, FOR SHARE, FOR NO KEY UPDATE, FOR KEY SHARE)
    if re.search(r"\bFOR\s+(?:UPDATE|SHARE|NO\s+KEY\s+UPDATE|KEY\s+SHARE)\b", mascarado, re.IGNORECASE):
        raise ErroSegurancaSQL(
            "Cláusulas de bloqueio de linhas (FOR UPDATE / FOR SHARE) não são permitidas."
        )

    # Verifica funções administrativas ou de acesso a arquivos do servidor
    tokens_lower = {t.lower() for t in tokens}
    funcoes_detectadas = tokens_lower.intersection(FUNCOES_PERIGOSAS)
    if funcoes_detectadas:
        lista = ", ".join(sorted(funcoes_detectadas))
        raise ErroSegurancaSQL(
            f"Função administrativa/sistema não permitida na consulta: {lista}."
        )

    try:
        limite_int = int(limite_linhas)
    except (TypeError, ValueError) as exc:
        raise ErroSegurancaSQL("O limite de linhas deve ser um número inteiro válido.") from exc

    if limite_int <= 0:
        limite_int = LIMITE_PADRAO_LINHAS
    limite_efetivo = min(limite_int, LIMITE_MAXIMO_LINHAS)

    tabelas = extrair_tabelas_referenciadas(mascarado)

    return ConsultaValidada(
        sql_original=sql,
        sql_limpo=sql_limpo,
        comando_principal=comando_principal,
        limite_efetivo=limite_efetivo,
        tabelas_referenciadas=tabelas,
    )


def validar_identificador_sql(nome: str, tipo: str = "identificador") -> str:
    """Valida nomes de banco, esquema ou tabela (incluindo caracteres acentuados)."""
    if not isinstance(nome, str) or not nome.strip():
        raise ErroSegurancaSQL(f"O {tipo} não pode ser vazio.")
    limpo = nome.strip()
    if any(ch in limpo for ch in ('"', ";", "\x00", "\n", "\r")) or not all(
        ch.isalnum() or ch in "_-$ " for ch in limpo
    ):
        raise ErroSegurancaSQL(
            f"O {tipo} '{limpo}' contém caracteres inválidos."
        )
    return limpo
