"""Nuancely reel #2 — '3 saniyen var' quiz: gıpta. Frames drawn with PIL, piped to ffmpeg."""
import subprocess, os, sys, math
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
DUR = 10.0
FD = "/usr/share/fonts/truetype/google-fonts/"
CREAM = (253, 249, 246); BROWN = (157, 68, 1); INK = (43, 26, 16)
PEACH = (249, 226, 212); WHITE = (255, 255, 255)
GREEN = (46, 125, 50); GREEN_BG = (230, 244, 234)
RED = (198, 40, 40); RED_BG = (253, 236, 236)
MUTED = (110, 80, 60)
os.makedirs("out", exist_ok=True)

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
T_CTA = 7.3
LOOP = 0.35

OPTS = [("A", "Kıskanmak", False), ("B", "İmrenmek", True)]
CARD_X0, CARD_X1 = 110, 970
CARD_Y = [1160, 1370]
CARD_H = 170

def frame(t):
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

if __name__ == "__main__":
    if "--stills" in sys.argv:
        for t in [0.0, 1.5, 3.6, 5.2, 8.5]:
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

    # sound: ticks at each countdown second, a chime on reveal, soft whoosh on panel
    a = ("aevalsrc='"
         "0.5*sin(2*PI*1400*t)*exp(-60*mod(t,1))*lt(t,3.0)"
         "+0.35*sin(2*PI*880*(t-3.3))*exp(-6*(t-3.3))*gte(t,3.3)"
         "+0.3*sin(2*PI*1320*(t-3.42))*exp(-6*(t-3.42))*gte(t,3.42)"
         "':s=44100:d=10")
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", "out/video.mp4", "-f", "lavfi", "-i", a,
                    "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "128k", "-ac", "2",
                    "-t", str(DUR), "-movflags", "+faststart", "out/reel.tmp.mp4"], check=True)
    os.replace("out/reel.tmp.mp4", "out/nuancely-reel-02-gipta-quiz.mp4")
    print("done")
