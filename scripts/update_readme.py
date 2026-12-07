"""Draw the stats card and the pinned-repo cards as SVGs in cards/, and point both READMEs at them.

Run by .github/workflows/update-readme.yml. Showcased repos are the owner's own repos tagged with the
`showcase` topic (no forks, no archived). Cards are drawn here because the public github-readme-stats
server is down (503 DEPLOYMENT_PAUSED) and its mirrors are unreliable.
"""
import json
import os
import re
import sys
import textwrap
import urllib.request
from html import escape
from pathlib import Path

OWNER = os.environ.get("OWNER", "trhlow")
TOPIC = "showcase"
CARDS = Path("cards")
READMES = {"README.md": "en", "README.vi.md": "vi"}
BLOCK = re.compile(r"(<!-- showcase:start -->\n).*?(<!-- showcase:end -->)", re.S)
STATS = {
    "en": ("Long's GitHub Stats", "Total Stars", "Total Commits", "Public Repos", "Followers"),
    "vi": ("Thống kê GitHub của Long", "Tổng số sao", "Tổng số commit", "Repo công khai", "Người theo dõi"),
}

# tokyonight theme colours from github-readme-stats
BG, TITLE, ICON, TEXT = "#1a1b27", "#70a5fd", "#bf91f3", "#38bdae"
FONT = "'Segoe UI', Ubuntu, 'Helvetica Neue', Sans-Serif"
# shortcut: only languages likely in this account; others get grey. Add a colour when a new language shows up.
LANG_COLORS = {"Java": "#b07219", "Python": "#3572A5", "C#": "#178600", "JavaScript": "#f1e05a", "TypeScript": "#3178c6",
               "PHP": "#4F5D95", "HTML": "#e34c26", "CSS": "#563d7c", "Blade": "#f7523f", "Kotlin": "#A97BFF"}
# GitHub octicons, 16px
OCTICONS = {
    "repo": "M2 2.5A2.5 2.5 0 014.5 0h8.75a.75.75 0 01.75.75v12.5a.75.75 0 01-.75.75h-2.5a.75.75 0 110-1.5h1.75v-2h-8a1 1 0 00-.714 1.7.75.75 0 01-1.072 1.05A2.495 2.495 0 012 11.5v-9zm10.5-1V9h-8c-.356 0-.694.074-1 .208V2.5a1 1 0 011-1h8zM5 12.25v3.25a.25.25 0 00.4.2l1.45-1.087a.25.25 0 01.3 0L8.6 15.7a.25.25 0 00.4-.2v-3.25a.25.25 0 00-.25-.25h-3.5a.25.25 0 00-.25.25z",
    "star": "M8 .25a.75.75 0 01.673.418l1.882 3.815 4.21.612a.75.75 0 01.416 1.279l-3.046 2.97.719 4.192a.75.75 0 01-1.088.791L8 12.347l-3.766 1.98a.75.75 0 01-1.088-.79l.72-4.194L.818 6.374a.75.75 0 01.416-1.28l4.21-.611L7.327.668A.75.75 0 018 .25z",
    "fork": "M5 3.25a.75.75 0 11-1.5 0 .75.75 0 011.5 0zm0 2.122a2.25 2.25 0 10-1.5 0v.878A2.25 2.25 0 005.75 8.5h1.5v2.128a2.251 2.251 0 101.5 0V8.5h1.5a2.25 2.25 0 002.25-2.25v-.878a2.25 2.25 0 10-1.5 0v.878a.75.75 0 01-.75.75h-4.5A.75.75 0 015 6.25v-.878zm3.75 7.378a.75.75 0 11-1.5 0 .75.75 0 011.5 0zm3-8.75a.75.75 0 100-1.5.75.75 0 000 1.5z",
    "commit": "M10.5 7.75a2.5 2.5 0 11-5 0 2.5 2.5 0 015 0zm1.43.75a4.002 4.002 0 01-7.86 0H.75a.75.75 0 110-1.5h3.32a4.001 4.001 0 017.86 0h3.32a.75.75 0 110 1.5h-3.32z",
    "people": "M5.5 3.5a2 2 0 100 4 2 2 0 000-4zM2 5.5a3.5 3.5 0 115.898 2.549 5.507 5.507 0 013.034 4.084.75.75 0 11-1.482.235 4.001 4.001 0 00-7.9 0 .75.75 0 01-1.482-.236A5.507 5.507 0 013.102 8.05 3.49 3.49 0 012 5.5zM11 4a.75.75 0 100 1.5 1.5 1.5 0 01.666 2.844.75.75 0 00-.416.672v.352a.75.75 0 00.574.73c1.2.289 2.162 1.2 2.522 2.372a.75.75 0 101.434-.44 5.01 5.01 0 00-2.56-3.012A3 3 0 0011 4z",
}


def icon(name, x, y):
    return f'<svg x="{x}" y="{y}" width="16" height="16" viewBox="0 0 16 16" fill="{ICON}"><path d="{OCTICONS[name]}"/></svg>'


def frame(w, h, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">\n'
            f'<rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="4.5" fill="{BG}"/>\n{body}\n</svg>\n')


