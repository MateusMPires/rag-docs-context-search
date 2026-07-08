# Spec: Consulta semântica

> O QUÊ e o PORQUÊ desta feature — não o COMO. A implementação é livre,
> desde que satisfaça os critérios de aceite abaixo.
> (Template: Propósito → User stories → Critério de aceite → Constraints → Decisões em aberto.)

## Propósito
Dada uma pergunta em linguagem natural, retornar os trechos das minhas
**devocionais** mais relevantes **por significado** (não por palavra exata), trazendo
**vários dias diferentes que compartilham o mesmo sentido**. Busca por palavra-chave
falha quando a reflexão usa outras palavras; embeddings resolvem isso.

## User stories
- Como usuário, quero perguntar sobre um tema (ex: ansiedade, medo, gratidão) e ver
  os trechos das minhas devocionais mais ligados àquilo, de dias diferentes, para
  reencontrar o que já refleti sem lembrar as palavras exatas que usei.

> A story diz o **desejo e o resultado**. O *como* — embedar a pergunta, similaridade
> de cosseno, "retornar só texto nunca vetores" — vive no **Fluxo**, nas **Constraints**
> e no **Critério de aceite**, não aqui.

## Critério de aceite
> Cada critério é testável: vira um teste (determinístico) ou um caso de eval (probabilístico).

- **DADO** a pergunta "estou preocupado e sem paz com o futuro"
  **QUANDO** eu consultar com `k=3`
  **ENTÃO** o trecho do dia sobre "não andeis ansiosos" deve estar no resultado
  (mesmo a pergunta não tendo a palavra "ansiedade").

- **DADO** a pergunta "sinto pavor de atravessar um momento difícil"
  **QUANDO** eu consultar com `k=3`
  **ENTÃO** o trecho do dia sobre "o vale da sombra da morte / não temerei" deve estar
  no resultado.

- **DADO** a pergunta "como confiar em Deus no dia a dia?"
  **QUANDO** eu consultar com `k=3`
  **ENTÃO** o resultado deve conter trechos de **dias diferentes** (não tudo do mesmo dia).

- **DADO** qualquer pergunta
  **QUANDO** a consulta retornar
  **ENTÃO** cada item deve conter texto + `dia` + `data` + score, ordenados por score
  desc, e NENHUM vetor.

- **DADO** o golden set em `evals/golden_set.jsonl`
  **QUANDO** eu rodar `python evals/run_eval.py`
  **ENTÃO** o recall@3 deve ser `>= 0.80`.

## Fluxo (alto nível, não prescritivo)
1. Embeda a pergunta (1 API call ao modelo de embedding).
2. Busca por similaridade de cosseno no pgvector.
3. Recupera o TEXTO dos trechos mais próximos (com `dia` e `data`) e retorna.

## Constraints / Fora de escopo
- Gerar a resposta final com o LLM (RAG completo) — é uma spec posterior.
- Reranking, filtros por metadados, multi-idioma avançado.
- A relevância usa similaridade de cosseno no espaço de embeddings.

## Decisões em aberto (resolver em `src/config.py`)
- Já decidido: modelo `text-embedding-3-small` (1536), chunk = 1 dia (`CHUNK_STRATEGY`),
  `k = TOP_K = 3`.
- Em aberto: usar um score mínimo (cortar trechos pouco relevantes)? Deduplicar por dia
  quando, no futuro, um dia virar vários chunks?
