#!/usr/bin/env python3
"""Builds the animated 3D SVGs in assets/. Standard library only.

    python3 scripts/build.py            # everything
    python3 scripts/build.py skyline    # only the contribution skyline

The skyline needs GITHUB_TOKEN. Each picture also gets a "-still" version for
visitors who have reduced motion turned on.
"""
import json, math, os, random, sys, urllib.request
from pathlib import Path

USER = "Ahmad-Luqman0"
OUT = Path(__file__).resolve().parent.parent / "assets"
FRAMES = 36
BG, LINE, TEXT, MUTED = "#10161d", "#33404d", "#eef2f5", "#a3b1be"
AMBER, TEAL, CORAL, BLUE = "#f2b134", "#2fbfa5", "#f07a68", "#70a8ff"
SANS = "-apple-system,'Segoe UI',Helvetica,Arial,sans-serif"


def n(v):
    return f"{v:.1f}".rstrip("0").rstrip(".") if abs(v) >= 0.05 else "0"


class Scene:
    """Spins 3D shapes about the vertical axis and projects them to 2D."""

    def __init__(self, cx, cy, scale, tilt=0.42, seconds=26, moving=True):
        self.cx, self.cy, self.scale = cx, cy, scale
        self.tilt, self.seconds, self.moving = tilt, seconds, moving

    def project(self, p, frame):
        a = 0.55 + 2 * math.pi * frame / FRAMES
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

    def line(self, a, b, colour=LINE, width=1.2, opacity=1):
        t = self.track([a, b])
        return self.shape("line", f'stroke="{colour}" stroke-width="{width}" opacity="{opacity}"', {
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
            f'text-anchor="middle"',
            {"x": [n(x) for x, _, _ in t], "y": [n(y) for _, y, _ in t]}, text)


def svg(w, h, title, body, frame=True):
    panel = (f'<rect x=".5" y=".5" width="{w-1}" height="{h-1}" rx="10" fill="{BG}" '
             f'stroke="{LINE}"/>') if frame else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" '
            f'height="{h}" role="img"><title>{title}</title>{panel}{body}</svg>\n')


def text(x, y, s, size, colour=TEXT, weight=400):
    return (f'<text x="{x}" y="{y}" font-family="{SANS}" font-size="{size}" '
            f'font-weight="{weight}" fill="{colour}">{s}</text>')


def cube_edges(s):
    c = [(x, y, z) for x in (-s, s) for y in (-s, s) for z in (-s, s)]
    return [(a, b) for i, a in enumerate(c) for b in c[i + 1:]
            if sum(u != v for u, v in zip(a, b)) == 1]


def banner(moving):
    """An embedding space: one cluster for each kind of work in the README."""
    rnd = random.Random(7)
    sc = Scene(655, 168, 88, tilt=.36, seconds=32, moving=moving)
    body = "".join(sc.line(a, b) for a, b in cube_edges(1))
    groups = [("NLP", AMBER, (-.52, .42, -.5)), ("Vision", TEAL, (.52, .42, .5)),
              ("MLOps", CORAL, (.52, -.5, -.5)), ("Apps", BLUE, (-.52, -.5, .5))]
    for _, colour, c in groups:
        for _ in range(17):
            body += sc.dot([v + rnd.gauss(0, .15) for v in c], colour)
    for name, colour, c in groups:
        body += sc.label((c[0], c[1] + .43, c[2]), name, colour, 16)
    body += text(44, 142, "Ahmad Luqman", 50, weight=700)
    body += text(46, 182, "Data science and AI, from raw data", 21, MUTED)
    body += text(46, 210, "to working products", 21, MUTED)
    body += text(46, 258, "BS Data Science, FAST-NUCES Islamabad", 17, AMBER, 600)
    return svg(840, 340, "Ahmad Luqman, data science and AI. BS Data Science, FAST-NUCES Islamabad.", body)


def card(title, sub, art):
    return svg(270, 260, f"{title}: {sub}", art + text(20, 213, title, 18, weight=700)
               + text(20, 237, sub, 13.5, MUTED))


def card_classifier(moving):
    """Two classes of points and the boundary between them."""
    rnd = random.Random(3)
    sc = Scene(135, 96, 58, seconds=22, moving=moving)
    pts = lambda side: [(side * abs(rnd.gauss(.62, .22)), rnd.gauss(0, .4), rnd.gauss(0, .4)) for _ in range(24)]
    body = "".join(sc.dot(p, CORAL, 3.2) for p in pts(-1))
    body += sc.poly([(0, -.95, -.95), (0, .95, -.95), (0, .95, .95), (0, -.95, .95)],
                    f'fill="{TEXT}" fill-opacity=".1" stroke="{MUTED}" stroke-width="1.2"')
    body += "".join(sc.dot(p, TEAL, 3.2) for p in pts(1))
    return card("Hate Speech Classifier", "Fine-tuned DeBERTa with a web app", body)


