"""Nuancely reel #2 — '3 saniyen var' quiz: gıpta. Frames drawn with PIL, piped to ffmpeg."""
import subprocess, os, sys, math
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import numpy as np

W, H, FPS = 1080, 1920, 30
DUR = 13.0
SRC = "/mnt/user-data/uploads/abd43367-ScreenRecording_12-04-2026_19-35-40_1.MP4"
FD = "/usr/share/fonts/truetype/google-fonts/"
CREAM = (253, 249, 246); BROWN = (157, 68, 1); INK = (43, 26, 16)
PEACH = (249, 226, 212); WHITE = (255, 255, 255)
GREEN = (46, 125, 50); GREEN_BG = (230, 244, 234)
RED = (198, 40, 40); RED_BG = (253, 236, 236)
MUTED = (110, 80, 60)
os.makedirs("out", exist_ok=True)
OUT = "out/nuancely-reel-02-gipta-quiz-v2.mp4"

_fc = {}
def font(w, s):
    k = (w, s)
    if k not in _fc:
        _fc[k] = ImageFont.truetype(FD + f"Poppins-{w}.ttf", s)
    return _fc[k]

def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def ease_out(x): x = clamp(x); return 1 - (1 - x) ** 3
def ease_back(x):
    x = clamp(x); c1, c3 = 1.70158, 2.70158
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2
def mix(c1, c2, t): t = clamp(t); return tuple(int(a + (b - a) * t) for a, b in zip(c1, c2))

def ctext(d, cx, y, text, f, fill):
    tw = d.textlength(text, font=f)
    d.text((cx - tw / 2, y), text, font=f, fill=fill)

def pill(d, cx, y, text, f, bg, fg, padx=34, pady=16):
    bb = d.textbbox((0, 0), text, font=f)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    x0 = cx - tw / 2 - padx
    d.rounded_rectangle((x0, y, x0 + tw + 2 * padx, y + th + 2 * pady), radius=(th + 2 * pady) / 2, fill=bg)
    d.text((x0 + padx - bb[0], y + pady - bb[1]), text, font=f, fill=fg)

def scaled_layer(draw_fn, scale, cx, cy, size):
    """Draw onto a transparent layer, scale it around (cx, cy)."""
    lw, lh = size
    layer = Image.new("RGBA", (lw, lh), (0, 0, 0, 0))
    draw_fn(ImageDraw.Draw(layer), lw, lh)
    if abs(scale - 1) > 1e-3:
        nw, nh = max(1, int(lw * scale)), max(1, int(lh * scale))
        layer = layer.resize((nw, nh), Image.LANCZOS)
    return layer, (int(cx - layer.width / 2), int(cy - layer.height / 2))

