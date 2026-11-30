__version__ = 140
PLUGIN_ID = "gitago.TikTokLive"
PLUGIN_NAME = "TikTokLive"
PLUGIN_FOLDER = "TikTokLive"


TP_PLUGIN_INFO = {
    'sdk': 6,
    'version': __version__,
    'name': f"{PLUGIN_NAME} Plugin",
    'id': PLUGIN_ID,
    "plugin_start_cmd_windows": f"%TP_PLUGIN_FOLDER%{PLUGIN_FOLDER}\\{PLUGIN_NAME}_Plugin.exe",
    "plugin_start_cmd_linux": f"sh %TP_PLUGIN_FOLDER%{PLUGIN_FOLDER}//start.sh {PLUGIN_NAME}_Plugin",
    "plugin_start_cmd_mac": f"sh %TP_PLUGIN_FOLDER%{PLUGIN_FOLDER}//start.sh {PLUGIN_NAME}_Plugin",
    'configuration': {
        "colorDark": "#23272a",
        "colorLight": "#57ad72"
    }
}


TP_PLUGIN_SETTINGS = {
    'Username': {
        'name': "TikTok Username",
        'type': "text",
        'default': "",
        'readOnly': False,
        'value': None
    },
    'AutoConnect': {
        'name': "Auto Connect",
        'type': "text",
        'default': "False",
        'readOnly': False,
        'value': None
    },
    'EnableWebDashboard': {
        'name': "Enable Web Dashboard",
        'type': "text",
        'default': "False",
        'readOnly': False,
        'value': None
    },
    'WebDashboardPort': {
        'name': "Web Dashboard Port",
        'type': "text",
        'default': "8080",
        'readOnly': False,
        'value': None
    },
    'BigGiftThreshold': {
        'name': "Big Gift Diamond Threshold",
        'type': "text",
        'default': "100",
        'readOnly': False,
        'value': None
    },
    'CommandCooldown': {
        'name': "Chat Command Cooldown (sec)",
        'type': "text",
        'default': "3",
        'readOnly': False,
        'value': None
    },
    'BlockedWords': {
        'name': "Blocked Words (comma-separated)",
        'type': "text",
        'default': "",
        'readOnly': False,
        'value': None
    },
    'BlockLinks': {
        'name': "Block Links in Chat & TTS",
        'type': "text",
        'default': "False",
        'readOnly': False,
        'value': None
    },
    'OBSWebSocketURL': {
        'name': "OBS WebSocket URL",
        'type': "text",
        'default': "ws://127.0.0.1:4455",
        'readOnly': False,
        'value': None
    },
    'OBSWebSocketPassword': {
        'name': "OBS WebSocket Password",
        'type': "text",
        'default': "",
        'readOnly': False,
        'value': None
    },
    'OBSAutoConnect': {
        'name': "OBS Auto Connect",
        'type': "text",
        'default': "False",
        'readOnly': False,
        'value': None
    },
}


TP_PLUGIN_CATEGORIES = {
    "main": {
        'id': PLUGIN_ID + ".main",
        'name': "TikTokLive",
        'imagepath': f"%TP_PLUGIN_FOLDER%{PLUGIN_FOLDER}\\TikTokLive.png",
    },
    "New Follower": {
        'id': PLUGIN_ID + ".newFollower",
        'name': "TikTokLive New Follower",
    },
    "New Like": {
        'id': PLUGIN_ID + ".newLike",
        'name': "TikTokLive New Like",
    },
    "New Share": {
        'id': PLUGIN_ID + ".newShare",
        'name': "TikTokLive New Share",
    },
    "New MoreShare": {
        'id': PLUGIN_ID + ".newMoreShare",
        'name': "TikTokLive More Share",
    },
    "New Comment": {
        'id': PLUGIN_ID + ".newComment",
        'name': "TikTokLive New Comment",
    },
    "New Gift": {
        'id': PLUGIN_ID + ".newGift",
        'name': "TikTokLive New Gift",
    },
    "New Join": {
        'id': PLUGIN_ID + ".newJoin",
        'name': "TikTokLive New Join",
    },
    "New Envelope": {
        'id': PLUGIN_ID + ".newEnvelope",
        'name': "TikTokLive New Envelope",
    },
    "New Emote": {
        'id': PLUGIN_ID + ".newEmote",
        'name': "TikTokLive New Emote",
    },
    "New Question": {
        'id': PLUGIN_ID + ".newQuestion",
        'name': "TikTokLive New Question",
    },
    "User Ranking": {
        'id': PLUGIN_ID + ".userRanking",
        'name': "TikTokLive User Ranking",
    },
    "Stream Ranking": {
        'id': PLUGIN_ID + ".streamRanking",
        'name': "TikTokLive Stream Ranking",
    },
    "Mic Battle": {
        'id': PLUGIN_ID + ".micBattle",
        'name': "TikTokLive Mic Battle",
    },
    "Message - 1": {
        'id': PLUGIN_ID + ".message_1",
        'name': "TikTokLive Message 1",
    },
    "Message - 2": {
        'id': PLUGIN_ID + ".message_2",
        'name': "TikTokLive Message 2",
    },
    "Message - 3": {
        'id': PLUGIN_ID + ".message_3",
        'name': "TikTokLive Message 3",
    },
    "Message - 4": {
        'id': PLUGIN_ID + ".message_4",
        'name': "TikTokLive Message 4",
    },
    "Message - 5": {
        'id': PLUGIN_ID + ".message_5",
        'name': "TikTokLive Message 5",
    },
    "Top 5 Viewers": {
        'id': PLUGIN_ID + ".top_viewer",
        'name': "TikTokLive Top 5 Viewers",
    },
    "Live Goals": {
        'id': PLUGIN_ID + ".goals",
        'name': "TikTokLive Live Goals",
    },
    "Chat Command": {
        'id': PLUGIN_ID + ".chatCommand",
        'name': "TikTokLive Chat Command",
    },
    "Big Gift": {
        'id': PLUGIN_ID + ".bigGift",
        'name': "TikTokLive Big Gift",
    },
    "Stream Lifecycle": {
        'id': PLUGIN_ID + ".streamLifecycle",
        'name': "TikTokLive Stream Intro & End",
    },
    "Chat Poll": {
        'id': PLUGIN_ID + ".poll",
        'name': "TikTokLive Chat Poll",
    },
    "Giveaway": {
        'id': PLUGIN_ID + ".giveaway",
        'name': "TikTokLive Giveaway",
    },
    "Moderation": {
        'id': PLUGIN_ID + ".moderation",
        'name': "TikTokLive Moderation",
    },
    "OBS Studio": {
        'id': PLUGIN_ID + ".obs",
        'name': "TikTokLive OBS WebSocket",
    },
    "Loyalty & Points": {
        'id': PLUGIN_ID + ".loyalty",
        'name': "TikTokLive Loyalty & Points",
    },
    "Gift Triggers": {
        'id': PLUGIN_ID + ".giftAlerts",
        'name': "TikTokLive Gift Triggers",
    },
    "Pinned Message": {
        'id': PLUGIN_ID + ".pinned",
        'name': "TikTokLive Pinned Message",
    },
    "Custom Commands & Timers": {
        'id': PLUGIN_ID + ".customTimers",
        'name': "TikTokLive Custom Commands & Timers",
    },
    "Wheel & Rewards": {
        'id': PLUGIN_ID + ".wheelRewards",
        'name': "TikTokLive Wheel & Rewards Shop",
    },
    "Automation & Webhooks": {
        'id': PLUGIN_ID + ".automation",
        'name': "TikTokLive Automation & Webhooks",
    },
}


