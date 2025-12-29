import requests
print(requests.get("https://news.google.com/rss").text[:200])
