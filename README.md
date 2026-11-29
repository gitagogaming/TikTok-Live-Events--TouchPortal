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
- **Action — `TikTok | Connect / Disconnect`:** Manually connect or disconnect from the configured TikTok Live chat.

## Development & Testing
```bash
pip install -r requirements.txt
python3 -m unittest discover -s tests -v
tppsdk -g TPPEntry.py -o entry.tp
tppsdk -v entry.tp
python3 build.py
```
