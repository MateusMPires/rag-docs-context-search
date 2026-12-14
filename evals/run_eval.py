"""Mede a qualidade da busca com o golden set (specs/eval-precisao.md).

Cada linha de evals/golden_set.jsonl tem:
  - pergunta: texto da consulta;
  - dias_relevantes: TODOS os dias relevantes (rótulo exaustivo — o resto é irrelevante);
  - trecho_esperado (opcional): substring usada no recall@k histórico.

Métricas:
  - recall@1 / recall@3: fração dos casos com trecho_esperado em que o DIA que contém o trecho
    caiu no top-1 / top-3 de dias (com per_day é igual ao recall histórico por chunk).
  - R-precision: com R = nº de dias relevantes, fração do top-R de DIAS que é relevante.
  - margem: score do pior dia relevante − score do melhor irrelevante (≤ 0 = sem separação).

A busca é em chunks; o ranking de dias usa o melhor chunk de cada dia, para que as
métricas comparem per_day e by_size na mesma unidade.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

EVALS = Path(__file__).resolve().parent
GOLDEN = EVALS / "golden_set.jsonl"
CORPUS_ROTULADO = EVALS / "corpus_rotulado.json"


class GoldenSetInvalido(ValueError):
    pass


# --- Funções puras (testadas em tests/test_eval_metrics.py) -------------------


def carregar_corpus_rotulado(path: Path = CORPUS_ROTULADO) -> set[int]:
    """Dias que existiam quando o golden set foi rotulado."""
    return set(json.loads(path.read_text(encoding="utf-8"))["dias"])


def carregar_golden(path: Path = GOLDEN, dias_validos: set[int] | None = None) -> list[dict]:
    """Lê e valida o golden set. Qualquer problema → GoldenSetInvalido com o nº da linha."""
    dias_validos = carregar_corpus_rotulado() if dias_validos is None else dias_validos
    casos = []
    for n, linha in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not linha.strip():
            continue
        try:
            caso = json.loads(linha)
        except json.JSONDecodeError as e:
            raise GoldenSetInvalido(f"linha {n}: JSON inválido ({e.msg})") from e
        pergunta = caso.get("pergunta")
        if not isinstance(pergunta, str) or not pergunta.strip():
            raise GoldenSetInvalido(f"linha {n}: 'pergunta' ausente ou vazia")
        dias = caso.get("dias_relevantes")
        if not isinstance(dias, list) or not dias:
            raise GoldenSetInvalido(f"linha {n}: 'dias_relevantes' ausente ou vazio")
        if not all(isinstance(d, int) and not isinstance(d, bool) for d in dias):
            raise GoldenSetInvalido(f"linha {n}: 'dias_relevantes' deve ter só inteiros")
        repetidos = sorted({d for d in dias if dias.count(d) > 1})
        if repetidos:
            raise GoldenSetInvalido(f"linha {n}: dia repetido em 'dias_relevantes': {repetidos}")
        inexistentes = sorted(set(dias) - dias_validos)
        if inexistentes:
            raise GoldenSetInvalido(
                f"linha {n}: dia inexistente no corpus rotulado: {inexistentes}"
            )
        casos.append(caso)
    return casos


def ranking_de_dias(resultados: list[dict]) -> list[tuple[int, float]]:
    """Deduplica chunks por dia; o score do dia é o do seu melhor chunk. Ordem: score desc."""
    melhor: dict[int, float] = {}
    for r in resultados:
        if r["dia"] not in melhor or r["score"] > melhor[r["dia"]]:
            melhor[r["dia"]] = r["score"]
    return sorted(melhor.items(), key=lambda par: par[1], reverse=True)


def r_precision(ranking: list[tuple[int, float]], relevantes: set[int]) -> float:
    r = len(relevantes)
    top_r = [dia for dia, _ in ranking[:r]]
    return sum(1 for dia in top_r if dia in relevantes) / r


def margem(ranking: list[tuple[int, float]], relevantes: set[int]) -> float | None:
    """Pior relevante − melhor irrelevante. None se não há irrelevante (ou relevante) ranqueado."""
    rel = [s for d, s in ranking if d in relevantes]
    irr = [s for d, s in ranking if d not in relevantes]
    if not rel or not irr:
        return None
    return min(rel) - max(irr)


def posicao_do_dia_do_trecho(
    ranking: list[tuple[int, float]], dias_com_trecho: set[int], k: int = 3
) -> int | None:
    """Em que posição (1..k) de dia o primeiro dia que contém o trecho apareceu? None se não."""
    for i, (dia, _) in enumerate(ranking[:k], 1):
        if dia in dias_com_trecho:
            return i
    return None


# --- Execução contra o índice real --------------------------------------------


def estado_do_indice() -> tuple[int, set[int]]:
    """(nº de chunks, dias distintos) em devocionais_chunks."""
    import config
    import db

    conn = db.connect()
    try:
        with conn.cursor() as cur:
            cur.execute(f"SELECT count(*), array_agg(DISTINCT dia) FROM {config.TABLE_NAME};")
            total, dias = cur.fetchone()
    finally:
        conn.close()
    return total, set(dias or [])


def main() -> None:
    import config
    import notes
    import query

    textos = {d.dia: d.content.lower() for d in notes.load_all()}

    try:
        casos = carregar_golden()
    except GoldenSetInvalido as e:
        print(f"Golden set inválido — {e}", file=sys.stderr)
        sys.exit(2)

    total_chunks, dias_indexados = estado_do_indice()
    rotulados = carregar_corpus_rotulado()
    nao_rotulados = sorted(dias_indexados - rotulados)
    ausentes = sorted(rotulados - dias_indexados)
    if nao_rotulados:
        print(f"⚠ dias indexados não rotulados: {nao_rotulados}")
    if ausentes:
        print(f"⚠ dias rotulados ausentes do índice: {ausentes}")

    print(
        f"Golden set: {len(casos)} caso(s) · CHUNK_STRATEGY = {config.CHUNK_STRATEGY!r} · "
        f"{total_chunks} chunks, {len(dias_indexados)} dias\n"
    )

    posicoes, rprecs, margens, sem_separacao, sem_margem = [], [], [], [], []
    for caso in casos:
        # Busca TODOS os chunks: a margem precisa do ranking completo de dias.
        resultados = query.search(caso["pergunta"], k=total_chunks)
        ranking = ranking_de_dias(resultados)
        relevantes = set(caso["dias_relevantes"])
        rp = r_precision(ranking, relevantes)
        m = margem(ranking, relevantes)
        rprecs.append(rp)
        if m is None:
            sem_margem.append(caso["pergunta"])
        else:
            margens.append(m)
            if m <= 0:
                sem_separacao.append(caso["pergunta"])

        top_r = " ".join(
            f"{d}{'✓' if d in relevantes else '✗'}" for d, _ in ranking[: len(relevantes)]
        )
        m_txt = "n/a" if m is None else f"{m:+.3f}"
        linha = f"  R={len(relevantes)} R-prec={rp:.2f} margem={m_txt} top-R=[{top_r}]"
        if "trecho_esperado" in caso:
            alvo = caso["trecho_esperado"].lower()
            dias_com_trecho = {d for d, t in textos.items() if alvo in t}
            pos = posicao_do_dia_do_trecho(ranking, dias_com_trecho, k=3)
            posicoes.append(pos)
            linha += f" trecho={'pos ' + str(pos) if pos else 'NÃO achou'}"
        print(f"- {caso['pergunta']}\n{linha}")

    print()
    if posicoes:
        n = len(posicoes)
        recall_1 = sum(1 for p in posicoes if p == 1) / n
        recall_3 = sum(1 for p in posicoes if p is not None and p <= 3) / n
        print(f"recall@1 = {recall_1:.2f}  ({n} casos com trecho_esperado)")
        print(f"recall@3 = {recall_3:.2f}")
    print(f"R-precision média = {sum(rprecs) / len(rprecs):.2f}")
    if margens:
        print(f"margem média = {sum(margens) / len(margens):+.3f}")
    print(f"sem separação (margem ≤ 0): {len(sem_separacao)}/{len(margens)}")
    for p in sem_separacao:
        print(f"   · {p}")
    for p in sem_margem:
        print(f"   margem n/a (todos os dias relevantes): {p}")


if __name__ == "__main__":
    main()
