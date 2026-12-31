import base64, datetime as dt, json, math, os, urllib.request

LOGIN = os.environ.get("LOGIN", "SouhailFl")
ORANGE, TEAL, TEXT, DIM = "#F2A33A", "#3FA7A3", "#F0F3F6", "#C3CCD6"
QUERY = """query($u:String!){user(login:$u){
 repositories(privacy:PUBLIC,ownerAffiliations:OWNER,isFork:false,first:100){totalCount nodes{primaryLanguage{name}}}
 contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}"""


def fetch():
    req = urllib.request.Request("https://api.github.com/graphql",
        json.dumps({"query": QUERY, "variables": {"u": LOGIN}}).encode(),
        {"Authorization": "bearer " + os.environ["GITHUB_TOKEN"]})
    return json.load(urllib.request.urlopen(req))["data"]["user"]


def text(x, y, s, size=13, fill=TEXT, anchor="start", weight=400):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" font-weight="{weight}">{s}</text>'


def box(x, y, w, h):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14" fill="#0D1117" fill-opacity=".45" stroke="url(#edge)" stroke-width="1.5"/>'


def bar(x, y, w, ratio, color, delay):
    fill = max(0, min(1, ratio)) * w
    return (f'<rect x="{x}" y="{y}" width="{w}" height="8" rx="4" fill="#FFFFFF" fill-opacity=".14"/>'
            f'<rect class="grow" style="animation-delay:{delay}s" x="{x}" y="{y}" width="{fill:.1f}" height="8" rx="4" fill="{color}"/>')


