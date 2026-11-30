## TikTok Live Events

import asyncio
import base64
import random
import re
import sys
import threading
import time
import types
import webbrowser
from argparse import ArgumentParser
from collections import deque
from typing import Callable, Dict, List, Optional

import requests
import TouchPortalAPI as TP
from TouchPortalAPI.logger import Logger
from TikTokLive import TikTokLiveClient
from TikTokLive.types import (
    AlreadyConnected,
    AlreadyConnecting,
    FailedConnection,
    FailedFetchRoomInfo,
    FailedHTTPRequest,
    FailedParseUserHTML,
    InitialCursorMissing,
    LiveNotFound,
    SignatureRateLimitReached,
    WebsocketConnectionFailed,
)
from TikTokLive.types.events import (
    CommentEvent,
    ConnectEvent,
    DisconnectEvent,
    EmoteEvent,
    EnvelopeEvent,
    FollowEvent,
    GiftEvent,
    IntroMessageEvent,
    JoinEvent,
    LikeEvent,
    LiveEndEvent,
    MicBattleStartEvent,
    MicBattleUpdateEvent,
    MoreShareEvent,
    QuestionEvent,
    RankingUpdateEvent,
    ShareEvent,
    UserRankingUpdateEvent,
    ViewerUpdateEvent,
)

from TPPEntry import PLUGIN_ID, PLUGIN_NAME, TP_PLUGIN_INFO, __version__
from obs_client import OBSWebSocketClient
from storage import StreamDatabase
from update_check import GITHUB_PLUGIN_NAME, GITHUB_USER_NAME, plugin_update_check

g_log = Logger(name=PLUGIN_ID)
latest_update_tag: Optional[str] = None

try:
    TPClient = TP.Client(
        pluginId=PLUGIN_ID,
        sleepPeriod=0.05,
        autoClose=True,
        checkPluginId=True,
        maxWorkers=4,
        updateStatesOnBroadcast=False,
    )
except Exception as e:
    sys.exit(f"Could not create TP Client, exiting. Error was:\n{repr(e)}")


def _extract_avatar_url(user) -> Optional[str]:
    avatar = getattr(user, "avatar", None)
    urls = getattr(avatar, "urls", None) or []
    for url in urls:
        if "shrink" not in url.lower():
            return url
    return urls[0] if urls else None


def convert_image_to_base64(image_url: str) -> Optional[str]:
    try:
        response = requests.get(image_url, timeout=5)
        if response.status_code == 200:
            return base64.b64encode(response.content).decode("ascii")
        g_log.warning(f"Failed to download image from {image_url}. Status Code: {response.status_code}")
        return None
    except requests.RequestException as e:
        g_log.warning(f"Error downloading image from {image_url}: {e}")
        return None


STATE_OBSERVERS: List[Callable[[str, str], None]] = []


def _notify_observers(state_id: str, value: str) -> None:
    for cb in list(STATE_OBSERVERS):
        try:
            cb(state_id, value)
        except Exception as e:
            g_log.debug(f"State observer error: {e}")


def _emit_tp_state(state_id: str, value: str) -> None:
    try:
        is_conn_fn = getattr(TPClient, "isConnected", None)
        if not callable(is_conn_fn) or is_conn_fn():
            TPClient.stateUpdate(state_id, value)
    except Exception as e:
        g_log.debug(f"TP stateUpdate skipped for {state_id}: {e}")
    _notify_observers(state_id, value)


def _safe_update_state(state_id: str, value) -> None:
    _emit_tp_state(state_id, "" if value is None else str(value))


def _format_tiktok_error(exc: Exception) -> str:
    """Unwrap chained exceptions (e.g. FailedFetchRoomInfo -> ConnectError) for clear diagnostics."""
    parts: List[str] = []
    seen = set()
    cur: Optional[BaseException] = exc
    while cur is not None and id(cur) not in seen:
        seen.add(id(cur))
        msg = str(cur).strip() or type(cur).__name__
        if msg not in parts:
            parts.append(f"{type(cur).__name__}: {msg}" if parts else msg)
        cur = cur.__cause__ or cur.__context__
    return " | ".join(parts) if parts else type(exc).__name__


