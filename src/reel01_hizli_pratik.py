"""Nuancely reel #1 — Hizli Pratik. Draws stills with PIL, composes with ffmpeg."""
import subprocess, os, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 30
SRC = "/mnt/user-data/uploads/abd43367-ScreenRecording_12-04-2026_19-35-40_1.MP4"
FD = "/usr/share/fonts/truetype/google-fonts/"
CREAM = (253, 249, 246)
BROWN = (157, 68, 1)
INK = (43, 26, 16)
PEACH = (249, 226, 212)
os.makedirs("out", exist_ok=True)

def font(w, s):
    return ImageFont.truetype(FD + f"Poppins-{w}.ttf", s)

def center_text(d, y, text, f, fill, spacing=12):
    for line in text.split("\n"):
        tw = d.textlength(line, font=f)
        d.text(((W - tw) / 2, y), line, font=f, fill=fill)
        y += f.size * 1.2 + spacing
    return y

def pill(d, cx, y, text, f, bg, fg, padx=34, pady=16):
    bw = d.textbbox((0, 0), text, font=f)
    tw, th = bw[2] - bw[0], bw[3] - bw[1]
    x0 = cx - tw / 2 - padx
    d.rounded_rectangle((x0, y, x0 + tw + 2 * padx, y + th + 2 * pady), radius=(th + 2 * pady) / 2, fill=bg)
    d.text((x0 + padx - bw[0], y + pady - bw[1]), text, font=f, fill=fg)
    return y + th + 2 * pady

# --- logo from the app recording
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", "0.5", "-i", SRC, "-frames:v", "1", "frames/full.png"], check=True)
logo = Image.open("frames/full.png").convert("RGB").crop((40, 150, 280, 268))
logo = logo.resize((logo.width * 2, logo.height * 2), Image.LANCZOS)
_g = logo.convert("L")
logo_alpha = _g.point(lambda v: 0 if v > 240 else (255 if v < 200 else int((240 - v) * 255 / 40)))

# --- Scene A: hook
a = Image.new("RGB", (W, H), CREAM); d = ImageDraw.Draw(a)
pill(d, W / 2, 660, "HIZLI PRATİK", font("Bold", 34), BROWN, CREAM)
center_text(d, 790, "Kelime öğrenmek\nzor olmak\nzorunda değil.", font("Bold", 92), INK)
a.save("frames/A.png")

# --- Scene B backgrounds (one per caption) + phone mask/shadow
crop_top = 110
src_w, src_h = 884, 1920 - crop_top
ph_h = 1380; ph_w = round(src_w * ph_h / src_h / 2) * 2
ph_x, ph_y = (W - ph_w) // 2, 360
R = 48
caps = ["Bir soru, iki şık.", "Doğruyu seç,\nserin büyüsün.", "Yanılsan da\ndoğrusunu hemen gör."]
for i, cap in enumerate(caps):
    b = Image.new("RGB", (W, H), CREAM)
    sh = Image.new("L", (W, H), 0)
    ImageDraw.Draw(sh).rounded_rectangle((ph_x, ph_y + 18, ph_x + ph_w, ph_y + ph_h + 18), R, fill=70)
    sh = sh.filter(ImageFilter.GaussianBlur(28))
    b.paste(Image.new("RGB", (W, H), (120, 60, 20)), (0, 0), sh)
    d = ImageDraw.Draw(b)
    f = font("Bold", 64)
    n = cap.count("\n") + 1
    center_text(d, 150 if n == 2 else 190, cap, f, INK, spacing=0)
    pill(d, W / 2, ph_y + ph_h + 48, "Günde sadece 10 saniye", font("Medium", 34), PEACH, BROWN)
    b.save(f"frames/B{i}.png")
m = Image.new("L", (ph_w, ph_h), 0)
ImageDraw.Draw(m).rounded_rectangle((0, 0, ph_w - 1, ph_h - 1), R, fill=255)
m.save("frames/mask.png")

# --- Scene C: end card
c = Image.new("RGB", (W, H), CREAM); d = ImageDraw.Draw(c)
c.paste(logo, ((W - logo.width) // 2, 470), logo_alpha)
y = center_text(d, 790, "Kolay kullan,\nrahat öğren.", font("Bold", 96), INK)
center_text(d, y + 30, "Her gün bir güzel kelime\nve 10 saniyelik mini quiz", font("Regular", 44), (110, 80, 60), spacing=4)
pill(d, W / 2, 1420, "Takip et  ·  @nuancely.app", font("Bold", 44), BROWN, CREAM, padx=48, pady=26)
c.save("frames/C.png")

if "--stills" in sys.argv:
    sys.exit()

ENC = ["-c:v", "libx264", "-crf", "18", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-r", str(FPS)]
cream_hex = "0xFDF9F6"

def run(args, out):
    tmp = out.replace(".mp4", ".tmp.mp4")
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y"] + args + ENC + [tmp], check=True)
    os.replace(tmp, out)

DA, DC = 2.4, 3.2
run(["-framerate", str(FPS), "-i", "frames/A.png", "-vf",
     f"format=yuv420p,loop=-1:1,trim=duration={DA},fade=t=in:d=0.35:color={cream_hex},fade=t=out:st={DA-0.3}:d=0.3:color={cream_hex}"], "out/s1.mp4")

DB = 8.3
fc = (f"[0]format=yuv420p,loop=-1:1,trim=duration={DB},setpts=PTS-STARTPTS[b0];"
      f"[1]format=yuv420p,loop=-1:1,trim=duration={DB},setpts=PTS-STARTPTS[b1];"
      f"[2]format=yuv420p,loop=-1:1,trim=duration={DB},setpts=PTS-STARTPTS[b2];"
      f"[b0][b1]overlay=enable='gte(t,2.8)'[x1];[x1][b2]overlay=enable='gte(t,5.5)'[bg];"
      f"[3:v]fps={FPS},crop={src_w}:{src_h}:0:{crop_top},scale={ph_w}:{ph_h},format=rgba[v];"
      f"[4]format=gray,scale={ph_w}:{ph_h}[m];[v][m]alphamerge[vm];"
      f"[bg][vm]overlay={ph_x}:{ph_y}:shortest=1,trim=duration={DB},"
      f"fade=t=in:d=0.3:color={cream_hex},fade=t=out:st={DB-0.3}:d=0.3:color={cream_hex},format=yuv420p")
run(["-framerate", str(FPS), "-i", "frames/B0.png", "-framerate", str(FPS), "-i", "frames/B1.png",
     "-framerate", str(FPS), "-i", "frames/B2.png", "-i", SRC, "-framerate", str(FPS), "-i", "frames/mask.png",
     "-filter_complex", fc, "-an"], "out/s2.mp4")

run(["-framerate", str(FPS), "-i", "frames/C.png", "-vf",
     f"format=yuv420p,loop=-1:1,trim=duration={DC},fade=t=in:d=0.35:color={cream_hex}"], "out/s3.mp4")

with open("out/list.txt", "w") as fh:
    fh.write("file 's1.mp4'\nfile 's2.mp4'\nfile 's3.mp4'\n")
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", "out/list.txt", "-c", "copy", "out/video.mp4"], check=True)
total = DA + DB + DC
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", "out/video.mp4", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",
                "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-t", f"{total}", "-movflags", "+faststart",
                "out/reel.tmp.mp4"], check=True)
os.replace("out/reel.tmp.mp4", "out/nuancely-reel-01-hizli-pratik.mp4")
print("done", total)
