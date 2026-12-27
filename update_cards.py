#!/usr/bin/env python3
"""Draw the SVG cards for the profile README from public GitHub data.

Needs a token in GITHUB_TOKEN. The default token of GitHub Actions is enough.
Uses only the standard library.
"""

import base64
import datetime
import json
import os
import pathlib
import re
import urllib.request
from xml.sax.saxutils import escape

USER = os.environ.get("PROFILE_USER", "e14carey")
OUTPUT = pathlib.Path(__file__).parent / "cards"
WIDTH = 480
WEEKS = 26
# These colors are readable on both the light and the dark theme of GitHub.
BLUE, GRAY = "#2f81f7", "#7d8590"
LEVELS = {
    "NONE": "#8b949e",
    "FIRST_QUARTILE": "#9be9a8",
    "SECOND_QUARTILE": "#40c463",
    "THIRD_QUARTILE": "#30a14e",
    "FOURTH_QUARTILE": "#216e39",
}
# Octicons by GitHub, MIT license
ICONS = {
    "repo": "M2 2.5A2.5 2.5 0 0 1 4.5 0h8.75a.75.75 0 0 1 .75.75v12.5a.75.75 0 0 1-.75.75h-2.5a.75.75 0 0 1 0-1.5h1.75v-2h-8a1 1 0 0 0-.714 1.7.75.75 0 1 1-1.072 1.05A2.495 2.495 0 0 1 2 11.5Zm10.5-1h-8a1 1 0 0 0-1 1v6.708A2.486 2.486 0 0 1 4.5 9h8ZM5 12.25a.25.25 0 0 1 .25-.25h3.5a.25.25 0 0 1 .25.25v3.25a.25.25 0 0 1-.4.2l-1.45-1.087a.249.249 0 0 0-.3 0L5.4 15.7a.25.25 0 0 1-.4-.2Z",
    "star": "M8 .25a.75.75 0 0 1 .673.418l1.882 3.815 4.21.612a.75.75 0 0 1 .416 1.279l-3.046 2.97.719 4.192a.751.751 0 0 1-1.088.791L8 12.347l-3.766 1.98a.75.75 0 0 1-1.088-.79l.72-4.194L.818 6.374a.75.75 0 0 1 .416-1.28l4.21-.611L7.327.668A.75.75 0 0 1 8 .25Zm0 2.445L6.615 5.5a.75.75 0 0 1-.564.41l-3.097.45 2.24 2.184a.75.75 0 0 1 .216.664l-.528 3.084 2.769-1.456a.75.75 0 0 1 .698 0l2.77 1.456-.53-3.084a.75.75 0 0 1 .216-.664l2.24-2.183-3.096-.45a.75.75 0 0 1-.564-.41L8 2.694Z",
    "people": "M2 5.5a3.5 3.5 0 1 1 5.898 2.549 5.508 5.508 0 0 1 3.034 4.084.75.75 0 1 1-1.482.235 4 4 0 0 0-7.9 0 .75.75 0 0 1-1.482-.236A5.507 5.507 0 0 1 3.102 8.05 3.493 3.493 0 0 1 2 5.5ZM11 4a3.001 3.001 0 0 1 2.22 5.018 5.01 5.01 0 0 1 2.56 3.012.749.749 0 0 1-.885.954.752.752 0 0 1-.549-.514 3.507 3.507 0 0 0-2.522-2.372.75.75 0 0 1-.574-.73v-.352a.75.75 0 0 1 .416-.672A1.5 1.5 0 0 0 11 5.5.75.75 0 0 1 11 4Zm-5.5-.5a2 2 0 1 0-.001 3.999A2 2 0 0 0 5.5 3.5Z",
    "git-commit": "M11.93 8.5a4.002 4.002 0 0 1-7.86 0H.75a.75.75 0 0 1 0-1.5h3.32a4.002 4.002 0 0 1 7.86 0h3.32a.75.75 0 0 1 0 1.5Zm-1.43-.75a2.5 2.5 0 1 0-5 0 2.5 2.5 0 0 0 5 0Z",
    "git-pull-request": "M1.5 3.25a2.25 2.25 0 1 1 3 2.122v5.256a2.251 2.251 0 1 1-1.5 0V5.372A2.25 2.25 0 0 1 1.5 3.25Zm5.677-.177L9.573.677A.25.25 0 0 1 10 .854V2.5h1A2.5 2.5 0 0 1 13.5 5v5.628a2.251 2.251 0 1 1-1.5 0V5a1 1 0 0 0-1-1h-1v1.646a.25.25 0 0 1-.427.177L7.177 3.427a.25.25 0 0 1 0-.354ZM3.75 2.5a.75.75 0 1 0 0 1.5.75.75 0 0 0 0-1.5Zm0 9.5a.75.75 0 1 0 0 1.5.75.75 0 0 0 0-1.5Zm8.25.75a.75.75 0 1 0 1.5 0 .75.75 0 0 0-1.5 0Z",
    "issue-opened": "M8 9.5a1.5 1.5 0 1 0 0-3 1.5 1.5 0 0 0 0 3Z M8 0a8 8 0 1 1 0 16A8 8 0 0 1 8 0ZM1.5 8a6.5 6.5 0 1 0 13 0 6.5 6.5 0 0 0-13 0Z",
    "repo-forked": "M5 5.372v.878c0 .414.336.75.75.75h4.5a.75.75 0 0 0 .75-.75v-.878a2.25 2.25 0 1 1 1.5 0v.878a2.25 2.25 0 0 1-2.25 2.25h-1.5v2.128a2.251 2.251 0 1 1-1.5 0V8.5h-1.5A2.25 2.25 0 0 1 3.5 6.25v-.878a2.25 2.25 0 1 1 1.5 0ZM5 3.25a.75.75 0 1 0-1.5 0 .75.75 0 0 0 1.5 0Zm6.75.75a.75.75 0 1 0 0-1.5.75.75 0 0 0 0 1.5Zm-3 8.75a.75.75 0 1 0-1.5 0 .75.75 0 0 0 1.5 0Z",
    "calendar": "M4.75 0a.75.75 0 0 1 .75.75V2h5V.75a.75.75 0 0 1 1.5 0V2h1.25c.966 0 1.75.784 1.75 1.75v10.5A1.75 1.75 0 0 1 13.25 16H2.75A1.75 1.75 0 0 1 1 14.25V3.75C1 2.784 1.784 2 2.75 2H4V.75A.75.75 0 0 1 4.75 0ZM2.5 7.5v6.75c0 .138.112.25.25.25h10.5a.25.25 0 0 0 .25-.25V7.5Zm10.75-4H2.75a.25.25 0 0 0-.25.25V6h11V3.75a.25.25 0 0 0-.25-.25Z",
    "code": "m11.28 3.22 4.25 4.25a.75.75 0 0 1 0 1.06l-4.25 4.25a.749.749 0 0 1-1.275-.326.749.749 0 0 1 .215-.734L13.94 8l-3.72-3.72a.749.749 0 0 1 .326-1.275.749.749 0 0 1 .734.215Zm-6.56 0a.751.751 0 0 1 1.042.018.751.751 0 0 1 .018 1.042L2.06 8l3.72 3.72a.749.749 0 0 1-.326 1.275.749.749 0 0 1-.734-.215L.47 8.53a.75.75 0 0 1 0-1.06Z",
    "clock": "M8 0a8 8 0 1 1 0 16A8 8 0 0 1 8 0ZM1.5 8a6.5 6.5 0 1 0 13 0 6.5 6.5 0 0 0-13 0Zm7-3.25v2.992l2.028.812a.75.75 0 0 1-.557 1.392l-2.5-1A.751.751 0 0 1 7 8.25v-3.5a.75.75 0 0 1 1.5 0Z",
    "eye": "M8 2c1.981 0 3.671.992 4.933 2.078 1.27 1.091 2.187 2.345 2.637 3.023a1.62 1.62 0 0 1 0 1.798c-.45.678-1.367 1.932-2.637 3.023C11.67 13.008 9.981 14 8 14c-1.981 0-3.671-.992-4.933-2.078C1.797 10.83.88 9.576.43 8.898a1.62 1.62 0 0 1 0-1.798c.45-.677 1.367-1.931 2.637-3.022C4.33 2.992 6.019 2 8 2ZM1.679 7.932a.12.12 0 0 0 0 .136c.411.622 1.241 1.75 2.366 2.717C5.176 11.758 6.527 12.5 8 12.5c1.473 0 2.825-.742 3.955-1.715 1.124-.967 1.954-2.096 2.366-2.717a.12.12 0 0 0 0-.136c-.412-.621-1.242-1.75-2.366-2.717C10.824 4.242 9.473 3.5 8 3.5c-1.473 0-2.825.742-3.955 1.715-1.124.967-1.954 2.096-2.366 2.717ZM8 10a2 2 0 1 1-.001-3.999A2 2 0 0 1 8 10Z",
}
QUERY = """
query($login: String!) {
  user(login: $login) {
    login name createdAt avatarUrl(size: 80)
    followers { totalCount }
    following { totalCount }
    starredRepositories { totalCount }
    issues { totalCount }
    pullRequests { totalCount }
    repositories(first: 100, ownerAffiliations: OWNER, privacy: PUBLIC, isFork: false) {
      totalCount
      nodes {
        stargazerCount forkCount
        watchers { totalCount }
        languages(first: 20, orderBy: {field: SIZE, direction: DESC}) {
          edges { size node { name color } }
        }
      }
    }
    contributionsCollection {
      totalCommitContributions totalPullRequestReviewContributions
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date weekday contributionCount contributionLevel } }
      }
    }
  }
}
"""


