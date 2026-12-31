"""Draws the pictures of the profile page:   python3 art/make.py      (writes assets/*.svg)

They are SVG that moves by itself. GitHub gives a picture neither fonts nor scripts, so every letter is an outline: each one is drawn once and then used
wherever it occurs. Needs pycairo, Pillow and two open fonts, Anton and JetBrains Mono. portrait.webp is my photo and my own mask, both from
zakaryaoukil.com, rendered in polished metal by mask/render.py; glow.webp is only what shines on it.

Two colours, two teams: red is for attack (pentesting, the attacker, eJPT), blue for defence and for everything else.
"""
import base64
import io
import math
from pathlib import Path

import cairo
from PIL import Image

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "assets"
BG, RAISED, TEXT, DIM, MINT = "#07090d", "#10141b", "#eef2f6", "#94a0ad", "#7dffd4"
RED, HOT, DEEP = ATTACK = "#e3121f", "#ff3b46", "#7c0d15"
BLUE, ICE, SEA = DEFENCE = "#0878e0", "#3fb0ff", "#064a8c"
n = lambda v: f"{v:.2f}".rstrip("0").rstrip(".") if abs(v) > .004 else "0"


class Type:
    """Lettering for one picture. Glyphs are kept in <defs>, 100 units high."""

    def __init__(self):
        self.defs, self.c = {}, cairo.Context(cairo.RecordingSurface(cairo.CONTENT_ALPHA, None))

    def _face(self, face, bold):
        self.c.select_font_face(face, 0, int(bold))
        self.c.set_font_size(100)

    def width(self, text, size, face="JetBrains Mono", bold=False, gap=0):
        self._face(face, bold)
        return sum(self.c.text_extents(ch).x_advance * size / 100 + gap for ch in text) - gap

    def glyph(self, ch, face, bold):
        key = f"{'a' if face == 'Anton' else 'b' if bold else 'm'}{ord(ch):x}"
        if key not in self.defs:
            self._face(face, bold)
            self.c.new_path()
            self.c.move_to(0, 0)
            self.c.text_path(ch)
            d = "".join({0: "M", 1: "L", 2: "C", 3: "Z"}[k] + " ".join(n(round(v, 1)) for v in p) for k, p in self.c.copy_path())
            self.c.new_path()
            self.defs[key] = d
        return key

    def say(self, text, x, y, size, colour=TEXT, face="JetBrains Mono", bold=False, gap=0, more=""):
        """A line whose baseline starts at x, y."""
        out, at, k = [], 0, size / 100
        for ch in text:
            self._face(face, bold)
            adv = self.c.text_extents(ch).x_advance
            if ch != " ":
                out.append(f'<use href="#{self.glyph(ch, face, bold)}" x="{n(at)}"/>')
            at += adv + gap / k
        return f'<g transform="translate({n(x)} {n(y)}) scale({n(k)})" fill="{colour}" {more}>{"".join(out)}</g>'

    def wrap(self, text, x, y, wide, size, colour=DIM, step=None):
        lines = [""]
        for word in text.split():
            if lines[-1] and self.width(f"{lines[-1]} {word}", size) > wide:
                lines.append("")
            lines[-1] = f"{lines[-1]} {word}".strip()
        return "".join(self.say(l, x, y + i * (step or size * 1.55), size, colour) for i, l in enumerate(lines))

    def out(self):
        return "".join(f'<path id="{k}" d="{d}"/>' for k, d in self.defs.items())


def svg(w, h, label, t, body, style="", defs=""):
    still = "@media (prefers-reduced-motion:reduce){*{animation:none!important}.v{opacity:1!important}}"
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img" aria-label="{label}"><style>{style}{still}</style>'
            f'<defs>{t.out()}{defs}</defs>{body}</svg>\n')


