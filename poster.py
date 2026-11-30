import os, json, feedparser, requests, time

BOT_TOKEN = os.environ.get("TELEGRAM_TOKEN")
CHAT_ID   = os.environ.get("TELEGRAM_CHAT_ID")
RSS_URL   = os.environ.get("SITE_RSS_URL")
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

def main():
    print("--- STARTING BOT ---")
    print(f"RSS URL: {RSS_URL}")
    print(f"Looking for tags: {WANTED_TAGS}")
    
    posted = load_posted()
    print(f"Already posted links: {len(posted)}")
    
    feed = feedparser.parse(RSS_URL)
    print(f"Total articles found in feed: {len(feed.entries)}")
    
    if len(feed.entries) == 0:
        print("❌ ERROR: No articles found! Is your RSS URL correct?")
        return

    # Let's look at the newest article
    newest = feed.entries[0]
    print(f"\nNewest article: {newest.title}")
    print(f"Tags on newest article: {tags_of(newest)}")
    print(f"Link: {newest.link}")

    for entry in reversed(feed.entries):
        if entry.link in posted:
            print(f"Skipping (already posted): {entry.title}")
            continue
            
        tags = tags_of(entry)
        matched = next((t for t in tags if not WANTED_TAGS or t in WANTED_TAGS), None)
        
        if not matched:
            print(f"Skipping (tag mismatch): {entry.title} - Tags are {tags}")
            continue
            
        print(f"✅ MATCH FOUND! Sending to Telegram: {entry.title}")
        
        # Send message
        url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
        payload = {"chat_id": CHAT_ID, "text": f"New post: {entry.title}\n{entry.link}"}
        response = requests.post(url, json=payload)
        
        print(f"Telegram response: {response.text}")
        save_posted(entry.link)
        break # Stop after one post so we don't spam

if __name__ == "__main__":
    main()
