from PIL import Image, ImageDraw, ImageFont

S, SAFE = 2048, 942          # square canvas; content must fit the central 942px box (both crops)
BG, GOLD, DIM = (11, 18, 32), (255, 201, 77), (154, 166, 178)

img = Image.new('RGB', (S, S), BG)
d = ImageDraw.Draw(img)

def menlo(sz, bold=True):
    for i in ((1, 0) if bold else (0,)):
        try: return ImageFont.truetype('/System/Library/Fonts/Menlo.ttc', sz, index=i)
        except Exception: pass
    return ImageFont.load_default()

def tracked(draw, cx, y, text, font, fill, track):
    """Letter-spaced text centred on cx. Returns (width, height)."""
    ws = [draw.textlength(ch, font=font) for ch in text]
    total = sum(ws) + track * (len(text) - 1)
    x = cx - total / 2
    for ch, w in zip(text, ws):
        draw.text((x, y), ch, font=font, fill=fill)
        x += w + track
    return total

ICON, GAP = 620, 90
icon = Image.open('icon-512.png').convert('RGBA').resize((ICON, ICON), Image.LANCZOS)

def fit(text, track_ratio, cap):
    """Largest Menlo size whose tracked width fits cap."""
    for sz in range(160, 20, -2):
        f = menlo(sz)
        w = sum(d.textlength(c, font=f) for c in text) + sz * track_ratio * (len(text) - 1)
        if w <= cap: return f, round(sz * track_ratio)
    raise SystemExit('no fitting size')

title_f, t_track = fit('GOLDEN DOME', 0.20, SAFE)
sub_f, s_track = fit('MISSILE DEFENSE', 0.27, SAFE * 0.62)
th = title_f.getbbox('GOLDEN DOME')[3]
sh = sub_f.getbbox('MISSILE DEFENSE')[3]
block = ICON + GAP + th + 46 + sh
top = (S - block) // 2

img.paste(icon, ((S - ICON) // 2, top), icon)
w = tracked(d, S / 2, top + ICON + GAP, 'GOLDEN DOME', title_f, GOLD, t_track)
w2 = tracked(d, S / 2, top + ICON + GAP + th + 46, 'MISSILE DEFENSE', sub_f, DIM, s_track)

assert max(w, w2, ICON) <= SAFE, f'content {max(w, w2, ICON):.0f}px exceeds the {SAFE}px safe box'
img.save('splash.png')
print(f'ok — title {w:.0f}px, sub {w2:.0f}px, block {block}px, safe box {SAFE}px')
