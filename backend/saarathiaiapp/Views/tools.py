import feedparser
import urllib.parse
from langchain_classic.tools import tool

GOOGLE_NEWS_BASE = "https://news.google.com/rss/search?q="

@tool
def fetch_dynamic_news(interests: list, hobbies: list, goals: list, occupation: str, location: str) -> list:
    """
    Fetches news dynamically for categories extracted from user info.
    """

    categories = []
    categories.extend(interests or [])
    categories.extend(hobbies or [])
    categories.extend(goals or [])
    if occupation:
        categories.append(occupation)
    if location:
        categories.append(location)

    all_articles = []

    for cat in categories:
        encoded_cat = urllib.parse.quote(cat)
        url = GOOGLE_NEWS_BASE + encoded_cat
        feed = feedparser.parse(url)
        articles = feed.entries[:5]

        for art in articles:
            all_articles.append({
                "title": art.title,
                "url": art.link,
                "published": getattr(art, "published", ""),
                "category": cat
            })

    return all_articles
