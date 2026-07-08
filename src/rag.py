"""Fase 3 — Resposta RAG: pergunta → busca → LLM sintetiza os trechos recuperados.

Regra da casa (CLAUDE.md): o dado vem do sistema, a linguagem vem do LLM.
O LLM recebe só o TEXTO dos trechos (nunca vetores) e não pode inventar
fatos/números/versículos fora deles. Ver specs/resposta-rag.md.
"""

from __future__ import annotations

from openai import OpenAI

import config
import query

# Resposta padrão quando nada relevante foi recuperado (score < SCORE_MIN).
# Devolvida SEM chamar o LLM — não há contexto pra fundamentar, então não geramos texto.
NAO_ENCONTREI = (
    "Não encontrei nas suas devocionais nada que responda a essa pergunta. "
    "Tente reformular ou usar outras palavras."
)

SYSTEM_PROMPT = (
    "Você é um assistente que responde SOMENTE com base nos trechos de devocionais "
    "fornecidos abaixo. Regras invioláveis:\n"
    "- Use apenas a informação presente nos trechos. NÃO invente fatos, números, datas "
    "ou versículos que não estejam neles.\n"
    "- Se os trechos não cobrirem a pergunta, diga que não encontrou — nunca preencha "
    "a lacuna com conhecimento externo.\n"
    "- Cite os dias que embasam a resposta (ex.: 'no dia 12...').\n"
    "- Responda em português, em tom acolhedor, em 1 a 3 parágrafos curtos."
)


def _formatar_trechos(trechos: list[dict]) -> str:
    """Serializa os trechos como TEXTO para o prompt (sem score, sem vetor)."""
    blocos = []
    for t in trechos:
        blocos.append(f"[dia {t['dia']} — {t['data']}]\n{t['content'].strip()}")
    return "\n\n".join(blocos)


def montar_prompt(pergunta: str, trechos: list[dict]) -> list[dict]:
    """Monta as mensagens do chat. Determinístico e testável.

    Só entra TEXTO (content + dia + data) — nunca vetores nem scores.
    """
    contexto = _formatar_trechos(trechos)
    user = (
        f"Trechos das minhas devocionais:\n\n{contexto}\n\n"
        f"Pergunta: {pergunta}\n\n"
        "Responda usando apenas os trechos acima."
    )
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user},
    ]


def answer(pergunta: str, k: int | None = None) -> dict:
    """Fluxo RAG completo: busca os trechos e pede ao LLM uma resposta fundamentada.

    Retorna {"answer": str, "sugestoes": list[dict]} — só texto, nunca vetores.
    """
    trechos = query.search(pergunta, k=k)

    # Sem trecho relevante o bastante → não há o que fundamentar; não chamamos o LLM.
    if not trechos or trechos[0]["score"] < config.SCORE_MIN:
        return {"answer": NAO_ENCONTREI, "sugestoes": trechos}

    if not config.OPENAI_API_KEY:
        raise RuntimeError("OPENAI_API_KEY não definido — preencha o .env.")
    client = OpenAI(api_key=config.OPENAI_API_KEY)
    resp = client.chat.completions.create(
        model=config.LLM_MODEL,
        temperature=config.LLM_TEMPERATURE,
        max_tokens=config.LLM_MAX_TOKENS,
        messages=montar_prompt(pergunta, trechos),
    )
    texto = resp.choices[0].message.content.strip()
    return {"answer": texto, "sugestoes": trechos}


def main() -> None:
    import sys

    if len(sys.argv) < 2:
        print('Uso: python src/rag.py "sua pergunta"')
        return
    pergunta = " ".join(sys.argv[1:])
    r = answer(pergunta)
    print(f"\nPergunta: {pergunta}\n")
    print(r["answer"])
    print("\nDevocionais sugeridas:")
    for i, s in enumerate(r["sugestoes"], 1):
        print(f"  {i}. [dia {s['dia']} — {s['data']}]  score={s['score']:.3f}")


if __name__ == "__main__":
    main()
