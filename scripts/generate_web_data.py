"""Generate static JSON catalog for the web interface from TPPEntry.py / entry.tp."""

import json
import os
import sys

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

import TPPEntry
from TouchPortalAPI import sdk_tools
from update_check import GITHUB_PLUGIN_NAME, GITHUB_USER_NAME


def build_catalog(entry_path: str = None) -> dict:
    entry_file = entry_path or os.path.join(ROOT_DIR, "entry.tp")
    if not sdk_tools.validateDefinitionFile(entry_file):
        raise ValueError(f"Invalid entry.tp: {sdk_tools.getMessages()}")

    with open(entry_file, "r", encoding="utf-8") as f:
        entry_data = json.load(f)

    categories = entry_data.get("categories", [])
    actions_count = sum(len(c.get("actions", [])) for c in categories)
    states_count = sum(len(c.get("states", [])) for c in categories)
    events_count = sum(len(c.get("events", [])) for c in categories)

    return {
        "plugin": {
            "id": entry_data.get("id", TPPEntry.PLUGIN_ID),
            "name": entry_data.get("name", TPPEntry.PLUGIN_NAME),
            "version": entry_data.get("version", TPPEntry.__version__),
            "sdk": entry_data.get("sdk", 6),
            "configuration": entry_data.get("configuration", {}),
            "githubUser": GITHUB_USER_NAME,
            "githubRepo": GITHUB_PLUGIN_NAME,
        },
        "settings": entry_data.get("settings", []),
        "categories": categories,
        "stats": {
            "categoriesCount": len(categories),
            "actionsCount": actions_count,
            "statesCount": states_count,
            "eventsCount": events_count,
        },
    }


def write_catalog(output_path: str = None) -> str:
    out_file = output_path or os.path.join(ROOT_DIR, "docs", "data", "plugin-catalog.json")
    os.makedirs(os.path.dirname(out_file), exist_ok=True)
    catalog = build_catalog()
    with open(out_file, "w", encoding="utf-8") as f:
        json.dump(catalog, f, indent=2, ensure_ascii=False)
        f.write("\n")
    return out_file


if __name__ == "__main__":
    path = write_catalog()
    print(f"Generated web catalog: {path}")