def frame(w, h, cut=22, a=BLUE, b=BLUE):
    """The panel everything stands in: two corners cut off, a thin line, a bracket in each of the other two."""
    p = f"M1,1H{w - cut}L{w - 1},{cut}V{h - 1}H{cut}L1,{h - cut}Z"
    return f'<path d="{p}" fill="{BG}" stroke="#ffffff" stroke-opacity=".13"/><path d="M1,40V1H40" fill="none" stroke="{a}" stroke-width="3"/><path d="M{w - 1},{h - 40}V{h - 1}H{w - 40}" fill="none" stroke="{b}" stroke-width="3"/>'


def hero():
    W, H, t = 1200, 500, Type()
    def kept(name, wide, quality):
        img = Image.open(HERE / name).convert("RGBA")
        img = img.resize((wide, round(wide * img.height / img.width)), Image.LANCZOS)
        buf = io.BytesIO()
        img.save(buf, "WEBP", quality=quality, method=6)
        return base64.b64encode(buf.getvalue()).decode()
    # the picture is 600 x 680 of the photo's own points; the face is in the middle of them at 321
    k, cx = 1.24, 926
    x0, y0 = cx - 321 * k, -76
    grid = "".join(f"M{x},0V{H}" for x in range(40, W, 40)) + "".join(f"M0,{y}H{W}" for y in range(20, H, 40))
    me = f'<image href="data:image/webp;base64,{kept("portrait.webp", 1060, 85)}" x="{n(x0)}" y="{y0}" width="{n(600 * k)}" height="{n(680 * k)}"/>'
    glow = f'<image class="glow" href="data:image/webp;base64,{kept("glow.webp", 265, 70)}" x="{n(x0 + 190 * k)}" y="{n(y0 + 215 * k)}" width="{n(265 * k)}" height="{n(210 * k)}"/>'
    first, second = "ZAKARYA", "OUKIL"
    name = lambda col1, col2, more="": f'<g {more}>{t.say(first, 58, 212, 150, col1, "Anton", gap=2)}{t.say(second, 58, 366, 150, col2, "Anton", gap=2)}</g>'
    typed, defs, delay, size = [], [], .3, 18.5
    lines = ((("$ ", BLUE), ("whoami", ICE)), (("junior penetration tester", HOT), (", software engineer", TEXT)), (("master’s student in cybersecurity", TEXT),))
    for i, parts in enumerate(lines):
        y, whole = 408 + i * 27, "".join(p for p, _ in parts)
        defs.append(f'<clipPath id="t{i}"><rect class="ty" x="60" y="{y - 20}" width="{n(t.width(whole, size) + 2)}" height="28" style="animation-timing-function:steps({len(whole)});animation-duration:{.026 * len(whole):.2f}s;animation-delay:{delay:.2f}s"/></clipPath>')
        x = 60
        typed.append(f'<g clip-path="url(#t{i})">')
        for text, col in parts:
            typed.append(t.say(text, x, y, size, col, bold=text == "$ "))
            x += t.width(text, size)
        typed.append("</g>")
        delay += .026 * len(whole) + .18
    chips, x = [], 60
    for text, col, dot in (("eJPT  certified", RED, HOT), ("BTL1  certified", BLUE, ICE), ("Security+  studying", None, DIM)):
        w = t.width(text, 14.5, bold=True) + 44
        chips.append(f'<g class="chip" style="animation-delay:{.7 + len(chips) * .14:.2f}s"><path d="M{n(x)},24H{n(x + w - 9)}L{n(x + w)},33V54H{n(x + 9)}L{n(x)},45Z" fill="{col or RAISED}" fill-opacity="{.18 if col else 1}" stroke="{col or "#ffffff"}" stroke-opacity="{1 if col else .25}"/>'
                     f'<circle cx="{n(x + 16)}" cy="39" r="4" fill="{dot}"/>{t.say(text, x + 29, 44, 14.5, TEXT if col else DIM, bold=True)}</g>')
        x += w + 12
    body = f'''{frame(W, H, 30, RED, BLUE)}<g clip-path="url(#in)"><rect width="{W}" height="{H}" fill="url(#left)"/><path d="{grid}" stroke="url(#two)" stroke-opacity=".10"/><ellipse cx="{cx + 130}" cy="230" rx="300" ry="290" fill="url(#halo)"/><ellipse cx="{cx - 170}" cy="230" rx="240" ry="270" fill="url(#ember)"/>
<g class="rise"><g mask="url(#floor)">{me}</g>{glow}</g>
<g class="cut a" clip-path="url(#s1)">{me}</g><g class="cut b" clip-path="url(#s2)">{me}</g>
<g class="scan"><rect x="{cx - 285}" y="-46" width="570" height="46" fill="url(#beam)"/><rect x="{cx - 285}" width="570" height="1.6" fill="{ICE}"/></g></g>
{"".join(chips)}<g class="nm">{name(TEXT, BLUE)}</g><g class="gl one">{name(HOT, HOT)}</g><g class="gl two">{name(ICE, TEXT)}</g>
{"".join(typed)}<rect class="cur" x="{n(60 + t.width(lines[2][0][0], size) + 6)}" y="446" width="10" height="21" fill="{BLUE}"/>'''
    style = '''.ty{transform-box:fill-box;transform-origin:0 0;animation-name:ty;animation-fill-mode:both}@keyframes ty{from{transform:scaleX(0)}to{transform:scaleX(1)}}
.cur{animation:blink 1.05s steps(1) infinite}@keyframes blink{50%{opacity:0}}
.chip{animation:in .35s ease-out both}@keyframes in{from{transform:translateX(-14px)}}
.nm{animation:nm .5s steps(5) both}@keyframes nm{from{transform:translateX(-26px)}}
.gl{mix-blend-mode:screen;opacity:0;animation:gl 6.5s steps(1) 1.4s infinite}.two{animation-name:gm}
@keyframes gl{0%,91%,100%{opacity:0}92%{opacity:.8;transform:translate(-9px,0);clip-path:inset(18% 0 62% 0)}94%{opacity:.8;transform:translate(7px,0);clip-path:inset(58% 0 22% 0)}96%{opacity:.7;transform:translate(-5px,0);clip-path:inset(76% 0 8% 0)}98%{opacity:0}}
@keyframes gm{0%,91%,100%{opacity:0}92%{opacity:.8;transform:translate(9px,0);clip-path:inset(30% 0 50% 0)}94%{opacity:.8;transform:translate(-8px,0);clip-path:inset(8% 0 78% 0)}96%{opacity:.7;transform:translate(6px,0);clip-path:inset(64% 0 20% 0)}98%{opacity:0}}
.rise{animation:rise 1.1s cubic-bezier(.2,.8,.3,1) both}@keyframes rise{from{transform:translateY(26px)}}
.glow{mix-blend-mode:screen;animation:glow 4.6s ease-in-out infinite}@keyframes glow{0%,100%{opacity:.18}50%{opacity:.85}}
.scan{animation:scan 5.6s cubic-bezier(.5,0,.5,1) 1.6s infinite both}@keyframes scan{0%{transform:translateY(-10px)}62%,100%{transform:translateY(560px)}}
.cut{opacity:0;animation:ca 6.5s steps(1) 1.4s infinite}.b{animation-name:cb}@keyframes ca{0%,91%,97%{opacity:0}92%{opacity:1;transform:translateX(-16px)}95%{opacity:1;transform:translateX(9px)}}@keyframes cb{0%,92%,97%{opacity:0}93%{opacity:1;transform:translateX(18px)}95%{opacity:1;transform:translateX(-7px)}}'''
    more = f'''<clipPath id="in"><path d="M2,2H{W - 30}L{W - 2},30V{H - 2}H30L2,{H - 30}Z"/></clipPath><clipPath id="s1"><rect x="560" y="214" width="640" height="34"/></clipPath><clipPath id="s2"><rect x="560" y="312" width="640" height="28"/></clipPath>
<radialGradient id="halo"><stop offset="0" stop-color="{SEA}" stop-opacity=".85"/><stop offset=".55" stop-color="#062c4c" stop-opacity=".45"/><stop offset="1" stop-color="{BG}" stop-opacity="0"/></radialGradient>
<radialGradient id="ember"><stop offset="0" stop-color="{DEEP}" stop-opacity=".62"/><stop offset="1" stop-color="{BG}" stop-opacity="0"/></radialGradient>
<linearGradient id="left"><stop offset="0" stop-color="{DEEP}" stop-opacity=".20"/><stop offset=".45" stop-color="{BG}" stop-opacity="0"/></linearGradient><linearGradient id="two" gradientUnits="userSpaceOnUse" x1="0" x2="{W}" y1="0" y2="0"><stop offset=".35" stop-color="{RED}"/><stop offset=".65" stop-color="{ICE}"/></linearGradient>
<linearGradient id="fade" x1="0" y1="0" x2="0" y2="1"><stop offset=".62" stop-color="#fff"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient><mask id="floor"><rect x="560" y="-40" width="640" height="560" fill="url(#fade)"/></mask>
<linearGradient id="beam" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{BLUE}" stop-opacity="0"/><stop offset="1" stop-color="{BLUE}" stop-opacity=".34"/></linearGradient>{"".join(defs)}'''
    return svg(W, H, "Zakarya Oukil. Junior penetration tester and software engineer, master’s student in cybersecurity. eJPT and BTL1 certified, studying for Security+. My portrait, wearing a half mask of polished metal, lit red from one side and blue from the other.", t, body, style, more)


