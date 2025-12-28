import os
from cryptography.hazmat.primitives import hashes, padding
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

def derive_key(password: str, salt: bytes) -> bytes:
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,          # AES-256
        salt=salt,
        iterations=100_000,
    )
    return kdf.derive(password.encode("utf-8"))

def encrypt_message(message: str, password: str) -> bytes:
    # salt & iv harus random setiap kali
    salt = os.urandom(16)
    iv = os.urandom(16)
    key = derive_key(password, salt)

    # PKCS7 padding supaya panjang data kelipatan blok AES
    padder = padding.PKCS7(128).padder()
    padded = padder.update(message.encode("utf-8")) + padder.finalize()

    cipher = Cipher(algorithms.AES(key), modes.CBC(iv))
    encryptor = cipher.encryptor()
    ciphertext = encryptor.update(padded) + encryptor.finalize()

    # format: [salt(16)][iv(16)][ciphertext]
    return salt + iv + ciphertext

def decrypt_message(data: bytes, password: str) -> str:
    if len(data) < 32:
        raise ValueError("Data terlalu pendek / format tidak valid.")

    salt = data[:16]
    iv = data[16:32]
    ciphertext = data[32:]

    key = derive_key(password, salt)

    cipher = Cipher(algorithms.AES(key), modes.CBC(iv))
    decryptor = cipher.decryptor()
    padded_plain = decryptor.update(ciphertext) + decryptor.finalize()

    unpadder = padding.PKCS7(128).unpadder()
    plain = unpadder.update(padded_plain) + unpadder.finalize()

    return plain.decode("utf-8")
