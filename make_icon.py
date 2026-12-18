from PIL import Image, ImageDraw

img = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
d = ImageDraw.Draw(img)
d.ellipse(
    (24, 24, 232, 232), fill=(29, 10, 2, 255), outline=(184, 118, 58, 255), width=8
)
d.ellipse((88, 88, 168, 168), fill=(212, 58, 42, 255))
img.save(
    "icon.ico", sizes=[(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]
)
print("icon.ico готов")