def heading(number, text, both=False):
    W, H, t = 1200, 66, Type()
    w = t.width(text, 38, "Anton", gap=2)
    a = RED if both else BLUE
    ticks = lambda x0, x1: "".join(f"M{x},{44 if i % 5 else 38}V50" for i, x in enumerate(range(round(x0), round(x1), 12)))
    body = (f'<path d="M0,50H600" stroke="{a}" stroke-width="2"/><path d="M600,50H{W}" stroke="{BLUE}" stroke-width="2"/><path d="{ticks(w + 150, 600)}" stroke="{a}" stroke-opacity=".55"/><path d="{ticks(600, W - 90)}" stroke="{BLUE}" stroke-opacity=".55"/>'
            f'<path d="M0,12H58L70,24V50H0Z" fill="{BLUE}"/>' + (f'<path d="M0,12H44L26,50H0Z" fill="{RED}"/>' if both else "") + f'{t.say(number, 18, 39, 21, "#ffffff", bold=True)}'
            f'{t.say(text, 88, 42, 38, BLUE, "Anton", gap=2)}<rect class="run" y="48" width="120" height="6" fill="{ICE}"/>')
    return svg(W, H, text.title(), t, body, f".run{{animation:run 5s cubic-bezier(.6,0,.4,1) infinite}}@keyframes run{{0%{{transform:translateX(-130px)}}70%,100%{{transform:translateX({W + 10}px)}}}}")


