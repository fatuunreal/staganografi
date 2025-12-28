from PIL import Image

def show_pixel_bits(img_path, x, y):
    img = Image.open(img_path).convert("RGB")
    r, g, b = img.getpixel((x, y))

    print(f"Pixel ({x},{y})")
    print(f"R = {r:3} -> {r:08b}")
    print(f"G = {g:3} -> {g:08b}")
    print(f"B = {b:3} -> {b:08b}")
    print("-" * 30)

# ganti path sesuai file kamu
original = "8.jpg"
stego = "8_stego.png"

# pixel pertama
show_pixel_bits(original, 0, 0)
show_pixel_bits(stego, 0, 0)

# pixel kedua
show_pixel_bits(original, 1, 0)
show_pixel_bits(stego, 1, 0)
