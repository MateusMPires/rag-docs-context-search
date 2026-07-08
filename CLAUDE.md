# CLAUDE.md — Convenções do projeto

> As regras permanentes da casa. Valem pra TODA tarefa, independente da feature.
> (Specs dizem o quê; isto diz como me comportar e o que nunca fazer.)

## O que é este projeto
Sistema de busca semântica / RAG sobre minhas anotações de devocionais.
Objetivo de aprendizado: sentir o "Uso 2" de embeddings funcionando de ponta a ponta.

## Stack
- Python.
- Banco vetorial: pgvector no Supabase.
- Modelo de Embedding da OpenAI.
- Todos os parâmetros (modelo de embedding, chunk size, top_k) vivem em `src/config.py`.

## Regras invioláveis
- O LLM NUNCA calcula números nem inventa fatos. **Dado vem do sistema, linguagem vem do LLM.**
- NUNCA passe vetores pro LLM. Vetores só servem pra ENCONTRAR texto; o LLM só recebe TEXTO.
- Parâmetros (modelo, chunk size, top_k) só em `src/config.py`. Nunca hardcode no meio do código.
- Chaves/segredos só em `.env`. Nunca commitar `.env`.

## Workflow / Harness Loop
- Mudou algo na busca semântica? Rode `python evals/run_eval.py` antes de afirmar que funciona.
- Toda spec só está 'pronta' quando todos os critérios de aceite dela passam (teste ou eval). Não declare concluído sem rodar.
- A busca é probabilística — valide qualidade com EVALS (golden set), não com testes unitários.
- O que é determinístico (chunking, parsing) valida com testes em `tests/`.

## Estilo
- Começar pequeno e ver funcionar antes de generalizar. Nada de over-engineering.
- Código legível e direto; comentar só o não-óbvio.

## Specs
- Antes de mexer em INDEXAÇÃO, leia specs/indexacao.md.
- Antes de mexer em BUSCA/CONSULTA, leia specs/consulta-semantica.md.
- Não declare uma feature pronta sem checar os critérios de aceite da spec dela.
