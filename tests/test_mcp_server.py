"""Testes do servidor MCP com a consulta mockada (sem banco nem API de embeddings)."""

import asyncio
from datetime import date

import psycopg
import pytest
from mcp.server.mcpserver.exceptions import ToolError

import config
import mcp_server


def _fake_rows():
    # Fora de ordem de propósito, para provar que a tool ordena por score desc.
    return [
        {"dia": 7, "data": date(2025, 1, 7), "content": "  trecho B  ", "score": 0.41234},
        {"dia": 3, "data": date(2025, 1, 3), "content": "trecho A", "score": 0.78901},
        {"dia": 12, "data": date(2025, 1, 12), "content": "trecho C", "score": 0.10049},
    ]


@pytest.fixture
def search_mock(monkeypatch):
    calls = []

    def fake_search(pergunta, k=None):
        calls.append((pergunta, k))
        return _fake_rows()

    monkeypatch.setattr(mcp_server.query, "search", fake_search)
    return calls


# --- Validação de entrada (não pode chamar a busca) ---

@pytest.mark.parametrize("pergunta", ["", "   ", "\n"])
def test_pergunta_vazia_da_erro_sem_buscar(search_mock, pergunta):
    with pytest.raises(ToolError, match="vazia"):
        mcp_server.buscar_devocionais(pergunta, 3)
    assert search_mock == []


@pytest.mark.parametrize("k", [0, -1, config.MCP_K_MAX + 1])
def test_k_fora_da_faixa_da_erro_sem_buscar(search_mock, k):
    with pytest.raises(ToolError, match="k deve estar entre 1 e"):
        mcp_server.buscar_devocionais("ansiedade", k)
    assert search_mock == []


@pytest.mark.parametrize("k", [1, config.MCP_K_MAX])
def test_k_nos_limites_e_aceito(search_mock, k):
    mcp_server.buscar_devocionais("ansiedade", k)
    assert search_mock == [("ansiedade", k)]


def test_k_padrao_vem_do_config(search_mock):
    mcp_server.buscar_devocionais("ansiedade")
    assert search_mock == [("ansiedade", config.TOP_K)]


# --- Formato e ordenação da saída ---

def test_saida_tem_formato_do_contrato_e_ordem_desc(search_mock):
    itens = mcp_server.buscar_devocionais("ansiedade", 3)

    assert [i["dia"] for i in itens] == [3, 7, 12]
    assert [i["score"] for i in itens] == [0.789, 0.412, 0.1]
    for i in itens:
        assert set(i) == {"dia", "data", "trecho", "score"}  # sem vetor, sem campo extra
    assert itens[0]["data"] == "2025-01-03"
    assert itens[1]["trecho"] == "trecho B"


# --- Erros de infraestrutura viram mensagem segura ---

def test_falha_no_banco_nao_vaza_conexao(monkeypatch):
    def boom(pergunta, k=None):
        raise psycopg.OperationalError("connection to postgresql://user:SECRET@db.x.supabase.co failed")

    monkeypatch.setattr(mcp_server.query, "search", boom)
    with pytest.raises(ToolError) as exc:
        mcp_server.buscar_devocionais("ansiedade", 3)
    msg = str(exc.value)
    assert "banco" in msg
    assert "SECRET" not in msg and "postgresql://" not in msg


def test_falha_sem_chave_openai_vira_mensagem_de_embeddings(monkeypatch):
    def boom(pergunta, k=None):
        raise RuntimeError("OPENAI_API_KEY não definido — preencha o .env.")

    monkeypatch.setattr(mcp_server.query, "search", boom)
    with pytest.raises(ToolError, match="embeddings"):
        mcp_server.buscar_devocionais("ansiedade", 3)


# --- Contrato exposto ao cliente MCP ---

def test_tool_registrada_com_descricao_e_schema():
    tools = asyncio.run(mcp_server.mcp.list_tools())
    tool = next(t for t in tools if t.name == "buscar_devocionais")
    assert "devocionais" in tool.description
    schema = getattr(tool, "input_schema", None) or tool.inputSchema
    assert set(schema["properties"]) == {"pergunta", "k"}
    assert schema["required"] == ["pergunta"]
    assert schema["properties"]["k"]["default"] == config.TOP_K
