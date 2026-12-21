"""StudyCross cartoon reel: a cartoon hand pushes books aside, grabs the phone, opens the app (real screen recording).

Usage: python3 studycross_cartoon.py OUT.mp4 [--stills]
Needs: cairocffi, numpy, ffmpeg.  Scene is 1080x1920, 30 fps.
"""
import math, os, subprocess, sys
import numpy as np
import cairocffi as cairo
from PIL import Image, ImageDraw
from nuancely_reels import W, H, FPS, font, ease_out, ease_back, clamp, ctext, pill, paste_scaled, check, HERE
from studycross_reel import BG, NAVY, YEL, INK, MUTE, LIGHT, WHITE, GREEN, logo, app_bar, APP, APP_SUB, SRC

OUT_C = (0.20, 0.13, 0.10); SKIN = (0.98, 0.78, 0.62); SKIN_D = (0.93, 0.66, 0.50)
SLEEVE = (28 / 255, 41 / 255, 109 / 255); CUFF = (1, 1, 1)
DESK = (0.93, 0.82, 0.66); DESK_L = (0.89, 0.77, 0.60)

T_PUSH0, T_PUSH1 = 1.0, 2.9
T_IN0, T_IN1 = 3.0, 3.7
T_LIFT0, T_LIFT1 = 3.9, 5.3
T_ON = 4.5
T_REC = 5.6
REC_DUR = 8.67
T_CARD = T_REC + REC_DUR + 0.05
CARD_DUR = 2.6
DUR = T_CARD + CARD_DUR
BPW, BPH = 230.0, 459.0          # phone base size (scale 1 = lying on desk)
S_FULL = 2.3
SCR_W, SCR_H = 502, 1028         # recording as shown at full zoom

def e_io(x):
    x = clamp(x); return 3 * x * x - 2 * x * x * x

def rr(c, x, y, w, h, r):
    c.new_sub_path()
    c.arc(x + w - r, y + r, r, -math.pi / 2, 0); c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    c.arc(x + r, y + h - r, r, math.pi / 2, math.pi); c.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2); c.close_path()

def capsule_parts(c, parts, fill, outline=0.0):
    """Draw capsules (x1,y1,x2,y2,w): all outlines first, then all fills -> one merged silhouette."""
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    if outline:
        c.set_source_rgb(*OUT_C)
        for x1, y1, x2, y2, w in parts:
            c.set_line_width(w + 2 * outline); c.move_to(x1, y1); c.line_to(x2, y2); c.stroke()
    c.set_source_rgb(*fill)
    for x1, y1, x2, y2, w in parts:
        c.set_line_width(w); c.move_to(x1, y1); c.line_to(x2, y2); c.stroke()

# ------------------------------------------------------------------ desk items
def item_notebook(c):
    c.set_source_rgb(0.25, 0.30, 0.62); rr(c, -250, -320, 500, 640, 22); c.fill_preserve(); c.set_source_rgb(*OUT_C); c.set_line_width(8); c.stroke()
    for sx in (-1, 1):
        c.set_source_rgb(0.99, 0.97, 0.92); rr(c, -235 if sx < 0 else 5, -300, 230, 600, 12); c.fill_preserve()
        c.set_source_rgb(*OUT_C); c.set_line_width(5); c.stroke()
        c.set_source_rgb(0.62, 0.74, 0.90); c.set_line_width(4)
        for i in range(12):
            y = -250 + i * 46; x0 = -215 if sx < 0 else 25
            c.move_to(x0, y); c.line_to(x0 + 190, y); c.stroke()
    c.set_source_rgb(0.85, 0.2, 0.2); c.set_line_width(9); c.move_to(0, -320); c.line_to(0, 380); c.stroke()

