"""Redraws assets/contributions.svg from the GitHub contribution calendar."""
import datetime as dt
import json
import os
import re
import urllib.request

SVG = "assets/contributions.svg"
COLORS = {
    "NONE": "#14264A",
    "FIRST_QUARTILE": "#1F4F9E",
    "SECOND_QUARTILE": "#3B82F6",
    "THIRD_QUARTILE": "#85C1FF",
    "FOURTH_QUARTILE": "#D6EAFF",
}
QUERY = """query($login: String!) { user(login: $login) { contributionsCollection {
  contributionCalendar { totalContributions
    weeks { contributionDays { date weekday contributionCount contributionLevel } } } } } }"""


def fetch():
    variables = {"login": os.environ["GH_LOGIN"]}
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        json.dumps({"query": QUERY, "variables": variables}).encode(),
        {
            "Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}",
            "User-Agent": "contribution-graph",
        },
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        body = json.load(response)
    if body.get("errors"):
        raise SystemExit(body["errors"])
    return body["data"]["user"]["contributionsCollection"]["contributionCalendar"]


def text(x, y, value, size=16, fill="#9DB4D6", font="s4", anchor="start"):
    return (f'<text x="{x}" y="{y}" font-family="{font},system-ui,sans-serif" '
            f'font-size="{size}" fill="{fill}" text-anchor="{anchor}">{value}</text>')


def draw(calendar):
    out, month, label_x = [], None, -99
    weeks = calendar["weeks"][-53:]
    for w, week in enumerate(weeks):
        x = 30 + w * 14
        first = dt.date.fromisoformat(week["contributionDays"][0]["date"])
        if first.month != month:
            month = first.month
            if x - label_x >= 42 and x < 745:
                out.append(text(x, 38, first.strftime("%b"), 14))
                label_x = x
        for day in week["contributionDays"]:
            out.append(f'<rect class="g" style="animation-delay:{w * .07:.2f}s" x="{x}" '
                       f'y="{52 + day["weekday"] * 14}" width="11" height="11" rx="2.5" '
                       f'fill="{COLORS[day["contributionLevel"]]}"/>')
    longest = run = 0
    for week in weeks:
        for day in week["contributionDays"]:
            run = run + 1 if day["contributionCount"] else 0
            longest = max(longest, run)
    total = calendar["totalContributions"]
    plural = "" if longest == 1 else "s"
    out.append(text(30, 180, f"{total:,} contributions in the last year", 16, "#EAF2FF", "s6"))
    out.append(text(769, 180, f"Longest streak: {longest} day{plural}", anchor="end"))
    return "".join(out)


if __name__ == "__main__":
    with open(SVG, encoding="utf-8") as f:
        svg = f.read()
    new = "<!--data-->" + draw(fetch()) + "<!--/data-->"
    svg = re.sub(r"<!--data-->.*<!--/data-->", lambda _: new, svg, flags=re.S)
    with open(SVG, "w", encoding="utf-8") as f:
        f.write(svg)
