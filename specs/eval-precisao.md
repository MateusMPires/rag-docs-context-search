# Spec: Eval de precisão (antes de mexer no chunking)

> **Status: aprovado pelo Mateus em 2026-12-10**, com os valores propostos (CA15) e as respostas
> registradas em "Decisões" no fim. Perguntas novas: sugeridas pelo Claude e aprovadas pelo Mateus.

## Critério do dono

> "Existe um número de precisão de base, medido e reportado, e uma recomendação do que fazer
> com o chunking."

**Por quê:** numa pergunta sobre "medo", dias longos que não tratam do tema (162 e 248) empataram
com trechos relevantes. Na reprodução (per_day, k=8), da 2ª à 8ª posição os scores ficam todos
entre 0,511 e 0,550, um empate em 0,04. A hipótese é que o chunk "1 dia = 1 chunk" dilui o embedding
dos dias longos. O recall@3 atual não enxerga esse problema, porque mede se o dia certo aparece,
não quantos dias errados vêm junto.

## Legenda de provas

- **[unit]** `.venv/bin/python -m pytest tests/`: determinístico, sem rede.
- **[eval]** `.venv/bin/python evals/run_eval.py`: precisa do Supabase ativo e de `OPENAI_API_KEY`.
- **[revisão]** conferência humana: o Mateus confere os dados (rótulos, perguntas, regra). Não é automatizável.

## Definições usadas nos critérios

- **Ranking de dias:** a busca em chunks é deduplicada por `dia`. O score do dia é o do melhor chunk dele.
- **R-precision:** R = tamanho de `dias_relevantes` do caso; R-precision = fração dos R primeiros dias
  do ranking que estão em `dias_relevantes`.
- **Margem:** menor score entre os dias relevantes menos o maior score entre os irrelevantes, com todos
  os dias indexados ranqueados. Margem ≤ 0 = "sem separação".
- **Rótulo exaustivo:** só os relevantes são listados. Qualquer dia fora da lista é irrelevante.

## Critérios

**Caminho principal**

- **CA01** [eval] — Golden set com ≥ 10 casos rotulados e confirmados (CA10), índice per_day com os 26 dias
  → `run_eval.py` → imprime `recall@1`, `recall@3`, `R-precision média`, `margem média` e
  `sem separação (margem ≤ 0): n/N`. Por caso, imprime pergunta, R, R-precision, margem e os dias do top-R
  marcados ✓/✗. Sai com código 0.
- **CA02** [eval] — Os números do CA01 ficam registrados em "Linha de base" desta spec, com data,
  `CHUNK_STRATEGY = "per_day"`, nº de casos e a lista de perguntas sem separação.
- **CA03** [eval] — Rodar `run_eval.py` duas vezes seguidas → R-precision média e margem média iguais até a
  2ª casa decimal, mesma contagem de casos sem separação. `devocionais_chunks` continua com 26 linhas:
  a eval não reindexa nada.

**Métricas** (funções puras, sem banco)

- **CA04** [unit] — R-precision com ranking de dias [10, 20, 30, 40]: relevantes {20, 30} → 0,50;
  {10, 20} → 1,00; {40} → 0,00.
- **CA05** [unit] — Margem com scores 10→0,90, 20→0,80, 30→0,70: relevantes {20} → −0,10;
  relevantes {10, 20} → +0,10. Com 10 e 20 empatados em 0,80 e relevantes {20} → 0,00, contado como
  sem separação. Relevantes = todos os dias → margem `n/a`; o caso fica fora da média e aparece listado.
- **CA06** [unit] — Dedup por dia: chunks [(10, 0,90), (10, 0,85), (20, 0,80), (30, 0,70)] → ranking
  [10 (0,90), 20 (0,80), 30 (0,70)], sem dia repetido. Com 1 chunk por dia (per_day), o ranking sai com
  a mesma ordem e os mesmos scores da busca.

**Golden set**

- **CA07** [unit] — Cada linha tem `pergunta` (texto não vazio) e `dias_relevantes` (lista não vazia de
  inteiros, sem repetição). `trecho_esperado` é opcional. Uma linha com `dias_relevantes: []`, com dia
  repetido ou com dia inexistente em `data/notes/` (ex.: `999`) → `run_eval.py` sai com código ≠ 0 e uma
  mensagem com o nº da linha e o problema. Nenhuma métrica é impressa.
