#!/usr/bin/env python3
"""Builds every SVG used by the profile README.

Static art (hero, project cards, orbit map, headers) is drawn from the data
below. The telemetry panel is drawn from the GitHub GraphQL API when a
GITHUB_TOKEN is present (the daily workflow provides one).

    python scripts/build.py            # static art + telemetry placeholder
    GITHUB_TOKEN=... python scripts/build.py   # also pulls live numbers
"""
import datetime, json, math, os, random, textwrap, urllib.request
from xml.sax.saxutils import escape as esc

USER = os.environ.get("GH_USER", "moraine15")
OUT = os.path.join(os.path.dirname(__file__), "..", "assets")

# ── palette ────────────────────────────────────────────────────────────────
BG, PANEL, LINE = "#05060a", "#090b11", "#1d2233"
INK, MUTE, DIM = "#f4f6fb", "#97a1b6", "#586178"
AMBER, EMBER, PALE = "#f59e0b", "#fb923c", "#fde68a"
ICE, VIOLET, RED, MINT = "#7dd3fc", "#c4b5fd", "#f87171", "#86efac"
MONO = "ui-monospace,SFMono-Regular,'SF Mono',Menlo,Consolas,'Liberation Mono',monospace"
SANS = "-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif"
CALM = "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"

# ── content: edit here, then re-run ────────────────────────────────────────
NAME, SURNAME = "Pierce Josse", "Maximilliano Guntoro"
TAGLINES = [
    "I build systems, then try to break them.",
    "Raft in the browser. LSTMs on the IDX.",
    "TypeScript · Python · distributed systems · ML",
]
READOUTS = [("LOC", "06°14′S 106°59′E"), ("BASE", "BINUS UNIVERSITY"),
            ("FOCUS", "DISTRIBUTED SYSTEMS · ML")]
LINKS = [("portfolio", "PORTFOLIO"), ("linkedin", "LINKEDIN"),
         ("email", "EMAIL"), ("instagram", "INSTAGRAM")]
PROJECTS = [
    ("break-my-database", "TYPESCRIPT", "raft",
     "A replicated database that runs in your browser, built to be broken. "
     "Raft, a deterministic simulator and a linearizability checker.",
     ["raft", "simulation", "astro"]),
    ("stockpredictor", "PYTHON", "chart",
     "Stock price prediction with LSTM networks: real-time data, 12+ "
     "technical indicators and an interactive web interface.",
     ["lstm", "keras", "jupyter"]),
    ("dashboard-saham", "JAVASCRIPT", "candles",
     "Self-hosted dashboard for IDX stock analysis and personal finance. "
     "Your data stays on your machine.",
     ["idx", "self-hosted", "node"]),
    ("twitter-scraper", "PYTHON", "stream",
     "Harvests historical Twitter data with automatic rate-limit handling, "
     "smart pagination and direct Excel export.",
     ["scraping", "pagination", "xlsx"]),
    ("akj", "TYPESCRIPT", "keys",
     "Portfolio site and demo shop for a fictional gaming-peripheral brand, "
     "with auth and a serverless database. Live on Vercel.",
     ["astro", "clerk", "neon"]),
    ("luxurybrand", "HTML · CSS", "gem",
     "Fully responsive five-page website for the fashion brand "
     "“Christian Wijaya”, hand-written with no framework.",
     ["html5", "css3", "responsive"]),
]
ORBITS = [  # (label, colour, radius, seconds per turn, direction, items)
    ("WEB", AMBER, 226, 170, 1, ["TypeScript", "JavaScript", "React", "Next.js",
                                 "Astro", "Tailwind", "Node.js", "Laravel"]),
    ("QA · AUTOMATION", MINT, 170, 130, -1, ["WebdriverIO", "Selenium", "Appium", "Playwright",
                                             "Cucumber", "Allure", "BrowserStack", "LambdaTest"]),
    ("ML · DATA", ICE, 114, 100, 1, ["Python", "TensorFlow", "PyTorch",
                                     "scikit-learn", "pandas"]),
    ("TOOLS", VIOLET, 58, 70, -1, ["Git", "Figma", "MySQL"]),
]
SECTIONS = [("catalogue", "01", "CATALOGUE", "things I built"),
            ("orbit", "02", "ORBIT", "what I work with"),
            ("telemetry", "03", "TELEMETRY", "pulled from the GitHub API")]


