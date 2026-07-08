# Jornada AI Engineer — Mateus

> Documento de handoff. Resume tudo que estudei e o que me propus a construir.
> Levar pro novo projeto e continuar daqui.

---

## Quem sou eu / objetivo

- ~4 anos de experiência em **desenvolvimento iOS mobile** + bacharelado em **Ciência da Computação**.
- Objetivo: virar **AI Engineer** — construir produtos sobre foundation models (RAG, agents, tool use, evals). **Não** é ML research (não preciso treinar modelos do zero nem de matemática pesada).
- Vantagem: já sei fazer software de verdade. Falta só a **camada de IA** sobre o que já sei.

## Meu estilo de estudo (importante respeitar)

- ~3h/dia, focado e autodidata.
- Aprendo **ativo**: pergunto → anoto → aprofundo → **construo um projeto**.
- Vídeo/curso passivo não cola. **Tendo a ficar só na teoria** — preciso me empurrar pra prática, porque o ciclo só fecha quando construo.

---

## Conceitos que já estudei (com resumo)

### Carreira / método
- **Harness Engineering** — em vez de só promptar a IA, construo o "trilho" (testes, specs, convenções, skills, CI) que faz ela trabalhar com confiabilidade. Eu exerço **liderança/arquitetura** sobre a IA.
  - **Risk Tiering** — gastar rigor onde a falha dói (dinheiro, auth). Não é tudo-ou-nada; é dosagem.
  - **Engenharia de Contenção** — limitar o estrago que a IA pode causar (tipos, testes, fronteiras de módulo).
  - **Harness Loop** — IA muda → harness valida (testes/lint/types) → feedback → IA corrige.
  - **Artefatos (em Harness)** — arquivos duráveis que codificam intenção: specs (OpenSpec), Agent Skills, convenções (AGENTS.md/CLAUDE.md), testes. "Specs dizem o quê, Skills dizem como, Convenções dizem o que não fazer, Testes provam que foi feito certo."

### Fundamentos de IA
- **Determinístico vs probabilístico** — LLM é probabilístico: gera uma distribuição sobre o próximo token e sorteia.
- **Generativo vs discriminativo vs gráfico** — generativo *cria* (LLMs, difusão); discriminativo *classifica* (spam, gato/cachorro); nem toda IA é probabilística (árvores, A*, regras).
- **IA ≠ LLM** — LLM é uma família. Existem visão (CNN/ViT), difusão, áudio, recomendação, RL, ML clássico. **A tarefa escolhe o modelo.**
- **Temperatura** — achata/afia a distribuição antes de sortear. Baixa = determinístico (código, extração); alta = diverso. Escala Anthropic é 0.0–1.0. **Modelos de ponta do Claude (Opus 4.7/4.8, Fable 5) removeram temperatura** — steer via prompt + effort.
- **Streaming** — usar quando a saída pode ser longa (evita timeout); desnecessário em respostas curtas. O Claude suporta via `messages.stream()`.

### Embeddings
- Transformar texto/imagem em **vetores** num espaço onde "coisas parecidas ficam perto" (similaridade de cosseno).
- **Dois usos:**
  - **Uso 1 (interno, automático):** todo LLM converte texto em embedding como 1º passo. Não toco nisso.
  - **Uso 2 (aplicação, meu trabalho):** uso um modelo de embedding pra resolver "achar o mais parecido por significado" → é o motor de RAG, busca semântica, recomendação.
- **Estáticos (Word2Vec/GloVe, pré-2017)** vs **contextuais (Transformer)** — antes "banco" tinha 1 vetor fixo; com atenção, o vetor muda conforme a frase.

### Attention & Transformer
- **Atenção** = cada token olha pra todos os outros e **pesa a relevância** de cada um → representação sensível ao contexto. (Função central = relacionamento, não só eficiência.)
- **Transformer** (2017, "Attention Is All You Need") processa a frase **em paralelo** (vs RNN sequencial) e usa atenção pra gerar embeddings contextuais.
- Embeddings **existiam antes** do Transformer; ele revolucionou *como* são calculados (estático → contextual).

### RAG (Retrieval-Augmented Generation)
- **Princípio mestre: "dado vem do sistema, linguagem vem do LLM."** O LLM nunca inventa números/fatos; ele recebe os dados e comunica.
- **O LLM nunca recebe vetores — recebe TEXTO.** Vetores só servem pra *encontrar* o texto certo.
- **Duas fases:**
  - **Indexação (offline, 1x):** documentos → chunking → embeda cada pedaço → guarda vetor + texto no vector DB.
  - **Consulta (por pergunta):** embeda a pergunta → busca por similaridade no vector DB → pega o TEXTO dos pedaços → monta prompt (pergunta + trechos) → manda pro LLM → mostra resposta.
- Tipicamente **2 API calls** na consulta: embedding (da pergunta) + LLM (resposta).
- **RAG (busca semântica) vs SQL:** texto livre / "achar por significado" → embeddings. Dado estruturado e exato (saldo, datas) → SQL/consulta direta. **Nunca deixar o LLM calcular finanças.**

### Tool use / Function calling
- O LLM decide chamar uma função; seu código executa (SQL, API) e devolve o resultado; o LLM redige.
- É como dar ao LLM acesso ao mundo real sem ele inventar.

