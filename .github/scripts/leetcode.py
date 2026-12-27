"""Redraws assets/leetcode.svg from the public LeetCode profile."""
import json
import os
import re
import urllib.request

SVG = "assets/leetcode.svg"
USER = os.environ.get("LEETCODE_USER", "gokuldas06")
TEXT, MUTED, LINE, FILL, TRACK = "#EAF2FF", "#9DB4D6", "#213A61", "#3B82F6", "#14264A"
QUERY = """query($u: String!) {
  allQuestionsCount { difficulty count }
  matchedUser(username: $u) { submitStatsGlobal { acSubmissionNum { difficulty count } } }
  userContestRanking(username: $u) { attendedContestsCount topPercentage badge { name } }
  userContestRankingHistory(username: $u) { attended rating } }"""


def fetch():
    request = urllib.request.Request(
        "https://leetcode.com/graphql",
        json.dumps({"query": QUERY, "variables": {"u": USER}}).encode(),
        {
            "Content-Type": "application/json",
            "Referer": "https://leetcode.com",
            "User-Agent": "Mozilla/5.0",
        },
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        body = json.load(response)
    if body.get("errors"):
        raise SystemExit(body["errors"])
    return body["data"]


def text(x, y, value, size=16, fill=MUTED, font="s4", anchor="start"):
    return (f'<text x="{x}" y="{y}" font-family="{font},system-ui,sans-serif" '
            f'font-size="{size}" fill="{fill}" text-anchor="{anchor}">{value}</text>')


def draw(data):
    totals = {q["difficulty"]: q["count"] for q in data["allQuestionsCount"]}
    solved = {q["difficulty"]: q["count"]
              for q in data["matchedUser"]["submitStatsGlobal"]["acSubmissionNum"]}
    contest = data["userContestRanking"]
    ratings = [c["rating"] for c in data["userContestRankingHistory"] if c["attended"]]
    peak = max(ratings)
    badge = (contest["badge"] or {}).get("name") or "Unranked"

    out = []
    stats = [(badge, "Contest badge"), (f"{int(peak):,}", "Peak rating"),
             (f'{solved["All"]:,}', "Problems solved"),
             (f'Top {contest["topPercentage"]:.1f}%', "Contest ranking")]
    for i, (value, label) in enumerate(stats):
        x = 30 + i * 192
        if i:
            out.append(f'<path d="M{x - 20} 30V86" stroke="{LINE}"/>')
        out.append(text(x, 58, value, 30, "#85C1FF", "s7"))
        out.append(text(x, 83, label))
    out.append(f'<path d="M30 110H770" stroke="{LINE}"/>')

    out.append(text(30, 143, "Solved by difficulty", 16, TEXT, "s6"))
    for i, level in enumerate(("Easy", "Medium", "Hard")):
        y = 174 + i * 32
        width = 170 * solved[level] / totals[level]
        out.append(text(30, y, level, 15))
        out.append(f'<rect x="96" y="{y - 9}" width="170" height="8" rx="4" fill="{TRACK}"/>')
        out.append(f'<rect x="96" y="{y - 9}" width="{width:.1f}" height="8" rx="4" fill="{FILL}"/>')
        out.append(text(370, y, f"{solved[level]:,} / {totals[level]:,}", 15, anchor="end"))

    out.append(text(414, 143, f'Rating over {contest["attendedContestsCount"]} contests',
                    16, TEXT, "s6"))
    left, right, top, bottom = 418, 716, 178, 238
    low = min(ratings)
    points = [(left + (right - left) * i / max(len(ratings) - 1, 1),
               bottom - (bottom - top) * (r - low) / ((peak - low) or 1))
              for i, r in enumerate(ratings)]
    path = "L".join(f"{x:.1f} {y:.1f}" for x, y in points)
    out.append(f'<path d="M{path}" fill="none" stroke="{FILL}" stroke-width="2" '
               'stroke-linejoin="round" stroke-linecap="round"/>')
    at_peak = ratings.index(peak)
    marks = [(points[-1], ratings[-1], points[-1][0] + 12, points[-1][1] + 5, "start")]
    if at_peak != len(ratings) - 1:
        px, py = points[at_peak]
        marks.append((points[at_peak], peak, px, py - 10, "middle"))
    for (x, y), rating, tx, ty, anchor in marks:
        out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4.5" fill="#85C1FF" '
                   'stroke="#0A1526" stroke-width="2"/>')
        out.append(text(f"{tx:.1f}", f"{ty:.1f}", f"{int(rating):,}", 15, TEXT, anchor=anchor))
    return "".join(out)


if __name__ == "__main__":
    with open(SVG, encoding="utf-8") as f:
        svg = f.read()
    new = "<!--data-->" + draw(fetch()) + "<!--/data-->"
    svg = re.sub(r"<!--data-->.*<!--/data-->", lambda _: new, svg, flags=re.S)
    with open(SVG, "w", encoding="utf-8") as f:
        f.write(svg)
