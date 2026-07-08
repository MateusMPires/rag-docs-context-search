"""Testes do que é determinístico no RAG: o montador de prompt (rag.montar_prompt).

O resto (qualidade da resposta do LLM) é probabilístico → validado por
evals/eval_groundedness.py, não aqui.
"""

import rag

TRECHOS = [
    {"dia": 12, "data": "2026-02-03", "content": "Não andeis ansiosos por coisa alguma.", "score": 0.81},
    {"dia": 5, "data": "2026-01-27", "content": "O Senhor é meu pastor, nada me faltará.", "score": 0.74},
]


def test_prompt_inclui_o_texto_recuperado():
    msgs = rag.montar_prompt("como lidar com a ansiedade?", TRECHOS)
    user = msgs[-1]["content"]
    assert "Não andeis ansiosos" in user
    assert "O Senhor é meu pastor" in user


def test_prompt_inclui_a_pergunta_e_referencia_os_dias():
    msgs = rag.montar_prompt("como lidar com a ansiedade?", TRECHOS)
    user = msgs[-1]["content"]
    assert "como lidar com a ansiedade?" in user
    assert "dia 12" in user and "dia 5" in user


def test_prompt_instrui_a_nao_inventar():
    msgs = rag.montar_prompt("qualquer pergunta", TRECHOS)
    system = msgs[0]["content"].lower()
    assert "não invente" in system or "nao invente" in system


def test_prompt_nao_vaza_score_nem_vetor():
    # Regra da casa: só TEXTO vai pro LLM — nunca score nem embedding.
    msgs = rag.montar_prompt("pergunta", TRECHOS)
    blob = " ".join(m["content"] for m in msgs)
    assert "0.81" not in blob
    assert "score" not in blob.lower()
    assert "embedding" not in blob.lower()
