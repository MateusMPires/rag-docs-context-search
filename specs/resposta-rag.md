# Spec: Resposta RAG + interface

> O QUÊ e o PORQUÊ desta feature — não o COMO. A implementação é livre,
> desde que satisfaça os critérios de aceite abaixo.
> (Template: Propósito → User stories → Critério de aceite → Constraints → Decisões em aberto.)

## Propósito
Dada uma pergunta em linguagem natural, entregar **duas coisas, nesta ordem**: (1) uma
**resposta redigida por um LLM**, fundamentada **só nas minhas devocionais recuperadas**, e
(2) a **lista dos dias sugeridos** (a saída atual da busca). Fecha o RAG de ponta a ponta:
a busca (`consulta-semantica.md`) **encontra** o texto; o LLM **escreve** sobre ele.

Regra inviolável da casa: **dado vem do sistema, linguagem vem do LLM** — o LLM nunca inventa
fatos/números/versículos e **nunca recebe vetores**, só o TEXTO recuperado.

## User stories
- Como usuário, quero digitar uma pergunta numa caixa de texto e receber uma resposta em
  linguagem natural + a lista das devocionais que a embasam, para entender o tema e ir direto
  aos dias certos sem reler tudo.

> A story diz o **desejo e o resultado**. O *como* — servir um frontend, chamar a busca, montar
> prompt, chamar o chat-completion — vive no **Fluxo**, nas **Constraints** e no **Critério de
> aceite**, não aqui.

## Critério de aceite
> Cada critério é testável: vira um teste (determinístico) ou um caso de eval (probabilístico).

- **DADO** uma pergunta enviada pela caixa de texto
  **QUANDO** o backend processa
  **ENTÃO** o fluxo completo roda (embeda → busca no pgvector → LLM sintetiza) e retorna
  **>= 3 sugestões** de devocionais **e** uma resposta em texto não-vazia.

- **DADO** o payload devolvido pela API
  **QUANDO** eu o inspeciono
  **ENTÃO** ele contém `answer` (texto) e `sugestoes` (lista com `dia` + `data` + `content` +
  `score`), e **nenhum vetor** trafega para o LLM nem para o frontend.

- **DADO** a regra "dado vem do sistema, linguagem vem do LLM"
  **QUANDO** o LLM gera a resposta
  **ENTÃO** ele usa **somente** os trechos recuperados como contexto — não inventa
  fatos/números/versículos fora deles.

- **DADO** o golden set em `evals/golden_set.jsonl`
  **QUANDO** eu rodar `python evals/eval_groundedness.py`
  **ENTÃO** a taxa de respostas fiéis (todo fato rastreável a um trecho recuperado, sem
  alucinação) deve ser `>= 0.80` (juiz = LLM).

- **DADO** que a busca alimenta o RAG
  **QUANDO** eu rodar `python evals/run_eval.py`
  **ENTÃO** o `recall@3` continua `>= 0.80` (a nova camada não regride a busca).

- **DADO** uma pergunta sem trecho relevante (score abaixo de `SCORE_MIN`)
  **QUANDO** o LLM responde
  **ENTÃO** ele diz que **não encontrou** nas devocionais, em vez de inventar.

- **DADO** o frontend
  **QUANDO** eu envio a pergunta
  **ENTÃO** vejo primeiro a **resposta em linguagem natural** e, logo abaixo, a **lista** de
  devocionais sugeridas, com um estado de "carregando" enquanto o fluxo roda.

## Fluxo (alto nível, não prescritivo)
1. O frontend envia a pergunta ao backend (`POST /ask`).
2. O backend reusa a busca (`query.search(pergunta, k=TOP_K)`) → trechos (texto + `dia` + `data`
   + score). **Nada de reimplementar a consulta aqui.**
3. Monta o prompt com esses trechos como **único** contexto + a pergunta.
4. Chama o LLM (chat-completion, `LLM_MODEL`) → resposta fundamentada.
5. Retorna `{answer, sugestoes}`; o frontend renderiza a resposta e, abaixo, a lista.

## Constraints / Fora de escopo
- Conversa multi-turno / histórico — fora (MVP: cada pergunta é independente).
- Streaming token-a-token, autenticação, deploy/hospedagem — fora.
- Vetores nunca vão ao LLM nem ao frontend; só TEXTO (herdado das specs anteriores).
- Reranking e filtros por metadados — herdados da consulta, fora daqui.
- O LLM não calcula números nem cria versículos: só reformula/sintetiza o que veio nos trechos.

## Decisões em aberto (resolver em `src/config.py`)
- Já decidido: `LLM_MODEL = "gpt-4o-mini"`. `LLM_TEMPERATURE` / `LLM_MAX_TOKENS` a calibrar.
- `SCORE_MIN`: limiar de score abaixo do qual a resposta vira "não encontrei nas devocionais".
- Threshold do eval de groundedness (proposto `>= 0.80`).
