import os, json, feedparser, requests, time

BOT_TOKEN   = os.environ.get("TELEGRAM_TOKEN")
CHAT_ID     = os.environ.get("TELEGRAM_CHAT_ID")
RSS_URL     = os.environ.get("SITE_RSS_URL")
WANTED_TAGS = [t.strip().lower() for t in os.environ.get("WANTED_TAGS","").split(",") if t.strip()]

raw_map = os.environ.get("CATEGORY_MAP", "{}")
try:
    CATEGORY_MAP = json.loads(raw_map)
except Exception as e:
    print(f"WARNING: CATEGORY_MAP is not valid JSON. Error: {e}")
    CATEGORY_MAP = {}

HISTORY_FILE = "last_posted.txt"

def load_posted():
    try:
        with open(HISTORY_FILE) as f:
            return set(l.strip() for l in f if l.strip())
    except FileNotFoundError:
        return set()

def save_posted(link):
    with open(HISTORY_FILE, "a") as f:
        f.write(link + "\n")

def tags_of(entry):
    out = []
    for t in entry.get("tags", []):
        n = t.get("term") or t.get("label")
        if n: out.append(n.strip().lower())
    return out

def author_of(entry):
    a = entry.get("author","") or ""
    if "(" in a and a.endswith(")"): a = a[a.find("(")+1:-1]
    return a.strip()

def build_message(entry, tag):
    cfg   = CATEGORY_MAP.get(tag, {})
    emoji = cfg.get("emoji","📌")
    label = cfg.get("label", tag.title())
    
    # Custom Author & Description
    custom_author = cfg.get("custom_author", author_of(entry))
    custom_desc   = cfg.get("custom_description", "")

    text = f"{emoji} **{label}**\n\n**{entry.title}**\n"
    if custom_author:
        text += f"✍️ *{custom_author}*\n"
    if custom_desc:
        text += f"\n{custom_desc}\n"
        
    text += f"\n🔗 [Read More]({entry.link})"
    return text

def main():
    posted = load_posted()
    feed   = feedparser.parse(RSS_URL)
    
    for entry in reversed(feed.entries):
        if entry.link in posted: continue
            
        matched = next((t for t in tags_of(entry) if not WANTED_TAGS or t in WANTED_TAGS), None)
        if not matched: continue
            
        # Send to Telegram
        payload = {
            "chat_id": CHAT_ID, 
            "text": build_message(entry, matched), 
            "parse_mode": "Markdown",
            "disable_web_page_preview": False
        }
        requests.post(f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage", json=payload, timeout=15)
        save_posted(entry.link)
        time.sleep(1)

if __name__ == "__main__":
    main()
