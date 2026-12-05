"""Extra Nuancely formats built on the toolkit:
  explainer - animated app explainer ("Metroda internet yok mu?")
  upgrade   - "Böyle değil, böyle söyle": plain phrase struck through, replaced by an elegant word
Registered into nuancely_reels.FORMATS on import; run via:  python3 formats_extra.py spec.json OUT.mp4 [--stills]
"""
import json, math, os, sys
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nuancely_reels as nr
from nuancely_reels import (W, H, FPS, font, pill, paste_scaled, check, cross, ease_out, ease_back, clamp, mix,
                            app_icon, CREAM, BROWN, INK, PEACH, WHITE, MUTED, GREEN, RED, DEFAULT_SRC)

def ctext(d, y, text, f, fill):
    d.text(((W - d.textlength(text, font=f)) / 2, y), text, font=f, fill=fill)

def _shadowed(im, box, r, alpha=70, blur=22, dy=14):
    sh = Image.new("L", (W, H), 0)
    x0, y0, x1, y1 = box
    ImageDraw.Draw(sh).rounded_rectangle((x0, y0 + dy, x1, y1 + dy), r, fill=alpha)
    im.paste(Image.new("RGB", (W, H), (120, 60, 20)), (0, 0), sh.filter(ImageFilter.GaussianBlur(blur)))

def signal_bars(d, x, y, s, n_on, col_on, col_off):
    for i in range(4):
        h = s * (0.35 + 0.22 * i); bx = x + i * s * 0.32
        d.rounded_rectangle((bx, y + s - h, bx + s * 0.22, y + s), max(2, int(s * 0.06)), fill=col_on if i < n_on else col_off)

def plane(d, cx, cy, s, col):
    """Simple airplane-mode glyph."""
    w = max(3, int(s * 0.12))
    d.line([(cx, cy - s * 0.5), (cx, cy + s * 0.45)], fill=col, width=w)
    d.polygon([(cx - s * 0.5, cy + s * 0.05), (cx, cy - s * 0.18), (cx + s * 0.5, cy + s * 0.05), (cx, cy + s * 0.0)], fill=col)
    d.polygon([(cx - s * 0.22, cy + s * 0.5), (cx, cy + s * 0.32), (cx + s * 0.22, cy + s * 0.5)], fill=col)


