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
cell, gap, left, top = 13, 4, 8, 8
step = cell + gap
width = left * 2 + len(weeks) * step - gap
height = top * 2 + 7 * step - gap
palette = ["#EBEDF0", "#9BE9A8", "#40C463", "#30A14E", "#216E39"]

svg = [
    f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="GitHub contribution calendar for {USERNAME}">',
    '<rect width="100%" height="100%" fill="#FFFFFF"/>'
]

for week_index, week in enumerate(weeks):
    for day in week["contributionDays"]:
        date = datetime.strptime(day["date"], "%Y-%m-%d").date()
        weekday = (date.weekday() + 1) % 7
        count = day["contributionCount"]
        level = 0 if count == 0 else 1 if count < 3 else 2 if count < 6 else 3 if count < 10 else 4
        x = left + week_index * step
        y = top + weekday * step
            title = f"{count} contribution{'s' if count != 1 else ''} on {day['date']}"
        svg.append(
            f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="3" fill="{palette[level]}"><title>{escape(title)}</title></rect>'
        )

svg.append("</svg>")
os.makedirs("assets", exist_ok=True)
with open("assets/contribution-graph.svg", "w", encoding="utf-8") as file:
    file.write("\n".join(svg))
