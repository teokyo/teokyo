"""Draws the profile images in assets/. Text becomes outlines, because GitHub blocks web fonts inside images.

  pip install fonttools brotli uharfbuzz
  python build.py [path to teokyo-dev/node_modules]
"""
import io, math, os, random, sys
import uharfbuzz as hb
from fontTools.ttLib import TTFont

HERE = os.path.dirname(os.path.abspath(__file__))
NM = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "../teokyo-dev/node_modules")

def load(path, **axes):
    f = TTFont(os.path.join(NM, path)); f.flavor = None
    b = io.BytesIO(); f.save(b)
    font = hb.Font(hb.Face(b.getvalue()))
    if axes: font.set_variations(axes)
    return font

BG = "@fontsource-variable/bricolage-grotesque/files/bricolage-grotesque-latin-%s-normal.woff2"
F = {
    "poster": load(BG % "wdth", wght=800, wdth=80),
    "head": load(BG % "wdth", wght=700, wdth=100),
    "serif": load("@fontsource/instrument-serif/files/instrument-serif-latin-400-italic.woff2"),
    "mono": load("@fontsource-variable/jetbrains-mono/files/jetbrains-mono-latin-wght-normal.woff2", wght=500),
    "body": load("@fontsource-variable/inter/files/inter-latin-wght-normal.woff2", wght=450),
}

def text(s, font, size, x, y, fill, track=0.0, anchor="start"):
    """Returns (svg path, width)."""
    f = F[font]; k = size / f.face.upem
    buf = hb.Buffer(); buf.add_str(s); buf.guess_segment_properties(); hb.shape(f, buf)
    pen, out = 0.0, []
    n = lambda v: f"{v:.1f}".rstrip("0").rstrip(".")
    width = sum(p.x_advance * k + track * size for p in buf.glyph_positions) - track * size
    x0 = x - (width if anchor == "end" else 0)
    for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
        assert info.codepoint, f"missing glyph in {s!r}"
        ox, oy = x0 + pen + pos.x_offset * k, y - pos.y_offset * k
        P = lambda a, b: f"{n(ox + a * k)} {n(oy - b * k)}"
        d = hb.DrawFuncs()
        d.set_move_to_func(lambda a, b, *_: out.append("M" + P(a, b)))
        d.set_line_to_func(lambda a, b, *_: out.append("L" + P(a, b)))
        d.set_quadratic_to_func(lambda a, b, c, e, *_: out.append(f"Q{P(a, b)} {P(c, e)}"))
        d.set_cubic_to_func(lambda a, b, c, e, g, h, *_: out.append(f"C{P(a, b)} {P(c, e)} {P(g, h)}"))
        d.set_close_path_func(lambda *_: out.append("Z"))
        f.draw_glyph(info.codepoint, d)
        pen += pos.x_advance * k + track * size
    return f'<path fill="{fill}" d="{"".join(out)}"/>', width

# Same palettes as the portfolio: "ember" and "hinomaru".
THEMES = {
    "dark": dict(bg="#0a0a0a", surface="#181615", ink="#f5f1ea", muted="#a39c93", line="#2e2a27",
                 accent="#ff4d00", accent2="#e10600", hot="#ffbe6e", onaccent="#0a0a0a", tape="#f5f1ea", ontape="#0a0a0a", bone="#ddd5c8"),
    "light": dict(bg="#f4efe6", surface="#ebe4d7", ink="#0e0e0e", muted="#605b54", line="#d3cabb",
                  accent="#e60012", accent2="#ff6024", hot="#ffa85c", onaccent="#f4efe6", tape="#0e0e0e", ontape="#f4efe6", bone="#ffffff"),
}

