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