### Arquitetura de apps de IA
- Padrão poliglota: **React/TS (frontend)** ↔ **Python/FastAPI (backend faz a IA)** ↔ **LLM API + vector DB**.
- Frontend nunca chama o Claude direto (vazaria a API key). Sempre via backend, que guarda as chaves.
- Alternativa: tudo em TS (Next.js + SDK da Anthropic). Python domina ML/dados; TS é forte pra app full-stack.
- **Python é a melhor linguagem pra IA** (ecossistema PyTorch/pandas/HuggingFace, pesquisa publica em Python, SDKs Python-first). TS também é válido pra produtos.

### Recursos do Claude (relacionados aos conceitos)
- **Artefatos (Claude.ai)** ≠ artefatos de Harness. No app = painel lateral com conteúdo gerado autônomo (código, doc, página), editável e versionado. É o LLM como motor generativo. Usar quando o output é um "objeto" pra usar/iterar fora do chat.
- **Projetos** = RAG pronto da Anthropic (subo documentos = base de conhecimento; ele recupera trechos relevantes).
- **Habilidades (Skills)** = Agent Skills (pasta com SKILL.md, carrega sob demanda, progressive disclosure). Posso criar qualquer uma. Usar a skill **`skill-creator`** pra criar do jeito certo. Bibliotecas prontas: github.com/anthropics/skills e github.com/travisvn/awesome-claude-skills.
- **Conectores** = integrações individuais (MCP) a serviços externos (Airtable, Drive...). Exigem autenticar pra acessar dados.
- **Plugins** = pacotes que agrupam skills + conectores + comandos + sub-agents. Conector = tijolo; plugin = casa montada.
- **App vs API (importante):** plugin instalado no claude.ai funciona ali, pra mim. Pra usar no meu site, **re-declaro MCP + skills via API** com minhas credenciais (cofre/vault) — não pego carona na minha conta pessoal. Portável porque MCP e Agent Skills são padrões abertos.

---

## Modelos mentais / insights-chave

1. **"Uma API call pro Claude resolve tudo" é a armadilha nº 1.** IA ≠ LLM. Meu trabalho é orquestrar a peça certa (SQL/embedding/classificador/LLM) pra cada parte.
2. **O LLM é motor de raciocínio e linguagem — não banco, não calculadora, não buscador.** Eu dou as peças que faltam (dados, contexto, ações).
3. **Dado vem do sistema, linguagem vem do LLM.**
4. **Evals separam amador de profissional.** Medir se o sistema de IA está bom é o que paga salário.
5. **Entender os internos me torna power user automaticamente** (ex: "Projetos" do Claude é RAG → organizo melhor os docs).
6. **Teoria sozinha é armadilha pra engenheiro** — dá sensação de competência sem competência. Portfólio = coisa construída. Preciso fechar o ciclo teoria→prática.

---

## Plano de 12 semanas

**Fase 1 — Fundamentos com as mãos (sem.1-3):** API do Claude / streaming / tokens → prompt engineering → structured outputs (JSON).
**Fase 2 — Conceitos centrais (sem.4-7):** embeddings → RAG → tool use → agents (aqui o Claude Code "desmonta").
**Fase 3 — Profissional (sem.8-9):** evals (o diferencial) → engenharia de produção (cache, custo, segurança, prompt injection).
**Fase 4 — Capstone (sem.10-12):** app iOS com IA ponta a ponta + agent + suíte de evals. Repo limpo, README, demo, post no LinkedIn.

**Método por conceito:** Pergunta → Anota → Constrói. Nenhuma semana termina sem código rodando.

**Onde aplicar pro trabalho:** vagas como "AI Engineer", "LLM Engineer", "AI Application/Product Engineer", "Software Engineer, AI". Jogada mais fácil: ser "o cara de IA" no mobile (raro = iOS + IA). Olhar Wellfound, YC Work at a Startup, remoto internacional (USD). Portfólio público > certificado. Começar a aplicar ~semana 8.

---

## 🔨 PROJETO ATUAL — Busca semântica / RAG no pgvector (Supabase)

**Objetivo:** sentir o Uso 2 de embeddings funcionando. Em Python.

### Fase 1 — Indexação (script)
1. Pegar ~30 anotações/textos meus.
2. Quebrar em pedaços (chunking).
3. Embeda cada pedaço (API call ao modelo de embedding).
4. Guardar vetor + texto original no pgvector (Supabase).

### Fase 2 — Consulta
1. Pergunta → vetor (API call embedding).
2. Busca por similaridade no pgvector → trechos mais próximos (texto).
3. Mostrar os trechos. (Depois: plugar o LLM pra fechar o RAG completo.)

**Decisões a tomar:** modelo de embedding (dimensão, custo, suporte a português), tamanho do chunk, quantos resultados trazer, como medir qualidade.

**Stack:** Python. Banco: pgvector no Supabase (já uso) ou Postgres local de brincadeira.

**Começar pequeno:** só a Fase 1 primeiro (script de ~30 linhas), ver os vetores aparecerem no banco, e o conceito grudar.

---

## Próximos temas após o projeto
Prompt engineering a fundo, evals, agents (loop + tool use), MCP no meu próprio backend, multimodal.