def pin_svg(repo):
    lines = textwrap.wrap(repo["description"] or "No description provided", 52) or [""]
    if len(lines) > 2:
        lines = [lines[0], lines[1][:51] + "…"]
    desc = "".join(f'<tspan x="25" y="{64 + 18 * i}">{escape(l)}</tspan>' for i, l in enumerate(lines))
    parts = [icon("repo", 25, 22),
             f'<text x="50" y="36" font-family="{FONT}" font-size="18" font-weight="600" fill="{TITLE}">{escape(repo["name"])}</text>',
             f'<text font-family="{FONT}" font-size="13" fill="{TEXT}">{desc}</text>']
    x = 25
    if repo["language"]:
        parts.append(f'<circle cx="{x + 6}" cy="99" r="6" fill="{LANG_COLORS.get(repo["language"], "#8b949e")}"/>'
                     f'<text x="{x + 17}" y="104" font-family="{FONT}" font-size="12" fill="{TEXT}">{escape(repo["language"])}</text>')
        x += 17 + 7 * len(repo["language"]) + 20  # approx 7px per char at 12px
    for name, n in (("star", repo["stargazers_count"]), ("fork", repo["forks_count"])):
        parts.append(icon(name, x, 91) + f'<text x="{x + 21}" y="104" font-family="{FONT}" font-size="12" fill="{TEXT}">{n}</text>')
        x += 21 + 7 * len(str(n)) + 20
    return frame(400, 120, "\n".join(parts))


def stats_svg(locale, stars, commits, repos, followers):
    title, *labels = STATS[locale]
    rows = zip(("star", "commit", "repo", "people"), labels, (stars, commits, repos, followers))
    parts = [f'<text x="25" y="35" font-family="{FONT}" font-size="18" font-weight="600" fill="{TITLE}">{escape(title)}</text>']
    for i, (ic, label, value) in enumerate(rows):
        y = 70 + 25 * i
        parts.append(icon(ic, 25, y - 13) +
                     f'<text x="50" y="{y}" font-family="{FONT}" font-size="14" font-weight="600" fill="{TEXT}">{escape(label)}:</text>'
                     f'<text x="375" y="{y}" text-anchor="end" font-family="{FONT}" font-size="14" font-weight="700" fill="{TEXT}">{value}</text>')
    return frame(400, 165, "\n".join(parts))


def showcase(repos):
    picked = [r for r in repos if TOPIC in r.get("topics", []) and not r["fork"] and not r["archived"] and r["name"] != OWNER]
    return sorted(picked, key=lambda r: r["pushed_at"], reverse=True)


def cards(names):
    card = '<a href="https://github.com/{o}/{n}">\n  <img align="center" src="cards/{n}.svg" alt="{n}" />\n</a>'
    rows = [names[i:i + 2] for i in range(0, len(names), 2)]  # two cards per row
    return "\n\n".join("\n".join(card.format(o=OWNER, n=n) for n in row) for row in rows) + "\n"


def get(path):
    req = urllib.request.Request(f"https://api.github.com/{path}", headers={"Accept": "application/vnd.github+json"})
    if os.environ.get("GITHUB_TOKEN"):
        req.add_header("Authorization", f"Bearer {os.environ['GITHUB_TOKEN']}")
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)


def write(path, text):
    Path(path).write_text(text, encoding="utf-8", newline="\n")


def main():
    repos = get(f"users/{OWNER}/repos?per_page=100&type=owner")
    own = [r for r in repos if not r["fork"]]
    numbers = (sum(r["stargazers_count"] for r in own), get(f"search/commits?q=author:{OWNER}&per_page=1")["total_count"],
               len(own), get(f"users/{OWNER}")["followers"])
    CARDS.mkdir(exist_ok=True)
    for locale in STATS:
        write(CARDS / ("stats.svg" if locale == "en" else f"stats.{locale}.svg"), stats_svg(locale, *numbers))

    picked = showcase(repos)
    if not picked:
        # an empty list is far more likely a missing tag or an API hiccup than intent; keep what is there
        print(f"no repo has the '{TOPIC}' topic; showcase left unchanged")
        return
    names = [r["name"] for r in picked]
    for r in picked:
        write(CARDS / f"{r['name']}.svg", pin_svg(r))
    for old in CARDS.glob("*.svg"):
        if not old.name.startswith("stats") and old.stem not in names:
            old.unlink()
    for path in READMES:
        text = open(path, encoding="utf-8").read()
        assert BLOCK.search(text), f"{path} is missing the showcase markers"
        new = BLOCK.sub(lambda m: m.group(1) + cards(names) + m.group(2), text)
        if new != text:
            write(path, new)
    print("stats:", numbers, "| showcase:", ", ".join(names))


if __name__ == "__main__":
    if sys.argv[1:] == ["--self-test"]:
        import xml.etree.ElementTree as ET
        repo = lambda n, d, **k: {"name": n, "pushed_at": d, "fork": False, "archived": False, "topics": [TOPIC], **k}
        got = [r["name"] for r in showcase([repo("a", "2026-01-01"), repo("b", "2026-03-01"), repo("fork", "2026-05-01", fork=True),
               repo("old", "2026-05-01", archived=True), repo("plain", "2026-05-01", topics=[]), repo(OWNER, "2026-05-01")])]
        assert got == ["b", "a"], got
        out = cards(["a", "b", "c"])
        assert out.count("<a ") == 3 and out.count("\n\n") == 1 and 'src="cards/c.svg"' in out, out
        svg = pin_svg(repo("x<&>", "", description="<b>&" * 40, language="Rust", stargazers_count=3, forks_count=0))
        ET.fromstring(svg)  # escaped and well-formed
        assert svg.count("<tspan") == 2 and "…" in svg and "#8b949e" in svg, svg
        assert "No description provided" in pin_svg(repo("y", "", description=None, language=None, stargazers_count=0, forks_count=0))
        ET.fromstring(stats_svg("vi", 1, 2, 3, 4))
        print("self-test ok")
    else:
        main()
