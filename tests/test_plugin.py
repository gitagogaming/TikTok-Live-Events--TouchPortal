import asyncio
import json
import os
import re
import tempfile
import threading
import types
import unittest
import urllib.error
import urllib.request
import zipfile
from unittest.mock import MagicMock, patch

import TPPEntry
import main as plugin_main
import update_check
import web_server
from scripts.generate_web_data import build_catalog
from TouchPortalAPI import sdk_tools


class TestUpdateCheck(unittest.TestCase):
    def test_version_comparison(self):
        self.assertFalse(update_check.is_newer_version("v1.0.4", "104"))
        self.assertTrue(update_check.is_newer_version("v1.0.5", "104"))
        self.assertTrue(update_check.is_newer_version("v1.0.10", "104"))
        self.assertTrue(update_check.is_newer_version("v105", "104"))
        self.assertFalse(update_check.is_newer_version("v104", "104"))
        self.assertTrue(update_check.is_newer_version("1.1.0", "104"))

    def test_plugin_update_check_handles_errors_gracefully(self):
        with patch("TouchPortalAPI.Tools.updateCheck", side_effect=RuntimeError("network error")):
            res = update_check.plugin_update_check("104")
        self.assertEqual(res, (False, False))

    def test_plugin_update_check_returns_notes_when_newer(self):
        fake_resp = MagicMock()
        fake_resp.status_code = 200
        fake_resp.json.return_value = {"content": "SGVsbG8gdXBkYXRlCg=="}
        with patch("TouchPortalAPI.Tools.updateCheck", return_value="v1.0.5"), patch(
            "update_check.requests.get", return_value=fake_resp
        ):
            tag, notes = update_check.plugin_update_check("104")
        self.assertEqual(tag, "v1.0.5")
        self.assertEqual(notes.strip(), "Hello update")


class TestEntryDefinition(unittest.TestCase):
    def test_entry_tp_valid_and_matches_sample_page(self):
        self.assertTrue(sdk_tools.validateDefinitionFile("entry.tp"), sdk_tools.getMessages())

        with open("entry.tp", "r", encoding="utf-8") as f:
            entry = json.load(f)

        entry_ids = set()
        for cat in entry["categories"]:
            for action in cat.get("actions", []):
                entry_ids.add(action["id"])
                for data_item in action.get("data", []):
                    entry_ids.add(data_item["id"])
            for state in cat.get("states", []):
                entry_ids.add(state["id"])
            for event in cat.get("events", []):
                entry_ids.add(event["id"])

        with zipfile.ZipFile("Sample-Pages/TiktTok-Live-sample.tpz2", "r") as z:
            data = z.read("data.json").decode("utf-8")
        refs = sorted(set(re.findall(r"gitago\.TikTokLive\.[a-zA-Z0-9_.]+", data)))
        missing = [r for r in refs if r not in entry_ids]
        self.assertEqual(missing, [])

        # Ensure orphan message_0 and top_viewer_0 are gone
        self.assertNotIn("gitago.TikTokLive.state.message_0.Username", entry_ids)
        self.assertNotIn("gitago.TikTokLive.state.top_viewer_0.Name", entry_ids)
        self.assertIn("gitago.TikTokLive.state.ShareURL", entry_ids)

    def test_tppentry_and_entry_tp_are_in_sync(self):
        generated = sdk_tools.generateDefinitionFromScript("TPPEntry.py")
        with open("entry.tp", "r", encoding="utf-8") as f:
            on_disk = json.load(f)
        self.assertEqual(generated, on_disk)


