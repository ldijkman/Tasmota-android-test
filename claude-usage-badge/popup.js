const NAMES = {
  five_hour: "Current session (5 h)",
  seven_day: "Weekly (all models)",
  seven_day_opus: "Weekly (Opus)",
  seven_day_sonnet: "Weekly (Sonnet)",
};

function nice(key) {
  return NAMES[key] || key.replace(/_/g, " ");
}

function resetText(iso) {
  if (!iso) return "";
  const t = new Date(iso);
  const mins = Math.round((t - Date.now()) / 60000);
  if (isNaN(mins)) return "";
  if (mins <= 0) return "resets now";
  if (mins < 60) return `resets in ${mins} min`;
  if (mins < 48 * 60) return `resets in ${Math.floor(mins / 60)} h ${mins % 60} min`;
  return "resets " + t.toLocaleString([], { weekday: "short", hour: "2-digit", minute: "2-digit" });
}

function color(pct) {
  return pct >= 90 ? "#d93025" : pct >= 70 ? "#f29900" : "#188038";
}

function render({ windows, at, error }) {
  const out = document.getElementById("out");
  out.textContent = "";
  if (error) {
    const p = document.createElement("div");
    p.className = "err";
    p.textContent = "Couldn't read usage: " + error;
    out.appendChild(p);
  }
  for (const w of windows || []) {
    const pct = Math.round(w.pct);
    const row = document.createElement("div");
    row.className = "row";
    row.innerHTML =
      `<div class="label"><span></span><span>${pct}%</span></div>` +
      `<div class="bar"><div class="fill"></div></div>` +
      `<div class="sub"></div>`;
    row.querySelector(".label span").textContent = nice(w.key);
    const fill = row.querySelector(".fill");
    fill.style.width = Math.min(100, Math.max(0, pct)) + "%";
    fill.style.background = color(pct);
    row.querySelector(".sub").textContent = resetText(w.resetsAt);
    out.appendChild(row);
  }
  if (at) {
    const s = document.createElement("div");
    s.className = "sub";
    s.textContent = "Updated " + new Date(at).toLocaleTimeString();
    out.appendChild(s);
  }
  if (!error && !(windows && windows.length)) {
    out.textContent = "Open claude.ai in a tab to load your usage.";
  }
}

chrome.storage.local.get(["windows", "at", "error"], render);
chrome.storage.onChanged.addListener(() =>
  chrome.storage.local.get(["windows", "at", "error"], render)
);

document.getElementById("refresh").addEventListener("click", async () => {
  // Without the "tabs" permission we can't see tab URLs, so we just ping every tab;
  // only claude.ai tabs (where content.js runs) will answer.
  const tabs = await chrome.tabs.query({});
  for (const t of tabs) chrome.tabs.sendMessage(t.id, { type: "refresh-now" }).catch(() => {});
});
