# مشكاة — يولّد أيقونات التطبيق وشاشة البداية لأندرويد وآيفون من أيقونة الموقع.
# لما يجهز الشعار النهائي: حطه مكان icons/icon-maskable-512.png (مربع، خلفية كاملة، ويفضل 1024)
# وشغّل:  python3 tools/app/make-icons.py
import glob, os
from PIL import Image

ROOT = os.path.join(os.path.dirname(__file__), '..', '..')
SRC = os.path.join(ROOT, 'icons', 'icon-maskable-512.png')
BG = (29, 92, 87)          # لون خلفية الأيقونة (#1d5c57)
SPLASH_BG = (243, 245, 242)  # لون خلفية التطبيق (#f3f5f2)

src = Image.open(SRC).convert('RGB')

def square(size):
    return src.resize((size, size), Image.LANCZOS)

def save(img, path):
    img.save(os.path.join(ROOT, path))

# --- أندرويد: الأيقونة العادية والمدوّرة، ومقدمة الأيقونة المتكيفة (adaptive)
res = 'android/app/src/main/res'
for d, px in {'mdpi': 48, 'hdpi': 72, 'xhdpi': 96, 'xxhdpi': 144, 'xxxhdpi': 192}.items():
    save(square(px), f'{res}/mipmap-{d}/ic_launcher.png')
    r = square(px).convert('RGBA'); m = Image.new('L', (px, px), 0)
    from PIL import ImageDraw; ImageDraw.Draw(m).ellipse((0, 0, px - 1, px - 1), fill=255); r.putalpha(m)
    save(r, f'{res}/mipmap-{d}/ic_launcher_round.png')
    fg = round(px * 108 / 48)                       # المقدمة 108dp
    canvas = Image.new('RGB', (fg, fg), BG)
    inner = round(fg * 0.78)                        # الشعار داخل المنطقة الآمنة
    canvas.paste(square(inner), ((fg - inner) // 2, (fg - inner) // 2))
    save(canvas, f'{res}/mipmap-{d}/ic_launcher_foreground.png')
with open(os.path.join(ROOT, res, 'values/ic_launcher_background.xml'), 'w') as f:
    f.write('<?xml version="1.0" encoding="utf-8"?>\n<resources>\n    <color name="ic_launcher_background">#1D5C57</color>\n</resources>\n')

# --- شاشة البداية: خلفية التطبيق والأيقونة بالنص
def splash(w, h):
    img = Image.new('RGB', (w, h), SPLASH_BG)
    s = round(min(w, h) * 0.28)
    img.paste(square(s), ((w - s) // 2, (h - s) // 2))
    return img
for p in glob.glob(os.path.join(ROOT, res, 'drawable*/splash.png')):
    w, h = Image.open(p).size
    splash(w, h).save(p)
for p in glob.glob(os.path.join(ROOT, 'ios/App/App/Assets.xcassets/Splash.imageset/*.png')):
    splash(2732, 2732).save(p)

# --- آيفون: أيقونة 1024 بدون شفافية
save(square(1024), 'ios/App/App/Assets.xcassets/AppIcon.appiconset/AppIcon-512@2x.png')
print('الأيقونات وشاشة البداية جاهزة')