def check(d, cx, cy, r, color):
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=color)
    w = max(4, r // 4)
    d.line([(cx - r * 0.45, cy + r * 0.02), (cx - r * 0.1, cy + r * 0.38), (cx + r * 0.5, cy - r * 0.35)], fill=WHITE, width=w, joint="curve")

def cross(d, cx, cy, r, color):
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=color)
    w = max(4, r // 4); k = r * 0.38
    d.line([(cx - k, cy - k), (cx + k, cy + k)], fill=WHITE, width=w)
    d.line([(cx - k, cy + k), (cx + k, cy - k)], fill=WHITE, width=w)

T_REVEAL = 3.3
T_PANEL = 4.4
T_CTA = 6.4
T_PROMO = 7.6
LOOP = 0.4

OPTS = [("A", "Kıskanmak", False), ("B", "İmrenmek", True)]
CARD_X0, CARD_X1 = 110, 970
CARD_Y = [1160, 1370]
CARD_H = 170

def quiz_frame(t):
    im = Image.new("RGB", (W, H), CREAM)
    d = ImageDraw.Draw(im)

    # header pill
    pill(d, W / 2, 170, "3 SANİYEN VAR", font("Bold", 36), BROWN, CREAM)

    # word: visible at frame 0, small pop
    s = 0.92 + 0.08 * ease_back(t / 0.35)
    def draw_word(ld, lw, lh):
        f = font("Bold", 200)
        tw = ld.textlength("gıpta", font=f)
        ld.text(((lw - tw) / 2, 0), "gıpta", font=f, fill=BROWN)
        f2 = font("Medium", 76)
        tw2 = ld.textlength("ne demek?", font=f2)
        ld.text(((lw - tw2) / 2, 300), "ne demek?", font=f2, fill=INK)
    layer, pos = scaled_layer(draw_word, s, W / 2, 500, (900, 410))
    im.paste(layer, pos, layer)
    d = ImageDraw.Draw(im)

    # timer ring / result badge
    cx, cy, r = W / 2, 890, 120
    if t < T_REVEAL:
        p = clamp(t / T_REVEAL)
        d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=PEACH, width=18)
        start = -90
        end = -90 + 360 * (1 - p)
        if end > start + 0.5:
            d.arc((cx - r, cy - r, cx + r, cy + r), start, end, fill=BROWN, width=18)
        n = max(1, 3 - int(t))
        frac = t - int(t)
        ns = 1.0 + 0.25 * (1 - ease_out(frac / 0.25))
        fnum = font("Bold", int(130 * ns))
        txt = str(n)
        bb = d.textbbox((0, 0), txt, font=fnum)
        d.text((cx - (bb[2] - bb[0]) / 2 - bb[0], cy - (bb[3] - bb[1]) / 2 - bb[1]), txt, font=fnum, fill=INK)
    else:
        k = ease_back((t - T_REVEAL) / 0.3)
        rr = max(1, int(r * k))
        check(d, cx, cy, rr, GREEN)

    # option cards
    for (letter, label, correct), y in zip(OPTS, CARD_Y):
        bg, border, lc = WHITE, PEACH, BROWN
        if t >= T_REVEAL:
            q = ease_out((t - T_REVEAL) / 0.25)
            if correct:
                bg, border, lc = mix(WHITE, GREEN_BG, q), mix(PEACH, GREEN, q), mix(BROWN, GREEN, q)
            else:
                bg, border, lc = mix(WHITE, RED_BG, q), mix(PEACH, RED, q), mix(BROWN, RED, q)
        dx = 0
        if t >= T_REVEAL and not correct and t < T_REVEAL + 0.4:
            dx = int(14 * math.sin((t - T_REVEAL) * 60) * (1 - (t - T_REVEAL) / 0.4))
        d.rounded_rectangle((CARD_X0 + dx, y, CARD_X1 + dx, y + CARD_H), 40, fill=bg, outline=border, width=6)
        ccx, ccy = CARD_X0 + 95 + dx, y + CARD_H / 2
        if t >= T_REVEAL:
            (check if correct else cross)(d, ccx, ccy, 42, GREEN if correct else RED)
        else:
            d.ellipse((ccx - 42, ccy - 42, ccx + 42, ccy + 42), fill=PEACH)
            fl = font("Bold", 40)
            bb = d.textbbox((0, 0), letter, font=fl)
            d.text((ccx - (bb[2] - bb[0]) / 2 - bb[0], ccy - (bb[3] - bb[1]) / 2 - bb[1]), letter, font=fl, fill=BROWN)
        fo = font("Bold", 66)
        bb = d.textbbox((0, 0), label, font=fo)
        d.text((CARD_X0 + 175 + dx, ccy - (bb[3] - bb[1]) / 2 - bb[1]), label, font=fo, fill=INK)

    # explanation panel slides up
    if t >= T_PANEL:
        q = ease_out((t - T_PANEL) / 0.45)
        top = int(H - (H - 745) * q)
        d.rounded_rectangle((40, top, W - 40, H + 60), 60, fill=BROWN)
        x = 120; y = top + 80
        d.text((x, y), "gıpta = imrenmek", font=font("Bold", 74), fill=CREAM); y += 130
        body = ["Başkasındaki güzel bir şeyin", "sende de olmasını istemek.", "Ona zarar gelsin istemezsin."]
        for line in body:
            d.text((x, y), line, font=font("Medium", 48), fill=CREAM); y += 66
        y += 30
        d.line([(x, y), (W - 120, y)], fill=(201, 120, 60), width=3); y += 40
        d.text((x, y), "Haset ise “onda olmasın”", font=font("Bold", 48), fill=PEACH); y += 64
        d.text((x, y), "demektir.", font=font("Bold", 48), fill=PEACH); y += 100
        if t >= T_CTA:
            c = ease_back((t - T_CTA) / 0.35)
            def draw_cta(ld, lw, lh):
                pill(ld, lw / 2, 0, "Kaç saniyede bildin? Yoruma yaz", font("Bold", 44), CREAM, BROWN, padx=44, pady=24)
            layer, pos = scaled_layer(draw_cta, max(0.01, c), W / 2, y + 50, (980, 110))
            im.paste(layer, pos, layer)
            d = ImageDraw.Draw(im)
            ctext(d, W / 2, y + 150, "Her gün bir kelime  ·  @nuancely.app", font("Medium", 38), PEACH)
    return im


# ---------- app promo segment ----------
PH_H = 820
PH_W = 400
PH_X, PH_Y = (W - PH_W) // 2, 380
_phone = None
def phone_frames():
    global _phone
    if _phone is None:
        n = int((DUR - T_PROMO + 0.5) * FPS)
        raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", "1.8", "-i", SRC, "-t", f"{n / FPS:.3f}",
                              "-vf", f"fps={FPS},crop=884:1810:0:110,scale={PH_W}:{PH_H}", "-f", "rawvideo",
                              "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
        fs = len(raw) // (PH_W * PH_H * 3)
        _phone = [Image.frombuffer("RGB", (PH_W, PH_H), raw[i * PH_W * PH_H * 3:(i + 1) * PH_W * PH_H * 3]) for i in range(fs)]
    return _phone

