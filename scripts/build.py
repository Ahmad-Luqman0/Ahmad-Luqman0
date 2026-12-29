#!/usr/bin/env python3
"""Builds the animated 3D SVGs in assets/. Standard library only.

    python3 scripts/build.py            # everything
    python3 scripts/build.py skyline    # only the contribution skyline

The skyline needs GITHUB_TOKEN. Each picture comes in light and dark, and each of
those has a "-still" version for visitors who have reduced motion turned on.
"""
import json, math, os, random, sys, urllib.request
from pathlib import Path

USER = "Ahmad-Luqman0"
OUT = Path(__file__).resolve().parent.parent / "assets"
FRAMES = 36
THEMES = {
    "light": dict(BG="#f6f8fa", LINE="#cfd7df", TEXT="#1b2733", MUTED="#566473", ACCENT="#1f63c6",
                  SOFT="#8496a9", CUBE=("#3f7fdc", "#1f56a8", "#8db6f2"),
                  SKY=[("#dfe5eb", "#d3dae1", "#e8edf1"), ("#8fb4ea", "#7ba3dd", "#b3cdf3"),
                       ("#5f93df", "#4a7fcc", "#8bb2ec"), ("#3572cc", "#275fb3", "#6397e0"),
                       ("#1c4f9c", "#133e80", "#3f77c9")]),
    "dark": dict(BG="#131a22", LINE="#303b47", TEXT="#edf2f7", MUTED="#a0aebc", ACCENT="#6ba6ff",
                 SOFT="#71839a", CUBE=("#4c88e0", "#2d5da6", "#9cc3ff"),
                 SKY=[("#1f2933", "#1a232c", "#26313c"), ("#244a80", "#1d3d6b", "#2f5c9c"),
                      ("#2f66b5", "#265596", "#4480d6"), ("#4c88e0", "#3a70c0", "#74a9f5"),
                      ("#8dbbff", "#6c9fe8", "#bcd8ff")]),
}


def use_theme(name):
    globals().update(THEMES[name])


use_theme("light")
SANS = "-apple-system,'Segoe UI',Helvetica,Arial,sans-serif"


def n(v):
    return f"{v:.1f}".rstrip("0").rstrip(".") if abs(v) >= 0.05 else "0"


class Scene:
    """Spins 3D shapes about the vertical axis and projects them to 2D."""

    def __init__(self, cx, cy, scale, tilt=0.42, seconds=26, moving=True, swing=0):
        self.cx, self.cy, self.scale = cx, cy, scale
        self.tilt, self.seconds, self.moving, self.swing = tilt, seconds, moving, swing

    def project(self, p, frame):
        turn = 2 * math.pi * frame / FRAMES
        a = 0.6 + (self.swing * math.sin(turn) if self.swing else turn)
        x, y, z = p
        x, z = x * math.cos(a) + z * math.sin(a), -x * math.sin(a) + z * math.cos(a)
        y, z = (y * math.cos(self.tilt) + z * math.sin(self.tilt),
                -y * math.sin(self.tilt) + z * math.cos(self.tilt))
        k = self.scale * 5 / (5 + z)  # z grows away from the viewer
        return self.cx + x * k, self.cy - y * k, z

    def track(self, points):
        return [[self.project(p, f) for p in points] for f in range(FRAMES + 1)]

    def shape(self, tag, attrs, series, inner=""):
        first = "".join(f' {k}="{v[0]}"' for k, v in series.items())
        moves = ""
        if self.moving:
            moves = "".join(
                f'<animate attributeName="{k}" dur="{self.seconds}s" repeatCount="indefinite" '
                f'values="{";".join(v)}"/>' for k, v in series.items() if len(set(v)) > 1)
        return f"<{tag} {attrs}{first}>{inner}{moves}</{tag}>"

    def dot(self, p, colour, r=3.5):
        t = [f[0] for f in self.track([p])]
        return self.shape("circle", f'fill="{colour}"', {
            "cx": [n(x) for x, _, _ in t], "cy": [n(y) for _, y, _ in t],
            "r": [n(r * (1 - .28 * z)) for *_, z in t],
            "opacity": [f"{min(1, max(.3, .72 - .3 * z)):.2f}" for *_, z in t]})

    def line(self, a, b, colour=None, width=1.2, opacity=1):
        t = self.track([a, b])
        return self.shape("line", f'stroke="{colour or LINE}" stroke-width="{width}" opacity="{opacity}"', {
            "x1": [n(f[0][0]) for f in t], "y1": [n(f[0][1]) for f in t],
            "x2": [n(f[1][0]) for f in t], "y2": [n(f[1][1]) for f in t]})

    def poly(self, pts, attrs, cull=False):
        t = self.track(pts)
        s = {"points": [" ".join(f"{n(x)},{n(y)}" for x, y, _ in f) for f in t]}
        if cull:
            def area(f):
                return sum(f[i][0] * f[i - 3][1] - f[i - 3][0] * f[i][1] for i in range(4))
            s["opacity"] = ["1" if area(f) > 0 else "0" for f in t]
        return self.shape("polygon", attrs, s)

    def label(self, p, text, colour, size):
        t = [f[0] for f in self.track([p])]
        return self.shape(
            "text", f'fill="{colour}" font-family="{SANS}" font-size="{size}" font-weight="600" '
            f'text-anchor="middle" stroke="{BG}" stroke-width="4" paint-order="stroke"',
            {"x": [n(x) for x, _, _ in t], "y": [n(y) for _, y, _ in t]}, text)


