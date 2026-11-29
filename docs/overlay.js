(() => {
  const params = new URLSearchParams(window.location.search);
  const hideSet = new Set((params.get("hide") || "").split(",").map((s) => s.trim().toLowerCase()).filter(Boolean));
  const customBackend = (params.get("backend") || localStorage.getItem("tiktoklive_backend_url") || "").replace(/\/+$/, "");
  const ttsEnabled = params.get("tts") === "1";
  const soundEnabled = params.get("sound") === "1";
  const overlayLang = (params.get("lang") || "tr").toLowerCase() === "en" ? "en-US" : "tr-TR";
  const rawScale = Number.parseFloat(params.get("scale") || "1");
  const scale = Number.isFinite(rawScale) ? Math.min(2.0, Math.max(0.5, rawScale)) : 1;
  const theme = (params.get("theme") || "dark").toLowerCase();
  if (theme === "neon" || theme === "minimal") {
    document.body.classList.add(`theme-${theme}`);
  }
  const overlayRoot = document.querySelector(".overlay-root");
  if (overlayRoot && scale !== 1) {
    overlayRoot.style.zoom = String(scale);
  }

  const statsBar = document.getElementById("statsBar");
  const goalBarBox = document.getElementById("goalBarBox");
  const ovGoalText = document.getElementById("ovGoalText");
  const ovGoalFill = document.getElementById("ovGoalFill");
  const pollCard = document.getElementById("pollCard");
  const pinnedCard = document.getElementById("pinnedCard");
  const ovPinnedUser = document.getElementById("ovPinnedUser");
  const ovPinnedText = document.getElementById("ovPinnedText");
  const alertPopup = document.getElementById("alertPopup");
  const alertKind = document.getElementById("alertKind");
  const alertText = document.getElementById("alertText");
  const topStrip = document.getElementById("topStrip");
  const chatOverlay = document.getElementById("chatOverlay");

  if (hideSet.has("stats")) statsBar.classList.add("hidden");
  if (hideSet.has("goals")) goalBarBox.classList.add("hidden");
  if (hideSet.has("poll")) pollCard.classList.add("hidden");
  if (hideSet.has("pinned")) pinnedCard.classList.add("hidden");
  if (hideSet.has("top") && hideSet.has("leaderboard")) topStrip.classList.add("hidden");
  if (hideSet.has("chat")) chatOverlay.classList.add("hidden");

  let apiBase = customBackend || ".";
  let lastSeenEventKey = "";
  let lastGiftAlertSeq = 0;
  let alertTimer = null;
  let refreshTimer = null;
  let audioCtx = null;

  function escapeHtml(text) {
    const div = document.createElement("div");
    div.textContent = text == null ? "" : String(text);
    return div.innerHTML;
  }

  function playPresetOrAudio(preset, customAudio) {
    if (!soundEnabled) return;
    if (customAudio) {
      try {
        const a = new Audio(customAudio);
        a.volume = 0.7;
        a.play().catch(() => {});
        return;
      } catch {
        // fallback to synth
      }
    }
    try {
      const AudioCtx = window.AudioContext || window.webkitAudioContext;
      if (!AudioCtx) return;
      if (!audioCtx) audioCtx = new AudioCtx();
      const now = audioCtx.currentTime;
      const playTone = (freq, startOffset, dur, type = "sine") => {
        const osc = audioCtx.createOscillator();
        const gain = audioCtx.createGain();
        osc.type = type;
        osc.frequency.setValueAtTime(freq, now + startOffset);
        gain.gain.setValueAtTime(0.16, now + startOffset);
        gain.gain.exponentialRampToValueAtTime(0.001, now + startOffset + dur);
        osc.connect(gain);
        gain.connect(audioCtx.destination);
        osc.start(now + startOffset);
        osc.stop(now + startOffset + dur);
      };
      if (preset === "fanfare") {
        playTone(523, 0, 0.14, "triangle");
        playTone(659, 0.12, 0.14, "triangle");
        playTone(784, 0.24, 0.28, "triangle");
      } else if (preset === "laser") {
        const osc = audioCtx.createOscillator();
        const gain = audioCtx.createGain();
        osc.type = "sawtooth";
        osc.frequency.setValueAtTime(1200, now);
        osc.frequency.exponentialRampToValueAtTime(220, now + 0.25);
        gain.gain.setValueAtTime(0.14, now);
        gain.gain.exponentialRampToValueAtTime(0.001, now + 0.26);
        osc.connect(gain);
        gain.connect(audioCtx.destination);
        osc.start(now);
        osc.stop(now + 0.27);
      } else if (preset === "coin") {
        playTone(988, 0, 0.09, "square");
        playTone(1319, 0.08, 0.2, "square");
      } else {
        playTone(660, 0, 0.15, "sine");
        playTone(880, 0.12, 0.2, "sine");
      }
    } catch {
      // ignore
    }
  }

  function playBeep(isVip) {
    playPresetOrAudio(isVip ? "fanfare" : "chime", "");
  }

  function speak(text) {
    if (!ttsEnabled || !text || typeof window.speechSynthesis === "undefined") return;
    try {
      const utt = new SpeechSynthesisUtterance(text);
      utt.lang = overlayLang;
      window.speechSynthesis.speak(utt);
    } catch {
      // ignore
    }
  }

  function showAlert(kind, text, isVip = false) {
    if (hideSet.has("alerts")) return;
    alertKind.textContent = kind;
    alertText.textContent = text;
    alertPopup.classList.toggle("vip", isVip);
    alertPopup.classList.remove("hidden");
    playBeep(isVip);
    clearTimeout(alertTimer);
    alertTimer = setTimeout(() => alertPopup.classList.add("hidden"), isVip ? 6500 : 4500);
  }

  function renderSnapshot(snap) {
    document.getElementById("ovViewers").textContent = snap.metrics?.viewers ?? "0";
    document.getElementById("ovLikes").textContent = snap.metrics?.likes ?? "0";
    document.getElementById("ovDiamonds").textContent = snap.metrics?.totalDiamonds ?? "0";

    if (!hideSet.has("goals") && snap.goals?.diamonds) {
      const d = snap.goals.diamonds;
      ovGoalText.textContent = `${d.current} / ${d.target} (%${d.progress})`;
      ovGoalFill.style.width = `${Math.min(100, Math.max(0, Number(d.progress || 0)))}%`;
    }

    if (!hideSet.has("poll")) {
      if (snap.poll && snap.poll.active) {
        pollCard.classList.remove("hidden");
        document.getElementById("ovPollQuestion").textContent = snap.poll.question || "Anket";
        document.getElementById("ovPollTotal").textContent = `${snap.poll.totalVotes || 0} oy`;
        document.getElementById("ovPollOpt1").textContent = `!1 ${snap.poll.option1 || "1"}`;
        document.getElementById("ovPollPct1").textContent = `${snap.poll.option1Pct || 0}%`;
        document.getElementById("ovPollFill1").style.width = `${snap.poll.option1Pct || 0}%`;
        document.getElementById("ovPollOpt2").textContent = `!2 ${snap.poll.option2 || "2"}`;
        document.getElementById("ovPollPct2").textContent = `${snap.poll.option2Pct || 0}%`;
        document.getElementById("ovPollFill2").style.width = `${snap.poll.option2Pct || 0}%`;
      } else {
        pollCard.classList.add("hidden");
      }
    }

    if (!hideSet.has("pinned")) {
      if (snap.pinned && snap.pinned.active) {
        pinnedCard.classList.remove("hidden");
        ovPinnedUser.textContent = snap.pinned.user || "İzleyici";
        ovPinnedText.textContent = snap.pinned.text || "";
      } else {
        pinnedCard.classList.add("hidden");
      }
    }

    if (snap.giftAlert && snap.giftAlert.seq && snap.giftAlert.seq !== lastGiftAlertSeq) {
      lastGiftAlertSeq = snap.giftAlert.seq;
      playPresetOrAudio(snap.giftAlert.sound || "fanfare", snap.giftAlert.customAudio || "");
      if (snap.giftAlert.customText) {
        showAlert("GIFT RULE", snap.giftAlert.customText, true);
        speak(snap.giftAlert.customText);
      }
    }

    const chips = [];
    if (!hideSet.has("top")) {
      (snap.topViewers || []).slice(0, 3).forEach((v) => {
        chips.push(`<span class="top-chip">#${escapeHtml(v.rank)} ${escapeHtml(v.name)} (${escapeHtml(v.coinsGiven)})</span>`);
      });
    }
    if (!hideSet.has("leaderboard")) {
      (snap.leaderboard?.topGifters || []).slice(0, 2).forEach((g) => {
        chips.push(`<span class="top-chip">🏆 ${escapeHtml(g.name)} (${escapeHtml(g.diamonds)} 💎)</span>`);
      });
    }
    if (chips.length > 0) {
      topStrip.classList.remove("hidden");
      topStrip.innerHTML = chips.join("");
    } else {
      topStrip.classList.add("hidden");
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
        if (latestEv.kind === "bigGift" || latestEv.kind === "giveawayWinner") {
          const tag = latestEv.kind === "bigGift" ? "BIG GIFT" : "WINNER";
          showAlert(tag, `${latestEv.user} ${latestEv.summary}`.trim(), true);
        } else if (latestEv.kind !== "newComment" && latestEv.kind !== "pollUpdate") {
          showAlert(latestEv.kind.replace(/^new/, ""), `${latestEv.user} ${latestEv.summary}`.trim(), false);
        }
        if (latestEv.kind === "chatCommand" && latestEv.summary.toLowerCase().startsWith("!tts ")) {
          speak(`${latestEv.user} diyor ki: ${latestEv.summary.slice(5)}`);
        } else if (latestEv.kind === "newComment" || latestEv.kind === "newQuestion") {
          speak(`${latestEv.user}: ${latestEv.summary}`);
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
          metrics: { viewers: "128", likes: "3450", totalDiamonds: "450" },
          goals: { diamonds: { current: 450, target: 1000, progress: 45 } },
          poll: { active: true, question: "Sıradaki oyun?", option1: "Valorant", option1Pct: 65, option2: "CS2", option2Pct: 35, totalVotes: 20 },
          leaderboard: { topGifters: [{ name: "ZeynepTR", diamonds: 450 }] },
          topViewers: [{ rank: 1, name: "ZeynepTR", coinsGiven: "1450" }],
          messages: [{ username: "AyseLive", message: "OBS Overlay aktif!" }],
          events: [{ time: "00:00:00", kind: "bigGift", user: "ZeynepTR", summary: "1x Lion (450 💎)" }],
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
