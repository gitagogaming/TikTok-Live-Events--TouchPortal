# TikTok Live Events
Connect to a TikTok Live Stream & Receive Events and Full Chat Details
![image](https://github.com/gitagogaming/TikTok-Live-Events--TouchPortal/assets/76603653/cb59acf0-e6e5-4e99-91d3-ff001a75184d)

![image](https://github.com/gitagogaming/TikTok-Live-Events--TouchPortal/assets/76603653/5be10c6f-5628-4792-a8b7-e16daa5eaea3)

## Features
- **Stream Metrics & Status:** Plugin connection status, live Share URL, viewer count, like count, follower count, and Top 5 Viewers (name, user ID, coins given).
- **Recent Chat Messages (Message 1–5):** Stores the last 5 chat messages with each sender's `Username`, `UserID`, `Message`, `Followers`, `FollowerRole`, and `Avatar`.
- **Supported TouchPortal Events & States:**
  - `New Follower`
  - `New Like` (`TimesLiked`)
  - `New Share` & `New More Share` (`Amount`)
  - `New Comment` (`Message`)
  - `New Gift` (`TotalGifts`, `GiftID`, `GiftName`, `DiamondCount`)
  - `New Join` (`ThroughShare`)
  - `New Envelope` (`Coins`)
  - `New Emote` (`EmoteID`, `EmoteImage`)
  - `New Question` (`Question`)
  - `User Ranking Update` (`Name`, `UserID`, `Rank`, `Label`)
  - `Stream Ranking Update` (`Type`, `Rank`, `Label`)
  - `Mic Battle Started` / `Mic Battle Updated` (`Status`, `Users`, `Host1`/`Host2` `UserID` & `Points`)

## Settings & Actions
- **TikTok Username:** Target TikTok creator username.
- **Auto Connect:** Set to `True` to automatically connect when TouchPortal starts.
- **Enable Web Dashboard / Web Dashboard Port:** Set `Enable Web Dashboard` to `True` to automatically start the live web dashboard & OBS overlay on the configured port (default `8080`) when TouchPortal starts.
- **Big Gift Diamond Threshold / Chat Command Cooldown (sec):** Configure minimum diamonds for `Big Gift` alerts (default `100`) and per-command cooldown in seconds (default `3`).
- **Actions:**
  - `TikTok | Connect / Disconnect`
  - `TikTok | Set Username`
  - `TikTok | Clear Chat & Session`
  - `TikTok | Trigger Test Event` (`Comment`, `Follower`, `Like`, `Gift`, `Share`, `Command`, `BigGift`)
  - `TikTok | Set Live Goal` (`Diamonds`, `Followers`, `Likes`)
  - `TikTok | Reset Session Leaderboard`

## Web Paneli, OBS Overlay & Bulut (Docker / Render)
- **Canlı Web Paneli:** `python3 web_server.py --port 8080` (veya TouchPortal ile birlikte `python3 main.py --web`) ile başlatılır; canlı sohbet, Top 5 izleyici, yayın hedefleri (Live Goals), oturum lider tablosu (En Çok Elmas / En Çok Mesaj), tarayıcı içi TTS & uyarı sesleri, oturum elmas/yorum-hızı/beğeni-hızı istatistikleri, SSE event akışı ve JSON/CSV dışa aktarım sunar.
- **OBS Browser Source Overlay (`docs/overlay.html`):** Şeffaf arka planlı OBS yayın ekranı (`?hide=chat|top|stats|alerts|goals|leaderboard`, `?tts=1`, `?sound=1`, `?backend=https://...`, `?demo=1` parametrelerini destekler).
- **Örnek TouchPortal Sayfası:** `Sample-Pages/TikTok-Live-v107-sample.tpz2` ile yeni aksiyon ve state'leri TouchPortal'a tek tıkla içe aktarabilirsiniz.
- **GitHub Pages (`docs/`):** Statik katalog + Demo Simülatörü sunar; "Uzak Python Sunucusu URL" alanıyla çalışan bir `web_server.py` örneğine doğrudan bağlanabilir.
- **Docker / Render:** `Dockerfile` ve `render.yaml` ile bulut sunucularında tek komutla çalıştırılabilir (`docker build -t tiktok-live-web . && docker run -p 8080:8080 tiktok-live-web`).

## GitHub Actions Otomasyonu
- **`.github/workflows/ci.yml`:** Her push ve PR'da Python testlerini, `entry.tp` doğrulamasını ve `docs/data/plugin-catalog.json` güncel kontrolünü çalıştırır.
- **`.github/workflows/pages.yml`:** Python ile `scripts/generate_web_data.py` çalıştırıp `docs/` arayüzünü GitHub Pages'e yayınlar.
- **`.github/workflows/build.yml`:** Windows, macOS ve Linux için `.tpp` eklenti paketlerini derler.

## Development & Testing
```bash
pip install -r requirements.txt
python3 -m unittest discover -s tests -v
tppsdk -g TPPEntry.py -o entry.tp
tppsdk -v entry.tp
python3 scripts/generate_web_data.py
python3 web_server.py --port 8080
python3 build.py
```
