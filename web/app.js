// Frontend da resposta RAG. Pergunta única: envia /ask e mostra
// (1) a resposta em linguagem natural e (2) a lista de devocionais sugeridas.
// Ver specs/resposta-rag.md.

const app = document.getElementById("app");
const hero = document.getElementById("hero");
const composer = document.getElementById("composer");
const input = document.getElementById("pergunta");
const sendBtn = document.getElementById("send");

const results = document.getElementById("results");
const askedQuestion = document.getElementById("askedQuestion");
const loading = document.getElementById("loading");
const answerEl = document.getElementById("answer");
const answerBody = document.getElementById("answerBody");
const suggestions = document.getElementById("suggestions");
const cards = document.getElementById("cards");
const errorEl = document.getElementById("error");

// Textarea que cresce com o conteúdo.
input.addEventListener("input", () => {
  input.style.height = "auto";
  input.style.height = Math.min(input.scrollHeight, 220) + "px";
});

// Enter envia; Shift+Enter quebra linha.
input.addEventListener("keydown", (e) => {
  if (e.key === "Enter" && !e.shiftKey) {
    e.preventDefault();
    composer.requestSubmit();
  }
});

composer.addEventListener("submit", async (e) => {
  e.preventDefault();
  const pergunta = input.value.trim();
  if (!pergunta) return;
  await ask(pergunta);
});

async function ask(pergunta) {
  // Transição pro modo resultado.
  hero.hidden = true;
  app.classList.add("app--active");
  results.hidden = false;
  askedQuestion.textContent = pergunta;

  // Estado de carregando; esconde blocos anteriores.
  setLoading(true);
  answerEl.hidden = true;
  suggestions.hidden = true;
  errorEl.hidden = true;

  try {
    const resp = await fetch("/ask", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ pergunta }),
    });
    if (!resp.ok) throw new Error(`Servidor respondeu ${resp.status}`);
    const data = await resp.json();
    render(data);
  } catch (err) {
    errorEl.textContent =
      "Não consegui completar a busca. Verifique se o servidor está no ar e tente de novo.";
    errorEl.hidden = false;
    console.error(err);
  } finally {
    setLoading(false);
    input.value = "";
    input.style.height = "auto";
  }
}

function render(data) {
  // 1) Resposta em linguagem natural (primeiro).
  answerBody.innerHTML = "";
  const paragrafos = (data.answer || "").split(/\n{2,}/).filter((p) => p.trim());
  for (const p of paragrafos) {
    const el = document.createElement("p");
    el.textContent = p.trim();
    answerBody.appendChild(el);
  }
  answerEl.hidden = false;

  // 2) Lista de devocionais sugeridas (logo abaixo).
  cards.innerHTML = "";
  const sugestoes = data.sugestoes || [];
  for (const s of sugestoes) {
    cards.appendChild(cardEl(s));
  }
  suggestions.hidden = sugestoes.length === 0;
}

function cardEl(s) {
  const li = document.createElement("li");
  li.className = "card";

  const head = document.createElement("div");
  head.className = "card__head";

  const ref = document.createElement("span");
  ref.className = "card__ref";
  ref.textContent = `dia ${s.dia} — ${s.data}`;

  const score = document.createElement("span");
  score.className = "card__score";
  score.textContent = `${(s.score * 100).toFixed(0)}% relevante`;

  head.append(ref, score);

  const text = document.createElement("p");
  text.className = "card__text";
  const limpo = (s.content || "").replace(/\s+/g, " ").trim();
  text.textContent = limpo.length > 240 ? limpo.slice(0, 240) + "…" : limpo;

  li.append(head, text);
  return li;
}

function setLoading(on) {
  loading.hidden = !on;
  sendBtn.disabled = on;
}
