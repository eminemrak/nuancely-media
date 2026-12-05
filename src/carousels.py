"""Nuancely profile carousels (1080x1350). Usage: python3 carousels.py OUTDIR"""
import os, sys
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from nuancely_reels import font, app_icon, CREAM, BROWN, INK, PEACH, WHITE, MUTED, GREEN, check, wrap

W, H = 1080, 1350
SAFE = 70  # keep text clear of the 3:4 grid crop

def base(dark=False):
    im = Image.new("RGB", (W, H), BROWN if dark else CREAM)
    return im, ImageDraw.Draw(im)

def ctext(d, y, s, f, fill):
    d.text(((W - d.textlength(s, font=f)) / 2, y), s, font=f, fill=fill)

def footer(im, d, idx, total, dark=False):
    ic = app_icon(56); im.paste(ic, (SAFE + 20, H - 110), ic)
    col = CREAM if dark else INK
    d.text((SAFE + 92, H - 102), "Nuancely", font=font("Bold", 32), fill=col)
    s = f"{idx}/{total}"
    d.text((W - SAFE - 20 - d.textlength(s, font=font("Medium", 30)), H - 98), s, font=font("Medium", 30), fill=PEACH if dark else MUTED)

def swipe_hint(d, dark=False):
    col = PEACH if dark else BROWN
    s = "Kaydır"; f = font("Bold", 34)
    x = W - SAFE - 20 - 60 - d.textlength(s, font=f)
    d.text((x, H - 172), s, font=f, fill=col)
    ax = W - SAFE - 20 - 44; ay = H - 150
    d.line([(ax, ay), (ax + 40, ay)], fill=col, width=5)
    d.line([(ax + 26, ay - 13), (ax + 40, ay), (ax + 26, ay + 13)], fill=col, width=5, joint="curve")

def cover(kicker, lines, sub, idx, total):
    im, d = base(dark=True)
    ctext(d, 260, kicker, font("Bold", 36), PEACH)
    y = 360
    for i, ln in enumerate(lines):
        ctext(d, y, ln, font("Bold", 96), CREAM if i < len(lines) - 1 else (255, 214, 170)); y += 118
    if sub:
        ctext(d, y + 40, sub, font("Medium", 40), PEACH)
    swipe_hint(d, dark=True); footer(im, d, idx, total, dark=True)
    return im

