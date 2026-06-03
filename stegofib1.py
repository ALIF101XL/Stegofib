import argparse
from Crypto.Cipher import AES
from Crypto.Protocol.KDF import PBKDF2
from Crypto.Random import get_random_bytes
from PIL import Image

def fib_seq(n):
    seq = [1, 1]
    for _ in range(n-2):
        seq.append(seq[-1] + seq[-2])
    return seq

def encrypt_aes(plaintext, password):
    salt = get_random_bytes(16)
    key = PBKDF2(password, salt, dkLen=32, count=100000)
    cipher = AES.new(key, AES.MODE_GCM)
    ciphertext, tag = cipher.encrypt_and_digest(plaintext.encode())
    return salt + cipher.nonce + tag + ciphertext

def decrypt_aes(data, password):
    salt, nonce, tag, ciphertext = data[:16], data[16:32], data[32:48], data[48:]
    key = PBKDF2(password, salt, dkLen=32, count=100000)
    cipher = AES.new(key, AES.MODE_GCM, nonce=nonce)
    return cipher.decrypt_and_verify(ciphertext, tag).decode()

def hide_data(img_path, data, out_path):
    img = Image.open(img_path).convert('RGB')
    pixels = list(img.getdata())
    fib = fib_seq(len(pixels))
    bits = ''.join(format(b, '08b') for b in data) + '1110'

    if len(bits) > len(pixels)*3:
        raise ValueError("Gambar terlalu kecil. Pakai gambar lebih besar atau data lebih kecil.")

    idx = 0
    new_pixels = []
    for i, (r, g, b) in enumerate(pixels):
        if idx < len(bits):
            r = (r & ~1) | int(bits[idx]); idx += 1
        if idx < len(bits):
            g = (g & ~1) | int(bits[idx]); idx += 1
        if idx < len(bits):
            b = (b & ~1) | int(bits[idx]); idx += 1
        if fib[i % len(fib)] % 2 == 0:
            new_pixels.append((b, g, r))
        else:
            new_pixels.append((r, g, b))

    img.putdata(new_pixels)
    img.save(out_path)
    print(f"[+] Sukses: data disembunyikan di {out_path}")

def extract_data(img_path, password):
    img = Image.open(img_path).convert('RGB')
    pixels = list(img.getdata())
    fib = fib_seq(len(pixels))
    bits = ''

    for i, (r, g, b) in enumerate(pixels):
        if fib[i % len(fib)] % 2 == 0:
            r, g, b = b, g, r
        bits += str(r & 1) + str(g & 1) + str(b & 1)
        if bits.endswith('1110'):
            break

    bits = bits[:-16]
    data = bytes(int(bits[i:i+8], 2) for i in range(0, len(bits), 8))
    plaintext = decrypt_aes(data, password)
    print(f"[+] Pesan terdekripsi:\n{plaintext}")

def main():
    parser = argparse.ArgumentParser(description="Steganografi + AES + Fibonacci")
    sub = parser.add_subparsers(dest="cmd", required=True)

    hide = sub.add_parser("hide", help="Sembunyikan pesan di gambar")
    hide.add_argument("-i", "--image", required=True, help="Gambar cover PNG/BMP")
    hide.add_argument("-t", "--text", required=True, help="Pesan rahasia")
    hide.add_argument("-p", "--password", required=True, help="Password enkripsi")
    hide.add_argument("-o", "--output", required=True, help="Output gambar stego PNG")

    extract = sub.add_parser("extract", help="Ekstrak pesan dari gambar")
    extract.add_argument("-i", "--image", required=True, help="Gambar stego PNG")
    extract.add_argument("-p", "--password", required=True, help="Password enkripsi")

    args = parser.parse_args()

    if args.cmd == "hide":
        enc_data = encrypt_aes(args.text, args.password)
        hide_data(args.image, enc_data, args.output)
    elif args.cmd == "extract":
        extract_data(args.image, args.password)

if __name__ == "__main__":
    main()
