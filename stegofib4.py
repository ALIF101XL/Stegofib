import argparse, os, zlib, struct, subprocess, sys
from Crypto.Cipher import AES
from Crypto.Protocol.KDF import PBKDF2
from Crypto.Random import get_random_bytes
from PIL import Image

GPG_NAME = "ALIF101XL"

def check_gpg_key():
    try:
        result = subprocess.run(
            ["gpg", "--list-keys", GPG_NAME],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True
        )
        if result.returncode!= 0:
            print(f"[!] Kunci GPG '{GPG_NAME}' tidak ditemukan.")
            print(" Buat dulu dengan: gpg --full-generate-key")
            sys.exit(1)
    except FileNotFoundError:
        print("[!] GPG tidak terinstall. Install dulu: apt install gnupg / gpg4win")
        sys.exit(1)

def fib_seq(n):
    seq = [1, 1]
    for _ in range(n-2): seq.append(seq[-1] + seq[-2])
    return seq

def encrypt_aes(data, pwd):
    salt = get_random_bytes(16)
    key = PBKDF2(pwd, salt, dkLen=32, count=200000)
    cipher = AES.new(key, AES.MODE_GCM)
    ct, tag = cipher.encrypt_and_digest(data)
    return salt + cipher.nonce + tag + ct

def decrypt_aes(data, pwd):
    salt, nonce, tag, ct = data[:16], data[16:32], data[32:48], data[48:]
    key = PBKDF2(pwd, salt, dkLen=32, count=200000)
    cipher = AES.new(key, AES.MODE_GCM, nonce=nonce)
    return cipher.decrypt_and_verify(ct, tag)

def pack_payload(fname, data):
    comp = zlib.compress(data, 9)
    name = fname.encode()
    return struct.pack('>I', len(name)) + name + struct.pack('>I', len(comp)) + comp

def unpack_payload(payload):
    nl = struct.unpack('>I', payload[:4])[0]
    name = payload[4:4+nl].decode()
    dl = struct.unpack('>I', payload[4+nl:8+nl])[0]
    comp = payload[8+nl:8+nl+dl]
    return name, zlib.decompress(comp)

def hide_data(img_path, payload, out_path):
    img = Image.open(img_path).convert('RGB')
    pixels = list(img.getdata())
    w, h = img.size

    # Auto hitung kapasitas: 3 bit per pixel, sisain 4KB buat header + key
    capacity = (len(pixels) * 3) // 8 - 4096
    if capacity <= 0:
        raise ValueError("Gambar terlalu kecil")

    if len(payload) > capacity:
        raise ValueError(f"Kapasitas kurang. Butuh {len(payload)} bytes, gambar {w}x{h} cuma muat {capacity} bytes")

    fib = fib_seq(len(pixels))
    bits = ''.join(format(b, '08b') for b in payload) + '11110'
    idx = 0
    new_pixels = []

    for i, (r,g,b) in enumerate(pixels):
        if idx < len(bits): r = (r & ~1) | int(bits[idx]); idx += 1
        if idx < len(bits): g = (g & ~1) | int(bits[idx]); idx += 1
        if idx < len(bits): b = (b & ~1) | int(bits[idx]); idx += 1
        new_pixels.append((b,g,r) if fib[i%len(fib)]%2==0 else (r,g,b))

    img.putdata(new_pixels)
    img.save(out_path, 'PNG')
    print(f"[+] Sembunyiin {len(payload)} bytes ke {out_path} - kapasitas terpakai {len(payload)/capacity*100:.1f}%")

def extract_data(img_path, pwd):
    img = Image.open(img_path).convert('RGB')
    pixels = list(img.getdata())
    fib = fib_seq(len(pixels))
    bits = ''

    for i, (r,g,b) in enumerate(pixels):
        if fib[i%len(fib)]%2==0: r,g,b = b,g,r
        bits += str(r&1) + str(g&1) + str(b&1)
        if bits.endswith('11110'): break

    bits = bits[:-16]
    data = bytes(int(bits[i:i+8],2) for i in range(0,len(bits),8))
    plain = decrypt_aes(data, pwd)
    return unpack_payload(plain)

def gpg_sign(filepath):
    check_gpg_key()
    sig = filepath + ".asc"
    subprocess.run(["gpg", "--batch", "--yes", "--local-user", GPG_NAME,
                    "--detach-sign", "--armor", filepath], check=True)
    print(f"[+] Tanda tangan: {sig}")
    return sig

def gpg_export_pub():
    check_gpg_key()
    pubkey = f"{GPG_NAME}.key"
    subprocess.run(["gpg", "--export", "-a", GPG_NAME], stdout=open(pubkey, "w"), check=True)
    print(f"[+] Export public key: {pubkey}")
    return pubkey

def main():
    p = argparse.ArgumentParser(description="StegoFib3 - Auto Capacity + GPG by ALIF101XL")
    s = p.add_subparsers(dest="cmd", required=True)

    h = s.add_parser("hide")
    h.add_argument("-i", "--image", required=True, help="Gambar cover PNG")
    h.add_argument("-f", "--file", required=True, help="File yang disembunyiin")
    h.add_argument("-p", "--password", required=True)
    h.add_argument("-o", "--output", required=True, help="Output PNG")
    h.add_argument("--sign", action="store_true", help="Auto sign + selipin public.key")

    e = s.add_parser("extract")
    e.add_argument("-i", "--image", required=True)
    e.add_argument("-p", "--password", required=True)
    e.add_argument("-o", "--output", help="Folder output, default = current dir")

    v = s.add_parser("verify")
    v.add_argument("-i", "--image", required=True)
    v.add_argument("-s", "--sig", required=True, help="File.asc tanda tangan")

    a = p.parse_args()

    if a.cmd == "hide":
        if not os.path.exists(a.file):
            print(f"[!] File {a.file} tidak ada"); sys.exit(1)

        with open(a.file, "rb") as f: data = f.read()
        payload = pack_payload(os.path.basename(a.file), data)
        hide_data(a.image, encrypt_aes(payload, a.password), a.output)

        if a.sign:
            gpg_sign(a.output)
            pub = gpg_export_pub()
            with open(pub, "rb") as f: pub_data = f.read()
            tmp_payload = pack_payload(pub, pub_data)
            tmp_file = a.output + ".tmp.png"
            hide_data(a.output, encrypt_aes(tmp_payload, a.password), tmp_file)
            os.replace(tmp_file, a.output)
            print(f"[+] Public key udah disembunyiin di {a.output}")

    elif a.cmd == "extract":
        name, data = extract_data(a.image, a.password)
        out = os.path.join(a.output or ".", name)
        with open(out, "wb") as f: f.write(data)
        print(f"[+] Ekstrak: {out}")

    elif a.cmd == "verify":
        subprocess.run(["gpg", "--verify", a.sig, a.image], check=True)
        print("[+] Signature VALID - file asli dari ALIF101XL")

if __name__ == "__main__":
    main()