def web(x, y):
    """A crawler: one node asks its way out to all the others."""
    pts = [(x + 92 * math.cos(a) * (1 if i % 2 else .66), y + 70 * math.sin(a) * (1 if i % 2 else .66)) for i, a in enumerate(math.tau * k / 10 for k in range(10))]
    lines = "".join(f"M{x},{y}L{n(px)},{n(py)}" for px, py in pts) + "".join(f"M{n(a[0])},{n(a[1])}L{n(b[0])},{n(b[1])}" for a, b in zip(pts, pts[1:] + pts[:1]))
    out = f'<path d="{lines}" stroke="{RED}" stroke-opacity=".45" fill="none"/>'
    for i, (px, py) in enumerate(pts):
        out += f'<circle cx="{n(px)}" cy="{n(py)}" r="4.5" fill="{BG}" stroke="{HOT}" stroke-width="1.6"/><circle r="3.4" fill="{HOT}"><animateMotion dur="2.6s" begin="{i * .26:.2f}s" repeatCount="indefinite" path="M{x},{y}L{n(px)},{n(py)}"/></circle>'
    return out + f'<circle cx="{x}" cy="{y}" r="11" fill="{RED}"/><circle cx="{x}" cy="{y}" r="4" fill="{BG}"/>'


def mail(x, y):
    """Three letters pass under the light; the last is not what it says it is."""
    out = ""
    for i, bad in enumerate((0, 0, 1)):
        ty, col = y - 66 + i * 46, HOT if bad else ICE
        out += (f'<g><path d="M{x - 88},{ty}h64v34h-64ZM{x - 88},{ty}l32,20l32,-20" fill="{RAISED}" stroke="{TEXT}" stroke-opacity=".6" stroke-width="1.6"/><path d="M{x - 8},{ty + 11}h74M{x - 8},{ty + 23}h48" stroke="{TEXT}" stroke-opacity=".25" stroke-width="4"/>'
                f'<g class="v" style="animation-delay:{.5 + i * .55:.2f}s"><path d="M{x - 88},{ty}h64v34h-64Z" fill="none" stroke="{col}" stroke-width="2.4"/>' + (f'<path d="M{x + 80},{ty + 9}l16,16m0,-16l-16,16" stroke="{col}" stroke-width="4" fill="none"/>' if bad else f'<path d="M{x + 79},{ty + 17}l7,8l13,-16" stroke="{col}" stroke-width="4" fill="none"/>') + "</g></g>")
    return out + f'<rect class="sw" x="{x - 96}" y="{y - 78}" width="200" height="3" fill="{ICE}"/>'