def fetch_user():
    body = json.dumps({"query": QUERY, "variables": {"login": USER}}).encode()
    headers = {"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}"}
    request = urllib.request.Request("https://api.github.com/graphql", body, headers)
    with urllib.request.urlopen(request, timeout=30) as response:
        result = json.load(response)
    if result.get("errors"):
        raise SystemExit(f"error: {result['errors']}")
    return result["data"]["user"]


def plural(count, noun):
    word = noun if count == 1 else noun[:-1] + "ies" if noun.endswith("y") else noun + "s"
    return f"{count:,} {word}"


def icon(name, x, y, color=GRAY):
    return f'<path transform="translate({x} {y})" fill="{color}" d="{ICONS[name]}"/>'


def text(x, y, content, size=14, color=GRAY, extra=""):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" {extra}>{escape(content)}</text>'


def heading(name, title, x=16, y=16):
    return icon(name, x, y, BLUE) + text(x + 24, y + 13, title, 16, BLUE)


def rows(items, x, y=44):
    """Draw one line per item, without those that are still zero."""
    items = [item for item in items if not re.search(r"(^|by )0 ", item[1])]
    return "".join(
        icon(name, x, y + i * 24) + text(x + 24, y + 12 + i * 24, label)
        for i, (name, label) in enumerate(items)
    )


