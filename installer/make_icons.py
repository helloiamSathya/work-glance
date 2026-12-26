"""Draws the logo and the tray icons into icons/. Needs Pillow; only for changing the look.

The logo is an orange disc with a smaller frosted disc over its right edge. In the
tray the small disc carries the state: green = running, red = waiting for you. The
number on the orange disc says how many sessions.
"""
import os

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ICONS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "icons")
ORANGE, NIGHT, INK = "#FEB155", "#2A2A2A", "#2B1A00"
GREEN, RED = "#16A34A", "#DC2626"
BIG = 1024
UNIT = BIG / 88  # the drawing is 88 units wide, 1 unit clear on each side
LARGE, SMALL = (35, 44, 34), (64.3, 44, 22.7)  # x, y, radius


def box(circle, grow=0):
    x, y, r = circle
    return [round(v * UNIT) for v in (x - r - grow, y - r - grow, x + r + grow, y + r + grow)]


def mask(circle, grow=0):
    image = Image.new("L", (BIG, BIG))
    ImageDraw.Draw(image).ellipse(box(circle, grow), fill=255)
    return image


def logo():
    # Frosted glass: what is behind the small disc, blurred, under half-strength white.
    behind = Image.new("RGB", (BIG, BIG), NIGHT)
    ImageDraw.Draw(behind).ellipse(box(LARGE), fill=ORANGE)
    behind = behind.filter(ImageFilter.GaussianBlur(4 * UNIT))
    glass = Image.blend(behind, Image.new("RGB", (BIG, BIG), "white"), 0.5)
    image = Image.new("RGBA", (BIG, BIG))
    image.paste(ORANGE, mask=mask(LARGE))
    image.paste(glass, mask=mask(SMALL))
    return image


def state(color, text):
    image = Image.new("RGBA", (BIG, BIG))
    image.paste(ORANGE, mask=mask(LARGE))
    image.paste((0, 0, 0, 0), mask=mask(SMALL, 3))  # a gap keeps the two apart at 16 px
    image.paste(color, mask=mask(SMALL))
    font = ImageFont.truetype("segoeuib.ttf", round(50 * UNIT))
    ImageDraw.Draw(image).text((21 * UNIT, 43 * UNIT), text, font=font, fill=INK, anchor="mm")
    return image


def save(name, image):
    image.save(os.path.join(ICONS, name + ".ico"), sizes=[(s, s) for s in (16, 20, 24, 32, 48, 64, 256)])


if __name__ == "__main__":
    os.makedirs(ICONS, exist_ok=True)
    mark = logo()
    mark.resize((256, 256), Image.LANCZOS).save(os.path.join(ICONS, "logo.png"))
    # A phone's home screen rounds the corners itself and wants no transparency.
    tile = Image.new("RGB", (180, 180), NIGHT)
    small = mark.resize((132, 132), Image.LANCZOS)
    tile.paste(small, (24, 24), small)
    tile.save(os.path.join(ICONS, "phone.png"))
    save("app", mark)
    save("idle", mark)
    for n in range(1, 10):
        save(f"running{n}", state(GREEN, str(n)))
        save(f"waiting{n}", state(RED, str(n)))