_mask = Image.new("L", (PH_W, PH_H), 0)
ImageDraw.Draw(_mask).rounded_rectangle((0, 0, PH_W - 1, PH_H - 1), 36, fill=255)
_shadow = Image.new("L", (W, H), 0)
ImageDraw.Draw(_shadow).rounded_rectangle((PH_X, PH_Y + 16, PH_X + PH_W, PH_Y + PH_H + 16), 36, fill=70)
_shadow = _shadow.filter(ImageFilter.GaussianBlur(24))

CHIPS = ["Sınırsız pratik, hiç bitmez", "İnternetsiz de çalışır", "Tek dokunuşla, çok kolay"]
def promo_frame(t):
    lt = t - T_PROMO
    im = Image.new("RGB", (W, H), CREAM)
    im.paste(Image.new("RGB", (W, H), (120, 60, 20)), (0, 0), _shadow)
    d = ImageDraw.Draw(im)
    ctext(d, W / 2, 150, "Uygulamada quiz", font("Bold", 74), INK)
    ctext(d, W / 2, 245, "hiç bitmiyor", font("Bold", 74), BROWN)
    fr = phone_frames()
    im.paste(fr[min(len(fr) - 1, int(lt * FPS))], (PH_X, PH_Y), _mask)
    d = ImageDraw.Draw(im)
    for i, label in enumerate(CHIPS):
        st = 0.35 + i * 0.35
        if lt < st:
            continue
        q = ease_back((lt - st) / 0.35)
        def draw_chip(ld, lw, lh, label=label):
            f = font("Bold", 42)
            tw = ld.textlength(label, font=f)
            x0 = (lw - tw - 150) / 2
            ld.rounded_rectangle((x0, 0, x0 + tw + 150, 84), 42, fill=WHITE, outline=PEACH, width=4)
            check(ld, x0 + 50, 42, 26, GREEN)
            ld.text((x0 + 95, 14), label, font=f, fill=INK)
        layer, pos = scaled_layer(draw_chip, max(0.01, q), W / 2, 1250 + i * 100, (900, 86))
        im.paste(layer, pos, layer)
    d = ImageDraw.Draw(im)
    if lt >= 1.7:
        q = ease_back((lt - 1.7) / 0.4)
        def draw_cta(ld, lw, lh):
            pill(ld, lw / 2, 0, "Hemen indir  ·  bağlantı profilde", font("Bold", 46), BROWN, CREAM, padx=50, pady=26)
        layer, pos = scaled_layer(draw_cta, max(0.01, q), W / 2, 1590, (1000, 120))
        im.paste(layer, pos, layer)
    return im

def frame(t):
    if t < T_PROMO:
        return quiz_frame(t)
    if t < T_PROMO + 0.3:
        return Image.blend(quiz_frame(t), promo_frame(t), ease_out((t - T_PROMO) / 0.3))
    return promo_frame(t)

if __name__ == "__main__":
    if "--stills" in sys.argv:
        for t in [0.0, 6.8, 7.75, 9.5, 12.4]:
            frame(t).save(f"out/still_{t}.png")
        sys.exit()
    n = int(DUR * FPS)
    first = frame(0.0)
    tmp = "out/video.tmp.mp4"
    p = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                          "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "18",
                          "-preset", "veryfast", "-pix_fmt", "yuv420p", tmp], stdin=subprocess.PIPE)
    for i in range(n):
        t = i / FPS
        im = frame(t)
        if t > DUR - LOOP:  # crossfade back to the opening frame for a seamless loop
            im = Image.blend(im, first, ease_out((t - (DUR - LOOP)) / LOOP))
        p.stdin.write(im.tobytes())
    p.stdin.close(); assert p.wait() == 0
    os.replace(tmp, "out/video.mp4")

    # sound: original music bed + countdown ticks + reveal chime
    here = os.path.dirname(os.path.abspath(__file__))
    subprocess.run([sys.executable, os.path.join(here, "music.py"), "out/music.wav", str(DUR)], check=True)
    sfx = ("aevalsrc='"
           "0.5*sin(2*PI*1400*t)*exp(-60*mod(t,1))*lt(t,3.0)"
           "+0.35*sin(2*PI*880*(t-3.3))*exp(-6*(t-3.3))*gte(t,3.3)"
           "+0.3*sin(2*PI*1320*(t-3.42))*exp(-6*(t-3.42))*gte(t,3.42)"
           f"':s=44100:d={DUR}")
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", "out/video.mp4", "-i", "out/music.wav", "-f", "lavfi", "-i", sfx,
                    "-filter_complex", "[1:a]volume=0.55[m];[2:a]aformat=channel_layouts=stereo,volume=0.9[s];[m][s]amix=inputs=2:duration=first:normalize=0[a]",
                    "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k",
                    "-t", str(DUR), "-movflags", "+faststart", "out/reel.tmp.mp4"], check=True)
    os.replace("out/reel.tmp.mp4", OUT)
    print("done")
