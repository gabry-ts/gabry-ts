# /// script
# requires-python = ">=3.11"
# dependencies = ["fonttools", "brotli", "uharfbuzz"]
# ///
"""Draws banner-dark.svg and banner-light.svg next to this file.

    uv run assets/banner.py

Edit WORDS and ROLE to change what the banner says. Text is drawn as outlines,
because GitHub does not load fonts inside images.
"""
import io
from pathlib import Path
from urllib.request import urlopen

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

NAME = "Gabriele Partiti"
VERB = "builds "
WORDS = [
    ("backends", "12+ years hands-on, 70+ microservices shipped to production"),
    ("Syna", "self-hosted workspace where people and AI agents share one memory"),
    ("Virta", "collaborative design tool that works on real HTML"),
    ("Kaiku", "records and transcribes calls on your Mac"),
]
ROLE = "Senior backend engineer, AI solution architect, Claude Community Ambassador"

CDN = "https://cdn.jsdelivr.net/npm/@fontsource-variable"
GROTESK = f"{CDN}/space-grotesk@5.2.10/files/space-grotesk-latin-wght-normal.woff2"
JETBRAINS = f"{CDN}/jetbrains-mono@5.2.8/files/jetbrains-mono-latin-wght-normal.woff2"

LIME, PINK, BLACK, WHITE = "#d4ff3a", "#ff3d6b", "#0a0a0a", "#f5f5f4"
THEMES = {
    "dark": dict(ink=WHITE, dim="#a1a1aa", mute="#7d7d88", band="#fff", band_alpha=".055", bar_alpha=".08",
                 normal=WHITE, on_normal=BLACK, dot=LIME, caret=LIME),
    "light": dict(ink=BLACK, dim="#52525b", mute="#71717a", band="#000", band_alpha=".045", bar_alpha=".06",
                  normal=BLACK, on_normal="#ffffff", dot=BLACK, caret=BLACK),
}

# Layout, in px
WIDTH = 880
TEXT_X = 46             # left edge of the text
NUMBER_X = 16.4         # left edge of the line numbers
BIG, TRACKING = 104, -0.036
SMALL, CHAR = 16, 9.6   # mono size and the width of one character
ROW, BASELINE = 112, 85
CURRENT_Y = ROW - 4     # line 2, the one being edited
HINT_Y = CURRENT_Y + ROW
ROLE_Y = HINT_Y + 38
STATUS_Y, STATUS_H = ROLE_Y + 44, 32
HEIGHT = STATUS_Y + STATUS_H


def num(value, digits=2):
    return f"{value:.{digits}f}".rstrip("0").rstrip(".")


class Face:
    def __init__(self, data, weight, prefix):
        font = TTFont(io.BytesIO(data))
        font.flavor = None
        self.font = instantiateVariableFont(font, {"wght": weight})
        raw = io.BytesIO()
        self.font.save(raw)
        self.shaper = hb.Font(hb.Face(raw.getvalue()))
        self.outlines, self.prefix, self.used = self.font.getGlyphSet(), prefix, {}

    def shape(self, text):
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(self.shaper, buf, {"kern": True, "liga": False, "calt": False})
        x, glyphs = 0, []
        for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
            glyphs.append((self.font.getGlyphName(info.codepoint), x + pos.x_offset))
            x += pos.x_advance
        return glyphs

    def ref(self, glyph):
        if glyph not in self.used:
            pen = SVGPathPen(self.outlines, ntos=lambda v: str(round(v)))
            self.outlines[glyph].draw(pen)
            self.used[glyph] = (f"{self.prefix}{len(self.used)}", pen.getCommands())
        return self.used[glyph][0]

    def defs(self):
        return "".join(f'<path id="{i}" d="{d}"/>' for i, d in self.used.values() if d)


grotesk, jetbrains = (urlopen(url).read() for url in (GROTESK, JETBRAINS))
display, mono, bold = Face(grotesk, 700, "d"), Face(jetbrains, 400, "m"), Face(jetbrains, 700, "b")


def letters(text):
    """Glyph names and left edges of a line of display type."""
    glyphs, shift, out = display.shape(text), 0, []
    for i, (glyph, x) in enumerate(glyphs):
        if glyph == "t" and i and glyphs[i - 1][0] == "r":
            shift += 3.5  # r and t touch at this tracking
        out.append((glyph, TEXT_X + x * BIG / 1000 + i * BIG * TRACKING + shift))
    return out


def letter_x(word, k):
    """Left edge of letter k of the word, or the spot after it when k is its length."""
    return letters(VERB + word[:k] + ".")[-1][1] + (8 if k == len(word) and k else 0)


SELECT_X = letters(VERB + WORDS[0][0])[len(VERB)][1] - 4  # the selection starts just before the word

