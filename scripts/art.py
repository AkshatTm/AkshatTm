import base64
import datetime
import json
import math
import pathlib

HERE = pathlib.Path(__file__).parent
OUT = HERE.parent / "assets"
LIVE = HERE.parent / "live"
FONT = json.loads((HERE / "glyphs.json").read_text())
ICONS = json.loads((HERE / "icons.json").read_text())
FACE = json.loads((HERE / "portrait.json").read_text())
STATS = json.loads((HERE / "stats.json").read_text())

THEMES = {
    "dark": {"text": "#F3F1F8", "sub": "#A09BAE", "accent": "#A692FF", "line": "#2F2C39", "tile": "#241F35"},
    "light": {"text": "#0F0B1E", "sub": "#625D72", "accent": "#5B3BE0", "line": "#DEDAE8", "tile": "#EAE5F8"},
}
WEEKS = 16
W = 846
S = 420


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


def save(name, theme, content, folder=OUT):
    folder.mkdir(exist_ok=True)
    (folder / f"{name}-{theme}.svg").write_text(content)


def rule(x, y, w, c):
    return f'<path stroke="{c["line"]}" d="M{n(x)} {n(y)}H{n(x + w)}"/>'


def rows(text, x, y, size, weight, fill, limit, lead):
    return "".join(T(r, x, y + i * lead, size, weight, fill) for i, r in enumerate(wrap(text, size, weight, limit)))


RISE = (".a{animation:a 1.1s cubic-bezier(.22,1,.36,1) both}.a2{animation-delay:.12s}.a3{animation-delay:.24s}"
        "@keyframes a{from{opacity:0;transform:translateY(10px)}}")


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


def figures():
    return [
        (f'{STATS["contributions"]:,}', "contributions in 12 months"),
        (f'{STATS["pulls"]:,}', "pull requests"),
        (f'{STATS["repos"]:,}', "public repos"),
        (f'{STATS["stars"]:,}', "stars"),
    ]


LEAD = "I build the tools I wish I had"
ROLE = "Software developer"
STUDY = "B.Tech CSE ’28, LPU"
PLACE = "Phagwara, Punjab, India"


def wordmark(x, y, size, c):
    track = -size * .045
    w = width("Akshat", size, 600, track)
    return T("Akshat", x, y, size, 600, c["text"], track=track) + T("TM", x + w + size * .07, y - size * .46, size * .33, 600, c["accent"])


def person(x, y, w, theme):
    s = w / FACE["w"]
    return f'<g transform="translate({n(x)} {n(y + s / 2)}) scale({s:.4f})">{face(theme)}</g>'


