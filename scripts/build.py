"""Draws the profile README images (dark + light) as animated SVGs.

With GITHUB_TOKEN set it first refreshes scripts/data.json from GitHub.
Standard library only. Run: python scripts/build.py
"""
import datetime as dt, json, os, random, urllib.request
from collections import Counter, defaultdict
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
USER = "carlos2barragan"
NAME = "CARLOS"
ROLE = "Carlos Barragán · Full Stack Developer"
TAGLINE = ["Building complete applications,", "from REST APIs to polished frontends."]
PROJECTS = [  # repo, description (2 lines max), stack
    ("Api-Nexxuz", ["Social network REST API with JWT", "refresh rotation, roles and caching"], "NestJS · Prisma"),
    ("TechNova", ["Tech store with Stripe payments", "and admin panel"], "Next.js · Tailwind"),
    ("apicomerce", ["E-commerce REST API", "with Docker"], "FastAPI · PostgreSQL"),
    ("llm-cajos", ["Language model built from scratch,", "from bigram to GPT"], "PyTorch"),
    ("IntelliCrop-", ["Smart image cropping library", "for Node.js"], "Node.js · TypeScript"),
    ("sercard", ["Simulated payments app: accounts,", "transfers and savings"], "Django"),
]
THEMES = {
    "dark": dict(empty="#1c2129", l=["#4d1016", "#8f1823", "#d42a37", "#ff6166"], fg="#f0f3f6", mute="#9aa4af", line="#30363d", hot="#ff5058", spark="#ffd0d0"),
    "light": dict(empty="#ebedf0", l=["#ffc4c4", "#f98a8c", "#dc2f3b", "#8f0f1a"], fg="#1f2328", mute="#59636e", line="#d1d9e0", hot="#c81e2b", spark="#ff9a9c"),
}
MONO = "ui-monospace,SFMono-Regular,'SF Mono',Menlo,Consolas,'Liberation Mono',monospace"
FONT = {  # 5x7 letters used by NAME; add more here to change it
    "A": "01110 10001 10001 11111 10001 10001 10001",
    "C": "01111 10000 10000 10000 10000 10000 01111",
    "L": "10000 10000 10000 10000 10000 10000 11111",
    "O": "01110 10001 10001 10001 10001 10001 01110",
    "R": "11110 10001 10001 11110 10100 10010 10001",
    "S": "01111 10000 10000 01110 00001 00001 11110",
}


def fetch():
    q = """query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{
      weeks{contributionDays{date contributionCount contributionLevel}}}}
      repositories(first:100,ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC){nodes{name primaryLanguage{name}}}}}"""
    req = urllib.request.Request("https://api.github.com/graphql",
        json.dumps({"query": q, "variables": {"u": USER}}).encode(),
        {"Authorization": "Bearer " + os.environ["GITHUB_TOKEN"], "User-Agent": "profile-readme"})
    res = json.load(urllib.request.urlopen(req, timeout=30))
    if res.get("errors"):
        raise SystemExit(res["errors"])
    u = res["data"]["user"]
    lv = dict(NONE=0, FIRST_QUARTILE=1, SECOND_QUARTILE=2, THIRD_QUARTILE=3, FOURTH_QUARTILE=4)
    weeks = u["contributionsCollection"]["contributionCalendar"]["weeks"]
    return {"days": [[d["date"], lv[d["contributionLevel"]], d["contributionCount"]] for w in weeks for d in w["contributionDays"]],
            "langs": dict(Counter(n["primaryLanguage"]["name"] for n in u["repositories"]["nodes"] if n["primaryLanguage"] and n["name"] != USER).most_common())}


def sq(x, y, s):
    return f"M{x:g} {y:g}h{s:g}v{s:g}h-{s:g}z"


