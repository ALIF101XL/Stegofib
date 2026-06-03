import argparse, os, zlib, struct
from Crypto.Cipher import AES
from Crypto.Protocol.KDF import PBKDF2
from Crypto.Random import get_random_bytes
from PIL import Image

MAX_SIZE = 9370000

def fib_seq(n):
    seq = [1, 1]
    for _ in range(n-2):
        seq.append(seq[-1] + seq[-2])
    return seq

def encrypt_aes(data_bytes, password):
    salt = get_random_bytes(16)
    key = PBKDF2(password, salt, dkLen=32, count=200000)
    cipher = AES.new(key, AES.MODE_GCM)
    ciphertext, tag = cipher.encrypt_and_digest(data_bytes)
    return salt + cipher.nonce + tag + ciphertext

def decrypt_aes(data, password):
    salt, nonce, tag, ciphertext = data[:16], data[16:32], data[32:48], data[48:]
    key = PBKDF2(password, salt, dkLen=32, count=200000)
    cipher = AES.new(key, AES.MODE_GCM, nonce=nonce)
    return cipher.decrypt_and_verify(ciphertext, tag)

def pack_payload(filename, data):
    # kompres biar muat lebih banyak
    comp = zlib.compress(data, level=9)
    name_bytes = filename.encode('utf-8')
    # format: [4byte nama_len][nama][4byte data_len][data_terkompresi]
    return struct.pack('>I', len(name_bytes)) + name_bytes + struct.pack('>I', len(comp)) + comp

def unpack_payload(payload):
    name_len = struct.unpack('>I', payload[:4])[0]
    name = payload[4:4+name_len].decode('utf-8')
    data_len = struct.unpack('>I', payload[4+name_len:8+name_len])[0]
    comp_data = payload[8+name_len:8+name_len+data_len]
    data = zlib.decompress(comp_data)
    return name, data

def hide_data(img_path, payload, out_path):
    img = Image.open(img_path).convert('RGB')
    pixels = list(img.getdata())
    fib = fib_seq(len(pixels))
    bits = ''.join(format(b, '08b') for b in payload) + '11110' # marker akhir

    capacity = len(pixels) * 3
    if len(bits) > capacity:
        raise ValueError(f"Data terlalu besar. Kapasitas gambar: {capacity//8} bytes, butuh: {len(bits)//8} bytes")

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
    img.save(out_path, 'PNG')
    print(f"[+] Sukses: {len(payload)} bytes disembunyikan ke {out_path}")

def extract_data(img_path, password):
    img = Image.open(img_path).convert('RGB')
    pixels = list(img.getdata())
    fib = fib_seq(len(pixels))
    bits = ''

    for i, (r, g, b) in enumerate(pixels):
        if fib[i % len(fib)] % 2 == 0:
            r, g, b = b, g, r
        bits += str(r & 1) + str(g & 1) + str(b & 1)
        if bits.endswith('11110'):
            break

    bits = bits[:-16]
    data = bytes(int(bits[i:i+8], 2) for i in range(0, len(bits), 8))
    plain = decrypt_aes(data, password)
    filename, filedata = unpack_payload(plain)
    return filename, filedata

def main():
    parser = argparse.ArgumentParser(description="Stegofib2: sembunyikan file apapun di gambar PNG")
    sub = parser.add_subparsers(dest="cmd", required=True)

    hide = sub.add_parser("hide", help="Sembunyikan file ke gambar")
    hide.add_argument("-i", "--image", required=True, help="Gambar cover PNG/BMP")
    hide.add_argument("-f", "--file", required=True, help="File yang mau disembunyikan, max 500KB")
    hide.add_argument("-p", "--password", required=True, help="Password enkripsi")
    hide.add_argument("-o", "--output", required=True, help="Output gambar stego PNG")

    extract = sub.add_parser("extract", help="Ekstrak file dari gambar")
    extract.add_argument("-i", "--image", required=True, help="Gambar stego PNG")
    extract.add_argument("-p", "--password", required=True, help="Password enkripsi")
    extract.add_argument("-o", "--output", help="Folder output, default = folder saat ini")

    args = parser.parse_args()

    if args.cmd == "hide":
        if not os.path.exists(args.file):
            raise FileNotFoundError(f"{args.file} tidak ditemukan")
        if os.path.getsize(args.file) > MAX_SIZE:
            raise ValueError(f"File lebih dari 500KB. Ukuran: {os.path.getsize(args.file)} bytes")

        with open(args.file, "rb") as f:
            file_data = f.read()
        filename = os.path.basename(args.file)
        payload = pack_payload(filename, file_data)
        enc_data = encrypt_aes(payload, args.password)
        hide_data(args.image, enc_data, args.output)

    elif args.cmd == "extract":
        filename, filedata = extract_data(args.image, args.password)
        out_dir = args.output if args.output else "."
        out_path = os.path.join(out_dir, filename)
        with open(out_path, "wb") as f:
            f.write(filedata)
        print(f"[+] File berhasil diekstrak: {out_path} ({len(filedata)} bytes)")

if __name__ == "__main__":
    main()