def item_books(c):
    c.save(); c.translate(0, 70); c.rotate(math.radians(-4))
    c.set_source_rgb(0.20, 0.48, 0.74); rr(c, -170, -210, 340, 440, 16); c.fill_preserve(); c.set_source_rgb(*OUT_C); c.set_line_width(8); c.stroke()
    c.set_source_rgb(0.99, 0.97, 0.90); rr(c, -170, 200, 340, 34, 6); c.fill_preserve(); c.set_line_width(5); c.set_source_rgb(*OUT_C); c.stroke()
    c.set_source_rgb(0.98, 0.85, 0.35); rr(c, -120, -120, 240, 90, 14); c.fill()
    c.restore()
    c.save(); c.translate(26, -70); c.rotate(math.radians(11))
    c.set_source_rgb(0.80, 0.27, 0.27); rr(c, -150, -190, 300, 380, 16); c.fill_preserve(); c.set_source_rgb(*OUT_C); c.set_line_width(8); c.stroke()
    c.set_source_rgb(1, 0.95, 0.8); c.arc(0, -20, 52, 0, 2 * math.pi); c.fill()
    c.restore()

def item_pencil(c):
    capsule_parts(c, [(-170, 0, 130, 0, 44)], (0.99, 0.84, 0.25), 6)
    c.set_source_rgb(0.99, 0.84, 0.25); c.set_line_width(2)
    c.set_source_rgb(0.95, 0.62, 0.64); c.arc(-176, 0, 24, 0, 2 * math.pi); c.fill()
    c.set_source_rgb(0.93, 0.78, 0.55); c.move_to(120, -22); c.line_to(200, 0); c.line_to(120, 22); c.close_path(); c.fill_preserve()
    c.set_source_rgb(*OUT_C); c.set_line_width(6); c.stroke()
    c.set_source_rgb(0.2, 0.2, 0.2); c.move_to(182, -5); c.line_to(200, 0); c.line_to(182, 5); c.close_path(); c.fill()

def item_mug(c):
    c.set_source_rgb(*OUT_C); c.arc(0, 0, 90, 0, 2 * math.pi); c.fill()
    c.set_source_rgb(0.96, 0.96, 0.98); c.arc(0, 0, 82, 0, 2 * math.pi); c.fill()
    c.set_source_rgb(0.42, 0.25, 0.14); c.arc(0, 0, 62, 0, 2 * math.pi); c.fill()
    c.set_source_rgb(*OUT_C); c.set_line_width(24); c.arc(100, 0, 40, -1.2, 1.2); c.stroke()
    c.set_source_rgb(0.96, 0.96, 0.98); c.set_line_width(12); c.arc(100, 0, 40, -1.2, 1.2); c.stroke()

ITEMS = [  # draw fn, x0, y0, rot0(deg), half width (for push)
    (item_mug, 930, 1180, 0, -9999),
    (item_notebook, 380, 770, -5, 255),
    (item_books, 760, 650, 6, 190),
    (item_pencil, 740, 990, -22, 200),
]

# ------------------------------------------------------------------ hands
def sleeve_rect_right(c, x, y, h):
    c.set_source_rgb(*SLEEVE); c.rectangle(x, y - h / 2, W + 900 - x, h); c.fill_preserve(); c.set_source_rgb(*OUT_C); c.set_line_width(8); c.stroke()
    c.set_source_rgb(*CUFF); c.rectangle(x, y - h / 2 - 2, 34, h + 4); c.fill_preserve(); c.stroke()

def hand_push(c, hf, y, s=2.4):
    """Open hand facing left; hf = x of the fingertips (front)."""
    c.save(); c.translate(hf, y); c.scale(s, s)
    sleeve_rect_right(c, 300, 0, 330)
    parts = [(190, -105, 190, 105, 170), (190, 0, 330, 0, 150)]
    for k in range(4):
        yk = -105 + k * 70; parts.append((190, yk, 30, yk, 58))
    parts.append((170, -128, 78, -215, 56))
    capsule_parts(c, parts, SKIN, 6)
    c.set_source_rgb(1.0, 0.89, 0.8)
    for k in range(4):
        yk = -105 + k * 70; c.set_line_width(26); c.set_line_cap(cairo.LINE_CAP_ROUND); c.move_to(34, yk); c.line_to(32, yk); c.stroke()
    c.set_source_rgb(*SKIN_D); c.set_line_width(5)
    for k in range(3):
        yk = -70 + k * 70; c.move_to(120, yk); c.line_to(190, yk); c.stroke()
    c.restore()

