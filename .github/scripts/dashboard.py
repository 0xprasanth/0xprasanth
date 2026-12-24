"""Standalone SVGs with no external fonts, scripts or image requests."""

from datetime import date
from html import escape
from urllib.parse import urlsplit
import unicodedata


def short(value, limit):
    width = 0
    for i, char in enumerate(value):
        width += 2 if unicodedata.east_asian_width(char) in "WF" else 1
        if width > limit:
            return value[:i - 1] + "…"
    return value


def palette(theme):
    return (
        ("#0e1930", "#101f3c", "#f4f8ff", "#b4c6e1", "#263955", "#ff913e") if theme == "dark" else
        ("#ffffff", "#f2f7ff", "#10203b", "#455c79", "#dce6f3", "#bb4800")
    )


def render(data, photo, theme):
    dark = theme == "dark"
    bg, end, ink, muted, line, accent = palette(theme)
    ramp = [line, "#915637", "#ca6832", "#ff8937", "#ffcb76"] if dark else [
        line, "#ffd6ab", "#ffa15d", "#f26614", "#ad3800"]
    colors = ["#669dff", "#36bcb1", "#ff943d", "#ac85f7", "#8695ac"]
    profile = data["profile"]
    today = date.fromisoformat(data["date"])
    parts = [f'''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink"
 width="864" height="652" viewBox="0 0 864 652" font-family="system-ui, sans-serif">
<title>{escape(profile["login"])} · GitHub activity through {today}</title>
<defs>
 <linearGradient id="paper" x2="1" y2="1"><stop stop-color="{bg}"/><stop offset="1" stop-color="{end}"/></linearGradient>
 <clipPath id="avatar"><circle cx="65" cy="62" r="34"/></clipPath>
</defs>
<style>
@media (prefers-reduced-motion: no-preference) {{
 .today {{animation: pulse 1.6s ease-out}}
 @keyframes pulse {{from {{stroke-width:4}} to {{stroke-width:1.5}}}}
}}
</style>
<rect x=".5" y=".5" width="863" height="651" rx="16" fill="url(#paper)" stroke="{line}"/>''']
    add = parts.append

    def label(x, y, value, size=14, color=ink, weight=500, anchor="start"):
        add(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" '
            f'font-weight="{weight}" text-anchor="{anchor}">{escape(str(value))}</text>')

    def bar(x, y, w, h, color):
        add(f'<rect x="{x}" y="{y}" width="{w:.2f}" height="{h}" rx="{min(3,h/2)}" fill="{color}"/>')

    add(f'<circle cx="65" cy="62" r="37" fill="{line}" stroke="{accent}" stroke-width="2"/>')
    if photo:
        add(f'<image x="31" y="28" width="68" height="68" clip-path="url(#avatar)" xlink:href="{photo}"/>')
    else:
        label(65, 71, profile["login"][0].upper(), 26, ink, 700, "middle")
    label(120, 49, short(profile["name"], 23), 23, ink, 750)
    joined = date.fromisoformat(profile["joined"])
    label(120, 72, f'@{short(profile["login"], 22)}  ·  Joined {joined:%b %Y}', 14, muted)
    site = profile["website"] or ""
    label(120, 94, short(urlsplit(site).netloc or site, 35), 14, accent)

    consistency = data["consistency"]
    for color, percent in [(line, 100), (accent, consistency["score"])]:
        add(f'<circle cx="790" cy="62" r="37" fill="none" stroke="{color}" stroke-width="7" '
            f'pathLength="100" stroke-dasharray="{percent} 100" transform="rotate(-90 790 62)"/>')
    label(790, 72, consistency["grade"], 29, ink, 750, "middle")
    label(730, 55, "Consistency", 17, ink, 700, "end")
    label(730, 79, f'{data["activeDays"]} of {consistency["goalDays"]} active days', 14, muted, 500, "end")

    for y in (123, 222, 423):
        bar(30, y, 804, 1, line)
    stats = [("Stars", "stars"), ("Pull requests", "pullRequests"), ("Issues", "issues"),
             ("Commits", "commits"), ("Repos with commits", "commitRepositories")]
    for x, (title, key) in zip([32, 176, 345, 491, 660], stats):
        label(x, 169, f"{data[key]:,}", 27, ink, 700)
        label(x, 195, title, 15, muted)
    label(32, 259, f'{data["contributions"]:,} contributions', 20, ink, 700)
    label(832, 258, f'Current streak  {data["currentStreak"]}d     /     Longest  {data["longestStreak"]}d',
          15, muted, 600, "end")
    last_x = -100
    for day, count in data["calendar"].items():
        d = date.fromisoformat(day)
        x = 39 + 15 * (52 - ((today - d).days + d.weekday()) // 7)
        if d.day <= 7 and x - last_x >= 49 and x <= 802:
            label(x, 289, d.strftime("%b"), 13, muted)
            last_x = x
        level = sum(count >= n for n in (1, 3, 6, 10))
        bar(x, 300 + d.weekday() * 15, 12, 12, ramp[level])
    add(f'<rect class="today" x="819" y="{300 + today.weekday() * 15}" width="12" height="12" '
        f'rx="3" fill="none" stroke="{accent}" stroke-width="1.5"/>')
    label(32, 459, "Contributions by weekday", 17, ink, 700)
    label(468, 459, "Languages by code size", 17, ink, 700)
    counts = data["weekdayCounts"]
    for i, (day, count) in enumerate(zip("Mon Tue Wed Thu Fri Sat Sun".split(), counts)):
        x = 52 + i * 53
        height = round(50 * count / (max(counts) or 1))
        bar(x - 15, 550 - height, 30, height, ramp[3] if count == max(counts) else colors[0])
        label(x, 541 - height, f"{count:,}", 13, ink, 650, "middle")
        label(x, 574, day, 13, muted, 500, "middle")

    sizes = data["languageBytes"]
    total = sum(sizes.values())
    if not total:
        label(468, 507, "No public language data", 14, muted)
    offset = 468
    for i, (language, size) in enumerate(sizes.items()):
        fraction = size / total
        width = 364 * fraction
        bar(round(offset, 2), 480, width, 10, colors[i])
        offset += width
        x, y = 468 + 194 * (i % 2), 517 + 26 * (i // 2)
        bar(x, y - 10, 10, 10, colors[i])
        label(x + 17, y, short(language, 12), 14)
        label(x + 170, y, f"{fraction:.1%}", 14, muted, 500, "end")
    bar(30, 598, 804, 1, line)
    label(32, 631, f'Last 365 days through {today:%d %b %Y}  ·  Stars, PRs and issues are all-time', 13, muted)
    label(674, 631, "Less", 13, muted)
    for i, color in enumerate(ramp):
        bar(711 + i * 16, 620, 12, 12, color)
    label(797, 631, "More", 13, muted)
    return "\n".join(parts + ["</svg>\n"])
