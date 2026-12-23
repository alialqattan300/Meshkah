# مشكاة — يولّد أيقونات التطبيق وشاشة البداية لأندرويد وآيفون من الشعار الديواني.
# المصادر (ملفات SVG في tools/app/icon-src، والصور الجاهزة منها في icons/):
#   icons/icon-1024.png            الأيقونة المربعة (المتجر وآيفون والموقع)
#   icons/app-foreground-1024.png  الشعار بخلفية شفافة (مقدمة أيقونة أندرويد المتكيفة)
#   icons/app-background-1024.png  الخلفية الخضرا (خلفية أيقونة أندرويد المتكيفة)
# الاستخدام:  python3 tools/app/make-icons.py
import glob, os
from PIL import Image, ImageDraw

ROOT = os.path.join(os.path.dirname(__file__), '..', '..')
P = lambda *a: os.path.join(ROOT, *a)
icon = Image.open(P('icons', 'icon-1024.png')).convert('RGB')
fg = Image.open(P('icons', 'app-foreground-1024.png')).convert('RGBA')
bg = Image.open(P('icons', 'app-background-1024.png')).convert('RGB')
SPLASH_BG = (14, 42, 29)   # آخر لون بتدرّج خلفية الشعار

def sized(img, s): return img.resize((s, s), Image.LANCZOS)

# --- أندرويد
res = P('android', 'app', 'src', 'main', 'res')
for d, px in {'mdpi': 48, 'hdpi': 72, 'xhdpi': 96, 'xxhdpi': 144, 'xxxhdpi': 192}.items():
    sized(icon, px).save(f'{res}/mipmap-{d}/ic_launcher.png')
    r = sized(icon, px).convert('RGBA'); m = Image.new('L', (px, px), 0)
    ImageDraw.Draw(m).ellipse((0, 0, px - 1, px - 1), fill=255); r.putalpha(m)
    r.save(f'{res}/mipmap-{d}/ic_launcher_round.png')
    a = round(px * 108 / 48)
    sized(fg, a).save(f'{res}/mipmap-{d}/ic_launcher_foreground.png')
    sized(bg, a).save(f'{res}/mipmap-{d}/ic_launcher_background.png')
with open(f'{res}/mipmap-anydpi-v26/ic_launcher.xml', 'w') as f:
    f.write('<?xml version="1.0" encoding="utf-8"?>\n<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">\n'
            '    <background android:drawable="@mipmap/ic_launcher_background"/>\n'
            '    <foreground android:drawable="@mipmap/ic_launcher_foreground"/>\n</adaptive-icon>\n')
rnd = f'{res}/mipmap-anydpi-v26/ic_launcher_round.xml'
if os.path.exists(rnd):
    with open(rnd, 'w') as f:
        f.write(open(f'{res}/mipmap-anydpi-v26/ic_launcher.xml').read())

# --- شاشة البداية: خلفية خضرا والشعار بالنص
def splash(w, h):
    img = Image.new('RGB', (w, h), SPLASH_BG)
    s = round(min(w, h) * 0.75)
    logo = sized(fg, s)
    img.paste(logo, ((w - s) // 2, (h - s) // 2), logo)
    return img
for p in glob.glob(os.path.join(res, 'drawable*', 'splash.png')):
    w, h = Image.open(p).size; splash(w, h).save(p)
for p in glob.glob(P('ios', 'App', 'App', 'Assets.xcassets', 'Splash.imageset', '*.png')):
    splash(2732, 2732).save(p)

# --- آيفون: أيقونة 1024 بدون شفافية
icon.save(P('ios', 'App', 'App', 'Assets.xcassets', 'AppIcon.appiconset', 'AppIcon-512@2x.png'))
print('الأيقونات وشاشة البداية جاهزة')