def hand_hold_back(c, cx, cy, s, arm_dx=0.0):
    """Palm + arm drawn BEHIND the phone."""
    pw, ph = BPW * s, BPH * s
    c.save()
    sh = 165 * s
    ax = cx + arm_dx
    capsule_parts(c, [(cx, cy + ph * 0.30, cx, cy + ph * 0.62, pw * 0.92), (cx, cy + ph * 0.55, ax + 40 * s, cy + ph * 0.55 + 700 * s, 150 * s)], SKIN, 6 * s)
    # sleeve
    c.set_source_rgb(*SLEEVE)
    top = cy + ph * 0.55 + 420 * s
    c.move_to(ax + 40 * s - 112 * s, top); c.line_to(ax + 40 * s + 112 * s, top)
    c.line_to(ax + 40 * s + 150 * s, H + 400); c.line_to(ax + 40 * s - 150 * s, H + 400); c.close_path(); c.fill_preserve()
    c.set_source_rgb(*OUT_C); c.set_line_width(7 * s); c.stroke()
    c.set_source_rgb(*CUFF); c.move_to(ax + 40 * s - 112 * s, top); c.line_to(ax + 40 * s + 112 * s, top)
    c.line_to(ax + 40 * s + 116 * s, top + 40 * s); c.line_to(ax + 40 * s - 116 * s, top + 40 * s); c.close_path(); c.fill()
    c.restore()

def hand_hold_front(c, cx, cy, s):
    """Fingertips on the left edge, thumb on the right edge (over the phone)."""
    pw, ph = BPW * s, BPH * s
    parts = []
    for k in range(4):
        yk = cy + ph * 0.06 + k * 56 * s
        parts.append((cx - pw / 2 - 70 * s, yk + 18 * s, cx - pw / 2 + 26 * s, yk, 44 * s))
    parts.append((cx + pw / 2 + 70 * s, cy + ph * 0.42, cx + pw / 2 - 6 * s, cy + ph * 0.33, 50 * s))
    capsule_parts(c, parts, SKIN, 6 * s)
    c.set_source_rgb(1.0, 0.89, 0.8); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_width(20 * s)
    c.move_to(cx + pw / 2 - 2 * s, cy + ph * 0.33 + 1); c.line_to(cx + pw / 2 - 4 * s, cy + ph * 0.33); c.stroke()

# ------------------------------------------------------------------ recording frames (streamed)
class Rec:
    def __init__(self):
        n = int(REC_DUR * FPS) + 2
        self.p = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-i", SRC, "-vf", f"fps={FPS},crop=884:1810:0:110,scale={SCR_W}:{SCR_H}",
                                   "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
        self.sz = SCR_W * SCR_H * 3; self.i = -1; self.cur = None
        self.get(0)
    def get(self, idx):
        while self.i < idx:
            raw = self.p.stdout.read(self.sz)
            if len(raw) < self.sz: break
            self.cur = Image.frombuffer("RGB", (SCR_W, SCR_H), raw); self.i += 1
        return self.cur

def pil_to_surface(im):
    a = np.asarray(im.convert("RGBA"), dtype=np.uint8)[..., [2, 1, 0, 3]].copy()
    return cairo.ImageSurface.create_for_data(bytearray(a.tobytes()), cairo.FORMAT_ARGB32, im.width, im.height)