def word_slide(num, word, meaning, extra, idx, total, wrong=None):
    def draw(d, y0):
        d.text((SAFE + 40, y0), f"{num:02d}", font=font("Bold", 44), fill=PEACH)
        size = 160
        while d.textlength(word, font=font("Bold", size)) > W - 2 * SAFE - 80: size -= 8
        d.text((SAFE + 40, y0 + 60), word, font=font("Bold", size), fill=BROWN)
        y = y0 + 60 + int(size * 1.35)
        if wrong:
            lab = "≠ " + wrong
            d.rounded_rectangle((SAFE + 40, y, SAFE + 100 + d.textlength(lab, font=font("Bold", 42)), y + 80), 40, fill=(253, 236, 236))
            d.text((SAFE + 70, y + 14), lab, font=font("Bold", 42), fill=(198, 40, 40)); y += 125
        for ln in wrap(d, meaning, font("Medium", 62), W - 2 * SAFE - 80):
            d.text((SAFE + 40, y), ln, font=font("Medium", 62), fill=INK); y += 84
        if extra:
            y += 34
            lines = wrap(d, extra, font("Italic", 46), W - 2 * SAFE - 140)
            d.rounded_rectangle((SAFE + 40, y, W - SAFE - 40, y + 52 + 62 * len(lines)), 30, fill=PEACH)
            yy = y + 26
            for ln in lines:
                d.text((SAFE + 80, yy), ln, font=font("Italic", 46), fill=MUTED); yy += 62
            y += 52 + 62 * len(lines)
        return y
    probe = ImageDraw.Draw(Image.new("RGB", (W, H)))
    h = draw(probe, 0)
    im, d = base()
    draw(d, max(120, (H - 130 - h) // 2))
    footer(im, d, idx, total)
    return im

def feature_slide(title, body, idx, total):
    im, d = base()
    check(d, W / 2, 440, 80, GREEN)
    ctext(d, 580, title, font("Bold", 80), INK)
    y = 720
    for ln in wrap(d, body, font("Medium", 52), W - 2 * SAFE - 120):
        ctext(d, y, ln, font("Medium", 52), MUTED); y += 74
    footer(im, d, idx, total)
    return im

def cta_slide(line1, line2, idx, total):
    im, d = base(dark=True)
    sh = Image.new("L", (W, H), 0)
    ImageDraw.Draw(sh).rounded_rectangle((W / 2 - 150, 230, W / 2 + 150, 530), 66, fill=90)
    im.paste(Image.new("RGB", (W, H), (60, 25, 0)), (0, 0), sh.filter(ImageFilter.GaussianBlur(24)))
    ic = app_icon(300); im.paste(ic, ((W - 300) // 2, 210), ic)
    d = ImageDraw.Draw(im)
    ctext(d, 560, "Nuancely", font("Bold", 92), CREAM)
    ctext(d, 680, line1, font("Medium", 46), PEACH)
    ctext(d, 745, line2, font("Medium", 46), PEACH)
    s = "App Store'dan indir · bağlantı profilde"; f = font("Bold", 44)
    tw = d.textlength(s, font=f)
    d.rounded_rectangle(((W - tw) / 2 - 50, 880, (W + tw) / 2 + 50, 980), 50, fill=CREAM)
    d.text(((W - tw) / 2, 902), s, font=f, fill=BROWN)
    ctext(d, 1040, "Kaydet · Paylaş · Takip et", font("Medium", 38), PEACH)
    return im

POSTS = {
    "01-nuancely-nedir": [
        ("cover", ("TANIŞALIM", ["Her gün", "bir güzel", "kelime"], "Nuancely ne yapar?")),
        ("feature", ("Günün kelimesi", "Her gün özenle seçilmiş bir kelime: anlamı, okunuşu ve örnek cümlesiyle.")),
        ("feature", ("10 saniyelik quiz", "Bir soru, iki şık. Tek parmakla oyna, öğrendiğin kelime unutulmasın.")),
        ("feature", ("İnternetsiz çalışır", "Uçakta, metroda, her yerde. Kelimelerin her zaman cebinde.")),
        ("feature", ("Serini koru", "Her gün bir kelime, küçük bir alışkanlık. Kelime hazinen her gün biraz büyür.")),
        ("cta", ("Günde 10 saniye,", "tek parmakla öğren.")),
    ],
    "02-sik-karistirilan-kelimeler": [
        ("cover", ("SIK KARIŞTIRILAN", ["4 kelime", "ve gerçek", "anlamları"], "Hangisini yanlış biliyordun?")),
        ("word", ("gıpta", "İmrenmek; başkasındaki güzel bir şeyin sende de olmasını istemek.", "Haset ise “onda olmasın” demektir.", "kıskançlık")),
        ("word", ("intizar", "Bekleyiş; birini ya da bir şeyi gözü yolda beklemek.", "Sesi benzese de intikamla ilgisi yok.", "intikam")),
        ("word", ("hasbelkader", "Tesadüfen; kader gereği, rastlantı sonucu.", "“Hasbelkader oradan geçerken karşılaştık.”", "zar zor")),
        ("word", ("ihtimam", "Özen, dikkat, itina.", "“Çiçeklerine büyük bir ihtimamla bakar.”", "ihtimal")),
        ("cta", ("Her gün bir kelime,", "10 saniyelik quiz.")),
    ],
    "03-en-guzel-kelimeler": [
        ("cover", ("TÜRKÇENİN", ["en güzel", "5 kelimesi"], "Senin favorin hangisi?")),
        ("word", ("yakamoz", "Geceleri denizde ışıldayan canlıların oluşturduğu parıltı.", "“Ay yokken bile deniz yakamozla aydınlandı.”", None)),
        ("word", ("ferahfeza", "Ferahlık veren, iç açıcı.", "“Bahçenin ferahfeza havası yorgunluğumu aldı.”", None)),
        ("word", ("nadide", "Az bulunan, eşine az rastlanır, seçkin.", "“Kütüphanede nadide el yazmaları saklanıyordu.”", None)),
        ("word", ("hicran", "Ayrılık; ayrılığın verdiği acı ve hüzün.", "“Hicran yarası yıllar geçse de kapanmadı.”", None)),
        ("word", ("gurbet", "Doğup büyüdüğün yerden uzak, yaban eller.", "“Gurbette bayram bir başka hüzünlü geçer.”", None)),
        ("cta", ("Her gün bir güzel kelime", "cebinde.")),
    ],
}

if __name__ == "__main__":
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    for key, slides in POSTS.items():
        total = len(slides); n = 0
        for i, (kind, a) in enumerate(slides, 1):
            if kind == "cover": im = cover(a[0], a[1], a[2], i, total)
            elif kind == "feature": im = feature_slide(a[0], a[1], i, total)
            elif kind == "word":
                n += 1; im = word_slide(n, a[0], a[1], a[2], i, total, wrong=a[3])
            else: im = cta_slide(a[0], a[1], i, total)
            im.save(os.path.join(out, f"{key}-{i:02d}.jpg"), quality=92)
    print("ok")
