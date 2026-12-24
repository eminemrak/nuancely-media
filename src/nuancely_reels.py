"""Nuancely reels toolkit: shared drawing helpers, the app-promo outro, rendering and audio.

Formats (each a function t -> PIL.Image for its own part, before the promo):
  quiz   - "3 SANİYEN VAR": word + two options + countdown, reveal, explanation panel
  feeling - "Bu duygunun bir adı var": feeling sentence, word typed in, meaning + example

Usage from a spec file:  python3 nuancely_reels.py spec.json OUT.mp4 [--stills]
"""
import json, math, os, subprocess, sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, FPS = 1080, 1920, 30
FD = "/usr/share/fonts/truetype/google-fonts/"
HERE = os.path.dirname(os.path.abspath(__file__))
CREAM = (253, 249, 246); BROWN = (157, 68, 1); INK = (43, 26, 16)
PEACH = (249, 226, 212); WHITE = (255, 255, 255); MUTED = (110, 80, 60)
GREEN = (46, 125, 50); GREEN_BG = (230, 244, 234); RED = (198, 40, 40); RED_BG = (253, 236, 236)
DEFAULT_SRC = "/mnt/user-data/uploads/abd43367-ScreenRecording_12-04-2026_19-35-40_1.MP4"

_fc = {}
def font(w, s):
    k = (w, int(s))
    if k not in _fc:
        _fc[k] = ImageFont.truetype(FD + f"Poppins-{w}.ttf", int(s))
    return _fc[k]

def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def ease_out(x): x = clamp(x); return 1 - (1 - x) ** 3
def ease_back(x):
    x = clamp(x); c1, c3 = 1.70158, 2.70158
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2
def mix(c1, c2, t): t = clamp(t); return tuple(int(a + (b - a) * t) for a, b in zip(c1, c2))

def ctext(d, cx, y, text, f, fill):
    d.text((cx - d.textlength(text, font=f) / 2, y), text, font=f, fill=fill)

def pill(d, cx, y, text, f, bg, fg, padx=34, pady=16):
    bb = d.textbbox((0, 0), text, font=f)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    x0 = cx - tw / 2 - padx
    d.rounded_rectangle((x0, y, x0 + tw + 2 * padx, y + th + 2 * pady), radius=(th + 2 * pady) / 2, fill=bg)
    d.text((x0 + padx - bb[0], y + pady - bb[1]), text, font=f, fill=fg)

def scaled_layer(draw_fn, scale, cx, cy, size):
    lw, lh = size
    layer = Image.new("RGBA", (lw, lh), (0, 0, 0, 0))
    draw_fn(ImageDraw.Draw(layer), lw, lh)
    if abs(scale - 1) > 1e-3:
        layer = layer.resize((max(1, int(lw * scale)), max(1, int(lh * scale))), Image.LANCZOS)
    return layer, (int(cx - layer.width / 2), int(cy - layer.height / 2))

def paste_scaled(im, draw_fn, scale, cx, cy, size):
    layer, pos = scaled_layer(draw_fn, max(0.01, scale), cx, cy, size)
    im.paste(layer, pos, layer)