class Svg:
    def __init__(self, w, h, t, title):
        self.w, self.h, self.t, self.title, self.css, self.body = w, h, t, title, {}, []
        self.layers = defaultdict(list)

    def cls(self, rule):
        return self.css.setdefault(rule, f"c{len(self.css)}")

    def cell(self, x, y, s, color, delay=None, anim="on .35s ease-out both"):
        """Cells sharing colour and delay become one path, which keeps files small."""
        self.layers[(color, delay, anim)].append(sq(x, y, s))

    def flush(self):
        for (c, d, a), ps in self.layers.items():
            k = "" if d is None else f' class="{self.cls(f"animation:{a};animation-delay:{d:g}s")}"'
            self.body.append(f'<path fill="{c}"{k} d="{"".join(ps)}"/>')
        self.layers.clear()

    def text(self, x, y, s, size=14, color=None, weight=400, delay=None):
        k = "" if delay is None else f' class="{self.cls(f"animation:on .5s ease-out both;animation-delay:{delay:g}s")}"'
        self.body.append(f'<text x="{x:g}" y="{y:g}" font-size="{size}" font-weight="{weight}" fill="{color or self.t["fg"]}"{k}>{escape(s)}</text>')

    def head(self, y, s):
        self.body.append(f'<path fill="{self.t["hot"]}" d="{sq(0, y - 11, 12)}"/>')
        self.text(22, y, s, 17, weight=700)

    def sweep(self, cells, color, period=9, start=3.5, step=.05):
        """A light that keeps travelling across drawn cells. cells: (x, y, size, column)."""
        g = defaultdict(list)
        for x, y, s, c in cells:
            g[c].append(sq(x, y, s))
        self.flush()
        ps = "".join(f'<path opacity="0" class="{self.cls(f"animation:sweep {period}s linear infinite;animation-delay:{start + c * step:.2f}s")}" d="{"".join(p)}"/>' for c, p in sorted(g.items()))
        self.body.append(f'<g class="fx" fill="{color}">{ps}</g>')

    def out(self):
        self.flush()
        css = "".join(f".{k}{{{r}}}" for r, k in self.css.items())
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" width="{self.w}" height="{self.h}" role="img" font-family="{MONO}">'
                f"<title>{escape(self.title)}</title><style>@keyframes on{{from{{opacity:0}}}}"
                "@keyframes sweep{0%,14%,100%{opacity:0}5%{opacity:.85}}"
                f"{css}@media(prefers-reduced-motion:reduce){{*{{animation:none!important}}.fx{{display:none}}}}</style>{''.join(self.body)}</svg>\n")


def hero(t, theme, st, data):
    v = Svg(850, 290, t, f"{ROLE}. {' '.join(TAGLINE)}")
    rnd = random.Random(7)
    face, n, p = st["face"], len(st["face"]), 6.4
    cuts = (50, 118, 160) if theme == "dark" else (95, 130, 195)
    for y, row in enumerate(face):
        for x, g in enumerate(row):
            if g == -2:  # outside the circle
                continue
            b = g if theme == "dark" else 255 - g
            c = t["empty"] if g == -1 else t["l"][sum(b >= k for k in cuts)]
            v.cell(4 + x * p, 4 + y * p, 5.4, c, round(.15 + rnd.random() * 1.1 + (n - y) * .018, 1))
    ox, oy, q = 312, 24, 14.3
    lit = {(1 + i * 6 + c, 1 + r) for i, ch in enumerate(NAME) for r, bits in enumerate(FONT[ch].split()) for c, b in enumerate(bits) if b == "1"}
    for c in range(len(NAME) * 6 + 1):
        for r in range(9):
            v.cell(ox + c * q, oy + r * q, 12, t["empty"])
    cells = []
    for c, r in sorted(lit):
        x, y = ox + c * q, oy + r * q
        v.cell(x, y, 12, t["hot"] if rnd.random() < .72 else t["l"][2], round(.5 + c * .05 + rnd.random() * .25, 1), "on .2s steps(2) both")
        cells.append((x, y, 12, c))
    v.sweep(cells, t["spark"])
    v.text(ox, 192, ROLE, 20, weight=700, delay=2.2)
    for i, l in enumerate(TAGLINE):
        v.text(ox, 222 + i * 23, l, 16, t["mute"], delay=2.5 + i * .2)
    return v.out()


