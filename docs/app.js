(() => {
  const PLUGIN_ID = "gitago.TikTokLive";
  let isLiveBackend = false;
  let catalogData = null;
  let eventSource = null;

  const localDemoState = {
    status: "Demo Mode",
    username: "@demo_streamer",
    metrics: { viewers: "0", likes: "0", followers: "0", shareUrl: "" },
    messages: [],
    topViewers: [],
    events: [],
  };

  const els = {
    versionBadge: document.getElementById("pluginVersionBadge"),
    modeBadge: document.getElementById("modeBadge"),
    connectionBadge: document.getElementById("connectionBadge"),
    staticNotice: document.getElementById("staticNotice"),
    connectForm: document.getElementById("connectForm"),
    usernameInput: document.getElementById("usernameInput"),
    disconnectBtn: document.getElementById("disconnectBtn"),
    demoBtn: document.getElementById("demoBtn"),
    shareUrlLink: document.getElementById("shareUrlLink"),
    metricViewers: document.getElementById("metricViewers"),
    metricLikes: document.getElementById("metricLikes"),
    metricFollowers: document.getElementById("metricFollowers"),
    metricChannel: document.getElementById("metricChannel"),
    chatList: document.getElementById("chatList"),
    topViewersList: document.getElementById("topViewersList"),
    eventFeed: document.getElementById("eventFeed"),
    eventCounter: document.getElementById("eventCounter"),
    statCategories: document.getElementById("statCategories"),
    statEvents: document.getElementById("statEvents"),
    statStates: document.getElementById("statStates"),
    statActions: document.getElementById("statActions"),
    catalogSearch: document.getElementById("catalogSearch"),
    categoryFilter: document.getElementById("categoryFilter"),
    catalogContainer: document.getElementById("catalogContainer"),
    releasesContainer: document.getElementById("releasesContainer"),
    toast: document.getElementById("toast"),
  };

  function showToast(msg) {
    els.toast.textContent = msg;
    els.toast.classList.remove("hidden");
    clearTimeout(showToast._timer);
    showToast._timer = setTimeout(() => els.toast.classList.add("hidden"), 2200);
  }

  function escapeHtml(text) {
    const div = document.createElement("div");
    div.textContent = text == null ? "" : String(text);
    return div.innerHTML;
  }

  function updateStatusBadge(status) {
    const val = status || "Disconnected";
    els.connectionBadge.textContent = val;
    els.connectionBadge.className = "pill";
    if (val === "Connected" || val === "Demo Mode") {
      els.connectionBadge.classList.add("pill-live");
    } else if (val.includes("Connecting") || val.includes("Retrying")) {
      els.connectionBadge.classList.add("pill-warn");
    } else {
      els.connectionBadge.classList.add("pill-offline");
    }
  }

  function renderSnapshot(snap) {
    updateStatusBadge(snap.status);
    els.metricViewers.textContent = snap.metrics?.viewers ?? "0";
    els.metricLikes.textContent = snap.metrics?.likes ?? "0";
    els.metricFollowers.textContent = snap.metrics?.followers ?? "0";
    els.metricChannel.textContent = snap.username || "—";

    if (snap.username && document.activeElement !== els.usernameInput && !els.usernameInput.value) {
      els.usernameInput.value = snap.username;
    }

    const shareUrl = snap.metrics?.shareUrl;
    if (shareUrl) {
      els.shareUrlLink.href = shareUrl;
      els.shareUrlLink.classList.remove("hidden");
    } else {
      els.shareUrlLink.classList.add("hidden");
    }

    if (snap.messages && snap.messages.length > 0) {
      els.chatList.innerHTML = snap.messages
        .map(
          (m) => `
        <li class="chat-item">
          <div>
            <div class="chat-user">${escapeHtml(m.username || "Kullanıcı")}</div>
            <div class="chat-msg">${escapeHtml(m.message || "")}</div>
          </div>
          <span class="meta">Slot ${escapeHtml(m.slot)}</span>
        </li>`
        )
        .join("");
    }

    if (snap.topViewers && snap.topViewers.length > 0) {
      els.topViewersList.innerHTML = snap.topViewers
        .map(
          (v) => `
        <li class="top-item">
          <span><strong>#${escapeHtml(v.rank)}</strong> ${escapeHtml(v.name || "Anonim")}</span>
          <span class="badge">${escapeHtml(v.coinsGiven || "0")} coin</span>
        </li>`
        )
        .join("");
    }

    if (snap.events && snap.events.length > 0) {
      els.eventCounter.textContent = `${snap.events.length} olay`;
      els.eventFeed.innerHTML = snap.events
        .map(
          (ev) => `
        <li class="event-item">
          <div>
            <span class="badge">${escapeHtml(ev.kind)}</span>
            <strong>${escapeHtml(ev.user || "")}</strong>
            <span>${escapeHtml(ev.summary || "")}</span>
          </div>
          <span class="meta">${escapeHtml(ev.time || "")}</span>
        </li>`
        )
        .join("");
    }
  }

  function runBrowserDemoBurst() {
    const names = ["AyseLive", "MertGaming", "ZeynepTR", "KaanTech"];
    const gifts = ["Rose", "TikTok", "GG"];
    const comments = [
      "Yayın harika görünüyor!",
      "TouchPortal + Web paneli senkron!",
      "Selamlar herkese 👋",
    ];
    const now = new Date().toLocaleTimeString("tr-TR", { hour12: false });
    const user = names[Math.floor(Math.random() * names.length)];
    const comment = comments[Math.floor(Math.random() * comments.length)];
    const gift = gifts[Math.floor(Math.random() * gifts.length)];

    localDemoState.metrics.viewers = String(100 + Math.floor(Math.random() * 140));
    localDemoState.metrics.likes = String(Number(localDemoState.metrics.likes) + 15);
    localDemoState.metrics.followers = String(4520 + Math.floor(Math.random() * 25));

    localDemoState.messages.push({ slot: 0, username: user, message: comment });
    if (localDemoState.messages.length > 5) localDemoState.messages.shift();
    localDemoState.messages.forEach((m, idx) => { m.slot = idx + 1; });

    localDemoState.topViewers = [
      { rank: 1, name: "ZeynepTR", coinsGiven: "1450" },
      { rank: 2, name: "AyseLive", coinsGiven: "620" },
      { rank: 3, name: "MertGaming", coinsGiven: "210" },
    ];

    localDemoState.events.unshift(
      { kind: "newGift", user, summary: `3x ${gift}`, time: now },
      { kind: "newComment", user, summary: comment, time: now }
    );
    localDemoState.events = localDemoState.events.slice(0, 30);
    renderSnapshot(localDemoState);
  }

  function renderCatalog() {
    if (!catalogData) return;
    const query = (els.catalogSearch.value || "").trim().toLowerCase();
    const selectedCat = els.categoryFilter.value;

    const filtered = catalogData.categories.filter((cat) => {
      if (selectedCat !== "all" && cat.id !== selectedCat) return false;
      if (!query) return true;
      const inCat = cat.name.toLowerCase().includes(query) || cat.id.toLowerCase().includes(query);
      const inItems = [...(cat.states || []), ...(cat.events || []), ...(cat.actions || [])].some(
        (item) =>
          (item.id || "").toLowerCase().includes(query) ||
          (item.desc || item.name || "").toLowerCase().includes(query)
      );
      return inCat || inItems;
    });

    els.catalogContainer.innerHTML = filtered
      .map((cat) => {
        const states = (cat.states || []).filter(
          (s) => !query || s.id.toLowerCase().includes(query) || (s.desc || "").toLowerCase().includes(query)
        );
        const events = (cat.events || []).filter(
          (e) => !query || e.id.toLowerCase().includes(query) || (e.name || "").toLowerCase().includes(query)
        );
        const rows = [
          ...events.map((e) => ({ id: e.id, label: `Event: ${e.name}`, copyText: e.id })),
          ...states.map((s) => ({ id: s.id, label: s.desc, copyText: `\${value:${s.id}}` })),
        ];
        return `
        <article class="card cat-card">
          <h3>${escapeHtml(cat.name)}</h3>
          <span class="cat-id">${escapeHtml(cat.id)}</span>
          <div class="state-list">
            ${
              rows.length > 0
                ? rows
                    .map(
                      (r) => `
                  <div class="state-row">
                    <div>
                      <div>${escapeHtml(r.label)}</div>
                      <code>${escapeHtml(r.id)}</code>
                    </div>
                    <button class="copy-btn" data-copy="${escapeHtml(r.copyText)}">Kopyala</button>
                  </div>`
                    )
                    .join("")
                : '<span class="empty-state">Eşleşen öğe yok</span>'
            }
          </div>
        </article>`;
      })
      .join("");
  }

  async function loadCatalog() {
    const endpoint = isLiveBackend ? "./api/catalog" : "./data/plugin-catalog.json";
    const resp = await fetch(endpoint);
    if (!resp.ok) return;
    catalogData = await resp.json();

    els.versionBadge.textContent = `v${catalogData.plugin.version}`;
    els.statCategories.textContent = catalogData.stats.categoriesCount;
    els.statEvents.textContent = catalogData.stats.eventsCount;
    els.statStates.textContent = catalogData.stats.statesCount;
    els.statActions.textContent = catalogData.stats.actionsCount;

    els.categoryFilter.innerHTML =
      '<option value="all">Tüm Kategoriler</option>' +
      catalogData.categories
        .map((c) => `<option value="${escapeHtml(c.id)}">${escapeHtml(c.name)}</option>`)
        .join("");

    renderCatalog();
    loadReleases(catalogData.plugin.githubUser, catalogData.plugin.githubRepo);
  }

  async function loadReleases(owner, repo) {
    try {
      const resp = await fetch(`https://api.github.com/repos/${owner}/${repo}/releases?per_page=5`);
      if (!resp.ok) throw new Error("Release bulunamadı");
      const releases = await resp.json();
      if (!Array.isArray(releases) || releases.length === 0) {
        els.releasesContainer.innerHTML = `
          <div class="info-item">
            <h3>Henüz yayınlanmış Release yok</h3>
            <p>Repo üzerinde bir release yayınladığınızda <code>build.yml</code> Windows, macOS ve Linux <code>.tpp</code> dosyalarını otomatik olarak buraya ekler.</p>
          </div>`;
        return;
      }
      els.releasesContainer.innerHTML = releases
        .map(
          (rel) => `
        <div class="info-item">
          <h3><a href="${escapeHtml(rel.html_url)}" target="_blank" rel="noopener noreferrer">${escapeHtml(rel.tag_name || rel.name)}</a></h3>
          <p>${escapeHtml(rel.body || "TouchPortal eklenti paketi")}</p>
        </div>`
        )
        .join("");
    } catch {
      els.releasesContainer.innerHTML = `
        <div class="info-item">
          <h3>GitHub Releases</h3>
          <p>Sürümler şu anda yüklenemedi. Repo: <code>${escapeHtml(owner)}/${escapeHtml(repo)}</code></p>
        </div>`;
    }
  }

  let statusRefreshTimer = null;

  function scheduleStatusRefresh() {
    if (statusRefreshTimer) return;
    statusRefreshTimer = setTimeout(async () => {
      statusRefreshTimer = null;
      try {
        const resp = await fetch("./api/status", { cache: "no-store" });
        if (resp.ok) renderSnapshot(await resp.json());
      } catch {
        // Ignore transient network errors
      }
    }, 100);
  }

  function startSSE() {
    if (!isLiveBackend || typeof EventSource === "undefined") return;
    if (eventSource) eventSource.close();
    eventSource = new EventSource("./api/events");
    eventSource.onmessage = (ev) => {
      try {
        const payload = JSON.parse(ev.data);
        if (payload.type === "snapshot") {
          renderSnapshot(payload.snapshot);
        } else if (payload.type === "state" || payload.type === "event") {
          scheduleStatusRefresh();
        }
      } catch {
        // Ignore malformed SSE frame
      }
    };
  }

  async function detectBackend() {
    try {
      const resp = await fetch("./api/health", { cache: "no-store" });
      if (resp.ok) {
        const data = await resp.json();
        if (data.ok) {
          isLiveBackend = true;
          els.modeBadge.textContent = "Canlı Python Sunucusu";
          els.modeBadge.className = "pill pill-live";
          els.staticNotice.classList.add("hidden");
          const st = await fetch("./api/status");
          if (st.ok) renderSnapshot(await st.json());
          startSSE();
          return;
        }
      }
    } catch {
      // Static GitHub Pages fallback
    }
    isLiveBackend = false;
    els.modeBadge.textContent = "GitHub Pages / Statik Mod";
    els.modeBadge.className = "pill pill-warn";
    els.staticNotice.classList.remove("hidden");
    updateStatusBadge("Static Preview");
  }

  // Tabs
  document.querySelectorAll(".tab-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".tab-btn").forEach((b) => b.classList.remove("active"));
      document.querySelectorAll(".tab-panel").forEach((p) => p.classList.remove("active"));
      btn.classList.add("active");
      document.getElementById(`tab-${btn.dataset.tab}`).classList.add("active");
    });
  });

  // Connect / Disconnect / Demo
  els.connectForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    const username = els.usernameInput.value.trim();
    if (!username) {
      showToast("Lütfen bir TikTok kullanıcı adı girin.");
      return;
    }
    if (!isLiveBackend) {
      localDemoState.username = username;
      showToast("Statik modda Demo Simülasyonu başlatıldı.");
      runBrowserDemoBurst();
      return;
    }
    const resp = await fetch("./api/connect", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ username }),
    });
    if (resp.ok) {
      const data = await resp.json();
      renderSnapshot(data.snapshot);
      showToast(`${username} kanalına bağlanılıyor...`);
    }
  });

  els.disconnectBtn.addEventListener("click", async () => {
    if (!isLiveBackend) {
      updateStatusBadge("Disconnected");
      showToast("Demo bağlantısı durduruldu.");
      return;
    }
    const resp = await fetch("./api/disconnect", { method: "POST" });
    if (resp.ok) {
      const data = await resp.json();
      renderSnapshot(data.snapshot);
      showToast("Bağlantı kesildi.");
    }
  });

  els.demoBtn.addEventListener("click", async () => {
    if (!isLiveBackend) {
      runBrowserDemoBurst();
      showToast("Demo olaylar üretildi.");
      return;
    }
    const resp = await fetch("./api/demo", { method: "POST" });
    if (resp.ok) {
      const data = await resp.json();
      renderSnapshot(data.snapshot);
      showToast("Python sunucusu üzerinden demo olaylar gönderildi.");
    }
  });

  els.catalogSearch.addEventListener("input", renderCatalog);
  els.categoryFilter.addEventListener("change", renderCatalog);

  els.catalogContainer.addEventListener("click", async (e) => {
    const btn = e.target.closest(".copy-btn");
    if (!btn) return;
    const text = btn.getAttribute("data-copy");
    try {
      await navigator.clipboard.writeText(text);
      showToast(`Kopyalandı: ${text}`);
    } catch {
      showToast(text);
    }
  });

  (async () => {
    await detectBackend();
    await loadCatalog();
  })();
})();