- **CA08** [unit] — Nenhum texto de `data/notes/` entra no git além dos 3 `trecho_esperado` que já
  existem ("não andeis ansiosos", "vale da sombra da morte", "disfarçado de rotina"). Os casos novos
  têm só `pergunta` e `dias_relevantes`.
- **CA09** [unit][revisão] — ≥ 10 casos: os 5 atuais, que também ganham `dias_relevantes`, mais 5 a 7
  novos, com perguntas sugeridas pelo Claude e aprovadas pelo Mateus. Em ≥ 3 casos novos, pelo menos um dia relevante tem
  ≥ 300 palavras, para medir também a diluição de dia longo *relevante*.
- **CA10** [revisão] — Rotulagem: o Claude pré-rotula cada caso lendo os 26 dias, e o Mateus confirma
  ou corrige a lista completa de relevantes de cada um. A linha de base (CA01) só roda depois que
  todos os casos estiverem confirmados.
- **CA11** [eval] — `evals/corpus_rotulado.json` lista os 26 dias que existiam na rotulagem.
  Com um dia novo indexado (ex.: 350), a eval ainda imprime as métricas, mas começa com
  `⚠ dias indexados não rotulados: [350]`. Sem dia novo, o aviso não aparece.

**Continuidade**

- **CA12** [eval] — `recall@1` e `recall@3` são calculados como hoje (substring de `trecho_esperado` no
  top-3) sobre os 5 casos originais → 0,80 e 1,00 com per_day, os mesmos valores de antes da mudança.
  O critério da spec de consulta (recall@3 ≥ 0,80) continua valendo.

**Qualidade**

- **CA13** [unit] — `.venv/bin/python -m pytest tests/` passa inteiro, incluindo os testes novos de CA04–CA08.

**Regra de decisão do chunking** (fixada antes de medir)

- **CA14** [revisão] — Antes de rodar a linha de base, esta spec registra a regra da CA15 com valores
  fixados pelo Mateus. Depois que os números saem, a regra não muda.
- **CA15** [eval] *(valores fixados em 2026-12-10)* — Saída da linha de base per_day:
  se a R-precision média for ≥ 0,80 e houver no máximo 1 caso sem separação → o per_day fica e o
  `by_size` nem é testado. Caso contrário, o `by_size` é proposto (sem implementar) e, se for medido
  depois, só é adotado quando, no mesmo golden set: R-precision média sobe ≥ 0,10, com melhora em
  ≥ 3 casos e piora em ≤ 1; casos sem separação não aumentam; e recall@3 ≥ 0,80.

## Mapa de cobertura

| Requisito (proposta aprovada / brief) | Critérios |
|---|---|
| Número de precisão de base, medido e reportado | CA01, CA02, CA03 |
| Rótulos por dia, não por substring | CA06, CA07 |
| Rótulos exaustivos (o resto é irrelevante) | CA10, CA11 |
| R-precision ao lado do recall@3 | CA01, CA04 |
| Margem (pior relevante − melhor irrelevante) | CA01, CA05 |
| Dedup por dia na eval | CA06 |
| 5–7 perguntas novas, sugeridas pelo Claude e aprovadas pelo Mateus | CA09 |
| Pré-rotulagem do Claude + correção do Mateus | CA10 |
| Só números no git, nada de texto pessoal (brief + `.gitignore` das notas) | CA08 |
| Regra de decisão fixada antes de medir | CA14, CA15 |
| Recomendação sobre o chunking | CA15 |
| CLAUDE.md: busca valida com eval, determinístico com teste | CA12, CA13 |

## Decisões (respostas do Mateus, 2026-12-10)

1. Margem 0 conta como "sem separação" (≤ 0).
2. Valores da CA15 confirmados: 0,80 / ≤ 1 caso / +0,10 / ≥ 3 / ≤ 1.
3. `evals/corpus_rotulado.json` (CA11) entra.
4. Quando o `by_size` for medido, o recall@3 migra para o critério por dia (fora do escopo agora).
5. Perguntas novas: o Claude sugere e o Mateus aprova.

## Linha de base

**Oficial.** O Mateus confirmou os rótulos sem alterações em 2026-12-11 (CA10). Medida em 2026-12-10,
`CHUNK_STRATEGY = "per_day"`, 12 casos, 26 dias. Uma nova rodada em 2026-12-11, já com os rótulos
confirmados, deu os mesmos agregados.

