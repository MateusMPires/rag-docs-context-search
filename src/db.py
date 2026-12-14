"""Conexão e schema do pgvector (Supabase, via psycopg + connection string)."""

import psycopg
from pgvector.psycopg import register_vector

import config


def connect() -> psycopg.Connection:
    if not config.SUPABASE_URL:
        raise RuntimeError("SUPABASE_URL não definido — preencha o .env.")
    return psycopg.connect(config.SUPABASE_URL)


def ensure_schema(conn: psycopg.Connection) -> None:
    """Cria a extensão vector e a tabela (idempotente) e registra o tipo vector."""
    with conn.cursor() as cur:
        cur.execute("CREATE EXTENSION IF NOT EXISTS vector;")
        cur.execute(
            f"""
            CREATE TABLE IF NOT EXISTS {config.TABLE_NAME} (
                id              bigserial PRIMARY KEY,
                note_path       text NOT NULL,
                dia             int,
                data            date,
                chunk_index     int  NOT NULL DEFAULT 0,
                content         text NOT NULL,
                embedding       vector({config.EMBEDDING_DIM}) NOT NULL,
                content_hash    text,
                embedding_model text,
                UNIQUE (note_path, chunk_index)
            );
            """
        )
        # Tabelas já criadas antes desta feature ganham as colunas aqui (idempotente).
        cur.execute(
            f"ALTER TABLE {config.TABLE_NAME} ADD COLUMN IF NOT EXISTS content_hash text;"
        )
        cur.execute(
            f"ALTER TABLE {config.TABLE_NAME} ADD COLUMN IF NOT EXISTS embedding_model text;"
        )
    conn.commit()
    register_vector(conn)  # permite passar listas de float como vetor


def fetch_signatures(conn: psycopg.Connection) -> dict[tuple[str, int], tuple[str, str]]:
    """Mapeia (note_path, chunk_index) -> (content_hash, embedding_model) já gravados.

    A indexação usa isto para decidir o que pular: se a assinatura e o modelo
    batem com o que está no banco, o chunk não precisa ser re-embeddado.
    """
    with conn.cursor() as cur:
        cur.execute(
            f"SELECT note_path, chunk_index, content_hash, embedding_model "
            f"FROM {config.TABLE_NAME};"
        )
        return {(r[0], r[1]): (r[2], r[3]) for r in cur.fetchall()}


def upsert_chunk(conn: psycopg.Connection, chunk, embedding, signature, model) -> None:
    """Insere ou atualiza pelo par (note_path, chunk_index) — re-rodar não duplica."""
    with conn.cursor() as cur:
        cur.execute(
            f"""
            INSERT INTO {config.TABLE_NAME}
                (note_path, dia, data, chunk_index, content, embedding,
                 content_hash, embedding_model)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (note_path, chunk_index) DO UPDATE SET
                dia             = EXCLUDED.dia,
                data            = EXCLUDED.data,
                content         = EXCLUDED.content,
                embedding       = EXCLUDED.embedding,
                content_hash    = EXCLUDED.content_hash,
                embedding_model = EXCLUDED.embedding_model;
            """,
            (chunk.note_path, chunk.dia, chunk.data, chunk.chunk_index,
             chunk.content, embedding, signature, model),
        )
    conn.commit()


def prune_stale(conn: psycopg.Connection, existing_keys) -> int:
    """Remove linhas cujo (note_path, chunk_index) não existe mais — banco vira espelho da pasta.

    Cobre nota apagada/renomeada e nota que passou a ter menos chunks (by_size).
    Retorna quantas linhas foram removidas.
    """
    keys = list(existing_keys)
    with conn.cursor() as cur:
        if keys:
            cur.execute(
                f"""
                DELETE FROM {config.TABLE_NAME} t
                WHERE NOT EXISTS (
                    SELECT 1 FROM unnest(%s::text[], %s::int[]) AS k(note_path, chunk_index)
                    WHERE k.note_path = t.note_path AND k.chunk_index = t.chunk_index
                );
                """,
                ([p for p, _ in keys], [i for _, i in keys]),
            )
        else:  # pasta vazia: limpa tudo
            cur.execute(f"DELETE FROM {config.TABLE_NAME};")
        removed = cur.rowcount
    conn.commit()
    return removed


def count_rows(conn: psycopg.Connection) -> int:
    with conn.cursor() as cur:
        cur.execute(f"SELECT count(*) FROM {config.TABLE_NAME};")
        return cur.fetchone()[0]
