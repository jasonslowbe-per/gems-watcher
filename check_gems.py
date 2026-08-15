#!/usr/bin/env python3
"""
Watches the CCMS GEMS page for the September 5th registration link and
sends a push notification (via ntfy.sh) the moment it goes live.

Designed to be run on a schedule by GitHub Actions (see
.github/workflows/watch-gems.yml), but works fine run locally too:

    NTFY_TOPIC=your-topic-name python3 check_gems.py
"""

import os
import re
import sys

import requests

URL = "https://colleges.claremont.edu/ccms/gems/"
STATE_FILE = "state.txt"
NTFY_TOPIC = os.environ.get("NTFY_TOPIC", "").strip()

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (compatible; GEMS-RegistrationWatcher/1.0; "
        "personal use, checks every few minutes)"
    )
}


def fetch_page() -> str:
    resp = requests.get(URL, headers=HEADERS, timeout=30)
    resp.raise_for_status()
    return resp.text


def check_registration(html: str):
    """
    Looks at the raw HTML for the block of text between "September 5th
    SESSION REGISTRATION LINK" and the next session's label ("October 3rd
    SESSION REGISTRATION LINK"), and checks whether a real link has been
    added there yet.

    Returns (status, link_or_none) where status is "live", "pending", or
    "unknown" (page structure changed and the text couldn't be found).
    """
    m = re.search(
        r"September\s*5(?:th)?\s*SESSION\s*REGISTRATION\s*LINK(.*?)"
        r"(October\s*3(?:rd)?\s*SESSION\s*REGISTRATION\s*LINK|$)",
        html,
        re.S | re.I,
    )
    if not m:
        return "unknown", None

    segment = m.group(1)

    link_match = re.search(r'href="([^"]+)"', segment)
    still_pending = re.search(r"to be released", segment, re.I)

    if link_match:
        # A real link showed up in that segment - treat it as live even if
        # some "to be released" text is still lingering nearby.
        return "live", link_match.group(1)
    if not still_pending:
        # Wording changed and there's no "to be released" anymore, but no
        # <a href> was found either - unusual, but flag it as live so a
        # human checks it rather than silently missing the change.
        return "live", None
    return "pending", None


def read_state() -> str:
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE) as f:
            return f.read().strip()
    return "pending"


def write_state(state: str):
    with open(STATE_FILE, "w") as f:
        f.write(state)


def notify(title: str, message: str, url: str = None, priority: str = "urgent"):
    if not NTFY_TOPIC:
        print("::warning::NTFY_TOPIC not set - skipping push notification")
        return
    headers = {
        "Title": title,
        "Priority": priority,
        "Tags": "rotating_light",
    }
    if url:
        headers["Click"] = url
    try:
        requests.post(
            f"https://ntfy.sh/{NTFY_TOPIC}",
            data=message.encode("utf-8"),
            headers=headers,
            timeout=15,
        )
    except requests.RequestException as e:
        print(f"::warning::Failed to send ntfy notification: {e}")


def main():
    try:
        html = fetch_page()
    except requests.RequestException as e:
        # Don't fail the whole workflow over a transient network blip
        print(f"Fetch failed: {e}")
        sys.exit(0)

    status, link = check_registration(html)
    prev_state = read_state()

    if status == "live" and prev_state != "live":
        msg = f"Register now: {link}" if link else f"Check the page now: {URL}"
        notify("GEMS Sept 5 registration is LIVE!", msg, url=link or URL)
        write_state("live")
        print(f"STATE CHANGE -> live. {msg}")

    elif status == "unknown" and prev_state not in ("live", "unknown"):
        notify(
            "GEMS watcher needs attention",
            "Couldn't find the registration text on the page anymore - "
            "the site layout may have changed. Check it manually: " + URL,
            url=URL,
            priority="default",
        )
        write_state("unknown")
        print("STATE CHANGE -> unknown (page structure may have changed).")

    else:
        write_state(status)
        print(f"No change. Status: {status}")


if __name__ == "__main__":
    main()