def svg(w, h, title, body, frame=True):
    panel = (f'<rect x=".5" y=".5" width="{w-1}" height="{h-1}" rx="10" fill="{BG}" '
             f'stroke="{LINE}"/>') if frame else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" '
            f'height="{h}" role="img"><title>{title}</title>{panel}{body}</svg>\n')


def text(x, y, s, size, colour=None, weight=400):
    return (f'<text x="{x}" y="{y}" font-family="{SANS}" font-size="{size}" '
            f'font-weight="{weight}" fill="{colour or TEXT}">{s}</text>')


def cube_edges(s):
    c = [(x, y, z) for x in (-s, s) for y in (-s, s) for z in (-s, s)]
    return [(a, b) for i, a in enumerate(c) for b in c[i + 1:]
            if sum(u != v for u, v in zip(a, b)) == 1]


def banner(moving):
    """An embedding space: one cluster for each kind of work in the README."""
    rnd = random.Random(7)
    sc = Scene(690, 136, 74, tilt=.3, seconds=24, moving=moving, swing=.3)
    body = "".join(sc.line(a, b) for a, b in cube_edges(1))
    groups = [("NLP", ACCENT, (-.5, .5, -.5)), ("Vision", SOFT, (.5, .12, .5)),
              ("MLOps", ACCENT, (.5, -.68, -.5)), ("Apps", SOFT, (-.5, -.3, .5))]
    for _, colour, c in groups:
        for _ in range(16):
            body += sc.dot([v + rnd.gauss(0, s) for v, s in zip(c, (.17, .09, .17))], colour, 3)
    for name, _, c in groups:
        body += sc.label((c[0], c[1] + .3, c[2]), name, TEXT, 14)
    body += text(36, 118, "Ahmad Luqman", 46, weight=700)
    body += text(38, 156, "Data science, machine learning and AI", 21, MUTED)
    body += text(38, 196, "BS Data Science, FAST-NUCES Islamabad", 17, ACCENT, 600)
    return svg(840, 270, "Ahmad Luqman, data science, machine learning and AI. "
               "BS Data Science, FAST-NUCES Islamabad.", body)