def check(d, cx, cy, r, color):
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=color)
    d.line([(cx - r * 0.45, cy + r * 0.02), (cx - r * 0.1, cy + r * 0.38), (cx + r * 0.5, cy - r * 0.35)],
           fill=WHITE, width=max(4, r // 4), joint="curve")

def cross(d, cx, cy, r, color):
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=color)
    w = max(4, r // 4); k = r * 0.38
    d.line([(cx - k, cy - k), (cx + k, cy + k)], fill=WHITE, width=w)
    d.line([(cx - k, cy + k), (cx + k, cy - k)], fill=WHITE, width=w)

def wrap(d, text, f, maxw):
    words, lines, cur = text.split(), [], ""
    for w_ in words:
        trial = (cur + " " + w_).strip()
        if d.textlength(trial, font=f) <= maxw:
            cur = trial
        else:
            lines.append(cur); cur = w_
    if cur: lines.append(cur)
    return lines

# ------------------------------------------------------------- app identity
ICON_PATH = os.path.join(HERE, "..", "assets", "app-icon.png")
_icon_cache = {}
def app_icon(size):
    if size not in _icon_cache:
        ic = Image.open(ICON_PATH).convert("RGBA").resize((size, size), Image.LANCZOS)
        m = Image.new("L", (size * 4, size * 4), 0)
        ImageDraw.Draw(m).rounded_rectangle((0, 0, size * 4 - 1, size * 4 - 1), int(size * 4 * 0.225), fill=255)
        m = m.resize((size, size), Image.LANCZOS)
        out = Image.new("RGBA", (size, size), (0, 0, 0, 0)); out.paste(ic, (0, 0), m)
        # hairline border so the icon reads as an app icon on the cream background
        ring = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        ImageDraw.Draw(ring).rounded_rectangle((0, 0, size - 1, size - 1), int(size * 0.225), outline=(225, 205, 190, 255), width=max(2, size // 60))
        out.alpha_composite(ring)
        _icon_cache[size] = out
    return _icon_cache[size]

APP_NAME = "Nuancely"
APP_SUB = "App Store ve Play Store'da"

def _phone_glyph(d, x, y, h, col):
    w = int(h * 0.6)
    d.rounded_rectangle((x, y, x + w, y + h), max(3, h // 6), outline=col, width=max(2, h // 11))
    d.line([(x + w * 0.35, y + h * 0.86), (x + w * 0.65, y + h * 0.86)], fill=col, width=max(2, h // 12))
    return w

def _download_glyph(d, cx, cy, s, col):
    w = max(3, s // 7)
    d.line([(cx, cy - s * 0.45), (cx, cy + s * 0.2)], fill=col, width=w)
    d.line([(cx - s * 0.3, cy - s * 0.08), (cx, cy + s * 0.22), (cx + s * 0.3, cy - s * 0.08)], fill=col, width=w, joint="curve")
    d.line([(cx - s * 0.4, cy + s * 0.45), (cx + s * 0.4, cy + s * 0.45)], fill=col, width=w)

BAR_H = 156
def app_bar(im, y=112, alpha=1.0):
    """Persistent app-store-style row: big icon, name, 'mobile app · App Store', download button."""
    bar = Image.new("RGBA", (W, BAR_H + 20), (0, 0, 0, 0)); d = ImageDraw.Draw(bar)
    x0, x1 = 70, W - 70
    sh = Image.new("L", bar.size, 0)
    ImageDraw.Draw(sh).rounded_rectangle((x0, 14, x1, BAR_H + 6), 40, fill=60)
    bar.paste(Image.new("RGBA", bar.size, (120, 60, 20, 255)), (0, 0), sh.filter(ImageFilter.GaussianBlur(8)))
    d.rounded_rectangle((x0, 6, x1, BAR_H), 40, fill=(255, 255, 255, 255), outline=PEACH + (255,), width=3)
    ic = app_icon(118); bar.paste(ic, (x0 + 18, 6 + (BAR_H - 6 - 118) // 2), ic)
    tx = x0 + 156
    d.text((tx, 28), APP_NAME, font=font("Bold", 48), fill=INK)
    gw = _phone_glyph(d, tx + 2, 96, 34, BROWN)
    d.text((tx + gw + 14, 92), APP_SUB, font=font("Medium", 30), fill=MUTED)
    # download button
    f = font("Bold", 34); lab = "İNDİR"; tw = d.textlength(lab, font=f)
    bw = tw + 110; bx1 = x1 - 24; bx0 = bx1 - bw; by0, by1 = 48, 114
    d.rounded_rectangle((bx0, by0, bx1, by1), 33, fill=BROWN)
    _download_glyph(d, bx0 + 38, (by0 + by1) / 2, 30, CREAM)
    d.text((bx0 + 66, by0 + 12), lab, font=f, fill=CREAM)
    if alpha < 1:
        bar.putalpha(bar.getchannel("A").point(lambda v: int(v * alpha)))
    im.paste(bar, (0, y), bar)

BODY_SCALE, BODY_Y = 0.92, 150
BAR_IN = 1.5  # clean hook first; the app bar slides in once the viewer is hooked
def with_app_bar(body_im, t=99.0, bar_in=BAR_IN):
    """Shrink the body slightly and put the app bar above it (slides in at bar_in)."""
    bw, bh = int(W * BODY_SCALE), int(H * BODY_SCALE)
    canvas = Image.new("RGB", (W, H), CREAM)
    canvas.paste(body_im.resize((bw, bh), Image.LANCZOS), ((W - bw) // 2, BODY_Y))
    q = ease_out((t - bar_in) / 0.4)
    if q > 0:
        app_bar(canvas, y=int(112 - 60 * (1 - q)), alpha=q)
    return canvas

# ---------------------------------------------------------------- quiz format
class Quiz:
    """spec: word, options [[label, correct], [label, correct]], meaning_title, meaning_lines, contrast_lines"""
    T_REVEAL, T_PANEL, T_CTA, END = 3.3, 4.4, 6.4, 7.6
    def __init__(self, s):
        self.s = s
        self.count = s.get("count", 3)
        self.T_REVEAL = s.get("reveal_at", self.count + 0.3)
        self.T_PANEL = s.get("panel_at", self.T_REVEAL + 1.1)
        self.T_CTA = s.get("cta_at", self.T_PANEL + 2.0)
        self.END = s.get("quiz_end", self.T_CTA + 1.2)

    def ticks(self):  # audio events (time, kind)
        return [(float(i), "tick") for i in range(self.count)] + [(self.T_REVEAL, "chime")]

    def frame(self, t):
        s = self.s
        im = Image.new("RGB", (W, H), CREAM); d = ImageDraw.Draw(im)
        pill(d, W / 2, 170, s.get("badge", f"{self.count} SANİYEN VAR"), font("Bold", 36), BROWN, CREAM)
        word = s["word"]
        def draw_word(ld, lw, lh):
            size = 200
            while ld.textlength(word, font=font("Bold", size)) > lw - 40: size -= 8
            f = font("Bold", size)
            ld.text(((lw - ld.textlength(word, font=f)) / 2, 0), word, font=f, fill=BROWN)
            f2 = font("Medium", 76)
            q = s.get("question", "ne demek?")
            ld.text(((lw - ld.textlength(q, font=f2)) / 2, 300), q, font=f2, fill=INK)
        paste_scaled(im, draw_word, 0.92 + 0.08 * ease_back(t / 0.35), W / 2, 500, (1000, 410))
        d = ImageDraw.Draw(im)
        cx, cy, r = W / 2, 890, 120
        if t < self.T_REVEAL:
            p = clamp(t / self.T_REVEAL)
            d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=PEACH, width=18)
            end = -90 + 360 * (1 - p)
            if end > -89.5:
                d.arc((cx - r, cy - r, cx + r, cy + r), -90, end, fill=BROWN, width=18)
            n = max(1, self.count - int(t)); frac = t - int(t)
            fnum = font("Bold", int(130 * (1.0 + 0.25 * (1 - ease_out(frac / 0.25)))))
            bb = d.textbbox((0, 0), str(n), font=fnum)
            d.text((cx - (bb[2] - bb[0]) / 2 - bb[0], cy - (bb[3] - bb[1]) / 2 - bb[1]), str(n), font=fnum, fill=INK)
        else:
            check(d, cx, cy, max(1, int(r * ease_back((t - self.T_REVEAL) / 0.3))), GREEN)
        cp = s.get("comment_prompt", "A mı, B mi? Yoruma yaz")
        ca = s.get("comment_at", 0.5)
        hint = s.get("hint"); hint_at = s.get("hint_at", 3.0)
        if hint and hint_at <= t < self.T_REVEAL:
            q = ease_back((t - hint_at) / 0.35)
            paste_scaled(im, lambda ld, lw, lh: pill(ld, lw / 2, 0, hint, font("Bold", 40), BROWN, CREAM, padx=36, pady=16),
                         q, W / 2, 1085, (980, 90))
            d = ImageDraw.Draw(im)
        if cp and ca <= t < (hint_at if hint else self.T_REVEAL):
            q = ease_back((t - ca) / 0.35) * (1 + 0.03 * math.sin(t * 9))
            paste_scaled(im, lambda ld, lw, lh: pill(ld, lw / 2, 0, cp, font("Bold", 40), PEACH, BROWN, padx=36, pady=16),
                         q, W / 2, 1085, (900, 90))
            d = ImageDraw.Draw(im)
        X0, X1, CH = 110, 970, 170
        for i, ((label, correct), y) in enumerate(zip(s["options"], [1160, 1370])):
            letter = "AB"[i]
            bg, border, lc = WHITE, PEACH, BROWN
            if t >= self.T_REVEAL:
                q = ease_out((t - self.T_REVEAL) / 0.25)
                tgt = (GREEN_BG, GREEN) if correct else (RED_BG, RED)
                bg, border = mix(WHITE, tgt[0], q), mix(PEACH, tgt[1], q)
            dx = 0
            if t >= self.T_REVEAL and not correct and t < self.T_REVEAL + 0.4:
                dx = int(14 * math.sin((t - self.T_REVEAL) * 60) * (1 - (t - self.T_REVEAL) / 0.4))
            d.rounded_rectangle((X0 + dx, y, X1 + dx, y + CH), 40, fill=bg, outline=border, width=6)
            ccx, ccy = X0 + 95 + dx, y + CH / 2
            if t >= self.T_REVEAL:
                (check if correct else cross)(d, ccx, ccy, 42, GREEN if correct else RED)
            else:
                d.ellipse((ccx - 42, ccy - 42, ccx + 42, ccy + 42), fill=PEACH)
                fl = font("Bold", 40); bb = d.textbbox((0, 0), letter, font=fl)
                d.text((ccx - (bb[2] - bb[0]) / 2 - bb[0], ccy - (bb[3] - bb[1]) / 2 - bb[1]), letter, font=fl, fill=BROWN)
            size = 66
            while d.textlength(label, font=font("Bold", size)) > X1 - X0 - 210: size -= 4
            fo = font("Bold", size); bb = d.textbbox((0, 0), label, font=fo)
            d.text((X0 + 175 + dx, ccy - (bb[3] - bb[1]) / 2 - bb[1]), label, font=fo, fill=INK)
        if s.get("tease") and t >= self.T_REVEAL + 0.35:
            q = ease_back((t - self.T_REVEAL - 0.35) / 0.35)
            paste_scaled(im, lambda ld, lw, lh: pill(ld, lw / 2, 0, s["tease"], font("Bold", 46), BROWN, CREAM, padx=44, pady=24),
                         q, W / 2, 1660, (1000, 110))
            d = ImageDraw.Draw(im)
        if t >= self.T_PANEL:
            q = ease_out((t - self.T_PANEL) / 0.45)
            top = int(H - (H - 745) * q)
            d.rounded_rectangle((40, top, W - 40, H + 60), 60, fill=BROWN)
            x, y = 120, top + 80
            tsz = 74
            while d.textlength(s["meaning_title"], font=font("Bold", tsz)) > W - 260: tsz -= 4
            d.text((x, y + (74 - tsz) * 0.6), s["meaning_title"], font=font("Bold", tsz), fill=CREAM); y += 130
            for line in s["meaning_lines"]:
                d.text((x, y), line, font=font("Medium", 48), fill=CREAM); y += 66
            y += 30
            d.line([(x, y), (W - 120, y)], fill=(201, 120, 60), width=3); y += 40
            for line in s["contrast_lines"]:
                d.text((x, y), line, font=font("Bold", 48), fill=PEACH); y += 64
            y += 36
            if s.get("example"):
                ex_at = s.get("example_at", self.T_PANEL + 0.9)
                fe = font("Italic", 46)
                ex = wrap(d, "“" + s["example"] + "”", fe, W - 260)
                if t >= ex_at:
                    qe = ease_out((t - ex_at) / 0.4)
                    yy = y
                    for line in ex:
                        d.text((x, yy + int(20 * (1 - qe))), line, font=fe, fill=mix(BROWN, CREAM, qe)); yy += 62
                y += 62 * len(ex) + 30
            if t >= self.T_CTA:
                c = ease_back((t - self.T_CTA) / 0.35)
                cta = s.get("cta", "Takip et · her gün yeni bir kelime quizi")
                paste_scaled(im, lambda ld, lw, lh: pill(ld, lw / 2, 0, cta, font("Bold", 40), CREAM, BROWN, padx=40, pady=24),
                             c, W / 2, y + 50, (1040, 110))
                d = ImageDraw.Draw(im)
                ctext(d, W / 2, y + 150, "@nuancely.app", font("Bold", 40), PEACH)
        return im

# ------------------------------------------------------------- feeling format
class Feeling:
    """spec: hook_lines (2-3 lines), word, word_type, meaning_lines, example, cta"""
    T_WORD, T_MEANING, T_EXAMPLE, T_CTA, END = 1.9, 3.3, 4.9, 6.3, 7.8
    def __init__(self, s):
        self.s = s

    def ticks(self):
        n = len(self.s["word"])
        ev = [(self.T_WORD + i * 0.09, "key") for i in range(n)]
        return ev + [(self.T_MEANING, "chime")]

    def frame(self, t):
        s = self.s
        im = Image.new("RGB", (W, H), CREAM); d = ImageDraw.Draw(im)
        # hook: fully readable on frame 0, gentle drift up as the word arrives
        rise = ease_out((t - self.T_WORD + 0.3) / 0.6) if t > self.T_WORD - 0.3 else 0
        hy = 540 - 300 * rise
        hs = 1.0 - 0.25 * rise
        lines = s["hook_lines"]
        def draw_hook(ld, lw, lh):
            y = 0
            for i, line in enumerate(lines):
                f = font("Bold", 96)
                col = BROWN if i == len(lines) - 1 else INK
                ld.text(((lw - ld.textlength(line, font=f)) / 2, y), line, font=f, fill=col); y += 124
        # first-frame motion: each line slides/pops in quickly but is already mostly visible at t=0
        pop = 0.94 + 0.06 * ease_back(t / 0.3)
        paste_scaled(im, draw_hook, pop * hs, W / 2, hy + 62 * len(lines), (1060, 124 * len(lines) + 20))
        d = ImageDraw.Draw(im)
        if t < self.T_WORD:
            # pulsing arrow hint
            a = 0.5 + 0.5 * math.sin(t * 7)
            yy = 1010 + 14 * a; col = mix(PEACH, BROWN, a)
            d.line([(W / 2 - 40, yy), (W / 2, yy + 40), (W / 2 + 40, yy)], fill=col, width=14, joint="curve")
        # word typed in
        if t >= self.T_WORD:
            word = s["word"]
            k = min(len(word), int((t - self.T_WORD) / 0.09) + 1)
            shown = word[:k]
            f = font("Bold", 190)
            while d.textlength(word, font=f) > W - 140: f = font("Bold", f.size - 8)
            full_w = d.textlength(word, font=f)
            x0 = (W - full_w) / 2
            d.text((x0, 700), shown, font=f, fill=BROWN)
            if k < len(word) or (t - self.T_WORD) % 0.6 < 0.3:
                cxp = x0 + d.textlength(shown, font=f) + 8
                if t < self.T_MEANING + 0.6:
                    d.rectangle((cxp, 745, cxp + 10, 905), fill=BROWN)
            if s.get("word_type"):
                q = ease_out((t - self.T_WORD - 0.5) / 0.4)
                if q > 0:
                    ctext(d, W / 2, 925, s["word_type"], font("Medium", 40), mix(CREAM, MUTED, q))
        if t >= self.T_MEANING:
            q = ease_out((t - self.T_MEANING) / 0.4)
            y = 1030 + int(30 * (1 - q))
            col = mix(CREAM, INK, q)
            for line in s["meaning_lines"]:
                ctext(d, W / 2, y, line, font("Medium", 54), col); y += 76
        if t >= self.T_EXAMPLE:
            q = ease_out((t - self.T_EXAMPLE) / 0.4)
            y = 1030 + 76 * len(s["meaning_lines"]) + 40
            f = font("Italic", 46)
            ex = wrap(d, "“" + s["example"] + "”", f, 820)
            box_h = 50 + 62 * len(ex)
            d.rounded_rectangle((110, y, W - 110, y + box_h), 32, fill=mix(CREAM, PEACH, q))
            yy = y + 24
            for line in ex:
                ctext(d, W / 2, yy, line, f, mix(PEACH, MUTED, q)); yy += 62
        if t >= self.T_CTA:
            c = ease_back((t - self.T_CTA) / 0.35)
            cta = s.get("cta", "Bu kelimeyi biliyor muydun? Yoruma yaz")
            paste_scaled(im, lambda ld, lw, lh: pill(ld, lw / 2, 0, cta, font("Bold", 42), BROWN, CREAM, padx=44, pady=24),
                         c, W / 2, 1590, (1040, 110))
        return im

class Chain:
    """Two quizzes back to back: q1 ends right after its reveal (no explanation), q2 plays in full.
    spec: q1, q2 (quiz specs), cut (seconds into q1 where q2 starts)"""
    def __init__(self, s):
        self.s = s
        q1 = dict(s["q1"]); q1.update({"panel_at": 999, "cta_at": 999, "quiz_end": 999})
        self.q1, self.q2 = Quiz(q1), Quiz(s["q2"])
        self.cut = s.get("cut", self.q1.T_REVEAL + 1.6)
        self.END = self.cut + self.q2.END

    def ticks(self):
        return [t for t in self.q1.ticks() if t[0] < self.cut] + [(t + self.cut, k) for t, k in self.q2.ticks()]

    def frame(self, t):
        return self.q1.frame(t) if t < self.cut else self.q2.frame(t - self.cut)

FORMATS = {"quiz": Quiz, "feeling": Feeling, "chain": Chain}

# --------------------------------------------------------------- promo outro
class Promo:
    DUR = 5.4
    PH_H, PH_W = 620, 302
    def __init__(self, src=DEFAULT_SRC, src_start=1.8, subtitle="Günlük Kelime & Quiz · Mobil uygulama",
                 chips=("Pratik: günde 10 saniye yeter", "Kolay: tek parmakla oyna", "İnternetsiz de çalışır"),
                 cta="App Store'dan indir  ·  bağlantı profilde", title=None):
        self.subtitle, self.chips, self.cta = subtitle, chips, cta
        self.x, self.y = (W - self.PH_W) // 2, 640
        n = int((self.DUR + 0.5) * FPS)
        raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", str(src_start), "-i", src, "-t", f"{n / FPS:.3f}",
                              "-vf", f"fps={FPS},crop=884:1810:0:110,scale={self.PH_W}:{self.PH_H}", "-f", "rawvideo",
                              "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
        sz = self.PH_W * self.PH_H * 3
        self.frames = [Image.frombuffer("RGB", (self.PH_W, self.PH_H), raw[i * sz:(i + 1) * sz]) for i in range(len(raw) // sz)]
        self.mask = Image.new("L", (self.PH_W, self.PH_H), 0)
        ImageDraw.Draw(self.mask).rounded_rectangle((0, 0, self.PH_W - 1, self.PH_H - 1), 30, fill=255)
        sh = Image.new("L", (W, H), 0)
        ImageDraw.Draw(sh).rounded_rectangle((self.x, self.y + 14, self.x + self.PH_W, self.y + self.PH_H + 14), 30, fill=70)
        self.shadow = sh.filter(ImageFilter.GaussianBlur(22))
        ish = Image.new("L", (W, H), 0)
        ImageDraw.Draw(ish).rounded_rectangle((W / 2 - 115, 175, W / 2 + 115, 405), 52, fill=60)
        self.icon_shadow = ish.filter(ImageFilter.GaussianBlur(20))

    def frame(self, lt):
        im = Image.new("RGB", (W, H), CREAM)
        im.paste(Image.new("RGB", (W, H), (120, 60, 20)), (0, 0), self.icon_shadow)
        im.paste(Image.new("RGB", (W, H), (120, 60, 20)), (0, 0), self.shadow)
        s_ = 0.85 + 0.15 * ease_back(lt / 0.4)
        ic = app_icon(230)
        icn = ic.resize((int(230 * s_), int(230 * s_)), Image.LANCZOS)
        im.paste(icn, (int(W / 2 - icn.width / 2), int(280 - icn.height / 2)), icn)
        d = ImageDraw.Draw(im)
        ctext(d, W / 2, 410, APP_NAME, font("Bold", 84), INK)
        ctext(d, W / 2, 525, self.subtitle, font("Medium", 40), BROWN)
        im.paste(self.frames[min(len(self.frames) - 1, int(lt * FPS))], (self.x, self.y), self.mask)
        for i, label in enumerate(self.chips):
            st = 0.35 + i * 0.3
            if lt < st: continue
            def draw_chip(ld, lw, lh, label=label):
                f = font("Bold", 38); tw = ld.textlength(label, font=f); x0 = (lw - tw - 136) / 2
                ld.rounded_rectangle((x0, 0, x0 + tw + 136, 76), 38, fill=WHITE, outline=PEACH, width=4)
                check(ld, x0 + 46, 38, 23, GREEN)
                ld.text((x0 + 86, 13), label, font=f, fill=INK)
            paste_scaled(im, draw_chip, ease_back((lt - st) / 0.35), W / 2, 1320 + i * 90, (900, 78))
        if lt >= 1.5:
            paste_scaled(im, lambda ld, lw, lh: pill(ld, lw / 2, 0, self.cta, font("Bold", 44), BROWN, CREAM, padx=48, pady=26),
                         ease_back((lt - 1.5) / 0.4), W / 2, 1610, (1040, 120))
        return im

import math
SH0 = 508

class Promo2N:
    """Animated app promo: hook, floating phone, benefit cards, pulsing CTA, bouncing 'link in bio'."""
    DUR = 8.4
    PH_W, PH_H = 248, 523
    CARDS = [(1.5, "Pratik: günde 10 saniye yeter"), (2.2, "Kolay: tek parmakla oyna"), (2.9, "İnternetsiz de çalışır")]
    T_CTA, T_STORE, T_BIO = 3.9, 0.25, 5.1

    def __init__(self, s):
        self.hook = s.get("hook", "Kelime hazneni 10 saniyede genişlet")
        self.cta = s.get("cta", "Her gün yeni bir kelime")
        self.store = s.get("store", "App Store ve Play Store'da")
        self.bio = s.get("bio", "Link bio'da")
        n = int((self.DUR + 0.5) * FPS)
        raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", str(s.get("src_start", 1.8)), "-stream_loop", "-1", "-i", s.get("src", DEFAULT_SRC),
                              "-t", f"{n / FPS:.3f}", "-vf", f"fps={FPS},scale={self.PH_W - 14}:{SH0}",
                              "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
        SW = self.PH_W - 14
        sz = SW * SH0 * 3
        EXT, TOP = 24, SH0 + 24 - (self.PH_H - 14)   # extend canvas below, crop top margin
        patch = Image.new("RGBA", (SW, SH0 + EXT), (0, 0, 0, 0)); pd = ImageDraw.Draw(patch)
        y0 = 501
        pd.rounded_rectangle((5, y0 - 12, SW - 5, SH0 + EXT - 1), 12, fill=(255, 255, 255, 255))
        pd.rectangle((5, y0 - 12, SW - 5, y0 - 1), fill=(0, 0, 0, 0))
        pd.rounded_rectangle((8, y0 - 16, 62, SH0 + EXT - 5), 14, fill=PEACH + (255,))
        pd.rectangle((5, y0 - 12, SW - 5, y0 - 1), fill=(0, 0, 0, 0))
        ft = font("Bold", 8)
        for cx, lab, col in ((35, "Bugün", BROWN), (90, "Quiz", MUTED), (145, "Arşiv", MUTED), (200, "Story", MUTED)):
            pd.text((cx - pd.textlength(lab, font=ft) / 2, y0 + 3), lab, font=ft, fill=col + (255,))
        self.frames = []
        for k in range(len(raw) // sz):
            fr = Image.frombuffer("RGB", (SW, SH0), raw[k * sz:(k + 1) * sz])
            cv = Image.new("RGB", (SW, SH0 + EXT), CREAM); cv.paste(fr, (0, 0))
            cv.paste(patch.crop((0, y0 - 2, SW, SH0 + EXT)), (0, y0 - 2), patch.crop((0, y0 - 2, SW, SH0 + EXT)))
            self.frames.append(cv.crop((0, TOP, SW, TOP + self.PH_H - 14)))
        import random
        rnd = random.Random(5)
        self.parts = []
        for st in (1.5, 2.2, 2.9, 3.9):
            for _ in range(9):
                a = rnd.uniform(0, 6.283); v = rnd.uniform(120, 340)
                self.parts.append((st, a, v, rnd.choice([PEACH, BROWN, (120, 140, 230)]), rnd.uniform(8, 16)))

    def ticks(self):
        return [(c[0], "key") for c in self.CARDS] + [(self.T_CTA, "chime"), (self.T_STORE, "key"), (self.T_BIO, "key")]

    def phone(self, lt):
        w, h = self.PH_W, self.PH_H
        lay = Image.new("RGBA", (w + 40, h + 40), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        d.rounded_rectangle((20, 20, 20 + w, 20 + h), 40, fill=BROWN)
        scr = self.frames[min(len(self.frames) - 1, int(lt * FPS))]
        m = Image.new("L", scr.size, 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, scr.width - 1, scr.height - 1), 32, fill=255)
        lay.paste(scr, (27, 27), m)
        ImageDraw.Draw(lay).rounded_rectangle((20 + w / 2 - 34, 36, 20 + w / 2 + 34, 52), 8, fill=(15, 12, 10))
        return lay

    def frame(self, lt):
        im = Image.new("RGB", (W, H), CREAM); d = ImageDraw.Draw(im)
        # hook words pop one by one
        fh = font("Bold", 64); lines = wrap(d, self.hook, fh, 800); k = 0
        for li, ln in enumerate(lines):
            words = ln.split(); xs = d.textlength(ln, font=fh); x = W / 2 - xs / 2
            for wd in words:
                st = 0.1 + 0.18 * k; k += 1; ww = d.textlength(wd + " ", font=fh)
                q = ease_back((lt - st) / 0.35)
                if q > 0:
                    def dw(ld, lw, lh, wd=wd): ld.text((10, 10), wd, font=fh, fill=BROWN)
                    cw = int(d.textlength(wd, font=fh)) + 30
                    paste_scaled(im, dw, q, x + (ww - d.textlength(" ", font=fh)) / 2, 285 + li * 78, (cw, 110))
                x += ww
        # floating phone
        pq = ease_back((lt - 0.5) / 0.6)
        if pq > 0:
            lay = self.phone(lt)
            ang = 3 * math.sin(lt * 2.2); bob = 9 * math.sin(lt * 2.6)
            lay = lay.rotate(ang, resample=Image.BICUBIC, expand=True)
            sc = 0.6 + 0.4 * pq
            lay = lay.resize((int(lay.width * sc), int(lay.height * sc)), Image.LANCZOS)
            im.paste(lay, (int(W / 2 - lay.width / 2), int(702 + bob - lay.height / 2)), lay)
            # icon + name floating
            ib = 8 * math.sin(lt * 3 + 1)
            ic = app_icon(max(2, int(130 * min(1, pq))))
            if ic.width > 4: im.paste(ic, (int(300 - ic.width / 2), int(560 + ib - ic.height / 2)), ic)
            if lt > 0.9:
                paste_scaled(im, lambda ld, lw, lh: pill(ld, lw / 2, 0, "Nuancely", font("Bold", 40), PEACH, BROWN, padx=34, pady=18),
                             ease_back((lt - 0.9) / 0.35), 800, 840 + ib, (300, 90))
        # benefit cards slide in
        for i, (st, label) in enumerate(self.CARDS):
            q = ease_out((lt - st) / 0.4)
            if q <= 0: continue
            def dc(ld, lw, lh, label=label):
                f = font("Bold", 34)
                ld.rounded_rectangle((0, 0, lw - 1, 74), 37, fill=WHITE, outline=BROWN, width=4)
                check(ld, 40, 37, 22, GREEN)
                ld.text((82, 14), label, font=f, fill=INK)
            lay = Image.new("RGBA", (820, 76), (0, 0, 0, 0)); dc(ImageDraw.Draw(lay), 820, 76)
            lay.putalpha(lay.getchannel("A").point(lambda a: int(a * q)))
            im.paste(lay, (int(130 + (1 - q) * (-300 if i % 2 == 0 else 300)), 995 + i * 88), lay)
        # CTA pulsing
        if lt >= self.T_CTA:
            pul = 1 + 0.045 * math.sin((lt - self.T_CTA) * 7)
            paste_scaled(im, lambda ld, lw, lh: pill(ld, lw / 2, 0, self.cta, font("Bold", 44), BROWN, CREAM, padx=50, pady=26),
                         ease_back((lt - self.T_CTA) / 0.4) * pul, W / 2, 1322, (820, 120))
        if lt >= self.T_STORE:
            paste_scaled(im, lambda ld, lw, lh: pill(ld, lw / 2, 0, self.store, font("Bold", 38), PEACH, BROWN, padx=46, pady=22),
                         ease_back((lt - self.T_STORE) / 0.4), W / 2, 1404, (820, 100))
        if lt >= self.T_BIO:
            bob = 9 * abs(math.sin((lt - self.T_BIO) * 5))
            q = ease_out((lt - self.T_BIO) / 0.3)
            ctext(d, W / 2 + 22, 1450, self.bio, font("Bold", 34), BROWN)
            ax, ay = W / 2 - d.textlength(self.bio, font=font("Bold", 34)) / 2 - 20, 1470 - bob
            d.polygon([(ax - 16, ay + 8), (ax + 16, ay + 8), (ax, ay - 14)], fill=BROWN)
        # confetti bursts
        for st, a, v, col, r in self.parts:
            u = lt - st
            if 0 < u < 0.9:
                cx = (W / 2 if st < 3.5 else W / 2) + math.cos(a) * v * u; cy = (1030 + [1.5, 2.2, 2.9, 3.9].index(st) * 0 if st < 3.5 else 1322) + math.sin(a) * v * u + 160 * u * u
                rr = r * (1 - u / 0.9)
                d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), fill=col)
        return im



# ------------------------------------------------------------------- render
def build(spec, out, stills=False):
    body = FORMATS[spec["format"]](spec)
    ps = spec.get("promo", True)
    v2 = isinstance(ps, dict) and ps.get("v2")
    if v2: promo = Promo2N({k: v for k, v in ps.items() if k != "v2"})
    else: promo = Promo(**ps) if ps is not False else None
    t_promo = body.END
    dur = t_promo + (promo.DUR if promo else 0.6)
    LOOP, XF = 0.4, 0.3

    def bframe(t):
        return with_app_bar(body.frame(t), t, spec.get("bar_in", BAR_IN)) if spec.get("app_bar", True) else body.frame(t)

    def raw_frame(t):
        if promo is None or t < t_promo:
            return bframe(t)
        lt = t - t_promo
        if lt < XF:
            return Image.blend(bframe(t), promo.frame(lt), ease_out(lt / XF))
        return promo.frame(lt)

    def safe(im):
        crop = im.crop((0, SRC_Y0, W, SRC_Y1))
        crop = crop.resize((int(W * SAFE_S), int((SRC_Y1 - SRC_Y0) * SAFE_S)), Image.LANCZOS)
        o = Image.new("RGB", (W, H), CREAM)
        o.paste(crop, ((W - crop.width) // 2, DST_Y0))
        return o

    # Instagram safe area: content crop (y 90..1730) is scaled to 0.75 and placed at y 250..1480, x 135..945
    SAFE_S, SRC_Y0, SRC_Y1, DST_Y0 = 0.75, 90, 1730, 250

    def frame(t):
        if not spec.get("safe_area", True):
            return raw_frame(t)
        if v2 and t >= t_promo:
            lt = t - t_promo
            if lt < XF:
                return Image.blend(safe(bframe(t)), promo.frame(lt), ease_out(lt / XF))
            return promo.frame(lt)
        return safe(raw_frame(t))

    if stills:
        os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
        ts = spec.get("still_times", [0.0, 2.5, 4.0, 6.8, t_promo + 3.5])
        ims = [frame(t).resize((360, 640)) for t in ts]
        sheet = Image.new("RGB", (370 * len(ims), 640), "white")
        for i, im in enumerate(ims): sheet.paste(im, (i * 370, 0))
        sheet.save(out); return

    first = frame(0.0)
    tmpv = out + ".v.tmp.mp4"
    p = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "18", "-preset", "veryfast",
                          "-pix_fmt", "yuv420p", tmpv], stdin=subprocess.PIPE)
    for i in range(int(round(dur * FPS))):
        t = i / FPS
        im = frame(t)
        if t > dur - LOOP:
            im = Image.blend(im, first, ease_out((t - (dur - LOOP)) / LOOP))
        p.stdin.write(im.tobytes())
    p.stdin.close(); assert p.wait() == 0

    # audio: music bed + event sounds
    music = out + ".music.wav"
    subprocess.run([sys.executable, os.path.join(HERE, "music.py"), music, str(dur), str(spec.get("music_seed", 7))], check=True)
    terms = []
    for at, kind in list(body.ticks()) + ([(t + t_promo, k) for t, k in promo.ticks()] if hasattr(promo, 'ticks') else []):
        if kind == "tick":
            terms.append(f"0.5*sin(2*PI*1400*(t-{at}))*exp(-60*abs(t-{at}))*gte(t,{at})")
        elif kind == "key":
            terms.append(f"0.25*sin(2*PI*2200*(t-{at}))*exp(-120*abs(t-{at}))*gte(t,{at})")
        elif kind == "chime":
            terms.append(f"0.35*sin(2*PI*880*(t-{at}))*exp(-6*abs(t-{at}))*gte(t,{at})")
            terms.append(f"0.3*sin(2*PI*1320*(t-{at + 0.12}))*exp(-6*abs(t-{at + 0.12}))*gte(t,{at + 0.12})")
    sfx = "aevalsrc='" + "+".join(terms) + f"':s=44100:d={dur}"
    tmpa = out + ".a.tmp.mp4"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", tmpv, "-i", music, "-f", "lavfi", "-i", sfx,
                    "-filter_complex", "[1:a]volume=0.55[m];[2:a]aformat=channel_layouts=stereo,volume=0.9[s];"
                    "[m][s]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-15:TP=-1.5:LRA=9[a]",
                    "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-ar", "44100",
                    "-t", f"{dur}", "-movflags", "+faststart", tmpa], check=True)
    os.replace(tmpa, out)
    for f in (tmpv, music):
        if os.path.exists(f): os.remove(f)

if __name__ == "__main__":
    spec = json.load(open(sys.argv[1]))
    build(spec, sys.argv[2], stills="--stills" in sys.argv)
    print("ok", sys.argv[2])
