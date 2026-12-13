// Runs only on https://claude.ai pages.
// Asks claude.ai itself for your usage (same request the Settings > Usage page makes)
// and hands the numbers to the extension. Nothing is sent to any other site.

const REFRESH_MS = 2 * 60 * 1000; // every 2 minutes

function orgFromCookie() {
  const m = document.cookie.match(/(?:^|;\s*)lastActiveOrg=([^;]+)/);
  return m ? decodeURIComponent(m[1]) : null;
}

async function getJSON(path) {
  const r = await fetch(path, { credentials: "include" });
  if (!r.ok) throw new Error(path + " -> HTTP " + r.status);
  return r.json();
}

async function findOrgIds() {
  const ids = [];
  const c = orgFromCookie();
  if (c) ids.push(c);
  try {
    const orgs = await getJSON("/api/organizations");
    for (const o of orgs || []) if (o && o.uuid && !ids.includes(o.uuid)) ids.push(o.uuid);
  } catch (e) { /* cookie id may still work */ }
  return ids;
}

async function refresh() {
  try {
    const ids = await findOrgIds();
    let lastErr = "No organization found (are you logged in?)";
    for (const id of ids) {
      try {
        const usage = await getJSON(`/api/organizations/${id}/usage`);
        chrome.runtime.sendMessage({ type: "usage", usage, at: Date.now() });
        return;
      } catch (e) { lastErr = String(e.message || e); }
    }
    chrome.runtime.sendMessage({ type: "error", error: lastErr, at: Date.now() });
  } catch (e) {
    chrome.runtime.sendMessage({ type: "error", error: String(e.message || e), at: Date.now() });
  }
}

refresh();
setInterval(refresh, REFRESH_MS);
document.addEventListener("visibilitychange", () => {
  if (document.visibilityState === "visible") refresh();
});
chrome.runtime.onMessage.addListener((msg) => {
  if (msg && msg.type === "refresh-now") refresh();
});
