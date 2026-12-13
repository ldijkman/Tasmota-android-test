// Receives usage numbers from content.js, stores them locally, updates the toolbar badge.
// No network access of its own.

function windows(usage) {
  // Pull every block that has a "utilization" number, e.g. five_hour, seven_day, seven_day_opus.
  const out = [];
  for (const [key, v] of Object.entries(usage || {})) {
    if (v && typeof v === "object" && typeof v.utilization === "number") {
      out.push({ key, pct: v.utilization, resetsAt: v.resets_at || null });
    }
  }
  return out;
}

function colorFor(pct) {
  if (pct >= 90) return "#d93025";
  if (pct >= 70) return "#f29900";
  return "#188038";
}

chrome.runtime.onMessage.addListener((msg) => {
  if (!msg) return;
  if (msg.type === "usage") {
    const w = windows(msg.usage);
    chrome.storage.local.set({ windows: w, at: msg.at, error: null });
    const session = w.find((x) => x.key === "five_hour") || w[0];
    if (session) {
      const pct = Math.round(session.pct);
      chrome.action.setBadgeText({ text: pct + "%" });
      chrome.action.setBadgeBackgroundColor({ color: colorFor(pct) });
      chrome.action.setTitle({ title: `Claude session usage: ${pct}%` });
    } else {
      chrome.action.setBadgeText({ text: "?" });
    }
  } else if (msg.type === "error") {
    chrome.storage.local.set({ error: msg.error, at: msg.at });
    chrome.action.setBadgeText({ text: "!" });
    chrome.action.setBadgeBackgroundColor({ color: "#777" });
    chrome.action.setTitle({ title: "Claude usage: " + msg.error });
  }
});
