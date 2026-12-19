"""Ajoute des repères numérotés sur les captures du site et du rapport Dash (visite guidée du rapport PDF).
Usage : python rapport/annoter.py   ->  rapport/captures/annot_*.png"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

D = Path(__file__).resolve().parent / "captures"
FONT = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 22)

# repères (x, y) en pixels, sur des captures 1440 × 900 ; le numéro renvoie à la légende du rapport
MARKS = {
    "hall": [(1240, 235), (1240, 438), (1235, 560), (120, 752), (1365, 766), (775, 32), (735, 560)],
    "salle": [(330, 118), (1030, 214), (600, 250), (290, 600), (1045, 856), (1360, 420)],
    "reseau": [(785, 158), (610, 267), (735, 307), (830, 492), (956, 620), (956, 740), (800, 870), (772, 32)],
    "dash_accueil": [(178, 38), (640, 226), (560, 440), (570, 798)],
    "dash_clustering": [(260, 144), (530, 351), (440, 419), (1250, 419)],
    "dash_galerie": [],
}


def mark(img, pts):
    img = img.convert("RGBA")
    glow = Image.new("RGBA", img.size, (0, 0, 0, 0))
    g = ImageDraw.Draw(glow)
    for x, y in pts:
        g.ellipse((x - 26, y - 26, x + 26, y + 26), fill=(232, 182, 76, 150))
    img = Image.alpha_composite(img, glow.filter(ImageFilter.GaussianBlur(7)))
    d = ImageDraw.Draw(img)
    for i, (x, y) in enumerate(pts, 1):
        d.ellipse((x - 19, y - 19, x + 19, y + 19), fill=(245, 215, 142), outline=(42, 18, 24), width=3)
        t = str(i)
        w = d.textlength(t, font=FONT)
        d.text((x - w / 2, y - 14), t, font=FONT, fill=(94, 15, 30))
    return img.convert("RGB")


if __name__ == "__main__":
    for name, pts in MARKS.items():
        src = D / f"{name}.jpg"
        if src.exists():
            mark(Image.open(src), pts).save(D / f"annot_{name}.png", optimize=False)
            print("  annot_" + name)