def card_fyp(moving):
    """The final year project: video in, transcript, flagged text out."""
    rnd = random.Random(4)
    body = text(32, 50, "Final Year Project", 15, ACCENT, 600)
    body += text(32, 86, "Smart Content Moderation", 26, weight=700)
    body += text(32, 118, "Platform", 26, weight=700)
    body += text(32, 154, "Transcribes video, then flags offensive", 16, MUTED)
    body += text(32, 177, "language and hate speech", 16, MUTED)
    for x1, x2 in ((522, 552), (668, 698)):
        body += f'<line x1="{x1}" y1="98" x2="{x2}" y2="98" stroke="{MUTED}" stroke-width="1.5"/>'
        if moving:
            body += (f'<circle r="3.2" fill="{ACCENT}"><animateMotion dur="2.6s" '
                     f'repeatCount="indefinite" path="M{x1} 98H{x2}"/></circle>')
    sc = Scene(462, 98, 46, tilt=.3, seconds=16, moving=moving, swing=.3)
    for i, z in enumerate((.8, .27, -.27, -.8)):
        front = i == 3
        body += sc.poly([(-.8, -.6, z), (.8, -.6, z), (.8, .6, z), (-.8, .6, z)],
                        f'fill="{ACCENT if front else BG}" fill-opacity="{.22 if front else .85}" '
                        f'stroke="{ACCENT if front else SOFT}" stroke-width="1.4"')
    body += sc.poly([(-.18, -.26, -.8), (.28, 0, -.8), (-.18, .26, -.8)], f'fill="{ACCENT}"')
    for i in range(12):
        x, h = 564 + i * 8, rnd.uniform(8, 32)
        move = ""
        if moving:
            hs = [h, h * .45, min(34, h * 1.25), h * .7, h]
            move = "".join(
                f'<animate attributeName="{k}" dur="{2.4 + i % 3 * .5}s" repeatCount="indefinite" '
                f'values="{";".join(n(98 + sign * v) for v in hs)}"/>' for k, sign in (("y1", -1), ("y2", 1)))
        body += (f'<line x1="{x}" x2="{x}" y1="{n(98 - h)}" y2="{n(98 + h)}" stroke="{ACCENT}" '
                 f'stroke-width="4" stroke-linecap="round">{move}</line>')
    sc = Scene(758, 98, 46, tilt=.3, seconds=16, moving=moving, swing=.3)
    for y in (.75, .25, -.25, -.75):
        hit = y == -.25
        body += sc.poly([(-.9, y - .15, 0), (.9 if y != -.75 else .3, y - .15, 0),
                         (.9 if y != -.75 else .3, y + .15, 0), (-.9, y + .15, 0)],
                        f'fill="{ACCENT if hit else SOFT}" fill-opacity="{1 if hit else .35}"')
    for x, label in ((462, "Video"), (608, "Speech to text"), (758, "Flagged text")):
        body += (f'<text x="{x}" y="182" text-anchor="middle" font-family="{SANS}" '
                 f'font-size="14" fill="{MUTED}">{label}</text>')
    return svg(840, 212, "Final Year Project: Smart Content Moderation Platform", body)