# ------------------------------------------------------------------ scene
def phone_state(t):
    """cx, cy, scale of the phone."""
    q = e_io((t - T_LIFT0) / (T_LIFT1 - T_LIFT0))
    return 540, 1450 + (960 - 1450) * q, 1 + (S_FULL - 1) * q

def render_scene(t, rec):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(surf)
    c.set_source_rgb(*DESK); c.paint()
    c.set_source_rgb(*DESK_L); c.set_line_width(5)
    for yy in range(160, H, 240):
        c.move_to(0, yy); c.line_to(W, yy); c.stroke()
    # items pushed by the hand
    p = e_io((t - T_PUSH0) / (T_PUSH1 - T_PUSH0))
    hf = 1350 + (-950 - 1350) * p
    for fn, x0, y0, r0, hw in ITEMS:
        x = min(x0, hf - hw - 8); push = x0 - x
        c.save(); c.translate(x, y0 + 0.05 * push); c.rotate(math.radians(r0 - 0.012 * push)); fn(c); c.restore()
    # phone + grip
    cx, cy, s = phone_state(t)
    pw, ph = BPW * s, BPH * s
    gripping = t >= T_IN1 - 0.05
    hand_in = e_io((t - T_IN0) / (T_IN1 - T_IN0))
    ho = (1 - hand_in) * 900 * (1 if t < T_LIFT0 else 0)   # hand slides up from below, then stays with the phone
    if t >= T_IN0:
        c.save(); c.translate(0, ho); hand_hold_back(c, cx, cy, s, arm_dx=60 * s * 0.0); c.restore()
    # shadow
    c.set_source_rgba(0.2, 0.12, 0.05, 0.28); rr(c, cx - pw / 2 + 10 * s, cy - ph / 2 + 16 * s, pw, ph, 40 * s); c.fill()
    c.set_source_rgb(0.11, 0.11, 0.14); rr(c, cx - pw / 2, cy - ph / 2, pw, ph, 40 * s); c.fill_preserve()
    c.set_source_rgb(*OUT_C); c.set_line_width(7 * s); c.stroke()
    bz = 7 * s
    sx, sy, sw_, sh_ = cx - pw / 2 + bz, cy - ph / 2 + bz, pw - 2 * bz, ph - 2 * bz
    c.set_source_rgb(0.08, 0.09, 0.15); rr(c, sx, sy, sw_, sh_, 34 * s); c.fill()
    on = clamp((t - T_ON) / 0.35)
    if on > 0:
        idx = int(max(0.0, t - T_REC) * FPS)
        fr = rec.get(idx)
        scr = fr.resize((max(2, int(sw_)), max(2, int(sh_))), Image.BILINEAR)
        c.save(); rr(c, sx, sy, sw_, sh_, 34 * s); c.clip()
        c.set_source_surface(pil_to_surface(scr), sx, sy); c.paint_with_alpha(on); c.restore()
    else:
        c.set_source_rgba(1, 1, 1, 0.06); c.move_to(sx + 20 * s, sy + 20 * s); c.line_to(sx + 110 * s, sy + 20 * s); c.line_to(sx + 20 * s, sy + 150 * s); c.close_path(); c.fill()
    if t >= T_IN0:
        c.save(); c.translate(0, ho); hand_hold_front(c, cx, cy, s); c.restore()
    # push hand on top
    if T_PUSH0 - 0.3 <= t <= T_PUSH1 + 0.2 and hf > -800:
        hand_push(c, hf, 740)
    # tap ripple on "Çöz" (recording coords 732,1062 -> cropped -110 -> scaled)
    tt = t - (T_REC + 0.62)
    if 0 <= tt < 0.55:
        tx = sx + 732 * (sw_ / 884); ty = sy + (1062 - 110) * (sh_ / 1810)
        for k in range(2):
            u = clamp((tt - k * 0.12) / 0.4)
            if 0 < u <= 1:
                c.set_source_rgba(1, 0.89, 0.41, 0.85 * (1 - u)); c.set_line_width(10); c.arc(tx, ty, 20 + 70 * u, 0, 2 * math.pi); c.stroke()
        c.set_source_rgba(1, 0.89, 0.41, 0.9 * (1 - clamp(tt / 0.5))); c.arc(tx, ty, 18, 0, 2 * math.pi); c.fill()
    data = surf.get_data()
    return Image.frombuffer("RGBA", (W, H), bytes(data), "raw", "BGRA", 0, 1).convert("RGB")

