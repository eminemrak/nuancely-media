"""Nuancely voiced reel: AI voiceover (Gemini TTS) + app recording + synced karaoke captions.
Usage: python3 voiceover_reel.py VO.wav OUT.mp4 [--stills]
"""
import math, os, subprocess, sys
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nuancely_reels as nr
from nuancely_reels import (W, H, FPS, font, pill, paste_scaled, check, cross, ease_out, ease_back, clamp, mix,
                            app_icon, app_bar, CREAM, BROWN, INK, PEACH, WHITE, MUTED, GREEN, RED, DEFAULT_SRC, HERE)
from formats_extra import signal_bars, plane, ctext, _shadowed

# speech segments measured with silencedetect on the voiceover
SEGS = [(0.00, 1.37, "Metroda internet yok,"), (1.90, 3.60, "ama ben yine de kelime öğreniyorum."),
        (4.27, 5.92, "Nuancely diye bir uygulama;"), (6.55, 9.67, "her gün bir güzel kelime veriyor ve internetsiz de çalışıyor."),
        (10.32, 10.87, "Bir soru,"), (11.23, 11.66, "iki şık."), (12.31, 13.03, "Tek parmakla,"), (13.32, 13.83, "on saniyede."),
        (14.65, 15.67, "Mesela “intizar”…"), (16.37, 17.11, "intikam değil,"), (17.60, 18.56, "bekleyiş demek!"),
        (19.34, 22.66, "Günde on saniyeyle kelime hazinem gerçekten büyüdü."), (23.36, 24.33, "Bağlantı profilde,"), (25.00, 25.69, "bir dene.")]
# caption groups (lines shown together)
GROUPS = [(0, 1), (2, 3), (4, 7), (8, 10), (11, 11), (12, 13)]
DUR = 26.6
SHOW_CAPTIONS = False  # on-screen labels already follow the voice

