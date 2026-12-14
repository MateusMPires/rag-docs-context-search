"""Carregar e parsear as devocionais — parte DETERMINÍSTICA (validada em tests/).

Cada devocional é um .md com frontmatter simples:

    ---
    dia: 12
    data: 2026-02-03
    ---
    **Versículo:** ...

    **Reflexão:** ...

Chunking: "per_day" (1 dia = 1 chunk) ou "by_size" (blocos até CHUNK_SIZE palavras). Ver src/config.py.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from pathlib import Path

import config


@dataclass
class Devocional:
    note_path: str
    dia: int | None
    data: str | None  # 'YYYY-MM-DD' (texto; o banco converte para date)
    content: str


@dataclass
class Chunk:
    note_path: str
    dia: int | None
    data: str | None
    chunk_index: int
    content: str


_FRONTMATTER_RE = re.compile(r"^---\s*\n(.*?)\n---\s*\n?(.*)$", re.DOTALL)


def parse_frontmatter(text: str) -> tuple[dict[str, str], str]:
    """Separa o frontmatter (chave: valor) do corpo. Sem frontmatter, tudo é corpo."""
    m = _FRONTMATTER_RE.match(text)
    if not m:
        return {}, text.strip()
    raw, body = m.group(1), m.group(2)
    meta: dict[str, str] = {}
    for line in raw.splitlines():
        line = line.strip()
        if not line or ":" not in line:
            continue
        key, _, value = line.partition(":")
        meta[key.strip()] = value.strip().strip('"').strip("'")
    return meta, body.strip()


def load_devocional(path: Path) -> Devocional:
    meta, body = parse_frontmatter(path.read_text(encoding="utf-8"))
    dia = int(meta["dia"]) if meta.get("dia") else None
    return Devocional(note_path=path.name, dia=dia, data=meta.get("data"), content=body)


def load_all(notes_dir: Path | None = None) -> list[Devocional]:
    notes_dir = Path(notes_dir or config.NOTES_DIR)
    return [load_devocional(p) for p in sorted(notes_dir.glob("*.md"))]


_BLANK_LINE_RE = re.compile(r"\n\s*\n")


def split_blocks(text: str, max_words: int) -> list[str]:
    """Junta blocos (separados por linha em branco) até max_words palavras por chunk.

    O corte só cai entre blocos: um bloco maior que max_words vira um chunk sozinho.
    """
    blocos = [b.strip() for b in _BLANK_LINE_RE.split(text) if b.strip()]
    chunks: list[str] = []
    atual: list[str] = []
    palavras = 0
    for bloco in blocos:
        n = len(bloco.split())
        if atual and palavras + n > max_words:
            chunks.append("\n\n".join(atual))
            atual, palavras = [], 0
        atual.append(bloco)
        palavras += n
    if atual:
        chunks.append("\n\n".join(atual))
    return chunks


def chunk_devocional(dev: Devocional) -> list[Chunk]:
    """Quebra uma devocional em chunks conforme config.CHUNK_STRATEGY."""
    if config.CHUNK_STRATEGY == "per_day":
        return [Chunk(dev.note_path, dev.dia, dev.data, 0, dev.content)]
    if config.CHUNK_STRATEGY == "by_size":
        return [
            Chunk(dev.note_path, dev.dia, dev.data, i, texto)
            for i, texto in enumerate(split_blocks(dev.content, config.CHUNK_SIZE))
        ]
    raise ValueError(f"Estratégia de chunking desconhecida: {config.CHUNK_STRATEGY!r}")


def chunk_signature(chunk: Chunk) -> str:
    """Hash determinístico de tudo que o upsert reescreve (dia, data, content).

    Serve de "impressão digital" do chunk: a indexação só re-embeda quando a
    assinatura muda. Inclui dia/data (não só o corpo) para que editar apenas o
    frontmatter também re-sincronize a linha — o banco continua espelho fiel.
    """
    canonical = f"{chunk.dia}|{chunk.data}|{chunk.content}"
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()