def card_monitoring(moving):
    """The monitoring system: app windows, time by class, dashboard."""
    body = text(32, 50, "Final Year Project", 15, ACCENT, 600)
    body += text(32, 86, "Stealth Employee", 26, weight=700)
    body += text(32, 118, "Monitoring System", 26, weight=700)
    body += text(32, 154, "Tracks activity and classifies time as", 16, MUTED)
    body += text(32, 177, "productive, neutral or wasted", 16, MUTED)
    for x1, x2 in ((522, 552), (664, 694)):
        body += f'<line x1="{x1}" y1="98" x2="{x2}" y2="98" stroke="{MUTED}" stroke-width="1.5"/>'
        if moving:
            body += (f'<circle r="3.2" fill="{ACCENT}"><animateMotion dur="2.6s" '
                     f'repeatCount="indefinite" path="M{x1} 98H{x2}"/></circle>')

    def rect(sc, x1, y1, x2, y2, z, attrs):
        return sc.poly([(x1, y1, z), (x2, y1, z), (x2, y2, z), (x1, y2, z)], attrs)

    sc = Scene(462, 98, 46, tilt=.3, seconds=16, moving=moving, swing=.3)
    for z in (.7, 0, -.7):
        colour = ACCENT if z < 0 else SOFT
        body += rect(sc, -.8, -.6, .8, .6, z, f'fill="{BG}" fill-opacity=".9" stroke="{colour}" stroke-width="1.4"')
        body += rect(sc, -.8, .36, .8, .6, z, f'fill="{colour}" fill-opacity="{1 if z < 0 else .35}"')
    for y, end in ((.12, .5), (-.12, .2), (-.36, .4)):
        body += rect(sc, -.6, y - .05, end, y + .05, -.7, f'fill="{SOFT}" fill-opacity=".6"')

    front, side, top = CUBE
    grey = SKY[0]
    sc = Scene(608, 98, 46, tilt=.4, seconds=16, moving=moving, swing=.3)
    for x, h, (f, r, t) in ((.62, .35, grey), (0, .75, SKY[1]), (-.62, 1.45, (front, side, top))):
        a, b, lo, hi, w = x - .22, x + .22, -.7, -.7 + h, .22
        faces = [((a, lo, -w), (a, hi, -w), (b, hi, -w), (b, lo, -w), f),
                 ((b, lo, -w), (b, hi, -w), (b, hi, w), (b, lo, w), r),
                 ((a, lo, w), (a, hi, w), (a, hi, -w), (a, lo, -w), r),
                 ((a, hi, -w), (a, hi, w), (b, hi, w), (b, hi, -w), t)]
        for *pts, colour in faces:
            body += sc.poly(pts, f'fill="{colour}" stroke="{SOFT}" stroke-width=".6"', cull=True)

    sc = Scene(758, 98, 46, tilt=.3, seconds=16, moving=moving, swing=.3)
    body += rect(sc, -1, -.72, 1, .72, 0, f'fill="{ACCENT}" fill-opacity=".1" stroke="{ACCENT}" stroke-width="1.4"')
    for i, h in enumerate((.35, .6, .45, .85, .7)):
        x = -.78 + i * .33
        body += rect(sc, x, -.52, x + .2, -.52 + h, 0, f'fill="{ACCENT}"')
    body += rect(sc, -.78, .46, .1, .56, 0, f'fill="{SOFT}" fill-opacity=".7"')
    for x, label in ((462, "App activity"), (608, "Time by class"), (758, "Dashboard")):
        body += (f'<text x="{x}" y="182" text-anchor="middle" font-family="{SANS}" '
                 f'font-size="14" fill="{MUTED}">{label}</text>')
    return svg(840, 212, "Final Year Project: Stealth Employee Monitoring System", body)


def card(title, sub, art):
    return svg(270, 236, f"{title}: {sub}", art + text(20, 193, title, 17.5, weight=700)
               + text(20, 216, sub, 13.5, MUTED))


def card_classifier(moving):
    """Two classes of points and the boundary between them."""
    rnd = random.Random(3)
    sc = Scene(135, 88, 54, seconds=20, moving=moving, swing=.5)
    pts = lambda side: [(side * abs(rnd.gauss(.7, .22)), rnd.gauss(0, .36), rnd.gauss(0, .36)) for _ in range(24)]
    body = "".join(sc.dot(p, SOFT, 3.2) for p in pts(-1))
    body += sc.poly([(0, -.95, -.95), (0, .95, -.95), (0, .95, .95), (0, -.95, .95)],
                    f'fill="{SOFT}" fill-opacity=".14" stroke="{SOFT}" stroke-width="1.2"')
    body += "".join(sc.dot(p, ACCENT, 3.2) for p in pts(1))
    return card("Hate Speech Classifier", "Fine-tuned DeBERTa model", body)


