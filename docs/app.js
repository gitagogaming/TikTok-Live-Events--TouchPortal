(() => {
  const STORAGE_KEY = "tiktoklive_backend_url";
  let isLiveBackend = false;
  let apiBase = ".";
  let catalogData = null;
  let eventSource = null;
  let statusRefreshTimer = null;

  const localDemoState = {
    status: "Demo Mode",
    username: "@demo_streamer",
    lastError: "",
    metrics: {
      viewers: "0",
      likes: "0",
      followers: "0",
      shareUrl: "",
      totalDiamonds: "0",
      commentsPerMin: "0",
      likesPerMin: "0",
    },
    goals: {
      diamonds: { current: 0, target: 1000, progress: 0 },
      followers: { current: 0, target: 5000, progress: 0 },
      likes: { current: 0, target: 10000, progress: 0 },
    },
    leaderboard: { topGifters: [], topChatters: [] },
    messages: [],
    topViewers: [],
    events: [],
  };

  let latestSnapshot = localDemoState;
  let lastAudioEventKey = "";
  let audioCtx = null;

  const els = {
    versionBadge: document.getElementById("pluginVersionBadge"),
    modeBadge: document.getElementById("modeBadge"),
    connectionBadge: document.getElementById("connectionBadge"),
    staticNotice: document.getElementById("staticNotice"),
    errorBanner: document.getElementById("errorBanner"),
    backendForm: document.getElementById("backendForm"),
    backendUrlInput: document.getElementById("backendUrlInput"),
    clearBackendBtn: document.getElementById("clearBackendBtn"),
    connectForm: document.getElementById("connectForm"),
    usernameInput: document.getElementById("usernameInput"),
    disconnectBtn: document.getElementById("disconnectBtn"),
    demoBtn: document.getElementById("demoBtn"),
    clearSessionBtn: document.getElementById("clearSessionBtn"),
    overlayLink: document.getElementById("overlayLink"),
    exportJsonBtn: document.getElementById("exportJsonBtn"),
    exportCsvBtn: document.getElementById("exportCsvBtn"),
    shareUrlLink: document.getElementById("shareUrlLink"),
    metricViewers: document.getElementById("metricViewers"),
    metricLikes: document.getElementById("metricLikes"),
    metricFollowers: document.getElementById("metricFollowers"),
    metricDiamonds: document.getElementById("metricDiamonds"),
    metricCpm: document.getElementById("metricCpm"),
    metricLpm: document.getElementById("metricLpm"),
    metricChannel: document.getElementById("metricChannel"),
    chatList: document.getElementById("chatList"),
    topViewersList: document.getElementById("topViewersList"),
    goalDiamondsText: document.getElementById("goalDiamondsText"),
    goalDiamondsBar: document.getElementById("goalDiamondsBar"),
    goalFollowersText: document.getElementById("goalFollowersText"),
    goalFollowersBar: document.getElementById("goalFollowersBar"),
    goalLikesText: document.getElementById("goalLikesText"),
    goalLikesBar: document.getElementById("goalLikesBar"),
    goalsForm: document.getElementById("goalsForm"),
    goalDiamondsInput: document.getElementById("goalDiamondsInput"),
    goalFollowersInput: document.getElementById("goalFollowersInput"),
    goalLikesInput: document.getElementById("goalLikesInput"),
    ttsEnabledChk: document.getElementById("ttsEnabledChk"),
    ttsCmdOnlyChk: document.getElementById("ttsCmdOnlyChk"),
    soundEnabledChk: document.getElementById("soundEnabledChk"),
    audioVolumeRange: document.getElementById("audioVolumeRange"),
    topGiftersList: document.getElementById("topGiftersList"),
    topChattersList: document.getElementById("topChattersList"),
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

  function apiUrl(path) {
    const cleanBase = apiBase.replace(/\/+$/, "");
    return `${cleanBase}${path}`;
  }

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

  function playAlertTone(kind) {
    if (!els.soundEnabledChk?.checked) return;
    try {
      const AudioCtx = window.AudioContext || window.webkitAudioContext;
      if (!AudioCtx) return;
      if (!audioCtx) audioCtx = new AudioCtx();
      if (audioCtx.state === "suspended") audioCtx.resume();
      const osc = audioCtx.createOscillator();
      const gain = audioCtx.createGain();
      const vol = Number(els.audioVolumeRange?.value || 0.6) * 0.22;
      osc.type = kind === "bigGift" ? "triangle" : "sine";
      osc.frequency.setValueAtTime(kind === "bigGift" ? 880 : kind === "newFollower" ? 660 : 520, audioCtx.currentTime);
      osc.frequency.exponentialRampToValueAtTime(kind === "bigGift" ? 1320 : 780, audioCtx.currentTime + 0.18);
      gain.gain.setValueAtTime(vol, audioCtx.currentTime);
      gain.gain.exponentialRampToValueAtTime(0.001, audioCtx.currentTime + 0.25);
      osc.connect(gain);
      gain.connect(audioCtx.destination);
      osc.start();
      osc.stop(audioCtx.currentTime + 0.26);
    } catch {
      // Ignore Web Audio restrictions
    }
  }

  function speakText(text) {
    if (!text || typeof window.speechSynthesis === "undefined") return;
    try {
      const utt = new SpeechSynthesisUtterance(text);
      utt.lang = "tr-TR";
      utt.volume = Number(els.audioVolumeRange?.value || 0.6);
      window.speechSynthesis.speak(utt);
    } catch {
      // Ignore TTS failures
    }
  }

  function handleAudioForEvents(events) {
    const latest = events && events[0];
    if (!latest) return;
    const key = `${latest.time}|${latest.kind}|${latest.user}|${latest.summary}`;
    if (key === lastAudioEventKey) return;
    lastAudioEventKey = key;

    if (["newFollower", "newGift", "bigGift", "micBattleStart", "newEnvelope"].includes(latest.kind)) {
      playAlertTone(latest.kind);
    }

    if (els.ttsEnabledChk?.checked) {
      const cmdOnly = Boolean(els.ttsCmdOnlyChk?.checked);
      if (latest.kind === "chatCommand" && latest.summary.toLowerCase().startsWith("!tts ")) {
        speakText(`${latest.user || "İzleyici"} diyor ki: ${latest.summary.slice(5)}`);
      } else if (!cmdOnly && (latest.kind === "newComment" || latest.kind === "newQuestion")) {
        speakText(`${latest.user || "İzleyici"}: ${latest.summary}`);
      }
    }
  }

  function renderGoals(goals) {
    if (!goals) return;
    const pairs = [
      ["diamonds", els.goalDiamondsText, els.goalDiamondsBar, els.goalDiamondsInput],
      ["followers", els.goalFollowersText, els.goalFollowersBar, els.goalFollowersInput],
      ["likes", els.goalLikesText, els.goalLikesBar, els.goalLikesInput],
    ];
    pairs.forEach(([key, textEl, barEl, inputEl]) => {
      const g = goals[key];
      if (!g) return;
      textEl.textContent = `${g.current} / ${g.target} (%${g.progress})`;
      barEl.style.width = `${Math.min(100, Math.max(0, Number(g.progress || 0)))}%`;
      if (document.activeElement !== inputEl && !inputEl.dataset.edited) {
        inputEl.value = g.target;
      }
    });
  }

  function renderLeaderboard(lb) {
    const gifters = lb?.topGifters || [];
    const chatters = lb?.topChatters || [];

    els.topGiftersList.innerHTML =
      gifters.length > 0
        ? gifters
            .map(
              (g, i) => `
          <li class="top-item">
            <span><strong>#${i + 1}</strong> ${escapeHtml(g.name)}</span>
            <span class="badge">${escapeHtml(g.diamonds)} 💎</span>
          </li>`
            )
            .join("")
        : '<li class="empty-state">Hediye bekleniyor...</li>';

    els.topChattersList.innerHTML =
      chatters.length > 0
        ? chatters
            .map(
              (c, i) => `
          <li class="top-item">
            <span><strong>#${i + 1}</strong> ${escapeHtml(c.name)}</span>
            <span class="badge">${escapeHtml(c.messages)} mesaj</span>
          </li>`
            )
            .join("")
        : '<li class="empty-state">Mesaj bekleniyor...</li>';
  }

  function renderSnapshot(snap) {
    latestSnapshot = snap;
    updateStatusBadge(snap.status);
    els.metricViewers.textContent = snap.metrics?.viewers ?? "0";
    els.metricLikes.textContent = snap.metrics?.likes ?? "0";
    els.metricFollowers.textContent = snap.metrics?.followers ?? "0";
    els.metricDiamonds.textContent = snap.metrics?.totalDiamonds ?? "0";
    els.metricCpm.textContent = snap.metrics?.commentsPerMin ?? "0";
    els.metricLpm.textContent = snap.metrics?.likesPerMin ?? "0";
    els.metricChannel.textContent = snap.username || "—";
    renderGoals(snap.goals);
    renderLeaderboard(snap.leaderboard);
    handleAudioForEvents(snap.events);

    if (snap.lastError) {
      els.errorBanner.textContent = `Son bağlantı bilgisi: ${snap.lastError}`;
      els.errorBanner.classList.remove("hidden");
    } else {
      els.errorBanner.classList.add("hidden");
    }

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
        .map((m) => {
          const avatarHtml = m.avatar
            ? `<img class="chat-avatar" src="data:image/jpeg;base64,${escapeHtml(m.avatar)}" alt="" />`
            : "";
          return `
        <li class="chat-item">
          <div class="chat-left">
            ${avatarHtml}
            <div>
              <div class="chat-user">${escapeHtml(m.username || "Kullanıcı")}</div>
              <div class="chat-msg">${escapeHtml(m.message || "")}</div>
            </div>
          </div>
          <span class="meta">Slot ${escapeHtml(m.slot)}</span>
        </li>`;
        })
        .join("");
    } else {
      els.chatList.innerHTML =
        '<li class="empty-state">Henüz mesaj yok. Bağlanın veya Demo Olay Gönder\'e basın.</li>';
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
    } else {
      els.topViewersList.innerHTML = '<li class="empty-state">Top izleyici verisi bekleniyor...</li>';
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
    } else {
      els.eventCounter.textContent = "0 olay";
      els.eventFeed.innerHTML =
        '<li class="empty-state">Takip, beğeni, hediye, soru ve savaş olayları burada akacak.</li>';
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
    localDemoState.metrics.totalDiamonds = String(Number(localDemoState.metrics.totalDiamonds) + 3);
    localDemoState.metrics.commentsPerMin = String(Number(localDemoState.metrics.commentsPerMin) + 1);
    localDemoState.metrics.likesPerMin = String(Number(localDemoState.metrics.likesPerMin) + 15);
    const dCur = Number(localDemoState.metrics.totalDiamonds);
    const fCur = Number(localDemoState.metrics.followers);
    const lCur = Number(localDemoState.metrics.likes);
    localDemoState.goals.diamonds.current = dCur;
    localDemoState.goals.diamonds.progress = Math.min(100, Math.floor((dCur / localDemoState.goals.diamonds.target) * 100));
    localDemoState.goals.followers.current = fCur;
    localDemoState.goals.followers.progress = Math.min(100, Math.floor((fCur / localDemoState.goals.followers.target) * 100));
    localDemoState.goals.likes.current = lCur;
    localDemoState.goals.likes.progress = Math.min(100, Math.floor((lCur / localDemoState.goals.likes.target) * 100));
    localDemoState.leaderboard.topGifters = [{ name: user, diamonds: dCur }];
    localDemoState.leaderboard.topChatters = [{ name: user, messages: localDemoState.messages.length }];

    localDemoState.messages.push({ slot: 0, username: user, message: comment, avatar: "" });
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
    const endpoint = isLiveBackend ? apiUrl("/api/catalog") : "./data/plugin-catalog.json";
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

  function scheduleStatusRefresh() {
    if (statusRefreshTimer) return;
    statusRefreshTimer = setTimeout(async () => {
      statusRefreshTimer = null;
      try {
        const resp = await fetch(apiUrl("/api/status"), { cache: "no-store" });
        if (resp.ok) renderSnapshot(await resp.json());
      } catch {
        // Ignore transient network errors
      }
    }, 100);
  }

  function startSSE() {
    if (!isLiveBackend || typeof EventSource === "undefined") return;
    if (eventSource) eventSource.close();
    eventSource = new EventSource(apiUrl("/api/events"));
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

  async function tryConnectBackend(candidateBase) {
    const clean = (candidateBase || ".").replace(/\/+$/, "");
    try {
      const resp = await fetch(`${clean}/api/health`, { cache: "no-store" });
      if (resp.ok) {
        const data = await resp.json();
        if (data.ok) {
          apiBase = clean;
          isLiveBackend = true;
          els.modeBadge.textContent = clean === "." ? "Canlı Python Sunucusu" : "Uzak Python Sunucusu";
          els.modeBadge.className = "pill pill-live";
          if (clean === ".") {
            els.staticNotice.classList.add("hidden");
            els.overlayLink.href = "./overlay.html";
          } else {
            els.staticNotice.classList.remove("hidden");
            els.clearBackendBtn.classList.remove("hidden");
            els.overlayLink.href = `./overlay.html?backend=${encodeURIComponent(clean)}`;
          }
          const st = await fetch(apiUrl("/api/status"), { cache: "no-store" });
          if (st.ok) renderSnapshot(await st.json());
          startSSE();
          return true;
        }
      }
    } catch {
      // Static fallback
    }
    return false;
  }

  async function detectBackend() {
    if (await tryConnectBackend(".")) return;

    const saved = localStorage.getItem(STORAGE_KEY) || "";
    if (saved) {
      els.backendUrlInput.value = saved;
      if (await tryConnectBackend(saved)) return;
    }

    isLiveBackend = false;
    apiBase = ".";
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

  // Remote backend URL connector
  els.backendForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    const url = els.backendUrlInput.value.trim().replace(/\/+$/, "");
    if (!url) {
      showToast("Geçerli bir sunucu URL'si girin.");
      return;
    }
    const ok = await tryConnectBackend(url);
    if (ok) {
      localStorage.setItem(STORAGE_KEY, url);
      showToast("Canlı Python sunucusuna bağlanıldı!");
    } else {
      showToast("Sunucuya ulaşılamadı. CORS/HTTPS ayarlarını kontrol edin.");
    }
  });

  els.clearBackendBtn.addEventListener("click", () => {
    localStorage.removeItem(STORAGE_KEY);
    if (eventSource) eventSource.close();
    isLiveBackend = false;
    apiBase = ".";
    els.backendUrlInput.value = "";
    els.clearBackendBtn.classList.add("hidden");
    els.modeBadge.textContent = "GitHub Pages / Statik Mod";
    els.modeBadge.className = "pill pill-warn";
    updateStatusBadge("Static Preview");
    showToast("Uzak sunucu bağlantısı sıfırlandı.");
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
    try {
      const resp = await fetch(apiUrl("/api/connect"), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ username }),
      });
      const data = await resp.json().catch(() => ({}));
      if (resp.ok && data.snapshot) {
        renderSnapshot(data.snapshot);
        showToast(`${username} kanalına bağlanılıyor...`);
      } else {
        showToast(data.error || "Bağlantı başlatılamadı.");
      }
    } catch {
      showToast("Sunucuya bağlanırken ağ hatası oluştu.");
    }
  });

  els.disconnectBtn.addEventListener("click", async () => {
    if (!isLiveBackend) {
      updateStatusBadge("Disconnected");
      showToast("Demo bağlantısı durduruldu.");
      return;
    }
    try {
      const resp = await fetch(apiUrl("/api/disconnect"), { method: "POST" });
      const data = await resp.json().catch(() => ({}));
      if (resp.ok && data.snapshot) {
        renderSnapshot(data.snapshot);
        showToast("Bağlantı kesildi.");
      } else {
        showToast(data.error || "Bağlantı kesilemedi.");
      }
    } catch {
      showToast("Sunucuyla iletişim kurulamadı.");
    }
  });

  els.demoBtn.addEventListener("click", async () => {
    if (!isLiveBackend) {
      runBrowserDemoBurst();
      showToast("Demo olaylar üretildi.");
      return;
    }
    try {
      const resp = await fetch(apiUrl("/api/demo"), { method: "POST" });
      const data = await resp.json().catch(() => ({}));
      if (resp.ok && data.snapshot) {
        renderSnapshot(data.snapshot);
        showToast("Python sunucusu üzerinden demo olaylar gönderildi.");
      } else {
        showToast(data.error || "Demo olay gönderilemedi.");
      }
    } catch {
      showToast("Sunucuyla iletişim kurulamadı.");
    }
  });

  els.clearSessionBtn.addEventListener("click", async () => {
    if (!isLiveBackend) {
      localDemoState.messages = [];
      localDemoState.topViewers = [];
      localDemoState.events = [];
      localDemoState.lastError = "";
      localDemoState.metrics = {
        viewers: "0",
        likes: "0",
        followers: "0",
        shareUrl: "",
        totalDiamonds: "0",
        commentsPerMin: "0",
        likesPerMin: "0",
      };
      localDemoState.goals.diamonds.current = 0;
      localDemoState.goals.diamonds.progress = 0;
      localDemoState.goals.followers.current = 0;
      localDemoState.goals.followers.progress = 0;
      localDemoState.goals.likes.current = 0;
      localDemoState.goals.likes.progress = 0;
      localDemoState.leaderboard = { topGifters: [], topChatters: [] };
      renderSnapshot(localDemoState);
      showToast("Demo oturumu temizlendi.");
      return;
    }
    try {
      const resp = await fetch(apiUrl("/api/clear"), { method: "POST" });
      const data = await resp.json().catch(() => ({}));
      if (resp.ok && data.snapshot) {
        renderSnapshot(data.snapshot);
        showToast("Oturum verileri temizlendi.");
      } else {
        showToast(data.error || "Oturum temizlenemedi.");
      }
    } catch {
      showToast("Sunucuyla iletişim kurulamadı.");
    }
  });

  [els.goalDiamondsInput, els.goalFollowersInput, els.goalLikesInput].forEach((inp) => {
    inp.addEventListener("input", () => {
      inp.dataset.edited = "1";
    });
  });

  els.goalsForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    const payload = {
      diamonds: Math.max(1, Number(els.goalDiamondsInput.value || 1000)),
      followers: Math.max(1, Number(els.goalFollowersInput.value || 5000)),
      likes: Math.max(1, Number(els.goalLikesInput.value || 10000)),
    };
    if (!isLiveBackend) {
      localDemoState.goals.diamonds.target = payload.diamonds;
      localDemoState.goals.diamonds.progress = Math.min(100, Math.floor((localDemoState.goals.diamonds.current / payload.diamonds) * 100));
      localDemoState.goals.followers.target = payload.followers;
      localDemoState.goals.followers.progress = Math.min(100, Math.floor((localDemoState.goals.followers.current / payload.followers) * 100));
      localDemoState.goals.likes.target = payload.likes;
      localDemoState.goals.likes.progress = Math.min(100, Math.floor((localDemoState.goals.likes.current / payload.likes) * 100));
      renderSnapshot(localDemoState);
      showToast("Demo hedefleri güncellendi.");
      return;
    }
    try {
      const resp = await fetch(apiUrl("/api/goals"), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const data = await resp.json().catch(() => ({}));
      if (resp.ok && data.snapshot) {
        [els.goalDiamondsInput, els.goalFollowersInput, els.goalLikesInput].forEach((i) => delete i.dataset.edited);
        renderSnapshot(data.snapshot);
        showToast("Yayın hedefleri güncellendi.");
      } else {
        showToast(data.error || "Hedefler güncellenemedi.");
      }
    } catch {
      showToast("Sunucuyla iletişim kurulamadı.");
    }
  });

  function downloadBlob(filename, content, mimeType) {
    const blob = new Blob([content], { type: mimeType });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  }

  els.exportJsonBtn.addEventListener("click", () => {
    if (isLiveBackend) {
      window.open(apiUrl("/api/export.json"), "_blank");
      return;
    }
    downloadBlob(
      "tiktok-live-events.json",
      JSON.stringify(latestSnapshot, null, 2),
      "application/json;charset=utf-8"
    );
    showToast("JSON dışa aktarıldı.");
  });

  els.exportCsvBtn.addEventListener("click", () => {
    if (isLiveBackend) {
      window.open(apiUrl("/api/export.csv"), "_blank");
      return;
    }
    const rows = [["time", "kind", "user", "summary"]];
    (latestSnapshot.events || []).forEach((ev) => {
      rows.push([ev.time || "", ev.kind || "", ev.user || "", ev.summary || ""]);
    });
    const csvContent = rows
      .map((r) => r.map((v) => `"${String(v).replace(/"/g, '""')}"`).join(","))
      .join("\n");
    downloadBlob("tiktok-live-events.csv", csvContent, "text/csv;charset=utf-8");
    showToast("CSV dışa aktarıldı.");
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
