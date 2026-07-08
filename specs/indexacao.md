# Spec: Indexação

> O QUÊ e o PORQUÊ desta feature — não o COMO. A implementação é livre,
> desde que satisfaça os critérios de aceite abaixo.
> (Template: Propósito → User stories → Critério de aceite → Constraints → Decisões em aberto.)

## Propósito
Transformar minhas devocionais em vetores e guardá-las no pgvector, para que a
busca semântica tenha onde procurar. É a fase
**offline**: roda uma vez (e a cada nova devocional), não responde perguntas.
Cada devocional tem **data, número do dia, versículo(s) e reflexão** — e esses
metadados precisam viajar junto do vetor, para a busca depois trazer **vários dias
diferentes que compartilham o mesmo significado**.

## User stories
- Como usuário, quero adicionar minhas devocionais e tê-las prontas para busca
  por significado, podendo incluir novas a qualquer momento sem perder ou duplicar
  o que já estava lá.

> A story diz o **desejo e o resultado**, não o mecanismo: "rodar um script",
> "virar vetores", "upsert" são *como* o sistema entrega — vivem no **Fluxo** e no
> **Critério de aceite**, não aqui.

## Critério de aceite
> Cada critério é testável: vira um teste (determinístico) ou uma checagem ao rodar.

- **DADO** uma devocional em `data/notes/` com frontmatter (`dia`, `data`) e corpo
  **QUANDO** eu rodar `python src/index.py`
  **ENTÃO** o parser deve extrair `dia` e `data` corretos e o corpo como conteúdo
  (teste determinístico em `tests/`).

- **DADO** `N` devocionais em `data/notes/`
  **QUANDO** eu rodar `python src/index.py`
  **ENTÃO** `SELECT count(*) FROM devocionais_chunks` deve ser igual a `N`
  (estratégia inicial: 1 dia = 1 chunk = 1 vetor).

- **DADO** qualquer vetor gravado
  **QUANDO** eu inspecionar a linha
  **ENTÃO** ela deve ter `content` (texto), `dia`, `data` preenchidos e `embedding`
  com dimensão **1536**, e o texto original deve estar intacto (nunca só o vetor).

- **DADO** que já rodei a indexação uma vez
  **QUANDO** eu rodar `python src/index.py` de novo sem mudar os arquivos
  **ENTÃO** o número de linhas **não** deve aumentar (upsert, não duplica).

- **DADO** que apaguei (ou renomeei) uma devocional em `data/notes/`
  **QUANDO** eu rodar `python src/index.py`
  **ENTÃO** o vetor órfão correspondente deve ser removido do banco — o banco vira
  espelho fiel da pasta, sem trechos de notas que não existem mais.

## Fluxo (alto nível, não prescritivo)
1. Lê os arquivos de `data/notes/` e parseia metadados (`dia`, `data`) + corpo.
2. Quebra cada devocional em chunk(s) — começando com 1 chunk por dia.
3. Embeda cada chunk (API call ao modelo de embedding).
4. Garante o schema (extensão `vector` + tabela) e grava `vetor + texto + dia + data`
   no pgvector, via upsert.
5. Sincroniza: remove do banco os vetores cujos arquivos não existem mais em `data/notes/`.

## Constraints / Fora de escopo
- Responder perguntas / buscar por similaridade — é a spec `consulta-semantica.md`.
- Gerar resposta em linguagem natural com o LLM (RAG completo) — spec posterior.
- O LLM não participa desta fase; vetores vão só para o banco, nunca para um LLM.
- Conexão ao Supabase por *connection string* no `.env` (sem MCP); segredos nunca commitados.
- Índice de similaridade (ivfflat/hnsw) é otimização da fase de consulta, não desta.

## Decisões em aberto (resolver em `src/config.py`)
- Estratégia de chunking: manter 1 dia = 1 chunk, ou fragmentar dias longos
  (versículo/reflexão separados) — decidir pelo `recall@3` das evals.
- Nome/colunas exatas da tabela e como re-indexar só o que mudou (otimização futura).
