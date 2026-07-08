"""Fase 2 — Consulta: pergunta → embedding → similaridade de cosseno → trechos.

Retorna só TEXTO (com dia/data e score), nunca vetores (ver specs/consulta-semantica.md).
Uso: python src/query.py "sua pergunta aqui"
"""

from __future__ import annotations

import sys

from openai import OpenAI

import config
import db


def embed_query(client: OpenAI, text: str) -> list[float]:
    resp = client.embeddings.create(model=config.EMBEDDING_MODEL, input=[text])
    return resp.data[0].embedding


def search(pergunta: str, k: int | None = None) -> list[dict]:
    """Busca os k trechos mais próximos por similaridade de cosseno."""
    k = k or config.TOP_K
    if not config.OPENAI_API_KEY:
        raise RuntimeError("OPENAI_API_KEY não definido — preencha o .env.")
    client = OpenAI(api_key=config.OPENAI_API_KEY)
    emb = embed_query(client, pergunta)
    emb_literal = "[" + ",".join(str(x) for x in emb) + "]"  # formato do pgvector

    conn = db.connect()
    try:
        with conn.cursor() as cur:
            # <=> é a DISTÂNCIA de cosseno; 1 - distância = SIMILARIDADE (score).
            # %s::vector garante que o literal seja lido como vetor, não array.
            cur.execute(
                f"""
                SELECT dia, data, content, 1 - (embedding <=> %s::vector) AS score
                FROM {config.TABLE_NAME}
                ORDER BY embedding <=> %s::vector
                LIMIT %s;
                """,
                (emb_literal, emb_literal, k),
            )
            rows = cur.fetchall()
    finally:
        conn.close()

    return [{"dia": r[0], "data": r[1], "content": r[2], "score": r[3]} for r in rows]


def main() -> None:
    if len(sys.argv) < 2:
        print('Uso: python src/query.py "sua pergunta"')
        return
    pergunta = " ".join(sys.argv[1:])
    resultados = search(pergunta)
    print(f"\nPergunta: {pergunta}\n")
    for i, r in enumerate(resultados, 1):
        trecho = " ".join(r["content"].split())[:130]
        print(f"{i}. [dia {r['dia']} — {r['data']}]  score={r['score']:.3f}")
        print(f"   {trecho}...\n")


if __name__ == "__main__":
    main()