def save(name, title, height, content):
    OUTPUT.mkdir(exist_ok=True)
    (OUTPUT / f"{name}.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{height}" '
        f'viewBox="0 0 {WIDTH} {height}" role="img" '
        'font-family="-apple-system,BlinkMacSystemFont,Segoe UI,Helvetica,Arial,sans-serif">'
        f"<title>{escape(title)}</title>{content}</svg>\n"
    )


def draw_header(user):
    with urllib.request.urlopen(user["avatarUrl"], timeout=30) as response:
        kind = response.headers.get_content_type()
        avatar = base64.b64encode(response.read()).decode()
    joined = datetime.date.fromisoformat(user["createdAt"][:10])
    content = (
        '<clipPath id="round"><circle cx="40" cy="40" r="24"/></clipPath>'
        f'<image x="16" y="16" width="48" height="48" clip-path="url(#round)" '
        f'href="data:{kind};base64,{avatar}"/>'
        + text(80, 47, user["name"] or user["login"], 22, BLUE)
        + rows(
            [
                ("clock", f"Joined GitHub {joined:%B %Y}"),
                ("people", f"Followed by {plural(user['followers']['totalCount'], 'user')}"),
            ],
            16,
            84,
        )
        # The last two weeks, as on the profile page
        + "".join(
            f'<rect x="{248 + i * 15}" y="86" width="11" height="11" rx="2" '
            f'fill="{LEVELS[day["contributionLevel"]]}" '
            f'fill-opacity="{0.25 if day["contributionLevel"] == "NONE" else 1}"/>'
            for i, day in enumerate(all_days(user)[-14:])
        )
        + text(248, 120, "Last two weeks")
    )
    save("header", f"{USER} on GitHub", 140, content)


def all_days(user):
    weeks = user["contributionsCollection"]["contributionCalendar"]["weeks"]
    return [day for week in weeks for day in week["contributionDays"]]