TP_PLUGIN_ACTIONS = {
    'Connect': {
        'category': "main",
        'id': PLUGIN_ID + ".act.Connect",
        'name': "TikTok | Connect / Disconnect",
        'prefix': TP_PLUGIN_CATEGORIES['main']['name'],
        'type': "communicate",
        'tryInline': True,
        "description": "Connect or Disconnect from your TikTok Live Chat",
        'format': "$[1] to or from the chat",
        'data': {
            'On/Off/Toggle': {
                'id': PLUGIN_ID + ".act.light.on.off.toggle",
                'type': "choice",
                'label': "Text",
                'default': "Connect",
                "valueChoices": ["Connect", "Disconnect"]
            }
        }
    },
    'SetUsername': {
        'category': "main",
        'id': PLUGIN_ID + ".act.SetUsername",
        'name': "TikTok | Set Username",
        'prefix': TP_PLUGIN_CATEGORIES['main']['name'],
        'type': "communicate",
        'tryInline': True,
        "description": "Change target TikTok Live username dynamically",
        'format': "Set TikTok username to $[1]",
        'data': {
            'Username': {
                'id': PLUGIN_ID + ".act.SetUsername.value",
                'type': "text",
                'label': "Username",
                'default': ""
            }
        }
    },
    'ClearChat': {
        'category': "main",
        'id': PLUGIN_ID + ".act.ClearChat",
        'name': "TikTok | Clear Chat & Session",
        'prefix': TP_PLUGIN_CATEGORIES['main']['name'],
        'type': "communicate",
        'tryInline': True,
        "description": "Clear last 5 chat messages and session counters",
        'format': "Clear TikTok chat history and session counters",
    },
    'TriggerTest': {
        'category': "main",
        'id': PLUGIN_ID + ".act.TriggerTest",
        'name': "TikTok | Trigger Test Event",
        'prefix': TP_PLUGIN_CATEGORIES['main']['name'],
        'type': "communicate",
        'tryInline': True,
        "description": "Fire a sample TikTok Live event for testing TouchPortal buttons",
        'format': "Trigger test $[1] event",
        'data': {
            'EventType': {
                'id': PLUGIN_ID + ".act.TriggerTest.type",
                'type': "choice",
                'label': "Event",
                'default': "Comment",
                "valueChoices": ["Comment", "Follower", "Like", "Gift", "Share", "Command", "BigGift"]
            }
        }
    },
    'SetGoal': {
        'category': "Live Goals",
        'id': PLUGIN_ID + ".act.SetGoal",
        'name': "TikTok | Set Live Goal",
        'prefix': TP_PLUGIN_CATEGORIES['main']['name'],
        'type': "communicate",
        'tryInline': True,
        "description": "Set target value for Diamonds, Followers, or Likes stream goal",
        'format': "Set $[1] goal target to $[2]",
        'data': {
            'GoalType': {
                'id': PLUGIN_ID + ".act.SetGoal.type",
                'type': "choice",
                'label': "Goal Type",
                'default': "Diamonds",
                "valueChoices": ["Diamonds", "Followers", "Likes"]
            },
            'Target': {
                'id': PLUGIN_ID + ".act.SetGoal.target",
                'type': "text",
                'label': "Target",
                'default': "1000"
            }
        }
    },
    'ResetLeaderboard': {
        'category': "main",
        'id': PLUGIN_ID + ".act.ResetLeaderboard",
        'name': "TikTok | Reset Session Leaderboard",
        'prefix': TP_PLUGIN_CATEGORIES['main']['name'],
        'type': "communicate",
        'tryInline': True,
        "description": "Reset accumulated session top gifters and top chatters leaderboard",
        'format': "Reset TikTok session leaderboard",
    },
    'StartPoll': {
        'category': "Chat Poll",
        'id': PLUGIN_ID + ".act.StartPoll",
        'name': "TikTok | Start Chat Poll",
        'prefix': TP_PLUGIN_CATEGORIES['main']['name'],
        'type': "communicate",
        'tryInline': True,
        "description": "Start a 2-option live chat poll (!1 / !2)",
        'format': "Start poll $[1] with options $[2] and $[3]",
        'data': {
            'Question': {
                'id': PLUGIN_ID + ".act.StartPoll.question",
                'type': "text",
                'label': "Question",
                'default': "Next Game?"
            },
            'Option1': {
                'id': PLUGIN_ID + ".act.StartPoll.opt1",
                'type': "text",
                'label': "Option 1",
                'default': "Option 1"
            },
            'Option2': {
                'id': PLUGIN_ID + ".act.StartPoll.opt2",
                'type': "text",
                'label': "Option 2",
                'default': "Option 2"
            }
        }
    },
    'StopPoll': {
        'category': "Chat Poll",
        'id': PLUGIN_ID + ".act.StopPoll",
        'name': "TikTok | Stop Chat Poll",
        'prefix': TP_PLUGIN_CATEGORIES['main']['name'],
        'type': "communicate",
        'tryInline': True,
        "description": "Stop the active live chat poll",
        'format': "Stop active TikTok chat poll",
    },
    'StartGiveaway': {
        'category': "Giveaway",
        'id': PLUGIN_ID + ".act.StartGiveaway",
        'name': "TikTok | Start Giveaway",
        'prefix': TP_PLUGIN_CATEGORIES['main']['name'],
        'type': "communicate",
        'tryInline': True,
        "description": "Start a live giveaway using a chat keyword",
        'format': "Start giveaway with keyword $[1]",
        'data': {
            'Keyword': {
                'id': PLUGIN_ID + ".act.StartGiveaway.keyword",
                'type': "text",
                'label': "Keyword",
                'default': "!katil"
            }
        }
    },
    'DrawGiveaway': {
        'category': "Giveaway",
        'id': PLUGIN_ID + ".act.DrawGiveaway",
        'name': "TikTok | Draw Giveaway Winner",
        'prefix': TP_PLUGIN_CATEGORIES['main']['name'],
        'type': "communicate",
        'tryInline': True,
        "description": "Pick a random winner from giveaway entrants",
        'format': "Draw a random giveaway winner",
    },
    'StopGiveaway': {
        'category': "Giveaway",
        'id': PLUGIN_ID + ".act.StopGiveaway",
        'name': "TikTok | Stop Giveaway",
        'prefix': TP_PLUGIN_CATEGORIES['main']['name'],
        'type': "communicate",
        'tryInline': True,
        "description": "Stop the active giveaway and clear entries",
        'format': "Stop active giveaway",
    },
    'OBSSwitchScene': {
        'category': "OBS Studio",
        'id': PLUGIN_ID + ".act.OBSSwitchScene",
        'name': "TikTok | OBS Switch Scene",
        'prefix': TP_PLUGIN_CATEGORIES['main']['name'],
        'type': "communicate",
        'tryInline': True,
        "description": "Switch active OBS Studio program scene via WebSocket v5",
        'format': "Switch OBS scene to $[1]",
        'data': {
            'SceneName': {
                'id': PLUGIN_ID + ".act.OBSSwitchScene.scene",
                'type': "text",
                'label': "Scene Name",
                'default': "Main"
            }
        }
    },
    'OBSToggleSource': {
        'category': "OBS Studio",
        'id': PLUGIN_ID + ".act.OBSToggleSource",
        'name': "TikTok | OBS Trigger Source",
        'prefix': TP_PLUGIN_CATEGORIES['main']['name'],
        'type': "communicate",
        'tryInline': True,
        "description": "Show an OBS source temporarily (seconds) or permanently (0)",
        'format': "Show OBS source $[2] in scene $[1] for $[3] sec",
        'data': {
            'SceneName': {
                'id': PLUGIN_ID + ".act.OBSToggleSource.scene",
                'type': "text",
                'label': "Scene Name",
                'default': "Main"
            },
            'SourceName': {
                'id': PLUGIN_ID + ".act.OBSToggleSource.source",
                'type': "text",
                'label': "Source Name",
                'default': "GiftAlert"
            },
            'Duration': {
                'id': PLUGIN_ID + ".act.OBSToggleSource.duration",
                'type': "text",
                'label': "Duration (sec)",
                'default': "5"
            }
        }
    },
    'AddLoyaltyPoints': {
        'category': "Loyalty & Points",
        'id': PLUGIN_ID + ".act.AddLoyaltyPoints",
        'name': "TikTok | Add Loyalty Points",
        'prefix': TP_PLUGIN_CATEGORIES['main']['name'],
        'type': "communicate",
        'tryInline': True,
        "description": "Award bonus loyalty points to a viewer",
        'format': "Add $[2] loyalty points to $[1]",
        'data': {
            'User': {
                'id': PLUGIN_ID + ".act.AddLoyaltyPoints.user",
                'type': "text",
                'label': "Username",
                'default': ""
            },
            'Points': {
                'id': PLUGIN_ID + ".act.AddLoyaltyPoints.points",
                'type': "text",
                'label': "Points",
                'default': "50"
            }
        }
    },
    'ResetLoyaltyPoints': {
        'category': "Loyalty & Points",
        'id': PLUGIN_ID + ".act.ResetLoyaltyPoints",
        'name': "TikTok | Reset Loyalty Points",
        'prefix': TP_PLUGIN_CATEGORIES['main']['name'],
        'type': "communicate",
        'tryInline': True,
        "description": "Reset all persistent viewer loyalty points",
        'format': "Reset all viewer loyalty points",
    },
    'PinLatestMessage': {
        'category': "Pinned Message",
        'id': PLUGIN_ID + ".act.PinLatestMessage",
        'name': "TikTok | Pin Latest Message",
        'prefix': TP_PLUGIN_CATEGORIES['main']['name'],
        'type': "communicate",
        'tryInline': True,
        "description": "Pin the most recent chat message or question to the OBS overlay",
        'format': "Pin latest chat message to overlay",
    },
    'UnpinMessage': {
        'category': "Pinned Message",
        'id': PLUGIN_ID + ".act.UnpinMessage",
        'name': "TikTok | Unpin Message",
        'prefix': TP_PLUGIN_CATEGORIES['main']['name'],
        'type': "communicate",
        'tryInline': True,
        "description": "Remove the currently pinned message from the OBS overlay",
        'format': "Unpin message from overlay",
    },
    'TriggerTimerAnnouncement': {
        'category': "Custom Commands & Timers",
        'id': PLUGIN_ID + ".act.TriggerTimerAnnouncement",
        'name': "TikTok | Send Overlay Announcement",
        'prefix': TP_PLUGIN_CATEGORIES['main']['name'],
        'type': "communicate",
        'tryInline': True,
        "description": "Send a custom announcement banner to the Web Dashboard & OBS Overlay",
        'format': "Send announcement $[1]: $[2]",
        'data': {
            'Title': {
                'id': PLUGIN_ID + ".act.TriggerTimerAnnouncement.title",
                'type': "text",
                'label': "Title",
                'default': "Duyuru"
            },
            'Message': {
                'id': PLUGIN_ID + ".act.TriggerTimerAnnouncement.message",
                'type': "text",
                'label': "Message",
                'default': "Takip etmeyi unutmayın!"
            }
        }
    },
    'SpinWheel': {
        'category': "Wheel & Rewards",
        'id': PLUGIN_ID + ".act.SpinWheel",
        'name': "TikTok | Spin Wheel of Fortune",
        'prefix': TP_PLUGIN_CATEGORIES['main']['name'],
        'type': "communicate",
        'tryInline': True,
        "description": "Spin the Wheel of Fortune on the Web Dashboard & OBS Overlay",
        'format': "Spin Wheel of Fortune",
    },
    'ProcessNextReward': {
        'category': "Wheel & Rewards",
        'id': PLUGIN_ID + ".act.ProcessNextReward",
        'name': "TikTok | Complete Next Reward Redemption",
        'prefix': TP_PLUGIN_CATEGORIES['main']['name'],
        'type': "communicate",
        'tryInline': True,
        "description": "Mark the oldest pending loyalty reward redemption as completed",
        'format': "Mark next pending reward as done",
    },
    'SetSlowMode': {
        'category': "Automation & Webhooks",
        'id': PLUGIN_ID + ".act.SetSlowMode",
        'name': "TikTok | Set Chat Slow Mode",
        'prefix': TP_PLUGIN_CATEGORIES['main']['name'],
        'type': "communicate",
        'tryInline': True,
        "description": "Set per-user chat slow mode interval in seconds (0 = disabled)",
        'format': "Set chat slow mode to $[1] sec",
        'data': {
            'Seconds': {
                'id': PLUGIN_ID + ".act.SetSlowMode.seconds",
                'type': "text",
                'label': "Seconds",
                'default': "5"
            }
        }
    },
    'SendDiscordWebhook': {
        'category': "Automation & Webhooks",
        'id': PLUGIN_ID + ".act.SendDiscordWebhook",
        'name': "TikTok | Send Discord Webhook Message",
        'prefix': TP_PLUGIN_CATEGORIES['main']['name'],
        'type': "communicate",
        'tryInline': True,
        "description": "Send a custom message to the configured Discord Webhook URL",
        'format': "Send Discord webhook message: $[1]",
        'data': {
            'Message': {
                'id': PLUGIN_ID + ".act.SendDiscordWebhook.message",
                'type': "text",
                'label': "Message",
                'default': "Yayın başladı! Gelin sohbete!"
            }
        }
    },
}


