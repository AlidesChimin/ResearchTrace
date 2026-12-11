"""Acesso opcional a PostgreSQL sem credenciais no registro de auditoria."""
from __future__ import annotations

from typing import Any

from ..reused.autenticacao_gui import CredenciaisSessao, sanitizar_mensagem_erro
from ..reused.seguranca_sql import validar_sql_somente_leitura

LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1"}


def default_sslmode_for_host(host: str) -> str:
    """Usa verify-full para servidores remotos e prefer apenas para localhost."""
    return "prefer" if host.strip().lower() in LOCAL_HOSTS else "verify-full"


def build_postgres_conn_kwargs(
    *,
    host: str,
    port: int,
    dbname: str,
    credentials: CredenciaisSessao,
    sslmode: str | None = None,
) -> dict[str, Any]:
    """Constrói dicionário de parâmetros estruturados sem concatenação insegura de DSN."""
    clean_host = host.strip()
    return {
        "host": clean_host,
        "port": int(port),
        "dbname": dbname.strip(),
        "user": credentials.obter_usuario(),
        "password": credentials.obter_senha(),
        "sslmode": (sslmode or "").strip() or default_sslmode_for_host(clean_host),
    }


def inspect_postgres_metadata(
    conn_params: str | dict[str, Any],
    *,
    schema: str = "public",
    credentials: CredenciaisSessao | None = None,
) -> dict[str, Any]:
    """Retorna apenas metadados de tabelas/visões e colunas (sem registros)."""
    try:
        import psycopg  # type: ignore
        from psycopg.rows import dict_row  # type: ignore
    except ImportError as exc:
        raise RuntimeError("Instale psycopg[binary] para consultar PostgreSQL.") from exc

    sql_tables = (
        "SELECT table_schema, table_name, table_type "
        "FROM information_schema.tables "
        "WHERE table_schema NOT IN ('pg_catalog', 'information_schema') "
        "ORDER BY table_schema, table_name LIMIT 500"
    )
    sql_columns = (
        "SELECT table_schema, table_name, column_name, data_type "
        "FROM information_schema.columns "
        "WHERE table_schema = %s "
        "ORDER BY table_name, ordinal_position LIMIT 2000"
    )
    connect_call = (
        psycopg.connect(conn_params, row_factory=dict_row)
        if isinstance(conn_params, str)
        else psycopg.connect(**conn_params, row_factory=dict_row)
    )
    try:
        with connect_call as connection:
            with connection.transaction():
                connection.execute("SET TRANSACTION READ ONLY")
                tables = connection.execute(sql_tables).fetchall()
                columns = connection.execute(sql_columns, (schema,)).fetchall()
    except Exception as exc:
        raise RuntimeError(sanitizar_mensagem_erro(str(exc), credentials)) from None
    return {
        "source_type": "postgresql",
        "data_policy": "metadata_only",
        "tables": tables,
        "columns_in_schema": columns,
    }


def query_postgres(
    conn_params: str | dict[str, Any],
    sql: str,
    *,
    limit: int = 200,
    authorized: bool = False,
    credentials: CredenciaisSessao | None = None,
) -> dict[str, Any]:
    """Executa consulta somente leitura quando psycopg estiver disponível."""
    if limit < 1 or limit > 10000:
        raise ValueError("limit deve estar entre 1 e 10000")
    validated = validar_sql_somente_leitura(sql, limite_linhas=limit)
    try:
        import psycopg  # type: ignore
        from psycopg.rows import dict_row  # type: ignore
    except ImportError as exc:
        raise RuntimeError("Instale psycopg[binary] para consultar PostgreSQL.") from exc

    connect_call = (
        psycopg.connect(conn_params, row_factory=dict_row)
        if isinstance(conn_params, str)
        else psycopg.connect(**conn_params, row_factory=dict_row)
    )
    try:
        with connect_call as connection:
            with connection.transaction():
                connection.execute("SET TRANSACTION READ ONLY")
                with connection.cursor() as cursor:
                    cursor.execute(validated.sql_limpo)
                    rows = cursor.fetchmany(limit)
                    columns = [item.name for item in cursor.description] if cursor.description else []
    except Exception as exc:
        raise RuntimeError(sanitizar_mensagem_erro(str(exc), credentials)) from None

    payload: dict[str, Any] = {
        "source_type": "postgresql",
        "columns": columns,
        "sql": validated.sql_limpo,
        "row_count": len(rows),
        "truncated": len(rows) == limit,
        "data_policy": "authorized_rows" if authorized else "metadata_only",
    }
    if authorized:
        payload["rows"] = rows
    else:
        payload["rows"] = []
        payload["notice"] = "Registros individuais suprimidos no modo protegido; autorize explicitamente para visualizar linhas."
    return payload
