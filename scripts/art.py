import datetime
import json
import math
import pathlib

HERE = pathlib.Path(__file__).parent
OUT = HERE.parent / "assets"
FONT = json.loads((HERE / "glyphs.json").read_text())
ICONS = json.loads((HERE / "icons.json").read_text())
FACE = json.loads((HERE / "portrait.json").read_text())
STATS = json.loads((HERE / "stats.json").read_text())

THEMES = {
    "dark": {
        "text": "#F2EEFF", "sub": "#B7ADD6", "accent": "#C8B8FF", "primary": "#7C5CFF",
        "panel": "#1B1433", "tile": "#2A1F4A", "line": "#3A2C66", "deep": "#4A35A0", "on": "#0F0B1E",
    },
    "light": {
        "text": "#0F0B1E", "sub": "#5A5176", "accent": "#5B3BE0", "primary": "#7C5CFF",
        "panel": "#F2EEFF", "tile": "#E3DAFF", "line": "#D3C6FF", "deep": "#4A35A0", "on": "#F2EEFF",
    },
}
WEEKS = 16


def n(v):
    s = f"{v:.1f}"
    return s[:-2] if s.endswith(".0") else s


def width(text, size, weight, track=0):
    f = FONT[str(weight)]
    total = sum(f["g"][c][0] for c in text) + sum(f["k"].get(a + b, 0) for a, b in zip(text, text[1:]))
    return total * size / f["upm"] + track * len(text)


def outline(text, x, y, size, weight, anchor="start", track=0):
    f = FONT[str(weight)]
    s = size / f["upm"]
    w = width(text, size, weight, track)
    x -= {"start": 0, "middle": w / 2, "end": w}[anchor]
    d = []
    for i, c in enumerate(text):
        adv, cmds = f["g"][c]
        for op, *p in cmds:
            d.append(op + " ".join(n(x + v * s) if j % 2 == 0 else n(y - v * s) for j, v in enumerate(p)))
        x += (adv + f["k"].get(text[i:i + 2], 0)) * s + track
    return "".join(d)


def T(text, x, y, size, weight, fill, anchor="start", track=0):
    return f'<path fill="{fill}" d="{outline(text, x, y, size, weight, anchor, track)}"/>'


def icon(name, x, y, size, fill, extra=""):
    box, d = ICONS[name]
    return f'<path fill="{fill}" transform="translate({n(x)} {n(y)}) scale({size / box:.4f})" d="{d}"{extra}/>'


def wrap(text, size, weight, limit):
    rows, row = [], ""
    for word in text.split():
        trial = f"{row} {word}".strip()
        if width(trial, size, weight) > limit and row:
            rows.append(row)
            row = word
        else:
            row = trial
    return rows + [row]


def svg(w, h, label, body, css=""):
    calm = "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"
    style = f"<style>{css}{calm}</style>" if css else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{n(w)}" height="{n(h)}" viewBox="0 0 {n(w)} {n(h)}" '
            f'role="img" aria-label="{label}">{style}{body}</svg>')


def save(name, theme, content):
    (OUT / f"{name}-{theme}.svg").write_text(content)