def end_card(lt):
    im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im)
    s_ = 0.85 + 0.15 * ease_back(lt / 0.4)
    ic = logo(int(260 * s_)); im.paste(ic, (int(W / 2 - ic.width / 2), int(420 - ic.height / 2)), ic)
    d = ImageDraw.Draw(im)
    ctext(d, W / 2, 580, APP, font("Bold", 92), INK)
    ctext(d, W / 2, 705, "Bulmacayla öğren", font("Medium", 50), NAVY)
    lines = ["Hazır bulmacalar, internetsiz", "Kendi kaynağından bulmaca üret", "Biyolojiden genel kültüre temalar"]
    for i, label in enumerate(lines):
        st = 0.3 + i * 0.25
        if lt < st: continue
        def draw_chip(ld, lw, lh, label=label):
            f = font("Bold", 42); tw = ld.textlength(label, font=f); x0 = (lw - tw - 150) / 2
            ld.rounded_rectangle((x0, 0, x0 + tw + 150, 86), 43, fill=WHITE, outline=LIGHT, width=4)
            check(ld, x0 + 52, 43, 26, GREEN); ld.text((x0 + 96, 15), label, font=f, fill=INK)
        paste_scaled(im, draw_chip, ease_back((lt - st) / 0.35), W / 2, 930 + i * 112, (980, 90))
    if lt >= 1.1:
        paste_scaled(im, lambda ld, lw, lh: pill(ld, lw / 2, 0, "Takip et  ·  yeni bulmacalar burada", font("Bold", 46), NAVY, WHITE, padx=50, pady=28),
                     ease_back((lt - 1.1) / 0.4), W / 2, 1360, (1040, 130))
    return im

def overlay(im, t):
    d = ImageDraw.Draw(im)
    if t < 3.4:
        a = 1.0 if t < 3.0 else 1 - (t - 3.0) / 0.4
        q = ease_back(t / 0.4)
        if a > 0.01:
            paste_scaled(im, lambda ld, lw, lh: pill(ld, lw / 2, 0, "Ders çalışmak sıkıcı mı?", font("Bold", 66), NAVY, WHITE, padx=52, pady=30),
                         q, W / 2, 190, (1040, 140))
    if t >= 4.4:
        q = ease_out((t - 4.4) / 0.4)
        app_bar(im, int(70 - 50 * (1 - q)), q)
        if t >= 5.0:
            paste_scaled(im, lambda ld, lw, lh: pill(ld, lw / 2, 0, "Bulmacayla öğren", font("Bold", 52), NAVY, WHITE, padx=46, pady=22),
                         ease_back((t - 5.0) / 0.4), W / 2, 318, (900, 110))
    chips = ["Hazır bulmacalar, internetsiz", "Kendi kaynağından bulmaca üret", "Biyolojiden genel kültüre temalar"]
    for i, label in enumerate(chips):
        st = T_REC + 2.2 + i * 2.6
        if t < st or t >= T_CARD: continue
        def draw_chip(ld, lw, lh, label=label):
            f = font("Bold", 40); tw = ld.textlength(label, font=f); x0 = (lw - tw - 140) / 2
            ld.rounded_rectangle((x0, 0, x0 + tw + 140, 80), 40, fill=WHITE, outline=NAVY, width=4)
            check(ld, x0 + 48, 40, 24, GREEN); ld.text((x0 + 90, 14), label, font=f, fill=INK)
        out = ease_out((t - st - 2.2) / 0.25) if t > st + 2.2 else 0
        sc = ease_back((t - st) / 0.35) * (1 - out)
        if sc > 0.02:
            paste_scaled(im, draw_chip, sc, W / 2, 1720, (980, 84))
    return im


