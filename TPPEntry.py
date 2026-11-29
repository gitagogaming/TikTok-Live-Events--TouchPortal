__version__ = 106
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
    }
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
                "valueChoices": ["Comment", "Follower", "Like", "Gift", "Share"]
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
}