# The session: a list of (start time, state)
session, clock = [], 0.0


def step(seconds, **state):
    global clock
    session.append((clock, state))
    clock += seconds


def visual(i, seconds, dirty=True):
    word = WORDS[i][0]
    step(seconds, mode="VISUAL", word=i, typed=len(word), block=(SELECT_X, letter_x(word, len(word)) - 1),
         covered=set(range(len(word))), hint=i, keys="viw", col=len(VERB + word), dirty=dirty, cmd="")


def normal(i, seconds, keys="<Esc>", cmd=""):
    word = WORDS[i][0]
    step(seconds, mode="NORMAL", word=i, typed=len(word),
         block=(letter_x(word, len(word) - 1) + 2.5, letter_x(word, len(word)) - 1),
         covered={len(word) - 1}, hint=i, keys=keys, col=len(VERB + word), dirty=True, cmd=cmd)


def insert(i, k, seconds, keys=""):
    x = letter_x(WORDS[i][0], k)
    step(seconds, mode="INSERT", word=i, typed=k, block=(x + 1, x + 6), covered=set(), hint=None, keys=keys,
         col=len(VERB) + 1 + k, dirty=True, cmd="")


RHYTHM = [.13, .10, .15, .09, .12, .11, .14, .10]
visual(0, 2.7, dirty=False)
for i, (word, _) in list(enumerate(WORDS))[1:]:
    insert(i, 0, .34, "c")
    for k in range(1, len(word) + 1):
        insert(i, k, RHYTHM[(i + k) % 8] + (.22 if k == len(word) else 0))
    normal(i, .42)
    visual(i, 3.0)
last = len(WORDS) - 1
normal(last, .45)
for cmd, seconds in ((":", .26), (":w", .14), (":wq", 1.1)):
    normal(last, seconds, "", cmd)
states = [state for _, state in session]


class Timeline:
    """Turns one value per state into CSS keyframes. Everything snaps, nothing eases."""

    def __init__(self):
        self.names = {}

    def play(self, values, css):
        steps = [(0, values[0])]
        for (at, _), value in zip(session, values):
            if value != steps[-1][1]:
                steps.append((at, value))
        if len(steps) == 1:
            return None
        frames = "".join(f"{num(at / clock * 100, 3)}%{{{css(value)}}}" for at, value in steps)
        return self.names.setdefault(frames, f"k{len(self.names)}")

    def style(self):
        rules = "".join(f"@keyframes {k}{{{frames}}}.{k}{{animation-name:{k}}}" for frames, k in self.names.items())
        return (f"*{{animation:0s step-end infinite}}[class]{{animation-duration:{num(clock)}s}}{rules}"
                "@media(prefers-reduced-motion:reduce){*{animation:none!important}}")


