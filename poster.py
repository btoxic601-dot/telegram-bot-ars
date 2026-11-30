import os
import json
import feedparser
import requests
import time

BOT_TOKEN   = os.environ.get("TELEGRAM_TOKEN")
CHAT_ID     = os.environ.get("TELEGRAM_CHAT_ID")
RSS_URL     = os.environ.get("SITE_RSS_URL")
SITE_URL    = os.environ.get("SITE_URL", "")          # e.g. https://mysite.com
HISTORY_FILE = "last_posted.txt"

# ── Load category config from JSON ──────────────────────
# Example (see below): {"news": {"label": "📰 Breaking News", "emoji": "🔥"}, ...}
CATEGORY_MAP = json.loads(os.environ.get("CATEGORY_MAP", "{}"))
# Which source tags do we care about? (empty = post everything)
WANTED_TAGS = [t.strip().lower() for t in os.environ.get("WANTED_TAGS", "").split(",") if t.strip()]

# ── Helpers ─────────────────────────────────────────────
def load_posted():
    try:
        with open(HISTORY_FILE) as f:
            return set(line.strip() for line in f if line.strip())
    except FileNotFoundError:
        return set()

def save_posted(link):
    with open(HISTORY_FILE, "a") as f:
        f.write(link + "\n")

def entry_tags(entry):
    tags = []
    for t in entry.get("tags", []):
        name = t.get("term") or t.get("label")
        if name:
            tags.append(name.strip().lower())
    return tags

def get_author(entry):
    """RSS author is often 'email (Name)' — clean it up."""
    author = entry.get("author", "") or ""
    if "(" in author and author.endswith(")"):
        author = author[author.find("(") + 1 : -1]
    return author.strip()

def build_message(entry, matched_tag):
    """Build the Telegram message with author + pretty category."""
    cfg = CATEGORY_MAP.get(matched_tag, {})
    emoji  = cfg.get("emoji", "📌")
    label  = cfg.get("label", matched_tag.title())

    author = get_author(entry)
    author_line = f"✍️ *{author}*\n" if author else ""

    text = (
        f"{emoji} *{label}*\n\n"
        f"*{entry.title}*\n"
        f"{author_line}\n"
        f"{entry.link}"
    )
    return text

def send_telegram(text):
    requests.post(
        f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage",
        json={
            "chat_id": CHAT_ID,
            "text": text,
            "parse_mode": "Markdown",
            "disable_web_page_preview": False,
        },
        timeout=15,
    )

# ── Main ────────────────────────────────────────────────
def main():
    posted = load_posted()
    feed = feedparser.parse(RSS_URL)

    for entry in reversed(feed.entries):
        if entry.link in posted:
            continue

        tags = entry_tags(entry)
        matched = None
        for t in tags:
            if not WANTED_TAGS or t in WANTED_TAGS:
                matched = t
                break

        if matched is None:
            continue  # no relevant tag

        send_telegram(build_message(entry, matched))
        save_posted(entry.link)
        time.sleep(1)

if __name__ == "__main__":
    main()
