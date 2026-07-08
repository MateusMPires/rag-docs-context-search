"""Testes do que é determinístico: parse de frontmatter + chunking (CLAUDE.md)."""

import notes


def test_parse_frontmatter_extrai_dia_e_data():
    text = (
        "---\n"
        "dia: 12\n"
        "data: 2026-02-03\n"
        "---\n"
        "**Versículo:** Sl 37:5\n\n"
        "**Reflexão:** entregar o caminho ao Senhor."
    )
    meta, body = notes.parse_frontmatter(text)
    assert meta["dia"] == "12"
    assert meta["data"] == "2026-02-03"
    assert body.startswith("**Versículo:**")
    assert "Reflexão" in body


def test_parse_sem_frontmatter_retorna_corpo_inteiro():
    meta, body = notes.parse_frontmatter("só uma reflexão solta")
    assert meta == {}
    assert body == "só uma reflexão solta"


def test_load_devocional_converte_dia_para_int(tmp_path):
    p = tmp_path / "dia-012.md"
    p.write_text("---\ndia: 12\ndata: 2026-02-03\n---\ncorpo", encoding="utf-8")
    dev = notes.load_devocional(p)
    assert dev.dia == 12
    assert dev.data == "2026-02-03"
    assert dev.note_path == "dia-012.md"
    assert dev.content == "corpo"


def test_chunk_per_day_gera_um_unico_chunk():
    dev = notes.Devocional("dia-012.md", 12, "2026-02-03", "versículo e reflexão")
    chunks = notes.chunk_devocional(dev)
    assert len(chunks) == 1
    assert chunks[0].chunk_index == 0
    assert chunks[0].dia == 12
    assert chunks[0].content == "versículo e reflexão"


def test_chunk_signature_estavel_para_mesma_entrada():
    a = notes.Chunk("dia-012.md", 12, "2026-02-03", 0, "versículo e reflexão")
    b = notes.Chunk("dia-012.md", 12, "2026-02-03", 0, "versículo e reflexão")
    assert notes.chunk_signature(a) == notes.chunk_signature(b)


def test_chunk_signature_muda_quando_content_muda():
    base = notes.Chunk("dia-012.md", 12, "2026-02-03", 0, "reflexão original")
    outro = notes.Chunk("dia-012.md", 12, "2026-02-03", 0, "reflexão EDITADA")
    assert notes.chunk_signature(base) != notes.chunk_signature(outro)


def test_chunk_signature_muda_quando_metadado_muda():
    base = notes.Chunk("dia-012.md", 12, "2026-02-03", 0, "mesmo corpo")
    nova_data = notes.Chunk("dia-012.md", 12, "2026-02-04", 0, "mesmo corpo")
    novo_dia = notes.Chunk("dia-012.md", 13, "2026-02-03", 0, "mesmo corpo")
    assert notes.chunk_signature(base) != notes.chunk_signature(nova_data)
    assert notes.chunk_signature(base) != notes.chunk_signature(novo_dia)
