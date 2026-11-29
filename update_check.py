## Github Update Checker
import re
import base64
import requests
import TouchPortalAPI

GITHUB_USER_NAME = "CehennemGibiyim"
GITHUB_PLUGIN_NAME = "TikTok-Live-Events--TouchPortal"


def _parse_version(version_str: str) -> tuple[int, ...]:
    """Normalize versions like 'v1.0.5', '1.0.10', or '104' into comparable integer tuples."""
    cleaned = str(version_str).strip().lstrip("vV")
    if not cleaned:
        return (0,)
    if "." in cleaned:
        parts = [int(p) for p in re.findall(r"\d+", cleaned)]
        return tuple(parts) if parts else (0,)
    # TouchPortal entry.tp uses integer versions like 104 for v1.0.4
    if cleaned.isdigit() and len(cleaned) == 3:
        return tuple(int(ch) for ch in cleaned)
    digits = re.findall(r"\d+", cleaned)
    return tuple(int(d) for d in digits) if digits else (0,)


def is_newer_version(latest_tag: str, current_version: str) -> bool:
    """Return True if latest_tag represents a newer version than current_version."""
    return _parse_version(latest_tag) > _parse_version(current_version)


def plugin_update_check(plugin_version: str):
    """Checks GitHub for the latest version of the plugin.
    Returns (latest_tag, patch_notes) if an update is available, else (False, False).
    """
    try:
        github_check = TouchPortalAPI.Tools.updateCheck(GITHUB_USER_NAME, GITHUB_PLUGIN_NAME)
        if not github_check:
            return False, False

        if is_newer_version(github_check, str(plugin_version)):
            try:
                r = requests.get(
                    f"https://api.github.com/repos/{GITHUB_USER_NAME}/{GITHUB_PLUGIN_NAME}/contents/recent_patchnotes.txt",
                    timeout=5,
                )
                if r.status_code == 404:
                    message = ""
                else:
                    r.raise_for_status()
                    base64_bytes = r.json()["content"].encode("ascii")
                    message_bytes = base64.b64decode(base64_bytes)
                    message = message_bytes.decode("utf-8", errors="replace")
            except Exception as e:
                message = ""
                print("Error Plugin Update Check: ", e)
            return github_check, message

        return False, False
    except Exception as e:
        print("Something went wrong checking update:", e)
        return False, False
