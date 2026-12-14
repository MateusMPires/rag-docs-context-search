"""Fase 1 — Indexação: devocionais → embeddings → pgvector.

Roda offline (uma vez, e a cada nova devocional). Não responde perguntas.
Só embeda o que mudou (compara a assinatura do chunk com a do banco).

Uso: python src/index.py            # incremental: embeda só o que mudou
     python src/index.py --force    # re-embeda tudo, ignorando o cache
"""

import sys

from openai import OpenAI

import config
import db
import notes


def embed_texts(client: OpenAI, texts: list[str]) -> list[list[float]]:
    """Embeda vários textos numa única chamada (mais barato que uma por uma)."""
    resp = client.embeddings.create(model=config.EMBEDDING_MODEL, input=texts)
    return [item.embedding for item in resp.data]


def _needs_embedding(chunk, signature: str, existing, force: bool) -> bool:
    """Decide se o chunk precisa ser (re)embeddado.

    Re-embeda se: --force, ou o chunk é novo, ou a assinatura mudou, ou foi
    embeddado por outro modelo (vetores de modelos diferentes não se comparam).
    """
    if force:
        return True
    prev = existing.get((chunk.note_path, chunk.chunk_index))
    if prev is None:
        return True
    prev_hash, prev_model = prev
    return prev_hash != signature or prev_model != config.EMBEDDING_MODEL


def main() -> None:
    force = "--force" in sys.argv[1:]

    devocionais = notes.load_all()
    if not devocionais:
        print(f"Nenhuma devocional encontrada em {config.NOTES_DIR}.")
        return

    chunks = [c for dev in devocionais for c in notes.chunk_devocional(dev)]

    conn = db.connect()
    try:
        db.ensure_schema(conn)
        existing = db.fetch_signatures(conn)

        # Assinatura de cada chunk e separação do que mudou do que já está em dia.
        sigs = {id(c): notes.chunk_signature(c) for c in chunks}
        to_embed = [c for c in chunks
                    if _needs_embedding(c, sigs[id(c)], existing, force)]

        if to_embed:
            if not config.OPENAI_API_KEY:
                raise RuntimeError("OPENAI_API_KEY não definido — preencha o .env.")
            client = OpenAI(api_key=config.OPENAI_API_KEY)
            print(f"Embedando {len(to_embed)} chunk(s) novo(s)/alterado(s) "
                  f"de {len(chunks)} total com {config.EMBEDDING_MODEL}...")
            embeddings = embed_texts(client, [c.content for c in to_embed])
            for chunk, emb in zip(to_embed, embeddings):
                db.upsert_chunk(conn, chunk, emb, sigs[id(chunk)],
                                config.EMBEDDING_MODEL)
        else:
            print("Nada mudou — nenhum embedding necessário.")

        # Sync: remove vetores de notas apagadas e chunks que a nota não tem mais.
        removed = db.prune_stale(conn, {(c.note_path, c.chunk_index) for c in chunks})
        total = db.count_rows(conn)
    finally:
        conn.close()

    skipped = len(chunks) - len(to_embed)
    print(f"OK: {len(to_embed)} embeddado(s), {skipped} pulado(s) (sem mudança), "
          f"{removed} órfão(s) removido(s). "
          f"Tabela '{config.TABLE_NAME}' tem {total} linha(s).")


if __name__ == "__main__":
    main()