def draw(c):
    time, out = Timeline(), []

    def when(test):
        """Attributes of something that is there only while test(state) is true."""
        values = [int(bool(test(s))) for s in states]
        name = time.play(values, lambda v: f"opacity:{v}")
        return (f' class="{name}"' if name else "") + ("" if values[0] else ' opacity="0"')

    def small(text, x, y, fill, attrs="", face=mono):
        scale = num(SMALL / 1000, 4)
        glyphs = "".join(f'<use href="#{face.ref(g)}" x="{round(gx)}"/>' for g, gx in face.shape(text) if g != "space")
        out.append(f'<g transform="translate({num(x)} {num(y)}) scale({scale} -{scale})" fill="{fill}"{attrs}>{glyphs}</g>')

    def big(glyph, x, y, fill, attrs=""):
        scale = num(BIG / 1000, 4)
        return (f'<use href="#{display.ref(glyph)}" transform="translate({num(x)} {num(y)}) scale({scale} -{scale})"'
                f' fill="{fill}"{attrs}/>')

    # Cursor line, relative line numbers, the two display lines
    out.append(f'<rect y="{CURRENT_Y}" width="{WIDTH}" height="{ROW}" fill="{c["band"]}" fill-opacity="{c["band_alpha"]}"/>')
    small("1", NUMBER_X, BASELINE, c["mute"])
    small("2", NUMBER_X, CURRENT_Y + BASELINE, c["ink"])
    small("1", NUMBER_X, ROLE_Y + 22, c["mute"])
    for text, y in ((NAME, BASELINE), (VERB, CURRENT_Y + BASELINE)):
        out.extend(big(g, x, y, c["ink"]) for g, x in letters(text) if g != "space")

    # One rectangle is the selection, the block cursor and the insert bar
    left, right = states[0]["block"]
    move = time.play([s["block"] for s in states],
                     lambda b: f"transform:translateX({num(b[0])}px) scaleX({num((b[1] - b[0]) / 100, 4)})")
    tint = time.play([c["caret"] if s["mode"] == "INSERT" else LIME for s in states], lambda v: f"fill:{v}")
    out.append(f'<g transform="translate(0 {CURRENT_Y})" fill="{LIME}"' + (f' class="{tint}"' if tint else "")
               + f'><rect width="100" height="{ROW}" class="{move}" '
               f'transform="translate({num(left)} 0) scale({num((right - left) / 100, 4)} 1)"/></g>')

    # The word being edited, letter by letter: black on the rectangle, ink elsewhere
    for i, (word, _) in enumerate(WORDS):
        for j, (glyph, x) in enumerate(letters(VERB + word)[len(VERB):]):
            shown = when(lambda s: s["word"] == i and s["typed"] > j)
            fill, attrs = BLACK, ""
            if c["ink"] != BLACK:
                fills = []
                for s in states:
                    if s["word"] == i and s["typed"] > j:
                        fills.append(BLACK if j in s["covered"] else c["ink"])
                    else:
                        fills.append(fills[-1] if fills else BLACK)  # hidden, so keep the last colour
                name = time.play(fills, lambda v: f"fill:{v}")
                fill, attrs = fills[0], f' class="{name}"' if name else ""
            out.append(f"<g{shown}>{big(glyph, x, CURRENT_Y + BASELINE, fill, attrs)}</g>")

    # Virtual text under the line, then the role
    for i, (_, hint) in enumerate(WORDS):
        out.append(f'<g{when(lambda s: s["hint"] == i)}><circle cx="{TEXT_X + 9}" cy="{HINT_Y + 20.5}" r="4.5" fill="{c["dot"]}"/>')
        small(hint, TEXT_X + 24, HINT_Y + 26, c["ink"])
        out.append("</g>")
    small(ROLE, TEXT_X + 4, ROLE_Y + 22, c["dim"])

    # Status line, replaced by the command line at the end
    y, top = STATUS_Y + 21.5, STATUS_Y
    out.append(f'<rect y="{top}" width="{WIDTH}" height="{STATUS_H}" fill="{c["band"]}" fill-opacity="{c["bar_alpha"]}"/>')
    out.append(f'<g{when(lambda s: not s["cmd"])}>')
    for mode, back, front in (("NORMAL", c["normal"], c["on_normal"]), ("INSERT", PINK, BLACK), ("VISUAL", LIME, BLACK)):
        out.append(f'<g{when(lambda s: s["mode"] == mode)}><rect y="{top}" width="86" height="{STATUS_H}" fill="{back}"/>')
        small(mode, 14.2, y, front, face=bold)
        out.append("</g>")
    out.append(f'<path d="M107 {top + 10.5}v11M107 {top + 19}c0-4 8-2 8-7" fill="none" stroke="{c["dim"]}" stroke-width="1.5"/>'
               f'<g fill="{c["dim"]}">' + "".join(f'<circle cx="{cx}" cy="{top + cy}" r="2.3"/>' for cx, cy in ((107, 9), (107, 23), (115, 10.5))) + "</g>")
    small("main", 125, y, c["dim"])
    small("README.md", 187, y, c["ink"])
    small("[+]", 283, y, c["dim"], when(lambda s: s["dirty"]))
    for keys in ("viw", "c", "<Esc>"):
        small(keys, WIDTH - 119 - CHAR * len(keys), y, c["ink"], when(lambda s: s["keys"] == keys))
    small("66%", WIDTH - 97.2, y, c["dim"])
    small("2:", WIDTH - 52.4, y, c["dim"])
    for col in sorted({s["col"] for s in states}):
        small(str(col), WIDTH - 33.2, y, c["dim"], when(lambda s: s["col"] == col))
    out.append("</g>")
    for j, char in enumerate(":wq"):
        small(char, 14.2 + CHAR * j, y, c["ink"], when(lambda s: len(s["cmd"]) > j))
    name = time.play([len(s["cmd"]) for s in states],
                     lambda v: f"opacity:{int(v > 0)};transform:translateX({num(14.2 + CHAR * v)}px)")
    out.append(f'<rect y="{top + 6}" width="{CHAR}" height="20" fill="{LIME}" class="{name}" opacity="0"/>')

    words = [word for word, _ in WORDS]
    label = f"{NAME} {VERB}{', '.join(words[:-1])} and {words[-1]}. {ROLE}."
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {HEIGHT}" width="{WIDTH}" height="{HEIGHT}" role="img" aria-label="{label}">'
            f"<style>{time.style()}</style><defs>{display.defs()}{mono.defs()}{bold.defs()}</defs>{''.join(out)}</svg>\n")


for theme, colors in THEMES.items():
    Path(__file__).with_name(f"banner-{theme}.svg").write_text(draw(colors))
