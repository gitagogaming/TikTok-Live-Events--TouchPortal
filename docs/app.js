(() => {
  const STORAGE_KEY = "tiktoklive_backend_url";
  const TOKEN_KEY = "tiktoklive_api_token";
  let isLiveBackend = false;
  let apiBase = ".";
  let catalogData = null;
  let eventSource = null;
  let statusRefreshTimer = null;
  let apiToken = localStorage.getItem(TOKEN_KEY) || "";

  const origFetch = window.fetch.bind(window);
  window.fetch = (input, init = {}) => {
    const urlStr = typeof input === "string" ? input : input?.url || "";
    if (apiToken && urlStr.includes("/api/")) {
      const headers = new Headers(init.headers || {});
      if (!headers.has("X-API-Token")) headers.set("X-API-Token", apiToken);
      return origFetch(input, { ...init, headers });
    }
    return origFetch(input, init);
  };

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
    poll: { active: false, question: "", option1: "Valorant", option1Votes: 0, option1Pct: 0, option2: "CS2", option2Votes: 0, option2Pct: 0, totalVotes: 0 },
    giveaway: { active: false, keyword: "!katil", entriesCount: 0, winner: "", winnerUserId: "" },
    moderation: { blockedWords: [], blockLinks: false, filteredCount: 0 },
    obs: { url: "ws://127.0.0.1:4455", connected: false, lastError: "", scenes: [], currentScene: "", rules: {} },
    loyalty: { top: [], totalUsers: 0 },
    giftRules: [],
    giftAlert: { customText: "", sound: "", customAudio: "", seq: 0 },
    pinned: { active: false, kind: "comment", user: "", text: "", avatar: "" },
    commands: [],
    timers: [],
    analytics: { peakViewers: 0, totalMessages: 0, series: [], history: [] },
    wheel: { seq: 0, items: ["2x Puan", "Şarkı İsteği", "Selam & Shoutout", "Mini Hediye", "Tekrar Çevir", "100 Puan"], winnerIndex: 0, winnerLabel: "", triggeredBy: "" },
    rewards: { items: [], redemptions: [] },
    automation: { slowModeSec: 0, welcomeEnabled: false, welcomeTemplate: "Hoş geldin {user}!", discordConfigured: false, discordNotifyLive: true, discordNotifyBigGift: true, discordNotifySummary: true, webhookStatus: "Not Configured" },
    messages: [],
    topViewers: [],
    events: [],
  };

  const I18N = {
    tr: {
      subtitleText: "TouchPortal Eklentisi & Canlı Web Kontrol Paneli",
      tabDashboard: "Canlı Panel",
      tabStudio: "Anket, Çekiliş & OBS",
      tabAnalytics: "Komutlar & Analitik",
      tabCatalog: "Event & State Kataloğu",
      tabGithub: "GitHub & Otomasyon",
      usernamePlaceholder: "TikTok kullanıcı adı (örn. @kullanici)",
      connectBtn: "Bağlan",
      disconnectBtn: "Bağlantıyı Kes",
      demoBtn: "Demo Olay Gönder",
      clearSessionBtn: "Oturumu Temizle",
      exportJsonBtn: "JSON İndir",
      exportCsvBtn: "CSV İndir",
      shareUrlLink: "Canlı Yayın Linki",
      connectServerBtn: "Sunucuya Bağlan",
      resetBackendBtn: "Bağlantıyı Sıfırla",
      metricViewers: "Anlık İzleyici",
      metricLikes: "Toplam Beğeni",
      metricFollowers: "Takipçi Sayısı",
      metricDiamonds: "Toplam Elmas (Oturum)",
      metricCpm: "Yorum / Dk",
      metricLpm: "Beğeni / Dk",
      metricChannel: "Aktif Kanal",
      chatPanelTitle: "Son 5 Sohbet Mesajı",
      topViewersTitle: "Top 5 İzleyici",
      goalsTitle: "Yayın Hedefleri (Live Goals)",
      goalDiamonds: "💎 Elmas Hedefi",
      goalFollowers: "👤 Takipçi Hedefi",
      goalLikes: "❤️ Beğeni Hedefi",
      updateGoalsBtn: "Hedefleri Güncelle",
      leaderboardTitle: "Oturum Lider Tablosu & Ses / TTS",
      ttsLabel: "Sohbet TTS",
      ttsCmdOnlyLabel: "Sadece !tts",
      soundLabel: "Uyarı Sesi",
      topGiftersTitle: "🏆 En Çok Elmas",
      topChattersTitle: "💬 En Çok Mesaj",
      eventFeedTitle: "Canlı Event Akışı",
      pollTitle: "Canlı Sohbet Anketi (!1 / !2)",
      pollStart: "Anket Başlat",
      pollStop: "Anketi Bitir",
      giveawayTitle: "Canlı Çekiliş (Giveaway)",
      giveawayStart: "Çekiliş Başlat",
      giveawayDraw: "Kazananı Çek",
      giveawayStop: "Durdur",
      modTitle: "Moderasyon Filtresi (Sohbet & TTS)",
      modBlockLinks: "Link içeren mesajları engelle",
      modSave: "Filtreyi Kaydet",
      obsWsTitle: "OBS Studio WebSocket v5",
      obsConnectBtn: "OBS Bağlan",
      obsSaveRulesBtn: "Kuralları Kaydet",
      obsDisconnectBtn: "OBS Kes",
      obsScenesTitle: "Hızlı Sahne Geçişi",
      overlayBuilderTitle: "OBS Overlay Görsel Özelleştirici (URL Oluşturucu)",
      ovStats: "İstatistikler",
      ovGoals: "Hedef Barı",
      ovPoll: "Canlı Anket",
      ovTop: "Top İzleyici",
      ovLeaderboard: "Lider Tablosu",
      ovChat: "Sohbet",
      ovAlerts: "Uyarılar",
      ovSound: "Ses (?sound=1)",
      ovScale: "Ölçek:",
      copyUrlBtn: "URL Kopyala",
      openPreviewBtn: "Önizlemeyi Aç",
      unpinBtn: "Sabitlemeyi Kaldır",
      loyaltyTitle: "Kalıcı Sadakat Puanı (!puan / !top)",
      loyaltyAddBtn: "+ Puan Ekle",
      loyaltyResetBtn: "Puanları Sıfırla",
      giftRulesTitle: "Hediye Tetikleyicileri (Ses & TTS & OBS)",
      giftRuleSaveBtn: "Kural Ekle / Kaydet",
      ovPinned: "Sabit Mesaj",
      ovCustomAlert: "Bot/Duyuru",
      ovFx: "Konfeti FX",
      ovAccent: "Vurgu:",
      testFxBtn: "Konfeti Test Et",
      cmdPanelTitle: "Özel !Komut Yanıtları",
      cmdShowOverlay: "Overlay'de göster",
      cmdSaveBtn: "Komut Kaydet",
      timerPanelTitle: "Zamanlı Duyurular (Timers)",
      timerEnabled: "Aktif",
      timerSendNowBtn: "Şimdi Gönder",
      timerSaveBtn: "Timer Kaydet",
      analyticsTitle: "Canlı Yayın Analitiği (İzleyici & Yorum/Dk)",
      peakViewersLbl: "Zirve İzleyici:",
      totalMessagesLbl: "Toplam Mesaj:",
      saveSessionBtn: "Oturumu Kaydet",
      sessionHistoryTitle: "Yayın Oturumu Geçmişi",
      clearSessionsBtn: "Geçmişi Temizle",
      exportSessionsCsvBtn: "Geçmiş CSV İndir",
      ovWheel: "Çarkıfelek",
      ovMultiGoal: "Çoklu Hedef",
      wheelPanelTitle: "Çarkıfelek (Wheel of Fortune · !cark)",
      wheelSaveBtn: "Dilimleri Kaydet",
      wheelSpinBtn: "🎡 Çarkı Çevir",
      rewardsPanelTitle: "Sadakat Mağazası (!odul <isim>)",
      rewardSaveBtn: "Ödül Ekle / Kaydet",
      redemptionsTitle: "Gelen Ödül Talepleri",
      authRequiredTitle: "API Token Gerekli:",
      authRequiredText: "Bu sunucu erişim anahtarıyla korunuyor. Değişiklik yapabilmek için token girin.",
      authSaveBtn: "Kilidi Aç",
      ovVolume: "Ses:",
      ovTtsRate: "TTS Hızı:",
      togglePreviewBtn: "Panelde Önizle",
      automationTitle: "Yavaş Mod, Hoş Geldin & Discord Webhook",
      welcomeEnableLbl: "Yeni takipçide hoş geldin uyarısı",
      dcNotifyLive: "Yayın Açılışı",
      dcNotifyGift: "Büyük Hediye",
      dcNotifySummary: "Yayın Özeti",
      saveAutomationBtn: "Otomasyonu Kaydet",
      testWebhookBtn: "Webhook Test Et",
      backupTitle: "Ayarları Yedekle & Geri Yükle (JSON)",
      backupDesc: "Tüm hediye kurallarını, özel komutları, timer'ları, ödülleri, puanları ve hedefleri tek JSON dosyası olarak yedekleyin veya geri yükleyin.",
      downloadBackupBtn: "Yedek İndir (.json)",
      restoreBackupBtn: "Yedeği Yükle",
    },
    en: {
      subtitleText: "TouchPortal Plugin & Live Web Control Panel",
      tabDashboard: "Live Dashboard",
      tabStudio: "Poll, Giveaway & OBS",
      tabAnalytics: "Commands & Analytics",
      tabCatalog: "Event & State Catalog",
      tabGithub: "GitHub & Automation",
      usernamePlaceholder: "TikTok username (e.g. @user)",
      connectBtn: "Connect",
      disconnectBtn: "Disconnect",
      demoBtn: "Send Demo Event",
      clearSessionBtn: "Clear Session",
      exportJsonBtn: "Download JSON",
      exportCsvBtn: "Download CSV",
      shareUrlLink: "Live Stream Link",
      connectServerBtn: "Connect Server",
      resetBackendBtn: "Reset Server",
      metricViewers: "Live Viewers",
      metricLikes: "Total Likes",
      metricFollowers: "Followers",
      metricDiamonds: "Total Diamonds (Session)",
      metricCpm: "Comments / Min",
      metricLpm: "Likes / Min",
      metricChannel: "Active Channel",
      chatPanelTitle: "Last 5 Chat Messages",
      topViewersTitle: "Top 5 Viewers",
      goalsTitle: "Live Goals",
      goalDiamonds: "💎 Diamond Goal",
      goalFollowers: "👤 Follower Goal",
      goalLikes: "❤️ Like Goal",
      updateGoalsBtn: "Update Goals",
      leaderboardTitle: "Session Leaderboard & Audio / TTS",
      ttsLabel: "Chat TTS",
      ttsCmdOnlyLabel: "Only !tts",
      soundLabel: "Alert Sound",
      topGiftersTitle: "🏆 Top Gifters",
      topChattersTitle: "💬 Top Chatters",
      eventFeedTitle: "Live Event Feed",
      pollTitle: "Live Chat Poll (!1 / !2)",
      pollStart: "Start Poll",
      pollStop: "Stop Poll",
      giveawayTitle: "Live Giveaway / Raffle",
      giveawayStart: "Start Giveaway",
      giveawayDraw: "Draw Winner",
      giveawayStop: "Stop",
      modTitle: "Moderation Filter (Chat & TTS)",
      modBlockLinks: "Block messages containing links",
      modSave: "Save Filter",
      obsWsTitle: "OBS Studio WebSocket v5",
      obsConnectBtn: "Connect OBS",
      obsSaveRulesBtn: "Save Rules",
      obsDisconnectBtn: "Disconnect OBS",
      obsScenesTitle: "Quick Scene Switch",
      overlayBuilderTitle: "OBS Overlay Visual Customizer (URL Builder)",
      ovStats: "Stats",
      ovGoals: "Goal Bar",
      ovPoll: "Live Poll",
      ovTop: "Top Viewers",
      ovLeaderboard: "Leaderboard",
      ovChat: "Chat",
      ovAlerts: "Alerts",
      ovSound: "Sound (?sound=1)",
      ovScale: "Scale:",
      copyUrlBtn: "Copy URL",
      openPreviewBtn: "Open Preview",
      unpinBtn: "Unpin",
      loyaltyTitle: "Persistent Loyalty Points (!puan / !top)",
      loyaltyAddBtn: "+ Add Points",
      loyaltyResetBtn: "Reset Points",
      giftRulesTitle: "Gift Triggers (Sound & TTS & OBS)",
      giftRuleSaveBtn: "Add / Save Rule",
      ovPinned: "Pinned Msg",
      ovCustomAlert: "Bot/Alert",
      ovFx: "Confetti FX",
      ovAccent: "Accent:",
      testFxBtn: "Test Confetti",
      cmdPanelTitle: "Custom !Command Replies",
      cmdShowOverlay: "Show on Overlay",
      cmdSaveBtn: "Save Command",
      timerPanelTitle: "Scheduled Announcements (Timers)",
      timerEnabled: "Enabled",
      timerSendNowBtn: "Send Now",
      timerSaveBtn: "Save Timer",
      analyticsTitle: "Live Stream Analytics (Viewers & CPM)",
      peakViewersLbl: "Peak Viewers:",
      totalMessagesLbl: "Total Messages:",
      saveSessionBtn: "Save Session",
      sessionHistoryTitle: "Stream Session History",
      clearSessionsBtn: "Clear History",
      exportSessionsCsvBtn: "Export Sessions CSV",
      ovWheel: "Wheel",
      ovMultiGoal: "Multi Goals",
      wheelPanelTitle: "Wheel of Fortune (!wheel)",
      wheelSaveBtn: "Save Slices",
      wheelSpinBtn: "🎡 Spin Wheel",
      rewardsPanelTitle: "Loyalty Rewards Shop (!redeem <name>)",
      rewardSaveBtn: "Add / Save Reward",
      redemptionsTitle: "Incoming Reward Redemptions",
      authRequiredTitle: "API Token Required:",
      authRequiredText: "This server is protected by an access token. Enter the token to make changes.",
      authSaveBtn: "Unlock",
      ovVolume: "Volume:",
      ovTtsRate: "TTS Rate:",
      togglePreviewBtn: "Preview Inline",
      automationTitle: "Slow Mode, Welcome & Discord Webhook",
      welcomeEnableLbl: "Welcome alert on new follower",
      dcNotifyLive: "Stream Start",
      dcNotifyGift: "Big Gift",
      dcNotifySummary: "Stream Summary",
      saveAutomationBtn: "Save Automation",
      testWebhookBtn: "Test Webhook",
      backupTitle: "Backup & Restore Settings (JSON)",
      backupDesc: "Export or restore all gift rules, custom commands, timers, rewards, loyalty points, and goals as a single JSON file.",
      downloadBackupBtn: "Download Backup (.json)",
      restoreBackupBtn: "Restore Backup",
    },
  };
  let currentLang = localStorage.getItem("tiktoklive_lang") || "tr";

  let latestSnapshot = localDemoState;
  let lastAudioEventKey = "";
  let lastGiftAlertSeq = 0;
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
    langToggleBtn: document.getElementById("langToggleBtn"),
    pollStatusBadge: document.getElementById("pollStatusBadge"),
    pollForm: document.getElementById("pollForm"),
    pollQuestionInput: document.getElementById("pollQuestionInput"),
    pollOpt1Input: document.getElementById("pollOpt1Input"),
    pollOpt2Input: document.getElementById("pollOpt2Input"),
    pollStopBtn: document.getElementById("pollStopBtn"),
    pollOpt1Label: document.getElementById("pollOpt1Label"),
    pollOpt1Stats: document.getElementById("pollOpt1Stats"),
    pollOpt1Bar: document.getElementById("pollOpt1Bar"),
    pollOpt2Label: document.getElementById("pollOpt2Label"),
    pollOpt2Stats: document.getElementById("pollOpt2Stats"),
    pollOpt2Bar: document.getElementById("pollOpt2Bar"),
    giveawayBadge: document.getElementById("giveawayBadge"),
    giveawayForm: document.getElementById("giveawayForm"),
    giveawayKeywordInput: document.getElementById("giveawayKeywordInput"),
    giveawayDrawBtn: document.getElementById("giveawayDrawBtn"),
    giveawayStopBtn: document.getElementById("giveawayStopBtn"),
    giveawayWinnerText: document.getElementById("giveawayWinnerText"),
    modFilteredBadge: document.getElementById("modFilteredBadge"),
    moderationForm: document.getElementById("moderationForm"),
    modBlockedWordsInput: document.getElementById("modBlockedWordsInput"),
    modBlockLinksChk: document.getElementById("modBlockLinksChk"),
    obsWsBadge: document.getElementById("obsWsBadge"),
    obsWsForm: document.getElementById("obsWsForm"),
    obsUrlInput: document.getElementById("obsUrlInput"),
    obsPwInput: document.getElementById("obsPwInput"),
    obsBigGiftSceneInput: document.getElementById("obsBigGiftSceneInput"),
    obsBattleSceneInput: document.getElementById("obsBattleSceneInput"),
    obsAllowCmdChk: document.getElementById("obsAllowCmdChk"),
    obsSaveRulesBtn: document.getElementById("obsSaveRulesBtn"),
    obsDisconnectBtn: document.getElementById("obsDisconnectBtn"),
    obsScenesWrap: document.getElementById("obsScenesWrap"),
    obsScenesList: document.getElementById("obsScenesList"),
    ovTtsOpt: document.getElementById("ovTtsOpt"),
    ovSoundOpt: document.getElementById("ovSoundOpt"),
    ovMultiGoalOpt: document.getElementById("ovMultiGoalOpt"),
    ovThemeOpt: document.getElementById("ovThemeOpt"),
    ovFontOpt: document.getElementById("ovFontOpt"),
    ovAccentOpt: document.getElementById("ovAccentOpt"),
    ovScaleOpt: document.getElementById("ovScaleOpt"),
    ovScaleVal: document.getElementById("ovScaleVal"),
    ovVolOpt: document.getElementById("ovVolOpt"),
    ovVolVal: document.getElementById("ovVolVal"),
    ovTtsRateOpt: document.getElementById("ovTtsRateOpt"),
    ovTtsRateVal: document.getElementById("ovTtsRateVal"),
    generatedOverlayUrl: document.getElementById("generatedOverlayUrl"),
    testFxBtn: document.getElementById("testFxBtn"),
    toggleOverlayPreviewBtn: document.getElementById("toggleOverlayPreviewBtn"),
    overlayPreviewBox: document.getElementById("overlayPreviewBox"),
    overlayPreviewFrame: document.getElementById("overlayPreviewFrame"),
    copyOverlayUrlBtn: document.getElementById("copyOverlayUrlBtn"),
    openGeneratedOverlayBtn: document.getElementById("openGeneratedOverlayBtn"),
    authBanner: document.getElementById("authBanner"),
    authForm: document.getElementById("authForm"),
    apiTokenInput: document.getElementById("apiTokenInput"),
    automationForm: document.getElementById("automationForm"),
    slowModeInput: document.getElementById("slowModeInput"),
    welcomeTplInput: document.getElementById("welcomeTplInput"),
    welcomeEnabledChk: document.getElementById("welcomeEnabledChk"),
    discordWebhookInput: document.getElementById("discordWebhookInput"),
    dcLiveChk: document.getElementById("dcLiveChk"),
    dcGiftChk: document.getElementById("dcGiftChk"),
    dcSummaryChk: document.getElementById("dcSummaryChk"),
    webhookStatusBadge: document.getElementById("webhookStatusBadge"),
    testWebhookBtn: document.getElementById("testWebhookBtn"),
    downloadBackupBtn: document.getElementById("downloadBackupBtn"),
    restoreFileInput: document.getElementById("restoreFileInput"),
    restoreBackupBtn: document.getElementById("restoreBackupBtn"),
    customCmdForm: document.getElementById("customCmdForm"),
    cmdNameInput: document.getElementById("cmdNameInput"),
    cmdCooldownInput: document.getElementById("cmdCooldownInput"),
    cmdRespInput: document.getElementById("cmdRespInput"),
    cmdOverlayOpt: document.getElementById("cmdOverlayOpt"),
    customCommandsList: document.getElementById("customCommandsList"),
    timerForm: document.getElementById("timerForm"),
    timerTitleInput: document.getElementById("timerTitleInput"),
    timerIntervalInput: document.getElementById("timerIntervalInput"),
    timerMessageInput: document.getElementById("timerMessageInput"),
    timerEnabledOpt: document.getElementById("timerEnabledOpt"),
    sendNowTimerBtn: document.getElementById("sendNowTimerBtn"),
    timersList: document.getElementById("timersList"),
    peakViewersVal: document.getElementById("peakViewersVal"),
    totalMessagesVal: document.getElementById("totalMessagesVal"),
    saveSessionBtn: document.getElementById("saveSessionBtn"),
    analyticsChart: document.getElementById("analyticsChart"),
    clearSessionsBtn: document.getElementById("clearSessionsBtn"),
    exportSessionsCsvBtn: document.getElementById("exportSessionsCsvBtn"),
    sessionHistoryWrap: document.getElementById("sessionHistoryWrap"),
    wheelForm: document.getElementById("wheelForm"),
    wheelItemsInput: document.getElementById("wheelItemsInput"),
    spinWheelBtn: document.getElementById("spinWheelBtn"),
    wheelBadge: document.getElementById("wheelBadge"),
    wheelLastResult: document.getElementById("wheelLastResult"),
    rewardForm: document.getElementById("rewardForm"),
    rewardTitleInput: document.getElementById("rewardTitleInput"),
    rewardCostInput: document.getElementById("rewardCostInput"),
    rewardAliasInput: document.getElementById("rewardAliasInput"),
    rewardSceneInput: document.getElementById("rewardSceneInput"),
    rewardsList: document.getElementById("rewardsList"),
    redemptionsList: document.getElementById("redemptionsList"),
    rewardsBadge: document.getElementById("rewardsBadge"),
    pinnedBanner: document.getElementById("pinnedBanner"),
    pinnedBannerUser: document.getElementById("pinnedBannerUser"),
    pinnedBannerText: document.getElementById("pinnedBannerText"),
    unpinMsgBtn: document.getElementById("unpinMsgBtn"),
    loyaltyBadge: document.getElementById("loyaltyBadge"),
    loyaltyAddForm: document.getElementById("loyaltyAddForm"),
    loyaltyUserInput: document.getElementById("loyaltyUserInput"),
    loyaltyPtsInput: document.getElementById("loyaltyPtsInput"),
    loyaltyList: document.getElementById("loyaltyList"),
    loyaltyResetBtn: document.getElementById("loyaltyResetBtn"),
    giftRulesBadge: document.getElementById("giftRulesBadge"),
    giftRuleForm: document.getElementById("giftRuleForm"),
    grGiftNameInput: document.getElementById("grGiftNameInput"),
    grMinDiamondsInput: document.getElementById("grMinDiamondsInput"),
    grTtsInput: document.getElementById("grTtsInput"),
    grSoundSelect: document.getElementById("grSoundSelect"),
    grObsSceneInput: document.getElementById("grObsSceneInput"),
    grAudioFileInput: document.getElementById("grAudioFileInput"),
    giftRulesList: document.getElementById("giftRulesList"),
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

  function playPresetOrAudio(preset, customAudio) {
    if (customAudio) {
      try {
        const a = new Audio(customAudio);
        a.volume = Number(els.audioVolumeRange?.value || 0.6);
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
      if (audioCtx.state === "suspended") audioCtx.resume();
      const now = audioCtx.currentTime;
      const vol = Number(els.audioVolumeRange?.value || 0.6) * 0.22;
      const playTone = (freq, startOffset, dur, type = "sine") => {
        const osc = audioCtx.createOscillator();
        const gain = audioCtx.createGain();
        osc.type = type;
        osc.frequency.setValueAtTime(freq, now + startOffset);
        gain.gain.setValueAtTime(vol, now + startOffset);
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
        gain.gain.setValueAtTime(vol, now);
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
      // Ignore Web Audio restrictions
    }
  }

  function playAlertTone(kind) {
    if (!els.soundEnabledChk?.checked) return;
    playPresetOrAudio(kind === "bigGift" ? "fanfare" : "chime", "");
  }

  function speakText(text) {
    if (!text || typeof window.speechSynthesis === "undefined") return;
    try {
      const utt = new SpeechSynthesisUtterance(text);
      utt.lang = currentLang === "en" ? "en-US" : "tr-TR";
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

  function applyLanguage(lang) {
    currentLang = lang === "en" ? "en" : "tr";
    localStorage.setItem("tiktoklive_lang", currentLang);
    const dict = I18N[currentLang];
    document.querySelectorAll("[data-i18n]").forEach((el) => {
      const k = el.getAttribute("data-i18n");
      if (dict[k]) el.textContent = dict[k];
    });
    document.querySelectorAll("[data-i18n-placeholder]").forEach((el) => {
      const k = el.getAttribute("data-i18n-placeholder");
      if (dict[k]) el.setAttribute("placeholder", dict[k]);
    });
    if (els.langToggleBtn) {
      els.langToggleBtn.textContent = currentLang === "tr" ? "TR / EN" : "EN / TR";
    }
    renderPoll(latestSnapshot.poll);
    renderGiveaway(latestSnapshot.giveaway);
    renderModeration(latestSnapshot.moderation);
    renderObs(latestSnapshot.obs);
    updateOverlayBuilderUrl();
  }

  function renderPoll(poll) {
    if (!poll || !els.pollStatusBadge) return;
    const isEn = currentLang === "en";
    els.pollStatusBadge.textContent = poll.active
      ? `${isEn ? "Active" : "Aktif"} (${poll.totalVotes || 0})`
      : isEn ? "Inactive" : "Pasif";
    els.pollOpt1Label.textContent = `!1 ${poll.option1 || (isEn ? "Option 1" : "Seçenek 1")}`;
    els.pollOpt1Stats.textContent = `${poll.option1Votes || 0} (%${poll.option1Pct || 0})`;
    els.pollOpt1Bar.style.width = `${poll.option1Pct || 0}%`;
    els.pollOpt2Label.textContent = `!2 ${poll.option2 || (isEn ? "Option 2" : "Seçenek 2")}`;
    els.pollOpt2Stats.textContent = `${poll.option2Votes || 0} (%${poll.option2Pct || 0})`;
    els.pollOpt2Bar.style.width = `${poll.option2Pct || 0}%`;
  }

  function renderGiveaway(gw) {
    if (!gw || !els.giveawayBadge) return;
    const isEn = currentLang === "en";
    els.giveawayBadge.textContent = `${gw.entriesCount || 0} ${isEn ? "entries" : "katılımcı"}${gw.active ? (isEn ? " (Active)" : " (Aktif)") : ""}`;
    els.giveawayWinnerText.textContent = gw.winner
      ? `${gw.winner} (ID: ${gw.winnerUserId || "-"})`
      : gw.active
      ? (isEn ? `Collecting "${gw.keyword}" in chat...` : `Sohbette "${gw.keyword}" yazanlar ekleniyor...`)
      : (isEn ? "No winner drawn yet." : "Henüz çekiliş yapılmadı.");
  }

  function renderModeration(mod) {
    if (!mod || !els.modFilteredBadge) return;
    const isEn = currentLang === "en";
    els.modFilteredBadge.textContent = `${mod.filteredCount || 0} ${isEn ? "blocked" : "engellendi"}`;
    if (document.activeElement !== els.modBlockedWordsInput && !els.modBlockedWordsInput.dataset.edited) {
      els.modBlockedWordsInput.value = (mod.blockedWords || []).join(", ");
    }
    els.modBlockLinksChk.checked = Boolean(mod.blockLinks);
  }

  function renderObs(obs) {
    if (!obs || !els.obsWsBadge) return;
    const isEn = currentLang === "en";
    els.obsWsBadge.textContent = obs.connected
      ? (isEn ? "OBS Connected" : "OBS Bağlı")
      : obs.lastError
      ? `${isEn ? "Error" : "Hata"}: ${obs.lastError}`
      : "Disconnected";
    if (obs.rules) {
      if (document.activeElement !== els.obsBigGiftSceneInput && !els.obsBigGiftSceneInput.dataset.edited) {
        els.obsBigGiftSceneInput.value = obs.rules.bigGiftScene || "";
      }
      if (document.activeElement !== els.obsBattleSceneInput && !els.obsBattleSceneInput.dataset.edited) {
        els.obsBattleSceneInput.value = obs.rules.battleScene || "";
      }
      els.obsAllowCmdChk.checked = Boolean(obs.rules.allowSceneCommand);
    }
    if (els.obsScenesWrap && els.obsScenesList) {
      const scenes = obs.scenes || [];
      if (obs.connected && scenes.length > 0) {
        els.obsScenesWrap.classList.remove("hidden");
        els.obsScenesList.innerHTML = scenes
          .map(
            (sc) => `<button type="button" class="obs-scene-btn${sc === obs.currentScene ? " active" : ""}" data-scene="${escapeHtml(sc)}">${escapeHtml(sc)}</button>`
          )
          .join("");
      } else {
        els.obsScenesWrap.classList.add("hidden");
        els.obsScenesList.innerHTML = "";
      }
    }
  }

  function updateOverlayBuilderUrl() {
    if (!els.generatedOverlayUrl) return;
    const hideList = [];
    document.querySelectorAll(".ov-opt").forEach((chk) => {
      if (!chk.checked) hideList.push(chk.dataset.part);
    });
    const params = new URLSearchParams();
    if (hideList.length > 0) params.set("hide", hideList.join(","));
    if (els.ovTtsOpt?.checked) params.set("tts", "1");
    if (els.ovSoundOpt?.checked) params.set("sound", "1");
    if (els.ovMultiGoalOpt?.checked) params.set("multigoal", "1");
    const theme = els.ovThemeOpt?.value || "dark";
    if (theme !== "dark") params.set("theme", theme);
    const fontChoice = els.ovFontOpt?.value || "sans";
    if (fontChoice !== "sans") params.set("font", fontChoice);
    const accent = (els.ovAccentOpt?.value || "#25f4ee").replace(/^#/, "");
    if (accent.toLowerCase() !== "25f4ee") params.set("accent", accent);
    const scaleVal = Number(els.ovScaleOpt?.value || 1);
    if (els.ovScaleVal) els.ovScaleVal.textContent = `${scaleVal.toFixed(1)}x`;
    if (scaleVal !== 1) params.set("scale", scaleVal.toFixed(1));
    const volVal = Number(els.ovVolOpt?.value ?? 0.7);
    if (els.ovVolVal) els.ovVolVal.textContent = `${Math.round(volVal * 100)}%`;
    if (Math.abs(volVal - 0.7) > 0.01) params.set("volume", volVal.toFixed(1));
    const rateVal = Number(els.ovTtsRateOpt?.value ?? 1.0);
    if (els.ovTtsRateVal) els.ovTtsRateVal.textContent = `${rateVal.toFixed(1)}x`;
    if (Math.abs(rateVal - 1.0) > 0.01) params.set("ttsrate", rateVal.toFixed(1));
    if (currentLang === "en") params.set("lang", "en");
    if (isLiveBackend && apiBase !== ".") params.set("backend", apiBase);
    const qs = params.toString();
    const built = `./overlay.html${qs ? `?${qs}` : ""}`;
    const absUrl = new URL(built, window.location.href).href;
    els.generatedOverlayUrl.value = absUrl;
    els.openGeneratedOverlayBtn.href = built;
    if (els.overlayPreviewBox && !els.overlayPreviewBox.classList.contains("hidden") && els.overlayPreviewFrame) {
      els.overlayPreviewFrame.src = built;
    }
  }

  function renderPinned(pinned) {
    if (!els.pinnedBanner) return;
    if (pinned && pinned.active && pinned.text) {
      els.pinnedBanner.classList.remove("hidden");
      els.pinnedBannerUser.textContent = pinned.user || "İzleyici";
      els.pinnedBannerText.textContent = pinned.text;
    } else {
      els.pinnedBanner.classList.add("hidden");
    }
  }

  function renderLoyalty(loyalty) {
    if (!loyalty || !els.loyaltyList) return;
    const isEn = currentLang === "en";
    const rows = loyalty.top || [];
    if (els.loyaltyBadge) {
      els.loyaltyBadge.textContent = `${loyalty.totalUsers || rows.length} ${isEn ? "viewers" : "izleyici"}`;
    }
    els.loyaltyList.innerHTML =
      rows.length > 0
        ? rows
            .map(
              (r, i) => `
          <li class="top-item">
            <span><strong>#${i + 1}</strong> ${escapeHtml(r.nickname || r.user_key)}</span>
            <span class="badge">${escapeHtml(r.points)} pts</span>
          </li>`
            )
            .join("")
        : `<li class="empty-state">${isEn ? "No loyalty points yet..." : "Henüz puan kaydı yok..."}</li>`;
  }

  function renderGiftRules(rules) {
    if (!els.giftRulesList) return;
    const isEn = currentLang === "en";
    const list = rules || [];
    if (els.giftRulesBadge) {
      els.giftRulesBadge.textContent = `${list.length} ${isEn ? "rules" : "kural"}`;
    }
    els.giftRulesList.innerHTML =
      list.length > 0
        ? list
            .map(
              (r) => `
          <li class="top-item" style="gap: 8px; flex-wrap: wrap;">
            <div>
              <strong>${escapeHtml(r.giftName || "*")}</strong> (&ge; ${escapeHtml(r.minDiamonds)} 💎)
              <div class="meta">${escapeHtml(r.soundPreset)}${r.customAudio ? " + MP3/WAV" : ""}${r.obsScene ? ` → OBS: ${escapeHtml(r.obsScene)}` : ""}</div>
            </div>
            <div class="control-actions">
              <button type="button" class="btn btn-secondary btn-sm gr-test-btn" data-id="${escapeHtml(r.id)}">Test</button>
              <button type="button" class="btn btn-danger btn-sm gr-del-btn" data-id="${escapeHtml(r.id)}">Sil</button>
            </div>
          </li>`
            )
            .join("")
        : `<li class="empty-state">${isEn ? "No custom gift rules yet." : "Henüz özel hediye kuralı yok."}</li>`;
  }

  function renderCustomCommands(cmds) {
    if (!els.customCommandsList) return;
    const isEn = currentLang === "en";
    const list = cmds || [];
    els.customCommandsList.innerHTML =
      list.length > 0
        ? list
            .map(
              (c) => `
          <li class="top-item" style="gap: 8px; flex-wrap: wrap;">
            <div>
              <strong>!${escapeHtml(c.command)}</strong> (${escapeHtml(c.cooldown)}s)
              <div class="meta">${escapeHtml(c.response)}</div>
            </div>
            <button type="button" class="btn btn-danger btn-sm cmd-del-btn" data-cmd="${escapeHtml(c.command)}">${isEn ? "Delete" : "Sil"}</button>
          </li>`
            )
            .join("")
        : `<li class="empty-state">${isEn ? "No custom commands yet." : "Henüz özel komut eklenmedi."}</li>`;
  }

  function renderTimers(timers) {
    if (!els.timersList) return;
    const isEn = currentLang === "en";
    const list = timers || [];
    els.timersList.innerHTML =
      list.length > 0
        ? list
            .map(
              (t) => `
          <li class="top-item" style="gap: 8px; flex-wrap: wrap;">
            <div>
              <strong>${escapeHtml(t.title)}</strong> (${escapeHtml(t.intervalSec)}s · ${t.enabled ? (isEn ? "Active" : "Aktif") : (isEn ? "Paused" : "Pasif")})
              <div class="meta">${escapeHtml(t.message)}</div>
            </div>
            <div class="control-actions">
              <button type="button" class="btn btn-secondary btn-sm timer-trig-btn" data-id="${escapeHtml(t.id)}">${isEn ? "Send" : "Gönder"}</button>
              <button type="button" class="btn btn-danger btn-sm timer-del-btn" data-id="${escapeHtml(t.id)}">${isEn ? "Delete" : "Sil"}</button>
            </div>
          </li>`
            )
            .join("")
        : `<li class="empty-state">${isEn ? "No scheduled timers yet." : "Henüz zamanlı duyuru yok."}</li>`;
  }

  function drawAnalyticsChart(series) {
    const canvas = els.analyticsChart;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    const w = canvas.clientWidth || 720;
    const h = canvas.height || 190;
    if (canvas.width !== w) canvas.width = w;
    ctx.clearRect(0, 0, w, h);

    const data = Array.isArray(series) ? series : [];
    if (data.length === 0) {
      ctx.fillStyle = "#8a94a6";
      ctx.font = "13px sans-serif";
      ctx.fillText(currentLang === "en" ? "Waiting for viewer/comment data..." : "İzleyici ve yorum verisi bekleniyor...", 16, h / 2);
      return;
    }

    const padL = 38;
    const padR = 16;
    const padT = 18;
    const padB = 26;
    const plotW = Math.max(40, w - padL - padR);
    const plotH = Math.max(40, h - padT - padB);
    const maxV = Math.max(10, ...data.map((d) => Math.max(Number(d.viewers || 0), Number(d.cpm || 0))));

    // Grid lines
    ctx.strokeStyle = "rgba(255,255,255,0.08)";
    ctx.lineWidth = 1;
    for (let i = 0; i <= 3; i++) {
      const y = padT + (plotH * i) / 3;
      ctx.beginPath();
      ctx.moveTo(padL, y);
      ctx.lineTo(w - padR, y);
      ctx.stroke();
      ctx.fillStyle = "#8a94a6";
      ctx.font = "11px sans-serif";
      ctx.fillText(String(Math.round(maxV * (1 - i / 3))), 4, y + 4);
    }

    const drawSeries = (key, color) => {
      ctx.strokeStyle = color;
      ctx.lineWidth = 2.2;
      ctx.beginPath();
      data.forEach((pt, idx) => {
        const x = padL + (data.length === 1 ? plotW / 2 : (idx / (data.length - 1)) * plotW);
        const y = padT + plotH - (Math.min(maxV, Number(pt[key] || 0)) / maxV) * plotH;
        if (idx === 0) ctx.moveTo(x, y);
        else ctx.lineTo(x, y);
      });
      ctx.stroke();
    };

    drawSeries("viewers", "#25f4ee");
    drawSeries("cpm", "#fe2c55");

    // Legend
    ctx.fillStyle = "#25f4ee";
    ctx.fillRect(w - 195, 6, 10, 10);
    ctx.fillStyle = "#e6edf3";
    ctx.font = "11px sans-serif";
    ctx.fillText(currentLang === "en" ? "Viewers" : "İzleyici", w - 180, 15);
    ctx.fillStyle = "#fe2c55";
    ctx.fillRect(w - 105, 6, 10, 10);
    ctx.fillStyle = "#e6edf3";
    ctx.fillText(currentLang === "en" ? "Msg/Min" : "Yorum/Dk", w - 90, 15);
  }

  function renderAnalytics(analytics) {
    if (!analytics) return;
    if (els.peakViewersVal) els.peakViewersVal.textContent = analytics.peakViewers ?? 0;
    if (els.totalMessagesVal) els.totalMessagesVal.textContent = analytics.totalMessages ?? 0;
    drawAnalyticsChart(analytics.series || []);

    if (!els.sessionHistoryWrap) return;
    const isEn = currentLang === "en";
    const hist = analytics.history || [];
    if (hist.length === 0) {
      els.sessionHistoryWrap.innerHTML = `<p class="empty-state">${isEn ? "No saved sessions yet." : "Henüz kaydedilmiş oturum yok."}</p>`;
      return;
    }
    els.sessionHistoryWrap.innerHTML = `
      <table class="history-table">
        <thead>
          <tr>
            <th>${isEn ? "Channel" : "Kanal"}</th>
            <th>${isEn ? "Duration" : "Süre"}</th>
            <th>${isEn ? "Peak Viewers" : "Zirve İzleyici"}</th>
            <th>💎 ${isEn ? "Diamonds" : "Elmas"}</th>
            <th>❤️ ${isEn ? "Likes" : "Beğeni"}</th>
            <th>💬 ${isEn ? "Messages" : "Mesaj"}</th>
          </tr>
        </thead>
        <tbody>
          ${hist
            .map((s) => {
              const durSec = Math.max(0, Math.round((s.endedAt || 0) - (s.startedAt || 0)));
              const mins = Math.floor(durSec / 60);
              const secs = durSec % 60;
              return `
                <tr>
                  <td><strong>${escapeHtml(s.channel)}</strong></td>
                  <td>${mins}m ${secs}s</td>
                  <td>${escapeHtml(s.peakViewers)}</td>
                  <td>${escapeHtml(s.totalDiamonds)}</td>
                  <td>${escapeHtml(s.totalLikes)}</td>
                  <td>${escapeHtml(s.totalMessages)}</td>
                </tr>`;
            })
            .join("")}
        </tbody>
      </table>`;
  }

  function renderWheel(wheel) {
    if (!wheel || !els.wheelItemsInput) return;
    const isEn = currentLang === "en";
    if (document.activeElement !== els.wheelItemsInput && !els.wheelItemsInput.dataset.edited) {
      els.wheelItemsInput.value = (wheel.items || []).join(", ");
    }
    if (els.wheelBadge) {
      els.wheelBadge.textContent = `${(wheel.items || []).length} ${isEn ? "slices" : "dilim"}`;
    }
    if (els.wheelLastResult) {
      els.wheelLastResult.textContent = wheel.winnerLabel
        ? `${isEn ? "Last Result" : "Son Sonuç"}: 🎡 ${wheel.winnerLabel} (${wheel.triggeredBy || "Streamer"})`
        : isEn
        ? "Wheel not spun yet."
        : "Henüz çark çevrilmedi.";
    }
  }

  function renderRewards(rewards) {
    if (!rewards || !els.rewardsList || !els.redemptionsList) return;
    const isEn = currentLang === "en";
    const items = rewards.items || [];
    const reds = rewards.redemptions || [];
    const pendingCnt = reds.filter((r) => r.status === "pending").length;
    if (els.rewardsBadge) {
      els.rewardsBadge.textContent = `${pendingCnt} ${isEn ? "pending" : "bekleyen"}`;
    }
    els.rewardsList.innerHTML =
      items.length > 0
        ? items
            .map(
              (r) => `
          <li class="top-item" style="gap: 8px; flex-wrap: wrap;">
            <div>
              <strong>${escapeHtml(r.title)}</strong> (${escapeHtml(r.cost)} pts)${r.alias ? ` · <code>!odul ${escapeHtml(r.alias)}</code>` : ""}
              ${r.obsScene ? `<div class="meta">OBS: ${escapeHtml(r.obsScene)}</div>` : ""}
            </div>
            <button type="button" class="btn btn-danger btn-sm rew-del-btn" data-id="${escapeHtml(r.id)}">${isEn ? "Delete" : "Sil"}</button>
          </li>`
            )
            .join("")
        : `<li class="empty-state">${isEn ? "No rewards configured yet." : "Henüz ödül tanımlanmadı."}</li>`;

    els.redemptionsList.innerHTML =
      reds.length > 0
        ? reds
            .map(
              (rd) => `
          <li class="top-item" style="gap: 8px; flex-wrap: wrap;">
            <div>
              <strong>${escapeHtml(rd.nickname)}</strong> → ${escapeHtml(rd.rewardTitle)} (-${escapeHtml(rd.cost)} pts)
              <span class="badge">${escapeHtml(rd.status)}</span>
            </div>
            ${
              rd.status === "pending"
                ? `<div class="control-actions">
                    <button type="button" class="btn btn-primary btn-sm red-act-btn" data-id="${escapeHtml(rd.id)}" data-status="done">✓</button>
                    <button type="button" class="btn btn-ghost btn-sm red-act-btn" data-id="${escapeHtml(rd.id)}" data-status="cancelled">✕</button>
                  </div>`
                : ""
            }
          </li>`
            )
            .join("")
        : `<li class="empty-state">${isEn ? "No pending redemptions." : "Bekleyen talep yok."}</li>`;
  }

  function renderAutomation(auto) {
    if (!auto) return;
    if (els.webhookStatusBadge) {
      els.webhookStatusBadge.textContent = auto.webhookStatus || (auto.discordConfigured ? "Ready" : "Not Configured");
    }
    if (els.slowModeInput && document.activeElement !== els.slowModeInput && !els.slowModeInput.dataset.edited) {
      els.slowModeInput.value = auto.slowModeSec ?? 0;
    }
    if (els.welcomeEnabledChk) els.welcomeEnabledChk.checked = Boolean(auto.welcomeEnabled);
    if (els.welcomeTplInput && document.activeElement !== els.welcomeTplInput && !els.welcomeTplInput.dataset.edited) {
      els.welcomeTplInput.value = auto.welcomeTemplate || "Hoş geldin {user}!";
    }
    if (els.dcLiveChk) els.dcLiveChk.checked = auto.discordNotifyLive !== false;
    if (els.dcGiftChk) els.dcGiftChk.checked = auto.discordNotifyBigGift !== false;
    if (els.dcSummaryChk) els.dcSummaryChk.checked = auto.discordNotifySummary !== false;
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
    renderPoll(snap.poll);
    renderGiveaway(snap.giveaway);
    renderModeration(snap.moderation);
    renderObs(snap.obs);
    renderPinned(snap.pinned);
    renderLoyalty(snap.loyalty);
    renderGiftRules(snap.giftRules);
    renderCustomCommands(snap.commands);
    renderTimers(snap.timers);
    renderAnalytics(snap.analytics);
    renderWheel(snap.wheel);
    renderRewards(snap.rewards);
    renderAutomation(snap.automation);
    if (snap.giftAlert && snap.giftAlert.seq && snap.giftAlert.seq !== lastGiftAlertSeq) {
      lastGiftAlertSeq = snap.giftAlert.seq;
      if (els.soundEnabledChk?.checked) {
        playPresetOrAudio(snap.giftAlert.sound || "chime", snap.giftAlert.customAudio || "");
      }
      if (els.ttsEnabledChk?.checked && snap.giftAlert.customText) {
        speakText(snap.giftAlert.customText);
      }
    }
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
          <div class="control-actions">
            <button type="button" class="btn btn-ghost btn-sm pin-item-btn" data-user="${escapeHtml(m.username || "Kullanıcı")}" data-text="${escapeHtml(m.message || "")}" data-kind="comment" title="OBS Overlay'e sabitle">📌</button>
            <span class="meta">Slot ${escapeHtml(m.slot)}</span>
          </div>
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
          <div class="control-actions">
            ${ev.kind === "newQuestion" || ev.kind === "newComment" ? `<button type="button" class="btn btn-ghost btn-sm pin-item-btn" data-user="${escapeHtml(ev.user || "İzleyici")}" data-text="${escapeHtml(ev.summary || "")}" data-kind="${escapeHtml(ev.kind)}">📌</button>` : ""}
            <span class="meta">${escapeHtml(ev.time || "")}</span>
          </div>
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
    if (localDemoState.poll.active) {
      if (Math.random() < 0.5) {
        localDemoState.poll.option1Votes += 1;
        comments.unshift("!1");
      } else {
        localDemoState.poll.option2Votes += 1;
        comments.unshift("!2");
      }
      const tot = localDemoState.poll.option1Votes + localDemoState.poll.option2Votes;
      localDemoState.poll.totalVotes = tot;
      localDemoState.poll.option1Pct = tot ? Math.floor((localDemoState.poll.option1Votes / tot) * 100) : 0;
      localDemoState.poll.option2Pct = tot ? Math.floor((localDemoState.poll.option2Votes / tot) * 100) : 0;
    }
    if (localDemoState.giveaway.active) {
      localDemoState.giveaway.entriesCount += 1;
    }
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
    const vcNum = Number(localDemoState.metrics.viewers);
    localDemoState.analytics.peakViewers = Math.max(localDemoState.analytics.peakViewers, vcNum);
    localDemoState.analytics.totalMessages += 1;
    localDemoState.analytics.series.push({
      time: now,
      viewers: vcNum,
      cpm: Number(localDemoState.metrics.commentsPerMin),
      lpm: Number(localDemoState.metrics.likesPerMin),
    });
    if (localDemoState.analytics.series.length > 30) localDemoState.analytics.series.shift();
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
          if (els.authBanner) {
            els.authBanner.classList.toggle("hidden", !data.authRequired);
          }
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
      localDemoState.poll = { active: false, question: "", option1: "Valorant", option1Votes: 0, option1Pct: 0, option2: "CS2", option2Votes: 0, option2Pct: 0, totalVotes: 0 };
      localDemoState.giveaway = { active: false, keyword: "!katil", entriesCount: 0, winner: "", winnerUserId: "" };
      localDemoState.moderation.filteredCount = 0;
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

  els.langToggleBtn?.addEventListener("click", () => {
    applyLanguage(currentLang === "tr" ? "en" : "tr");
  });

  els.pollForm?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const payload = {
      action: "start",
      question: els.pollQuestionInput.value.trim() || "Sıradaki oyun?",
      option1: els.pollOpt1Input.value.trim() || "Seçenek 1",
      option2: els.pollOpt2Input.value.trim() || "Seçenek 2",
    };
    if (!isLiveBackend) {
      localDemoState.poll = { active: true, question: payload.question, option1: payload.option1, option1Votes: 12, option1Pct: 60, option2: payload.option2, option2Votes: 8, option2Pct: 40, totalVotes: 20 };
      renderSnapshot(localDemoState);
      showToast("Demo anketi başlatıldı.");
      return;
    }
    try {
      const resp = await fetch(apiUrl("/api/poll"), { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) });
      const data = await resp.json().catch(() => ({}));
      if (resp.ok && data.snapshot) {
        renderSnapshot(data.snapshot);
        showToast("Canlı anket başlatıldı!");
      } else {
        showToast(data.error || "Anket başlatılamadı.");
      }
    } catch {
      showToast("Sunucuyla iletişim kurulamadı.");
    }
  });

  els.pollStopBtn?.addEventListener("click", async () => {
    if (!isLiveBackend) {
      localDemoState.poll.active = false;
      renderSnapshot(localDemoState);
      return;
    }
    try {
      const resp = await fetch(apiUrl("/api/poll"), { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ action: "stop" }) });
      const data = await resp.json().catch(() => ({}));
      if (resp.ok && data.snapshot) renderSnapshot(data.snapshot);
    } catch {
      showToast("Sunucuyla iletişim kurulamadı.");
    }
  });

  els.giveawayForm?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const keyword = els.giveawayKeywordInput.value.trim() || "!katil";
    if (!isLiveBackend) {
      localDemoState.giveaway = { active: true, keyword, entriesCount: 5, winner: "", winnerUserId: "" };
      renderSnapshot(localDemoState);
      showToast("Demo çekilişi başlatıldı.");
      return;
    }
    try {
      const resp = await fetch(apiUrl("/api/giveaway"), { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ action: "start", keyword }) });
      const data = await resp.json().catch(() => ({}));
      if (resp.ok && data.snapshot) {
        renderSnapshot(data.snapshot);
        showToast("Çekiliş başlatıldı!");
      } else {
        showToast(data.error || "Çekiliş başlatılamadı.");
      }
    } catch {
      showToast("Sunucuyla iletişim kurulamadı.");
    }
  });

  els.giveawayDrawBtn?.addEventListener("click", async () => {
    if (!isLiveBackend) {
      localDemoState.giveaway.active = false;
      localDemoState.giveaway.winner = "ZeynepTR";
      localDemoState.giveaway.winnerUserId = "1003";
      renderSnapshot(localDemoState);
      showToast("Demo kazananı seçildi!");
      return;
    }
    try {
      const resp = await fetch(apiUrl("/api/giveaway"), { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ action: "draw" }) });
      const data = await resp.json().catch(() => ({}));
      if (resp.ok && data.snapshot) {
        renderSnapshot(data.snapshot);
        showToast("Kazanan seçildi!");
      } else {
        showToast(data.error || "Henüz katılımcı yok.");
      }
    } catch {
      showToast("Sunucuyla iletişim kurulamadı.");
    }
  });

  els.giveawayStopBtn?.addEventListener("click", async () => {
    if (!isLiveBackend) {
      localDemoState.giveaway.active = false;
      localDemoState.giveaway.entriesCount = 0;
      renderSnapshot(localDemoState);
      return;
    }
    try {
      const resp = await fetch(apiUrl("/api/giveaway"), { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ action: "stop" }) });
      const data = await resp.json().catch(() => ({}));
      if (resp.ok && data.snapshot) renderSnapshot(data.snapshot);
    } catch {
      showToast("Sunucuyla iletişim kurulamadı.");
    }
  });

  els.modBlockedWordsInput?.addEventListener("input", () => { els.modBlockedWordsInput.dataset.edited = "1"; });
  els.moderationForm?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const payload = {
      blockedWords: els.modBlockedWordsInput.value,
      blockLinks: els.modBlockLinksChk.checked,
    };
    if (!isLiveBackend) {
      localDemoState.moderation.blockedWords = payload.blockedWords.split(",").map((s) => s.trim()).filter(Boolean);
      localDemoState.moderation.blockLinks = payload.blockLinks;
      renderSnapshot(localDemoState);
      showToast("Demo moderasyon filtresi güncellendi.");
      return;
    }
    try {
      const resp = await fetch(apiUrl("/api/moderation"), { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) });
      const data = await resp.json().catch(() => ({}));
      if (resp.ok && data.snapshot) {
        delete els.modBlockedWordsInput.dataset.edited;
        renderSnapshot(data.snapshot);
        showToast("Moderasyon filtresi kaydedildi.");
      } else {
        showToast(data.error || "Moderasyon kaydedilemedi.");
      }
    } catch {
      showToast("Sunucuyla iletişim kurulamadı.");
    }
  });

  [els.obsBigGiftSceneInput, els.obsBattleSceneInput].forEach((i) => {
    i?.addEventListener("input", () => { i.dataset.edited = "1"; });
  });
  els.obsWsForm?.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (!isLiveBackend) {
      showToast("OBS WebSocket yerel Python sunucusu gerektirir.");
      return;
    }
    try {
      const resp = await fetch(apiUrl("/api/obs"), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ action: "connect", url: els.obsUrlInput.value.trim(), password: els.obsPwInput.value }),
      });
      const data = await resp.json().catch(() => ({}));
      if (resp.ok && data.snapshot) {
        renderSnapshot(data.snapshot);
        showToast("OBS WebSocket bağlantısı başlatıldı.");
      }
    } catch {
      showToast("Sunucuyla iletişim kurulamadı.");
    }
  });

  els.obsSaveRulesBtn?.addEventListener("click", async () => {
    if (!isLiveBackend) return;
    try {
      const resp = await fetch(apiUrl("/api/obs"), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          action: "rules",
          rules: {
            bigGiftScene: els.obsBigGiftSceneInput.value.trim(),
            battleScene: els.obsBattleSceneInput.value.trim(),
            allowSceneCommand: els.obsAllowCmdChk.checked,
          },
        }),
      });
      const data = await resp.json().catch(() => ({}));
      if (resp.ok && data.snapshot) {
        delete els.obsBigGiftSceneInput.dataset.edited;
        delete els.obsBattleSceneInput.dataset.edited;
        renderSnapshot(data.snapshot);
        showToast("OBS otomasyon kuralları kaydedildi.");
      }
    } catch {
      showToast("Sunucuyla iletişim kurulamadı.");
    }
  });

  els.obsDisconnectBtn?.addEventListener("click", async () => {
    if (!isLiveBackend) return;
    try {
      const resp = await fetch(apiUrl("/api/obs"), { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ action: "disconnect" }) });
      const data = await resp.json().catch(() => ({}));
      if (resp.ok && data.snapshot) renderSnapshot(data.snapshot);
    } catch {
      showToast("Sunucuyla iletişim kurulamadı.");
    }
  });

  els.obsScenesList?.addEventListener("click", async (e) => {
    const btn = e.target.closest(".obs-scene-btn");
    if (!btn || !isLiveBackend) return;
    const sceneName = btn.getAttribute("data-scene");
    if (!sceneName) return;
    try {
      const resp = await fetch(apiUrl("/api/obs"), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ action: "switchscene", sceneName }),
      });
      const data = await resp.json().catch(() => ({}));
      if (resp.ok && data.snapshot) {
        renderSnapshot(data.snapshot);
        showToast(`OBS Sahnesi: ${sceneName}`);
      }
    } catch {
      showToast("OBS sahnesi değiştirilemedi.");
    }
  });

  document.querySelectorAll(".ov-opt").forEach((c) => c.addEventListener("change", updateOverlayBuilderUrl));
  els.ovTtsOpt?.addEventListener("change", updateOverlayBuilderUrl);
  els.ovSoundOpt?.addEventListener("change", updateOverlayBuilderUrl);
  els.ovMultiGoalOpt?.addEventListener("change", updateOverlayBuilderUrl);
  els.ovThemeOpt?.addEventListener("change", updateOverlayBuilderUrl);
  els.ovFontOpt?.addEventListener("change", updateOverlayBuilderUrl);
  els.ovAccentOpt?.addEventListener("input", updateOverlayBuilderUrl);
  els.ovScaleOpt?.addEventListener("input", updateOverlayBuilderUrl);
  els.testFxBtn?.addEventListener("click", async () => {
    if (!isLiveBackend) {
      showToast("Demo: Konfeti FX tetiklendi!");
      return;
    }
    try {
      const resp = await fetch(apiUrl("/api/fx"), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ kind: "confetti" }),
      });
      const data = await resp.json().catch(() => ({}));
      if (resp.ok && data.snapshot) {
        renderSnapshot(data.snapshot);
        showToast("Konfeti FX gönderildi!");
      }
    } catch {
      showToast("Konfeti FX gönderilemedi.");
    }
  });
  els.copyOverlayUrlBtn?.addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(els.generatedOverlayUrl.value);
      showToast("OBS Overlay URL kopyalandı!");
    } catch {
      showToast(els.generatedOverlayUrl.value);
    }
  });

  async function pinMessageRequest(user, text, kind = "comment") {
    if (!isLiveBackend) {
      localDemoState.pinned = { active: true, user, text, kind, avatar: "" };
      renderSnapshot(localDemoState);
      showToast("Demo mesajı sabitlendi!");
      return;
    }
    try {
      const resp = await fetch(apiUrl("/api/pin"), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ action: "pin", user, text, kind }),
      });
      const data = await resp.json().catch(() => ({}));
      if (resp.ok && data.snapshot) {
        renderSnapshot(data.snapshot);
        showToast("Mesaj OBS Overlay'e sabitlendi!");
      }
    } catch {
      showToast("Mesaj sabitlenemedi.");
    }
  }

  document.addEventListener("click", async (e) => {
    const pinBtn = e.target.closest(".pin-item-btn");
    if (pinBtn) {
      await pinMessageRequest(
        pinBtn.getAttribute("data-user") || "İzleyici",
        pinBtn.getAttribute("data-text") || "",
        pinBtn.getAttribute("data-kind") || "comment"
      );
      return;
    }
    const testBtn = e.target.closest(".gr-test-btn");
    if (testBtn) {
      const id = testBtn.getAttribute("data-id");
      if (!isLiveBackend) {
        const r = localDemoState.giftRules.find((x) => x.id === id);
        if (r) {
          playPresetOrAudio(r.soundPreset, r.customAudio);
          showToast(`Test: ${r.ttsTemplate}`);
        }
        return;
      }
      try {
        const resp = await fetch(apiUrl("/api/gift-rules"), {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ action: "test", id }),
        });
        const data = await resp.json().catch(() => ({}));
        if (resp.ok && data.snapshot) {
          renderSnapshot(data.snapshot);
          showToast("Hediye kuralı test edildi!");
        }
      } catch {
        showToast("Kural test edilemedi.");
      }
      return;
    }
    const delBtn = e.target.closest(".gr-del-btn");
    if (delBtn) {
      const id = delBtn.getAttribute("data-id");
      if (!isLiveBackend) {
        localDemoState.giftRules = localDemoState.giftRules.filter((x) => x.id !== id);
        renderSnapshot(localDemoState);
        return;
      }
      try {
        const resp = await fetch(apiUrl("/api/gift-rules"), {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ action: "delete", id }),
        });
        const data = await resp.json().catch(() => ({}));
        if (resp.ok && data.snapshot) renderSnapshot(data.snapshot);
      } catch {
        showToast("Kural silinemedi.");
      }
    }
  });

  els.unpinMsgBtn?.addEventListener("click", async () => {
    if (!isLiveBackend) {
      localDemoState.pinned = { active: false, kind: "comment", user: "", text: "", avatar: "" };
      renderSnapshot(localDemoState);
      return;
    }
    try {
      const resp = await fetch(apiUrl("/api/pin"), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ action: "unpin" }),
      });
      const data = await resp.json().catch(() => ({}));
      if (resp.ok && data.snapshot) renderSnapshot(data.snapshot);
    } catch {
      showToast("Sabitleme kaldırılamadı.");
    }
  });

  els.loyaltyAddForm?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const user = els.loyaltyUserInput.value.trim();
    const points = Math.max(1, Number(els.loyaltyPtsInput.value || 50));
    if (!user) return;
    if (!isLiveBackend) {
      const existing = localDemoState.loyalty.top.find((r) => r.nickname === user);
      if (existing) existing.points += points;
      else localDemoState.loyalty.top.push({ user_key: user, nickname: user, points });
      localDemoState.loyalty.top.sort((a, b) => b.points - a.points);
      localDemoState.loyalty.totalUsers = localDemoState.loyalty.top.length;
      renderSnapshot(localDemoState);
      els.loyaltyUserInput.value = "";
      return;
    }
    try {
      const resp = await fetch(apiUrl("/api/loyalty"), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ action: "add", user, points }),
      });
      const data = await resp.json().catch(() => ({}));
      if (resp.ok && data.snapshot) {
        els.loyaltyUserInput.value = "";
        renderSnapshot(data.snapshot);
        showToast("Sadakat puanı eklendi.");
      }
    } catch {
      showToast("Puan eklenemedi.");
    }
  });

  els.loyaltyResetBtn?.addEventListener("click", async () => {
    if (!isLiveBackend) {
      localDemoState.loyalty = { top: [], totalUsers: 0 };
      renderSnapshot(localDemoState);
      return;
    }
    try {
      const resp = await fetch(apiUrl("/api/loyalty"), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ action: "reset" }),
      });
      const data = await resp.json().catch(() => ({}));
      if (resp.ok && data.snapshot) {
        renderSnapshot(data.snapshot);
        showToast("Tüm sadakat puanları sıfırlandı.");
      }
    } catch {
      showToast("Puanlar sıfırlanamadı.");
    }
  });

  function readFileAsDataUrl(file) {
    return new Promise((resolve, reject) => {
      if (!file) return resolve("");
      if (file.size > 450 * 1024) {
        return reject(new Error("Ses dosyası 450KB'dan küçük olmalı."));
      }
      const reader = new FileReader();
      reader.onload = () => resolve(String(reader.result || ""));
      reader.onerror = () => reject(new Error("Dosya okunamadı."));
      reader.readAsDataURL(file);
    });
  }

  els.giftRuleForm?.addEventListener("submit", async (e) => {
    e.preventDefault();
    let customAudio = "";
    try {
      customAudio = await readFileAsDataUrl(els.grAudioFileInput?.files?.[0]);
    } catch (err) {
      showToast(err.message);
      return;
    }
    const rule = {
      id: `rule_${Date.now()}`,
      giftName: els.grGiftNameInput.value.trim(),
      minDiamonds: Math.max(1, Number(els.grMinDiamondsInput.value || 1)),
      ttsTemplate: els.grTtsInput.value.trim() || "{user} {count}x {gift} gönderdi!",
      soundPreset: els.grSoundSelect.value || "chime",
      customAudio,
      obsScene: els.grObsSceneInput.value.trim(),
    };
    if (!isLiveBackend) {
      localDemoState.giftRules.unshift(rule);
      renderSnapshot(localDemoState);
      showToast("Demo hediye kuralı eklendi!");
      return;
    }
    try {
      const resp = await fetch(apiUrl("/api/gift-rules"), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ action: "save", rule }),
      });
      const data = await resp.json().catch(() => ({}));
      if (resp.ok && data.snapshot) {
        if (els.grAudioFileInput) els.grAudioFileInput.value = "";
        renderSnapshot(data.snapshot);
        showToast("Hediye kuralı kaydedildi!");
      }
    } catch {
      showToast("Kural kaydedilemedi.");
    }
  });

  els.customCmdForm?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const command = els.cmdNameInput.value.trim().replace(/^!/, "");
    const response = els.cmdRespInput.value.trim();
    if (!command || !response) return;
    const cooldown = Math.max(0, Number(els.cmdCooldownInput.value || 5));
    const showOverlay = Boolean(els.cmdOverlayOpt?.checked);
    if (!isLiveBackend) {
      localDemoState.commands.push({ command, response, cooldown, showOverlay });
      els.cmdNameInput.value = "";
      els.cmdRespInput.value = "";
      renderSnapshot(localDemoState);
      return;
    }
    try {
      const resp = await fetch(apiUrl("/api/commands"), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ action: "save", command, response, cooldown, showOverlay }),
      });
      const data = await resp.json().catch(() => ({}));
      if (resp.ok && data.snapshot) {
        els.cmdNameInput.value = "";
        els.cmdRespInput.value = "";
        renderSnapshot(data.snapshot);
        showToast(`!${command} komutu kaydedildi!`);
      }
    } catch {
      showToast("Komut kaydedilemedi.");
    }
  });

  els.timerForm?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const title = els.timerTitleInput.value.trim() || "Duyuru";
    const message = els.timerMessageInput.value.trim();
    if (!message) return;
    const intervalSec = Math.max(10, Number(els.timerIntervalInput.value || 180));
    const enabled = Boolean(els.timerEnabledOpt?.checked);
    const timer = { id: `timer_${Date.now()}`, title, message, intervalSec, enabled };
    if (!isLiveBackend) {
      localDemoState.timers.push(timer);
      els.timerMessageInput.value = "";
      renderSnapshot(localDemoState);
      return;
    }
    try {
      const resp = await fetch(apiUrl("/api/timers"), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ action: "save", timer }),
      });
      const data = await resp.json().catch(() => ({}));
      if (resp.ok && data.snapshot) {
        els.timerMessageInput.value = "";
        renderSnapshot(data.snapshot);
        showToast("Zamanlı duyuru kaydedildi!");
      }
    } catch {
      showToast("Duyuru kaydedilemedi.");
    }
  });

  els.sendNowTimerBtn?.addEventListener("click", async () => {
    const title = els.timerTitleInput.value.trim() || "Duyuru";
    const message = els.timerMessageInput.value.trim();
    if (!message || !isLiveBackend) return;
    try {
      const resp = await fetch(apiUrl("/api/timers"), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ action: "trigger", title, message }),
      });
      const data = await resp.json().catch(() => ({}));
      if (resp.ok && data.snapshot) {
        renderSnapshot(data.snapshot);
        showToast("Duyuru Overlay'e gönderildi!");
      }
    } catch {
      showToast("Duyuru gönderilemedi.");
    }
  });

  els.saveSessionBtn?.addEventListener("click", async () => {
    if (!isLiveBackend) {
      localDemoState.analytics.history.unshift({
        id: `demo_${Date.now()}`,
        channel: localDemoState.username,
        startedAt: Date.now() / 1000 - 300,
        endedAt: Date.now() / 1000,
        peakViewers: localDemoState.analytics.peakViewers,
        totalLikes: Number(localDemoState.metrics.likes),
        totalDiamonds: Number(localDemoState.metrics.totalDiamonds),
        totalMessages: localDemoState.analytics.totalMessages,
      });
      renderSnapshot(localDemoState);
      return;
    }
    try {
      const resp = await fetch(apiUrl("/api/sessions"), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ action: "save" }),
      });
      const data = await resp.json().catch(() => ({}));
      if (resp.ok && data.snapshot) {
        renderSnapshot(data.snapshot);
        showToast("Yayın oturumu geçmişe kaydedildi!");
      }
    } catch {
      showToast("Oturum kaydedilemedi.");
    }
  });

  els.clearSessionsBtn?.addEventListener("click", async () => {
    if (!isLiveBackend) {
      localDemoState.analytics.history = [];
      renderSnapshot(localDemoState);
      return;
    }
    try {
      const resp = await fetch(apiUrl("/api/sessions"), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ action: "clear" }),
      });
      const data = await resp.json().catch(() => ({}));
      if (resp.ok && data.snapshot) {
        renderSnapshot(data.snapshot);
        showToast("Oturum geçmişi temizlendi.");
      }
    } catch {
      showToast("Geçmiş temizlenemedi.");
    }
  });

  document.addEventListener("click", async (e) => {
    const cmdDel = e.target.closest(".cmd-del-btn");
    if (cmdDel) {
      const command = cmdDel.getAttribute("data-cmd");
      if (!isLiveBackend) {
        localDemoState.commands = localDemoState.commands.filter((c) => c.command !== command);
        renderSnapshot(localDemoState);
        return;
      }
      const resp = await fetch(apiUrl("/api/commands"), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ action: "delete", command }),
      });
      const data = await resp.json().catch(() => ({}));
      if (resp.ok && data.snapshot) renderSnapshot(data.snapshot);
      return;
    }
    const timerDel = e.target.closest(".timer-del-btn");
    if (timerDel) {
      const id = timerDel.getAttribute("data-id");
      if (!isLiveBackend) {
        localDemoState.timers = localDemoState.timers.filter((t) => t.id !== id);
        renderSnapshot(localDemoState);
        return;
      }
      const resp = await fetch(apiUrl("/api/timers"), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ action: "delete", id }),
      });
      const data = await resp.json().catch(() => ({}));
      if (resp.ok && data.snapshot) renderSnapshot(data.snapshot);
      return;
    }
      const timerTrig = e.target.closest(".timer-trig-btn");
    if (timerTrig && isLiveBackend) {
      const id = timerTrig.getAttribute("data-id");
      const resp = await fetch(apiUrl("/api/timers"), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ action: "trigger", id }),
      });
      const data = await resp.json().catch(() => ({}));
      if (resp.ok && data.snapshot) {
        renderSnapshot(data.snapshot);
        showToast("Duyuru gönderildi!");
      }
      return;
    }
    const rewDel = e.target.closest(".rew-del-btn");
    if (rewDel) {
      const id = rewDel.getAttribute("data-id");
      if (!isLiveBackend) {
        localDemoState.rewards.items = localDemoState.rewards.items.filter((r) => r.id !== id);
        renderSnapshot(localDemoState);
        return;
      }
      const resp = await fetch(apiUrl("/api/rewards"), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ action: "delete", id }),
      });
      const data = await resp.json().catch(() => ({}));
      if (resp.ok && data.snapshot) renderSnapshot(data.snapshot);
      return;
    }
    const redAct = e.target.closest(".red-act-btn");
    if (redAct) {
      const id = redAct.getAttribute("data-id");
      const status = redAct.getAttribute("data-status") || "done";
      if (!isLiveBackend) {
        const hit = localDemoState.rewards.redemptions.find((r) => r.id === id);
        if (hit) hit.status = status;
        renderSnapshot(localDemoState);
        return;
      }
      const resp = await fetch(apiUrl("/api/rewards"), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ action: "resolve", id, status }),
      });
      const data = await resp.json().catch(() => ({}));
      if (resp.ok && data.snapshot) renderSnapshot(data.snapshot);
    }
  });

  els.wheelItemsInput?.addEventListener("input", () => {
    els.wheelItemsInput.dataset.edited = "1";
  });

  els.wheelForm?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const items = els.wheelItemsInput.value.split(",").map((s) => s.trim()).filter(Boolean);
    if (items.length < 2) {
      showToast("En az 2 dilim girin.");
      return;
    }
    delete els.wheelItemsInput.dataset.edited;
    if (!isLiveBackend) {
      localDemoState.wheel.items = items;
      renderSnapshot(localDemoState);
      return;
    }
    const resp = await fetch(apiUrl("/api/wheel"), {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ action: "set_items", items }),
    });
    const data = await resp.json().catch(() => ({}));
    if (resp.ok && data.snapshot) {
      renderSnapshot(data.snapshot);
      showToast("Çark dilimleri kaydedildi!");
    }
  });

  els.spinWheelBtn?.addEventListener("click", async () => {
    if (!isLiveBackend) {
      const items = localDemoState.wheel.items || ["A", "B"];
      const idx = Math.floor(Math.random() * items.length);
      localDemoState.wheel = {
        seq: (localDemoState.wheel.seq || 0) + 1,
        items,
        winnerIndex: idx,
        winnerLabel: items[idx],
        triggeredBy: "Demo",
      };
      renderSnapshot(localDemoState);
      showToast(`🎡 ${items[idx]}`);
      return;
    }
    const resp = await fetch(apiUrl("/api/wheel"), {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ action: "spin", triggeredBy: "Dashboard" }),
    });
    const data = await resp.json().catch(() => ({}));
    if (resp.ok && data.snapshot) {
      renderSnapshot(data.snapshot);
      showToast(`🎡 ${data.snapshot.wheel?.winnerLabel || ""}`);
    }
  });

  els.rewardForm?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const title = els.rewardTitleInput.value.trim();
    if (!title) return;
    const reward = {
      id: `rew_${Date.now()}`,
      title,
      cost: Math.max(1, Number(els.rewardCostInput.value || 100)),
      alias: els.rewardAliasInput.value.trim().replace(/^!/, ""),
      obsScene: els.rewardSceneInput.value.trim(),
      enabled: true,
    };
    if (!isLiveBackend) {
      localDemoState.rewards.items.push(reward);
      els.rewardTitleInput.value = "";
      els.rewardAliasInput.value = "";
      renderSnapshot(localDemoState);
      return;
    }
    const resp = await fetch(apiUrl("/api/rewards"), {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ action: "save", reward }),
    });
    const data = await resp.json().catch(() => ({}));
    if (resp.ok && data.snapshot) {
      els.rewardTitleInput.value = "";
      els.rewardAliasInput.value = "";
      renderSnapshot(data.snapshot);
      showToast("Ödül mağazaya eklendi!");
    }
  });

  els.exportSessionsCsvBtn?.addEventListener("click", () => {
    if (isLiveBackend) {
      window.open(apiUrl("/api/sessions.csv"), "_blank", "noopener");
      return;
    }
    const rows = ["session_id,channel,started_at,ended_at,peak_viewers,total_diamonds,total_likes,total_messages"];
    (localDemoState.analytics.history || []).forEach((s) => {
      rows.push([s.id, s.channel, s.startedAt, s.endedAt, s.peakViewers, s.totalDiamonds, s.totalLikes, s.totalMessages].join(","));
    });
    const blob = new Blob([rows.join("\n")], { type: "text/csv;charset=utf-8" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = "tiktok-sessions-history.csv";
    a.click();
  });

  els.ovVolOpt?.addEventListener("input", updateOverlayBuilderUrl);
  els.ovTtsRateOpt?.addEventListener("input", updateOverlayBuilderUrl);
  els.toggleOverlayPreviewBtn?.addEventListener("click", () => {
    if (!els.overlayPreviewBox || !els.overlayPreviewFrame) return;
    const willShow = els.overlayPreviewBox.classList.contains("hidden");
    els.overlayPreviewBox.classList.toggle("hidden", !willShow);
    if (willShow) {
      els.overlayPreviewFrame.src = els.openGeneratedOverlayBtn?.href || "./overlay.html";
    } else {
      els.overlayPreviewFrame.src = "about:blank";
    }
  });

  els.authForm?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const tok = (els.apiTokenInput?.value || "").trim();
    if (!tok) return;
    apiToken = tok;
    localStorage.setItem(TOKEN_KEY, tok);
    try {
      const resp = await fetch(apiUrl("/api/auth"), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ token: tok }),
      });
      if (resp.ok) {
        els.authBanner?.classList.add("hidden");
        showToast("API Token doğrulandı!");
      } else {
        showToast("Geçersiz API Token!");
      }
    } catch {
      showToast("Token doğrulanamadı.");
    }
  });

  els.slowModeInput?.addEventListener("input", () => { els.slowModeInput.dataset.edited = "1"; });
  els.welcomeTplInput?.addEventListener("input", () => { els.welcomeTplInput.dataset.edited = "1"; });

  els.automationForm?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const payload = {
      action: "save",
      slowModeSec: Math.max(0, Number(els.slowModeInput?.value || 0)),
      welcomeEnabled: Boolean(els.welcomeEnabledChk?.checked),
      welcomeTemplate: (els.welcomeTplInput?.value || "").trim() || "Hoş geldin {user}!",
      discordWebhookUrl: (els.discordWebhookInput?.value || "").trim(),
      discordNotifyLive: Boolean(els.dcLiveChk?.checked),
      discordNotifyBigGift: Boolean(els.dcGiftChk?.checked),
      discordNotifySummary: Boolean(els.dcSummaryChk?.checked),
    };
    if (els.slowModeInput) delete els.slowModeInput.dataset.edited;
    if (els.welcomeTplInput) delete els.welcomeTplInput.dataset.edited;
    if (!isLiveBackend) {
      localDemoState.automation = { ...localDemoState.automation, ...payload, discordConfigured: Boolean(payload.discordWebhookUrl) };
      renderSnapshot(localDemoState);
      showToast("Demo otomasyon ayarları güncellendi.");
      return;
    }
    const resp = await fetch(apiUrl("/api/automation"), {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const data = await resp.json().catch(() => ({}));
    if (resp.ok && data.snapshot) {
      renderSnapshot(data.snapshot);
      showToast("Otomasyon ve Webhook ayarları kaydedildi!");
    } else {
      showToast(data.error || "Kaydedilemedi.");
    }
  });

  els.testWebhookBtn?.addEventListener("click", async () => {
    if (!isLiveBackend) {
      showToast("Demo: Discord Webhook testi sadece canlı sunucuda gönderilir.");
      return;
    }
    const resp = await fetch(apiUrl("/api/automation"), {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        action: "test_webhook",
        discordWebhookUrl: (els.discordWebhookInput?.value || "").trim(),
      }),
    });
    const data = await resp.json().catch(() => ({}));
    if (resp.ok && data.snapshot) {
      renderSnapshot(data.snapshot);
      showToast("Discord Webhook test mesajı gönderildi!");
    } else {
      showToast(data.error || "Webhook test başarısız.");
    }
  });

  els.downloadBackupBtn?.addEventListener("click", async () => {
    if (!isLiveBackend) {
      const blob = new Blob([JSON.stringify(localDemoState, null, 2)], { type: "application/json" });
      const a = document.createElement("a");
      a.href = URL.createObjectURL(blob);
      a.download = "tiktok-live-backup.json";
      a.click();
      return;
    }
    try {
      const resp = await fetch(apiUrl("/api/backup.json"));
      if (!resp.ok) {
        showToast("Yedek indirilemedi (yetki kontrol edin).");
        return;
      }
      const blob = await resp.blob();
      const a = document.createElement("a");
      a.href = URL.createObjectURL(blob);
      a.download = "tiktok-live-backup.json";
      a.click();
    } catch {
      showToast("Yedek indirilemedi.");
    }
  });

  els.restoreBackupBtn?.addEventListener("click", async () => {
    const file = els.restoreFileInput?.files?.[0];
    if (!file) {
      showToast("Önce bir .json yedek dosyası seçin.");
      return;
    }
    try {
      const parsed = JSON.parse(await file.text());
      if (!isLiveBackend) {
        showToast("Demo: Yedek JSON doğrulandı.");
        return;
      }
      const resp = await fetch(apiUrl("/api/restore"), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ backup: parsed }),
      });
      const data = await resp.json().catch(() => ({}));
      if (resp.ok && data.snapshot) {
        renderSnapshot(data.snapshot);
        showToast("Yedek başarıyla geri yüklendi!");
      } else {
        showToast(data.error || "Yedek yüklenemedi.");
      }
    } catch {
      showToast("Geçersiz JSON yedek dosyası.");
    }
  });

  (async () => {
    applyLanguage(currentLang);
    await detectBackend();
    updateOverlayBuilderUrl();
    await loadCatalog();
  })();
})();
