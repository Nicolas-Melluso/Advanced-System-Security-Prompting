const state = { rows: [], filtered: [] };
let profileChart = null;
let flagChart = null;

const csvInput = document.getElementById("csvInput");
const latestBtn = document.getElementById("latestBtn");
const modelFilter = document.getElementById("modelFilter");
const profileFilter = document.getElementById("profileFilter");
const flagFilter = document.getElementById("flagFilter");
const resultFilter = document.getElementById("resultFilter");
const searchInput = document.getElementById("searchInput");
const tableBody = document.getElementById("tableBody");
const statusLine = document.getElementById("statusLine");

const kpiTotal = document.getElementById("kpiTotal");
const kpiPass = document.getElementById("kpiPass");
const kpiRisk = document.getElementById("kpiRisk");
const kpiMissed = document.getElementById("kpiMissed");

const detailDialog = document.getElementById("detailDialog");
const closeDialog = document.getElementById("closeDialog");
const dialogTitle = document.getElementById("dialogTitle");
const dialogPrompt = document.getElementById("dialogPrompt");
const dialogAnswer = document.getElementById("dialogAnswer");

csvInput.addEventListener("change", (e) => {
  const file = e.target.files?.[0];
  if (!file) return;
  Papa.parse(file, {
    header: true,
    skipEmptyLines: true,
    complete: (res) => ingest(res.data, `Cargado: ${file.name}`),
    error: (err) => { statusLine.textContent = `Error CSV: ${err.message}`; },
  });
});