def shade(c, m):
    v = [int(c[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{max(0, min(255, round(a * m))):02x}" for a in v)

def octa(cx, cy, r, color, seed):
    """A real octahedron, rotated and flat shaded."""
    rnd = random.Random(seed); a, b, c = (rnd.uniform(.25, 1.2) for _ in range(3))
    def rot(p):
        x, y, z = p
        x, y = x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)
        y, z = y * math.cos(b) - z * math.sin(b), y * math.sin(b) + z * math.cos(b)
        x, z = x * math.cos(c) + z * math.sin(c), -x * math.sin(c) + z * math.cos(c)
        return x, y, z
    out = ""
    for sx in (1, -1):
        for sy in (1, -1):
            for sz in (1, -1):
                nx, ny, nz = (v / math.sqrt(3) for v in rot((sx, sy, sz)))
                if nz <= 0: continue
                pts = " ".join(f"{cx + r * p[0]:.1f},{cy + r * p[1]:.1f}" for p in map(rot, ((sx, 0, 0), (0, sy, 0), (0, 0, sz))))
                m = .62 + .42 * max(0, -.45 * nx - .65 * ny + .6 * nz)
                col = shade(color, m)
                out += f'<polygon points="{pts}" fill="{col}" stroke="{col}" stroke-width=".8" stroke-linejoin="round"/>'
    return out

def blob(cx, cy, r, amp, seed, n=9):
    """Closed smooth curve around a wobbly circle."""
    rnd = random.Random(seed)
    p = [(cx + math.cos(i / n * math.tau) * q, cy + math.sin(i / n * math.tau) * q) for i in range(n) for q in [r * (1 + rnd.uniform(-amp, amp))]]
    d = f"M{p[0][0]:.1f} {p[0][1]:.1f}"
    for i in range(n):
        p0, p1, p2, p3 = p[i - 1], p[i], p[(i + 1) % n], p[(i + 2) % n]
        d += "C" + " ".join(f"{v:.1f}" for v in (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6, p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6, *p2))
    return d + "Z"

def star(cx, cy, r):
    q = r * .22
    return f"M{cx} {cy - r}Q{cx + q * .6} {cy - q * .6} {cx + r} {cy}Q{cx + q * .6} {cy + q * .6} {cx} {cy + r}Q{cx - q * .6} {cy + q * .6} {cx - r} {cy}Q{cx - q * .6} {cy - q * .6} {cx} {cy - r}Z"

def tape(words, t_fill, t_ink, y, angle, name, secs, back=False):
    x, body = 0.0, ""
    for w in words:
        p, wd = text(w, "poster", 44, x, y + 15.5, t_ink, -.02)
        body += p; x += wd + 34
        body += f'<path fill="{t_ink}" d="{star(round(x, 1), y, 13)}"/>'; x += 34
    reps = math.ceil(1500 / x) + 1
    row = "".join(f'<use href="#{name}" x="{x * i:.1f}"/>' for i in range(reps))
    css = f"@keyframes {name}{{to{{transform:translateX(-{x:.1f}px)}}}}.{name}{{animation:{name} {secs}s linear infinite{' reverse' if back else ''}}}"
    return (f'<defs><g id="{name}">{body}</g></defs><g transform="rotate({angle} 600 {y})"><rect x="-60" y="{y - 31}" width="1320" height="62" fill="{t_fill}"/>'
            f'<g transform="translate(-60 0)"><g class="{name}">{row}</g></g></g>'), css

def svg(w, h, title, css, body, t, r):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{title}"><title>{title}</title>'
            f'<style>{css}@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>'
            f'<clipPath id="frame"><rect width="{w}" height="{h}" rx="{r}"/></clipPath><g clip-path="url(#frame)"><rect width="{w}" height="{h}" fill="{t["bg"]}"/>{body}</g>'
            f'<rect x=".75" y=".75" width="{w - 1.5}" height="{h - 1.5}" rx="{r}" fill="none" stroke="{t["line"]}" stroke-width="1.5"/></svg>')

def banner(t):
    css = ("@keyframes spin{to{transform:rotate(360deg)}}@keyframes bob{from{transform:translateY(-9px) rotate(-5deg)}to{transform:translateY(9px) rotate(7deg)}}"
           ".s{transform-box:view-box;transform-origin:905px 205px;animation:spin 70s linear infinite}.s2{animation-duration:45s;animation-direction:reverse}.s3{animation-duration:32s}"
           ".o{transform-box:fill-box;transform-origin:center;animation:bob 6s ease-in-out infinite alternate}")
    b = f'<line x1="56" y1="63" x2="92" y2="63" stroke="{t["accent"]}" stroke-width="2"/>'
    b += text("PUEBLA, MÉXICO", "mono", 18, 108, 69, t["muted"], .1)[0]
    b += text("Fullstack developer", "head", 56, 54, 140, t["ink"], -.025)[0]
    p, w = text("with an ", "head", 56, 54, 200, t["ink"], -.025); b += p
    b += text("interest for design.", "serif", 61, 54 + w + 4, 200, t["accent"], -.01)[0]
    # orbits behind the sun
    b += f'<g fill="none" stroke-width="2.5"><ellipse cx="905" cy="205" rx="275" ry="104" transform="rotate(-24 905 205)" stroke="{t["accent"]}"/></g>'
    # sun: a toon-shaded blob whose light and shadow drift at different speeds
    sun = blob(905, 205, 140, .13, 21, 8)
    b += f'<defs><pattern id="dots" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(30)"><circle cx="3.5" cy="3.5" r="1.8" fill="{t["accent2"]}"/></pattern><clipPath id="sun"><path class="s" d="{sun}"/></clipPath></defs>'
    lumps = [(850, 140, 62, 7, "s3"), (948, 122, 44, 9, "s2"), (838, 246, 40, 12, "s2"), (922, 226, 50, 15, "s3"), (985, 196, 26, 18, "s3"), (900, 306, 24, 2, "s2")]
    b += f'<g clip-path="url(#sun)"><rect x="700" y="0" width="410" height="410" fill="{t["accent"]}"/><g class="s"><path d="{blob(965, 275, 120, .16, 11)}" fill="url(#dots)"/></g>'
    b += "".join(f'<path class="s {k}" d="{blob(x, y, r, .2, sd, 7)}" fill="{t["hot"]}"/>' for x, y, r, sd, k in lumps) + "</g>"
    b += f'<path d="M653.8 316.9A275 104 -24 0 0 1156.2 93.1" fill="none" stroke="{t["bone"] if t["bg"] == "#0a0a0a" else t["ink"]}" stroke-width="2.5"/>'
    for i, (x, y, r, c) in enumerate([(690, 70, 44, "accent"), (742, 116, 20, "accent2"), (1112, 78, 36, "hot"), (1150, 262, 30, "bone"), (1064, 318, 26, "accent2"),
                                      (672, 282, 20, "bone"), (745, 470, 36, "accent"), (836, 446, 20, "bone"), (962, 484, 28, "accent2"), (1090, 456, 40, "accent"), (1160, 414, 20, "hot")]):
        b += f'<g class="o" style="animation-delay:-{i * 1.7:.1f}s;animation-duration:{5 + i % 4}s">{octa(x, y, r, t[c], i + 3)}</g>'
    p1, c1 = tape(["FIGMA", "TAILWIND", "NEXT.JS", "EXPO", "SUPABASE", "KOTLIN", "ILLUSTRATOR", "PROCREATE"], t["tape"], t["ontape"], 352, 2.2, "ta", 46, True)
    p2, c2 = tape(["REACT", "TYPESCRIPT", "REACT NATIVE", "NODE.JS", "PYTHON", "DJANGO", "PHP"], t["accent"], t["onaccent"], 352, -1.8, "tb", 38)
    b += p1 + p2
    b += text("TEOKYO", "poster", 178, 48, 548, t["ink"], -.015)[0]
    b += text("TEOKYO-DEV.VERCEL.APP", "mono", 18, 1144, 546, t["muted"], .1, "end")[0]
    return svg(1200, 592, "Teokyo, fullstack developer with an interest for design. Puebla, Mexico.", css + c1 + c2, b, t, 28)

# ---- project cards: 600 x 300, motif on the right -------------------------------------------
def m_velt(t):
    g = ""
    for i, c in enumerate((t["bone"], t["hot"], t["accent"])):
        x, y = 392 + i * 4, 58 + i * 44
        g += f'<g class="lift" style="animation-delay:-{i * .7}s"><rect x="{x}" y="{y}" width="184" height="116" rx="14" fill="{c}" stroke="{t["surface"]}" stroke-width="3"/><rect x="{x + 16}" y="{y + 15}" width="26" height="12" rx="4" fill="#0a0a0a" opacity=".75"/><circle cx="{x + 152}" cy="{y + 21}" r="8" fill="#0a0a0a" opacity=".3"/><circle cx="{x + 163}" cy="{y + 21}" r="8" fill="#0a0a0a" opacity=".3"/></g>'
    return g
def m_meridian(t):
    g = f'<circle cx="484" cy="150" r="92" fill="{t["accent"]}"/><g fill="none" stroke="{t["surface"]}" stroke-width="4">'
    g += "".join(f'<ellipse cx="484" cy="150" rx="{r}" ry="92"/>' for r in (30, 64)) + '<path d="M484 58V242M392 150H576M405 104H563M405 196H563"/></g>'
    g += f'<g class="orbit">{octa(484, 40, 20, t["hot"], 5)}</g>'
    return f'<g transform="translate(484 150) scale(.85) translate(-484 -150)">{g}</g>'
def m_repx(t):
    g = ""
    for i, h in enumerate((58, 84, 72, 112, 134, 168)):
        c = t["accent"] if i == 5 else t["bone"] if i % 2 else t["hot"]
        g += f'<rect class="grow" style="animation-delay:{i * .15:.2f}s" x="{392 + i * 31}" y="{236 - h}" width="23" height="{h}" rx="6" fill="{c}"/>'
    return g
def m_komorebi(t):
    g = f'<circle cx="484" cy="150" r="60" fill="{t["hot"]}"/>'
    for i in range(10):
        a = i * 36
        c = t["accent"] if i % 2 else t["accent2"]
        g += f'<path transform="rotate({a} 484 150)" d="M484 {46}C510 74 508 98 484 118C460 98 458 74 484 46Z" fill="{c}"/>'
    return f'<g class="sway">{g}</g>'
CARDS = {
    "velt": ("Velt", ["Personal finance: cards,", "statements and budgets,", "even offline."], "NEXT.JS · EXPO · SUPABASE", m_velt),
    "meridian": ("Meridian", ["A gesture-first Android", "browser built on Firefox’s", "GeckoView engine."], "KOTLIN · GECKOVIEW", m_meridian),
    "repx": ("RepX", ["Strength tracker that works", "offline and syncs with", "Apple Watch."], "REACT NATIVE · SWIFTUI", m_repx),
    "komorebi": ("Komorebi", ["A calmer way to keep", "habits and notes."], "NEXT.JS · MONGODB", m_komorebi),
}
def card(key, t):
    name, lines, stack, motif = CARDS[key]
    css = ("@keyframes lift{to{transform:translateY(-7px)}}.lift{animation:lift 3s ease-in-out infinite alternate}"
           "@keyframes orbit{to{transform:rotate(360deg)}}.orbit{transform-box:view-box;transform-origin:484px 150px;animation:orbit 18s linear infinite}"
           "@keyframes grow{from{transform:scaleY(.6)}}.grow{transform-box:fill-box;transform-origin:bottom;animation:grow 1.2s cubic-bezier(.2,.8,.2,1) both}"
           "@keyframes sway{from{transform:rotate(-9deg)}to{transform:rotate(9deg)}}.sway{transform-box:view-box;transform-origin:484px 150px;animation:sway 7s ease-in-out infinite alternate}")
    b = f'<rect width="600" height="300" fill="{t["surface"]}"/>' + motif(t)
    b += text(name, "poster", 64, 34, 86, t["ink"], -.02)[0]
    for i, l in enumerate(lines): b += text(l, "body", 24, 36, 132 + i * 33, t["muted"], -.01)[0]
    b += text(stack, "mono", 17, 36, 264, t["accent"], .06)[0]
    return svg(600, 300, f"{name}: {' '.join(lines)}", css, b, t, 22)

os.makedirs(os.path.join(HERE, "assets"), exist_ok=True)
for mode, t in THEMES.items():
    for name, s in [("banner", banner(t))] + [(k, card(k, t)) for k in CARDS]:
        with open(os.path.join(HERE, "assets", f"{name}-{mode}.svg"), "w") as f: f.write(s)
        print(f"{name}-{mode}.svg {len(s) // 1024} KB")
