const $ = (selector) => document.querySelector(selector);
const $$ = (selector) => document.querySelectorAll(selector);

let selectedFile = null;

const api = {
  async postJson(url, body) {
    const response = await fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    return response.json();
  },
  analyzeText(text) {
    return this.postJson("/analyze_text", { text });
  },
  async analyzeImage(file) {
    const data = new FormData();
    data.append("file", file);
    const response = await fetch("/analyze_image", { method: "POST", body: data });
    return response.json();
  },
  parseDemo(url) {
    return this.postJson("/parse_demo", { url });
  },
  async history() {
    return (await fetch("/history")).json();
  },
  async clearHistory() {
    return (await fetch("/history", { method: "DELETE" })).json();
  },
};

function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

function setLoading(enabled) {
  $("#loading").style.display = enabled ? "flex" : "none";
}

function showResults(html) {
  $("#results-content").innerHTML = html;
  $("#results").hidden = false;
  $("#results").scrollIntoView({ behavior: "smooth" });
}

function showError(message) {
  showResults(`<div class="error">${escapeHtml(message)}</div>`);
}

function renderList(title, items) {
  if (!items?.length) return "";
  return `
    <div class="block">
      <h3>${escapeHtml(title)}</h3>
      <ul>${items.map((item) => `<li>${escapeHtml(item)}</li>`).join("")}</ul>
    </div>
  `;
}

function renderCompetitorAnalysis(analysis) {
  return [
    Number.isInteger(analysis.design_score) ? `<div class="block"><h3>Оценка дизайна</h3><p><strong>${escapeHtml(analysis.design_score)}/10</strong></p></div>` : "",
    analysis.animation_potential ? `<div class="block"><h3>Потенциал анимации</h3><p>${escapeHtml(analysis.animation_potential)}</p></div>` : "",
    renderList("Сильные стороны", analysis.strengths),
    renderList("Слабые стороны", analysis.weaknesses),
    renderList("Уникальные предложения", analysis.unique_offers),
    renderList("Рекомендации", analysis.recommendations),
    analysis.summary ? `<div class="block"><h3>Резюме</h3><p>${escapeHtml(analysis.summary)}</p></div>` : "",
  ].join("");
}

function renderImageAnalysis(analysis) {
  return [
    analysis.description ? `<div class="block"><h3>Описание изображения</h3><p>${escapeHtml(analysis.description)}</p></div>` : "",
    `<div class="block"><h3>Оценка визуального стиля</h3><p><strong>${escapeHtml(analysis.visual_style_score)}/10</strong></p><p>${escapeHtml(analysis.visual_style_analysis)}</p></div>`,
    Number.isInteger(analysis.design_score) ? `<div class="block"><h3>Оценка дизайна</h3><p><strong>${escapeHtml(analysis.design_score)}/10</strong></p></div>` : "",
    analysis.animation_potential ? `<div class="block"><h3>Потенциал анимации</h3><p>${escapeHtml(analysis.animation_potential)}</p></div>` : "",
    renderList("Маркетинговые инсайты", analysis.marketing_insights),
    renderList("Рекомендации", analysis.recommendations),
  ].join("");
}

async function runWithLoading(action) {
  setLoading(true);
  try {
    await action();
  } catch (error) {
    showError("Ошибка соединения с сервером: " + error.message);
  } finally {
    setLoading(false);
  }
}

$$(".nav").forEach((button) => {
  button.addEventListener("click", async () => {
    $$(".nav").forEach((item) => item.classList.remove("active"));
    $$(".tab").forEach((item) => item.classList.remove("active"));
    button.classList.add("active");
    $(`#${button.dataset.tab}-tab`).classList.add("active");
    $("#results").hidden = true;
    if (button.dataset.tab === "history") await loadHistory();
  });
});

$("#text-btn").addEventListener("click", () => runWithLoading(async () => {
  const text = $("#text-input").value.trim();
  if (text.length < 10) return showError("Введите текст минимум 10 символов.");
  const result = await api.analyzeText(text);
  result.success ? showResults(renderCompetitorAnalysis(result.analysis)) : showError(result.error);
}));

$("#image-input").addEventListener("change", (event) => {
  selectedFile = event.target.files[0] || null;
  if (!selectedFile) return;
  $("#upload-text").textContent = selectedFile.name;
  const url = URL.createObjectURL(selectedFile);
  $("#preview").src = url;
  $("#preview").hidden = false;
});

$("#image-btn").addEventListener("click", () => runWithLoading(async () => {
  if (!selectedFile) return showError("Выберите изображение.");
  const result = await api.analyzeImage(selectedFile);
  result.success ? showResults(renderImageAnalysis(result.analysis)) : showError(result.error);
}));

$("#parse-btn").addEventListener("click", () => runWithLoading(async () => {
  const url = $("#url-input").value.trim();
  if (!url) return showError("Введите URL сайта.");
  const result = await api.parseDemo(url);
  result.success ? showResults(renderCompetitorAnalysis(result.data.analysis)) : showError(result.error);
}));

$("#close-results").addEventListener("click", () => {
  $("#results").hidden = true;
});

async function loadHistory() {
  const data = await api.history();
  if (!data.items?.length) {
    $("#history").innerHTML = `<p>История пуста.</p>`;
    return;
  }
  $("#history").innerHTML = data.items.map((item) => `
    <div class="history-item">
      <div class="history-type">${escapeHtml(item.request_type)}</div>
      <div class="history-summary">${escapeHtml(item.request_summary)}</div>
      <div class="history-time">${new Date(item.timestamp).toLocaleString("ru-RU")}</div>
    </div>
  `).join("");
}

$("#clear-history-btn").addEventListener("click", async () => {
  if (!confirm("Очистить историю?")) return;
  await api.clearHistory();
  await loadHistory();
});