def card_transformer(moving):
    """Stacked transformer blocks with attention lines between them."""
    rnd = random.Random(5)
    sc = Scene(135, 98, 57, tilt=.5, seconds=24, moving=moving)
    body, grid = "", [(x, z) for x in (-.55, 0, .55) for z in (-.55, 0, .55)]
    levels = [-.9, -.3, .3, .9]
    for i, y in enumerate(levels):
        body += sc.poly([(-.85, y, -.85), (.85, y, -.85), (.85, y, .85), (-.85, y, .85)],
                        f'fill="{AMBER}" fill-opacity=".13" stroke="{AMBER}" stroke-width="1.2"')
        body += "".join(sc.dot((x, y, z), AMBER, 2.6) for x, z in grid)
        if i < 3:
            for a in rnd.sample(grid, 5):
                b = rnd.choice(grid)
                body += sc.line((a[0], y, a[1]), (b[0], levels[i + 1], b[1]), TEXT, 1, .4)
    return card("Transformer + RAG", "Built from scratch in PyTorch", body)


def card_pipeline(moving):
    """Pipeline steps as solid cubes, with runs flowing between them."""
    nodes = [(42, 100), (112, 58), (112, 142), (182, 100), (236, 100)]
    links = [(0, 1), (0, 2), (1, 3), (2, 3), (3, 4)]
    body = ""
    for a, b in links:
        (x1, y1), (x2, y2) = nodes[a], nodes[b]
        body += f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{MUTED}" stroke-width="1.4"/>'
        if moving:
            body += (f'<circle r="3.2" fill="{TEXT}"><animateMotion dur="2.4s" '
                     f'repeatCount="indefinite" path="M{x1} {y1}L{x2} {y2}"/></circle>')
    faces = [((-1, -1, -1), (-1, 1, -1), (1, 1, -1), (1, -1, -1), "#f07a68"),
             ((1, -1, 1), (1, 1, 1), (-1, 1, 1), (-1, -1, 1), "#f07a68"),
             ((1, -1, -1), (1, 1, -1), (1, 1, 1), (1, -1, 1), "#b94f41"),
             ((-1, -1, 1), (-1, 1, 1), (-1, 1, -1), (-1, -1, -1), "#b94f41"),
             ((-1, 1, -1), (-1, 1, 1), (1, 1, 1), (1, 1, -1), "#ffb3a6")]
    for i, (x, y) in enumerate(nodes):
        sc = Scene(x, y, 13 if i < 4 else 10, tilt=.6, seconds=14, moving=moving)
        for *pts, colour in faces:
            body += sc.poly(pts, f'fill="{colour}" stroke="{BG}" stroke-width=".8"', cull=True)
    return card("MLOps Pipeline", "Airflow, MLflow, automatic registry", body)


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
    shades = [("#24303b", "#1b252e", "#161e26"), ("#1f6f63", "#175349", "#124139"),
              ("#28998a", "#1d7267", "#165950"), ("#2fbfa5", "#23907c", "#1b7061"),
              ("#8ff0dc", "#4fbda8", "#378f7e")]
    weeks = cal["weeks"]
    peak = max([d["contributionCount"] for w in weeks for d in w["contributionDays"]] + [1])
    body = ""
    for wi, week in enumerate(weeks):
        for d in week["contributionDays"]:
            c, day = d["contributionCount"], d["weekday"]
            x, y = 82 + wi * 13.2 - day * 7.2, 128 + wi * 2.5 + day * 7.4
            ratio = math.sqrt(c / peak)
            top, left, right = shades[0 if not c else min(4, 1 + int(ratio * 4))]
            full = 2 + 82 * ratio if c else 1.5

            def faces(h):
                a, b = (x, y - h), (x + 11, y + 2.1 - h)
                cc, e = (x + 5, y + 8.3 - h), (x - 6, y + 6.2 - h)
                down = lambda p: (p[0], p[1] + h)
                return (e, cc, down(cc), down(e)), (cc, b, down(b), down(cc)), (a, b, cc, e)

            fmt = lambda ps: " ".join(f"{n(px)},{n(py)}" for px, py in ps)
            low = faces(full * .35)
            for i, (f, colour) in enumerate(zip(faces(full), (left, right, top))):
                move = ""
                if moving and c:
                    move = (f'<animate attributeName="points" dur="9s" begin="{wi * .07:.2f}s" '
                            f'repeatCount="indefinite" keyTimes="0;.1;.22;1" '
                            f'values="{fmt(f)};{fmt(low[i])};{fmt(f)};{fmt(f)}"/>')
                body += f'<polygon fill="{colour}" points="{fmt(f)}">{move}</polygon>'
    total = f"{cal['totalContributions']:,} contributions in the last year"
    return svg(840, 350, total, body + text(28, 44, total, 20, weight=700))


def save(name, draw):
    for suffix, moving in (("", True), ("-still", False)):
        path = OUT / f"{name}{suffix}.svg"
        path.write_text(draw(moving), encoding="utf-8")
        print(f"{path.name}: {path.stat().st_size // 1024} KB")


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    if sys.argv[1:] != ["skyline"]:
        save("banner", banner)
        save("card-classifier", card_classifier)
        save("card-transformer", card_transformer)
        save("card-pipeline", card_pipeline)
    calendar = contributions()
    save("skyline", lambda moving: skyline(calendar, moving))
