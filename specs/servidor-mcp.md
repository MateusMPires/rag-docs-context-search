# Spec: servidor MCP de busca nos devocionais

> Coloque em `specs/servidor-mcp.md`. Siga as regras do `CLAUDE.md`.

## O que é

Um servidor MCP em Python que expõe a busca semântica dos devocionais como uma **tool**. Assim, qualquer cliente MCP (Claude Code, Claude Desktop ou um agente) pode perguntar algo em linguagem natural e receber os trechos mais próximos, com `dia` e `data`.

Ele segue o princípio do projeto: **os dados vêm do sistema e a linguagem vem do LLM.** A tool devolve texto, nunca vetores.

## Dependência

A tool usa a consulta semântica (Fase 2, `specs/consulta-semantica.md`), que já existe: `query.search(pergunta, k)` em `src/query.py`. O servidor MCP **chama essa função** e não repete SQL nem chamadas de embedding. O servidor só renomeia `content` para `trecho` e arredonda o `score`.

**Requisito de ambiente:** o SDK `mcp` exige Python 3.10 ou superior. O `.venv` do projeto usa Python 3.12.

## Escopo

**Dentro:**
- `src/mcp_server.py` com o SDK oficial `mcp[cli]` 2.x, usando `MCPServer` (o antigo `FastMCP`, renomeado na v2).
- Uma tool: `buscar_devocionais`.
- Transporte stdio (local).
- Conexão no Claude Code.
- Uma seção no README.

**Fora (por enquanto):**
- Transporte HTTP e deploy.
- Autenticação.
- Geração da resposta com LLM dentro do servidor (quem gera a resposta é o cliente).
- Escrita ou edição de devocionais.

## A tool

```
buscar_devocionais(pergunta: str, k: int = config.TOP_K) -> list[dict]
```

- **Descrição (docstring):** o cliente lê esse texto para decidir quando chamar a tool. Exemplo: "Busca nos devocionais do Mateus os trechos mais próximos de uma pergunta, pelo sentido e não pela palavra exata. Use quando a pergunta for sobre fé, sentimentos ou temas tratados nos devocionais."
- **Entrada:**
  - `pergunta`: texto não vazio.
  - `k`: de 1 a `config.MCP_K_MAX` (10). O padrão é `config.TOP_K` (3).
- **Saída:** lista ordenada por `score`, do maior para o menor. Cada item tem `dia`, `data`, `trecho` e `score` (arredondado em 3 casas).
- **Trechos fracos:** a tool **não** corta resultados por `SCORE_MIN`. Ela devolve todos os `k` itens com o score, e a descrição avisa o cliente que um score abaixo de `SCORE_MIN` indica relevância fraca. Quem decide o que usar é o cliente.
- **Erros:** mensagem curta e clara para pergunta vazia, `k` fora da faixa, falha no banco ou falha na API de embeddings. Nunca mostrar stack trace, string de conexão ou chave.

## Regras técnicas

- No stdio, **nunca escrever em stdout** (`print`): isso corrompe o protocolo. Use `logging` direcionado para stderr.
- Segredos só via `config.py` / `.env`. Nunca nos logs nem na saída da tool.
- Tipos explícitos (type hints) na tool: o SDK gera o schema de entrada a partir deles.

## Critérios de aceite

1. `python src/mcp_server.py` sobe sem erro e sem escrever em stdout.
2. `mcp dev src/mcp_server.py` (MCP Inspector) lista `buscar_devocionais` com a descrição e o schema (`pergunta`, `k`).
3. No Inspector, "como lidar com a ansiedade?" com `k=3` devolve 3 trechos com `dia`, `data`, `trecho` e `score`, em ordem decrescente de score.
4. Pergunta vazia ou `k=0` / `k=11` devolvem erro claro, sem chamar a API de embeddings.
5. O servidor importa a função de consulta. Não há SQL nem chamada de embedding duplicada em `mcp_server.py`.
6. Testes em `tests/test_mcp_server.py` (pytest), com a consulta mockada: validação de entrada, formato da saída e ordenação.
7. Conectado no Claude Code (`claude mcp add devocionais -- /caminho/absoluto/.venv/bin/python /caminho/absoluto/src/mcp_server.py`, com o `python` do venv: um `python` qualquer roda sem as dependências), uma pergunta sobre um tema dos devocionais faz o Claude chamar a tool e citar `dia`/`data` na resposta.
8. O README ganha a seção "Usando via MCP": o que a tool faz, como rodar, como conectar no Claude Code e um exemplo de pergunta e resposta.

## Ordem de trabalho (blocos de 30 min)

1. **Consulta:** já existe (`query.search`). Bloco pulado; no lugar dele, o venv foi migrado para Python 3.12.
2. **Servidor:** `mcp_server.py` com a tool, validação e logging em stderr. Teste no Inspector (critérios 1 a 5).
3. **Testes e conexão:** pytest com mock (critério 6) e conexão no Claude Code (critério 7).
4. **README:** seção "Usando via MCP" e um print do Claude Code usando a tool (critério 8).

## Como começar

No Claude Code, dentro do repositório:

> Leia `CLAUDE.md`, `specs/consulta-semantica.md` e `specs/servidor-mcp.md`. Proponha o plano do bloco 1 e espere meu ok antes de escrever código.

## Dívida técnica conhecida

- `query.search` faz `k = k or config.TOP_K`, o que transforma `k=0` em 3 sem avisar. O servidor MCP valida o `k` antes de chamar a busca, então não é afetado. A correção ficou fora desta spec porque mexe na busca e exige rodar o eval de novo.
