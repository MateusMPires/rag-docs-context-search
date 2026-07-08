"""Mede a qualidade da busca com o golden set (recall@k).

Cada linha de evals/golden_set.jsonl tem {pergunta, trecho_esperado}.
Roda cada pergunta pela busca e vê em que posição o trecho esperado apareceu.
recall@k = fração de perguntas cujo trecho esperado caiu nas k primeiras.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import query  # noqa: E402

GOLDEN = Path(__file__).resolve().parent / "golden_set.jsonl"


def load_golden() -> list[dict]:
    linhas = GOLDEN.read_text(encoding="utf-8").splitlines()
    return [json.loads(ln) for ln in linhas if ln.strip()]


def posicao_do_acerto(caso: dict, k: int = 3) -> int | None:
    """Em que posição (1..k) o trecho esperado apareceu? None se não apareceu."""
    resultados = query.search(caso["pergunta"], k=k)
    esperado = caso["trecho_esperado"].lower()
    for i, r in enumerate(resultados, 1):
        if esperado in r["content"].lower():
            return i
    return None


def main() -> None:
    casos = load_golden()
    print(f"Golden set: {len(casos)} caso(s)\n")

    posicoes = []
    for caso in casos:
        pos = posicao_do_acerto(caso, k=3)
        posicoes.append(pos)
        marca = f"posição {pos}" if pos else "NÃO achou"
        print(f"  [{marca:>10}] {caso['pergunta']}")

    n = len(casos)
    recall_1 = sum(1 for p in posicoes if p == 1) / n
    recall_3 = sum(1 for p in posicoes if p is not None and p <= 3) / n
    print(f"\nrecall@1 = {recall_1:.2f}  (o melhor resultado foi o dia certo)")
    print(f"recall@3 = {recall_3:.2f}  (o dia certo apareceu no top-3)")


if __name__ == "__main__":
    main()