def draw_activity(user):
    repos = user["repositories"]
    year = user["contributionsCollection"]
    total = lambda count: sum(count(repo) for repo in repos["nodes"])
    activity = [
        ("git-commit", plural(year["totalCommitContributions"], "commit") + " this year"),
        ("git-pull-request", plural(user["pullRequests"]["totalCount"], "pull request") + " opened"),
        ("issue-opened", plural(user["issues"]["totalCount"], "issue") + " opened"),
        ("eye", plural(year["totalPullRequestReviewContributions"], "review") + " this year"),
    ]
    repositories = [
        ("repo", plural(repos["totalCount"], "public repository")),
        ("star", plural(total(lambda r: r["stargazerCount"]), "star")),
        ("repo-forked", plural(total(lambda r: r["forkCount"]), "fork")),
        ("eye", plural(total(lambda r: r["watchers"]["totalCount"]), "watcher")),
    ]
    content = heading("git-commit", "Activity") + rows(activity, 16)
    content += heading("repo", "Repositories", 248) + rows(repositories, 248)
    save("activity", "Activity and repositories", 140, content)


def draw_calendar(user):
    """Draw each day as a block, seen from above at an angle. Busier days are taller."""
    calendar = user["contributionsCollection"]["contributionCalendar"]
    weeks = calendar["weeks"][-WEEKS:]
    busiest = max((d["contributionCount"] for w in weeks for d in w["contributionDays"]), default=0)
    dx, dy, tallest = 13.4, 6.7, 60
    left, top = 7 * dx + 16, 100
    shapes = []
    for w, week in enumerate(weeks):
        for day in week["contributionDays"]:
            d, count = day["weekday"], day["contributionCount"]
            height = 2 + (tallest - 2) * count / busiest if count else 2
            x, y = left + (w - d) * dx, top + (w + d) * dy - height
            faces = [
                (f"M{x:.1f},{y:.1f}l{dx},{dy}l{-dx},{dy}l{-dx},{-dy}z", 1),
                (f"M{x - dx:.1f},{y + dy:.1f}l{dx},{dy}v{height:.1f}l{-dx},{-dy}z", 0.8),
                (f"M{x + dx:.1f},{y + dy:.1f}l{-dx},{dy}v{height:.1f}l{dx},{-dy}z", 0.6),
            ]
            faded = 0.3 if day["contributionLevel"] == "NONE" else 1
            shapes += [
                f'<path fill="{LEVELS[day["contributionLevel"]]}" fill-opacity="{shade * faded:.2f}" d="{path}"/>'
                for path, shade in faces
            ]
    height = round(top + (len(weeks) + 7) * dy + 20)
    summary = [
        f"{plural(calendar['totalContributions'], 'contribution')} this year",
        f"Busiest day: {busiest:,}",
    ]
    content = heading("calendar", "Contributions calendar") + "".join(shapes)
    content += "".join(
        text(WIDTH - 16, 60 + i * 20, line, extra='text-anchor="end"') for i, line in enumerate(summary)
    )
    save("calendar", "Contributions in the last half year", height, content)
    return height


def draw_languages(user, height):
    sizes, colors = {}, {}
    for repo in user["repositories"]["nodes"]:
        for edge in repo["languages"]["edges"]:
            name = edge["node"]["name"]
            sizes[name] = sizes.get(name, 0) + edge["size"]
            colors[name] = edge["node"]["color"] or GRAY
    total = sum(sizes.values()) or 1
    top = sorted(sizes.items(), key=lambda item: -item[1])[:8]
    x, bar, legend = 16.0, "", ""
    width = WIDTH - 32
    shown = sum(size for _, size in top) or 1
    for i, (name, size) in enumerate(top):
        part = width * size / shown
        bar += f'<rect x="{x:.2f}" y="48" width="{part:.2f}" height="10" fill="{colors[name]}"/>'
        x += part
        y = 92 + i * 24
        legend += f'<circle cx="24" cy="{y - 5}" r="6" fill="{colors[name]}"/>' + text(40, y, name)
        legend += text(WIDTH - 16, y, f"{100 * size / total:.1f}%", extra='text-anchor="end"')
    content = (
        heading("code", "Languages in public repositories")
        + f'<clipPath id="bar"><rect x="16" y="48" width="{width}" height="10" rx="5"/></clipPath>'
        + f'<g clip-path="url(#bar)">{bar}</g>{legend}'
    )
    save("languages", "Languages in public repositories", height, content)


def main():
    user = fetch_user()
    draw_header(user)
    draw_activity(user)
    draw_languages(user, draw_calendar(user))


if __name__ == "__main__":
    main()