class TikTok_Client:
    def __init__(self, db_path: Optional[str] = None) -> None:
        self.tiktok: Optional[TikTokLiveClient] = None
        self.isalive: bool = False
        self.startup: bool = False
        self.Username: Optional[str] = None
        self.thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        self._lock = threading.Lock()
        self._loop: Optional[asyncio.AbstractEventLoop] = None
        self.prev_viewer_count: int = 0
        self.last_error: str = ""
        self.total_diamonds: int = 0
        self.current_followers: int = 0
        self.current_likes: int = 0
        self.big_gift_threshold: int = 100
        self.command_cooldown: float = 3.0
        self.goals: Dict[str, int] = {
            "Diamonds": 1000,
            "Followers": 5000,
            "Likes": 10000,
        }
        self.session_gifters: Dict[str, int] = {}
        self.session_chatters: Dict[str, int] = {}
        self._command_last_used: Dict[str, float] = {}
        self._comment_times: deque = deque()
        self._like_times: deque = deque()
        self.last_5_messages = deque(maxlen=5)
        self._avatar_cache: Dict[str, str] = {}

        # Persistent SQLite store (loyalty + gift rules)
        self.db = StreamDatabase(db_path=db_path)

        # Pinned message / Q&A overlay state
        self.pinned_message: Dict[str, object] = {
            "active": False,
            "kind": "comment",
            "user": "",
            "text": "",
            "avatar": "",
        }
        self.last_gift_alert: Dict[str, object] = {
            "customText": "",
            "sound": "",
            "customAudio": "",
            "seq": 0,
        }
        self.last_custom_alert: Dict[str, object] = {
            "kind": "",
            "title": "",
            "text": "",
            "seq": 0,
        }
        self.last_fx: Dict[str, object] = {
            "kind": "confetti",
            "seq": 0,
        }

        # Live Analytics & Session History
        self.session_started_at: float = time.time()
        self.peak_viewers: int = 0
        self.total_messages: int = 0
        self.analytics_series: deque = deque(maxlen=30)
        self._custom_cmd_cooldowns: Dict[str, float] = {}
        self._timer_last_run: Dict[str, float] = {}
        self._timer_stop = threading.Event()
        self._timer_thread: Optional[threading.Thread] = None

        # Wheel of Fortune
        self.wheel_items: List[str] = [
            "2x Puan",
            "Şarkı İsteği",
            "Selam & Shoutout",
            "Mini Hediye",
            "Tekrar Çevir",
            "100 Puan",
        ]
        self.last_wheel_spin: Dict[str, object] = {
            "seq": 0,
            "items": list(self.wheel_items),
            "winnerIndex": 0,
            "winnerLabel": "",
            "triggeredBy": "",
        }

        # Chat Poll state
        self.poll_active: bool = False
        self.poll_question: str = ""
        self.poll_options: List[str] = ["Option 1", "Option 2"]
        self.poll_votes: List[int] = [0, 0]
        self._poll_voters: Dict[str, int] = {}

        # Giveaway state
        self.giveaway_active: bool = False
        self.giveaway_keyword: str = "!katil"
        self.giveaway_entries: Dict[str, Dict[str, str]] = {}
        self.giveaway_winner: str = ""
        self.giveaway_winner_id: str = ""

        # Moderation filter
        self.blocked_words: List[str] = []
        self.block_links: bool = False
        self.filtered_count: int = 0

        # Automation, Slow Mode, Welcome & Discord Webhook
        self.slow_mode_sec: int = 0
        self._user_last_comment: Dict[str, float] = {}
        self.welcome_enabled: bool = False
        self.welcome_template: str = "Hoş geldin {user}!"
        self.discord_webhook_url: str = ""
        self.discord_notify_live: bool = True
        self.discord_notify_big_gift: bool = True
        self.discord_notify_summary: bool = True
        self.webhook_status: str = "Not Configured"

        # Direct OBS WebSocket v5 client
        self.obs = OBSWebSocketClient(on_status_change=self._on_obs_status)

    def _on_obs_status(self, connected: bool) -> None:
        _safe_update_state(f"{PLUGIN_ID}.state.obs.Connected", str(bool(connected)))

    def _sync_loyalty_top_states(self) -> None:
        top = self.db.get_top_loyalty(1)
        if top:
            _safe_update_state(f"{PLUGIN_ID}.state.loyalty.Top1User", top[0]["nickname"])
            _safe_update_state(f"{PLUGIN_ID}.state.loyalty.Top1Points", top[0]["points"])
        else:
            _safe_update_state(f"{PLUGIN_ID}.state.loyalty.Top1User", "")
            _safe_update_state(f"{PLUGIN_ID}.state.loyalty.Top1Points", "0")

    def _award_loyalty(self, user, points: int, msg_delta: int = 0, like_delta: int = 0, diamond_delta: int = 0) -> None:
        if user is None or points <= 0:
            return
        uid = str(getattr(user, "user_id", "") or getattr(user, "nickname", "") or "")
        nick = str(getattr(user, "nickname", "") or uid)
        if not uid:
            return
        self.db.add_points(uid, nick, points, msg_delta, like_delta, diamond_delta)
        self._sync_loyalty_top_states()

    def add_loyalty_points(self, identifier: str, points: int) -> int:
        total = self.db.add_points(identifier, identifier, points)
        self._sync_loyalty_top_states()
        return total

    def reset_loyalty_points(self) -> None:
        self.db.reset_loyalty()
        self._sync_loyalty_top_states()

    def get_loyalty_state(self) -> Dict[str, object]:
        return {
            "top": self.db.get_top_loyalty(10),
            "totalUsers": self.db.count_loyalty_users(),
        }

    def get_gift_rules(self) -> List[Dict[str, object]]:
        return self.db.list_gift_rules()

    def save_gift_rule(self, rule: Dict[str, object]) -> Dict[str, object]:
        return self.db.save_gift_rule(rule)

    def delete_gift_rule(self, rule_id: str) -> None:
        self.db.delete_gift_rule(rule_id)

    def _fire_gift_rule(self, rule: Dict[str, object], user_name: str, gift_name: str, count_val: int, diamonds: int) -> None:
        tpl = str(rule.get("ttsTemplate") or "{user} {count}x {gift} gönderdi!")
        formatted = (
            tpl.replace("{user}", user_name or "İzleyici")
            .replace("{gift}", gift_name or "Hediye")
            .replace("{count}", str(count_val))
            .replace("{diamonds}", str(diamonds))
        )
        sound_preset = str(rule.get("soundPreset") or "chime")
        custom_audio = str(rule.get("customAudio") or "")
        self.last_gift_alert = {
            "customText": formatted,
            "sound": sound_preset,
            "customAudio": custom_audio,
            "seq": int(self.last_gift_alert.get("seq", 0)) + 1,
        }
        _safe_update_state(f"{PLUGIN_ID}.state.giftAlert.CustomText", formatted)
        _safe_update_state(f"{PLUGIN_ID}.state.giftAlert.Sound", sound_preset)
        self.trigger_bool_event("giftAlert")
        if rule.get("obsScene"):
            self.obs.switch_scene(str(rule["obsScene"]))
        if rule.get("obsSourceScene") and rule.get("obsSourceName"):
            self.obs.toggle_source(
                str(rule["obsSourceScene"]),
                str(rule["obsSourceName"]),
                True,
                int(rule.get("obsSourceDuration") or 5),
            )

    def _evaluate_gift_rules(self, user_name: str, gift_name: str, count_val: int, total_diamonds: int) -> None:
        for rule in self.db.list_gift_rules():
            r_name = str(rule.get("giftName") or "").strip().lower()
            if r_name and r_name != "*" and r_name != (gift_name or "").strip().lower():
                continue
            if total_diamonds >= int(rule.get("minDiamonds") or 1):
                self._fire_gift_rule(rule, user_name, gift_name, count_val, total_diamonds)
                break

    def test_gift_rule(self, rule_id: str) -> Optional[Dict[str, object]]:
        for rule in self.db.list_gift_rules():
            if rule["id"] == rule_id:
                self._fire_gift_rule(
                    rule,
                    "TestStreamer",
                    rule.get("giftName") or "Lion",
                    1,
                    int(rule.get("minDiamonds") or 100),
                )
                return rule
        return None

    def pin_message(self, user: str, text: str, kind: str = "comment", avatar: str = "") -> None:
        self.pinned_message = {
            "active": True,
            "kind": kind or "comment",
            "user": str(user or "İzleyici"),
            "text": str(text or ""),
            "avatar": str(avatar or ""),
        }
        _safe_update_state(f"{PLUGIN_ID}.state.pinned.Active", "True")
        _safe_update_state(f"{PLUGIN_ID}.state.pinned.User", self.pinned_message["user"])
        _safe_update_state(f"{PLUGIN_ID}.state.pinned.Text", self.pinned_message["text"])
        self.trigger_bool_event("messagePinned")

    def pin_latest_message(self) -> bool:
        if not self.last_5_messages:
            return False
        latest = self.last_5_messages[-1]
        self.pin_message(
            latest.get("nickname", ""),
            latest.get("comment", ""),
            "comment",
            self._avatar_cache.get(latest.get("avatar_url") or "", ""),
        )
        return True

    def unpin_message(self) -> None:
        self.pinned_message = {
            "active": False,
            "kind": "comment",
            "user": "",
            "text": "",
            "avatar": "",
        }
        _safe_update_state(f"{PLUGIN_ID}.state.pinned.Active", "False")
        _safe_update_state(f"{PLUGIN_ID}.state.pinned.User", "")
        _safe_update_state(f"{PLUGIN_ID}.state.pinned.Text", "")

    def get_pinned_state(self) -> Dict[str, object]:
        return dict(self.pinned_message)

    # --- Custom Commands, Timers, FX & Analytics --- #
    def get_custom_commands(self) -> List[Dict[str, object]]:
        return self.db.list_custom_commands()

    def save_custom_command(self, cmd_name: str, response_text: str, cooldown_sec: int = 5, show_overlay: bool = True) -> Dict[str, object]:
        return self.db.save_custom_command(cmd_name, response_text, cooldown_sec, show_overlay)

    def delete_custom_command(self, cmd_name: str) -> None:
        self.db.delete_custom_command(cmd_name)

    def get_timers(self) -> List[Dict[str, object]]:
        return self.db.list_timers()

    def save_timer(self, timer: Dict[str, object]) -> Dict[str, object]:
        saved = self.db.save_timer(timer)
        self._timer_last_run[saved["id"]] = time.monotonic()
        return saved

    def delete_timer(self, timer_id: str) -> None:
        self.db.delete_timer(timer_id)
        self._timer_last_run.pop(timer_id, None)

    def send_announcement(self, title: str, message: str, kind: str = "timer") -> None:
        clean_title = str(title or "Duyuru").strip()
        clean_msg = str(message or "").strip()
        if not clean_msg:
            return
        self.last_custom_alert = {
            "kind": kind,
            "title": clean_title,
            "text": clean_msg,
            "seq": int(self.last_custom_alert.get("seq", 0)) + 1,
        }
        _safe_update_state(f"{PLUGIN_ID}.state.timer.Title", clean_title)
        _safe_update_state(f"{PLUGIN_ID}.state.timer.Message", clean_msg)
        self.trigger_bool_event("timerAnnouncement")

    def trigger_timer(self, timer_id: str) -> bool:
        for t in self.db.list_timers():
            if t["id"] == timer_id:
                self._timer_last_run[timer_id] = time.monotonic()
                self.send_announcement(t["title"], t["message"], "timer")
                return True
        return False

    def start_timer_loop(self) -> None:
        if self._timer_thread and self._timer_thread.is_alive():
            return
        self._timer_stop.clear()

        def _loop():
            while not self._timer_stop.wait(timeout=5.0):
                now = time.monotonic()
                for t in self.db.list_timers():
                    if not t.get("enabled"):
                        continue
                    tid = t["id"]
                    last = self._timer_last_run.get(tid)
                    if last is None:
                        self._timer_last_run[tid] = now
                        continue
                    if now - last >= max(10, int(t.get("intervalSec") or 180)):
                        self._timer_last_run[tid] = now
                        self.send_announcement(t["title"], t["message"], "timer")

        self._timer_thread = threading.Thread(target=_loop, daemon=True)
        self._timer_thread.start()

    def stop_timer_loop(self) -> None:
        self._timer_stop.set()

    def trigger_fx(self, kind: str = "confetti") -> Dict[str, object]:
        self.last_fx = {
            "kind": str(kind or "confetti"),
            "seq": int(self.last_fx.get("seq", 0)) + 1,
        }
        return dict(self.last_fx)

    def _record_analytics_point(self, viewers: Optional[int] = None) -> None:
        if viewers is not None:
            self.prev_viewer_count = max(0, int(viewers))
            self.peak_viewers = max(self.peak_viewers, self.prev_viewer_count)
        self.analytics_series.append({
            "time": time.strftime("%H:%M:%S"),
            "viewers": self.prev_viewer_count,
            "cpm": self._prune_and_sum_rate(self._comment_times),
            "lpm": self._prune_and_sum_rate(self._like_times),
        })

    def save_current_session(self) -> Dict[str, object]:
        return self.db.save_session({
            "channel": self.Username or "Local / Demo",
            "startedAt": self.session_started_at,
            "endedAt": time.time(),
            "peakViewers": self.peak_viewers,
            "totalLikes": self.current_likes,
            "totalFollowers": self.current_followers,
            "totalDiamonds": self.total_diamonds,
            "totalMessages": self.total_messages,
        })

    def get_analytics_state(self) -> Dict[str, object]:
        return {
            "peakViewers": self.peak_viewers,
            "totalMessages": self.total_messages,
            "series": list(self.analytics_series),
            "history": self.db.list_sessions(20),
        }

    # --- Wheel of Fortune --- #
    def set_wheel_items(self, items: List[str]) -> List[str]:
        cleaned = [str(x).strip() for x in (items or []) if str(x).strip()]
        if len(cleaned) >= 2:
            self.wheel_items = cleaned[:16]
        self.last_wheel_spin["items"] = list(self.wheel_items)
        return list(self.wheel_items)

    def spin_wheel(self, triggered_by: str = "Streamer") -> Dict[str, object]:
        items = list(self.wheel_items) or ["Ödül 1", "Ödül 2"]
        idx = random.randrange(len(items))
        winner_label = items[idx]
        who = str(triggered_by or "Streamer").strip()
        self.last_wheel_spin = {
            "seq": int(self.last_wheel_spin.get("seq", 0)) + 1,
            "items": items,
            "winnerIndex": idx,
            "winnerLabel": winner_label,
            "triggeredBy": who,
        }
        _safe_update_state(f"{PLUGIN_ID}.state.wheel.LastResult", winner_label)
        _safe_update_state(f"{PLUGIN_ID}.state.wheel.LastTriggeredBy", who)
        self.trigger_bool_event("wheelSpun")
        return dict(self.last_wheel_spin)

    def get_wheel_state(self) -> Dict[str, object]:
        return dict(self.last_wheel_spin)

    # --- Loyalty Rewards Shop --- #
    def get_rewards_state(self) -> Dict[str, object]:
        return {
            "items": self.db.list_rewards(),
            "redemptions": self.db.list_redemptions(30),
        }

    def save_reward(self, reward: Dict[str, object]) -> Dict[str, object]:
        return self.db.save_reward(reward)

    def delete_reward(self, reward_id: str) -> None:
        self.db.delete_reward(reward_id)

    def redeem_reward(self, user_key: str, nickname: str, query: str) -> Optional[Dict[str, object]]:
        q = str(query or "").strip().lstrip("!").lower()
        if not q:
            return None
        rewards = [r for r in self.db.list_rewards() if r.get("enabled", True)]
        matched = None
        for r in rewards:
            if (r.get("alias") and r["alias"].lower() == q) or r["title"].strip().lower() == q or r["id"].lower() == q:
                matched = r
                break
        if matched is None:
            for r in rewards:
                if q in r["title"].lower():
                    matched = r
                    break
        if matched is None:
            return None
        spent = self.db.spend_points(user_key, int(matched["cost"]))
        if spent is None and nickname and nickname != user_key:
            spent = self.db.spend_points(nickname, int(matched["cost"]))
        if spent is None:
            return None

        self._sync_loyalty_top_states()
        red = self.db.create_redemption(spent["user_key"], spent["nickname"], matched)
        _safe_update_state(f"{PLUGIN_ID}.state.reward.LastUser", spent["nickname"])
        _safe_update_state(f"{PLUGIN_ID}.state.reward.LastTitle", matched["title"])
        _safe_update_state(f"{PLUGIN_ID}.state.reward.LastCost", matched["cost"])
        self.trigger_bool_event("rewardRedeemed")

        tts_msg = (matched.get("ttsText") or "{user} '{title}' ödülünü aldı!").replace("{user}", spent["nickname"]).replace("{title}", matched["title"])
        self.last_custom_alert = {
            "kind": "reward",
            "title": f"🎁 {matched['title']} (-{matched['cost']} pts)",
            "text": tts_msg,
            "seq": int(self.last_custom_alert.get("seq", 0)) + 1,
        }
        if matched.get("obsScene") and self.obs.connected:
            self.obs.switch_scene(matched["obsScene"])
        return red

    def resolve_redemption(self, redemption_id: str, status: str = "done") -> bool:
        return self.db.update_redemption_status(redemption_id, status)

    def process_next_redemption(self) -> Optional[Dict[str, object]]:
        for red in self.db.list_redemptions(30):
            if red["status"] == "pending":
                self.db.update_redemption_status(red["id"], "done")
                red["status"] = "done"
                return red
        return None

    # --- Automation: Slow Mode, Welcome, Discord Webhook & Backup --- #
    def set_slow_mode(self, seconds: int) -> int:
        self.slow_mode_sec = max(0, int(seconds or 0))
        _safe_update_state(f"{PLUGIN_ID}.state.chat.SlowModeSec", self.slow_mode_sec)
        return self.slow_mode_sec

    def set_automation_config(self, cfg: Dict[str, object]) -> Dict[str, object]:
        if "slowModeSec" in cfg:
            self.set_slow_mode(int(cfg.get("slowModeSec") or 0))
        if "welcomeEnabled" in cfg:
            self.welcome_enabled = bool(cfg.get("welcomeEnabled"))
        if "welcomeTemplate" in cfg and str(cfg.get("welcomeTemplate") or "").strip():
            self.welcome_template = str(cfg.get("welcomeTemplate")).strip()
        if "discordWebhookUrl" in cfg:
            url = str(cfg.get("discordWebhookUrl") or "").strip()
            self.discord_webhook_url = url
            self.webhook_status = "Ready" if url else "Not Configured"
            _safe_update_state(f"{PLUGIN_ID}.state.automation.WebhookStatus", self.webhook_status)
        if "discordNotifyLive" in cfg:
            self.discord_notify_live = bool(cfg.get("discordNotifyLive"))
        if "discordNotifyBigGift" in cfg:
            self.discord_notify_big_gift = bool(cfg.get("discordNotifyBigGift"))
        if "discordNotifySummary" in cfg:
            self.discord_notify_summary = bool(cfg.get("discordNotifySummary"))
        return self.get_automation_state()

    def get_automation_state(self) -> Dict[str, object]:
        return {
            "slowModeSec": self.slow_mode_sec,
            "welcomeEnabled": self.welcome_enabled,
            "welcomeTemplate": self.welcome_template,
            "discordConfigured": bool(self.discord_webhook_url),
            "discordNotifyLive": self.discord_notify_live,
            "discordNotifyBigGift": self.discord_notify_big_gift,
            "discordNotifySummary": self.discord_notify_summary,
            "webhookStatus": self.webhook_status,
        }

    def send_discord_webhook(self, message: str, title: str = "", color: int = 0x25F4EE, blocking: bool = False) -> bool:
        url = (self.discord_webhook_url or "").strip()
        if not url or not message:
            return False

        def _post():
            try:
                payload: Dict[str, object] = {"content": message} if not title else {
                    "embeds": [{"title": title, "description": message, "color": color}]
                }
                resp = requests.post(url, json=payload, timeout=5)
                if 200 <= resp.status_code < 300:
                    self.webhook_status = "OK"
                else:
                    self.webhook_status = f"HTTP {resp.status_code}"
            except Exception as exc:
                self.webhook_status = f"Error: {exc}"
            _safe_update_state(f"{PLUGIN_ID}.state.automation.WebhookStatus", self.webhook_status)

        if blocking:
            _post()
            return self.webhook_status == "OK"
        threading.Thread(target=_post, daemon=True).start()
        return True

    def trigger_welcome(self, nickname: str) -> None:
        if not self.welcome_enabled or not nickname:
            return
        msg = self.welcome_template.replace("{user}", nickname)
        _safe_update_state(f"{PLUGIN_ID}.state.automation.LastWelcomeUser", nickname)
        self.trigger_bool_event("welcomeTriggered")
        self.last_custom_alert = {
            "kind": "welcome",
            "title": f"👋 {nickname}",
            "text": msg,
            "seq": int(self.last_custom_alert.get("seq", 0)) + 1,
        }

    def export_config_backup(self) -> Dict[str, object]:
        backup = self.db.export_backup()
        backup["settings"] = {
            "goals": dict(self.goals),
            "wheelItems": list(self.wheel_items),
            "moderation": self.get_moderation_state(),
            "automation": {
                "slowModeSec": self.slow_mode_sec,
                "welcomeEnabled": self.welcome_enabled,
                "welcomeTemplate": self.welcome_template,
                "discordNotifyLive": self.discord_notify_live,
                "discordNotifyBigGift": self.discord_notify_big_gift,
                "discordNotifySummary": self.discord_notify_summary,
            },
        }
        return backup

    def import_config_backup(self, data: Dict[str, object]) -> Dict[str, object]:
        counts = self.db.import_backup(data)
        settings = data.get("settings") or {}
        if isinstance(settings, dict):
            goals = settings.get("goals") or {}
            for k in ("Diamonds", "Followers", "Likes"):
                if k in goals:
                    self.set_goal(k, int(goals[k]))
            if settings.get("wheelItems"):
                self.set_wheel_items(list(settings["wheelItems"]))
            mod = settings.get("moderation") or {}
            if isinstance(mod, dict) and ("blockedWords" in mod or "blockLinks" in mod):
                self.set_moderation(mod.get("blockedWords") or [], bool(mod.get("blockLinks")))
            auto = settings.get("automation") or {}
            if isinstance(auto, dict) and auto:
                self.set_automation_config(auto)
        return counts

    def set_status(self, status: str) -> None:
        _safe_update_state(f"{PLUGIN_ID}.state.plugin_status", status)

    def set_moderation(self, blocked_words: List[str], block_links: bool) -> None:
        self.blocked_words = [w.strip().lower() for w in blocked_words if str(w).strip()]
        self.block_links = bool(block_links)

    def get_moderation_state(self) -> Dict[str, object]:
        return {
            "blockedWords": list(self.blocked_words),
            "blockLinks": self.block_links,
            "filteredCount": self.filtered_count,
        }

    def _is_message_blocked(self, nickname: str, text: str) -> bool:
        low_text = (text or "").lower()
        low_nick = (nickname or "").lower()
        if self.block_links and re.search(r"(https?://|www\.|\.[a-z]{2,}/)", low_text):
            return True
        for word in self.blocked_words:
            if word and (word in low_text or word in low_nick):
                return True
        return False

    def _sync_poll_states(self) -> None:
        total = self.poll_votes[0] + self.poll_votes[1]
        pct1 = int((self.poll_votes[0] / total) * 100) if total > 0 else 0
        pct2 = int((self.poll_votes[1] / total) * 100) if total > 0 else 0
        if total == 0:
            winner = ""
        elif self.poll_votes[0] > self.poll_votes[1]:
            winner = self.poll_options[0]
        elif self.poll_votes[1] > self.poll_votes[0]:
            winner = self.poll_options[1]
        else:
            winner = "Tie"

        _safe_update_state(f"{PLUGIN_ID}.state.poll.Active", str(self.poll_active))
        _safe_update_state(f"{PLUGIN_ID}.state.poll.Question", self.poll_question)
        _safe_update_state(f"{PLUGIN_ID}.state.poll.Option1", self.poll_options[0])
        _safe_update_state(f"{PLUGIN_ID}.state.poll.Option1Votes", self.poll_votes[0])
        _safe_update_state(f"{PLUGIN_ID}.state.poll.Option1Pct", pct1)
        _safe_update_state(f"{PLUGIN_ID}.state.poll.Option2", self.poll_options[1])
        _safe_update_state(f"{PLUGIN_ID}.state.poll.Option2Votes", self.poll_votes[1])
        _safe_update_state(f"{PLUGIN_ID}.state.poll.Option2Pct", pct2)
        _safe_update_state(f"{PLUGIN_ID}.state.poll.TotalVotes", total)
        _safe_update_state(f"{PLUGIN_ID}.state.poll.Winner", winner)

    def start_poll(self, question: str, option1: str, option2: str) -> None:
        self.poll_active = True
        self.poll_question = (question or "Soru?").strip()
        self.poll_options = [(option1 or "1").strip(), (option2 or "2").strip()]
        self.poll_votes = [0, 0]
        self._poll_voters.clear()
        self._sync_poll_states()
        self.trigger_bool_event("pollUpdate")

    def stop_poll(self) -> None:
        self.poll_active = False
        self._sync_poll_states()
        self.trigger_bool_event("pollUpdate")

    def get_poll_state(self) -> Dict[str, object]:
        total = self.poll_votes[0] + self.poll_votes[1]
        return {
            "active": self.poll_active,
            "question": self.poll_question,
            "option1": self.poll_options[0],
            "option1Votes": self.poll_votes[0],
            "option1Pct": int((self.poll_votes[0] / total) * 100) if total > 0 else 0,
            "option2": self.poll_options[1],
            "option2Votes": self.poll_votes[1],
            "option2Pct": int((self.poll_votes[1] / total) * 100) if total > 0 else 0,
            "totalVotes": total,
        }

    def _record_poll_vote(self, user, text: str) -> bool:
        if not self.poll_active:
            return False
        token = (text or "").strip().lower()
        choice_idx: Optional[int] = None
        if token in ("!1", "1"):
            choice_idx = 0
        elif token in ("!2", "2"):
            choice_idx = 1
        if choice_idx is None:
            return False
        uid = str(getattr(user, "user_id", "") or getattr(user, "nickname", "") or "anon")
        if uid in self._poll_voters:
            return False
        self._poll_voters[uid] = choice_idx
        self.poll_votes[choice_idx] += 1
        self._sync_poll_states()
        self.trigger_bool_event("pollUpdate")
        return True

    def _sync_giveaway_states(self) -> None:
        _safe_update_state(f"{PLUGIN_ID}.state.giveaway.Active", str(self.giveaway_active))
        _safe_update_state(f"{PLUGIN_ID}.state.giveaway.Keyword", self.giveaway_keyword)
        _safe_update_state(f"{PLUGIN_ID}.state.giveaway.EntriesCount", len(self.giveaway_entries))
        _safe_update_state(f"{PLUGIN_ID}.state.giveaway.Winner", self.giveaway_winner)
        _safe_update_state(f"{PLUGIN_ID}.state.giveaway.WinnerUserID", self.giveaway_winner_id)

    def start_giveaway(self, keyword: str = "!katil") -> None:
        self.giveaway_active = True
        self.giveaway_keyword = (keyword or "!katil").strip().lower()
        self.giveaway_entries.clear()
        self.giveaway_winner = ""
        self.giveaway_winner_id = ""
        self._sync_giveaway_states()

    def draw_giveaway_winner(self) -> Optional[Dict[str, str]]:
        if not self.giveaway_entries:
            return None
        winner_key = random.choice(list(self.giveaway_entries.keys()))
        picked = self.giveaway_entries[winner_key]
        self.giveaway_winner = picked.get("name", "")
        self.giveaway_winner_id = picked.get("userId", "")
        self.giveaway_active = False
        self._sync_giveaway_states()
        self.trigger_bool_event("giveawayWinner")
        return picked

    def stop_giveaway(self) -> None:
        self.giveaway_active = False
        self.giveaway_entries.clear()
        self._sync_giveaway_states()

    def get_giveaway_state(self) -> Dict[str, object]:
        return {
            "active": self.giveaway_active,
            "keyword": self.giveaway_keyword,
            "entriesCount": len(self.giveaway_entries),
            "winner": self.giveaway_winner,
            "winnerUserId": self.giveaway_winner_id,
        }

    def _record_giveaway_entry(self, user, text: str) -> bool:
        if not self.giveaway_active:
            return False
        if (text or "").strip().lower() != self.giveaway_keyword:
            return False
        uid = str(getattr(user, "user_id", "") or getattr(user, "nickname", "") or "anon")
        name = getattr(user, "nickname", "") or uid
        if uid not in self.giveaway_entries:
            self.giveaway_entries[uid] = {"name": str(name), "userId": uid}
            self._sync_giveaway_states()
            return True
        return False

    def _compute_progress(self, current: int, target: int) -> int:
        if target <= 0:
            return 0
        return min(100, int((max(0, current) / target) * 100))

    def _update_goal_progress(self) -> None:
        _safe_update_state(
            f"{PLUGIN_ID}.state.goal.DiamondsProgress",
            self._compute_progress(self.total_diamonds, self.goals["Diamonds"]),
        )
        _safe_update_state(
            f"{PLUGIN_ID}.state.goal.FollowersProgress",
            self._compute_progress(self.current_followers, self.goals["Followers"]),
        )
        _safe_update_state(
            f"{PLUGIN_ID}.state.goal.LikesProgress",
            self._compute_progress(self.current_likes, self.goals["Likes"]),
        )

    def set_goal(self, goal_type: str, target: int) -> None:
        normalized = (goal_type or "").strip().capitalize()
        if normalized not in self.goals:
            return
        safe_target = max(1, int(target or 1))
        self.goals[normalized] = safe_target
        _safe_update_state(f"{PLUGIN_ID}.state.goal.{normalized}Target", safe_target)
        self._update_goal_progress()

    def reset_leaderboard(self) -> None:
        self.session_gifters.clear()
        self.session_chatters.clear()
        _safe_update_state(f"{PLUGIN_ID}.state.session.TopGifter", "")
        _safe_update_state(f"{PLUGIN_ID}.state.session.TopGifterDiamonds", "0")
        _safe_update_state(f"{PLUGIN_ID}.state.session.TopChatter", "")
        _safe_update_state(f"{PLUGIN_ID}.state.session.TopChatterCount", "0")

    def get_leaderboard(self) -> Dict[str, List[Dict[str, object]]]:
        top_gifters = [
            {"name": name, "diamonds": diamonds}
            for name, diamonds in sorted(self.session_gifters.items(), key=lambda x: x[1], reverse=True)[:5]
        ]
        top_chatters = [
            {"name": name, "messages": count}
            for name, count in sorted(self.session_chatters.items(), key=lambda x: x[1], reverse=True)[:5]
        ]
        return {"topGifters": top_gifters, "topChatters": top_chatters}

    def _record_gifter(self, user, diamonds: int) -> None:
        if diamonds <= 0:
            return
        name = getattr(user, "nickname", "") if user else ""
        name = name or str(getattr(user, "user_id", "") if user else "Anonim")
        self.session_gifters[name] = self.session_gifters.get(name, 0) + diamonds
        top_name, top_val = max(self.session_gifters.items(), key=lambda x: x[1])
        _safe_update_state(f"{PLUGIN_ID}.state.session.TopGifter", top_name)
        _safe_update_state(f"{PLUGIN_ID}.state.session.TopGifterDiamonds", top_val)

    def _record_chatter(self, user) -> None:
        name = getattr(user, "nickname", "") if user else ""
        name = name or str(getattr(user, "user_id", "") if user else "Anonim")
        self.session_chatters[name] = self.session_chatters.get(name, 0) + 1
        top_name, top_val = max(self.session_chatters.items(), key=lambda x: x[1])
        _safe_update_state(f"{PLUGIN_ID}.state.session.TopChatter", top_name)
        _safe_update_state(f"{PLUGIN_ID}.state.session.TopChatterCount", top_val)

    def _prune_and_sum_rate(self, bucket: deque) -> int:
        cutoff = time.monotonic() - 60.0
        while bucket and bucket[0][0] < cutoff:
            bucket.popleft()
        return sum(item[1] for item in bucket)

    def _record_comment_rate(self) -> None:
        self._comment_times.append((time.monotonic(), 1))
        _safe_update_state(f"{PLUGIN_ID}.state.session.CommentsPerMin", self._prune_and_sum_rate(self._comment_times))

    def _record_like_rate(self, likes: int) -> None:
        self._like_times.append((time.monotonic(), max(1, int(likes or 1))))
        _safe_update_state(f"{PLUGIN_ID}.state.session.LikesPerMin", self._prune_and_sum_rate(self._like_times))

    def _add_diamonds(self, diamonds: int) -> None:
        self.total_diamonds += max(0, int(diamonds or 0))
        _safe_update_state(f"{PLUGIN_ID}.state.session.TotalDiamonds", self.total_diamonds)
        self._update_goal_progress()

    def clear_session_states(self) -> None:
        self.last_5_messages.clear()
        self.last_error = ""
        self.total_diamonds = 0
        self.current_followers = 0
        self.current_likes = 0
        self._comment_times.clear()
        self._like_times.clear()
        self._command_last_used.clear()
        self._custom_cmd_cooldowns.clear()
        self.session_started_at = time.time()
        self.peak_viewers = 0
        self.prev_viewer_count = 0
        self.total_messages = 0
        self.analytics_series.clear()
        self.poll_active = False
        self.poll_question = ""
        self.poll_options = ["Option 1", "Option 2"]
        self.poll_votes = [0, 0]
        self._poll_voters.clear()
        self._sync_poll_states()
        self.giveaway_active = False
        self.giveaway_entries.clear()
        self.giveaway_winner = ""
        self.giveaway_winner_id = ""
        self._sync_giveaway_states()
        self.filtered_count = 0
        _safe_update_state(f"{PLUGIN_ID}.state.moderation.FilteredCount", "0")
        self.unpin_message()
        self.reset_leaderboard()
        self._update_goal_progress()
        for key in ("viewer_count", "like_count", "follower_count", "ShareURL"):
            _safe_update_state(f"{PLUGIN_ID}.state.{key}", "")
        for key in ("session.TotalDiamonds", "session.CommentsPerMin", "session.LikesPerMin"):
            _safe_update_state(f"{PLUGIN_ID}.state.{key}", "0")
        for idx in range(1, 6):
            for field in ("Username", "UserID", "Message", "Followers", "FollowerRole", "Avatar"):
                _safe_update_state(f"{PLUGIN_ID}.state.message_{idx}.{field}", "")
            for field in ("Name", "UserID", "CoinsGiven"):
                _safe_update_state(f"{PLUGIN_ID}.state.top_viewer_{idx}.{field}", "")

    def set_client(self, tiktok_channel: str, loop: Optional[asyncio.AbstractEventLoop] = None) -> TikTokLiveClient:
        self.tiktok = TikTokLiveClient(
            tiktok_channel,
            loop=loop,
            process_initial_data=False,
        )
        g_log.info("Adding Listeners")

        self.tiktok.add_listener("comment", self.on_comment)
        self.tiktok.add_listener("follow", self.on_follow)
        self.tiktok.add_listener("like", self.on_like)
        self.tiktok.add_listener("share", self.on_share)
        self.tiktok.add_listener("more_share", self.on_more_share)
        self.tiktok.add_listener("join", self.on_join)
        self.tiktok.add_listener("gift", self.on_gift)
        self.tiktok.add_listener("envelope", self.on_envelope)
        self.tiktok.add_listener("emote", self.on_emote)
        self.tiktok.add_listener("question", self.on_question)
        self.tiktok.add_listener("user_ranking_update", self.on_user_ranking_update)
        self.tiktok.add_listener("ranking_update", self.on_ranking_update)
        self.tiktok.add_listener("mic_battle_start", self.on_mic_battle_start)
        self.tiktok.add_listener("mic_battle_update", self.on_mic_battle_update)
        self.tiktok.add_listener("viewer_update", self.on_viewercountUpdate)
        self.tiktok.add_listener("connect", self.on_connect)
        self.tiktok.add_listener("disconnect", self.on_disconnect)
        self.tiktok.add_listener("live_end", self.on_live_end)
        self.tiktok.add_listener("intro_message", self.on_intro_message)
        self.tiktok.add_listener("error", self.on_error)
        g_log.info("Starting TikTok Live Chat")
        return self.tiktok

    def start_thread(self) -> None:
        with self._lock:
            if self.isalive and self.thread and self.thread.is_alive():
                g_log.info("TikTok thread is already running.")
                return
            if not self.Username:
                g_log.warning("Cannot start TikTok thread: TikTok Username is not set.")
                self.set_status("Username Not Set")
                return
            self._stop_event.clear()
            self.startup = True
            self.isalive = True
            self.thread = threading.Thread(target=self.start_tiktok, daemon=True)
            g_log.info("Starting TikTok thread.")
            self.thread.start()

    def start_tiktok(self) -> None:
        max_retry_interval = 45
        min_retry_interval = 2
        retry_attempt = 0

        try:
            while self.startup and not self._stop_event.is_set():
                thread_loop = asyncio.new_event_loop()
                asyncio.set_event_loop(thread_loop)
                self._loop = thread_loop
                try:
                    self.last_error = ""
                    self.set_status("Connecting")
                    client = self.set_client(self.Username, loop=thread_loop)
                    client.run()
                    if not self.startup or self._stop_event.is_set():
                        break
                    self.set_status("Disconnected")
                except SignatureRateLimitReached as e:
                    wait_s = max(5, int(getattr(e, "retry_after", 15) or 15))
                    self.last_error = f"Rate limit reached, retrying in {wait_s}s ({_format_tiktok_error(e)})"
                    g_log.warning(self.last_error)
                    self.set_status("Rate Limited / Retrying")
                    if self.startup and not self._stop_event.is_set():
                        self._stop_event.wait(timeout=wait_s)
                    continue
                except (
                    FailedConnection,
                    FailedParseUserHTML,
                    FailedFetchRoomInfo,
                    LiveNotFound,
                    InitialCursorMissing,
                    WebsocketConnectionFailed,
                    FailedHTTPRequest,
                ) as e:
                    detail = _format_tiktok_error(e)
                    self.last_error = detail
                    lower_detail = detail.lower()
                    if isinstance(e, LiveNotFound) or "user might be offline" in lower_detail:
                        g_log.info(f"User appears offline. Trying again... ({detail})")
                        self.set_status("Offline / Retrying")
                    else:
                        g_log.warning(f"Unable to connect to TikTok. Trying again... ({detail})")
                        self.set_status("Connection Error / Retrying")
                except (AlreadyConnecting, AlreadyConnected):
                    g_log.info("Already connecting/connected, retrying...")
                except Exception as e:
                    self.last_error = _format_tiktok_error(e)
                    g_log.error(f"Unexpected error in TikTok client loop: {self.last_error}")
                    self.set_status("Error")
                finally:
                    self._loop = None
                    try:
                        pending = asyncio.all_tasks(thread_loop)
                        for task in pending:
                            task.cancel()
                        if pending:
                            thread_loop.run_until_complete(asyncio.gather(*pending, return_exceptions=True))
                        thread_loop.close()
                    except Exception:
                        pass

                if not self.startup or self._stop_event.is_set():
                    break

                retry_attempt += 1
                retry_interval = min(min_retry_interval + retry_attempt, max_retry_interval)
                self._stop_event.wait(timeout=retry_interval)
        finally:
            self.isalive = False
            self.set_status("Disconnected")

    def stop_TikTok_Thread(self) -> None:
        self.stop_timer_loop()
        if self.peak_viewers > 0 or self.total_messages > 0 or self.total_diamonds > 0:
            try:
                self.save_current_session()
            except Exception:
                pass
        with self._lock:
            self.startup = False
            self._stop_event.set()
            client = self.tiktok
            loop = self._loop
            self.tiktok = None

        if client is not None:
            try:
                client.remove_all_listeners()
            except Exception as e:
                g_log.debug(f"Error removing TikTok listeners: {e}")
            try:
                if loop is not None and loop.is_running():
                    def _shutdown_on_loop():
                        try:
                            client.stop()
                        except Exception:
                            pass
                        for task in asyncio.all_tasks(loop):
                            task.cancel()

                    loop.call_soon_threadsafe(_shutdown_on_loop)
                else:
                    client.stop()
            except Exception as e:
                g_log.debug(f"Error stopping TikTok client: {e}")

        if self.thread and self.thread.is_alive() and threading.current_thread() is not self.thread:
            self.thread.join(timeout=3)

        self.isalive = False
        self.last_error = ""
        self.set_status("Disconnected")
        g_log.info("THE TIKTOK LIVE CHAT HAS BEEN STOPPED")

    async def _get_image_base64(self, image_url: Optional[str]) -> Optional[str]:
        if not image_url:
            return None
        if image_url in self._avatar_cache:
            return self._avatar_cache[image_url]
        base64_data = await asyncio.to_thread(convert_image_to_base64, image_url)
        if base64_data:
            if len(self._avatar_cache) >= 100:
                self._avatar_cache.pop(next(iter(self._avatar_cache)))
            self._avatar_cache[image_url] = base64_data
        return base64_data

    async def update_userAvatar(self, user, state_prefix: str) -> None:
        image_url = _extract_avatar_url(user)
        base64_data = await self._get_image_base64(image_url)
        _safe_update_state(f"{PLUGIN_ID}.state.{state_prefix}.Avatar", base64_data or "")

    async def update_userStates(self, user, state_prefix: str) -> None:
        """Updates the basic user info for specified event & userAvatar."""
        if user is None:
            return
        user_info = getattr(user, "info", None)
        _safe_update_state(f"{PLUGIN_ID}.state.{state_prefix}.Name", getattr(user, "nickname", ""))
        _safe_update_state(f"{PLUGIN_ID}.state.{state_prefix}.UserID", getattr(user, "user_id", ""))
        _safe_update_state(
            f"{PLUGIN_ID}.state.{state_prefix}.Followers",
            getattr(user_info, "followers", "") if user_info else "",
        )
        await self.update_userAvatar(user, state_prefix)

    def trigger_bool_event(self, state_name: str) -> None:
        state_id = f"{PLUGIN_ID}.state.{state_name}"
        _emit_tp_state(state_id, "True")
        _emit_tp_state(state_id, "False")

    async def update_message_states(self) -> None:
        for index, message in enumerate(self.last_5_messages, start=1):
            _safe_update_state(f"{PLUGIN_ID}.state.message_{index}.Username", message.get("nickname", ""))
            _safe_update_state(f"{PLUGIN_ID}.state.message_{index}.Message", message.get("comment", ""))
            _safe_update_state(f"{PLUGIN_ID}.state.message_{index}.UserID", message.get("user_id", ""))
            _safe_update_state(f"{PLUGIN_ID}.state.message_{index}.Followers", message.get("followers", ""))
            _safe_update_state(f"{PLUGIN_ID}.state.message_{index}.FollowerRole", message.get("follow_role", ""))
            avatar_b64 = await self._get_image_base64(message.get("avatar_url"))
            _safe_update_state(f"{PLUGIN_ID}.state.message_{index}.Avatar", avatar_b64 or "")

    async def update_states_from_events(self, event, eventType: str) -> None:
        if eventType == "Like":
            likes_val = getattr(event, "likes", 1) or 1
            self._record_like_rate(int(likes_val))
            self._award_loyalty(getattr(event, "user", None), max(1, min(20, int(likes_val) // 2 or 1)), like_delta=int(likes_val))
            total_likes_val = getattr(event, "total_likes", "")
            try:
                if str(total_likes_val).strip() != "":
                    self.current_likes = max(self.current_likes, int(total_likes_val))
            except (TypeError, ValueError):
                pass
            _safe_update_state(f"{PLUGIN_ID}.state.like_count", total_likes_val)
            self._update_goal_progress()
            _safe_update_state(f"{PLUGIN_ID}.state.newLike.TimesLiked", likes_val)
            await self.update_userStates(getattr(event, "user", None), "newLike")
            self.trigger_bool_event("newLike")

        elif eventType == "Gift":
            gift = getattr(event, "gift", None)
            gift_info = getattr(gift, "info", None) if gift else None
            count_val = int((getattr(gift, "count", 1) if gift else 1) or 1)
            diamond_val = int((getattr(gift_info, "diamond_count", 0) if gift_info else 0) or 0)
            total_gift_diamonds = count_val * diamond_val
            user = getattr(event, "user", None)
            self._record_gifter(user, total_gift_diamonds)
            self._add_diamonds(total_gift_diamonds)
            self._award_loyalty(user, max(5, total_gift_diamonds * 10), diamond_delta=total_gift_diamonds)
            gift_id = getattr(gift, "id", "") if gift else ""
            gift_name = getattr(gift_info, "name", "") if gift_info else ""
            _safe_update_state(f"{PLUGIN_ID}.state.newGift.GiftID", gift_id)
            _safe_update_state(f"{PLUGIN_ID}.state.newGift.TotalGifts", count_val)
            _safe_update_state(f"{PLUGIN_ID}.state.newGift.GiftName", gift_name)
            _safe_update_state(f"{PLUGIN_ID}.state.newGift.DiamondCount", diamond_val)
            await self.update_userStates(user, "newGift")
            self.trigger_bool_event("newGift")

            self._evaluate_gift_rules(
                getattr(user, "nickname", "") if user else "",
                gift_name,
                count_val,
                total_gift_diamonds,
            )

            if total_gift_diamonds >= self.big_gift_threshold:
                _safe_update_state(f"{PLUGIN_ID}.state.bigGift.GiftID", gift_id)
                _safe_update_state(f"{PLUGIN_ID}.state.bigGift.GiftName", gift_name)
                _safe_update_state(f"{PLUGIN_ID}.state.bigGift.TotalGifts", count_val)
                _safe_update_state(f"{PLUGIN_ID}.state.bigGift.DiamondCount", diamond_val)
                _safe_update_state(f"{PLUGIN_ID}.state.bigGift.TotalDiamonds", total_gift_diamonds)
                await self.update_userStates(user, "bigGift")
                self.trigger_bool_event("bigGift")
                self.obs.handle_tiktok_event("bigGift")
                if self.discord_webhook_url and self.discord_notify_big_gift:
                    nick = getattr(user, "nickname", "") if user else "Viewer"
                    self.send_discord_webhook(
                        f"**{nick}** {count_val}x **{gift_name}** ({total_gift_diamonds} 💎) gönderdi!",
                        title="💎 Büyük Hediye!",
                        color=0xFE2C55,
                    )

        elif eventType == "Follower":
            total_followers_val = getattr(event, "total_followers", "")
            f_user = getattr(event, "user", None)
            self._award_loyalty(f_user, 25)
            try:
                if str(total_followers_val).strip() != "":
                    self.current_followers = max(self.current_followers, int(total_followers_val))
            except (TypeError, ValueError):
                pass
            _safe_update_state(f"{PLUGIN_ID}.state.follower_count", total_followers_val)
            self._update_goal_progress()
            await self.update_userStates(f_user, "newFollower")
            self.trigger_bool_event("newFollower")
            if f_user is not None:
                self.trigger_welcome(getattr(f_user, "nickname", "") or "")

        elif eventType == "Share":
            self._award_loyalty(getattr(event, "user", None), 15)
            await self.update_userStates(getattr(event, "user", None), "newShare")
            self.trigger_bool_event("newShare")

        elif eventType == "MoreShare":
            _safe_update_state(f"{PLUGIN_ID}.state.newMoreShare.Amount", getattr(event, "amount", ""))
            await self.update_userStates(getattr(event, "user", None), "newMoreShare")
            self.trigger_bool_event("newMoreShare")

        elif eventType == "Join":
            _safe_update_state(f"{PLUGIN_ID}.state.newJoin.ThroughShare", getattr(event, "through_share", False))
            if getattr(event, "total_viewers", None) is not None:
                _safe_update_state(f"{PLUGIN_ID}.state.viewer_count", event.total_viewers)
            await self.update_userStates(getattr(event, "user", None), "newJoin")
            self.trigger_bool_event("newJoin")

        elif eventType == "Comment":
            self._record_comment_rate()
            self.total_messages += 1
            self._record_analytics_point()
            user = getattr(event, "user", None)
            self._record_chatter(user)
            self._award_loyalty(user, 2, msg_delta=1)
            comment_text = getattr(event, "comment", "") or ""
            _safe_update_state(f"{PLUGIN_ID}.state.newComment.Message", comment_text)
            await self.update_userStates(user, "newComment")
            self.trigger_bool_event("newComment")

            stripped = comment_text.strip()
            if stripped.startswith("!") and len(stripped) > 1:
                parts = stripped[1:].split(None, 1)
                cmd_name = parts[0].lower()
                cmd_args = parts[1] if len(parts) > 1 else ""
                now = time.monotonic()
                last_used = self._command_last_used.get(cmd_name)
                if last_used is None or (now - last_used >= self.command_cooldown):
                    self._command_last_used[cmd_name] = now
                    _safe_update_state(f"{PLUGIN_ID}.state.chatCommand.Command", cmd_name)
                    _safe_update_state(f"{PLUGIN_ID}.state.chatCommand.Args", cmd_args)
                    _safe_update_state(
                        f"{PLUGIN_ID}.state.chatCommand.User",
                        getattr(user, "nickname", "") if user else "",
                    )
                    _safe_update_state(
                        f"{PLUGIN_ID}.state.chatCommand.UserID",
                        getattr(user, "user_id", "") if user else "",
                    )
                    self.trigger_bool_event("chatCommand")
                    self.obs.handle_tiktok_event("chatCommand", cmd_name, cmd_args)

                    if cmd_name in ("puan", "points") and user is not None:
                        uid = str(getattr(user, "user_id", "") or getattr(user, "nickname", "") or "")
                        nick = str(getattr(user, "nickname", "") or uid)
                        row = self.db.get_user_points(uid) or self.db.get_user_points(nick)
                        pts = row["points"] if row else 0
                        _safe_update_state(f"{PLUGIN_ID}.state.loyalty.LastQueryUser", nick)
                        _safe_update_state(f"{PLUGIN_ID}.state.loyalty.LastQueryPoints", pts)
                        self.trigger_bool_event("loyaltyQuery")
                    elif cmd_name in ("top", "siralama"):
                        top = self.db.get_top_loyalty(1)
                        top_user = top[0]["nickname"] if top else ""
                        top_pts = top[0]["points"] if top else 0
                        _safe_update_state(f"{PLUGIN_ID}.state.loyalty.LastQueryUser", top_user)
                        _safe_update_state(f"{PLUGIN_ID}.state.loyalty.LastQueryPoints", top_pts)
                        self.trigger_bool_event("loyaltyQuery")
                    elif cmd_name in ("cark", "wheel"):
                        nick = str(getattr(user, "nickname", "") if user else "İzleyici")
                        self.spin_wheel(nick)
                    elif cmd_name in ("odul", "redeem") and cmd_args and user is not None:
                        uid = str(getattr(user, "user_id", "") or getattr(user, "nickname", "") or "")
                        nick = str(getattr(user, "nickname", "") or uid)
                        self.redeem_reward(uid, nick, cmd_args)

                    for cc in self.db.list_custom_commands():
                        if cc["command"] == cmd_name:
                            cc_last = self._custom_cmd_cooldowns.get(cmd_name)
                            if cc_last is None or (now - cc_last >= max(0, int(cc.get("cooldown") or 0))):
                                self._custom_cmd_cooldowns[cmd_name] = now
                                nick = str(getattr(user, "nickname", "") if user else "")
                                resp_text = cc["response"].replace("{user}", nick or "İzleyici")
                                _safe_update_state(f"{PLUGIN_ID}.state.customCommand.Name", cmd_name)
                                _safe_update_state(f"{PLUGIN_ID}.state.customCommand.Response", resp_text)
                                _safe_update_state(f"{PLUGIN_ID}.state.customCommand.User", nick)
                                self.trigger_bool_event("customCommandTriggered")
                                if cc.get("showOverlay", True):
                                    self.last_custom_alert = {
                                        "kind": "command",
                                        "title": f"!{cmd_name}",
                                        "text": resp_text,
                                        "seq": int(self.last_custom_alert.get("seq", 0)) + 1,
                                    }
                            break

        elif eventType == "Envelope":
            box_data = getattr(event, "treasure_box_data", None)
            _safe_update_state(
                f"{PLUGIN_ID}.state.newEnvelope.Coins",
                getattr(box_data, "coins", "") if box_data else "",
            )
            await self.update_userStates(getattr(event, "treasure_box_user", None), "newEnvelope")
            self.trigger_bool_event("newEnvelope")

        elif eventType == "Emote":
            emote = getattr(event, "emote", None)
            emote_img = getattr(emote, "image", None) if emote else None
            _safe_update_state(
                f"{PLUGIN_ID}.state.newEmote.EmoteID",
                getattr(emote, "emote_id", "") if emote else "",
            )
            emote_url = getattr(emote_img, "url", None) if emote_img else None
            emote_b64 = await self._get_image_base64(emote_url)
            if emote_b64:
                _safe_update_state(f"{PLUGIN_ID}.state.newEmote.EmoteImage", emote_b64)
            await self.update_userStates(getattr(event, "user", None), "newEmote")
            self.trigger_bool_event("newEmote")

        elif eventType == "Question":
            _safe_update_state(f"{PLUGIN_ID}.state.newQuestion.Question", getattr(event, "question", ""))
            await self.update_userStates(getattr(event, "user", None), "newQuestion")
            self.trigger_bool_event("newQuestion")

        elif eventType == "UserRanking":
            user = getattr(event, "user", None)
            _safe_update_state(
                f"{PLUGIN_ID}.state.userRankingUpdate.Name",
                getattr(user, "nickname", "") if user else "",
            )
            _safe_update_state(
                f"{PLUGIN_ID}.state.userRankingUpdate.UserID",
                getattr(user, "user_id", "") if user else "",
            )
            _safe_update_state(f"{PLUGIN_ID}.state.userRankingUpdate.Rank", getattr(event, "rank", ""))
            _safe_update_state(f"{PLUGIN_ID}.state.userRankingUpdate.Label", getattr(event, "label", ""))
            self.trigger_bool_event("userRankingUpdate")

        elif eventType == "RankingUpdate":
            _safe_update_state(f"{PLUGIN_ID}.state.rankingUpdate.Type", getattr(event, "type", ""))
            _safe_update_state(f"{PLUGIN_ID}.state.rankingUpdate.Rank", getattr(event, "rank", ""))
            _safe_update_state(f"{PLUGIN_ID}.state.rankingUpdate.Label", getattr(event, "label", ""))
            self.trigger_bool_event("rankingUpdate")

        elif eventType == "MicBattleStart":
            users = getattr(event, "battle_users", None) or []
            names = ", ".join(filter(None, [getattr(u, "nickname", "") for u in users]))
            _safe_update_state(f"{PLUGIN_ID}.state.micBattle.Status", "Ongoing")
            _safe_update_state(f"{PLUGIN_ID}.state.micBattle.Users", names)
            _safe_update_state(f"{PLUGIN_ID}.state.micBattle.Host1.UserID", getattr(users[0], "user_id", "") if len(users) > 0 else "")
            _safe_update_state(f"{PLUGIN_ID}.state.micBattle.Host1.Points", "0" if len(users) > 0 else "")
            _safe_update_state(f"{PLUGIN_ID}.state.micBattle.Host2.UserID", getattr(users[1], "user_id", "") if len(users) > 1 else "")
            _safe_update_state(f"{PLUGIN_ID}.state.micBattle.Host2.Points", "0" if len(users) > 1 else "")
            self.trigger_bool_event("micBattleStart")
            self.obs.handle_tiktok_event("micBattleStart")

        elif eventType == "MicBattleUpdate":
            status_code = getattr(event, "battle_status", None)
            if status_code == 1:
                status_text = "Ongoing"
            elif status_code == 2:
                status_text = "Ended"
            else:
                status_text = str(status_code) if status_code is not None else ""
            armies = getattr(event, "battle_armies", None) or []
            _safe_update_state(f"{PLUGIN_ID}.state.micBattle.Status", status_text)
            _safe_update_state(f"{PLUGIN_ID}.state.micBattle.Host1.UserID", getattr(armies[0], "host_user_id", "") if len(armies) > 0 else "")
            _safe_update_state(f"{PLUGIN_ID}.state.micBattle.Host1.Points", getattr(armies[0], "points", "") if len(armies) > 0 else "")
            _safe_update_state(f"{PLUGIN_ID}.state.micBattle.Host2.UserID", getattr(armies[1], "host_user_id", "") if len(armies) > 1 else "")
            _safe_update_state(f"{PLUGIN_ID}.state.micBattle.Host2.Points", getattr(armies[1], "points", "") if len(armies) > 1 else "")
            self.trigger_bool_event("micBattleUpdate")

    async def on_connect(self, event: ConnectEvent) -> None:
        """When the Streamer connects to TikTok Live Chat."""
        room_id = getattr(self.tiktok, "room_id", "?") if self.tiktok else "?"
        g_log.info("Connected to Room ID: %s", room_id)
        self.last_error = ""
        self.session_started_at = time.time()
        self.set_status("Connected")
        self.start_timer_loop()
        if self.discord_webhook_url and self.discord_notify_live:
            self.send_discord_webhook(
                f"**{self.Username or 'Creator'}** TikTok Live yayını başladı!",
                title="🔴 Yayın Başladı!",
                color=0x57AD72,
            )
        if self.tiktok:
            try:
                room_info = getattr(self.tiktok, "room_info", None)
                if not isinstance(room_info, dict):
                    room_info = await self.tiktok.retrieve_room_info()
                if isinstance(room_info, dict) and room_info.get("share_url"):
                    _safe_update_state(f"{PLUGIN_ID}.state.ShareURL", room_info["share_url"])
            except Exception as e:
                g_log.debug(f"Could not retrieve room info on connect: {e}")

    async def on_disconnect(self, event: DisconnectEvent) -> None:
        """When the client disconnects from TikTok Live Chat."""
        g_log.info("Disconnected from TikTok Live Chat")
        self.set_status("Disconnected")

    async def on_error(self, error: Exception) -> None:
        """Capture runtime errors emitted by TikTokLiveClient while connected."""
        detail = _format_tiktok_error(error)
        self.last_error = detail
        g_log.warning(f"TikTok client error: {detail}")

    async def on_live_end(self, event: LiveEndEvent) -> None:
        """When the livestream ends."""
        g_log.info("TikTok Live stream ended.")
        self.startup = False
        self._stop_event.set()
        self.stop_timer_loop()
        if self.peak_viewers > 0 or self.total_messages > 0 or self.total_diamonds > 0:
            saved_s = self.save_current_session()
            if self.discord_webhook_url and self.discord_notify_summary:
                self.send_discord_webhook(
                    f"Kanal: **{saved_s['channel']}** · Zirve İzleyici: **{saved_s['peakViewers']}** · Elmas: **{saved_s['totalDiamonds']} 💎** · Mesaj: **{saved_s['totalMessages']}**",
                    title="📊 Yayın Özeti",
                    color=0x25F4EE,
                )
        self.set_status("Stream Ended")
        self.trigger_bool_event("liveEnded")
        if self.tiktok:
            try:
                self.tiktok.stop()
            except Exception as e:
                g_log.debug(f"Error stopping client on live_end: {e}")

    async def on_intro_message(self, event: IntroMessageEvent) -> None:
        """When stream intro message arrives."""
        title = getattr(event, "title", "") or ""
        content = getattr(event, "content", "") or ""
        g_log.debug(f"Intro message: {title} - {content}")
        _safe_update_state(f"{PLUGIN_ID}.state.introMessage.Title", title)
        _safe_update_state(f"{PLUGIN_ID}.state.introMessage.Content", content)
        self.trigger_bool_event("introMessage")

    async def on_comment(self, event: CommentEvent) -> None:
        """Called when a comment is received."""
        user = getattr(event, "user", None)
        user_info = getattr(user, "info", None) if user else None
        nickname = getattr(user, "nickname", "") if user else ""
        comment = getattr(event, "comment", "") or ""
        g_log.debug(f"{nickname} -> {comment}")

        if self._is_message_blocked(nickname, comment):
            self.filtered_count += 1
            _safe_update_state(f"{PLUGIN_ID}.state.moderation.FilteredCount", self.filtered_count)
            g_log.debug(f"Blocked comment from {nickname}")
            return

        if self.slow_mode_sec > 0:
            ukey = str(getattr(user, "user_id", "") or nickname or "")
            if ukey:
                now_m = time.monotonic()
                prev_m = self._user_last_comment.get(ukey)
                if prev_m is not None and (now_m - prev_m < self.slow_mode_sec):
                    self.filtered_count += 1
                    _safe_update_state(f"{PLUGIN_ID}.state.moderation.FilteredCount", self.filtered_count)
                    return
                self._user_last_comment[ukey] = now_m

        self._record_poll_vote(user, comment)
        self._record_giveaway_entry(user, comment)

        self.last_5_messages.append({
            "nickname": nickname,
            "comment": comment,
            "user_id": getattr(user, "user_id", "") if user else "",
            "followers": getattr(user_info, "followers", "") if user_info else "",
            "follow_role": getattr(user_info, "follow_role", "") if user_info else "",
            "avatar_url": _extract_avatar_url(user) if user else None,
        })
        await self.update_message_states()
        await self.update_states_from_events(event, "Comment")

    async def on_follow(self, event: FollowEvent) -> None:
        """When a user follows the stream."""
        user_id = getattr(getattr(event, "user", None), "user_id", "?")
        g_log.debug(f"{user_id} followed!")
        await self.update_states_from_events(event, "Follower")

    async def on_like(self, event: LikeEvent) -> None:
        """When a user likes the stream."""
        user_id = getattr(getattr(event, "user", None), "user_id", "?")
        g_log.debug(f"{user_id} liked the stream {event.likes} times, total likes: {event.total_likes}")
        await self.update_states_from_events(event, "Like")

    async def on_share(self, event: ShareEvent) -> None:
        """When a user shares the stream."""
        user_id = getattr(getattr(event, "user", None), "user_id", "?")
        g_log.debug(f"{user_id} shared the stream!")
        await self.update_states_from_events(event, "Share")

    async def on_more_share(self, event: MoreShareEvent) -> None:
        """When a user shares the stream with more than 5/10 people."""
        user_id = getattr(getattr(event, "user", None), "user_id", "?")
        g_log.debug(f"{user_id} shared the stream to {event.amount}+ people!")
        await self.update_states_from_events(event, "MoreShare")

    async def on_join(self, event: JoinEvent) -> None:
        """When a user joins the room."""
        user_id = getattr(getattr(event, "user", None), "user_id", "?")
        g_log.debug(f"{user_id} joined the stream!")
        await self.update_states_from_events(event, "Join")

    async def on_gift(self, event: GiftEvent) -> None:
        """When a gift is sent to user."""
        gift = getattr(event, "gift", None)
        gift_info = getattr(gift, "info", None) if gift else None
        user_id = getattr(getattr(event, "user", None), "user_id", "?")
        gift_type = getattr(gift_info, "type", None) if gift_info else None
        gift_name = getattr(gift_info, "name", "") if gift_info else ""
        repeat_end = getattr(gift, "repeat_end", 0) if gift else 0
        count = getattr(gift, "count", 1) if gift else 1

        if gift_type == 1:
            if not repeat_end:
                g_log.debug(f"{user_id} is streaking {count}x \"{gift_name}\"")
                return
            g_log.debug(f"{user_id} sent {count}x \"{gift_name}\"")
        else:
            g_log.debug(f"{user_id} sent \"{gift_name}\"")

        await self.update_states_from_events(event, "Gift")

    async def on_envelope(self, event: EnvelopeEvent) -> None:
        """When a user sends a treasure box / envelope."""
        g_log.debug("Received envelope event")
        await self.update_states_from_events(event, "Envelope")

    async def on_emote(self, event: EmoteEvent) -> None:
        """When a subscriber sends an emote."""
        g_log.debug("Received emote event")
        await self.update_states_from_events(event, "Emote")

    async def on_question(self, event: QuestionEvent) -> None:
        """When a viewer asks a Q&A question."""
        g_log.debug(f"Received question: {getattr(event, 'question', '')}")
        await self.update_states_from_events(event, "Question")

    async def on_user_ranking_update(self, event: UserRankingUpdateEvent) -> None:
        """When a user ranking updates."""
        g_log.debug(f"User ranking update: rank={getattr(event, 'rank', '')}")
        await self.update_states_from_events(event, "UserRanking")

    async def on_ranking_update(self, event: RankingUpdateEvent) -> None:
        """When stream ranking updates."""
        g_log.debug(f"Stream ranking update: rank={getattr(event, 'rank', '')}")
        await self.update_states_from_events(event, "RankingUpdate")

    async def on_mic_battle_start(self, event: MicBattleStartEvent) -> None:
        """When a mic battle starts."""
        g_log.debug("Mic battle started")
        await self.update_states_from_events(event, "MicBattleStart")

    async def on_mic_battle_update(self, event: MicBattleUpdateEvent) -> None:
        """When mic battle scores update."""
        g_log.debug(f"Mic battle update: status={getattr(event, 'battle_status', '')}")
        await self.update_states_from_events(event, "MicBattleUpdate")

    async def on_viewercountUpdate(self, event: ViewerUpdateEvent) -> None:
        """Called when the viewer count changes."""
        vc = getattr(event, "viewer_count", 0) or 0
        self._record_analytics_point(int(vc))
        _safe_update_state(f"{PLUGIN_ID}.state.viewer_count", vc)
        top_viewers = getattr(event, "top_viewers", None) or []
        for idx in range(1, 6):
            if idx <= len(top_viewers):
                viewer = top_viewers[idx - 1]
                viewer_user = getattr(viewer, "user", None)
                _safe_update_state(
                    f"{PLUGIN_ID}.state.top_viewer_{idx}.Name",
                    getattr(viewer_user, "nickname", "") if viewer_user else "",
                )
                _safe_update_state(
                    f"{PLUGIN_ID}.state.top_viewer_{idx}.UserID",
                    getattr(viewer_user, "user_id", "") if viewer_user else "",
                )
                _safe_update_state(
                    f"{PLUGIN_ID}.state.top_viewer_{idx}.CoinsGiven",
                    getattr(viewer, "coins_given", ""),
                )
            else:
                _safe_update_state(f"{PLUGIN_ID}.state.top_viewer_{idx}.Name", "")
                _safe_update_state(f"{PLUGIN_ID}.state.top_viewer_{idx}.UserID", "")
                _safe_update_state(f"{PLUGIN_ID}.state.top_viewer_{idx}.CoinsGiven", "")

    def trigger_test_event(self, event_type: str = "Comment") -> None:
        """Fire a sample event through normal handlers (useful for testing TP & Web UI)."""
        test_user = types.SimpleNamespace(
            nickname="TestStreamer",
            user_id=999001,
            info=types.SimpleNamespace(followers=1500, follow_role=1),
            avatar=types.SimpleNamespace(urls=[]),
        )

        async def _run():
            kind = (event_type or "Comment").strip()
            if kind == "Follower":
                await self.on_follow(types.SimpleNamespace(user=test_user, total_followers=1501))
            elif kind == "Like":
                await self.on_like(types.SimpleNamespace(user=test_user, likes=10, total_likes=2500))
            elif kind == "Gift":
                await self.on_gift(
                    types.SimpleNamespace(
                        user=test_user,
                        gift=types.SimpleNamespace(
                            id=5655,
                            count=5,
                            repeat_end=1,
                            info=types.SimpleNamespace(type=1, name="Rose", diamond_count=1),
                        ),
                    )
                )
            elif kind == "Share":
                await self.on_share(types.SimpleNamespace(user=test_user))
            elif kind == "Command":
                await self.on_comment(
                    types.SimpleNamespace(user=test_user, comment="!tts Merhaba TouchPortal!")
                )
            elif kind == "BigGift":
                await self.on_gift(
                    types.SimpleNamespace(
                        user=test_user,
                        gift=types.SimpleNamespace(
                            id=5879,
                            count=1,
                            repeat_end=1,
                            info=types.SimpleNamespace(type=1, name="Lion", diamond_count=max(100, self.big_gift_threshold)),
                        ),
                    )
                )
            else:
                await self.on_comment(
                    types.SimpleNamespace(user=test_user, comment="TouchPortal test mesaji!")
                )

        asyncio.run(_run())


tk = TikTok_Client()
_embedded_web_server = None
_embedded_web_port: Optional[int] = None


def start_embedded_web_dashboard(port: int = 8080) -> None:
    global _embedded_web_server, _embedded_web_port
    if _embedded_web_server is not None:
        return
    try:
        from web_server import start_web_server

        srv, _ = start_web_server(host="0.0.0.0", port=port, client=tk)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        _embedded_web_server = srv
        _embedded_web_port = port
        g_log.info(f"Web Dashboard listening on http://0.0.0.0:{port}")
    except Exception as e:
        g_log.warning(f"Failed to start Web Dashboard on port {port}: {e}")


def stop_embedded_web_dashboard() -> None:
    global _embedded_web_server, _embedded_web_port
    if _embedded_web_server is not None:
        try:
            _embedded_web_server.shutdown()
            _embedded_web_server.server_close()
        except Exception:
            pass
        _embedded_web_server = None
        _embedded_web_port = None


def handleSettings(settings, on_connect: bool = False) -> None:
    parsed = {}
    for item in settings:
        parsed.update(item)

    new_username = (parsed.get("TikTok Username") or "").strip()
    auto_connect = str(parsed.get("Auto Connect", "False")).strip().lower() == "true"

    if "Big Gift Diamond Threshold" in parsed:
        try:
            tk.big_gift_threshold = max(1, int(parsed.get("Big Gift Diamond Threshold") or 100))
        except (TypeError, ValueError):
            pass

    if "Chat Command Cooldown (sec)" in parsed:
        try:
            tk.command_cooldown = max(0.0, float(parsed.get("Chat Command Cooldown (sec)") or 3))
        except (TypeError, ValueError):
            pass

    enable_web = str(parsed.get("Enable Web Dashboard", "False")).strip().lower() == "true"
    try:
        web_port = int(parsed.get("Web Dashboard Port") or 8080)
    except (TypeError, ValueError):
        web_port = 8080

    if enable_web:
        start_embedded_web_dashboard(web_port)

    if "Blocked Words (comma-separated)" in parsed or "Block Links in Chat & TTS" in parsed:
        raw_words = str(parsed.get("Blocked Words (comma-separated)") or "")
        words = [w.strip() for w in raw_words.split(",") if w.strip()]
        block_links = str(parsed.get("Block Links in Chat & TTS", "False")).strip().lower() == "true"
        tk.set_moderation(words, block_links)

    obs_url = (parsed.get("OBS WebSocket URL") or "").strip()
    obs_pw = parsed.get("OBS WebSocket Password")
    obs_auto = str(parsed.get("OBS Auto Connect", "False")).strip().lower() == "true"
    if obs_auto and obs_url:
        tk.obs.connect(obs_url, obs_pw)

    username_changed = new_username != (tk.Username or "")
    tk.Username = new_username

    if tk.isalive and username_changed:
        tk.stop_TikTok_Thread()

    if auto_connect and tk.Username:
        tk.start_thread()


# --- On Startup --- #
@TPClient.on(TP.TYPES.onConnect)
def onConnect(data):
    global latest_update_tag
    g_log.info(f"Connected to TP v{data.get('tpVersionString', '?')}, plugin v{data.get('pluginVersion', '?')}.")
    g_log.debug(f"Connection: {data}")
    tk.set_status("Disconnected")

    if settings := data.get("settings"):
        handleSettings(settings, True)

    try:
        github_check, message = plugin_update_check(str(data.get("pluginVersion", __version__)))
        if github_check:
            latest_update_tag = github_check
            TPClient.showNotification(
                notificationId=f"{PLUGIN_ID}.TP.Plugins.Update_Check",
                title=f"{PLUGIN_NAME} {github_check} is available",
                msg=(
                    f"A new version of {PLUGIN_NAME} is available and ready to Download.\n"
                    f"This may include Bug Fixes and or New Features\n\nPatch Notes\n{message}"
                ),
                options=[{
                    "id": f"{PLUGIN_ID}.tp.update.download",
                    "title": "Click to Update!",
                }],
            )
    except Exception as e:
        g_log.warning(f"Error Checking for Updates: {e}")


# --- Settings handler --- #
@TPClient.on(TP.TYPES.onSettingUpdate)
def onSettingUpdate(data):
    g_log.debug(f"Settings: {data}")
    if settings := data.get("values"):
        handleSettings(settings, False)


@TPClient.on(TP.TYPES.onListChange)
def listChangeAction(data):
    g_log.debug(f"ListChange: {data}")


@TPClient.on(TP.TYPES.onNotificationOptionClicked)
def onNotificationClicked(data):
    if data.get("optionId") == f"{PLUGIN_ID}.tp.update.download":
        try:
            tag = latest_update_tag or TP.Tools.updateCheck(GITHUB_USER_NAME, GITHUB_PLUGIN_NAME)
            url = f"https://github.com/{GITHUB_USER_NAME}/{GITHUB_PLUGIN_NAME}/releases/tag/{tag}"
            webbrowser.open(url, new=0, autoraise=True)
        except Exception as e:
            g_log.warning(f"Failed to open update release URL: {e}")


# --- Action handler --- #
@TPClient.on(TP.TYPES.onAction)
def onAction(data):
    g_log.debug(f"Action: {data}")
    action_id = data.get("actionId")
    action_data = data.get("data") or []

    if action_id == f"{PLUGIN_ID}.act.Connect":
        if not action_data:
            return
        value = action_data[0].get("value")
        if value == "Disconnect":
            tk.stop_TikTok_Thread()
        elif value == "Connect":
            tk.start_thread()

    elif action_id == f"{PLUGIN_ID}.act.SetUsername":
        if not action_data:
            return
        new_user = (action_data[0].get("value") or "").strip()
        if not new_user:
            return
        was_running = tk.isalive
        if was_running:
            tk.stop_TikTok_Thread()
        tk.clear_session_states()
        tk.Username = new_user
        if was_running:
            tk.start_thread()

    elif action_id == f"{PLUGIN_ID}.act.ClearChat":
        tk.clear_session_states()

    elif action_id == f"{PLUGIN_ID}.act.TriggerTest":
        event_choice = (action_data[0].get("value") if action_data else None) or "Comment"
        tk.trigger_test_event(event_choice)

    elif action_id == f"{PLUGIN_ID}.act.SetGoal":
        if len(action_data) >= 2:
            g_type = action_data[0].get("value") or "Diamonds"
            try:
                g_target = int(action_data[1].get("value") or 1000)
                tk.set_goal(g_type, g_target)
            except (TypeError, ValueError):
                pass

    elif action_id == f"{PLUGIN_ID}.act.ResetLeaderboard":
        tk.reset_leaderboard()

    elif action_id == f"{PLUGIN_ID}.act.StartPoll":
        q = (action_data[0].get("value") if len(action_data) > 0 else "") or "Next?"
        o1 = (action_data[1].get("value") if len(action_data) > 1 else "") or "Option 1"
        o2 = (action_data[2].get("value") if len(action_data) > 2 else "") or "Option 2"
        tk.start_poll(q, o1, o2)

    elif action_id == f"{PLUGIN_ID}.act.StopPoll":
        tk.stop_poll()

    elif action_id == f"{PLUGIN_ID}.act.StartGiveaway":
        kw = (action_data[0].get("value") if action_data else "") or "!katil"
        tk.start_giveaway(kw)

    elif action_id == f"{PLUGIN_ID}.act.DrawGiveaway":
        tk.draw_giveaway_winner()

    elif action_id == f"{PLUGIN_ID}.act.StopGiveaway":
        tk.stop_giveaway()

    elif action_id == f"{PLUGIN_ID}.act.OBSSwitchScene":
        if action_data:
            tk.obs.switch_scene((action_data[0].get("value") or "").strip())

    elif action_id == f"{PLUGIN_ID}.act.OBSToggleSource":
        if len(action_data) >= 2:
            sc = (action_data[0].get("value") or "").strip()
            src = (action_data[1].get("value") or "").strip()
            try:
                dur = int(action_data[2].get("value") or 5) if len(action_data) >= 3 else 5
            except (TypeError, ValueError):
                dur = 5
            tk.obs.toggle_source(sc, src, True, dur)

    elif action_id == f"{PLUGIN_ID}.act.AddLoyaltyPoints":
        if len(action_data) >= 2:
            u = (action_data[0].get("value") or "").strip()
            try:
                pts = int(action_data[1].get("value") or 0)
            except (TypeError, ValueError):
                pts = 0
            if u and pts > 0:
                tk.add_loyalty_points(u, pts)

    elif action_id == f"{PLUGIN_ID}.act.ResetLoyaltyPoints":
        tk.reset_loyalty_points()

    elif action_id == f"{PLUGIN_ID}.act.PinLatestMessage":
        tk.pin_latest_message()

    elif action_id == f"{PLUGIN_ID}.act.UnpinMessage":
        tk.unpin_message()

    elif action_id == f"{PLUGIN_ID}.act.TriggerTimerAnnouncement":
        if action_data:
            t_title = (action_data[0].get("value") if len(action_data) > 0 else "Duyuru") or "Duyuru"
            t_msg = (action_data[1].get("value") if len(action_data) > 1 else "") or ""
            if t_msg:
                tk.send_announcement(t_title, t_msg, "timer")

    elif action_id == f"{PLUGIN_ID}.act.SpinWheel":
        tk.spin_wheel("TouchPortal")

    elif action_id == f"{PLUGIN_ID}.act.ProcessNextReward":
        tk.process_next_redemption()

    elif action_id == f"{PLUGIN_ID}.act.SetSlowMode":
        if action_data:
            try:
                sec = int(action_data[0].get("value") or 0)
            except (TypeError, ValueError):
                sec = 0
            tk.set_slow_mode(sec)

    elif action_id == f"{PLUGIN_ID}.act.SendDiscordWebhook":
        if action_data:
            msg = (action_data[0].get("value") or "").strip()
            if msg:
                tk.send_discord_webhook(msg, title="📢 Streamer Duyurusu")


# Shutdown handler
@TPClient.on(TP.TYPES.onShutdown)
def onShutdown(data):
    g_log.info("Received shutdown event from TP Client.")
    tk.stop_timer_loop()
    tk.stop_TikTok_Thread()
    tk.obs.disconnect()


def run_tk() -> None:
    """Backward-compatible wrapper to start the TikTok client thread."""
    tk.start_thread()


def main() -> int:
    global TPClient, g_log
    ret = 0

    logFile = f"./{PLUGIN_ID}.log"
    logStream = sys.stdout

    parser = ArgumentParser(fromfile_prefix_chars="@")
    parser.add_argument("-d", action="store_true", help="Use debug logging.")
    parser.add_argument("-w", action="store_true", help="Only log warnings and errors.")
    parser.add_argument("-q", action="store_true", help="Disable all logging (quiet).")
    parser.add_argument(
        "-l",
        metavar="<logfile>",
        default=None,
        help=f"Log file name (default is '{logFile}'). Use 'none' to disable file logging.",
    )
    parser.add_argument(
        "-s",
        metavar="<stream>",
        default="stdout",
        help="Log to output stream: 'stdout' (default), 'stderr', or 'none'.",
    )
    parser.add_argument(
        "--web",
        action="store_true",
        help="Also start the live web dashboard alongside TouchPortal.",
    )
    parser.add_argument(
        "--web-port",
        type=int,
        default=8080,
        help="Port for the live web dashboard when --web is enabled (default: 8080).",
    )

    opts = parser.parse_args()
    del parser

    logLevel = "INFO"
    if opts.q:
        logLevel = None
    elif opts.d:
        logLevel = "DEBUG"
    elif opts.w:
        logLevel = "WARNING"

    if opts.l is not None:
        l_val = opts.l.strip()
        logFile = None if l_val.lower() == "none" else l_val

    s_val = opts.s.strip().lower() if opts.s else "stdout"
    if s_val == "stderr":
        logStream = sys.stderr
    elif s_val == "stdout":
        logStream = sys.stdout
    else:
        logStream = None

    TPClient.setLogFile(logFile)
    TPClient.setLogStream(logStream)
    TPClient.setLogLevel(logLevel)

    g_log.info(f"Starting {TP_PLUGIN_INFO['name']} v{__version__} on {sys.platform}.")

    if opts.web:
        start_embedded_web_dashboard(opts.web_port)

    try:
        TPClient.connect()
        g_log.info("TP Client closed.")
    except KeyboardInterrupt:
        g_log.warning("Caught keyboard interrupt, exiting.")
    except Exception:
        from traceback import format_exc

        g_log.error(f"Exception in TP Client:\n{format_exc()}")
        ret = -1
    finally:
        tk.stop_TikTok_Thread()
        tk.obs.disconnect()
        stop_embedded_web_dashboard()
        TPClient.disconnect()

    g_log.info(f"{TP_PLUGIN_INFO['name']} stopped.")
    return ret


if __name__ == "__main__":
    sys.exit(main())