def svg(w, h, body, css="", label=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" '
            f'width="{w}" height="{h}" role="img" aria-label="{esc(label)}">'
            f'<style>{css}{CALM}</style>{body}</svg>')


def save(name, content):
    with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
        f.write(content)


def text(x, y, s, size=12, fill=INK, font=MONO, weight=400, anchor="start",
         ls=0, extra=""):
    return (f'<text x="{x}" y="{y}" font-family="{font}" font-size="{size}" '
            f'font-weight="{weight}" fill="{fill}" text-anchor="{anchor}" '
            f'letter-spacing="{ls}" {extra}>{esc(s)}</text>')


def mix(a, b, t):
    pa = [int(a[i:i + 2], 16) for i in (1, 3, 5)]
    pb = [int(b[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(pa, pb))


def stars(w, h, n, seed):
    rnd = random.Random(seed)
    out = []
    for _ in range(n):
        x, y = rnd.uniform(0, w), rnd.uniform(0, h)
        r = rnd.choice([0.5, 0.6, 0.8, 1.0, 1.3])
        out.append(f'<circle class="s{rnd.randint(1, 3)}" cx="{x:.1f}" cy="{y:.1f}" '
                   f'r="{r}" fill="{rnd.choice([INK, INK, PALE, ICE])}" '
                   f'style="animation-delay:-{rnd.uniform(0, 6):.1f}s"/>')
    return "".join(out)


STAR_CSS = ("@keyframes tw{0%,100%{opacity:.15}50%{opacity:.9}}"
            ".s1{animation:tw 3.1s infinite}.s2{animation:tw 4.7s infinite}"
            ".s3{animation:tw 6.3s infinite}")
SPIN_CSS = ("@keyframes spin{to{transform:rotate(360deg)}}"
            "@keyframes nips{to{transform:rotate(-360deg)}}")


# ── hero ───────────────────────────────────────────────────────────────────
def disk():
    rings = []
    radii = [62, 72, 84, 98, 114, 132, 150]
    for i, r in enumerate(radii):
        t = i / (len(radii) - 1)
        col = mix("#fff3c4", "#b45309", t)
        dash = f"{r * 1.3:.0f} {r * .22:.0f} {r * .55:.0f} {r * .12:.0f}"
        rings.append(
            f'<g style="animation:spin {9 + i * 4}s linear infinite">'
            f'<circle r="{r}" fill="none" stroke="{col}" stroke-width="{8 - i * .8:.1f}" '
            f'stroke-dasharray="{dash}" stroke-linecap="round" opacity="{1 - t * .55:.2f}"/></g>')
    return "".join(rings)


def hero():
    W, H, cx, cy = 880, 340, 690, 168
    tf = f'translate({cx},{cy}) rotate(-12) scale(1,.26)'
    d = disk()
    css = STAR_CSS + SPIN_CSS + (
        "@keyframes cyc{0%{opacity:0}3%,30%{opacity:1}33.3%,100%{opacity:0}}"
        ".t{opacity:0;animation:cyc 12s infinite}"
        "@keyframes blink{50%{opacity:0}}.dot{animation:blink 1.6s steps(1) infinite}"
        "@keyframes halo{0%,100%{opacity:.75}50%{opacity:1}}.halo{animation:halo 5s ease-in-out infinite}")
    b = [f'<defs><radialGradient id="bg" cx="78%" cy="50%" r="75%">'
         f'<stop offset="0" stop-color="#1a1005"/><stop offset=".45" stop-color="#0a0a10"/>'
         f'<stop offset="1" stop-color="{BG}"/></radialGradient>'
         f'<filter id="glow" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="7"/></filter>'
         f'<filter id="soft" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="2.2"/></filter>'
         f'<clipPath id="front"><rect x="-200" y="0" width="400" height="200"/></clipPath>'
         f'<clipPath id="card"><rect width="{W}" height="{H}" rx="16"/></clipPath></defs>',
         f'<g clip-path="url(#card)"><rect width="{W}" height="{H}" fill="url(#bg)"/>',
         stars(W, H, 130, 15),
         # back of the disk, with glow
         f'<g transform="{tf}" filter="url(#glow)" opacity=".7">{d}</g>',
         f'<g transform="{tf}">{d}</g>',
         # lensed halo + event horizon
         f'<circle class="halo" cx="{cx}" cy="{cy}" r="53" fill="none" stroke="{AMBER}" stroke-width="10" filter="url(#glow)"/>',
         f'<circle cx="{cx}" cy="{cy}" r="50" fill="none" stroke="{EMBER}" stroke-width="5" filter="url(#soft)"/>',
         f'<circle cx="{cx}" cy="{cy}" r="46" fill="#000"/>',
         f'<circle cx="{cx}" cy="{cy}" r="46.5" fill="none" stroke="#ffe9a8" stroke-width="1.2"/>',
         # front of the disk crosses the horizon
         f'<g transform="{tf}"><g clip-path="url(#front)">{d}</g></g>',
         # copy
         f'<circle class="dot" cx="52" cy="62" r="3" fill="{AMBER}"/>',
         text(64, 66, f"SIGNAL ACQUIRED — {USER.upper()}", 10.5, AMBER, ls=3),
         text(46, 132, NAME, 58, INK, SANS, 800, ls=-1.5),
         text(48, 166, SURNAME, 21, MUTE, SANS, 400),
         f'<rect x="48" y="188" width="28" height="2" fill="{AMBER}"/>']
    for i, t in enumerate(TAGLINES):
        b.append(text(48, 222, t, 14.5, PALE, extra=f'class="t" style="animation-delay:{i * 4}s"'))
    x = 48
    for lab, val in READOUTS:
        b.append(text(x, 278, lab, 8.5, DIM, ls=2.5))
        b.append(text(x, 296, val, 11.5, INK, ls=.5))
        x += len(val) * 7.4 + 34
    # frame ticks
    for (px, py, dx, dy) in [(14, 14, 1, 1), (W - 14, 14, -1, 1), (14, H - 14, 1, -1), (W - 14, H - 14, -1, -1)]:
        b.append(f'<path d="M{px + 12 * dx} {py}H{px}V{py + 12 * dy}" fill="none" stroke="{DIM}" stroke-width="1"/>')
    b.append(f'</g><rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="16" fill="none" stroke="{LINE}"/>')
    save("hero.svg", svg(W, H, "".join(b), css,
                         f"{NAME} {SURNAME}. {TAGLINES[0]} Based in Bekasi, Indonesia; BINUS University."))


# ── link pills ─────────────────────────────────────────────────────────────
def pills():
    for slug, lab in LINKS:
        w = round(len(lab) * 8.2 + 58)
        b = (f'<rect x=".5" y=".5" width="{w - 1}" height="33" rx="17" fill="{PANEL}" stroke="{LINE}"/>'
             f'<circle cx="17" cy="17" r="3" fill="{AMBER}"/>'
             + text(29, 21, lab, 11, INK, ls=1.6)
             + text(w - 14, 21, "↗", 11, AMBER, anchor="end"))
        save(f"link-{slug}.svg", svg(w, 34, b, label=lab.title()))


# ── section headers ────────────────────────────────────────────────────────
def sections():
    for slug, num, title, sub in SECTIONS:
        tw = len(title) * 12.2
        x2 = 84 + tw + 14
        sx = x2 + len(sub) * 6.7 + 16
        css = "@keyframes run{from{transform:translateX(0)}to{transform:translateX(%dpx)}}.b{animation:run 6s linear infinite}" % (860 - sx)
        b = (text(4, 30, num, 12, AMBER, ls=1)
             + f'<rect x="30" y="25" width="40" height="1.5" fill="{AMBER}"/>'
             + text(84, 31, title, 15, INK, MONO, 700, ls=3.2)
             + text(x2, 30, sub, 11, DIM)
             + f'<rect x="{sx:.0f}" y="26" width="{876 - sx:.0f}" height="1" fill="{LINE}"/>'
             + f'<rect class="b" x="{sx:.0f}" y="25" width="16" height="3" rx="1.5" fill="{AMBER}" opacity=".8"/>')
        save(f"sec-{slug}.svg", svg(880, 48, b, css, f"{title}: {sub}"))


# ── project cards ──────────────────────────────────────────────────────────
def g_raft():
    pts = [(40 * math.sin(i * 2 * math.pi / 5), -40 * math.cos(i * 2 * math.pi / 5)) for i in range(5)]
    b = []
    for i in range(5):
        for j in range(i + 1, 5):
            b.append(f'<line x1="{pts[i][0]:.1f}" y1="{pts[i][1]:.1f}" x2="{pts[j][0]:.1f}" y2="{pts[j][1]:.1f}" stroke="#2a3145"/>')
    for i in range(1, 5):
        if i == 3:
            continue
        b.append(f'<circle r="2.6" fill="{PALE}"><animateMotion dur="2.4s" begin="{i * .25}s" repeatCount="indefinite" '
                 f'path="M{pts[0][0]:.1f} {pts[0][1]:.1f}L{pts[i][0]:.1f} {pts[i][1]:.1f}"/>'
                 f'<animate attributeName="opacity" values="0;1;1;0" dur="2.4s" begin="{i * .25}s" repeatCount="indefinite"/></circle>')
    for i, (x, y) in enumerate(pts):
        if i == 0:
            b.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="9" fill="none" stroke="{AMBER}">'
                     f'<animate attributeName="r" values="9;17" dur="2.4s" repeatCount="indefinite"/>'
                     f'<animate attributeName="opacity" values=".9;0" dur="2.4s" repeatCount="indefinite"/></circle>'
                     f'<circle cx="{x:.1f}" cy="{y:.1f}" r="8" fill="{AMBER}"/>')
        elif i == 3:
            b.append(f'<g><animate attributeName="opacity" values="1;1;.25;1;.25;1" dur="3s" repeatCount="indefinite"/>'
                     f'<circle cx="{x:.1f}" cy="{y:.1f}" r="7.5" fill="{PANEL}" stroke="{RED}" stroke-width="1.5"/>'
                     f'<path d="M{x - 3:.1f} {y - 3:.1f}l6 6m0-6l-6 6" stroke="{RED}" stroke-width="1.5"/></g>')
        else:
            b.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="7.5" fill="{PANEL}" stroke="{MUTE}" stroke-width="1.5"/>')
    return "".join(b)


def g_chart():
    p = "M-48 30L-36 18L-26 24L-14 4L-4 10L8 -12L18 -4L28 -22"
    return (f'<path d="M-50 -40V38H50" fill="none" stroke="#2a3145"/>'
            + "".join(f'<line x1="-50" x2="50" y1="{y}" y2="{y}" stroke="#151927"/>' for y in (-20, 0, 20))
            + f'<path d="{p}" fill="none" stroke="{AMBER}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round" '
              f'stroke-dasharray="150" stroke-dashoffset="150">'
              f'<animate attributeName="stroke-dashoffset" values="150;0;0;0" keyTimes="0;.5;.95;1" dur="5s" repeatCount="indefinite"/></path>'
            + f'<path d="M28 -22L48 -36" fill="none" stroke="{ICE}" stroke-width="2" stroke-dasharray="3 4" stroke-linecap="round">'
              f'<animate attributeName="opacity" values="0;0;1;1;0" keyTimes="0;.5;.62;.95;1" dur="5s" repeatCount="indefinite"/></path>'
            + f'<circle cx="28" cy="-22" r="3" fill="{PALE}"><animate attributeName="opacity" values="0;0;1;1;0" keyTimes="0;.48;.5;.95;1" dur="5s" repeatCount="indefinite"/></circle>')


def g_candles():
    data = [(18, 30, 1), (26, 40, 1), (20, 36, 0), (34, 50, 1), (28, 44, 0), (44, 62, 1), (52, 74, 1)]
    b = [f'<line x1="-50" x2="50" y1="38" y2="38" stroke="#2a3145"/>']
    for i, (body, wick, up) in enumerate(data):
        x = -42 + i * 14
        col = AMBER if up else DIM
        base = 34 - i * 3 if up else 34 - i * 3 + 4
        b.append(f'<g class="c" style="animation-delay:{i * .18}s">'
                 f'<line x1="{x}" x2="{x}" y1="{base - wick}" y2="{base}" stroke="{col}"/>'
                 f'<rect x="{x - 4}" y="{base - body - (wick - body) / 2:.0f}" width="8" height="{body}" rx="1" fill="{col}"/></g>')
    return "".join(b)


def g_stream():
    b = []
    for i in range(4):
        y = -27 + i * 18
        b.append(f'<rect x="-52" y="{y}" width="26" height="5" rx="2.5" fill="{MUTE}">'
                 f'<animate attributeName="x" values="-52;-14" dur="1.8s" begin="{i * .3}s" repeatCount="indefinite"/>'
                 f'<animate attributeName="opacity" values="0;1;0" dur="1.8s" begin="{i * .3}s" repeatCount="indefinite"/></rect>')
    k = 0
    for r in range(4):
        for c in range(3):
            b.append(f'<rect x="{6 + c * 16}" y="{-33 + r * 18}" width="13" height="13" rx="2" fill="{PANEL}" stroke="#2a3145"/>'
                     f'<rect class="cell" x="{6 + c * 16}" y="{-33 + r * 18}" width="13" height="13" rx="2" fill="{AMBER}" style="animation-delay:{k * .25}s"/>')
            k += 1
    return "".join(b)


def g_keys():
    b = []
    for r in range(4):
        for c in range(6):
            x, y = -50 + c * 17 + (r % 2) * 4, -32 + r * 17
            w = 14
            if r == 3 and c in (1, 2, 3, 4):
                if c != 1:
                    continue
                w = 65
            b.append(f'<rect x="{x}" y="{y}" width="{w}" height="14" rx="3" fill="{PANEL}" stroke="#2a3145"/>'
                     f'<rect class="key" x="{x}" y="{y}" width="{w}" height="14" rx="3" fill="{AMBER}" style="animation-delay:{(c + r) * .14:.2f}s"/>')
    return "".join(b)


def g_gem():
    top = [(-34, -10), (-18, -34), (18, -34), (34, -10)]
    mid = [(-12, -10), (12, -10)]
    tip = (0, 40)
    facets = [[top[0], top[1], mid[0]], [top[1], top[2], mid[1], mid[0]], [top[2], top[3], mid[1]],
              [top[0], mid[0], tip], [mid[0], mid[1], tip], [mid[1], top[3], tip]]
    b = []
    for i, f in enumerate(facets):
        pts = " ".join(f"{x},{y}" for x, y in f)
        b.append(f'<polygon class="fac" points="{pts}" fill="{PALE}" stroke="{AMBER}" stroke-width="1.2" stroke-linejoin="round" style="animation-delay:{i * .4}s"/>')
    b.append(f'<path d="M40 -38l2.5 6 6 2.5-6 2.5-2.5 6-2.5-6-6-2.5 6-2.5z" fill="{PALE}"><animate attributeName="opacity" values="0;1;0" dur="2.4s" repeatCount="indefinite"/></path>')
    return "".join(b)


GLYPHS = {"raft": g_raft, "chart": g_chart, "candles": g_candles,
          "stream": g_stream, "keys": g_keys, "gem": g_gem}
CARD_CSS = ("@keyframes grow{0%,100%{transform:scaleY(.55)}50%{transform:scaleY(1)}}"
            ".c{transform-box:fill-box;transform-origin:50% 100%;animation:grow 3.2s ease-in-out infinite}"
            "@keyframes fill{0%,10%{opacity:0}20%,80%{opacity:.9}100%{opacity:0}}"
            ".cell{opacity:0;animation:fill 4s infinite}"
            "@keyframes wave{0%,100%{opacity:0}12%{opacity:.95}30%{opacity:0}}"
            ".key{opacity:0;animation:wave 2.6s infinite}"
            "@keyframes fac{0%,100%{fill-opacity:.03}50%{fill-opacity:.4}}"
            ".fac{animation:fac 2.4s ease-in-out infinite}")


def cards():
    W, H = 432, 236
    for i, (name, lang, glyph, desc, tags) in enumerate(PROJECTS, 1):
        b = [f'<defs><radialGradient id="g" cx="82%" cy="42%" r="55%"><stop offset="0" stop-color="#1a1207"/>'
             f'<stop offset="1" stop-color="{PANEL}"/></radialGradient></defs>',
             f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="14" fill="url(#g)" stroke="{LINE}"/>',
             text(22, 34, f"OBJ-{i:02d}", 10, AMBER, ls=2.2),
             text(78, 34, f"· {lang}", 10, DIM, ls=1.6),
             text(W - 22, 35, "↗", 13, MUTE, anchor="end"),
             text(22, 70, name, 21, INK, SANS, 700, ls=-.3)]
        for k, line in enumerate(textwrap.wrap(desc, 39)):
            b.append(text(22, 96 + k * 18, line, 12.5, MUTE, SANS))
        x = 22
        for t in tags:
            w = len(t) * 6.2 + 18
            b.append(f'<rect x="{x}" y="196" width="{w:.0f}" height="20" rx="10" fill="none" stroke="{LINE}"/>')
            b.append(text(x + w / 2, 209.5, t, 10, PALE, anchor="middle"))
            x += w + 7
        b.append(f'<g transform="translate(352,112)">{GLYPHS[glyph]()}</g>')
        save(f"card-{name}.svg", svg(W, H, "".join(b), CARD_CSS, f"{name}: {desc}"))


# ── orbit map ──────────────────────────────────────────────────────────────
def orbit():
    W, H, cx, cy = 880, 520, 440, 260
    b = [f'<defs><clipPath id="c"><rect width="{W}" height="{H}" rx="16"/></clipPath>'
         f'<radialGradient id="bg" cx="50%" cy="50%" r="60%"><stop offset="0" stop-color="#140d05"/>'
         f'<stop offset=".5" stop-color="#08090e"/><stop offset="1" stop-color="{BG}"/></radialGradient>'
         f'<filter id="glow" x="-80%" y="-80%" width="260%" height="260%"><feGaussianBlur stdDeviation="6"/></filter></defs>',
         f'<g clip-path="url(#c)"><rect width="{W}" height="{H}" fill="url(#bg)"/>', stars(W, H, 110, 7),
         f'<g transform="translate({cx},{cy})">']
    total = 0
    for lab, col, r, dur, direction, items in ORBITS:
        total += len(items)
        fwd, back = ("spin", "nips") if direction > 0 else ("nips", "spin")
        b.append(f'<circle r="{r}" fill="none" stroke="{col}" stroke-opacity=".28" stroke-dasharray="2 6"/>')
        b.append(f'<g style="animation:{fwd} {dur}s linear infinite">')
        for i, it in enumerate(items):
            a = 360 * i / len(items) + (r % 37)
            w = len(it) * 6.7 + 20
            b.append(f'<g transform="rotate({a:.1f}) translate({r},0)"><g style="animation:{back} {dur}s linear infinite">'
                     f'<g transform="rotate({-a:.1f})"><rect x="{-w / 2:.1f}" y="-11" width="{w:.1f}" height="22" rx="11" fill="#0b0e15" stroke="{col}" stroke-opacity=".8"/>'
                     + text(0, 4, it, 11, INK, anchor="middle") + '</g></g></g>')
        b.append('</g>')
    b.append(f'<circle r="20" fill="none" stroke="{AMBER}" stroke-width="7" filter="url(#glow)"/>'
             f'<circle r="16" fill="#000" stroke="#ffe9a8" stroke-width="1.2"/></g>')
    # side notes
    for k, (n, lab) in enumerate([(total, "TECHNOLOGIES"), (len(ORBITS), "ORBITS"), (0, "BADGES")]):
        b.append(text(34, 56 + k * 58, f"{n:02d}", 26, INK, SANS, 800))
        b.append(text(34, 73 + k * 58, lab, 8.5, DIM, ls=2.4))
    for k, (lab, col, r, dur, direction, items) in enumerate(ORBITS):
        y = H - 104 + k * 22
        b.append(f'<circle cx="{W - 190}" cy="{y - 4}" r="4" fill="none" stroke="{col}" stroke-width="1.6"/>')
        b.append(text(W - 176, y, lab, 10, INK, ls=1.4))
        b.append(text(W - 34, y, f"{len(items):02d}", 10, DIM, anchor="end"))
    b.append(f'</g><rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="16" fill="none" stroke="{LINE}"/>')
    desc = "; ".join(f"{lab}: {', '.join(items)}" for lab, _, _, _, _, items in ORBITS)
    save("orbit.svg", svg(W, H, "".join(b), STAR_CSS + SPIN_CSS, "Tech stack. " + desc))


# ── telemetry (live data) ──────────────────────────────────────────────────
QUERY = """query($login:String!){user(login:$login){
 followers{totalCount}
 repositories(first:100,ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC){
  totalCount nodes{stargazerCount languages(first:10,orderBy:{field:SIZE,direction:DESC}){
   edges{size node{name color}}}}}
 contributionsCollection{contributionCalendar{totalContributions
  weeks{contributionDays{contributionCount}}}}}}"""


def fetch():
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        return None
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": USER}}).encode(),
        headers={"Authorization": f"bearer {token}", "User-Agent": USER})
    u = json.load(urllib.request.urlopen(req, timeout=30))["data"]["user"]
    langs = {}
    for repo in u["repositories"]["nodes"]:
        for e in repo["languages"]["edges"]:
            n = e["node"]
            cur = langs.setdefault(n["name"], [0, n["color"] or MUTE])
            cur[0] += e["size"]
    cal = u["contributionsCollection"]["contributionCalendar"]
    return {
        "contributions": cal["totalContributions"],
        "weeks": [sum(d["contributionCount"] for d in w["contributionDays"]) for w in cal["weeks"]],
        "repos": u["repositories"]["totalCount"],
        "stars": sum(r["stargazerCount"] for r in u["repositories"]["nodes"]),
        "followers": u["followers"]["totalCount"],
        "langs": sorted(([k, v[0], v[1]] for k, v in langs.items()), key=lambda x: -x[1])[:6],
        "synced": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
    }


