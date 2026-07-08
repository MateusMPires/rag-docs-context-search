"""Backend web da resposta RAG (ver specs/resposta-rag.md).

Expõe POST /ask {pergunta} -> {answer, sugestoes} e serve o frontend estático em `web/`.
Rodar: python src/api.py   (sobe uvicorn em http://127.0.0.1:8000)
"""

from __future__ import annotations

import sys
from pathlib import Path

# Convenção do projeto: módulos de src/ se importam por nome puro (import config, etc.).
sys.path.insert(0, str(Path(__file__).resolve().parent))

from fastapi import FastAPI  # noqa: E402
from fastapi.staticfiles import StaticFiles  # noqa: E402
from pydantic import BaseModel  # noqa: E402

import config  # noqa: E402
import rag  # noqa: E402

WEB_DIR = config.ROOT / "web"

app = FastAPI(title="Devocionais — Resposta RAG")


class AskRequest(BaseModel):
    pergunta: str


@app.post("/ask")
def ask(req: AskRequest) -> dict:
    """Roda o fluxo RAG completo e devolve resposta em texto + lista de sugestões."""
    return rag.answer(req.pergunta)


# Serve o frontend (index.html na raiz). Montado por último para não capturar /ask.
app.mount("/", StaticFiles(directory=str(WEB_DIR), html=True), name="web")


def main() -> None:
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8000)


if __name__ == "__main__":
    main()
