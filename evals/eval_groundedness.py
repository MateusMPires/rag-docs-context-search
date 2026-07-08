"""Mede a FIDELIDADE da resposta RAG (groundedness) com o golden set.

Regra da casa: o LLM só pode usar os trechos recuperados — nunca inventar.
Para cada pergunta, geramos a resposta (rag.answer) e um LLM-juiz decide se
todo fato da resposta é rastreável aos trechos. taxa_fiel = fração de FIEL.

Critério de aceite (specs/resposta-rag.md): taxa_fiel >= 0.80.

Uso: python evals/eval_groundedness.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import config  # noqa: E402
import rag  # noqa: E402
from openai import OpenAI  # noqa: E402

GOLDEN = Path(__file__).resolve().parent / "golden_set.jsonl"
LIMIAR = 0.80  # taxa mínima de respostas fiéis

JUIZ_SYSTEM = (
    "Você é um avaliador rigoroso de fidelidade (groundedness). Recebe TRECHOS de "
    "referência e uma RESPOSTA. Decida se TODA afirmação factual da resposta "
    "(versículos, números, nomes, fatos) está apoiada nos trechos. "
    "Reformular/resumir os trechos é FIEL. Trazer qualquer fato que não esteja nos "
    "trechos é INFIEL. Dizer que 'não encontrou' também é FIEL (não inventou nada). "
    'Responda em JSON: {"veredito": "FIEL" | "INFIEL", "motivo": "<curto>"}.'
)


def load_golden() -> list[dict]:
    linhas = GOLDEN.read_text(encoding="utf-8").splitlines()
    return [json.loads(ln) for ln in linhas if ln.strip()]


def julgar(client: OpenAI, trechos: list[dict], resposta: str) -> dict:
    contexto = "\n\n".join(
        f"[dia {t['dia']} — {t['data']}]\n{t['content'].strip()}" for t in trechos
    )
    user = f"TRECHOS:\n{contexto}\n\nRESPOSTA:\n{resposta}"
    r = client.chat.completions.create(
        model=config.LLM_MODEL,
        temperature=0,
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": JUIZ_SYSTEM},
            {"role": "user", "content": user},
        ],
    )
    return json.loads(r.choices[0].message.content)


def main() -> None:
    if not config.OPENAI_API_KEY:
        raise RuntimeError("OPENAI_API_KEY não definido — preencha o .env.")
    client = OpenAI(api_key=config.OPENAI_API_KEY)

    casos = load_golden()
    print(f"Golden set: {len(casos)} caso(s)\n")

    fieis = 0
    for caso in casos:
        r = rag.answer(caso["pergunta"])
        veredito = julgar(client, r["sugestoes"], r["answer"])
        fiel = veredito.get("veredito", "").upper() == "FIEL"
        fieis += 1 if fiel else 0
        marca = "FIEL " if fiel else "INFIEL"
        print(f"  [{marca}] {caso['pergunta']}")
        if not fiel:
            print(f"           ↳ {veredito.get('motivo', '')}")

    taxa = fieis / len(casos)
    status = "PASSOU" if taxa >= LIMIAR else "FALHOU"
    print(f"\ntaxa_fiel = {taxa:.2f}  (limiar {LIMIAR:.2f}) → {status}")


if __name__ == "__main__":
    main()
