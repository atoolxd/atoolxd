"""Scrape atoolxd's public contribution calendar into data/contributions.json.

Uses the same HTML fragment the profile page loads. No token needed: the profile
has "private contributions" switched on, so private work is counted here too.
Run daily by .github/workflows/update-cards.yml.
"""
import datetime
import json
import os
import re
import sys

import requests
from bs4 import BeautifulSoup

USER = "atoolxd"
URL = f"https://github.com/users/{USER}/contributions"
NEPAL = datetime.timezone(datetime.timedelta(hours=5, minutes=45))  # cron runs 00:15 NPT; UTC date would be yesterday
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "contributions.json")


def parse_days(html):
    soup = BeautifulSoup(html, "html.parser")
    tips = {t.get("for"): t.get_text(strip=True) for t in soup.find_all("tool-tip")}
    days = []
    for td in soup.select("td.ContributionCalendar-day[data-date]"):
        m = re.match(r"([\d,]+) contribution", tips.get(td.get("id"), ""))
        days.append({
            "date": td["data-date"],
            "count": int(m.group(1).replace(",", "")) if m else 0,
            "level": int(td.get("data-level") or 0),
        })
    return sorted(days, key=lambda d: d["date"])


def compute_stats(days):
    counts = [d["count"] for d in days]

    i = len(counts) - 1
    if i >= 0 and counts[i] == 0:
        i -= 1  # today isn't over yet, so a zero today doesn't break the streak
    current = 0
    while i >= 0 and counts[i] > 0:
        current += 1
        i -= 1

    longest = run = 0
    for c in counts:
        run = run + 1 if c > 0 else 0
        longest = max(longest, run)

    best = max(days, key=lambda d: d["count"], default=None)
    busiest = {"date": best["date"], "count": best["count"]} if best and best["count"] > 0 else {"date": None, "count": 0}
    return {"total": sum(counts), "current_streak": current, "longest_streak": longest, "busiest": busiest}


def main(out_path=OUT):
    resp = requests.get(URL, headers={"User-Agent": "profile-cards/1.0"}, timeout=30)
    resp.raise_for_status()
    days = parse_days(resp.text)
    if not days:
        print("no calendar cells found; GitHub markup may have changed. Keeping old data.", file=sys.stderr)
        return 1
    data = {"user": USER, "updated": datetime.datetime.now(NEPAL).date().isoformat(),
            **compute_stats(days), "days": days}
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    tmp = out_path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=1)
    os.replace(tmp, out_path)  # atomic: a crash mid-write never leaves a half file
    print(f"{len(days)} days, total {data['total']}, streak {data['current_streak']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
