# Nuancely reels kurallari

## Video
- Giris yok: ilk karede hareket + soru/duygu cumlesi (hook).
- Sure 10-15 sn; son 0,4 sn acilis karesine doner (dongu).
- Formatlar: `quiz` (3 SANIYEN VAR) ve `feeling` (Bu duygunun bir adi var). Spec dosyalari: `specs/`.
- Kapanis (promo): faydalar = **pratik (gunde 10 sn), kolay (tek parmakla), internetsiz**.
  "Hic bitmeyen / sinirsiz quiz" ifadesi KULLANILMAZ (2026-12-05 karari).
- Ses: `src/music.py` ile uretilen ozgun muzik + efektler, loudnorm -15 LUFS.
- Renkler: krem #FDF9F6, kahve #9D4401, murekkep #2B1A10, seftali #F9E2D4. Font: Poppins.

## Aciklama (Instagram SEO)
- 1. satir: "<kelime> ne demek?" + merak/soru.
- Govde: "<kelime> anlami: ..." aranan ifadeler dogal cumlede.
- Yorum cagrisi + kaydet/gonder cagrisi.
- Uygulama satiri: pratik, kolay, tek parmakla, internetsiz; "Hemen indir, baglanti profilde: @nuancely.app".
- 5 hashtag: #<kelime> #gününkelimesi #kelimehazinesi #türkçekelimeler #türkçe
- Uydurma istatistik yok ("bunu bilen %5" gibi).

## Kampanya bağlantıları
- Mağaza adı: "Nuancely: Günlük Kelime & Quiz" (yeni videolarda alt başlık bu).
- App ID: 6782062262. Kampanya bağlantısı: https://apps.apple.com/app/apple-store/id6782062262?pt=126169201&ct=<kampanya>&mt=8
- ct değerleri: instagram_bio, ig_reklam, youtube ...
- instagram_bio: https://apps.apple.com/app/apple-store/id6782062262?pt=126169201&ct=instagram_bio&mt=8

## Instagram safe area (user rule, 2026-12-22)
All new reels keep their content inside: top >= 250 px, bottom <= ~1480 px (caption/username zone below),
sides >= ~130 px (right-hand action buttons start ~x=950 below y~900). StudyCross generators
(studycross_reel.py, studycross_cartoon.py) already follow this. nuancely_reels.py now applies it too (frame scaled 0.75, spec key "safe_area": false disables). Existing videos were NOT re-rendered.