class TestTikTokClientHandlers(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.mock_tp = MagicMock()
        self.tp_patch = patch.object(plugin_main, "TPClient", self.mock_tp)
        self.tp_patch.start()
        self.client = plugin_main.TikTok_Client()

    def tearDown(self):
        self.tp_patch.stop()

    def _make_user(self, nickname="Alice", user_id=123, followers=42, follow_role=1, urls=None):
        return types.SimpleNamespace(
            nickname=nickname,
            user_id=user_id,
            info=types.SimpleNamespace(followers=followers, follow_role=follow_role),
            avatar=types.SimpleNamespace(urls=urls or []),
        )

    def _state_calls(self):
        return [(c.args[0], c.args[1]) for c in self.mock_tp.stateUpdate.call_args_list]

    async def test_comments_keep_per_message_metadata_and_update_new_comment(self):
        ev1 = types.SimpleNamespace(
            user=self._make_user("Alice", 1, 10, 1),
            comment="First!",
        )
        ev2 = types.SimpleNamespace(
            user=self._make_user("Bob", 2, 20, 2),
            comment="Second!",
        )
        await self.client.on_comment(ev1)
        self.mock_tp.reset_mock()
        await self.client.on_comment(ev2)

        calls = dict(self._state_calls())
        # Message 1 must still belong to Alice, Message 2 to Bob
        self.assertEqual(calls[f"{TPPEntry.PLUGIN_ID}.state.message_1.Username"], "Alice")
        self.assertEqual(calls[f"{TPPEntry.PLUGIN_ID}.state.message_1.UserID"], "1")
        self.assertEqual(calls[f"{TPPEntry.PLUGIN_ID}.state.message_1.Message"], "First!")
        self.assertEqual(calls[f"{TPPEntry.PLUGIN_ID}.state.message_2.Username"], "Bob")
        self.assertEqual(calls[f"{TPPEntry.PLUGIN_ID}.state.message_2.UserID"], "2")
        self.assertEqual(calls[f"{TPPEntry.PLUGIN_ID}.state.message_2.Message"], "Second!")
        self.assertEqual(calls[f"{TPPEntry.PLUGIN_ID}.state.newComment.Message"], "Second!")
        self.assertEqual(calls[f"{TPPEntry.PLUGIN_ID}.state.newComment.Name"], "Bob")
        self.assertEqual(self.mock_tp.createState.call_count, 0)

    async def test_like_follow_share_join_handlers(self):
        user = self._make_user("Carol", 77, 99, 1)
        await self.client.on_like(types.SimpleNamespace(user=user, likes=5, total_likes=500))
        await self.client.on_follow(types.SimpleNamespace(user=user, total_followers=120))
        await self.client.on_share(types.SimpleNamespace(user=user))
        await self.client.on_join(types.SimpleNamespace(user=user, through_share=True, total_viewers=88))

        calls = self._state_calls()
        call_dict = dict(calls)
        self.assertEqual(call_dict[f"{TPPEntry.PLUGIN_ID}.state.like_count"], "500")
        self.assertEqual(call_dict[f"{TPPEntry.PLUGIN_ID}.state.newLike.TimesLiked"], "5")
        self.assertEqual(call_dict[f"{TPPEntry.PLUGIN_ID}.state.follower_count"], "120")
        self.assertEqual(call_dict[f"{TPPEntry.PLUGIN_ID}.state.newJoin.ThroughShare"], "True")
        self.assertEqual(call_dict[f"{TPPEntry.PLUGIN_ID}.state.viewer_count"], "88")
        # Ensure typo Like_count is not emitted
        self.assertNotIn(f"{TPPEntry.PLUGIN_ID}.state.Like_count", call_dict)

    async def test_gift_streak_only_fires_when_finished(self):
        user = self._make_user("Gifter", 55, 10, 0)
        streaking_gift = types.SimpleNamespace(
            user=user,
            gift=types.SimpleNamespace(
                id=5655,
                count=3,
                repeat_end=0,
                info=types.SimpleNamespace(type=1, name="Rose", diamond_count=1),
            ),
        )
        await self.client.on_gift(streaking_gift)
        self.assertEqual(self.mock_tp.stateUpdate.call_count, 0)

        finished_gift = types.SimpleNamespace(
            user=user,
            gift=types.SimpleNamespace(
                id=5655,
                count=5,
                repeat_end=1,
                info=types.SimpleNamespace(type=1, name="Rose", diamond_count=1),
            ),
        )
        await self.client.on_gift(finished_gift)
        call_dict = dict(self._state_calls())
        self.assertEqual(call_dict[f"{TPPEntry.PLUGIN_ID}.state.newGift.GiftID"], "5655")
        self.assertEqual(call_dict[f"{TPPEntry.PLUGIN_ID}.state.newGift.GiftName"], "Rose")
        self.assertEqual(call_dict[f"{TPPEntry.PLUGIN_ID}.state.newGift.TotalGifts"], "5")
        self.assertEqual(call_dict[f"{TPPEntry.PLUGIN_ID}.state.newGift.DiamondCount"], "1")

    async def test_new_extra_events(self):
        user = self._make_user("Dave", 88, 30, 1)
        await self.client.on_more_share(types.SimpleNamespace(user=user, amount=10))
        await self.client.on_envelope(
            types.SimpleNamespace(
                treasure_box_user=user,
                treasure_box_data=types.SimpleNamespace(coins=50),
            )
        )
        await self.client.on_emote(
            types.SimpleNamespace(
                user=user,
                emote=types.SimpleNamespace(emote_id="em_1", image=types.SimpleNamespace(url=None)),
            )
        )
        await self.client.on_question(types.SimpleNamespace(user=user, question="How are you?"))
        await self.client.on_user_ranking_update(
            types.SimpleNamespace(user=user, rank=2, label="Top 2 viewer!")
        )
        await self.client.on_ranking_update(
            types.SimpleNamespace(type="weekly", rank=5, label="Weekly #5")
        )
        await self.client.on_mic_battle_start(
            types.SimpleNamespace(
                battle_users=[
                    types.SimpleNamespace(user_id=10, nickname="HostA"),
                    types.SimpleNamespace(user_id=20, nickname="HostB"),
                ]
            )
        )
        await self.client.on_mic_battle_update(
            types.SimpleNamespace(
                battle_status=1,
                battle_armies=[
                    types.SimpleNamespace(host_user_id=10, points=150),
                    types.SimpleNamespace(host_user_id=20, points=90),
                ],
            )
        )

        call_dict = dict(self._state_calls())
        self.assertEqual(call_dict[f"{TPPEntry.PLUGIN_ID}.state.newMoreShare.Amount"], "10")
        self.assertEqual(call_dict[f"{TPPEntry.PLUGIN_ID}.state.newEnvelope.Coins"], "50")
        self.assertEqual(call_dict[f"{TPPEntry.PLUGIN_ID}.state.newEmote.EmoteID"], "em_1")
        self.assertEqual(call_dict[f"{TPPEntry.PLUGIN_ID}.state.newQuestion.Question"], "How are you?")
        self.assertEqual(call_dict[f"{TPPEntry.PLUGIN_ID}.state.userRankingUpdate.Rank"], "2")
        self.assertEqual(call_dict[f"{TPPEntry.PLUGIN_ID}.state.userRankingUpdate.Label"], "Top 2 viewer!")
        self.assertEqual(call_dict[f"{TPPEntry.PLUGIN_ID}.state.rankingUpdate.Type"], "weekly")
        self.assertEqual(call_dict[f"{TPPEntry.PLUGIN_ID}.state.rankingUpdate.Rank"], "5")
        self.assertEqual(call_dict[f"{TPPEntry.PLUGIN_ID}.state.micBattle.Users"], "HostA, HostB")
        self.assertEqual(call_dict[f"{TPPEntry.PLUGIN_ID}.state.micBattle.Status"], "Ongoing")
        self.assertEqual(call_dict[f"{TPPEntry.PLUGIN_ID}.state.micBattle.Host1.Points"], "150")
        self.assertEqual(call_dict[f"{TPPEntry.PLUGIN_ID}.state.micBattle.Host2.Points"], "90")

        # Verify every emitted state ID exists in entry.tp
        with open("entry.tp", "r", encoding="utf-8") as f:
            entry = json.load(f)
        defined_states = {
            s["id"] for cat in entry["categories"] for s in cat.get("states", [])
        }
        emitted_states = {state_id for state_id, _ in self._state_calls()}
        self.assertEqual(emitted_states - defined_states, set())

    async def test_viewer_update_updates_and_clears_top_5(self):
        top = [
            types.SimpleNamespace(user=self._make_user("Top1", 101), coins_given=900),
            types.SimpleNamespace(user=self._make_user("Top2", 102), coins_given=300),
        ]
        await self.client.on_viewercountUpdate(types.SimpleNamespace(viewer_count=45, top_viewers=top))
        call_dict = dict(self._state_calls())
        self.assertEqual(call_dict[f"{TPPEntry.PLUGIN_ID}.state.viewer_count"], "45")
        self.assertEqual(call_dict[f"{TPPEntry.PLUGIN_ID}.state.top_viewer_1.Name"], "Top1")
        self.assertEqual(call_dict[f"{TPPEntry.PLUGIN_ID}.state.top_viewer_2.CoinsGiven"], "300")
        self.assertEqual(call_dict[f"{TPPEntry.PLUGIN_ID}.state.top_viewer_3.Name"], "")
        self.assertEqual(call_dict[f"{TPPEntry.PLUGIN_ID}.state.top_viewer_5.CoinsGiven"], "")
        self.assertEqual(self.mock_tp.createState.call_count, 0)

    async def test_on_connect_sets_status_and_share_url(self):
        fake_tiktok = MagicMock()
        fake_tiktok.room_id = 999888
        async def _room_info():
            return {"share_url": "https://www.tiktok.com/@user/live"}
        fake_tiktok.retrieve_room_info = _room_info
        self.client.tiktok = fake_tiktok

        await self.client.on_connect(types.SimpleNamespace())
        call_dict = dict(self._state_calls())
        self.assertEqual(call_dict[f"{TPPEntry.PLUGIN_ID}.state.plugin_status"], "Connected")
        self.assertEqual(call_dict[f"{TPPEntry.PLUGIN_ID}.state.ShareURL"], "https://www.tiktok.com/@user/live")


class TestPluginControls(unittest.TestCase):
    def setUp(self):
        self.mock_tp = MagicMock()
        self.tp_patch = patch.object(plugin_main, "TPClient", self.mock_tp)
        self.tp_patch.start()
        plugin_main.tk = plugin_main.TikTok_Client()

    def tearDown(self):
        plugin_main.tk.stop_TikTok_Thread()
        self.tp_patch.stop()

    def test_handle_settings_autoconnect_and_action_disconnect(self):
        with patch.object(plugin_main.tk, "start_thread") as mock_start, patch.object(
            plugin_main.tk, "stop_TikTok_Thread"
        ) as mock_stop:
            plugin_main.handleSettings([{"TikTok Username": " @streamer "}, {"Auto Connect": "true"}])
            self.assertEqual(plugin_main.tk.Username, "@streamer")
            mock_start.assert_called_once()

            plugin_main.onAction(
                {"actionId": f"{TPPEntry.PLUGIN_ID}.act.Connect", "data": [{"value": "Disconnect"}]}
            )
            mock_stop.assert_called_once()

    def test_new_actions_set_username_clear_chat_and_trigger_test(self):
        plugin_main.onAction(
            {"actionId": f"{TPPEntry.PLUGIN_ID}.act.SetUsername", "data": [{"value": "@newcreator"}]}
        )
        self.assertEqual(plugin_main.tk.Username, "@newcreator")

        plugin_main.onAction(
            {"actionId": f"{TPPEntry.PLUGIN_ID}.act.TriggerTest", "data": [{"value": "Gift"}]}
        )
        self.assertGreaterEqual(plugin_main.tk.total_diamonds, 5)

        plugin_main.onAction({"actionId": f"{TPPEntry.PLUGIN_ID}.act.ClearChat", "data": []})
        self.assertEqual(plugin_main.tk.total_diamonds, 0)
        self.assertEqual(len(plugin_main.tk.last_5_messages), 0)

    def test_error_formatting_and_stop_clears_last_error(self):
        try:
            try:
                raise ConnectionError("TLS/SSL connection closed")
            except ConnectionError as inner:
                raise RuntimeError("Failed to fetch room id") from inner
        except RuntimeError as outer:
            formatted = plugin_main._format_tiktok_error(outer)

        self.assertIn("Failed to fetch room id", formatted)
        self.assertIn("ConnectionError: TLS/SSL connection closed", formatted)

        client = plugin_main.TikTok_Client()
        client.last_error = formatted
        client.stop_TikTok_Thread()
        self.assertEqual(client.last_error, "")

    def test_message_avatar_is_cleared_when_missing(self):
        client = plugin_main.TikTok_Client()
        emitted = []
        plugin_main.STATE_OBSERVERS.append(lambda sid, val: emitted.append((sid, val)))
        try:
            client.last_5_messages.append({
                "nickname": "NoAvatarUser",
                "comment": "hi",
                "user_id": 42,
                "followers": 10,
                "follow_role": 0,
                "avatar_url": None,
            })
            asyncio.run(client.update_message_states())
        finally:
            plugin_main.STATE_OBSERVERS.pop()

        self.assertIn((f"{TPPEntry.PLUGIN_ID}.state.message_1.Avatar", ""), emitted)

    def test_goals_commands_big_gift_leaderboard_and_lifecycle(self):
        emitted = []
        plugin_main.STATE_OBSERVERS.append(lambda sid, val: emitted.append((sid, val)))
        try:
            plugin_main.tk.clear_session_states()
            plugin_main.onAction({
                "actionId": f"{TPPEntry.PLUGIN_ID}.act.SetGoal",
                "data": [{"value": "Diamonds"}, {"value": "200"}],
            })
            self.assertEqual(plugin_main.tk.goals["Diamonds"], 200)

            user = types.SimpleNamespace(
                nickname="VIPViewer",
                user_id=777,
                info=types.SimpleNamespace(followers=500, follow_role=1),
                avatar=types.SimpleNamespace(urls=[]),
            )
            asyncio.run(plugin_main.tk.on_comment(types.SimpleNamespace(user=user, comment="!tts selam dunya")))
            self.assertIn((f"{TPPEntry.PLUGIN_ID}.state.chatCommand.Command", "tts"), emitted)
            self.assertIn((f"{TPPEntry.PLUGIN_ID}.state.chatCommand.Args", "selam dunya"), emitted)

            # Big Gift >= 100 diamonds
            asyncio.run(
                plugin_main.tk.on_gift(
                    types.SimpleNamespace(
                        user=user,
                        gift=types.SimpleNamespace(
                            id=999,
                            count=1,
                            repeat_end=1,
                            info=types.SimpleNamespace(type=1, name="Galaxy", diamond_count=100),
                        ),
                    )
                )
            )
            self.assertIn((f"{TPPEntry.PLUGIN_ID}.state.bigGift.GiftName", "Galaxy"), emitted)
            self.assertIn((f"{TPPEntry.PLUGIN_ID}.state.goal.DiamondsProgress", "50"), emitted)
            self.assertEqual(plugin_main.tk.session_gifters.get("VIPViewer"), 100)

            asyncio.run(plugin_main.tk.on_intro_message(types.SimpleNamespace(title="Welcome", content="Enjoy!")))
            self.assertIn((f"{TPPEntry.PLUGIN_ID}.state.introMessage.Title", "Welcome"), emitted)

            asyncio.run(plugin_main.tk.on_live_end(types.SimpleNamespace()))
            self.assertIn((f"{TPPEntry.PLUGIN_ID}.state.liveEnded", "True"), emitted)

            plugin_main.onAction({"actionId": f"{TPPEntry.PLUGIN_ID}.act.ResetLeaderboard", "data": []})
            self.assertEqual(plugin_main.tk.session_gifters, {})
        finally:
            plugin_main.STATE_OBSERVERS.pop()

    def test_poll_giveaway_moderation_and_obs_rules(self):
        from obs_client import compute_obs_auth

        # Test OBS v5 SHA-256 auth helper
        secret = compute_obs_auth("secret123", "salt456", "challenge789")
        self.assertIsInstance(secret, str)
        self.assertEqual(len(secret), 44)

        client = plugin_main.TikTok_Client()
        client.set_moderation(["spamword"], block_links=True)

        u1 = types.SimpleNamespace(nickname="Alice", user_id=11, info=types.SimpleNamespace(followers=10, follow_role=0), avatar=types.SimpleNamespace(urls=[]))
        u2 = types.SimpleNamespace(nickname="Bob", user_id=22, info=types.SimpleNamespace(followers=20, follow_role=0), avatar=types.SimpleNamespace(urls=[]))

        # Start poll & giveaway
        client.start_poll("Next?", "Valo", "CS2")
        client.start_giveaway("!katil")

        # Blocked messages should be filtered and NOT recorded
        asyncio.run(client.on_comment(types.SimpleNamespace(user=u1, comment="check https://evil.example.com")))
        asyncio.run(client.on_comment(types.SimpleNamespace(user=u1, comment="free spamword here")))
        self.assertEqual(client.filtered_count, 2)
        self.assertEqual(len(client.last_5_messages), 0)

        # Poll votes (deduplicated per user)
        asyncio.run(client.on_comment(types.SimpleNamespace(user=u1, comment="!1")))
        asyncio.run(client.on_comment(types.SimpleNamespace(user=u1, comment="!2")))  # duplicate ignored
        asyncio.run(client.on_comment(types.SimpleNamespace(user=u2, comment="2")))
        poll = client.get_poll_state()
        self.assertEqual(poll["option1Votes"], 1)
        self.assertEqual(poll["option2Votes"], 1)
        self.assertEqual(poll["totalVotes"], 2)

        # Giveaway entries & winner draw
        asyncio.run(client.on_comment(types.SimpleNamespace(user=u2, comment="!katil")))
        self.assertEqual(client.get_giveaway_state()["entriesCount"], 1)
        winner = client.draw_giveaway_winner()
        self.assertIsNotNone(winner)
        self.assertEqual(winner["name"], "Bob")

        # OBS rule dispatch
        client.obs.connected = True
        with patch.object(client.obs, "switch_scene") as mock_switch:
            client.obs.update_rules({"allowSceneCommand": True, "bigGiftScene": "VIPScene"})
            client.obs.handle_tiktok_event("bigGift")
            client.obs.handle_tiktok_event("chatCommand", "sahne", "Gaming")
        self.assertEqual(mock_switch.call_count, 2)
        client.obs.connected = False

    def test_notification_click_opens_release_url(self):
        plugin_main.latest_update_tag = "v1.0.5"
        with patch("main.webbrowser.open") as mock_open:
            plugin_main.onNotificationClicked({"optionId": f"{TPPEntry.PLUGIN_ID}.tp.update.download"})
        mock_open.assert_called_once_with(
            "https://github.com/CehennemGibiyim/TikTok-Live-Events--TouchPortal/releases/tag/v1.0.5",
            new=0,
            autoraise=True,
        )


class TestWebDashboardAndCatalog(unittest.TestCase):
    def test_web_catalog_matches_docs_json(self):
        catalog = build_catalog()
        with open("docs/data/plugin-catalog.json", "r", encoding="utf-8") as f:
            on_disk = json.load(f)
        self.assertEqual(catalog, on_disk)
        self.assertGreater(catalog["stats"]["statesCount"], 50)
        self.assertGreater(catalog["stats"]["eventsCount"], 10)

    def test_web_server_endpoints_and_demo(self):
        client = plugin_main.TikTok_Client()
        server, store = web_server.start_web_server(host="127.0.0.1", port=0, client=client)
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/health", timeout=5) as resp:
                health = json.loads(resp.read().decode("utf-8"))
            self.assertTrue(health["ok"])

            with urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=5) as resp:
                html = resp.read().decode("utf-8")
            self.assertIn("TikTok Live Events", html)

            req = urllib.request.Request(
                f"http://127.0.0.1:{port}/api/demo",
                data=b"{}",
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=5) as resp:
                demo_res = json.loads(resp.read().decode("utf-8"))
            self.assertTrue(demo_res["ok"])
            snap = demo_res["snapshot"]
            self.assertEqual(snap["status"], "Demo Mode")
            self.assertIn("lastError", snap)
            self.assertIn("totalDiamonds", snap["metrics"])
            self.assertIn("commentsPerMin", snap["metrics"])
            self.assertIn("likesPerMin", snap["metrics"])
            self.assertGreaterEqual(len(snap["messages"]), 1)
            self.assertIn("avatar", snap["messages"][0])
            self.assertGreaterEqual(len(snap["topViewers"]), 1)
            self.assertGreaterEqual(len(snap["events"]), 1)

            with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/export.json", timeout=5) as resp:
                exported_json = json.loads(resp.read().decode("utf-8"))
            self.assertEqual(exported_json["status"], "Demo Mode")

            with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/export.csv", timeout=5) as resp:
                exported_csv = resp.read().decode("utf-8")
            self.assertIn("time,kind,user,summary", exported_csv)

            with urllib.request.urlopen(f"http://127.0.0.1:{port}/overlay.html", timeout=5) as resp:
                overlay_html = resp.read().decode("utf-8")
            self.assertIn("OBS Overlay", overlay_html)

            goals_req = urllib.request.Request(
                f"http://127.0.0.1:{port}/api/goals",
                data=json.dumps({"diamonds": 2500}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(goals_req, timeout=5) as resp:
                goals_res = json.loads(resp.read().decode("utf-8"))
            self.assertTrue(goals_res["ok"])
            self.assertEqual(goals_res["snapshot"]["goals"]["diamonds"]["target"], 2500)
            self.assertIn("leaderboard", goals_res["snapshot"])

            poll_req = urllib.request.Request(
                f"http://127.0.0.1:{port}/api/poll",
                data=json.dumps({"action": "start", "question": "Game?", "option1": "A", "option2": "B"}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(poll_req, timeout=5) as resp:
                poll_res = json.loads(resp.read().decode("utf-8"))
            self.assertTrue(poll_res["snapshot"]["poll"]["active"])

            mod_req = urllib.request.Request(
                f"http://127.0.0.1:{port}/api/moderation",
                data=json.dumps({"blockedWords": "bad1, bad2", "blockLinks": True}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(mod_req, timeout=5) as resp:
                mod_res = json.loads(resp.read().decode("utf-8"))
            self.assertTrue(mod_res["snapshot"]["moderation"]["blockLinks"])

            gw_req = urllib.request.Request(
                f"http://127.0.0.1:{port}/api/giveaway",
                data=json.dumps({"action": "start", "keyword": "!join"}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(gw_req, timeout=5) as resp:
                gw_res = json.loads(resp.read().decode("utf-8"))
            self.assertTrue(gw_res["snapshot"]["giveaway"]["active"])

            obs_req = urllib.request.Request(
                f"http://127.0.0.1:{port}/api/obs",
                data=json.dumps({"action": "rules", "rules": {"allowSceneCommand": True}}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(obs_req, timeout=5) as resp:
                obs_res = json.loads(resp.read().decode("utf-8"))
            self.assertTrue(obs_res["snapshot"]["obs"]["rules"]["allowSceneCommand"])

            clear_req = urllib.request.Request(f"http://127.0.0.1:{port}/api/clear", data=b"{}", method="POST")
            with urllib.request.urlopen(clear_req, timeout=5) as resp:
                cleared = json.loads(resp.read().decode("utf-8"))
            self.assertTrue(cleared["ok"])
            self.assertEqual(len(cleared["snapshot"]["events"]), 0)
            self.assertEqual(cleared["snapshot"]["metrics"]["totalDiamonds"], "0")
            self.assertFalse(cleared["snapshot"]["poll"]["active"])
            self.assertFalse(cleared["snapshot"]["giveaway"]["active"])
            self.assertEqual(cleared["snapshot"]["moderation"]["filteredCount"], 0)
            client.clear_session_states()
            cleared = store.snapshot()
            self.assertEqual(cleared["messages"], [])
            self.assertEqual(cleared["topViewers"], [])
            self.assertEqual(cleared["events"], [])
            self.assertIn("scenes", cleared["obs"])
        finally:
            if store.on_state_update in plugin_main.STATE_OBSERVERS:
                plugin_main.STATE_OBSERVERS.remove(store.on_state_update)
            server.shutdown()
            server.server_close()

    def test_build_includes_docs_and_catalog_fallback(self):
        import build as plugin_build

        self.assertIn("docs", plugin_build.ADDITIONAL_FILES)
        resolved = web_server._resolve_docs_dir()
        self.assertTrue(resolved.endswith("docs"))
        cat = web_server._load_catalog_safe(resolved)
        self.assertIn("categories", cat)

    def test_loyalty_gift_rules_pin_and_v110_tpz2(self):
        import tempfile
        import os

        with tempfile.TemporaryDirectory() as tmpdir:
            db_file = os.path.join(tmpdir, "test_stream.db")
            client = plugin_main.TikTok_Client(db_path=db_file)

            user = types.SimpleNamespace(
                nickname="SadikIzleyici",
                user_id=777,
                info=types.SimpleNamespace(followers=50, follow_role=1),
                avatar=types.SimpleNamespace(urls=[]),
            )

            # Save a custom gift trigger rule
            rule = client.save_gift_rule({
                "id": "r_lion",
                "giftName": "Lion",
                "minDiamonds": 100,
                "ttsTemplate": "{user} {count}x {gift} atti!",
                "soundPreset": "fanfare",
                "obsScene": "VIPScene",
            })
            self.assertEqual(rule["id"], "r_lion")

            # Comment awards 2 pts, Gift (100 diamonds) awards 1000 pts + fires gift trigger
            asyncio.run(client.on_comment(types.SimpleNamespace(user=user, comment="Merhaba!")))
            asyncio.run(client.on_comment(types.SimpleNamespace(user=user, comment="!puan")))
            client.obs.connected = True
            with patch.object(client.obs, "switch_scene") as mock_obs_scene:
                asyncio.run(
                    client.on_gift(
                        types.SimpleNamespace(
                            user=user,
                            gift=types.SimpleNamespace(
                                id=5879,
                                count=1,
                                repeat_end=1,
                                info=types.SimpleNamespace(type=1, name="Lion", diamond_count=100),
                            ),
                        )
                    )
                )
            client.obs.connected = False
            mock_obs_scene.assert_called_with("VIPScene")
            self.assertEqual(client.last_gift_alert["sound"], "fanfare")
            self.assertEqual(client.last_gift_alert["customText"], "SadikIzleyici 1x Lion atti!")

            # Check persistent SQLite points
            loyalty = client.get_loyalty_state()
            self.assertGreaterEqual(loyalty["top"][0]["points"], 1004)

            # Pin latest message & unpin
            self.assertTrue(client.pin_latest_message())
            self.assertTrue(client.get_pinned_state()["active"])
            client.unpin_message()
            self.assertFalse(client.get_pinned_state()["active"])

            # Verify v110 sample tpz2 references match entry.tp
            with open("entry.tp", "r", encoding="utf-8") as f:
                entry = json.load(f)
            entry_ids = set()
            for cat in entry["categories"]:
                for action in cat.get("actions", []):
                    entry_ids.add(action["id"])
                    for data_item in action.get("data", []):
                        entry_ids.add(data_item["id"])
                for state in cat.get("states", []):
                    entry_ids.add(state["id"])
                for event in cat.get("events", []):
                    entry_ids.add(event["id"])
            with zipfile.ZipFile("Sample-Pages/TikTok-Live-v110-sample.tpz2", "r") as z:
                tpz_data = z.read("data.json").decode("utf-8")
            refs = sorted(set(re.findall(r"gitago\.TikTokLive\.[a-zA-Z0-9_.]+", tpz_data)))
            self.assertEqual([r for r in refs if r not in entry_ids], [])

    def test_v110_web_endpoints(self):
        import tempfile
        import os

        with tempfile.TemporaryDirectory() as tmpdir:
            client = plugin_main.TikTok_Client(db_path=os.path.join(tmpdir, "api_test.db"))
            server, store = web_server.start_web_server(host="127.0.0.1", port=0, client=client)
            port = server.server_address[1]
            t = threading.Thread(target=server.serve_forever, daemon=True)
            t.start()
            try:
                for path, payload in [
                    ("/api/loyalty", {"action": "add", "user": "VIPUser", "points": 250}),
                    ("/api/gift-rules", {"action": "save", "rule": {"id": "r1", "giftName": "Rose", "minDiamonds": 1, "soundPreset": "coin"}}),
                    ("/api/gift-rules", {"action": "test", "id": "r1"}),
                    ("/api/pin", {"action": "pin", "user": "VIPUser", "text": "Harika yayin!"}),
                ]:
                    req = urllib.request.Request(
                        f"http://127.0.0.1:{port}{path}",
                        data=json.dumps(payload).encode("utf-8"),
                        headers={"Content-Type": "application/json"},
                        method="POST",
                    )
                    with urllib.request.urlopen(req, timeout=5) as resp:
                        res = json.loads(resp.read().decode("utf-8"))
                    self.assertTrue(res["ok"])
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/status", timeout=5) as resp:
                    snap = json.loads(resp.read().decode("utf-8"))
                self.assertEqual(snap["loyalty"]["top"][0]["points"], 250)
                self.assertEqual(snap["giftRules"][0]["id"], "r1")
                self.assertTrue(snap["pinned"]["active"])
            finally:
                if store.on_state_update in plugin_main.STATE_OBSERVERS:
                    plugin_main.STATE_OBSERVERS.remove(store.on_state_update)
                server.shutdown()
                server.server_close()

    def test_v120_commands_timers_analytics_and_fx(self):
        import tempfile
        import os

        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, "v120.db")
            client = plugin_main.TikTok_Client(db_path=db_path)
            client.Username = "CreatorTR"
            client.save_custom_command("dc", "Selam {user}, Discord: discord.gg/test", cooldown_sec=60, show_overlay=True)
            client.save_timer({"id": "t1", "title": "Takip", "message": "Takip etmeyi unutmayin!", "intervalSec": 120, "enabled": True})

            u = types.SimpleNamespace(
                nickname="AliCan",
                user_id=777,
                info=types.SimpleNamespace(followers=100, follow_role=1),
                avatar=types.SimpleNamespace(urls=[]),
            )
            asyncio.run(client.on_viewercountUpdate(types.SimpleNamespace(viewer_count=180, top_viewers=[])))
            with patch.object(client, "trigger_bool_event") as mock_trig:
                asyncio.run(client.on_comment(types.SimpleNamespace(user=u, comment="!dc")))
            mock_trig.assert_any_call("customCommandTriggered")
            self.assertEqual(client.last_custom_alert["kind"], "command")
            self.assertIn("AliCan", client.last_custom_alert["text"])

            # Timer trigger
            self.assertTrue(client.trigger_timer("t1"))
            self.assertEqual(client.last_custom_alert["kind"], "timer")
            self.assertEqual(client.last_custom_alert["title"], "Takip")

            # FX trigger & Analytics / Session History
            fx = client.trigger_fx("confetti")
            self.assertEqual(fx["seq"], 1)
            saved = client.save_current_session()
            self.assertEqual(saved["channel"], "CreatorTR")
            self.assertEqual(saved["peakViewers"], 180)
            self.assertEqual(saved["totalMessages"], 1)

            analytics = client.get_analytics_state()
            self.assertEqual(analytics["peakViewers"], 180)
            self.assertGreaterEqual(len(analytics["series"]), 1)
            self.assertEqual(len(analytics["history"]), 1)

    def test_v120_web_endpoints(self):
        import tempfile
        import os

        with tempfile.TemporaryDirectory() as tmpdir:
            client = plugin_main.TikTok_Client(db_path=os.path.join(tmpdir, "v120_api.db"))
            client.Username = "DemoLive"
            server, store = web_server.start_web_server(host="127.0.0.1", port=0, client=client)
            port = server.server_address[1]
            t = threading.Thread(target=server.serve_forever, daemon=True)
            t.start()
            try:
                for path, payload in [
                    ("/api/commands", {"action": "save", "command": "insta", "response": "IG: @demo", "cooldown": 10}),
                    ("/api/timers", {"action": "save", "timer": {"id": "tm1", "title": "Abone", "message": "Begen!", "intervalSec": 60, "enabled": True}}),
                    ("/api/timers", {"action": "trigger", "id": "tm1"}),
                    ("/api/fx", {"kind": "confetti"}),
                    ("/api/sessions", {"action": "save"}),
                ]:
                    req = urllib.request.Request(
                        f"http://127.0.0.1:{port}{path}",
                        data=json.dumps(payload).encode("utf-8"),
                        headers={"Content-Type": "application/json"},
                        method="POST",
                    )
                    with urllib.request.urlopen(req, timeout=5) as resp:
                        res = json.loads(resp.read().decode("utf-8"))
                    self.assertTrue(res["ok"])
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/status", timeout=5) as resp:
                    snap = json.loads(resp.read().decode("utf-8"))
                self.assertEqual(snap["commands"][0]["command"], "insta")
                self.assertEqual(snap["timers"][0]["id"], "tm1")
                self.assertEqual(snap["customAlert"]["title"], "Abone")
                self.assertEqual(snap["fxTrigger"]["seq"], 1)
                self.assertEqual(len(snap["analytics"]["history"]), 1)
            finally:
                if store.on_state_update in plugin_main.STATE_OBSERVERS:
                    plugin_main.STATE_OBSERVERS.remove(store.on_state_update)
                server.shutdown()
                server.server_close()

    def test_v130_wheel_rewards_sessions_csv_and_tpz2(self):
        import tempfile
        import os

        with tempfile.TemporaryDirectory() as tmpdir:
            client = plugin_main.TikTok_Client(db_path=os.path.join(tmpdir, "v130.db"))
            client.Username = "ShopStreamer"
            client.add_loyalty_points("9001", 300)
            # Ensure nickname lookup works too
            client.db.add_points("9001", "CanerVIP", 0)
            client.save_reward({
                "id": "rew_song",
                "title": "Sarki Sec",
                "cost": 120,
                "alias": "sarki",
                "obsScene": "MusicScene",
            })

            u = types.SimpleNamespace(
                nickname="CanerVIP",
                user_id=9001,
                info=types.SimpleNamespace(followers=50, follow_role=1),
                avatar=types.SimpleNamespace(urls=[]),
            )

            client.obs.connected = True
            with patch.object(client.obs, "switch_scene") as mock_scene, patch.object(
                client, "trigger_bool_event"
            ) as mock_trig:
                asyncio.run(client.on_comment(types.SimpleNamespace(user=u, comment="!odul sarki")))
                asyncio.run(client.on_comment(types.SimpleNamespace(user=u, comment="!cark")))
            client.obs.connected = False

            mock_scene.assert_called_once_with("MusicScene")
            mock_trig.assert_any_call("rewardRedeemed")
            mock_trig.assert_any_call("wheelSpun")

            # Points deducted (300 + 2 comments*2 - 120 = 184)
            pts_row = client.db.get_user_points("9001")
            self.assertEqual(pts_row["points"], 184)

            rewards_state = client.get_rewards_state()
            self.assertEqual(len(rewards_state["redemptions"]), 1)
            self.assertEqual(rewards_state["redemptions"][0]["status"], "pending")
            done = client.process_next_redemption()
            self.assertIsNotNone(done)
            self.assertEqual(done["status"], "done")

            # Web endpoints & /api/sessions.csv
            server, store = web_server.start_web_server(host="127.0.0.1", port=0, client=client)
            port = server.server_address[1]
            t = threading.Thread(target=server.serve_forever, daemon=True)
            t.start()
            try:
                for path, payload in [
                    ("/api/wheel", {"action": "set_items", "items": ["A", "B", "C"]}),
                    ("/api/wheel", {"action": "spin", "triggeredBy": "Tester"}),
                    ("/api/sessions", {"action": "save"}),
                ]:
                    req = urllib.request.Request(
                        f"http://127.0.0.1:{port}{path}",
                        data=json.dumps(payload).encode("utf-8"),
                        headers={"Content-Type": "application/json"},
                        method="POST",
                    )
                    with urllib.request.urlopen(req, timeout=5) as resp:
                        res = json.loads(resp.read().decode("utf-8"))
                    self.assertTrue(res["ok"])

                with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/sessions.csv", timeout=5) as resp:
                    csv_body = resp.read().decode("utf-8")
                self.assertIn("session_id,channel,started_at,ended_at,peak_viewers", csv_body)
                self.assertIn("ShopStreamer", csv_body)
            finally:
                if store.on_state_update in plugin_main.STATE_OBSERVERS:
                    plugin_main.STATE_OBSERVERS.remove(store.on_state_update)
                server.shutdown()
                server.server_close()

            # Verify v130 sample tpz2 references match entry.tp
            with open("entry.tp", "r", encoding="utf-8") as f:
                entry = json.load(f)
            entry_ids = set()
            for cat in entry["categories"]:
                for action in cat.get("actions", []):
                    entry_ids.add(action["id"])
                    for data_item in action.get("data", []):
                        entry_ids.add(data_item["id"])
                for state in cat.get("states", []):
                    entry_ids.add(state["id"])
                for event in cat.get("events", []):
                    entry_ids.add(event["id"])
            with zipfile.ZipFile("Sample-Pages/TikTok-Live-v130-sample.tpz2", "r") as z:
                tpz_data = z.read("data.json").decode("utf-8")
            refs = sorted(set(re.findall(r"gitago\.TikTokLive\.[a-zA-Z0-9_.]+", tpz_data)))
            self.assertEqual([r for r in refs if r not in entry_ids], [])

    def test_v140_slow_mode_welcome_webhook_auth_and_backup(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, "v140.db")
            client = plugin_main.TikTok_Client(db_path=db_path)

            # 1. Slow mode
            client.set_slow_mode(30)
            u1 = types.SimpleNamespace(user_id=701, nickname="SlowUser1", follow_info=types.SimpleNamespace(follower_count=10), follower_role=1)
            u2 = types.SimpleNamespace(user_id=702, nickname="SlowUser2", follow_info=types.SimpleNamespace(follower_count=20), follower_role=2)
            asyncio.run(client.on_comment(types.SimpleNamespace(user=u1, comment="birinci")))
            asyncio.run(client.on_comment(types.SimpleNamespace(user=u1, comment="ikinci hizli")))
            asyncio.run(client.on_comment(types.SimpleNamespace(user=u2, comment="farkli kullanici")))
            self.assertEqual(client.total_messages, 2)
            self.assertEqual(client.filtered_count, 1)

            # 2. Welcome trigger on Follower
            client.set_automation_config({"welcomeEnabled": True, "welcomeTemplate": "Hoş geldin {user}!"})
            with patch.object(client, "trigger_bool_event") as mock_trig:
                asyncio.run(client.on_follow(types.SimpleNamespace(user=u2, total_followers=501)))
            mock_trig.assert_any_call("welcomeTriggered")
            self.assertEqual(client.last_custom_alert.get("kind"), "welcome")
            self.assertIn("SlowUser2", client.last_custom_alert.get("text", ""))

            # 3. Discord webhook (mocked requests.post)
            client.set_automation_config({"discordWebhookUrl": "https://discord.com/api/webhooks/123/abc"})
            with patch("main.requests.post", return_value=types.SimpleNamespace(status_code=204)) as mock_post:
                ok = client.send_discord_webhook("Test msg", title="Test", blocking=True)
            self.assertTrue(ok)
            self.assertEqual(client.webhook_status, "OK")
            mock_post.assert_called_once()

            # 4. TP onAction handlers for v140
            orig_tk = plugin_main.tk
            plugin_main.tk = client
            try:
                plugin_main.onAction({
                    "actionId": f"{plugin_main.PLUGIN_ID}.act.SetSlowMode",
                    "data": [{"value": "12"}],
                })
                self.assertEqual(client.slow_mode_sec, 12)
                with patch("main.requests.post", return_value=types.SimpleNamespace(status_code=200)):
                    plugin_main.onAction({
                        "actionId": f"{plugin_main.PLUGIN_ID}.act.SendDiscordWebhook",
                        "data": [{"value": "TP duyurusu"}],
                    })
            finally:
                plugin_main.tk = orig_tk

            # 5. Auth-protected web server + Backup & Restore
            client.save_gift_rule({"id": "r_rose", "giftName": "Rose", "minDiamonds": 1, "ttsTemplate": "Thanks {user}", "soundPreset": "coin"})
            client.save_custom_command("dc", "discord.gg/test", 5, True)
            server, store = web_server.start_web_server(host="127.0.0.1", port=0, client=client, auth_token="secret140")
            port = server.server_address[1]
            t = threading.Thread(target=server.serve_forever, daemon=True)
            t.start()
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/health", timeout=5) as resp:
                    health = json.loads(resp.read().decode("utf-8"))
                self.assertTrue(health["authRequired"])

                # Unauthenticated POST must return 401
                unauth_req = urllib.request.Request(
                    f"http://127.0.0.1:{port}/api/automation",
                    data=json.dumps({"action": "save", "slowModeSec": 5}).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with self.assertRaises(urllib.error.HTTPError) as ctx:
                    urllib.request.urlopen(unauth_req, timeout=5)
                self.assertEqual(ctx.exception.code, 401)

                # /api/auth succeeds with valid token
                auth_req = urllib.request.Request(
                    f"http://127.0.0.1:{port}/api/auth",
                    data=json.dumps({"token": "secret140"}).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with urllib.request.urlopen(auth_req, timeout=5) as resp:
                    self.assertTrue(json.loads(resp.read().decode("utf-8"))["ok"])

                # Download backup JSON with X-API-Token
                bak_req = urllib.request.Request(
                    f"http://127.0.0.1:{port}/api/backup.json",
                    headers={"X-API-Token": "secret140"},
                )
                with urllib.request.urlopen(bak_req, timeout=5) as resp:
                    backup = json.loads(resp.read().decode("utf-8"))
                self.assertEqual(backup["schemaVersion"], 140)
                self.assertEqual(len(backup["giftRules"]), 1)

                # Restore into a fresh DB via /api/restore
                client.db.delete_gift_rule(backup["giftRules"][0]["id"])
                self.assertEqual(len(client.get_gift_rules()), 0)
                res_req = urllib.request.Request(
                    f"http://127.0.0.1:{port}/api/restore",
                    data=json.dumps({"backup": backup}).encode("utf-8"),
                    headers={"Content-Type": "application/json", "X-API-Token": "secret140"},
                    method="POST",
                )
                with urllib.request.urlopen(res_req, timeout=5) as resp:
                    res_data = json.loads(resp.read().decode("utf-8"))
                self.assertTrue(res_data["ok"])
                self.assertEqual(len(client.get_gift_rules()), 1)
            finally:
                if store.on_state_update in plugin_main.STATE_OBSERVERS:
                    plugin_main.STATE_OBSERVERS.remove(store.on_state_update)
                server.shutdown()
                server.server_close()

            # 6. Verify entry.tp v140 version & Automation & Webhooks category
            with open("entry.tp", "r", encoding="utf-8") as f:
                entry = json.load(f)
            self.assertEqual(entry["version"], 140)
            cat_names = {c["name"] for c in entry["categories"]}
            self.assertIn("TikTokLive Automation & Webhooks", cat_names)


if __name__ == "__main__":
    unittest.main()
