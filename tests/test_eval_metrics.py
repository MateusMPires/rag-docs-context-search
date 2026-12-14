"""Testes das métricas e da validação do golden set (specs/eval-precisao.md, CA04–CA09).

Só funções puras: nada de banco nem de API.
"""

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "evals"))

import notes  # noqa: E402
import run_eval  # noqa: E402


def _ranking(*pares):
    return list(pares)


# --- CA04: R-precision --------------------------------------------------------


@pytest.mark.parametrize(
    "relevantes, esperado",
    [({20, 30}, 0.50), ({10, 20}, 1.00), ({40}, 0.00)],
)
def test_r_precision(relevantes, esperado):
    ranking = _ranking((10, 0.9), (20, 0.8), (30, 0.7), (40, 0.6))
    assert run_eval.r_precision(ranking, relevantes) == pytest.approx(esperado)


# --- CA05: margem -------------------------------------------------------------


def test_margem_negativa_quando_irrelevante_vence():
    ranking = _ranking((10, 0.90), (20, 0.80), (30, 0.70))
    assert run_eval.margem(ranking, {20}) == pytest.approx(-0.10)


def test_margem_positiva_quando_relevantes_separam():
    ranking = _ranking((10, 0.90), (20, 0.80), (30, 0.70))
    assert run_eval.margem(ranking, {10, 20}) == pytest.approx(0.10)


def test_margem_zero_no_empate_conta_como_sem_separacao():
    ranking = _ranking((10, 0.80), (20, 0.80), (30, 0.70))
    m = run_eval.margem(ranking, {20})
    assert m == pytest.approx(0.0)
    assert m <= 0


def test_margem_none_quando_todos_relevantes():
    ranking = _ranking((10, 0.90), (20, 0.80))
    assert run_eval.margem(ranking, {10, 20}) is None


# --- CA06: dedup por dia ------------------------------------------------------


def test_ranking_de_dias_usa_melhor_chunk_e_nao_repete_dia():
    resultados = [
        {"dia": 10, "score": 0.90},
        {"dia": 10, "score": 0.85},
        {"dia": 20, "score": 0.80},
        {"dia": 30, "score": 0.70},
    ]
    assert run_eval.ranking_de_dias(resultados) == [(10, 0.90), (20, 0.80), (30, 0.70)]


def test_ranking_de_dias_com_um_chunk_por_dia_preserva_ordem_e_scores():
    resultados = [{"dia": d, "score": s} for d, s in [(5, 0.7), (9, 0.6), (1, 0.5)]]
    assert run_eval.ranking_de_dias(resultados) == [(5, 0.7), (9, 0.6), (1, 0.5)]


# --- CA07: validação do golden set --------------------------------------------


def _golden(tmp_path, *linhas):
    p = tmp_path / "golden.jsonl"
    p.write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in linhas), encoding="utf-8")
    return p


@pytest.mark.parametrize(
    "linha_ruim, trecho_msg",
    [
        ({"pergunta": "x", "dias_relevantes": []}, "'dias_relevantes' ausente ou vazio"),
        ({"pergunta": "x", "dias_relevantes": [1, 1]}, "dia repetido"),
        ({"pergunta": "x", "dias_relevantes": [999]}, "dia inexistente"),
        ({"pergunta": "", "dias_relevantes": [1]}, "'pergunta' ausente ou vazia"),
        ({"pergunta": "x", "dias_relevantes": ["1"]}, "só inteiros"),
    ],
)
def test_golden_invalido_cita_linha_e_problema(tmp_path, linha_ruim, trecho_msg):
    ok = {"pergunta": "ok", "dias_relevantes": [1]}
    path = _golden(tmp_path, ok, linha_ruim)
    with pytest.raises(run_eval.GoldenSetInvalido) as e:
        run_eval.carregar_golden(path, dias_validos={1, 2})
    assert "linha 2" in str(e.value)
    assert trecho_msg in str(e.value)


def test_golden_valido_aceita_trecho_opcional(tmp_path):
    path = _golden(
        tmp_path,
        {"pergunta": "a", "dias_relevantes": [1], "trecho_esperado": "t"},
        {"pergunta": "b", "dias_relevantes": [1, 2]},
    )
    assert len(run_eval.carregar_golden(path, dias_validos={1, 2})) == 2


def test_golden_set_real_e_valido():
    casos = run_eval.carregar_golden()
    assert len(casos) >= 10


# --- CA08: nenhum texto pessoal novo no golden set ----------------------------


def test_golden_set_so_tem_os_trechos_que_ja_existiam():
    casos = run_eval.carregar_golden()
    trechos = {c["trecho_esperado"] for c in casos if "trecho_esperado" in c}
    assert trechos == {"não andeis ansiosos", "vale da sombra da morte", "disfarçado de rotina"}
    for c in casos:
        assert set(c) <= {"pergunta", "dias_relevantes", "trecho_esperado"}


# --- CA09: cobertura de dias longos relevantes --------------------------------


def test_casos_novos_cobrem_dias_longos():
    devs = notes.load_all()
    if len(devs) < 2:
        pytest.skip("anotações pessoais ausentes nesta máquina (só dia-001 é versionado)")
    palavras = {d.dia: len(d.content.split()) for d in devs}
    casos = run_eval.carregar_golden()
    novos = [c for c in casos if "trecho_esperado" not in c]
    assert 5 <= len(novos) <= 7
    com_dia_longo = [c for c in novos if any(palavras[d] >= 300 for d in c["dias_relevantes"])]
    assert len(com_dia_longo) >= 3
    assert all("dias_relevantes" in c for c in casos if "trecho_esperado" in c)


# --- CA12 / decisão 4: recall pelo dia que contém o trecho ---------------------


def test_posicao_do_dia_do_trecho():
    ranking = _ranking((10, 0.9), (20, 0.8), (30, 0.7), (40, 0.6))
    assert run_eval.posicao_do_dia_do_trecho(ranking, {20}) == 2
    assert run_eval.posicao_do_dia_do_trecho(ranking, {40}) is None
    assert run_eval.posicao_do_dia_do_trecho(ranking, {30, 10}) == 1