def render(user, today):
    cal = user["contributionsCollection"]["contributionCalendar"]
    days = [(dt.date.fromisoformat(d["date"]), d["contributionCount"])
            for w in cal["weeks"] for d in w["contributionDays"]]
    days = [d for d in days if d[0] <= today]
    xp = cal["totalContributions"]
    longest = run = 0
    for _, n in days:
        run = run + 1 if n else 0
        longest = max(longest, run)
    counts = [n for _, n in days]
    if counts and not counts[-1]:
        counts.pop()
    streak = 0
    while counts and counts.pop():
        streak += 1
    active = lambda k: sum(1 for _, n in days[-k:] if n)
    repos = user["repositories"]
    langs = len({r["primaryLanguage"]["name"] for r in repos["nodes"] if r["primaryLanguage"]})
    month = sum(n for d, n in days if (d.year, d.month) == (today.year, today.month))

    o = [box(0, 0, 270, 300), box(285, 0, 330, 300), box(630, 0, 270, 300), box(0, 315, 900, 185)]

    # level and meters
    o += [text(20, 30, "LEVEL", 11, DIM), text(20, 76, xp // 100 + 1, 44, ORANGE, weight=700),
          text(250, 76, f"{xp % 100} / 100 XP", 12, DIM, "end"), bar(20, 90, 230, xp % 100 / 100, ORANGE, 0)]
    meters = [("Energy", active(7), 7, "active days this week", "#E5694F"),
              ("Focus", active(30), 30, "active days in 30", TEAL),
              ("Momentum", streak, max(longest, 1), "streak vs. best", "#8FB35A")]
    for i, (name, v, top, hint, color) in enumerate(meters):
        y = 140 + i * 52
        o += [text(20, y, name, 14, weight=600), text(250, y, f"{v} / {top}", 12, DIM, "end"),
              bar(20, y + 10, 230, v / top, color, .2 * (i + 1)), text(20, y + 32, hint, 11, DIM)]

    # radar
    axes = [("XP", xp, 2000), ("Active days", active(366), 365), ("Best streak", longest, 90),
            ("Repos", repos["totalCount"], 40), ("Languages", langs, 8)]
    cx, cy, R = 450, 160, 92

    def point(i, r):
        a = -math.pi / 2 + i * 2 * math.pi / 5
        return cx + r * math.cos(a), cy + r * math.sin(a)

    poly = lambda rs: " ".join("%.1f,%.1f" % point(i, r) for i, r in enumerate(rs))
    for k in (.25, .5, .75, 1):
        o.append(f'<polygon points="{poly([R * k] * 5)}" fill="none" stroke="#FFFFFF" stroke-opacity=".18"/>')
    values = [max(.08, min(1, v / top)) * R for _, v, top in axes]
    o.append(f'<polygon class="pop" points="{poly(values)}" fill="{ORANGE}" fill-opacity=".25" stroke="{ORANGE}" stroke-width="2"/>')
    for i, (name, v, _) in enumerate(axes):
        x, y = point(i, R + 26)
        anchor = "middle" if i == 0 else "start" if i < 3 else "end"
        x += {1: -8, 2: -8, 3: 8, 4: 14}.get(i, 0)
        o += [text(f"{x:.0f}", f"{y:.0f}", name, 12, DIM, anchor),
              text(f"{x:.0f}", f"{y + 15:.0f}", v, 13, TEXT, anchor, 600)]

    # quests
    last = today.replace(day=1) - dt.timedelta(1)
    last_month = sum(n for d, n in days if (d.year, d.month) == (last.year, last.month))
    quests = [("Commit today", min(1, days[-1][1] if days else 0), 1), ("Hold a 7-day streak", streak, 7),
              ("Earn 100 XP this month", month, 100), ("Beat last month's XP", month, last_month + 1)]
    o.append(text(650, 30, "QUEST LOG", 11, DIM))
    for i, (name, v, top) in enumerate(quests):
        y = 66 + i * 60
        done = v >= top
        o.append(f'<rect x="650" y="{y - 12}" width="14" height="14" rx="3" fill="{ORANGE if done else "none"}" stroke="{ORANGE}"/>')
        if done:
            o.append(f'<path d="M653 {y - 5}l3 3 5-6" fill="none" stroke="#161B22" stroke-width="2"/>')
        deco = ' text-decoration="line-through"' if done else ""
        o.append(f'<text x="674" y="{y}" font-size="13" fill="{DIM if done else TEXT}"{deco}>{name}</text>')
        o += [bar(674, y + 10, 150, v / top, ORANGE, .2 * i), text(880, y + 18, f"{min(v, top)}/{top}", 11, DIM, "end")]

    # monthly XP chart
    months = []
    for k in range(11, -1, -1):
        y, m = divmod(today.year * 12 + today.month - 1 - k, 12)
        months.append((dt.date(y, m + 1, 1), sum(n for d, n in days if (d.year, d.month) == (y, m + 1))))
    peak = max(1, max(n for _, n in months))
    pts = [(40 + i * 74.5, 462 - n / peak * 90) for i, (_, n) in enumerate(months)]
    line = " ".join("%.1f,%.1f" % p for p in pts)
    o += [text(20, 340, "MONTHLY XP", 11, DIM), text(880, 340, "1 XP = 1 contribution", 11, DIM, "end"),
          f'<polygon points="40,462 {line} {pts[-1][0]},462" fill="{ORANGE}" fill-opacity=".12"/>',
          f'<polyline class="draw" pathLength="1" points="{line}" fill="none" stroke="{ORANGE}" stroke-width="2"/>']
    for (d, n), (x, y) in zip(months, pts):
        o += [f'<circle cx="{x}" cy="{y:.1f}" r="3" fill="{ORANGE}"/>',
              text(x, f"{y - 9:.1f}", n, 11, TEXT, "middle"), text(x, 484, d.strftime("%b"), 11, DIM, "middle")]

    style = """text{font-family:-apple-system,'Segoe UI',Helvetica,Arial,sans-serif}
.grow{transform-box:fill-box;transform-origin:left;animation:grow 1.2s ease-out both}
.pop{transform-origin:450px 160px;animation:pop 1.4s ease-out both}
.draw{stroke-dasharray:1;animation:draw 2.2s ease-out both}
@keyframes grow{from{transform:scaleX(0)}}
@keyframes pop{from{transform:scale(0)}}
@keyframes draw{from{stroke-dashoffset:1}}
@media (prefers-reduced-motion:reduce){*{animation:none!important}}"""
    try:  # frosted glass over a tiny copy of the banner
        with open("assets/backdrop.jpg", "rb") as f:
            art = "data:image/jpeg;base64," + base64.b64encode(f.read()).decode()
        back = f'<image href="{art}" x="-60" y="-60" width="1052" height="652" preserveAspectRatio="xMidYMid slice" filter="url(#frost)"/>'
    except OSError:
        back = '<rect x="-16" y="-16" width="932" height="532" fill="url(#edge)"/>'
    defs = ('<defs><linearGradient id="edge" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="900" y2="500">'
            f'<stop offset="0" stop-color="{ORANGE}"/><stop offset=".5" stop-color="#FFE3A8" stop-opacity=".35"/>'
            f'<stop offset="1" stop-color="{TEAL}"/></linearGradient>'
            '<filter id="frost" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="22"/></filter>'
            '<clipPath id="frame"><rect x="-16" y="-16" width="932" height="532" rx="22"/></clipPath></defs>')
    glass = (f'<g clip-path="url(#frame)">{back}<rect x="-16" y="-16" width="932" height="532" fill="#0D1117" opacity=".3"/></g>'
             '<rect x="-15" y="-15" width="930" height="530" rx="21" fill="none" stroke="url(#edge)" stroke-width="2"/>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-16 -16 932 532" width="932" height="532" role="img" '
            f'aria-label="Level, stats, quests and monthly activity"><style>{style}</style>{defs}{glass}{"".join(o)}</svg>')


if __name__ == "__main__":
    os.makedirs("assets", exist_ok=True)
    today = dt.datetime.now(dt.timezone.utc).date()
    with open("assets/rpg.svg", "w", encoding="utf-8") as f:
        f.write(render(fetch(), today))