def windows(x, y):
    """A system of windows, and agents that go round it."""
    out = f'<ellipse cx="{x}" cy="{y}" rx="98" ry="62" fill="none" stroke="{BLUE}" stroke-opacity=".4" stroke-dasharray="3 6"/>'
    for i, (dx, dy) in enumerate(((-62, -44), (-34, -22), (-6, 0))):
        out += f'<path d="M{x + dx},{y + dy}h72v46h-72Z" fill="{RAISED}" stroke="{TEXT}" stroke-opacity=".55" stroke-width="1.6"/><path d="M{x + dx},{y + dy + 10}h72" stroke="{TEXT}" stroke-opacity=".55" stroke-width="1.6"/><circle cx="{x + dx + 7}" cy="{y + dy + 5}" r="2" fill="{ICE}"/>'
    out += f'<path class="ln" d="M{x + 3},{y + 20}h42M{x + 3},{y + 29}h28M{x + 3},{y + 38}h36" stroke="{MINT}" stroke-width="2.6" fill="none"/>'
    ring = f"M{x - 98},{y}a98,62 0 1 1 196,0a98,62 0 1 1 -196,0"
    return out + "".join(f'<circle r="5" fill="{ICE if i % 2 else TEXT}"><animateMotion dur="9s" begin="{-i * 1.8:.1f}s" repeatCount="indefinite" path="{ring}"/></circle>' for i in range(5))


