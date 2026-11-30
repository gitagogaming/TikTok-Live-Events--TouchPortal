"""Persistent SQLite storage for viewer loyalty points and gift trigger rules."""

import json
import os
import sqlite3
import threading
import time
from typing import Any, Dict, List, Optional


DEFAULT_DB_PATH = os.path.join(os.getcwd(), "data", "stream_data.db")


class StreamDatabase:
    """Thread-safe SQLite helper for loyalty points and gift trigger rules."""

    def __init__(self, db_path: Optional[str] = None) -> None:
        self.db_path = db_path or DEFAULT_DB_PATH
        self._lock = threading.Lock()
        parent = os.path.dirname(os.path.abspath(self.db_path))
        if parent:
            os.makedirs(parent, exist_ok=True)
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_schema(self) -> None:
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS loyalty_points (
                    user_key TEXT PRIMARY KEY,
                    nickname TEXT NOT NULL,
                    points INTEGER NOT NULL DEFAULT 0,
                    messages_count INTEGER NOT NULL DEFAULT 0,
                    likes_count INTEGER NOT NULL DEFAULT 0,
                    diamonds_count INTEGER NOT NULL DEFAULT 0,
                    updated_at REAL NOT NULL DEFAULT 0
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS gift_rules (
                    rule_id TEXT PRIMARY KEY,
                    gift_name TEXT NOT NULL DEFAULT '',
                    min_diamonds INTEGER NOT NULL DEFAULT 1,
                    tts_template TEXT NOT NULL DEFAULT '',
                    sound_preset TEXT NOT NULL DEFAULT 'chime',
                    custom_audio TEXT NOT NULL DEFAULT '',
                    obs_scene TEXT NOT NULL DEFAULT '',
                    obs_source_scene TEXT NOT NULL DEFAULT '',
                    obs_source_name TEXT NOT NULL DEFAULT '',
                    obs_source_duration INTEGER NOT NULL DEFAULT 5
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS custom_commands (
                    cmd_name TEXT PRIMARY KEY,
                    response_text TEXT NOT NULL,
                    cooldown_sec INTEGER NOT NULL DEFAULT 5,
                    show_overlay INTEGER NOT NULL DEFAULT 1
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS scheduled_timers (
                    timer_id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    message_text TEXT NOT NULL,
                    interval_sec INTEGER NOT NULL DEFAULT 180,
                    enabled INTEGER NOT NULL DEFAULT 1
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS session_history (
                    session_id TEXT PRIMARY KEY,
                    channel TEXT NOT NULL,
                    started_at REAL NOT NULL,
                    ended_at REAL NOT NULL,
                    peak_viewers INTEGER NOT NULL DEFAULT 0,
                    total_likes INTEGER NOT NULL DEFAULT 0,
                    total_followers INTEGER NOT NULL DEFAULT 0,
                    total_diamonds INTEGER NOT NULL DEFAULT 0,
                    total_messages INTEGER NOT NULL DEFAULT 0
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS loyalty_rewards (
                    reward_id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    cost INTEGER NOT NULL DEFAULT 100,
                    cmd_alias TEXT NOT NULL DEFAULT '',
                    tts_text TEXT NOT NULL DEFAULT '',
                    obs_scene TEXT NOT NULL DEFAULT '',
                    enabled INTEGER NOT NULL DEFAULT 1
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS reward_redemptions (
                    redemption_id TEXT PRIMARY KEY,
                    user_key TEXT NOT NULL,
                    nickname TEXT NOT NULL,
                    reward_id TEXT NOT NULL,
                    reward_title TEXT NOT NULL,
                    cost INTEGER NOT NULL DEFAULT 0,
                    status TEXT NOT NULL DEFAULT 'pending',
                    created_at REAL NOT NULL
                )
                """
            )
            conn.commit()

    def add_points(
        self,
        user_key: str,
        nickname: str,
        delta_points: int,
        messages_delta: int = 0,
        likes_delta: int = 0,
        diamonds_delta: int = 0,
    ) -> int:
        clean_key = str(user_key or nickname or "anon").strip()
        clean_nick = str(nickname or clean_key).strip()
        now = time.time()
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT INTO loyalty_points (
                    user_key, nickname, points, messages_count, likes_count, diamonds_count, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(user_key) DO UPDATE SET
                    nickname = CASE WHEN excluded.nickname != '' THEN excluded.nickname ELSE loyalty_points.nickname END,
                    points = MAX(0, loyalty_points.points + excluded.points),
                    messages_count = loyalty_points.messages_count + excluded.messages_count,
                    likes_count = loyalty_points.likes_count + excluded.likes_count,
                    diamonds_count = loyalty_points.diamonds_count + excluded.diamonds_count,
                    updated_at = excluded.updated_at
                """,
                (clean_key, clean_nick, max(0, int(delta_points)), messages_delta, likes_delta, diamonds_delta, now),
            )
            row = conn.execute(
                "SELECT points FROM loyalty_points WHERE user_key = ?", (clean_key,)
            ).fetchone()
            conn.commit()
            return int(row["points"]) if row else 0

    def get_user_points(self, identifier: str) -> Optional[Dict[str, Any]]:
        clean = str(identifier or "").strip()
        if not clean:
            return None
        with self._lock, self._connect() as conn:
            row = conn.execute(
                """
                SELECT user_key, nickname, points, messages_count, likes_count, diamonds_count
                FROM loyalty_points
                WHERE user_key = ? OR LOWER(nickname) = LOWER(?)
                LIMIT 1
                """,
                (clean, clean),
            ).fetchone()
            return dict(row) if row else None

    def get_top_loyalty(self, limit: int = 10) -> List[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                """
                SELECT user_key, nickname, points, messages_count, likes_count, diamonds_count
                FROM loyalty_points
                ORDER BY points DESC, updated_at DESC
                LIMIT ?
                """,
                (max(1, int(limit)),),
            ).fetchall()
            return [dict(r) for r in rows]

    def count_loyalty_users(self) -> int:
        with self._lock, self._connect() as conn:
            row = conn.execute("SELECT COUNT(*) AS cnt FROM loyalty_points").fetchone()
            return int(row["cnt"]) if row else 0

    def reset_loyalty(self) -> None:
        with self._lock, self._connect() as conn:
            conn.execute("DELETE FROM loyalty_points")
            conn.commit()

    def spend_points(self, identifier: str, cost: int) -> Optional[Dict[str, Any]]:
        """Atomically deduct `cost` points if the user has enough balance."""
        clean = str(identifier or "").strip()
        need = max(0, int(cost or 0))
        if not clean:
            return None
        with self._lock, self._connect() as conn:
            row = conn.execute(
                """
                SELECT user_key, nickname, points
                FROM loyalty_points
                WHERE user_key = ? OR LOWER(nickname) = LOWER(?)
                LIMIT 1
                """,
                (clean, clean),
            ).fetchone()
            if not row or int(row["points"]) < need:
                return None
            new_balance = int(row["points"]) - need
            conn.execute(
                "UPDATE loyalty_points SET points = ?, updated_at = ? WHERE user_key = ?",
                (new_balance, time.time(), row["user_key"]),
            )
            conn.commit()
            return {"user_key": row["user_key"], "nickname": row["nickname"], "points": new_balance}

    def list_gift_rules(self) -> List[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                """
                SELECT rule_id, gift_name, min_diamonds, tts_template, sound_preset,
                       custom_audio, obs_scene, obs_source_scene, obs_source_name, obs_source_duration
                FROM gift_rules
                ORDER BY min_diamonds DESC, rule_id ASC
                """
            ).fetchall()
            return [
                {
                    "id": r["rule_id"],
                    "giftName": r["gift_name"],
                    "minDiamonds": r["min_diamonds"],
                    "ttsTemplate": r["tts_template"],
                    "soundPreset": r["sound_preset"],
                    "customAudio": r["custom_audio"],
                    "obsScene": r["obs_scene"],
                    "obsSourceScene": r["obs_source_scene"],
                    "obsSourceName": r["obs_source_name"],
                    "obsSourceDuration": r["obs_source_duration"],
                }
                for r in rows
            ]

    def save_gift_rule(self, rule: Dict[str, Any]) -> Dict[str, Any]:
        rule_id = str(rule.get("id") or f"rule_{int(time.time() * 1000)}").strip()
        gift_name = str(rule.get("giftName") or "").strip()
        min_diamonds = max(1, int(rule.get("minDiamonds") or 1))
        tts_template = str(rule.get("ttsTemplate") or "{user} {count}x {gift} gönderdi!").strip()
        sound_preset = str(rule.get("soundPreset") or "chime").strip()
        custom_audio = str(rule.get("customAudio") or "").strip()
        obs_scene = str(rule.get("obsScene") or "").strip()
        obs_source_scene = str(rule.get("obsSourceScene") or "").strip()
        obs_source_name = str(rule.get("obsSourceName") or "").strip()
        obs_source_duration = max(0, int(rule.get("obsSourceDuration") or 5))

        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT INTO gift_rules (
                    rule_id, gift_name, min_diamonds, tts_template, sound_preset,
                    custom_audio, obs_scene, obs_source_scene, obs_source_name, obs_source_duration
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(rule_id) DO UPDATE SET
                    gift_name = excluded.gift_name,
                    min_diamonds = excluded.min_diamonds,
                    tts_template = excluded.tts_template,
                    sound_preset = excluded.sound_preset,
                    custom_audio = excluded.custom_audio,
                    obs_scene = excluded.obs_scene,
                    obs_source_scene = excluded.obs_source_scene,
                    obs_source_name = excluded.obs_source_name,
                    obs_source_duration = excluded.obs_source_duration
                """,
                (
                    rule_id,
                    gift_name,
                    min_diamonds,
                    tts_template,
                    sound_preset,
                    custom_audio,
                    obs_scene,
                    obs_source_scene,
                    obs_source_name,
                    obs_source_duration,
                ),
            )
            conn.commit()
        return {
            "id": rule_id,
            "giftName": gift_name,
            "minDiamonds": min_diamonds,
            "ttsTemplate": tts_template,
            "soundPreset": sound_preset,
            "customAudio": custom_audio,
            "obsScene": obs_scene,
            "obsSourceScene": obs_source_scene,
            "obsSourceName": obs_source_name,
            "obsSourceDuration": obs_source_duration,
        }

    def delete_gift_rule(self, rule_id: str) -> None:
        with self._lock, self._connect() as conn:
            conn.execute("DELETE FROM gift_rules WHERE rule_id = ?", (str(rule_id),))
            conn.commit()

    # --- Custom Chat Commands --- #
    def list_custom_commands(self) -> List[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                "SELECT cmd_name, response_text, cooldown_sec, show_overlay FROM custom_commands ORDER BY cmd_name ASC"
            ).fetchall()
            return [
                {
                    "command": r["cmd_name"],
                    "response": r["response_text"],
                    "cooldown": r["cooldown_sec"],
                    "showOverlay": bool(r["show_overlay"]),
                }
                for r in rows
            ]

    def save_custom_command(self, cmd_name: str, response_text: str, cooldown_sec: int = 5, show_overlay: bool = True) -> Dict[str, Any]:
        clean_cmd = str(cmd_name or "").strip().lstrip("!").lower()
        clean_resp = str(response_text or "").strip()
        cd = max(0, int(cooldown_sec or 0))
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT INTO custom_commands (cmd_name, response_text, cooldown_sec, show_overlay)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(cmd_name) DO UPDATE SET
                    response_text = excluded.response_text,
                    cooldown_sec = excluded.cooldown_sec,
                    show_overlay = excluded.show_overlay
                """,
                (clean_cmd, clean_resp, cd, 1 if show_overlay else 0),
            )
            conn.commit()
        return {"command": clean_cmd, "response": clean_resp, "cooldown": cd, "showOverlay": bool(show_overlay)}

    def delete_custom_command(self, cmd_name: str) -> None:
        clean_cmd = str(cmd_name or "").strip().lstrip("!").lower()
        with self._lock, self._connect() as conn:
            conn.execute("DELETE FROM custom_commands WHERE cmd_name = ?", (clean_cmd,))
            conn.commit()

    # --- Scheduled Timers --- #
    def list_timers(self) -> List[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                "SELECT timer_id, title, message_text, interval_sec, enabled FROM scheduled_timers ORDER BY timer_id ASC"
            ).fetchall()
            return [
                {
                    "id": r["timer_id"],
                    "title": r["title"],
                    "message": r["message_text"],
                    "intervalSec": r["interval_sec"],
                    "enabled": bool(r["enabled"]),
                }
                for r in rows
            ]

    def save_timer(self, timer: Dict[str, Any]) -> Dict[str, Any]:
        tid = str(timer.get("id") or f"timer_{int(time.time() * 1000)}").strip()
        title = str(timer.get("title") or "Duyuru").strip()
        msg = str(timer.get("message") or "").strip()
        interval = max(10, int(timer.get("intervalSec") or 180))
        enabled = bool(timer.get("enabled", True))
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT INTO scheduled_timers (timer_id, title, message_text, interval_sec, enabled)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(timer_id) DO UPDATE SET
                    title = excluded.title,
                    message_text = excluded.message_text,
                    interval_sec = excluded.interval_sec,
                    enabled = excluded.enabled
                """,
                (tid, title, msg, interval, 1 if enabled else 0),
            )
            conn.commit()
        return {"id": tid, "title": title, "message": msg, "intervalSec": interval, "enabled": enabled}

    def delete_timer(self, timer_id: str) -> None:
        with self._lock, self._connect() as conn:
            conn.execute("DELETE FROM scheduled_timers WHERE timer_id = ?", (str(timer_id),))
            conn.commit()

    # --- Session History --- #
    def save_session(self, record: Dict[str, Any]) -> Dict[str, Any]:
        sid = str(record.get("id") or f"sess_{int(time.time() * 1000)}")
        channel = str(record.get("channel") or "Unknown")
        started_at = float(record.get("startedAt") or time.time())
        ended_at = float(record.get("endedAt") or time.time())
        peak_viewers = int(record.get("peakViewers") or 0)
        total_likes = int(record.get("totalLikes") or 0)
        total_followers = int(record.get("totalFollowers") or 0)
        total_diamonds = int(record.get("totalDiamonds") or 0)
        total_messages = int(record.get("totalMessages") or 0)
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT INTO session_history (
                    session_id, channel, started_at, ended_at,
                    peak_viewers, total_likes, total_followers, total_diamonds, total_messages
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(session_id) DO UPDATE SET
                    ended_at = excluded.ended_at,
                    peak_viewers = excluded.peak_viewers,
                    total_likes = excluded.total_likes,
                    total_followers = excluded.total_followers,
                    total_diamonds = excluded.total_diamonds,
                    total_messages = excluded.total_messages
                """,
                (sid, channel, started_at, ended_at, peak_viewers, total_likes, total_followers, total_diamonds, total_messages),
            )
            conn.commit()
        return {
            "id": sid,
            "channel": channel,
            "startedAt": started_at,
            "endedAt": ended_at,
            "peakViewers": peak_viewers,
            "totalLikes": total_likes,
            "totalFollowers": total_followers,
            "totalDiamonds": total_diamonds,
            "totalMessages": total_messages,
        }

    def list_sessions(self, limit: int = 20) -> List[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                """
                SELECT session_id, channel, started_at, ended_at,
                       peak_viewers, total_likes, total_followers, total_diamonds, total_messages
                FROM session_history
                ORDER BY ended_at DESC
                LIMIT ?
                """,
                (max(1, int(limit)),),
            ).fetchall()
            return [
                {
                    "id": r["session_id"],
                    "channel": r["channel"],
                    "startedAt": r["started_at"],
                    "endedAt": r["ended_at"],
                    "peakViewers": r["peak_viewers"],
                    "totalLikes": r["total_likes"],
                    "totalFollowers": r["total_followers"],
                    "totalDiamonds": r["total_diamonds"],
                    "totalMessages": r["total_messages"],
                }
                for r in rows
            ]

    def delete_session(self, session_id: str) -> None:
        with self._lock, self._connect() as conn:
            conn.execute("DELETE FROM session_history WHERE session_id = ?", (str(session_id),))
            conn.commit()

    def clear_sessions(self) -> None:
        with self._lock, self._connect() as conn:
            conn.execute("DELETE FROM session_history")
            conn.commit()

    # --- Loyalty Rewards Shop & Redemptions --- #
    def list_rewards(self) -> List[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                """
                SELECT reward_id, title, cost, cmd_alias, tts_text, obs_scene, enabled
                FROM loyalty_rewards
                ORDER BY cost ASC, title ASC
                """
            ).fetchall()
            return [
                {
                    "id": r["reward_id"],
                    "title": r["title"],
                    "cost": r["cost"],
                    "alias": r["cmd_alias"],
                    "ttsText": r["tts_text"],
                    "obsScene": r["obs_scene"],
                    "enabled": bool(r["enabled"]),
                }
                for r in rows
            ]

    def save_reward(self, reward: Dict[str, Any]) -> Dict[str, Any]:
        rid = str(reward.get("id") or f"rew_{int(time.time() * 1000)}").strip()
        title = str(reward.get("title") or "").strip()
        cost = max(1, int(reward.get("cost") or 100))
        alias = str(reward.get("alias") or "").strip().lstrip("!").lower()
        tts = str(reward.get("ttsText") or "").strip()
        obs_scene = str(reward.get("obsScene") or "").strip()
        enabled = bool(reward.get("enabled", True))
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT INTO loyalty_rewards (reward_id, title, cost, cmd_alias, tts_text, obs_scene, enabled)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(reward_id) DO UPDATE SET
                    title = excluded.title,
                    cost = excluded.cost,
                    cmd_alias = excluded.cmd_alias,
                    tts_text = excluded.tts_text,
                    obs_scene = excluded.obs_scene,
                    enabled = excluded.enabled
                """,
                (rid, title, cost, alias, tts, obs_scene, 1 if enabled else 0),
            )
            conn.commit()
        return {
            "id": rid,
            "title": title,
            "cost": cost,
            "alias": alias,
            "ttsText": tts,
            "obsScene": obs_scene,
            "enabled": enabled,
        }

    def delete_reward(self, reward_id: str) -> None:
        with self._lock, self._connect() as conn:
            conn.execute("DELETE FROM loyalty_rewards WHERE reward_id = ?", (str(reward_id),))
            conn.commit()

    def create_redemption(self, user_key: str, nickname: str, reward: Dict[str, Any]) -> Dict[str, Any]:
        red_id = f"red_{int(time.time() * 1000)}_{len(user_key)}"
        now = time.time()
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT INTO reward_redemptions (
                    redemption_id, user_key, nickname, reward_id, reward_title, cost, status, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, 'pending', ?)
                """,
                (red_id, str(user_key), str(nickname), str(reward["id"]), str(reward["title"]), int(reward["cost"]), now),
            )
            conn.commit()
        return {
            "id": red_id,
            "userKey": str(user_key),
            "nickname": str(nickname),
            "rewardId": str(reward["id"]),
            "rewardTitle": str(reward["title"]),
            "cost": int(reward["cost"]),
            "status": "pending",
            "createdAt": now,
        }

    def list_redemptions(self, limit: int = 30) -> List[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                """
                SELECT redemption_id, user_key, nickname, reward_id, reward_title, cost, status, created_at
                FROM reward_redemptions
                ORDER BY created_at DESC
                LIMIT ?
                """,
                (max(1, int(limit)),),
            ).fetchall()
            return [
                {
                    "id": r["redemption_id"],
                    "userKey": r["user_key"],
                    "nickname": r["nickname"],
                    "rewardId": r["reward_id"],
                    "rewardTitle": r["reward_title"],
                    "cost": r["cost"],
                    "status": r["status"],
                    "createdAt": r["created_at"],
                }
                for r in rows
            ]

    def update_redemption_status(self, redemption_id: str, status: str) -> bool:
        clean_status = str(status or "done").strip().lower()
        if clean_status not in ("pending", "done", "cancelled"):
            clean_status = "done"
        with self._lock, self._connect() as conn:
            cur = conn.execute(
                "UPDATE reward_redemptions SET status = ? WHERE redemption_id = ?",
                (clean_status, str(redemption_id)),
            )
            conn.commit()
            return cur.rowcount > 0

    def clear_redemptions(self) -> None:
        with self._lock, self._connect() as conn:
            conn.execute("DELETE FROM reward_redemptions")
            conn.commit()

    # --- Backup & Restore --- #
    def export_backup(self) -> Dict[str, Any]:
        return {
            "schemaVersion": 140,
            "exportedAt": time.time(),
            "giftRules": self.list_gift_rules(),
            "customCommands": self.list_custom_commands(),
            "timers": self.list_timers(),
            "rewards": self.list_rewards(),
            "loyaltyPoints": self.get_top_loyalty(500),
            "sessions": self.list_sessions(100),
        }

    def import_backup(self, data: Dict[str, Any], include_points: bool = True) -> Dict[str, int]:
        counts = {"giftRules": 0, "customCommands": 0, "timers": 0, "rewards": 0, "loyaltyPoints": 0}
        for rule in data.get("giftRules") or []:
            if isinstance(rule, dict):
                self.save_gift_rule(rule)
                counts["giftRules"] += 1
        for cmd in data.get("customCommands") or []:
            if isinstance(cmd, dict) and cmd.get("command") and cmd.get("response"):
                self.save_custom_command(
                    cmd["command"],
                    cmd["response"],
                    int(cmd.get("cooldown") or 5),
                    bool(cmd.get("showOverlay", True)),
                )
                counts["customCommands"] += 1
        for timer in data.get("timers") or []:
            if isinstance(timer, dict) and timer.get("message"):
                self.save_timer(timer)
                counts["timers"] += 1
        for rew in data.get("rewards") or []:
            if isinstance(rew, dict) and rew.get("title"):
                self.save_reward(rew)
                counts["rewards"] += 1
        if include_points:
            for row in data.get("loyaltyPoints") or []:
                if isinstance(row, dict) and row.get("user_key"):
                    self.add_points(
                        row["user_key"],
                        row.get("nickname") or row["user_key"],
                        int(row.get("points") or 0),
                        int(row.get("messages_count") or 0),
                        int(row.get("likes_count") or 0),
                        int(row.get("diamonds_count") or 0),
                    )
                    counts["loyaltyPoints"] += 1
        return counts