TP_PLUGIN_STATES = {
    'Status': {
        'category': "main",
        'id': PLUGIN_ID + ".state.plugin_status",
        'desc': "TikTok | Plugin Status",
        'default': "Disconnected"
    },
    'Like Count': {
        'category': "main",
        'id': PLUGIN_ID + ".state.like_count",
        'desc': "TikTok | Live Video Like Count",
        'default': ""
    },
    'Viewer Count': {
        'category': "main",
        'id': PLUGIN_ID + ".state.viewer_count",
        'desc': "TikTok | Live Video Viewer Count",
        'default': ""
    },
    'Follower Count': {
        'category': "main",
        'id': PLUGIN_ID + ".state.follower_count",
        'desc': "TikTok | Live Video Follower Count",
        'default': ""
    },
    'Live Share URL': {
        'category': "main",
        'id': PLUGIN_ID + ".state.ShareURL",
        'desc': "TikTok | Live Share URL",
        'default': ""
    },
    'Session Total Diamonds': {
        'category': "main",
        'id': PLUGIN_ID + ".state.session.TotalDiamonds",
        'desc': "TikTok | Session Total Diamonds",
        'default': "0"
    },
    'Session Comments Per Min': {
        'category': "main",
        'id': PLUGIN_ID + ".state.session.CommentsPerMin",
        'desc': "TikTok | Session Comments Per Minute",
        'default': "0"
    },
    'Session Likes Per Min': {
        'category': "main",
        'id': PLUGIN_ID + ".state.session.LikesPerMin",
        'desc': "TikTok | Session Likes Per Minute",
        'default': "0"
    },
    'Session Top Gifter': {
        'category': "main",
        'id': PLUGIN_ID + ".state.session.TopGifter",
        'desc': "TikTok | Session Top Gifter",
        'default': ""
    },
    'Session Top Gifter Diamonds': {
        'category': "main",
        'id': PLUGIN_ID + ".state.session.TopGifterDiamonds",
        'desc': "TikTok | Session Top Gifter Diamonds",
        'default': "0"
    },
    'Session Top Chatter': {
        'category': "main",
        'id': PLUGIN_ID + ".state.session.TopChatter",
        'desc': "TikTok | Session Top Chatter",
        'default': ""
    },
    'Session Top Chatter Count': {
        'category': "main",
        'id': PLUGIN_ID + ".state.session.TopChatterCount",
        'desc': "TikTok | Session Top Chatter Messages",
        'default': "0"
    },

    # Live Goals
    'Goal Diamonds Target': {
        'category': "Live Goals",
        'id': PLUGIN_ID + ".state.goal.DiamondsTarget",
        'desc': "TikTok | Goal: Diamonds Target",
        'default': "1000"
    },
    'Goal Diamonds Progress': {
        'category': "Live Goals",
        'id': PLUGIN_ID + ".state.goal.DiamondsProgress",
        'desc': "TikTok | Goal: Diamonds Progress (%)",
        'default': "0"
    },
    'Goal Followers Target': {
        'category': "Live Goals",
        'id': PLUGIN_ID + ".state.goal.FollowersTarget",
        'desc': "TikTok | Goal: Followers Target",
        'default': "5000"
    },
    'Goal Followers Progress': {
        'category': "Live Goals",
        'id': PLUGIN_ID + ".state.goal.FollowersProgress",
        'desc': "TikTok | Goal: Followers Progress (%)",
        'default': "0"
    },
    'Goal Likes Target': {
        'category': "Live Goals",
        'id': PLUGIN_ID + ".state.goal.LikesTarget",
        'desc': "TikTok | Goal: Likes Target",
        'default': "10000"
    },
    'Goal Likes Progress': {
        'category': "Live Goals",
        'id': PLUGIN_ID + ".state.goal.LikesProgress",
        'desc': "TikTok | Goal: Likes Progress (%)",
        'default': "0"
    },

    # Chat Command
    'Chat Command Trigger': {
        'category': "Chat Command",
        'id': PLUGIN_ID + ".state.chatCommand",
        'desc': "TikTok | New Chat Command",
        'default': ""
    },
    'Chat Command Name': {
        'category': "Chat Command",
        'id': PLUGIN_ID + ".state.chatCommand.Command",
        'desc': "TikTok | Chat Command: Name",
        'default': ""
    },
    'Chat Command Args': {
        'category': "Chat Command",
        'id': PLUGIN_ID + ".state.chatCommand.Args",
        'desc': "TikTok | Chat Command: Arguments",
        'default': ""
    },
    'Chat Command User': {
        'category': "Chat Command",
        'id': PLUGIN_ID + ".state.chatCommand.User",
        'desc': "TikTok | Chat Command: User",
        'default': ""
    },
    'Chat Command UserID': {
        'category': "Chat Command",
        'id': PLUGIN_ID + ".state.chatCommand.UserID",
        'desc': "TikTok | Chat Command: UserID",
        'default': ""
    },

    # Big Gift
    'Big Gift Trigger': {
        'category': "Big Gift",
        'id': PLUGIN_ID + ".state.bigGift",
        'desc': "TikTok | New Big Gift",
        'default': ""
    },
    'Big Gift Name': {
        'category': "Big Gift",
        'id': PLUGIN_ID + ".state.bigGift.Name",
        'desc': "TikTok | Big Gift: Sender Name",
        'default': ""
    },
    'Big Gift UserID': {
        'category': "Big Gift",
        'id': PLUGIN_ID + ".state.bigGift.UserID",
        'desc': "TikTok | Big Gift: Sender UserID",
        'default': ""
    },
    'Big Gift Followers': {
        'category': "Big Gift",
        'id': PLUGIN_ID + ".state.bigGift.Followers",
        'desc': "TikTok | Big Gift: Sender Followers",
        'default': ""
    },
    'Big Gift Avatar': {
        'category': "Big Gift",
        'id': PLUGIN_ID + ".state.bigGift.Avatar",
        'desc': "TikTok | Big Gift: Sender Avatar",
        'default': ""
    },
    'Big Gift GiftID': {
        'category': "Big Gift",
        'id': PLUGIN_ID + ".state.bigGift.GiftID",
        'desc': "TikTok | Big Gift: Gift ID",
        'default': ""
    },
    'Big Gift GiftName': {
        'category': "Big Gift",
        'id': PLUGIN_ID + ".state.bigGift.GiftName",
        'desc': "TikTok | Big Gift: Gift Name",
        'default': ""
    },
    'Big Gift TotalGifts': {
        'category': "Big Gift",
        'id': PLUGIN_ID + ".state.bigGift.TotalGifts",
        'desc': "TikTok | Big Gift: Total Gifts",
        'default': ""
    },
    'Big Gift DiamondCount': {
        'category': "Big Gift",
        'id': PLUGIN_ID + ".state.bigGift.DiamondCount",
        'desc': "TikTok | Big Gift: Diamond Count",
        'default': ""
    },
    'Big Gift TotalDiamonds': {
        'category': "Big Gift",
        'id': PLUGIN_ID + ".state.bigGift.TotalDiamonds",
        'desc': "TikTok | Big Gift: Total Diamonds",
        'default': ""
    },

    # Stream Lifecycle (Intro & End)
    'Intro Message Trigger': {
        'category': "Stream Lifecycle",
        'id': PLUGIN_ID + ".state.introMessage",
        'desc': "TikTok | Intro Message",
        'default': ""
    },
    'Intro Message Title': {
        'category': "Stream Lifecycle",
        'id': PLUGIN_ID + ".state.introMessage.Title",
        'desc': "TikTok | Intro Message: Title",
        'default': ""
    },
    'Intro Message Content': {
        'category': "Stream Lifecycle",
        'id': PLUGIN_ID + ".state.introMessage.Content",
        'desc': "TikTok | Intro Message: Content",
        'default': ""
    },
    'Live Ended Trigger': {
        'category': "Stream Lifecycle",
        'id': PLUGIN_ID + ".state.liveEnded",
        'desc': "TikTok | Live Stream Ended",
        'default': ""
    },

    # Chat Poll
    'Poll Update Trigger': {
        'category': "Chat Poll",
        'id': PLUGIN_ID + ".state.pollUpdate",
        'desc': "TikTok | Chat Poll Updated",
        'default': ""
    },
    'Poll Active': {
        'category': "Chat Poll",
        'id': PLUGIN_ID + ".state.poll.Active",
        'desc': "TikTok | Poll: Active",
        'default': "False"
    },
    'Poll Question': {
        'category': "Chat Poll",
        'id': PLUGIN_ID + ".state.poll.Question",
        'desc': "TikTok | Poll: Question",
        'default': ""
    },
    'Poll Option 1': {
        'category': "Chat Poll",
        'id': PLUGIN_ID + ".state.poll.Option1",
        'desc': "TikTok | Poll: Option 1",
        'default': ""
    },
    'Poll Option 1 Votes': {
        'category': "Chat Poll",
        'id': PLUGIN_ID + ".state.poll.Option1Votes",
        'desc': "TikTok | Poll: Option 1 Votes",
        'default': "0"
    },
    'Poll Option 1 Pct': {
        'category': "Chat Poll",
        'id': PLUGIN_ID + ".state.poll.Option1Pct",
        'desc': "TikTok | Poll: Option 1 (%)",
        'default': "0"
    },
    'Poll Option 2': {
        'category': "Chat Poll",
        'id': PLUGIN_ID + ".state.poll.Option2",
        'desc': "TikTok | Poll: Option 2",
        'default': ""
    },
    'Poll Option 2 Votes': {
        'category': "Chat Poll",
        'id': PLUGIN_ID + ".state.poll.Option2Votes",
        'desc': "TikTok | Poll: Option 2 Votes",
        'default': "0"
    },
    'Poll Option 2 Pct': {
        'category': "Chat Poll",
        'id': PLUGIN_ID + ".state.poll.Option2Pct",
        'desc': "TikTok | Poll: Option 2 (%)",
        'default': "0"
    },
    'Poll Total Votes': {
        'category': "Chat Poll",
        'id': PLUGIN_ID + ".state.poll.TotalVotes",
        'desc': "TikTok | Poll: Total Votes",
        'default': "0"
    },
    'Poll Winner': {
        'category': "Chat Poll",
        'id': PLUGIN_ID + ".state.poll.Winner",
        'desc': "TikTok | Poll: Leading / Winner",
        'default': ""
    },

    # Giveaway
    'Giveaway Winner Trigger': {
        'category': "Giveaway",
        'id': PLUGIN_ID + ".state.giveawayWinner",
        'desc': "TikTok | Giveaway Winner Drawn",
        'default': ""
    },
    'Giveaway Active': {
        'category': "Giveaway",
        'id': PLUGIN_ID + ".state.giveaway.Active",
        'desc': "TikTok | Giveaway: Active",
        'default': "False"
    },
    'Giveaway Keyword': {
        'category': "Giveaway",
        'id': PLUGIN_ID + ".state.giveaway.Keyword",
        'desc': "TikTok | Giveaway: Keyword",
        'default': "!katil"
    },
    'Giveaway Entries Count': {
        'category': "Giveaway",
        'id': PLUGIN_ID + ".state.giveaway.EntriesCount",
        'desc': "TikTok | Giveaway: Entries Count",
        'default': "0"
    },
    'Giveaway Winner': {
        'category': "Giveaway",
        'id': PLUGIN_ID + ".state.giveaway.Winner",
        'desc': "TikTok | Giveaway: Winner Name",
        'default': ""
    },
    'Giveaway Winner UserID': {
        'category': "Giveaway",
        'id': PLUGIN_ID + ".state.giveaway.WinnerUserID",
        'desc': "TikTok | Giveaway: Winner UserID",
        'default': ""
    },

    # Moderation
    'Moderation Filtered Count': {
        'category': "Moderation",
        'id': PLUGIN_ID + ".state.moderation.FilteredCount",
        'desc': "TikTok | Moderation: Filtered Messages",
        'default': "0"
    },

    # OBS Studio
    'OBS Connected': {
        'category': "OBS Studio",
        'id': PLUGIN_ID + ".state.obs.Connected",
        'desc': "TikTok | OBS WebSocket Connected",
        'default': "False"
    },

    # Like Extras
    'New Likers Total Likes': {
        'category': "New Like",
        'id': PLUGIN_ID + ".state.newLike.TimesLiked",
        'desc': "TikTok | New Like Times Liked",
        'default': ""
    },

    # More Share Extras
    'New MoreShare Amount': {
        'category': "New MoreShare",
        'id': PLUGIN_ID + ".state.newMoreShare.Amount",
        'desc': "TikTok | New More Share: Amount",
        'default': ""
    },

    # Comment Extras
    'New Comment Message': {
        'category': "New Comment",
        'id': PLUGIN_ID + ".state.newComment.Message",
        'desc': "TikTok | New Comment: Message",
        'default': ""
    },

    # Gifts Extras
    'New Gift Total Gifts': {
        'category': "New Gift",
        'id': PLUGIN_ID + ".state.newGift.TotalGifts",
        'desc': "TikTok | New Gift: Total Gifts",
        'default': ""
    },
    'New Gift Gift ID': {
        'category': "New Gift",
        'id': PLUGIN_ID + ".state.newGift.GiftID",
        'desc': "TikTok | New Gift: Gift ID",
        'default': ""
    },
    'New Gift Gift Name': {
        'category': "New Gift",
        'id': PLUGIN_ID + ".state.newGift.GiftName",
        'desc': "TikTok | New Gift: Gift Name",
        'default': ""
    },
    'New Gift Diamond Count': {
        'category': "New Gift",
        'id': PLUGIN_ID + ".state.newGift.DiamondCount",
        'desc': "TikTok | New Gift: Diamond Count",
        'default': ""
    },

    # Join Extras
    'New Join Through Share': {
        'category': "New Join",
        'id': PLUGIN_ID + ".state.newJoin.ThroughShare",
        'desc': "TikTok | New Join: Through Share",
        'default': ""
    },

    # Envelope Extras
    'New Envelope Coins': {
        'category': "New Envelope",
        'id': PLUGIN_ID + ".state.newEnvelope.Coins",
        'desc': "TikTok | New Envelope: Coins",
        'default': ""
    },

    # Emote Extras
    'New Emote ID': {
        'category': "New Emote",
        'id': PLUGIN_ID + ".state.newEmote.EmoteID",
        'desc': "TikTok | New Emote: Emote ID",
        'default': ""
    },
    'New Emote Image': {
        'category': "New Emote",
        'id': PLUGIN_ID + ".state.newEmote.EmoteImage",
        'desc': "TikTok | New Emote: Emote Image",
        'default': ""
    },

    # Question Extras
    'New Question Text': {
        'category': "New Question",
        'id': PLUGIN_ID + ".state.newQuestion.Question",
        'desc': "TikTok | New Question: Question",
        'default': ""
    },

    # User Ranking Update
    'User Ranking Update': {
        'category': "User Ranking",
        'id': PLUGIN_ID + ".state.userRankingUpdate",
        'desc': "TikTok | User Ranking Update",
        'default': ""
    },
    'User Ranking Update Name': {
        'category': "User Ranking",
        'id': PLUGIN_ID + ".state.userRankingUpdate.Name",
        'desc': "TikTok | User Ranking Update: Name",
        'default': ""
    },
    'User Ranking Update UserID': {
        'category': "User Ranking",
        'id': PLUGIN_ID + ".state.userRankingUpdate.UserID",
        'desc': "TikTok | User Ranking Update: UserID",
        'default': ""
    },
    'User Ranking Update Rank': {
        'category': "User Ranking",
        'id': PLUGIN_ID + ".state.userRankingUpdate.Rank",
        'desc': "TikTok | User Ranking Update: Rank",
        'default': ""
    },
    'User Ranking Update Label': {
        'category': "User Ranking",
        'id': PLUGIN_ID + ".state.userRankingUpdate.Label",
        'desc': "TikTok | User Ranking Update: Label",
        'default': ""
    },

    # Stream Ranking Update
    'Stream Ranking Update': {
        'category': "Stream Ranking",
        'id': PLUGIN_ID + ".state.rankingUpdate",
        'desc': "TikTok | Stream Ranking Update",
        'default': ""
    },
    'Stream Ranking Update Type': {
        'category': "Stream Ranking",
        'id': PLUGIN_ID + ".state.rankingUpdate.Type",
        'desc': "TikTok | Stream Ranking Update: Type",
        'default': ""
    },
    'Stream Ranking Update Rank': {
        'category': "Stream Ranking",
        'id': PLUGIN_ID + ".state.rankingUpdate.Rank",
        'desc': "TikTok | Stream Ranking Update: Rank",
        'default': ""
    },
    'Stream Ranking Update Label': {
        'category': "Stream Ranking",
        'id': PLUGIN_ID + ".state.rankingUpdate.Label",
        'desc': "TikTok | Stream Ranking Update: Label",
        'default': ""
    },

    # Mic Battle
    'Mic Battle Start': {
        'category': "Mic Battle",
        'id': PLUGIN_ID + ".state.micBattleStart",
        'desc': "TikTok | Mic Battle Started",
        'default': ""
    },
    'Mic Battle Update': {
        'category': "Mic Battle",
        'id': PLUGIN_ID + ".state.micBattleUpdate",
        'desc': "TikTok | Mic Battle Updated",
        'default': ""
    },
    'Mic Battle Status': {
        'category': "Mic Battle",
        'id': PLUGIN_ID + ".state.micBattle.Status",
        'desc': "TikTok | Mic Battle: Status",
        'default': ""
    },
    'Mic Battle Users': {
        'category': "Mic Battle",
        'id': PLUGIN_ID + ".state.micBattle.Users",
        'desc': "TikTok | Mic Battle: Users",
        'default': ""
    },
    'Mic Battle Host 1 UserID': {
        'category': "Mic Battle",
        'id': PLUGIN_ID + ".state.micBattle.Host1.UserID",
        'desc': "TikTok | Mic Battle: Host 1 UserID",
        'default': ""
    },
    'Mic Battle Host 1 Points': {
        'category': "Mic Battle",
        'id': PLUGIN_ID + ".state.micBattle.Host1.Points",
        'desc': "TikTok | Mic Battle: Host 1 Points",
        'default': ""
    },
    'Mic Battle Host 2 UserID': {
        'category': "Mic Battle",
        'id': PLUGIN_ID + ".state.micBattle.Host2.UserID",
        'desc': "TikTok | Mic Battle: Host 2 UserID",
        'default': ""
    },
    'Mic Battle Host 2 Points': {
        'category': "Mic Battle",
        'id': PLUGIN_ID + ".state.micBattle.Host2.Points",
        'default': "",
        'desc': "TikTok | Mic Battle: Host 2 Points",
    },
    'Loyalty Top 1 User': {
        'category': "Loyalty & Points",
        'id': PLUGIN_ID + ".state.loyalty.Top1User",
        'desc': "TikTok | Loyalty: Top 1 Viewer",
        'default': ""
    },
    'Loyalty Top 1 Points': {
        'category': "Loyalty & Points",
        'id': PLUGIN_ID + ".state.loyalty.Top1Points",
        'desc': "TikTok | Loyalty: Top 1 Points",
        'default': "0"
    },
    'Loyalty Query User': {
        'category': "Loyalty & Points",
        'id': PLUGIN_ID + ".state.loyalty.LastQueryUser",
        'desc': "TikTok | Loyalty: Last !puan User",
        'default': ""
    },
    'Loyalty Query Points': {
        'category': "Loyalty & Points",
        'id': PLUGIN_ID + ".state.loyalty.LastQueryPoints",
        'desc': "TikTok | Loyalty: Last !puan Points",
        'default': "0"
    },
    'Loyalty Query Trigger': {
        'category': "Loyalty & Points",
        'id': PLUGIN_ID + ".state.loyaltyQuery",
        'desc': "TikTok | Loyalty Query Trigger",
        'default': "False"
    },
    'Gift Alert Trigger': {
        'category': "Gift Triggers",
        'id': PLUGIN_ID + ".state.giftAlert",
        'desc': "TikTok | Custom Gift Trigger",
        'default': "False"
    },
    'Gift Alert Custom Text': {
        'category': "Gift Triggers",
        'id': PLUGIN_ID + ".state.giftAlert.CustomText",
        'desc': "TikTok | Gift Trigger: Custom TTS Text",
        'default': ""
    },
    'Gift Alert Sound': {
        'category': "Gift Triggers",
        'id': PLUGIN_ID + ".state.giftAlert.Sound",
        'desc': "TikTok | Gift Trigger: Sound Preset",
        'default': ""
    },
    'Pinned Active': {
        'category': "Pinned Message",
        'id': PLUGIN_ID + ".state.pinned.Active",
        'desc': "TikTok | Pinned Message: Active",
        'default': "False"
    },
    'Pinned User': {
        'category': "Pinned Message",
        'id': PLUGIN_ID + ".state.pinned.User",
        'desc': "TikTok | Pinned Message: Username",
        'default': ""
    },
    'Pinned Text': {
        'category': "Pinned Message",
        'id': PLUGIN_ID + ".state.pinned.Text",
        'desc': "TikTok | Pinned Message: Text",
        'default': ""
    },
    'Pinned Trigger': {
        'category': "Pinned Message",
        'id': PLUGIN_ID + ".state.messagePinned",
        'desc': "TikTok | Message Pinned Trigger",
        'default': "False"
    },
    'Custom Command Name': {
        'category': "Custom Commands & Timers",
        'id': PLUGIN_ID + ".state.customCommand.Name",
        'desc': "TikTok | Custom Command: Name",
        'default': ""
    },
    'Custom Command Response': {
        'category': "Custom Commands & Timers",
        'id': PLUGIN_ID + ".state.customCommand.Response",
        'desc': "TikTok | Custom Command: Response",
        'default': ""
    },
    'Custom Command User': {
        'category': "Custom Commands & Timers",
        'id': PLUGIN_ID + ".state.customCommand.User",
        'desc': "TikTok | Custom Command: Triggered By",
        'default': ""
    },
    'Custom Command Trigger': {
        'category': "Custom Commands & Timers",
        'id': PLUGIN_ID + ".state.customCommandTriggered",
        'desc': "TikTok | Custom Command Trigger",
        'default': "False"
    },
    'Timer Title': {
        'category': "Custom Commands & Timers",
        'id': PLUGIN_ID + ".state.timer.Title",
        'desc': "TikTok | Timer: Announcement Title",
        'default': ""
    },
    'Timer Message': {
        'category': "Custom Commands & Timers",
        'id': PLUGIN_ID + ".state.timer.Message",
        'desc': "TikTok | Timer: Announcement Message",
        'default': ""
    },
    'Timer Trigger': {
        'category': "Custom Commands & Timers",
        'id': PLUGIN_ID + ".state.timerAnnouncement",
        'desc': "TikTok | Timer Announcement Trigger",
        'default': "False"
    },
    'Wheel Last Result': {
        'category': "Wheel & Rewards",
        'id': PLUGIN_ID + ".state.wheel.LastResult",
        'desc': "TikTok | Wheel: Last Result",
        'default': ""
    },
    'Wheel Triggered By': {
        'category': "Wheel & Rewards",
        'id': PLUGIN_ID + ".state.wheel.LastTriggeredBy",
        'desc': "TikTok | Wheel: Triggered By",
        'default': ""
    },
    'Wheel Spun Trigger': {
        'category': "Wheel & Rewards",
        'id': PLUGIN_ID + ".state.wheelSpun",
        'desc': "TikTok | Wheel Spun Trigger",
        'default': "False"
    },
    'Reward Last User': {
        'category': "Wheel & Rewards",
        'id': PLUGIN_ID + ".state.reward.LastUser",
        'desc': "TikTok | Reward Shop: Last Viewer",
        'default': ""
    },
    'Reward Last Title': {
        'category': "Wheel & Rewards",
        'id': PLUGIN_ID + ".state.reward.LastTitle",
        'desc': "TikTok | Reward Shop: Last Reward Title",
        'default': ""
    },
    'Reward Last Cost': {
        'category': "Wheel & Rewards",
        'id': PLUGIN_ID + ".state.reward.LastCost",
        'desc': "TikTok | Reward Shop: Last Reward Cost",
        'default': "0"
    },
    'Reward Redeemed Trigger': {
        'category': "Wheel & Rewards",
        'id': PLUGIN_ID + ".state.rewardRedeemed",
        'desc': "TikTok | Reward Redeemed Trigger",
        'default': "False"
    },
    'Chat Slow Mode Sec': {
        'category': "Automation & Webhooks",
        'id': PLUGIN_ID + ".state.chat.SlowModeSec",
        'desc': "TikTok | Chat Slow Mode (sec)",
        'default': "0"
    },
    'Automation Webhook Status': {
        'category': "Automation & Webhooks",
        'id': PLUGIN_ID + ".state.automation.WebhookStatus",
        'desc': "TikTok | Discord Webhook Status",
        'default': "Not Configured"
    },
    'Automation Last Welcome User': {
        'category': "Automation & Webhooks",
        'id': PLUGIN_ID + ".state.automation.LastWelcomeUser",
        'desc': "TikTok | Welcome: Last User",
        'default': ""
    },
    'Welcome Trigger': {
        'category': "Automation & Webhooks",
        'id': PLUGIN_ID + ".state.welcomeTriggered",
        'desc': "TikTok | Welcome Notification Trigger",
        'default': "False"
    },
}