def case(number, title, kind, text, facts, art, team=DEFENCE):
    W, H, t = 1200, 250, Type()
    main, hot, deep = team
    body = frame(W, H, a=main, b=main) + t.say(number, 30, 196, 170, "none", "Anton", more=f'stroke="{main}" stroke-width="1.4" stroke-opacity=".75"')
    body += t.say(title, 214, 72, 44, TEXT, "Anton", gap=1) + t.say(kind, 216, 104, 16.5, hot, bold=True) + t.wrap(text, 216, 136, 600, 15.5)
    x = 216
    for big, small in facts:
        w = max(t.width(big, 19, bold=True), t.width(small, 12.5)) + 24
        body += f'<path d="M{n(x)},202V236" stroke="{main}" stroke-width="2.4"/>{t.say(big, x + 10, 217, 19, TEXT, bold=True)}{t.say(small, x + 10, 235, 12.5)}'
        x += w + 14
    body += f'<ellipse cx="1030" cy="125" rx="170" ry="120" fill="url(#h)"/>{art(1030, 125)}'
    style = f".v{{opacity:0;animation:v 4.4s steps(1) infinite both}}@keyframes v{{0%{{opacity:0}}12%,88%{{opacity:1}}}}.sw{{animation:sw 4.4s linear infinite}}@keyframes sw{{0%{{transform:none}}36%,100%{{transform:translateY(146px);opacity:0}}35%{{transform:translateY(142px);opacity:1}}}}.ln{{stroke-dasharray:110;animation:ln 4s steps(24) infinite}}@keyframes ln{{0%{{stroke-dashoffset:110}}55%,100%{{stroke-dashoffset:0}}}}"
    return svg(W, H, f"{title}. {kind}. {text} " + ", ".join(f"{b} {s}" for b, s in facts) + ".", t, body, style, f'<radialGradient id="h"><stop offset="0" stop-color="{deep}" stop-opacity=".5"/><stop offset="1" stop-color="{BG}" stop-opacity="0"/></radialGradient>')


def bench():
    W, H, t = 1200, 300, Type()
    nodes = [("ATTACKER", "a machine that misbehaves", HOT), ("WAZUH", "sees it and says so", BLUE), ("THEHIVE", "turns it into a case", BLUE), ("MISP", "knows the usual suspects", BLUE)]
    body = frame(W, H, a=RED) + t.say("A WHOLE SOC ON ONE LAPTOP", 34, 62, 36, TEXT, "Anton", gap=1) + t.say("master’s thesis, in progress", 36, 92, 16.5, ICE, bold=True)
    y, wide, gap = 158, 236, 60
    for i, (name, what, col) in enumerate(nodes):
        x = 34 + i * (wide + gap)
        body += f'<path d="M{x},{y - 34}h{wide - 12}l12,12v76h-{wide - 12}l-12,-12Z" fill="{RAISED}" stroke="{col}" stroke-opacity="{.9 if i == 0 else .75}" stroke-width="1.6"/>{t.say(name, x + 18, y + 4, 25, HOT if i == 0 else TEXT, "Anton", gap=1)}{t.say(what, x + 18, y + 32, 12.4, DIM)}'
        if i < 3:
            a, b = x + wide + 5, x + wide + gap - 6
            body += f'<path d="M{a},{y + 10}H{b}m-9,-6l9,6l-9,6" fill="none" stroke="{RED if i == 0 else BLUE}" stroke-width="2"/>' + "".join(f'<circle r="4" cy="{y + 10}" fill="{HOT if i == 0 else ICE}" opacity="0"><animate attributeName="cx" from="{a}" to="{b}" dur="1.1s" begin="{k * 3.3 + i * 1.1:.1f}s;c{i}{k}.end+{3.3 * 2 - 1.1:.1f}s" id="c{i}{k}"/><animate attributeName="opacity" values="0;1;1;0" dur="1.1s" begin="{k * 3.3 + i * 1.1:.1f}s;c{i}{k}.end+{3.3 * 2 - 1.1:.1f}s"/></circle>' for k in range(2))
    body += t.wrap("Virtual machines attack and defend, the open-source tools watch, and every alert has to earn its place.", 36, 256, 1120, 15.5)
    return svg(W, H, "Now: a whole SOC on one laptop, for my master’s thesis. An attacker machine, Wazuh, TheHive and MISP.", t, body)