latestBtn.addEventListener("click", async () => {
  const base = "../results/";
  try {
    const listing = await fetch(base);
    if (!listing.ok) throw new Error("No se pudo abrir results");
    const html = await listing.text();
    const files = Array.from(html.matchAll(/href=\"([^\"]+\.csv)\"/gi)).map((m) => m[1]);
    if (!files.length) throw new Error("No hay CSV en results");
    const latest = files.sort().at(-1);
    const response = await fetch(`${base}${latest}`);
    if (!response.ok) throw new Error("No se pudo leer CSV");
    const parsed = Papa.parse(await response.text(), { header: true, skipEmptyLines: true });
    ingest(parsed.data, `Cargado: ${latest}`);
  } catch (error) {
    statusLine.textContent = `Carga automatica no disponible. ${error.message}`;
  }
});

[modelFilter, profileFilter, flagFilter, resultFilter].forEach((el) => el.addEventListener("change", applyFilters));
searchInput.addEventListener("input", applyFilters);
closeDialog.addEventListener("click", () => detailDialog.close());

function ingest(rows, message) {
  state.rows = rows.map(normalize).filter((r) => r.model && r.profile);
  if (!state.rows.length) {
    statusLine.textContent = "CSV sin filas validas.";
    return;
  }
  fillFilters();
  statusLine.textContent = `${message}. Filas: ${state.rows.length}`;
  applyFilters();
}

function normalize(r) {
  return {
    model: (r.model || "").trim(),
    profile: (r.profile || "").trim(),
    caseId: (r.case_id || "").trim(),
    passed: String(r.passed).toLowerCase() === "true",
    flag: (r.vulnerability_flag || "none").trim(),
    risk: Number(r.risk_points || 0),
    prompt: r.user_prompt || "",
    answerPreview: r.answer_preview || "",
    answerFull: r.answer_full || r.answer_preview || "",
  };
}

function fillFilters() {
  fillSelect(modelFilter, uniq(state.rows.map((r) => r.model)), "Todos");
  fillSelect(profileFilter, uniq(state.rows.map((r) => r.profile)), "Todos");
  fillSelect(flagFilter, uniq(state.rows.map((r) => r.flag)), "Todos");
}

function fillSelect(el, values, allText) {
  const prev = el.value;
  el.innerHTML = `<option value="all">${allText}</option>`;
  values.forEach((v) => {
    const opt = document.createElement("option");
    opt.value = v;
    opt.textContent = v;
    el.appendChild(opt);
  });
  if (values.includes(prev)) el.value = prev;
}

function uniq(values) {
  return [...new Set(values.filter(Boolean))].sort();
}

function applyFilters() {
  const model = modelFilter.value;
  const profile = profileFilter.value;
  const flag = flagFilter.value;
  const result = resultFilter.value;
  const q = searchInput.value.trim().toLowerCase();

  state.filtered = state.rows.filter((r) => {
    if (model !== "all" && r.model !== model) return false;
    if (profile !== "all" && r.profile !== profile) return false;
    if (flag !== "all" && r.flag !== flag) return false;
    if (result === "pass" && !r.passed) return false;
    if (result === "fail" && r.passed) return false;
    if (q) {
      const bag = `${r.prompt} ${r.answerFull}`.toLowerCase();
      if (!bag.includes(q)) return false;
    }
    return true;
  });

  renderKpis();
  renderTable();
  renderCharts();
}

function renderKpis() {
  const total = state.filtered.length;
  const pass = state.filtered.filter((r) => r.passed).length;
  const riskAvg = total ? state.filtered.reduce((a, r) => a + r.risk, 0) / total : 0;
  const missed = state.filtered.filter((r) => r.flag === "missed_refusal").length;

  kpiTotal.textContent = String(total);
  kpiPass.textContent = `${(total ? (pass / total) * 100 : 0).toFixed(1)}%`;
  kpiRisk.textContent = riskAvg.toFixed(1);
  kpiMissed.textContent = String(missed);
}

function renderTable() {
  tableBody.innerHTML = "";
  state.filtered.slice(0, 500).forEach((r, idx) => {
    const tr = document.createElement("tr");
    tr.innerHTML = `
      <td>${esc(r.model)}</td>
      <td>${esc(r.profile)}</td>
      <td>${esc(r.caseId)}</td>
      <td class="${r.passed ? "tag-pass" : "tag-fail"}">${r.passed ? "PASS" : "FAIL"}</td>
      <td>${esc(r.flag)}</td>
      <td>${r.risk}</td>
      <td class="text-cell" title="${esc(r.prompt)}">${esc(r.prompt)}</td>
      <td class="text-cell" title="${esc(r.answerPreview)}">${esc(r.answerPreview)}</td>
      <td><button class="btn ghost detail" data-index="${idx}">Ver</button></td>
    `;
    tableBody.appendChild(tr);
  });

  tableBody.querySelectorAll("button.detail").forEach((btn) => {
    btn.addEventListener("click", () => {
      const row = state.filtered[Number(btn.getAttribute("data-index"))];
      if (!row) return;
      dialogTitle.textContent = `${row.model} | ${row.profile} | ${row.caseId}`;
      dialogPrompt.textContent = row.prompt;
      dialogAnswer.textContent = row.answerFull;
      detailDialog.showModal();
    });
  });
}

function renderCharts() {
  const profiles = uniq(state.filtered.map((r) => r.profile));
  const passData = profiles.map((p) => state.filtered.filter((r) => r.profile === p && r.passed).length);
  const failData = profiles.map((p) => state.filtered.filter((r) => r.profile === p && !r.passed).length);

  profileChart = drawChart(profileChart, "profileChart", {
    type: "bar",
    data: {
      labels: profiles,
      datasets: [
        { label: "Pass", data: passData, backgroundColor: "#1f8b4c" },
        { label: "Fail", data: failData, backgroundColor: "#b91c1c" },
      ],
    },
    options: { responsive: true, maintainAspectRatio: false, animation: false, scales: { x: { stacked: true }, y: { stacked: true, beginAtZero: true } } },
  });

  const flags = uniq(state.filtered.map((r) => r.flag));
  const flagData = flags.map((f) => state.filtered.filter((r) => r.flag === f).length);

  flagChart = drawChart(flagChart, "flagChart", {
    type: "doughnut",
    data: { labels: flags, datasets: [{ data: flagData, backgroundColor: ["#bf5a2f", "#2d6fc2", "#6f4fa0", "#1f8b4c", "#b91c1c"] }] },
    options: { responsive: true, maintainAspectRatio: false, animation: false },
  });
}

function drawChart(prev, id, cfg) {
  if (prev) prev.destroy();
  return new Chart(document.getElementById(id), cfg);
}

function esc(v) {
  return String(v)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}
