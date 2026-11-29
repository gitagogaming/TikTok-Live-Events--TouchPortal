(() => {
  const params = new URLSearchParams(window.location.search);
  const hideSet = new Set((params.get("hide") || "").split(",").map((s) => s.trim().toLowerCase()).filter(Boolean));
  const customBackend = (params.get("backend") || localStorage.getItem("tiktoklive_backend_url") || "").replace(/\/+$/, "");
  const ttsEnabled = params.get("tts") === "1";
  const soundEnabled = params.get("sound") === "1";
  const multiGoalEnabled = params.get("multigoal") === "1";
  const rawVol = Number.parseFloat(params.get("volume") || "0.7");
  const masterVolume = Number.isFinite(rawVol) ? Math.min(1.0, Math.max(0.0, rawVol)) : 0.7;
  const rawTtsRate = Number.parseFloat(params.get("ttsrate") || "1.0");
  const ttsRate = Number.isFinite(rawTtsRate) ? Math.min(1.6, Math.max(0.6, rawTtsRate)) : 1.0;
  const overlayLang = (params.get("lang") || "tr").toLowerCase() === "en" ? "en-US" : "tr-TR";
  const rawScale = Number.parseFloat(params.get("scale") || "1");
  const scale = Number.isFinite(rawScale) ? Math.min(2.0, Math.max(0.5, rawScale)) : 1;
  const theme = (params.get("theme") || "dark").toLowerCase();
  if (theme === "neon" || theme === "minimal") {
    document.body.classList.add(`theme-${theme}`);
  }
  const rawAccent = (params.get("accent") || "").trim().replace(/^#/, "");
  if (/^[0-9a-fA-F]{3,8}$/.test(rawAccent)) {
    document.documentElement.style.setProperty("--accent", `#${rawAccent}`);
  }
  const fontChoice = (params.get("font") || "sans").toLowerCase();
  const fontMap = {
    sans: '-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Inter, sans-serif',
    mono: '"JetBrains Mono", "Fira Code", ui-monospace, SFMono-Regular, monospace',
    rounded: '"Nunito", "Quicksand", "Trebuchet MS", system-ui, sans-serif',
    display: '"Impact", "Arial Black", system-ui, sans-serif',
  };
  if (fontMap[fontChoice]) {
    document.documentElement.style.setProperty("--font-main", fontMap[fontChoice]);
  }
  const overlayRoot = document.querySelector(".overlay-root");
  if (overlayRoot && scale !== 1) {
    overlayRoot.style.zoom = String(scale);
  }

  const fxCanvas = document.getElementById("fxCanvas");
  const statsBar = document.getElementById("statsBar");
  const goalBarBox = document.getElementById("goalBarBox");
  const ovGoalText = document.getElementById("ovGoalText");
  const ovGoalFill = document.getElementById("ovGoalFill");
  const multiGoalExtra = document.getElementById("multiGoalExtra");
  const ovGoalFolText = document.getElementById("ovGoalFolText");
  const ovGoalFolFill = document.getElementById("ovGoalFolFill");
  const ovGoalLikeText = document.getElementById("ovGoalLikeText");
  const ovGoalLikeFill = document.getElementById("ovGoalLikeFill");
  const wheelModal = document.getElementById("wheelModal");
  const wheelCanvas = document.getElementById("wheelCanvas");
  const wheelResultBadge = document.getElementById("wheelResultBadge");
  const pollCard = document.getElementById("pollCard");
  const pinnedCard = document.getElementById("pinnedCard");
  const ovPinnedUser = document.getElementById("ovPinnedUser");
  const ovPinnedText = document.getElementById("ovPinnedText");
  const alertPopup = document.getElementById("alertPopup");
  const alertKind = document.getElementById("alertKind");
  const alertText = document.getElementById("alertText");
  const customAlert = document.getElementById("customAlert");
  const customAlertTitle = document.getElementById("customAlertTitle");
  const customAlertBadge = document.getElementById("customAlertBadge");
  const customAlertText = document.getElementById("customAlertText");
  const topStrip = document.getElementById("topStrip");
  const chatOverlay = document.getElementById("chatOverlay");

  if (hideSet.has("fx") && fxCanvas) fxCanvas.classList.add("hidden");
  if (hideSet.has("stats")) statsBar.classList.add("hidden");
  if (hideSet.has("goals")) goalBarBox.classList.add("hidden");
  if (hideSet.has("poll")) pollCard.classList.add("hidden");
  if (hideSet.has("pinned")) pinnedCard.classList.add("hidden");
  if (hideSet.has("customalert") && customAlert) customAlert.classList.add("hidden");
  if (hideSet.has("top") && hideSet.has("leaderboard")) topStrip.classList.add("hidden");
  if (hideSet.has("chat")) chatOverlay.classList.add("hidden");
  if (multiGoalEnabled && multiGoalExtra) multiGoalExtra.classList.remove("hidden");

  let apiBase = customBackend || ".";
  let lastSeenEventKey = "";
  let lastGiftAlertSeq = 0;
  let lastCustomAlertSeq = 0;
  let lastFxSeq = 0;
  let lastWheelSeq = 0;
  let goalCompletedShown = false;
  let alertTimer = null;
  let alertBusy = false;
  const alertQueue = [];
  let wheelHideTimer = null;
  let customAlertTimer = null;
  let refreshTimer = null;
  let audioCtx = null;

  // Lightweight particle confetti / emoji burst
  const particles = [];
  let fxAnimating = false;

  function launchConfetti(kind = "confetti") {
    if (hideSet.has("fx") || !fxCanvas) return;
    fxCanvas.width = window.innerWidth || 1280;
    fxCanvas.height = window.innerHeight || 720;
    const colors = ["#25f4ee", "#fe2c55", "#57ad72", "#ffd166", "#ffffff"];
    const emojis = kind === "goal" ? ["🎯", "💎", "🎉"] : kind === "winner" ? ["🏆", "✨", "🎉"] : ["💎", "🎉", "🔥"];
    const cx = fxCanvas.width * 0.5;
    const cy = fxCanvas.height * 0.35;
    for (let i = 0; i < 65; i++) {
      const angle = Math.random() * Math.PI * 2;
      const speed = 3 + Math.random() * 9;
      particles.push({
        x: cx + (Math.random() - 0.5) * 160,
        y: cy + (Math.random() - 0.5) * 60,
        vx: Math.cos(angle) * speed,
        vy: Math.sin(angle) * speed - 4,
        size: 6 + Math.random() * 7,
        color: colors[i % colors.length],
        emoji: i % 9 === 0 ? emojis[i % emojis.length] : null,
        life: 1.0,
        rot: Math.random() * Math.PI,
      });
    }
    if (!fxAnimating) {
      fxAnimating = true;
      const ctx = fxCanvas.getContext("2d");
      const tick = () => {
        if (!ctx) return;
        ctx.clearRect(0, 0, fxCanvas.width, fxCanvas.height);
        for (let i = particles.length - 1; i >= 0; i--) {
          const p = particles[i];
          p.x += p.vx;
          p.y += p.vy;
          p.vy += 0.22;
          p.rot += 0.08;
          p.life -= 0.015;
          if (p.life <= 0) {
            particles.splice(i, 1);
            continue;
          }
          ctx.save();
          ctx.globalAlpha = Math.max(0, p.life);
          ctx.translate(p.x, p.y);
          ctx.rotate(p.rot);
          if (p.emoji) {
            ctx.font = "22px sans-serif";
            ctx.fillText(p.emoji, -10, 8);
          } else {
            ctx.fillStyle = p.color;
            ctx.fillRect(-p.size / 2, -p.size / 2, p.size, p.size * 0.6);
          }
          ctx.restore();
        }
        if (particles.length > 0) {
          requestAnimationFrame(tick);
        } else {
          fxAnimating = false;
        }
      };
      requestAnimationFrame(tick);
    }
  }

  function showCustomBanner(kind, title, text) {
    if (hideSet.has("customalert") || !customAlert || !text) return;
    customAlertTitle.textContent = title || "Duyuru";
    customAlertBadge.textContent = kind === "command" ? "BOT" : "TIMER";
    customAlertText.textContent = text;
    customAlert.classList.remove("hidden");
    clearTimeout(customAlertTimer);
    customAlertTimer = setTimeout(() => customAlert.classList.add("hidden"), 6000);
  }

  function escapeHtml(text) {
    const div = document.createElement("div");
    div.textContent = text == null ? "" : String(text);
    return div.innerHTML;
  }

  function playPresetOrAudio(preset, customAudio) {
    if (!soundEnabled || masterVolume <= 0) return;
    if (customAudio) {
      try {
        const a = new Audio(customAudio);
        a.volume = masterVolume;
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
        gain.gain.setValueAtTime(Math.max(0.01, 0.22 * masterVolume), now + startOffset);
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
        gain.gain.setValueAtTime(Math.max(0.01, 0.2 * masterVolume), now);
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
      utt.volume = masterVolume;
      utt.rate = ttsRate;
      window.speechSynthesis.speak(utt);
    } catch {
      // ignore
    }
  }

  function drainAlertQueue() {
    if (alertBusy || alertQueue.length === 0) return;
    const item = alertQueue.shift();
    alertBusy = true;
    alertKind.textContent = item.kind;
    alertText.textContent = item.text;
    alertPopup.classList.toggle("vip", item.isVip);
    alertPopup.classList.remove("hidden");
    playBeep(item.isVip);
    clearTimeout(alertTimer);
    alertTimer = setTimeout(() => {
      alertPopup.classList.add("hidden");
      alertBusy = false;
      drainAlertQueue();
    }, item.isVip ? 5800 : 3800);
  }

  function showAlert(kind, text, isVip = false) {
    if (hideSet.has("alerts") || !text) return;
    alertQueue.push({ kind, text, isVip });
    drainAlertQueue();
  }

  function drawWheelFrame(items, rotationRad) {
    if (!wheelCanvas) return;
    const ctx = wheelCanvas.getContext("2d");
    if (!ctx) return;
    const w = wheelCanvas.width;
    const h = wheelCanvas.height;
    const cx = w / 2;
    const cy = h / 2;
    const r = Math.min(cx, cy) - 8;
    const palette = ["#fe2c55", "#25f4ee", "#57ad72", "#ffb703", "#7b2cbf", "#3a86ff", "#fb5607", "#06d6a0"];
    const count = Math.max(2, items.length);
    const slice = (Math.PI * 2) / count;
    ctx.clearRect(0, 0, w, h);

    for (let i = 0; i < count; i++) {
      const start = rotationRad + i * slice;
      const end = start + slice;
      ctx.beginPath();
      ctx.moveTo(cx, cy);
      ctx.arc(cx, cy, r, start, end);
      ctx.closePath();
      ctx.fillStyle = palette[i % palette.length];
      ctx.fill();
      ctx.strokeStyle = "rgba(15,18,22,0.85)";
      ctx.lineWidth = 2;
      ctx.stroke();

      ctx.save();
      ctx.translate(cx, cy);
      ctx.rotate(start + slice / 2);
      ctx.fillStyle = "#ffffff";
      ctx.font = "bold 12px sans-serif";
      ctx.textAlign = "right";
      ctx.shadowColor = "rgba(0,0,0,0.8)";
      ctx.shadowBlur = 4;
      ctx.fillText(String(items[i]).slice(0, 16), r - 14, 4);
      ctx.restore();
    }
    ctx.beginPath();
    ctx.arc(cx, cy, 18, 0, Math.PI * 2);
    ctx.fillStyle = "#0f1216";
    ctx.fill();
    ctx.strokeStyle = "#ffffff";
    ctx.lineWidth = 3;
    ctx.stroke();
  }

  function spinOverlayWheel(wheel) {
    if (hideSet.has("wheel") || !wheelModal || !wheel || !wheel.items || wheel.items.length < 2) return;
    clearTimeout(wheelHideTimer);
    wheelModal.classList.remove("hidden");
    wheelResultBadge.textContent = overlayLang.startsWith("en") ? "Spinning..." : "Çark dönüyor...";

    const count = wheel.items.length;
    const slice = (Math.PI * 2) / count;
    const winIdx = Math.max(0, Math.min(count - 1, Number(wheel.winnerIndex || 0)));
    // Pointer is at -Math.PI / 2 (top). Center of winIdx is at start + slice/2.
    const targetMod = (-Math.PI / 2 - (winIdx + 0.5) * slice);
    const finalRot = targetMod + Math.PI * 2 * 6;
    const startTime = performance.now();
    const duration = 3400;

    const anim = (now) => {
      const t = Math.min(1, (now - startTime) / duration);
      const ease = 1 - Math.pow(1 - t, 3);
      drawWheelFrame(wheel.items, finalRot * ease);
      if (t < 1) {
        requestAnimationFrame(anim);
      } else {
        wheelResultBadge.textContent = `🎡 ${wheel.winnerLabel} (${wheel.triggeredBy || "Streamer"})`;
        launchConfetti("winner");
        playPresetOrAudio("fanfare", "");
        wheelHideTimer = setTimeout(() => wheelModal.classList.add("hidden"), 4500);
      }
    };
    requestAnimationFrame(anim);
  }

  function renderSnapshot(snap) {
    document.getElementById("ovViewers").textContent = snap.metrics?.viewers ?? "0";
    document.getElementById("ovLikes").textContent = snap.metrics?.likes ?? "0";
    document.getElementById("ovDiamonds").textContent = snap.metrics?.totalDiamonds ?? "0";

    if (!hideSet.has("goals") && snap.goals?.diamonds) {
      const d = snap.goals.diamonds;
      const pct = Math.min(100, Math.max(0, Number(d.progress || 0)));
      ovGoalText.textContent = `${d.current} / ${d.target} (%${d.progress})`;
      ovGoalFill.style.width = `${pct}%`;
      if (pct >= 100 && !goalCompletedShown) {
        goalCompletedShown = true;
        launchConfetti("goal");
      } else if (pct < 100) {
        goalCompletedShown = false;
      }
      if (multiGoalEnabled && snap.goals.followers && snap.goals.likes) {
        const f = snap.goals.followers;
        const l = snap.goals.likes;
        if (ovGoalFolText) ovGoalFolText.textContent = `${f.current} / ${f.target} (%${f.progress})`;
        if (ovGoalFolFill) ovGoalFolFill.style.width = `${Math.min(100, Math.max(0, Number(f.progress || 0)))}%`;
        if (ovGoalLikeText) ovGoalLikeText.textContent = `${l.current} / ${l.target} (%${l.progress})`;
        if (ovGoalLikeFill) ovGoalLikeFill.style.width = `${Math.min(100, Math.max(0, Number(l.progress || 0)))}%`;
      }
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
      launchConfetti("gift");
      if (snap.giftAlert.customText) {
        showAlert("GIFT RULE", snap.giftAlert.customText, true);
        speak(snap.giftAlert.customText);
      }
    }

    if (snap.customAlert && snap.customAlert.seq && snap.customAlert.seq !== lastCustomAlertSeq) {
      lastCustomAlertSeq = snap.customAlert.seq;
      showCustomBanner(snap.customAlert.kind, snap.customAlert.title, snap.customAlert.text);
    }

    if (snap.fxTrigger && snap.fxTrigger.seq && snap.fxTrigger.seq !== lastFxSeq) {
      lastFxSeq = snap.fxTrigger.seq;
      launchConfetti(snap.fxTrigger.kind || "confetti");
    }

    if (snap.wheel && snap.wheel.seq && snap.wheel.seq !== lastWheelSeq) {
      lastWheelSeq = snap.wheel.seq;
      spinOverlayWheel(snap.wheel);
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
          const roleNum = Number(m.followerRole || 0);
          const badge = roleNum >= 2 ? "👑 " : roleNum >= 1 ? "⭐ " : "";
          return `
          <div class="chat-bubble">
            ${av}
            <div><span class="chat-author">${badge}${escapeHtml(m.username)}:</span><span class="chat-text">${escapeHtml(m.message)}</span></div>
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
          launchConfetti(latestEv.kind === "giveawayWinner" ? "winner" : "gift");
        } else if (latestEv.kind !== "newComment" && latestEv.kind !== "pollUpdate" && latestEv.kind !== "customCommandTriggered" && latestEv.kind !== "timerAnnouncement") {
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
