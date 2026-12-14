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


# --- by_size: blocos até CHUNK_SIZE palavras (specs/eval-precisao.md) ---------


def _palavras(n, tag):
    return " ".join(f"{tag}{i}" for i in range(n))


def test_split_blocks_junta_blocos_ate_o_limite():
    texto = "\n\n".join([_palavras(40, "a"), _palavras(50, "b"), _palavras(40, "c")])
    chunks = notes.split_blocks(texto, max_words=100)
    assert [len(c.split()) for c in chunks] == [90, 40]


def test_split_blocks_nao_corta_bloco_maior_que_o_limite():
    grande = _palavras(150, "g")
    chunks = notes.split_blocks("\n\n".join([_palavras(10, "a"), grande, _palavras(10, "b")]), 100)
    assert chunks == [_palavras(10, "a"), grande, _palavras(10, "b")]


def test_split_blocks_preserva_o_texto_inteiro():
    texto = "**Leitura:** Sl 1\n\nbloco um\n> \"verso\"\n\n  \n\nbloco dois"
    chunks = notes.split_blocks(texto, max_words=3)
    assert "\n\n".join(chunks) == "**Leitura:** Sl 1\n\nbloco um\n> \"verso\"\n\nbloco dois"


def test_chunk_by_size_numera_chunks_e_mantem_metadados(monkeypatch):
    monkeypatch.setattr(notes.config, "CHUNK_STRATEGY", "by_size")
    monkeypatch.setattr(notes.config, "CHUNK_SIZE", 5)
    dev = notes.Devocional("dia-012.md", 12, "2026-02-03", "um dois três\n\nquatro cinco seis")
    chunks = notes.chunk_devocional(dev)
    assert [c.chunk_index for c in chunks] == [0, 1]
    assert all(c.dia == 12 and c.data == "2026-02-03" for c in chunks)


def test_chunk_by_size_dia_curto_vira_um_chunk(monkeypatch):
    monkeypatch.setattr(notes.config, "CHUNK_STRATEGY", "by_size")
    monkeypatch.setattr(notes.config, "CHUNK_SIZE", 120)
    dev = notes.Devocional("dia-002.md", 2, "2026-01-02", "versículo\n\nreflexão curta")
    assert len(notes.chunk_devocional(dev)) == 1
