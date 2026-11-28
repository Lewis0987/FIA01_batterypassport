"""Before / after Mock-notice refinement: side-by-side images + pixel comparison.
usage: v2r_compare.py <evidence dir>"""
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFont

E = Path(sys.argv[1])
C = E / "screenshots/compare"
C.mkdir(parents=True, exist_ok=False)
SH = E / "screenshots"
try:
    font = ImageFont.truetype(r"C:\Windows\Fonts\msjh.ttc", 22)
    small = ImageFont.truetype(r"C:\Windows\Fonts\msjh.ttc", 18)
except OSError:
    font = small = ImageFont.load_default()
SNS = ["04158", "04159", "04160", "04161", "04162"]


def side(imgs, labels, out, title=None):
    pad, top = 24, 44 + (34 if title else 0)
    W = sum(i.width for i in imgs) + pad * (len(imgs) + 1)
    H = max(i.height for i in imgs) + top + pad
    cv = Image.new("RGB", (W, H), (255, 255, 255))
    d = ImageDraw.Draw(cv)
    if title:
        d.text((pad, 8), title, fill=(0, 0, 0), font=font)
    x = pad
    for im, lb in zip(imgs, labels):
        d.text((x, top - 34), lb, fill=(0, 0, 0), font=small)
        cv.paste(im.convert("RGB"), (x, top))
        d.rectangle([x - 1, top - 1, x + im.width, top + im.height], outline=(180, 0, 0))
        x += im.width + pad
    cv.save(C / out)
    return out


def diff(a, b):
    ia, ib = Image.open(a).convert("RGB"), Image.open(b).convert("RGB")
    if ia.size != ib.size:
        return f"size {ia.size} -> {ib.size}"
    bbox = ImageChops.difference(ia, ib).getbbox()
    return "pixel-identical" if bbox is None else f"differs in bbox {bbox}"


lines = []
# 1. full page before | after, 5 products x en/zh-TW x 390/1280 (Chrome)
for sn in SNS:
    for lg in ("en", "zhTW"):
        for w in (390, 1280):
            n = f"p_{sn}_{lg}_{w}.png"
            a, b = SH / "before_chrome" / n, SH / "chrome" / n
            ia, ib = Image.open(a), Image.open(b)
            if w == 1280:  # keep the file small: half size
                ia, ib = (i.resize((i.width // 2, i.height // 2), Image.LANCZOS) for i in (ia, ib))
            out = side([ia, ib], ["Before", "After"], f"full_{sn}_{lg}_{w}.png", f"9875513-{sn} {lg} {w}px")
            lines.append(f"{out}\tChrome {n}: {diff(a, b)}")
# 2. top-of-page overview: header + banner + first card, all products
for vw, crop_h in ((390, 330), (1280, 260)):
    for lg in ("en", "zhTW"):
        rows = []
        for sn in SNS:
            n = f"p_{sn}_{lg}_{vw}.png"
            ia = Image.open(SH / "before_chrome" / n); ia = ia.crop((0, 0, ia.width, crop_h))
            ib = Image.open(SH / "chrome" / n); ib = ib.crop((0, 0, ib.width, crop_h)); cw = ib.width
            rows.append((sn, ia, ib))
        pad, lab = 20, 30
        w = cw  # screenshot width (1265 at 1280: 15px scrollbar)
        W = 2 * w + 3 * pad
        H = len(rows) * (crop_h + lab + pad) + 60
        cv = Image.new("RGB", (W, H), (255, 255, 255))
        d = ImageDraw.Draw(cv)
        d.text((pad, 10), f"Mock notice before (left) / after (right) - {lg} {vw}px viewport, top of page", fill=(0, 0, 0), font=font)
        y = 60
        for sn, ia, ib in rows:
            d.text((pad, y), f"9875513-{sn}  Before", fill=(0, 0, 0), font=small)
            d.text((2 * pad + w, y), "After", fill=(0, 0, 0), font=small)
            cv.paste(ia.convert("RGB"), (pad, y + lab))
            cv.paste(ib.convert("RGB"), (2 * pad + w, y + lab))
            d.rectangle([pad - 1, y + lab - 1, pad + w, y + lab + crop_h], outline=(180, 0, 0))
            d.rectangle([2 * pad + w - 1, y + lab - 1, 2 * pad + 2 * w, y + lab + crop_h], outline=(180, 0, 0))
            y += crop_h + lab + pad
        out = f"overview_top_{lg}_{vw}.png"
        if vw == 1280:
            cv = cv.resize((cv.width * 2 // 3, cv.height * 2 // 3), Image.LANCZOS)
        cv.save(C / out)
        lines.append(f"{out}\toverview of 5 products")
# 3. pixel comparison of every page that exists in both runs (Chrome + Edge)
for br in ("chrome", "edge"):
    same = []
    for b in sorted((SH / br).glob("p_*.png")):
        a = SH / f"before_{br}" / b.name
        if a.exists():
            r = diff(a, b)
            same.append(r == "pixel-identical")
            lines.append(f"pixel\t{br}\t{b.name}\t{r}")
    lines.append(f"pixel summary {br}: {sum(same)} identical / {len(same)} compared")
(E / "before_after_compare.txt").write_bytes(("\n".join(lines) + "\n").encode())
print("\n".join(l for l in lines if "04160" in l or "summary" in l))