def main(out, stills=False):
    rec = Rec()
    XF = 0.35

    def frame(t):
        if t >= T_CARD:
            lt = t - T_CARD
            return end_card(lt)
        im = overlay(render_scene(t, rec), t)
        if t > T_CARD - XF:
            return Image.blend(im, end_card(0.0), ease_out((t - (T_CARD - XF)) / XF))
        return im

    if stills:
        ts = [0.4, 1.9, 2.6, 3.4, 4.6, 5.4, 6.5, 8.5, 12.0, T_CARD + 2.0]
        ims = []
        for t in ts:
            rec.__init__()  # restart stream so each still reads frame 0..n cheaply
            ims.append(frame(t).resize((270, 480)))
        sh = Image.new("RGB", (280 * 5, 490 * 2), "white")
        for i, im in enumerate(ims): sh.paste(im, ((i % 5) * 280, (i // 5) * 490))
        sh.save(out); return

    first = frame(0.0)
    tmpv = out + ".v.tmp.mp4"
    p = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                          "-i", "-", "-c:v", "libx264", "-crf", "18", "-preset", "veryfast", "-pix_fmt", "yuv420p", tmpv], stdin=subprocess.PIPE)
    LOOP = 0.4
    rec.__init__()
    for i in range(int(round(DUR * FPS))):
        t = i / FPS; im = frame(t)
        if t > DUR - LOOP: im = Image.blend(im, first, ease_out((t - (DUR - LOOP)) / LOOP))
        p.stdin.write(im.tobytes())
    p.stdin.close(); assert p.wait() == 0
    # audio
    music = out + ".music.wav"
    subprocess.run([sys.executable, os.path.join(HERE, "music.py"), music, str(DUR), "411"], check=True)
    ev = [(1.2, "key"), (1.7, "key"), (2.2, "key"), (3.6, "key"), (T_ON, "chime"), (T_REC + 0.62, "tick"), (T_REC + 2.2, "key"), (T_REC + 4.8, "key"), (T_REC + 7.4, "key"), (T_CARD + 0.3, "chime")]
    terms = []
    for at, kind in ev:
        if kind == "tick": terms.append(f"0.5*sin(2*PI*1400*(t-{at}))*exp(-60*abs(t-{at}))*gte(t,{at})")
        elif kind == "key": terms.append(f"0.25*sin(2*PI*900*(t-{at}))*exp(-40*abs(t-{at}))*gte(t,{at})")
        else:
            terms.append(f"0.35*sin(2*PI*880*(t-{at}))*exp(-6*abs(t-{at}))*gte(t,{at})")
            terms.append(f"0.3*sin(2*PI*1320*(t-{at + 0.12}))*exp(-6*abs(t-{at + 0.12}))*gte(t,{at + 0.12})")
    sfx = "aevalsrc='" + "+".join(terms) + f"':s=44100:d={DUR}"
    tmpa = out + ".a.tmp.mp4"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", tmpv, "-i", music, "-f", "lavfi", "-i", sfx,
                    "-filter_complex", "[1:a]volume=0.55[m];[2:a]aformat=channel_layouts=stereo,volume=0.9[s];"
                    "[m][s]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-15:TP=-1.5:LRA=9[a]",
                    "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-ar", "44100",
                    "-t", f"{DUR}", "-movflags", "+faststart", tmpa], check=True)
    os.replace(tmpa, out)
    for f in (tmpv, music):
        if os.path.exists(f): os.remove(f)


if __name__ == "__main__":
    main(sys.argv[1], stills="--stills" in sys.argv)
    print("ok", sys.argv[1])