# Last 5 chat messages (Message - 1 .. Message - 5)
message_fields = ['Username', 'UserID', 'Message', 'Followers', 'FollowerRole', 'Avatar']
for index in range(1, 6):
    for field in message_fields:
        key = f'message_{index}.{field}'
        TP_PLUGIN_STATES[key] = {
            'category': f'Message - {index}',
            'id': f'{PLUGIN_ID}.state.{key}',
            'desc': f'TikTok | Message {index} - {field}',
            'default': ""
        }


# User detail states per event type
event_user_types = [
    ('Like', 'newLike'),
    ('Gift', 'newGift'),
    ('Share', 'newShare'),
    ('MoreShare', 'newMoreShare'),
    ('Join', 'newJoin'),
    ('Comment', 'newComment'),
    ('Follower', 'newFollower'),
    ('Envelope', 'newEnvelope'),
    ('Emote', 'newEmote'),
    ('Question', 'newQuestion'),
]
user_fields = ['Name', 'UserID', 'Avatar', 'Followers', '']
for category_suffix, state_prefix in event_user_types:
    for field in user_fields:
        if field == '':
            key = state_prefix
            desc = f'TikTok | New {category_suffix}'
        else:
            key = f'{state_prefix}.{field}'
            desc = f'TikTok | New {category_suffix}: {field}'
        TP_PLUGIN_STATES[key] = {
            'category': f'New {category_suffix}',
            'id': f'{PLUGIN_ID}.state.{key}',
            'desc': desc,
            'default': ""
        }


