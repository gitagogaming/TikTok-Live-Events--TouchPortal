"""Lightweight OBS Studio WebSocket v5 client (using `websockets`).

Supports OBS Studio 28+ built-in WebSocket v5 authentication, scene switching,
scene list discovery, scene item (source) temporary toggling, and event-driven
automation rules.
"""

import asyncio
import base64
import hashlib
import json
import threading
import uuid
from typing import Any, Callable, Dict, List, Optional

import websockets


def compute_obs_auth(password: str, salt: str, challenge: str) -> str:
    """Compute OBS WebSocket v5 SHA-256 authentication secret."""
    secret_hash = hashlib.sha256((password + salt).encode("utf-8")).digest()
    secret_b64 = base64.b64encode(secret_hash).decode("ascii")
    auth_hash = hashlib.sha256((secret_b64 + challenge).encode("utf-8")).digest()
    return base64.b64encode(auth_hash).decode("ascii")


class OBSWebSocketClient:
    """Thread-safe OBS WebSocket v5 client with background event loop."""

    def __init__(self, on_status_change: Optional[Callable[[bool], None]] = None) -> None:
        self.url: str = "ws://127.0.0.1:4455"
        self.password: str = ""
        self.connected: bool = False
        self.last_error: str = ""
        self.scenes: List[str] = []
        self.current_scene: str = ""
        self.rules: Dict[str, Any] = {
            "allowSceneCommand": False,
            "bigGiftScene": "",
            "bigGiftSourceScene": "",
            "bigGiftSourceName": "",
            "bigGiftSourceDuration": 5,
            "battleScene": "",
        }
        self._on_status_change = on_status_change
        self._lock = threading.Lock()
        self._thread: Optional[threading.Thread] = None
        self._loop: Optional[asyncio.AbstractEventLoop] = None
        self._ws = None
        self._stop_event = threading.Event()
        self._pending: Dict[str, asyncio.Future] = {}

    def _notify_status(self) -> None:
        if callable(self._on_status_change):
            try:
                self._on_status_change(self.connected)
            except Exception:
                pass

    def status(self) -> Dict[str, Any]:
        return {
            "url": self.url,
            "connected": self.connected,
            "lastError": self.last_error,
            "scenes": list(self.scenes),
            "currentScene": self.current_scene,
            "rules": dict(self.rules),
        }

    def update_rules(self, new_rules: Dict[str, Any]) -> None:
        with self._lock:
            for k in (
                "allowSceneCommand",
                "bigGiftScene",
                "bigGiftSourceScene",
                "bigGiftSourceName",
                "bigGiftSourceDuration",
                "battleScene",
            ):
                if k in new_rules:
                    if k == "allowSceneCommand":
                        self.rules[k] = bool(new_rules[k])
                    elif k == "bigGiftSourceDuration":
                        try:
                            self.rules[k] = max(0, int(new_rules[k] or 0))
                        except (TypeError, ValueError):
                            pass
                    else:
                        self.rules[k] = str(new_rules[k] or "").strip()

    def connect(self, url: Optional[str] = None, password: Optional[str] = None) -> None:
        with self._lock:
            if url is not None and url.strip():
                self.url = url.strip()
            if password is not None:
                self.password = password
        self.disconnect()
        self._stop_event.clear()
        self.last_error = ""
        self._thread = threading.Thread(target=self._run_loop, daemon=True)
        self._thread.start()

    def disconnect(self) -> None:
        self._stop_event.set()
        loop = self._loop
        ws = self._ws
        if loop and loop.is_running() and ws is not None:
            try:
                asyncio.run_coroutine_threadsafe(ws.close(), loop)
            except Exception:
                pass
        if self._thread and self._thread.is_alive() and threading.current_thread() is not self._thread:
            self._thread.join(timeout=2)
        was_connected = self.connected
        self.connected = False
        self.scenes = []
        self.current_scene = ""
        if was_connected:
            self._notify_status()

    def _run_loop(self) -> None:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        self._loop = loop
        try:
            loop.run_until_complete(self._session())
        except Exception as e:
            self.last_error = str(e) or type(e).__name__
        finally:
            self.connected = False
            self._ws = None
            self._loop = None
            self._notify_status()
            try:
                loop.close()
            except Exception:
                pass

    async def _session(self) -> None:
        try:
            async with websockets.connect(self.url, open_timeout=5) as ws:
                self._ws = ws
                hello_raw = await asyncio.wait_for(ws.recv(), timeout=5)
                hello = json.loads(hello_raw)
                if hello.get("op") != 0:
                    raise RuntimeError("Unexpected OBS WebSocket greeting")

                auth_data = hello.get("d", {}).get("authentication")
                identify_d: Dict[str, Any] = {"rpcVersion": 1}
                if auth_data:
                    if not self.password:
                        raise RuntimeError("OBS WebSocket requires a password")
                    identify_d["authentication"] = compute_obs_auth(
                        self.password,
                        auth_data.get("salt", ""),
                        auth_data.get("challenge", ""),
                    )

                await ws.send(json.dumps({"op": 1, "d": identify_d}))
                identified_raw = await asyncio.wait_for(ws.recv(), timeout=5)
                identified = json.loads(identified_raw)
                if identified.get("op") != 2:
                    raise RuntimeError("OBS WebSocket authentication failed")

                self.connected = True
                self.last_error = ""
                asyncio.create_task(self._refresh_scenes())
                self._notify_status()

                while not self._stop_event.is_set():
                    try:
                        msg_raw = await asyncio.wait_for(ws.recv(), timeout=1.0)
                    except asyncio.TimeoutError:
                        continue
                    msg = json.loads(msg_raw)
                    op = msg.get("op")
                    if op == 7:
                        req_id = msg.get("d", {}).get("requestId")
                        fut = self._pending.pop(req_id, None)
                        if fut and not fut.done():
                            fut.set_result(msg.get("d", {}))
                    elif op == 5:
                        evt = msg.get("d", {})
                        if evt.get("eventType") == "CurrentProgramSceneChanged":
                            self.current_scene = evt.get("eventData", {}).get("sceneName", "") or self.current_scene
                            self._notify_status()
        except Exception as e:
            if not self._stop_event.is_set():
                self.last_error = str(e) or type(e).__name__
        finally:
            self.connected = False
            self._ws = None
            self.scenes = []
            self.current_scene = ""
            for fut in self._pending.values():
                if not fut.done():
                    fut.cancel()
            self._pending.clear()
            self._notify_status()

    async def _refresh_scenes(self) -> None:
        try:
            res = await self._send_request("GetSceneList")
            data = res.get("responseData", {}) or {}
            raw_scenes = data.get("scenes", []) or []
            self.scenes = [s.get("sceneName", "") for s in reversed(raw_scenes) if s.get("sceneName")]
            self.current_scene = data.get("currentProgramSceneName", "") or self.current_scene
            self._notify_status()
        except Exception:
            pass

    async def _send_request(self, request_type: str, request_data: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        if not self.connected or self._ws is None or self._loop is None:
            raise RuntimeError("OBS WebSocket is not connected")
        req_id = str(uuid.uuid4())
        fut = self._loop.create_future()
        self._pending[req_id] = fut
        payload = {
            "op": 6,
            "d": {
                "requestType": request_type,
                "requestId": req_id,
                "requestData": request_data or {},
            },
        }
        await self._ws.send(json.dumps(payload))
        return await asyncio.wait_for(fut, timeout=5)

    def _on_task_done(self, fut) -> None:
        try:
            res = fut.result()
            if isinstance(res, dict):
                status = res.get("requestStatus", {})
                if status and not status.get("result", True):
                    self.last_error = status.get("comment") or f"OBS error {status.get('code', '')}"
        except Exception as e:
            self.last_error = str(e) or type(e).__name__

    def switch_scene(self, scene_name: str) -> None:
        if not scene_name or not self.connected or not self._loop:
            return
        fut = asyncio.run_coroutine_threadsafe(
            self._send_request("SetCurrentProgramScene", {"sceneName": scene_name}),
            self._loop,
        )
        fut.add_done_callback(self._on_task_done)

    def toggle_source(self, scene_name: str, source_name: str, enabled: bool = True, duration_sec: int = 0) -> None:
        if not scene_name or not source_name or not self.connected or not self._loop:
            return

        async def _do():
            res = await self._send_request(
                "GetSceneItemId",
                {"sceneName": scene_name, "sourceName": source_name},
            )
            item_id = res.get("responseData", {}).get("sceneItemId")
            if item_id is None:
                return res
            out = await self._send_request(
                "SetSceneItemEnabled",
                {"sceneName": scene_name, "sceneItemId": item_id, "sceneItemEnabled": bool(enabled)},
            )
            if enabled and duration_sec > 0:
                await asyncio.sleep(duration_sec)
                await self._send_request(
                    "SetSceneItemEnabled",
                    {"sceneName": scene_name, "sceneItemId": item_id, "sceneItemEnabled": False},
                )
            return out

        fut = asyncio.run_coroutine_threadsafe(_do(), self._loop)
        fut.add_done_callback(self._on_task_done)

    def handle_tiktok_event(self, kind: str, command: str = "", args: str = "") -> None:
        if not self.connected:
            return
        if kind == "bigGift":
            if self.rules.get("bigGiftScene"):
                self.switch_scene(self.rules["bigGiftScene"])
            if self.rules.get("bigGiftSourceScene") and self.rules.get("bigGiftSourceName"):
                self.toggle_source(
                    self.rules["bigGiftSourceScene"],
                    self.rules["bigGiftSourceName"],
                    True,
                    int(self.rules.get("bigGiftSourceDuration") or 5),
                )
        elif kind == "micBattleStart":
            if self.rules.get("battleScene"):
                self.switch_scene(self.rules["battleScene"])
        elif kind == "chatCommand" and self.rules.get("allowSceneCommand"):
            if command in ("sahne", "scene") and args:
                self.switch_scene(args.strip())