def stack(t, theme, st, data):
    v = Svg(850, 218, t, "Tech stack: " + ", ".join(st["icons"]))
    v.head(16, "Tech stack")
    for i, (name, path) in enumerate(st["icons"].items()):
        x, y, d = (i % 4) * 214, 36 + (i // 4) * 62, round(.2 + i * .1, 1)
        k = v.cls(f"animation:on .4s ease-out both;animation-delay:{d}s")
        v.body.append(f'<g class="{k}"><path fill="none" stroke="{t["line"]}" d="M{x + .5} {y + .5}h207v51h-207z"/>'
                      f'<path fill="{t["hot"]}" transform="translate({x + 15} {y + 14})" d="{path}"/></g>')
        v.text(x + 54, y + 32, name, 17, weight=600, delay=d)
    return v.out()


def activity(t, theme, st, data):
    days = data["days"]
    total, active = sum(d[2] for d in days), sum(1 for d in days if d[2])
    best = run = 0
    for d in days:
        run = run + 1 if d[2] else 0
        best = max(best, run)
    top = max(days, key=lambda d: d[2])
    topd = dt.date.fromisoformat(top[0])
    v = Svg(850, 420, t, f"{total} contributions in the last year, {active} active days, longest streak {best} days")
    v.head(16, "Last 12 months")
    for i, (a, b) in enumerate([(total, "contributions"), (active, "active days"), (best, "days, best streak"), (top[2], f"on {topd:%b} {topd.day}, best day")]):
        v.text(i * 214, 66, str(a), 32, t["hot"], 700, round(.2 + i * .15, 2))
        v.text(i * 214, 88, b, 14, t["mute"], delay=round(.3 + i * .15, 2))
    off = (dt.date.fromisoformat(days[0][0]).weekday() + 1) % 7
    cells, month, lastx = [], days[0][0][5:7], -99
    for i, (date, lv, n) in enumerate(days):
        w, r = divmod(i + off, 7)
        x, y = w * 15.9 + 2, 130 + r * 15.9
        v.cell(x, y, 13.2, t["empty"])
        if lv:  # level 1 is split in two so quiet days still show some rhythm
            v.cell(x, y, 13.2, t["l"][lv - 1 if lv > 1 else int(n > 2)], round(.3 + w * .035, 1))
            cells.append((x, y, 13.2, w))
        if r == 0 and date[5:7] != month:
            month = date[5:7]
            if x - lastx > 40 and w < 52:
                v.text(x, 120, f"{dt.date.fromisoformat(date):%b}", 12, t["mute"])
                lastx = x
    v.sweep(cells, t["spark"], 9, 3, .045)
    v.head(282, "Main language of my repositories")  # one square per repository
    for i, (lang, n) in enumerate(list(data["langs"].items())[:5]):
        y = 300 + i * 24
        v.text(0, y + 13, lang, 14)
        for k in range(min(n, 30)):
            v.cell(120 + k * 21, y, 17, t["hot"] if i == 0 else t["l"][2], round(.4 + k * .1 + i * .15, 1))
        v.text(128 + min(n, 30) * 21, y + 13, f"{n} repo{'s' if n > 1 else ''}", 14, t["mute"])
    return v.out()


def card(t, i):
    repo, desc, tech = PROJECTS[i]
    v = Svg(418, 148, t, f"{repo}: {' '.join(desc)} ({tech})")
    v.body.append(f'<path fill="none" stroke="{t["line"]}" d="M.5 .5h417v147h-417z"/>')
    rnd, cells = random.Random(repo), []
    for c in range(8):  # small pixel pattern, unique per project
        for r in range(3):
            if rnd.random() < .25 + c * .09:
                x, y = 293 + c * 14, 16 + r * 14
                v.cell(x, y, 11.5, rnd.choice(t["l"][1:]), round(.3 + c * .1, 1))
                cells.append((x, y, 11.5, c))
    v.sweep(cells, t["spark"], 7, 2 + i * .5, .09)
    v.text(20, 38, repo, 20, weight=700)
    for k, l in enumerate(desc):
        v.text(20, 72 + k * 21, l, 15.5, t["mute"])
    v.text(20, 128, tech, 14.5, t["hot"], 600)
    return v.out()


def main():
    f = ROOT / "scripts/data.json"
    if os.environ.get("GITHUB_TOKEN"):
        f.write_text(json.dumps(fetch(), separators=(",", ":")))
    data, st = json.loads(f.read_text()), json.loads((ROOT / "scripts/static.json").read_text())
    (ROOT / "assets").mkdir(exist_ok=True)
    for theme, t in THEMES.items():
        for name, fn in [("hero", hero), ("stack", stack), ("activity", activity)]:
            (ROOT / f"assets/{name}-{theme}.svg").write_text(fn(t, theme, st, data), encoding="utf-8")
        for i, p in enumerate(PROJECTS):
            (ROOT / f"assets/{p[0].strip('-').lower()}-{theme}.svg").write_text(card(t, i), encoding="utf-8")


if __name__ == "__main__":
    main()
