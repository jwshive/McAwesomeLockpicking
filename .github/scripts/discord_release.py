"""Publish a release announcement; credentials are supplied only through Actions secrets."""
import argparse
import json
import os
import re
import subprocess
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

MARKER = re.compile(r"<!-- mcawesome-release-state:(\{[^\n]*\}) -->")
VERSION = re.compile(r"[1-9]\d*\.\d+\.\d+")
WEBHOOK = re.compile(r"https://discord\.com/api(?:/v\d+)?/webhooks/\d+/[A-Za-z0-9_-]+")
CURSEFORGE_PAGE = re.compile(r"https://www\.curseforge\.com/wow/addons/[a-z][a-z0-9-]*")


def gh(*args, data=None):
    result = subprocess.run(["gh", *args], input=json.dumps(data) if data is not None else None,
                            text=True, capture_output=True)
    if result.returncode:
        raise RuntimeError("GitHub release API request failed; inspect repository permissions.")
    return json.loads(result.stdout) if result.stdout.strip() else None


def release(tag):
    result = subprocess.run(["gh", "api", f"repos/{os.environ['GITHUB_REPOSITORY']}/releases/tags/{tag}"],
                            text=True, capture_output=True)
    if result.returncode:
        if "HTTP 404" in result.stderr:
            return None
        raise RuntimeError("Could not inspect GitHub release.")
    return json.loads(result.stdout)


def state_of(item):
    match = MARKER.search(item.get("body") or "")
    return json.loads(match[1]) if match else None


def save(item, state):
    body = MARKER.sub("", item.get("body") or "").rstrip()
    body += "\n\n<!-- mcawesome-release-state:" + json.dumps(state, separators=(",", ":")) + " -->"
    gh("api", "--method", "PATCH",
       f"repos/{os.environ['GITHUB_REPOSITORY']}/releases/{item['id']}", "--input", "-",
       data={"body": body})
    item["body"] = body


def webhook():
    value = os.environ.get("DISCORD_RELEASE_WEBHOOK_URL", "").strip()
    if not WEBHOOK.fullmatch(value):
        raise RuntimeError("DISCORD_RELEASE_WEBHOOK_URL must be a valid Discord webhook Actions secret.")
    return value


def verify(item, state, version):
    if not item or item.get("draft") or item.get("prerelease"):
        raise RuntimeError("A published stable GitHub release is required.")
    if not state or state.get("sha") != os.environ["GITHUB_SHA"] or state.get("version") != version:
        raise RuntimeError("No matching publication receipt. Use the exact published commit for recovery.")
    if not str(state.get("file_id", "")).isdigit():
        raise RuntimeError("A verified CurseForge file ID is required.")


def payload(item, state, name, version):
    page = os.environ.get("CURSEFORGE_ADDON_URL", "").strip().rstrip("/")
    if not CURSEFORGE_PAGE.fullmatch(page):
        page = None
    notes = MARKER.sub("", item.get("body") or "").strip()
    if not notes:
        raise RuntimeError("Release changelog is empty.")
    # GitHub repositories may be private. Never expose those links to players.
    notes = re.sub(r"\[([^\]]+)\]\(https://github\.com/[^)]+\)", r"\1", notes)
    notes = re.sub(r"https://github\.com/[^\s)]+", "[repository link omitted]", notes)
    suffix = "\n\nAdditional changes are listed in the addon's CurseForge changelog."
    if page:
        suffix = f"\n\n[View addon and changelog on CurseForge]({page})"
    if len(notes) > 3800:
        excerpt = notes[:3800 - len(suffix)]
        boundary = excerpt.rfind("\n")
        notes = (excerpt[:boundary] if boundary > 0 else excerpt) + suffix
    title = f"{name} — {version}"
    if len(title) > 256:
        raise RuntimeError("Discord embed title exceeds 256 characters.")
    embed = {
        "title": title, "description": notes, "color": 5757170,
        "fields": [{"name": "Version", "value": version, "inline": True},
                   {"name": "Game", "value": "World of Warcraft: Forever", "inline": True},
                   {"name": "CurseForge status", "value": "Uploaded; availability may depend on moderation."}],
        "footer": {"text": "McAwesome Addons"}, "timestamp": item["published_at"]
    }
    if page:
        embed["url"] = page
        embed["fields"].append({"name": "Links", "value": f"[View addon on CurseForge]({page})"})
    return {"allowed_mentions": {"parse": []}, "embeds": [embed]}


def deliver(url, data):
    encoded = json.dumps(data, ensure_ascii=False).encode("utf-8")
    for attempt in range(3):
        request = Request(url + "?wait=true", data=encoded,
                          headers={"Content-Type": "application/json", "User-Agent": "McAwesome-Releases/1.0"})
        try:
            with urlopen(request, timeout=30) as response:
                result = json.load(response)
            if not str(result.get("id", "")).isdigit():
                raise RuntimeError("Discord returned no message ID; delivery is ambiguous.")
            return str(result["id"])
        except HTTPError as error:
            if error.code == 429 and attempt < 2:
                try:
                    delay = float(json.loads(error.read()).get("retry_after", 1))
                except (ValueError, TypeError):
                    delay = 1
                if 0 <= delay <= 60:
                    time.sleep(delay)
                    continue
            raise RuntimeError(f"Discord HTTP {error.code}; reconcile delivery before retrying.") from None
        except (URLError, TimeoutError, OSError, ValueError):
            raise RuntimeError("Discord delivery is ambiguous; reconcile the channel before retrying.") from None
    raise RuntimeError("Discord rate-limit retry budget exhausted.")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["preflight", "record", "notify"])
    args = parser.parse_args()
    version, tag = os.environ["RELEASE_VERSION"], os.environ["RELEASE_TAG"]
    if not VERSION.fullmatch(version):
        raise RuntimeError("Only stable public versions with major >= 1 may be published or announced.")
    webhook()
    item = release(tag)
    state = state_of(item) if item else None
    if args.mode == "preflight":
        if state:
            raise RuntimeError("Publication receipt already exists. Use notification_only recovery instead of uploading again.")
        return
    if args.mode == "record":
        if not item or item.get("draft") or item.get("prerelease"):
            raise RuntimeError("Cannot record publication without a stable GitHub release.")
        file_id, project_id = os.environ["CURSEFORGE_FILE_ID"], os.environ["CURSEFORGE_PROJECT_ID"]
        if not file_id.isdigit() or not project_id.isdigit():
            raise RuntimeError("Invalid CurseForge publication receipt.")
        save(item, {"sha": os.environ["GITHUB_SHA"], "version": version, "file_id": file_id,
                    "project_id": project_id, "discord": "pending"})
        return
    verify(item, state, version)
    if state.get("discord") == "sent":
        print("Discord announcement already delivered; skipping duplicate.")
        return
    if state.get("discord") != "pending":
        raise RuntimeError("Previous Discord delivery is ambiguous. Reconcile the channel and receipt before retrying.")
    data = payload(item, state, os.environ["DISPLAY_NAME"], version)
    state["discord"] = "sending"
    save(item, state)  # Durable intent prevents blind duplicate POSTs after an interrupted run.
    message_id = deliver(webhook(), data)
    state.update(discord="sent", message_id=message_id)
    save(item, state)
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as stream:
            stream.write(f"\n### Discord announcement delivered\nMessage ID: {message_id}\n")
    print(f"Discord announcement delivered; message ID: {message_id}")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        # Do not print raw network exceptions: their URLs contain the webhook token.
        print("::error::" + (str(error) if isinstance(error, RuntimeError) else "Release notification failed; inspect sanitized workflow state."))
        raise SystemExit(1)