def kit():
    W, H, t = 1200, 268, Type()
    body = frame(W, H, a=RED)
    for i, (name, col, lines) in enumerate((("BREAK", HOT, ("Active Directory and Kerberos", "Web and API authentication", "Exploit chaining, CVSS", "Reports, fixes verified")),
                                            ("DEFEND", ICE, ("Sigma, Suricata, YARA", "SIEM triage, MITRE ATT&CK", "Memory forensics, response", "Threat hunting, playbooks")),
                                            ("BUILD", TEXT, ("TypeScript, React, Next.js", "Python, FastAPI, C and C++", "Docker, Kubernetes, VPS", "Linux kernel and eBPF")))):
        x = 40 + i * 388
        body += t.say(name, x, 70, 42, col, "Anton", gap=2) + f'<path d="M{x},88h340" stroke="{col}" stroke-opacity=".5" stroke-width="2"/><rect class="b" x="{x}" y="86" width="46" height="5" fill="{col}" style="animation-delay:{i * .5}s"/>'
        for j, line in enumerate(lines):
            body += f'<rect x="{x}" y="{116 + j * 35}" width="9" height="9" fill="{col}"/>{t.say(line, x + 22, 126 + j * 35, 17)}'
    return svg(W, H, "Toolkit. Break: Active Directory and Kerberos, web and API authentication, exploit chaining. Defend: Sigma, Suricata, YARA, SIEM triage, MITRE ATT&amp;CK, memory forensics. Build: TypeScript, React, Python, Docker, Kubernetes, Linux and eBPF.", t, body,
               ".b{animation:b 3.6s cubic-bezier(.6,0,.4,1) infinite alternate}@keyframes b{to{transform:translateX(294px)}}")


def button(text, what):
    t = Type()
    w = t.width(text, 26, "Anton", gap=1.5) + t.width(what, 14) + 74
    body = f'<path d="M1,1H{n(w - 14)}L{n(w - 1)},14V55H14L1,42Z" fill="{RAISED}" stroke="{BLUE}" stroke-width="1.6"/><path d="M1,1H12V48L1,42Z" fill="{BLUE}"/>{t.say(text, 28, 38, 26, TEXT, "Anton", gap=1.5)}{t.say(what, 28 + t.width(text, 26, "Anton", gap=1.5) + 16, 35, 14)}'
    return svg(round(w), 56, f"{text.title()}: {what}", t, body).replace("<svg ", f'<svg width="{round(w)}" height="56" ', 1)


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    pictures = {
        "hero": hero(), "h-cases": heading("01", "CASE FILES", True), "h-bench": heading("02", "ON THE BENCH"), "h-kit": heading("03", "TOOLKIT", True), "h-more": heading("04", "MORE EVIDENCE"),
        "case-spider": case("01", "ZAK’S SPIDER", "reconnaissance and pentest toolkit", "Pentest commands that fill in your target as you type, a crawler for DNS, certificates and headers, and a graph that ties the notes together. For authorized tests and labs.",
                            (("130", "commands"), ("9", "categories"), ("TypeScript", "React, Vercel functions")), web, ATTACK),
        "case-shield": case("02", "SENTINEL SHIELD", "phishing detection for SOC analysts", "A classifier reads the message, an analyst decides the case. Detections, cases, models and roles in one dashboard, self-hosted.",
                            (("10", "API route modules"), ("TF-IDF", "and logistic regression"), ("FastAPI", "Next.js, Docker")), mail),
        "case-zakos": case("03", "ZAKOS", "a multi-agent operating system in the browser", "A command palette, a graph of notes, an editor that writes to a local vault, and a cockpit for agents that research, code and study.",
                           (("4", "Scrapy spiders"), ("Express", "and Monaco editor"), ("TypeScript", "with Python")), windows),
        "bench": bench(), "kit": kit(), "b-site": button("ZAKARYAOUKIL.COM", "my site"), "b-linkedin": button("LINKEDIN", "zakaryaoukil")}
    for name, text in pictures.items():
        (OUT / f"{name}.svg").write_text(text)
        print(f"{name}.svg", len(text) // 1000, "KB")
