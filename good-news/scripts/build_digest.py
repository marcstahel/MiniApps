#!/usr/bin/env python3
"""Builds today's edition from the RSS feeds in sources.json. Standard library only."""
import html, json, re, sys, urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
DIGEST = ROOT / "site" / "digest.json"
SEEN = ROOT / "data" / "seen.json"
MAX_BYTES = 5_000_000


def clean(text, limit=240):
    for _ in range(2):  # some feeds escape their HTML twice
        text = html.unescape(re.sub(r"</?[a-zA-Z][^>]*>", " ", text or ""))
    text = re.sub(r"\s+", " ", text).strip()
    text = re.sub(r"\s*(The post|Der Beitrag) .{0,400}?(appeared first on|erschien zuerst auf) .*$", "", text)
    text = re.sub(r"(?<=[.!?]) Source$", "", text)
    text = re.sub(r"\s*(\[…\]|\[\.\.\.\])\s*$", "…", text)
    if len(text) > limit:
        text = text[:limit].rsplit(" ", 1)[0].rstrip(" ,;:.–-") + "…"
    return text


def parse(xml, source):
    items = []
    for node in ET.fromstring(xml).iter("item"):
        title = clean(node.findtext("title"), 200)
        link = (node.findtext("link") or "").strip()
        try:
            date = parsedate_to_datetime(node.findtext("pubDate"))
        except (TypeError, ValueError):
            continue
        if date.tzinfo is None:
            date = date.replace(tzinfo=timezone.utc)
        if title and link.startswith("https://"):
            items.append({"title": title, "text": clean(node.findtext("description")), "link": link,
                          "source": source["name"], "lang": source["lang"], "date": date})
    return items


def pick(items, seen, config, now):
    """Newest first, and one story per source before any source gets a second."""
    oldest = now - timedelta(days=config["max_age_days"])
    skip = config["skip_title_words"]
    queues = {s["name"]: [] for s in config["sources"]}
    for item in sorted(items, key=lambda i: i["date"], reverse=True):
        if item["date"] >= oldest and item["link"] not in seen \
                and not any(word in item["title"].lower() for word in skip):
            queues[item["source"]].append(item)
    chosen = []
    while len(chosen) < config["max_items"] and any(queues.values()):
        for queue in queues.values():
            if queue and len(chosen) < config["max_items"]:
                chosen.append(queue.pop(0))
    return chosen


def fetch(url):
    request = urllib.request.Request(url, headers={
        "User-Agent": "Mozilla/5.0 (compatible; good-news-digest/1.0)",
        "Accept": "application/rss+xml, application/xml, text/xml"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read(MAX_BYTES)


def main():
    config = json.loads((ROOT / "sources.json").read_text("utf-8"))
    now = datetime.now(timezone.utc)
    today = now.astimezone(ZoneInfo("Europe/Zurich")).date().isoformat()
    if DIGEST.exists() and "--force" not in sys.argv \
            and json.loads(DIGEST.read_text("utf-8")).get("date") == today:
        print("Today's edition already exists.")
        return 0

    items = []
    for source in config["sources"]:
        try:
            found = parse(fetch(source["url"]), source)
            print(f"{source['name']}: {len(found)} items")
            items += found
        except Exception as error:  # one broken feed must not stop the edition
            print(f"::warning::{source['name']}: {error}")
    if not items:
        print("::error::No feed could be read. The previous edition stays online.")
        return 1

    seen = json.loads(SEEN.read_text("utf-8")) if SEEN.exists() else {}
    chosen = pick(items, seen, config, now)
    if not chosen:
        print("Nothing new today. The previous edition stays online.")
        return 0

    cutoff = (now - timedelta(days=60)).date().isoformat()
    seen = {link: day for link, day in seen.items() if day >= cutoff}
    seen.update({item["link"]: today for item in chosen})
    output = [{k: v for k, v in item.items() if k != "date"} for item in chosen]
    DIGEST.write_text(json.dumps({"date": today, "items": output}, ensure_ascii=False, indent=2) + "\n", "utf-8")
    SEEN.parent.mkdir(exist_ok=True)
    SEEN.write_text(json.dumps(seen, indent=2) + "\n", "utf-8")
    print(f"Edition {today}: {len(chosen)} stories")
    return 0


if __name__ == "__main__":
    sys.exit(main())
