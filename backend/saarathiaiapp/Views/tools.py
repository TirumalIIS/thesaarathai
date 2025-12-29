import feedparser
import urllib.parse
from langchain_classic.tools import tool

GOOGLE_NEWS_BASE = "https://news.google.com/rss/search?q="


@tool
def fetch_dynamic_news(
    interests: list,
    hobbies: list,
    goals: list,
    occupation: str,
    location: str
) -> dict:
    """
    Fetch news from Google News RSS and return STRICT schema:
    {
        "top_news": [
            {
                "date": "",
                "category": "",
                "summary": "",
                "url": ""
            }
        ]
    }
    """

    # ✅ ONLY meaningful categories (avoid junk queries)
    categories = []
    categories.extend(interests or [])
    if occupation:
        categories.append(occupation)
    if location:
        categories.append(location)

    top_news = []
    seen_urls = set()

    for cat in categories:
        query = urllib.parse.quote(cat)
        url = GOOGLE_NEWS_BASE + query
        feed = feedparser.parse(url)

        for entry in feed.entries[:5]:
            link = entry.get("link")
            if not link or link in seen_urls:
                continue

            seen_urls.add(link)

            top_news.append({
                "date": entry.get("published", ""),
                "category": cat,
                "summary": entry.get("title", "").strip(),
                "url": link
            })

    # ✅ SAFETY FALLBACK (never return empty)
    if not top_news:
        top_news.append({
            "date": "",
            "category": "General",
            "summary": "Top headlines from Google News",
            "url": "https://news.google.com"
        })

    return {"top_news": top_news}