class Explainer:
    """Animated app explainer. Phone shows the real app recording; drawn overlays tell the story."""
    END = 12.4
    def __init__(self, s):
        self.s = s
        src = s.get("src", DEFAULT_SRC)
        self.PW, self.PH = 470, 964
        n = int(9.0 * FPS)
        import subprocess
        raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", "0.0", "-i", src, "-t", f"{n / FPS:.3f}",
                              "-vf", f"fps={FPS},crop=884:1810:0:110,scale={self.PW}:{self.PH}", "-f", "rawvideo",
                              "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
        sz = self.PW * self.PH * 3
        self.frames = [Image.frombuffer("RGB", (self.PW, self.PH), raw[i * sz:(i + 1) * sz]) for i in range(len(raw) // sz)]
        self.mask = Image.new("L", (self.PW, self.PH), 0)
        ImageDraw.Draw(self.mask).rounded_rectangle((0, 0, self.PW - 1, self.PH - 1), 46, fill=255)

    def ticks(self):
        return [(2.3, "chime"), (3.4, "key"), (4.4, "key"), (5.4, "key"), (6.4, "key")]

    def phone(self, im, t, x, y, scale=1.0):
        fr = self.frames[min(len(self.frames) - 1, max(0, int((t - 2.2) * FPS)))]
        pw, ph = int(self.PW * scale), int(self.PH * scale)
        if scale != 1.0:
            fr = fr.resize((pw, ph), Image.LANCZOS); m = self.mask.resize((pw, ph), Image.LANCZOS)
        else:
            m = self.mask
        # bezel
        d = ImageDraw.Draw(im)
        _shadowed(im, (x - 14, y - 14, x + pw + 14, y + ph + 14), 60)
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((x - 14, y - 14, x + pw + 14, y + ph + 14), 60, fill=(40, 30, 24))
        im.paste(fr, (x, y), m)
        return pw, ph

    def frame(self, t):
        s = self.s
        im = Image.new("RGB", (W, H), CREAM); d = ImageDraw.Draw(im)
        # --- scene 1: hook (0-2.2): no signal
        if t < 2.4:
            q = ease_out(t / 0.3)
            ctext(d, 300, "Metroda", font("Bold", 110), INK)
            ctext(d, 430, "internet yok mu?", font("Bold", 96), BROWN)
            # signal bars dropping one by one
            n_on = max(0, 4 - int(t / 0.35))
            cx, cy, sz = W / 2 - 110, 700, 220
            signal_bars(d, cx, cy, sz, n_on, INK, (225, 210, 200))
            if t > 1.4:
                k = ease_out((t - 1.4) / 0.3)
                d.line([(cx - 30, cy + sz + 20), (cx - 30 + (sz + 100) * k, cy + sz + 20 - (sz + 60) * k)], fill=RED, width=22)
            ctext(d, 1020, "Telefonda bağlantı yok, sıkıldın…", font("Medium", 46), MUTED)
            if t > 2.0:
                a = (t - 2.0) / 0.4
                im = Image.blend(im, Image.new("RGB", (W, H), CREAM), clamp(a))
            return im
        # --- scene 2: phone with the app working offline (2.4-6.8)
        lt = t - 2.4
        slide = ease_out(lt / 0.5)
        ctext(d, 170, "Sorun değil.", font("Bold", 92), INK)
        ctext(d, 285, "Nuancely internetsiz çalışır.", font("Medium", 50), BROWN)
        px, py = (W - self.PW) // 2, int(420 + 400 * (1 - slide))
        self.phone(im, t, px, py)
        d = ImageDraw.Draw(im)
        # offline badge
        if lt > 0.5:
            k = ease_back((lt - 0.5) / 0.35)
            def badge(ld, lw, lh):
                ld.rounded_rectangle((0, 0, 380, 84), 42, fill=INK)
                plane(ld, 50, 42, 44, CREAM)
                ld.text((92, 18), "Çevrimdışı", font=font("Bold", 36), fill=CREAM)
                check(ld, 342, 42, 20, GREEN)
            paste_scaled(im, badge, k, px + self.PW - 40, py + 70, (382, 86))
        # tap ripples timed with the recording taps (~1.0s, 2.0s, 3.0s, 4.0s into the clip)
        for tap in (1.0, 2.0, 3.0, 4.0):
            u = lt - tap
            if 0 <= u < 0.6:
                r = 20 + 90 * ease_out(u / 0.6); a = int(200 * (1 - u / 0.6))
                lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                ImageDraw.Draw(lay).ellipse((W / 2 - r, py + 760 - r, W / 2 + r, py + 760 + r), outline=(157, 68, 1, a), width=10)
                im.paste(lay, (0, 0), lay)
        if lt > 2.2:
            ctext(ImageDraw.Draw(im), 1450, "Tek parmakla, 10 saniyede", font("Bold", 52), INK)
        if t > 6.6:
            im = Image.blend(im, Image.new("RGB", (W, H), CREAM), clamp((t - 6.6) / 0.3))
        if t < 6.9:
            return im
        # --- scene 3: benefits (6.9-12.4)
        im = Image.new("RGB", (W, H), CREAM); d = ImageDraw.Draw(im)
        lt = t - 6.9
        k = ease_back(lt / 0.4)
        ic = app_icon(220); icn = ic.resize((max(1, int(220 * k)), max(1, int(220 * k))), Image.LANCZOS)
        im.paste(icn, (int(W / 2 - icn.width / 2), int(430 - icn.height / 2)), icn)
        d = ImageDraw.Draw(im)
        ctext(d, 560, "Nuancely", font("Bold", 88), INK)
        ctext(d, 675, "Günlük Kelime & Quiz · Mobil uygulama", font("Medium", 40), BROWN)
        items = [("Metroda, uçakta: internetsiz", 0.5), ("Tek parmakla 10 saniyelik quiz", 1.0), ("Her gün yeni bir güzel kelime", 1.5)]
        for i, (lab, st) in enumerate(items):
            if lt < st: continue
            def chip(ld, lw, lh, lab=lab):
                f = font("Bold", 44); tw = ld.textlength(lab, font=f); x0 = (lw - tw - 150) / 2
                ld.rounded_rectangle((x0, 0, x0 + tw + 150, 96), 48, fill=WHITE, outline=PEACH, width=4)
                check(ld, x0 + 54, 48, 28, GREEN)
                ld.text((x0 + 100, 20), lab, font=f, fill=INK)
            paste_scaled(im, chip, ease_back((lt - st) / 0.35), W / 2, 860 + i * 130, (1000, 98))
        if lt > 2.2:
            paste_scaled(im, lambda ld, lw, lh: pill(ld, lw / 2, 0, "App Store'dan indir · bağlantı profilde", font("Bold", 44), BROWN, CREAM, padx=48, pady=26),
                         ease_back((lt - 2.2) / 0.4), W / 2, 1330, (1040, 120))
        if lt > 2.8:
            ctext(ImageDraw.Draw(im), 1440, "Takip et · her gün yeni bir kelime", font("Medium", 40), MUTED)
        return im


class Upgrade:
    """'Böyle değil, böyle söyle' — plain phrase gets struck through and upgraded."""
    def __init__(self, s):
        self.s = s
        self.pairs = s["pairs"]  # [plain, upgraded, note]
        self.T0 = 0.0; self.STEP = s.get("step", 2.4)
        self.END = self.T0 + self.STEP * len(self.pairs) + 2.2

    def ticks(self):
        ev = []
        for i in range(len(self.pairs)):
            ev.append((self.T0 + i * self.STEP + 0.7, "key")); ev.append((self.T0 + i * self.STEP + 1.0, "chime"))
        return ev

    def frame(self, t):
        s = self.s
        im = Image.new("RGB", (W, H), CREAM); d = ImageDraw.Draw(im)
        pill(d, W / 2, 175, s.get("badge", "BÖYLE DEĞİL, BÖYLE SÖYLE"), font("Bold", 36), BROWN, CREAM)
        ctext(d, 270, s.get("title", "Daha etkili konuş"), font("Bold", 84), INK)
        i = min(len(self.pairs) - 1, int((t - self.T0) / self.STEP)) if t < self.END - 2.2 else len(self.pairs) - 1
        y0 = 470
        # progress dots
        for k in range(len(self.pairs)):
            cx = W / 2 + (k - (len(self.pairs) - 1) / 2) * 44
            d.ellipse((cx - 10, 420 - 10, cx + 10, 420 + 10), fill=BROWN if k <= i else PEACH)
        plain, up, note = self.pairs[i]
        lt = t - (self.T0 + i * self.STEP) if t < self.END - 2.2 else self.STEP
        # card
        d.rounded_rectangle((90, y0, W - 90, y0 + 760), 50, fill=WHITE, outline=PEACH, width=4)
        # plain phrase with strike-through
        fp = font("Medium", 64)
        tw = d.textlength(plain, font=fp)
        while tw > W - 280:
            fp = font("Medium", fp.size - 4); tw = d.textlength(plain, font=fp)
        col_plain = mix(INK, (170, 150, 140), ease_out((lt - 0.6) / 0.3))
        d.text(((W - tw) / 2, y0 + 110), plain, font=fp, fill=col_plain)
        cross(d, W / 2, y0 + 60, 26, RED) if lt > 0.6 else None
        if lt > 0.6:
            k = ease_out((lt - 0.6) / 0.25)
            yy = y0 + 110 + fp.size * 0.62
            d.line([((W - tw) / 2 - 10, yy), ((W - tw) / 2 - 10 + (tw + 20) * k, yy)], fill=RED, width=8)
        # arrow down
        if lt > 0.85:
            a = ease_out((lt - 0.85) / 0.2)
            ax, ay = W / 2, y0 + 250
            d.line([(ax, ay), (ax, ay + 70 * a)], fill=BROWN, width=8)
            if a > 0.9:
                d.line([(ax - 26, ay + 46), (ax, ay + 72), (ax + 26, ay + 46)], fill=BROWN, width=8, joint="curve")
        # upgraded phrase pops
        if lt > 1.0:
            k = ease_back((lt - 1.0) / 0.35)
            def draw_up(ld, lw, lh):
                f = font("Bold", 92)
                while ld.textlength(up, font=f) > lw - 40: f = font("Bold", f.size - 6)
                ld.text(((lw - ld.textlength(up, font=f)) / 2, 0), up, font=f, fill=BROWN)
            paste_scaled(im, draw_up, k, W / 2, y0 + 420, (W - 200, 130))
            d = ImageDraw.Draw(im)
            check(d, W / 2, y0 + 540, 26, GREEN)
        if lt > 1.3 and note:
            q = ease_out((lt - 1.3) / 0.3)
            ctext(d, y0 + 610, note, font("Italic", 42), mix(WHITE, MUTED, q))
        # outro
        if t >= self.END - 2.2:
            k = ease_back((t - (self.END - 2.2)) / 0.35)
            paste_scaled(im, lambda ld, lw, lh: pill(ld, lw / 2, 0, s.get("cta", "Hangisini kullanıyorsun? Yoruma yaz"), font("Bold", 42), BROWN, CREAM, padx=44, pady=24),
                         k, W / 2, 1330, (1040, 110))
            ctext(ImageDraw.Draw(im), 1440, "Kaydet · Takip et · @nuancely.app", font("Medium", 38), MUTED)
        return im


nr.FORMATS["explainer"] = Explainer
nr.FORMATS["upgrade"] = Upgrade

if __name__ == "__main__":
    spec = json.load(open(sys.argv[1]))
    nr.build(spec, sys.argv[2], stills="--stills" in sys.argv)
    print("ok", sys.argv[2])
