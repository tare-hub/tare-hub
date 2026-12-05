import json
import os
import urllib.request
from datetime import datetime, timedelta, timezone
from xml.sax.saxutils import escape

USERNAME = "tare-hub"
TOKEN = os.environ["GITHUB_TOKEN"]
END = datetime.now(timezone.utc).date()
START = END - timedelta(days=365)

query = """
query($login: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $login) {
    contributionsCollection(from: $from, to: $to) {
      contributionCalendar {
        weeks {
          contributionDays {
            contributionCount
            date
          }
        }
      }
    }
  }
}
"""
payload = json.dumps({
    "query": query,
    "variables": {
        "login": USERNAME,
        "from": START.isoformat() + "T00:00:00Z",
        "to": END.isoformat() + "T23:59:59Z"
    }
}).encode()

request = urllib.request.Request(
    "https://api.github.com/graphql",
    data=payload,
    headers={
        "Authorization": f"Bearer {TOKEN}",
        "Content-Type": "application/json",
        "User-Agent": "tare-hub-profile-graph"
    }
)
with urllib.request.urlopen(request) as response:
    result = json.load(response)

if "errors" in result:
    raise RuntimeError(json.dumps(result["errors"]))

weeks = result["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
days = [day for week in weeks for day in week["contributionDays"]]

cell = 13
gap = 4
step = cell + gap
left = 8
top = 8
width = left * 2 + max(1, len(weeks)) * step - gap
height = top * 2 + 7 * step - gap
palette = ["#202124", "#4A101B", "#7A1428", "#B51F3B", "#F0445E"]

svg = [
    f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="GitHub contribution calendar for {USERNAME}">',
    '<rect width="100%" height="100%" rx="8" fill="#0D0D0D"/>'
]

for index, day in enumerate(days):
    date = datetime.strptime(day["date"], "%Y-%m-%d").date()
    week_index = (date - START).days // 7
    weekday = date.weekday()
    count = day["contributionCount"]
    level = 0 if count == 0 else 1 if count < 3 else 2 if count < 6 else 3 if count < 10 else 4
    x = left + week_index * step
    y = top + weekday * step
    title = f'{day["date"]}: {count} contributions'
    svg.append(
        f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="3" '
        f'fill="{palette[level]}"><title>{escape(title)}</title></rect>'
    )

svg.append("</svg>")
os.makedirs("assets", exist_ok=True)
with open("assets/contribution-graph.svg", "w", encoding="utf-8") as file:
    file.write("\n".join(svg))
