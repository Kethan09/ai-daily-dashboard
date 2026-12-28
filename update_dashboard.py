import json
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

FEEDS = [
    ("TechCrunch AI", "https://techcrunch.com/category/artificial-intelligence/feed/"),
    ("The Verge AI", "https://www.theverge.com/rss/ai-artificial-intelligence/index.xml"),
    ("Hugging Face Blog", "https://huggingface.co/blog/feed.xml"),
    ("OpenAI News", "https://openai.com/news/rss.xml"),
]

ATOM_NS = "{http://www.w3.org/2005/Atom}"


def parse_date(date_str):
    if not date_str:
        return datetime.min.replace(tzinfo=timezone.utc), ""
    date_str = date_str.strip()
    try:
        dt = parsedate_to_datetime(date_str)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc), dt.strftime("%Y-%m-%d %H:%M UTC")
    except Exception:
        pass
    try:
        dt = datetime.fromisoformat(date_str.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc), dt.strftime("%Y-%m-%d %H:%M UTC")
    except Exception:
        return datetime.min.replace(tzinfo=timezone.utc), date_str


def fetch_feed(source, url):
    items = []
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "AI-Daily-Dashboard/1.0 (+https://github.com/Kethan09/ai-daily-dashboard)"},
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        xml_data = resp.read()
    root = ET.fromstring(xml_data)

    # RSS 2.0 <item>
    for item in root.findall(".//item"):
        title = (item.findtext("title") or "").strip()
        link = (item.findtext("link") or "").strip()
        pub_raw = item.findtext("pubDate") or item.findtext("dc:date") or ""
        dt, pub_fmt = parse_date(pub_raw)
        if title and link:
            items.append({"title": title, "link": link, "source": source, "published": pub_fmt, "_dt": dt})

    # Atom <entry>
    for entry in root.findall(f".//{ATOM_NS}entry"):
        title = (entry.findtext(f"{ATOM_NS}title") or "").strip()
        link_el = entry.find(f"{ATOM_NS}link[@rel='alternate']") or entry.find(f"{ATOM_NS}link")
        link = (link_el.attrib.get("href", "") if link_el is not None else "").strip()
        pub_raw = entry.findtext(f"{ATOM_NS}published") or entry.findtext(f"{ATOM_NS}updated") or ""
        dt, pub_fmt = parse_date(pub_raw)
        if title and link:
            items.append({"title": title, "link": link, "source": source, "published": pub_fmt, "_dt": dt})

    return items


def main():
    all_items = []
    for source, url in FEEDS:
        try:
            all_items.extend(fetch_feed(source, url))
        except Exception as exc:
            print(f"Warning: failed to fetch {source} ({url}): {exc}")

    all_items.sort(key=lambda x: x["_dt"], reverse=True)
    top_items = [
        {
            "title": item["title"],
            "link": item["link"],
            "source": item["source"],
            "published": item["published"],
        }
        for item in all_items[:20]
    ]

    payload = {
        "updated_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "items": top_items,
    }
    with open("data.json", "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)
    print(f"Saved {len(top_items)} items to data.json")


if __name__ == "__main__":
    main()