def mix(a, b, t):
    p = [int(a[i:i + 2], 16) for i in (1, 3, 5)]
    q = [int(b[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(u + (v - u) * t):02x}" for u, v in zip(p, q))


def face(theme):
    groups = {}
    for y, row in enumerate(FACE["t"]):
        for x, v in enumerate(row):
            if v < 0:
                continue
            if theme == "dark":
                s = .30 + .62 * v ** .8
                c = "#5B43B8" if v < .24 else "#7C5CFF" if v < .44 else "#C8B8FF" if v < .74 else "#F2EEFF"
            else:
                k = 1 - v
                s = .22 + .74 * k ** .9
                c = "#1B1333" if k > .74 else "#3B2C73" if k > .56 else "#7C5CFF" if k > .28 else "#A894F5"
            groups.setdefault((c, round(round(s * 8) / 8, 3)), []).append((x, y))
    out = []
    for (c, s), pts in sorted(groups.items()):
        px, py = pts[0]
        d = f"M{px} {py}h0"
        for x, y in pts[1:]:
            d += f"m{x - px} {y - py}h0".replace(" -", "-")
            px, py = x, y
        out.append(f'<path stroke="{c}" stroke-width="{s}" d="{d}"/>')
    return f'<g fill="none" stroke-linecap="round">{"".join(out)}</g>'


def name3d(x, y, size, c, theme, depth):
    d = outline("Akshat", x, y, size, 800, track=-size * .02)
    w = width("Akshat", size, 800, -size * .02)
    tm = outline("TM", x + w + size * .07, y - size * .435, size * .36, 800)
    steps = 12
    far, near = ("#2A1F4A", "#7C5CFF") if theme == "dark" else ("#C8B8FF", "#7C5CFF")
    layers = []
    for i in range(steps, 0, -1):
        o = depth * i / steps
        layers.append(f'<use href="#nm" class="x" fill="{mix(near, far, (i - 1) / (steps - 1))}" '
                      f'style="transform:translate({n(o)}px,{n(o)}px)"/>')
    return (f'<defs><path id="nm" d="{d}"/></defs>{"".join(layers)}<use href="#nm" fill="{c["text"]}"/>'
            f'<path fill="{c["primary"]}" d="{tm}"/>')


def figures():
    return [
        (f'{STATS["contributions"]:,}', "contributions in 12 months"),
        (f'{STATS["pulls"]:,}', "pull requests"),
        (f'{STATS["repos"]:,}', "public repos"),
        (f'{STATS["stars"]:,}', "stars"),
    ]


HERO_CSS = (
    ".x{animation:push .9s cubic-bezier(.16,1,.3,1) .25s both}@keyframes push{from{transform:translate(0,0)}}"
    ".r{animation:scan 1.7s cubic-bezier(.33,1,.68,1) both}@keyframes scan{from{transform:translateY(-100%)}}"
    ".r{transform-box:fill-box}"
    ".b{animation:drop 1.7s cubic-bezier(.33,1,.68,1) both}@keyframes drop{from{transform:translateY(0);opacity:1}90%{opacity:1}to{opacity:0}}"
    ".o{transform-box:fill-box;transform-origin:center;animation:turn 60s linear infinite}@keyframes turn{to{transform:rotate(360deg)}}"
)
HERO_ALT = ("Hi, I'm Akshat TM. I train models and build the apps around them. "
            "Third-year CSE student at LPU, looking for an SDE internship.")
LEAD = "I train models and build the apps around them."
NOTE = "Third-year CSE student at LPU, looking for an SDE internship."


def portrait(x, y, w, c, theme):
    s = w / FACE["w"]
    h = FACE["h"] * s
    cx, cy, r = x + w * .47, y + h * .45, w * .47
    arcs = (f'<g class="o"><circle cx="{n(cx)}" cy="{n(cy)}" r="{n(r)}" fill="none" stroke="{c["line"]}" stroke-width="1.5"/>'
            f'<circle cx="{n(cx)}" cy="{n(cy)}" r="{n(r)}" fill="none" stroke="{c["primary"]}" stroke-width="2.5" stroke-linecap="round" '
            f'stroke-dasharray="{n(r * .7)} {n(r * 1.39)}"/></g>')
    return (f'<clipPath id="flat"><rect x="{n(x - 40)}" y="{n(y - 40)}" width="{n(w + 80)}" height="{n(40 + h * .7)}"/></clipPath>'
            f'<clipPath id="rv"><rect class="r" x="{n(x)}" y="{n(y)}" width="{n(w)}" height="{n(h + 2)}"/></clipPath>'
            f'<g clip-path="url(#flat)">{arcs}</g>'
            f'<g clip-path="url(#rv)"><g transform="translate({n(x)} {n(y + s / 2)}) scale({s:.4f})">{face(theme)}</g></g>'
            f'<rect class="b" style="transform:translateY({n(h)}px)" opacity="0" x="{n(x)}" y="{n(y)}" width="{n(w)}" height="2" fill="{c["accent"]}"/>')


def hero(theme):
    c = THEMES[theme]
    b = portrait(456, 16, 352, c, theme)
    b += T("Hi, I'm", 8, 104, 30, 500, c["accent"])
    b += name3d(6, 208, 118, c, theme, 11)
    for i, row in enumerate(wrap(LEAD, 24, 700, 400)):
        b += T(row, 8, 270 + i * 31, 24, 700, c["text"])
    for i, row in enumerate(wrap(NOTE, 17, 400, 350)):
        b += T(row, 8, 336 + i * 25, 17, 400, c["sub"])
    b += f'<path stroke="{c["line"]}" stroke-width="1.5" d="M8 378H816"/>'
    x = 8
    for value, label in figures():
        b += T(value, x, 418, 28, 800, c["text"]) + T(label, x, 442, 15, 400, c["sub"])
        x += 224 if label.startswith("contrib") else 202
    save("hero", theme, svg(824, 472, HERO_ALT, b, HERO_CSS))

    b = T("Hi, I'm", 8, 38, 24, 500, c["accent"])
    b += name3d(6, 122, 104, c, theme, 9)
    for i, row in enumerate(wrap(LEAD, 23, 700, 390)):
        b += T(row, 8, 178 + i * 30, 23, 700, c["text"])
    for i, row in enumerate(wrap(NOTE, 17, 400, 380)):
        b += T(row, 8, 242 + i * 25, 17, 400, c["sub"])
    b += portrait(44, 300, 330, c, theme)
    base = 300 + 330 * FACE["h"] / FACE["w"]
    b += f'<path stroke="{c["line"]}" stroke-width="1.5" d="M8 {n(base)}H412"/>'
    for i, (value, label) in enumerate(figures()):
        x, y = 8 + 214 * (i % 2), base + 42 + 66 * (i // 2)
        b += T(value, x, y, 28, 800, c["text"]) + T(label, x, y + 23, 16, 400, c["sub"])
    save("hero-small", theme, svg(420, base + 156, HERO_ALT, b, HERO_CSS))


LINKS = [
    ("portfolio", "Portfolio", "globe-hemisphere-east"),
    ("resume", "Resume", "file-text"),
    ("linkedin", "LinkedIn", "linkedin-logo"),
    ("email", "Email", "envelope-simple"),
    ("leetcode", "LeetCode", "leetcode"),
    ("huggingface", "Hugging Face", "huggingface"),
]


def links(theme):
    c = THEMES[theme]
    for key, label, mark in LINKS:
        main = key == "resume"
        w = 14 + 20 + 8 + width(label, 16, 700) + 16
        ink = "#FFFFFF" if main else c["text"]
        fill = "#6A48F2" if main else c["panel"]
        b = f'<rect y="4" width="{n(w)}" height="42" rx="10" fill="{fill}"/>'
        b += icon(mark, 14, 15, 20, ink if main else c["accent"]) + T(label, 42, 30.5, 16, 700, ink)
        save(f"link-{key}", theme, svg(w, 50, label, b))


def scene_vidura(c, theme):
    page = "#F2EEFF" if theme == "dark" else "#FFFFFF"
    ink = "#B9A9F2"
    b = ""
    for dx, r, o in ((-34, -9, .35), (32, 8, .35)):
        b += f'<rect x="{146 + dx}" y="24" width="96" height="130" rx="6" fill="{c["primary"]}" opacity="{o}" transform="rotate({r} {194 + dx} 90)"/>'
    b += f'<rect x="140" y="14" width="108" height="146" rx="7" fill="{page}"/>'
    rows = [62, 84, 76, 84, 50, 84, 70, 84, 40]
    for i, w in enumerate(rows):
        hit = i == 4
        b += f'<rect x="152" y="{28 + i * 13}" width="{w}" height="5" rx="2.5" fill="{"#7C5CFF" if hit else ink}"/>'
    b += f'<circle cx="222" cy="82.5" r="13" fill="#7C5CFF"/>' + icon("flag", 214.5, 75, 15, "#FFFFFF")
    b += (f'<g class="v"><rect x="112" y="18" width="164" height="30" rx="4" fill="#7C5CFF" opacity=".16"/>'
          f'<path stroke="#7C5CFF" stroke-width="2.5" stroke-linecap="round" d="M108 48H280"/></g>')
    return b, ".v{animation:v 5s ease-in-out infinite alternate}@keyframes v{to{transform:translateY(98px)}}"


def scene_chess(c, theme):
    b = ""
    q = 48.5
    for r in range(4):
        for k in range(8):
            if (r + k) % 2:
                b += f'<rect x="{n(k * q)}" y="{n(r * q - 12)}" width="{q}" height="{q}" fill="{c["tile"]}"/>'
    def mid(k, r):
        return k * q + q / 2, r * q - 12 + q / 2
    start = (3, 2)
    for k, r in ((1, 1), (1, 3), (2, 0), (4, 0), (5, 1), (5, 3)):
        x, y = mid(k, r)
        b += f'<circle cx="{n(x)}" cy="{n(y)}" r="6" fill="{c["primary"]}"/>'
    x, y = mid(*start)
    hop = f"{n(2 * q)}px,{n(-q)}px"
    b += f'<g class="k">{icon("knight", x - 22, y - 22, 44, c["text"])}</g>'
    css = (".k{animation:k 6s cubic-bezier(.65,0,.35,1) infinite}@keyframes k{0%,35%{transform:translate(0,0)}"
           f"45%,85%{{transform:translate({hop})}}95%,100%{{transform:translate(0,0)}}}}")
    return b, css


def scene_udgam(c, theme):
    b = ""
    for i in range(6):
        y = 22 + i * 27
        d = f"M-20 {y}" + "".join(f"q12 {-5 if (j + i) % 2 else 5} 24 0" for j in range(19))
        b += f'<path fill="none" stroke="{c["tile"]}" stroke-width="2" d="{d}"/>'
    slick = "#0A0716" if theme == "dark" else "#2A1F4A"
    b += (f'<path fill="{slick}" stroke="{c["primary"]}" stroke-width="1.5" d="M262 58c14-18 44-20 60-8 14 10 36 6 40 24 4 20-20 24-28 38-10 16-38 18-52 6'
          'C268 106 246 104 244 88c-1-14 10-18 18-30Z"/>')
    pts = []
    for i in range(11):
        t = i / 10
        pts.append((248 - 142 * t, 92 + 22 * math.sin(t * 3.6) + 14 * t))
    css = ""
    for i, (x, y) in enumerate(pts):
        r = 4.6 - i * .22
        b += f'<circle class="d" style="animation-delay:{i * .16:.2f}s" cx="{n(x)}" cy="{n(y)}" r="{n(r)}" fill="{c["primary"]}"/>'
    x, y = pts[-1]
    b += f'<circle cx="72" cy="{n(y - 10)}" r="31" fill="none" stroke="{c["accent"]}" stroke-width="2" stroke-dasharray="6 7"/>'
    b += icon("boat", 51, y - 32, 42, c["text"])
    css = ".d{animation:d 2.6s ease-in-out infinite both}@keyframes d{0%,70%,100%{opacity:.4}25%{opacity:1}}"
    return b, css


def scene_kabtak(c, theme):
    b = T("You said 40 min", 28, 46, 15, 500, c["sub"])
    b += f'<rect x="28" y="56" width="142" height="18" rx="5" fill="{c["accent"]}"/>'
    b += T("It took 1 h 32", 28, 111, 15, 700, c["text"])
    b += f'<rect x="28" y="121" width="332" height="18" rx="5" fill="{c["tile"]}"/>'
    b += f'<rect class="t" x="28" y="121" width="326" height="18" rx="5" fill="{c["primary"]}"/>'
    b += f'<path stroke="{c["accent"]}" stroke-width="1.5" stroke-dasharray="3 4" d="M170 78V146"/>'
    b += icon("clock", 322, 28, 38, c["primary"])
    css = ".t{transform-box:fill-box;transform-origin:left;animation:t 7s cubic-bezier(.3,.1,.3,1) infinite}@keyframes t{0%{transform:scaleX(0)}60%,96%{transform:scaleX(1)}100%{transform:scaleX(0)}}"
    return b, css


CARDS = [
    ("vidura", "Vidura", "Live demo", scene_vidura,
     "Reads an IPO filing on your laptop and points out the red flags, with the page number for each.",
     [("pytorch", "PyTorch"), ("huggingface", "Hugging Face"), ("fastapi", "FastAPI")]),
    ("chess", "Chess engine", "Just started", scene_chess,
     "A chess engine that will play on Lichess as a bot. The first target is a rating above 1500.",
     [("cplusplus", "C++")]),
    ("udgam", "Udgam", "SIH 2026", scene_udgam,
     "Starts from an oil spill in a satellite image and works backwards to the ships that could have caused it.",
     [("python", "Python"), ("pytorch", "PyTorch"), ("nextdotjs", "Next.js")]),
    ("kabtak", "Kab Tak?", "Windows app", scene_kabtak,
     "Hindi for “how long?”. It times your work, learns how far off your guesses are, and corrects them.",
     [("rust", "Rust"), ("tauri", "Tauri"), ("react", "React")]),
]


def cards(theme):
    c = THEMES[theme]
    for key, title, tag, scene, text, tools in CARDS:
        art, css = scene(c, theme)
        b = (f'<clipPath id="p"><rect width="388" height="170" rx="14"/></clipPath><g transform="translate(8 8)">'
             f'<g clip-path="url(#p)"><rect width="388" height="170" fill="{c["panel"]}"/>{art}</g>')
        b += T(title, 2, 206, 25, 800, c["text"]) + T(tag, 386, 205, 15, 500, c["accent"], "end")
        for i, row in enumerate(wrap(text, 16.5, 400, 384)):
            b += T(row, 2, 234 + i * 23, 16.5, 400, c["sub"])
        x = 2
        for mark, label in tools:
            b += icon(mark, x, 278, 17, c["accent"]) + T(label, x + 24, 292, 15, 500, c["text"])
            x += 24 + width(label, 15, 500) + 20
        save(f"card-{key}", theme, svg(404, 322, f"{title}. {text}", b + "</g>", css))


FACTS = [
    ("graduation-cap", "B.Tech CSE, Lovely Professional University", "2024 to 2028"),
    ("trophy", "Integration lead, Smart India Hackathon", "Team of six, 2026"),
    ("users-three", "President, EY Transforming club at LPU", "Team of 11, since January 2026"),
    ("chats-circle", "Coordinator, Student Academic Advisory", "School of CSE, since February 2026"),
]
TOOLS = [
    ("cplusplus", "C++"), ("python", "Python"), ("javascript", "JavaScript"),
    ("pytorch", "PyTorch"), ("huggingface", "Hugging Face"), ("scikitlearn", "scikit-learn"),
    ("react", "React"), ("fastapi", "FastAPI"), ("tailwindcss", "Tailwind"),
    ("postgresql", "PostgreSQL"), ("git", "Git"), ("linux", "Linux"),
]


def about(theme):
    c = THEMES[theme]
    b = T("Study and teams", 10, 34, 22, 800, c["text"])
    for i, (mark, a, d) in enumerate(FACTS):
        y = 58 + i * 53
        b += icon(mark, 10, y + 2, 26, c["primary"])
        b += T(a, 48, y + 13, 16.5, 700, c["text"]) + T(d, 48, y + 34, 15, 400, c["sub"])
    save("about", theme, svg(404, 276, "; ".join(f"{a}, {d}" for _, a, d in FACTS), b))
    b = T("What I work with", 10, 34, 22, 800, c["text"])
    for i, (mark, label) in enumerate(TOOLS):
        x, y = 10 + [0, 130, 270][i % 3], 58 + (i // 3) * 53
        b += icon(mark, x, y + 5, 22, c["primary"]) + T(label, x + 31, y + 22, 16, 500, c["text"])
    save("tools", theme, svg(404, 276, ", ".join(l for _, l in TOOLS), b))


def smooth(points):
    d = f"M{n(points[0][0])} {n(points[0][1])}"
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        m = (x0 + x1) / 2
        d += f"C{n(m)} {n(y0)} {n(m)} {n(y1)} {n(x1)} {n(y1)}"
    return d


def pretty(day):
    return f'{day.day} {day.strftime("%B")}'


def activity(theme, small=False):
    c = THEMES[theme]
    days = [(datetime.date.fromisoformat(d), w, k) for d, w, k in STATS["days"]]
    first = days[-1][0] - datetime.timedelta(days=days[-1][1] + 7 * (WEEKS - 1))
    days = [d for d in days if d[0] >= first]
    top = max(max(k for _, _, k in days), 1)
    busy = max(days, key=lambda d: d[2])
    total, active = sum(k for _, _, k in days), sum(1 for d in days if d[2])
    if small:
        W, H, ux, uy, vx, vy, left, base, tall, city, rise = 420, 484, 20.2, 6.2, -12.6, 6.6, 92, 196, 84, 262, 74
    else:
        W, H, ux, uy, vx, vy, left, base, tall, city, rise = 824, 566, 39, 11.6, -25, 12.6, 185, 204, 112, 286, 108

    def at(w, d):
        return left + w * ux + d * vx, city + w * uy + d * vy

    def xday(day):
        return left + 3.5 * vx + ((day - first).days + .5) / 7 * ux

    b = T(f"The last {WEEKS} weeks", 8, 32, 26, 800, c["text"])
    sub = "The line is my daily GitHub activity. Each active day gets a building in the city below."
    rows = wrap(sub, 17, 400, W - 20)
    for i, row in enumerate(rows):
        b += T(row, 8, 60 + i * 24, 17, 400, c["sub"])
    pts = [(xday(d), base - tall * k / top) for d, _, k in days]
    line = smooth(pts)
    b += f'<linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#7C5CFF" stop-opacity=".45"/><stop offset="1" stop-color="#7C5CFF" stop-opacity="0"/></linearGradient>'
    month = None
    for d, w, _ in days:
        if d.month != month and d.day <= 7 or d == first:
            if month is None or d.month != month:
                month = d.month
                x = xday(d)
                wk = (d - first).days / 7
                b += f'<path stroke="{c["line"]}" stroke-width="1.5" stroke-dasharray="2 5" stroke-linecap="round" d="M{n(x)} {base + 28}V{n(city + wk * uy + 3.5 * vy - 4)}"/>'
                b += T(d.strftime("%b"), x, base + 20, 14, 500, c["sub"], "middle")
    b += f'<path stroke="{c["line"]}" stroke-width="1.5" d="M{n(pts[0][0])} {base}H{n(xday(first + datetime.timedelta(days=WEEKS * 7 - 1)))}"/>'
    b += f'<path class="f" fill="url(#g)" d="{line}V{base}H{n(pts[0][0])}Z"/>'
    b += f'<path class="l" pathLength="1" fill="none" stroke="{c["accent"]}" stroke-width="2.5" stroke-linejoin="round" stroke-linecap="round" d="{line}"/>'
    px, py = xday(busy[0]), base - tall
    note = f"{busy[2]} on {pretty(busy[0])}"
    side = "end" if px > W * .6 else "start"
    b += f'<g class="f"><circle cx="{n(px)}" cy="{n(py)}" r="5.5" fill="{c["primary"]}" stroke="{c["text"]}" stroke-width="2"/>'
    b += T(note, px + (14 if side == "start" else -14), py + 5, 16, 700, c["text"], side) + "</g>"

    if theme == "dark":
        ramp = [("#5B43B8", "#3A2A7A", "#2F2264"), ("#7C5CFF", "#5338BE", "#42309A"), ("#C8B8FF", "#7C5CFF", "#5B43D0"), ("#F2EEFF", "#A48EFF", "#7C5CFF")]
    else:
        ramp = [("#D5C9FF", "#B5A2FF", "#9F88FA"), ("#B5A2FF", "#8E72FF", "#7C5CFF"), ("#8E72FF", "#6A48F2", "#5636D2"), ("#5636D2", "#3B2C8F", "#2A1F4A")]
    known = {((d - first).days // 7, w): k for d, w, k in days}
    pad = .1

    def quad(p, col):
        return f'<path fill="{col}" d="M' + "L".join(f"{n(x)} {n(y)}" for x, y in p) + 'Z"/>'

    flat, blocks = "", ""
    for w in range(WEEKS):
        for d in range(7):
            k = known.get((w, d))
            if k is None:
                continue
            a, r, f, l = at(w + pad, d + pad), at(w + 1 - pad, d + pad), at(w + 1 - pad, d + 1 - pad), at(w + pad, d + 1 - pad)
            flat += quad((a, r, f, l), c["tile"])
            if not k:
                continue
            h = 8 + rise * math.sqrt(k / top)
            up = lambda p: (p[0], p[1] - h)
            t, lf, rt = ramp[min(3, int(4 * math.sqrt(k / top) * .999))]
            blocks += (f'<g class="h" style="animation-delay:{.25 + w * .085:.2f}s">'
                       + quad((l, f, up(f), up(l)), lf) + quad((f, r, up(r), up(f)), rt) + quad((up(a), up(r), up(f), up(l)), t) + "</g>")
    b += flat + blocks
    facts = [(f"{total:,}", "contributions"), (f"{active}", "active days")]
    x, y = 8, 446 if small else 520
    for value, label in facts:
        b += T(value, x, y, 28, 800, c["text"]) + T(label, x, y + 23, 15, 400, c["sub"])
        x += 130
    css = (".l{stroke-dasharray:1;animation:l 1.9s cubic-bezier(.4,0,.3,1) both}@keyframes l{from{stroke-dashoffset:1}to{stroke-dashoffset:0}}"
           ".f{animation:f .8s ease-out 1.3s both}@keyframes f{from{opacity:0}}"
           ".h{transform-box:fill-box;transform-origin:bottom;animation:h .8s cubic-bezier(.16,1,.3,1) both}@keyframes h{from{transform:scaleY(0)}}")
    alt = f"{total} contributions on {active} days in the last {WEEKS} weeks. Busiest day: {note}."
    save("activity-small" if small else "activity", theme, svg(W, H, alt, b, css))


def main():
    OUT.mkdir(exist_ok=True)
    for theme in THEMES:
        hero(theme)
        links(theme)
        cards(theme)
        about(theme)
        activity(theme)
        activity(theme, True)


if __name__ == "__main__":
    main()
