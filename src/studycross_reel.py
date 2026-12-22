"""StudyCross reels: chained crossword-style quiz (answer boxes fill letter by letter) + app promo outro.

Same IG-algorithm recipe as the Nuancely tests: hook question + countdown, hint at ~half way,
comment prompt, chain question right after the reveal, short fact, app promo, loop fade.

Usage: python3 studycross_reel.py spec.json OUT.mp4 [--stills]
"""
import math, json, os, subprocess, sys
from PIL import Image, ImageDraw, ImageFilter
from nuancely_reels import (W, H, FPS, font, clamp, ease_out, ease_back, mix, ctext, pill, paste_scaled, check, wrap, HERE)

BG = (247, 248, 252); NAVY = (28, 41, 109); YEL = (255, 227, 104); INK = (22, 26, 48)
MUTE = (96, 104, 140); LIGHT = (214, 219, 238); WHITE = (255, 255, 255)
GREEN = (46, 125, 50); GREEN_BG = (230, 244, 234)
APP = "StudyCross"; APP_SUB = "Bulmacayla öğren · Mobil uygulama"
SRC = "/mnt/user-data/uploads/4076f973-ScreenRecording_12-21-2026_02-51-01_1.mp4"


_ic = {}
def logo(size):
    """Real StudyCross app icon (assets/studycross-icon.png) with rounded-corner mask + hairline."""
    if size not in _ic:
        src = Image.open(os.path.join(HERE, "..", "assets", "studycross-icon.png")).convert("RGBA").resize((size, size), Image.LANCZOS)
        m = Image.new("L", (size * 4, size * 4), 0)
        ImageDraw.Draw(m).rounded_rectangle((0, 0, size * 4 - 1, size * 4 - 1), int(size * 4 * 0.225), fill=255)
        m = m.resize((size, size), Image.LANCZOS)
        out = Image.new("RGBA", (size, size), (0, 0, 0, 0)); out.paste(src, (0, 0), m)
        ring = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        ImageDraw.Draw(ring).rounded_rectangle((0, 0, size - 1, size - 1), int(size * 0.225), outline=LIGHT + (255,), width=max(2, size // 60))
        out.alpha_composite(ring); _ic[size] = out
    return _ic[size]


def app_bar(im, y, alpha=1.0):
    BH = 150
    bar = Image.new("RGBA", (W, BH + 20), (0, 0, 0, 0)); d = ImageDraw.Draw(bar)
    x0, x1 = 130, W - 130
    sh = Image.new("L", bar.size, 0)
    ImageDraw.Draw(sh).rounded_rectangle((x0, 14, x1, BH + 6), 40, fill=55)
    bar.paste(Image.new("RGBA", bar.size, (28, 41, 109, 255)), (0, 0), sh.filter(ImageFilter.GaussianBlur(8)))
    d.rounded_rectangle((x0, 6, x1, BH), 40, fill=WHITE + (255,), outline=LIGHT + (255,), width=3)
    ic = logo(112); bar.paste(ic, (x0 + 20, 6 + (BH - 6 - 112) // 2), ic)
    d.text((x0 + 156, 26), APP, font=font("Bold", 50), fill=INK)
    d.text((x0 + 156, 92), APP_SUB, font=font("Medium", 28), fill=MUTE)
    if alpha < 1:
        bar.putalpha(bar.getchannel("A").point(lambda v: int(v * alpha)))
    im.paste(bar, (0, y), bar)


class Q:
    """One crossword-style question."""
    def __init__(self, s):
        self.s = s
        self.ans = s["answer"].upper()
        self.count = s.get("count", 4)
        self.hint = s.get("hint"); self.hint_at = s.get("hint_at", self.count / 2 + 0.3)
        self.T_REV = self.count + 0.3
        self.step = s.get("letter_step", 0.1)
        self.no_reveal = s.get("no_reveal", False)
        self.t_done = self.T_REV + (0.3 if self.no_reveal else self.step * len(self.ans))
        self.tease = s.get("tease")
        self.fact = s.get("fact")
        self.T_PANEL = s.get("panel_at", self.t_done + 0.35)
        self.T_CTA = s.get("cta_at", self.T_PANEL + 1.0)
        self.END = s.get("end", (self.T_CTA + 1.3) if self.fact else (self.T_REV + 2.4 if self.no_reveal else self.t_done + 0.9))

    def ticks(self):
        out = [(float(i), "tick") for i in range(self.count)] + [(self.T_REV, "chime")]
        if not self.no_reveal:
            out += [(self.T_REV + 0.25 + i * self.step, "key") for i in range(len(self.ans))]
        return out

    def frame(self, t):
        s = self.s
        im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im)
        pill(d, W / 2, 470, s["badge"], font("Bold", 36), NAVY, WHITE, padx=40, pady=18)
        # question
        fq = font("Bold", 76)
        y = 545
        for ln in wrap(d, s["question"], fq, 800):
            ctext(d, W / 2, y, ln, fq, INK); y += 98
        # timer / check
        cy = 1000
        if t < self.T_REV:
            n = max(1, self.count - int(t)); frac = t - int(t)
            d.ellipse((W / 2 - 92, cy - 92, W / 2 + 92, cy + 92), outline=LIGHT, width=14)
            d.arc((W / 2 - 92, cy - 92, W / 2 + 92, cy + 92), -90, -90 + 360 * (1 - frac), fill=NAVY, width=14)
            d.text((W / 2, cy), str(n), font=font("Bold", 96), fill=INK, anchor="mm")
        elif self.no_reveal:
            q = ease_back((t - self.T_REV) / 0.3)
            def qm(ld, lw, lh):
                ld.ellipse((lw / 2 - 90, lh / 2 - 90, lw / 2 + 90, lh / 2 + 90), fill=NAVY)
                ctext(ld, lw / 2, lh / 2 - 62, "?", font("Bold", 120), WHITE)
            paste_scaled(im, qm, q, W / 2, cy, (200, 200))
            d = ImageDraw.Draw(im)
        else:
            q = ease_back((t - self.T_REV) / 0.3)
            paste_scaled(im, lambda ld, lw, lh: check(ld, lw / 2, lh / 2, 90, GREEN), q, W / 2, cy, (200, 200))
            d = ImageDraw.Draw(im)
        # answer boxes
        n = len(self.ans); gap = 12
        bw = int(min(120, (820 - gap * (n - 1)) / n)); bh = int(bw * 1.2)
        x0 = (W - (n * bw + (n - 1) * gap)) / 2; by = 1130
        for i, ch in enumerate(self.ans):
            x = x0 + i * (bw + gap)
            st = self.T_REV + i * self.step
            if t >= st and not self.no_reveal:
                q = ease_back((t - st) / 0.25)
                fill, ol = GREEN_BG, GREEN
                d.rounded_rectangle((x, by, x + bw, by + bh), 18, fill=fill, outline=ol, width=5)
                f = font("Bold", int(bw * 0.62))
                bb = d.textbbox((0, 0), ch, font=f)
                gy = by + bh / 2 - (bb[1] + bb[3]) / 2 + (1 - clamp(q, 0, 1)) * 22
                d.text((x + bw / 2 - (bb[0] + bb[2]) / 2, gy), ch, font=f, fill=GREEN)
            else:
                first = (i == 0 and self.hint and t >= self.hint_at)
                d.rounded_rectangle((x, by, x + bw, by + bh), 18, fill=YEL if first else WHITE, outline=NAVY, width=5)
                if first:
                    f = font("Bold", int(bw * 0.62)); bb = d.textbbox((0, 0), ch, font=f)
                    d.text((x + bw / 2 - (bb[0] + bb[2]) / 2, by + bh / 2 - (bb[1] + bb[3]) / 2), ch, font=f, fill=NAVY)
        # prompts under the boxes
        py = by + bh + 50
        if t < self.T_REV:
            if self.hint and t >= self.hint_at:
                q = ease_back((t - self.hint_at) / 0.35)
                paste_scaled(im, lambda ld, lw, lh: pill(ld, lw / 2, 0, self.hint, font("Bold", 38), NAVY, WHITE, padx=36, pady=16),
                             q, W / 2, py + 38, (820, 90))
            elif t >= s.get("comment_at", 0.2):
                q = ease_back((t - s.get("comment_at", 0.2)) / 0.35)
                paste_scaled(im, lambda ld, lw, lh: pill(ld, lw / 2, 0, "Cevabını yoruma yaz", font("Bold", 40), LIGHT, NAVY, padx=36, pady=16),
                             q, W / 2, py + 38, (900, 90))
        d = ImageDraw.Draw(im)
        if self.no_reveal and t >= self.T_REV + 0.2:
            q = ease_back((t - self.T_REV - 0.2) / 0.35)
            paste_scaled(im, lambda ld, lw, lh: pill(ld, lw / 2, 0, s.get("reveal_prompt", "Cevabı yoruma yaz"), font("Bold", 50), YEL, NAVY, padx=50, pady=24),
                         q, W / 2, py + 60, (820, 120))
            d = ImageDraw.Draw(im)
        if self.tease and t >= self.t_done + 0.05:
            q = ease_back((t - self.t_done - 0.05) / 0.35)
            paste_scaled(im, lambda ld, lw, lh: pill(ld, lw / 2, 0, self.tease, font("Bold", 42), NAVY, WHITE, padx=44, pady=22),
                         q, W / 2, py + 110, (820, 110))
        if self.fact and t >= self.T_PANEL:
            q = ease_out((t - self.T_PANEL) / 0.45)
            top = int(H - (H - 1300) * q)
            d.rounded_rectangle((130, top, W - 130, top + 240), 36, fill=NAVY)
            d.text((170, top + 26), s["fact_title"], font=font("Bold", 44), fill=WHITE)
            yy = top + 92
            for ln in s["fact"]:
                d.text((170, yy), ln, font=font("Medium", 34), fill=(214, 219, 244)); yy += 46
        return im


class Chain:
    def __init__(self, s):
        self.s = s
        q1 = dict(s["q1"]); self.q1 = Q(q1)
        self.q2 = Q(s["q2"]) if "q2" in s else None
        self.cut = s.get("cut", self.q1.t_done + 0.9)
        self.END = self.cut + self.q2.END if self.q2 else (self.q1.t_done + s["tail"] if "tail" in s else self.q1.END)

    def ticks(self):
        if not self.q2: return list(self.q1.ticks())
        return [x for x in self.q1.ticks() if x[0] < self.cut] + [(t + self.cut, k) for t, k in self.q2.ticks()]

    def frame(self, t):
        if not self.q2 or t < self.cut: return self.q1.frame(t)
        return self.q2.frame(t - self.cut)


class Promo:
    DUR = 5.4
    PH_H, PH_W = 470, 229
    def __init__(self, s):
        self.chips = s.get("chips", ["Hazır bulmacalar, internetsiz", "Kendi kaynağından bulmaca üret", "Biyolojiden genel kültüre temalar"])
        self.hook = s.get("hook")
        self.cta = s.get("cta", "Takip et  ·  yeni bulmacalar burada")
        self.x, self.y = (W - self.PH_W) // 2, 640
        n = int((self.DUR + 0.5) * FPS)
        raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", str(s.get("src_start", 0.2)), "-i", SRC, "-t", f"{n / FPS:.3f}",
                              "-vf", f"fps={FPS},crop=884:1810:0:110,scale={self.PH_W}:{self.PH_H}", "-f", "rawvideo",
                              "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
        sz = self.PH_W * self.PH_H * 3
        self.frames = [Image.frombuffer("RGB", (self.PH_W, self.PH_H), raw[i * sz:(i + 1) * sz]) for i in range(len(raw) // sz)]
        self.mask = Image.new("L", (self.PH_W, self.PH_H), 0)
        ImageDraw.Draw(self.mask).rounded_rectangle((0, 0, self.PH_W - 1, self.PH_H - 1), 30, fill=255)
        sh = Image.new("L", (W, H), 0)
        ImageDraw.Draw(sh).rounded_rectangle((self.x, self.y + 14, self.x + self.PH_W, self.y + self.PH_H + 14), 30, fill=80)
        self.shadow = sh.filter(ImageFilter.GaussianBlur(22))
        ish = Image.new("L", (W, H), 0)
        ImageDraw.Draw(ish).rounded_rectangle((W / 2 - 55, 435, W / 2 + 55, 545), 26, fill=70) if self.hook else ImageDraw.Draw(ish).rounded_rectangle((W / 2 - 80, 275, W / 2 + 80, 435), 36, fill=70)
        self.icon_shadow = ish.filter(ImageFilter.GaussianBlur(20))

    def frame(self, lt):
        im = Image.new("RGB", (W, H), BG)
        im.paste(Image.new("RGB", (W, H), NAVY), (0, 0), self.icon_shadow)
        im.paste(Image.new("RGB", (W, H), NAVY), (0, 0), self.shadow)
        s_ = 0.85 + 0.15 * ease_back(lt / 0.4)
        d = ImageDraw.Draw(im)
        if self.hook:
            ic = logo(int(110 * s_)); im.paste(ic, (int(W / 2 - ic.width / 2), int(490 - ic.height / 2)), ic)
            fh = font("Bold", 58)
            for k, ln in enumerate(wrap(d, self.hook, fh, 800)):
                ctext(d, W / 2, 262 + 70 * k, ln, fh, NAVY)
            ctext(d, W / 2, 560, APP, font("Bold", 46), INK)
        else:
            ic = logo(int(160 * s_)); im.paste(ic, (int(W / 2 - ic.width / 2), int(355 - ic.height / 2)), ic)
            ctext(d, W / 2, 455, APP, font("Bold", 66), INK)
            ctext(d, W / 2, 545, APP_SUB, font("Medium", 34), NAVY)
        im.paste(self.frames[min(len(self.frames) - 1, int(lt * FPS))], (self.x, self.y), self.mask)
        for i, label in enumerate(self.chips):
            st = 0.35 + i * 0.3
            if lt < st: continue
            def draw_chip(ld, lw, lh, label=label):
                f = font("Bold", 34); tw = ld.textlength(label, font=f); x0 = (lw - tw - 124) / 2
                ld.rounded_rectangle((x0, 0, x0 + tw + 124, 70), 35, fill=WHITE, outline=LIGHT, width=4)
                check(ld, x0 + 42, 35, 21, GREEN)
                ld.text((x0 + 78, 12), label, font=f, fill=INK)
            paste_scaled(im, draw_chip, ease_back((lt - st) / 0.35), W / 2, 1175 + i * 78, (820, 72))
        if lt >= 1.5:
            paste_scaled(im, lambda ld, lw, lh: pill(ld, lw / 2, 0, self.cta, font("Bold", 38), NAVY, WHITE, padx=44, pady=22),
                         ease_back((lt - 1.5) / 0.4), W / 2, 1440, (820, 100))
        return im


class Promo2:
    """Animated app promo: hook, floating phone, benefit cards, pulsing CTA, bouncing 'link in bio'."""
    DUR = 8.4
    PH_W, PH_H = 240, 492
    CARDS = [(1.5, "Kendi notundan bulmaca üret"), (2.2, "Hazır temalı bulmacalar, internetsiz"), (2.9, "Oynayarak pekiştir, sıkılmadan çalış")]
    T_CTA, T_STORE, T_BIO = 3.9, 4.5, 5.1

    def __init__(self, s):
        self.hook = s.get("hook", "Notların bulmacaya dönüşse?")
        self.cta = s.get("cta", "Hemen ücretsiz hakkını kullan")
        self.store = s.get("store", "App Store'dan indir")
        self.bio = s.get("bio", "Link bio'da")
        n = int((self.DUR + 0.5) * FPS)
        raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", str(s.get("src_start", 0.2)), "-stream_loop", "-1", "-i", SRC,
                              "-t", f"{n / FPS:.3f}", "-vf", f"fps={FPS},crop=884:1810:0:110,scale={self.PH_W - 14}:{self.PH_H - 14}",
                              "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
        sz = (self.PH_W - 14) * (self.PH_H - 14) * 3
        self.frames = [Image.frombuffer("RGB", (self.PH_W - 14, self.PH_H - 14), raw[i * sz:(i + 1) * sz]) for i in range(len(raw) // sz)]
        import random
        rnd = random.Random(5)
        self.parts = []
        for st in (1.5, 2.2, 2.9, 3.9):
            for _ in range(9):
                a = rnd.uniform(0, 6.283); v = rnd.uniform(120, 340)
                self.parts.append((st, a, v, rnd.choice([YEL, NAVY, (120, 140, 230)]), rnd.uniform(8, 16)))

    def ticks(self):
        return [(c[0], "key") for c in self.CARDS] + [(self.T_CTA, "chime"), (self.T_STORE, "key"), (self.T_BIO, "key")]

    def phone(self, lt):
        w, h = self.PH_W, self.PH_H
        lay = Image.new("RGBA", (w + 40, h + 40), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        d.rounded_rectangle((20, 20, 20 + w, 20 + h), 40, fill=NAVY)
        scr = self.frames[min(len(self.frames) - 1, int(lt * FPS))]
        m = Image.new("L", scr.size, 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, scr.width - 1, scr.height - 1), 32, fill=255)
        lay.paste(scr, (27, 27), m)
        return lay

    def frame(self, lt):
        im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im)
        # hook words pop one by one
        fh = font("Bold", 64); lines = wrap(d, self.hook, fh, 800); k = 0
        for li, ln in enumerate(lines):
            words = ln.split(); xs = d.textlength(ln, font=fh); x = W / 2 - xs / 2
            for wd in words:
                st = 0.1 + 0.18 * k; k += 1; ww = d.textlength(wd + " ", font=fh)
                q = ease_back((lt - st) / 0.35)
                if q > 0:
                    def dw(ld, lw, lh, wd=wd): ld.text((10, 10), wd, font=fh, fill=NAVY)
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
            im.paste(lay, (int(W / 2 - lay.width / 2), int(700 + bob - lay.height / 2)), lay)
            # icon + name floating
            ib = 8 * math.sin(lt * 3 + 1)
            ic = logo(max(2, int(130 * min(1, pq))))
            if ic.width > 4: im.paste(ic, (int(300 - ic.width / 2), int(560 + ib - ic.height / 2)), ic)
            if lt > 0.9:
                paste_scaled(im, lambda ld, lw, lh: pill(ld, lw / 2, 0, "StudyCross", font("Bold", 40), YEL, NAVY, padx=34, pady=18),
                             ease_back((lt - 0.9) / 0.35), 800, 840 + ib, (300, 90))
        # benefit cards slide in
        for i, (st, label) in enumerate(self.CARDS):
            q = ease_out((lt - st) / 0.4)
            if q <= 0: continue
            def dc(ld, lw, lh, label=label):
                f = font("Bold", 34)
                ld.rounded_rectangle((0, 0, lw - 1, 74), 37, fill=WHITE, outline=NAVY, width=4)
                ld.ellipse((18, 15, 62, 59), fill=GREEN); check(ld, 40, 37, 13, WHITE)
                ld.text((82, 14), label, font=f, fill=INK)
            lay = Image.new("RGBA", (820, 76), (0, 0, 0, 0)); dc(ImageDraw.Draw(lay), 820, 76)
            lay.putalpha(lay.getchannel("A").point(lambda a: int(a * q)))
            im.paste(lay, (int(130 + (1 - q) * (-300 if i % 2 == 0 else 300)), 995 + i * 88), lay)
        # CTA pulsing
        if lt >= self.T_CTA:
            pul = 1 + 0.045 * math.sin((lt - self.T_CTA) * 7)
            paste_scaled(im, lambda ld, lw, lh: pill(ld, lw / 2, 0, self.cta, font("Bold", 44), YEL, NAVY, padx=50, pady=26),
                         ease_back((lt - self.T_CTA) / 0.4) * pul, W / 2, 1305, (820, 120))
        if lt >= self.T_STORE:
            paste_scaled(im, lambda ld, lw, lh: pill(ld, lw / 2, 0, self.store, font("Bold", 38), NAVY, WHITE, padx=46, pady=22),
                         ease_back((lt - self.T_STORE) / 0.4), W / 2, 1385, (820, 100))
        if lt >= self.T_BIO:
            bob = 9 * abs(math.sin((lt - self.T_BIO) * 5))
            q = ease_out((lt - self.T_BIO) / 0.3)
            ctext(d, W / 2 + 22, 1432 - 0 * q, self.bio, font("Bold", 34), NAVY)
            ax, ay = W / 2 - d.textlength(self.bio, font=font("Bold", 34)) / 2 - 20, 1452 - bob
            d.polygon([(ax - 16, ay + 8), (ax + 16, ay + 8), (ax, ay - 14)], fill=NAVY)
        # confetti bursts
        for st, a, v, col, r in self.parts:
            u = lt - st
            if 0 < u < 0.9:
                cx = (W / 2 if st < 3.5 else W / 2) + math.cos(a) * v * u; cy = (1030 + [1.5, 2.2, 2.9, 3.9].index(st) * 0 if st < 3.5 else 1305) + math.sin(a) * v * u + 160 * u * u
                rr = r * (1 - u / 0.9)
                d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), fill=col)
        return im


def build(spec, out, stills=False):
    body = Chain(spec)
    ps = spec.get("promo", {})
    promo = Promo2(ps) if ps.get("v2") else Promo(ps)
    t_promo = body.END; dur = t_promo + promo.DUR
    LOOP, XF, BAR_IN = 0.4, 0.3, spec.get("bar_in", 1.2)

    def bframe(t):
        im = body.frame(t)
        q = ease_out((t - BAR_IN) / 0.4)
        if q > 0: app_bar(im, int(250 - 30 * (1 - q)), q)
        return im

    def frame(t):
        if t < t_promo: return bframe(t)
        lt = t - t_promo
        if lt < XF: return Image.blend(bframe(t), promo.frame(lt), ease_out(lt / XF))
        return promo.frame(lt)

    if stills:
        ts = spec.get("still_times", [0.3, 3.0, 5.0, 8.0, 11.0, t_promo + 3])
        ims = [frame(t).resize((300, 533)) for t in ts]
        sh = Image.new("RGB", (310 * len(ims), 533), "white")
        for i, im in enumerate(ims): sh.paste(im, (i * 310, 0))
        sh.save(out); return

    first = frame(0.0); tmpv = out + ".v.tmp.mp4"
    p = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                          "-i", "-", "-c:v", "libx264", "-crf", "18", "-preset", "veryfast", "-pix_fmt", "yuv420p", tmpv], stdin=subprocess.PIPE)
    for i in range(int(round(dur * FPS))):
        t = i / FPS; im = frame(t)
        if t > dur - LOOP: im = Image.blend(im, first, ease_out((t - (dur - LOOP)) / LOOP))
        p.stdin.write(im.tobytes())
    p.stdin.close(); assert p.wait() == 0
    music = out + ".music.wav"
    subprocess.run([sys.executable, os.path.join(HERE, "music.py"), music, str(dur), str(spec.get("music_seed", 7))], check=True)
    terms = []
    allticks = list(body.ticks()) + ([(t + t_promo, k) for t, k in promo.ticks()] if hasattr(promo, 'ticks') else [])
    for at, kind in allticks:
        if kind == "tick": terms.append(f"0.5*sin(2*PI*1400*(t-{at}))*exp(-60*abs(t-{at}))*gte(t,{at})")
        elif kind == "key": terms.append(f"0.22*sin(2*PI*2200*(t-{at}))*exp(-120*abs(t-{at}))*gte(t,{at})")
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
    build(json.load(open(sys.argv[1])), sys.argv[2], stills="--stills" in sys.argv)
    print("ok", sys.argv[2])
