"""V2-A (accepted refinement screenshots) vs V2-B screenshots: side-by-side images + pixel comparison."""
import sys
from pathlib import Path
from PIL import Image, ImageChops, ImageDraw, ImageFont
ROOT = Path(r"D:\lewis_ProJ\FIA01"); E = Path(sys.argv[1])
A = ROOT / "reports/v2/ui/refinement/screenshots/chrome"; B = E / "screenshots/chrome"
C = E / "screenshots/compare"; C.mkdir(parents=True, exist_ok=True)
try:
    font = ImageFont.truetype(r"C:\Windows\Fonts\msjh.ttc", 22)
except OSError:
    font = ImageFont.load_default()
def side(imgs, labels, out):
    pad, top = 24, 44
    W = sum(i.width for i in imgs) + pad * (len(imgs) + 1); H = max(i.height for i in imgs) + top + pad
    canvas = Image.new("RGB", (W, H), (255, 255, 255)); d = ImageDraw.Draw(canvas); x = pad
    for im, lb in zip(imgs, labels):
        d.text((x, 10), lb, fill=(0, 0, 0), font=font); canvas.paste(im.convert("RGB"), (x, top))
        d.rectangle([x - 1, top - 1, x + im.width, top + im.height], outline=(180, 0, 0)); x += im.width + pad
    canvas.save(C / out); return out
lines = []
def diff(a, b):
    ia, ib = Image.open(a).convert("RGB"), Image.open(b).convert("RGB")
    if ia.size != ib.size:
        return f"size {ia.size} vs {ib.size}"
    bbox = ImageChops.difference(ia, ib).getbbox()
    return "pixel-identical" if bbox is None else f"differs in bbox {bbox}"
# 1. legacy 04160: V2-A vs V2-B, same URL and width
for sn in ("04158", "04159", "04160", "04161", "04162"):
    a, b = A / f"v2_product_9875513-{sn}_390.png", B / f"v2_product_9875513-{sn}_390.png"
    lines.append(f"V2-A vs V2-B /FIA01/9875513-{sn} @390 (default en): {diff(a, b)}")
side([Image.open(A / "v2_product_9875513-04160_390.png"), Image.open(B / "v2_product_9875513-04160_390.png")],
     ["V2-A 04160 390", "V2-B 04160 390 (legacy)"], "v2a_v2b_04160_390.png")
# 2. 04158 V2-A (all N/A) vs V2-B (Mock)
for lg, w in (("en", 390), ("zhTW", 390), ("en", 1280), ("zhTW", 1280)):
    a, b = Image.open(A / f"rwd_v2_{lg}_{w}.png"), Image.open(B / f"rwd_v2_{lg}_{w}.png")
    side([a, b], [f"V2-A 04158 {lg} {w}", f"V2-B 04158 {lg} {w} (Mock)"], f"v2a_v2b_04158_{lg}_{w}.png")
# 3. Mock notice close-up: top of page, mock vs legacy, 390 and 1280
for w in (390, 1280):
    for lg in ("en", "zhTW"):
        m = Image.open(B / f"p_04158_{lg}_{w}.png"); l = Image.open(B / f"p_04160_{lg}_{w}.png")
        h = 420 if w == 390 else 380
        side([m.crop((0, 0, m.width, h)), l.crop((0, 0, l.width, h))], [f"04158 Mock {lg} {w}", f"04160 legacy {lg} {w}"],
             f"mock_notice_{lg}_{w}.png")
(C / "pixel_compare.txt").write_bytes(("\n".join(lines) + "\n").encode())
print("\n".join(lines)); print(sorted(p.name for p in C.iterdir()))
