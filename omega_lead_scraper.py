#!/usr/bin/env python3

import requests
from bs4 import BeautifulSoup
import time
import urllib.parse

HEADERS = {
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) Chrome/120 Safari/537.36"
}

SEARCH_TARGETS = {
    "hvac": "hvac companies nevada",
    "roofing": "roofing companies nevada",
    "medspa": "medspa las vegas",
    "lawyers": "personal injury lawyers nevada",
    "auto": "auto body shops nevada"
}


def google_search(query):
    """Light HTML scrape (no API dependency)"""
    try:
        url = "https://www.google.com/search?q=" + urllib.parse.quote(query)
        r = requests.get(url, headers=HEADERS, timeout=10)

        soup = BeautifulSoup(r.text, "html.parser")

        results = []

        for block in soup.select("div.tF2Cxc"):
            title = block.select_one("h3")
            link = block.select_one("a")

            if not title or not link:
                continue

            results.append({
                "name": title.text.strip(),
                "url": link.get("href", ""),
            })

        return results

    except Exception:
        return []


def normalize(category, raw):
    leads = []
    for r in raw:
        if not r.get("name") or not r.get("url"):
            continue

        leads.append({
            "industry": category,
            "business_name": r["name"],
            "website": r["url"],
            "score": 5,
            "intent": "cold_discovery"
        })

    return leads


def run_scraper():
    all_leads = []

    for industry, query in SEARCH_TARGETS.items():
        raw = google_search(query)
        leads = normalize(industry, raw)
        all_leads.extend(leads)
        time.sleep(2)

    return all_leads


if __name__ == "__main__":
    print(run_scraper())