def hero(theme):
    c = THEMES[theme]
    alt = f"Akshat TM. {LEAD}. {ROLE}. {STUDY}. {PLACE}."
    base = 372
    pw = 322
    b = f'<g class="a a2">{person(W - pw - 14, base - pw * FACE["h"] / FACE["w"], pw, theme)}</g>'
    b += f'<g class="a">{wordmark(-5, 158, 116, c)}{T(LEAD, 0, 212, 23, 600, c["text"], track=-.35)}</g><g class="a a3">'
    b += T(ROLE, 0, 252, 15.5, 400, c["sub"]) + T(STUDY, 0, 278, 15.5, 400, c["sub"])
    b += icon("map-pin", -2, 290.5, 17, c["accent"]) + T(PLACE, 20, 304, 15.5, 400, c["sub"]) + "</g>"
    b += rule(0, base, W, c)
    wide = [max(width(value, 30, 600, -.6), width(label, 17.5, 400)) for value, label in figures()]
    gap = (W - sum(wide)) / len(wide)
    for i, (value, label) in enumerate(figures()):
        x = sum(wide[:i]) + gap * i
        b += T(value, x, 420, 30, 600, c["text"], track=-.6) + T(label, x, 447, 17.5, 400, c["sub"])
    save("hero", theme, svg(W, 482, alt, b, RISE), LIVE)

    pw = 300
    top = 262
    base = top + pw * FACE["h"] / FACE["w"]
    b = f'<g class="a">{wordmark(-4, 88, 96, c)}{T(LEAD, 0, 136, 23, 600, c["text"], track=-.35)}</g><g class="a a3">'
    b += T(ROLE, 0, 174, 16.5, 400, c["sub"]) + T("B.Tech CSE ’28, LPU", 0, 201, 16.5, 400, c["sub"])
    b += icon("map-pin", -2, 214, 18, c["accent"]) + T(PLACE, 21, 228, 16.5, 400, c["sub"]) + "</g>"
    b += f'<g class="a a2">{person(S - pw - 8, top, pw, theme)}</g>' + rule(0, base, S, c)
    wide = [max(max(width(value, 32, 600, -.6), width(label, 18.5, 400)) for value, label in figures()[k::2]) for k in range(2)]
    right = wide[0] + (S - sum(wide)) / 2
    for i, (value, label) in enumerate(figures()):
        x, y = right * (i % 2), base + 46 + 72 * (i // 2)
        b += T(value, x, y, 32, 600, c["text"], track=-.6) + T(label, x, y + 28, 18.5, 400, c["sub"])
    save("hero-small", theme, svg(S, base + 172, alt, b, RISE), LIVE)


LINKS = [
    ("portfolio", "Portfolio", "akshattm.com", "globe-hemisphere-east"),
    ("linkedin", "LinkedIn", "in/akshattm", "linkedin-logo"),
    ("leetcode", "LeetCode", "AkshatTm", "leetcode"),
    ("huggingface", "Hugging Face", "AkshatTm", "huggingface"),
    ("email", "Email", "akshattmofficial@gmail.com", "envelope-simple"),
    ("resume", "Resume", "One page PDF", "file-text"),
]


def arrow(x, c):
    return f'<path fill="none" stroke="{c["sub"]}" stroke-width="1.6" transform="translate({n(x)} 0)" d="M0 34L8 26M1.5 26H8V32.5"/>'


def span(label, note):
    return max(37 + width(label, 18, 600, -.15) + 16, 37 + width(note, 15, 400))


def slim(label, note):
    return 22.5 + width(label, 16, 600, -.1)


def spread(items, cell, measure):
    wide = [max(measure(label, note) for _, label, note, _ in items[k::3]) for k in range(3)]
    gap = (cell * 3 - sum(wide)) / 3
    return [min(cell - wide[k], max(0, sum(wide[:k]) + gap * k - cell * k)) for k in range(3)]


def link(label, note, mark, x, y, c):
    b = icon(mark, 0, 23, 23, c["accent"]) + T(label, 37, 35, 18, 600, c["text"], track=-.15)
    b += T(note, 37, 58, 15, 400, c["sub"]) + arrow(37 + width(label, 18, 600, -.15) + 8, c)
    return f'<g transform="translate({n(x)} {y})">{b}</g>'


def chip(label, mark, x, y, c):
    b = icon(mark, 0, 17.5, 17.5, c["accent"]) + T(label, 22.5, 32, 16, 600, c["text"], track=-.1)
    return f'<g transform="translate({n(x)} {y})">{b}</g>'


def links(theme):
    c = THEMES[theme]
    big, small = spread(LINKS, 282, span), spread(LINKS, 134, slim)
    for i, (key, label, note, mark) in enumerate(LINKS):
        last = i > 2
        b = rule(0, .5, 282, c) + link(label, note, mark, big[i % 3], 0, c) + (rule(0, 85.5, 282, c) if last else "")
        save(f"link-{key}", theme, svg(282, 86, label, b))
        b = rule(0, .5, 134, c) + chip(label, mark, small[i % 3], 0, c) + (rule(0, 51.5, 134, c) if last else "")
        save(f"link-{key}-small", theme, svg(134, 52, label, b))


def photo(name):
    data = base64.b64encode((HERE / "shots" / f"{name}.jpg").read_bytes()).decode()
    return f'<image width="420" height="260" preserveAspectRatio="xMidYMid slice" href="data:image/jpeg;base64,{data}"/>'


def board(_):
    q = 65
    b = '<rect width="420" height="260" fill="#2B1F5C"/>'
    for r in range(4):
        for k in range(7):
            if (r + k) % 2 == 0:
                b += f'<rect x="{k * q - 18}" y="{r * q}" width="{q}" height="{q}" fill="#7C5CFF"/>'
    ink, snow = "#0F0B1E", "#F2EEFF"
    men = [("chess-rook", 0, 0, ink), ("chess-king", 5, 0, ink), ("chess", 1, 1, ink), ("chess", 4, 1, ink),
           ("knight", 3, 2, snow), ("chess", 0, 3, snow), ("chess-bishop", 2, 3, snow), ("chess-king", 5, 3, snow)]
    for mark, k, r, col in men:
        b += icon(mark, k * q - 18 + 9, r * q + 9, 47, col)
    return b


PROJECTS = [
    ("vidura", "Vidura", "Live demo", photo,
     "Reads an IPO filing on your laptop and points out the red flags, with the page number for each. A 591-page filing took 264 seconds.",
     [("", "LoRA fine-tuning"), ("", "RAG"), ("huggingface", "DeBERTa-v3"), ("pytorch", "PyTorch"), ("fastapi", "FastAPI")]),
    ("chess", "Chess engine", "Just started", board,
     "I’ve only just started this one. It will play on Lichess as a bot and aim for 1500 first. Planned so far:",
     [("cplusplus", "C++"), ("", "Bitboards"), ("", "Alpha-beta search"), ("", "UCI protocol")]),
    ("udgam", "Udgam", "SIH 2026", photo,
     "Works back from an oil spill in a radar image to ships that could have caused it. Detection is 0.942 accurate on 450 unseen scenes.",
     [("pytorch", "PyTorch"), ("", "U-Net segmentation"), ("", "Sentinel-1 SAR"), ("", "Drift simulation"), ("nextdotjs", "Next.js")]),
    ("greenroom", "Green Room", "Browser and Windows", photo,
     "Practise a short speech on camera, then mark yourself against a strict checklist. Recordings stay on your device.",
     [("rust", "Rust"), ("tauri", "Tauri"), ("react", "React"), ("threedotjs", "Three.js"), ("", "Offline speech to text")]),
]


def tags(items, x, y, limit, size, c):
    b, left, h = "", x, size + 14
    gap = size + 7
    for mark, label in items:
        w = 20 + (gap if mark else 0) + width(label, size, 500)
        if x + w > left + limit:
            x, y = left, y + h + 8
        b += f'<rect x="{n(x + .5)}" y="{n(y + .5)}" width="{n(w - 1)}" height="{n(h - 1)}" rx="6" fill="none" stroke="{c["line"]}"/>'
        if mark:
            b += icon(mark, x + 10, y + 7, size, c["accent"])
        b += T(label, x + 10 + (gap if mark else 0), y + h / 2 + size * .36, size, 500, c["text"])
        x += w + 7
    return b, y + h


def projects(theme):
    c = THEMES[theme]
    for i, (key, title, status, art, text, stack) in enumerate(PROJECTS):
        alt = f"{title}. {text} {', '.join(l for _, l in stack)}."
        last = i == len(PROJECTS) - 1
        ih = 184
        iw = ih * 420 / 260
        frame = (f'<clipPath id="p"><rect width="420" height="260" rx="{{r}}"/></clipPath>'
                 f'<g transform="scale({{s:.4f}})"><g clip-path="url(#p)">{art(key)}</g>'
                 f'<rect x=".7" y=".7" width="418.6" height="258.6" rx="{{r}}" fill="none" stroke="#8B7BD0" stroke-opacity=".38" stroke-width="1.4"/></g>')
        room = W - iw - 44
        flip = i % 2 == 1
        x = 0 if flip else iw + 44
        b = f'<g transform="translate({n(W - iw if flip else 0)} 0)">{frame.format(r=16, s=ih / 260)}</g>'
        b += T(title, x, 25, 23, 600, c["text"], track=-.5) + T(status, x + room, 24, 14, 500, c["accent"], "end")
        lines = wrap(text, 15.5, 400, room)
        b += rows(text, x, 58, 15.5, 400, c["sub"], room, 24)
        t, _ = tags(stack, x, 58 + len(lines) * 24 - 2, room, 13.5, c)
        save(f"project-{key}", theme, svg(W, ih + (42 if last else 68), alt, b + t + rule(0, ih + 41.5, W, c)))
        b = frame.format(r=14, s=S / 420)
        b += T(title, 0, 302, 25, 600, c["text"], track=-.6) + T(status, S, 300, 15.5, 500, c["accent"], "end")
        lines = wrap(text, 16.5, 400, S)
        b += rows(text, 0, 336, 16.5, 400, c["sub"], S, 25)
        t, end = tags(stack, 0, 336 + len(lines) * 25 - 2, S, 14.5, c)
        save(f"project-{key}-small", theme, svg(S, end + (38 if last else 60), alt, b + t + rule(0, end + 37.5, S, c)))


def demos(theme):
    c = THEMES[theme]
    for key, ask in (("vidura", "Try Vidura"), ("greenroom", "Try Green Room")):
        for name, w, size in ((f"try-{key}", 282, 15.5), (f"try-{key}-small", 140, 16)):
            x = width(ask, size, 600) + 7
            b = T(ask, 0, 22, size, 600, c["accent"])
            b += f'<path fill="none" stroke="{c["accent"]}" stroke-width="1.6" d="M{n(x)} 21L{n(x + 8)} 13M{n(x + 2)} 13H{n(x + 8)}V19"/>'
            save(name, theme, svg(w, 32, ask, b))
    credit = "All but the chess engine were built with Claude Code"
    save("credit", theme, svg(W, 28, credit, T(credit, 0, 18, 14, 400, c["sub"])))
    save("credit-small", theme, svg(S, 30, credit, T(credit, 0, 20, 15.5, 400, c["sub"])))


CONTACT = [
    ("email", "Email", "akshattmofficial@gmail.com", "envelope-simple"),
    ("linkedin", "LinkedIn", "in/akshattm", "linkedin-logo"),
    ("place", "Phagwara", "Punjab, India", "map-pin"),
]


def contact(theme):
    c = THEMES[theme]
    text = "I’m looking for SDE roles, starting with an internship."
    save("contact", theme, svg(W, 64, text, rule(0, .5, W, c) + T(text, 0, 49, 19, 500, c["text"], track=-.2)))
    save("contact-small", theme, svg(S, 88, text, rule(0, .5, S, c) + rows(text, 0, 44, 19, 500, c["text"], S, 27)))
    big, small = spread(CONTACT, 282, span), spread(CONTACT, 134, slim)
    for i, (key, label, note, mark) in enumerate(CONTACT):
        save(f"reach-{key}", theme, svg(282, 60, label, link(label, note, mark, big[i], -12, c)))
        save(f"reach-{key}-small", theme, svg(134, 36, label, chip(label, mark, small[i], -10, c)))


NOTES = {
    "Pair Extraordinaire": "co-authored merged pull requests",
    "Pull Shark": "merged pull requests",
    "Quickdraw": "closed one within five minutes",
    "YOLO": "merged without a review",
}


def badges(theme):
    c = THEMES[theme]
    earned = STATS.get("badges", [])
    if not earned:
        return
    alt = "GitHub achievements: " + ", ".join(f'{a["name"]} {a["tier"]}'.strip() for a in earned)
    for name, w, across, size in (("badges", W, 4, 104), ("badges-small", S, 2, 96)):
        step = w / across
        cell = size + 92
        b = T("Badges I’ve picked up on GitHub", 0, 24, 20, 600, c["text"], track=-.35)
        for i, a in enumerate(earned):
            x, y = step * (i % across + .5), 52 + cell * (i // across)
            b += f'<image x="{n(x - size / 2)}" y="{n(y)}" width="{size}" height="{size}" href="{a["image"]}"/>'
            tier = f' {a["tier"]}' if a["tier"] else ""
            full = width(a["name"], 17, 600, -.2) + (width(a["tier"], 16, 500) + 7 if tier else 0)
            left = x - full / 2
            b += T(a["name"], left, y + size + 28, 17, 600, c["text"], track=-.2)
            if tier:
                b += T(a["tier"], left + full, y + size + 28, 16, 500, c["accent"], "end")
            for k, line in enumerate(wrap(NOTES.get(a["name"], ""), 15, 400, step - 30)):
                b += T(line, x, y + size + 52 + k * 20, 15, 400, c["sub"], "middle")
        save(name, theme, svg(w, 56 + cell * math.ceil(len(earned) / across), alt, b), LIVE)


FACTS = [
    ("B.Tech CSE, Lovely Professional University", "Class of 2028"),
    ("Integration lead, Smart India Hackathon", "Team of six, 2026"),
    ("President, EY Transforming club at LPU", "Team of 11, since January 2026"),
    ("Coordinator, Student Academic Advisory", "School of CSE, since February 2026"),
]
TOOLS = [
    ("cplusplus", "C++"), ("python", "Python"), ("javascript", "JavaScript"),
    ("pytorch", "PyTorch"), ("huggingface", "Hugging Face"), ("scikitlearn", "scikit-learn"),
    ("react", "React"), ("fastapi", "FastAPI"), ("tailwindcss", "Tailwind"),
    ("postgresql", "PostgreSQL"), ("git", "Git"), ("linux", "Linux"),
]


def about(theme):
    c = THEMES[theme]

    def study(x, y, w):
        b = T("Study and teams", x, y + 24, 20, 600, c["text"], track=-.35)
        for i, (a, d) in enumerate(FACTS):
            t = y + 48 + i * 70
            b += rule(x, t + .5, w, c) + T(a, x, t + 30, 15, 600, c["text"], track=-.1) + T(d, x, t + 51.5, 13.5, 400, c["sub"])
        return b + rule(x, y + 48 + len(FACTS) * 70 + .5, w, c)

    def tools(x, y, w):
        b = T("What I work with", x, y + 24, 20, 600, c["text"], track=-.35)
        wide = [max(28 + width(label, 14.5, 500) for _, label in TOOLS[k::3]) for k in range(3)]
        gap = (w - sum(wide)) / 2
        for i, (mark, label) in enumerate(TOOLS):
            col, r = i % 3, i // 3
            t = y + 48 + r * 70
            if not col:
                b += rule(x, t + .5, w, c)
            px = x + sum(wide[:col]) + gap * col
            b += icon(mark, px, t + 26, 18, c["accent"]) + T(label, px + 28, t + 40, 14.5, 500, c["text"])
        return b + rule(x, y + 48 + len(TOOLS) // 3 * 70 + .5, w, c)

    alt = "; ".join(f"{a}, {d}" for a, d in FACTS) + ". Works with " + ", ".join(l for _, l in TOOLS)
    half = (W - 64) / 2
    save("about", theme, svg(W, 350, alt, study(0, 0, half) + tools(half + 64, 0, half)))
    save("about-small", theme, svg(S, 726, alt, study(0, 0, S) + tools(0, 380, S)))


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
        w0, H, ux, uy, vx, vy, left, base, tall, city, rise = S, 484, 20.4, 6.2, -13.2, 6.6, 92.4, 196, 84, 262, 74
    else:
        w0, H, ux, uy, vx, vy, left, base, tall, city, rise = W, 566, 41.2, 11.6, -26.6, 12.6, 186.2, 204, 112, 286, 112

    def at(w, d):
        return left + w * ux + d * vx, city + w * uy + d * vy

    def xday(day):
        return left + 3.5 * vx + ((day - first).days + .5) / 7 * ux

    b = T(f"The last {WEEKS} weeks", 0, 24, 20, 600, c["text"], track=-.35)
    sub = "The line is my daily GitHub activity. Each active day gets a building in the city below."
    rows = wrap(sub, 15.5, 400, w0)
    for i, row in enumerate(rows):
        b += T(row, 0, 52 + i * 23, 15.5, 400, c["sub"])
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
                b += T(d.strftime("%b"), x, base + 20, 13.5, 400, c["sub"], "middle")
    b += f'<path stroke="{c["line"]}" stroke-width="1.5" d="M{n(pts[0][0])} {base}H{n(xday(first + datetime.timedelta(days=WEEKS * 7 - 1)))}"/>'
    b += f'<path class="f" fill="url(#g)" d="{line}V{base}H{n(pts[0][0])}Z"/>'
    b += f'<path class="l" pathLength="1" fill="none" stroke="{c["accent"]}" stroke-width="2.5" stroke-linejoin="round" stroke-linecap="round" d="{line}"/>'
    px, py = xday(busy[0]), base - tall
    note = f"{busy[2]} on {pretty(busy[0])}"
    side = "end" if px > w0 * .6 else "start"
    b += f'<g class="f"><circle cx="{n(px)}" cy="{n(py)}" r="5.5" fill="#7C5CFF" stroke="{c["text"]}" stroke-width="2"/>'
    b += T(note, px + (14 if side == "start" else -14), py + 5, 14.5, 600, c["text"], side) + "</g>"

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
    x, y = 0, 446 if small else 520
    for value, label in facts:
        b += T(value, x, y, 25, 600, c["text"]) + T(label, x, y + 23, 14, 400, c["sub"])
        x += 140
    css = (".l{stroke-dasharray:1;animation:l 1.9s cubic-bezier(.4,0,.3,1) both}@keyframes l{from{stroke-dashoffset:1}to{stroke-dashoffset:0}}"
           ".f{animation:f .8s ease-out 1.3s both}@keyframes f{from{opacity:0}}"
           ".h{transform-box:fill-box;transform-origin:bottom;animation:h .8s cubic-bezier(.16,1,.3,1) both}@keyframes h{from{transform:scaleY(0)}}")
    alt = f"{total} contributions on {active} days in the last {WEEKS} weeks. Busiest day: {note}."
    save("activity-small" if small else "activity", theme, svg(w0, H, alt, b, css), LIVE)


def main():
    for theme in THEMES:
        hero(theme)
        links(theme)
        projects(theme)
        demos(theme)
        contact(theme)
        badges(theme)
        about(theme)
        activity(theme)
        activity(theme, True)


if __name__ == "__main__":
    main()