def card_transformer(moving):
    """Stacked transformer blocks with attention lines between them."""
    rnd = random.Random(5)
    sc = Scene(135, 88, 53, tilt=.5, seconds=22, moving=moving, swing=.45)
    body, grid = "", [(x, z) for x in (-.55, 0, .55) for z in (-.55, 0, .55)]
    levels = [-.9, -.3, .3, .9]
    for i, y in enumerate(levels):
        body += sc.poly([(-.85, y, -.85), (.85, y, -.85), (.85, y, .85), (-.85, y, .85)],
                        f'fill="{ACCENT}" fill-opacity=".12" stroke="{ACCENT}" stroke-width="1.2"')
        body += "".join(sc.dot((x, y, z), ACCENT, 2.4) for x, z in grid)
        if i < 3:
            for a in rnd.sample(grid, 5):
                b = rnd.choice(grid)
                body += sc.line((a[0], y, a[1]), (b[0], levels[i + 1], b[1]), MUTED, 1, .5)
    return card("Transformer + RAG", "Built from scratch in PyTorch", body)


def card_pipeline(moving):
    """Pipeline steps as solid cubes, with runs flowing between them."""
    nodes = [(42, 88), (112, 50), (112, 126), (176, 88), (230, 88)]
    body = ""
    for a, b in [(0, 1), (0, 2), (1, 3), (2, 3), (3, 4)]:
        (x1, y1), (x2, y2) = nodes[a], nodes[b]
        body += f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{SOFT}" stroke-width="1.4"/>'
        if moving:
            body += (f'<circle r="3" fill="{ACCENT}"><animateMotion dur="3s" '
                     f'repeatCount="indefinite" path="M{x1} {y1}L{x2} {y2}"/></circle>')
    front, side, top = CUBE
    faces = [((-1, -1, -1), (-1, 1, -1), (1, 1, -1), (1, -1, -1), front),
             ((1, -1, 1), (1, 1, 1), (-1, 1, 1), (-1, -1, 1), front),
             ((1, -1, -1), (1, 1, -1), (1, 1, 1), (1, -1, 1), side),
             ((-1, -1, 1), (-1, 1, 1), (-1, 1, -1), (-1, -1, -1), side),
             ((-1, 1, -1), (-1, 1, 1), (1, 1, 1), (1, 1, -1), top)]
    for x, y in nodes:
        sc = Scene(x, y, 11.5, tilt=.6, seconds=18, moving=moving, swing=.4)
        for *pts, colour in faces:
            body += sc.poly(pts, f'fill="{colour}" stroke="{BG}" stroke-width=".8"', cull=True)
    return card("MLOps Pipeline", "Automated with Airflow and MLflow", body)


def button(label, icon, primary):
    """A link button for the README; primary buttons are filled."""
    width = 58 + len(label) * 9.2
    fill, ink, edge = (ACCENT, BG, ACCENT) if primary else (BG, TEXT, LINE)
    icons = {
        "globe": f'<circle cx="0" cy="0" r="8" fill="none" stroke="{ink}" stroke-width="1.7"/>'
                 f'<ellipse cx="0" cy="0" rx="3.6" ry="8" fill="none" stroke="{ink}" stroke-width="1.5"/>'
                 f'<path d="M-8 0H8" stroke="{ink}" stroke-width="1.5"/>',
        "linkedin": f'<rect x="-8" y="-8" width="16" height="16" rx="3" fill="{ink}"/>'
                    f'<path d="M-4.6 -1.4V4.8M-4.6 -4.2V-4" stroke="{fill}" stroke-width="2.2" stroke-linecap="round"/>'
                    f'<path d="M-0.6 4.8V-1.4M-0.6 1.2C-0.6 -0.6 4.8 -2 4.8 1.6V4.8" fill="none" stroke="{fill}" '
                    f'stroke-width="2" stroke-linecap="round"/>',
        "mail": f'<rect x="-8.5" y="-6" width="17" height="12" rx="2" fill="none" stroke="{ink}" stroke-width="1.7"/>'
                f'<path d="M-8 -5L0 1L8 -5" fill="none" stroke="{ink}" stroke-width="1.7"/>',
    }
    body = (f'<rect x=".75" y=".75" width="{n(width - 1.5)}" height="42.5" rx="21.25" fill="{fill}" '
            f'stroke="{edge}" stroke-width="1.5"/><g transform="translate(25 22)">{icons[icon]}</g>'
            f'<text x="42" y="27.5" font-family="{SANS}" font-size="15.5" font-weight="650" '
            f'fill="{ink}">{label}</text>')
    return svg(n(width), 44, label, body, frame=False)