| Métrica | Valor |
|---|---|
| recall@1 / recall@3 (5 casos originais) | 0,80 / 1,00, sem mudança |
| R-precision média | 0,61 |
| margem média | −0,038 |
| sem separação (margem ≤ 0) | 11/12 (só "arrepender vs culpa" separa) |

Duas execuções seguidas dão os mesmos agregados. Duas margens de caso variaram ±0,001.

Diagnóstico: o pior dia relevante de cada caso é tipicamente **longo** (mediana de 376 palavras,
contra 275 no corpus). Exemplos: dia 339 em 17º para "ansioso" e dia 33 em 13º para "medo"; nos
dois, o trecho relevante é um parágrafo dentro de um dia com vários assuntos. Os falsos positivos
se dividem entre dias curtos e emocionais (1, 2, 3) e dias longos (99, 160, 166, 249).
Pela CA15 (R-precision < 0,80 e mais de 1 caso sem separação) → propor `by_size` (sem implementar).

### Recomendação de chunking

Proposta de `by_size` **por blocos**: cortar o texto nas linhas em branco (blocos de versículo +
comentário, que já são as unidades de sentido das notas) e juntar blocos pequenos até `CHUNK_SIZE`.
O `CHUNK_OVERLAP` deixa de ser necessário.

- **Ganho esperado:** o parágrafo relevante dentro de um dia longo (339, 33, 325, 335, 162) ganha
  um embedding próprio.
- **Risco principal:** um dia longo passa a ter vários chunks, e cada um é uma chance a mais de
  aparecer em qualquer pergunta. Isso pode aumentar os falsos positivos de dias longos. A CA15
  (melhora em ≥ 3 casos, piora em ≤ 1) existe para pegar esse efeito.
- **Muda junto:**
  - deduplicação por dia em `query.search` (decisão em aberto na spec de consulta);
  - recalibração do `SCORE_MIN`;
  - recall@3 contado por dia (decisão 4);
  - a reindexação precisa apagar chunks órfãos quando um dia passar a ter menos blocos.
- **Não resolve:** os falsos positivos curtos e emocionais (dias 1, 2, 3).

## Experimento by_size (2026-12-11)

Configuração fixada antes de medir: blocos separados por linha em branco, juntados até
`CHUNK_SIZE = 120` palavras, sem overlap. Resultado: 80 chunks para os 26 dias, numa tabela
própria (`devocionais_chunks_by_size`). Mesmos 12 casos e mesmos rótulos.

| Caso | per_day | by_size |
|---|---|---|
| ansioso | 0,50 | 0,75 ↑ |
| paz / futuro | 0,60 | 0,80 ↑ |
| medo | 0,75 | 0,50 ↓ |
| coragem | 0,75 | 0,75 |
| agradeci | 0,50 | 0,25 ↓ |
| pecado | 0,50 | 0,75 ↑ |
| arrepender vs culpa | 1,00 | 1,00 |
| dinheiro | 0,67 | 0,67 |
| Deus me ama | 0,50 | 0,75 ↑ |
| família e casa | 0,33 | 1,00 ↑ |
| chamado | 0,50 | 0,75 ↑ |
| sofrimento | 0,67 | 0,67 |

| Métrica | per_day | by_size | Regra CA15 | Passa? |
|---|---|---|---|---|
| R-precision média | 0,61 | 0,72 (+0,11) | ≥ +0,10 | sim |
| casos que melhoram | — | 6 | ≥ 3 | sim |
| casos que pioram | — | 2 (medo, agradeci) | ≤ 1 | **não** |
| sem separação | 11/12 | 10/12 | não aumenta | sim |
| recall@3 (por dia) | 1,00 | 0,80 | ≥ 0,80 | sim (no limite) |
| recall@1 (por dia) | 0,80 | 0,60 | — | caiu |

**Decisão: o per_day fica** (CA15 reprovada no critério de piora). `CHUNK_STRATEGY` voltou
para `"per_day"`. O código do by_size continua disponível via config, com testes.

Leitura do resultado:
- O ganho é real e veio onde a hipótese previa. Em perguntas cujo dia relevante é longo, o
  parágrafo certo subiu: "família e casa" foi de 0,33 para 1,00, e o dia 339 entrou no top-R
  de "paz".
- As duas pioras são o risco previsto: dias com muitos chunks ganham mais chances de aparecer.
  Em "agradeci", os dias 99 (10 chunks) e 249 entram como falsos positivos. O recall@1 também caiu:
  em "ansioso", o dia 1 desceu para 4º.
