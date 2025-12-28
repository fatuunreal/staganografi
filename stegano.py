from PIL import Image

def to_bits(data: bytes) -> str:
    return "".join(f"{byte:08b}" for byte in data)

def from_bits(bits: str) -> bytes:
    if len(bits) % 8 != 0:
        # bits tidak genap 8 → data pasti rusak
        raise ValueError("Bitstream rusak (tidak kelipatan 8).")
    return bytes(int(bits[i:i+8], 2) for i in range(0, len(bits), 8))

def embed_data(image_path: str, data: bytes, output_path: str):
    """
    Menyisipkan payload = [4 byte panjang data] + data
    ke LSB RGB secara berurutan.
    """
    img = Image.open(image_path).convert("RGB")
    pixels = list(img.getdata())

    length = len(data)
    header = length.to_bytes(4, byteorder="big")
    payload = header + data
    bit_stream = to_bits(payload)

    capacity_bits = len(pixels) * 3
    if len(bit_stream) > capacity_bits:
        raise ValueError(
            f"Pesan terlalu besar. Butuh {len(bit_stream)} bit, kapasitas {capacity_bits} bit. "
            "Gunakan gambar yang lebih besar."
        )

    bit_index = 0
    new_pixels = []

    for (r, g, b) in pixels:
        if bit_index < len(bit_stream):
            r = (r & ~1) | int(bit_stream[bit_index]); bit_index += 1
        if bit_index < len(bit_stream):
            g = (g & ~1) | int(bit_stream[bit_index]); bit_index += 1
        if bit_index < len(bit_stream):
            b = (b & ~1) | int(bit_stream[bit_index]); bit_index += 1
        new_pixels.append((r, g, b))

    img.putdata(new_pixels)
    img.save(output_path)

def extract_data(image_path: str) -> bytes:
    """
    Membaca LSB untuk ambil:
    - 32 bit pertama = panjang data (4 byte)
    - berikutnya = data sepanjang itu
    """
    img = Image.open(image_path).convert("RGB")
    pixels = list(img.getdata())

    # Ambil LSB bit berurutan
    bits = []
    for (r, g, b) in pixels:
        bits.append(str(r & 1))
        bits.append(str(g & 1))
        bits.append(str(b & 1))

    bit_string = "".join(bits)

    # Header 32 bit pertama
    header_bits = bit_string[:32]
    length = int(header_bits, 2)

    if length <= 0:
        raise ValueError("Tidak ada data tersisip (panjang 0).")

    # Ambil data bits sesuai length
    data_bits_start = 32
    data_bits_end = 32 + (length * 8)

    if data_bits_end > len(bit_string):
        raise ValueError("Data tersisip tidak lengkap (gambar rusak / bukan stego image).")

    data_bits = bit_string[data_bits_start:data_bits_end]
    return from_bits(data_bits)
