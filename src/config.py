"""Parâmetros do projeto. Único lugar onde modelo, chunk size e top_k vivem.

Regra (CLAUDE.md): nada de hardcode no meio do código — tudo aqui.
Segredos NÃO entram neste arquivo; ficam em `.env`.
"""

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()  # carrega o .env para os.environ

# --- Caminhos ---
ROOT = Path(__file__).resolve().parent.parent
NOTES_DIR = ROOT / "data" / "notes"

# --- Embedding ---
EMBEDDING_MODEL = "text-embedding-3-small"
EMBEDDING_DIM = 1536  # dimensão do modelo; casa com a coluna vector(1536)

# --- Chunking ---
# "per_day": cada devocional (dia) vira 1 chunk = 1 vetor. Começo simples.
# Trocar para "by_size" (CHUNK_SIZE/OVERLAP) quando o recall@3 das evals pedir.
CHUNK_STRATEGY = "per_day"
CHUNK_SIZE = 500       # usado só na estratégia by_size (a calibrar via evals)
CHUNK_OVERLAP = 50

# --- Consulta ---
TOP_K = 3              # quantos trechos retornar (recall@k mede isso)

# --- Servidor MCP (specs/servidor-mcp.md) ---
MCP_K_MAX = 10         # teto de k aceito pela tool buscar_devocionais

# --- Resposta RAG (LLM escreve a linguagem; o dado vem da busca) ---
# O LLM só sintetiza os trechos recuperados — nunca inventa fato/número/versículo.
LLM_MODEL = "gpt-4o-mini"
LLM_TEMPERATURE = 0.2   # baixo = fiel ao contexto; a calibrar via eval de groundedness
LLM_MAX_TOKENS = 500    # teto da resposta em linguagem natural
# Abaixo deste score o melhor trecho é fraco demais → responder "não encontrei".
SCORE_MIN = 0.25

# --- Banco ---
TABLE_NAME = "devocionais_chunks"

# --- Conexão / segredos (lidos do ambiente, ver .env) ---
OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY")
# SUPABASE_URL guarda a connection string postgresql:// (conexão direta via psycopg).
SUPABASE_URL = os.environ.get("SUPABASE_URL")
SUPABASE_KEY = os.environ.get("SUPABASE_KEY")  # não usado na conexão direta
