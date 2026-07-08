# Context Interpretation — Busca semântica / RAG sobre devocionais

Sistema de **busca semântica** sobre minhas anotações **devocionais**: faço uma
pergunta em linguagem natural e recupero os trechos mais relevantes **por
significado**, não por palavra exata — trazendo **vários dias diferentes que
compartilham o mesmo sentido**. É a base para um RAG (Retrieval-Augmented
Generation) completo.

Projeto de aprendizado da minha [jornada como AI Engineer](AI-Engineer-Journey.md) —
o objetivo é sentir, na prática, embeddings movendo busca semântica de ponta a ponta.

## Por que existe

Busca por palavra-chave falha quando a resposta usa outras palavras. Embeddings
resolvem isso: transformam texto em vetores num espaço onde "coisas parecidas ficam
perto". Perguntar *"como lidar com a ansiedade?"* deve trazer o trecho sobre
*"não andeis ansiosos por coisa alguma"* — mesmo que a pergunta não contenha a
palavra "ansiedade".

Princípio que guia o projeto: **dado vem do sistema, linguagem vem do LLM.** O LLM
nunca recebe vetores — recebe texto. Vetores só servem para *encontrar* o texto certo.

## Como funciona

O sistema tem duas fases:

**1. Indexação (offline — `python src/index.py`)**
1. Carrega as devocionais (`data/notes/`, arquivos `.md` com frontmatter `dia`/`data`).
2. Quebra cada uma em pedaços (chunking — hoje: 1 dia = 1 chunk).
3. Embeda cada pedaço (API call ao modelo de embedding).
4. Guarda vetor + texto + `dia`/`data` no pgvector (Supabase), via upsert.
5. Sincroniza: remove vetores de devocionais que não existem mais na pasta.

**2. Consulta (por pergunta) — a construir**
1. Embeda a pergunta (API call ao modelo de embedding).
2. Busca por similaridade de cosseno no pgvector.
3. Retorna os `k` trechos mais próximos, como texto (com `dia`/`data`), por score.

## Stack

- **Python** — scripts de indexação e consulta.
- **pgvector no Supabase** — banco vetorial (conexão direta via connection string).
- **Modelo de embedding** — OpenAI `text-embedding-3-small` (1536 dims).

## Estrutura

```
.
├── CLAUDE.md                      # convenções do projeto (regras permanentes)
├── specs/
│   ├── indexacao.md               # spec da indexação (o quê + critério de aceite)
│   └── consulta-semantica.md      # spec da consulta
├── src/
│   ├── config.py                  # parâmetros (modelo, chunk, top_k, tabela) + segredos do .env
│   ├── notes.py                   # ler .md, parsear frontmatter, chunking
│   ├── db.py                      # conexão pgvector, schema, upsert, sync
│   └── index.py                   # script da indexação (Fase 1)
├── data/notes/                    # as devocionais a indexar (.md)
├── tests/                         # testes do determinístico (parsing/chunking)
└── evals/                         # golden set + medição de qualidade (a construir)
```

## Como medir qualidade (evals)

A busca é probabilística, então a qualidade se mede com um **golden set**: um conjunto
de perguntas com o trecho que *deveria* aparecer. O eval roda as perguntas pela consulta
e calcula, por exemplo, recall@3 (com que frequência o trecho certo aparece no top-3).
É o que transforma "achismo" em número — e o número guia cada ajuste de parâmetro.

## Status

🚧 Em construção. **Fase 1 (Indexação) concluída.** Fase atual: consulta (Fase 2).

- [x] Convenções (`CLAUDE.md`) e specs (indexação + consulta)
- [x] Parâmetros decididos (`text-embedding-3-small`/1536, chunk = 1 dia, `k=3`)
- [x] Indexação: devocionais → chunks → vetores no pgvector (com sync)
- [ ] Consulta: pergunta → trechos mais relevantes (`src/query.py`)
- [ ] Suíte de evals (golden set + recall@k)
- [ ] RAG completo (plugar o LLM para redigir a resposta final)
