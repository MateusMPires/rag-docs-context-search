"""Servidor MCP (stdio): expõe a busca semântica dos devocionais como uma tool.

Ver specs/servidor-mcp.md. A tool devolve só TEXTO (dia, data, trecho, score),
nunca vetores, e reusa `query.search` (sem SQL nem embedding duplicados aqui).
Uso: python src/mcp_server.py   (um cliente MCP inicia o processo e fala via stdio)
SDK: mcp 2.x, onde o antigo FastMCP se chama MCPServer.
"""

from __future__ import annotations

import logging
import sys

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

import config
import query

# No stdio, stdout é o canal do protocolo: qualquer print o corrompe. Logs vão para stderr.
logging.basicConfig(stream=sys.stderr, level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
log = logging.getLogger("devocionais-mcp")

mcp = MCPServer("devocionais")

# O cliente lê este texto para decidir quando chamar a tool.
DESCRICAO = (
    "Busca nos devocionais do Mateus os trechos mais próximos de uma pergunta, pelo "
    "sentido e não pela palavra exata. Use quando a pergunta for sobre fé, sentimentos "
    "ou temas tratados nos devocionais.\n\n"
    f"Devolve até k trechos (k de 1 a {config.MCP_K_MAX}, padrão {config.TOP_K}), ordenados "
    "por score (similaridade de cosseno), cada um com dia, data, trecho e score. "
    f"Score abaixo de {config.SCORE_MIN} indica relevância fraca: não trate esses trechos "
    "como resposta. Cite dia e data ao usar um trecho."
)


def validar(pergunta: str, k: int) -> str:
    pergunta = (pergunta or "").strip()
    if not pergunta:
        raise ToolError("A pergunta não pode ser vazia.")
    if not 1 <= k <= config.MCP_K_MAX:
        raise ToolError(f"k deve estar entre 1 e {config.MCP_K_MAX} (recebido: {k}).")
    return pergunta


def formatar(resultados: list[dict]) -> list[dict]:
    """Converte o resultado da consulta no contrato da tool, ordenado por score desc."""
    itens = [
        {
            "dia": r["dia"],
            "data": str(r["data"]),
            "trecho": r["content"].strip(),
            "score": round(float(r["score"]), 3),
        }
        for r in resultados
    ]
    return sorted(itens, key=lambda i: i["score"], reverse=True)


def mensagem_de_falha(e: Exception) -> str:
    """Mensagem segura: a original pode conter host/conexão, então só o tipo vai para o log."""
    modulo = type(e).__module__ or ""
    if modulo.startswith("openai") or "OPENAI_API_KEY" in str(e):
        return "Falha na API de embeddings. Tente novamente em instantes."
    if modulo.startswith("psycopg"):
        return "Falha ao consultar o banco de devocionais. Tente novamente em instantes."
    return "Falha inesperada na busca. Veja os logs do servidor."


@mcp.tool(description=DESCRICAO)
def buscar_devocionais(pergunta: str, k: int = config.TOP_K) -> list[dict]:
    pergunta = validar(pergunta, k)
    try:
        resultados = query.search(pergunta, k)
    except Exception as e:
        log.error("Falha na busca (%s.%s)", type(e).__module__, type(e).__name__)
        raise ToolError(mensagem_de_falha(e)) from None
    return formatar(resultados)


if __name__ == "__main__":
    log.info("Servidor MCP 'devocionais' iniciando (stdio)")
    mcp.run()