PW, PH = 440, 902
def load_phone():
    n = int(16 * FPS)
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", DEFAULT_SRC, "-t", f"{n / FPS:.3f}",
                          "-vf", f"fps={FPS},crop=884:1810:0:110,scale={PW}:{PH}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         capture_output=True, check=True).stdout
    sz = PW * PH * 3
    return [Image.frombuffer("RGB", (PW, PH), raw[i * sz:(i + 1) * sz]) for i in range(len(raw) // sz)]
FR = None
MASK = Image.new("L", (PW, PH), 0); ImageDraw.Draw(MASK).rounded_rectangle((0, 0, PW - 1, PH - 1), 44, fill=255)

def phone(im, clip_t, x, y):
    fr = FR[int(clip_t * FPS) % len(FR)]
    _shadowed(im, (x - 14, y - 14, x + PW + 14, y + PH + 14), 58)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((x - 14, y - 14, x + PW + 14, y + PH + 14), 58, fill=(40, 30, 24))
    im.paste(fr, (x, y), MASK)

def caption(im, t):
    gi = None
    for k, (a, b) in enumerate(GROUPS):
        if SEGS[a][0] - 0.25 <= t:
            gi = k
    if gi is None: return
    a, b = GROUPS[gi]
    words = []  # (word, start, end)
    for s0, s1, txt in SEGS[a:b + 1]:
        ws = txt.split(); step = (s1 - s0) / len(ws)
        words += [(w_, s0 + i * step, s0 + (i + 1) * step) for i, w_ in enumerate(ws)]
    d = ImageDraw.Draw(im)
    f = font("Bold", 52)
    lines, cur = [], []
    for w_ in words:
        trial = " ".join(x[0] for x in cur + [w_])
        if d.textlength(trial, font=f) > 880 and cur: lines.append(cur); cur = [w_]
        else: cur.append(w_)
    if cur: lines.append(cur)
    y = 1420 - 36 * (len(lines) - 1)
    box = (70, y - 26, W - 70, y + 70 * len(lines) + 6)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(lay).rounded_rectangle(box, 34, fill=(43, 26, 16, 225))
    im.paste(lay, (0, 0), lay)
    d = ImageDraw.Draw(im)
    for ln in lines:
        txt = " ".join(x[0] for x in ln); x = (W - d.textlength(txt, font=f)) / 2
        for w_, s0, s1 in ln:
            col = (255, 214, 170) if s0 <= t < s1 + 0.05 else (CREAM if t >= s1 else (150, 125, 110))
            d.text((x, y), w_, font=f, fill=col); x += d.textlength(w_ + " ", font=f)
        y += 70

def frame(t):
    im = Image.new("RGB", (W, H), CREAM); d = ImageDraw.Draw(im)
    if t < 4.1:  # A: no signal
        ctext(d, 260, "Metroda", font("Bold", 110), INK)
        ctext(d, 390, "internet yok…", font("Bold", 96), BROWN)
        n_on = max(0, 4 - int(t / 0.3))
        cx, cy, sz = W / 2 - 110, 640, 220
        signal_bars(d, cx, cy, sz, n_on, INK, (225, 210, 200))
        if t > 1.2:
            k = ease_out((t - 1.2) / 0.3)
            d.line([(cx - 30, cy + sz + 20), (cx - 30 + (sz + 100) * k, cy + sz + 20 - (sz + 60) * k)], fill=RED, width=22)
        if t > 1.9:
            q = ease_back((t - 1.9) / 0.35)
            paste_scaled(im, lambda ld, lw, lh: pill(ld, lw / 2, 0, "…ama kelime öğrenmeye devam", font("Bold", 46), BROWN, CREAM, padx=44, pady=22),
                         q, W / 2, 1010, (1000, 110))
    elif t < 14.4:  # B+C: phone, offline badge, quiz taps
        lt = t - 4.1
        app_bar(im, y=110, alpha=ease_out(lt / 0.4))
        slide = ease_out(lt / 0.5)
        px, py = (W - PW) // 2, int(330 + 300 * (1 - slide))
        phone(im, lt, px, py)
        d = ImageDraw.Draw(im)
        if t > 7.5:
            k = ease_back((t - 7.5) / 0.35)
            def badge(ld, lw, lh):
                ld.rounded_rectangle((0, 0, 380, 84), 42, fill=INK); plane(ld, 50, 42, 44, CREAM)
                ld.text((92, 18), "Çevrimdışı", font=font("Bold", 36), fill=CREAM); check(ld, 342, 42, 20, GREEN)
            paste_scaled(im, badge, k, px + PW - 30, py + 80, (382, 86))
        chips = [(10.32, "1 soru"), (11.23, "2 şık"), (12.31, "tek parmak"), (13.32, "10 saniye")]
        for i, (st, lab) in enumerate(chips):
            if t < st: continue
            k = ease_back((t - st) / 0.3)
            side = -1 if i % 2 == 0 else 1
            cx = W / 2 + side * 375; cy = 520 + i * 160
            paste_scaled(im, lambda ld, lw, lh, lab=lab: pill(ld, lw / 2, 0, lab, font("Bold", 36), BROWN, CREAM, padx=24, pady=16),
                         k, cx, cy, (300, 84))
            # tap ripple on the phone
            u = t - st
            if u < 0.5:
                r = 20 + 80 * ease_out(u / 0.5); a = int(200 * (1 - u / 0.5))
                lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                ImageDraw.Draw(lay).ellipse((W / 2 - r, py + 700 - r, W / 2 + r, py + 700 + r), outline=(157, 68, 1, a), width=10)
                im.paste(lay, (0, 0), lay)
    elif t < 19.2:  # D: intizar example
        lt = t - 14.4
        app_bar(im, y=110)
        d = ImageDraw.Draw(im)
        k = ease_back(lt / 0.35)
        paste_scaled(im, lambda ld, lw, lh: ld.text(((lw - ld.textlength("intizar", font=font("Bold", 190))) / 2, 0), "intizar", font=font("Bold", 190), fill=BROWN),
                     k, W / 2, 470, (900, 240))
        d = ImageDraw.Draw(im)
        for y, lab, ok, st in [(700, "intikam", False, 16.37), (900, "bekleyiş", True, 17.6)]:
            if t < st: continue
            q = ease_out((t - st) / 0.25)
            bg, bd = ((GREEN_BG := (230, 244, 234)), GREEN) if ok else ((253, 236, 236), RED)
            dx = int(12 * math.sin((t - st) * 60) * (1 - (t - st) / 0.4)) if (not ok and t - st < 0.4) else 0
            d.rounded_rectangle((150 + dx, y, W - 150 + dx, y + 160), 40, fill=mix(WHITE, bg, q), outline=mix(PEACH, bd, q), width=6)
            (check if ok else cross)(d, 245 + dx, y + 80, 44, bd)
            d.text((320 + dx, y + 42), lab, font=font("Bold", 68), fill=INK)
    elif t < 23.2:  # E: growth
        lt = t - 19.2
        app_bar(im, y=110)
        d = ImageDraw.Draw(im)
        ctext(d, 330, "Günde 10 saniye", font("Bold", 86), INK)
        ctext(d, 440, "kelime hazinen büyür", font("Bold", 74), BROWN)
        vals = [1, 7, 30, 90, 365]; labs = ["1. gün", "1 hafta", "1 ay", "3 ay", "1 yıl"]
        bx0, base = 140, 1180
        for i, (v, lb) in enumerate(zip(vals, labs)):
            st = i * 0.45
            q = ease_out((lt - st) / 0.5)
            if q <= 0: continue
            h = int((70 + 440 * (math.log(v + 1) / math.log(366))) * q)
            x = bx0 + i * 165
            d.rounded_rectangle((x, base - h, x + 120, base), 22, fill=mix(PEACH, BROWN, 0.3 + 0.14 * i))
            ctext_x = x + 60
            s = f"{int(v * q)}"
            f = font("Bold", 40); d.text((ctext_x - d.textlength(s, font=f) / 2, base - h - 56), s, font=f, fill=INK)
            f2 = font("Medium", 32); d.text((ctext_x - d.textlength(lb, font=f2) / 2, base + 16), lb, font=f2, fill=MUTED)
        ctext(d, 1250, "kelime", font("Medium", 36), MUTED)
    else:  # F: outro
        lt = t - 23.2
        k = ease_back(lt / 0.4)
        ic = app_icon(260); icn = ic.resize((max(1, int(260 * k)), max(1, int(260 * k))), Image.LANCZOS)
        _shadowed(im, (W / 2 - 130, 300, W / 2 + 130, 560), 60)
        im.paste(icn, (int(W / 2 - icn.width / 2), int(430 - icn.height / 2)), icn)
        d = ImageDraw.Draw(im)
        ctext(d, 590, "Nuancely", font("Bold", 96), INK)
        ctext(d, 715, "Günlük Kelime & Quiz · Mobil uygulama", font("Medium", 42), BROWN)
        if lt > 0.4:
            paste_scaled(im, lambda ld, lw, lh: pill(ld, lw / 2, 0, "App Store'dan indir · bağlantı profilde", font("Bold", 44), BROWN, CREAM, padx=48, pady=26),
                         ease_back((lt - 0.4) / 0.4), W / 2, 900, (1040, 120))
        if lt > 0.9:
            ctext(ImageDraw.Draw(im), 1010, "Takip et · her gün yeni bir kelime", font("Medium", 40), MUTED)
    if SHOW_CAPTIONS: caption(im, t)
    d = ImageDraw.Draw(im); d.rectangle((0, H - 10, int(W * t / DUR), H), fill=BROWN)
    return im

if __name__ == "__main__":
    vo, out = sys.argv[1], sys.argv[2]
    FR = load_phone()
    if "--stills" in sys.argv:
        ts = [0.5, 2.5, 8.0, 13.5, 18.0, 21.5, 25.0]
        ims = [frame(t).resize((300, 533)) for t in ts]
        sheet = Image.new("RGB", (310 * len(ims), 533), "white")
        for i, im in enumerate(ims): sheet.paste(im, (i * 310, 0))
        sheet.save(out); sys.exit()
    tmpv = out + ".v.tmp.mp4"
    p = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                          "-i", "-", "-c:v", "libx264", "-crf", "18", "-preset", "veryfast", "-pix_fmt", "yuv420p", tmpv], stdin=subprocess.PIPE)
    for i in range(int(DUR * FPS)):
        p.stdin.write(frame(i / FPS).tobytes())
    p.stdin.close(); assert p.wait() == 0
    music = out + ".music.wav"
    subprocess.run([sys.executable, os.path.join(HERE, "music.py"), music, str(DUR), "91"], check=True)
    tmpa = out + ".a.tmp.mp4"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", tmpv, "-i", vo, "-i", music, "-filter_complex",
                    "[1:a]aresample=44100,aformat=channel_layouts=stereo,adelay=0|0,apad[v];[2:a]volume=0.16[m];"
                    "[v][m]amix=inputs=2:duration=longest:normalize=0,loudnorm=I=-15:TP=-1.5:LRA=9[a]",
                    "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-ar", "44100",
                    "-t", f"{DUR}", "-movflags", "+faststart", tmpa], check=True)
    os.replace(tmpa, out)
    for f in (tmpv, music): os.remove(f)
    print("ok", out)