# Top 5 Viewers (top_viewer_1 .. top_viewer_5)
top_viewer_fields = ['CoinsGiven', 'Name', 'UserID']
for index in range(1, 6):
    for field in top_viewer_fields:
        key = f'top_viewer_{index}.{field}'
        TP_PLUGIN_STATES[key] = {
            'category': 'Top 5 Viewers',
            'id': f'{PLUGIN_ID}.state.{key}',
            'desc': f'Top Viewer {index} - {field}',
            'default': ""
        }


TP_PLUGIN_CONNECTORS = {}

TP_PLUGIN_EVENTS = {
    "0": {
        'id': PLUGIN_ID + ".event.newFollower",
        'name': "TikTok | New Follower",
        'category': "main",
        "format": "When receiving a new follower $val ",
        "type": "communicate",
        "valueType": "choice",
        "valueChoices": ["True", "False"],
        "valueStateId": PLUGIN_ID + ".state.newFollower",
    },
    "1": {
        'id': PLUGIN_ID + ".event.newLike",
        'name': "TikTok | New Like",
        'category': "main",
        'format': "When receiving a new like $val ",
        'type': "communicate",
        'valueType': "choice",
        'valueChoices': ['True'],
        'valueStateId': PLUGIN_ID + ".state.newLike",
    },
    "2": {
        'id': PLUGIN_ID + ".event.newShare",
        'name': "TikTok | New Share",
        'category': "main",
        'format': "When receiving a new share $val ",
        'type': "communicate",
        'valueType': "choice",
        'valueChoices': ['True'],
        'valueStateId': PLUGIN_ID + ".state.newShare",
    },
    "3": {
        'id': PLUGIN_ID + ".event.newComment",
        'name': "TikTok | New Comment",
        'category': "main",
        'format': "When receiving a new comment $val ",
        'type': "communicate",
        'valueType': "choice",
        'valueChoices': ['True'],
        'valueStateId': PLUGIN_ID + ".state.newComment",
    },
    "4": {
        'id': PLUGIN_ID + ".event.newGift",
        'name': "TikTok | New Gift",
        'category': "main",
        'format': "When receiving a new gift $val ",
        'type': "communicate",
        'valueType': "choice",
        'valueChoices': ['True'],
        'valueStateId': PLUGIN_ID + ".state.newGift",
    },
    "5": {
        'id': PLUGIN_ID + ".event.newJoin",
        'name': "TikTok | New Join",
        'category': "main",
        'format': "When receiving a new join $val ",
        'type': "communicate",
        'valueType': "choice",
        'valueChoices': ['True'],
        'valueStateId': PLUGIN_ID + ".state.newJoin",
    },
    "6": {
        'id': PLUGIN_ID + ".event.newMoreShare",
        'name': "TikTok | New More Share",
        'category': "main",
        'format': "When receiving a more share $val ",
        'type': "communicate",
        'valueType': "choice",
        'valueChoices': ['True'],
        'valueStateId': PLUGIN_ID + ".state.newMoreShare",
    },
    "7": {
        'id': PLUGIN_ID + ".event.newEnvelope",
        'name': "TikTok | New Envelope",
        'category': "main",
        'format': "When receiving a new envelope $val ",
        'type': "communicate",
        'valueType': "choice",
        'valueChoices': ['True'],
        'valueStateId': PLUGIN_ID + ".state.newEnvelope",
    },
    "8": {
        'id': PLUGIN_ID + ".event.newEmote",
        'name': "TikTok | New Emote",
        'category': "main",
        'format': "When receiving a new emote $val ",
        'type': "communicate",
        'valueType': "choice",
        'valueChoices': ['True'],
        'valueStateId': PLUGIN_ID + ".state.newEmote",
    },
    "9": {
        'id': PLUGIN_ID + ".event.newQuestion",
        'name': "TikTok | New Question",
        'category': "main",
        'format': "When receiving a new question $val ",
        'type': "communicate",
        'valueType': "choice",
        'valueChoices': ['True'],
        'valueStateId': PLUGIN_ID + ".state.newQuestion",
    },
    "10": {
        'id': PLUGIN_ID + ".event.userRankingUpdate",
        'name': "TikTok | User Ranking Update",
        'category': "main",
        'format': "When a user ranking updates $val ",
        'type': "communicate",
        'valueType': "choice",
        'valueChoices': ['True'],
        'valueStateId': PLUGIN_ID + ".state.userRankingUpdate",
    },
    "11": {
        'id': PLUGIN_ID + ".event.rankingUpdate",
        'name': "TikTok | Stream Ranking Update",
        'category': "main",
        'format': "When stream ranking updates $val ",
        'type': "communicate",
        'valueType': "choice",
        'valueChoices': ['True'],
        'valueStateId': PLUGIN_ID + ".state.rankingUpdate",
    },
    "12": {
        'id': PLUGIN_ID + ".event.micBattleStart",
        'name': "TikTok | Mic Battle Started",
        'category': "main",
        'format': "When a mic battle starts $val ",
        'type': "communicate",
        'valueType': "choice",
        'valueChoices': ['True'],
        'valueStateId': PLUGIN_ID + ".state.micBattleStart",
    },
    "13": {
        'id': PLUGIN_ID + ".event.micBattleUpdate",
        'name': "TikTok | Mic Battle Updated",
        'category': "main",
        'format': "When a mic battle updates $val ",
        'type': "communicate",
        'valueType': "choice",
        'valueChoices': ['True'],
        'valueStateId': PLUGIN_ID + ".state.micBattleUpdate",
    },
    "14": {
        'id': PLUGIN_ID + ".event.chatCommand",
        'name': "TikTok | Chat Command Received",
        'category': "Chat Command",
        'format': "When a chat command is received $val ",
        'type': "communicate",
        'valueType': "choice",
        'valueChoices': ['True'],
        'valueStateId': PLUGIN_ID + ".state.chatCommand",
    },
    "15": {
        'id': PLUGIN_ID + ".event.bigGift",
        'name': "TikTok | Big Gift Received",
        'category': "Big Gift",
        'format': "When a big gift is received $val ",
        'type': "communicate",
        'valueType': "choice",
        'valueChoices': ['True'],
        'valueStateId': PLUGIN_ID + ".state.bigGift",
    },
    "16": {
        'id': PLUGIN_ID + ".event.introMessage",
        'name': "TikTok | Intro Message",
        'category': "Stream Lifecycle",
        'format': "When stream intro message arrives $val ",
        'type': "communicate",
        'valueType': "choice",
        'valueChoices': ['True'],
        'valueStateId': PLUGIN_ID + ".state.introMessage",
    },
    "17": {
        'id': PLUGIN_ID + ".event.liveEnded",
        'name': "TikTok | Live Stream Ended",
        'category': "Stream Lifecycle",
        'format': "When the TikTok live stream ends $val ",
        'type': "communicate",
        'valueType': "choice",
        'valueChoices': ['True'],
        'valueStateId': PLUGIN_ID + ".state.liveEnded",
    },
    "18": {
        'id': PLUGIN_ID + ".event.pollUpdate",
        'name': "TikTok | Chat Poll Updated",
        'category': "Chat Poll",
        'format': "When the chat poll updates $val ",
        'type': "communicate",
        'valueType': "choice",
        'valueChoices': ['True'],
        'valueStateId': PLUGIN_ID + ".state.pollUpdate",
    },
    "19": {
        'id': PLUGIN_ID + ".event.giveawayWinner",
        'name': "TikTok | Giveaway Winner Drawn",
        'category': "Giveaway",
        'format': "When a giveaway winner is drawn $val ",
        'type': "communicate",
        'valueType': "choice",
        'valueChoices': ['True'],
        'valueStateId': PLUGIN_ID + ".state.giveawayWinner",
    },
    "20": {
        'id': PLUGIN_ID + ".event.loyaltyQuery",
        'name': "TikTok | Loyalty Points Queried",
        'category': "Loyalty & Points",
        'format': "When a viewer checks !puan / !top $val ",
        'type': "communicate",
        'valueType': "choice",
        'valueChoices': ['True'],
        'valueStateId': PLUGIN_ID + ".state.loyaltyQuery",
    },
    "21": {
        'id': PLUGIN_ID + ".event.giftAlert",
        'name': "TikTok | Custom Gift Trigger Fired",
        'category': "Gift Triggers",
        'format': "When a custom gift trigger rule matches $val ",
        'type': "communicate",
        'valueType': "choice",
        'valueChoices': ['True'],
        'valueStateId': PLUGIN_ID + ".state.giftAlert",
    },
    "22": {
        'id': PLUGIN_ID + ".event.messagePinned",
        'name': "TikTok | Message Pinned",
        'category': "Pinned Message",
        'format': "When a message is pinned to overlay $val ",
        'type': "communicate",
        'valueType': "choice",
        'valueChoices': ['True'],
        'valueStateId': PLUGIN_ID + ".state.messagePinned",
    },
    "23": {
        'id': PLUGIN_ID + ".event.customCommandTriggered",
        'name': "TikTok | Custom Command Responded",
        'category': "Custom Commands & Timers",
        'format': "When a custom !command is triggered $val ",
        'type': "communicate",
        'valueType': "choice",
        'valueChoices': ['True'],
        'valueStateId': PLUGIN_ID + ".state.customCommandTriggered",
    },
    "24": {
        'id': PLUGIN_ID + ".event.timerAnnouncement",
        'name': "TikTok | Timer Announcement Fired",
        'category': "Custom Commands & Timers",
        'format': "When a scheduled announcement fires $val ",
        'type': "communicate",
        'valueType': "choice",
        'valueChoices': ['True'],
        'valueStateId': PLUGIN_ID + ".state.timerAnnouncement",
    },
    "25": {
        'id': PLUGIN_ID + ".event.wheelSpun",
        'name': "TikTok | Wheel of Fortune Spun",
        'category': "Wheel & Rewards",
        'format': "When the wheel of fortune spins $val ",
        'type': "communicate",
        'valueType': "choice",
        'valueChoices': ['True'],
        'valueStateId': PLUGIN_ID + ".state.wheelSpun",
    },
    "26": {
        'id': PLUGIN_ID + ".event.rewardRedeemed",
        'name': "TikTok | Loyalty Reward Redeemed",
        'category': "Wheel & Rewards",
        'format': "When a viewer redeems a loyalty reward $val ",
        'type': "communicate",
        'valueType': "choice",
        'valueChoices': ['True'],
        'valueStateId': PLUGIN_ID + ".state.rewardRedeemed",
    },
    "27": {
        'id': PLUGIN_ID + ".event.welcomeTriggered",
        'name': "TikTok | Viewer Welcome Triggered",
        'category': "Automation & Webhooks",
        'format': "When an automatic viewer welcome fires $val ",
        'type': "communicate",
        'valueType': "choice",
        'valueChoices': ['True'],
        'valueStateId': PLUGIN_ID + ".state.welcomeTriggered",
    },
}