def contributions():
    query = ("query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{"
             "totalContributions weeks{contributionDays{contributionCount date weekday}}}}}}")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        json.dumps({"query": query, "variables": {"u": USER}}).encode(),
        {"Authorization": "bearer " + os.environ["GITHUB_TOKEN"], "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    if data.get("errors"):
        sys.exit(f"GitHub API error: {data['errors']}")
    return data["data"]["user"]["contributionsCollection"]["contributionCalendar"]


def skyline(cal, moving):
    """A year of contributions as a city; a wave runs through it."""
    weeks = cal["weeks"]
    peak = max([d["contributionCount"] for w in weeks for d in w["contributionDays"]] + [1])
    body = ""
    for wi, week in enumerate(weeks):
        for d in week["contributionDays"]:
            c, day = d["contributionCount"], d["weekday"]
            x, y = 82 + wi * 13.2 - day * 7.2, 112 + wi * 1.7 + day * 7.4
            ratio = math.sqrt(c / peak)
            left, right, top = SKY[0 if not c else min(4, 1 + int(ratio * 4))]
            full = 2 + 70 * ratio if c else 1.5

            def faces(h):
                a, b = (x, y - h), (x + 11, y + 2.1 - h)
                cc, e = (x + 5, y + 8.3 - h), (x - 6, y + 6.2 - h)
                down = lambda p: (p[0], p[1] + h)
                return (e, cc, down(cc), down(e)), (cc, b, down(b), down(cc)), (a, b, cc, e)

            fmt = lambda ps: " ".join(f"{n(px)},{n(py)}" for px, py in ps)
            low = faces(full * .6)
            for i, (f, colour) in enumerate(zip(faces(full), (left, right, top))):
                move = ""
                if moving and c:
                    move = (f'<animate attributeName="points" dur="12s" begin="{wi * .07:.2f}s" '
                            f'repeatCount="indefinite" keyTimes="0;.1;.22;1" '
                            f'values="{fmt(f)};{fmt(low[i])};{fmt(f)};{fmt(f)}"/>')
                body += f'<polygon fill="{colour}" points="{fmt(f)}">{move}</polygon>'
    total = f"{cal['totalContributions']:,} contributions in the last year"
    return svg(840, 280, total, body + text(32, 44, total, 18, weight=600))


def save(name, draw):
    for theme in THEMES:
        use_theme(theme)
        for suffix, moving in (("", True), ("-still", False)):
            path = OUT / f"{name}-{theme}{suffix}.svg"
            path.write_text(draw(moving), encoding="utf-8")
            print(f"{path.name}: {path.stat().st_size // 1024} KB")


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    if sys.argv[1:] != ["skyline"]:
        save("banner", banner)
        save("card-fyp", card_fyp)
        save("card-monitoring", card_monitoring)
        for label, icon, primary in (("Portfolio", "globe", True), ("LinkedIn", "linkedin", False),
                                     ("Email", "mail", False)):
            for theme in THEMES:
                use_theme(theme)
                (OUT / f"button-{label.lower()}-{theme}.svg").write_text(button(label, icon, primary), encoding="utf-8")
        save("card-classifier", card_classifier)
        save("card-transformer", card_transformer)
        save("card-pipeline", card_pipeline)
    calendar = contributions()
    save("skyline", lambda moving: skyline(calendar, moving))
