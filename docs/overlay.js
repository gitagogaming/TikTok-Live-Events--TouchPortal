(() => {
  const params = new URLSearchParams(window.location.search);
  const hideSet = new Set((params.get("hide") || "").split(",").map((s) => s.trim().toLowerCase()).filter(Boolean));
  const customBackend = (params.get("backend") || localStorage.getItem("tiktoklive_backend_url") || "").replace(/\/+$/, "");

  const statsBar = document.getElementById("statsBar");
  const alertPopup = document.getElementById("alertPopup");
  const alertKind = document.getElementById("alertKind");
  const alertText = document.getElementById("alertText");
  const topStrip = document.getElementById("topStrip");
  const chatOverlay = document.getElementById("chatOverlay");

  if (hideSet.has("stats")) statsBar.classList.add("hidden");
  if (hideSet.has("top")) topStrip.classList.add("hidden");
  if (hideSet.has("chat")) chatOverlay.classList.add("hidden");

  let apiBase = customBackend || ".";
  let lastSeenEventKey = "";
  let alertTimer = null;
  let refreshTimer = null;

  function escapeHtml(text) {
    const div = document.createElement("div");
    div.textContent = text == null ? "" : String(text);
    return div.innerHTML;
  }

  function showAlert(kind, text) {
    if (hideSet.has("alerts")) return;
    alertKind.textContent = kind;
    alertText.textContent = text;
    alertPopup.classList.remove("hidden");
    clearTimeout(alertTimer);
    alertTimer = setTimeout(() => alertPopup.classList.add("hidden"), 4500);
  }

  function renderSnapshot(snap) {
    document.getElementById("ovViewers").textContent = snap.metrics?.viewers ?? "0";
    document.getElementById("ovLikes").textContent = snap.metrics?.likes ?? "0";
    document.getElementById("ovDiamonds").textContent = snap.metrics?.totalDiamonds ?? "0";

    if (!hideSet.has("top")) {
      const top = (snap.topViewers || []).slice(0, 3);
      if (top.length > 0) {
        topStrip.classList.remove("hidden");
        topStrip.innerHTML = top
          .map((v) => `<span class="top-chip">#${escapeHtml(v.rank)} ${escapeHtml(v.name)} (${escapeHtml(v.coinsGiven)})</span>`)
          .join("");
      } else {
        topStrip.classList.add("hidden");
      }
    }

    if (!hideSet.has("chat")) {
      chatOverlay.innerHTML = (snap.messages || [])
        .map((m) => {
          const av = m.avatar
            ? `<img class="chat-avatar" src="data:image/jpeg;base64,${escapeHtml(m.avatar)}" alt="" />`
            : "";
          return `
          <div class="chat-bubble">
            ${av}
            <div><span class="chat-author">${escapeHtml(m.username)}:</span><span class="chat-text">${escapeHtml(m.message)}</span></div>
          </div>`;
        })
        .join("");
    }

    const latestEv = (snap.events || [])[0];
    if (latestEv) {
      const key = `${latestEv.time}|${latestEv.kind}|${latestEv.user}|${latestEv.summary}`;
      if (key !== lastSeenEventKey) {
        lastSeenEventKey = key;
        if (latestEv.kind !== "newComment") {
          showAlert(latestEv.kind.replace(/^new/, ""), `${latestEv.user} ${latestEv.summary}`.trim());
        }
      }
    }
  }

  function scheduleRefresh() {
    if (refreshTimer) return;
    refreshTimer = setTimeout(async () => {
      refreshTimer = null;
      try {
        const resp = await fetch(`${apiBase}/api/status`, { cache: "no-store" });
        if (resp.ok) renderSnapshot(await resp.json());
      } catch {
        // Ignore transient network errors
      }
    }, 100);
  }

  async function init() {
    let connected = false;
    for (const candidate of [apiBase, "."]) {
      try {
        const r = await fetch(`${candidate}/api/health`, { cache: "no-store" });
        if (r.ok && (await r.json()).ok) {
          apiBase = candidate;
          connected = true;
          break;
        }
      } catch {
        // try next
      }
    }

    if (!connected) {
      if (params.get("demo") === "1") {
        renderSnapshot({
          metrics: { viewers: "128", likes: "3450", totalDiamonds: "45" },
          topViewers: [{ rank: 1, name: "ZeynepTR", coinsGiven: "1450" }],
          messages: [{ username: "AyseLive", message: "OBS Overlay aktif!" }],
          events: [{ time: "00:00:00", kind: "newGift", user: "ZeynepTR", summary: "5x Rose" }],
        });
      }
      return;
    }

    const st = await fetch(`${apiBase}/api/status`, { cache: "no-store" });
    if (st.ok) renderSnapshot(await st.json());

    if (typeof EventSource !== "undefined") {
      const es = new EventSource(`${apiBase}/api/events`);
      es.onmessage = (ev) => {
        try {
          const payload = JSON.parse(ev.data);
          if (payload.type === "snapshot") {
            renderSnapshot(payload.snapshot);
          } else if (payload.type === "state" || payload.type === "event") {
            scheduleRefresh();
          }
        } catch {
          // ignore
        }
      };
    }
  }

  init();
})();