def telemetry(d):
    W, H = 880, 262
    css = ("@keyframes up{from{transform:scaleY(0)}to{transform:scaleY(1)}}"
           ".bar{transform-box:fill-box;transform-origin:50% 100%;animation:up .9s cubic-bezier(.2,.8,.2,1) both}"
           "@keyframes scan{0%{transform:translateX(0);opacity:0}10%,90%{opacity:.7}100%{transform:translateX(520px);opacity:0}}"
           ".scan{animation:scan 5s linear infinite}"
           "@keyframes blink{50%{opacity:.2}}.wait{animation:blink 1.6s infinite}")
    b = [f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="16" fill="{PANEL}" stroke="{LINE}"/>']
    if not d:
        b.append(text(W / 2, 122, "AWAITING FIRST SYNC", 15, AMBER, anchor="middle", ls=4, extra='class="wait"'))
        b.append(text(W / 2, 148, "Run the “Build profile” workflow once to pull live numbers.", 11.5, MUTE, SANS, anchor="middle"))
        save("telemetry.svg", svg(W, H, "".join(b), css, "Telemetry: awaiting first sync"))
        return
    stats = [("CONTRIBUTIONS · 1Y", d["contributions"]), ("PUBLIC REPOS", d["repos"]),
             ("STARS EARNED", d["stars"]), ("FOLLOWERS", d["followers"])]
    for i, (lab, val) in enumerate(stats):
        x, y = 34 + (i % 2) * 138, 58 + (i // 2) * 70
        b.append(text(x, y, f"{val:,}", 30, INK, SANS, 800, ls=-.5))
        b.append(text(x, y + 17, lab, 8.5, DIM, ls=1.8))
    # weekly spectrum
    x0, y0, bw, hmax = 326, 150, 520, 96
    weeks = d["weeks"][-53:]
    peak = max(weeks + [1])
    step = bw / len(weeks)
    b.append(text(x0, 38, f"WEEKLY SIGNAL · {len(weeks)} WEEKS", 8.5, DIM, ls=2))
    b.append(text(x0 + bw, 38, f"PEAK {peak}/WK", 8.5, AMBER, anchor="end", ls=2))
    b.append(f'<line x1="{x0}" x2="{x0 + bw}" y1="{y0 + .5}" y2="{y0 + .5}" stroke="{LINE}"/>')
    for i, v in enumerate(weeks):
        h = max(2, hmax * v / peak)
        col = mix("#6b3d06", PALE, (v / peak) ** .7) if v else "#1a1f2e"
        b.append(f'<rect class="bar" x="{x0 + i * step + 1.2:.1f}" y="{y0 - h:.1f}" width="{step - 2.4:.1f}" height="{h:.1f}" rx="1.5" fill="{col}" style="animation-delay:{i * .018:.2f}s"/>')
    b.append(f'<rect class="scan" x="{x0}" y="{y0 - hmax}" width="1.5" height="{hmax}" fill="{ICE}"/>')
    # languages
    tot = sum(l[1] for l in d["langs"]) or 1
    x, lx = 34.0, 34.0
    b.append(text(34, 190, "LANGUAGES BY BYTES", 8.5, DIM, ls=2))
    b.append(f'<clipPath id="lb"><rect x="34" y="200" width="812" height="8" rx="4"/></clipPath><g clip-path="url(#lb)">')
    for name, size, col in d["langs"]:
        w = 812 * size / tot
        b.append(f'<rect x="{x:.1f}" y="200" width="{w + .5:.1f}" height="8" fill="{col}"/>')
        x += w
    b.append('</g>')
    for name, size, col in d["langs"]:
        lab = f"{name} {100 * size / tot:.0f}%"
        b.append(f'<circle cx="{lx + 4:.0f}" cy="228" r="4" fill="{col}"/>')
        b.append(text(lx + 14, 232, lab, 10.5, MUTE))
        lx += len(lab) * 6.4 + 34
    b.append(text(W - 34, 232, f"SYNC {d['synced']}", 8.5, DIM, anchor="end", ls=1.5))
    save("telemetry.svg", svg(W, H, "".join(b), css,
                              f"{d['contributions']} contributions in the last year, {d['repos']} public repos, "
                              f"{d['stars']} stars, {d['followers']} followers."))


# ── footer ─────────────────────────────────────────────────────────────────
def footer():
    W, H = 880, 64
    pts = "M0 32" + "".join(f"L{x} {32 + (0 if not 330 < x < 550 else 14 * math.sin((x - 330) / 9) * math.sin((x - 330) / 70 * math.pi / 3.14)):.1f}" for x in range(0, W + 1, 4))
    css = "@keyframes flow{to{stroke-dashoffset:-48}}.w{animation:flow 2s linear infinite}"
    b = (f'<path class="w" d="{pts}" fill="none" stroke="{AMBER}" stroke-opacity=".7" stroke-width="1.2" stroke-dasharray="20 4"/>'
         + text(W / 2, 60, "END OF TRANSMISSION", 8.5, DIM, anchor="middle", ls=4))
    save("footer.svg", svg(W, H, b, css, "End of transmission"))


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    hero(); pills(); sections(); cards(); orbit(); footer()
    try:
        data = json.loads(os.environ["TELEMETRY_MOCK"]) if os.environ.get("TELEMETRY_MOCK") else fetch()
    except Exception as e:  # API hiccup: keep yesterday's panel
        print("telemetry fetch failed:", e)
        data = None
    if data or not os.path.exists(os.path.join(OUT, "telemetry.svg")):
        telemetry(data)
    print("built", len(os.listdir(OUT)), "files in assets/")
