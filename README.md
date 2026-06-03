## *STEGOFIB V1 :*
``pip install pycryptodome pillow``

### *Enkripsi Sembunyikan Pesan :*

```
python stegofib.py hide -i cover.png -t "Rahasia meeting jam 22:00" -p "passwordkuat" -o hasil.png
```

### *Deskripsi Ekstrak Pesan :*

```
python stegofib.py extract -i hasil.png -p "passwordkuat"
```

## *STEGOFIB V2 :*
### *Enkripsi Sembunyikan Pesan :*

```
python stegofib2.py hide -i cover.png -f pesan.txt -p passwordkuat -o hasil.png
```

```
python stegofib2.py hide -i cover.png -f dokumen.pdf -p passwordkuat -o hasil.png
```

```
python stegofib2.py hide -i cover.png -f foto.jpg -p passwordkuat -o hasil.png
```

### *Deskripsi Ekstrak Pesan :*

```
python stegofib2.py extract -i hasil.png -p passwordkuat
```

### *GnuPG :*

```
apt install gnupg

gpg --full-generate-key

gpg --export -a "ALIF101XL" > public.key
gpg --export-secret-keys -a "ALIF101XL" > private.key

gpg --detach-sign --armor hasil.png
hasil: hasil.png.asc

gpg --import public.key
gpg --verify hasil.png.asc hasil.png
keluar "Good signature" = valid
```

### *Pengirim :*

 *1. Sembunyiin file ke gambar*
 
``python stegofib2.py hide -i cover.png -f pesan.pdf -p pass123 -o stego.png``
 
 *2. Bikin tanda tangan digital buat stego.png*

``gpg --detach-sign --armor stego.png``
 
 *3. Sembunyiin juga public.key ke dalam stego.png biar penerima gampang verify*

``python stegofib2.py hide -i stego.png -f public.key -p pass123 -o stego_final.png``

### *Testing Pengirim :*

``python stegofib3.py hide -i cover.png -f test.txt -p pass123 -o hasil.png --sign``

### *Testing Jalankan :*

``python stegofib3.py hide -i cover.png -f test.txt -p 123 -o hasil.png --sign``

### *Penerima :*

*1. Ekstrak public.key dari gambar*

``python stegofib2.py extract -i stego_final.png -p pass123``

*2. Import public.key*

``gpg --import public.key``

*3. Verify tanda tangan*

``gpg --verify stego.png.asc stego_final.png``

*4. Kalau valid, ekstrak pesan.pdf*

``python stegofib2.py extract -i stego_final.png -p pass123``

### *Verify Penerima :*

``python stegofib3.py extract -i hasil.png -p pass123``

``gpg --import ALIF101XL.key``

``python stegofib3.py verify -i hasil.png -s hasil.png.asc``
